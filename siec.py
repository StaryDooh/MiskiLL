"""Wyszukiwanie serwerów Miśki LL w sieci lokalnej (LAN).

Serwer co sekundę rozgłasza krótką wiadomość „beacon” na porcie DISCOVERY_PORT:
    {"t": "miski-ll", "id": losowy znacznik serwera, "port": port gry, "h": nazwa komputera, "srv": nazwa serwera,
     "map": nazwa mapy, "m": tryb, "n": liczba misiów, "v": wersja gry, "pv": wersja protokołu,
     "pw": 1, gdy serwer ma hasło}
Wysyła ją na 255.255.255.255 ORAZ na adres rozgłoszeniowy każdej karty sieciowej (np. 192.168.1.255),
bo Windows z kilkoma kartami (VirtualBox, VPN, Hyper-V) wysyła 255.255.255.255 tylko jedną z nich.

Gra słucha tych wiadomości przez cały czas (ServerFinder) i pokazuje listę na karcie wyboru serwera.
Serwery z internetu się nie rozgłaszają: gra pyta każdy adres zapamiętany albo ze wspólnej listy (spis.py) osobno (ServerProbe).
"""
import hashlib
import hmac
import re
import secrets
import socket
import struct
import sys
import threading
import time

import settings
from common import DISCOVERY_PORT, GAME_PAGE, GAME_PORT, GAME_VERSION, MAP_VERSION, MODE_SHORT, PROTOCOL_VERSION, clean_text, clock, decode, encode, quiet_udp_errors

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


def beacon_message(server_id, port, players, mode, map_name, host_name, password=False, name=""):
    return {"t": BEACON_TYPE, "id": server_id, "port": port, "h": host_name, "map": map_name, "m": mode,
            "n": players, "v": GAME_VERSION, "pv": PROTOCOL_VERSION, "pw": 1 if password else 0,
            "srv": name}


# --- hasło serwera (0.3.0.17) ----------------------------------------------
# Hasło nigdy nie leci siecią. Serwer daje grze znacznik (losowy, inny dla każdego adresu i uruchomienia serwera), a gra
# odsyła skrót policzony z hasła i znacznika. Podsłuchany skrót nie działa z innego adresu.
def password_key(password):
    """Klucz z hasła (celowo powolny: utrudnia zgadywanie z podsłuchanych pakietów); "" = bez hasła."""
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8", "replace"), b"miski-ll", 100000) if password else b""


def password_proof(key, token):
    return hmac.new(key, token.encode("utf-8", "replace"), "sha256").hexdigest()[:32]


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
        "name": settings.clean_server_name(msg.get("srv") or ""),   # "" = serwer sprzed 0.3.0.24
        "map": clean_text(msg.get("map") or "", 40) or "?",
        "mode": clean_text(msg.get("m") or "", 8),   # 0.0.6.38: bez < > (znaczniki Ursiny na liście)
        "players": max(0, min(players, 999)),
        "version": version, "pv": pv,
        "password": msg.get("pw") == 1,
        "ok": pv == PROTOCOL_VERSION,          # czy da się z nim grać
        "seen": now,
    }


NEEDS_PASSWORD = "serwer wymaga hasła"
LOCKED = " (hasło)"            # 0.5.3.0: dopisek po nazwie serwera, który wymaga hasła


def server_label(info):
    """Krótki opis serwera do menu, np. „Miodowa Dolina (hasło) – POKOJ-TATA – Leśna Polana – flagi – 5 misiów”."""
    who = info["host"] or info["ip"]
    if info["name"]:
        who = f"{info['name']}{LOCKED if info['password'] else ''} – {who}"      # nazwy mogą się powtórzyć, więc komputer zostaje widoczny
    elif info["password"]:
        who += LOCKED
    mode = MODE_SHORT.get(info["mode"], info["mode"])
    n = info["players"]
    bears = "miś" if n == 1 else ("misie" if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) else "misiów")
    text = f"{who} – {info['map']} – {mode} – {n} {bears}"
    if not info["ok"]:
        text += f"  (wersja {info['version']} – inna niż Twoja gra)"
    return text


PLAYER_IS_OLD = "Pobierz nową wersję gry:"            # po tym zdaniu karta poznaje, że to gracz ma za starą grę


def version_note(server_version):
    """Co zrobić, gdy serwer ma inną wersję niż ta gra (0.3.0.29). Drugi wiersz to adres strony z grą."""
    try:
        theirs, mine = ([int(n) for n in v.split(".")] for v in (server_version, GAME_VERSION))
    except ValueError:                         # serwer nie podał numeru
        theirs = mine = []
    if theirs > mine:
        text = f"Serwer ma nowszą wersję ({server_version}), a Twoja gra to {GAME_VERSION}. {PLAYER_IS_OLD}"
    elif theirs < mine:
        text = f"Serwer ma za starą wersję ({server_version}), a Twoja gra to {GAME_VERSION}. Właściciel serwera musi pobrać nową:"
    else:
        text = f"Serwer ma inną wersję niż Twoja gra ({GAME_VERSION}). Najnowsza jest tutaj:"
    return f"{text}\n{GAME_PAGE}"


