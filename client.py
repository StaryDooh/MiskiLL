"""Klient Miśki LL (Ursina, prawdziwe 3D).

Uruchom:  python client.py                          (szuka serwera w LAN)
          python client.py --host 192.168.1.20      (adres serwera podany ręcznie)
          python client.py --okno                   (w oknie zamiast pełnego ekranu)

Sterowanie: mysz – rozglądanie, LPM – strzał, WASD – ruch, spacja – skok,
Tab – tabela wyników (w CTF podzielona na drużyny), Esc – menu ustawień
(nazwa, czułość myszy, pełny ekran, wyjście), F11 – pełny ekran / okno.
Ustawienia zapisują się same (patrz settings.py).
"""
import argparse
import atexit
import functools
import json
import math
import random
import secrets
import socket
import threading

import settings

from common import (
    EYE_HEIGHT, FIRE_COOLDOWN, GAME_PORT, GAME_VERSION, GRAVITY,
    JUMP_SPEED, LEVEL_HEIGHT, MAX_HP, MAX_SHOT_RANGE, MODE_CTF, MOVE_SPEED, PROTOCOL_VERSION, RESPAWN_TIME,
    EMPTY_CHAR, SLAB, STEP_UP, STORY_HEIGHT, UPPER_FLOOR_CHARS, BEAR_HEIGHT,
    TEAM_FUR, TEAM_NAMES, WALL_CHARS, GameMap, MapDownload, decode, encode,
    clock, keep_apart, pellet_offsets,
    SHOTGUN_PELLETS, SHOTGUN_RANGE, SHOTGUN_RELOAD, TEST_BUILD, WEAPON_NAMES, WEAPON_PISTOL, WEAPON_SHOTGUN,
    RIFLE_BURST, RIFLE_COOLDOWN, WEAPON_RIFLE, RIFLE_CHAR, SHOTGUN_CHAR,
    WEAPONS, WEAPON_SMG, WEAPON_BAZOOKA, SMG_CHAR, BAZOOKA_CHAR, SMG_BURST, SMG_COOLDOWN, BAZOOKA_RELOAD,
    BAZOOKA_SPEED, BAZOOKA_FRAGMENTS, BAZOOKA_RANGE, ITEM_WEAPONS, WEAPON_SNIPER, SNIPER_CHAR, SNIPER_RELOAD,
    SNIPER_RANGE,
)
from mapa import builtin_map, cached_map, ensure_user_maps_dir, save_cached, scan_maps, share_download
from siec import ServerFinder, choose_server, local_addresses, same_server, server_label, server_pref

# Losowy identyfikator tego uruchomienia gry (wysyłany w "hello"). Gdy ta sama gra połączy się
# z nowego portu, serwer od razu oddaje jej tego samego misia zamiast tworzyć drugiego.
SESSION_ID = secrets.token_hex(8)

SERVER_ROWS = 3             # ile serwerów z sieci mieści się w menu Esc
SEND_RATE = 30              # wysyłki pozycji na sekundę
# 0.0.6.3: obie bronie cofnięte w stronę gracza – widać ok. 2/3 broni (tył jest już za krawędzią ekranu)
PISTOL_VIEW_Z = 0.37                 # psikacz w widoku z pierwszej osoby (było 0.65, potem 0.47)
PISTOL_SCALE = 0.51                  # 0.0.6.4: -40% (był wielki jak karabin), 0.0.6.5: jeszcze -15%
MUZZLE_OFFSET = (0.24, -0.22, PISTOL_VIEW_Z + 0.33 * PISTOL_SCALE)   # wylot lufy względem oczu: w prawo, w górę, do przodu
RIFLE_VIEW_POS = (0.25, -0.31, 0.44)  # szturmak (karabin szturmowy) w widoku z pierwszej osoby
RIFLE_KICK_UP = 0.012                 # odrzut szturmaka: tyle radianów w górę na każdą kulkę serii (9 kulek ≈ 6°)
RIFLE_KICK_RIGHT = 0.006              # ...i w prawo (9 kulek ≈ 3°)
RIFLE_VIEW_SCALE = 0.8
RIFLE_MUZZLE_Z = 0.56                 # wylot lufy karabinu w jego własnym układzie
RIFLE_BARREL_Y = 0.045
RIFLE_MUZZLE_OFFSET = (RIFLE_VIEW_POS[0], RIFLE_VIEW_POS[1] + RIFLE_BARREL_Y * RIFLE_VIEW_SCALE,
                       RIFLE_VIEW_POS[2] + RIFLE_MUZZLE_Z * RIFLE_VIEW_SCALE)
SHOTGUN_VIEW_POS = (0.27, -0.3, 0.47)  # było 0.72  # strzelba w widoku z pierwszej osoby (względem kamery)
SHOTGUN_MUZZLE_Z = 0.42               # wylot lufy strzelby w jej własnym układzie (z do przodu)
SHOTGUN_BARREL_Y = 0.032
SHOTGUN_VIEW_SCALE = 0.9
SHOTGUN_MUZZLE_OFFSET = (SHOTGUN_VIEW_POS[0], SHOTGUN_VIEW_POS[1] + SHOTGUN_BARREL_Y * SHOTGUN_VIEW_SCALE,
                         SHOTGUN_VIEW_POS[2] + SHOTGUN_MUZZLE_Z * SHOTGUN_VIEW_SCALE)
# 0.0.6.7: polewaczka (uzi) – krótka, w serii bije w górę i w lewo (łukiem)
SMG_VIEW_POS = (0.24, -0.27, 0.42)
SMG_VIEW_SCALE = 0.85
SMG_MUZZLE_Z = 0.33                   # wylot lufy polewaczki w jej własnym układzie
SMG_BARREL_Y = 0.015
SMG_MUZZLE_OFFSET = (SMG_VIEW_POS[0], SMG_VIEW_POS[1] + SMG_BARREL_Y * SMG_VIEW_SCALE,
                     SMG_VIEW_POS[2] + SMG_MUZZLE_Z * SMG_VIEW_SCALE)
SMG_KICK_UP = 0.006                   # odrzut na kulkę: w górę (słabnie w czasie serii)...
SMG_KICK_LEFT = 0.005                 # ...i w lewo (rośnie w czasie serii) – razem łuk w górę i w lewo
# 0.0.6.14 (życzenie autora): kulki w dominującym kolorze broni; psikacz dalej różnokolorowy (vivid_color).
# Każda kulka dostaje lekko inny odcień tego koloru, żeby seria nie była płaska.
BALL_COLORS = {
    WEAPON_SHOTGUN: [(40, 175, 70), (125, 215, 75), (150, 225, 40)],      # pompka: zielone
    WEAPON_RIFLE: [(255, 130, 30), (255, 160, 50), (240, 105, 20)],       # szturmak: pomarańczowe
    WEAPON_SMG: [(230, 35, 45), (255, 70, 60), (200, 20, 40)],            # polewaczka: czerwone
    WEAPON_BAZOOKA: [(40, 110, 235), (80, 160, 255), (30, 80, 210)],      # bazia: niebieskie
    WEAPON_SNIPER: [(150, 152, 156), (175, 177, 180), (105, 66, 38)],     # snajpa: szare i brązowe (łaciate)
}
SNIPER_BALL_SIZE = 0.06                # 0.0.6.14: jak kulki szturmaka (było 0.05)


def ball_color(weapon):
    """Kolor jednej kulki z broni: odcień jej dominującego koloru; psikacz – dowolny żywy kolor (None)."""
    shades = BALL_COLORS.get(weapon)
    if not shades:
        return None
    r, g, b = random.choice(shades)
    j = random.randint(-15, 15)
    return tuple(max(0, min(255, c + j)) for c in (r, g, b))
# 0.0.6.7: bazia (bazooka) – gruba rura na prawym ramieniu
BAZOOKA_VIEW_POS = (0.33, -0.27, 0.3)
BAZOOKA_VIEW_SCALE = 0.85
BAZOOKA_TUBE = 0.17                   # średnica rury (kula bazi ma podobną wielkość)
BAZOOKA_MUZZLE_Z = 0.42
BAZOOKA_MUZZLE_OFFSET = (BAZOOKA_VIEW_POS[0], BAZOOKA_VIEW_POS[1], BAZOOKA_VIEW_POS[2] + BAZOOKA_MUZZLE_Z * BAZOOKA_VIEW_SCALE)
# 0.0.6.10: sniperka – długa, szaro-brązowa; luneta pod prawym przyciskiem myszy
SNIPER_VIEW_POS = (0.25, -0.29, 0.42)
SNIPER_VIEW_SCALE = 0.85
SNIPER_MUZZLE_Z = 0.7
SNIPER_BARREL_Y = 0.0
SNIPER_MUZZLE_OFFSET = (SNIPER_VIEW_POS[0], SNIPER_VIEW_POS[1] + SNIPER_BARREL_Y * SNIPER_VIEW_SCALE,
                        SNIPER_VIEW_POS[2] + SNIPER_MUZZLE_Z * SNIPER_VIEW_SCALE)
SNIPER_ZOOM = 3.0                     # przybliżenie lunety (pole widzenia 3 razy węższe; 0.0.6.13: o 40% mniej, było 5)
SNIPER_AIM_SLOW = 0.6                 # w lunecie mysz obraca jeszcze wolniej (ponad zwykłe 1/SNIPER_ZOOM)
# 0.0.6.11: w lunecie lufa sama „ucieka” (życzenie autora) – płynne, nieregularne kołysanie celownika
# (suma kilku sinusów o różnych częstotliwościach); trzeba je poprawiać myszą. Wychylenie w radianach
# (miś 20 kratek dalej ma ok. 0,033 rad szerokości).
SNIPER_SWAY = ((0.014, 0.23), (0.009, 0.41), (0.005, 0.83))   # (wychylenie w poziomie, częstotliwość Hz)
SNIPER_SWAY_Y = 0.75                  # w pionie trochę mniej niż w poziomie
SNIPER_SWAY_DELAY = 0.0               # po spojrzeniu w lunetę lufa stoi tyle sekund (0.0.6.22: wcale; 0.0.6.19 – 0.3, 0.0.6.20–21 – 0.1), potem ucieka...
SNIPER_SWAY_SPEED = 1.0               # ...z pełną szybkością jak do 0.0.6.18 (0.0.6.21; w 0.0.6.19 – 0.8, w 0.0.6.20 – 0.95)
SNIPER_SCOPE_HOLD = 0.5               # 0.0.6.19: po strzale z lunety widok zostaje tyle sekund (widać trafienie), potem przeładowanie bez lunety
SNIPER_BALL_SPEED = 240.0             # kulka snajpy leci bardzo szybko (0.0.6.17: +100%, było 120)
RELOAD_TIMES = {WEAPON_SHOTGUN: SHOTGUN_RELOAD, WEAPON_BAZOOKA: BAZOOKA_RELOAD, WEAPON_SNIPER: SNIPER_RELOAD}   # bronie z paskiem przeładowania
PICKUP_MESSAGES = {
    WEAPON_SHOTGUN: "Masz pompkę! Klawisz 2 – pompka, 1 – psikacz",
    WEAPON_RIFLE: "Masz szturmak! Klawisz 3 – szturmak (seria do 9 kulek), 1 – psikacz",
    WEAPON_SMG: "Masz polewaczkę! Klawisz 4 – polewaczka (seria do 20 kulek), 1 – psikacz",
    WEAPON_BAZOOKA: "Masz bazię! Klawisz 5 – bazia (strzał co 3 sekundy), 1 – psikacz",
    WEAPON_SNIPER: "Masz snajpę! Klawisz 6, prawy przycisk myszy – luneta, 1 – psikacz",
}

BEAR_COLORS = [
    (139, 90, 43), (240, 240, 235), (60, 60, 60), (205, 133, 63),
    (120, 72, 40), (222, 184, 135), (95, 60, 35), (170, 110, 60),
]


# ---------------------------------------------------------------------------
# Sprawdzanie wiadomości od serwera
# ---------------------------------------------------------------------------
# Serwer z innej wersji gry albo uszkodzony pakiet może przysłać brakujące pole, tekst zamiast
# liczby, NaN itp. Zanim gra cokolwiek z tego użyje, przepisujemy stan do czystej postaci; gdy coś
# się nie zgadza, cały pakiet jest pomijany (ValueError) – następny przyjdzie za 1/30 s.
BAD_PACKET_ERRORS = (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError)
MAX_COORD = 100000.0        # żadna mapa nie jest tak duża
FLAG_STATES = ("base", "dropped", "carried")


