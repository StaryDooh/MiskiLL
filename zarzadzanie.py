"""Zdalne zarządzanie serwerem gry (0.3.0.21): ustawienia, restart i mapy serwera na VPS, z okna serwera w domu.

Serwer w konsoli (server.py --konsola), który ma w serwer.cfg admin_login i admin_haslo, słucha na porcie TCP o tym samym
numerze co gra (gra używa UDP). Bez nich port TCP jest zamknięty. Połączenie:

1. TLS 1.3 szyfruje wszystko, z certyfikatem jednorazowym (certyfikat.py).
2. Serwer wysyła sól i losową liczbę. Program administratora odsyła login i dowód, że zna hasło: HMAC z klucza scrypt(hasło, sól).
   Samo hasło nigdy nie idzie przez sieć. Do dowodu wchodzi skrót certyfikatu, więc ktoś, kto podstawi się w środku
   ze swoim certyfikatem, nie może przekazać dowodu prawdziwemu serwerowi.
3. Serwer odsyła swój dowód. Dopiero wtedy program administratora wie, że to jego serwer, i wysyła polecenie.

Jedno połączenie = jedno polecenie. Każda wiadomość to 4 bajty długości i JSON.
"""
import collections
import functools
import hashlib
import hmac
import ipaddress
import json
import math
import os
import re
import secrets
import shutil
import socket
import ssl
import struct
import threading
import time

import certyfikat
import mapa
import settings
from common import GAME_VERSION, MODE_NAMES, GameMap, parse_json, write_file
from serwer_cfg import ADMIN_PASSWORD_MIN, BY_NAME, SETTINGS, ServerConfig, random_name, vip_problem

ADMIN_VERSION = 1
HELLO_LIMIT = 4096              # najdłuższa wiadomość od kogoś, kto jeszcze nie podał hasła
MESSAGE_LIMIT = 2 * 1024 * 1024
CFG_LIMIT = 64 * 1024           # znaków w serwer.cfg
COMMAND_LIMIT = 200             # znaków w komendzie
MAP_LIMIT = 512 * 1024          # znaków w pliku mapy (największa mapa z gry ma ok. 40 tys.)
MAPS_MAX = 200                  # tyle własnych map mieści serwer
LOGIN_TIME = 5.0                # tyle sekund na zalogowanie (zwykle trwa ułamek sekundy)...
COMMAND_TIME = 60.0             # ...i tyle na polecenie
# 0.5.5.0: ile połączeń może naraz czekać na zalogowanie, wszystkich i z jednego adresu IP. Gdy brakuje miejsca, nowe zajmuje miejsce
# najstarszego milczącego, więc obcy nie zamkną drogi administratorowi. Zalogowani się tu nie liczą.
WAITING, PER_ADDRESS = 64, 3
# przerwa po złym haśle z tego samego adresu IP (życzenie autora): po 1. i 2. 30 s, po 3., 4. i 5. 5 minut, po każdym następnym doba
LOGIN_PAUSES = (30, 30, 300, 300, 300, 86400)
WRONG_MEMORY = 10_000           # tyle adresów ze złymi hasłami pamięta serwer
# tych ustawień nie da się zmienić zdalnie: pomyłka odcięłaby administratora od serwera
PROTECTED = ("port", "adres", "admin_login", "admin_haslo")
HIDDEN_PASSWORD = "(ukryte)"    # krótsze niż ADMIN_PASSWORD_MIN, więc wpisane do pliku przez pomyłkę niczego nie otworzy


class AdminError(Exception):
    """Błąd z gotowym opisem dla administratora."""


class LoginError(AdminError):
    """Serwer nie przyjął loginu i hasła. Nie ponawiać samemu: każda zła próba wydłuża przerwę."""


# --- blokady adresów IP: wspólne dla serwera i obu okien (0.4.0.8) ------------------
BAN_TIMES = {"Na stałe": "0", "15 minut": "15m", "1 godzina": "1h", "1 dzień": "1d", "7 dni": "7d", "30 dni": "30d"}    # do wyboru w oknach
BAN_UNITS = {"m": 60, "min": 60, "h": 3600, "g": 3600, "godz": 3600, "d": 86400, "dni": 86400}
BAN_DAYS_MAX = 3650


