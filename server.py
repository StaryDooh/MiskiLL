"""Serwer Miśki LL (UDP, LAN).

Uruchom:  python server.py                 (okno serwera; start od razu z ostatnimi ustawieniami)
          python server.py --konsola       (bez okna, w konsoli – pyta o ustawienia: Enter = jak ostatnio)
          python server.py --boty 6        (6 miejsc dla botów; każdy człowiek zajmuje miejsce jednego)
          python server.py --poziom 50     (celność botów 1–100: procent trafionych strzałów)
          python server.py --mapa miodowe_wzgorza_32_21   (mapa z folderu "mapy")
          python server.py --mode dm       (każdy na każdego)
          python server.py --mode tdm      (walka drużynowa, bez flag)
          python server.py --mode bomb     (podkładanie bomby przy ulach)
          python server.py --rundy 7       (podkładanie bomby: ile wygranych rund daje wygrany mecz)
          python server.py --mapy-losowane "domki_64_64.json, moje/plik.json"   (głosowanie losuje tylko z tych map)
          python server.py --wybuch 45     (podkładanie bomby: tyle sekund od podłożenia do wybuchu, 15–180)
          python server.py --boty-same 15  (podkładanie bomby: tyle sekund boty grają, gdy odpadną wszyscy ludzie, 5–120)
          python server.py --limit 5       (ile przechwyceń wygrywa rundę)
          python server.py --fragi 20      (ile fragów wygrywa rundę w trybie „każdy na każdego”)
          python server.py --fragi-druzyn 40   (ile fragów drużyny wygrywa rundę w walce drużynowej)

Po każdej rundzie gracze (nie boty) głosują najpierw na tryb gry, potem na mapę z tym trybem („Nie zmieniaj”
+ 5 losowych) – każde po VOTE_TIME s albo do chwili, gdy zagłosują wszyscy. Gdy na serwerze są same boty, głosowania nie ma.

Okno serwera (serwer_okno.py, CustomTkinter) pozwala zmienić mapę, tryb, boty i ich poziom;
[Restart] uruchamia serwer z nowymi ustawieniami po 5 sekundach (gracze przechodzą sami).
Ustawienia są w pliku tekstowym serwer.cfg w folderze użytkownika (serwer_cfg.py; inny plik: --cfg PLIK). Przy
pierwszym uruchomieniu: „Leśna Polana 32-21”, 6 botów, poziom 30. Opcje działają tylko na to uruchomienie.

Założenia:
- grafika jest po stronie klienta (Ursina); serwer zna tylko mapę z góry
  plus wysokość skoku i pochylenie wzroku, więc nie potrzebuje silnika 3D;
- ruch liczy klient (jest płynny), serwer tylko sprawdza, czy miś nie
  przeskoczył za daleko ani nie wszedł w ścianę;
- strzały, trafienia, życie, śmierć, odrodzenie, flagi, bombę i wyniki liczy wyłącznie serwer;
- zasady trybów gry są w tryby.py, tutaj jest to, co wspólne dla wszystkich;
- boty działają wewnątrz serwera (ai.py). Liczba botów N podana przy starcie to liczba
  miejsc: botów jest zawsze N minus liczba ludzi (nie mniej niż 0). Gdy człowiek
  wychodzi, bot wraca na jego miejsce.
"""
import argparse
import contextlib
import functools
import hmac
import ipaddress
import re
import threading
import math
import os
import random
import secrets
import select
import signal
import socket
import sys
import time
import traceback
from collections import deque
from typing import NamedTuple

from ai import BOT_NAMES, DEFAULT_LEVEL, LEVEL_MAX, LEVEL_MIN, BotBrain, clamp_level
from common import (
    BEAR_HEIGHT, BEAR_SPACING, BOMB_FUSE, BOTS_ALONE, CAPTURE_LIMIT, CHAT_BURST, CHAT_WINDOW, CLIENT_TIMEOUT, GHOST_SILENCE, IDLE_TIMEOUT, JOIN_LIMIT, MAX_PER_ADDRESS, MAX_PLAYERS, DISCOVERY_PORT, EYE_HEIGHT, 
    GAME_PORT, GAME_VERSION, HIT_RADIUS, MAX_HP, MAX_JUMP_Z,
    TEST_BUILD, MAP_REQUEST_PARTS, PLAIN_MAP_VERSION, MAX_SHOT_RANGE, MAP_MODES, MODE_BOMB, MODE_CTF, MODE_DM, MODE_NAMES, MODE_SHORT, MODE_TDM, MOVE_SPEED, PROTOCOL_VERSION, RESPAWN_TIME, ROUND_END_PAUSE,
    FRAG_LIMIT, ROUND_MODES, ROUNDS_LIMIT, TEAM_FRAG_LIMIT, TEAMPLAY_MODES, TEAM_BROWN, TEAM_NAMES, TEAM_POLAR, TICK_RATE, VOTE_DELAY, VOTE_MAPS, VOTE_TIME,
    HEALTH_CHAR, HEALTH_PICKUP, ITEM_RESPAWN, ITEM_TOUCH, ITEM_WEAPONS, AMMO_PICKUP, AMMO_MAX, DROP_LIFE, SHOTGUN_RANGE,
    WEAPON_PISTOL, WEAPON_SHOTGUN, WEAPON_SMG, WEAPON_BAZOOKA,
    BAZOOKA_SPEED, BAZOOKA_RADIUS, BAZOOKA_DAMAGE,
    BAZOOKA_FRAGMENTS, BAZOOKA_FRAG_DAMAGE, BAZOOKA_FRAG_RANGE, BAZOOKA_RANGE,
    WEAPON_SNIPER, SMOKE_LIFE, SMOKE_MIDDLE, MapPackage, chat_text, clock, decode, encode, encode_packed, enlarge_buffers, quiet_udp_errors, shot_to_list, pellet_damage, pellet_offsets,
    ray_circle_distance, read_json, smoke_hides, write_json, WEAPON_STATS,
)
import dziennik
import mapa
import settings
import spis
import zarzadzanie
from settings import VIP_TAG, honest_name, plain_letters, strip_vip_tag
from serwer_cfg import BY_NAME, FILE_NAME, FIRST_MAP, TEAMS_AUTO, TEAMS_CHOICE, ServerConfig, vip_problem
from statystyki import FILE_NAME as STATS_FILE, PlayerStats, split_teams
from tryby import RULES, count_word
from zarzadzanie import ban_seconds, ban_time_text, ip_count, ip_label, parse_ip
from siec import beacon_message, broadcast_addresses, computer_name, local_addresses, local_ip, new_server_id, password_key, password_proof

BAN_MESSAGE = "Widzę Cię!!! Zmień nazwę użytkownika!"   # widzi gracz z zablokowanym nickiem
IP_BAN_MESSAGE = "Ten komputer ma zakaz gry na tym serwerze!"   # widzi gracz z zablokowanym adresem IP
VIP_MESSAGE = "Twoje miejsce na pełnym serwerze zajął gracz VIP. Spróbuj wejść trochę później."   # 0.5.4.0
KICK_MESSAGE = "Administrator wyrzucił Cię z gry."   # widzi gracz wyrzucony komendą kick
IDLE_MESSAGE = "Twój miś za długo stał bez ruchu."   # widzi gracz wyrzucony za bezczynność
IDLE_MOVE = 0.05          # tyle kratek trzeba przejść (albo podskoczyć), żeby liczyło się jako ruch
NET_ERROR_LOG_EVERY = 10.0   # 0.1.0.0: błąd gniazda wpisujemy do dziennika najwyżej co tyle sekund
CRASH_LIMIT, CRASH_WINDOW = 20, 10.0   # 0.1.0.0: tyle wyjątków w pętli w tylu sekundach = runda od nowa
MENU_IDLE_TIMEOUT = 120   # 0.0.6.40: gracz z otwartym menu Esc ("mn" w input) wylatuje dopiero po tylu sekundach
MAPS_WAIT = 10.0          # 0.2.1.4: tyle s głosowanie czeka na wczytanie map w tle (zwykle są gotowe dawno wcześniej)
BOT_PLANS = 2             # 0.2.1.4: tyle botów w jednym ticku może wylosować nowy cel wędrówki i policzyć drogę
SHY_NAME = "Wstydliwy_"   # 0.0.6.40: pusta nazwa (albo sam „Bot-”) – „Wstydliwy_1”, „Wstydliwy_2”…
IDLE_TURN = 0.02          # tyle radianów (ok. 1°) trzeba się obrócić, żeby liczyło się jako ruch
# 0.3.0.17: ruch człowieka (follow_client). Serwer sam biegnie misiem do miejsca, które podaje gra, więc miś nie może
# się przenieść ani przejść przez ścianę.
FOLLOW_GRACE = 2.5         # po tylu sekundach rozjazdu serwer odsyła grze poprawną pozycję (miś zdąży dogonić grę po 1,5 s ciszy)
FOLLOW_FAR = 6.0           # ...a przy tak dużym (kratki) od razu
RUN_SLACK = 1.25           # serwer pozwala biec o tyle szybciej niż MOVE_SPEED (nierówne pakiety, odpychanie misiów)
RUN_SPARE = 2.0            # zapas drogi w kratkach na pakiety, które przyszły naraz
RUN_SILENCE = 2.0          # po ciszy w sieci miś może nadrobić najwyżej tyle sekund biegu
RUN_STEP = 0.25            # co tyle kratek serwer sprawdza ściany i podłogę
SMALL_GAP = 0.35           # ok. dwa pakiety biegu: tyle przyjmujemy bez sprawdzania drogi (rogi ścian)
FIX_REPEAT = 0.15          # co tyle sekund powtarzamy poprawkę pozycji, aż gra ją potwierdzi
# 0.3.0.17: wejście do gry
WRONG_PASSWORDS = 5        # po tylu różnych złych hasłach z jednego adresu IP...
PASSWORD_PAUSE = 30.0      # ...tyle sekund przerwy
PASSWORD_MEMORY = 600.0    # po tylu sekundach bez pomyłki złe hasła idą w niepamięć
# 0.5.0.4: limit wejść z jednego adresu IP (limit_wejsc)
JOIN_REFILL = 120.0        # po tylu sekundach bez wejść adres ma znowu cały zapas (2 minuty × wejścia na minutę)
LOST_MEMORY = 600.0        # tyle sekund gracz, któremu zerwało połączenie, może wrócić bez zużywania zapasu
BACK_EVERY = 10.0          # „wraca do gry” (nowe połączenie tej samej gry) piszemy najwyżej co tyle sekund
CHAT_REPEAT = (0, 4, 10, 20)       # w których tickach od przyjęcia serwer wysyła wiadomość (UDP gubi pakiety; gra pokaże ją raz)
RENAME_EVERY = 5.0         # nick można zmienić raz na tyle sekund (późniejsza prośba czeka)
BAN_LOG_EVERY = 30.0       # próba wejścia zablokowanego gracza trafia do dziennika najwyżej co tyle sekund
LOG_DAYS = 7              # tyle dni ma najwyżej jeden plik dziennika serwera (są w nim adresy IP graczy; plików jest dwa)
TIDY_EVERY = 600.0        # co tyle sekund sprawdzamy, czy dziennik nie jest za stary
PING_EVERY = 1.0           # co tyle sekund mierzymy opóźnienie każdego gracza
# 0.0.6.18: kompensacja opóźnienia strzałów ludzi (rewind_positions)
REWIND_MAX = 12            # najdalej tyle ticków wstecz (0,4 s); do 0.3.0.28 było 9, za mało przy opóźnieniu 200 ms
REWIND_SPARE = 6           # 0.3.0.17: ...i nie dalej niż opóźnienie gracza + tyle ticków (3 na płynny obraz w grze, 3 na nierówne pakiety)
REWIND_HISTORY = 16        # ile ostatnich ticków pozycji pamiętamy
MAX_CATCH_UP = 5           # najwięcej zaległych ticków liczonych naraz (potem jeden wspólny stan do graczy)
MAX_WAIT = 0.1             # najdłuższe czekanie na pakiet naraz (tak szybko pętla zauważa zatrzymanie serwera)
# Windows: select() czeka z dokładnością zegara systemu (ok. 15,6 ms), więc tyle przed tickiem przestajemy
# czekać na pakiet i dosypiamy resztę przez time.sleep (od Pythona 3.11 dokładny co do milisekundy).
TIMER_SLACK = 0.016 if sys.platform == "win32" else 0.0

# Cyfry i znaki udające litery (do blokady nicków).
LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "@": "a",
                      "$": "s", "l": "i"})


def clean_session(value):
    """Identyfikator sesji z "hello": krótki napis z liter i cyfr albo pusty (stara gra, bot)."""
    if not isinstance(value, str) or len(value) > 32:
        return ""
    return value if value.isascii() and value.isalnum() else ""


def same_name_key(name):
    """Czy dwa nicki to „ten sam” nick w grze: bez wielkości liter, spacji, kropek i ogonków,
    a podobne litery z innych alfabetów liczą się jak łacińskie. Cyfry zostają („Miś 2” ≠ „Miś”)."""
    return "".join(ch for ch in plain_letters(name) if ch.isalnum())


def name_key(name):
    """Postać nicka do blokady – jeszcze ostrzejsza niż same_name_key: cyfry udające litery
    („M1ś”), inne cyfry i znaki są pomijane, a powtórzone litery liczą się raz („Złyyy” = „Zły”).
    Dzięki temu blokady nie obejdzie się kropką, cyfrą na końcu ani literą z cyrylicy."""
    text = re.sub(r"[\W\d_]+$", "", plain_letters(name))      # liczba na końcu to dopisek, nie litery
    text = "".join(ch for ch in text.translate(LEET) if ch.isalpha())
    text = "".join(ch for i, ch in enumerate(text) if i == 0 or ch != text[i - 1])
    return text or same_name_key(name)            # nick z samych cyfr („1337”) – porównujemy dokładniej


def read_ban_list(path):
    """Lista z pliku blokad: (lista, ostrzeżenie albo ""). Zepsuty plik jest odkładany jako .zepsute (0.3.0.13) – wcześniej
    serwer czytał go jako pusty, a następna blokada nadpisywała go bez śladu."""
    if not os.path.exists(path):
        return [], ""
    try:
        data = read_json(path)
        if not isinstance(data, list):
            raise ValueError("to nie jest lista")
        return data, ""
    except (OSError, ValueError) as exc:
        text = f"Nie da się przeczytać listy blokad {path} ({exc}) – zaczynam z pustą."
        try:
            os.replace(path, path + ".zepsute")
            text += f" Uszkodzony plik zostaje jako {os.path.basename(path)}.zepsute."
        except OSError:
            pass
        print("UWAGA – " + text, flush=True)
        return [], text


class BanList:
    """Zablokowane nicki, zapisane trwale w zablokowane.json (obok serwer.cfg).
    Porównanie nie zwraca uwagi na wielkość liter ani spacje."""

    def __init__(self, path=None):
        self.path = path or os.path.join(settings.settings_dir(), "zablokowane.json")
        data, self.warning = read_ban_list(self.path)
        self.names = [str(n) for n in data if name_key(n)]     # tak, jak zostały zablokowane (do pokazania w oknie)

    def __contains__(self, name):
        key = name_key(name)
        return bool(key) and any(name_key(n) == key for n in self.names)

    def add(self, name):
        if name_key(name) and name not in self:
            self.names.append(str(name))
            self.save()

    def remove(self, name):
        key = name_key(name)
        self.names = [n for n in self.names if name_key(n) != key]
        self.save()

    def save(self):
        try:
            write_json(self.path, self.names, indent=2)
        except OSError as exc:
            print("Nie udało się zapisać listy zablokowanych nicków:", exc)


def blocks_own_ip(net):
    """Czy blokada obejmuje ten komputer (wtedy gra na tym komputerze też by nie weszła, a admin zablokowałby sam siebie)."""
    for ip in local_addresses() | {"::1"}:
        try:
            if ipaddress.ip_address(ip) in net:
                return True
        except ValueError:
            pass
    return net.is_loopback


class IpBanList:
    """Zablokowane adresy IP, zapisane w zablokowane_ip.json (obok zablokowane.json).
    Każdy wpis pamięta też nick, którego gracz używał, i dzień blokady – żeby było wiadomo, kto to.
    Wpis może być jednym adresem („192.168.1.23”) albo całą grupą („192.168.1.0/24”).
    0.4.0.8: blokada na czas ma też "do" – chwilę końca (time.time()). Bez "do" blokada jest na stałe."""

    def __init__(self, path=None):
        self.path = path or os.path.join(settings.settings_dir(), "zablokowane_ip.json")
        self.entries = []               # [{"ip": "192.168.1.23", "nick": "Zły Miś", "data": "2026-12-17", "do": 1797700000}]
        self.nets = []                  # te same adresy jako ip_network (w tej samej kolejności)
        self.cache = {}                 # adres -> do kiedy zablokowany, 0 = wcale (serwer pyta przy każdym pakiecie)
        data, self.warning = read_ban_list(self.path)
        for item in data:
            if isinstance(item, str):
                item = {"ip": item}
            if not isinstance(item, dict):
                continue
            net = parse_ip(item.get("ip", ""))
            if net is not None and net not in self.nets:
                entry = {"ip": ip_label(net), "nick": str(item.get("nick", ""))[:16], "data": str(item.get("data", ""))[:10]}
                if type(item.get("do")) in (int, float) and math.isfinite(item["do"]):     # zepsute "do" = na stałe
                    entry["do"] = int(item["do"])
                self.nets.append(net)
                self.entries.append(entry)
        self.changed()

    def __len__(self):
        return len(self.entries)

    def changed(self):
        """Po każdej zmianie listy: pamięć odpowiedzi od nowa i chwila, w której skończy się najbliższa blokada."""
        self.cache.clear()
        self.next_end = min((e["do"] for e in self.entries if "do" in e), default=math.inf)

    def until(self, ip):
        """Do kiedy adres jest zablokowany: time.time(), math.inf = na stałe, 0 = nie jest."""
        ip = str(ip)
        end = self.cache.get(ip)
        if end is None:
            try:
                addr = ipaddress.ip_address(ip.split("%")[0])
                if isinstance(addr, ipaddress.IPv6Address) and addr.ipv4_mapped:
                    addr = addr.ipv4_mapped
                end = max((e.get("do", math.inf) for net, e in zip(self.nets, self.entries) if addr.version == net.version and addr in net), default=0)
            except ValueError:
                end = 0
            if len(self.cache) > 4096:
                self.cache.clear()
            self.cache[ip] = end
        return end if end > time.time() else 0

    def __contains__(self, ip):
        return self.until(ip) > 0

    def around(self, net):
        """Wpisy z grupami adresów, do których należy cały net (bez wpisu z samym net)."""
        return [e["ip"] for n, e in zip(self.nets, self.entries) if n != net and n.version == net.version and net.subnet_of(n)]

    def add(self, ip, nick="", seconds=0):
        """Dopisuje adres (albo grupę) na tyle sekund, 0 = na stałe. Gdy adres już jest na liście, zmienia czas blokady.
        Zwraca to, co trafiło na listę („192.168.1.23”), albo None."""
        net = parse_ip(ip)
        if net is None:
            return None
        entry = {"ip": ip_label(net), "nick": str(nick)[:16], "data": time.strftime("%Y-%m-%d")}
        if seconds:
            entry["do"] = int(time.time() + seconds)
        if net in self.nets:
            at = self.nets.index(net)
            entry["nick"] = entry["nick"] or self.entries[at]["nick"]
            self.entries[at] = entry
        else:
            self.nets.append(net)
            self.entries.append(entry)
        self.changed()
        self.save()
        return entry["ip"]

    def _drop(self, gone):
        """Usuwa wpisy, dla których gone(net, wpis). Zwraca usunięte."""
        pairs = list(zip(self.nets, self.entries))
        keep = [pair for pair in pairs if not gone(*pair)]
        self.nets, self.entries = [n for n, _ in keep], [e for _, e in keep]
        self.changed()
        self.save()
        return [e for n, e in pairs if gone(n, e)]

    def remove(self, ip):
        net = parse_ip(ip)
        self._drop(lambda n, _e: n == net)

    def expire(self):
        """Usuwa z listy blokady, których czas minął, i zwraca je. Serwer woła to w każdym obrocie pętli."""
        now = time.time()
        return self._drop(lambda _n, e: e.get("do", math.inf) <= now) if now >= self.next_end else []

    def save(self):
        try:
            write_json(self.path, self.entries, indent=2)
        except OSError as exc:
            print("Nie udało się zapisać listy zablokowanych adresów IP:", exc)


LEFT_DAYS, LEFT_MAX, LEFT_PER_IP = 7, 60, 5     # 0.5.5.0: jak długo i ilu graczy, którzy wyszli, pamięta serwer (tyle dni co dziennik)


class LeftList:
    """Gracze, którzy niedawno wyszli, od ostatniego: administrator może zablokować kogoś, kto narozrabiał i uciekł. Tylko w pamięci
    programu. Z jednego adresu IP mieści się kilka nicków, więc wchodzenie pod coraz innym nie wypchnie pozostałych."""

    def __init__(self):
        self.entries = []               # [{"nick": "Psotnik", "ip": "203.0.113.7", "kiedy": time.time()}]

    def recent(self):
        self.entries = [e for e in self.entries if time.time() - e["kiedy"] < LEFT_DAYS * 86400]
        return list(self.entries)

    def back(self, name, ip):
        """Gracz znowu gra."""
        self.entries = [e for e in self.entries if (e["ip"], same_name_key(e["nick"])) != (ip, same_name_key(name))]

    def add(self, name, ip):
        self.back(name, ip)
        same = [e for e in self.entries if e["ip"] == ip][LEFT_PER_IP - 1:]
        self.entries = ([{"nick": name, "ip": ip, "kiedy": int(time.time())}] + [e for e in self.entries if e not in same])[:LEFT_MAX]


class Mute:
    """Wyciszony gracz: jego adres IP oraz nicki i uruchomienia gry, po których go poznajemy, gdy wróci."""

    def __init__(self, p):
        self.ip, self.nick, self.until = p.addr[0], p.name, math.inf
        self.names, self.sessions = {same_name_key(p.name)}, {p.session} - {""}

    def knows(self, p):
        return same_name_key(p.name) in self.names or p.session in self.sessions


class MuteList:
    """0.5.5.0: wyciszeni gracze (komenda mute). Tylko w pamięci programu: zdalny restart ich nie zmienia, a zatrzymanie serwera tak."""

    def __init__(self):
        self.entries = []

    def active(self):
        self.entries = [m for m in self.entries if m.until > clock()]
        return self.entries

    def holds(self, p):
        """Czy ten gracz jest wyciszony."""
        return p.mute is not None and p.mute in self.active()

    def add(self, p, seconds=0):
        """Wycisza na tyle sekund, 0 = do odciszenia."""
        if not self.holds(p):
            p.mute = Mute(p)
            self.entries.append(p.mute)
        p.mute.until = clock() + seconds if seconds else math.inf

    def remove(self, mute):
        self.entries = [m for m in self.entries if m is not mute]

    def meet(self, p, others):
        """Gracz wchodzi: czy to ktoś wyciszony. Poznajemy go po adresie IP razem z nickiem albo uruchomieniem gry. Ktoś nowy z tego adresu też
        jest wyciszony, gdy nie ma w grze tego właściwego: najpewniej to on, tylko z inną nazwą."""
        here = [m for m in self.active() if m.ip == p.addr[0]]
        playing = [q.mute for q in others if q is not p]
        p.mute = next((m for m in here if m.knows(p)), None) or next((m for m in here if m not in playing), None)


DROPS_REPEAT = 3           # 0.0.6.33: tyle stanów po zmianie niesie listę "dr"...
DROPS_REFRESH = TICK_RATE // 2   # ...a poza tym co tyle ticków (0,5 s)
SHOT_REPEAT = 3            # 0.1.0.1: strzał idzie w tylu kolejnych stanach (było: przez 0,3 s, czyli 9 stanów)
SLOW_REPEAT = 3            # 0.1.0.1: pełna lista misia przez tyle stanów po zmianie nicku, wyniku, broni, amunicji
STATE_LIMIT = 1200         # 0.2.1.5: największy stan gry w bajtach – jeden kawałek sieci (ok. 1470) z zapasem na VPN i internet
SHOT_MAX_DELAY = 0.3       # strzał odłożony z pełnego stanu dłużej niż tyle sekund przepada (to tylko obraz)
WAIT_FIRST = 5             # rzecz odłożona przez tyle ticków idzie przed strzałami
TEAM_PICK_TIME = 20.0      # 0.1.1.0: tyle sekund na wybór drużyny, potem wybiera serwer
BALANCE_WAIT = 10.0        # 0.1.1.0: za nierówne drużyny – najpóźniej po tylu sekundach ktoś przechodzi do drugiej
TEAMS_EVERY = TICK_RATE // 2   # co ile ticków gracz dostaje spis drużyn ("teams"), gdy wolno je wybierać
# 0.2.1.1: ochrona przed zalewem pakietów (GameServer.step) – tick gry ma zawsze pierwszeństwo
STEP_PACKETS = 256         # najwięcej pakietów odebranych w jednym obrocie pętli...
STEP_TIME = 0.005          # ...i najwięcej sekund na to (tick jest co 33 ms)
ADDR_PACKETS = 120         # tyle pakietów na sekundę przyjmujemy od jednego gracza (gra wysyła ok. 30)
PACKED_LIMIT = 8 * 1024    # najwięcej bajtów po rozpakowaniu pakietu od gracza (gra swoich pakietów nie pakuje)
INPUT_SEQ_RESET = 300      # 0.0.6.32: numer "q" mniejszy o więcej niż tyle (10 s pakietów) = gra liczy od nowa


class Resend:
    """Rzadko zmieniająca się część stanu gry (rzadkie pola misia, zdarzenia, broń na ziemi): idzie w kilku kolejnych
    stanach po zmianie i co DROPS_REFRESH ticków; w pozostałych jej brak znaczy „bez zmian”.
    0.2.1.5: gdy nie mieści się w stanie, czeka na następny (left mówi, ile kopii zostało do wysłania)."""

    def __init__(self, repeat):
        self.repeat, self.key, self.left, self.waited = repeat, None, 0, 0

    def due(self, key, refresh):
        if key != self.key:
            self.key, self.left = key, self.repeat
        elif refresh:
            self.left = max(self.left, 1)
        return self.left > 0

    def sent(self, ok):
        """Po złożeniu stanu: czy ta część się w nim zmieściła."""
        self.left, self.waited = (self.left - 1, 0) if ok else (self.left, self.waited + 1)