def rejected_version(why):
    """version_note, gdy serwer odmówił z powodu wersji, inaczej "". Tak samo odpowiadają też serwery sprzed 0.3.0.29: w odmowie
    jest tylko numer, bo obcemu serwer nie wysyła więcej, niż od niego dostał (answer_stranger)."""
    found = re.match(r"Inna wersja gry(?: \(serwer ([0-9.]{1,20})\))?", str(why or ""))
    return version_note(found[1] or "") if found else ""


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
        """Najpierw serwery zgodne z wersją gry, potem po nazwie serwera, komputera i porcie (lista w menu nie skacze)."""
        return sorted(self.servers.values(), key=lambda s: (not s["ok"], s["name"], s["host"] or s["ip"], s["port"], s["key"]))

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None


def parse_address(address, port, current):
    """Adres i port wpisane w grze -> (adres, port, błąd). Pusty adres = obecny serwer (current), pusty port = domyślny;
    można też wkleić „adres:port” w pole adresu."""
    address = "".join(ch for ch in str(address) if ch.isprintable() and ch not in "<> ")
    address, colon, inline = address.partition(":")
    port = inline if colon else str(port).strip()
    if colon and not inline.isdigit():
        return "", 0, "Wpisz sam adres, np. 192.168.1.10, albo adres:port."
    number = int(port) if port.isascii() and port.isdigit() and len(port) < 6 else 0 if port else GAME_PORT
    if not 0 < number < 65536 or number == DISCOVERY_PORT:
        return "", 0, f"Port to liczba od 1 do 65535 (nie {DISCOVERY_PORT}). Zwykle {GAME_PORT}."
    return address or current, number, ""


def split_key(key):
    """„adres:port” z ustawień -> (adres, port)."""
    host, _, port = key.rpartition(":")
    return host, int(port)


def resolve_server(host, port):
    """Adres serwera jako (IP, port) albo None, gdy nazwy komputera nie da się znaleźć.

    Odpowiedzi serwera przychodzą z jego numeru IP, więc nazwę (np. „pokoj-tata”) zamieniamy
    na IP tylko raz – potem po tym numerze poznajemy, że pakiet jest od naszego serwera.
    """
    try:
        infos = socket.getaddrinfo(host, port, socket.AF_INET, socket.SOCK_DGRAM)
    except (OSError, UnicodeError):
        return None
    for info in infos:
        ip = info[4][0]
        if ip == "0.0.0.0":                    # „ten komputer” – serwer odpowie wtedy z 127.0.0.1
            ip = "127.0.0.1"
        return ip, int(info[4][1])
    return None


class AddressSearch:
    """Zamienia adres serwera na numer IP (0.3.0.29). Numer ma od razu, a nazwy szuka w osobnym wątku, co RETRY sekund, aż
    znajdzie: system potrafi szukać jej kilka sekund i obraz gry by stanął.

    addr: (IP, port), gdy już znany, inaczej None. failed: szukanie choć raz się nie udało."""
    RETRY = 3.0

    def __init__(self, host, port):
        self.host, self.port = host, port
        self.addr, self.failed = None, False
        self.stop = threading.Event()
        try:
            socket.inet_pton(socket.AF_INET, host)
        except (OSError, UnicodeError, ValueError):
            threading.Thread(target=self._search, daemon=True).start()
        else:
            self.addr = resolve_server(host, port)      # numer IP: bez pytania sieci

    def _search(self):
        while not self.stop.is_set():
            self.addr = resolve_server(self.host, self.port)
            if self.addr is not None:
                return
            self.failed = True
            self.stop.wait(self.RETRY)

    def close(self):
        self.stop.set()