def ban_seconds(text):
    """Czas blokady z komendy: „30m”, „2h”, „7d” -> sekundy, „0” = na stałe (0). None = to nie jest czas, ValueError = za długi."""
    if text == "0":
        return 0
    match = re.fullmatch(r"([0-9]+)([a-z]+)", text.casefold())
    if not match or match[2] not in BAN_UNITS:
        return None
    if len(match[1]) > 9 or int(match[1]) * BAN_UNITS[match[2]] > BAN_DAYS_MAX * 86400:
        raise ValueError(f"Najdłuższa blokada na czas to {BAN_DAYS_MAX}d. Na stałe: bez czasu.")
    return int(match[1]) * BAN_UNITS[match[2]]


def ban_time_text(seconds):
    """Czas po polsku, w górę do pełnej minuty (od dwóch dni do pełnej godziny): „45 min”, „2 godz. 30 min”, „7 dni”."""
    minutes = max(1, math.ceil(seconds / 60))
    if minutes < 60:
        return f"{minutes} min"
    if minutes < 48 * 60:
        hours, rest, unit = *divmod(minutes, 60), "min"
        text = f"{hours} godz."
    else:
        days, rest = divmod(math.ceil(minutes / 60), 24)
        text, unit = f"{days} dni", "godz."
    return text + (f" {rest} {unit}" if rest else "")


def pause_text(seconds):
    """Przerwa po złym haśle: „23 s”, „5 min”, „24 godz.”."""
    return f"{math.ceil(seconds)} s" if seconds <= 60 else ban_time_text(seconds)


def parse_ip(text):
    """Adres IP („192.168.1.23”) albo cała grupa („192.168.1.0/24”, „192.168.1.*”) wpisana przez admina.
    Zwraca ipaddress.ip_network albo None, gdy to nie jest poprawny adres."""
    text = str(text).strip()
    parts = text.split(".")
    if len(parts) == 4 and parts[3] == "*":         # 192.168.1.* = 192.168.1.0/24, 192.168.*.* = 192.168.0.0/16
        stars = 2 if parts[2] == "*" else 1
        text = ".".join(parts[:4 - stars] + ["0"] * stars) + f"/{32 - 8 * stars}"
    try:
        net = ipaddress.ip_network(text, strict=False)
    except ValueError:
        return None
    if isinstance(net, ipaddress.IPv6Network) and net.prefixlen == 128 and net.network_address.ipv4_mapped:
        net = ipaddress.ip_network(str(net.network_address.ipv4_mapped))
    return net


def ip_label(net):
    """Jak pokazać adres z listy: pojedynczy adres bez „/32”, grupę z maską."""
    return str(net.network_address) if net.num_addresses == 1 else str(net)


def ip_count(net):
    """Dopisek do grupy: „ (grupa 256 adresów)”; przy jednym adresie pusty."""
    return f" (grupa adresów: {net.num_addresses})" if net.num_addresses > 1 else ""


def ip_group(ip):
    """Grupa 256 adresów wokół tego adresu („203.0.113.0/24”) albo "", gdy to nie jest jeden adres IPv4."""
    net = parse_ip(ip)
    return str(net.supernet(new_prefix=24)) if net is not None and net.version == 4 and net.num_addresses == 1 else ""


def ban_about(entry):
    """Drobny opis wpisu z listy blokad w oknach: czyj to adres, od kiedy i do kiedy (czas tego komputera)."""
    net, end = parse_ip(entry["ip"]), entry.get("do")
    first = "grupa adresów" if net is not None and net.num_addresses > 1 else "adres IP"
    about = ", ".join(x for x in (first, f"gracz „{entry['nick']}”" if entry["nick"] else "", entry["data"]) if x)
    return about + "\n" + (time.strftime("do %d.%m.%Y, %H:%M", time.localtime(end)) if end else "na stałe")


# --- wiadomości ----------------------------------------------------------------
def send_message(sock, msg):
    data = json.dumps(msg, ensure_ascii=False).encode("utf-8")
    sock.sendall(struct.pack(">I", len(data)) + data)