class Player:
    def __init__(self, pid, name, addr, team, start, brain_cls=None):
        self.id = pid
        self.brain = brain_cls(self) if brain_cls else None   # tylko boty mają mózg
        self.name = name[:16] or f"Miś{pid}"
        self.addr = addr
        self.team = team
        self.x, self.y, self.a = start[0], start[1], 0.0
        self.z, self.p = start[2], 0.0   # wysokość stóp (piętro, skok) i pochylenie wzroku
        self.hp = MAX_HP
        self.alive = True
        self.respawn_at = 0.0
        self.spawn_id = 0          # rośnie przy każdym odrodzeniu: klient wtedy przyjmuje pozycję z serwera
        self.score = 0             # fragi
        self.deaths = 0
        self.captures = 0          # przechwycone flagi (w trybie bomby: podłożone i rozbrojone bomby)
        self.died_at = 0.0         # kiedy ostatnio zginął
        self.using = False         # trzyma klawisz E (podkładanie i rozbrajanie bomby)
        self.last_seen = clock()
        self.last_shot = 0.0
        self.weapon = WEAPON_PISTOL   # broń w łapie: 1 psikacz, 2 pompka, 3 szturmak, 4 polewaczka, 5 bazia
        self.owned = set()            # bronie podniesione z podłogi (psikacz jest zawsze); giną razem z misiem
        self.ammo = {}                # broń -> ile pocisków (kulek) zostało; pusta broń znika (0.0.6.9)
        self.in_menu = False          # 0.0.6.40: ma otwarte menu Esc (łagodniejszy limit bezczynności)
        self.zoom = False             # patrzy przez lunetę sniperki (z "input"; boty – gdy celują ze sniperki)
        self.last_fire = {}           # broń -> kiedy ostatnio z niej strzelił (przeładowanie / szybkostrzelność)
        self.smg_ready = 0.0          # polewaczka: od kiedy może strzelić znowu (z zapasem na nierówne pakiety)
        self.shot_seq = None       # licznik strzałów od klienta (odporny na zgubione pakiety); None = nieznany
        self.gas_seq = None        # 0.5.2.0: licznik klawisza P od gry (tak jak shot_seq)
        self.gassed = False        # miś puścił już w tej rundzie bąka (zielona mgiełka)
        self.input_seq = None      # 0.0.6.32: numer ostatniego przyjętego pakietu "input" ("q"); None = nieznany
        self.last_move = clock()
        self.behind_since = None    # od kiedy serwer nie nadąża za pozycją klienta
        self.run_left = RUN_SPARE   # 0.3.0.17: ile kratek miś może teraz przebiec (follow_client)
        self.fix = 0                # numer ostatniej poprawki pozycji wysłanej do gry...
        self.fix_waits = False      # ...czy gra jeszcze jej nie potwierdziła...
        self.fix_sent = 0.0         # ...i kiedy ją ostatnio wysłaliśmy
        self.scope = False          # czy poprzedni pakiet mówił, że gracz patrzy przez lunetę
        self.pings = {}             # numer -> kiedy wysłany
        self.lags = deque(maxlen=5)   # ostatnie zmierzone opóźnienia (sekundy, tam i z powrotem)
        self.next_ping = 0.0
        self.renamed_at = -RENAME_EVERY   # ostatnia zmiana nicku...
        self.new_name = None        # ...i nick, który czeka na swoją kolej
        self.chat_times = []   # kiedy przyjęto ostatnie wiadomości gracza (0.3.0.27)...
        self.chat_done = deque(maxlen=8)             # ...i (numer, czy przyjęta, odpowiedź serwera albo b""): powtórka dostaje to samo
        self.mute = None            # 0.5.5.0: wpis z MuteList, gdy administrator go wyciszył
        self.last_active = clock()  # kiedy gracz ostatnio chodził, obracał się albo strzelał
        self.idle_ref = None        # (x, y, z, a, p) z chwili ostatniej aktywności
        self.session = ""           # losowy identyfikator uruchomienia gry (z "hello"); boty i stare gry – pusty
        self.back_at = -BACK_EVERY   # 0.5.0.4: kiedy ostatnio napisaliśmy, że wraca do gry
        self.wanted = ""            # nick, o który gracz prosił (bez numeru dopisanego przez serwer)
        self.vip = False            # 0.5.4.0: podał hasło VIP, więc nikt nie zajmie jego miejsca
        self.played = 0.0           # 0.2.3.0: ile sekund grał w tym meczu (do statystyk)
        self.waiting_map = False    # po głosowaniu serwer zmienił mapę, a gracz jeszcze jej nie ma (pobiera)
        self.choosing = False       # 0.1.1.0: gracz jeszcze wybiera drużynę – jego misia nie ma w grze
        self.choose_until, self.choose_limit = 0.0, 0.0   # kiedy serwer wybierze za niego (limit – z otwartym menu)
        self.join_note = ""         # dopisek do „wchodzi do gry” (inny nick niż chciał), gdy najpierw wybiera drużynę
        self.slow = Resend(SLOW_REPEAT)   # 0.1.0.1: kiedy wysłać rzadkie pola (pełną listę misia)

    @property
    def shown(self):
        """Nick, który widzą gracze: VIP ma dopisek „[VIP]” (0.5.4.1). Sam nick (name) zostaje bez niego: w statystykach i blokadach."""
        return self.name + VIP_TAG if self.vip else self.name

    def to_fast_list(self):
        """0.1.0.1: miś bez rzadkich pól – lista w kolejności common.PLAYER_FAST."""
        return [
            self.id, self.team,
            round(self.x, 3), round(self.y, 3), round(self.a, 3), round(self.z, 3), round(self.p, 3),
            self.hp, 1 if self.alive else 0, self.spawn_id, self.weapon,
            self.respawn_left(),
        ]

    def to_list(self):
        """Miś w stanie gry: lista wartości w kolejności common.PLAYER_FIELDS (0.0.6.33; wcześniej słownik)."""
        owned = sorted(self.owned)
        return [
            self.id, self.shown, self.team,
            round(self.x, 3), round(self.y, 3), round(self.a, 3), round(self.z, 3), round(self.p, 3),
            self.hp, 1 if self.alive else 0, self.spawn_id, self.score, self.deaths, self.captures,
            1 if self.is_bot else 0,
            self.weapon, owned, [self.ammo.get(w, 0) for w in owned],
            # ile sekund do odrodzenia (tylko gdy miś nie żyje) – klient rysuje z tego pasek
            self.respawn_left(),
        ]

    def respawn_left(self):
        return 0 if self.alive else round(max(0.0, self.respawn_at - clock()), 2)

    def owns(self, weapon):
        return weapon == WEAPON_PISTOL or weapon in self.owned

    def give(self, weapon, count):
        """Dokłada pociski (najwyżej do AMMO_MAX); zwraca, ile naprawdę dołożył (0 = zapas pełny)."""
        have = self.ammo.get(weapon, 0) if weapon in self.owned else 0
        added = max(0, min(count, AMMO_MAX[weapon] - have))
        if added:
            self.owned.add(weapon)
            self.ammo[weapon] = have + added
        return added

    def spend(self, weapon):
        """Jeden strzał (kulka) z broni; pusta broń znika, a w łapie zostaje psikacz."""
        if weapon == WEAPON_PISTOL:
            return
        self.ammo[weapon] = self.ammo.get(weapon, 0) - 1
        if self.ammo[weapon] <= 0:
            self.ammo.pop(weapon, None)
            self.owned.discard(weapon)
            if self.weapon == weapon:
                self.weapon = WEAPON_PISTOL

    def lose_weapons(self):
        self.weapon, self.owned, self.ammo = WEAPON_PISTOL, set(), {}

    @property
    def away(self):
        """Gracz jest połączony, ale jego misia nie ma w grze: pobiera mapę albo wybiera drużynę."""
        return self.waiting_map or self.choosing

    @property
    def is_bot(self):
        return self.brain is not None


class Rocket:
    """Kula bazi w locie: start (x, y, wysokość oczu), kierunek, odległość do ściany, przebyta droga (w poziomie)."""

    def __init__(self, rid, owner, x, y, h, a, pitch, wall, t0):
        self.id, self.owner = rid, owner
        self.x, self.y, self.h, self.a, self.pitch = x, y, h, a, pitch
        self.wall, self.t0, self.d = wall, t0, 0.0
        self.speed_h = BAZOOKA_SPEED * math.cos(pitch)         # prędkość w poziomie (odległości liczymy w poziomie)
        self.slope = math.tan(pitch)

    def point(self, d):
        return self.x + math.cos(self.a) * d, self.y + math.sin(self.a) * d, self.h + self.slope * d


class Drop:
    """Broń po zabitym misiu: leży do until, podnieść ją można od ready (żeby nie wróciła od razu do zabitego)."""

    def __init__(self, did, x, y, z, weapon, ammo, until, ready):
        self.id, self.x, self.y, self.z = did, x, y, z
        self.weapon, self.ammo, self.until, self.ready = weapon, ammo, until, ready


class Smoke:
    """Chmura zielonej mgiełki (0.5.2.0): kto ją puścił, podłoga pod nią i kiedy powstała."""

    def __init__(self, sid, owner, x, y, z, born):
        self.id, self.owner, self.x, self.y, self.z, self.born = sid, owner, x, y, z, born


def open_game_socket(port, address=""):
    """Gniazdo gry na wyłączność: drugi program na tym samym porcie dostanie błąd (OSError).

    Celowo bez SO_REUSEADDR: dla UDP nie jest potrzebne (nie ma stanu TIME_WAIT, port wolny
    od razu po zamknięciu), a pozwala dwóm serwerom zająć ten sam port – na Windows zawsze,
    na Linuksie gdy oba je ustawią. Pakiety graczy rozjeżdżały się wtedy losowo między serwery.
    Na Windows SO_EXCLUSIVEADDRUSE dodatkowo nie pozwala nikomu „podpiąć się” pod nasz port.
    address – na którym adresie tego komputera słuchać ("" = na wszystkich, opcja --adres).
    """
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):             # tylko Windows
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        sock.bind((address or "0.0.0.0", port))
    except OSError:
        sock.close()
        raise
    enlarge_buffers(sock)
    quiet_udp_errors(sock)
    return sock


def local_address(text):
    """Adres IPv4 z opcji --adres; zły tekst = błąd opcji (argparse)."""
    try:
        return str(ipaddress.IPv4Address(text))
    except ValueError:
        raise argparse.ArgumentTypeError(f"„{text}” to nie jest adres IPv4, np. 127.0.0.1") from None


def is_loopback(address):
    return bool(address) and ipaddress.IPv4Address(address).is_loopback


# --- tylko jedna kopia serwera na danym porcie ---------------------------
_instance_lock = None      # trzymane do końca programu; system zwalnia je sam po jego zamknięciu


def acquire_single_instance(port):
    """True, gdy to jedyny serwer Miśki LL na tym porcie na tym komputerze; False, gdy inny już działa.

    Windows: nazwany mutex (znika sam, gdy program się zamknie – także po awarii).
    Linux/macOS: blokada pliku (flock) w folderze ustawień – też zwalniana przez system.
    Serwery na różnych portach mogą działać obok siebie. Gdy ten program zmienia port (okno serwera, 0.3.0.17),
    blokada przechodzi na nowy port, a stary jest wolny.
    """
    global _instance_lock
    if _instance_lock is not None and _instance_lock[0] == port:
        return True
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = wintypes.HANDLE
        kernel32.CreateMutexW.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
        handle = kernel32.CreateMutexW(None, False, f"Local\\MiskiLL-Serwer-{port}")
        if not handle:
            return True                       # nie udało się sprawdzić – port i tak jest pilnowany
        if ctypes.get_last_error() == 183:    # ERROR_ALREADY_EXISTS
            kernel32.CloseHandle(handle)
            return False
        if _instance_lock is not None:
            kernel32.CloseHandle(wintypes.HANDLE(_instance_lock[1]))
        _instance_lock = port, handle
        return True
    try:
        import fcntl
        os.makedirs(settings.settings_dir(), exist_ok=True)
        f = open(os.path.join(settings.settings_dir(), f"serwer-{port}.lock"), "a")
    except (ImportError, OSError):
        return True
    try:
        fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return False
    if _instance_lock is not None:
        _instance_lock[1].close()
    _instance_lock = port, f
    return True


def port_problem(port, address=""):
    """Dlaczego serwer nie może przejść na ten port ("" = może). Sprawdza go, zanim zamkniemy grę na starym (0.3.0.17)."""
    try:
        open_game_socket(port, address).close()
    except OSError as exc:
        return f"Portu {port} nie da się użyć ({exc}). Zajmuje go inny program albo system na niego nie pozwala."
    return "" if acquire_single_instance(port) else already_running_text(port).split("\n")[0]


def already_running_text(port):
    return (f"Serwer Miśki LL już działa na tym komputerze (port {port}).\n\n"
            "Nie trzeba go uruchamiać drugi raz – gracze łączą się z tym, który już działa.")


def joins_text(join_limit, max_per_address):
    """Limit wejść z jednego adresu IP słowami (dziennik, komenda i okno serwera)."""
    rate = join_limit * max_per_address
    return f"{round(rate * JOIN_REFILL / 60)} od razu, potem {rate} na minutę" if rate else "bez limitu"


def votes_word(n):
    return count_word(n, "głos", "głosy", "głosów")


class Vote:
    """Jedno głosowanie po rundzie: na mapę ("map") albo na tryb gry ("mode")."""

    def __init__(self, kind, vote_id, labels, values, until):
        self.kind = kind
        self.id = vote_id          # klient odsyła numer głosowania – głos ze starego głosowania się nie liczy
        self.labels = labels       # napisy dla graczy
        self.values = values       # to, co wygrywa (mapa albo tryb)
        self.until = until
        self.ballots = {}          # id gracza -> numer wybranej opcji (można zmienić zdanie)
        self.mode = None           # głosowanie na mapę: tryb wybrany chwilę wcześniej

    def counts(self, voters):
        ids = {p.id for p in voters}
        counts = [0] * len(self.values)
        for pid, i in self.ballots.items():
            if pid in ids:
                counts[i] += 1
        return counts

    def everyone_voted(self, voters):
        return bool(voters) and all(p.id in self.ballots for p in voters)

    def winner(self, voters):
        """(numer zwycięskiej opcji, liczba głosów); remis – losowo spośród opcji z największą liczbą głosów."""
        counts = self.counts(voters)
        best = max(counts)
        return random.choice([i for i, c in enumerate(counts) if c == best]), best

    def to_dict(self, now, voters):
        return {"k": self.kind, "id": self.id, "o": self.labels, "c": self.counts(voters),
                "t": round(max(0.0, self.until - now), 1), "n": len(voters)}


class MapFile(NamedTuple):
    """Mapa z folderu, którą można wylosować w głosowaniu. Plik wczytuje się dopiero, gdy ta mapa wygra (0.3.0.14)."""
    path: str
    name: str
    sha: str


def vote_candidates(keys=None):
    """[(skrót, MapFile, tryby)] map z folderów map, na których da się grać (bez powtórzeń): wszystkich albo tylko tych
    o podanych kluczach (0.3.0.9, ustawienie mapy_losowane – patrz chosen_maps). Wszystko ze spisu map w mapa.py."""
    out = {}
    for path, name, sha, modes in mapa.map_entries():
        if modes and (keys is None or mapa.map_key(path) in keys):
            out.setdefault(sha, (sha, MapFile(path, name, sha), modes))
    return list(out.values())


class Background:
    """Praca w osobnym wątku (0.2.1.4), żeby gra nie stała: wczytanie map do głosowania, przygotowanie następnej mapy.
    Pętla serwera nigdy na nią nie czeka – zagląda co tick, czy done; potem wynik jest w result (None = błąd)."""

    def __init__(self, work, *args):
        self.result, self.done = None, False
        threading.Thread(target=self._run, args=(work, args), daemon=True).start()

    def _run(self, work, args):
        try:
            self.result = work(*args)
        except Exception:                            # noqa: BLE001 – ślad do dziennika, a serwer gra dalej
            print(traceback.format_exc(), file=sys.stderr, flush=True)
        self.done = True


def prepare_map(game_map):
    """Wszystko, co trzeba policzyć przed grą na mapie: paczka dla graczy, graf dróg i miejsca, po których chodzą boty."""
    package = MapPackage(game_map)
    mapa.playable_modes(game_map)
    game_map.route_points()
    game_map.roam_places()
    game_map.hive_places()
    return package


def load_next_map(choice, mode):
    """Mapa, która wygrała głosowanie (MapFile): (GameMap, wynik prepare_map). Plik zmieniony po głosowaniu = ValueError."""
    game_map = mapa.load_file(choice.path)
    package = prepare_map(game_map)
    if package.sha != choice.sha or mode not in mapa.playable_modes(game_map):
        raise ValueError(f"plik {choice.path} zmienił się w czasie głosowania")
    return game_map, package