class ServerProbe:
    """Pyta serwer pod znanym adresem, czy działa i czy hasło pasuje (0.3.0.18). Do gry nie wchodzi: wita się tak, jakby nie
    miała jego mapy, więc serwer po sprawdzeniu hasła podaje tylko jej nazwę. Działa też z serwerem 0.3.0.17.

    state: "wait" (jeszcze nie wiadomo), "ok", "password" (działa, ale hasło nie pasuje), "refused" (działa, ale nie wpuści),
    "off" (nie odpowiada). text: opis dla gracza. name: nazwa serwera, "" = jeszcze nieznana albo serwer sprzed 0.3.0.24.
    locked: serwer ma hasło (0.5.3.0). Dlatego pierwsze pytanie idzie bez hasła, a hasło dopiero wtedy, gdy serwer o nie prosi."""
    RETRY = 0.5                                # pakiety giną, więc pytanie powtarzamy co tyle sekund...
    PATIENCE = 3.0                             # ...aż do tylu sekund bez rozstrzygnięcia
    FIND_NAME = 10.0                           # tyle najwyżej czekamy na zamianę nazwy na numer IP

    def __init__(self, host, port, password="", protocol=PROTOCOL_VERSION):
        """protocol: udaje grę z takim protokołem (0.4.0.0: czy po aktualizacji gry serwer dalej ją wpuści)."""
        self.protocol = protocol
        self.host, self.port, self.key_name = host, port, f"{host}:{port}"
        self.state, self.text, self.name = "wait", "", ""
        self.addr = None                       # (IP, port), gdy już znany
        self.key, self.token = b"", ""
        self.locked = self.asked = False       # asked: w tym sprawdzaniu serwer poprosił o hasło
        self.busy, self.ready = True, False
        self.started, self.next_send = clock(), 0.0
        self.sid = secrets.token_hex(8)
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setblocking(False)
        quiet_udp_errors(self.sock)
        # szukanie nazwy i klucz z hasła potrafią potrwać – w tle, żeby obraz nie stawał
        threading.Thread(target=self._prepare, args=(password,), daemon=True).start()

    def _prepare(self, password):
        self.key = password_key(password)
        self.addr = resolve_server(self.host, self.port)
        self.ready = True

    @property
    def available(self):
        return self.state in ("ok", "password")

    def again(self):
        """Sprawdza jeszcze raz; do odpowiedzi zostaje poprzedni wynik."""
        if self.busy:
            return
        for _packet in received(self.sock, 4096):
            pass                               # spóźnione odpowiedzi na poprzednie pytanie już się nie liczą
        self.busy, self.started, self.next_send, self.asked = True, clock(), 0.0, False
        if self.addr is None:
            self.ready = False
            threading.Thread(target=self._find_again, daemon=True).start()

    def _find_again(self):
        self.addr = resolve_server(self.host, self.port)
        self.ready = True

    def _done(self, state, text):
        self.state, self.text, self.busy = state, text, False
        if self.available:
            self.locked = self.asked

    def poll(self, now=None):
        """Wołać co klatkę, dopóki wynik jest potrzebny."""
        if not self.busy or self.sock is None:
            return
        now = clock() if now is None else now
        if not self.ready:
            if now - self.started > self.FIND_NAME:
                self._done("off", "nie mogę znaleźć tego adresu")
            return
        if self.addr is None:
            self._done("off", "nie mogę znaleźć tego adresu")
            return
        if self.next_send == 0.0:
            self.started = now                 # czas liczymy od pierwszego pytania, a nie od szukania nazwy
        for data, addr in received(self.sock, 4096):
            msg = decode(data) if addr == self.addr else None
            if isinstance(msg, dict):
                self._answer(msg)
            if not self.busy:
                return
        if now - self.started > self.PATIENCE:
            self._done("off", "nie odpowiada")
        elif now >= self.next_send:
            self.next_send = now + self.RETRY
            hello = {"t": "hello", "v": self.protocol, "name": "", "map": "", "mf": MAP_VERSION, "sid": self.sid}
            if self.token:
                hello["k"] = self.token
                if self.key and self.asked:
                    hello["pw"] = password_proof(self.key, self.token)
            try:
                self.sock.sendto(encode(hello), self.addr)
            except OSError:
                pass                           # np. brak sieci – za chwilę „nie odpowiada”

    def _answer(self, msg):
        t = msg.get("t")
        if t == "map" or "srv" in msg:
            self.name = settings.clean_server_name(msg.get("srv") or "")
        if t == "token":
            token = str(msg.get("k") or "")[:64]
            if token != self.token:
                self.token, self.next_send = token, 0.001   # od razu pytamy jeszcze raz, już ze znacznikiem
        elif t == "map":
            self._done("ok", clean_text(msg.get("name") or "", 40) or "działa")
        elif t == "reject" and msg.get("pw"):
            asked, self.asked = self.asked, True
            if msg["pw"] == "ask" and self.key:
                if not asked:
                    self.next_send = 0.001     # od razu odpowiadamy hasłem; powtórzoną prośbę pomijamy
                return
            if msg["pw"] == "ask":
                # hasła nie było albo wcześniejsze okazało się złe
                self._done("password", self.text if self.state == "password" else NEEDS_PASSWORD)
                return
            seconds = msg.get("s")
            self._done("password", "złe hasło" if msg["pw"] != "wait" else
                       f"za dużo złych haseł, poczekaj {seconds if isinstance(seconds, int) else 30} s")
            if msg["pw"] == "wrong":
                self.key = b""                 # tego hasła już nie wysyłamy, żeby serwer nie liczył kolejnych prób
        elif t == "reject" and msg.get("full"):
            self._done("ok", "za dużo wejść, spróbuj za chwilę" if msg.get("wait") else "serwer jest teraz pełny")
        elif t == "reject":
            self._done("refused", clean_text(msg.get("why") or "serwer odmawia", 90))

    def close(self):
        if self.sock is not None:
            self.sock.close()
            self.sock = None
        self.busy = False