def _receive(sock, size):
    data = bytearray()
    while len(data) < size:
        part = sock.recv(min(65536, size - len(data)))
        if not part:
            raise ConnectionError("połączenie przerwane")
        data += part
    return bytes(data)


def receive_message(sock, limit):
    """Słownik z sieci. Zła wiadomość = ValueError, zerwane połączenie = OSError."""
    size = struct.unpack(">I", _receive(sock, 4))[0]
    if size > limit:
        raise ValueError("za długa wiadomość")
    msg = parse_json(_receive(sock, size).decode("utf-8"))
    if not isinstance(msg, dict):
        raise ValueError("to nie jest wiadomość")
    return msg


@functools.lru_cache(maxsize=8)
def login_key(password, salt):
    """Klucz z hasła. Celowo wolny (ok. 0,1 s i 32 MB pamięci), żeby zgadywanie haseł było drogie."""
    return hashlib.scrypt(settings.clean_password(password).encode("utf-8"), salt=salt, n=2 ** 15, r=8, p=1,
                          maxmem=64 * 1024 * 1024, dklen=32)


def login_proof(key, side, login, salt, server_nonce, client_nonce, certificate):
    """Dowód znajomości hasła. side: „gosc” albo „serwer”, żeby dowodu jednej strony nie dało się odesłać jako drugiej."""
    text = json.dumps([side, ADMIN_VERSION, login, salt.hex(), server_nonce.hex(), client_nonce.hex(), certificate.hex()])
    return hmac.new(key, text.encode("utf-8"), hashlib.sha256).hexdigest()


# --- program administratora ------------------------------------------------------
def call(host, port, login, password, command, **data):
    """Wykonuje jedno polecenie na serwerze i zwraca odpowiedź (słownik). Każde niepowodzenie = AdminError."""
    # certyfikatu nie sprawdza żaden urząd; serwer potwierdza swój dowód hasła, związany z tym certyfikatem (login_proof)
    login = settings.clean_password(login)
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname, context.verify_mode = False, ssl.CERT_NONE
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    try:
        raw = socket.create_connection((host, port), timeout=8)
    except (OSError, UnicodeError) as exc:
        raise AdminError(f"Nie da się połączyć z {host}, port TCP {port} ({exc}). Sprawdź adres i port, admin_login i admin_haslo "
                         "w serwer.cfg na serwerze oraz czy zapora przepuszcza ten port także dla TCP.") from None
    try:
        with raw, context.wrap_socket(raw, server_hostname=None) as sock:
            certificate = hashlib.sha256(sock.getpeercert(True)).digest()
            hello = receive_message(sock, HELLO_LIMIT)
            if hello.get("t") != "miski-admin":
                raise AdminError("Pod tym adresem nie ma serwera Miśki LL.")
            if hello.get("v") != ADMIN_VERSION:
                raise AdminError(f"Serwer ma inną wersję zarządzania (gra {hello.get('gra')}). Zainstaluj tę samą wersję gry i serwera.")
            salt, server_nonce, client_nonce = bytes.fromhex(hello["sol"]), bytes.fromhex(hello["liczba"]), secrets.token_bytes(32)
            key = login_key(password, salt)
            args = login, salt, server_nonce, client_nonce, certificate
            send_message(sock, {"login": login, "liczba": client_nonce.hex(), "dowod": login_proof(key, "gosc", *args)})
            answer = receive_message(sock, HELLO_LIMIT)
            if "blad" in answer:
                raise LoginError(str(answer["blad"]))
            if not hmac.compare_digest(str(answer.get("dowod")).encode("utf-8"), login_proof(key, "serwer", *args).encode("utf-8")):
                raise AdminError("Ten serwer nie zna hasła administratora, więc to nie jest Twój serwer. Niczego nie wysłano.")
            sock.settimeout(COMMAND_TIME)
            send_message(sock, {**data, "polecenie": command})
            answer = receive_message(sock, MESSAGE_LIMIT)
    except (OSError, ValueError, KeyError, TypeError) as exc:      # ssl.SSLError to też OSError
        raise AdminError(f"Serwer przerwał połączenie ({exc}). Spróbuj jeszcze raz za chwilę. Serwer w wersji do 0.5.4.1 robi tak przez 15 minut "
                         "po 5 złych hasłach.") from None
    if "blad" in answer:
        raise AdminError(str(answer["blad"]))
    return answer