class GameServer:
    def __init__(self, port, game_map, mode=MODE_CTF, capture_limit=CAPTURE_LIMIT, bot_slots=0, bot_level=DEFAULT_LEVEL,
                 log_fn=None, banned=None, idle_timeout=IDLE_TIMEOUT, banned_ips=None, frag_limit=FRAG_LIMIT,
                 map_source=vote_candidates, bot_prefix=True, team_choice=False,
                 team_frag_limit=TEAM_FRAG_LIMIT, skill_every=0, stats=None, rounds_limit=ROUNDS_LIMIT, bots_alone=BOTS_ALONE,
                 bomb_fuse=BOMB_FUSE, vote_maps=None, address="", password="", max_players=MAX_PLAYERS,
                 max_per_address=MAX_PER_ADDRESS, name="", announce=True, join_limit=JOIN_LIMIT, chat_limit=CHAT_BURST, vip_password="",
                 chat_on=True, left=None, mutes=None):
        self.port = port
        self.name = name                           # 0.3.0.24: nazwa na liście serwerów w grze ("" = bez nazwy)
        self.secret = secrets.token_bytes(16)      # 0.3.0.17: z niego powstają znaczniki graczy (token)
        self.password_key = password_key(password)   # b"" = serwer bez hasła
        self.wrong_passwords = {}  # IP -> [ile różnych złych haseł, ostatni zły skrót, kiedy, do kiedy przerwa]
        # 0.5.4.0: kto zna hasło VIP, wejdzie także na pełny serwer; b"" = bez VIP-ów
        self.vip_problem = vip_problem(vip_password, password)
        self.vip_key = b"" if self.vip_problem else password_key(vip_password)
        self.wrong_vips = {}       # jak wrong_passwords, ale osobno: pomyłka w haśle VIP nie zamyka drogi zwykłym graczom z tego domu
        self.max_players, self.max_per_address = max_players, max_per_address
        # 0.5.0.4; te cztery limity komenda konsoli może zmienić w czasie gry (LIVE_SETTINGS)
        self.join_limit, self.chat_limit = join_limit, chat_limit
        self.chat_on = chat_on     # 0.5.5.0: czy gracze mogą pisać wiadomości (czat w serwer.cfg)
        self.left = left if left is not None else LeftList()       # gracze, którzy niedawno wyszli...
        self.mutes = mutes if mutes is not None else MuteList()    # ...i wyciszeni
        self.visits = {}           # (IP, czy powroty) -> (zapas, kiedy policzony); powroty po zerwanym połączeniu mają własny zapas
        self.lost = {}             # (IP, sesja) -> kiedy zerwało połączenie; taki gracz wraca bez zużywania zapasu
        self.left_chats = []       # (IP, sesja, nick, chat_times) graczy, którzy niedawno pisali i wyszli
        self.moves = {}            # nick -> ostatni napis o wejściu albo wyjściu (nowy go zastępuje)
        self.only_here = is_loopback(address)      # 0.3.0.16: serwer tylko dla gier z tego komputera
        self.announce = bool(announce)             # 0.3.0.28: czy ogłaszać się w sieci lokalnej (rozglaszaj w serwer.cfg)
        self.bot_prefix = bool(bot_prefix)   # 0.0.6.37: czy boty mają przedrostek „Bot-” („Bot-Gumiś” albo „Gumiś”)
        # Tryby drużynowe, dwa niezależne ustawienia (0.5.2.5). team_choice: True – drużynę wybiera gracz (w granicach
        # równych drużyn), False – serwer, bez pytania. skill_every: autobalans, czyli co tyle meczów wyrównanie drużyn
        # według skuteczności (0 = nie).
        self.skill_every = skill_every
        self.team_choice = bool(team_choice)
        self.stats = stats if stats is not None else PlayerStats()   # wyniki graczy (statystyki.json)
        self.uneven_since = None   # od kiedy drużyny ludzi są za nierówne (patrz balance_teams)
        # ile punktów wygrywa: przechwycenia, fragi misia, fragi drużyny, wygrane krótkie rundy (oba tryby rundowe)
        self.limits = {MODE_CTF: capture_limit, MODE_DM: max(1, frag_limit), MODE_TDM: max(1, team_frag_limit),
                       MODE_BOMB: max(1, rounds_limit)}
        self.bomb_fuse = bomb_fuse         # podkładanie bomby: tyle sekund od podłożenia do wybuchu
        self.bots_alone = bots_alone       # podkładanie bomby: tyle sekund boty grają po odpadnięciu wszystkich ludzi
        self.map_source = map_source       # skąd brać mapy do głosowania (testy podają własne)
        self.vote_maps = vote_maps         # 0.3.0.9: klucze map, z których losuje głosowanie (None = wszystkie)
        self.idle_timeout = max(0, idle_timeout)   # sekundy bez ruchu do wyrzucenia z gry; 0 = nie wyrzucamy
        self.map = game_map        # GameMap, na której gra ten serwer (każdy serwer ma własną)
        self.map_package = MapPackage(game_map)   # skrót mapy i kawałki do pobrania przez klientów
        self.banned = banned if banned is not None else BanList()   # zablokowane nicki
        self.banned_ips = banned_ips if banned_ips is not None else IpBanList()   # zablokowane adresy IP
        self.ban_logged = {}       # IP -> czas ostatniego wpisu o próbie wejścia z zablokowanym nickiem/IP
        self.net_errors, self.net_error_logged = 0, -NET_ERROR_LOG_EVERY   # 0.1.0.0: błędy gniazda (do dziennika)
        self.packet_errors, self.packet_error_logged = 0, -NET_ERROR_LOG_EVERY   # 0.2.1.0: pakiety, których obsługa rzuciła wyjątek
        self.rates, self.rates_since = {}, 0.0   # 0.2.1.1: ile pakietów w tej sekundzie przyszło z każdego adresu
        self.flood_logged = -NET_ERROR_LOG_EVERY
        self.crashes = dziennik.ErrorSeries(CRASH_WINDOW)      # 0.1.0.0: ostatnie wyjątki w pętli serwera
        self.bear_errors = dziennik.ErrorSeries()              # 0.3.0.12: wyjątki w obsłudze jednego misia
        self.log_fn = log_fn       # okno serwera dostaje tu każdy wpis dziennika
        self.bot_slots = max(0, bot_slots)
        self.bot_level = clamp_level(bot_level)     # celność botów w procentach (1–100)
        self.sock = open_game_socket(port, address)
        self.sock.setblocking(False)
        self.beacon = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.beacon.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.server_id = new_server_id()   # ten sam serwer usłyszany przez dwie karty = jedna pozycja w grze
        self.host_name = computer_name()
        self.beacon_targets = []           # 255.255.255.255 + adres rozgłoszeniowy każdej karty sieciowej
        self.next_targets = 0.0
        self.players = {}          # addr -> Player
        self.next_id = 1
        self.events = []           # [(czas, tekst)] – feed zdarzeń
        self.chats = []            # [pakiet, ticki, w których go wysłać] – wiadomości graczy (0.3.0.27)
        self.chat_id = secrets.randbelow(10 ** 8)     # losowy początek: po restarcie serwera numery się nie powtórzą
        self.events_resend = Resend(DROPS_REPEAT)     # 0.1.0.1: kiedy wysłać listę "ev"
        self.shots = []            # [[ile stanów jeszcze, czas, lista]] – strzały do narysowania przez gry (0.1.0.1)
        self.shot_number = 0       # numer każdego strzału (pole "n") – gry nie rysują drugi raz tego samego
        self.shot_counter = 0      # numer strzału strzelby: z niego klienci liczą kierunki kulek śrutu
        self.items_back = [0.0] * len(game_map.items)   # kiedy przedmiot znowu leży (0 = leży teraz)
        self.rockets = []          # lecące kule bazi (Rocket)
        self.drops = []            # broń po zabitych misiach: Drop (leży DROP_LIFE s)
        self.drops_resend = Resend(DROPS_REPEAT)      # 0.0.6.33: kiedy wysłać listę "dr"
        self.drop_counter = 0
        self.smokes = []           # zielone mgiełki na mapie (Smoke)...
        self.smoke_counter = 0
        self.smokes_resend, self.gassed_resend = Resend(DROPS_REPEAT), Resend(DROPS_REPEAT)   # ...i kiedy wysłać "sm" i "su"
        self.rocket_counter = 0
        self.team_score = [0, 0]
        self.winner = -1           # drużyna, która wygrała rundę (tryby drużynowe, w trakcie przerwy)
        self.round_over = False    # runda skończona: przerwa, głosowanie, za chwilę nowa runda
        self.round_text = ""       # kto wygrał rundę (napis dla graczy)
        self.round_ended = 0.0
        self.phase = None          # po rundzie: "end" (sam napis), "mode", "map" (głosowania), "load" (czeka na nową mapę)
        self.phase_until = 0.0
        self.vote = None           # trwające głosowanie (Vote)
        self.vote_seq = 0
        self.maps = []             # 0.2.1.4: mapy do głosowania – ostatni wynik map_job
        self.map_job = None        # wczytywanie map w tle (Background)
        self.prepare_job = None    # (przygotowanie zwycięskiej mapy w tle, mapa, tryb)
        self.bot_plans = 0         # ile botów może jeszcze w tym ticku policzyć drogę do nowego celu
        self.next_map = None       # (skrót, mapa, tryby) wybrane w głosowaniu na mapę
        self.tick = 0
        # 0.0.6.18: pozycje misiów z ostatnich ticków (kompensacja opóźnienia – patrz rewind_positions)
        self.history = []          # [(tick, {id: (x, y, z, alive)})], najnowszy na końcu
        self.rewind = None         # w czasie strzału człowieka: {id: (x, y, z) albo None = nie do trafienia}
        self.paused = False        # nikt nie gra: świat stoi (boty też), serwer tylko odbiera pakiety i rozgłasza się

        self.set_mode(mode)

    def set_mode(self, mode):
        """Zasady trybu (tryby.py) dla obecnej mapy."""
        self.mode = mode
        self.rules = RULES[mode](self)

    @property
    def teamplay(self):
        """Misie grają w drużynach (wszystkie tryby poza „każdy na każdego”)."""
        return self.mode in TEAMPLAY_MODES

    @staticmethod
    def clock():
        """Zegar gry dla zasad trybów (tryby.py)."""
        return clock()

    # --- pomocnicze -----------------------------------------------------
    def log(self, text):
        line = time.strftime("[%H:%M:%S] ") + text
        print(line, flush=True)            # w wersji okienkowej .exe nie ma konsoli – print nic nie robi
        if self.log_fn:
            self.log_fn(line)

    def add_event(self, text):
        self.events.append((clock(), text))
        self.events = self.events[-6:]
        self.log(text)

    def add_move(self, name, text):
        """Napis o wejściu albo wyjściu gracza zastępuje jego poprzedni taki napis, więc jeden gracz nie zasypie innym ekranu."""
        old = self.moves.get(name)
        self.events = [event for event in self.events if event[1] != old]
        shown = {event[1] for event in self.events}
        self.moves = {n: t for n, t in self.moves.items() if t in shown}
        self.moves[name] = text
        self.add_event(text)

    def enemies(self, a, b):
        return a is not b and (not self.teamplay or a.team != b.team)

    # --- drużyny (0.1.1.0) ------------------------------------------------
    def team_people(self, skip=None):
        """Ilu ludzi jest w każdej drużynie (bez tych, którzy dopiero wybierają drużynę)."""
        counts = [0, 0]
        for p in self.players.values():
            if not p.is_bot and not p.choosing and p is not skip:
                counts[p.team] += 1
        return counts

    def team_bots(self):
        counts = [0, 0]
        for p in self.bots():
            counts[p.team] += 1
        return counts

    def bots_wanted(self, people):
        """Ile botów ma grać przy tylu ludziach. W trybach drużynowych samotny człowiek zawsze ma przeciwnika,
        jeśli serwer ma choć jedno miejsce na bota."""
        wanted = max(0, self.bot_slots - people)
        if self.teamplay and people == 1 and self.bot_slots:
            wanted = max(1, wanted)
        return wanted

    def allowed_gap(self, people):
        """O ilu ludzi może być więcej w jednej drużynie. Gdy drużyny dobiera serwer: o 1. Gdy wybierają je gracze, różnicę
        mogą wyrównać boty (np. 2 kolegów razem przeciw 2 botom), byle całe drużyny różniły się najwyżej o 1 misia."""
        return 1 + (self.bots_wanted(people) if self.team_choice else 0)

    def team_open(self, team, me=None):
        """Czy gracz me (albo ktoś nowy) może wejść do tej drużyny."""
        people = self.team_people(skip=me)
        if people[team] <= people[1 - team]:
            return True                            # do mniej licznej (albo równej) zawsze
        return people[team] + 1 - people[1 - team] <= self.allowed_gap(sum(people) + 1)

    def choose_team(self, me=None):
        """Drużyna dla gracza: ta, w której jest mniej ludzi; przy remisie mniej misiów, potem los."""
        people, bots = self.team_people(skip=me), self.team_bots()
        order = [(people[t], people[t] + bots[t], random.random(), t) for t in (TEAM_BROWN, TEAM_POLAR)]
        return min(order)[-1]

    def bot_targets(self, people, count):
        """Ile z count botów ma grać w każdej drużynie, żeby drużyny (ludzie + boty) były równe albo różniły się
        o 1. Przy nieparzystej liczbie misiów – tak, żeby jak najmniej botów zmieniało drużynę."""
        now, total = self.team_bots(), sum(people) + count
        options = []
        for size in (total // 2, total - total // 2):
            brown = max(0, min(count, size - people[TEAM_BROWN]))
            options.append((abs(brown - now[TEAM_BROWN]) + abs(count - brown - now[TEAM_POLAR]), random.random(), brown))
        brown = min(options)[-1]
        return [brown, count - brown]

    def uneven_team(self):
        """Drużyna, w której jest za dużo ludzi, albo None."""
        people = self.team_people()
        if abs(people[0] - people[1]) <= self.allowed_gap(sum(people)):
            return None
        return TEAM_BROWN if people[TEAM_BROWN] > people[TEAM_POLAR] else TEAM_POLAR

    def move_human(self, team):
        """Przenosi jednego człowieka z drużyny team do drugiej: najchętniej takiego, który nie niesie flagi ani bomby,
        potem takiego, który czeka na odrodzenie, potem tego, kto dołączył ostatni."""
        carrying = self.rules.carriers()
        people = [p for p in self.humans() if p.team == team and not p.choosing]
        self.move_to_other_team(min(people, key=lambda p: (p in carrying, p.alive, -p.id)))

    def move_to_other_team(self, p):
        """Serwer przenosi misia (człowieka albo bota) dla wyrównania drużyn; miś od razu stoi w nowej bazie."""
        self.rules.lost(p)
        p.team = 1 - p.team
        self.add_event(f"{p.shown} przechodzi do drużyny {TEAM_NAMES[p.team]} (wyrównanie drużyn)")
        if not p.waiting_map:
            self.rules.enter(p)

    def balance_teams(self, now):
        """Co tick w trybach drużynowych z odradzaniem (rundowe wyrównują drużyny przed rundą). Gdy ktoś wyszedł i ludzi w jednej drużynie jest za dużo, jeden z nich
        przechodzi do drugiej: przy swoim odrodzeniu (respawn_human), a najpóźniej po BALANCE_WAIT s.
        Gdy druga drużyna jest pusta – od razu, bo nie ma z kim grać."""
        team = self.uneven_team()
        if team is None:
            self.uneven_since = None
            return
        if self.uneven_since is None:
            self.uneven_since = now
        empty = not self.team_people()[1 - team] and not self.team_bots()[1 - team]
        if empty or now - self.uneven_since >= BALANCE_WAIT:
            self.move_human(team)
            self.sync_bots()

    def balance_now(self):
        """Początek rundy: drużyny są wyrównywane od razu."""
        while (team := self.uneven_team()) is not None:
            self.move_human(team)
        self.uneven_since = None
        self.sync_bots()

    def record_match(self):
        """Koniec meczu: wyniki do statystyki.json. Gracze bez nazwy („Wstydliwy_N”) to za każdym razem ktoś inny – pomijamy."""
        humans = [(same_name_key(p.name), p.name, p.played, p.score, p.deaths, p.captures)
                  for p in self.humans() if not p.name.startswith(SHY_NAME)]
        bots = [(p.played, p.score, p.deaths, p.captures) for p in self.bots()]
        self.stats.add_match(self.mode, humans, bots, self.bot_level)

    def skill_due(self):
        """Czy przed tą rundą autobalans ma wyrównać drużyny."""
        return bool(self.skill_every) and self.teamplay and self.stats.since >= self.skill_every

    def balance_by_skill(self):
        """Autobalans: co skill_every meczów, przed nową rundą, dzieli ludzi na drużyny o podobnej skuteczności (liczą się ludzie
        i boty), także wtedy, gdy drużyny wybierają gracze. Kto właśnie wybiera drużynę, nie jest jeszcze w żadnej – pomijamy go."""
        humans = [p for p in self.humans() if not p.choosing]
        if not self.skill_due() or len(humans) < 2:
            return
        keys = {p: same_name_key(p.name) for p in humans}
        skills, bot_skill = self.stats.skills(keys.values(), self.bot_level, self.mode, self.skill_every)
        moved, brown_bots, power = split_teams([(p, p.team, skills[keys[p]]) for p in humans],
                                               self.bots_wanted(len(humans)), bot_skill, self.allowed_gap(len(humans)))
        bots = self.bots()
        extra = self.team_bots()[TEAM_BROWN] - brown_bots      # boty dopełniają drużyny po cichu, bez napisów
        side = TEAM_BROWN if extra > 0 else TEAM_POLAR
        for p in moved + [b for b in bots if b.team == side][:abs(extra)]:
            p.team = 1 - p.team
        self.stats.balanced()
        self.log("Skuteczność (1.00 = średnia): " + ", ".join(f"{p.name} {skills[keys[p]]:.2f}" for p in humans)
                 + f"; bot {bot_skill:.2f}. Siła drużyn: {TEAM_NAMES[0]} {power[0]:.2f}, {TEAM_NAMES[1]} {power[1]:.2f}")
        if moved:
            names = ", ".join(p.shown for p in moved[:4]) + (f" i jeszcze {len(moved) - 4}" if len(moved) > 4 else "")
            self.add_event(f"Wyrównanie drużyn: {names} – zmiana drużyny")
        else:
            self.log("Drużyny są wyrównane – nikt nie zmienia drużyny")

    def respawn_or_move(self, p):
        """Odrodzenie po śmierci; gdy w drużynie jest za dużo ludzi, miś odradza się w drugiej."""
        if self.teamplay and not p.is_bot and self.uneven_team() == p.team:
            self.move_to_other_team(p)
            self.sync_bots()
        else:
            self.respawn(p)

    def ask_team(self, p):
        """Gracz ma wybrać drużynę; do tego czasu jego misia nie ma w grze."""
        self.rules.lost(p)
        p.choosing, p.alive = True, False
        p.choose_until = clock() + TEAM_PICK_TIME
        p.choose_limit = clock() + MENU_IDLE_TIMEOUT

    def update_choosing(self, p, now):
        """Kto nie wybrał drużyny w TEAM_PICK_TIME s, dostaje ją od serwera (z otwartym menu Esc i w czasie
        pobierania mapy czas nie biegnie, ale najdłużej do MENU_IDLE_TIMEOUT s)."""
        if p.waiting_map:
            p.choose_until, p.choose_limit = now + TEAM_PICK_TIME, now + MENU_IDLE_TIMEOUT
        elif p.in_menu and now < p.choose_limit:
            p.choose_until = max(p.choose_until, min(p.choose_limit, now + TEAM_PICK_TIME / 2))
        elif now >= p.choose_until:
            self.pick_team(p, -1)

    def pick_team(self, p, wanted):
        """Prośba gracza o drużynę: 0/1 albo -1 = losowo (serwer dobiera). Zamknięta drużyna – prośba przepada,
        a gra dostaje aktualny spis drużyn."""
        if not (self.teamplay and self.team_choice) or p.waiting_map:
            return
        if p.choosing:
            team = self.choose_team(me=p) if wanted == -1 else wanted
            if self.team_open(team, me=p):
                p.team, p.choosing = team, False
                self.join_game(p)
        elif wanted in (TEAM_BROWN, TEAM_POLAR) and wanted != p.team and self.team_open(wanted, me=p):
            # zmiana drużyny w trakcie gry: miś znika bez punktu karnego i odradza się w nowej bazie
            self.rules.lost(p)
            p.team = wanted
            if p.alive:
                p.alive = False
                p.respawn_at = clock() + (0.0 if self.mode in ROUND_MODES else RESPAWN_TIME)
                p.lose_weapons()
            self.add_event(f"{p.shown} zmienia drużynę na {TEAM_NAMES[p.team]}")
            self.sync_bots()
        self.send_teams(p)

    def send_teams(self, p):
        """Spis drużyn dla jednego gracza: czy ma teraz wybrać, do których może wejść, ilu tam ludzi i botów."""
        self.send(encode({
            "t": "teams", "ask": 1 if p.choosing else 0,
            "ok": [1 if self.team_open(t, me=p) else 0 for t in (TEAM_BROWN, TEAM_POLAR)],
            "h": self.team_people(), "b": self.team_bots(),
            "s": round(max(0.0, p.choose_until - clock()), 1) if p.choosing else 0,
        }), p.addr)

    def join_game(self, p):
        """Miś człowieka wchodzi do gry (od razu po połączeniu albo po wybraniu drużyny)."""
        self.rules.enter(p)
        team = f" (drużyna {TEAM_NAMES[p.team]})" if self.teamplay else ""
        self.add_move(p.name, f"{p.shown} wchodzi do gry{team}{p.join_note}")
        p.join_note = ""
        self.sync_bots(newcomer=p)
        self.restore_names()                 # np. „Gumiś 2” -> „Gumiś”, gdy ustąpił mu bot Gumiś

    def bench(self, p):
        """Miś czeka na następną rundę (tryby rundowe): nie ma go na mapie, a gracz ogląda kolegów."""
        p.lose_weapons()
        p.alive, p.hp, p.respawn_at = False, 0, 0.0
        p.x, p.y, p.z = self.map.team_spawns[p.team][0]

    def clear_floor(self):
        """Nowa runda: rzeczy znowu leżą na swoich kratkach, nie ma broni po zabitych ani lecących kul."""
        self.items_back = [0.0] * len(self.map.items)
        self.rockets, self.drops, self.smokes = [], [], []
        for p in self.players.values():
            p.gassed = False

    def pick_spawn(self, me):
        """Wybiera punkt odrodzenia (w trybach drużynowych – własnej drużyny) najdalej od żywych przeciwników."""
        points = self.map.team_spawns[me.team] if self.teamplay else self.map.spawn_points
        others = [p for p in self.players.values() if self.enemies(me, p) and p.alive]
        # punkt zajęty przez innego misia (np. kolegę z drużyny) tylko w ostateczności –
        # inaczej misie odrodzone jeden w drugim odpychają się nawzajem
        taken = [(p.x, p.y, p.z) for p in self.players.values() if p is not me and p.alive]

        def free(sp):
            return all(math.hypot(sp[0] - tx, sp[1] - ty) >= BEAR_SPACING or abs(sp[2] - tz) >= BEAR_HEIGHT
                       for tx, ty, tz in taken)

        def score(sp):
            far = min(math.hypot(sp[0] - o.x, sp[1] - o.y, (sp[2] - o.z) * 0.5) for o in others) if others else 0.0
            return (free(sp), far + random.random())
        return max(points, key=score)

    def respawn(self, p):
        p.lose_weapons()                                       # nowe życie – tylko psikacz
        p.x, p.y, spawn_z = self.pick_spawn(p)
        p.a = random.uniform(-math.pi, math.pi)
        p.z, p.p = self.map.ground_height(p.x, p.y, spawn_z), 0.0
        p.hp = MAX_HP
        p.alive, p.using = True, False
        p.spawn_id += 1
        p.last_move = p.last_active = clock()   # po odrodzeniu znowu pełne IDLE_TIMEOUT s
        p.idle_ref = None
        p.behind_since, p.fix_waits, p.run_left = None, False, RUN_SPARE
        if p.brain:
            p.brain.reset()

    # --- boty -----------------------------------------------------------
    def bots(self):
        return [p for p in self.players.values() if p.is_bot]

    def free_name(self, wanted, me=None):
        """Nick dla człowieka: bez przedrostka „Bot-”, a gdy ktoś już gra pod tym nickiem
        (albo bardzo podobnym) – z kolejnym numerem: „Miś”, „Miś 2”, „Miś 3”…"""
        base = honest_name(wanted)
        taken = {same_name_key(p.name) for p in self.players.values() if p is not me}
        if not base:                     # 0.0.6.40: pusta nazwa – „Wstydliwy_1”, „Wstydliwy_2”… (pierwszy wolny numer)
            for n in range(1, 1000):
                if same_name_key(f"{SHY_NAME}{n}") not in taken:
                    return f"{SHY_NAME}{n}"
        if same_name_key(base) not in taken:
            return base
        for n in range(2, 100):
            suffix = f" {n}"
            name = base[:settings.NAME_LIMIT - len(suffix)].rstrip() + suffix
            if same_name_key(name) not in taken:
                return name
        return f"Miś {self.next_id}"

    @staticmethod
    def wanted_base(wanted, name):
        """Nick, o który gracz prosił (bez „Bot-”); pusty, gdy dostał losowe imię misia."""
        base = honest_name(wanted)
        return base if base else name

    def find_ghost(self, addr, wanted, session):
        """Gracz, którego może przejąć nowe „hello” z adresu addr (inny port niż jego):
        - ta sama gra (ten sam identyfikator sesji) z tego samego komputera – zawsze;
        - gra uruchomiona ponownie po awarii: ten sam komputer, ten sam nick, a ze starej gry
          od ponad GHOST_SILENCE s nic nie przychodzi (żywa gra wysyła ruch 30 razy na sekundę)."""
        now = clock()
        base = honest_name(wanted)
        best = None
        for q in self.players.values():
            if q.is_bot or q.addr == addr or q.addr[0] != addr[0]:
                continue
            if session and q.session == session:
                return q
            if not base or same_name_key(q.wanted or q.name) != same_name_key(base):
                continue
            if now - q.last_seen > GHOST_SILENCE and (best is None or q.last_seen < best.last_seen):
                best = q
        return best

    def take_over(self, p, addr, wanted, session):
        """Nowe połączenie przejmuje misia ducha: wynik, drużyna, flaga i miejsce na mapie zostają."""
        old = p.addr
        del self.players[old]
        p.addr = addr
        self.players[addr] = p
        p.session = session
        p.last_seen = p.last_move = p.last_active = clock()
        p.idle_ref = None
        p.behind_since, p.fix_waits = None, False
        p.pings.clear()
        p.lags.clear()
        p.shot_seq = None                     # nowa gra liczy strzały od nowa
        p.input_seq = None                    # ...i pakiety też
        p.gas_seq = None
        p.new_name = wanted                   # 0.5.0.4: ten sam limit zmian nicku co w czasie gry
        self.rename_waiting(p, p.last_seen)
        if p.last_seen - p.back_at >= BACK_EVERY:
            p.back_at = p.last_seen
            self.log(f"{p.shown}: nowe połączenie {addr[0]}:{addr[1]} (było :{old[1]}) – przejmuje swojego misia")
            self.add_move(p.name, f"{p.shown} wraca do gry")
        self.map_ready(p)                     # 0.3.0.12: stara gra mogła paść, zanim wczytała nową mapę

    def map_ready(self, p):
        """Gra gracza ma już mapę serwera: miś, który czekał na nią po głosowaniu, wchodzi do gry."""
        if p.waiting_map:
            p.waiting_map = False
            if not p.choosing:
                self.rules.enter(p)

    def restore_names(self):
        """Gracz z dopisanym numerem („Kasia 2”) odzyskuje swój nick, gdy ten się zwolni."""
        for q in self.humans():
            if not q.wanted or q.name == q.wanted:
                continue
            new = self.free_name(q.wanted, me=q)
            if new == q.wanted:
                self.add_event(f"{q.shown} odzyskuje swój nick: {new}")
                q.name = new

    @staticmethod
    def renamed_note(wanted, name):
        """Dopisek w zdarzeniach, gdy gracz dostał inny nick niż chciał."""
        if not wanted or wanted == name:
            return ""
        stripped = honest_name(wanted)
        if stripped == name and strip_vip_tag(wanted) != wanted:
            return f" (jako „{name}” – dopisek [VIP] daje tylko serwer)"
        if settings.strip_admin_word(wanted) != wanted:
            return f" (jako „{name}” – nie wolno udawać administratora)"
        if stripped == name:
            return f" (jako „{name}” – przedrostek „Bot-” mają tylko boty)"
        if not stripped:
            return f" (jako „{name}”)"
        return f" (jako „{name}” – nick „{stripped}” jest zajęty)"

    def humans(self):
        return [p for p in self.players.values() if not p.is_bot]

    def add_bot(self, team=None):
        """Nowy bot z pierwszym wolnym imieniem z BOT_NAMES – z przedrostkiem „Bot-” albo bez (bot_prefix).
        Imię zajęte przez człowieka (np. „Gumiś”, gdy boty są bez przedrostka) jest pomijane."""
        prefix = "Bot-" if self.bot_prefix else ""
        used = {same_name_key(p.name) for p in self.players.values()}
        free = [n for n in BOT_NAMES if same_name_key(prefix + n) not in used]
        if free:
            name = prefix + free[0]
        else:
            name = f"Bot-{self.next_id}" if self.bot_prefix else f"Miś {self.next_id}"
        p = Player(self.next_id, name, ("bot", self.next_id),
                   self.choose_team() if team is None else team, self.map.spawn_points[0],
                   functools.partial(BotBrain, game_map=self.map))
        self.next_id += 1
        self.players[p.addr] = p
        self.rules.enter(p)
        team = f" (drużyna {TEAM_NAMES[p.team]})" if self.teamplay else ""
        self.add_event(f"{p.shown} wchodzi do gry{team}")

    def remove_bot(self, newcomer=None, team=None):
        """Usuwa bota (z drużyny team, jeśli podana); najchętniej takiego, który nie niesie flagi ani bomby."""
        everyone = self.bots()
        bots = [b for b in everyone if team is None or b.team == team]
        carrying = self.rules.carriers()
        bots.sort(key=lambda b: (b in carrying, b.id))
        bot = bots[-1] if all(b in carrying for b in bots) else bots[0]
        if newcomer is not None and newcomer.wanted:
            # 0.0.6.37: bot o imieniu, które chce gracz (boty bez „Bot-”), ustępuje pierwszy – gracz dostaje swój nick
            key = same_name_key(newcomer.wanted)
            same = [b for b in everyone if b not in carrying and same_name_key(b.name) == key]
            if same:
                bot = same[0]
        who = f" graczowi {newcomer.shown}" if newcomer else ""
        self.remove(bot.addr, f"{bot.name} ustępuje miejsca{who}")

    def sync_bots(self, newcomer=None):
        """Pilnuje, żeby botów było: miejsca na boty minus liczba ludzi, a w trybach drużynowych – żeby dopełniały
        drużyny ludzi do równych (różnica najwyżej 1 miś). W trybach rundowych boty zmieniają się dopiero przed następną rundą."""
        if not self.rules.open:
            return
        people = self.team_people()
        wanted = self.bots_wanted(sum(people))
        if not self.teamplay:
            while len(self.bots()) > wanted:
                self.remove_bot(newcomer)
            while len(self.bots()) < wanted:
                self.add_bot()
            return
        while True:
            target, now = self.bot_targets(people, wanted), self.team_bots()
            extra = [now[t] - target[t] for t in (TEAM_BROWN, TEAM_POLAR)]    # o ile botów za dużo w drużynie
            fullest = TEAM_BROWN if extra[TEAM_BROWN] >= extra[TEAM_POLAR] else TEAM_POLAR
            if sum(now) > wanted:
                self.remove_bot(newcomer, fullest)
            elif sum(now) < wanted:
                self.add_bot(1 - fullest)
            elif extra[fullest] > 0:
                carrying = self.rules.carriers()
                self.move_to_other_team(min((b for b in self.bots() if b.team == fullest),
                                            key=lambda b: (b in carrying, b.alive, -b.id)))
            else:
                return

    # --- koniec rundy i głosowanie ----------------------------------------
    def end_round(self, text, team=-1):
        now = clock()
        self.round_over, self.winner, self.round_text = True, team, text
        self.round_ended = now
        self.phase, self.phase_until = "end", now + VOTE_DELAY
        self.record_match()
        self.load_maps()                             # mogły dojść nowe pliki
        self.add_event(text)

    def load_maps(self):
        """Zaczyna zbierać w tle spis map do głosowania (przy starcie serwera i po każdej rundzie)."""
        if self.map_job is None:
            self.map_job = Background(self.map_source, *([] if self.vote_maps is None else [self.vote_maps]))

    def maps_ready(self):
        """Odbiera wynik load_maps; False = jeszcze się wczytują."""
        if self.map_job is not None and self.map_job.done:
            if self.map_job.result is not None:      # None = błąd: zostaje poprzednia lista
                self.maps = self.map_job.result
            self.map_job = None
        return self.map_job is None

    def voters(self):
        """Kto głosuje: ludzie, którzy są w grze (boty nie głosują, pobierający mapę i wybierający drużynę też nie)."""
        return [p for p in self.humans() if not p.away]

    def update_round_end(self, now):
        """Po rundzie (0.1.2.2): najpierw głosowanie na tryb gry, potem na mapę pasującą do tego trybu."""
        voters = self.voters()
        if self.phase == "end":
            if now < self.phase_until:
                return
            if voters:
                if self.maps_ready() or now >= self.phase_until + MAPS_WAIT:
                    self.start_mode_vote(now)
            elif now >= self.round_ended + ROUND_END_PAUSE:
                self.restart_round()                 # same boty: bez głosowania, ta sama mapa i tryb
            return
        if self.phase == "load":
            job, choice, mode = self.prepare_job
            if job.done:
                self.prepare_job = None
                if job.result is None:               # nie powinno się zdarzyć – gramy dalej na tej samej mapie
                    self.log(f"Nie udało się przygotować mapy {choice.name} – mapa zostaje")
                    mode = self.mode
                else:
                    self.switch_map(*job.result)
                self.start_next_round(mode)
            return
        vote = self.vote
        if vote is None or (now < vote.until and not vote.everyone_voted(voters)):
            return
        i, count = vote.winner(voters)
        if vote.kind == "mode":
            mode = vote.values[i]
            if not count:                            # nikt nie zagłosował: tryb się nie zmienia
                mode = self.mode if self.mode in vote.values else vote.values[0]
            self.add_event(f"Tryb gry: {MODE_NAMES[mode]} ({votes_word(count)})" if count else
                           f"Nikt nie zagłosował – tryb zostaje: {MODE_NAMES[mode]}")
            self.start_map_vote(now, mode)
            return
        stays = vote.values[0][0] == self.map_package.sha   # opcja 1 to „Nie zmieniaj” (obecna mapa)
        if not count and stays:
            i = 0                                    # nikt nie zagłosował: mapa zostaje
        self.next_map = vote.values[i]
        sha, game_map, _ = self.next_map
        if not count:
            self.add_event(f"Nikt nie zagłosował – mapa zostaje: {game_map.name}" if i == 0 and stays else
                           f"Nikt nie zagłosował – losuję mapę: {game_map.name}")
        elif sha == self.map_package.sha:
            self.add_event(f"Mapa zostaje: {game_map.name} ({votes_word(count)})")
        else:
            self.add_event(f"Następna mapa: {game_map.name} ({votes_word(count)})")
        self.finish_vote(vote.mode)

    def map_pool(self):
        """[(skrót, mapa, tryby)]: obecna mapa (GameMap, pierwsza, gdy da się na niej grać) i wszystkie inne mapy serwera (MapFile).
        Gdy właściciel wybrał mapy do losowania (0.3.0.9) – tylko one; obecna też tylko wtedy, gdy jest wśród nich.
        Gdyby wszystkie wybrane pliki zniknęły, gra zostaje na obecnej mapie."""
        if self.vote_maps is not None and self.maps:
            return list(self.maps)
        here = self.map_package.sha
        modes = mapa.playable_modes(self.map)
        current = [(here, self.map, modes)] if modes else []
        return current + [entry for entry in self.maps if entry[0] != here]

    def start_mode_vote(self, now):
        """Głosowanie na tryb: tylko tryby, w które da się grać na choć jednej mapie. Jeden taki tryb – bez głosowania."""
        pool = self.map_pool()
        if not pool:
            self.restart_round()
            return
        modes = [m for m in MAP_MODES if any(m in entry[2] for entry in pool)]
        if len(modes) == 1:
            if modes[0] != self.mode:
                self.add_event(f"Tryb gry: {MODE_NAMES[modes[0]]}")
            self.start_map_vote(now, modes[0])
            return
        self.vote_seq += 1
        self.vote = Vote("mode", self.vote_seq, [MODE_NAMES[m] for m in modes], modes, now + VOTE_TIME)
        self.phase = "mode"

    def start_map_vote(self, now, mode):
        """Pierwsza opcja to „Nie zmieniaj” (obecna mapa, gdy pasuje do trybu), pod nią VOTE_MAPS losowych innych
        map z tym trybem (gdy obecna nie pasuje – o jedną więcej). Mniej map – tyle, ile jest."""
        here = self.map_package.sha
        pool = [entry for entry in self.map_pool() if mode in entry[2]]
        stay = [entry for entry in pool if entry[0] == here]
        others = [entry for entry in pool if entry[0] != here]
        options = stay + random.sample(others, min(VOTE_MAPS + (0 if stay else 1), len(others)))
        if len(options) <= 1:                        # nie ma z czego wybierać
            self.next_map = options[0] if options else (here, self.map, [mode])
            if self.next_map[0] != here:
                self.add_event(f"Następna mapa: {self.next_map[1].name}")
            self.finish_vote(mode)
            return
        labels = [m.name[:40] for _, m, _ in options]
        if stay:
            labels[0] = f"Nie zmieniaj ({self.map.name})"[:40]
        self.vote_seq += 1
        self.vote = Vote("map", self.vote_seq, labels, options, now + VOTE_TIME)
        self.vote.mode = mode                        # tryb wybrany chwilę wcześniej
        self.phase = "map"
        self.log("Głosowanie na mapę: " + ", ".join(m.name for _, m, _ in options))

    def finish_vote(self, mode):
        sha, choice, _ = self.next_map
        self.vote = self.next_map = None
        if sha != self.map_package.sha:              # wczytanie i przygotowanie dużej mapy trwa – robi to osobny wątek
            self.phase, self.prepare_job = "load", (Background(load_next_map, choice, mode), choice, mode)
        else:
            self.start_next_round(mode)

    def change_map(self, choice, mode):
        """Komendy map i mode (0.3.0.25): kończy rundę bez wyniku i bez głosowania. Nową mapę (MapFile) wczytuje osobny wątek;
        obecna zaczyna grę od nowa od razu."""
        self.vote = self.next_map = None
        self.add_event(f"Administrator zmienia grę: {choice.name}, {MODE_NAMES[mode].lower()}")
        if choice.sha == self.map_package.sha:
            self.start_next_round(mode)
            return
        self.round_over, self.winner, self.round_text = True, -1, f"Następna mapa: {choice.name}"
        self.round_ended = clock()
        self.phase, self.prepare_job = "load", (Background(load_next_map, choice, mode), choice, mode)

    def start_next_round(self, mode):
        """Nowa runda po głosowaniu, na mapie, która już jest gotowa."""
        if mode != self.mode:
            had_teams = self.teamplay
            self.set_mode(mode)                      # napis o trybie był już po głosowaniu na tryb
            # autobalans wypada teraz: drużyny dzieli serwer, a nie gracze
            ask = self.team_choice and not had_teams and (not self.skill_due() or len(self.humans()) < 2)
            for p in self.humans():
                if not self.teamplay:
                    p.choosing = False
                elif ask:                            # 0.1.1.0: w „każdy na każdego” drużyn nie było – gracze
                    self.ask_team(p)                 # wybierają teraz (flagi <-> walka drużynowa: drużyny zostają)
        self.restart_round()

    def switch_map(self, game_map, package):
        """Nowa mapa w trakcie działania serwera (po głosowaniu). Ludzie pobierają ją tak jak przy wejściu
        na serwer; do czasu, aż ją mają, ich misiów nie ma w grze. package – wynik prepare_map (policzony wcześniej w tle)."""
        self.map = game_map
        self.map_package = package
        self.set_mode(self.mode)
        self.clear_floor()
        for p in self.players.values():
            if p.is_bot:
                p.brain = BotBrain(p, game_map=game_map)
            else:
                p.waiting_map = True
                p.alive = False
        self.log(f"Mapa: {game_map.name} ({game_map.width}x{game_map.height}, skrót {self.map_package.sha[:8]})")

    def restart_round(self):
        self.winner = -1
        self.prepare_job = None
        self.round_over, self.round_text, self.phase, self.vote = False, "", None, None
        self.team_score = [0, 0]
        self.clear_floor()
        self.set_mode(self.mode)
        if self.teamplay:
            self.balance_by_skill()
            self.balance_now()
        for p in self.players.values():
            p.score = p.deaths = p.captures = 0
            p.played = 0.0
        self.rules.begin()

    # --- obsługa wiadomości ---------------------------------------------
    # --- wejście do gry (0.3.0.17) ----------------------------------------
    def token(self, addr):
        """Znacznik gry spod adresu addr. Zna go tylko ktoś, kto naprawdę odbiera pakiety pod tym adresem, więc nikt nie wejdzie
        (i nie zamówi mapy) na cudzy adres ani nie podszyje się pod gracza. Liczony z adresu, więc nic nie trzeba pamiętać."""
        return hmac.new(self.secret, f"{addr[0]}:{addr[1]}".encode(), "sha256").hexdigest()[:16]

    def answer_stranger(self, msg, size, addr):
        """Odpowiedź komuś, kto jeszcze nie pokazał znacznika: nigdy większa niż jego pakiet – inaczej serwer pomagałby
        zasypywać danymi cudzy adres."""
        data = encode(msg)
        if len(data) <= size:
            self.send(data, addr)

    @staticmethod
    def version_refusal():
        # gra czyta z tego tekstu numer wersji (siec.rejected_version), więc nie zmieniać go bez potrzeby
        return {"t": "reject", "why": f"Inna wersja gry (serwer {GAME_VERSION})"}

    def map_too_new(self, msg):
        """Czy gra nie wczyta mapy serwera. "mf" = najnowszy format mapy, jaki zna gra; 0.4.0.0 go nie podaje i zna 6."""
        known = msg.get("mf", PLAIN_MAP_VERSION)
        return (known if isinstance(known, int) else PLAIN_MAP_VERSION) < self.map_package.format

    @staticmethod
    def proof_fits(key, proof, token):
        return isinstance(proof, str) and hmac.compare_digest(proof.encode("utf-8", "replace"), password_proof(key, str(token)).encode())

    def password_fits(self, msg):
        return not self.password_key or self.proof_fits(self.password_key, msg.get("pw"), msg.get("k"))

    def judge_proof(self, key, proof, msg, addr, tries, now, what):
        """Ocena hasła (do gry albo VIP), ze wspólną ochroną przed zgadywaniem. tries: złe próby z adresów IP przy tym haśle.
        Zwraca ("ok" | "ask" = gra nie podała hasła | "wrong" | "wait", ile sekund przerwy)."""
        wrong = tries.get(addr[0])
        if wrong is not None and now < wrong[3]:
            return "wait", math.ceil(wrong[3] - now)
        if self.proof_fits(key, proof, msg.get("k")):
            tries.pop(addr[0], None)
            return "ok", 0
        if not isinstance(proof, str) or not proof:
            return "ask", 0
        if wrong is None:
            for ip in [ip for ip, w in tries.items() if now - w[2] >= PASSWORD_MEMORY]:
                del tries[ip]
            wrong = tries[addr[0]] = [0, "", now, 0.0]
        elif now - wrong[2] >= PASSWORD_MEMORY:
            wrong[0] = 0
        if proof != wrong[1]:                       # ten sam pakiet drugi raz to nie następna próba
            wrong[0] += 1
            wrong[1] = proof[:32]
        wrong[2] = now
        if wrong[0] >= WRONG_PASSWORDS:
            wrong[0], wrong[1], wrong[3] = 0, "", now + PASSWORD_PAUSE
            self.log(f"{WRONG_PASSWORDS} złych haseł{what} z adresu {addr[0]} – przerwa {int(PASSWORD_PAUSE)} s")
            return "wait", int(PASSWORD_PAUSE)
        return "wrong", 0

    def check_password(self, msg, addr, now):
        """Czy wpuścić nową grę; jeśli nie, odpowiada jej: podaj hasło, złe hasło albo poczekaj."""
        if not self.password_key:
            return True
        verdict, seconds = self.judge_proof(self.password_key, msg.get("pw"), msg, addr, self.wrong_passwords, now, "")
        if verdict != "ok":
            self.send(encode(self.signed({"t": "reject", "pw": verdict, **({"s": seconds} if seconds else {})})), addr)
        return verdict == "ok"

    def check_vip(self, msg, addr, now):
        """0.5.4.0: co z hasłem VIP w "hello": jak judge_proof, a "" = serwer nie ma hasła VIP. Gra bez hasła VIP dostaje „ask”
        także w czasie przerwy po złych hasłach, bo przerwa dotyczy tylko tych, którzy je podają."""
        if not self.vip_key:
            return "", 0
        if not msg.get("vip"):
            return "ask", 0
        return self.judge_proof(self.vip_key, msg["vip"], msg, addr, self.wrong_vips, now, " VIP")

    def no_room(self, addr, vip=False):
        """Dlaczego nie ma miejsca dla nowego gracza spod addr; "" = jest. Gry z tego samego komputera co serwer nie mają
        limitu na adres (testy, bot.py). VIP (0.5.4.0) też go nie ma, a na pełnym serwerze zajmie miejsce kogoś, kto nie jest VIP-em."""
        humans = self.humans()
        if len(humans) >= self.max_players:
            if not vip:
                return f"Serwer jest pełny (graczy: {self.max_players}). Spróbuję znowu za chwilę."
            if all(p.vip for p in humans):
                return "Serwer jest pełny, a wszyscy gracze to VIP-y. Spróbuję znowu za chwilę."
        if not vip and not is_loopback(addr[0]) and sum(p.addr[0] == addr[0] for p in humans) >= self.max_per_address:
            return f"Z Twojego domu (adresu IP) gra już {self.max_per_address} graczy i więcej się nie zmieści."
        return ""

    def refuse_full(self, addr, why, vip, seconds):
        """Nie ma miejsca. Gra 0.5.4.0 zapyta o hasło VIP ("vip"), starsza pokaże tylko powód i sama spróbuje znowu."""
        ask = {}
        if vip in ("ask", "wrong", "wait"):
            ask = {"vip": vip, **({"s": seconds} if seconds else {}), **({} if len(self.humans()) >= self.max_players else {"home": 1})}
        self.send(encode(self.signed({"t": "reject", "why": why, "full": 1, **ask})), addr)

    def free_seat(self, name):
        """Miejsce dla VIP-a na pełnym serwerze: wylatuje losowy gracz bez statusu VIP. Jeden za jednego, także wtedy, gdy
        administrator zmniejszył limit_graczy w czasie gry."""
        humans = self.humans()
        others = [p for p in humans if not p.vip]
        if len(humans) >= self.max_players and others:
            self.throw_out(random.choice(others), VIP_MESSAGE, f"ustępuje miejsca graczowi VIP ({name})")

    # --- limit wejść (0.5.0.4) ---------------------------------------------
    def join_supply(self, ip, now, back=False):
        """(ile razy można teraz wejść z tego adresu IP, ile wejść na minutę przybywa). Pełny zapas to dwie minuty, więc cała klasa
        wejdzie naraz i jeszcze raz wróci, a ktoś, kto wchodzi i wychodzi bez przerwy, szybko go zużyje. back = osobny, taki sam zapas powrotów po zerwanym połączeniu."""
        rate = self.join_limit * self.max_per_address
        top = rate * JOIN_REFILL / 60
        supply, since = self.visits.get((ip, back), (top, now))
        return min(top, supply + (now - since) * rate / 60), rate

    def join_wait(self, addr, session, now):
        """Za ile sekund wpuścimy nowego gracza spod addr; 0 = już. Gry z komputera serwera nie mają limitu (jak w no_room)."""
        if not self.join_limit or is_loopback(addr[0]) or self.lost_lately(addr, session, now):
            return 0
        supply, rate = self.join_supply(addr[0], now)
        return 0 if supply >= 0.999 else math.ceil((1 - supply) * 60 / rate)

    def lost_lately(self, addr, session, now):
        """Czy to gra, której niedawno zerwało połączenie. Zapas powrotów wystarcza dla całej klasy, a kto udaje zerwane
        połączenia, też go w końcu zużyje i zostaje mu zwykły limit."""
        return bool(session) and now - self.lost.get((addr[0], session), -LOST_MEMORY) < LOST_MEMORY and self.join_supply(addr[0], now, True)[0] >= 0.999

    def count_join(self, p, now):
        """Nowy gracz wszedł do gry: zużywa jedno wejście ze swojego adresu, chyba że wraca po zerwanym połączeniu."""
        if self.join_limit and not is_loopback(p.addr[0]):
            back = self.lost_lately(p.addr, p.session, now)
            supply, _ = self.join_supply(p.addr[0], now, back)
            self.visits = {key: visit for key, visit in self.visits.items() if now - visit[1] < JOIN_REFILL}
            self.visits[p.addr[0], back] = (supply - 1, now)
        self.lost.pop((p.addr[0], p.session), None)

    def remember_lost(self, p, now):
        """Zerwane połączenie: ta sama gra wróci bez zużywania limitu wejść."""
        self.lost = {key: t for key, t in self.lost.items() if now - t < LOST_MEMORY}
        if p.session:
            self.lost[p.addr[0], p.session] = now

    def keep_chat_times(self, p, now):
        """Gracz wychodzi: jego ostatnie wiadomości liczą się dalej, gdy ktoś wejdzie z tego samego adresu IP (take_chat_times)."""
        self.left_chats = [left for left in self.left_chats if now - left[3][-1] < CHAT_WINDOW]
        if p.chat_times and now - p.chat_times[-1] < CHAT_WINDOW:
            self.left_chats.append((p.addr[0], p.session, name_key(p.name), p.chat_times))

    def take_chat_times(self, p, now):
        """Nowy gracz przejmuje limit wiadomości po kimś, kto przed chwilą wyszedł z tego samego adresu IP: najchętniej po sobie samym,
        a jeśli nick i sesja są inne, po tym, kto pisał najwięcej. Zmiana nicku nic więc nie daje, a reszta klasy pisze bez przeszkód."""
        same_ip = [left for left in self.left_chats if left[0] == p.addr[0] and now - left[3][-1] < CHAT_WINDOW]
        if same_ip:
            mine = max(same_ip, key=lambda left: (bool(p.session) and left[1] == p.session, left[2] == name_key(p.name), len(left[3])))
            self.left_chats.remove(mine)
            p.chat_times = mine[3]

    def joins_text(self):
        return joins_text(self.join_limit, self.max_per_address)

    def signed(self, msg):
        """Wiadomość z nazwą serwera (0.3.0.24). Starsze gry tego pola nie znają i je pomijają."""
        return {**msg, "srv": self.name} if self.name else msg

    def name_banned(self, wanted):
        """Czy nick jest zablokowany. 0.4.0.7: także z dopisanym „Bot-”, bo serwer i tak go zdejmie („Bot-Psotnik” = „Psotnik”)."""
        return wanted in self.banned or honest_name(wanted) in self.banned

    def log_banned(self, addr, text):
        now = clock()
        if now - self.ban_logged.get(addr[0], -BAN_LOG_EVERY) >= BAN_LOG_EVERY:
            self.ban_logged = {ip: t for ip, t in self.ban_logged.items() if now - t < BAN_LOG_EVERY}
            self.ban_logged[addr[0]] = now
            self.log(text)

    def handle(self, msg, addr, size=None):
        """Jedna wiadomość od gry spod addr; size – ile bajtów miał pakiet."""
        t = msg.get("t")
        key = msg.get("k")
        if t == "hello" and msg.get("v") != PROTOCOL_VERSION:
            self.answer_stranger(self.version_refusal(), size or len(encode(msg)), addr)
            return
        if not isinstance(key, str) or not hmac.compare_digest(key.encode("utf-8", "replace"), self.token(addr).encode()):
            if t == "hello":                        # pierwszy pakiet: gra powtórzy go ze znacznikiem
                self.answer_stranger({"t": "token", "k": self.token(addr)}, size or len(encode(msg)), addr)
            return
        if addr[0] in self.banned_ips:              # zablokowany komputer: nie wpuszczamy, mapy też nie dajemy
            if t == "hello":
                self.send_ip_ban(addr)
                name = settings.clean_name(msg.get("name") or "") or "?"
                self.log_banned(addr, f"Zablokowany adres {addr[0]} („{name}”) próbuje wejść – nie wpuszczam")
            return
        p = self.players.get(addr)
        if t == "hello":
            if p is None:
                if not self.check_password(msg, addr, clock()):
                    return
                wanted = settings.clean_name(msg.get("name") or "")
                if self.name_banned(wanted):         # zablokowany nick – także z kropką, cyfrą, cyrylicą…
                    self.send_ban(addr)
                    self.log_banned(addr, f"Zablokowany nick „{wanted}” próbuje wejść – nie wpuszczam")
                    return
                session = clean_session(msg.get("sid"))
                ghost = self.find_ghost(addr, wanted, session)
                vip, vip_wait = self.check_vip(msg, addr, clock())
                full = self.no_room(addr, vip == "ok") if ghost is None else ""
                if full:                             # przed pobieraniem mapy, żeby nie czekać na darmo
                    self.refuse_full(addr, full, vip, vip_wait)
                    return
                wait = self.join_wait(addr, session, clock()) if ghost is None else 0
                if wait:                             # „full”: gra (też starsza) pokaże napis i sama spróbuje znowu
                    self.send(encode(self.signed({"t": "reject", "full": 1, "wait": wait,
                                                  "why": f"Za dużo wejść do gry z Twojego adresu IP. Wpuszczę Cię za {wait} s."})), addr)
                    self.log_banned(addr, f"Za dużo wejść do gry z adresu {addr[0]} („{wanted}”) – następne za {wait} s (limit_wejsc)")
                    return
                if msg.get("map") != self.map_package.sha:
                    if self.map_too_new(msg):
                        self.send(encode(self.signed(self.version_refusal())), addr)
                        return
                    # klient nie ma jeszcze naszej mapy: podajemy nazwę i skrót, resztę pobierze sam
                    # ("mapget"); do gry wejdzie dopiero z mapą – nikt nie strzela do pobierającego
                    self.send(encode(self.signed(self.map_package.info())), addr)
                    return
                p = ghost
                if p is not None:                    # ta sama gra albo gra uruchomiona ponownie po awarii
                    p.vip = vip == "ok"
                    self.take_over(p, addr, wanted, session)
                    self.send_welcome(p, vip)
                    return
                if vip == "ok":                      # dopiero teraz, gdy gra ma już mapę i na pewno wchodzi
                    self.free_seat(honest_name(wanted) or "bez nazwy")
                name = self.free_name(wanted)        # bez „Bot-”, zajęty nick dostaje numer
                p = Player(self.next_id, name, addr, self.choose_team(), self.map.spawn_points[0])
                p.session, p.wanted = session, self.wanted_base(wanted, name)
                p.vip = vip == "ok"
                p.join_note = self.renamed_note(wanted, name)
                self.next_id += 1
                self.players[addr] = p
                self.count_join(p, p.last_seen)
                self.take_chat_times(p, p.last_seen)
                self.mutes.meet(p, self.humans())
                self.left.back(p.name, addr[0])
                self.log(f"Wejście: „{p.name}”, adres IP {addr[0]}" + (" (wyciszony)" if p.mute else ""))      # tylko dziennik: gracze adresów nie widzą
                if self.teamplay and self.team_choice:    # 0.1.1.0: najpierw okienko wyboru drużyny
                    self.ask_team(p)
                    self.log(f"{p.shown} łączy się i wybiera drużynę")
                else:
                    self.join_game(p)
            else:
                p.last_seen = clock()
                if msg.get("map") != self.map_package.sha:
                    if self.map_too_new(msg):        # po głosowaniu weszła mapa, której ta gra nie wczyta
                        self.send(encode(self.signed(self.version_refusal())), addr)
                        self.remove(addr, f"{p.shown} wychodzi (gra jest za stara na tę mapę)")
                        self.sync_bots()
                        return
                    # po głosowaniu serwer ma nową mapę: gracz pobiera ją jak przy wejściu na serwer
                    self.send(encode(self.signed(self.map_package.info())), addr)
                    return
                self.map_ready(p)
                vip, _ = self.check_vip(msg, addr, clock())      # hasło VIP można też wpisać w czasie gry
                if vip == "ok" and not p.vip:
                    p.vip = True
                    self.log(f"{p.shown} ma teraz status VIP")
            self.send_welcome(p, vip)
        elif t == "mapget":
            if p is not None:
                p.last_seen = clock()                 # pobiera nową mapę po głosowaniu – nie wyrzucamy
            elif not self.password_fits(msg):
                return                                # mapa też jest tylko dla tych, którzy znają hasło
            self.send_map_parts(msg, addr)
        elif p is None:
            return
        elif t == "input":
            p.last_seen = clock()
            self.apply_input(p, msg)
        elif t == "pong":
            sent = p.pings.pop(msg.get("n"), None) if isinstance(msg.get("n"), int) else None
            if sent is not None:
                p.lags.append(clock() - sent)
        elif t == "name":
            wanted = settings.clean_name(msg.get("name", ""))
            if self.name_banned(wanted):
                self.add_event(f"{p.shown} zmienia nazwę na zablokowaną i wylatuje z gry")
                self.kick(p)
            else:                                  # 0.0.6.40: także pusta nazwa (dostaje „Wstydliwy_N”)
                p.new_name = wanted                # 0.3.0.17: najwyżej raz na RENAME_EVERY s; liczy się ostatnia prośba
                self.rename_waiting(p, clock())
        elif t == "vote":
            vote, i = self.vote, msg.get("i")
            if vote is not None and msg.get("id") == vote.id and not p.away and \
                    isinstance(i, int) and not isinstance(i, bool) and 0 <= i < len(vote.values):
                p.last_seen = clock()
                vote.ballots[p.id] = i
        elif t == "team":                          # 0.1.1.0: wybór albo zmiana drużyny
            wanted = msg.get("i")
            if isinstance(wanted, int) and not isinstance(wanted, bool) and wanted in (-1, TEAM_BROWN, TEAM_POLAR):
                p.last_seen = clock()
                self.pick_team(p, wanted)
        elif t == "chat":
            p.last_seen = clock()
            self.take_chat(p, msg, clock())
        elif t == "bye":
            self.remove(addr, f"{p.shown} wychodzi")
            self.sync_bots()

    def send_welcome(self, p, vip):
        """Powitanie. "vip" (0.5.4.0; nie ma go, gdy serwer nie ma hasła VIP): "ok" = gracz jest VIP-em, "ask" = może nim zostać,
        "wrong" albo "wait" = podał złe hasło VIP (wchodzi jako zwykły gracz, a jego gra to hasło zapomni)."""
        extra = {"vip": "ok" if p.vip else vip} if vip else {}
        self.send(encode(self.signed({"t": "welcome", "id": p.id, "m": self.mode, "map": self.map_package.sha, **extra})), p.addr)

    def take_chat(self, p, msg, now):
        """Wiadomość gracza do wszystkich (0.3.0.27). Gra powtarza ją, aż dostanie odpowiedź: "ok" 1 = przyjęta,
        0 = za dużo wiadomości naraz. Treść nie trafia do dziennika. Gdy wiadomości są wyłączone albo gracz jest wyciszony, odpowiada mu
        „Serwer”, zwykłą wiadomością tylko do niego, więc rozumieją to też starsze gry."""
        number, text = msg.get("n"), msg.get("x")
        if not isinstance(number, int) or isinstance(number, bool) or not isinstance(text, str):
            return
        text = chat_text(text)
        if not text:
            return
        accepted, note = next(((ok, note) for n, ok, note in p.chat_done if n == number), (None, b""))
        if accepted is None:
            p.chat_times = [t for t in p.chat_times if now - t < CHAT_WINDOW]
            accepted = len(p.chat_times) < self.chat_limit
            closed = "Wiadomości są na tym serwerze wyłączone." if not self.chat_on else \
                "Administrator wyciszył Twoje wiadomości. Nikt ich nie widzi." if self.mutes.holds(p) else ""
            if accepted:
                p.chat_times.append(now)
                self.chat_id += 1
            if accepted and closed:
                note = encode({"t": "chat", "id": self.chat_id, "who": "Serwer", "tm": None, "x": closed})
            elif accepted:
                p.last_active = now                # kto pisze, ten nie jest bezczynny
                self.chats.append((encode({"t": "chat", "id": self.chat_id, "who": p.shown, "tm": p.team, "x": text}),
                                   [self.tick + 1 + later for later in CHAT_REPEAT]))
            p.chat_done.append((number, accepted, note))
        if note:
            self.send(note, p.addr)
        self.send(encode({"t": "chat", "n": number, "ok": 1 if accepted else 0}), p.addr)

    def send_chats(self):
        for data, ticks in self.chats:
            if self.tick >= ticks[0]:
                ticks.pop(0)
                for p in self.humans():
                    self.send(data, p.addr)
        self.chats = [chat for chat in self.chats if chat[1]]

    def rename_waiting(self, p, now):
        """Zmienia nick, o który prosił gracz, jeśli od poprzedniej zmiany minęło RENAME_EVERY s."""
        if p.new_name is None or now - p.renamed_at < RENAME_EVERY:
            return
        wanted, p.new_name = p.new_name, None
        if self.name_banned(wanted):               # zablokowany, gdy czekał
            return
        new = self.free_name(wanted, me=p)
        p.wanted = self.wanted_base(wanted, new)
        if new != p.name:
            self.add_event(f"{p.shown} zmienia nazwę na {new}{VIP_TAG if p.vip else ''}" + self.renamed_note(wanted, new))
            if p.mute is not None and p.mute.knows(p):      # wyciszony pod nowym nickiem to dalej on
                p.mute.names.add(same_name_key(new))
            p.name, p.renamed_at = new, now

    def measure_lag(self, p, now):
        """Mierzy opóźnienie gracza (tam i z powrotem) i mówi grze, ile wyszło ostatnio. Numer jest losowy, więc gra nie
        odpowie, zanim pytanie do niej dojdzie."""
        if now < p.next_ping:
            return
        p.next_ping = now + PING_EVERY
        p.pings = {n: t for n, t in p.pings.items() if now - t < 3.0}
        number = secrets.randbelow(10 ** 9)
        p.pings[number] = now
        self.send(encode({"t": "ping", "n": number, "ms": round(p.lags[-1] * 1000) if p.lags else -1}), p.addr)

    def send_map_parts(self, msg, addr):
        """Wysyła kawałki mapy, o które prosi klient (najwyżej MAP_REQUEST_PARTS naraz).
        Prośba o starą mapę (np. po [Restart] z inną mapą) dostaje w odpowiedzi opis nowej."""
        pack = self.map_package
        if msg.get("sha") != pack.sha:
            self.send(encode(self.signed(pack.info())), addr)
            return
        wanted = msg.get("i")
        if not isinstance(wanted, list):
            return
        sent = set()
        for i in wanted:
            if len(sent) >= MAP_REQUEST_PARTS:
                break
            if isinstance(i, int) and 0 <= i < len(pack.parts) and i not in sent:
                sent.add(i)
                self.send(encode(pack.chunk(i)), addr)

    def send(self, data, addr):
        """Wysyła pakiet; błąd sieci (np. na Windows: sieć nieosiągalna przy chwilowo wyłączonej karcie Wi-Fi)
        nie może zatrzymać serwera (0.1.0.0, problem 27) – pakiet po prostu przepada jak każdy zgubiony w UDP."""
        try:
            self.sock.sendto(data, addr)
            return True
        except OSError as exc:
            self.net_error("wysyłanie", exc)
            return False

    def net_error(self, what, exc):
        """Błąd gniazda: do dziennika najwyżej raz na NET_ERROR_LOG_EVERY s (seria błędów nie zaleje dziennika)."""
        self.net_errors += 1
        now = clock()
        if now - self.net_error_logged >= NET_ERROR_LOG_EVERY:
            more = f" (i {self.net_errors - 1} podobnych)" if self.net_errors > 1 else ""
            self.log(f"Błąd sieci ({what}): {exc}{more} – serwer działa dalej")
            self.net_error_logged, self.net_errors = now, 0

    def accept_packet(self, data, addr):
        """Czy w ogóle czytać ten pakiet (0.2.1.1) – sprawdzane przed rozpakowaniem, więc nadmiar prawie nic nie kosztuje.
        Każdy gracz ma własny limit ADDR_PACKETS na sekundę. Kto nie jest w grze, dzieli limit ze wszystkimi obcymi ze
        swojego adresu IP (inaczej wystarczyłoby zmieniać port), więc zalew z domowej sieci nie zabiera limitu graczom,
        którzy z niej grają. Pakietów spakowanych od obcych nie przyjmujemy: rozpakowanie kosztuje najwięcej."""
        now = clock()
        if not 0.0 <= now - self.rates_since < 1.0:
            self.rates, self.rates_since = {}, now
        player = addr in self.players
        key = addr if player else addr[0]
        count = self.rates[key] = self.rates.get(key, 0) + 1
        if count > ADDR_PACKETS:
            if now - self.flood_logged >= NET_ERROR_LOG_EVERY:
                self.flood_logged = now
                self.log(f"Za dużo pakietów od {addr[0]} – nadmiar pomijam, gra toczy się dalej")
            return False
        return player or data[:1] != b"x"

    def packet_error(self, addr):
        """Pakiet, którego obsługa rzuciła wyjątek (0.2.1.0): przepada tylko on – nie liczy się do CRASH_LIMIT, więc
        zepsutymi pakietami nikt nie zacznie rundy od nowa. Ślad do dziennika najwyżej raz na NET_ERROR_LOG_EVERY s."""
        self.packet_errors += 1
        now = clock()
        if now - self.packet_error_logged >= NET_ERROR_LOG_EVERY:
            self.packet_error_logged = now
            print(traceback.format_exc(), file=sys.stderr, flush=True)
            self.log(f"Zły pakiet od {addr[0]} pominięty (razem: {self.packet_errors}, szczegóły w serwer.log) – serwer działa dalej")

    def send_ban(self, addr):
        msg = encode({"t": "reject", "why": BAN_MESSAGE, "ban": 1})
        for _ in range(2):                        # UDP może zgubić pakiet
            self.send(msg, addr)

    def send_ip_ban(self, addr):
        left = self.banned_ips.until(addr[0]) - time.time()
        why = IP_BAN_MESSAGE + (f" Spróbuj za {ban_time_text(left)}".rstrip(".") + "." if 0 < left < math.inf else "")
        msg = encode({"t": "reject", "why": why, "ipban": 1})
        for _ in range(2):                        # UDP może zgubić pakiet
            self.send(msg, addr)

    def kick(self, p):
        """Wyrzuca gracza z zablokowanym nickiem; jego gra pokaże BAN_MESSAGE."""
        self.send_ban(p.addr)
        if p.addr in self.players:
            self.remove(p.addr, f"{p.shown} wylatuje z gry (zablokowany nick)")
        self.sync_bots()

    def kick_by_admin(self, p):
        """Komenda kick (0.3.0.25): gracz wylatuje i sam decyduje, czy wrócić. To nie blokada."""
        self.throw_out(p, KICK_MESSAGE, "wylatuje z gry (wyrzucony przez administratora)")
        self.sync_bots()

    def throw_out(self, p, why, text):
        """Gracz wraca do wyboru serwera z napisem why. Gra 0.3.0.17 (jeszcze bez wyboru serwera) rozumie tylko „idle”, więc ono
        idzie na końcu: nowsze gry wyszły już wtedy z serwera."""
        for extra in ({"kick": 1}, {"kick": 1}, {"idle": 1}):      # UDP może zgubić pakiet
            self.send(encode({"t": "reject", "why": why, **extra}), p.addr)
        if p.addr in self.players:
            self.remove(p.addr, f"{p.shown} {text}")

    def kick_idle(self, p):
        """Wyrzuca z gry gracza, który za długo stał bez ruchu. To nie blokada: gdy kliknie
        w swojej grze, połączy się od nowa i wejdzie jak każdy nowy gracz."""
        limit = self.idle_limit(p)
        msg = encode({"t": "reject", "why": IDLE_MESSAGE, "idle": 1, "s": int(limit)})
        for _ in range(2):                        # UDP może zgubić pakiet
            self.send(msg, p.addr)
        if p.addr in self.players:
            where = " (w menu)" if p.in_menu else ""
            self.remove(p.addr, f"{p.shown} wylatuje z gry – nie ruszał się przez {int(limit)} s{where}")
        self.sync_bots()

    def note_activity(self, p, now):
        """Sprawdza, czy gracz się poruszył od ostatniej aktywności (chód, skok, obrót, pochylenie)."""
        ref = p.idle_ref
        if ref is not None:
            x, y, z, a, pitch = ref
            turn = abs((p.a - a + math.pi) % (2 * math.pi) - math.pi)
            if (math.hypot(p.x - x, p.y - y) < IDLE_MOVE and abs(p.z - z) < IDLE_MOVE
                    and turn < IDLE_TURN and abs(p.p - pitch) < IDLE_TURN):
                return
        p.idle_ref = (p.x, p.y, p.z, p.a, p.p)
        p.last_active = now

    def ban(self, name):
        """Blokuje nick (na stałe) i od razu wyrzuca wszystkich graczy, którzy go noszą."""
        self.banned.add(name)
        self.log(f"Nick „{name}” zablokowany")
        # wylatuje ten konkretny nick; podobne nicki (inna kropka, cyfra, litera z cyrylicy)
        # nie wejdą już do gry, ale kogoś, kto akurat gra jako „Miś”, blokada „Miś 2” nie wyrzuca
        key = same_name_key(name)
        for p in [p for p in self.humans() if same_name_key(p.name) == key]:
            self.kick(p)

    def ban_ip(self, ip, nick="", seconds=0):
        """Blokuje adres IP (albo grupę adresów) na tyle sekund, 0 = na stałe, i od razu wyrzuca wszystkich graczy z tego adresu.
        Zwraca zablokowany adres w czytelnej postaci albo None, gdy adres jest zły."""
        label = self.banned_ips.add(ip, nick, seconds)
        if label is None:
            return None
        self.log(f"Adres IP {label} zablokowany {'na ' + ban_time_text(seconds) if seconds else 'na stałe'}" + (f" (gracz „{nick}”)" if nick else ""))
        for p in [p for p in self.humans() if p.addr[0] in self.banned_ips]:
            self.send_ip_ban(p.addr)
            self.remove(p.addr, f"{p.shown} wylatuje z gry (zablokowany adres IP)")
        self.sync_bots()
        return label

    def unban_ip(self, ip):
        net = parse_ip(ip)
        self.banned_ips.remove(ip)
        if net is not None:
            self.log(f"Adres IP {ip_label(net)} odblokowany")

    def remove(self, addr, text):
        p = self.players.pop(addr)
        self.rules.lost(p)
        if p.is_bot:
            self.add_event(text)
        else:
            self.keep_chat_times(p, clock())
            self.left.add(p.name, p.addr[0])
            self.add_move(p.name, text)
            self.restore_names()

    def apply_input(self, p, msg):
        now = clock()
        try:
            x, y, a = float(msg["x"]), float(msg["y"]), float(msg["a"])
            z, pitch = float(msg.get("z", 0.0)), float(msg.get("p", 0.0))
            sp, seq = int(msg["sp"]), int(msg["shot"])
            weapon = int(msg.get("w", WEAPON_PISTOL))
            zoom = bool(msg.get("zm", 0))
            gas = int(msg.get("g", 0))         # 0.5.2.0: licznik klawisza P (zielona mgiełka); starsze gry go nie wysyłają
            using = bool(msg.get("u", 0))      # 0.3.0.0: trzyma E (podkłada albo rozbraja bombę)
            fix = int(msg.get("f", 0))         # 0.3.0.17: ostatnia poprawka pozycji, którą gra przyjęła
            in_menu = bool(msg.get("mn", 0))   # 0.0.6.40: gracz ma otwarte menu Esc
            # 0.0.6.25: dokładnie którą chwilę (numer ticku z ułamkiem) klient rysuje – gra z płynnym odtwarzaniem ruchu
            # (0.0.6.18–0.0.6.24 wysyłały "vt" – numer ostatniego stanu; od 0.0.6.31 serwer już go nie czyta)
            render_tick = float(msg["rt"]) if "rt" in msg else None
            number = int(msg["q"]) if "q" in msg else None   # 0.0.6.32: numer kolejny pakietu
        except (KeyError, TypeError, ValueError, OverflowError):   # OverflowError: Infinity albo ogromna liczba (0.2.1.0)
            return
        if number is not None:
            # Pakiet starszy niż ostatni przyjęty (sieć zamieniła kolejność) albo ten sam drugi raz – pomijamy,
            # inaczej cofnąłby misia na chwilę. Duży skok w tył = gra zaczęła liczyć od nowa (np. ponowne
            # uruchomienie) – wtedy przyjmujemy.
            last = p.input_seq
            if last is not None and last - INPUT_SEQ_RESET < number <= last:
                return
            p.input_seq = number
        if not all(math.isfinite(v) for v in (x, y, a, z, pitch)):
            return
        if render_tick is not None and not math.isfinite(render_tick):
            render_tick = None
        p.a = a
        p.p = max(-1.4, min(1.4, pitch))
        if p.owns(weapon):
            p.weapon = weapon
        p.using = using and not in_menu
        # 0.3.0.17: o lunecie decyduje serwer: tylko snajpa, już przeładowana, i gracz musiał patrzeć przez nią wcześniej,
        # a nie dopiero w pakiecie ze strzałem
        scope = zoom and p.weapon == WEAPON_SNIPER and p.alive and self.can_fire(p, now)
        p.scope, p.zoom = scope, scope and p.scope
        if in_menu != p.in_menu:                   # otwarcie / zamknięcie menu to też aktywność
            p.in_menu = in_menu
            p.last_active = now
        if p.alive:
            self.note_activity(p, now)
        if not p.alive or p.shot_seq is None:      # martwy albo pierwsza wiadomość: tylko zapamiętaj licznik
            p.shot_seq = seq
            if not p.alive:
                return
        # Pozycja ze starego życia (przed odrodzeniem) jest ignorowana.
        if sp == p.spawn_id and self.rules.frozen:   # odliczanie przed rundą: miś stoi na starcie, może się tylko rozglądać
            p.last_move = now
        elif sp == p.spawn_id and p.fix_waits and fix < p.fix:
            p.last_move = now                      # gra jeszcze nie wie, że serwer cofnął misia
            if now - p.fix_sent >= FIX_REPEAT:
                self.send_fix(p, now)
        elif sp == p.spawn_id:
            p.fix_waits = False
            self.follow_client(p, x, y, z, now)
            # stopy nie niżej niż podłoga i nie wyżej niż skok (spadać wolno z każdej wysokości)
            ground = self.map.ground_height(p.x, p.y, min(z, p.z + MAX_JUMP_Z))
            p.z = max(ground, min(z, max(p.z, ground + MAX_JUMP_Z)))
            p.last_move = now
        if p.gas_seq is None:
            p.gas_seq = gas
        elif gas > p.gas_seq:
            p.gas_seq = gas
            p.last_active = now
            self.pass_gas(p, now)
        # Nowe strzały: różnica liczników (maks. 1 na raz, kontrola szybkostrzelności).
        if seq > p.shot_seq:
            # polewaczka strzela 20 razy na sekundę, a pakiety przychodzą 30 razy – czasem w jednym są dwa strzały
            new = min(seq - p.shot_seq, 3 if p.weapon == WEAPON_SMG else 1)
            p.shot_seq = seq
            p.last_active = now                   # strzał to też aktywność
            self.rewind = self.rewind_positions(p, render_tick)
            try:
                for _ in range(new):
                    if self.can_fire(p, now) and self.rules.fighting and not self.rules.working(p):
                        self.fire(p)
            finally:
                self.rewind = None

    def pass_gas(self, p, now):
        """Miś puszcza bąka: zielona mgiełka tam, gdzie stoi. Raz na rundę (gassed zeruje clear_floor), także po odrodzeniu."""
        if p.gassed or not p.alive or not self.rules.fighting:
            return
        p.gassed = True
        self.smoke_counter += 1
        self.smokes.append(Smoke(self.smoke_counter, p.id, p.x, p.y, self.map.ground_height(p.x, p.y, p.z), now))

    def hidden_by_smoke(self, me, other, now):
        """Czy mgiełka zasłania misiowi me (boty) misia other."""
        return bool(self.smokes) and smoke_hides([(s.x, s.y, s.z + SMOKE_MIDDLE, now - s.born) for s in self.smokes],
                                                 me.x, me.y, me.z + EYE_HEIGHT, other.x, other.y, other.z + BEAR_HEIGHT * 0.55)

    def rewind_positions(self, shooter, render_tick):
        """Kompensacja opóźnienia (0.0.6.18): gdzie były misie, które strzelec widział na ekranie.

        Gra rysuje misie z opóźnieniem, a strzał dociera do serwera chwilę później. Bez cofnięcia biegnący miś był
        na serwerze już o 0,1–0,2 s dalej i dobrze wycelowany strzał pudłował. Gra podaje render_tick: chwilę (tick
        z ułamkiem), którą naprawdę rysuje – cofamy dokładnie do niej, najwyżej o REWIND_MAX ticków.
        Zwraca {id: (x, y, z) albo None = wtedy nieżywy} albo None (bez cofania)."""
        if not self.history:
            return None
        newest = self.history[-1][0]
        if render_tick is None:
            return None
        t = render_tick
        if t > newest + 0.5 or t < newest - REWIND_HISTORY:
            return None                             # dziwny numer (np. po restarcie serwera)
        # 0.3.0.17: nie dalej, niż wynika ze zmierzonego opóźnienia tego gracza
        limit = min(REWIND_MAX, max(shooter.lags) * TICK_RATE + REWIND_SPARE) if shooter.lags else REWIND_MAX
        t = max(min(t, newest), newest - limit)
        older = newer = None
        for tick, snap in self.history:
            if tick <= t:
                older = (tick, snap)
            elif newer is None:
                newer = (tick, snap)
        if older is None:
            return None
        if newer is None:
            newer = older
        span = newer[0] - older[0]
        k = (t - older[0]) / span if span > 0 else 0.0
        out = {}
        for pid, (x0, y0, z0, alive0) in older[1].items():
            if pid == shooter.id:
                continue
            x1, y1, z1, alive1 = newer[1].get(pid, (x0, y0, z0, alive0))
            if not (alive0 and alive1):
                out[pid] = None if not alive1 or k < 0.5 else (x1, y1, z1)
            elif math.hypot(x1 - x0, y1 - y0) > 2.0:  # odrodzenie między tickami – bez przesuwania
                out[pid] = (x1, y1, z1)
            else:
                out[pid] = (x0 + (x1 - x0) * k, y0 + (y1 - y0) * k, z0 + (z1 - z0) * k)
        return out

    def follow_client(self, p, x, y, z, now):
        """Prowadzi misia do miejsca (x, y), które podała gra – ale tylko tak daleko, jak mógł dobiec, i nie przez ściany.

        Gdy gra jest dalej (np. odepchnął ją inny miś stojący w tym samym punkcie odrodzenia albo sieć na chwilę zamilkła),
        serwer dochodzi do niej w następnych pakietach. Rozjazd dłuższy niż FOLLOW_GRACE s kończy poprawka: gra dostaje
        pozycję misia z serwera (send_fix). Do 0.3.0.16 serwer przyjmował wtedy pozycję gry, więc przerobiona gra przenosiła
        misia prosto na flagę."""
        run = MOVE_SPEED * RUN_SLACK
        silence = min(max(0.0, now - p.last_move), RUN_SILENCE)
        p.run_left = min(p.run_left + run * silence, max(RUN_SPARE, run * silence))
        z = min(z, p.z + MAX_JUMP_Z)
        gap = math.hypot(x - p.x, y - p.y)
        if gap <= min(SMALL_GAP, p.run_left):
            if not self.map.solid_at(x, y, z + 0.6):     # w ścianie albo w stropie – nie przyjmujemy
                p.x, p.y = x, y
                p.run_left -= gap
        else:
            old = p.x, p.y
            p.x, p.y, p.z = self.run_towards(p, x, y, z, min(gap, p.run_left))
            p.run_left = max(0.0, p.run_left - math.hypot(p.x - old[0], p.y - old[1]))
        gap = math.hypot(x - p.x, y - p.y)
        if gap < 0.01:
            p.behind_since = None
        elif p.behind_since is None and gap < FOLLOW_FAR:
            p.behind_since = now
        elif gap >= FOLLOW_FAR or now - p.behind_since >= FOLLOW_GRACE:
            p.fix += 1
            p.fix_waits, p.behind_since = True, None
            self.send_fix(p, now)

    def run_towards(self, p, x, y, z, reach):
        """Bieg misia prosto w stronę (x, y), najwyżej reach kratek, krokami po RUN_STEP: ściany zatrzymują, schody i podłogi
        liczą się jak w grze. Zwraca nowe (x, y, z)."""
        px, py, pz = p.x, p.y, p.z
        while reach > 1e-6:
            gap = math.hypot(x - px, y - py)
            step = min(RUN_STEP, reach, gap)
            if step < 1e-6:
                break
            nx, ny = self.map.move_with_collision(px, py, (x - px) / gap * step, (y - py) / gap * step, pz)
            if math.hypot(nx - px, ny - py) < step * 0.05:
                break                              # ściana na wprost
            px, py = nx, ny
            ground = self.map.ground_height(px, py, pz)
            pz = max(ground, min(z, ground + MAX_JUMP_Z))
            reach -= step
        return px, py, pz

    def send_fix(self, p, now):
        """Mówi grze, gdzie naprawdę jest jej miś; powtarzane, aż gra odeśle numer poprawki (UDP gubi pakiety)."""
        p.fix_sent = now
        self.send(encode({"t": "pos", "n": p.fix, "sp": p.spawn_id, "x": round(p.x, 3), "y": round(p.y, 3), "z": round(p.z, 3)}), p.addr)

    @staticmethod
    def can_fire(p, now):
        """Czy broń w łapie jest gotowa – tempo każdej broni z common.WEAPON_STATS (cooldown × slack)."""
        st = WEAPON_STATS.get(p.weapon, WEAPON_STATS[WEAPON_PISTOL])
        if p.weapon == WEAPON_SMG:
            # 30 strzałów na sekundę przy 30 pakietach na sekundę: odstępy między pakietami są nierówne,
            # więc liczymy średnie tempo (smg_ready rośnie o cooldown na strzał) z zapasem 0,6 strzału
            return now >= p.smg_ready - st.cooldown * st.slack
        if st.fire == "pistol":
            return now - p.last_shot >= st.cooldown * st.slack
        return now - p.last_fire.get(p.weapon, -10.0) >= st.cooldown * st.slack

    def trace_bullet(self, shooter, eye, angle, pitch, max_dist, origin=None, skip=None):
        """Lot jednej kulki: (trafiony miś albo None, odległość w poziomie do trafienia / ściany).
        origin – (x, y) startu, gdy nie leci od strzelca (odłamki bazi); skip – miś, którego kulka nie rani."""
        ox, oy = origin if origin is not None else (shooter.x, shooter.y)
        wall_dist = self.map.trace_shot(ox, oy, eye, angle, pitch, max_dist)
        slope = math.tan(pitch)
        best, best_d = None, wall_dist
        for p in self.players.values():
            if not self.enemies(shooter, p) or not p.alive or p is skip:
                continue
            px, py, pz = p.x, p.y, p.z
            if self.rewind is not None and p.id in self.rewind:   # strzał człowieka: tam, gdzie miś był na jego ekranie
                if self.rewind[p.id] is None:
                    continue
                px, py, pz = self.rewind[p.id]
            d = ray_circle_distance(ox, oy, angle, px, py, HIT_RADIUS)
            if d is None or d >= best_d:
                continue
            h = eye + slope * max(d, 0.0)
            if pz <= h <= pz + BEAR_HEIGHT:
                # 0.0.6.27: strzelec wewnątrz koła trafienia (przytulone misie) – d < 0; ujemna odległość w stanie
                # gry sprawiała, że gry odrzucały cały stan przez 0,3 s
                best, best_d = p, max(d, 0.0)
        return best, best_d

    def fire(self, shooter):
        """Strzał natychmiastowy (hitscan) w 3D z broni, którą miś trzyma w łapie.

        Odległości liczymy w poziomie (rzut na mapę), a wysokość pocisku na
        danym dystansie to: oczy strzelca + tan(pochylenie) * dystans.
        W trybach drużynowych pocisk przelatuje przez misie z własnej drużyny.
        """
        if not self.rules.fighting:
            return
        now = clock()
        weapon = shooter.weapon if shooter.owns(shooter.weapon) else WEAPON_PISTOL
        if weapon != WEAPON_PISTOL:
            shooter.last_fire[weapon] = now
            shooter.spend(weapon)                 # każdy strzał (kulka serii) zużywa pocisk
        st = WEAPON_STATS[weapon]
        if weapon == WEAPON_SHOTGUN:                 # 10 kulek śrutu naraz
            self.fire_shotgun(shooter)
            return
        if weapon == WEAPON_BAZOOKA:                 # wolna kula liczona co tick
            self.fire_bazooka(shooter, now)
            return
        if st.fire != "pistol":                      # jedna kulka z odchyleniem: szturmak, polewaczka, snajpa
            if weapon == WEAPON_SMG:
                shooter.smg_ready = max(shooter.smg_ready, now - st.cooldown * st.slack) + st.cooldown
            # snajpa: z lunety kulka leci dokładnie w krzyż, bez lunety (z biodra) – z losowym odchyleniem
            spread = 0.0 if weapon == WEAPON_SNIPER and shooter.zoom else st.spread
            self.fire_spray(shooter, weapon, spread, st.damage, st.range)
            return
        shooter.last_shot = now
        eye = shooter.z + EYE_HEIGHT
        best, best_d = self.trace_bullet(shooter, eye, shooter.a, shooter.p, st.range)
        self.add_shot(now, shooter, shooter.x, shooter.y, eye, shooter.a, shooter.p, best_d, best)
        if best is not None:
            self.hurt(shooter, best, st.damage)

    def add_shot(self, t, shooter, x, y, z, a, p, d, hit, digits=3, **extra):
        """Strzał do narysowania przez gry (0.1.0.1: w SHOT_REPEAT stanach, jako lista SHOT_FIELDS): kto ("o"), skąd ("x", "y", "z"), dokąd ("a", "p"
        – kąty zaokrąglone do digits miejsc), jak daleko ("d") i kogo trafił ("h", hit – miś albo None); extra –
        pola danej broni ("w", "s", "r"...). 0.0.6.26: każdy strzał ma własny numer "n" – gra rozpoznaje po nim
        strzał, który już narysowała (wcześniej po miejscu i kierunku, więc drugi taki sam strzał stojącego misia
        znikał)."""
        shot = {"o": shooter.id, "x": round(x, 2), "y": round(y, 2), "z": round(z, 2),
                "a": round(a, digits), "p": round(p, digits), "d": round(d, 2), "h": hit.id if hit else 0}
        shot.update(extra)
        self.shot_number = (self.shot_number + 1) % 1000000000
        shot["n"] = self.shot_number
        self.shots.append([SHOT_REPEAT, t, shot_to_list(shot)])

    def fire_spray(self, shooter, weapon, spread, damage, max_range=MAX_SHOT_RANGE):
        """Szturmak, polewaczka i snajpa: jedna kulka z małym losowym odchyleniem (seria z daleka się rozsiewa)."""
        now = clock()
        eye = shooter.z + EYE_HEIGHT
        a = shooter.a + random.gauss(0.0, spread * 0.6)
        pitch = max(-1.5, min(1.5, shooter.p + random.gauss(0.0, spread * 0.6)))
        best, best_d = self.trace_bullet(shooter, eye, a, pitch, max_range)
        self.add_shot(now, shooter, shooter.x, shooter.y, eye, a, pitch, best_d, best, digits=4, w=weapon)
        if best is not None:
            self.hurt(shooter, best, damage)

    # --- bazia (bazooka): wolna kula, która po uderzeniu pęka na odłamki ---------------------
    def fire_bazooka(self, shooter, now):
        """Wystrzał z bazi: kula leci wolno (BAZOOKA_SPEED) po prostej; serwer przesuwa ją co tick."""
        self.rocket_counter = (self.rocket_counter + 1) % 1000000
        eye = shooter.z + EYE_HEIGHT
        a, pitch = shooter.a, max(-1.5, min(1.5, shooter.p))
        wall = self.map.trace_shot(shooter.x, shooter.y, eye, a, pitch, BAZOOKA_RANGE)
        rocket = Rocket(self.rocket_counter, shooter, shooter.x, shooter.y, eye, a, pitch, wall, now)
        self.rockets.append(rocket)
        self.add_shot(now, shooter, shooter.x, shooter.y, eye, a, pitch, wall, None, w=WEAPON_BAZOOKA, r=rocket.id)

    def update_rockets(self, now):
        """Lot kul bazi: trafienie misia (BAZOOKA_DAMAGE), ściany, podłogi albo koniec zasięgu = wybuch."""
        for rocket in list(self.rockets):
            new_d = min(rocket.wall, (now - rocket.t0) * rocket.speed_h)
            victim, hit_d = self.rocket_victim(rocket, rocket.d, new_d)
            if victim is not None:
                self.explode_rocket(rocket, hit_d, victim)
            elif new_d >= rocket.wall - 1e-6:
                self.explode_rocket(rocket, max(0.0, rocket.wall - 0.12), None)
            else:
                rocket.d = new_d

    def rocket_victim(self, rocket, d0, d1):
        """Pierwszy miś, którego kula dotknie na odcinku lotu d0..d1 (odległości w poziomie)."""
        steps = max(1, int(math.ceil((d1 - d0) / 0.1)))
        reach = HIT_RADIUS + BAZOOKA_RADIUS
        for i in range(1, steps + 1):
            d = d0 + (d1 - d0) * i / steps
            x, y, h = rocket.point(d)
            for p in self.players.values():
                if not p.alive or not self.enemies(rocket.owner, p):
                    continue
                if math.hypot(p.x - x, p.y - y) <= reach and p.z - BAZOOKA_RADIUS <= h <= p.z + BEAR_HEIGHT + BAZOOKA_RADIUS:
                    return p, d
        return None, d1

    def explode_rocket(self, rocket, d, victim):
        """Wybuch kuli: trafiony prosto miś traci BAZOOKA_DAMAGE, a BAZOOKA_FRAGMENTS odłamków leci dookoła
        (prawie poziomo, lekko w górę) i każdy zabiera BAZOOKA_FRAG_DAMAGE. Własne odłamki nie ranią strzelca."""
        self.rockets.remove(rocket)
        shooter = rocket.owner
        x, y, h = rocket.point(d)
        h = max(h, self.map.ground_height(x, y, h) + 0.3)       # odłamki z podłogi lecą nad nią, nie w nią
        base = random.uniform(0.0, 2 * math.pi)
        angles, pitches, dists, total = [], [], [], {}
        for i in range(BAZOOKA_FRAGMENTS):
            a = base + 2 * math.pi * i / BAZOOKA_FRAGMENTS + random.uniform(-0.15, 0.15)
            pitch = random.uniform(0.0, 0.4)
            hit, hd = self.trace_bullet(shooter, h, a, pitch, BAZOOKA_FRAG_RANGE, origin=(x, y), skip=victim)
            angles.append(round(a, 3))
            pitches.append(round(pitch, 3))
            dists.append(round(hd, 2))
            if hit is not None:
                total[hit.id] = (hit, total.get(hit.id, (hit, 0))[1] + BAZOOKA_FRAG_DAMAGE)
        hit = victim if victim else (next(iter(total.values()))[0] if total else None)
        self.add_shot(clock(), shooter, x, y, h, base, 0.0, 0.0, hit,
                      w=WEAPON_BAZOOKA, r=rocket.id, e=1, fa=angles, fp=pitches, fd=dists)
        if victim is not None:
            self.hurt(shooter, victim, BAZOOKA_DAMAGE)
        for hit, damage in total.values():
            if hit.alive:
                self.hurt(shooter, hit, damage)

    def fire_shotgun(self, shooter):
        """Strzelba: SHOTGUN_PELLETS kulek śrutu rozchodzących się stożkiem. Każda kulka liczy się osobno;
        z bliska trafiają wszystkie i każda ma pełną siłę, z daleka trafia mniej i każda zabiera mniej HP."""
        self.shot_counter = (self.shot_counter + 1) % 1000000
        seed = self.shot_counter
        eye = shooter.z + EYE_HEIGHT
        dists, hits, total = [], [], {}
        for da, dp in pellet_offsets(seed):
            victim, d = self.trace_bullet(shooter, eye, shooter.a + da, max(-1.5, min(1.5, shooter.p + dp)), SHOTGUN_RANGE)
            dists.append(round(d, 2))
            hits.append(1 if victim else 0)
            if victim is not None:
                total[victim.id] = total.get(victim.id, (victim, 0))
                total[victim.id] = (victim, total[victim.id][1] + pellet_damage(d))
        first = next((v for v, _ in total.values()), None)
        self.add_shot(clock(), shooter, shooter.x, shooter.y, eye, shooter.a, shooter.p, max(dists), first,
                      w=WEAPON_SHOTGUN, s=seed, ds=dists, hs=hits)
        for victim, damage in total.values():
            if victim.alive:
                self.hurt(shooter, victim, damage)

    def hurt(self, shooter, best, damage):
        """Odejmuje HP; gdy miś odpada – punkt dla strzelca, flaga na ziemię, może koniec rundy."""
        if not self.rules.fighting or not best.alive:
            return
        best.hp -= damage
        if best.hp <= 0:
            best.deaths += 1
            shooter.score += 1
            self.add_event(f"{shooter.shown} rozprawił się z {best.shown}")
            self.knock_out(best)
            self.rules.killed(shooter, best)

    def knock_out(self, p):
        """Miś odpada: gubi flagę albo bombę i broń."""
        p.hp, p.alive, p.died_at = 0, False, clock()
        p.respawn_at = p.died_at + RESPAWN_TIME
        self.rules.lost(p)
        self.drop_weapons_of(p)

    # --- pętla główna ---------------------------------------------------
    def take_plan(self):
        """Czy bot może w tym ticku policzyć drogę do nowego celu wędrówki (najwyżej BOT_PLANS botów na tick)."""
        self.bot_plans -= 1
        return self.bot_plans >= 0

    def update(self):
        now = clock()
        self.bot_plans = BOT_PLANS
        for addr, p in list(self.players.items()):
            if addr not in self.players:
                continue                    # usunięty przed chwilą przez sync_bots
            try:
                self.update_bear(addr, p, now)
            except Exception:               # noqa: BLE001 – 0.3.0.12: ten miś stoi, a reszta gra dalej
                if self.bear_errors.add() <= self.bear_errors.LOGGED:
                    self.log(f"Błąd w obsłudze misia {p.shown} (szczegóły w serwer.log) – pozostali grają dalej")
        if self.teamplay and self.mode not in ROUND_MODES:
            self.balance_teams(now)
        if self.round_over:
            self.update_round_end(now)
        self.rules.tick(now)
        self.update_items(now)
        self.update_drops(now)
        self.smokes = [s for s in self.smokes if now - s.born < SMOKE_LIFE]
        self.update_rockets(now)
        self.shots = [s for s in self.shots if now - s[1] < 1.0]   # zapas, gdyby stan nie był wysyłany
        self.history.append((self.tick, {p.id: (p.x, p.y, p.z, p.alive) for p in self.players.values()}))
        del self.history[:-REWIND_HISTORY]
        self.events = [(t, e) for t, e in self.events if now - t < 6]

    def update_bear(self, addr, p, now):
        """Jeden miś w jednym ticku: myślenie bota, utrata połączenia, bezczynność, wybór drużyny, odrodzenie."""
        if not self.round_over and not p.away:
            p.played += 1.0 / TICK_RATE
        if p.is_bot:
            p.last_seen = now
            p.brain.think(self, now, 1.0 / TICK_RATE)
        else:
            self.rename_waiting(p, now)
            self.measure_lag(p, now)
        if now - p.last_seen > CLIENT_TIMEOUT:
            self.remember_lost(p, now)
            self.remove(addr, f"{p.shown} stracił połączenie")
            self.sync_bots()
        elif self.idle_too_long(p, now):
            self.kick_idle(p)
        elif p.choosing:
            self.update_choosing(p, now)
        elif not p.alive and now >= p.respawn_at and not p.waiting_map and self.rules.can_respawn(p):
            self.respawn_or_move(p)

    def update_items(self, now):
        """Broń i beczułki na podłodze: miś, który przez nie przejdzie, podnosi je (z pełnym zapasem pocisków
        albo pełnym zdrowiem – nie); po ITEM_RESPAWN s na kratce leży nowa."""
        for i, (x, y, z, kind) in enumerate(self.map.items):
            if self.items_back[i] > now:
                continue
            self.items_back[i] = 0.0
            weapon = ITEM_WEAPONS.get(kind)
            for p in self.players.values():
                if not p.alive or p.waiting_map or abs(p.z - z) > 1.0:
                    continue
                if math.hypot(p.x - x, p.y - y) <= ITEM_TOUCH:
                    if kind == HEALTH_CHAR:
                        if p.hp >= MAX_HP:
                            continue                      # zdrowy miś zostawia beczułkę dla innych
                        p.hp = min(MAX_HP, p.hp + HEALTH_PICKUP)
                        self.items_back[i] = now + ITEM_RESPAWN
                        break
                    new = weapon not in p.owned
                    if not p.give(weapon, AMMO_PICKUP[weapon]):
                        continue                          # zapas pełny – broń zostaje na kratce dla innych
                    if new:
                        p.weapon = weapon                 # nowa broń od razu w łapie i gotowa do strzału
                        p.last_fire.pop(weapon, None)
                    self.items_back[i] = now + ITEM_RESPAWN
                    break

    def drop_weapons_of(self, p):
        """Zabity miś zostawia na ziemi każdą broń, w której ma jeszcze pociski (leży DROP_LIFE s)."""
        now = clock()
        weapons = [w for w in sorted(p.owned) if p.ammo.get(w, 0) > 0]
        for k, weapon in enumerate(weapons):
            ang = 2 * math.pi * k / max(1, len(weapons)) + p.a
            off = 0.0 if len(weapons) == 1 else 0.35
            x, y = p.x + math.cos(ang) * off, p.y + math.sin(ang) * off
            if self.map._cell_blocked(int(math.floor(x)), int(math.floor(y)), p.z):
                x, y = p.x, p.y                   # obok jest ściana – broń leży tam, gdzie miś
            self.drop_counter = (self.drop_counter + 1) % 1000000
            z = self.map.ground_height(x, y, p.z)
            self.drops.append(Drop(self.drop_counter, x, y, z, weapon, p.ammo[weapon], now + DROP_LIFE, now + 0.6))
        p.lose_weapons()

    def update_drops(self, now):
        """Broń po zabitych misiach: kto przez nią przejdzie, dostaje jej pociski (najwyżej do AMMO_MAX)."""
        kept = []
        for d in self.drops:
            if now >= d.until:
                continue
            if now >= d.ready:
                for p in self.players.values():
                    if not p.alive or p.waiting_map or abs(p.z - d.z) > 1.0 or math.hypot(p.x - d.x, p.y - d.y) > ITEM_TOUCH:
                        continue
                    new = d.weapon not in p.owned
                    taken = p.give(d.weapon, d.ammo)
                    if taken:
                        d.ammo -= taken
                        if new:
                            p.weapon = d.weapon
                            p.last_fire.pop(d.weapon, None)
                    if d.ammo <= 0:
                        break
            if d.ammo > 0:
                kept.append(d)
        self.drops = kept

    def slow_due(self, p):
        """0.1.0.1: czy w tym stanie wysłać pełną listę misia (z polami PLAYER_SLOW: nick, wynik, bronie, amunicja).
        Tak – przez SLOW_REPEAT stanów po ich zmianie i co DROPS_REFRESH ticków (każdy miś w innym ticku,
        żeby stany miały równą wielkość). Gry pamiętają rzadkie pola z ostatniej pełnej listy."""
        key = (p.shown, p.score, p.deaths, p.captures, p.is_bot, tuple(sorted(p.owned)),
               tuple(p.ammo.get(w, 0) for w in sorted(p.owned)))
        return p.slow.due(key, (self.tick + p.id) % DROPS_REFRESH == 0)

    def events_due(self):
        """0.1.0.1: zdarzenia ("ev") jak broń na ziemi – po zmianie przez kilka stanów i co 0,5 s; brak "ev" = bez zmian."""
        return self.events_resend.due(tuple(self.events), self.tick % DROPS_REFRESH == 0)

    def drops_due(self):
        """Czy w tym stanie wysłać listę broni po zabitych misiach ("dr", 0.0.6.33). Leżąca broń się nie rusza,
        więc lista idzie tylko przez DROPS_REPEAT stanów po zmianie (kilka kopii na wypadek zgubionego pakietu)
        i dla pewności co DROPS_REFRESH ticków (nowy gracz, zgubione wszystkie kopie). Pusta lista też jest
        wysyłana – brak "dr" znaczy „bez zmian”."""
        # numery broni są niepowtarzalne, więc zmiana listy = inne numery
        return self.drops_resend.due(tuple(d.id for d in self.drops), self.tick % DROPS_REFRESH == 0)

    def items_state(self, now):
        """Które przedmioty leżą teraz na mapie: lista 0/1 w kolejności GameMap.items."""
        return [0 if back > now else 1 for back in self.items_back]

    def idle_too_long(self, p, now):
        """Czy człowiek stoi bez ruchu dłużej niż idle_timeout. Czas, gdy miś leży (czeka na odrodzenie)
        albo trwa przerwa po wygranej rundzie, się nie liczy – wtedy i tak nie da się chodzić."""
        if p.is_bot or not self.idle_timeout:
            return False
        if not p.alive or self.round_over or p.waiting_map or self.rules.frozen:
            p.last_active = now
            p.idle_ref = None
            return False
        return now - p.last_active > self.idle_limit(p)

    def idle_limit(self, p):
        """Ile sekund bez ruchu wolno stać: z otwartym menu Esc (ustawienia, wpisywanie nicku) – co najmniej
        MENU_IDLE_TIMEOUT, inaczej idle_timeout."""
        return max(self.idle_timeout, MENU_IDLE_TIMEOUT) if p.in_menu else self.idle_timeout

    def state_message(self):
        """Stan gry dla wszystkich graczy. 0.2.1.5: gdy jest większy niż STATE_LIMIT, część rzeczy czeka na następny."""
        msg = {"t": "state", "tick": self.tick, "m": self.mode, "ms": self.map_package.sha[:12],
               "p": [], "sh": [], "rw": self.round_text}
        if self.map.items:
            msg["it"] = self.items_state(clock())
        self.rules.state(msg, clock())
        if self.vote is not None:
            msg["vote"] = self.vote.to_dict(clock(), self.voters())
        players = [p for p in self.players.values() if not p.away]
        slow = [p for p in players if self.slow_due(p)]
        extra = {}                                   # części, których brak znaczy „bez zmian”
        if self.events_due():
            extra["ev"] = [e for _, e in self.events]
        if self.drops_due():
            extra["dr"] = [[d.id, round(d.x, 2), round(d.y, 2), round(d.z, 2), d.weapon] for d in self.drops]
        # 0.5.2.0: mgiełki [numer, kto, x, y, z, wiek] i numery misiów, które już je w tej rundzie puściły
        refresh = self.tick % DROPS_REFRESH == 0
        if self.smokes_resend.due(tuple(s.id for s in self.smokes), refresh):
            extra["sm"] = [[s.id, s.owner, round(s.x, 2), round(s.y, 2), round(s.z, 2), round(clock() - s.born, 2)] for s in self.smokes]
        gassed = [p.id for p in players if p.gassed]
        if self.gassed_resend.due(tuple(gassed), refresh):
            extra["su"] = gassed

        def pack(full, shots, parts):
            """Stan z pełnymi listami misiów full, strzałami shots i częściami parts."""
            return encode_packed({**msg, "p": [p.to_list() if p in full else p.to_fast_list() for p in players],
                                  "sh": [s[2] for s in shots], **parts})

        shots, parts = self.shots, extra
        data = pack(slow, shots, parts)
        if len(data) > STATE_LIMIT:
            slow_sent, shots, parts, data = self.fit_state(pack, slow, extra)
        else:
            slow_sent = slow
        for p in slow:
            p.slow.sent(p in slow_sent)
        for name, resend in self.resends().items():
            if name in extra:
                resend.sent(name in parts)
        for s in shots:                              # 0.1.0.1: każdy strzał idzie w SHOT_REPEAT stanach
            s[0] -= 1
        self.shots = [s for s in self.shots if s[0] > 0]
        return data

    def resends(self):
        """Części stanu gry, których brak znaczy „bez zmian”."""
        return {"ev": self.events_resend, "dr": self.drops_resend, "sm": self.smokes_resend, "su": self.gassed_resend}

    def fit_state(self, pack, slow, extra):
        """0.2.1.5: wybiera, co zmieści się w STATE_LIMIT: pozycje misiów są zawsze, potem kolejno nowe strzały, pełne listy
        misiów, zdarzenia, broń na ziemi i powtórki strzałów. To, co czeka już WAIT_FIRST ticków, idzie przed strzałami.
        Zwraca (misie z pełną listą, strzały, części, gotowy stan)."""
        now = clock()
        self.shots = [s for s in self.shots if now - s[1] <= SHOT_MAX_DELAY]
        fresh = [s for s in self.shots if s[0] == SHOT_REPEAT]
        repeated = sorted((s for s in self.shots if s[0] < SHOT_REPEAT), key=lambda s: -s[0])
        resend = self.resends()
        slow = sorted(slow, key=lambda p: -p.slow.waited)
        late = [p for p in slow if p.slow.waited >= WAIT_FIRST]
        names = sorted(extra, key=lambda k: -resend[k].waited)
        late_names = [k for k in names if resend[k].waited >= WAIT_FIRST]
        full, shots, parts = [], [], {}
        best = pack(full, shots, parts)

        def most(count, build):
            """Największe n (0..count), dla którego stan build(n) się mieści. Zwykle mieści się wszystko, więc od tego zaczyna."""
            nonlocal best
            low, high, n = 0, count, count
            while low < high:
                data = build(n)
                if len(data) <= STATE_LIMIT:
                    low, best = n, data
                else:
                    high = n - 1
                n = (low + high + 1) // 2
            return low

        def add_full(candidates):
            full.extend(candidates[:most(len(candidates), lambda n: pack(full + candidates[:n], shots, parts))])

        def add_shots(candidates):
            shots.extend(candidates[:most(len(candidates), lambda n: pack(full, shots + candidates[:n], parts))])

        def add_part(name):
            rows = extra[name]
            if name in late_names and rows:          # czeka długo: jeśli nie mieści się cała, to tyle najnowszych, ile wejdzie
                n = most(len(rows), lambda n: pack(full, shots, {**parts, name: rows[-n:]}))
                if n:
                    parts[name] = rows[-n:]
            elif most(1, lambda _: pack(full, shots, {**parts, name: rows})):
                parts[name] = rows

        for name in late_names:
            add_part(name)
        add_full(late)
        add_shots(fresh)
        add_full([p for p in slow if p not in late])
        for name in names:
            if name not in late_names:
                add_part(name)
        add_shots(repeated)
        return full, shots, parts, best

    def broadcast_state(self):
        self.send_chats()
        state = self.state_message()
        for addr, p in list(self.players.items()):
            if p.is_bot:
                continue
            self.send(state, addr)
            if self.teamplay and self.team_choice and not p.waiting_map and (self.tick + p.id) % TEAMS_EVERY == 0:
                self.send_teams(p)

    def send_beacon(self, now):
        if self.only_here or not self.announce:     # nikt z sieci i tak nie może wejść albo właściciel tego nie chce
            return
        if now >= self.next_targets:         # karty sieciowe mogą się zmienić (Wi-Fi, VPN) – co 15 s od nowa
            self.beacon_targets = broadcast_addresses()
            self.next_targets = now + 15.0
        data = encode(beacon_message(self.server_id, self.port, len(self.players), self.mode,
                                     self.map.name, self.host_name, bool(self.password_key), self.name))
        for target in self.beacon_targets:
            try:
                self.beacon.sendto(data, (target, DISCOVERY_PORT))
            except OSError:
                pass  # ta karta nie rozgłasza – klient poda adres ręcznie

    def start(self, console=True):
        """Wypisuje powitanie i wpuszcza boty; potem wołaj step() w pętli (robi to run())."""
        mode = MODE_NAMES[self.mode].lower() + (" (brunatne kontra polarne)" if self.teamplay else "")
        end = " Ctrl+C kończy." if console else ""
        self.log(f"Serwer Miśki LL {GAME_VERSION}{' (wersja testowa)' if TEST_BUILD else ''}, tryb: {mode}, UDP {self.port}.{end}")
        if self.name:
            self.log(f"Nazwa serwera: {self.name}")
        self.log(f"Mapa: {self.map.name} ({self.map.width}x{self.map.height}{', pięter nad parterem: ' + str(len(self.map.stories) - 1) if self.map.has_upper else ''}, "
                 f"skrót {self.map_package.sha[:8]})")
        self.log(f"Miejsca dla botów: {self.bot_slots} (każdy człowiek zajmuje miejsce jednego bota), "
                 f"poziom botów: {self.bot_level} (trafiają średnio {self.bot_level} na 100 strzałów), "
                 + ("imiona botów z przedrostkiem „Bot-”" if self.bot_prefix else "imiona botów bez przedrostka „Bot-”"))
        self.log(f"Drużyny (wszystkie tryby poza „każdy na każdego”) wybierają użytkownicy: {'tak' if self.team_choice else 'nie, dobiera je serwer'}. "
                 f"Autobalans: {autobalance_text(self.skill_every)}")
        ip = local_ip()
        if self.only_here:
            self.log("Serwer przyjmuje połączenia TYLKO z tego komputera (ustawienie adres): z sieci i z internetu nikt nie wejdzie.")
        elif ip:
            self.log(f"Adres tego komputera w sieci: {ip}  " + (f"(gdyby gra nie znalazła serwera sama, uruchom ją z opcją --host {ip})" if self.announce
                                                                 else "(gra sama serwera nie znajdzie, trzeba podać jej adres)"))
        if not self.announce and not self.only_here:
            self.log("Serwer nie ogłasza się w sieci lokalnej (ustawienie rozglaszaj).")
        self.log(f"Miejsca dla ludzi: {self.max_players}, z jednego adresu IP: {self.max_per_address}; hasło: "
                 + ("ustawione" if self.password_key else "nie ma") + ("; hasło VIP: ustawione" if self.vip_key else ""))
        if self.vip_problem:
            self.log(f"UWAGA – wejście VIP jest wyłączone: {self.vip_problem}.")
        self.log(f"Wejścia do gry z jednego adresu IP: {self.joins_text()}; wiadomości "
                 + (f"jednego gracza: najwyżej {self.chat_limit} w {CHAT_WINDOW:.0f} s" if self.chat_on else "graczy: wyłączone (ustawienie czat)"))
        prepare_map(self.map)         # drogi botów i sprawdzenie mapy liczymy od razu, a nie w pierwszym ticku gry
        self.load_maps()              # spis map do głosowania powstaje w tle
        self.sync_bots()
        self.next_tick = clock()
        self.next_beacon = self.next_tidy = 0.0

    def step(self):
        """Jeden obrót pętli serwera: odbiór wiadomości, a gdy przyszła pora – tick gry i beacon."""
        # 0.2.1.1: najwyżej STEP_PACKETS pakietów albo STEP_TIME s, potem zawsze pora na tick – reszta czeka
        # w gnieździe na następny obrót pętli. Przedtem zalew pakietów zatrzymywał grę.
        started = time.perf_counter()
        for _ in range(STEP_PACKETS):
            if time.perf_counter() - started > STEP_TIME:
                break
            try:
                data, addr = self.sock.recvfrom(4096)
            except BlockingIOError:
                break
            except ConnectionResetError:
                continue  # Windows zgłasza tak "port nieosiągalny" od rozłączonego klienta
            except OSError as exc:
                # 0.1.0.0 (problem 27): inne błędy Windows dla UDP – np. WSAENETRESET (10052, ICMP „czas życia minął”),
                # WSAEMSGSIZE (10040, obcy pakiet większy niż bufor). Pakiet przepada, serwer działa dalej.
                self.net_error("odbiór", exc)
                break
            if not self.accept_packet(data, addr):
                continue
            msg = decode(data, PACKED_LIMIT)
            if msg:
                try:
                    self.handle(msg, addr, len(data))
                except Exception:                   # noqa: BLE001 – 0.2.1.0: przepada tylko ten jeden pakiet
                    self.packet_error(addr)
        for entry in self.banned_ips.expire():
            self.log(f"Koniec blokady adresu IP {entry['ip']}" + (f" (gracz „{entry['nick']}”)" if entry["nick"] else ""))
        now = clock()
        self.update_pause(now)
        if self.paused and self.phase == "load":
            self.update_round_end(now)               # mapa zmieniona komendą, gdy nikt nie gra (0.3.0.25)
        if not self.paused and now >= self.next_tick:
            # zaległe ticki (po chwilowym przestoju komputera) liczymy od razu jeden po drugim,
            # ale stan wysyłamy raz – gracze nie dostają serii paczek naraz
            for _ in range(MAX_CATCH_UP):
                self.tick += 1
                self.update()
                self.next_tick += 1.0 / TICK_RATE
                if now < self.next_tick:
                    break
            self.broadcast_state()
            if self.next_tick < now - 0.5:
                self.next_tick = now
        if now >= self.next_beacon:
            self.send_beacon(now)
            self.next_beacon = now + 1.0
        if now >= self.next_tidy:
            self.next_tidy = now + TIDY_EVERY
            dziennik.tidy(LOG_DAYS)

    def update_pause(self, now):
        """Gdy nie ma żadnego człowieka, gra stoi: boty nie myślą i nie biegają, a serwer nie liczy
        ticków – budzi się tylko na pakiety i co sekundę na rozgłoszenie w sieci. Pierwszy gracz,
        który wejdzie, od razu wznawia grę (boty czekają tam, gdzie stały)."""
        idle = not self.humans()
        if idle and not self.paused:
            self.paused = True
            self.log("Nikt nie gra – gra wstrzymana (boty czekają, serwer oszczędza procesor).")
        elif not idle and self.paused:
            self.paused = False
            self.next_tick = now            # bez nadrabiania ticków z czasu przerwy
            self.log("Ktoś dołączył – gra wznowiona.")

    def wake_time(self):
        """Kiedy pętla serwera ma coś do zrobienia bez pakietu: tick gry albo beacon."""
        return self.next_beacon if self.paused else min(self.next_tick, self.next_beacon)

    def wait(self):
        """Czeka, aż przyjdzie pakiet albo nadejdzie pora ticku/beaconu (najdłużej MAX_WAIT).
        Zamiast budzić się co 2 ms, wątek śpi w select() – procesor odpoczywa, gdy nic się nie dzieje."""
        left = self.wake_time() - clock()
        if left <= 0:
            return
        coarse = min(left - TIMER_SLACK, MAX_WAIT)
        if coarse > 0:
            try:
                ready, _, _ = select.select([self.sock], [], [], coarse)
            except (OSError, ValueError):     # gniazdo zamknięte przy restarcie – i tak kończymy
                return
            if ready:
                return
            left = self.wake_time() - clock()
        if 0 < left <= TIMER_SLACK:
            time.sleep(left)                  # ostatnie milisekundy do ticku – dokładnie

    def run(self, stop=None, lock=None, console=None):
        """Pętla serwera. stop – threading.Event kończący pętlę; lock – blokada, którą okno
        serwera bierze na chwilę, gdy czyta listę graczy albo blokuje nick. Czekanie na pakiet
        odbywa się bez blokady, żeby okno nie czekało na serwer."""
        self.start(console=stop is None if console is None else console)
        while stop is None or not stop.is_set():
            try:
                if lock is None:
                    self.step()
                else:
                    with lock:
                        self.step()
                self.wait()
            except Exception:                       # noqa: BLE001 – 0.1.0.0 (problem 27): jeden błąd nie zatrzymuje serwera
                self.survive_crash(lock)

    def survive_crash(self, lock):
        """Nieprzewidziany wyjątek w pętli serwera: pełny ślad do dziennika (serwer.log) i gra toczy się dalej.
        Gdy błędy powtarzają się (CRASH_LIMIT w CRASH_WINDOW s), runda zaczyna się od nowa – stan gry mógł się
        popsuć. Przedtem jeden wyjątek kończył wątek serwera na dobre, a gracze tracili połączenie."""
        if self.crashes.add() <= self.crashes.LOGGED:   # przy serii błędów ślad i wpis tylko kilka razy
            self.log("Błąd w serwerze (szczegóły w serwer.log) – serwer działa dalej")
        if len(self.crashes) >= CRASH_LIMIT:
            self.crashes.clear()
            self.log("Błędy się powtarzają – zaczynam rundę od nowa")
            try:
                if lock is None:
                    self.restart_round()
                else:
                    with lock:
                        self.restart_round()
            except Exception:                       # noqa: BLE001
                print(traceback.format_exc(), file=sys.stderr, flush=True)
        time.sleep(0.05)                            # błąd w każdym obrocie pętli nie zajmie całego procesora

    def close(self, new_port=None):
        """Zamyka serwer przed restartem: gracze dostają „restart” i po chwili łączą się z nowym (też na nowym porcie)."""
        news = encode({"t": "restart", "port": new_port or self.port})
        for p in self.humans():
            for _ in range(3):                    # UDP może zgubić pakiet
                self.send(news, p.addr)
            self.left.add(p.name, p.addr[0])
        self.sock.close()
        self.beacon.close()


# --- konfiguracja serwera (serwer.cfg i pytania przy starcie w konsoli) ---
def interactive():
    return bool(sys.stdin) and sys.stdin.isatty()


def wait_for_enter():
    """Zostawia okno konsoli z komunikatem, aż ktoś naciśnie Enter (bez klawiatury od razu wraca)."""
    if interactive():
        with contextlib.suppress(EOFError, KeyboardInterrupt):     # na Windows „NUL” też udaje klawiaturę
            input("Naciśnij Enter, aby zamknąć okno.")


def ask(prompt, default):
    """input() z wartością domyślną pod Enterem; Ctrl+C / koniec wejścia = domyślna."""
    try:
        text = input(f"{prompt} (Enter = {default}): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""
    return text


def map_choices(mode=None):
    """[(ścieżka, opis)] map do wyboru (z podanym trybem – tylko te, na których da się w niego grać); mapy z „Moich map” mają dopisek „(moja)”, pobrane – „(pobrana)”."""
    maps = [(path, name + mapa.map_tag(path)) for path, name in mapa.list_maps()
            if mode is None or mode in mapa.modes_of(path)]
    if not maps and (mode is None or mode in mapa.modes_of("")):                                  # brak plików map – zostaje mapa wbudowana w grę
        maps = [("", f"{mapa.BUILTIN_NAME} (wbudowana)")]
    return maps


def chosen_maps(text):
    """Ustawienie mapy_losowane -> (zbiór kluczy map albo None = wszystkie, ostrzeżenia do dziennika).
    Nazwy, których nie ma, są pomijane; gdy nie zostanie żadna, losujemy ze wszystkich map."""
    if not text.strip(" ,"):
        return None, []
    playable = [mapa.map_key(path) for path, _ in mapa.list_maps() if mapa.modes_of(path)]
    known = {**{key.casefold(): key for key in playable}, **{key: key for key in playable}}   # Windows nie rozróżnia wielkości liter
    keys, unknown = mapa.listed_maps(text, lambda name: known.get(name),
                                     lambda name: known.get((mapa.canonical_key(name) or "").casefold()))
    keys = set(keys)
    warnings = [f"mapy_losowane: nie ma mapy „{name}” albo nie da się na niej grać – pomijam" for name in unknown]
    if not keys:
        warnings.append("mapy_losowane: nie została żadna mapa – głosowanie losuje ze wszystkich map")
    return keys or None, warnings


def map_label(file_name):
    key = mapa.canonical_key(file_name)
    for path, name in map_choices():
        if mapa.map_key(path) == key:
            return name
    return mapa.BUILTIN_NAME if not file_name else file_name


def ask_mode(default):
    modes = list(MODE_NAMES)
    print("Tryby gry:")
    for i, mode in enumerate(modes, 1):
        print(f"  {i}. {MODE_NAMES[mode]}")
    return modes[ask_number("Który tryb wybrać?", modes.index(default) + 1, 1, len(modes)) - 1]


def ask_map(default_file, mode):
    maps = map_choices(mode)
    if not maps:
        print(f"Żadna mapa nie pasuje do trybu „{MODE_NAMES[mode].lower()}”.")
        return default_file
    files = [mapa.map_key(path) for path, _ in maps]
    default_file = mapa.canonical_key(default_file)
    default = files.index(default_file) + 1 if default_file in files else 1
    if len(maps) == 1:
        return files[0]
    print(f"Mapy do trybu „{MODE_NAMES[mode].lower()}” (z folderów: " + " oraz ".join(mapa.maps_dirs()) + "):")
    for i, (path, map_name) in enumerate(maps, 1):
        print(f"  {i}. {map_name}" + (f"  [{mapa.map_key(path)}]" if path else ""))
    while True:
        text = ask("Którą mapę wybrać?", default) or str(default)
        if text.isdigit() and 1 <= int(text) <= len(maps):
            return files[int(text) - 1]
        print(f"Podaj numer od 1 do {len(maps)}.")


def ask_number(prompt, default, low, high):
    while True:
        text = ask(prompt, default)
        if not text:
            return default
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print(f"Podaj liczbę od {low} do {high}.")


def autobalance_text(every):
    return f"tak, co {count_word(every, 'mecz', 'mecze', 'meczów')}" if every else "nie"


def open_stats(config):
    """Wyniki graczy z pliku obok serwer.cfg (args.config)."""
    return PlayerStats(os.path.join(os.path.dirname(config.path), STATS_FILE))


def read_map(file_name, mode):
    """Wczytuje mapę (nazwa pliku, nazwa mapy albo ścieżka; "" = mapa wbudowana) i ją sprawdza.

    Zwraca (mapa, None) albo (None, opis problemu)."""
    if not file_name:
        game_map = mapa.builtin_map()
        errors = mapa.problems(game_map, mode)
        return (None, f"Na wbudowanej mapie nie da się grać w trybie „{MODE_NAMES[mode].lower()}”.") if errors else (game_map, None)
    path = mapa.find_map(file_name)
    if path is None:
        return None, f"Nie znaleziono mapy '{file_name}' (szukam w: {', '.join(mapa.maps_dirs())})."
    try:
        game_map = mapa.load_file(path)
    except (OSError, ValueError) as exc:
        return None, f"Nie da się wczytać mapy {path}: {exc}"
    errors = mapa.problems(game_map, mode)
    if errors:
        return None, f"Na mapie '{game_map.name}' nie da się grać w trybie „{MODE_NAMES[mode].lower()}”: " + "; ".join(errors)
    return game_map, None


def load_map(file_name, mode):
    game_map, error = read_map(file_name, mode)
    if error:
        print(error)
    return game_map


def initial_config(args):
    """Ustawienia na start: z pliku serwer.cfg (args.config), a opcje z wiersza poleceń wygrywają – ale tylko
    na to uruchomienie, do pliku się nie zapisują.

    Zwraca (ustawienia do gry, to, co jest w pliku, ostrzeżenia do dziennika)."""
    in_file = args.config.load()
    warnings = list(args.config.warnings)
    cfg = dict(in_file)
    for name, value in (("port", args.port), ("adres", args.adres), ("mapa", args.mapa), ("mapy_losowane", args.mapy_losowane), ("tryb", args.mode), ("limit", args.limit),
                        ("fragi", args.fragi), ("fragi_druzyn", args.fragi_druzyn), ("rundy", args.rundy),
                        ("boty_same", args.boty_same), ("wybuch", args.wybuch),
                        ("druzyny", args.druzyny), ("boty", args.boty),
                        ("poziom", args.poziom), ("bezczynnosc", args.bezczynnosc),
                        ("wyrownywanie", args.wyrownywanie)):
        if value is None:
            continue
        setting = BY_NAME[name]
        if value == setting.forbidden and value is not None:
            warnings.append(f"--{name} {value}: tej liczby nie można użyć; zostaje {cfg[name]}.")
            continue
        cfg[name] = value if setting.low is None else setting.clamp(value)
    for name, value in (("przedrostek", args.przedrostek), ("rozglaszaj", args.rozglaszaj)):
        if value is not None:
            cfg[name] = value == "tak"
    key = mapa.canonical_key(cfg["mapa"])
    if key is not None:
        cfg["mapa"] = key
    elif args.mapa is None:                        # nieznana mapa z --mapa: read_map powie, czego brakuje
        files = [mapa.map_key(path) for path, _ in map_choices()]
        first = FIRST_MAP if FIRST_MAP in files else files[0]
        warnings.append(f"{os.path.basename(args.config.path)}: nie ma mapy „{cfg['mapa']}” – gram na „{first or mapa.BUILTIN_NAME}”")
        cfg["mapa"] = first
    return cfg, in_file, warnings


def configure(args, cfg):
    """Tryb konsolowy: pokazuje ustawienia i pyta, czy je zmienić. Zmienione odpowiedzi trafiają do serwer.cfg.

    Opcje z wiersza poleceń zawsze wygrywają i nie są zadawane jako pytania. Z opcją --cfg (serwer
    z przygotowanym plikiem) i bez klawiatury (usługa w systemie) serwer o nic nie pyta.
    """
    all_given = args.mapa is not None and args.boty is not None and args.poziom is not None
    if not interactive() or all_given or args.cfg:
        return cfg
    before = dict(cfg)
    if not args.config.created:
        print("Ustawienia serwera:")
        print(f"  tryb:   {MODE_NAMES[cfg['tryb']].lower()}")
        print(f"  mapa:   {map_label(cfg['mapa'])}")
        if cfg["mapy_losowane"]:
            print(f"  mapy do losowania po rundzie: {cfg['mapy_losowane']}")
        print(f"  boty:   {cfg['boty']}")
        print(f"  poziom botów: {cfg['poziom']} (celność w procentach)")
        print(f"  przedrostek „Bot-” przed imionami botów: {'tak' if cfg['przedrostek'] else 'nie'}")
        print(f"  drużyny wybierają użytkownicy: {'tak' if cfg['druzyny'] == TEAMS_CHOICE else 'nie'}")
        print(f"  autobalans (drużyny o podobnej skuteczności): {autobalance_text(cfg['wyrownywanie'])}")
        try:
            text = input("Enter = graj z tymi ustawieniami, Z + Enter = zmień je: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            text = ""
        if not text.lower().startswith("z"):
            return cfg
    if args.mode is None:                        # najpierw tryb, bo od niego zależy, które mapy są do wyboru
        cfg["tryb"] = ask_mode(cfg["tryb"])
    if args.mapa is None:
        cfg["mapa"] = ask_map(cfg["mapa"], cfg["tryb"])
    if args.boty is None:
        cfg["boty"] = ask_number("Ile botów ma grać na serwerze? Ludzie zajmują ich miejsca",
                                 cfg["boty"], 0, 16)
    if args.poziom is None and cfg["boty"] > 0:
        cfg["poziom"] = ask_number(
            f"Poziom botów, czyli ich celność w procentach ({LEVEL_MIN} = prawie nie trafiają, "
            f"{LEVEL_MAX} = zawsze trafiają)", cfg["poziom"], LEVEL_MIN, LEVEL_MAX)
    if args.druzyny is None and cfg["tryb"] in TEAMPLAY_MODES:
        number = ask_number("Drużyny wybierają użytkownicy? 1 = tak, 0 = nie (dobiera je serwer)",
                            int(cfg["druzyny"] == TEAMS_CHOICE), 0, 1)
        cfg["druzyny"] = TEAMS_CHOICE if number else TEAMS_AUTO
    if args.wyrownywanie is None and cfg["tryb"] in TEAMPLAY_MODES:
        setting = BY_NAME["wyrownywanie"]
        cfg["wyrownywanie"] = setting.clamp(ask_number(
            f"Autobalans: co ile meczów wyrównywać skuteczność drużyn ({setting.low}–{setting.high}, 0 = bez autobalansu)?",
            cfg["wyrownywanie"], 0, setting.high))
    args.config.save({k: v for k, v in cfg.items() if v != before[k]})
    return cfg


def first_map(args, cfg):
    """Mapa na start serwera w konsoli (GameMap) albo None. Gdy zapamiętana nie pasuje do trybu, bierze pierwszą, która pasuje."""
    game_map = load_map(cfg["mapa"], cfg["tryb"])
    if game_map is None and args.mapa is None:   # 0.3.0.2: jak w oknie
        for path, _ in map_choices(cfg["tryb"]):
            game_map = load_map(mapa.map_key(path), cfg["tryb"])
            if game_map is not None:
                cfg["mapa"] = mapa.map_key(path)
                print(f"Serwer bierze pierwszą mapę do tego trybu: {game_map.name}")
                break
    return game_map


class RemoteHost:
    """Serwer w konsoli, który można uruchomić od nowa bez kończenia programu (0.3.0.21, zdalne zarządzanie). Dzięki temu
    restart działa tak samo na Linuksie i na Windows, a program nie potrzebuje do niego uprawnień w systemie.

    Restart czyta serwer.cfg jeszcze raz i sprawdza mapę, zanim zatrzyma grę; gdy coś jest źle, gra toczy się dalej."""

    DELAY = 5                                      # tyle sekund gracze widzą ostrzeżenie

    def __init__(self, args, stop):
        self.args, self.stop = args, stop          # stop: koniec programu
        self.config_path = args.config.path
        self.lock = threading.Lock()
        self.game, self.started = None, 0.0
        self.pending = None                        # (cfg, mapa) czekające na restart
        self.over = threading.Event()              # koniec tej gry (nie programu)
        self.reporter = None                       # zgłasza serwer na listę serwerów w internecie (spis.Reporter)
        self.stats, self.banned, self.banned_ips = open_stats(args.config), BanList(), IpBanList()
        self.left, self.mutes = LeftList(), MuteList()

    @property
    def restarting(self):
        return self.pending is not None

    def log(self, text):
        print(time.strftime("[%H:%M:%S] ") + text, flush=True)

    def command(self, line):
        """Komenda wpisana w oknie „Serwer w internecie” (0.3.0.25)."""
        return console_command(self, line, remote=True)

    @staticmethod
    def vote_problems(text):
        return chosen_maps(text)[1]

    def start_game(self, cfg, game_map):
        vote_maps, problems = chosen_maps(cfg["mapy_losowane"])
        for text in problems:
            print("UWAGA – " + text)
        game = GameServer(self.args.port, game_map, cfg["tryb"], cfg["limit"], cfg["boty"], cfg["poziom"],
                          banned=self.banned, banned_ips=self.banned_ips,
                          idle_timeout=cfg["bezczynnosc"], frag_limit=cfg["fragi"], bot_prefix=cfg["przedrostek"],
                          team_choice=cfg["druzyny"] == TEAMS_CHOICE, team_frag_limit=cfg["fragi_druzyn"],
                          skill_every=cfg["wyrownywanie"], stats=self.stats, rounds_limit=cfg["rundy"],
                          bots_alone=cfg["boty_same"], bomb_fuse=cfg["wybuch"], vote_maps=vote_maps, address=cfg["adres"],
                          password=cfg["haslo"], max_players=cfg["limit_graczy"], max_per_address=cfg["limit_z_adresu"],
                          join_limit=cfg["limit_wejsc"], chat_limit=cfg["limit_wiadomosci"], vip_password=cfg["haslo_vip"],
                          chat_on=cfg["czat"], left=self.left, mutes=self.mutes, name=cfg["nazwa"], announce=cfg["rozglaszaj"])
        with self.lock:
            self.game, self.started, self.pending = game, time.time(), None
        self.show_in_list(cfg["lista_internet"])

    def show_in_list(self, wanted):
        """0.5.3.0: serwer otwarty na internet zgłasza się do wspólnej listy, jeśli administrator tego chce."""
        if self.reporter is not None:
            self.reporter.close()
            self.reporter = None
        if not wanted:
            self.log("Serwer nie zgłasza się na listę serwerów w internecie (ustawienie lista_internet).")
        elif self.game.only_here:
            self.log("Serwer przyjmuje gry tylko z tego komputera, więc nie zgłasza się na listę serwerów w internecie.")
        else:
            self.reporter = spis.Reporter(self.game.port, self.args.adres, self.log)

    def is_set(self):
        """Dla GameServer.run: czy pętla tej gry ma się skończyć."""
        return self.stop.is_set() or self.over.is_set()

    def run(self):
        """Gra, a po zdalnym restarcie następna – aż do zatrzymania programu."""
        while True:
            self.over.clear()
            self.game.run(self, self.lock, console=True)
            if self.stop.is_set():
                return
            self.game.close()                      # gracze dostają „restart” i połączą się sami
            print("— restart serwera —", flush=True)
            time.sleep(0.2)
            self.start_game(*self.pending)

    def restart(self):
        """Zapowiada restart i zwraca, za ile sekund będzie. Złe ustawienia = AdminError, a gra toczy się dalej."""
        cfg, _, warnings = initial_config(self.args)
        for text in warnings:
            print("UWAGA – " + text)
        game_map = first_map(self.args, cfg)
        if game_map is None:
            raise zarzadzanie.AdminError(f"Na serwerze nie ma mapy do trybu „{MODE_NAMES[cfg['tryb']].lower()}”. "
                                         "Wgraj taką mapę albo zmień tryb. Serwer gra dalej ze starymi ustawieniami.")
        with self.lock:
            self.pending = cfg, game_map
            delay = self.DELAY if self.game.humans() else 1
            self.game.add_event(f"Serwer uruchomi się ponownie za {delay} s (mapa: {game_map.name})")
        timer = threading.Timer(delay, self.over.set)
        timer.daemon = True
        timer.start()
        return delay


def show_message(text):
    """Komunikat dla skrótów z menu Start (serwer .exe nie ma konsoli, więc print nikt by nie zobaczył)."""
    print(text)
    if sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(None, text, "Miśki LL", 0x30)   # 0x30 = ikona ostrzeżenia
        except (OSError, AttributeError):
            pass


def open_shortcut_target(editor, folder):
    """Skróty „Moje mapy” i „Edytor map” z menu Start (od 0.0.4.0). Działają przez serwer, bo instalator
    „dla wszystkich” nie zna Dokumentów gracza – folder zakłada dopiero program uruchomiony na jego koncie.
    Zwraca kod wyjścia programu."""
    if folder is None:
        show_message(f"Nie udało się założyć folderu na mapy:\n{mapa.user_maps_dir()}")
        if not editor:
            return 1
    if editor:
        path = os.path.join(os.path.dirname(mapa.maps_dir()), "edytor_map.html")
        if not os.path.isfile(path):
            show_message(f"Nie ma pliku edytora:\n{path}\n\nZainstaluj grę jeszcze raz.")
            return 1
    else:
        path = folder
    if not mapa.open_in_system(path):
        show_message(f"Nie udało się otworzyć:\n{path}")
        return 1
    return 0


def has_screen():
    """Czy jest gdzie otworzyć okno serwera. Tylko na Linuksie da się to sprawdzić z góry (i tylko tam bywa inaczej)."""
    return not sys.platform.startswith("linux") or bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))


def main():
    ap = argparse.ArgumentParser(description="Serwer Miśki LL")
    ap.add_argument("--cfg", default=None, metavar="PLIK",
                    help="plik ustawień serwera (domyślnie serwer.cfg w folderze ustawień; powstanie, jeśli go nie ma)")
    ap.add_argument("--dane", default=None, metavar="FOLDER",
                    help="folder na wszystko, co zapisuje serwer: serwer.cfg, blokady, wyniki graczy i dziennik (powstanie, jeśli go nie ma); "
                         "własny folder dla każdego z serwerów na tym komputerze")
    ap.add_argument("--port", type=int, default=None, help=f"port UDP serwera (domyślnie {GAME_PORT})")
    ap.add_argument("--adres", type=local_address, default=None, metavar="IP",
                    help="na którym adresie tego komputera słuchać (domyślnie jak w serwer.cfg, czyli na wszystkich); "
                         "127.0.0.1 = tylko gry z tego komputera, z sieci i z internetu nikt nie wejdzie")
    ap.add_argument("--rozglaszaj", choices=["tak", "nie"], default=None,
                    help="czy serwer ma się ogłaszać w sieci lokalnej, żeby gry znalazły go same")
    ap.add_argument("--mode", choices=[MODE_CTF, MODE_TDM, MODE_DM, MODE_BOMB], default=None,
                    help="ctf = przechwytywanie flagi (domyślnie), tdm = walka drużynowa bez flag, dm = każdy na każdego, "
                         "bomb = podkładanie bomby")
    ap.add_argument("--limit", type=int, default=None, help="przechwycenia potrzebne do wygranej")
    ap.add_argument("--fragi", type=int, default=None,
                    help=f"„każdy na każdego”: fragi potrzebne do wygrania rundy (domyślnie {FRAG_LIMIT})")
    ap.add_argument("--fragi-druzyn", type=int, default=None,
                    help=f"walka drużynowa: fragi całej drużyny potrzebne do wygrania rundy (domyślnie {TEAM_FRAG_LIMIT})")
    ap.add_argument("--wybuch", type=int, default=None, metavar="SEKUNDY",
                    help=f"podkładanie bomby: po ilu sekundach od podłożenia wybucha bomba, 15–180 (domyślnie {int(BOMB_FUSE)})")
    ap.add_argument("--boty-same", type=int, default=None, metavar="SEKUNDY",
                    help=f"podkładanie bomby: po ilu sekundach od odpadnięcia ostatniego człowieka odpadają boty, 5–120 (domyślnie {BOTS_ALONE})")
    ap.add_argument("--rundy", type=int, default=None,
                    help=f"podkładanie bomby: wygrane rundy potrzebne do wygrania meczu (domyślnie {ROUNDS_LIMIT})")
    ap.add_argument("--boty", type=int, default=None,
                    help="ile botów gra na serwerze; każdy dołączający człowiek zastępuje jednego")
    ap.add_argument("--poziom", type=int, default=None,
                    help=f"celność botów w procentach ({LEVEL_MIN}-{LEVEL_MAX})")
    ap.add_argument("--przedrostek", choices=["tak", "nie"], default=None,
                    help="czy boty mają przedrostek „Bot-” w imieniu (tak = „Bot-Gumiś”, nie = „Gumiś”)")
    ap.add_argument("--druzyny", choices=[TEAMS_AUTO, TEAMS_CHOICE], default=None,
                    help="czy drużyny wybierają użytkownicy: wybor = tak, auto = nie (dobiera je serwer)")
    ap.add_argument("--wyrownywanie", type=int, default=None, metavar="N",
                    help="autobalans: co N meczów (5-20) drużyny o podobnej skuteczności, także gdy wybierają je użytkownicy (0 = nie)")
    ap.add_argument("--mapa", default=None, help="mapa z folderu mapy (nazwa pliku bez .json albo ścieżka)")
    ap.add_argument("--mapy-losowane", default=None, metavar="MAPY",
                    help="mapy, z których losuje głosowanie po rundzie, po przecinku (\"\" = wszystkie)")
    ap.add_argument("--bezczynnosc", type=int, default=None, metavar="S",
                    help=f"po ilu sekundach bez ruchu gracz wylatuje z gry (domyślnie {IDLE_TIMEOUT}, 0 = nigdy)")
    ap.add_argument("--konsola", action="store_true",
                    help="bez okna: serwer w konsoli (pyta o ustawienia jak w starszych wersjach)")
    ap.add_argument("--otworz-mapy", action="store_true",
                    help="tylko otwórz folder „Moje mapy” (Dokumenty\\MiskiLL\\mapy; założy go, jeśli go nie ma)")
    ap.add_argument("--edytor", action="store_true",
                    help="tylko otwórz edytor map w przeglądarce (najpierw założy folder „Moje mapy”)")
    args = ap.parse_args()
    if args.dane is not None:                      # 0.3.0.28: przed wszystkim innym, bo od tego zależy, skąd czytamy i gdzie piszemy
        try:
            settings.use_data_dir(args.dane)
        except OSError as exc:
            text = f"Serwer nie może używać folderu z opcji --dane: {args.dane}\n({exc})"
            (print if args.konsola else show_message)(text)     # w usłudze nikt nie zamknąłby okienka
            sys.exit(1)
        args.cfg = args.cfg or os.path.join(settings.settings_dir(), FILE_NAME)      # przygotowany folder = jak --cfg: konsola o nic nie pyta
    folder = mapa.ensure_user_maps_dir()           # „Moje mapy” zakłada program, nie instalator (0.0.4.0)
    if args.otworz_mapy or args.edytor:
        sys.exit(open_shortcut_target(args.edytor, folder))
    # 0.0.6.41: dziennik serwera także w pliku (%APPDATA%\MiskiLL\serwer.log, najwyżej ok. 2 MB)
    dziennik.setup("serwer", f"Serwer Miśki LL {GAME_VERSION}" + (" (wersja testowa)" if TEST_BUILD else ""))
    if args.konsola or not has_screen():
        mapa.load_hidden()                         # mapy z gry usunięte przez administratora (zdalne zarządzanie)
    args.config = ServerConfig(args.cfg)
    cfg, in_file, warnings = initial_config(args)
    args.port = cfg["port"]                        # na tym porcie serwer rusza (blokada drugiej kopii)
    have_lock = False                              # czy okno sprawdziło już, że to jedyny serwer na tym porcie
    if not args.konsola and not has_screen():      # 0.2.1.3: serwer w szafie, VPS, SSH
        print("Ten komputer nie ma ekranu, więc uruchamiam serwer w konsoli (jak z opcją --konsola).")
    elif not args.konsola:
        try:
            import serwer_okno
        except ImportError as exc:                 # brak tkintera/customtkintera – zostaje konsola
            print(f"Okno serwera niedostępne ({exc}); uruchamiam serwer w konsoli.")
        else:
            error = serwer_okno.run(args, cfg, in_file, warnings)
            if error is None:
                return
            have_lock = True                       # blokadę portu trzyma już ten program (moduł okna)
            print(f"Nie udało się otworzyć okna serwera ({error}), więc uruchamiam serwer w konsoli.")
    if not have_lock and not acquire_single_instance(args.port):
        print(already_running_text(args.port).replace("\n\n", "\n"))
        wait_for_enter()
        sys.exit(1)
    print(f"Plik ustawień serwera: {args.config.path}")
    for text in warnings:
        print("UWAGA – " + text)
    try:
        open_game_socket(args.port, cfg["adres"]).close()
    except OSError as exc:                         # np. drugi serwer z innym folderem --dane, ale na tym samym porcie
        print(f"Portu {args.port} nie da się użyć ({exc}). Zajmuje go inny program (może drugi serwer) albo system na niego nie pozwala.")
        wait_for_enter()
        sys.exit(1)
    cfg = configure(args, cfg)
    game_map = first_map(args, cfg)
    if game_map is None:
        wait_for_enter()
        sys.exit(1)
    args.adres = cfg["adres"]                      # port i adres zostają takie do końca programu, także po zdalnym restarcie
    # 0.2.1.2: każde zatrzymanie (Ctrl+C, SIGTERM, zamknięcie okna konsoli) kończy pętlę serwera zwyczajnie,
    # a gracze dostają „restart” – ich gry od razu wiedzą, co się stało, i łączą się same, gdy serwer wróci
    stop, closed = threading.Event(), threading.Event()
    host = RemoteHost(args, stop)
    admin = None
    try:
        host.start_game(cfg, game_map)
        catch_stop_signals(stop, closed)
        if interactive():
            threading.Thread(target=console_commands, args=(host,), daemon=True).start()
        admin = zarzadzanie.start(cfg, host)
        host.run()
    except KeyboardInterrupt:
        pass                                       # Ctrl+C jeszcze przed startem pętli
    finally:
        if admin is not None:
            admin.close()
        if host.game is not None:
            host.game.close()
            print("\nSerwer zatrzymany, gracze zawiadomieni.", flush=True)
        closed.set()
    if interactive():
        # wątek komend dalej czeka na klawiaturę; zwykłe zakończenie Pythona (np. 3.11) potrafi się wtedy wysypać
        # („could not acquire lock for stdin”), a wszystko jest już zamknięte i zapisane
        sys.stdout.flush()
        sys.stderr.flush()
        os._exit(0)


_console_handler = None    # trzymane do końca programu: Windows woła tę funkcję przy zamykaniu konsoli


def catch_stop_signals(stop, closed):
    """Serwer w konsoli (0.2.1.2): sygnał zatrzymania ustawia stop, a pętla serwera kończy się sama (do MAX_WAIT s).

    Ctrl+C (SIGINT), zatrzymanie usługi na Linuksie (SIGTERM), zamknięty terminal albo SSH (SIGHUP), Ctrl+Break
    (SIGBREAK, Windows). Zamknięcie okna konsoli, wylogowanie i wyłączenie Windows nie są sygnałami Pythona – patrz
    console_closing."""
    for name in ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):
            signal.signal(getattr(signal, name), lambda _number, _frame: stop.set())
    if sys.platform == "win32":
        global _console_handler
        import ctypes
        from ctypes import wintypes
        _console_handler = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.DWORD)(
            lambda event: console_closing(event, stop, closed))
        ctypes.windll.kernel32.SetConsoleCtrlHandler(_console_handler, True)


