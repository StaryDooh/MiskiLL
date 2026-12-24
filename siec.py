"""Wyszukiwanie serwerów Miśki LL w sieci lokalnej (LAN).

Serwer co sekundę rozgłasza krótką wiadomość „beacon” na porcie DISCOVERY_PORT:
    {"t": "miski-ll", "id": losowy znacznik serwera, "port": port gry, "h": nazwa komputera,
     "map": nazwa mapy, "m": tryb, "n": liczba misiów, "v": wersja gry, "pv": wersja protokołu}
Wysyła ją na 255.255.255.255 ORAZ na adres rozgłoszeniowy każdej karty sieciowej (np. 192.168.1.255),
bo Windows z kilkoma kartami (VirtualBox, VPN, Hyper-V) wysyła 255.255.255.255 tylko jedną z nich.

Gra słucha tych wiadomości przez cały czas (ServerFinder) i pokazuje listę serwerów w menu Esc.
"""
import secrets
import socket
import struct
import sys
import time

from common import DISCOVERY_PORT, GAME_PORT, GAME_VERSION, MODE_SHORT, PROTOCOL_VERSION, clean_text, clock, decode

BEACON_TYPE = "miski-ll"
READ_PACKETS = 256          # 0.3.0.13: najwięcej pakietów odebranych przez grę za jednym razem...
READ_TIME = 0.005           # ...i najwięcej sekund na to (klatka przy 60 na sekundę trwa 17 ms)
MAX_SERVERS = 64            # najdłuższa lista serwerów...
MAX_SERVERS_IP = 8          # ...i najwięcej z jednego adresu, żeby jeden komputer jej nie zapchał
SERVER_GONE = 4.0           # serwer bez beacona dłużej niż tyle sekund znika z listy