def _num(value, lo=-MAX_COORD, hi=MAX_COORD):
    """Liczba skończona z zakresu (bool i tekst nie są liczbą)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"to nie liczba: {value!r}")
    value = float(value)
    if not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f"liczba spoza zakresu: {value!r}")
    return value


def _int(value, lo=-10 ** 9, hi=10 ** 9):
    if isinstance(value, bool) or not isinstance(value, int) or not lo <= value <= hi:
        raise ValueError(f"to nie liczba całkowita: {value!r}")
    return value


def _team(value):
    """Drużyna 0/1 albo None (każdy na każdego)."""
    return None if value is None else _int(value, 0, len(TEAM_NAMES) - 1)


def _list(value):
    if not isinstance(value, list):
        raise ValueError("to nie lista")
    return value


def clean_id(value):
    """Numer gracza (np. z "welcome"): liczba całkowita."""
    return _int(value)


def clean_player(pl):
    return {
        "id": _int(pl["id"]), "n": str(pl["n"])[:40], "tm": _team(pl.get("tm")),
        "x": _num(pl["x"]), "y": _num(pl["y"]), "z": _num(pl.get("z", 0.0)),
        "a": _num(pl["a"]), "p": _num(pl.get("p", 0.0), -2.0, 2.0),
        "hp": int(_num(pl["hp"], -10 ** 6, 10 ** 6)), "al": bool(pl["al"]),
        "sp": _int(pl["sp"]), "s": _int(pl.get("s", 0)), "d": _int(pl.get("d", 0)), "c": _int(pl.get("c", 0)),
        "rs": _num(pl.get("rs", 0.0), 0.0, 3600.0),
        "w": pl.get("w") if pl.get("w") in WEAPONS else WEAPON_PISTOL,
        "ow": {w for w in _list(pl.get("ow", [])) if w in WEAPONS and w != WEAPON_PISTOL},   # podniesione bronie
        # zapas pocisków każdej podniesionej broni (lista w kolejności rosnących numerów broni z "ow")
        "am": {w: _int(n, 0, 10 ** 6) for w, n in zip(sorted(w for w in _list(pl.get("ow", []))
                                                             if w in WEAPONS and w != WEAPON_PISTOL),
                                                      _list(pl.get("am", [])))},
    }


def clean_flag(f):
    if f["st"] not in FLAG_STATES:
        raise ValueError(f"nieznany stan flagi: {f['st']!r}")
    return {"t": _team(f["t"]), "st": f["st"], "x": _num(f["x"]), "y": _num(f["y"]),
            "z": _num(f.get("z", 0.0)), "c": _int(f.get("c", 0))}


def clean_shot(sh):
    out = {"o": _int(sh["o"]), "x": _num(sh["x"]), "y": _num(sh["y"]), "z": _num(sh["z"]),
           "a": _num(sh["a"]), "p": _num(sh["p"], -2.0, 2.0), "d": _num(sh["d"], 0.0, MAX_COORD),
           "h": _int(sh.get("h", 0)),
           "w": sh["w"] if sh.get("w") in (WEAPON_RIFLE, WEAPON_SMG, WEAPON_BAZOOKA, WEAPON_SNIPER) else WEAPON_PISTOL}
    if out["w"] == WEAPON_BAZOOKA:                 # bazia: numer kuli; wybuch – kierunki i odległości odłamków
        out["r"] = _int(sh.get("r", 0))
        out["e"] = bool(sh.get("e", 0))
        if out["e"]:
            fa = [_num(v, -100.0, 100.0) for v in _list(sh["fa"])][:BAZOOKA_FRAGMENTS * 2]
            fp = [_num(v, -2.0, 2.0) for v in _list(sh["fp"])][:len(fa)]
            fd = [_num(v, 0.0, MAX_COORD) for v in _list(sh["fd"])][:len(fa)]
            if not len(fa) == len(fp) == len(fd):
                raise ValueError("złe odłamki")
            out.update({"fa": fa, "fp": fp, "fd": fd})
    if sh.get("w") == WEAPON_SHOTGUN:              # strzelba: numer strzału, odległości i trafienia kulek śrutu
        ds = [_num(d, 0.0, MAX_COORD) for d in _list(sh["ds"])][:SHOTGUN_PELLETS]
        hs = [bool(h) for h in _list(sh.get("hs", []))][:len(ds)]
        out.update({"w": WEAPON_SHOTGUN, "s": _int(sh["s"], 0, 10 ** 9), "ds": ds, "hs": hs + [False] * (len(ds) - len(hs))})
    return out


def clean_vote(v):
    """Głosowanie po rundzie: rodzaj, numer, opcje (napisy), liczba głosów, sekundy do końca."""
    if not isinstance(v, dict) or v.get("k") not in ("map", "mode"):
        raise ValueError("złe głosowanie")
    labels = [str(o).replace("<", "(").replace(">", ")")[:40] for o in _list(v.get("o", []))][:9]
    counts = [_int(c, 0, 10 ** 6) for c in _list(v.get("c", []))][:len(labels)]
    if not labels or len(counts) != len(labels):
        raise ValueError("złe opcje głosowania")
    return {"k": v["k"], "id": _int(v.get("id", 0)), "o": labels, "c": counts,
            "t": _num(v.get("t", 0.0), 0.0, 600.0), "n": _int(v.get("n", 0), 0, 10 ** 6)}


def clean_state(msg):
    """Wiadomość "state" sprawdzona i przepisana; ValueError (albo KeyError/TypeError), gdy jest zła."""
    mode = msg.get("m", "")
    if not isinstance(mode, str):
        raise ValueError("zły tryb gry")
    state = {
        "m": mode,
        "p": [clean_player(pl) for pl in _list(msg.get("p", []))],
        "ev": [str(e)[:200] for e in _list(msg.get("ev", []))][:20],
        "sh": [clean_shot(sh) for sh in _list(msg.get("sh", []))],
        "ctf": {},
        "ms": str(msg.get("ms", ""))[:64],          # początek skrótu mapy serwera (zmienia się po głosowaniu)
        "rw": str(msg.get("rw", ""))[:120],         # kto wygrał rundę ("" – runda trwa)
        "flim": _int(msg.get("flim", 0), 0, 1000),  # „każdy na każdego”: fragi do wygranej
        "vote": clean_vote(msg["vote"]) if msg.get("vote") is not None else None,
        "it": [bool(v) for v in _list(msg.get("it", []))][:4096],   # które bronie leżą na mapie
        # broń po zabitych misiach: (numer, x, y, z, broń)
        "dr": [(_int(d[0]), _num(d[1]), _num(d[2]), _num(d[3]), d[4]) for d in _list(msg.get("dr", []))[:200]
               if isinstance(d, list) and len(d) == 5 and d[4] in WEAPONS and d[4] != WEAPON_PISTOL],
    }
    if mode == MODE_CTF:
        ts = _list(msg.get("ts", [0, 0]))
        if len(ts) != 2:
            raise ValueError("zły wynik drużyn")
        win = _int(msg.get("win", -1), -1, len(TEAM_NAMES) - 1)
        state["ctf"] = {"fl": [clean_flag(f) for f in _list(msg.get("fl", []))],
                        "ts": [_int(ts[0]), _int(ts[1])], "lim": _int(msg.get("lim", 0)), "win": win}
    return state


# ---------------------------------------------------------------------------
# Wyszukanie serwera w sieci lokalnej (przed otwarciem okna)
# ---------------------------------------------------------------------------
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


def main():
    ap = argparse.ArgumentParser(description="Klient Miśki LL")
    ap.add_argument("--host", default="auto", help="adres serwera albo 'auto' (szukaj w LAN)")
    ap.add_argument("--port", type=int, default=GAME_PORT)
    ap.add_argument("--name", default=None, help="nazwa na tę jedną grę (zapisaną zmienisz w menu Esc)")
    ap.add_argument("--okno", action="store_true", help="uruchom w oknie")
    ap.add_argument("--fullscreen", action="store_true", help="uruchom na pełnym ekranie")
    ap.add_argument("--screenshot", default="", help="(test) zapisz zrzut ekranu po kilku sekundach i wyjdź")
    args = ap.parse_args()

    ensure_user_maps_dir()                      # „Moje mapy” zakłada gra, nie instalator (od 0.0.4.0)
    # spis skrótów map w tle: wejście na serwer nie czeka na przeglądanie folderów map (od 0.0.4.11)
    threading.Thread(target=scan_maps, daemon=True).start()
    cfg = settings.load()
    host, port = args.host, args.port
    auto_pick = False
    # Serwerów w LAN słuchamy zawsze – menu Esc pokazuje ich listę (także gdy adres podano ręcznie).
    finder = ServerFinder()
    if host == "auto":
        print("Szukam serwerów Miśki LL w sieci lokalnej...")
        servers = finder.wait(1.6)             # serwer rozgłasza się co sekundę
        if not any(s["ok"] for s in servers):
            servers = finder.wait(1.4)
        for s in servers:
            print(f"  znaleziono: {server_label(s)}  ({s['ip']}:{s['port']})")
        chosen = choose_server(servers, cfg["last_server"])
        if chosen:
            host, port = chosen["ip"], chosen["port"]
            print(f"Łączę z serwerem: {host}:{port}")
        else:
            # Nic zgodnego: próbujemy ten komputer, a gra dalej słucha i sama przejdzie na serwer, który się pojawi.
            host, auto_pick = "127.0.0.1", True
            print("Nie znaleziono serwera w mojej wersji, próbuję 127.0.0.1 i szukam dalej")

    # Ursinę importujemy dopiero tutaj, żeby wyszukiwanie serwera działało bez okna.
    first_run = not settings.exists()
    if args.okno:
        cfg["fullscreen"] = False
    elif args.fullscreen:
        cfg["fullscreen"] = True
    name = settings.clean_name(args.name) if args.name is not None else cfg["name"]
    run_game(host, port, cfg, name, first_run, args.screenshot, finder, auto_pick)


# ---------------------------------------------------------------------------
# Gra
# ---------------------------------------------------------------------------
def configure_frozen_panda():
    """W wersji .exe Panda3D nie znajduje sama swojego Config.prc (wtyczka grafiki itd.)."""
    import os
    import sys
    if not getattr(sys, "frozen", False):
        return
    from panda3d.core import Filename, loadPrcFile
    prc = os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(sys.executable)), "panda3d", "etc", "Config.prc")
    if os.path.exists(prc):
        loadPrcFile(Filename.fromOsSpecific(prc))


def enable_dpi_awareness():
    """Windows z powiększeniem ekranu (np. 125%, 150%): bez tego system rysuje grę w mniejszej
    rozdzielczości i rozciąga ją (rozmazany obraz). Zwraca skalę ekranu (1.0 = 100%)."""
    import sys
    if sys.platform != "win32":
        return 1.0
    import ctypes
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(2)      # per-monitor (Windows 8.1+)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()       # starsze Windowsy
        except Exception:
            return 1.0
    try:
        return max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
    except Exception:
        return 1.0


# Typowe rozdzielczości do wyboru w menu (pokazujemy tylko nie większe niż monitor).
RESOLUTIONS = [(3840, 2160), (2560, 1440), (2560, 1080), (1920, 1200), (1920, 1080), (1680, 1050),
               (1600, 900), (1440, 900), (1366, 768), (1280, 800), (1280, 720), (1024, 768)]


def run_game(host, port, cfg, name, first_run, screenshot_path, finder=None, auto_pick=False):
    dpi_scale = enable_dpi_awareness()      # przed Ursiną: ona pyta system o rozmiar monitora
    configure_frozen_panda()
    from panda3d.core import WindowProperties
    from ursina import (
        Button, Entity, InputField, Mesh, Sky, Slider, Text, Texture, Ursina, Vec3, application, camera, color, destroy,
        held_keys, invoke, time as utime, window,
    )
    from pathlib import Path

    from ursina.shaders import basic_lighting_shader

    from efekty import BALL_SIZE, BAZOOKA_BALL_SIZE, FRAGMENT_SIZE, SMG_BALL_SIZE, KOLOR_SHADER, MUR_SHADER, PELLET_SIZE, RIFLE_BALL_SIZE, TRAWA_SHADER, Bees, ShotEffects, Sounds   # efekty strzałów (importują Ursinę, więc dopiero tutaj)

    fullscreen = cfg["fullscreen"]
    import os
    import sys
    from panda3d.core import Filename
    here = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    icon = os.path.join(here, "miski.ico")
    icon = Filename.fromOsSpecific(icon).getFullpath() if os.path.exists(icon) else "textures/ursina.ico"
    app = Ursina(title=f"Miśki LL {GAME_VERSION}", development_mode=False, icon=icon,
                 fullscreen=fullscreen, borderless=fullscreen)
    window.color = color.rgb32(120, 170, 220)
    window.fps_counter.enabled = True
    window.exit_button.visible = False
    # Prosty shader z cieniowaniem według kierunku ścian: działa też na słabych
    # kartach graficznych (lit_with_shadows_shader potrafi wywrócić stare sterowniki).
    Entity.default_shader = basic_lighting_shader
    camera.fov = cfg["fov"]                 # pole widzenia w poziomie (menu Esc)
    camera.clip_plane_near = 0.05

    def rgb(c, k=1.0):
        return color.rgb32(int(min(255, c[0] * k)), int(min(255, c[1] * k)), int(min(255, c[2] * k)))

    def map_to_world(x, y, z=0.0):
        """Mapa (x, y) + wysokość z  ->  Ursina (x, y w górę, z w głąb)."""
        return Vec3(x, z, y)

    def angle_to_rot_y(a):
        """Kąt z mapy (0 = +x) -> rotation_y w Ursinie (0 = +z, zgodnie z zegarem)."""
        return 90.0 - math.degrees(a)

    # --- Świat ---------------------------------------------------------
    Sky(texture="sky_sunset")

    # Świat budujemy dopiero, gdy mamy mapę serwera (ze schowka albo pobraną w kawałkach).
    LEVEL_COLORS = [(110, 150, 90), (150, 140, 105), (165, 150, 115), (178, 162, 125),
                    (190, 174, 136), (200, 186, 148), (210, 198, 160)]
    WALL_STYLES = {
        "#": dict(texture="brick", color=color.rgb32(190, 120, 100)),      # cegła (zastępowana starym murem)
        "W": dict(texture="white_cube", color=color.rgb32(150, 100, 55)),  # drewno (zastępowane starymi deskami)
        "M": dict(texture="white_cube", color=color.rgb32(240, 180, 40)),  # miód (zastępowany plastrem miodu)
    }

    # Łąka: tekstura trawy z tekstury.py (bezszwowa, 1 kafelek na GRASS_TILE x GRASS_TILE kratek).
    # Mipmapy + filtrowanie anizotropowe: trawa nie migocze i jest ostra także daleko.
    GRASS_TILE = 4
    grass_path = os.path.join(here, "tekstury", "trawa.png")
    grass_tex = None
    if os.path.isfile(grass_path):
        grass_tex = Texture(Path(grass_path), filtering="mipmap")
        grass_tex._texture.setAnisotropicDegree(8)
    else:
        print("Brak tekstury trawy:", grass_path)

    brick_path = os.path.join(here, "tekstury", "cegly.png")
    if os.path.isfile(brick_path):          # stary ceglany mur z tekstury.py
        brick_tex = Texture(Path(brick_path), filtering="mipmap")
        brick_tex._texture.setAnisotropicDegree(8)
        WALL_STYLES["#"] = dict(texture=brick_tex, color=color.white, shader=MUR_SHADER)
    else:
        print("Brak tekstury muru:", brick_path)

    planks_path = os.path.join(here, "tekstury", "deski.png")
    planks_tex = None                       # deski: ściana W, podłoga „deski” na parterze i na piętrze
    if os.path.isfile(planks_path):         # stare deski z tekstury.py (ten sam shader co mur)
        planks_tex = Texture(Path(planks_path), filtering="mipmap")
        planks_tex._texture.setAnisotropicDegree(8)
        WALL_STYLES["W"] = dict(texture=planks_tex, color=color.white, shader=MUR_SHADER)
    else:
        print("Brak tekstury desek:", planks_path)

    concrete_path = os.path.join(here, "tekstury", "beton.png")
    concrete_tex = None                     # beton: podłoga do wyboru w edytorze, podwyższenia i schody
    if os.path.isfile(concrete_path):
        concrete_tex = Texture(Path(concrete_path), filtering="mipmap")
        concrete_tex._texture.setAnisotropicDegree(8)
    else:
        print("Brak tekstury betonu:", concrete_path)

    honey_path = os.path.join(here, "tekstury", "miod.png")
    if os.path.isfile(honey_path):          # plaster miodu: większe komórki (1 kafelek = 2 kratki), bez mchu
        honey_tex = Texture(Path(honey_path), filtering="mipmap")
        honey_tex._texture.setAnisotropicDegree(8)
        WALL_STYLES["M"] = dict(texture=honey_tex, color=color.white, shader=MUR_SHADER,
                                inputs={"tile_size": 2.0, "aging": 0.0})
    else:
        print("Brak tekstury miodu:", honey_path)

    def build_world(m):
        """Buduje bryły świata (łąka, beton, ściany) z mapy m."""
        root = Entity()
        if grass_tex is not None:
            Entity(parent=root, model="plane", texture=grass_tex, color=color.white, shader=TRAWA_SHADER,
                   scale=(m.width, 1, m.height), position=(m.width / 2, 0, m.height / 2),
                   texture_scale=(m.width / GRASS_TILE, m.height / GRASS_TILE))
        else:
            Entity(parent=root, model="plane", texture="white_cube", color=rgb(LEVEL_COLORS[0]),
                   scale=(m.width, 1, m.height), position=(m.width / 2, 0, m.height / 2),
                   texture_scale=(m.width, m.height))

        def block_group(cells, y0, y1, texture, col, shader=None, inputs=None):
            """Jedna bryła z wielu kratek: prostopadłościany od wysokości y0 do y1."""
            if not cells:
                return
            height = y1 - y0
            group = Entity(parent=root)
            for ix, iy in cells:
                Entity(parent=group, model="cube", position=(ix + 0.5, y0 + height / 2, iy + 0.5),
                       scale=(1, height, 1))
            group.combine(include_normals=True)
            group.texture = texture
            group.color = col
            group.texture_scale = (1, max(1, round(height)))
            if shader is not None:
                group.shader = shader
                for key, value in (inputs or {}).items():
                    group.set_shader_input(key, value)

        def floor_style(kind):
            """Tekstura płyty podłogi: c = beton, d = deski (na parterze i na piętrze)."""
            if kind == "d" and planks_tex is not None:
                return planks_tex, color.white, MUR_SHADER, {"aging": 0.0}
            if concrete_tex is not None:
                return concrete_tex, color.white, MUR_SHADER, {"aging": 0.0}
            return "white_cube", rgb(LEVEL_COLORS[1]), None, None

        def raised(cells, y0, y1, lvl):
            """Podwyższenia i schody: betonowy słupek."""
            if concrete_tex is not None:
                block_group(cells, y0, y1, concrete_tex, color.white, MUR_SHADER, {"moss_at": 0.535})
            else:
                block_group(cells, y0, y1, "white_cube", rgb(LEVEL_COLORS[min(lvl, 6)]))

        stories = m.stories
        all_cells = [(ix, iy) for iy in range(m.height) for ix in range(m.width)]
        # płyty podłogi na ziemi: beton albo deski (2 cm nad łąką, żeby nie migotały)
        for kind in "cd":
            cells = [(ix, iy) for ix, iy in all_cells
                     if m.floor_kind(ix, iy) == kind and m.level(ix, iy) == 0 and m.cell(ix, iy) not in WALL_CHARS]
            block_group(cells, 0.0, 0.02, *floor_style(kind))
        # podwyższenia podłogi i schody na parterze: betonowy słupek od ziemi do poziomu
        for lvl in range(1, m.max_level() + 1):
            cells = [(ix, iy) for ix, iy in all_cells if m.level(ix, iy) == lvl and m.cell(ix, iy) not in WALL_CHARS]
            raised(cells, 0.0, lvl * LEVEL_HEIGHT, lvl)
        top = m.wall_top()
        for ch, style in WALL_STYLES.items():
            args = (style["texture"], style["color"], style.get("shader"), style.get("inputs"))
            for k, st in enumerate(stories):
                # ściana: pod wyższym piętrem kończy się pod jego stropem, bez piętra nad sobą – murkiem,
                # na najwyższym piętrze i na brzegu mapy – do nieba
                y0 = 0.0 if k == 0 else st.base - SLAB
                above = stories[k + 1] if k + 1 < len(stories) else None
                walls = [(ix, iy) for ix, iy in all_cells if st.cell(ix, iy) == ch]
                covered = [c for c in walls if above is not None and above.cell(*c) != EMPTY_CHAR]
                low = [c for c in walls if c not in set(covered) and m.parapet(*c) is not None]
                high = [c for c in walls if c not in set(covered) and m.parapet(*c) is None]
                if covered:
                    block_group(covered, y0, above.base - SLAB, *args)
                if low:
                    block_group(low, y0, m.parapet(*low[0]), *args)
                block_group(high, y0, top, *args)
        for k, st in enumerate(stories[1:], 1):
            # strop = podłoga piętra (deski albo beton), a na nim podwyższenia piętra
            for kind in UPPER_FLOOR_CHARS:
                cells = [(ix, iy) for ix, iy in all_cells if st.cell(ix, iy) not in WALL_CHARS + EMPTY_CHAR
                         and m.floor_kind(ix, iy, k) == kind]
                block_group(cells, st.base - SLAB, st.base, *floor_style(kind))
            for lvl in range(1, m.max_level(k) + 1):
                cells = [(ix, iy) for ix, iy in all_cells if st.level(ix, iy) == lvl
                         and st.cell(ix, iy) not in WALL_CHARS + EMPTY_CHAR]
                raised(cells, st.base, st.base + lvl * LEVEL_HEIGHT, lvl)
        return root

    # --- Rurki (lufa, szyjka zasobnika) ----------------------------------

    def tube_mesh(sides=20):
        """Rura o średnicy 1 i długości 1 wzdłuż osi z (od -0.5 do 0.5), z gładkimi normalnymi
        (bez numpy – Mesh.generate_normals go wymaga, a gra go nie ma)."""
        verts, norms, tris = [], [], []
        for i in range(sides + 1):
            ang = 2 * math.pi * i / sides
            nx, ny = math.cos(ang), math.sin(ang)
            for z in (-0.5, 0.5):
                verts.append(Vec3(nx * 0.5, ny * 0.5, z))
                norms.append(Vec3(nx, ny, 0))
        for i in range(sides):
            a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
            tris += [a, b, c, b, d, c]
        return Mesh(vertices=verts, triangles=tris, normals=norms)

    # --- Kolorowy pistolecik na kulki (0.0.5.0) ----------------------------
    # Wzór od autora: pistolet do paintballa – grafitowy korpus, turkusowe wstawki, pomarańczowe dodatki,
    # przezroczysty zasobnik pełen kolorowych kulek na górze. Tylko wygląd: strzela jak dawny Miodomiot.
    GRAFIT = (62, 64, 72)
    TURKUS = (40, 185, 205)
    POMARANCZ = (255, 130, 30)
    PISTOL_MUZZLE_Z = 0.31        # wylot lufy w układzie pistoletu (z do przodu)
    def make_pistol(parent, **kw):
        """Pistolecik z prostych brył; z = do przodu, y = w górę. Zwraca całość (Entity)."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)

        def box(col, scale, **pos):
            return Entity(parent=root, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def ball(col, scale, **pos):
            return Entity(parent=root, model="sphere", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, **pos):
            # każda rurka ma własną siatkę (jedną wspólną Ursina przepięłaby tylko do ostatniej)
            return Entity(parent=root, model=tube_mesh(), color=color.rgb32(*col), scale=(diameter, diameter, length),
                          shader=KOLOR_SHADER, **pos)

        # korpus: grafitowy zamek z szyną na górze, turkusowy przód, pomarańczowy tył
        box(GRAFIT, (0.085, 0.085, 0.3), z=-0.06)
        box((40, 42, 48), (0.05, 0.018, 0.27), y=0.05, z=-0.06)                  # szyna
        box(TURKUS, (0.095, 0.095, 0.1), z=0.12)                                 # turkusowy przód
        box(TURKUS, (0.09, 0.03, 0.18), y=-0.045, z=0.02)                         # turkusowy spód zamka
        box(POMARANCZ, (0.092, 0.07, 0.035), z=-0.22)                             # pomarańczowy tył
        box(POMARANCZ, (0.1, 0.035, 0.04), y=0.005, z=0.03)                       # pomarańczowa płytka z boku
        for side in (-1, 1):
            ball((210, 40, 160), 0.028, x=0.047 * side, y=0.015, z=-0.1)         # różowe pokrętła
        # lufa: okrągła, z pomarańczowym pierścieniem i ciemnym wylotem
        tube(POMARANCZ, 0.07, 0.03, z=0.18)
        tube(GRAFIT, 0.055, 0.14, z=0.24)
        tube((30, 30, 34), 0.065, 0.03, z=PISTOL_MUZZLE_Z - 0.015)
        # rączka: turkusowa, pochylona do tyłu, z pomarańczowymi okładkami i pomarańczową stopką
        grip = Entity(parent=root, y=-0.04, z=-0.15, rotation_x=-14)
        Entity(parent=grip, model="cube", color=color.rgb32(*TURKUS), scale=(0.075, 0.2, 0.09), y=-0.1,
               shader=KOLOR_SHADER)
        Entity(parent=grip, model="cube", color=color.rgb32(*POMARANCZ), scale=(0.082, 0.12, 0.04), y=-0.1,
               z=-0.015, shader=KOLOR_SHADER)
        Entity(parent=grip, model="cube", color=color.rgb32(*POMARANCZ), scale=(0.085, 0.025, 0.1), y=-0.205,
               shader=KOLOR_SHADER)
        Entity(parent=grip, model="sphere", color=color.rgb32(30, 30, 34), scale=(0.045, 0.045, 0.06), y=-0.205,
               z=-0.065, shader=KOLOR_SHADER)                                     # czarny zbiorniczek powietrza
        # kabłąk i spust
        box(GRAFIT, (0.025, 0.014, 0.1), y=-0.13, z=-0.04)
        box(GRAFIT, (0.025, 0.08, 0.014), y=-0.09, z=0.01)
        box(POMARANCZ, (0.018, 0.05, 0.016), y=-0.085, z=-0.05, rotation_x=15)  # spust
        # 0.0.6.3: bez zasobnika z kolorowymi kulkami na górze (próba autora)
        return root

    # --- Strzelba na kulki (0.0.6.1) ----------------------------------------
    # Wzór od autora (drugi obrazek, 0.0.6.1 – krótsza niż w 0.0.6.0): czarna kolba z chwytem pistoletowym,
    # ciemny zamek w kolorowe chlapnięcia farby z czarną szyną na górze, lufa i rura pod nią mieniące się
    # fioletem, turkusem i złotem, fioletowy hamulec wylotowy z muszką i zielono-turkusowo-niebieska pompka.
    # 0.0.6.5: dominujący kolor ZIELONY (życzenie autora – bronie rozróżnia się po kolorze)
    FIOLET = (40, 165, 70)        # lufa, hamulec, obejma (dawniej fioletowe)
    TURKUS2 = (125, 215, 75)      # jasnozielony środek lufy i rury
    ZLOTO = (75, 125, 40)         # oliwkowy przód rury
    LIMONKA = (150, 225, 40)
    NIEBIESKI = (30, 115, 55)     # ciemnozielony przód pompki
    CZARNY = (30, 56, 34)         # kolba i drobne części: bardzo ciemna zieleń
    SPLASH = [(255, 70, 90), (255, 210, 40), (60, 210, 90), (60, 150, 255), (255, 130, 30), (200, 80, 230),
              (40, 215, 215), (255, 90, 170), (150, 230, 60)]

    def make_shotgun(parent, detail=True, **kw):
        """Strzelba z prostych brył; z = do przodu, y = w górę. Zwraca całość (Entity) z polem .pump
        (pompka, przesuwana przy przeładowaniu). detail=False – mniej szczegółów (misie, broń na podłodze)."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
        rng = random.Random(12)

        def box(col, scale, parent=root, **pos):
            return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, parent=root, **pos):
            return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                          scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

        # kolba: czarna, z gumową stopką i chwytem pistoletowym
        box(CZARNY, (0.07, 0.15, 0.03), y=-0.045, z=-0.385)
        box(CZARNY, (0.064, 0.09, 0.2), y=-0.03, z=-0.28, rotation_x=-7)
        box((55, 100, 60), (0.066, 0.035, 0.12), y=-0.05, z=-0.31, rotation_x=-7)       # wgłębienie kolby
        box(CZARNY, (0.06, 0.15, 0.075), y=-0.09, z=-0.175, rotation_x=-24)            # chwyt
        # zamek: ciemny, w kolorowe chlapnięcia, z czarną szyną i okienkiem wyrzutnika
        box((45, 95, 50), (0.08, 0.095, 0.2), z=-0.055)
        box(CZARNY, (0.034, 0.016, 0.19), y=0.055, z=-0.055)
        if detail:
            for i in range(7):                                                         # ząbki szyny
                box((20, 20, 24), (0.04, 0.008, 0.01), y=0.064, z=-0.14 + i * 0.028)
        box((20, 20, 24), (0.004, 0.03, 0.08), x=0.04, y=0.015, z=-0.02)              # okienko wyrzutnika
        box((185, 185, 195), (0.005, 0.012, 0.05), x=0.041, y=0.015, z=-0.02)        # zamek (srebrny)
        for _ in range(16 if detail else 6):                                          # chlapnięcia farby
            side = rng.choice((-1, 1))
            sz = rng.uniform(0.009, 0.024)
            Entity(parent=root, model="sphere", color=color.rgb32(*rng.choice(SPLASH)), shader=KOLOR_SHADER,
                   scale=(0.004, sz, sz * rng.uniform(1.0, 1.8)), x=side * 0.041, y=rng.uniform(-0.04, 0.04),
                   z=rng.uniform(-0.15, 0.04), rotation_x=rng.uniform(-40, 40))
        star = Entity(parent=root, x=-0.0425, y=0.0, z=-0.09)                         # „graffiti”
        for i, col in enumerate(((255, 210, 40), (255, 90, 170), (60, 150, 255))):
            box(col, (0.003, 0.05 - i * 0.012, 0.012), parent=star, rotation_x=i * 60)
            box(col, (0.003, 0.012, 0.07 - i * 0.015), parent=star, rotation_x=i * 60 + 30)
        # kabłąk i spust
        box(CZARNY, (0.02, 0.012, 0.09), y=-0.095, z=-0.085)
        box(CZARNY, (0.02, 0.05, 0.012), y=-0.072, z=-0.04)
        box((20, 20, 24), (0.014, 0.04, 0.012), y=-0.065, z=-0.09, rotation_x=15)
        # lufa: fiolet -> turkus -> fiolet, z otworami z przodu, hamulcem wylotowym i muszką
        y = SHOTGUN_BARREL_Y
        tube(FIOLET, 0.054, 0.11, y=y, z=0.1)             # 0.0.6.2: grubsza lufa (było 0.042)
        tube(TURKUS2, 0.054, 0.13, y=y, z=0.22)
        tube(FIOLET, 0.054, 0.12, y=y, z=0.345)
        if detail:
            for i in range(3):
                for side in (-1, 1):
                    box(CZARNY, (0.004, 0.014, 0.03), x=0.027 * side, y=y, z=0.3 + i * 0.035)
        tube(FIOLET, 0.068, 0.06, y=y, z=SHOTGUN_MUZZLE_Z - 0.03)                     # hamulec wylotowy
        for side in (-1, 1):
            box(CZARNY, (0.004, 0.022, 0.035), x=0.034 * side, y=y, z=SHOTGUN_MUZZLE_Z - 0.03)
        box(CZARNY, (0.01, 0.03, 0.018), y=y + 0.042, z=SHOTGUN_MUZZLE_Z - 0.03)    # muszka
        # rura pod lufą (turkus -> złoto) z fioletowym obejmą i fioletową radełkowaną zaślepką
        tube(CZARNY, 0.036, 0.08, y=-0.03, z=0.08)
        tube(TURKUS2, 0.036, 0.13, y=-0.03, z=0.24)
        tube(ZLOTO, 0.036, 0.08, y=-0.03, z=0.345)
        tube(FIOLET, 0.044, 0.04, y=-0.03, z=0.405)
        box(FIOLET, (0.022, 0.075, 0.025), y=0.0, z=0.37)                              # obejma lufy i rury
        # pompka: zielona -> turkusowa -> niebieska, karbowana (ruchoma)
        pump = Entity(parent=root, y=-0.03, z=0.0)
        tube(LIMONKA, 0.066, 0.08, parent=pump, z=0.12)
        tube((95, 200, 90), 0.066, 0.04, parent=pump, z=0.18)
        tube(NIEBIESKI, 0.066, 0.05, parent=pump, z=0.225)
        if detail:
            for i in range(4):
                tube((110, 180, 30), 0.072, 0.008, parent=pump, z=0.092 + i * 0.019)
        root.pump = pump
        return root

    # --- Karabin szturmowy (0.0.6.4) -----------------------------------------
    # Wzór od autora: karabin w kolorowy „kamuflaż” z farby – niebieski i fioletowy z różowymi i pomarańczowymi
    # chlapnięciami, żółte dodatki (rączka napinacza, przyciski), kolimator na górze, długie łoże z otworami,
    # pionowy chwyt pod łożem, długi magazynek, ażurowa kolba.
    # 0.0.6.5: dominujący kolor POMARAŃCZOWY (życzenie autora), dodatki żółte i brązowe
    K_NIEB = (255, 140, 30)       # górna komora, kolba (dawniej niebieskie)
    K_FIOL = (215, 95, 20)        # ciemniejszy pomarańcz: dolna komora, chwyty, magazynek
    K_ROZ = (255, 175, 70)        # jasny pomarańcz: łoże, tłumik
    K_POM = (110, 55, 20)         # brązowe paski i pierścień lufy
    K_ZOLTY = (245, 230, 50)
    K_CIEMNY = (36, 30, 28)
    K_PLAMY = [(255, 220, 60), (200, 60, 30), (255, 205, 130), (120, 60, 20), (255, 110, 0), (250, 240, 120)]

    def make_rifle(parent, detail=True, **kw):
        """Karabin z prostych brył; z = do przodu, y = w górę. Wylot lufy: z = RIFLE_MUZZLE_Z, y = RIFLE_BARREL_Y."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
        rng = random.Random(33)

        def box(col, scale, parent=root, **pos):
            return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, parent=root, **pos):
            return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                          scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

        def splats(cx, cy, cz, half_x, size_y, size_z, count):
            for _ in range(count if detail else max(2, count // 3)):
                side = rng.choice((-1, 1))
                sz = rng.uniform(0.01, 0.026)
                Entity(parent=root, model="sphere", color=color.rgb32(*rng.choice(K_PLAMY)), shader=KOLOR_SHADER,
                       scale=(0.004, sz, sz * rng.uniform(1.0, 2.0)), x=cx + side * (half_x + 0.001),
                       y=cy + rng.uniform(-size_y, size_y) / 2, z=cz + rng.uniform(-size_z, size_z) / 2,
                       rotation_x=rng.uniform(-50, 50))

        # kolba: ażurowa (dwa ramiona), niebiesko-fioletowa, z ciemną stopką
        box(K_NIEB, (0.05, 0.035, 0.17), y=0.03, z=-0.38)                                 # górne ramię
        box(K_FIOL, (0.045, 0.03, 0.19), y=-0.035, z=-0.36, rotation_x=-22)                # dolne ramię (skos)
        box(K_NIEB, (0.055, 0.14, 0.035), y=-0.01, z=-0.47)                                # tył kolby
        box(K_CIEMNY, (0.06, 0.15, 0.012), y=-0.01, z=-0.492)                              # stopka
        tube(K_FIOL, 0.04, 0.14, y=0.03, z=-0.25)                                         # rura kolby
        splats(0, 0.0, -0.4, 0.027, 0.1, 0.12, 6)
        # komora: dolna fioletowa, górna niebieska; żółte przyciski i rączka napinacza
        box(K_FIOL, (0.066, 0.07, 0.24), y=0.0, z=-0.06)
        box(K_NIEB, (0.064, 0.055, 0.26), y=0.06, z=-0.05)
        box(K_CIEMNY, (0.03, 0.014, 0.25), y=0.094, z=-0.05)                              # szyna
        box(K_ZOLTY, (0.05, 0.016, 0.03), y=0.08, z=-0.175)                               # rączka napinacza
        for zz, yy in ((-0.15, 0.0), (-0.07, -0.02), (0.03, 0.03)):
            box(K_ZOLTY, (0.072, 0.015, 0.015), y=yy, z=zz)                                # żółte przyciski
        splats(0, 0.02, -0.06, 0.033, 0.11, 0.24, 14)
        # kolimator na górze
        box(K_NIEB, (0.05, 0.055, 0.075), y=0.13, z=-0.07)
        box(K_CIEMNY, (0.036, 0.034, 0.08), y=0.135, z=-0.07)                              # okienko
        tube(K_CIEMNY, 0.03, 0.02, x=0.032, y=0.125, z=-0.05, rotation_y=90)               # pokrętło
        # chwyt pistoletowy, kabłąk, spust
        grip = Entity(parent=root, y=-0.04, z=-0.13, rotation_x=-18)
        box(K_FIOL, (0.052, 0.14, 0.06), parent=grip, y=-0.07)
        box(K_NIEB, (0.054, 0.06, 0.03), parent=grip, y=-0.08, z=-0.012)
        box(K_CIEMNY, (0.02, 0.012, 0.08), y=-0.075, z=-0.06)
        box(K_ROZ, (0.014, 0.035, 0.012), y=-0.052, z=-0.075, rotation_x=15)               # różowy spust
        # długi magazynek (lekko wygięty do przodu)
        mag = Entity(parent=root, y=-0.04, z=0.03, rotation_x=10)
        box(K_FIOL, (0.045, 0.17, 0.07), parent=mag, y=-0.085)
        box(K_NIEB, (0.047, 0.05, 0.072), parent=mag, y=-0.12)
        box(K_POM, (0.048, 0.018, 0.073), parent=mag, y=-0.05)
        # łoże: różowo-fioletowe z otworami, szyną i przednią muszką
        box(K_ROZ, (0.066, 0.07, 0.3), y=0.045, z=0.22)
        box(K_FIOL, (0.067, 0.025, 0.12), y=0.03, z=0.26)
        box(K_CIEMNY, (0.03, 0.014, 0.3), y=0.087, z=0.22)
        if detail:
            for i in range(5):                                                              # otwory w łożu
                for side in (-1, 1):
                    box(K_CIEMNY, (0.004, 0.014, 0.035), x=0.034 * side, y=0.055, z=0.11 + i * 0.05)
        box(K_POM, (0.068, 0.008, 0.05), y=0.07, z=0.13, rotation_x=30)                    # pomarańczowe pasy
        box(K_POM, (0.068, 0.008, 0.05), y=0.07, z=0.17, rotation_x=30)
        box(K_CIEMNY, (0.012, 0.035, 0.02), y=0.11, z=0.35)                                # muszka
        box(K_CIEMNY, (0.012, 0.03, 0.02), y=0.11, z=-0.16)                                # szczerbinka
        splats(0, 0.045, 0.22, 0.033, 0.06, 0.28, 10)
        # pionowy chwyt pod łożem
        box(K_FIOL, (0.04, 0.1, 0.045), y=-0.035, z=0.25)
        # lufa: niebieska z plamkami, na końcu różowo-fioletowy tłumik płomienia
        tube(K_NIEB, 0.03, 0.16, y=RIFLE_BARREL_Y, z=0.44)
        tube(K_POM, 0.032, 0.02, y=RIFLE_BARREL_Y, z=0.43)
        tube(K_ROZ, 0.042, 0.05, y=RIFLE_BARREL_Y, z=RIFLE_MUZZLE_Z - 0.025)
        if detail:
            for side in (-1, 1):
                box(K_CIEMNY, (0.004, 0.008, 0.02), x=0.021 * side, y=RIFLE_BARREL_Y, z=RIFLE_MUZZLE_Z - 0.025)
        return root

    # --- Polewaczka (uzi, 0.0.6.7) -------------------------------------------
    # Wzór od autora: krótki pistolet maszynowy w kolorowe chlapnięcia – kanciasta komora z rowkami, krótka
    # gwintowana lufa, kolimator na górze, magazynek w chwycie, składana ażurowa kolba, limonkowe dodatki.
    # Dominujący kolor CZERWONY (życzenie autora), dodatki limonkowe i różowe (różowe kulki).
    U_CZER = (225, 35, 45)        # komora, chwyt
    U_JASNY = (255, 95, 80)       # pokrywa komory, łoże
    U_BORDO = (135, 15, 35)       # kolba, rowki, dół
    U_ROZ = (255, 60, 170)        # różowe pasy (kulki polewaczki też są różowe)
    U_LIMONKA = (185, 235, 40)
    U_CIEMNY = (36, 30, 28)
    U_PLAMY = [(255, 230, 60), (255, 60, 170), (255, 140, 30), (185, 235, 40), (255, 200, 200), (120, 10, 30)]

    def make_smg(parent, detail=True, **kw):
        """Polewaczka z prostych brył; z = do przodu, y = w górę. Wylot lufy: z = SMG_MUZZLE_Z, y = SMG_BARREL_Y."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
        rng = random.Random(44)

        def box(col, scale, parent=root, **pos):
            return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, parent=root, **pos):
            return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                          scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

        def splats(cy, cz, half_x, size_y, size_z, count):
            for _ in range(count if detail else max(2, count // 3)):
                side = rng.choice((-1, 1))
                sz = rng.uniform(0.008, 0.022)
                Entity(parent=root, model="sphere", color=color.rgb32(*rng.choice(U_PLAMY)), shader=KOLOR_SHADER,
                       scale=(0.004, sz, sz * rng.uniform(1.0, 2.0)), x=side * (half_x + 0.001),
                       y=cy + rng.uniform(-size_y, size_y) / 2, z=cz + rng.uniform(-size_z, size_z) / 2,
                       rotation_x=rng.uniform(-50, 50))

        # komora: kanciasta, czerwona, z jaśniejszą pokrywą i rowkami po bokach
        box(U_CZER, (0.072, 0.075, 0.3), y=-0.005, z=0.0)
        box(U_JASNY, (0.068, 0.03, 0.29), y=0.047, z=0.0)
        box(U_ROZ, (0.074, 0.012, 0.26), y=0.026, z=0.0)                                   # różowy pas
        if detail:
            for i in range(3):                                                              # rowki
                for side in (-1, 1):
                    box(U_BORDO, (0.004, 0.008, 0.11), x=0.037 * side, y=-0.005 - i * 0.017, z=0.06)
        box(U_CIEMNY, (0.026, 0.01, 0.22), y=0.066, z=0.0)                                # szyna
        splats(0.01, 0.0, 0.036, 0.08, 0.28, 14)
        # kolimator (ciemny, z turkusową szybką) i limonkowe pokrętło napinacza
        box(U_CIEMNY, (0.04, 0.012, 0.06), y=0.077, z=-0.01)
        box(U_CIEMNY, (0.046, 0.044, 0.055), y=0.105, z=-0.01)
        box((90, 220, 200), (0.034, 0.03, 0.004), y=0.108, z=0.018)
        tube(U_LIMONKA, 0.034, 0.022, x=-0.012, y=0.075, z=-0.115, rotation_x=90)
        # przyrządy celownicze (przód i tył)
        box(U_CZER, (0.05, 0.04, 0.02), y=0.075, z=0.135)
        box(U_CZER, (0.05, 0.035, 0.02), y=0.072, z=-0.14)
        # łoże z przodu i krótka gwintowana lufa
        box(U_JASNY, (0.074, 0.066, 0.06), y=-0.01, z=0.175)
        tube(U_CZER, 0.052, 0.05, y=SMG_BARREL_Y, z=0.225)
        tube(U_ROZ, 0.04, 0.05, y=SMG_BARREL_Y, z=0.265)
        tube(U_CIEMNY, 0.028, 0.06, y=SMG_BARREL_Y, z=SMG_MUZZLE_Z - 0.03)
        if detail:
            for i in range(4):                                                              # gwint
                tube((80, 70, 70), 0.031, 0.004, y=SMG_BARREL_Y, z=SMG_MUZZLE_Z - 0.052 + i * 0.013)
        # limonkowe ucho na pasek z boku
        tube(U_LIMONKA, 0.026, 0.008, x=-0.04, y=0.0, z=0.12, rotation_y=90)
        # chwyt z magazynkiem (w środku broni), kabłąk i limonkowy spust
        grip = Entity(parent=root, y=-0.04, z=-0.035, rotation_x=-10)
        box(U_CZER, (0.05, 0.16, 0.062), parent=grip, y=-0.08)
        box(U_BORDO, (0.052, 0.1, 0.035), parent=grip, y=-0.08, z=-0.02)                  # okładzina
        box(U_LIMONKA, (0.054, 0.022, 0.064), parent=grip, y=-0.165)                       # stopka magazynka
        box(U_LIMONKA, (0.012, 0.03, 0.01), parent=grip, y=-0.02, z=-0.034)                # bezpiecznik chwytu
        box(U_CIEMNY, (0.018, 0.012, 0.075), y=-0.088, z=0.045)
        box(U_CIEMNY, (0.018, 0.045, 0.012), y=-0.068, z=0.082)
        box(U_LIMONKA, (0.014, 0.032, 0.012), y=-0.06, z=0.035, rotation_x=15)
        # składana ażurowa kolba: dwa ramiona, zawias, stopka
        tube(U_LIMONKA, 0.03, 0.08, y=0.0, z=-0.155, rotation_y=90)                        # zawias
        for side in (-1, 1):
            box(U_BORDO, (0.008, 0.024, 0.22), x=0.028 * side, y=-0.008, z=-0.26, rotation_x=-6)
            box(U_CZER, (0.008, 0.02, 0.15), x=0.028 * side, y=-0.05, z=-0.29, rotation_x=-28)
        box(U_BORDO, (0.064, 0.11, 0.018), y=-0.045, z=-0.37)
        box(U_CIEMNY, (0.066, 0.115, 0.008), y=-0.045, z=-0.382)
        return root

    # --- Bazia (bazooka, 0.0.6.7) --------------------------------------------
    # Wzór od autora: gruba rura w chlapnięcia z rozszerzonym wylotem, luneta na górze, dwie obejmy,
    # przedni chwyt i chwyt ze spustem, kolba z tyłu, a z boku okienko z kolorowymi kulami (bez butli z gazem).
    # Dominujący kolor NIEBIESKI (życzenie autora), dodatki żółte i turkusowe.
    Z_NIEB = (40, 110, 235)       # rura
    Z_JASNY = (95, 175, 255)      # wylot, tył
    Z_GRANAT = (25, 45, 140)      # pierścienie, kolba
    Z_TURKUS = (40, 205, 230)     # chwyty
    Z_ZOLTY = (250, 220, 40)      # obejmy
    Z_CIEMNY = (30, 32, 40)
    Z_PLAMY = [(255, 60, 170), (185, 235, 40), (255, 140, 30), (250, 220, 40), (150, 230, 255), (120, 60, 200)]

    def make_bazooka(parent, detail=True, **kw):
        """Bazia z prostych brył; z = do przodu, y = w górę. Wylot: z = BAZOOKA_MUZZLE_Z, oś rury y = 0."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
        rng = random.Random(55)

        def box(col, scale, parent=root, **pos):
            return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, parent=root, **pos):
            return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                          scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

        def disc(col, diameter, **pos):
            return Entity(parent=root, model="circle", color=color.rgb32(*col), scale=diameter, double_sided=True,
                          shader=KOLOR_SHADER, **pos)

        r = BAZOOKA_TUBE / 2
        tube(Z_NIEB, BAZOOKA_TUBE, 0.78, z=-0.03)                                          # rura
        # chlapnięcia na rurze (na obwodzie)
        for _ in range(26 if detail else 8):
            ang = rng.uniform(0, 2 * math.pi)
            sz = rng.uniform(0.02, 0.05)
            Entity(parent=root, model="sphere", color=color.rgb32(*rng.choice(Z_PLAMY)), shader=KOLOR_SHADER,
                   scale=(0.006, sz, sz * rng.uniform(1.0, 1.8)), x=math.cos(ang) * (r + 0.001),
                   y=math.sin(ang) * (r + 0.001), z=rng.uniform(-0.36, 0.3), rotation_z=math.degrees(ang))
        # rozszerzony wylot: szerszy pierścień, w środku ciemno
        tube(Z_JASNY, BAZOOKA_TUBE * 1.28, 0.07, z=BAZOOKA_MUZZLE_Z - 0.035)
        tube(Z_GRANAT, BAZOOKA_TUBE * 1.12, 0.03, z=BAZOOKA_MUZZLE_Z - 0.085)
        disc(Z_CIEMNY, BAZOOKA_TUBE * 0.95, z=BAZOOKA_MUZZLE_Z - 0.06)
        # obejmy (żółta i turkusowa) z uchwytami na pasek
        tube(Z_ZOLTY, BAZOOKA_TUBE * 1.1, 0.045, z=0.05)
        tube(Z_TURKUS, BAZOOKA_TUBE * 1.1, 0.045, z=-0.17)
        if detail:
            for zz in (0.05, -0.17):
                tube(Z_CIEMNY, 0.03, 0.006, x=r + 0.012, y=-0.02, z=zz, rotation_y=90)
            for i in range(3):                                                              # pasy na obejmie
                box((255, 140, 30), (0.006, 0.012, 0.047), x=r * 1.1 + 0.001, y=0.03 - i * 0.025, z=0.05, rotation_x=35)
        # tył: komora z okienkiem pełnym kolorowych kul i pierścień
        tube(Z_GRANAT, BAZOOKA_TUBE * 1.06, 0.14, z=-0.36)
        tube(Z_JASNY, BAZOOKA_TUBE * 1.14, 0.035, z=-0.445)
        disc(Z_GRANAT, BAZOOKA_TUBE, z=-0.463)
        box(Z_CIEMNY, (0.008, 0.07, 0.1), x=-r * 1.06, y=0.0, z=-0.36)                  # okienko (od strony gracza)
        balls = ((255, 60, 170), (185, 235, 40), (255, 140, 30), (90, 200, 255), (250, 220, 40), (255, 80, 80))
        for i in range(6 if detail else 3):
            Entity(parent=root, model="sphere", color=color.rgb32(*balls[i]), shader=KOLOR_SHADER, scale=0.034,
                   x=-r * 1.06 - 0.004, y=-0.018 + (i % 2) * 0.034, z=-0.39 + (i // 2) * 0.03)
        # luneta na górze (na podstawie)
        box(Z_CIEMNY, (0.03, 0.03, 0.1), y=r + 0.012, z=-0.06)
        tube(Z_CIEMNY, 0.05, 0.15, y=r + 0.055, z=-0.06)
        tube(Z_GRANAT, 0.062, 0.02, y=r + 0.055, z=0.015)
        tube(Z_GRANAT, 0.058, 0.02, y=r + 0.055, z=-0.135)
        disc((80, 200, 230), 0.046, y=r + 0.055, z=0.026)
        # przedni chwyt (turkusowy z żółtą stopką)
        box(Z_CIEMNY, (0.03, 0.02, 0.06), y=-r - 0.005, z=0.2)
        fore = Entity(parent=root, y=-r - 0.01, z=0.2, rotation_x=12)
        box(Z_TURKUS, (0.04, 0.12, 0.048), parent=fore, y=-0.06)
        box(Z_ZOLTY, (0.042, 0.014, 0.05), parent=fore, y=-0.123)
        # chwyt ze spustem i kabłąk
        box(Z_GRANAT, (0.034, 0.03, 0.14), y=-r - 0.01, z=-0.1)
        grip = Entity(parent=root, y=-r - 0.02, z=-0.14, rotation_x=-14)
        box(Z_TURKUS, (0.042, 0.12, 0.05), parent=grip, y=-0.06)
        box(Z_CIEMNY, (0.016, 0.01, 0.07), y=-r - 0.085, z=-0.085)
        box((255, 140, 30), (0.012, 0.03, 0.01), y=-r - 0.05, z=-0.09, rotation_x=15)
        # kolba pod tyłem rury
        box(Z_GRANAT, (0.03, 0.03, 0.12), y=-r - 0.01, z=-0.34)
        stock = Entity(parent=root, y=-r - 0.02, z=-0.4)
        box(Z_TURKUS, (0.04, 0.11, 0.035), parent=stock, y=-0.05)
        box((255, 140, 30), (0.042, 0.014, 0.037), parent=stock, y=-0.03)
        box(Z_CIEMNY, (0.044, 0.12, 0.01), parent=stock, y=-0.05, z=-0.02)
        return root

    # --- Sniperka (karabin snajperski, 0.0.6.10) -------------------------------
    # Wzór od autora: długa smukła lufa, zamek z rączką, duża luneta na dwóch obejmach, drewniana kolba z chwytem
    # pistoletowym i podpórką policzka, magazynek pod zamkiem (bez dwójnogu i pasa – życzenie autora).
    # Dominujące kolory SZARY i CIEMNOBRĄZOWY, „łaciaty” (plamy jak u krowy – życzenie autora).
    N_SZARY = (125, 128, 132)     # lufa, zamek
    N_JASNY = (170, 172, 175)     # jasnoszare łaty
    N_BRAZ = (78, 48, 28)         # kolba i łoże (ciemny brąz)
    N_BRAZ2 = (110, 70, 40)       # jaśniejszy brąz (łaty na szarym)
    N_CIEMNY = (34, 32, 32)       # luneta, spust, magazynek

    def make_sniper(parent, detail=True, **kw):
        """Sniperka z prostych brył; z = do przodu, y = w górę. Wylot lufy: z = SNIPER_MUZZLE_Z, y = SNIPER_BARREL_Y."""
        root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
        rng = random.Random(66)

        def box(col, scale, parent=root, **pos):
            return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

        def tube(col, diameter, length, parent=root, **pos):
            return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                          scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

        def patches(cols, cy, cz, half_x, size_y, size_z, count, big=0.05):
            """Łaty (płaskie owalne plamy) na obu bokach bryły."""
            for _ in range(count if detail else max(2, count // 2)):
                side = rng.choice((-1, 1))
                sz = rng.uniform(big * 0.5, big)
                col = color.rgb32(*rng.choice(cols))
                py, pz = cy + rng.uniform(-size_y, size_y) / 2, cz + rng.uniform(-size_z, size_z) / 2
                for blob in range(3 if detail else 1):     # łata = kilka zachodzących plam (nieregularny brzeg)
                    k = sz * rng.uniform(0.55, 1.0)
                    Entity(parent=root, model="sphere", color=col, shader=KOLOR_SHADER,
                           scale=(0.003, k * rng.uniform(0.6, 1.0), k * rng.uniform(1.0, 1.6)),
                           x=side * (half_x + 0.001), y=py + rng.uniform(-0.3, 0.3) * sz * (blob > 0),
                           z=pz + rng.uniform(-0.5, 0.5) * sz * (blob > 0), rotation_x=rng.uniform(-40, 40))

        # kolba: ciemnobrązowa z jasnoszarymi łatami, chwyt pistoletowy, podpórka policzka, stopka
        box(N_BRAZ, (0.05, 0.1, 0.3), y=-0.025, z=-0.36)
        box(N_BRAZ, (0.048, 0.04, 0.2), y=0.04, z=-0.36)                                  # podpórka policzka
        box(N_BRAZ, (0.05, 0.06, 0.12), y=-0.005, z=-0.16)                                # szyjka kolby
        grip = Entity(parent=root, y=-0.04, z=-0.16, rotation_x=-20)
        box(N_BRAZ, (0.046, 0.11, 0.05), parent=grip, y=-0.05)
        box(N_CIEMNY, (0.052, 0.12, 0.016), y=-0.03, z=-0.517)                            # stopka
        patches((N_JASNY, N_SZARY), -0.02, -0.35, 0.025, 0.05, 0.24, 8, big=0.055)
        # zamek (szary z brązowymi łatami), rączka zamka z kulką, magazynek, kabłąk i spust
        box(N_SZARY, (0.046, 0.05, 0.24), y=0.02, z=-0.01)
        patches((N_BRAZ2, N_BRAZ), 0.02, -0.01, 0.023, 0.035, 0.2, 4, big=0.04)
        tube(N_SZARY, 0.012, 0.06, x=0.045, y=0.02, z=-0.1, rotation_y=90)
        Entity(parent=root, model="sphere", color=color.rgb32(*N_CIEMNY), scale=0.024, x=0.075, y=0.01, z=-0.1,
               shader=KOLOR_SHADER)
        box(N_CIEMNY, (0.034, 0.06, 0.07), y=-0.035, z=0.02)                               # magazynek
        box(N_SZARY, (0.012, 0.01, 0.07), y=-0.065, z=-0.075)                              # kabłąk
        box(N_SZARY, (0.012, 0.03, 0.01), y=-0.05, z=-0.04)
        box(N_CIEMNY, (0.01, 0.025, 0.008), y=-0.04, z=-0.075, rotation_x=15)              # spust
        # łoże pod lufą: ciemnobrązowe z łatami, z jasnym pierścieniem na końcu
        box(N_BRAZ, (0.05, 0.05, 0.3), y=-0.01, z=0.25)
        box(N_JASNY, (0.052, 0.052, 0.012), y=-0.01, z=0.4)
        patches((N_JASNY, N_SZARY), -0.01, 0.25, 0.025, 0.035, 0.28, 5, big=0.05)
        # długa lufa (szara z brązowymi łatami) z grubszym końcem
        tube(N_SZARY, 0.03, 0.5, y=SNIPER_BARREL_Y, z=0.44)
        tube(N_CIEMNY, 0.036, 0.05, y=SNIPER_BARREL_Y, z=SNIPER_MUZZLE_Z - 0.025)
        if detail:
            for zz in (0.5, 0.6):
                Entity(parent=root, model="sphere", color=color.rgb32(*N_BRAZ2), shader=KOLOR_SHADER,
                       scale=(0.031, 0.031, 0.05), y=SNIPER_BARREL_Y, z=zz)
        # luneta na dwóch obejmach: tuba, szerszy obiektyw z przodu, okular z tyłu, pokrętła
        box(N_CIEMNY, (0.02, 0.02, 0.2), y=0.053, z=-0.01)                                 # szyna
        for zz in (-0.07, 0.05):
            box(N_CIEMNY, (0.03, 0.035, 0.02), y=0.068, z=zz)
        tube(N_CIEMNY, 0.042, 0.26, y=0.095, z=-0.01)
        tube(N_CIEMNY, 0.06, 0.07, y=0.095, z=0.15)
        tube(N_SZARY, 0.062, 0.01, y=0.095, z=0.185)
        tube(N_CIEMNY, 0.052, 0.06, y=0.095, z=-0.16)
        tube(N_CIEMNY, 0.026, 0.025, y=0.125, z=0.0, rotation_x=90)                       # pokrętło na górze
        tube(N_CIEMNY, 0.026, 0.025, x=0.03, y=0.095, z=0.0, rotation_y=90)               # pokrętło z boku
        Entity(parent=root, model="circle", color=color.rgb32(70, 150, 120), scale=0.05, y=0.095, z=0.186,
               double_sided=True, shader=KOLOR_SHADER)                                     # szkło obiektywu
        return root

    # --- Model misia (placeholder z prostych brył) ----------------------
    TEAM_TAG_COLORS = [color.rgb32(255, 200, 140), color.rgb32(170, 220, 255)]

    def make_bear(pid, label, team=None):
        """Miś z ruchomymi kończynami. team=None: tryb każdy na każdego (kolor wg numeru gracza).

        Części są przypięte do „stawów” (biodra, barki, szyja), które animate_bear obraca
        przy chodzeniu, bieganiu i skakaniu. Pozycja (0, 0, 0) to miejsce między stopami."""
        fur = BEAR_COLORS[(pid - 1) % len(BEAR_COLORS)] if team is None else TEAM_FUR[team]
        if sum(fur) > 600:                                   # jasne futro: kremowy pyszczek i brzuszek
            light = color.rgb32(int(fur[0] * 0.93), int(fur[1] * 0.86), int(fur[2] * 0.72))
        else:
            light = rgb(fur, 1.4)
        dark = rgb(fur, 0.72)
        furc = rgb(fur)
        ink = color.rgb32(28, 22, 18)

        def part(parent, model="sphere", col=furc, **kw):
            return Entity(parent=parent, model=model, color=col, shader=KOLOR_SHADER, **kw)

        root = Entity()
        body = Entity(parent=root)            # całe ciało: przechylane przy śmierci, bujane w biegu
        # tułów: okrągły brzuszek, szerszy na dole
        part(body, scale=(0.62, 0.62, 0.5), y=0.66)
        part(body, scale=(0.5, 0.42, 0.42), y=0.92)
        part(body, col=light, scale=(0.38, 0.42, 0.12), y=0.64, z=0.17)
        part(body, col=dark, scale=0.12, y=0.6, z=-0.25)                  # ogonek
        # nogi (staw w biodrze): udo + stopa z jasną poduszeczką
        legs = []
        for side in (-1, 1):
            hip = Entity(parent=body, x=0.15 * side, y=0.46)
            part(hip, scale=(0.24, 0.36, 0.25), y=-0.16)
            part(hip, scale=(0.22, 0.12, 0.3), y=-0.4, z=0.05)
            part(hip, col=light, scale=(0.15, 0.08, 0.04), y=-0.4, z=0.19)
            legs.append(hip)
        # głowa (staw w szyi): duża, okrągła, z pyszczkiem, noskiem, oczkami i uszkami
        neck = Entity(parent=body, y=1.05)
        part(neck, scale=(0.52, 0.48, 0.48), y=0.18)
        part(neck, scale=(0.4, 0.3, 0.36), y=0.08)                         # policzki
        part(neck, col=light, scale=(0.26, 0.18, 0.2), y=0.1, z=0.2)       # pyszczek
        part(neck, col=ink, scale=(0.1, 0.07, 0.07), y=0.16, z=0.3)        # nosek
        part(neck, col=ink, scale=(0.08, 0.02, 0.02), y=0.04, z=0.29)      # uśmiech
        for side in (-1, 1):
            part(neck, col=ink, scale=(0.07, 0.08, 0.05), x=0.11 * side, y=0.25, z=0.2)          # oczko
            part(neck, col=color.white, scale=0.025, x=0.11 * side + 0.012, y=0.27, z=0.225)    # błysk
            part(neck, scale=(0.17, 0.17, 0.09), x=0.19 * side, y=0.39)                         # ucho
            part(neck, col=light, scale=(0.1, 0.1, 0.05), x=0.19 * side, y=0.38, z=0.03)
        # ręce (staw w barku). Prawa trzyma kolorowy pistolecik i celuje tam, gdzie patrzy miś.
        arms = []
        for side in (-1, 1):
            shoulder = Entity(parent=body, x=0.29 * side, y=0.98)
            if side == 1:
                part(shoulder, scale=(0.15, 0.15, 0.34), z=0.12, y=-0.06)
                part(shoulder, scale=0.15, z=0.3, y=-0.08)
                root_pistol = make_pistol(shoulder, z=0.36, y=0.04, scale=0.8 * PISTOL_SCALE)
                root_shoulder = shoulder
            else:
                part(shoulder, scale=(0.15, 0.36, 0.15), y=-0.16)
                part(shoulder, scale=0.15, y=-0.34, z=0.02)
            arms.append(shoulder)
        tag = Text(text=label, parent=root, y=1.75, scale=8, origin=(0, 0), billboard=True,
                   color=color.white if team is None else TEAM_TAG_COLORS[team])
        root.team = team
        root.pistol = root_pistol
        root.shoulder = root_shoulder
        root.guns = {}            # inne bronie w łapie: tworzone dopiero, gdy miś pierwszy raz je weźmie
        root.weapon = WEAPON_PISTOL
        root.body = body
        root.legs = legs
        root.arms = arms
        root.neck = neck
        root.tag = tag
        root.nick = label         # nick na napisie (apply_state zmienia napis, gdy serwer przyśle inny)
        root.walk = 0.0           # faza kroku (rośnie z przebytą drogą)
        root.was_airborne = False # do wykrycia lądowania po skoku (dźwięk kroku)
        root.speed = 0.0          # wygładzona prędkość pozioma
        root.last = None          # poprzednia pozycja (do liczenia prędkości)
        return root

    BEAR_WEAPONS = {      # broń w łapie innego misia: (model, położenie i skala przy ramieniu)
        WEAPON_SHOTGUN: (lambda p, **kw: make_shotgun(p, **kw), dict(z=0.22, y=0.02, scale=0.75)),
        WEAPON_RIFLE: (lambda p, **kw: make_rifle(p, **kw), dict(z=0.2, y=0.0, scale=0.72)),
        WEAPON_SMG: (lambda p, **kw: make_smg(p, **kw), dict(z=0.2, y=0.0, scale=0.75)),
        WEAPON_BAZOOKA: (lambda p, **kw: make_bazooka(p, **kw), dict(z=0.15, y=0.12, scale=0.8)),
        WEAPON_SNIPER: (lambda p, **kw: make_sniper(p, **kw), dict(z=0.2, y=0.02, scale=0.72)),
    }

    def show_bear_weapon(bear, weapon):
        """Broń w łapie innego misia (model tworzony dopiero, gdy miś pierwszy raz ją weźmie)."""
        if weapon == bear.weapon:
            return
        bear.weapon = weapon
        if weapon in BEAR_WEAPONS and weapon not in bear.guns:
            make, place = BEAR_WEAPONS[weapon]
            bear.guns[weapon] = make(bear.shoulder, detail=False, **place)
        bear.pistol.enabled = weapon == WEAPON_PISTOL
        for w, model in bear.guns.items():
            model.enabled = w == weapon

    # --- Broń na podłodze (do podniesienia) -------------------------------
    PICKUP_MODELS = {SHOTGUN_CHAR: make_shotgun, RIFLE_CHAR: make_rifle, SMG_CHAR: make_smg, BAZOOKA_CHAR: make_bazooka,
                     SNIPER_CHAR: make_sniper}

    def make_pickup(x, y, z, kind=SHOTGUN_CHAR, dropped=False):
        """Broń leżąca na kratce (pompka, szturmak, polewaczka, bazia): obraca się powoli nad złotym kółkiem.
        dropped – broń po zabitym misiu: mniejsze, białe kółko (leży tylko chwilę)."""
        root = Entity(position=map_to_world(x, y, z))
        Entity(parent=root, model="circle", shader=KOLOR_SHADER, rotation_x=90, y=0.02,
               color=color.rgba32(255, 255, 255, 120) if dropped else color.rgba32(255, 215, 70, 150),
               scale=0.6 if dropped else 0.9)
        spin = Entity(parent=root, y=0.35)
        PICKUP_MODELS.get(kind, make_shotgun)(spin, detail=False, scale=1.1, rotation_z=90)
        root.spin = spin
        return root

    STRIDE = 2.0                  # tyle kratek miś przechodzi na jeden pełny cykl kroków (0.0.4.7: było 1.25 –
                                  # nogi przebierały za szybko; teraz w biegu 4,5 kroku na sekundę)

    def animate_bear(bear, dt, alive, airborne, pitch):
        """Chód i bieg (kończyny wahadłowo, ciało lekko podskakuje), skok (podkulone nogi).

        Zwraca True, gdy w tej klatce łapa misia stanęła na ziemi (krok albo lądowanie po skoku)."""
        pos = bear.position
        if bear.last is None:
            bear.last = Vec3(pos)
        moved = math.hypot(pos.x - bear.last.x, pos.z - bear.last.z)
        bear.last = Vec3(pos)
        if moved > 1.5:                         # odrodzenie / teleport – to nie był krok
            moved = 0.0
        bear.speed += (moved / max(dt, 1e-3) - bear.speed) * min(1.0, dt * 10)
        landed = bear.was_airborne and not airborne
        bear.was_airborne = airborne
        if not alive:
            for joint in (*bear.legs, *bear.arms[:1]):
                joint.rotation_x = 0
            bear.body.rotation_z, bear.body.y = 85, 0.3
            return False
        bear.body.rotation_z = 0
        amount = min(1.0, bear.speed / MOVE_SPEED)          # 0 = stoi, 1 = pełny bieg
        old_foot = math.floor(bear.walk / math.pi)
        bear.walk += moved * 2 * math.pi / STRIDE
        # „człap” przy każdym postawieniu łapy (raz lewa, raz prawa) – dźwięk w rytm ruchu nóg
        stepped = math.floor(bear.walk / math.pi) != old_foot and amount > 0.25
        swing = math.sin(bear.walk)
        gun_arm = bear.arms[1]
        gun_arm.rotation_x = -math.degrees(pitch) * 0.8      # celuje w górę i w dół
        if airborne:                                         # skok: nogi podkulone, wolna ręka w górze
            bear.legs[0].rotation_x, bear.legs[1].rotation_x = -40, 15
            bear.arms[0].rotation_x, bear.arms[0].rotation_z = -120, -20
            bear.body.y = 0.0
            bear.neck.rotation_x = 0
            return False
        legs_amp = 38 * amount
        bear.legs[0].rotation_x = swing * legs_amp
        bear.legs[1].rotation_x = -swing * legs_amp
        bear.arms[0].rotation_x = -swing * 42 * amount
        bear.arms[0].rotation_z = -6 * amount
        gun_arm.rotation_x += swing * 5 * amount            # broń lekko kołysze się w biegu
        bear.body.y = abs(math.cos(bear.walk)) * 0.06 * amount
        bear.body.rotation_x = 8 * amount                    # w biegu miś pochyla się do przodu
        # na postoju: spokojny oddech i lekko kiwająca się głowa
        breath = math.sin(clock() * 2.2 + id(bear) % 7)
        bear.neck.rotation_x = breath * 3 * (1 - amount)
        bear.neck.rotation_z = breath * 2 * (1 - amount)
        return stepped or landed

    # --- Flagi i bazy (tryb CTF) -----------------------------------------
    FLAG_CLOTH = [(120, 70, 30), (245, 245, 250)]
    FLAG_STRIPE = [(240, 180, 40), (110, 170, 230)]

    def make_flag(team):
        root = Entity(enabled=False)
        Entity(parent=root, model="cube", color=color.rgb32(70, 60, 50), scale=(0.06, 1.7, 0.06), y=0.85)
        cloth = Entity(parent=root, y=1.45)
        Entity(parent=cloth, model="cube", color=rgb(FLAG_CLOTH[team]), scale=(0.6, 0.38, 0.03), x=0.32)
        Entity(parent=cloth, model="cube", color=rgb(FLAG_STRIPE[team]), scale=(0.6, 0.1, 0.04), x=0.32)
        root.cloth = cloth
        return root

    def make_base(team, m):
        x, y, h = m.flag_bases[team]
        base = Entity(enabled=False)
        Entity(parent=base, model="cube", color=rgb(FLAG_STRIPE[team]), scale=(1.0, 0.06, 1.0),
               position=map_to_world(x, y, h + 0.03))
        Entity(parent=base, model="cube", color=rgb(FLAG_CLOTH[team]), scale=(0.7, 0.12, 0.7),
               position=map_to_world(x, y, h + 0.06))
        return base

    # --- HUD ------------------------------------------------------------
    crosshair = Text("+", origin=(0, 0), scale=2, color=color.white)   # bez lunety ze sniperką – niewidoczny
    hp_text = Text("", position=(-0.85, -0.42), origin=(-0.5, 0), scale=2.2, color=color.white)
    score_text = Text("", position=(0.85, -0.42), origin=(0.5, 0), scale=1.6, color=color.white)
    feed_text = Text("", position=(0.85, 0.33), origin=(0.5, 0.5), scale=1.1, color=color.white)
    center_text = Text("", position=(0, 0.12), origin=(0, 0), scale=2.5, color=color.white)
    status_text = Text(f"Łączę z {host}:{port}...", position=(-0.85, 0.47), origin=(-0.5, 0.5),
                       scale=1.0, color=color.white)
    board_text = Text("", position=(0, 0.3), origin=(0, 0.5), scale=1.4, color=color.white,
                      background=True, enabled=False)
    team_score_text = Text("", position=(0, 0.47), origin=(0, 0.5), scale=1.8, color=color.white)
    flag_text = Text("", position=(0, 0.41), origin=(0, 0.5), scale=1.1, color=color.white)
    team_text = Text("", position=(-0.85, -0.36), origin=(-0.5, 0), scale=1.3, color=color.white)
    info_text = Text("", position=(0, -0.22), origin=(0, 0), scale=1.6, color=color.yellow)
    ban_text = Text("", position=(0, 0.25), origin=(0, 0), scale=3, color=color.red, enabled=False)
    hit_marker = Text("x", origin=(0, 0), scale=2.4, color=color.red, enabled=False)
    # Głosowanie po rundzie (0.0.4.4): lista map albo trybów, wybór klawiszami 1–7 (od 0.0.6.15).
    vote_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.6), shader=KOLOR_SHADER,
                     origin=(0, 0.5), position=(0, 0.02, 0.01), enabled=False)
    vote_text = Text("", position=(0, 0.0), origin=(-0.5, 0.5), scale=1.6, color=color.white, enabled=False)
    # Pasek odrodzenia: pokazuje się po śmierci i kurczy do zera, gdy miś wraca do gry.
    respawn_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.55), shader=KOLOR_SHADER,
                            scale=(0.62, 0.045), position=(0, -0.07), enabled=False)
    respawn_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(255, 215, 70), shader=KOLOR_SHADER,
                         origin=(-0.5, 0), scale=(0.6, 0.03), position=(-0.3, -0.07, -0.01), enabled=False)
    # Pasek pobierania mapy: na dole ekranu, gdy gra pobiera od serwera mapę, której jeszcze nie ma.
    MAP_BAR_W = 0.9
    map_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.6), shader=KOLOR_SHADER,
                        scale=(MAP_BAR_W + 0.02, 0.05), position=(0, -0.4), enabled=False)
    map_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(110, 200, 90), shader=KOLOR_SHADER,
                     origin=(-0.5, 0), scale=(0.0, 0.034), position=(-MAP_BAR_W / 2, -0.4, -0.01), enabled=False)
    map_bar_text = Text("", position=(0, -0.345), origin=(0, 0), scale=1.4, color=color.white, enabled=False)
    damage_flash = Entity(parent=camera.ui, model="quad", scale=(3, 2), color=color.rgba(1, 0, 0, 0.0))

    # Broń w łapie (widok z pierwszej osoby): kolorowy pistolecik na kulki (do 0.0.4.14 „Miodomiot”)
    # 0.0.6.3: bez łapek misia przy broni (próba autora)
    gun = make_pistol(camera, position=(0.24, -0.22, PISTOL_VIEW_Z), scale=PISTOL_SCALE)   # wylot -> MUZZLE_OFFSET
    # Pompka (strzelba, 0.0.6.0): pod klawiszem 2, gdy miś ją podniesie.
    shotgun = make_shotgun(camera, position=SHOTGUN_VIEW_POS, scale=SHOTGUN_VIEW_SCALE, enabled=False)
    # Karabin szturmowy (0.0.6.4): pod klawiszem 3, gdy miś go podniesie. Strzela seriami.
    rifle = make_rifle(camera, position=RIFLE_VIEW_POS, scale=RIFLE_VIEW_SCALE, enabled=False)
    # Polewaczka (uzi) i bazia (bazooka), 0.0.6.7: klawisze 4 i 5.
    smg = make_smg(camera, position=SMG_VIEW_POS, scale=SMG_VIEW_SCALE, enabled=False)
    bazooka = make_bazooka(camera, position=BAZOOKA_VIEW_POS, scale=BAZOOKA_VIEW_SCALE, enabled=False)
    sniper = make_sniper(camera, position=SNIPER_VIEW_POS, scale=SNIPER_VIEW_SCALE, enabled=False)
    # Widok przez lunetę sniperki (0.0.6.10): koło z krzyżem z tekstury, po bokach czarno (szeroki ekran).
    scope_path = os.path.join(here, "tekstury", "luneta.png")
    scope_view = Entity(parent=camera.ui, z=1, enabled=False)
    if os.path.isfile(scope_path):
        Entity(parent=scope_view, model="quad", texture=Texture(Path(scope_path)), scale=(1, 1), shader=KOLOR_SHADER)
    else:                                     # bez tekstury: sam cienki krzyż
        for sc in ((1, 0.002), (0.002, 1)):
            Entity(parent=scope_view, model="quad", color=color.black, scale=sc, shader=KOLOR_SHADER)
    for side in (-1, 1):
        Entity(parent=scope_view, model="quad", color=color.black, scale=(2, 1.02), x=side * 1.499, shader=KOLOR_SHADER)
    sounds = Sounds(app.loader, os.path.join(here, "dzwieki"),
                    names=("strzal", "plask", "trafienie", "krok1", "krok2", "krok3", "krok4", "krok5",
                           "strzelba", "przeladowanie", "podniesienie", "karabin",
                           "polewaczka", "bazia", "wybuch", "sniperka"))

    def ball_burst(position, tag):
        # tag: True/False (kulka pistoleciku – czy TWOJA trafiła przeciwnika) albo (grupa, trafiła) dla śrutu:
        # z całego strzału strzelby „plask” i „trafienie” grają tylko raz, a nie dziesięć razy naraz
        if isinstance(tag, tuple):
            group, own_hit = tag
            if not group.get("plask"):
                group["plask"] = True
                sounds.play("plask", 0.8, where=position, listener=camera.world_position)
            if own_hit and not group.get("hit"):
                group["hit"] = True
                sounds.play("trafienie", 0.9)
            return
        sounds.play("plask", 0.8, where=position, listener=camera.world_position)
        if tag:
            sounds.play("trafienie", 0.9)        # TWOJA kulka trafiła przeciwnika

    # Ciche człapanie innych misiów: słychać, że ktoś się zbliża, ale nie zagłusza gry.
    STEP_VOLUME = 0.22         # przy samym misiu (strzał innego misia ma 0.75); 0.0.4.8: o 30% ciszej (było 0.32)
    STEP_RANGE = 15.0          # dalej niż tyle kratek kroków już nie słychać
    OWN_STEP_VOLUME = 0.11     # własne kroki: cicho, żeby nie zagłuszały cudzych i nie męczyły (było 0.16)
    STEP_SOUNDS = ("krok1", "krok2", "krok3", "krok4", "krok5")   # 5 odmian tupnięcia – mniej powtarzalnie

    def footstep(bear):
        sounds.play(random.choice(STEP_SOUNDS), STEP_VOLUME, where=bear.world_position,
                    listener=camera.world_position, hear_range=STEP_RANGE, quietest=0.0)

    def own_footstep():
        sounds.play(random.choice(STEP_SOUNDS), OWN_STEP_VOLUME)

    effects = ShotEffects(floor_height=lambda wx, wz, wy: game.map.floor_at(wx, wz, wy), on_burst=ball_burst)
    # 0.0.6.1: bez błysku ognia przy wystrzale (życzenie autora) – widać tylko kulki
    # Broń na dole ekranu (na środku – lewy dół zajmuje HP i drużyna) i pasek przeładowania strzelby.
    weapon_text = Text("", position=(0, -0.455), origin=(0, 0), scale=1.15, color=color.white)
    reload_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.55), shader=KOLOR_SHADER,
                           scale=(0.2, 0.018), position=(0, -0.425), enabled=False)
    reload_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(150, 225, 40), shader=KOLOR_SHADER,
                        origin=(-0.5, 0), scale=(0.0, 0.011), position=(-0.095, -0.425, -0.01), enabled=False)
    pickup_text = Text("", position=(0, -0.12), origin=(0, 0), scale=1.4, color=color.rgb32(255, 245, 160))
    if TEST_BUILD:
        Text("WERSJA TESTOWA", position=(0.85, 0.49), origin=(0.5, 0.5), scale=0.9, color=color.rgb32(255, 120, 60))

    # --- Sieć -----------------------------------------------------------
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    # Adres serwera zamieniamy na IP raz (także gdy gracz podał nazwę komputera). Pakiety
    # przyjmujemy potem tylko z tego adresu – inny komputer w sieci nie podrzuci nam fałszywego stanu.
    server = resolve_server(host, port)
    next_resolve = [0.0]

    def send(msg):
        nonlocal server
        if server is None:                     # nazwy komputera nie udało się znaleźć – próbujemy co 3 s
            now = clock()
            if now < next_resolve[0]:
                return
            server = resolve_server(host, port)
            next_resolve[0] = now + 3.0
            if server is None:
                status_text.text = f"Nie mogę znaleźć komputera „{host}” w sieci – próbuję dalej..."
                return
        try:
            sock.sendto(encode(msg), server)
        except OSError:
            pass

    def from_server(addr):
        return server is not None and addr[0] == server[0] and addr[1] == server[1]

    def switch_server(info):
        """Przejście na inny serwer z listy w menu: od teraz wysyłamy i słuchamy tylko jego."""
        nonlocal host, port, server
        send({"t": "bye"})
        host, port = info["ip"], info["port"]
        server = resolve_server(host, port)
        next_resolve[0] = 0.0

    my_addresses = local_addresses()

    def is_current(info):
        return same_server(info, server, my_addresses)

    def server_name():
        """Nazwa obecnego serwera do napisu u góry: nazwa komputera z listy, a gdy jej brak – adres."""
        for info in (finder.list() if finder else []):
            if is_current(info) and info["host"]:
                return f"{info['host']} ({host}:{port})"
        return f"{host}:{port}"

    @atexit.register
    def _bye():
        send({"t": "bye"})

    # --- Pełny ekran ----------------------------------------------------
    native = (int(window.main_monitor.width), int(window.main_monitor.height)) if window.main_monitor \
        else (1920, 1080)

    def resolution_choices():
        """[""] (natywna) + typowe rozdzielczości mniejsze od monitora."""
        return [""] + [f"{w}x{h}" for w, h in RESOLUTIONS
                       if w <= native[0] and h <= native[1] and (w, h) != native]

    def resolution_label(value):
        size = settings.parse_resolution(value)
        return f"natywna {native[0]}x{native[1]}" if size is None else f"{size[0]}x{size[1]}"

    def apply_display():
        """Ustawia okno według cfg: pełny ekran / okno i rozdzielczość.

        Pełny ekran + natywna: okno bez ramek na cały monitor (szybkie Alt+Tab).
        Pełny ekran + mniejsza rozdzielczość: prawdziwy pełny ekran (monitor przełącza tryb).
        Okno: wybrana rozdzielczość (natywna = 80% ekranu), na środku ekranu.
        """
        size = settings.parse_resolution(cfg["resolution"])
        if cfg["fullscreen"] and size is not None:
            window.setFullscreen(True)
            window.borderless = False
            window.size = size
            app.win.requestProperties(window)
            window._fullscreen = True
            return
        window.setFullscreen(False)
        if cfg["fullscreen"]:
            window.borderless = True
            window.fullscreen = True
        else:
            window.windowed_size = size or (int(native[0] / 1.25), int(native[1] / 1.25))
            window.borderless = False
            window.fullscreen = False
            window.center_on_screen()

    def set_fullscreen(on):
        cfg["fullscreen"] = on
        settings.save(cfg)
        apply_display()

    if settings.parse_resolution(cfg["resolution"]) is not None:
        apply_display()

    # --- Mysz -----------------------------------------------------------
    # Ruch myszy czytamy w pikselach prosto z okna i co klatkę wracamy kursorem
    # na środek. Dzięki temu czułość nie zależy od rozdzielczości ani liczby klatek.
    class MouseLook:
        def __init__(self):
            self.captured = False
            self.skip = 0

        def center(self):
            w, h = app.win.getXSize(), app.win.getYSize()
            return w // 2, h // 2

        def capture(self, on):
            self.captured = on
            props = WindowProperties()
            props.setCursorHidden(on)
            props.setMouseMode(WindowProperties.M_confined if on else WindowProperties.M_absolute)
            app.win.requestProperties(props)
            if on:
                app.win.movePointer(0, *self.center())
                self.skip = 2          # pierwsze klatki po przechwyceniu ignorujemy (skok kursora)

        def delta(self):
            if not self.captured:
                return 0, 0
            cx, cy = self.center()
            ptr = app.win.getPointer(0)
            if not ptr.getInWindow():
                return 0, 0
            dx, dy = ptr.getX() - cx, ptr.getY() - cy
            app.win.movePointer(0, cx, cy)
            if self.skip:
                self.skip -= 1
                return 0, 0
            # przy powiększonym ekranie Windows piksele są mniejsze – czułość ma się nie zmieniać
            return dx / dpi_scale, dy / dpi_scale

    look = MouseLook()

    class Game(Entity):
        def __init__(self):
            super().__init__()
            self.my_id = None
            self.name = ""
            self.map = builtin_map()   # GameMap; do czasu powitania serwera – mapa wbudowana
            self.x, self.y, self.z, self.vz = self.map.width / 2, self.map.height / 2, 0.0, 0.0
            self.grounded_z = 0.0      # wysokość podłogi, na której stoimy (-1 = w powietrzu)
            self.step_dist = 0.0       # droga od ostatniego własnego kroku (dźwięk „człap”)
            self.step_smooth = 0.0     # 0.0.6.24: kamera „dogania” stopień płynnie (przesunięcie oczu w pionie)
            self.a, self.p = 0.0, 0.0
            self.alive = False
            self.spawn_id = -1
            self.hp = MAX_HP
            self.respawn_left = 0.0         # sekundy do odrodzenia (z serwera, odliczane co klatkę)
            self.respawn_total = RESPAWN_TIME
            self.shot_seq = 0
            self.view_tick = 0             # numer ticku ostatniego stanu od serwera (kompensacja opóźnienia)
            self.last_shot = 0.0
            self.weapon = WEAPON_PISTOL    # broń w łapie (klawisze 1–5)
            self.owned = set()             # podniesione bronie (wie serwer, przysyła w stanie); psikacz jest zawsze
            self.last_fire = {}            # broń -> kiedy z niej strzeliliśmy (przeładowanie pompki i bazi)
            self.burst = 0                 # ile kulek wystrzelił szturmak / polewaczka w obecnej serii
            self.rifle_kick = 0.0          # wygładzone podbicie broni w serii (0–1, tylko wygląd)
            self.rockets = {}              # (strzelec, numer kuli bazi) -> kula w locie (efekty)
            self.zoomed = False            # patrzymy przez lunetę sniperki (teraz, w tej klatce)
            self.scope_on = False          # luneta włączona kliknięciem prawego przycisku (0.0.6.11: przełącznik)
            self.sway_t = 0.0              # czas kołysania lufy w lunecie
            self.sway_phase = [0.0] * 6
            self.sway_last = (0.0, 0.0)
            self.scoped_shot_at = -10.0     # kiedy padł ostatni strzał z lunety (SNIPER_SCOPE_HOLD)
            self.scope_hold = False
            self.pickup_msg = ""           # napis po podniesieniu broni
            self.trigger = False           # kliknięcie myszą od ostatniej klatki (strzelba nie strzela seriami)
            self.pickups = []              # bronie leżące na mapie (Entity, w kolejności GameMap.items)
            self.drops = {}                # broń po zabitych misiach: numer -> Entity
            self.ammo = {}                 # zapas pocisków (liczony też na bieżąco przy strzałach)
            self.server_ammo = {}          # zapas z ostatniego stanu od serwera
            self.last_fire_any = -10.0     # kiedy ostatnio strzeliliśmy z broni z amunicją
            self.pickup_until = 0.0        # do kiedy widać napis „Masz strzelbę!”
            self.next_send = 0.0
            self.next_hello = 0.0
            self.last_state = 0.0
            self.bears = {}            # id -> Entity
            self.targets = {}          # id -> (x, y, z, a, alive)
            self.seen_shots = {}       # klucz strzału -> czas
            self.players = []
            self.recoil = 0.0
            self.mode = ""
            self.team = None
            self.ctf = {}              # ostatni stan CTF: flagi, wynik drużyn, zwycięzca
            self.round_text = ""       # kto wygrał rundę (w przerwie po rundzie i w czasie głosowania)
            self.frag_limit = 0        # „każdy na każdego”: fragi do wygranej
            self.vote = None           # trwające głosowanie po rundzie (od serwera)
            self.my_vote = None        # (numer głosowania, numer opcji) – nasz głos
            self.next_vote_send = 0.0  # głos wysyłamy co chwilę jeszcze raz (UDP może go zgubić)
            self.flags = {}            # powstaną, gdy serwer przyśle mapę
            self.bases = []
            self.world = None
            self.bees = None           # pszczółki przy plastrach miodu (po wczytaniu mapy)
            self.menu = None
            self.banned = False        # serwer nie wpuszcza nas z tym nickiem
            self.idle_kicked = ""      # serwer wyrzucił nas za bezczynność: tekst do pokazania; "" = gramy
            self.ip_banned = ""        # serwer zablokował adres IP tego komputera: tekst do pokazania
            self.ready_map = None      # mapa serwera, którą już mamy (ze schowka albo pobraną)
            self.map_sha = ""          # jej skrót – wysyłany w "hello"; serwer wpuści nas tylko z właściwą mapą
            self.download = None       # MapDownload, gdy właśnie pobieramy mapę od serwera
            self.download_seen = 0.0   # kiedy serwer ostatnio przysłał kawałek mapy
            self.download_done = None  # (nazwa mapy, czas) – pełny pasek widać jeszcze chwilę po pobraniu
            self.bad_packets = 0       # ile złych pakietów od serwera pominęliśmy
            self.auto_pick = auto_pick # nie znaleźliśmy serwera przy starcie: weź pierwszy, który się pojawi
            self.next_finder = 0.0     # kiedy znowu przeczytać beacony serwerów
            self.not_connected_since = clock()

        # --- odbiór stanu ---
        def poll_network(self):
            while True:
                try:
                    data, addr = sock.recvfrom(65536)
                except (BlockingIOError, ConnectionResetError):
                    break
                except OSError:
                    break
                if not from_server(addr):
                    continue                           # pakiet nie od naszego serwera – pomijamy
                msg = decode(data)
                if not msg:
                    continue
                try:
                    self.handle_message(msg)
                except BAD_PACKET_ERRORS as exc:
                    # zły pakiet (np. serwer z innej wersji): pomijamy tylko jego, gra działa dalej
                    self.bad_packets += 1
                    if self.bad_packets <= 5 or self.bad_packets % 100 == 0:
                        print(f"Pominięto zły pakiet od serwera ({msg.get('t')!r}, razem {self.bad_packets}): "
                              f"{type(exc).__name__}: {exc}", flush=True)

        def handle_message(self, msg):
            """Jedna wiadomość od serwera. Zła wiadomość rzuca wyjątek z BAD_PACKET_ERRORS."""
            t = msg.get("t")
            if t == "welcome":
                if msg.get("map") != self.map_sha or self.ready_map is None:
                    return                         # powitanie do innej mapy (serwer właśnie się zmienił)
                my_id = clean_id(msg["id"])
                if self.world is None:
                    self.load_map(self.ready_map)
                self.my_id = my_id
                self.last_state = clock()
                self.banned = False
                self.ip_banned = ""
            elif t == "reject" and msg.get("ipban"):
                # zablokowany adres IP: zmiana nazwy nic nie da – można tylko wybrać inny serwer
                if self.world is not None or self.my_id is not None:
                    self.reset_world("")
                self.banned = False
                self.ip_banned = str(msg.get("why") or "Ten komputer ma zakaz gry na tym serwerze!")
                ban_text.text = self.ip_banned
                status_text.text = "Serwer nie wpuszcza tego komputera."
            elif t == "reject" and msg.get("ban"):
                # zablokowany nick: wylatujemy z gry, dopóki miś nie dostanie innej nazwy
                if self.world is not None:
                    self.reset_world("")
                ban_text.text = str(msg.get("why") or "Zmień nazwę użytkownika!")
                if not self.banned:
                    self.banned = True
                    self.open_menu()               # od razu pole „Nazwa misia” z napisem
                status_text.text = "Naciśnij Esc i wpisz inną nazwę misia."
            elif t == "reject" and msg.get("idle"):
                # za długo bez ruchu: wylatujemy z gry, ale nie na stałe – kliknięcie łączy od nowa
                if self.world is not None or self.my_id is not None:
                    self.reset_world("")
                self.idle_kicked = str(msg.get("why") or "Twój miś za długo stał bez ruchu.")
                look.capture(False)                # kursor wolny: gracz kliknie, gdy wróci
                status_text.text = "Wyrzucono z gry za bezczynność."
            elif t == "reject":
                status_text.text = "Serwer odrzucił połączenie: " + str(msg.get("why"))
            elif t == "restart":
                if self.world is not None:
                    self.reset_world("Serwer uruchamia się ponownie z nowymi ustawieniami...")
            elif t == "map":
                self.map_offered(msg)
            elif t == "mapcz":
                self.map_chunk(msg)
            elif t == "state":
                self.apply_state(msg)
                self.view_tick = _int(msg.get("tick", 0), 0)   # 0.0.6.18: serwer cofa misie do tego stanu przy strzale

        # --- lista serwerów w sieci ---
        def poll_servers(self, now):
            if finder is None or now < self.next_finder:
                return
            self.next_finder = now + 0.25
            finder.poll(now)
            if self.my_id is not None:
                self.not_connected_since = now
            elif self.auto_pick and now - self.not_connected_since > 2.0:
                chosen = choose_server(finder.list(), cfg["last_server"])
                if chosen is not None and not is_current(chosen):
                    print(f"Pojawił się serwer: {server_label(chosen)} – łączę", flush=True)
                    self.connect_to(chosen, remember=False)
            if self.menu_open():
                self.menu.refresh_servers()

        def other_servers(self):
            return [s for s in (finder.list() if finder else []) if not is_current(s)]

        def connect_to(self, info, remember=True):
            """Gracz wybrał serwer w menu (albo pierwszy, który się pojawił): łączymy się od nowa."""
            self.auto_pick = False
            if is_current(info) and self.my_id is not None:
                return
            switch_server(info)
            self.reset_world(f"Łączę z {server_label(info)}...")
            self.banned = False
            self.ip_banned = ""
            self.idle_kicked = ""
            self.next_hello = 0.0
            self.not_connected_since = clock()
            if remember:
                cfg["last_server"] = server_pref(info)
                settings.save(cfg)

        # --- mapa od serwera ---
        def map_offered(self, info):
            """Serwer podał nazwę i skrót swojej mapy: bierzemy ją ze schowka albo zaczynamy pobierać."""
            sha = str(info.get("sha") or "")
            if self.download is not None and self.download.sha == sha:
                return                                 # już pobieramy właśnie tę mapę
            if sha == self.map_sha and self.ready_map is not None:
                self.next_hello = 0.0
                return
            found = cached_map(sha)
            if found is not None:
                print(f"Mapa jest już na tym komputerze: {found.name} ({sha[:8]})", flush=True)
                self.ready_map, self.map_sha, self.download = found, sha, None
                self.next_hello = 0.0                  # od razu wchodzimy do gry
                return
            try:
                self.download = MapDownload(info)
            except (TypeError, ValueError) as exc:
                status_text.text = f"Serwer przysłał zły opis mapy: {exc}"
                return
            self.download_seen = clock()
            print(f"Pobieram mapę: {self.download.name} ({sha[:8]}, {self.download.size} B)", flush=True)

        def map_chunk(self, msg):
            dl = self.download
            if dl is None or msg.get("sha") != dl.sha:
                return
            self.download_seen = clock()
            if not dl.add(msg):
                return
            raw = dl.result()
            if raw is None:
                print("Pobrana mapa nie zgadza się ze skrótem – pobieram jeszcze raz", flush=True)
                return
            try:
                m = GameMap.from_dict(json.loads(raw.decode("utf-8")))
            except BAD_PACKET_ERRORS as exc:
                status_text.text = f"Serwer przysłał błędną mapę: {exc}"
                self.download = None
                self.next_hello = clock() + 3.0
                return
            save_cached(dl.sha, raw)
            share_download(m, dl.sha)                  # kopia w „Moich mapach\pobrane” – na własny serwer
            self.download_done = (dl.name, clock())
            self.ready_map, self.map_sha, self.download = m, dl.sha, None
            self.next_hello = 0.0

        def reset_world(self, text):
            """Serwer wystartował od nowa (np. [Restart] w oknie serwera): usuwamy świat
            i łączymy się ponownie – serwer przyśle nową mapę razem z powitaniem."""
            for bear in self.bears.values():
                destroy(bear)
            for flag in self.flags.values():
                destroy(flag)
            for base in self.bases:
                destroy(base)
            for item in self.pickups:
                destroy(item)
            self.pickups = []
            for item in self.drops.values():
                destroy(item)
            self.drops = {}
            self.owned, self.weapon, self.ammo, self.server_ammo = set(), WEAPON_PISTOL, {}, {}
            self.rockets = {}
            if self.bees is not None:
                self.bees.destroy()
            if self.world is not None:
                destroy(self.world)
            self.bears, self.targets, self.flags, self.bases = {}, {}, {}, []
            self.world = self.bees = None
            self.players, self.ctf, self.mode, self.team = [], {}, "", None
            self.round_text, self.vote, self.frag_limit = "", None, 0
            vote_text.enabled = vote_bg.enabled = False
            self.my_id, self.alive, self.spawn_id = None, False, -1
            self.download = None       # mapa zostaje w pamięci: jeśli serwer ma tę samą, wejdziemy od razu
            feed_text.text = ""        # zdarzenia poprzedniej gry
            self.next_hello = clock() + 1.0
            self.last_state = 0.0
            status_text.text = text

        def load_map(self, m):
            """Buduje świat z mapy serwera (GameMap ze schowka albo świeżo pobranej)."""
            self.map = m
            self.world = build_world(m)
            # pszczółki: domki na każdej ścianie z plastrem miodu, która wychodzi na wolne pole
            # (x, y, kierunek, wysokość podłogi przed plastrem, sufit lotu) – na parterze i na piętrze
            homes = []
            for iy in range(m.height):
                for ix in range(m.width):
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        for z in m.cell_surfaces(ix + dx, iy + dy):
                            story = m.stories[min(len(m.stories) - 1, int((z + 0.01) // STORY_HEIGHT))]
                            if story.cell(ix, iy) != "M" or not m.solid_at(ix + 0.5, iy + 0.5, z + 1.0):
                                continue
                            roof = m.ceiling_height(ix + 0.5 + dx, iy + 0.5 + dy, z, 0.0)
                            homes.append((ix + 0.5 + dx * 0.52, iy + 0.5 + dy * 0.52, dx, dy, z,
                                          min(roof, z + 3.0)))
            self.bees = Bees(homes, lambda x, y, z: not m.solid_at(x, y, z), m.floor_at, m.wall_top()) \
                if homes else None
            self.pickups = [make_pickup(x, y, z, kind) for x, y, z, kind in m.items]
            if len(m.flag_bases) == 2:
                self.flags = {0: make_flag(0), 1: make_flag(1)}
                self.bases = [make_base(0, m), make_base(1, m)]
            print(f"Mapa: {m.name} ({m.width}x{m.height})", flush=True)

        def apply_state(self, msg):
            if self.world is None:
                return
            msg = clean_state(msg)                     # zły pakiet: wyjątek, nic jeszcze nie zmienione
            if msg["ms"] and not self.map_sha.startswith(msg["ms"]):
                # po głosowaniu serwer gra na innej mapie: wczytujemy ją (ze schowka albo pobieramy)
                self.reset_world("Nowa mapa – wczytuję...")
                self.next_hello = 0.0
                return
            self.last_state = clock()
            self.round_text, self.frag_limit, self.vote = msg["rw"], msg["flim"], msg["vote"]
            self.players = msg["p"]
            self.mode = msg["m"]
            is_ctf = self.mode == MODE_CTF
            self.ctf = msg["ctf"]
            for b in self.bases:
                b.enabled = is_ctf
            for item, up in zip(self.pickups, msg["it"]):
                item.enabled = up
            seen_drops = set()
            for did, x, y, z, weapon in msg["dr"]:
                seen_drops.add(did)
                if did not in self.drops:
                    kind = next(ch for ch, w in ITEM_WEAPONS.items() if w == weapon)
                    self.drops[did] = make_pickup(x, y, z, kind, dropped=True)
            for did in list(self.drops):
                if did not in seen_drops:
                    destroy(self.drops.pop(did))
            present = set()
            for pl in self.players:
                pid = pl["id"]
                present.add(pid)
                if pid == self.my_id:
                    self.apply_own(pl)
                    continue
                team = pl.get("tm") if is_ctf else None
                if pid in self.bears and self.bears[pid].team != team:
                    destroy(self.bears.pop(pid))     # zmiana trybu/drużyny: nowy kolor futra
                if pid not in self.bears:
                    bear = make_bear(pid, pl["n"], team)
                    bear.position = map_to_world(pl["x"], pl["y"], pl.get("z", 0))
                    self.bears[pid] = bear
                bear = self.bears[pid]
                if bear.nick != pl["n"]:              # zmiana nazwy w menu Esc albo numer od serwera
                    bear.nick = pl["n"]
                    bear.tag.text = pl["n"]           # tylko przy zmianie: budowanie napisu kosztuje
                self.targets[pid] = (pl["x"], pl["y"], pl.get("z", 0.0), pl["a"], pl["al"], pl.get("p", 0.0))
                show_bear_weapon(bear, pl["w"])
            for pid in list(self.bears):
                if pid not in present:
                    destroy(self.bears.pop(pid))
                    self.targets.pop(pid, None)
            feed_text.text = "\n".join(msg["ev"])
            for sh in msg["sh"]:
                key = (sh["o"], sh["x"], sh["y"], sh["a"], sh["p"])
                if key in self.seen_shots:
                    continue
                self.seen_shots[key] = clock()
                self.draw_tracer(sh)

        def apply_own(self, pl):
            if pl["sp"] != self.spawn_id:   # odrodzenie: serwer ustawia pozycję
                self.spawn_id = pl["sp"]
                self.x, self.y, self.a = pl["x"], pl["y"], pl["a"]
                self.z, self.vz, self.p = self.map.ground_height(self.x, self.y, pl.get("z", 0.0)), 0.0, 0.0
                self.step_smooth = 0.0
                self.weapon = WEAPON_PISTOL        # nowe życie – tylko pistolecik
            now = clock()
            for weapon in sorted(pl["ow"] - self.owned):
                if pl["al"]:
                    self.weapon = weapon               # podniesiona broń od razu w łapie i gotowa do strzału
                    self.last_fire.pop(weapon, None)
                    self.pickup_until = now + 2.5
                    self.pickup_msg = PICKUP_MESSAGES.get(weapon, "")
                    sounds.play("podniesienie", 0.8)
            for weapon, count in pl["am"].items():
                old = self.server_ammo.get(weapon, 0)
                if weapon in self.owned and count > old and pl["al"]:   # doładowanie z broni na podłodze
                    self.pickup_until = now + 2.0
                    self.pickup_msg = f"{WEAPON_NAMES[weapon]}: +{count - old} (masz {count})"
                    sounds.play("podniesienie", 0.6)
                # przy strzelaniu serwer jest trochę „spóźniony” – wtedy wierzymy własnemu licznikowi
                if count > old or now - self.last_fire_any > 0.6 or weapon not in self.ammo:
                    self.ammo[weapon] = count
                else:
                    self.ammo[weapon] = min(self.ammo[weapon], count)
            self.server_ammo = dict(pl["am"])
            self.ammo = {w: n for w, n in self.ammo.items() if w in pl["am"]}
            self.owned = pl["ow"]
            if not self.owns(self.weapon):
                self.weapon = WEAPON_PISTOL
            if pl["hp"] < self.hp:
                damage_flash.color = color.rgba(1, 0, 0, 0.35)
            self.hp = pl["hp"]
            if self.alive and not pl["al"]:
                self.respawn_total = max(pl.get("rs", RESPAWN_TIME), 0.1)   # pełna długość paska
            self.alive = pl["al"]
            self.respawn_left = pl.get("rs", 0.0) if not self.alive else 0.0
            team = pl.get("tm") if self.mode == MODE_CTF else None
            if team != self.team:
                self.team = team

        def owns(self, weapon):
            return weapon == WEAPON_PISTOL or (weapon in self.owned and self.ammo.get(weapon, 0) > 0)

        def sway(self):
            """Kołysanie lufy w lunecie: (przesunięcie kąta, przesunięcie pochylenia) w radianach."""
            t, ph = max(0.0, self.sway_t - SNIPER_SWAY_DELAY) * SNIPER_SWAY_SPEED, self.sway_phase
            sx = sum(amp * math.sin(2 * math.pi * f * t + ph[i]) for i, (amp, f) in enumerate(SNIPER_SWAY))
            sy = sum(amp * math.sin(2 * math.pi * f * 1.17 * t + ph[i + 3]) for i, (amp, f) in enumerate(SNIPER_SWAY))
            return sx, sy * SNIPER_SWAY_Y

        def use_ammo(self, now):
            """Strzał z broni z amunicją: licznik od razu w dół, pusta broń – z powrotem psikacz."""
            self.last_fire_any = now
            self.ammo[self.weapon] = self.ammo.get(self.weapon, 0) - 1
            if self.ammo[self.weapon] <= 0:
                self.pickup_until = now + 2.0
                self.pickup_msg = f"{WEAPON_NAMES[self.weapon]} – koniec pocisków!"
                self.weapon = WEAPON_PISTOL
                self.last_shot = now + 0.4         # psikacz nie zaczyna strzelać od razu (przycisk jeszcze wciśnięty)

        def muzzle_start(self, sh, offset):
            """Wylot lufy przy strzale: własny – z broni ustawionej jak w chwili strzału, cudzy – obok misia."""
            a, p = sh["a"], sh["p"]
            if sh["o"] == self.my_id and self.alive:
                ca, sa, cp, spp = math.cos(a), math.sin(a), math.cos(p), math.sin(p)
                fwd = (cp * ca, cp * sa, spp)
                right = (sa, -ca, 0.0)
                up = (-spp * ca, -spp * sa, cp)
                ox, oy, oz = offset
                mx, my, mz = (sh[k] + right[i] * ox + up[i] * oy + fwd[i] * oz
                              for i, k in enumerate(("x", "y", "z")))
                return map_to_world(mx, my, mz)
            start = map_to_world(sh["x"], sh["y"], sh["z"] - 0.15)
            if self.bears.get(sh["o"]) is not None:
                start = start + Vec3(math.cos(a), 0, math.sin(a)) * 0.6
            return start

        def draw_pellets(self, sh):
            """Strzał ze strzelby: małe kulki śrutu z lufy, każda w swoim kierunku (rozchodzą się z odległością)."""
            own = sh["o"] == self.my_id
            start = self.muzzle_start(sh, SHOTGUN_MUZZLE_OFFSET)
            group = {}
            for (da, dp), d, hit in zip(pellet_offsets(sh["s"]), sh["ds"], sh["hs"]):
                a, p = sh["a"] + da, max(-1.5, min(1.5, sh["p"] + dp))
                d = max(d, 0.05)
                end = map_to_world(sh["x"] + math.cos(a) * d, sh["y"] + math.sin(a) * d, sh["z"] + math.tan(p) * d)
                effects.shoot(start, end, burst=hit or d < SHOTGUN_RANGE - 0.05, tag=(group, own and hit),
                              rgb=ball_color(WEAPON_SHOTGUN), size=PELLET_SIZE, pieces=3)
            if not own:
                sounds.play("strzelba", 0.8, where=start, listener=camera.world_position)
            if sh["h"] and own:
                hit_marker.enabled = True
                invoke(setattr, hit_marker, "enabled", False, delay=0.15)

        def draw_rocket(self, sh):
            """Bazia: wystrzał – wielka kula leci wolno z wylotu rury; wybuch – kula znika, kawałki na wszystkie
            strony i BAZOOKA_FRAGMENTS odłamków (każdy do miejsca, gdzie się zatrzymał)."""
            own = sh["o"] == self.my_id
            key = (sh["o"], sh["r"])
            if not sh["e"]:
                start = self.muzzle_start(sh, BAZOOKA_MUZZLE_OFFSET)
                d = max(sh["d"], 0.05)
                end = map_to_world(sh["x"] + math.cos(sh["a"]) * d, sh["y"] + math.sin(sh["a"]) * d,
                                   sh["z"] + math.tan(sh["p"]) * d)
                ball = effects.shoot(start, end, burst=False, rgb=ball_color(WEAPON_BAZOOKA), size=BAZOOKA_BALL_SIZE,
                                     pieces=0, speed=BAZOOKA_SPEED)
                self.rockets[key] = (ball, clock())
                if not own:
                    sounds.play("bazia", 0.8, where=start, listener=camera.world_position)
                return
            center = map_to_world(sh["x"], sh["y"], sh["z"])
            ball, _ = self.rockets.pop(key, (None, 0.0))
            rgb = ball.rgb if ball is not None else ball_color(WEAPON_BAZOOKA)
            if ball is not None:
                effects.remove(ball)
            effects.blast(center, rgb)
            for a, p, d in zip(sh["fa"], sh["fp"], sh["fd"]):
                d = max(d, 0.05)
                end = map_to_world(sh["x"] + math.cos(a) * d, sh["y"] + math.sin(a) * d, sh["z"] + math.tan(p) * d)
                effects.shoot(center, end, burst=True, rgb=ball_color(WEAPON_BAZOOKA), size=FRAGMENT_SIZE, pieces=3, speed=24.0,
                              tag=({"plask": True}, False))
            sounds.play("wybuch", 1.0, where=center, listener=camera.world_position, hear_range=40.0)
            if sh["h"] and own:
                sounds.play("trafienie", 0.9)
                hit_marker.enabled = True
                invoke(setattr, hit_marker, "enabled", False, delay=0.15)

        def draw_tracer(self, sh):
            """Kolorowa kulka z lufy do miejsca trafienia; tam rozpada się na kawałki."""
            if sh["w"] == WEAPON_SHOTGUN:
                self.draw_pellets(sh)
                return
            if sh["w"] == WEAPON_BAZOOKA:
                self.draw_rocket(sh)
                return
            a, p, d = sh["a"], sh["p"], max(sh["d"], 0.05)
            if sh["o"] == self.my_id and self.alive:
                # Własny strzał: z lufy pistoleciku, ale ustawionej tak, jak w chwili strzału.
                # Wiadomość od serwera przychodzi chwilę później; gdyby wziąć lufę z obecnej
                # klatki (pozycja lufy w świecie), to po szybkim obrocie kulka startowałaby z boku
                # i leciała w poprzek ekranu do celu wyznaczonego starym kierunkiem.
                ca, sa, cp, spp = math.cos(a), math.sin(a), math.cos(p), math.sin(p)
                fwd = (cp * ca, cp * sa, spp)                # przód (x, y mapy, wysokość)
                right = (sa, -ca, 0.0)
                up = (-spp * ca, -spp * sa, cp)
                ox, oy, oz = {WEAPON_RIFLE: RIFLE_MUZZLE_OFFSET, WEAPON_SMG: SMG_MUZZLE_OFFSET,
                              WEAPON_SNIPER: SNIPER_MUZZLE_OFFSET}.get(
                    sh["w"], MUZZLE_OFFSET)
                if sh["w"] == WEAPON_SNIPER and self.scope_on:
                    ox, oy, oz = 0.0, -0.06, 0.5          # strzał z lunety: kulka leci środkiem widoku                   # w prawo, w górę, do przodu
                mx, my, mz = (sh[k] + right[i] * ox + up[i] * oy + fwd[i] * oz
                              for i, k in enumerate(("x", "y", "z")))
                start = map_to_world(mx, my, mz)
            else:
                start = map_to_world(sh["x"], sh["y"], sh["z"] - 0.15)
                bear = self.bears.get(sh["o"])
                if bear is not None:                          # lufa obok misia, nie z jego oczu
                    start = start + Vec3(math.cos(a), 0, math.sin(a)) * 0.35
            end = map_to_world(sh["x"] + math.cos(a) * d, sh["y"] + math.sin(a) * d,
                               sh["z"] + math.tan(p) * d)
            hit_something = bool(sh["h"]) or d < (SNIPER_RANGE if sh["w"] == WEAPON_SNIPER else MAX_SHOT_RANGE) - 0.05
            own = sh["o"] == self.my_id
            rifle_shot = sh["w"] == WEAPON_RIFLE
            rgb = ball_color(sh["w"])              # kolor broni (psikacz: None = różnokolorowe)
            if sh["w"] == WEAPON_SMG:              # polewaczka: czerwone kulki, jedna za drugą
                effects.shoot(start, end, burst=hit_something, tag=bool(own and sh["h"]), rgb=rgb,
                              size=SMG_BALL_SIZE, pieces=3)
            elif sh["w"] == WEAPON_SNIPER:         # snajpa: szaro-brązowa, bardzo szybka kulka
                effects.shoot(start, end, burst=hit_something, tag=bool(own and sh["h"]), rgb=rgb,
                              size=SNIPER_BALL_SIZE, pieces=7, speed=SNIPER_BALL_SPEED)
            else:
                effects.shoot(start, end, burst=hit_something, tag=bool(own and sh["h"]), rgb=rgb,
                              size=RIFLE_BALL_SIZE if rifle_shot else BALL_SIZE, pieces=5 if rifle_shot else 9)
            if not own:                           # własny strzał gra od razu przy kliknięciu
                name, vol = {WEAPON_RIFLE: ("karabin", 0.6), WEAPON_SMG: ("polewaczka", 0.45),
                             WEAPON_SNIPER: ("sniperka", 0.8)}.get(sh["w"], ("strzal", 0.75))
                sounds.play(name, vol, where=start, listener=camera.world_position)
            if sh["h"] and sh["o"] == self.my_id:
                hit_marker.enabled = True
                invoke(setattr, hit_marker, "enabled", False, delay=0.15)

        def update_map_bar(self, now):
            """Pasek postępu pobierania mapy na dole ekranu (po pobraniu pełny jeszcze przez 0,8 s)."""
            if self.download is not None:
                name, progress = self.download.name, self.download.progress
            elif self.download_done is not None and now - self.download_done[1] < 0.8:
                name, progress = self.download_done[0], 1.0
            else:
                map_bar_bg.enabled = map_bar.enabled = map_bar_text.enabled = False
                return
            map_bar_bg.enabled = map_bar.enabled = map_bar_text.enabled = True
            map_bar.scale_x = MAP_BAR_W * max(0.0, min(1.0, progress))
            map_bar_text.text = f"Trwa pobieranie nowej mapy... „{name}”  {int(progress * 100)}%"

        # --- pętla klatki ---
        def update(self):
            now = clock()
            dt = min(utime.dt, 0.1)
            self.poll_network()
            self.poll_servers(now)
            if self.download is not None and now - self.download_seen > 8.0:
                self.download = None                   # serwer zamilkł w trakcie pobierania – zaczniemy od nowa
                status_text.text = "Brak odpowiedzi serwera – próbuję połączyć się ponownie..."
            if self.download is not None:
                request = self.download.request(now)   # prośba o brakujące kawałki (ponawiana)
                if request:
                    send(request)
                status_text.text = (f"Pobieram mapę „{self.download.name}” z serwera... "
                                    f"{int(self.download.progress * 100)}%")
            elif self.idle_kicked and look.captured:
                self.idle_kicked = ""                  # gracz kliknął w grę: wchodzimy od nowa
                self.next_hello = 0.0
                status_text.text = "Wracam do gry..."
            elif self.my_id is None and now >= self.next_hello and not self.idle_kicked:
                send({"t": "hello", "v": PROTOCOL_VERSION, "name": self.name, "map": self.map_sha,
                      "sid": SESSION_ID})
                self.next_hello = now + 0.5
            self.update_map_bar(now)
            ban_text.enabled = (self.banned or bool(self.ip_banned)) and not self.menu_open()
            if self.menu is not None:
                self.menu.ban_note.text = (ban_text.text + "  Wpisz inną nazwę:" if self.banned else
                                           self.ip_banned + "  Wybierz inny serwer." if self.ip_banned else "")
            connected = self.my_id is not None and now - self.last_state < 2.0
            if connected:
                others = len(self.other_servers())
                status_text.text = (f"Serwer {server_name()}   graczy: {len(self.players)}"
                                    + (f"\nEsc – inne serwery w sieci: {others}" if others else ""))
            elif self.my_id is not None:
                status_text.text = "Brak odpowiedzi serwera..."
                if now - self.last_state > 8.0 and self.world is not None:   # serwer zamknięty i otwarty na nowo?
                    self.reset_world("Brak odpowiedzi serwera – próbuję połączyć się ponownie...")

            if look.captured and not screenshot_path and not app.win.getProperties().getForeground():
                self.open_menu()                       # Alt+Tab: oddaj kursor systemowi
            dx, dy = look.delta()
            if dx or dy:
                k = math.radians(settings.DEG_PER_PIXEL * cfg["sensitivity"])
                if self.zoomed:                       # w lunecie celownik przesuwa się wolno
                    k *= SNIPER_AIM_SLOW / SNIPER_ZOOM
                self.a -= dx * k
                self.p -= dy * k * (-1 if cfg["invert_y"] else 1)
                self.p = max(-1.4, min(1.4, self.p))
            if self.zoomed and not self.scope_hold:   # lufa sama ucieka w różne strony (po strzale stoi – widać trafienie)
                self.sway_t += dt
                sx, sy = self.sway()
                self.a += sx - self.sway_last[0]
                self.p = max(-1.4, min(1.4, self.p + sy - self.sway_last[1]))
                self.sway_last = (sx, sy)
            playing = look.captured

            if self.alive:
                old_x, old_y, was_air = self.x, self.y, self.grounded_z < 0
                fwd = held_keys["w"] - held_keys["s"]
                side = held_keys["d"] - held_keys["a"]
                if playing and (fwd or side):
                    ca, sa = math.cos(self.a), math.sin(self.a)
                    dx = ca * fwd + sa * side
                    dy = sa * fwd - ca * side
                    n = math.hypot(dx, dy)
                    step = MOVE_SPEED * dt / n
                    self.x, self.y = self.map.move_with_collision(self.x, self.y, dx * step, dy * step, self.z)
                # nie wchodź na inne misie (także gdy to one podchodzą do Ciebie)
                others = [(t[0], t[1], t[2]) for pid, t in self.targets.items() if pid != self.my_id and t[4]]
                px, py = keep_apart(self.x, self.y, self.z, others)
                if (px, py) != (self.x, self.y):
                    self.x, self.y = self.map.move_with_collision(self.x, self.y, px - self.x, py - self.y, self.z)
                # pionowo: wejście na stopień, zejście po schodach, spadanie, skok i strop nad głową
                ground = self.map.ground_height(self.x, self.y, self.z)
                on_ground = self.z <= self.grounded_z + 1e-6 and self.vz <= 0
                if self.z < ground:
                    self.step_smooth += self.z - ground            # kamera wjedzie na stopień płynnie
                    self.z, self.vz = ground, 0.0                  # weszliśmy stopień wyżej
                elif on_ground and self.z - ground <= STEP_UP + 1e-6:
                    self.step_smooth += self.z - ground            # ...i płynnie zjedzie stopień niżej
                    self.z, self.vz = ground, 0.0                  # schodzimy po schodach bez podskakiwania
                else:
                    self.vz -= GRAVITY * dt
                    self.z = max(ground, self.z + self.vz * dt)
                    if self.z <= ground:
                        self.vz = 0.0
                ceiling = self.map.ceiling_height(self.x, self.y, self.z)
                if self.z + BEAR_HEIGHT > ceiling and self.z > ground:
                    self.z = max(ground, ceiling - BEAR_HEIGHT)    # głową w strop – spada z powrotem
                    self.vz = min(self.vz, 0.0)
                self.grounded_z = ground if self.z <= ground + 1e-6 else -1.0
                # własne kroki: „człap” co pół cyklu kroku (jak u innych misiów) i przy lądowaniu po skoku
                if self.grounded_z >= 0:
                    moved = math.hypot(self.x - old_x, self.y - old_y)
                    if was_air:
                        own_footstep()
                        self.step_dist = 0.0
                    elif moved < 1.5:                      # większy skok pozycji = odrodzenie, nie krok
                        self.step_dist += moved
                        if self.step_dist >= STRIDE / 2:
                            self.step_dist -= STRIDE / 2
                            own_footstep()
                if playing and held_keys["space"] and self.grounded_z >= 0:
                    self.vz = JUMP_SPEED
                    self.z += 1e-3
                    self.grounded_z = -1.0
                if self.weapon in RELOAD_TIMES and self.owns(self.weapon):
                    # pompka i bazia: tylko pojedyncze strzały – każdy wymaga nowego kliknięcia; kliknięcie
                    # w czasie przeładowania przepada (nie strzeli samo po przeładowaniu)
                    if playing and self.trigger and \
                            now - self.last_fire.get(self.weapon, -10.0) >= RELOAD_TIMES[self.weapon]:
                        self.last_fire[self.weapon] = now
                        if self.weapon == WEAPON_SNIPER and self.zoomed:
                            self.scoped_shot_at = now      # strzał z lunety: luneta zostaje chwilę, żeby było widać trafienie
                        self.shot_seq += 1
                        self.use_ammo(now)
                        self.recoil = 1.0
                        if self.weapon == WEAPON_SHOTGUN:
                            sounds.play("strzelba", 0.7)
                            invoke(sounds.play, "przeladowanie", 0.5, delay=0.3)
                        elif self.weapon == WEAPON_SNIPER:
                            sounds.play("sniperka", 0.8)
                            invoke(sounds.play, "przeladowanie", 0.4, delay=0.45)   # zamek: przeładowanie
                            sounds.play("bazia", 0.8)
                elif self.weapon == WEAPON_SMG and self.owns(WEAPON_SMG):
                    # polewaczka: bardzo szybka seria (najwyżej SMG_BURST kulek, potem nowe kliknięcie);
                    # odrzut prowadzi celownik łukiem: najpierw w górę, potem coraz bardziej w lewo
                    if self.trigger or not held_keys["left mouse"]:
                        self.burst = 0
                    if playing and held_keys["left mouse"] and self.burst < SMG_BURST \
                            and now - self.last_shot >= SMG_COOLDOWN:
                        # bez gubienia tempa przy nierównych klatkach (ale bez nadrabiania długich przerw)
                        self.last_shot = max(self.last_shot + SMG_COOLDOWN, now - SMG_COOLDOWN * 0.5)
                        self.shot_seq += 1
                        self.use_ammo(now)
                        self.burst += 1
                        self.recoil = 0.45
                        k = self.burst / SMG_BURST
                        self.p = min(1.4, self.p + SMG_KICK_UP * (1.3 - 0.8 * k))
                        self.a += SMG_KICK_LEFT * 2 * k              # większy kąt = obrót w lewo
                        sounds.play("polewaczka", 0.35)
                elif self.weapon == WEAPON_RIFLE and self.owns(WEAPON_RIFLE):
                    # szturmak: seria, dopóki trzymasz lewy przycisk, ale najwyżej RIFLE_BURST kulek –
                    # potem trzeba puścić przycisk i kliknąć jeszcze raz. W czasie serii broń podbija
                    # celownik w górę i w prawo (odrzut), więc długą serię trzeba prowadzić myszą.
                    if self.trigger or not held_keys["left mouse"]:
                        self.burst = 0
                    if playing and held_keys["left mouse"] and self.burst < RIFLE_BURST \
                            and now - self.last_shot >= RIFLE_COOLDOWN:
                        self.last_shot = now
                        self.shot_seq += 1
                        self.use_ammo(now)
                        self.burst += 1
                        self.recoil = 0.6
                        self.p = min(1.4, self.p + RIFLE_KICK_UP)
                        self.a -= RIFLE_KICK_RIGHT            # mniejszy kąt = obrót w prawo
                        sounds.play("karabin", 0.45)
                elif playing and held_keys["left mouse"] and now - self.last_shot >= FIRE_COOLDOWN:
                    self.last_shot = now
                    self.shot_seq += 1
                    self.recoil = 1.0
                    sounds.play("strzal", 0.55)
            self.trigger = False

            # kamera
            eye = EYE_HEIGHT if self.alive else 0.25
            # 0.0.6.24: na stopniach, schodach i pagórkach pozycja misia zmienia wysokość skokiem (o 0,5) –
            # kamera nie skacze razem z nią, tylko dojeżdża w ok. 0,2 s (zostaje najwyżej jeden stopień w tyle)
            self.step_smooth = max(-STEP_UP, min(STEP_UP, self.step_smooth))
            left = abs(self.step_smooth) * math.exp(-dt * 12) - dt * 0.8
            self.step_smooth = math.copysign(left, self.step_smooth) if left > 0 and self.alive else 0.0
            camera.position = map_to_world(self.x, self.y, self.z + eye + self.step_smooth)
            camera.rotation_y = angle_to_rot_y(self.a)
            camera.rotation_x = -math.degrees(self.p)
            camera.rotation_z = 0 if self.alive else 25
            self.recoil = max(0.0, self.recoil - dt * 8)
            held = self.weapon if self.owns(self.weapon) else WEAPON_PISTOL
            with_shotgun = held == WEAPON_SHOTGUN
            with_rifle = held == WEAPON_RIFLE
            gun.z = PISTOL_VIEW_Z - self.recoil * 0.05
            gun.enabled = self.alive and held == WEAPON_PISTOL
            rifle.enabled = self.alive and with_rifle
            rifle.z = RIFLE_VIEW_POS[2] - self.recoil * 0.05
            series = RIFLE_BURST if with_rifle else SMG_BURST
            kick = min(self.burst, series) / series if held_keys["left mouse"] else 0.0
            self.rifle_kick += (kick - self.rifle_kick) * min(1.0, dt * 12)
            smg.enabled = self.alive and held == WEAPON_SMG
            smg.z = SMG_VIEW_POS[2] - self.recoil * 0.04
            smg.rotation_x = -self.recoil * 2 - self.rifle_kick * 7          # w serii lufa idzie w górę...
            smg.rotation_y = -self.rifle_kick * 6                             # ...i w lewo
            smg.x = SMG_VIEW_POS[0] - self.rifle_kick * 0.025
            smg.y = SMG_VIEW_POS[1] + self.rifle_kick * 0.025
            # sniperka: luneta pod prawym przyciskiem (nie w czasie przeładowania – wtedy bez lunety)
            sniper_ready = now - self.last_fire.get(WEAPON_SNIPER, -10.0) >= SNIPER_RELOAD
            if not self.alive or held != WEAPON_SNIPER:
                self.scope_on = False                      # zmiana broni albo śmierć wyłącza lunetę
            was_zoomed = self.zoomed
            self.scope_hold = now - self.scoped_shot_at < SNIPER_SCOPE_HOLD
            self.zoomed = bool(self.alive and held == WEAPON_SNIPER and look.captured and not self.menu_open()
                               and self.scope_on and (sniper_ready or (was_zoomed and self.scope_hold)))
            if self.zoomed and not was_zoomed:             # nowe kołysanie od zera przy każdym spojrzeniu w lunetę
                self.sway_t = 0.0
                self.sway_phase = [random.uniform(0, 2 * math.pi) for _ in range(6)]
                self.sway_last = self.sway()
            want_fov = cfg["fov"] / SNIPER_ZOOM if self.zoomed else cfg["fov"]
            if abs(camera.fov - want_fov) > 0.01:
                camera.fov = want_fov
            scope_view.enabled = self.zoomed
            crosshair.enabled = held != WEAPON_SNIPER      # sniperka bez lunety: bez krzyżyka (życzenie autora)
            sniper.enabled = self.alive and held == WEAPON_SNIPER and not self.zoomed
            since_sniper = now - self.last_fire.get(WEAPON_SNIPER, -10.0)
            sniper.z = SNIPER_VIEW_POS[2] - self.recoil * 0.1
            sniper.rotation_x = -self.recoil * 5 + (10 * math.sin(math.pi * min(1.0, since_sniper / SNIPER_RELOAD))
                                                    if since_sniper < SNIPER_RELOAD else 0.0)   # przeładowanie: broń w górę
            bazooka.enabled = self.alive and held == WEAPON_BAZOOKA
            bazooka.z = BAZOOKA_VIEW_POS[2] - self.recoil * 0.1
            bazooka.rotation_x = -self.recoil * 5
            rifle.rotation_x = -self.recoil * 2.5 - self.rifle_kick * 6     # w serii lufa idzie w górę...
            rifle.rotation_y = self.rifle_kick * 4                          # ...i w prawo
            rifle.x = RIFLE_VIEW_POS[0] + self.rifle_kick * 0.02
            rifle.y = RIFLE_VIEW_POS[1] + self.rifle_kick * 0.025
            shotgun.enabled = self.alive and with_shotgun
            shotgun.z = SHOTGUN_VIEW_POS[2] - self.recoil * 0.12
            shotgun.rotation_x = -self.recoil * 6               # lufa podskakuje przy strzale
            # pompka: w czasie przeładowania łapa przeciąga ją do tyłu i z powrotem
            since = now - self.last_fire.get(WEAPON_SHOTGUN, -10.0)
            k = (since - 0.3) / 0.5 if 0.3 <= since <= 0.8 else 0.0
            shotgun.pump.z = -0.09 * math.sin(math.pi * k) if k > 0 else 0.0
            # pasek przeładowania pompki (zielony) i bazi (niebieski)
            reload_time = RELOAD_TIMES.get(held)
            since = now - self.last_fire.get(held, -10.0)
            reloading = reload_time is not None and self.alive and since < reload_time
            reload_bar_bg.enabled = reload_bar.enabled = reloading
            if reloading:
                reload_bar.scale_x = 0.19 * since / reload_time
                reload_bar.color = {WEAPON_BAZOOKA: color.rgb32(70, 150, 255),
                                    WEAPON_SNIPER: color.rgb32(185, 185, 190)}.get(held, color.rgb32(150, 225, 40))
            if self.alive and self.my_id is not None:
                owned = [w for w in WEAPONS if self.owns(w)]
                def label(w):
                    return f"{w} {WEAPON_NAMES[w]}" + (f" ({self.ammo.get(w, 0)})" if w != WEAPON_PISTOL else "")
                weapon_text.text = "    ".join(f"<yellow>[{label(w)}]<default>" if w == self.weapon
                                               else label(w) for w in owned)
            else:
                weapon_text.text = ""
            pickup_text.text = self.pickup_msg if now < self.pickup_until else ""
            for item in list(self.pickups) + list(self.drops.values()):
                if item.enabled:
                    item.spin.rotation_y += dt * 70
                    item.spin.y = 0.35 + 0.06 * math.sin(now * 2.5)

            # wysyłka pozycji
            if self.my_id is not None and now >= self.next_send:
                self.next_send = now + 1.0 / SEND_RATE
                send({"t": "input", "x": round(self.x, 3), "y": round(self.y, 3), "z": round(self.z, 3),
                      "a": round(self.a, 3), "p": round(self.p, 3), "sp": self.spawn_id,
                      "shot": self.shot_seq, "w": self.weapon, "zm": 1 if self.zoomed else 0, "vt": self.view_tick})

            # inni gracze: płynne dociąganie do pozycji z serwera
            k = min(1.0, dt * 15)
            for pid, bear in self.bears.items():
                tx, ty, tz, ta, alive, tp = self.targets[pid]
                target = map_to_world(tx, ty, tz)
                if (bear.position - target).length() > 2:
                    bear.position = target          # odrodzenie: bez przesuwania przez pół mapy
                else:
                    bear.position += (target - bear.position) * k
                bear.rotation_y = angle_to_rot_y(ta)
                airborne = tz - self.map.floor_at(tx, ty, tz) > 0.12
                if animate_bear(bear, dt, alive, airborne, tp):
                    footstep(bear)
                bear.tag.enabled = alive

            # flagi
            for f in self.ctf.get("fl", []):
                flag = self.flags.get(f["t"])
                if flag is None:
                    continue
                carrier = self.bears.get(f["c"]) if f["st"] == "carried" else None
                if f["st"] == "carried" and f["c"] == self.my_id:
                    flag.enabled = False             # niesiemy ją sami – widać komunikat na HUD
                elif carrier is not None:
                    flag.enabled = True
                    flag.position = carrier.position + Vec3(0, 0.2, 0)
                    flag.scale = 0.8
                else:
                    flag.enabled = True
                    h = self.map.floor_at(f["x"], f["y"], f.get("z", 0.0))
                    flag.position = map_to_world(f["x"], f["y"], h + (0.12 if f["st"] == "base" else 0.0))
                    flag.scale = 1.0
                flag.cloth.rotation_y += dt * 90
            if not self.ctf:
                for flag in self.flags.values():
                    flag.enabled = False

            # HUD
            effects.update(dt)
            if self.bees is not None:
                self.bees.update(dt, camera.world_position)
            self.update_ctf_hud()
            damage_flash.color = color.rgba(1, 0, 0, max(0.0, damage_flash.color.a - dt * 1.2))
            dead = self.my_id is not None and not self.alive and not self.round_text
            self.respawn_left = max(0.0, self.respawn_left - dt)
            respawn_bar_bg.enabled = respawn_bar.enabled = dead and self.respawn_left > 0
            if respawn_bar.enabled:
                respawn_bar.scale_x = 0.6 * min(1.0, self.respawn_left / self.respawn_total)
            hp_text.text = f"HP {self.hp}"
            hp_text.color = color.white if self.hp > 34 else color.red
            me = next((pl for pl in self.players if pl["id"] == self.my_id), None)
            if me:
                score_text.text = f"Fragi {me['s']}   Zgony {me['d']}"
            self.update_vote(now)
            if self.round_text:
                center_text.text = self.round_text + ("" if self.vote else "\nZa chwilę nowa runda...")
            elif self.my_id is not None and not self.alive:
                center_text.text = f"Twój miś padł!\nWracasz za {math.ceil(self.respawn_left)} s"
            elif self.menu_open():
                center_text.text = ""
            elif self.banned:
                center_text.text = "Esc – menu: tam zmienisz nazwę misia"
            elif self.ip_banned:
                center_text.text = "Esc – menu: tam wybierzesz inny serwer"
            elif self.idle_kicked:
                center_text.text = self.idle_kicked + "\nWyleciałeś z gry. Kliknij, by wrócić."
            elif not look.captured:
                center_text.text = "Kliknij, by grać\nEsc – menu"
            else:
                center_text.text = ""
            board_text.enabled = bool(held_keys["tab"])
            if board_text.enabled:
                board_text.text = self.scoreboard()

            # sprzątanie zapamiętanych strzałów
            if len(self.seen_shots) > 200:
                self.seen_shots = {kk: t for kk, t in self.seen_shots.items() if now - t < 1.0}
            if len(self.rockets) > 20:            # kule bazi, których wybuch nie dotarł (zgubione pakiety)
                self.rockets = {kk: v for kk, v in self.rockets.items() if now - v[1] < BAZOOKA_RANGE / BAZOOKA_SPEED + 1}

        def scoreboard(self):
            def line(pl):
                caps = f"{pl.get('c', 0):>2} flag  " if self.ctf else ""
                return f"  {pl['n']:<16} {caps}{pl['s']:>3} fragów  {pl['d']:>3} zgonów  "
            rows = sorted(self.players, key=lambda pl: (-pl.get("c", 0), -pl["s"], pl["d"]))
            if not self.ctf:
                return "  Miśki LL – wyniki  \n\n" + "\n".join(line(pl) for pl in rows)
            out = ["  Miśki LL – przechwytywanie flagi  "]
            for team in (0, 1):
                out.append("")
                out.append(f"  Misie {TEAM_NAMES[team].lower()}: {self.ctf['ts'][team]}  ")
                out += [line(pl) for pl in rows if pl.get("tm") == team]
            return "\n".join(out)

        def update_ctf_hud(self):
            if not self.ctf or self.team is None:
                flag_text.text = team_text.text = info_text.text = ""
                team_score_text.text = ""
                if self.frag_limit and self.players:      # „każdy na każdego”: do ilu fragów i kto prowadzi
                    lead = max(self.players, key=lambda pl: (pl["s"], -pl["d"]))
                    team_score_text.text = f"Gramy do {self.frag_limit} fragów"
                    flag_text.text = f"Prowadzi: {lead['n']} ({lead['s']})"
                return
            ts = self.ctf["ts"]
            team_score_text.text = f"Brunatne {ts[0]} : {ts[1]} Polarne   (do {self.ctf['lim']})"
            team_text.text = f"Drużyna: {TEAM_NAMES[self.team]}"
            team_text.color = TEAM_TAG_COLORS[self.team]
            names = {pl["id"]: pl["n"] for pl in self.players}
            flags = {f["t"]: f for f in self.ctf["fl"]}
            own, enemy = flags.get(self.team), flags.get(1 - self.team)
            if not own or not enemy:
                return
            status = {"base": "w bazie", "dropped": "leży na ziemi"}
            own_s = status.get(own["st"]) or f"porwana przez {names.get(own['c'], '?')}!"
            enemy_s = status.get(enemy["st"]) or f"niesie ją {names.get(enemy['c'], '?')}"
            flag_text.text = f"Nasza flaga: {own_s}     Flaga wroga: {enemy_s}"
            if enemy["c"] == self.my_id:
                info_text.text = ("Masz flagę wroga! Biegnij do swojej bazy" if own["st"] == "base"
                                  else "Masz flagę! Najpierw odzyskajcie swoją, potem wróć do bazy")
            elif own["st"] == "carried":
                info_text.text = f"{names.get(own['c'], '?')} ucieka z naszą flagą!"
            elif own["st"] == "dropped":
                info_text.text = "Nasza flaga leży na ziemi – dotknij jej, żeby wróciła do bazy"
            else:
                info_text.text = ""

        # --- głosowanie po rundzie ---
        def update_vote(self, now):
            v = self.vote
            vote_text.enabled = vote_bg.enabled = v is not None and not self.menu_open()
            if v is None:
                return
            mine = self.my_vote[1] if self.my_vote and self.my_vote[0] == v["id"] else None
            if mine is not None and now >= self.next_vote_send:
                self.next_vote_send = now + 0.4
                send({"t": "vote", "id": v["id"], "i": mine})
            what = "następną mapę" if v["k"] == "map" else "tryb gry"
            keys = "1" if len(v["o"]) == 1 else f"1–{len(v['o'])}"
            voted = sum(v["c"])
            lines = [f"Głosuj na {what}: naciśnij {keys}   (zostało {math.ceil(v['t'])} s)", ""]
            for i, (label, count) in enumerate(zip(v["o"], v["c"])):
                mark = "<yellow>" if i == mine else "<white>"
                lines.append(f"{mark}   {i + 1}.  {label}   –  {count}" + ("   (Twój głos)" if i == mine else ""))
            lines.append("<white>")
            lines.append(f"Zagłosowało: {voted} z {v['n']}")
            text = "\n".join(lines)
            if vote_text.text != text:
                vote_text.text = text                  # nazwy map są bez „<” i „>” (clean_vote)
                vote_text.x = -vote_text.width / 2
                # wysokość z liczby wierszy (Text.height nie liczy wierszy ze znacznikami koloru)
                vote_bg.scale = (vote_text.width + 0.06, len(lines) * 0.042 + 0.035)

        def cast_vote(self, i):
            v = self.vote
            if v is None or not 0 <= i < len(v["o"]):
                return
            self.my_vote = (v["id"], i)
            self.next_vote_send = 0.0                  # wysyłamy od razu (w update_vote)

        # --- menu ustawień ---
        def menu_open(self):
            return self.menu is not None and self.menu.enabled

        def open_menu(self):
            look.capture(False)
            for t in (feed_text, flag_text, team_score_text, info_text, vote_text, vote_bg):
                t.enabled = False
            if self.menu is None:
                self.menu = SettingsMenu(self)
            self.menu.refresh()
            self.menu.enabled = True

        def close_menu(self):
            if self.menu is not None:
                self.menu.commit_name()
                self.menu.enabled = False
            settings.save(cfg)                     # od teraz to już nie jest pierwsze uruchomienie
            for t in (feed_text, flag_text, team_score_text, info_text):
                t.enabled = True
            look.capture(True)

        def set_name(self, new_name):
            new_name = settings.clean_name(new_name)
            if new_name == cfg["name"] and new_name == self.name:
                return
            cfg["name"] = new_name
            settings.save(cfg)
            if new_name and new_name != self.name:
                self.name = new_name
                send({"t": "name", "name": new_name})

        def input(self, key):
            if key == "right mouse down" and look.captured and not self.menu_open() and self.alive \
                    and self.weapon == WEAPON_SNIPER and self.owns(WEAPON_SNIPER):
                self.scope_on = not self.scope_on          # luneta: kliknięcie włącza, następne wyłącza
            if key == "escape":
                if self.menu_open():
                    self.close_menu()
                else:
                    self.open_menu()
            elif key == "f11":
                set_fullscreen(not cfg["fullscreen"])
                if self.menu_open():
                    self.menu.refresh()
            elif key == "left mouse down" and not look.captured and not self.menu_open():
                look.capture(True)
            elif key in ("1", "2", "3", "4", "5", "6", "7", "8", "9") and self.vote is not None \
                    and not self.menu_open():
                self.cast_vote(int(key) - 1)
            elif key == "left mouse down" and look.captured:
                self.trigger = True                    # strzelba: jedno kliknięcie = jeden strzał
            elif key == "1" and not self.menu_open():
                self.weapon = WEAPON_PISTOL
            elif key in ("2", "3", "4", "5", "6") and not self.menu_open() and self.owns(int(key)):
                self.weapon = int(key)
            elif key in ("scroll up", "scroll down") and look.captured:
                owned = [w for w in WEAPONS if self.owns(w)]
                if len(owned) > 1:                     # kółko myszy: następna / poprzednia broń, którą miś ma
                    i = owned.index(self.weapon) if self.weapon in owned else 0
                    self.weapon = owned[(i + (1 if key == "scroll up" else -1)) % len(owned)]

    class SettingsMenu(Entity):
        """Menu pod klawiszem Esc. Każda zmiana od razu trafia do pliku ustawień."""

        def __init__(self, game):
            super().__init__(parent=camera.ui, z=-5)
            self.game = game
            Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.88), scale=(0.95, 0.97), z=1)
            Text("Miśki LL – ustawienia", parent=self, y=0.43, origin=(0, 0), scale=2)
            self.ban_note = Text("", parent=self, y=0.375, origin=(0, 0), scale=1.2, color=color.red)
            Text("Nazwa misia:", parent=self, x=-0.4, y=0.32, origin=(-0.5, 0))
            self.name_field = InputField(parent=self, default_value=game.name or cfg["name"], character_limit=settings.NAME_LIMIT,
                                         x=0.08, y=0.32, scale=(0.5, 0.06))
            self.name_field.submit_on = ["enter"]
            self.name_field.on_submit = self.commit_name
            self.sens = Slider(settings.SENS_MIN, settings.SENS_MAX, default=cfg["sensitivity"], step=0.05,
                               text="Czułość myszy", dynamic=True, parent=self, x=-0.15, y=0.235, scale=1.1)
            self.sens.on_value_changed = self.sens_changed
            self.fov = Slider(settings.FOV_MIN, settings.FOV_MAX, default=cfg["fov"], step=1,
                              text="Pole widzenia", dynamic=True, parent=self, x=-0.15, y=0.155, scale=1.1)
            self.fov.on_value_changed = self.fov_changed
            self.invert_btn = Button(parent=self, text="", scale=(0.42, 0.055), x=-0.22, y=0.07,
                                     on_click=self.toggle_invert)
            self.fullscreen_btn = Button(parent=self, text="", scale=(0.42, 0.055), x=0.22, y=0.07,
                                         on_click=self.toggle_fullscreen)
            self.res_btn = Button(parent=self, text="", scale=(0.86, 0.055), y=0.005, on_click=self.next_resolution)
            # serwery w sieci: kliknięcie przełącza grę na wybrany serwer
            self.server_head = Text("", parent=self, x=-0.43, y=-0.06, origin=(-0.5, 0), scale=0.9)
            self.server_rows = []
            for i in range(SERVER_ROWS):
                row = Button(parent=self, text="", scale=(0.86, 0.045), y=-0.105 - i * 0.05, text_size=0.8,
                             on_click=functools.partial(self.pick_server, i))
                self.server_rows.append(row)
            self.shown_servers = []
            Button(parent=self, text="Wróć do gry (Esc)", color=color.rgb32(60, 130, 60), scale=(0.42, 0.065),
                   x=-0.22, y=-0.31, on_click=game.close_menu)
            Button(parent=self, text="Wyjdź z gry", color=color.rgb32(150, 50, 40), scale=(0.42, 0.065),
                   x=0.22, y=-0.31, on_click=self.quit)
            self.hint = Text("", parent=self, y=-0.41, origin=(0, 0), scale=0.8, color=color.light_gray)

        def refresh(self):
            self.invert_btn.text = "Odwrócona oś Y: " + ("TAK" if cfg["invert_y"] else "NIE")
            self.fullscreen_btn.text = "Pełny ekran (F11): " + ("TAK" if cfg["fullscreen"] else "NIE")
            self.res_btn.text = "Rozdzielczość: " + resolution_label(cfg["resolution"]) + "  (kliknij, by zmienić)"
            self.hint.text = ("Ustawienia zapisują się same w pliku:\n" + settings.settings_path())
            self.refresh_servers()
            if not self.game.name:
                self.name_field.active = True     # pierwsze uruchomienie: od razu wpisz nazwę

        def commit_name(self):
            self.game.set_name(self.name_field.text)

        def refresh_servers(self):
            servers = finder.list() if finder else []
            self.shown_servers = servers[:SERVER_ROWS]
            more = len(servers) - len(self.shown_servers)
            if not servers:
                self.server_head.text = (f"Serwery w sieci: szukam...   (teraz: {server_name()})" if finder
                                         else f"Serwer: {server_name()}")
            else:
                self.server_head.text = ("Serwery w sieci – kliknij, żeby zagrać na innym:"
                                         + (f"   (+{more} więcej)" if more > 0 else ""))
            for i, row in enumerate(self.server_rows):
                info = self.shown_servers[i] if i < len(self.shown_servers) else None
                row.enabled = info is not None
                if info is None:
                    continue
                current = is_current(info)
                row.text = ("Teraz: " if current else "") + server_label(info)
                row.color = (color.rgb32(50, 110, 50) if current else
                             color.rgb32(60, 60, 60) if info["ok"] else color.rgb32(90, 45, 40))
                row.text_entity.color = color.white if info["ok"] else color.light_gray

        def pick_server(self, i):
            if i >= len(self.shown_servers):
                return
            info = self.shown_servers[i]
            if not info["ok"]:
                self.hint.text = (f"Ten serwer ma wersję {info['version']}, a Twoja gra {GAME_VERSION}.\n"
                                  "Zainstaluj tę samą wersję gry na obu komputerach.")
                return
            self.game.connect_to(info)
            self.hint.text = f"Łączę z: {server_label(info)}"
            self.refresh_servers()

        def sens_changed(self):
            cfg["sensitivity"] = round(self.sens.value, 2)
            settings.save(cfg)

        def fov_changed(self):
            cfg["fov"] = int(self.fov.value)
            camera.fov = cfg["fov"]
            settings.save(cfg)

        def next_resolution(self):
            choices = resolution_choices()
            i = choices.index(cfg["resolution"]) if cfg["resolution"] in choices else 0
            cfg["resolution"] = choices[(i + 1) % len(choices)]
            settings.save(cfg)
            apply_display()
            self.refresh()

        def toggle_invert(self):
            cfg["invert_y"] = not cfg["invert_y"]
            settings.save(cfg)
            self.refresh()

        def toggle_fullscreen(self):
            set_fullscreen(not cfg["fullscreen"])
            self.refresh()

        def quit(self):
            self.commit_name()
            send({"t": "bye"})
            application.quit()

    game = Game()
    game.name = name
    if first_run or not name:
        invoke(game.open_menu, delay=0.3)       # pierwsze uruchomienie: menu z polem na nazwę
    else:
        invoke(look.capture, True, delay=0.3)

    if screenshot_path:
        # Tryb testowy: stań 3 kratki przed bazą wroga (CTF) albo innym misiem i patrz tam.
        def face_other():
            view = os.environ.get("MISKI_WIDOK")         # (test) "x,y,z,kąt,pochylenie" – stań dokładnie tu
            if view:
                game.x, game.y, game.z, game.a, game.p = (float(v) for v in view.split(","))
                return
            others = [(pl["x"], pl["y"]) for pl in game.players if pl["id"] != game.my_id]
            targets = [game.map.flag_bases[1 - game.team]] if game.team is not None else others[:1]
            for tx, ty, *_ in targets:
                for ang in [i * math.pi / 8 for i in range(16)]:
                    if game.map.cast_ray(tx, ty, ang)[0] > 3.3:
                        game.x, game.y = tx + math.cos(ang) * 3, ty + math.sin(ang) * 3
                        game.a, game.p = ang + math.pi, -0.15
                        return
        invoke(face_other, delay=2.5)
        if os.environ.get("MISKI_MENU"):                 # (test) zrzut z otwartym menu Esc
            invoke(game.open_menu, delay=3.2)

        # Tryb testowy: ustaw kamerę, zrób zrzut i zakończ.
        def shot():
            from panda3d.core import Filename
            app.win.saveScreenshot(Filename.fromOsSpecific(screenshot_path))
            print("Zapisano zrzut:", screenshot_path, flush=True)
            send({"t": "bye"})
            application.quit()
        if os.environ.get("MISKI_GLOS"):                 # (test) "numer" – zagłosuj, gdy trwa głosowanie
            def auto_vote():
                if game.vote is not None:
                    game.cast_vote(int(os.environ["MISKI_GLOS"]) - 1)
                invoke(auto_vote, delay=0.3)
            invoke(auto_vote, delay=1.0)
        invoke(shot, delay=float(os.environ.get("MISKI_ZRZUT_PO", "4")))   # (test) po ilu sekundach zrzut

    app.run()


if __name__ == "__main__":
    main()