def console_closing(event, stop, closed):
    """Windows woła to w osobnym wątku i kończy program zaraz po powrocie z tej funkcji (daje na nią ok. 5 s),
    więc czekamy tu, aż serwer zawiadomi graczy. Ctrl+C i Ctrl+Break (0 i 1) zostawiamy sygnałom Pythona."""
    if event not in (2, 5, 6):                     # CTRL_CLOSE_EVENT, CTRL_LOGOFF_EVENT, CTRL_SHUTDOWN_EVENT
        return False
    stop.set()
    closed.wait(4)
    return True


# --- komendy administratora (0.3.0.25) -------------------------------------
# Nazwy jak w innych strzelankach. Te same komendy działają w konsoli serwera i w oknie „Serwer w internecie”.
CONSOLE_HELP = """Komendy:
  status                    co się dzieje na serwerze i lista graczy z numerami
  kick <nr albo nick>       wyrzuca gracza z gry (może wrócić)
  ban <nr albo nick>        blokuje nick na stałe
  banip <nr albo adres IP>  blokuje adres IP na stałe
  banip <nr albo IP> 2h     blokuje adres IP na czas: 30m, 2h, 7d
  banip <nr>/24             blokuje grupę 256 podobnych adresów (też z czasem)
  unban <nick albo IP>      zdejmuje blokadę
  banlist                   zablokowane nicki i adresy IP oraz wyciszeni gracze
  last                      gracze, którzy niedawno wyszli, z adresami IP
  mute <nr albo nick> [2h]  wycisza gracza: gra dalej, ale nikt nie widzi jego wiadomości
  unmute <nr albo nick>     pozwala mu znowu pisać
  czat [tak albo nie]       włącza i wyłącza wiadomości wszystkich graczy
  maps [tryb]               lista map z numerami
  map <nr albo mapa> [tryb] zmienia mapę od razu, do następnego głosowania albo restartu
  mode <tryb>               zmienia tryb gry na tej samej mapie: ctf, tdm, dm, bomb
  limit_wejsc [liczba]      wejścia do gry z jednego adresu IP (0 = bez limitu)
  limit_wiadomosci [liczba] ile wiadomości gracz może wysłać w 8 sekund
  limit_graczy [liczba]     ilu ludzi może grać naraz
  limit_z_adresu [liczba]   ...i ilu z jednego adresu IP
  restart                   czyta serwer.cfg i uruchamia serwer od nowa
  quit                      wyłącza serwer
  help                      ta lista
Komendy limit_… i czat bez dopisku pokazują ustawienie, a z dopiskiem zmieniają je od razu i zapisują w serwer.cfg.
Nick z samych cyfr wpisuj w cudzysłowie: kick "5"."""