# --- strona serwera: dokąd rozgłaszać ------------------------------------
def local_ip():
    """Adres IP tego komputera w sieci lokalnej (nic nie jest wysyłane)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return ""


def _broadcast_of(ip, mask):
    a = struct.unpack("!I", socket.inet_aton(ip))[0]
    m = struct.unpack("!I", socket.inet_aton(mask))[0]
    return socket.inet_ntoa(struct.pack("!I", (a | (~m & 0xFFFFFFFF)) & 0xFFFFFFFF))


def _windows_networks():
    """[(ip, maska)] wszystkich kart sieciowych z Windows (GetIpAddrTable z iphlpapi)."""
    import ctypes
    from ctypes import wintypes

    class Row(ctypes.Structure):                # MIB_IPADDRROW
        _fields_ = [("dwAddr", wintypes.DWORD), ("dwIndex", wintypes.DWORD), ("dwMask", wintypes.DWORD),
                    ("dwBCastAddr", wintypes.DWORD), ("dwReasmSize", wintypes.DWORD),
                    ("unused1", ctypes.c_ushort), ("wType", ctypes.c_ushort)]

    iphlpapi = ctypes.windll.iphlpapi
    size = wintypes.ULONG(0)
    iphlpapi.GetIpAddrTable(None, ctypes.byref(size), False)
    if not size.value:
        return []
    buf = ctypes.create_string_buffer(size.value)
    if iphlpapi.GetIpAddrTable(buf, ctypes.byref(size), False) != 0:
        return []
    count = ctypes.cast(buf, ctypes.POINTER(wintypes.DWORD))[0]
    rows = ctypes.cast(ctypes.addressof(buf) + ctypes.sizeof(wintypes.DWORD), ctypes.POINTER(Row))
    out = []
    for i in range(count):
        row = rows[i]
        if row.wType & (0x0008 | 0x0040):       # karta odłączona albo adres usunięty
            continue
        # adres i maska są w kolejności sieciowej, zapisane w DWORD (Windows = little-endian)
        out.append((socket.inet_ntoa(struct.pack("<I", row.dwAddr)),
                    socket.inet_ntoa(struct.pack("<I", row.dwMask))))
    return out


def _unix_networks():
    """[(ip, maska)] kart sieciowych na Linuksie (ioctl)."""
    import fcntl
    out = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        for _index, name in socket.if_nameindex():
            req = struct.pack("256s", name.encode()[:15])
            try:
                ip = socket.inet_ntoa(fcntl.ioctl(s.fileno(), 0x8915, req)[20:24])     # SIOCGIFADDR
                mask = socket.inet_ntoa(fcntl.ioctl(s.fileno(), 0x891B, req)[20:24])   # SIOCGIFNETMASK
            except OSError:
                continue                         # karta bez adresu IPv4
            out.append((ip, mask))
    return out


def local_addresses():
    """Adresy IP tego komputera (wszystkie karty i 127.0.0.1)."""
    out = {"127.0.0.1", local_ip()}
    try:
        out.update(ip for ip, _mask in (_windows_networks() if sys.platform == "win32" else _unix_networks()))
    except Exception:                            # noqa: BLE001
        pass
    try:
        out.update(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    out.discard("")
    return out


def same_server(info, addr, my_addresses):
    """Czy serwer z listy to ten, z którym gramy (addr = (IP, port))? Serwer na tym samym komputerze
    rozgłasza się z adresu karty sieciowej, a my możemy grać przez 127.0.0.1 albo inną kartę."""
    if addr is None or info["port"] != addr[1]:
        return False
    if info["ip"] == addr[0]:
        return True
    return (addr[0].startswith("127.") or addr[0] in my_addresses) and info["ip"] in my_addresses


def broadcast_addresses():
    """Adresy, na które serwer rozgłasza beacon: 255.255.255.255 i adres rozgłoszeniowy każdej karty."""
    networks = []
    try:
        networks = _windows_networks() if sys.platform == "win32" else _unix_networks()
    except Exception:                            # noqa: BLE001 – brak API: zostaje zgadywanie poniżej
        networks = []
    if not networks:                             # zapasowo: adresy komputera, zakładamy sieć /24
        ips = {local_ip()}
        try:
            ips.update(socket.gethostbyname_ex(socket.gethostname())[2])
        except OSError:
            pass
        networks = [(ip, "255.255.255.0") for ip in ips if ip]
    out = ["255.255.255.255"]
    for ip, mask in networks:
        if ip.startswith("127.") or mask in ("255.255.255.255", "0.0.0.0"):
            continue
        try:
            bcast = _broadcast_of(ip, mask)
        except OSError:
            continue
        if bcast not in out:
            out.append(bcast)
    return out


def computer_name():
    try:
        return socket.gethostname()[:32]
    except OSError:
        return ""


def new_server_id():
    """Losowy znacznik serwera: ten sam serwer usłyszany przez dwie karty sieciowe to jedna pozycja na liście."""
    return secrets.token_hex(4)


def beacon_message(server_id, port, players, mode, map_name, host_name):
    return {"t": BEACON_TYPE, "id": server_id, "port": port, "h": host_name, "map": map_name, "m": mode,
            "n": players, "v": GAME_VERSION, "pv": PROTOCOL_VERSION}


# --- strona gry: lista serwerów -------------------------------------------
def parse_beacon(msg, addr, now):
    """Beacon jako słownik opisu serwera albo None, gdy to nie beacon Miśki LL (albo jest zepsuty)."""
    if not isinstance(msg, dict) or msg.get("t") != BEACON_TYPE:
        return None
    port = msg.get("port", GAME_PORT)
    if isinstance(port, bool) or not isinstance(port, int) or not 0 < port < 65536:
        return None
    version = clean_text(msg.get("v") or "", 16) or "?"
    pv = msg.get("pv")
    if isinstance(pv, bool) or not isinstance(pv, int):
        pv = None                              # serwer sprzed 0.0.3.4 (nie podaje protokołu) – i tak nie zagramy
    players = msg.get("n", 0)
    if isinstance(players, bool) or not isinstance(players, int):
        players = 0
    return {
        "key": str(msg.get("id") or f"{addr[0]}:{port}")[:32],
        "ip": addr[0], "port": port,
        "host": clean_text(msg.get("h") or "", 32),
        "map": clean_text(msg.get("map") or "", 40) or "?",
        "mode": clean_text(msg.get("m") or "", 8),   # 0.0.6.38: bez < > (znaczniki Ursiny w menu Esc)
        "players": max(0, min(players, 999)),
        "version": version, "pv": pv,
        "ok": pv == PROTOCOL_VERSION,          # czy da się z nim grać
        "seen": now,
    }


def server_label(info):
    """Krótki opis serwera do menu, np. „POKOJ-TATA – Leśna Polana – flagi – 5 misiów”."""
    who = info["host"] or info["ip"]
    mode = MODE_SHORT.get(info["mode"], info["mode"])
    n = info["players"]
    bears = "miś" if n == 1 else ("misie" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "misiów")
    text = f"{who} – {info['map']} – {mode} – {n} {bears}"
    if not info["ok"]:
        text += f"  (wersja {info['version']} – inna niż Twoja gra)"
    return text


def received(sock, size):
    """Pakiety czekające w gnieździe (bez blokowania): kolejne (dane, adres), aż się skończą – ale najwyżej READ_PACKETS
    sztuk i READ_TIME s, razem z ich obsługą. Reszta czeka w gnieździe na następny raz."""
    started = time.perf_counter()
    for _ in range(READ_PACKETS):
        try:
            packet = sock.recvfrom(size)
        except OSError:                        # nic nie czeka albo błąd gniazda (Windows: „port nieosiągalny”)
            return
        yield packet
        if time.perf_counter() - started > READ_TIME:
            return


class ServerFinder:
    """Słucha beaconów serwerów (bez blokowania) i pamięta, które serwery są teraz w sieci."""

    def __init__(self):
        self.servers = {}                      # key -> opis serwera (parse_beacon)
        self.sock = None
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            s.bind(("", DISCOVERY_PORT))
            s.setblocking(False)
            self.sock = s
        except OSError:
            pass                               # port zajęty / brak sieci – zostaje adres ręczny

    def poll(self, now=None):
        now = clock() if now is None else now
        for data, addr in received(self.sock, 2048) if self.sock is not None else ():
            info = parse_beacon(decode(data), addr, now)
            if info is None:
                continue
            old = self.servers.get(info["key"])
            if old is not None and now - old["seen"] < SERVER_GONE:
                info["ip"] = old["ip"]         # ten sam serwer przez inną kartę – zostajemy przy pierwszym adresie
            elif old is None and self._full(info["ip"]):
                continue                       # 0.3.0.13: serwery, które już są na liście, zostają
            self.servers[info["key"]] = info
        for key in [k for k, v in self.servers.items() if now - v["seen"] > SERVER_GONE]:
            del self.servers[key]

    def _full(self, ip):
        """Czy na liście nie ma już miejsca na nowy serwer z tego adresu."""
        return len(self.servers) >= MAX_SERVERS or sum(s["ip"] == ip for s in self.servers.values()) >= MAX_SERVERS_IP

    def list(self):
        """Najpierw serwery zgodne z wersją gry, potem po nazwie komputera i porcie (lista w menu nie skacze)."""
        return sorted(self.servers.values(), key=lambda s: (not s["ok"], s["host"] or s["ip"], s["port"], s["key"]))

    def wait(self, seconds, tick=None):
        """Zbiera beacony przez podaną liczbę sekund (przy starcie gry); tick() – wołane co ok. 0,05 s."""
        end = clock() + seconds
        while clock() < end:
            self.poll()
            if tick is not None:
                tick()
            time.sleep(0.05)
        return self.list()

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None


def choose_server(servers, preferred=""):
    """Serwer do automatycznego połączenia: ostatnio wybrany (po nazwie komputera albo IP),
    a jeśli go nie ma – pierwszy zgodny z wersją gry. None, gdy żaden nie pasuje."""
    good = [s for s in servers if s["ok"]]
    for s in good:
        if preferred and preferred in (f"{s['host']}:{s['port']}", f"{s['ip']}:{s['port']}"):
            return s
    return good[0] if good else None


def server_pref(info):
    """Jak zapamiętać wybrany serwer w ustawieniach (nazwa komputera przetrwa zmianę IP)."""
    return f"{info['host'] or info['ip']}:{info['port']}"