# --- serwer ------------------------------------------------------------------------
def login_problem(login, password):
    """Dlaczego zdalne zarządzanie jest wyłączone; "" = działa, None = nikt go nie włączał."""
    if not login and not password:
        return None
    if not login or not password:
        return "trzeba ustawić i admin_login, i admin_haslo"
    if len(password) < ADMIN_PASSWORD_MIN:
        return f"admin_haslo jest za krótkie (najmniej {ADMIN_PASSWORD_MIN} znaków)"
    return ""


def login_pause(wrong):
    """Ile sekund przerwy po tylu złych hasłach z rzędu."""
    return LOGIN_PAUSES[min(wrong, len(LOGIN_PAUSES)) - 1]


class Guest:
    """Połączenie, które jeszcze się nie zalogowało."""

    def __init__(self, ip, sock):
        self.ip, self.sock = ip, sock
        self.talks = False                          # dokończył powitanie TLS, więc to raczej nie zajmowanie miejsca
        self.gone = False                           # ustąpił miejsca

    def cut(self):
        self.gone = True
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass


class AdminServer:
    """Przyjmuje administratora na porcie TCP. execute(polecenie, dane, kto) -> odpowiedź; AdminError = opis błędu."""

    def __init__(self, port, address, login, password, execute, log):
        self.login, self.execute, self.log = login, execute, log
        self.context, self.certificate = certyfikat.server_context()
        self.salt = secrets.token_bytes(16)
        self.key = login_key(password, self.salt)
        self.lock = threading.Lock()                # strzeże wrong, guests i friends
        self.wrong = {}                             # IP -> [ile złych haseł z rzędu, do kiedy przerwa]
        self.guests = []                            # Guest: połączenia przed zalogowaniem, od najstarszego
        self.friends = set()                        # adresy IP, z których administrator już się logował: ustępują miejsca na końcu
        self.closed = False
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):       # Windows
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
            else:                                            # Linux: port od razu wolny po restarcie usługi
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.sock.bind((address or "0.0.0.0", port))
            self.sock.listen(128)
        except OSError:
            self.sock.close()
            raise
        threading.Thread(target=self._accept, daemon=True).start()

    def close(self):
        self.closed = True
        self.sock.close()

    def _accept(self):
        while not self.closed:
            try:
                raw, addr = self.sock.accept()
            except OSError:
                time.sleep(0.2)                     # np. chwilowy brak wolnych gniazd
                continue
            ip = addr[0]
            guest = Guest(ip, raw)
            with self.lock:
                self._make_room(ip)
                self.guests.append(guest)
            try:
                threading.Thread(target=self._serve, args=(raw, guest), daemon=True).start()
            except RuntimeError:                    # system nie daje więcej wątków: przepada to jedno połączenie
                raw.close()
                self._leave(guest)

    def _make_room(self, ip):
        """Miejsce dla nowego połączenia. Ustępuje ktoś z adresu, który trzyma ich najwięcej, najpierw ten, kto w ogóle się nie odzywa,
        potem najstarszy. Administrator ma jedno połączenie i od razu się loguje, więc wypada z kolejki ostatni."""
        same = [g for g in self.guests if g.ip == ip]
        if len(same) >= PER_ADDRESS:
            victims = same
        elif len(self.guests) >= WAITING:
            victims = self.guests
        else:
            return
        count = collections.Counter(g.ip for g in self.guests)
        victim = min(victims, key=lambda g: (g.ip in self.friends, -count[g.ip], g.talks))      # min bierze najstarsze z równych
        self.guests.remove(victim)
        victim.cut()

    def _leave(self, guest):
        with self.lock:
            if guest in self.guests:
                self.guests.remove(guest)

    def _pause_left(self, ip):
        """Ile sekund ten adres musi jeszcze poczekać po złym haśle; 0 = może się logować."""
        entry = self.wrong.get(ip)
        return max(0.0, entry[1] - time.monotonic()) if entry else 0.0

    def _count_wrong(self, ip):
        """Kolejne złe hasło z tego adresu. Zwraca, ile sekund trwa przerwa."""
        entry = self.wrong.pop(ip, [0, 0.0])         # pop: ostatnio używane są na końcu
        if len(self.wrong) >= WRONG_MEMORY:
            del self.wrong[next(iter(self.wrong))]
        pause = login_pause(entry[0] + 1)
        self.wrong[ip] = [entry[0] + 1, time.monotonic() + pause]
        return pause

    def _serve(self, raw, guest):
        sock, watchdog, ip = raw, None, guest.ip
        try:
            raw.settimeout(LOGIN_TIME)
            guest.sock = sock = self.context.wrap_socket(raw, server_side=True, do_handshake_on_connect=False)
            if guest.gone:                          # ustąpił miejsca, zanim ten wątek ruszył
                return
            watchdog = self._watchdog(sock, LOGIN_TIME)
            sock.do_handshake()
            guest.talks = True
            if self._check_login(sock, ip):
                self._leave(guest)                  # zalogowany nie zajmuje już miejsca w kolejce
                watchdog.cancel()
                watchdog = self._watchdog(sock, COMMAND_TIME)
                sock.settimeout(COMMAND_TIME)
                send_message(sock, self._answer(receive_message(sock, MESSAGE_LIMIT), ip))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            pass                                    # skaner portów, zerwane połączenie, zepsuta wiadomość
        finally:
            if watchdog is not None:
                watchdog.cancel()
            sock.close()
            self._leave(guest)

    @staticmethod
    def _watchdog(sock, seconds):
        """Zrywa połączenie po tylu sekundach, także gdy ktoś celowo wysyła po jednym bajcie."""
        def cut():
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
        timer = threading.Timer(seconds, cut)
        timer.daemon = True
        timer.start()
        return timer

    def _check_login(self, sock, ip):
        nonce = secrets.token_bytes(32)
        send_message(sock, {"t": "miski-admin", "v": ADMIN_VERSION, "gra": GAME_VERSION, "sol": self.salt.hex(), "liczba": nonce.hex()})
        msg = receive_message(sock, HELLO_LIMIT)
        args = self.login, self.salt, nonce, bytes.fromhex(msg["liczba"]), self.certificate
        good = hmac.compare_digest(str(msg.get("dowod")).encode("utf-8"), login_proof(self.key, "gosc", *args).encode("utf-8"))
        text = ""
        with self.lock:
            left = self._pause_left(ip)
            if left:                                # w czasie przerwy nie przyjmujemy nawet dobrego hasła i nie mówimy, czy było dobre
                text = f"Po złym haśle trzeba poczekać. Następna próba za {pause_text(left)}."
            elif good:
                self.wrong.pop(ip, None)
                self.friends.add(ip)
            else:
                pause = pause_text(self._count_wrong(ip))
                text = f"Zły login albo hasło administratora. Następna próba za {pause}."
                self.log(f"Zarządzanie: nieudane logowanie z {ip}, złych prób z rzędu: {self.wrong[ip][0]}, przerwa {pause}")
        if text:
            send_message(sock, {"blad": text.replace("..", ".")})
            return False
        send_message(sock, {"dowod": login_proof(self.key, "serwer", *args)})
        return True

    def _answer(self, msg, ip):
        try:
            return self.execute(msg.get("polecenie"), msg, ip)
        except AdminError as exc:
            return {"blad": str(exc)}
        except Exception as exc:                    # noqa: BLE001 – błąd w poleceniu nie może zostawić administratora bez odpowiedzi
            self.log(f"Zarządzanie: błąd w poleceniu „{str(msg.get('polecenie'))[:20]}”: {exc!r}")
            return {"blad": f"Błąd na serwerze: {exc}"}