# 0.5.0.4: ustawienia z serwer.cfg, które komenda o tej samej nazwie zmienia od razu, bez restartu -> pole GameServer
LIVE_SETTINGS = {"limit_graczy": "max_players", "limit_z_adresu": "max_per_address", "limit_wejsc": "join_limit", "limit_wiadomosci": "chat_limit", "czat": "chat_on"}

COMMAND_NAMES = {name: command for command, names in {
    "status": "status users players lista gracze",
    "kick": "kick wyrzuc wyrzuć",
    "ban": "ban banid zablokuj",
    "banip": "banip addip zablokujip",
    "unban": "unban removeid odblokuj",
    "unbanip": "unbanip removeip odblokujip",
    "banlist": "banlist bans",
    "listid": "listid zablokowane",
    "listip": "listip zablokowaneip",
    "last": "last wyszli",
    "mute": "mute gag wycisz",
    "unmute": "unmute ungag odcisz",
    "maps": "maps mapy",
    "map": "map changelevel mapa",
    "mode": "mode gamemode tryb",
    **{name: name for name in LIVE_SETTINGS},
    "restart": "restart",
    "quit": "quit exit koniec",
    "help": "help ? pomoc",
}.items() for name in names.split()}


def command_mode(text):
    """Tryb gry wpisany w komendzie: ctf, tdm, dm, bomb albo polska nazwa. Nieznany = AdminError."""
    key = text.strip().casefold()
    for mode in MODE_NAMES:
        if key in (mode, MODE_NAMES[mode].casefold(), MODE_SHORT[mode].casefold()):
            return mode
    raise zarzadzanie.AdminError(f"Nie ma trybu „{text.strip()}”. Tryby: " + ", ".join(f"{m} ({MODE_NAMES[m].lower()})" for m in MODE_NAMES) + ".")


def command_map(text):
    """Mapa wpisana w komendzie (numer z maps, nazwa, plik albo początek nazwy): (MapFile, tryby). Nieznana = AdminError."""
    entries = mapa.map_entries()
    text = text.strip().strip('"').strip()
    if text.isdecimal() and 1 <= int(text) <= len(entries):
        found = [entries[int(text) - 1]]
    else:
        key, plain = text.casefold(), mapa.slug(text)
        names = [(entry, (mapa.map_key(entry[0]).casefold(), entry[1].casefold()), mapa.slug(entry[1])) for entry in entries]
        found = ([e for e, exact, _ in names if key in exact or key + ".json" in exact] or [e for e, _, name in names if name == plain]
                 or [e for e, _, name in names if text and name.startswith(plain)])
    if not found:
        raise zarzadzanie.AdminError(f"Nie ma mapy „{text}”. Listę map pokazuje komenda maps.")
    if len({entry[2] for entry in found}) > 1:
        raise zarzadzanie.AdminError(f"Do „{text}” pasuje kilka map: " + ", ".join(mapa.map_key(e[0]) for e in found[:6]) + ". Wpisz dokładniej.")
    path, name, sha, modes = found[0]
    return MapFile(path, name, sha), modes


def command_player(game, arg):
    """Gracz o tym numerze albo nicku; None = nie ma takiego nicku. Zły numer = AdminError. Nick w cudzysłowie to zawsze nick."""
    quoted = len(arg) >= 2 and arg[0] == arg[-1] == '"'
    name = arg[1:-1].strip() if quoted else arg
    if not name:
        raise zarzadzanie.AdminError("Po komendzie wpisz numer gracza albo nick. Numery pokazuje komenda status.")
    if arg.isdecimal():
        target = next((p for p in game.humans() if p.id == int(arg)), None)
        if target is None:                        # 0.0.6.41: sam numer to numer gracza, więc nie szukamy nicku „5”
            raise zarzadzanie.AdminError(f"Nie ma gracza nr {arg}. Numery pokazuje komenda status. Nick z samych cyfr wpisz w cudzysłowie: \"{arg}\".")
        return target, target.name
    name = strip_vip_tag(name) or name            # nick przepisany z ekranu razem z „[VIP]”
    return next((p for p in game.humans() if same_name_key(p.name) == same_name_key(name)), None), name