def hide_admin_password(text):
    """serwer.cfg bez hasła administratora – także w linii wyłączonej komentarzem."""
    return re.sub(r"(?im)^([^\S\n]*(?:(?://|#|;)[^\S\n]*)*admin_haslo)(?=[\s\"=]).*$", rf'\1 "{HIDDEN_PASSWORD}"', text)


class Commands:
    """Polecenia administratora. host (server.RemoteHost) daje: config_path, game, lock, log(tekst), restarting,
    restart() -> za ile sekund, command(linia) -> odpowiedź na komendę konsoli, started (kiedy ruszyła ta gra), vote_problems(mapy_losowane) -> ostrzeżenia."""

    def __init__(self, host):
        self.host = host
        self.busy = threading.Lock()                # polecenia wykonują się po kolei
        self.known = {"stan": self.status, "ustawienia": self.get_cfg, "wgraj_ustawienia": self.put_cfg, "mapy": self.maps,
                      "wgraj_mape": self.put_map, "usun_mape": self.delete_map, "przywroc_mapy": self.restore_maps,
                      "restart": self.restart, "gracze": self.players, "komenda": self.console}

    def __call__(self, command, data, who):
        work = self.known.get(command) if isinstance(command, str) else None
        if work is None:
            raise AdminError("Serwer nie zna tego polecenia. Zainstaluj na nim nowszą wersję.")
        with self.busy:
            return work(data, who)

    def _log(self, who, text):
        self.host.log(f"Administrator ({who}): {text}")

    @staticmethod
    def _text(data, name, limit):
        text = data.get(name)
        if not isinstance(text, str):
            raise AdminError("Zepsute polecenie.")
        if len(text) > limit:
            raise AdminError(f"Plik jest za duży (najwyżej {limit // 1024} KB).")
        return text

    def _not_restarting(self):
        if self.host.restarting:
            raise AdminError("Serwer właśnie uruchamia się ponownie. Spróbuj za chwilę.")

    # --- stan i restart ----------------------------------------------------
    def status(self, _data, _who):
        with self.host.lock:
            game = self.host.game
            people = len(game.humans())
            return {"wersja": GAME_VERSION, "mapa": game.map.name, "tryb": MODE_NAMES[game.mode], "ludzie": people,
                    "boty": len(game.players) - people, "start": self.host.started, "restart": self.host.restarting}

    def restart(self, _data, who):
        self._not_restarting()
        delay = self.host.restart()
        self._log(who, "restart serwera")
        return {"za": delay}

    # --- gracze i komendy (0.3.0.25) ------------------------------------------
    def players(self, _data, who):
        """Lista graczy i blokad. „ja” = gracz ma ten sam adres IP co administrator, np. gra w tym samym domu.
        „czas” = ten serwer umie blokować na czas (0.4.0.8), „wyszli” i „wyciszeni” – od 0.5.5.0."""
        with self.host.lock:
            game = self.host.game
            people = [{"nr": p.id, "nick": p.name, "ip": p.addr[0], "fragi": p.score, "zgony": p.deaths, "ja": p.addr[0] == who, "vip": p.vip,
                       "cisza": game.mutes.holds(p)}
                      for p in game.humans()]
            nicks, ips = list(game.banned.names), [dict(entry) for entry in game.banned_ips.entries]
            left = [{**entry, "ja": entry["ip"] == who} for entry in game.left.recent()]
            muted = [{"nick": m.nick, "ip": m.ip} for m in game.mutes.active()]
        return {"stan": self.status(None, who), "gracze": people, "nicki": nicks, "ip": ips, "czas": 1, "wyszli": left, "wyciszeni": muted}

    def console(self, data, who):
        """Komenda taka jak w konsoli serwera (kick, ban, map…)."""
        line = "".join(ch for ch in self._text(data, "linia", 1024) if ch.isprintable()).strip()[:COMMAND_LIMIT]
        if not line:
            raise AdminError("Wpisz komendę, np. status. Listę komend pokazuje help.")
        self._log(who, f"komenda „{line}”")
        before = self._blocked(who)
        answer = self.host.command(line)
        if self._blocked(who) and not before:
            answer += "\nUWAGA: ta blokada obejmuje też Twój adres IP, więc nie wejdziesz do gry. Zdjąć możesz ją w zakładce „Blokady” albo komendą unban."
        return {"odpowiedz": answer}

    def _blocked(self, who):
        with self.host.lock:
            return self.host.game is not None and who in self.host.game.banned_ips

    # --- serwer.cfg ----------------------------------------------------------
    def get_cfg(self, _data, _who):
        config = ServerConfig(self.host.config_path)
        config.load()                               # plik mógł zniknąć
        return {"tekst": hide_admin_password("\n".join(config._read()[0]))}

    def put_cfg(self, data, who):
        """Podmienia serwer.cfg. Ustawienia PROTECTED i te, których w nowym pliku nie ma, zostają takie, jakie były."""
        self._not_restarting()
        text = self._text(data, "tekst", CFG_LIMIT).lstrip("\ufeff").replace("\r\n", "\n")
        path = self.host.config_path
        old = ServerConfig(path)
        before = old.load()
        draft = path + ".nowy"
        try:
            shutil.copy2(path, draft)               # z tymi samymi uprawnieniami: w pliku są hasła
            write_file(draft, text.encode("utf-8"))
            new = ServerConfig(draft)
            found = new._parse(new._read()[0])
            if not found:
                raise AdminError("W tym pliku nie ma żadnego ustawienia serwera. Nic nie zmieniono.")
            new.warnings = []
            values = new.read()
            kept = {s.name: before[s.name] for s in SETTINGS if s.name in PROTECTED or s.name not in found}
            if not kept.get("nazwa", values["nazwa"]):      # pusta nazwa = losowa, od razu w pliku
                kept["nazwa"] = random_name()
            if not new.save(kept):
                raise AdminError("Nie udało się zapisać pliku na serwerze (brak miejsca albo uprawnień). Nic nie zmieniono.")
            with open(draft, "rb") as f:
                content = f.read()
            shutil.copy2(path, path + ".poprzedni")
            write_file(path, content)
        except OSError as exc:
            raise AdminError(f"Nie udało się zapisać pliku na serwerze: {exc}") from None
        finally:
            if os.path.exists(draft):
                os.remove(draft)
        values.update(kept)
        changes = []
        for s in SETTINGS:
            if values[s.name] != before[s.name]:
                changes.append(f"{s.name}: " + (("ustawione nowe" if values[s.name] else "usunięte") if s.name in ("haslo", "haslo_vip") else
                                                f"{s.to_text(before[s.name]) or 'puste'} → {s.to_text(values[s.name]) or 'puste'}"))
        self._log(who, "nowy serwer.cfg (" + ("; ".join(changes) or "bez zmian w ustawieniach") + ")")
        # port i adres zostają stare, więc uwagi do nich nic by nie wniosły
        warnings = [w.replace(os.path.basename(draft), "serwer.cfg", 1) for w in new.warnings
                    if not any(f": {name} „" in w for name in PROTECTED)]
        return {"zmiany": changes, "uwagi": warnings + self._cfg_problems(values)}

    def _cfg_problems(self, values):
        out = []
        key = mapa.canonical_key(values["mapa"])
        path = mapa.find_map(key) if key else ""
        if key is None:
            out.append(f"Na serwerze nie ma mapy „{values['mapa']}”. Wgraj ją, bo inaczej serwer wystartuje z inną mapą.")
        elif values["tryb"] not in mapa.modes_of(path):
            out.append(f"Na mapie „{values['mapa']}” nie da się grać w trybie „{MODE_NAMES[values['tryb']].lower()}”, "
                       "więc serwer wystartuje z inną mapą.")
        out += self.host.vote_problems(values["mapy_losowane"])
        problem = vip_problem(values["haslo_vip"], values["haslo"])
        if problem:
            out.append(f"Wejście VIP nie będzie działać: {problem}.")
        if not values["haslo"]:
            out.append("Serwer jest bez hasła do gry (haslo): może wejść każdy, kto zna adres.")
        return out

    # --- mapy --------------------------------------------------------------
    def maps(self, _data=None, _who=None):
        entries = [{"klucz": mapa.map_key(path), "nazwa": name, "tryby": [MODE_NAMES[m] for m in modes], "z_gry": mapa.is_builtin(path)}
                   for path, name, _sha, modes in mapa.map_entries()]
        return {"mapy": entries, "ukryte": sorted(mapa.hidden_maps)}

    def _maps_changed(self):
        with self.host.lock:
            self.host.game.load_maps()              # następne głosowanie zna już nową listę

    def put_map(self, data, who):
        text = self._text(data, "tekst", MAP_LIMIT)
        stem = os.path.splitext(re.split(r"[/\\]", self._text(data, "nazwa", 500))[-1])[0]
        name = mapa.slug(stem)[:80]
        if re.fullmatch(r"con|prn|aux|nul|com\d|lpt\d", name):      # takiego pliku nie da się zapisać w Windows
            name = "mapa_" + name
        try:
            game_map = GameMap.from_dict(parse_json(text.lstrip("\ufeff")))
        except ValueError as exc:
            raise AdminError(f"To nie jest dobra mapa: {exc}") from None
        if not mapa.playable_modes(game_map):
            problems = [p for m in game_map.modes for p in mapa.problems(game_map, m)]
            raise AdminError("Na tej mapie nie da się grać: " + ("; ".join(dict.fromkeys(problems)) or "nie ma zaznaczonego trybu gry"))
        path = os.path.join(mapa.user_maps_dir(), name + ".json")
        replaced = os.path.exists(path)
        if not replaced and len(list(mapa._map_files([mapa.user_maps_dir()]))) >= MAPS_MAX:
            raise AdminError(f"Na serwerze jest już {MAPS_MAX} własnych map. Usuń którąś.")
        try:
            mapa.save_file(game_map, path)
        except OSError as exc:
            raise AdminError(f"Nie udało się zapisać mapy na serwerze: {exc}") from None
        key = mapa.map_key(path)
        self._maps_changed()
        self._log(who, f"{'podmieniona' if replaced else 'nowa'} mapa {key}")
        chosen = ServerConfig(self.host.config_path).load()["mapy_losowane"]
        note = f"Dopisz „{key}” do mapy_losowane, żeby była w głosowaniu." if chosen and key not in chosen else ""
        return {"klucz": key, "nazwa": game_map.name, "podmieniona": replaced, "uwaga": note}

    def delete_map(self, data, who):
        key = self._text(data, "klucz", 500)
        entries = mapa.map_entries()
        path = next((p for p, *_ in entries if mapa.map_key(p) == key), None)      # tylko mapa z listy, nigdy dowolny plik
        if path is None:
            raise AdminError(f"Na serwerze nie ma mapy „{key}”.")
        if not any(modes for p, _name, _sha, modes in entries if p != path):
            raise AdminError("To ostatnia mapa na serwerze. Najpierw wgraj inną.")
        try:
            if mapa.is_builtin(path):
                # pliki programu są tylko do odczytu, a aktualizacja by je przywróciła, więc serwer po prostu ich nie używa
                mapa.save_hidden(mapa.hidden_maps | {key})
            else:
                os.remove(path)
        except OSError as exc:
            raise AdminError(f"Nie udało się usunąć mapy: {exc}") from None
        self._maps_changed()
        self._log(who, f"usunięta mapa {key}")
        return {}

    def restore_maps(self, _data, who):
        try:
            mapa.save_hidden(set())
        except OSError as exc:
            raise AdminError(f"Nie udało się przywrócić map: {exc}") from None
        self._maps_changed()
        self._log(who, "przywrócone mapy z gry")
        return {}


def start(cfg, host):
    """Włącza zdalne zarządzanie według serwer.cfg. Zwraca AdminServer albo None; serwer gry działa w obu przypadkach."""
    problem = login_problem(cfg["admin_login"], cfg["admin_haslo"])
    if problem is None:
        return None
    if problem:
        host.log(f"UWAGA – zdalne zarządzanie jest wyłączone: {problem}.")
        return None
    try:
        admin = AdminServer(cfg["port"], cfg["adres"], cfg["admin_login"], cfg["admin_haslo"], Commands(host), host.log)
    except (OSError, ValueError) as exc:             # port TCP zajęty; ssl.SSLError to też OSError
        host.log(f"UWAGA – zdalne zarządzanie nie działa: {exc}")
        return None
    host.log(f"Zdalne zarządzanie włączone: TCP {cfg['port']}.")
    return admin


assert set(PROTECTED) <= set(BY_NAME)