def player_lines(game):
    return "\n".join(f"  {p.id}. {p.shown}  ({p.addr[0]})  fragi {p.score}, zgony {p.deaths}{', wyciszony' if game.mutes.holds(p) else ''}" for p in game.humans()) or "  Nie ma graczy (same boty)."


def ip_ban_line(entry):
    end = f"jeszcze {ban_time_text(entry['do'] - time.time())}" if "do" in entry else "na stałe"
    return "  " + "  ".join(x for x in (entry["ip"], entry["nick"], entry["data"], end) if x)


def ban_ip_command(game, arg):
    """banip <nr|nr/24|adres|grupa> [czas] [nick]. Nick to tylko dopisek do listy. Działa też kolejność z CS: banip 30 203.0.113.7
    (30 minut). Liczba bez jednostki po adresie jest odrzucana, bo nie wiadomo, czy to czas, czy nick."""
    problem = zarzadzanie.AdminError
    words = arg.split()
    if len(words) > 1 and words[0].isdecimal() and parse_ip(words[1]) is not None:
        words[:2] = [words[1], words[0] + "m" if int(words[0]) else "0"]
    who, rest = words[0], words[1:]
    try:
        seconds = ban_seconds(rest[0]) if rest else 0
    except ValueError as exc:
        raise problem(str(exc)) from None
    if seconds is None and rest[0].isdecimal():
        raise problem(f"Dopisz jednostkę czasu: {rest[0]}m (minuty), {rest[0]}h (godziny) albo {rest[0]}d (dni). Na stałe: samo banip {who}.")
    nick = settings.clean_name(" ".join(rest if seconds is None else rest[1:]))
    number, slash, mask = who.partition("/")
    if number.isdecimal():
        target, nick = command_player(game, number)
        who = target.addr[0] + slash + mask
    net = parse_ip(who)
    if net is None:
        raise problem(f"„{words[0]}” to nie jest numer gracza ani adres IP (np. 192.168.1.23 albo grupa 192.168.1.0/24).")
    if blocks_own_ip(net):
        raise problem(f"{ip_label(net)} " + ("to adres komputera" if net.num_addresses == 1 else "to grupa z adresem komputera") + " z serwerem, więc nie da się " +
                      ("go" if net.num_addresses == 1 else "jej") + " zablokować.")
    seconds = seconds or 0
    label = game.ban_ip(str(net), nick, seconds)
    return (f"Zablokowano adres IP {label}{ip_count(net)} " + (f"na {ban_time_text(seconds)}" if seconds else "na stałe") +
            (f" (gracz „{nick}”)" if nick else "")).rstrip(".") + "."


def ban_lines(game, nicks=True, ips=True):
    lines = (["Zablokowane nicki:"] + (["  " + name for name in game.banned.names] or ["  (brak)"]) if nicks else [])
    lines += (["Zablokowane adresy IP:"] + ([ip_ban_line(e) for e in game.banned_ips.entries] or ["  (brak)"]) if ips else [])
    if nicks and ips and game.mutes.active():
        lines += ["Wyciszeni:"] + [f"  {m.nick}  {m.ip}  " + ("do odciszenia" if m.until == math.inf else f"jeszcze {ban_time_text(m.until - clock())}")
                                   for m in game.mutes.active()]
    return "\n".join(lines)


def mute_command(game, arg):
    """mute <nr|nick> [czas]."""
    who, _, last = arg.rpartition(" ")
    try:
        seconds = ban_seconds(last) if who else None
    except ValueError as exc:
        raise zarzadzanie.AdminError(str(exc)) from None
    target, name = command_player(game, who if seconds is not None else arg)
    if target is None and seconds is not None:
        target, _ = command_player(game, arg)     # nick, który kończy się jak czas: „Miś 2h”
        seconds = None if target else seconds
    if target is None:
        raise zarzadzanie.AdminError(f"Nie ma gracza „{name}”. Wyciszyć można tylko kogoś, kto teraz gra. Listę graczy pokazuje komenda status.")
    game.mutes.add(target, seconds or 0)
    how_long = f"na {ban_time_text(seconds)}" if seconds else "do odciszenia albo wyłączenia serwera"
    game.log(f"Gracz „{target.name}” ({target.addr[0]}) wyciszony {how_long}")
    return f"Wyciszono: {target.name}, {how_long}.".replace("..", ".") + " Gra dalej, ale nikt nie widzi jego wiadomości."


def unmute_command(game, arg):
    """unmute <nr|nick>; nick także kogoś, kto już wyszedł."""
    target, name = command_player(game, arg)
    found = [m for m in game.mutes.active() if (target is not None and m is target.mute) or same_name_key(m.nick) == same_name_key(name)]
    if not found:
        raise zarzadzanie.AdminError(f"Gracz „{name}” nie jest wyciszony. Wyciszonych pokazuje komenda banlist.")
    for mute in found:
        game.mutes.remove(mute)
    game.log(f"Gracz „{name}” może znowu pisać")
    return f"{name} może znowu pisać wiadomości."


def game_command(game, command, arg):
    """Komenda, która dotyczy trwającej gry. Zwraca odpowiedź; AdminError = nie udało się."""
    problem = zarzadzanie.AdminError
    if command == "status":
        people = game.humans()
        return (f"{game.name or 'Serwer Miśki LL'}, wersja {GAME_VERSION}\nMapa: {game.map.name}, tryb: {MODE_NAMES[game.mode].lower()} ({game.mode})\n"
                f"Ludzie: {len(people)}, boty: {len(game.players) - len(people)}\n" + player_lines(game))
    if command == "banlist":
        return ban_lines(game)
    if command in ("listid", "listip"):
        return ban_lines(game, nicks=command == "listid", ips=command == "listip")
    if command == "last":
        lines = [f"  {e['nick']}  ({e['ip']})  {ban_time_text(time.time() - e['kiedy'])} temu" for e in game.left.recent()]
        return "\n".join(["Niedawno wyszli:"] + lines + ["Zablokować można też ich: banip <adres IP> [czas]."]) if lines else "Nikt niedawno nie wyszedł."
    if command == "maps":
        mode = command_mode(arg) if arg else None
        lines = [f"  {i}. {name}  [{mapa.map_key(path)}]  {', '.join(modes) or 'nie da się na niej grać'}"
                 for i, (path, name, _sha, modes) in enumerate(mapa.map_entries(), 1) if mode is None or mode in modes]
        return "\n".join(["Mapy:"] + lines) if lines else "Nie ma takich map."
    if not arg:
        raise problem(f"Komenda {command} wymaga dopisania, czego dotyczy. Przykłady pokazuje komenda help.")
    if command == "map":
        name, _, last = arg.rpartition(" ")
        mode = game.mode
        if name and last.casefold() in MODE_NAMES:      # map domki tdm
            arg, mode = name, last.casefold()
        choice, modes = command_map(arg)
        if not modes:
            raise problem(f"Na mapie „{choice.name}” nie da się grać.")
        if mode not in modes:
            raise problem(f"Mapa „{choice.name}” nie ma trybu {mode}. Dopisz tryb, który ma: map {arg} {modes[0]}  (ma: {', '.join(modes)}).")
    if command == "mode":
        mode = command_mode(arg)
        if mode not in mapa.playable_modes(game.map):
            raise problem(f"Mapa „{game.map.name}” nie ma trybu {mode}. Wybierz też mapę: map <mapa> {mode}. Pasujące mapy pokazuje komenda maps {mode}.")
        choice = MapFile("", game.map.name, game.map_package.sha)
    if command in ("map", "mode"):
        if game.phase == "load":
            raise problem("Serwer właśnie zmienia mapę. Spróbuj za chwilę.")
        game.change_map(choice, mode)
        return f"Zmieniam grę: {choice.name}, {MODE_NAMES[mode].lower()}. Ustawienia w serwer.cfg zostają bez zmian."
    net = parse_ip(arg)
    if command == "unban":
        nick = arg[1:-1].strip() if len(arg) > 2 and arg[0] == arg[-1] == '"' else arg
        if nick in game.banned:
            game.banned.remove(nick)
            game.log(f"Nick „{nick}” odblokowany")
            return f"Odblokowano nick „{nick}”."
        if net is None:
            raise problem(f"Nick „{nick}” nie jest zablokowany.")
        command = "unbanip"
    if command == "unbanip":
        around = game.banned_ips.around(net) if net is not None else []
        if net is None or net not in game.banned_ips.nets:
            raise problem(f"Adres „{arg}” nie jest zablokowany." if not around else
                          f"Adres {ip_label(net)} jest w zablokowanej grupie. Zdejmij blokadę całej grupy: unban {around[0]}")
        game.unban_ip(arg)
        return f"Odblokowano adres IP {ip_label(net)}." + (f" Nadal obejmuje go blokada grupy {around[0]}." if around else "")
    if command == "banip" or (command == "ban" and parse_ip(arg.split()[0]) is not None):
        return ban_ip_command(game, arg)
    if command in ("mute", "unmute"):
        return (mute_command if command == "mute" else unmute_command)(game, arg)
    target, name = command_player(game, arg)
    if command == "kick":
        if target is None:
            raise problem(f"Nie ma gracza „{name}”. Listę graczy pokazuje komenda status.")
        game.kick_by_admin(target)
        return f"Wyrzucono: {target.name}. Może wrócić; na stałe blokują komendy ban i banip."
    who, _, last = arg.rpartition(" ")
    if target is None and who and arg[0] != '"' and re.fullmatch(r"\d+(m|min|h|d)", last):     # ban 5 30m
        raise problem(f"Nick da się zablokować tylko na stałe: ban {who}. Na czas blokuje się adres IP: banip <nr albo adres IP> {last}. "
                      f"Jeśli to cały nick, wpisz go w cudzysłowie: ban \"{arg}\".")
    name = target.name if target else settings.clean_name(name)
    if not name_key(name):
        raise problem("Tego nicku nie da się zablokować.")
    game.ban(name)
    return f"Zablokowano nick „{name}” (także podobne: z kropką, cyfrą, inną wielkością liter)."


def limit_command(host, name, arg):
    """limit_wejsc, limit_wiadomosci, czat…: bez dopisku pokazuje ustawienie, z dopiskiem zmienia je w trwającej grze i zapisuje w serwer.cfg."""
    setting, field, text = BY_NAME[name], LIVE_SETTINGS[name], arg.strip('"').strip()
    allowed = "tak albo nie" if setting.low is None else f"{setting.low}–{setting.high}" + (", 0 = bez limitu" if setting.off_zero else "")
    saved = True
    if text:
        value, error = setting.parse(text)
        if error:                                  # w pliku zła liczba dostaje najbliższą dobrą, a tu lepiej zapytać jeszcze raz
            raise zarzadzanie.AdminError(f"{name}: wpisz {allowed if setting.low is None else f'liczbę ({allowed})'}. Nic nie zmieniono.")
        saved = host.args.config.save({name: value})
        with host.lock:
            setattr(host.game, field, value)
            host.game.visits.clear()               # nowy limit od razu daje cały zapas wejść, także temu, kto właśnie czeka
    with host.lock:
        game = host.game
        answer = f'{name} "{setting.to_text(getattr(game, field))}"  ({allowed})'
        if name in ("limit_wejsc", "limit_z_adresu"):
            answer += f"\nWejścia do gry z jednego adresu IP: {game.joins_text()}."
        if name in ("limit_graczy", "limit_z_adresu") and game.max_per_address > game.max_players:
            answer += f"\nUwaga: limit_graczy to {game.max_players}, więc więcej ludzi i tak nie wejdzie."
    if text:
        answer += "\nDziała od razu" + (" i jest zapisane w serwer.cfg." if saved else ", ale NIE udało się tego zapisać w serwer.cfg, więc po restarcie wróci stare ustawienie.")
    return answer


def console_command(host, line, remote=False):
    """Jedna komenda z konsoli albo (remote) z okna „Serwer w internecie”. Zwraca tekst odpowiedzi; AdminError = nie udało się."""
    word, _, arg = line.strip().partition(" ")
    command, arg = COMMAND_NAMES.get(word.casefold()), arg.strip()
    if command is None:
        raise zarzadzanie.AdminError(f"Nie ma komendy „{word}”. Listę komend pokazuje help.")
    if command == "help":
        return CONSOLE_HELP
    if command == "quit":
        if remote:                                # nikt nie włączyłby go potem z domu
            raise zarzadzanie.AdminError("Serwera nie da się wyłączyć z domu, bo z domu nie da się go potem włączyć. "
                                         "Zrób to na komputerze z serwerem (Linux: sudo systemctl stop miski-ll).")
        host.stop.set()
        return "Wyłączam serwer."
    if (command in ("restart", "map", "mode") or (command in LIVE_SETTINGS and arg)) and host.restarting:
        raise zarzadzanie.AdminError("Serwer właśnie uruchamia się ponownie. Spróbuj za chwilę.")
    if command == "restart":
        return f"Serwer uruchomi się ponownie za {host.restart()} s, z ustawieniami z serwer.cfg."
    if command in LIVE_SETTINGS:
        return limit_command(host, command, arg)
    with host.lock:
        return game_command(host.game, command, arg)


def console_commands(host):
    """Wątek czytający komendy z konsoli (serwer bez okna)."""
    time.sleep(0.5)                               # najpierw powitanie serwera, potem podpowiedź
    print("Komendy (kick, ban, map, restart, quit i inne) pokazuje help.", flush=True)
    while True:
        try:
            line = input()
        except (EOFError, KeyboardInterrupt, OSError):
            return
        if not line.strip():
            continue
        try:
            print(console_command(host, line), flush=True)
        except zarzadzanie.AdminError as exc:
            print(exc, flush=True)


if __name__ == "__main__":
    main()
