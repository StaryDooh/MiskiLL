"""Klient Miśki LL (Ursina, prawdziwe 3D).

Uruchom:  python client.py                          (karta wyboru serwera)
          python client.py --host 192.168.1.20      (od razu na ten serwer, bez karty)
          python client.py --okno                   (w oknie zamiast pełnego ekranu)

Sterowanie: mysz – rozglądanie, LPM – strzał, WASD – ruch, spacja – skok,
Tab – tabela wyników (w trybach drużynowych podzielona na drużyny), Esc – menu ustawień
(nazwa, czułość myszy, pełny ekran, zmiana serwera, wyjście), F11 – pełny ekran / okno.
Ustawienia zapisują się same (patrz settings.py).
"""
import argparse
import atexit
import functools
import math
import random
import secrets
import socket
import sys
import textwrap
import threading

import aktualizacja
import dziennik
import settings

from common import (
    EYE_HEIGHT, FIRE_COOLDOWN, GAME_PORT, GAME_VERSION, GRAVITY,
    MAP_VERSION, BOMB_REACH, HIVES, JUMP_SPEED, LEVEL_HEIGHT, MAX_HP, MODE_BOMB, MODE_CTF, ROUND_MODES, TEAMPLAY_MODES, MOVE_SPEED, PROTOCOL_VERSION, RESPAWN_TIME,
    EDGE_HEIGHT, EMPTY_CHAR, SLAB, STEP_UP, STORY_HEIGHT, UPPER_FLOOR_CHARS, BEAR_HEIGHT,
    TEAM_NAMES, TICK_RATE, WALL_CHARS, GameMap, MapDownload, SMOKE_MIDDLE, chat_text, clean_text, decode, encode, enlarge_buffers, quiet_udp_errors,
    clock, keep_apart, pellet_offsets,
    SHOTGUN_PELLETS, SHOTGUN_RANGE, TEST_BUILD, WEAPON_NAMES, WEAPON_PISTOL, WEAPON_SHOTGUN,
    RIFLE_BURST, WEAPON_RIFLE, SHOTGUN_CHAR,
    HEALTH_CHAR, WEAPONS, WEAPON_SMG, WEAPON_BAZOOKA, SMG_BURST,
    BAZOOKA_SPEED, BAZOOKA_FRAGMENTS, BAZOOKA_RANGE, ITEM_WEAPONS, WEAPON_SNIPER, SNIPER_RELOAD,
    RELOAD_TIMES, WEAPON_STATS, parse_json, player_from_list, shot_from_list, PLAYER_SLOW,
)
import modele
from ruch_misia import STRIDE, animate_bear
from modele import (BAZOOKA_MUZZLE_Z, PISTOL_SCALE, RIFLE_BARREL_Y, RIFLE_MUZZLE_Z,
                    SHOTGUN_BARREL_Y, SHOTGUN_MUZZLE_Z, SMG_BARREL_Y, SMG_MUZZLE_Z, SNIPER_BARREL_Y, SNIPER_MUZZLE_Z)
from mapa import builtin_map, cached_map, ensure_user_maps_dir, save_cached, scan_maps, share_download
from siec import AddressSearch, ServerFinder, ServerProbe, local_addresses, password_key, password_proof, received, rejected_version, same_server, server_label

# Losowy identyfikator tego uruchomienia gry (wysyłany w "hello"). Gdy ta sama gra połączy się
# z nowego portu, serwer od razu oddaje jej tego samego misia zamiast tworzyć drugiego.
SESSION_ID = secrets.token_hex(8)

CONNECT_TIME = 6.0          # serwer wybrany na karcie milczy tyle sekund: wracamy do karty
BLAST_QUIET = 1.3           # po wybuchu bomby tyle sekund bez napisu na środku ekranu
SEND_RATE = 30              # wysyłki pozycji na sekundę
# 0.0.6.25: płynne odtwarzanie ruchu innych misiów. Gra rysuje misie tak, jak stały INTERP_TICKS ticków
# serwera temu, i wylicza położenie między dwoma stanami (zamiast gonić ostatni stan). Pakiety przez sieć
# (zwłaszcza Wi-Fi) przychodzą nierówno – czasem dwa naraz, czasem żaden – i misie dotąd szarpały.
INTERP_TICKS = 3.0          # opóźnienie obrazu innych misiów (3 ticki = 0,1 s) – zapas na nierówne pakiety
EXTRAPOLATE_TICKS = 2.0     # gdy stan się spóźnia: najwyżej tyle ticków „zgadujemy” dalszy ruch
SNAPSHOTS_KEPT = 30         # ile ostatnich stanów (pozycje misiów) pamiętamy (1 s)
# 0.0.6.3: obie bronie cofnięte w stronę gracza – widać ok. 2/3 broni (tył jest już za krawędzią ekranu)
PISTOL_VIEW_Z = 0.37                 # psikacz w widoku z pierwszej osoby (było 0.65, potem 0.47)
MUZZLE_OFFSET = (0.24, -0.22, PISTOL_VIEW_Z + 0.33 * PISTOL_SCALE)   # wylot lufy względem oczu: w prawo, w górę, do przodu
RIFLE_VIEW_POS = (0.25, -0.31, 0.44)  # szturmak (karabin szturmowy) w widoku z pierwszej osoby
RIFLE_KICK_UP = 0.012                 # odrzut szturmaka: tyle radianów w górę na każdą kulkę serii (9 kulek ≈ 6°)
RIFLE_KICK_RIGHT = 0.006              # ...i w prawo (9 kulek ≈ 3°)
RIFLE_VIEW_SCALE = 0.8
RIFLE_MUZZLE_OFFSET = (RIFLE_VIEW_POS[0], RIFLE_VIEW_POS[1] + RIFLE_BARREL_Y * RIFLE_VIEW_SCALE,
                       RIFLE_VIEW_POS[2] + RIFLE_MUZZLE_Z * RIFLE_VIEW_SCALE)
SHOTGUN_VIEW_POS = (0.27, -0.3, 0.47)  # było 0.72  # strzelba w widoku z pierwszej osoby (względem kamery)
SHOTGUN_VIEW_SCALE = 0.9
SHOTGUN_MUZZLE_OFFSET = (SHOTGUN_VIEW_POS[0], SHOTGUN_VIEW_POS[1] + SHOTGUN_BARREL_Y * SHOTGUN_VIEW_SCALE,
                         SHOTGUN_VIEW_POS[2] + SHOTGUN_MUZZLE_Z * SHOTGUN_VIEW_SCALE)
# 0.0.6.7: polewaczka (uzi) – krótka, w serii bije w górę i w lewo (łukiem)
SMG_VIEW_POS = (0.24, -0.27, 0.42)
SMG_VIEW_SCALE = 0.85
SMG_MUZZLE_OFFSET = (SMG_VIEW_POS[0], SMG_VIEW_POS[1] + SMG_BARREL_Y * SMG_VIEW_SCALE,
                     SMG_VIEW_POS[2] + SMG_MUZZLE_Z * SMG_VIEW_SCALE)
SMG_KICK_UP = 0.006                   # odrzut na kulkę: w górę (słabnie w czasie serii)...
SMG_KICK_LEFT = 0.005                 # ...i w lewo (rośnie w czasie serii) – razem łuk w górę i w lewo
SMG_KICK_SPAN = 20                    # 0.0.6.35: łuk liczony jak dla serii 20 kulek – seria 17 ma ten sam odrzut na kulkę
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
BAZOOKA_MUZZLE_OFFSET = (BAZOOKA_VIEW_POS[0], BAZOOKA_VIEW_POS[1], BAZOOKA_VIEW_POS[2] + BAZOOKA_MUZZLE_Z * BAZOOKA_VIEW_SCALE)
# 0.0.6.10: sniperka – długa, szaro-brązowa; luneta pod prawym przyciskiem myszy
SNIPER_VIEW_POS = (0.25, -0.29, 0.42)
SNIPER_VIEW_SCALE = 0.85
SNIPER_MUZZLE_OFFSET = (SNIPER_VIEW_POS[0], SNIPER_VIEW_POS[1] + SNIPER_BARREL_Y * SNIPER_VIEW_SCALE,
                        SNIPER_VIEW_POS[2] + SNIPER_MUZZLE_Z * SNIPER_VIEW_SCALE)
BOMB_STATES = ("carried", "dropped", "planted", "boom", "defused")
WATCH_DELAY = 1.6                     # tryby rundowe: tyle sekund po śmierci gra pokazuje kolegę z drużyny
HIVE_NEAR = 6.0                       # bliżej niż tyle kratek widać literę nad ulem, dalej – znacznik na ekranie
WATCH_BACK, WATCH_UP = 2.6, 1.9       # kamera za kolegą: tyle kratek z tyłu i tyle nad jego stopami
PICKUP_RANGE = 25.0                   # 0.2.1.6: broń na ziemi widać z tylu kratek (w lunecie SNIPER_ZOOM razy dalej)
PICKUP_CHECK = 0.2                    # co tyle sekund gra sprawdza, która broń jest w zasięgu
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


# 0.0.6.30: zachowanie broni w rękach gracza. Tempo, serie i przeładowania są w common.WEAPON_STATS;
# tu tylko to, co widać i słychać.
def smg_kick(game):
    """Odrzut polewaczki: celownik idzie łukiem – najpierw w górę, potem coraz bardziej w lewo."""
    k = game.burst / SMG_KICK_SPAN
    game.p = min(1.4, game.p + SMG_KICK_UP * (1.3 - 0.8 * k))
    game.a += SMG_KICK_LEFT * 2 * k              # większy kąt = obrót w lewo


def rifle_kick(game):
    """Odrzut szturmaka: celownik w górę i w prawo – długą serię trzeba prowadzić myszą."""
    game.p = min(1.4, game.p + RIFLE_KICK_UP)
    game.a -= RIFLE_KICK_RIGHT                   # mniejszy kąt = obrót w prawo


# broń z serią (fire == "auto"): (ile spóźnienia klatki przenosić na następną kulkę – w cooldownach, podbicie
# modelu broni, odrzut celownika, dźwięk, głośność). Szturmak przenosi najwyżej 0,02 s, bo serwer przyjmuje
# jego kulki co najmniej co 0,08 s.
AUTO_FIRE = {
    WEAPON_SMG: (0.5, 0.45, smg_kick, "polewaczka", 0.35),
    WEAPON_RIFLE: (0.2, 0.6, rifle_kick, "karabin", 0.45),
}
# broń z przeładowaniem (fire == "reload"): (dźwięk, głośność, dźwięk przeładowania albo None, głośność, opóźnienie)
RELOAD_SOUNDS = {
    WEAPON_SHOTGUN: ("strzelba", 0.7, "przeladowanie", 0.5, 0.3),
    WEAPON_SNIPER: ("sniperka", 0.8, "przeladowanie", 0.4, 0.45),   # zamek: przeładowanie
    WEAPON_BAZOOKA: ("bazia", 0.8, None, 0.0, 0.0),
}
PICKUP_MESSAGES = {
    WEAPON_SHOTGUN: "Masz pompkę! Klawisz 2 – pompka, 1 – psikacz",
    WEAPON_RIFLE: "Masz szturmak! Klawisz 3 – szturmak (seria do 9 kulek), 1 – psikacz",
    WEAPON_SMG: "Masz polewaczkę! Klawisz 4 – polewaczka (seria do 17 kulek), 1 – psikacz",
    WEAPON_BAZOOKA: "Masz bazię! Klawisz 5 – bazia (strzał co 3 sekundy), 1 – psikacz",
    WEAPON_SNIPER: "Masz snajpę! Klawisz 6, prawy przycisk myszy – luneta, 1 – psikacz",
}



# ---------------------------------------------------------------------------
# Sprawdzanie wiadomości od serwera
# ---------------------------------------------------------------------------
# Serwer z innej wersji gry albo uszkodzony pakiet może przysłać brakujące pole, tekst zamiast
# liczby, NaN itp. Zanim gra cokolwiek z tego użyje, przepisujemy stan do czystej postaci; gdy coś
# się nie zgadza, cały pakiet jest pomijany (ValueError) – następny przyjdzie za 1/30 s.
BAD_PACKET_ERRORS = (KeyError, TypeError, ValueError, AttributeError, IndexError, OverflowError)
FRAME_ERRORS, FRAME_ERRORS_WINDOW = 60, 10.0   # 0.3.0.12: dopiero tyle błędów w tylu sekundach zamyka grę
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


def clean_player(row):
    """Miś ze stanu gry. 0.1.0.1: krótka lista (bez PLAYER_SLOW) daje słownik bez tych pól i "full": False –
    Game.merge_players dokłada je z ostatniej pełnej listy tego misia."""
    pl = player_from_list(row)
    fast = {
        "id": _int(pl["id"]), "tm": _team(pl.get("tm")),
        "x": _num(pl["x"]), "y": _num(pl["y"]), "z": _num(pl.get("z", 0.0)),
        "a": _num(pl["a"]), "p": _num(pl.get("p", 0.0), -2.0, 2.0),
        "hp": int(_num(pl["hp"], -10 ** 6, 10 ** 6)), "al": bool(pl["al"]),
        "sp": _int(pl["sp"]),
        "rs": _num(pl.get("rs", 0.0), 0.0, 3600.0),
        "w": pl.get("w") if pl.get("w") in WEAPONS else WEAPON_PISTOL,
    }
    if "n" not in pl:
        fast["full"] = False
        return fast
    return {
        **fast, "full": True,
        "n": clean_text(pl["n"], 40), "s": _int(pl.get("s", 0)), "d": _int(pl.get("d", 0)), "c": _int(pl.get("c", 0)),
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


def clean_round(r):
    """Tryby rundowe: stan rundy, jej numer, sekundy do końca stanu, ile misiów zostało, kto wygrał, napis i kto atakuje."""
    if r.get("s") not in ("wait", "start", "play", "pause"):
        raise ValueError("zły stan rundy")
    alive = _list(r.get("al", [0, 0]))
    if len(alive) != len(TEAM_NAMES):
        raise ValueError("zła liczba misiów")
    return {"s": r["s"], "n": _int(r.get("n", 0), 0), "t": _num(r.get("t", 0.0), 0.0, 3600.0),
            "al": [_int(v, 0, 1000) for v in alive], "w": _int(r.get("w", -1), -1, len(TEAM_NAMES) - 1),
            "x": clean_text(r.get("x", ""), 120), "at": _team(r.get("at"))}


def clean_bomb(b):
    if b.get("st") not in BOMB_STATES:
        raise ValueError("zły stan bomby")
    return {"st": b["st"], "x": _num(b["x"]), "y": _num(b["y"]), "z": _num(b["z"]), "c": _int(b.get("c", 0)),
            "h": _int(b.get("h", -1), -1, len(HIVES) - 1),
            "w": {_int(pid): _num(k, 0.0, 1.0) for pid, k in _list(b.get("w", []))[:64]}}


def clean_shot(row):
    sh = shot_from_list(row)                       # 0.1.0.1: strzał przychodzi jako lista (SHOT_FIELDS)
    out = {"o": _int(sh["o"]), "x": _num(sh["x"]), "y": _num(sh["y"]), "z": _num(sh["z"]),
           "a": _num(sh["a"]), "p": _num(sh["p"], -2.0, 2.0), "d": _num(sh["d"], 0.0, MAX_COORD),
           "h": _int(sh.get("h", 0)), "n": _int(sh.get("n", 0)),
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
    labels = [clean_text(str(o).replace("<", "(").replace(">", ")"), 40) for o in _list(v.get("o", []))][:9]
    counts = [_int(c, 0, 10 ** 6) for c in _list(v.get("c", []))][:len(labels)]
    if not labels or len(counts) != len(labels):
        raise ValueError("złe opcje głosowania")
    return {"k": v["k"], "id": _int(v.get("id", 0)), "o": labels, "c": counts,
            "t": _num(v.get("t", 0.0), 0.0, 600.0), "n": _int(v.get("n", 0), 0, 10 ** 6)}


def clean_teams(msg):
    """Spis drużyn (0.1.1.0): czy mamy teraz wybrać, do których wolno wejść, ilu tam ludzi i botów, ile sekund zostało."""
    pair = [_list(msg.get(k)) for k in ("ok", "h", "b")]
    if any(len(v) != len(TEAM_NAMES) for v in pair):
        raise ValueError("zły spis drużyn")
    return {"ask": bool(msg.get("ask")), "ok": [bool(v) for v in pair[0]],
            "h": [_int(v, 0, 1000) for v in pair[1]], "b": [_int(v, 0, 1000) for v in pair[2]],
            "s": _num(msg.get("s", 0.0), 0.0, 600.0)}


def clean_state(msg):
    """Wiadomość "state" sprawdzona i przepisana; ValueError (albo KeyError/TypeError), gdy jest zła. Każdy napis od serwera
    przechodzi przez clean_text (0.5.0.6): znacznik Ursiny, np. „<image:…>”, kazałby grze szukać plików na dysku gracza."""
    mode = msg.get("m", "")
    if not isinstance(mode, str):
        raise ValueError("zły tryb gry")
    state = {
        "m": clean_text(mode, 40),
        "tick": _int(msg.get("tick", 0), 0),
        "p": [clean_player(pl) for pl in _list(msg.get("p", []))],
        # zdarzenia; None = bez zmian (0.1.0.1: lista idzie tylko po zmianie i co 0,5 s)
        "ev": None if "ev" not in msg else [clean_text(e, 200) for e in _list(msg["ev"])[:20]],
        "sh": [clean_shot(sh) for sh in _list(msg.get("sh", []))],
        "tp": {},                                   # tryby drużynowe: wynik drużyn, limit, flagi (tylko ctf)
        "ms": clean_text(msg.get("ms", ""), 64),    # początek skrótu mapy serwera (zmienia się po głosowaniu)
        "rw": clean_text(msg.get("rw", ""), 120),   # kto wygrał rundę ("" – runda trwa)
        "flim": _int(msg.get("flim", 0), 0, 1000),  # „każdy na każdego”: fragi do wygranej
        "vote": clean_vote(msg["vote"]) if msg.get("vote") is not None else None,
        "it": [bool(v) for v in _list(msg.get("it", []))][:4096],   # które bronie leżą na mapie
        # broń po zabitych misiach: (numer, x, y, z, broń); None = bez zmian (0.0.6.33: lista idzie tylko po zmianie)
        "dr": None if "dr" not in msg else [(_int(d[0]), _num(d[1]), _num(d[2]), _num(d[3]), d[4]) for d in _list(msg.get("dr", []))[:200]
               if isinstance(d, list) and len(d) == 5 and d[4] in WEAPONS and d[4] != WEAPON_PISTOL],
        # 0.5.2.0: zielone mgiełki (numer, kto, x, y, z, wiek) i kto już ją w tej rundzie puścił; None = bez zmian
        "sm": None if "sm" not in msg else [(_int(s[0]), _int(s[1]), _num(s[2]), _num(s[3]), _num(s[4]), _num(s[5], 0.0, 60.0))
                                            for s in _list(msg["sm"])[:64]],
        "su": None if "su" not in msg else {_int(v) for v in _list(msg["su"])[:64]},
    }
    if mode in TEAMPLAY_MODES:
        ts = _list(msg.get("ts", [0, 0]))
        if len(ts) != 2:
            raise ValueError("zły wynik drużyn")
        win = _int(msg.get("win", -1), -1, len(TEAM_NAMES) - 1)
        state["tp"] = {"fl": [clean_flag(f) for f in _list(msg.get("fl", []))],
                       "ts": [_int(ts[0]), _int(ts[1])], "lim": _int(msg.get("lim", 0)), "win": win,
                       "r": clean_round(msg["r"]) if msg.get("r") is not None else None,
                       "b": clean_bomb(msg["b"]) if msg.get("b") is not None else None}
    return state


def main():
    ap = argparse.ArgumentParser(description="Klient Miśki LL")
    ap.add_argument("--host", default="auto", help="adres serwera albo 'auto' (wybór na karcie)")
    ap.add_argument("--port", type=int, default=GAME_PORT)
    ap.add_argument("--haslo", default=None, help="hasło serwera podanego w --host (gra je zapamięta, gdy jest dobre)")
    ap.add_argument("--name", default=None, help="nazwa na tę jedną grę (zapisaną zmienisz w menu Esc)")
    ap.add_argument("--okno", action="store_true", help="uruchom w oknie")
    ap.add_argument("--fullscreen", action="store_true", help="uruchom na pełnym ekranie")
    ap.add_argument("--screenshot", default="", help="(test) zapisz zrzut ekranu po kilku sekundach i wyjdź")
    args = ap.parse_args()
    # 0.0.6.41: gra .exe nie ma okna konsoli – komunikaty i błędy idą do %APPDATA%\MiskiLL\gra.log
    dziennik.setup("gra", f"Miśki LL {GAME_VERSION}" + (" (wersja testowa)" if TEST_BUILD else ""))

    updater = aktualizacja.Updater()            # 0.4.0.0: czy na GitHubie jest nowsza wersja; w tle, bez internetu nic się nie dzieje
    updater.check()
    ensure_user_maps_dir()                      # „Moje mapy” zakłada gra, nie instalator (od 0.0.4.0)
    # spis skrótów map w tle: wejście na serwer nie czeka na przeglądanie folderów map (od 0.0.4.11)
    threading.Thread(target=scan_maps, daemon=True).start()
    cfg = settings.load()
    # Serwerów w LAN słuchamy zawsze – karta wyboru pokazuje ich listę (także gdy adres podano ręcznie).
    finder = ServerFinder()
    first_run = not settings.exists()
    if args.okno:
        cfg["fullscreen"] = False
    elif args.fullscreen:
        cfg["fullscreen"] = True
    name = settings.honest_name(args.name) if args.name is not None else cfg["name"]
    run_game(args.host, args.port, cfg, name, first_run, args.screenshot, finder, updater,
             settings.clean_password(args.haslo or ""))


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


DPI_INFO = {}       # 0.0.6.42: co system odpowiedział przy włączaniu DPI (do dziennika, problem 17)


def enable_dpi_awareness():
    """Windows z powiększeniem ekranu (np. 125%, 150%): bez tego system rysuje grę w mniejszej
    rozdzielczości i rozciąga ją (rozmazany obraz). Zwraca skalę ekranu (1.0 = 100%)."""
    import sys
    if sys.platform != "win32":
        return 1.0
    import ctypes
    try:
        DPI_INFO["SetProcessDpiAwareness"] = hex(ctypes.windll.shcore.SetProcessDpiAwareness(2) & 0xFFFFFFFF)  # per-monitor (Windows 8.1+)
    except Exception as e:
        DPI_INFO["SetProcessDpiAwareness"] = repr(e)
        try:
            DPI_INFO["SetProcessDPIAware"] = ctypes.windll.user32.SetProcessDPIAware()       # starsze Windowsy
        except Exception as e2:
            DPI_INFO["SetProcessDPIAware"] = repr(e2)
            return 1.0
    try:
        return max(1.0, ctypes.windll.user32.GetDpiForSystem() / 96.0)
    except Exception:
        return 1.0


def display_report(stage, app=None, window=None, cfg=None):
    """0.0.6.42 (problem 17): wypisuje do dziennika (gra.log), co gra i system wiedzą o ekranie.
    Tylko odczyt – niczego nie zmienia. Każdy błąd jest zapisywany zamiast przerywać grę."""
    import sys
    info = {}

    def put(key, fn):
        try:
            info[key] = fn()
        except Exception as e:
            info[key] = f"błąd {e!r}"

    if cfg is not None:
        put("ustawienia", lambda: f"fullscreen={cfg.get('fullscreen')} resolution={cfg.get('resolution')!r}")
    if window is not None:
        put("ursina_monitory", lambda: [f"{m.x},{m.y} {m.width}x{m.height}{' główny' if m.is_primary else ''}"
                                        for m in window.monitors])
        put("ursina_main_monitor", lambda: f"{window.main_monitor.x},{window.main_monitor.y} "
                                           f"{window.main_monitor.width}x{window.main_monitor.height}")
        put("ursina_okno", lambda: f"size={tuple(window.size)} position={tuple(window.position)} "
                                   f"fullscreen={window.fullscreen} borderless={window.borderless}")
    if app is not None and getattr(app, "win", None) is not None:
        def panda_win():
            p = app.win.getProperties()
            origin = (p.getXOrigin(), p.getYOrigin()) if p.hasOrigin() else None
            return (f"{app.win.getXSize()}x{app.win.getYSize()} origin={origin} "
                    f"fullscreen={p.getFullscreen() if p.hasFullscreen() else None} "
                    f"undecorated={p.getUndecorated() if p.hasUndecorated() else None}")
        put("panda_okno", panda_win)
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32
        if stage == "start" and DPI_INFO:
            info["dpi_wlaczanie"] = dict(DPI_INFO)

        def awareness():
            v = ctypes.c_int(-1)
            ctypes.windll.shcore.GetProcessDpiAwareness(0, ctypes.byref(v))
            return {0: "brak (system rozciąga obraz)", 1: "system", 2: "per-monitor"}.get(v.value, v.value)
        put("dpi_swiadomosc", awareness)
        put("dpi_systemu", lambda: user32.GetDpiForSystem())
        put("ekran_metrics", lambda: f"{user32.GetSystemMetrics(0)}x{user32.GetSystemMetrics(1)} "
                                     f"wirtualny {user32.GetSystemMetrics(78)}x{user32.GetSystemMetrics(79)}")
        if app is not None and getattr(app, "win", None) is not None:
            def monitor_of_window():
                hwnd = app.win.getWindowHandle().getIntHandle()

                class MONITORINFO(ctypes.Structure):
                    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]
                user32.MonitorFromWindow.restype = wintypes.HMONITOR
                user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
                mon = user32.MonitorFromWindow(hwnd, 2)          # MONITOR_DEFAULTTONEAREST
                mi = MONITORINFO()
                mi.cbSize = ctypes.sizeof(MONITORINFO)
                user32.GetMonitorInfoW(mon, ctypes.byref(mi))
                r = mi.rcMonitor
                rect = wintypes.RECT()
                user32.GetWindowRect(wintypes.HWND(hwnd), ctypes.byref(rect))
                try:
                    dpi = user32.GetDpiForWindow(wintypes.HWND(hwnd))
                except Exception:
                    dpi = None
                return (f"monitor {r.left},{r.top} {r.right - r.left}x{r.bottom - r.top} "
                        f"główny={bool(mi.dwFlags & 1)}; okno {rect.left},{rect.top} "
                        f"{rect.right - rect.left}x{rect.bottom - rect.top}; dpi_okna={dpi}")
            put("windows_okno", monitor_of_window)
    print(f"EKRAN [{stage}]: " + "; ".join(f"{k}={v}" for k, v in info.items()), flush=True)


RESOLUTION_CONFIRM = 10     # 0.1.0.6: tyle sekund na potwierdzenie nowej rozdzielczości, potem powrót do fabrycznej
FACTORY_RESOLUTION = settings.DEFAULTS["resolution"]   # 0.1.0.7: ustawienie „fabryczne” – 1280x720 (najwyżej monitor)
DISPLAY_MIN_FRAMES = 5      # 0.1.0.3: między krokami zmiany ekranu co najmniej tyle narysowanych klatek

# Typowe rozdzielczości do wyboru w menu (pokazujemy tylko nie większe niż monitor).
RESOLUTIONS = [(3840, 2160), (2560, 1440), (2560, 1080), (1920, 1200), (1920, 1080), (1680, 1050),
               (1600, 900), (1440, 900), (1366, 768), (1280, 800), (1280, 720), (1024, 768)]


def run_game(host, port, cfg, name, first_run, screenshot_path, finder, updater, password=""):
    """Okno i cała gra. host "auto" = gracz wybiera serwer na karcie (ServerCard)."""
    dpi_scale = enable_dpi_awareness()      # przed Ursiną: ona pyta system o rozmiar monitora
    configure_frozen_panda()
    from panda3d.core import WindowProperties
    from ursina import (
        Button, Entity, InputField, Sky, Slider, Text, Texture, Ursina, Vec3, application, camera, color,
        held_keys, invoke, scene, time as utime, window,
    )
    from pathlib import Path

    from ursina.shaders import basic_lighting_shader, unlit_shader

    from ekran_startowy import SplashScreen
    from mgielka import SmokeClouds
    from karta_serwerow import ServerCard
    from tabela_wynikow import MapIntro, ScoreBoard, text_width
    from czat import KEY as CHAT_KEY, Chat
    from konsola_gry import KEY as CONSOLE_KEY, GameConsole
    from efekty import BALL_SIZE, BAZOOKA_BALL_SIZE, FRAGMENT_SIZE, SMG_BALL_SIZE, KOLOR_SHADER, MUR_SHADER, PELLET_SIZE, RIFLE_BALL_SIZE, TRAWA_SHADER, Bees, ShotEffects, Sounds, destroy_tree, install_fast_update, shared_model   # efekty strzałów (importują Ursinę, więc dopiero tutaj)
    from wybuch import HoneyBlast

    fullscreen = cfg["fullscreen"]
    import os
    import sys
    import time
    from panda3d.core import Filename
    here = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))
    icon = os.path.join(here, "miski.ico")
    icon = Filename.fromOsSpecific(icon).getFullpath() if os.path.exists(icon) else "textures/ursina.ico"
    # 0.1.0.6 (problem 17): pełny ekran to zawsze okno bez ramek na cały monitor – gra NIGDY nie zmienia trybu
    # monitora (to zmiana trybu zostawiała u gracza obraz 1600x900 w lewym górnym rogu). Wybrana rozdzielczość
    # dotyczy tylko obrazu 3D (patrz render_scale niżej), napisy i menu są zawsze ostre.
    app = Ursina(title=f"Miśki LL {GAME_VERSION}", development_mode=False, icon=icon,
                 fullscreen=fullscreen, borderless=fullscreen)
    splash = SplashScreen(app, here)        # 0.3.0.10: logo autora, dopóki gra się wczytuje
    if host == "auto":
        host = ""                           # "" = nie ma serwera: gracz wybiera go na karcie
    window.color = color.rgb32(120, 170, 220)
    install_fast_update(app)                # 0.0.6.25: Ursina nie przegląda co klatkę wszystkich ~3000 encji
    print(f"EKRAN: skala myszy dpi_scale={dpi_scale}", flush=True)
    invoke(display_report, "start", app, window, cfg, delay=1.0)   # 0.0.6.42: problem 17 – dane do dziennika
    invoke(lambda: scene_report(), delay=1.2)                   # 0.1.0.9: bufor obrazu 3D po starcie

    def set_text(t, value):
        """Zmienia napis tylko wtedy, gdy jest inny: Ursina przy każdej zmianie buduje napis od nowa
        (a większość napisów na ekranie zmienia się rzadko, choć ustawiamy je w każdej klatce)."""
        if getattr(t, "raw_text", None) != value:
            t.text = value

    def show(value, *entities):
        """Włącza albo wyłącza encje tylko wtedy, gdy to coś zmienia (włączenie w Ursinie kosztuje
        także wtedy, gdy encja już jest włączona)."""
        value = bool(value)
        for e in entities:
            if e.enabled != value:
                e.enabled = value
        return value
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
        "#": dict(texture="brick", color=color.rgb32(205, 138, 116)),      # cegła (zastępowana starym murem)
        "W": dict(texture="white_cube", color=color.rgb32(225, 188, 135)), # drewno (zastępowane świeżymi deskami)
        "M": dict(texture="white_cube", color=color.rgb32(240, 180, 40)),  # miód (zastępowany plastrem miodu)
        "C": dict(texture="white_cube", color=color.rgb32(150, 150, 146)), # beton (zastępowany teksturą betonu)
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
        WALL_STYLES["#"] = dict(texture=brick_tex, color=color.white, shader=MUR_SHADER, inputs={"moss_at": 0.4})   # 0.4.0.4: jaśniejsze cegły
    else:
        print("Brak tekstury muru:", brick_path)

    planks_path = os.path.join(here, "tekstury", "deski.png")
    planks_tex = None                       # deski: ściana W, podłoga „deski” na parterze i na piętrze
    if os.path.isfile(planks_path):         # świeże deski z tekstury.py (ten sam shader co mur)
        planks_tex = Texture(Path(planks_path), filtering="mipmap")
        planks_tex._texture.setAnisotropicDegree(8)
        WALL_STYLES["W"] = dict(texture=planks_tex, color=color.white, shader=MUR_SHADER, inputs={"aging": 0.0})   # świeże deski: bez mchu
    else:
        print("Brak tekstury desek:", planks_path)

    concrete_path = os.path.join(here, "tekstury", "beton.png")
    concrete_tex = None                     # beton: podłoga do wyboru w edytorze, podwyższenia i schody
    if os.path.isfile(concrete_path):
        concrete_tex = Texture(Path(concrete_path), filtering="mipmap")
        concrete_tex._texture.setAnisotropicDegree(8)
        WALL_STYLES["C"] = dict(texture=concrete_tex, color=color.white, shader=MUR_SHADER, inputs={"moss_at": 0.535})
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

    # dachy (0.4.0.2): podłoga dachu -> (tekstura, zastępczy kolor, wielkość kafelka w kratkach)
    ROOF_STYLES = {}
    for kind, file, fallback in (("r", "dachowka.png", (176, 78, 52)), ("a", "papa.png", (74, 76, 82))):
        path = os.path.join(here, "tekstury", file)
        if os.path.isfile(path):
            roof_tex = Texture(Path(path), filtering="mipmap")
            roof_tex._texture.setAnisotropicDegree(8)
            ROOF_STYLES[kind] = roof_tex, color.white, MUR_SHADER, {"aging": 0.0, "tile_size": 2.0}
        else:
            print("Brak tekstury dachu:", path)
            ROOF_STYLES[kind] = "white_cube", rgb(fallback), None, None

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
            # 0.1.3.5: siatka liczona od razu (wcześniej Entity na kratkę i combine() – czas rósł z kwadratem
            # liczby kratek, na dużych mapach ponad 5 s ciszy i serwer uznawał gracza za rozłączonego)
            solid(modele.blocks_mesh(cells, y0, y1), y1 - y0, texture, col, shader, inputs)

        def solid(mesh, height, texture, col, shader=None, inputs=None):
            group = Entity(parent=root, model=mesh)
            group.texture = texture
            group.color = col
            group.texture_scale = (1, max(1, round(height)))
            if shader is not None:
                group.shader = shader
                for key, value in (inputs or {}).items():
                    group.set_shader_input(key, value)

        def meadow(cells, y0, y1):
            """Trawa na piętrze: ta sama łąka co na ziemi, w tej samej skali."""
            if cells and grass_tex is not None:
                solid(modele.blocks_mesh(cells, y0, y1, GRASS_TILE), y1 - y0, grass_tex, color.white, TRAWA_SHADER)
            else:
                block_group(cells, y0, y1, "white_cube", rgb(LEVEL_COLORS[0]))

        def floor_style(kind):
            """Tekstura płyty podłogi: c = beton, d = deski (na parterze i na piętrze), r = dachówka, a = papa (dach)."""
            if kind in ROOF_STYLES:
                return ROOF_STYLES[kind]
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
                by_top = {}
                for ix, iy in all_cells:
                    if st.cell(ix, iy) == ch:
                        by_top.setdefault(min(top, m.wall_end(k, ix, iy)[0]), []).append((ix, iy))
                for end, cells in by_top.items():
                    block_group(cells, y0, end, *args)
        for k, st in enumerate(stories[1:], 1):
            # strop = podłoga piętra (deski, beton albo trawa) albo dach, a na nim podwyższenia piętra
            for kind in UPPER_FLOOR_CHARS:
                cells = [(ix, iy) for ix, iy in all_cells if st.cell(ix, iy) not in WALL_CHARS + EMPTY_CHAR
                         and m.floor_kind(ix, iy, k) == kind]
                low = st.base - SLAB
                if kind in ROOF_STYLES:                    # od spodu, w budynku, dach to zwykły sufit z desek
                    block_group(cells, low, low + 0.02, *floor_style("d"))
                    low += 0.02
                if kind == "t":                            # trawa na piętrze (0.4.0.6): betonowy strop, a na nim 2 cm łąki
                    block_group(cells, low, st.base - 0.02, *floor_style("c"))
                    meadow(cells, st.base - 0.02, st.base)
                else:
                    block_group(cells, low, st.base, *floor_style(kind))
            for lvl in range(1, m.max_level(k) + 1):
                cells = [(ix, iy) for ix, iy in all_cells if st.level(ix, iy) == lvl
                         and st.cell(ix, iy) not in WALL_CHARS + EMPTY_CHAR]
                raised(cells, st.base, st.base + lvl * LEVEL_HEIGHT, lvl)
        # cienkie murki na brzegach dachów: przy papie betonowe, inaczej z cegły
        rails = {"C": [], "#": []}
        for (ix, iy), found in m.rails.items():
            for rail in found:
                story = min(len(stories) - 1, int((rail[6] + 0.01) // STORY_HEIGHT))
                rails["C" if m.floor_kind(ix, iy, story) == "a" else "#"].append(rail)
        for ch, found in rails.items():
            if found:
                style = WALL_STYLES[ch]
                solid(modele.rails_mesh(found), EDGE_HEIGHT, style["texture"], style["color"], style.get("shader"),
                      style.get("inputs"))
        plant_trees(root, m)
        return root

    # --- Modele broni i misia: modele.py (0.0.6.31) ------------------------
    modele.init()
    from beczulka import make_honey_barrel
    from drzewko import plant_trees
    from ule import HOLES, make_hive
    from modele import (TEAM_TAG_COLORS, PICKUP_MODELS, make_bazooka, make_bear, make_bomb, make_pistol, make_rifle,
                        make_shotgun, make_smg, make_sniper, show_bear_weapon)

    def make_pickup(x, y, z, kind=SHOTGUN_CHAR, dropped=False):
        """Broń leżąca na kratce: obraca się powoli nad złotym kółkiem. Beczułka z miodkiem po prostu stoi na ziemi.
        dropped – broń po zabitym misiu: mniejsze, białe kółko (leży tylko chwilę)."""
        root = Entity(position=map_to_world(x, y, z))
        root.lying = True             # czy rzecz leży (False = ktoś ją zabrał); widać ją, gdy leży i jest blisko
        root.spot = x, y              # miejsce na mapie
        root.spin = None              # obracająca się część (beczułka jej nie ma)
        if kind == HEALTH_CHAR:
            make_honey_barrel(root, y=0.02, rotation_y=(x * 47 + y * 31) % 360)     # każda trochę inaczej obrócona
            return root
        Entity(parent=root, model="circle", shader=KOLOR_SHADER, rotation_x=90, y=0.035,   # nad płytą z betonu (0.02)
               color=color.rgba32(255, 255, 255, 120) if dropped else color.rgba32(255, 215, 70, 150),
               scale=0.6 if dropped else 0.9)
        spin = Entity(parent=root, y=0.35)
        # 0.0.6.26: broń z ok. 40 części rysowana jako jedna bryła (mniej pracy dla karty graficznej)
        make = PICKUP_MODELS.get(kind, make_shotgun)
        shared_model(("podłoga", kind), lambda h: make(h, detail=False, scale=1.1, rotation_z=90), spin, KOLOR_SHADER)
        root.spin = spin
        return root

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

    # --- Ule i bomba (tryb „Podkładanie bomby”) ------------------------------
    def make_hive_at(hive):
        """Ul na mapie; stoi w każdym trybie (jest przeszkodą), litera nad nim – tylko w trybie bomby."""
        x, y, z, kind = hive
        root = Entity(position=map_to_world(x, y, z))
        root.body = make_hive(root, kind)
        root.letter = Text(HIVES[kind], parent=root, y=2.05, scale=19.55, origin=(0, 0), billboard=True,
                           color=color.rgb32(255, 225, 90), enabled=False)
        return root

    # --- HUD ------------------------------------------------------------
    crosshair = Text("+", origin=(0, 0), scale=2, color=color.white)   # bez lunety ze sniperką – niewidoczny
    hp_text = Text("", position=(-0.85, -0.42), origin=(-0.5, 0), scale=2.2, color=color.white)
    score_text = Text("", position=(0.85, -0.42), origin=(0.5, 0), scale=1.6, color=color.white)
    gas_text = Text("", position=(-0.85, -0.31), origin=(-0.5, 0), scale=1.1, color=color.rgb32(196, 236, 120))
    feed_text = Text("", position=(0.85, 0.33), origin=(0.5, 0.5), scale=1.1, color=color.white)
    center_text = Text("", position=(0, 0.12), origin=(0, 0), scale=2.5, color=color.white)
    center_bg = Entity(parent=camera.ui, model="quad", color=color.rgba32(70, 36, 6, 190), position=(0, 0.12, 0.5),
                       shader=KOLOR_SHADER, enabled=False)       # pod napisem, gdy na ekranie jest miód
    status_text = Text(f"Łączę z {host}:{port}..." if host else "", position=(-0.85, 0.47), origin=(-0.5, 0.5),
                       scale=1.0, color=color.white)
    board = ScoreBoard()                   # tabela wyników pod Tab
    map_intro = MapIntro(here)             # nazwa mapy i typ rozgrywki na starcie mapy
    team_score_text = Text("", position=(0, 0.47), origin=(0, 0.5), scale=1.8, color=color.white)
    flag_text = Text("", position=(0, 0.41), origin=(0, 0.5), scale=1.1, color=color.white)
    team_text = Text("", position=(-0.85, -0.36), origin=(-0.5, 0), scale=1.3, color=color.white)
    info_text = Text("", position=(0, -0.22), origin=(0, 0), scale=1.6, color=color.yellow)
    ban_text = Text("", position=(0, 0.25), origin=(0, 0), scale=3, color=color.red, enabled=False)
    hit_marker = Text("x", origin=(0, 0), scale=2.4, color=color.red, enabled=False)
    # Głosowanie po rundzie (0.0.4.4): lista map albo trybów, wybór klawiszami 1–9 (od 0.1.2.2: najpierw tryb, potem do 6 map).
    vote_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.6), shader=KOLOR_SHADER,
                     origin=(0, 0.5), position=(0, 0.02, 0.01), enabled=False)
    vote_text = Text("", position=(0, 0.0), origin=(-0.5, 0.5), scale=1.6, color=color.white, enabled=False)
    # Pasek odrodzenia: pokazuje się po śmierci i kurczy do zera, gdy miś wraca do gry.
    respawn_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.55), shader=KOLOR_SHADER,
                            scale=(0.62, 0.045), position=(0, -0.07), enabled=False)
    respawn_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(255, 215, 70), shader=KOLOR_SHADER,
                         origin=(-0.5, 0), scale=(0.6, 0.03), position=(-0.3, -0.07, -0.01), enabled=False)
    # Podkładanie i rozbrajanie bomby: pasek rośnie, dopóki gracz trzyma E.
    work_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.6), shader=KOLOR_SHADER,
                         scale=(0.42, 0.04), position=(0, -0.29), enabled=False)
    work_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(255, 176, 20), shader=KOLOR_SHADER,
                      origin=(-0.5, 0), scale=(0.0, 0.026), position=(-0.2, -0.29, -0.01), enabled=False)
    # Znaczniki na ekranie: ule A i B oraz bomba – w którą stronę i ile kratek.
    markers = [Text("", origin=(0, 0), scale=0.9775, enabled=False) for _ in range(len(HIVES) + 1)]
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
                           "polewaczka", "bazia", "wybuch", "sniperka", "pik", "rozbrojona", "bomba", "roj", "bak1", "bak2", "bak3"))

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

    # 0.0.6.30: strzał jedną kulką (psikacz, szturmak, polewaczka, snajpa; pompka i bazia rysowane osobno):
    # (wylot lufy w widoku z oczu, kulka: rozmiar / na ile kawałków pęka / prędkość, dźwięk cudzego strzału, głośność)
    SHOT_LOOK = {
        WEAPON_PISTOL: (MUZZLE_OFFSET, dict(size=BALL_SIZE, pieces=9), "strzal", 0.75),
        WEAPON_RIFLE: (RIFLE_MUZZLE_OFFSET, dict(size=RIFLE_BALL_SIZE, pieces=5), "karabin", 0.6),
        WEAPON_SMG: (SMG_MUZZLE_OFFSET, dict(size=SMG_BALL_SIZE, pieces=3), "polewaczka", 0.45),   # jedna za drugą
        WEAPON_SNIPER: (SNIPER_MUZZLE_OFFSET, dict(size=SNIPER_BALL_SIZE, pieces=7, speed=SNIPER_BALL_SPEED),
                        "sniperka", 0.8),                                     # bardzo szybka kulka
    }
    effects = ShotEffects(floor_height=lambda wx, wz, wy: game.map.floor_at(wx, wz, wy), on_burst=ball_burst)
    # 0.5.0.0: wybuch bomby przy ulu (miód na mapie i na ekranie)
    honey_blast = HoneyBlast(camera.ui, lambda name, volume, where: sounds.play(
        name, volume, where=where, listener=camera.world_position, hear_range=60.0, quietest=0.45 if name == "bomba" else 0.1))
    smokes = SmokeClouds()                 # 0.5.2.0: zielone mgiełki (klawisz P)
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
    enlarge_buffers(sock)
    quiet_udp_errors(sock)                 # 0.1.0.0: Windows nie zgłasza ICMP błędami gniazda
    # Adres serwera zamieniamy na IP raz (także gdy gracz podał nazwę komputera). Pakiety
    # przyjmujemy potem tylko z tego adresu – inny komputer w sieci nie podrzuci nam fałszywego stanu.
    # 0.3.0.29: nazwy szuka osobny wątek, więc obraz nie staje.
    search = AddressSearch(host, port) if host else None
    server = search.addr if search else None

    # 0.3.0.17: znacznik od serwera (idzie w każdym pakiecie) i hasło tego serwera
    link = {"token": "", "password": "", "key": b"", "name": "", "vip": "", "vip_key": b""}    # vip: hasło VIP; name: nazwa serwera z powitania

    def server_key():
        return f"{host}:{port}"

    def use_password(password):
        link["password"], link["key"] = password, password_key(password)

    def use_vip(password):
        link["vip"], link["vip_key"] = password, password_key(password)

    def save_password(kind, password):
        """Zapamiętuje hasło tego serwera (kind: "passwords" albo "vip_passwords"); "" = zapomina."""
        if cfg[kind].get(server_key(), "") != password:
            cfg[kind].pop(server_key(), None)      # nowe hasło na koniec: najstarsze znikają pierwsze
            if password:
                cfg[kind][server_key()] = password
            settings.save(cfg)

    use_password(password or cfg["passwords"].get(server_key(), ""))
    use_vip(cfg["vip_passwords"].get(server_key(), ""))

    def send(msg):
        if server is None:                     # karta wyboru serwera albo nie znamy jeszcze numeru IP (find_server)
            return
        if link["token"]:
            msg = {**msg, "k": link["token"]}
            if link["key"] and msg["t"] in ("hello", "mapget"):
                msg["pw"] = password_proof(link["key"], link["token"])
            if link["vip_key"] and msg["t"] == "hello":
                msg["vip"] = password_proof(link["vip_key"], link["token"])
        try:
            sock.sendto(encode(msg), server)
        except OSError:
            pass

    def find_server():
        """Czy numer IP serwera właśnie się znalazł? Wołane co klatkę, dopóki go nie ma."""
        nonlocal server
        server = search.addr
        if server is not None:
            set_text(status_text, f"Łączę z {server_key()}...")
        elif search.failed:
            set_text(status_text, f"Nie mogę znaleźć komputera „{host}” w sieci – próbuję dalej...")
        return server is not None

    def from_server(addr):
        return server is not None and addr[0] == server[0] and addr[1] == server[1]

    def switch_server(info):
        """Przejście na serwer wybrany na karcie: od teraz wysyłamy i słuchamy tylko jego. None = na żaden."""
        nonlocal host, port, server, search
        send({"t": "bye"})
        if search is not None:
            search.close()
        host, port = (info["ip"], info["port"]) if info else ("", GAME_PORT)
        server = info.get("addr") if info else None    # karta zwykle już zna numer IP
        search = AddressSearch(host, port) if info and server is None else None
        if search is not None:
            server = search.addr
        link["token"] = link["name"] = ""
        use_password(cfg["passwords"].get(server_key(), ""))
        use_vip(cfg["vip_passwords"].get(server_key(), ""))

    def follow_port(new_port):
        """Serwer uruchamia się ponownie na innym porcie: idziemy za nim (0.3.0.17)."""
        nonlocal port, server
        if new_port == port or server is None:
            return
        old, new = server_key(), f"{host}:{new_port}"
        if old in cfg["servers"] and new not in cfg["servers"]:
            cfg["servers"][cfg["servers"].index(old)] = new
            for passwords in (cfg["passwords"], cfg["vip_passwords"]):
                if old in passwords:
                    passwords[new] = passwords.pop(old)
        port, server = new_port, (server[0], new_port)
        link["token"] = ""
        settings.save(cfg)

    my_addresses = local_addresses()

    def is_current(info):
        """info – serwer z sieci lokalnej albo z listy zapamiętanych (ten ma "addr": numer IP, gdy już znany)."""
        if info.get("addr"):
            info = {**info, "ip": info["addr"][0]}
        return same_server(info, server, my_addresses)

    def server_name():
        """Nazwa i adres obecnego serwera do menu. Serwer sprzed 0.3.0.24 nazwy nie ma, wtedy nazwa komputera z listy.
        Napis u góry ekranu pokazuje samą nazwę, bo z adresem zasłaniałby wynik drużyn."""
        if link["name"]:
            return f"{link['name']} ({host}:{port})"
        for info in (finder.list() if finder else []):
            if is_current(info) and info["host"]:
                return f"{info['host']} ({host}:{port})"
        return f"{host}:{port}"

    unsaved = {"sliders": False}               # 0.3.0.14: suwaki menu zmienione, a jeszcze niezapisane

    @atexit.register
    def _bye():
        if unsaved["sliders"]:                 # gra zamknięta z otwartym menu (przycisk „Wyjdź” albo X okna)
            settings.save(cfg)
        send({"t": "bye"})

    # --- Pełny ekran ----------------------------------------------------
    native = (int(window.main_monitor.width), int(window.main_monitor.height)) if window.main_monitor \
        else (1920, 1080)

    def resolution_choices():
        """[""] (natywna) + typowe rozdzielczości mniejsze od monitora."""
        return [""] + [f"{w}x{h}" for w, h in RESOLUTIONS
                       if w <= native[0] and h <= native[1] and (w, h) != native]

    def factory_resolution():
        """Ustawienie fabryczne, ale nie większe niż monitor (mały monitor = jego rozdzielczość)."""
        size = settings.parse_resolution(FACTORY_RESOLUTION)
        return FACTORY_RESOLUTION if size and size[0] < native[0] and size[1] < native[1] else ""

    def resolution_label(value):
        size = settings.parse_resolution(value)
        text = f"natywna {native[0]}x{native[1]}" if size is None else f"{size[0]}x{size[1]}"
        return text + (" (fabryczna)" if value == factory_resolution() else "")

    # Rozdzielczość nie mniejsza niż ten monitor (np. fabryczna na małym ekranie) – po prostu natywna.
    size = settings.parse_resolution(cfg["resolution"])
    if size and (size[0] > native[0] or size[1] > native[1] or size == native):
        cfg["resolution"] = ""

    # 0.1.0.6: wybrana rozdzielczość czeka na potwierdzenie (RESOLUTION_CONFIRM sekund). Do tego czasu jest tylko
    # „na próbę” – w cfg i w pliku ustawień zostaje ostatnia potwierdzona.
    trial = {"value": None, "until": 0.0}

    def current_resolution():
        return trial["value"] if trial["value"] is not None else cfg["resolution"]

    # 0.1.0.6: mniejsza rozdzielczość obrazu 3D w pełnym ekranie – scena rysuje się do mniejszego bufora, który karta
    # graficzna rozciąga na cały monitor (jak przy zmianie trybu monitora, ale bez zmiany trybu). Interfejs Ursiny
    # (napisy, menu, celownik) ma osobną kamerę i rysuje się w pełnej rozdzielczości.
    from direct.filter.FilterManager import FilterManager
    from panda3d.core import Texture as PandaTexture, Shader as PandaShader

    class ScaledScene(FilterManager):
        target = None                         # (szer, wys) obrazu 3D albo None = jak okno

        def getScaledSize(self, mul, div, align):
            x, y = super().getScaledSize(mul, div, align)
            if self.target:
                x, y = min(x, self.target[0]), min(y, self.target[1])
            return max(1, x), max(1, y)

    scene_shader = PandaShader.make(PandaShader.SL_GLSL, """#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 uv;
void main() { gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex; uv = p3d_MultiTexCoord0; }
""", """#version 140
uniform sampler2D scene;
in vec2 uv;
out vec4 col;
void main() { col = texture(scene, uv); }
""")
    render_scale = {"fm": None}

    def apply_render_scale():
        """Rozdzielczość obrazu 3D wg ustawień: tylko w pełnym ekranie i tylko gdy mniejsza od okna."""
        size = settings.parse_resolution(current_resolution()) if cfg["fullscreen"] else None
        fm = render_scale["fm"]
        if fm is not None and (size is None or fm.target != size):
            # 0.1.0.8: przy zmianie rozdzielczości bufor budujemy od nowa. Sama zmiana rozmiaru bufora (resizeBuffers)
            # w 0.1.0.7 nie zmieniała obrazu na Windowsie – nowa rozdzielczość działała dopiero po ponownym starcie.
            fm.cleanup()
            fm.ignoreAll()                        # bez starego nasłuchu zmian okna
            fm.quad.getTop().removeNode()
            render_scale["fm"] = fm = None
        if size is None:
            if render_scale.pop("on", None):
                print("EKRAN: obraz 3D w rozdzielczości okna", flush=True)
            return
        if fm is None:
            fm = ScaledScene(app.win, app.cam)
            fm.target = size
            tex = PandaTexture("scena")
            quad = fm.renderSceneInto(colortex=tex)
            tex.setMagfilter(PandaTexture.FT_linear)
            tex.setMinfilter(PandaTexture.FT_linear)
            tex.setWrapU(PandaTexture.WM_clamp)
            tex.setWrapV(PandaTexture.WM_clamp)
            quad.setShader(scene_shader)
            quad.setShaderInput("scene", tex)
            fm.quad = quad
            render_scale["fm"] = fm
            render_scale["on"] = True
        else:
            return                                # ta sama rozdzielczość – bufor już jest
        print(f"EKRAN: obraz 3D {size[0]}x{size[1]} rozciągnięty na okno "
              f"{app.win.getXSize()}x{app.win.getYSize()}", flush=True)

    def apply_display(full=None):
        """Ustawia okno według cfg: pełny ekran / okno i rozdzielczość (full – wymuszenie pełnego ekranu albo okna).

        Pełny ekran: zawsze okno bez ramek na cały monitor (monitor nie zmienia trybu, szybkie Alt+Tab);
        mniejsza rozdzielczość = mniejszy obraz 3D rozciągnięty na ekran.
        Okno: wybrana rozdzielczość (natywna = 80% ekranu), na środku ekranu.
        """
        size = settings.parse_resolution(current_resolution())
        full = cfg["fullscreen"] if full is None else full
        window.setFullscreen(False)
        if full:
            window.borderless = True
            window.fullscreen = True
        else:
            window.windowed_size = size or (int(native[0] / 1.25), int(native[1] / 1.25))
            window.borderless = False
            window.fullscreen = False
            window.center_on_screen()
        apply_render_scale()

    # 0.1.0.3 (problem 17): kroki zmiany ekranu liczone zegarem i klatkami, nie przez invoke Ursiny. invoke odlicza
    # czas klatek, a pierwsze klatki i wczytywanie mapy trwają długo – w 0.1.0.2 kilka zaplanowanych kroków wykonywało
    # się naraz i w złej kolejności (dziennik od autora). Teraz każdy krok czeka swój czas OD POPRZEDNIEGO kroku i co
    # najmniej DISPLAY_MIN_FRAMES narysowanych klatek; nowy plan zastępuje stary (bez nakładania się prób).
    display_plan = {"steps": [], "at": 0.0, "frames": 0}

    def plan_display(steps):
        display_plan["steps"] = list(steps)
        display_plan["at"] = time.monotonic() + (steps[0][0] if steps else 0.0)
        display_plan["frames"] = 0

    def display_task(task):
        plan = display_plan
        if plan["steps"]:
            plan["frames"] += 1
            if time.monotonic() >= plan["at"] and plan["frames"] >= DISPLAY_MIN_FRAMES:
                _, step = plan["steps"].pop(0)
                plan["frames"] = 0
                if plan["steps"]:
                    plan["at"] = time.monotonic() + plan["steps"][0][0]
                try:
                    step()
                except Exception as exc:          # noqa: BLE001 – kłopot z oknem nie może zatrzymać gry
                    print(f"EKRAN: błąd przy zmianie ekranu: {exc!r}", flush=True)
        if trial["value"] is not None:
            left = trial["until"] - time.monotonic()
            if left <= 0:
                end_trial(False)
            else:
                show_trial()
        return task.cont

    app.taskMgr.add(display_task, "miski-ekran")

    def keep_cursor():
        """Po zmianie okna kursor ma być taki jak przed nią (ukryty w grze, widoczny w menu)."""
        look.capture(look.captured)

    def scene_report():
        """0.1.0.9: co naprawdę rysuje obraz 3D (do dziennika) – bufor, jego ważność i rozmiar tekstury."""
        fm = render_scale["fm"]
        if fm is None:
            print("EKRAN: bufor obrazu 3D – brak (rysowanie prosto do okna)", flush=True)
            return
        b, tex = fm.buffers[0], fm.quad.getShaderInput("scene").getTexture()
        cams = [dr.getCamera().getName() for dr in app.win.getDisplayRegions() if not dr.getCamera().isEmpty()]
        print(f"EKRAN: bufor obrazu 3D {b.getXSize()}x{b.getYSize()} ważny={b.isValid()} aktywny={b.isActive()} "
              f"tekstura={tex.getXSize()}x{tex.getYSize()} kamery_okna={cams}", flush=True)

    def display_changed(stage, resolution_only=False):
        if resolution_only and cfg["fullscreen"]:
            # 0.1.0.9: sama zmiana rozdzielczości na pełnym ekranie – okna nie ruszamy (na Windowsie każda zmiana
            # ustawień okna mogła zgubić nowy obraz 3D; w 0.1.0.8 nowa rozdzielczość działała dopiero po restarcie),
            # a nowy bufor robimy klatkę później, gdy okno już nic nie zmienia.
            plan_display([(0.05, apply_render_scale), (0.5, scene_report),
                          (0.5, lambda: display_report(stage, app, window, cfg))])
            return
        apply_display()
        plan_display([(0.3, keep_cursor), (0.5, scene_report), (0.5, lambda: display_report(stage, app, window, cfg))])

    def set_fullscreen(on):
        cfg["fullscreen"] = on
        settings.save(cfg)
        display_changed("pełny ekran" if on else "okno")

    def try_resolution(value):
        """Nowa rozdzielczość na próbę: działa od razu, ale zapisuje się dopiero po potwierdzeniu."""
        if value == cfg["resolution"]:
            trial["value"] = None
        else:
            trial["value"] = value
            trial["until"] = time.monotonic() + RESOLUTION_CONFIRM
        show_trial()
        display_changed("rozdzielczość na próbę", resolution_only=True)

    def end_trial(keep):
        """Potwierdzona rozdzielczość zapisuje się w ustawieniach tego komputera; bez potwierdzenia wracają
        ustawienia fabryczne (obraz w rozdzielczości monitora)."""
        value = trial["value"]
        trial["value"] = None
        show_trial()
        if value is None:
            return
        cfg["resolution"] = value if keep else factory_resolution()
        settings.save(cfg)
        print(f"EKRAN: rozdzielczość {'potwierdzona' if keep else 'niepotwierdzona – fabryczna'}: "
              f"{resolution_label(cfg['resolution'])}", flush=True)
        display_changed("rozdzielczość zapisana" if keep else "rozdzielczość fabryczna", resolution_only=True)
        if game.menu is not None:
            game.menu.refresh()

    # Napis dla próby rozdzielczości, gdy menu jest zamknięte (gracz ogląda obraz w grze).
    trial_text = Text("", parent=camera.ui, y=0.12, origin=(0, 0), scale=1.2, color=color.yellow, enabled=False)
    trial_shown = {"n": None}

    def show_trial():
        """Odliczanie próby rozdzielczości: w menu pytanie z przyciskami, w grze napis u góry."""
        menu = game.menu
        on = trial["value"] is not None
        n = max(1, int(trial["until"] - time.monotonic() + 0.999)) if on else None
        in_menu = menu is not None and menu.enabled
        if trial_text.enabled != (on and not in_menu):
            trial_text.enabled = on and not in_menu
        if menu is not None:
            menu.show_confirm(n)
        if n != trial_shown["n"]:
            trial_shown["n"] = n
            if on:
                trial_text.text = (f"Rozdzielczość {resolution_label(trial['value'])} na próbę.\n"
                                   f"Potwierdź w menu (Esc), inaczej za {n} s wrócą ustawienia fabryczne.")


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
            # 0.1.0.3: to samo w oknie Ursiny – ono wysyła WSZYSTKIE swoje ustawienia przy każdej zmianie rozmiaru
            # i trybu, także stary „kursor widoczny”. Bez tego po zmianie pełnego ekranu na środku gry była strzałka.
            window.setCursorHidden(on)
            window.setMouseMode(WindowProperties.M_confined if on else WindowProperties.M_absolute)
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
            self.errors = dziennik.ErrorSeries(FRAME_ERRORS_WINDOW)     # błędy w klatkach (guard)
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
            self.gas_seq = 0               # 0.5.2.0: ile razy nacisnęliśmy P (zielona mgiełka)
            self.gassed = None             # czy w tej rundzie już ją puściliśmy; None = serwer jest starszy i jej nie zna
            self.smoke_ticks = {"sm": -1, "su": -1}   # tick ostatniej przyjętej listy (spóźniony stan nie przywraca chmury)
            self.input_seq = 0             # numer ostatniego wysłanego pakietu "input"
            self.snapshots = []            # [(tick, {id: (x, y, z, a, alive, p)})] – ostatnie stany, najstarszy pierwszy
            self.tick_offset = None        # zegar gry minus czas ticku serwera (wygładzony) – do odtwarzania ruchu
            self.render_tick = None        # którą chwilę serwera (tick z ułamkiem) rysujemy teraz – wysyłane jako "rt"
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
            self.pickups = []              # bronie i beczułki leżące na mapie (Entity, w kolejności GameMap.items)
            self.drops = {}                # broń po zabitych misiach: numer -> Entity
            self.near_pickups = []         # 0.2.1.6: broń na ziemi, którą teraz widać (update_pickups)
            self.next_pickup_check, self.pickup_zoom, self.pickup_turn = 0.0, False, 0.0
            self.drops_tick, self.new_drops = -1, None   # 0.0.6.33: tick ostatniej listy "dr" i lista do pokazania
            self.events_tick, self.new_events = -1, None  # 0.1.0.1: to samo dla zdarzeń ("ev")
            self.state_tick = -1           # 0.2.2.0: najnowszy przyjęty stan (spóźniony nie udaje beczułki)
            self.pending_shots = []        # 0.1.0.1: strzały ze stanów pominiętych w tej klatce (rysowane z najnowszym)
            self.slow = {}                 # 0.1.0.1: numer misia -> (tick, rzadkie pola PLAYER_SLOW z ostatniej pełnej listy)
            self.ammo = {}                 # zapas pocisków (liczony też na bieżąco przy strzałach)
            self.server_ammo = {}          # zapas z ostatniego stanu od serwera
            self.last_fire_any = -10.0     # kiedy ostatnio strzeliliśmy z broni z amunicją
            self.pickup_until = 0.0        # do kiedy widać napis „Masz strzelbę!”
            self.next_send = 0.0
            self.next_hello = 0.0
            self.password_note = None   # 0.3.0.17: serwer czeka na hasło – napis w okienku; None = nie czeka
            self.password_box = None   # okienko (PasswordBox)
            # 0.5.4.0: to samo okienko pyta o hasło VIP. "" = o hasło do gry, "full" = serwer jest pełny, "play" = w czasie gry
            self.vip_box = ""
            self.vip_state = ""        # co serwer mówi o VIP-ie w powitaniu: "ok", "ask" = można nim zostać, "" = nie ma VIP-ów
            self.vip_asked = False     # w czasie gry: czekamy, czy serwer przyjmie hasło VIP
            self.vip_later = False     # gracz woli poczekać na wolne miejsce
            self.console = None        # konsola administratora (GameConsole, 0.3.0.26)
            self.console_at = 0.0
            self.chat = Chat(send)     # wiadomości do wszystkich graczy (0.3.0.27)
            # ten sam klawisz według miejsca na klawiaturze: w niektórych układach „`” leży gdzie indziej albo jest „martwy”
            app.accept("raw-" + CONSOLE_KEY, app.input, [CONSOLE_KEY, True])
            self.fix = 0               # numer ostatniej poprawki pozycji od serwera
            self.lag = None            # opóźnienie do serwera w ms (mierzy serwer)
            self.last_state = 0.0
            self.bears = {}            # id -> Entity
            self.targets = {}          # id -> (x, y, z, a, alive)
            self.seen_shots = {}       # klucz strzału -> czas
            self.players = []
            self.recoil = 0.0
            self.mode = ""
            self.team = None
            self.teamplay = {}         # tryby drużynowe: ostatni wynik drużyn, limit, zwycięzca, flagi (tylko CTF)
            self.round_text = ""       # kto wygrał rundę (w przerwie po rundzie i w czasie głosowania)
            self.frag_limit = 0        # „każdy na każdego”: fragi do wygranej
            self.vote = None           # trwające głosowanie po rundzie (od serwera)
            self.my_vote = None        # (numer głosowania, numer opcji) – nasz głos
            self.next_vote_send = 0.0  # głos wysyłamy co chwilę jeszcze raz (UDP może go zgubić)
            # drużyny (0.1.1.0), gdy serwer pozwala je wybierać
            self.teams, self.teams_at = None, 0.0   # ostatni spis drużyn od serwera i kiedy przyszedł
            self.team_wish = None      # drużyna, o którą prosimy (0/1, -1 = losowo); ponawiana, bo UDP gubi pakiety
            self.wish_until = self.next_wish_send = 0.0
            self.changing_team = False # sami zmieniamy drużynę: miś czeka na odrodzenie w nowej bazie
            self.team_note, self.team_note_until = "", 0.0   # napis, gdy to serwer przeniósł nas do innej drużyny
            self.picker = None         # okienko wyboru drużyny (TeamPicker)
            self.flags = {}            # powstaną, gdy serwer przyśle mapę
            self.bases = []
            self.hives = []            # ule na mapie (Entity, w kolejności GameMap.hives)
            self.bomb = None           # model bomby (powstaje przy pierwszym użyciu)
            self.bomb_state = ""       # ostatni stan bomby (dźwięki i wybuch tylko przy zmianie)
            self.next_beep = 0.0       # tykanie: kiedy następne „pik”
            self.count_shown = 0       # odliczanie przed rundą: ostatnia sekunda, przy której było „pik”
            self.using = False         # trzymamy E i podkładamy albo rozbrajamy bombę
            self.died_at = -100.0      # tryby rundowe: kiedy odpadliśmy (potem kamera przechodzi do kolegi)
            self.watch = None          # numer misia, którego oglądamy
            self.watch_a = None        # wygładzony kierunek patrzenia kamery za nim
            self.view = 0.0, 0.0, 0.0, 0.0, 0.0   # kamera w tej klatce: x, y, wysokość, kąt, pochylenie
            self.world = None
            self.bees = None           # pszczółki przy plastrach miodu (po wczytaniu mapy)
            self.menu = None
            self.banned = False        # serwer nie wpuszcza nas z tym nickiem
            self.idle_kicked = ""      # serwer wyrzucił nas za bezczynność: tekst do pokazania; "" = gramy
            self.ready_map = None      # mapa serwera, którą już mamy (ze schowka albo pobraną)
            self.map_sha = ""          # jej skrót – wysyłany w "hello"; serwer wpuści nas tylko z właściwą mapą
            self.download = None       # MapDownload, gdy właśnie pobieramy mapę od serwera
            self.download_seen = 0.0   # kiedy serwer ostatnio przysłał kawałek mapy
            self.download_done = None  # (nazwa mapy, czas) – pełny pasek widać jeszcze chwilę po pobraniu
            self.bad_packets = 0       # ile złych pakietów od serwera pominęliśmy
            self.next_finder = 0.0     # kiedy znowu przeczytać beacony serwerów
            self.card_note = ""        # co karta ma napisać, gdy pokaże się po zamknięciu ustawień
            self.card = None           # karta wyboru serwera (ServerCard)
            self.picked = False        # serwer z karty jeszcze nas nie wpuścił: gdy zamilknie, wracamy do karty
            self.heard = clock()       # kiedy ostatnio przyszło coś od serwera

        # --- odbiór stanu ---
        def poll_network(self):
            states = []                                # stany z tej klatki: pełne przetworzenie tylko ostatniego
            for data, addr in received(sock, 65536):       # 0.3.0.13: z limitem – zalew pakietów nie zatrzyma obrazu
                if not from_server(addr):
                    continue                           # pakiet nie od naszego serwera – pomijamy
                self.heard = clock()
                msg = decode(data)
                if not msg:
                    continue
                if msg.get("t") == "state":
                    states.append(msg)
                    continue
                try:
                    self.handle_message(msg)
                except BAD_PACKET_ERRORS as exc:
                    # zły pakiet (np. serwer z innej wersji): pomijamy tylko jego, gra działa dalej
                    self.bad_packets += 1
                    if self.bad_packets <= 5 or self.bad_packets % 100 == 0:
                        print(f"Pominięto zły pakiet od serwera ({msg.get('t')!r}, razem {self.bad_packets}): "
                              f"{type(exc).__name__}: {exc}", flush=True)
            # Kilka stanów naraz (np. po chwilowym zacięciu): z wcześniejszych bierzemy tylko pozycje misiów
            # do płynnego odtwarzania ruchu, a resztę (strzały, napisy, przedmioty) – z najnowszego.
            for i, msg in enumerate(states if host else []):     # bez serwera (właśnie nas odrzucił) stany są nieważne
                try:
                    if i < len(states) - 1:
                        self.record_snapshot(msg)
                    else:
                        self.handle_message(msg)
                except BAD_PACKET_ERRORS as exc:
                    self.bad_packets += 1
                    if self.bad_packets <= 5 or self.bad_packets % 100 == 0:
                        print(f"Pominięto zły pakiet od serwera ('state', razem {self.bad_packets}): "
                              f"{type(exc).__name__}: {exc}", flush=True)

        def handle_message(self, msg):
            """Jedna wiadomość od serwera. Zła wiadomość rzuca wyjątek z BAD_PACKET_ERRORS."""
            t = msg.get("t")
            if t == "welcome":
                if msg.get("map") != self.map_sha or self.ready_map is None:
                    return                         # powitanie do innej mapy (serwer właśnie się zmienił)
                my_id = clean_id(msg["id"])
                if self.vip_box == "full":             # zwolniło się miejsce albo hasło VIP było dobre
                    self.close_password()
                link["name"] = settings.clean_server_name(msg.get("srv") or "")
                if self.world is None:
                    self.load_map(self.ready_map)
                self.my_id = my_id
                if ask_name["later"]:
                    ask_name["later"] = False
                    start_playing()
                self.last_state = clock()
                self.banned = self.picked = False
                if link["password"]:
                    save_password("passwords", link["password"])
                self.take_vip(msg)
            elif t == "token":
                token = str(msg.get("k") or "")[:64]
                if token != link["token"]:
                    link["token"] = token
                    self.next_hello = 0.0          # od razu przedstawiamy się jeszcze raz, już ze znacznikiem
            elif t == "ping":
                send({"t": "pong", "n": _int(msg["n"])})
                lag = _int(msg.get("ms", -1))
                self.lag = lag if lag >= 0 else None
            elif t == "pos":
                self.take_fix(msg)
            elif t == "reject" and msg.get("pw"):
                self.ask_password(msg)
            elif t == "reject" and msg.get("full") and msg.get("vip"):
                self.vip_offered(msg)
            elif t == "reject" and msg.get("full"):
                self.next_hello = clock() + 3.0
                set_text(status_text, clean_text(msg.get("why") or "Serwer jest pełny.", 120))
            elif t == "reject" and msg.get("ipban"):
                # zablokowany adres IP: zmiana nazwy nic nie da – można tylko wybrać inny serwer
                self.leave_server(clean_text(msg.get("why") or "Ten komputer ma zakaz gry na tym serwerze!", 120))
            elif t == "reject" and msg.get("ban"):
                # zablokowany nick: wylatujemy z gry, dopóki miś nie dostanie innej nazwy
                if self.world is not None:
                    self.reset_world("")
                ban_text.text = clean_text(msg.get("why") or "Zmień nazwę użytkownika!", 120)
                if not self.banned:
                    self.banned = True
                    self.open_menu()               # od razu pole „Nazwa misia” z napisem
                set_text(status_text, "Naciśnij Esc i wpisz inną nazwę misia.")
            elif t == "reject" and msg.get("idle"):
                # za długo bez ruchu: wylatujemy z gry, ale nie na stałe – kliknięcie łączy od nowa
                if self.world is not None or self.my_id is not None:
                    self.reset_world("")
                self.idle_kicked = clean_text(msg.get("why") or "", 120) or "Twój miś za długo stał bez ruchu."
                look.capture(False)                # kursor wolny: gracz kliknie, gdy wróci
                set_text(status_text, "Wyrzucono z gry za bezczynność.")
            elif t == "reject" and msg.get("kick"):
                # komenda kick: wracamy do wyboru serwera; gracz może wejść od nowa
                self.leave_server(clean_text(msg.get("why") or "Administrator wyrzucił Cię z gry.", 120))
            elif t == "reject":
                self.leave_server(rejected_version(msg.get("why"))
                                  or "Serwer odrzucił połączenie: " + clean_text(msg.get("why") or "?", 90))
            elif t == "restart":
                follow_port(_int(msg.get("port", port), 1, 65535))
                if self.world is not None:
                    self.reset_world("Serwer uruchamia się ponownie z nowymi ustawieniami...")
            elif t == "map":
                self.map_offered(msg)
            elif t == "mapcz":
                self.map_chunk(msg)
            elif t == "teams":
                self.take_teams(clean_teams(msg))
            elif t == "state":
                self.apply_state(msg)
            elif t == "chat" and "n" in msg:
                self.chat.answered(_int(msg["n"]), bool(msg.get("ok")))
            elif t == "chat" and self.my_id is not None:
                team = _team(msg.get("tm"))
                self.chat.receive(_int(msg["id"]), clean_text(msg["who"], settings.NAME_LIMIT + len(settings.VIP_TAG)),
                                  None if team is None else TEAM_TAG_COLORS[team], chat_text(msg["x"]))

        # --- wiadomości do graczy (0.3.0.27) ---
        def open_chat(self):
            """Mysz dalej obraca misia, ale klawisze piszą, więc miś stoi i nie strzela."""
            if host and self.my_id is not None and self.world is not None and look.captured and not self.menu_open() \
                    and not self.password_open() and not self.choosing():
                self.chat.open()

        # --- hasło serwera (0.3.0.17) ---
        def ask_password(self, msg):
            """Serwer ma hasło: przestajemy pukać, dopóki gracz go nie wpisze."""
            self.close_console()
            self.chat.close()
            why = msg["pw"]
            self.vip_box = ""
            self.password_note = {
                "wrong": "To nie jest dobre hasło. Spróbuj jeszcze raz.",
                "wait": f"Za dużo złych haseł. Poczekaj {_int(msg.get('s', 30), 0, 3600)} s i spróbuj jeszcze raz.",
            }.get(why, "Ten serwer wymaga hasła.")
            set_text(status_text, "Serwer czeka na hasło.")
            if self.password_box is None:
                self.password_box = PasswordBox(self)
            self.password_box.show(self.password_note)
            look.capture(False)

        # --- hasło VIP (0.5.4.0) ---
        def show_vip_box(self, kind, note, title="Hasło VIP"):
            self.close_console()
            self.chat.close()
            self.vip_box, self.password_note = kind, note
            if self.password_box is None:
                self.password_box = PasswordBox(self)
            self.password_box.show(note, title)
            look.capture(False)

        def vip_problem(self, msg):
            """Napis o złym haśle VIP; złe gra zapomina. "" = to nie pomyłka, serwer dopiero o nie pyta."""
            why = msg["vip"]
            if why not in ("wrong", "wait"):
                return ""
            use_vip("")
            if why == "wait":
                return f"Za dużo złych haseł VIP. Poczekaj {_int(msg.get('s', 30), 0, 3600)} s i spróbuj jeszcze raz."
            if cfg["vip_passwords"].get(server_key()):       # zapamiętane, więc kiedyś było dobre
                save_password("vip_passwords", "")
                return "Administrator zmienił hasło VIP. Wpisz nowe."
            return "To nie jest dobre hasło VIP. Spróbuj jeszcze raz."

        def vip_offered(self, msg):
            """Nie ma miejsca, ale z hasłem VIP można wejść. Gra dalej pyta serwer, więc gdy miejsce się zwolni, wejdzie sama."""
            self.next_hello = clock() + 3.0
            if msg["vip"] != "ask" and not link["vip_key"]:
                return                                 # ta sama odmowa drugi raz
            problem = self.vip_problem(msg)
            why = clean_text(msg.get("why") or "Serwer jest pełny.", 120)
            set_text(status_text, why)
            if problem or not (self.vip_later or self.password_open()):
                note = "Wpisz hasło VIP, aby wejść na serwer."
                self.show_vip_box("full", problem or (why + "\n" + note if msg.get("home") else note),
                                  "Wejście VIP" if msg.get("home") else "Serwer zapchany")

        def take_vip(self, msg):
            """Pole "vip" z powitania: czy jesteśmy VIP-em."""
            state = msg.get("vip")
            if state == "ok":
                self.vip_state, self.vip_asked = "ok", False
                if link["vip"]:
                    save_password("vip_passwords", link["vip"])
            elif state == "ask":
                if not link["vip_key"]:                # inaczej to spóźnione powitanie sprzed podania hasła
                    self.vip_state = "ask"
            elif state in ("wrong", "wait"):
                self.vip_state = "ask"
                if link["vip_key"]:
                    # hasło wpisane teraz albo zapamiętane, które administrator zmienił: gramy bez VIP, ale można je podać
                    problem, self.vip_asked = self.vip_problem(msg), False
                    self.show_vip_box("play", problem)
            else:
                self.vip_state, self.vip_asked = "", False

        def become_vip(self):
            """Menu Esc: wpisanie hasła VIP w czasie gry, żeby nikt nie zajął naszego miejsca."""
            self.close_menu()
            if not self.menu_open() and self.my_id is not None and self.vip_state == "ask":
                self.show_vip_box("play", "VIP wejdzie na pełny serwer i nie straci miejsca.")

        def wait_for_seat(self):
            """Drugi przycisk okienka VIP: czekanie na wolne miejsce albo powrót do gry."""
            playing = self.vip_box == "play"
            self.vip_later = True
            self.close_password()
            if playing:
                look.capture(True)
            else:
                ask_name["later"] = True

        # --- konsola administratora (0.3.0.26) ---
        def console_open(self):
            return self.console is not None and self.console.enabled

        def toggle_console(self):
            if clock() - self.console_at < 0.1:
                return                             # to samo naciśnięcie, zgłoszone drugi raz (niżej: raw)
            self.console_at = clock()
            if self.console_open():
                self.close_console()
                look.capture(self.world is not None and not self.choosing())
                return
            if not host or self.world is None or self.menu_open() or self.password_open():
                return
            if self.console is None:
                self.console = GameConsole(lambda: (server[0] if server else host, port) if host else None)
            look.capture(False)                    # miś stoi, a klawisze piszą w konsoli
            self.console.open()

        def close_console(self):
            if self.console_open():
                self.console.close()

        def password_open(self):
            return self.password_note is not None

        def enter_password(self, text):
            password = settings.clean_password(text)
            if not password:
                return
            kind = self.vip_box
            (use_vip if kind else use_password)(password)
            self.close_password()
            self.next_hello, self.heard = 0.0, clock()
            if kind == "play":
                self.vip_asked = True
                look.capture(True)
                return
            set_text(status_text, "Sprawdzam hasło VIP..." if kind else "Sprawdzam hasło...")
            ask_name["later"] = True               # pierwsze uruchomienie: o nazwę misia zapytamy po wejściu do gry
            look.capture(True)

        def close_password(self):
            self.password_note, self.vip_box = None, ""
            if self.password_box is not None:
                self.password_box.enabled = False

        def take_fix(self, msg):
            """Serwer uznał, że miś nie mógł dobiec tam, gdzie jest u nas: wracamy na miejsce, które zna serwer."""
            number = _int(msg["n"])
            x, y, z = _num(msg["x"]), _num(msg["y"]), _num(msg["z"])
            if number <= self.fix or _int(msg["sp"]) != self.spawn_id:
                return
            self.fix = number
            self.x, self.y, self.z, self.vz = x, y, z, 0.0

        # --- lista serwerów w sieci ---
        def poll_servers(self, now):
            if finder is None or now < self.next_finder:
                return
            self.next_finder = now + 0.25
            finder.poll(now)

        def other_servers(self):
            return [s for s in (finder.list() if finder else []) if not is_current(s)]

        def connect_to(self, info):
            """Gracz wybrał serwer na karcie: łączymy się z nim od nowa."""
            if is_current(info) and self.my_id is not None:
                self.close_card()
                return
            switch_server(info)
            self.reset_world(f"Łączę z {server_label(info) if 'map' in info else info['name'] or server_key()}...")
            self.banned = False
            self.idle_kicked = ""
            self.close_password()
            self.vip_later = False
            self.next_hello, self.heard, self.picked = 0.0, clock(), True
            ask_name["later"] = True               # celowanie myszą (i pytanie o nazwę misia) dopiero po wejściu do gry
            self.card.enabled = False
            self.show_hud(True)

        def leave_server(self, note=""):
            """Koniec z tym serwerem (nie odpowiada, nie wpuszcza albo gracz się rozmyślił): wracamy do karty."""
            if self.console is not None:
                self.console.forget()
            switch_server(None)
            self.reset_world("")
            self.banned = self.picked = False
            self.idle_kicked = ""
            self.close_password()
            if self.settings_open():
                set_text(self.menu.hint, note)         # karta pokaże się po zamknięciu ustawień
                self.card_note = note
            else:
                self.open_card(note)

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
                set_text(status_text, clean_text(f"Serwer przysłał zły opis mapy: {exc}", 160))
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
                m = GameMap.from_dict(parse_json(raw.decode("utf-8")))
            except BAD_PACKET_ERRORS as exc:
                set_text(status_text, clean_text(f"Serwer przysłał błędną mapę: {exc}", 160))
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
                destroy_tree(bear)
            for flag in self.flags.values():
                destroy_tree(flag)
            for item in self.bases + self.hives + ([self.bomb] if self.bomb is not None else []):
                destroy_tree(item)
            self.hives, self.bomb, self.bomb_state, self.watch, self.using = [], None, "", None, False
            for item in self.pickups:
                destroy_tree(item)
            self.pickups = []
            for item in self.drops.values():
                destroy_tree(item)
            self.drops = {}
            self.near_pickups, self.next_pickup_check = [], 0.0
            self.drops_tick, self.new_drops = -1, None
            self.events_tick, self.new_events = -1, None
            self.state_tick = -1
            self.slow = {}
            self.pending_shots = []
            self.owned, self.weapon, self.ammo, self.server_ammo = set(), WEAPON_PISTOL, {}, {}
            self.rockets = {}
            honey_blast.clear()
            smokes.clear()
            self.gassed, self.smoke_ticks = None, {"sm": -1, "su": -1}
            effects.clear()                # 0.0.6.26: kulki i kawałki poprzedniej mapy / serwera znikają od razu
            self.seen_shots = {}           # nowy serwer liczy strzały od nowa
            if self.bees is not None:
                self.bees.destroy()
            if self.world is not None:
                destroy_tree(self.world)
            self.bears, self.targets, self.flags, self.bases = {}, {}, {}, []
            self.snapshots, self.tick_offset, self.render_tick = [], None, None
            self.world = self.bees = None
            self.players, self.teamplay, self.mode, self.team = [], {}, "", None
            self.round_text, self.vote, self.frag_limit = "", None, 0
            self.teams = self.team_wish = None
            self.changing_team, self.team_note_until = False, 0.0
            vote_text.enabled = vote_bg.enabled = False
            self.my_id, self.alive, self.spawn_id = None, False, -1
            self.vip_state, self.vip_asked = "", False
            if self.vip_box == "play":
                self.close_password()
            self.fix, self.lag = 0, None
            self.download = None       # mapa zostaje w pamięci: jeśli serwer ma tę samą, wejdziemy od razu
            set_text(feed_text, "")        # zdarzenia poprzedniej gry
            self.chat.reset()
            self.next_hello = clock() + 1.0
            self.last_state = 0.0
            set_text(status_text, text)

        def load_map(self, m):
            """Buduje świat z mapy serwera (GameMap ze schowka albo świeżo pobranej)."""
            self.map = m
            self.world = build_world(m)
            map_intro.start()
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
            # i przy ulach – tylko z tych otworów, przed którymi jest wolne miejsce (0.5.0.3)
            hives = [[(x + hx, y + hy, nx, ny, z, min(m.ceiling_height(x + nx, y + ny, z, 0.0), z + 3.0), high)
                      for hx, hy, high, nx, ny in HOLES if not m.solid_at(x + nx, y + ny, z + 1.0)] for x, y, z, _ in m.hives]
            self.bees = Bees(homes, lambda x, y, z: not m.solid_at(x, y, z), m.floor_at, m.wall_top(), hives) \
                if homes or any(hives) else None
            self.pickups = [make_pickup(x, y, z, kind) for x, y, z, kind in m.items]
            self.next_pickup_check = 0.0
            if len(m.flag_bases) == 2:
                self.flags = {0: make_flag(0), 1: make_flag(1)}
                self.bases = [make_base(0, m), make_base(1, m)]
            self.hives = [make_hive_at(hive) for hive in m.hives]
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
            fresh = self.newer(msg["tick"], self.state_tick)
            if fresh:
                self.state_tick = msg["tick"]
            self.merge_players(msg)
            self.add_snapshot(msg)
            if (self.round_text and not msg["rw"]) or (self.mode and self.mode != msg["m"]):
                map_intro.start()                      # następny mecz na tej samej mapie albo zmiana trybu
            self.round_text, self.frag_limit, self.vote = msg["rw"], msg["flim"], msg["vote"]
            self.players = msg["p"]
            self.mode = msg["m"]
            is_ctf = self.mode == MODE_CTF
            self.teamplay = msg["tp"]
            for b in self.bases:
                show(is_ctf, b)
            self.take_round()
            for item, up in zip(self.pickups, msg["it"]):
                if item.lying != up:
                    item.lying = up
                    self.next_pickup_check = 0.0
            self.take_smokes(msg)
            self.take_drops(msg)
            if self.new_drops is not None:     # brak nowej listy = leżące bronie bez zmian
                seen_drops = set()
                for did, x, y, z, weapon in self.new_drops:
                    seen_drops.add(did)
                    if did not in self.drops:
                        kind = next(ch for ch, w in ITEM_WEAPONS.items() if w == weapon)
                        self.drops[did] = make_pickup(x, y, z, kind, dropped=True)
                        self.next_pickup_check = 0.0
                for did in list(self.drops):
                    if did not in seen_drops:
                        item = self.drops.pop(did)
                        if item in self.near_pickups:
                            self.near_pickups.remove(item)
                        destroy_tree(item)
                self.new_drops = None
            present = set()
            for pl in self.players:
                pid = pl["id"]
                present.add(pid)
                if pid == self.my_id:
                    self.apply_own(pl, fresh)
                    continue
                team = pl.get("tm") if self.teamplay else None
                if pid in self.bears and self.bears[pid].team != team:
                    destroy_tree(self.bears.pop(pid))     # zmiana trybu/drużyny: nowy kolor futra
                if pid not in self.bears:
                    bear = make_bear(pid, pl["n"], team)
                    bear.position = map_to_world(pl["x"], pl["y"], pl.get("z", 0))
                    bear.seen = False
                    self.bears[pid] = bear
                bear = self.bears[pid]
                if bear.nick != pl["n"]:              # zmiana nazwy w menu Esc albo numer od serwera
                    bear.nick = pl["n"]
                    bear.tag.text = pl["n"]           # tylko przy zmianie: budowanie napisu kosztuje
                bear.seen = bear.seen or pl["al"]     # kto czeka na następną rundę, tego nie ma na mapie
                self.targets[pid] = (pl["x"], pl["y"], pl.get("z", 0.0), pl["a"], pl["al"], pl.get("p", 0.0))
                show_bear_weapon(bear, pl["w"])
            for pid in list(self.bears):
                if pid not in present:
                    destroy_tree(self.bears.pop(pid))
                    self.targets.pop(pid, None)
            self.take_events(msg)
            if self.new_events is not None:            # brak nowej listy = zdarzenia bez zmian
                set_text(feed_text, "\n".join(self.new_events))
                self.new_events = None
            shots, self.pending_shots = self.pending_shots + msg["sh"], []
            for sh in shots:
                # 0.0.6.26: strzał rozpoznajemy po numerze od serwera (ten sam strzał przychodzi w 3 stanach, do 0.1.0.0 – w ok. 9);
                # wcześniej po miejscu i kierunku – drugi taki sam strzał stojącego misia nie był rysowany
                key = (sh["o"], sh["n"])
                if key in self.seen_shots:
                    continue
                self.seen_shots[key] = clock()
                self.draw_tracer(sh)

        def record_snapshot(self, msg):
            """Stan, z którego bierzemy tylko pozycje misiów (nowszy przyszedł w tej samej klatce)."""
            if self.world is None:
                return
            msg = clean_state(msg)
            if msg["ms"] and not self.map_sha.startswith(msg["ms"]):
                return
            self.merge_players(msg)
            self.add_snapshot(msg)
            self.take_drops(msg)
            self.take_events(msg)
            # 0.1.0.1: strzał jest tylko w 3 kolejnych stanach – przy kilku stanach w jednej klatce nie może przepaść
            self.pending_shots.extend(msg["sh"])
            del self.pending_shots[:-200]

        def newer(self, tick, last):
            """Czy stan z tego ticku jest nowszy od ostatnio przyjętego (albo serwer zaczął liczyć od nowa)."""
            return tick >= last or tick < last - 2 * TICK_RATE

        def merge_players(self, msg):
            """0.1.0.1: rzadkie pola misiów (nick, wynik, bronie, amunicja) przychodzą tylko po zmianie i co 0,5 s.
            Pełną listę zapamiętujemy, krótkiej dokładamy pola z pamięci. Miś, którego pełnej listy jeszcze nie
            było (np. zaraz po wejściu na serwer), czeka – najwyżej 0,5 s."""
            tick, out = msg["tick"], []
            for pl in msg["p"]:
                pid = pl["id"]
                if pl.pop("full"):
                    known = self.slow.get(pid)
                    if known is None or self.newer(tick, known[0]):
                        self.slow[pid] = (tick, {f: pl[f] for f in PLAYER_SLOW if f in pl})   # "b" (bot) gra pomija
                    else:                             # spóźniona pełna lista – rzadkie pola z nowszej
                        pl.update(known[1])
                else:
                    known = self.slow.get(pid)
                    if known is None:
                        continue
                    pl.update(known[1])
                out.append(pl)
            if len(self.slow) > 64:                   # misie, które wyszły
                ids = {pl["id"] for pl in out}
                self.slow = {pid: v for pid, v in self.slow.items() if pid in ids}
            msg["p"] = out

        def update_pickups(self, dt, now):
            """Broń na ziemi (0.2.1.6): pokazuje i obraca tylko tę w pobliżu gracza – na dużej mapie leży jej nawet 86 sztuk."""
            if now >= self.next_pickup_check or self.zoomed != self.pickup_zoom:
                self.next_pickup_check, self.pickup_zoom = now + PICKUP_CHECK, self.zoomed
                reach = PICKUP_RANGE * (SNIPER_ZOOM if self.zoomed else 1.0)
                self.near_pickups = []
                for item in (*self.pickups, *self.drops.values()):
                    # widoczna broń znika kratkę dalej, żeby na samej granicy nie migała
                    far = math.hypot(item.spot[0] - self.view[0], item.spot[1] - self.view[1]) > reach + (1.0 if item.enabled else 0.0)
                    if show(item.lying and not far, item) and item.spin:
                        self.near_pickups.append(item)
            self.pickup_turn = (self.pickup_turn + dt * 70) % 360
            turn, y = self.pickup_turn * Entity.rotation_directions[0], 0.35 + 0.06 * math.sin(now * 2.5)
            for item in self.near_pickups:             # wprost przez Pandę: właściwości Ursiny są kilka razy wolniejsze
                item.spin.setPosHpr(0, y, 0, turn, 0, 0)

        def take_events(self, msg):
            """Zdarzenia z tego stanu, jeśli są nowsze od ostatnich (jak take_drops)."""
            if msg["ev"] is not None and self.newer(msg["tick"], self.events_tick):
                self.events_tick, self.new_events = msg["tick"], msg["ev"]

        def take_drops(self, msg):
            """Zapamiętuje listę broni po zabitych misiach z tego stanu, jeśli jest nowsza od ostatniej (0.0.6.33:
            serwer wysyła ją tylko po zmianie, więc nie może zginąć w stanie pominiętym w tej samej klatce)."""
            tick = msg["tick"]
            if msg["dr"] is not None and (tick >= self.drops_tick or tick < self.drops_tick - 2 * TICK_RATE):
                self.drops_tick, self.new_drops = tick, msg["dr"]

        def take_smokes(self, msg):
            """Zielone mgiełki (0.5.2.0). Zgubione albo pominięte listy nie szkodzą: serwer powtarza je po zmianie i co 0,5 s."""
            for name in ("sm", "su"):
                if msg[name] is None or not self.newer(msg["tick"], self.smoke_ticks[name]):
                    continue
                self.smoke_ticks[name] = msg["tick"]
                if name == "su":
                    self.gassed = self.my_id in msg["su"]
                    continue
                for sid, owner, x, y, z, age in smokes.take(msg["sm"], self.map):
                    if owner == self.my_id:
                        self.pickup_msg, self.pickup_until = "Prrrt! Uciekaj w zielonej mgiełce!", clock() + 2.5
                    sounds.play(f"bak{sid % 3 + 1}", 0.9, where=map_to_world(x, y, z + SMOKE_MIDDLE), listener=camera.world_position)

        def pass_gas(self):
            """Klawisz P: prośba do serwera o zieloną mgiełkę (raz na rundę)."""
            if self.my_id is None or not self.alive or not self.can_shoot():
                return
            if self.gassed is False:
                self.gas_seq += 1
            else:
                self.pickup_msg = ("Bąk może być tylko jeden na rundę!" if self.gassed else
                                   "Ten serwer jest starszy i nie zna zielonej mgiełki.")
                self.pickup_until = clock() + 2.5

        def add_snapshot(self, msg):
            """Zapamiętuje pozycje misiów z tego stanu i dopasowuje zegar odtwarzania do zegara serwera."""
            tick = msg["tick"]
            now = clock()
            if self.snapshots and tick <= self.snapshots[-1][0]:
                if tick > self.snapshots[-1][0] - 2 * TICK_RATE:
                    return                            # spóźniony albo podwójny pakiet – mamy już nowszy
                self.snapshots, self.tick_offset = [], None    # serwer zaczął liczyć od nowa
            # Zegar serwera: tick / TICK_RATE. Pakiet, który szedł najkrócej, mówi najwięcej – w dół
            # dochodzimy szybko, w górę bardzo powoli (pojedynczy spóźniony pakiet prawie nic nie zmienia).
            offset = now - tick / TICK_RATE
            if self.tick_offset is None or abs(offset - self.tick_offset) > 1.0:
                self.tick_offset = offset
            elif offset < self.tick_offset:
                self.tick_offset += (offset - self.tick_offset) * 0.2
            else:
                self.tick_offset += (offset - self.tick_offset) * 0.01
            self.snapshots.append((tick, {pl["id"]: (pl["x"], pl["y"], pl.get("z", 0.0), pl["a"], pl["al"], pl.get("p", 0.0))
                                          for pl in msg["p"]}))
            del self.snapshots[:-SNAPSHOTS_KEPT]

        def sample_bears(self, now):
            """Położenie innych misiów w chwili render_tick: między dwoma stanami serwera.
            Zwraca {id: (x, y, z, a, alive, p)} albo None (brak stanów – wtedy jak dawniej, ostatni stan)."""
            if not self.snapshots or self.tick_offset is None:
                self.render_tick = None
                return None
            newest = self.snapshots[-1][0]
            rt = (now - self.tick_offset) * TICK_RATE - INTERP_TICKS
            rt = max(self.snapshots[0][0], min(rt, newest + EXTRAPOLATE_TICKS))
            self.render_tick = rt
            older = newer = None
            for snap in reversed(self.snapshots):
                if snap[0] <= rt:
                    older = snap
                    break
                newer = snap
            if older is None:
                older = newer
            if newer is None:                        # stan się spóźnia: krótko dalej tym samym ruchem
                if len(self.snapshots) >= 2:
                    older, newer = self.snapshots[-2], self.snapshots[-1]
                else:
                    newer = older
            span = newer[0] - older[0]
            k = (rt - older[0]) / span if span > 0 else 0.0
            out = {}
            for pid, b in newer[1].items():
                a = older[1].get(pid)
                if a is None or not (a[4] and b[4]) or math.hypot(b[0] - a[0], b[1] - a[1]) > 2.0 + 0.3 * span:
                    out[pid] = b if k >= 0.5 or a is None else a   # nowy miś, śmierć/odrodzenie – bez przesuwania
                    continue
                da = (b[3] - a[3] + math.pi) % (2 * math.pi) - math.pi   # obrót najkrótszą drogą
                out[pid] = (a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k,
                            a[3] + da * min(k, 1.0), b[4], a[5] + (b[5] - a[5]) * min(k, 1.0))
            return out

        def apply_own(self, pl, fresh=True):
            """Własny miś ze stanu gry. fresh=False – stan przyszedł spóźniony, po nowszym."""
            same_life = pl["sp"] == self.spawn_id and self.alive and pl["al"]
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
            elif same_life and fresh and pl["hp"] > self.hp:      # beczułka
                self.pickup_until = now + 2.0
                self.pickup_msg = f"Miodek: +{pl['hp'] - self.hp} HP (masz {pl['hp']})"
                sounds.play("podniesienie", 0.7)
            self.hp = pl["hp"]
            if self.alive and not pl["al"]:
                self.respawn_total = max(pl.get("rs", RESPAWN_TIME), 0.1)   # pełna długość paska
                self.died_at = now
            self.alive = pl["al"]
            self.respawn_left = pl.get("rs", 0.0) if not self.alive and self.can_return() else 0.0
            team = pl.get("tm") if self.teamplay else None
            if team != self.team:
                if team is not None and self.team is not None and not self.changing_team:
                    self.team_note = f"Wyrównanie drużyn – grasz teraz w drużynie {TEAM_NAMES[team]}!"
                    self.team_note_until = now + 6.0
                self.team = team
            if self.alive and self.team_wish is None:
                self.changing_team = False

        # --- tryby rundowe ---
        def round(self):
            """Stan krótkiej rundy (clean_round) albo None w trybach z odradzaniem."""
            return self.teamplay.get("r") if self.mode in ROUND_MODES else None

        def can_return(self):
            """Czy zabity miś wraca sam po chwili (w trybach rundowych – dopiero w następnej rundzie)."""
            r = self.round()
            return r is None or r["s"] == "wait"

        def can_shoot(self):
            r = self.round()
            return r is None or r["s"] == "play"

        def take_round(self):
            """Zmiana stanu bomby: dźwięki, wybuch, nowa runda."""
            r, bomb = self.round(), self.teamplay.get("b")
            state = bomb["st"] if bomb and r else ""
            if state != self.bomb_state:
                old, self.bomb_state = self.bomb_state, state
                if state == "planted":
                    self.next_beep = 0.0
                elif state == "defused" and old == "planted":
                    sounds.play("rozbrojona", 0.9)
                elif state == "boom" and old == "planted":
                    hives = self.map.hives
                    spot = hives[bomb["h"]][:3] if 0 <= bomb["h"] < len(hives) else (bomb["x"], bomb["y"], bomb["z"])
                    honey_blast.burst(self.map, *spot, hives[bomb["h"]][3] if 0 <= bomb["h"] < len(hives) else "1")
                if state != "boom":
                    honey_blast.leave()
                if self.mode == MODE_BOMB:
                    for i, hive in enumerate(self.hives):  # ul, przy którym wybuchła bomba, znika do następnej rundy
                        show(not (state == "boom" and bomb["h"] == i), hive.body)
                    if self.bees is not None:
                        self.bees.off = bomb["h"] if state == "boom" else -1

        def hive_name(self, i):
            return HIVES[self.map.hives[i][3]] if 0 <= i < len(self.map.hives) else "?"

        def work_kind(self):
            """Co można teraz zrobić klawiszem E: "plant" (podłożyć), "defuse" (rozbroić) albo None."""
            r, bomb = self.round(), self.teamplay.get("b")
            if self.mode != MODE_BOMB or not r or r["s"] != "play" or not bomb or not self.alive:
                return None
            if bomb["st"] == "carried" and bomb["c"] == self.my_id:
                near = any(math.hypot(self.x - x, self.y - y) <= BOMB_REACH and abs(self.z - z) < 1.2 for x, y, z, _ in self.map.hives)
                return "plant" if near else None
            if bomb["st"] == "planted" and self.team != r["at"] and abs(self.z - bomb["z"]) < 1.2 \
                    and math.hypot(self.x - bomb["x"], self.y - bomb["y"]) <= BOMB_REACH:
                return "defuse"
            return None

        def mates(self):
            """Żywi koledzy z drużyny, których można oglądać (numery, po kolei)."""
            return sorted(pl["id"] for pl in self.players if pl["al"] and pl["id"] != self.my_id and pl.get("tm") == self.team
                          and pl["id"] in self.bears)

        def watch_next(self, step):
            mates = self.mates()
            if self.watch in mates and mates:
                self.watch, self.watch_a = mates[(mates.index(self.watch) + step) % len(mates)], None

        def watched_bear(self, now):
            """Miś, za którym leci kamera, albo None (gramy sami, tryb z odradzaniem, nikt z drużyny nie został)."""
            if self.alive or self.round() is None or self.choosing() or self.my_id is None or now - self.died_at < WATCH_DELAY:
                self.watch = None
                return None
            mates = self.mates()
            if self.watch not in mates:
                self.watch, self.watch_a = (mates[0] if mates else None), None
            return self.bears.get(self.watch)

        def watch_camera(self, dt):
            """Kamera za oglądanym misiem: patrzy tam, gdzie on; nie wchodzi w ściany ani w strop."""
            tx, ty, tz, ta = self.watched_at
            if self.watch_a is None:
                self.watch_a = ta
            turn = (ta - self.watch_a + math.pi) % (2 * math.pi) - math.pi
            self.watch_a += turn * min(1.0, dt * 6)
            back, up = self.watch_a + math.pi, tz + EYE_HEIGHT
            room = self.map.trace_shot(tx, ty, up, back, math.atan2(WATCH_UP - EYE_HEIGHT, WATCH_BACK), WATCH_BACK + 0.4) - 0.4
            k = max(0.0, min(1.0, room / WATCH_BACK))
            return (tx + math.cos(back) * WATCH_BACK * k, ty + math.sin(back) * WATCH_BACK * k,
                    up + (WATCH_UP - EYE_HEIGHT) * k + 0.25 * (1 - k), self.watch_a, -0.16)

        def place_marker(self, row, x, y, z, text, col, near):
            """Napis na ekranie tam, gdzie jest punkt świata; punkt poza ekranem – przy lewym albo prawym brzegu
            (każdy znacznik w swoim wierszu). near – z bliska znacznik na ekranie jest niepotrzebny."""
            marker = markers[row]
            cx, cy, ch, a, p = self.view
            dx, dy, dz = x - cx, y - cy, z - ch
            depth = (dx * math.cos(a) + dy * math.sin(a)) * math.cos(p) + dz * math.sin(p)
            right = dx * math.sin(a) - dy * math.cos(a)
            up = -(dx * math.cos(a) + dy * math.sin(a)) * math.sin(p) + dz * math.cos(p)
            half = window.aspect_ratio / 2
            k = half / math.tan(math.radians(camera.fov) / 2)
            edge = half - 0.09
            if depth > 0.1 and abs(right / depth * k) < edge:
                sx, sy = right / depth * k, max(-0.2, min(0.28, up / depth * k))
                if near:
                    show(False, marker)
                    return
            else:
                sx, sy = math.copysign(edge, right), 0.09 - 0.05 * row
                text = text + " »" if right > 0 else "« " + text
            show(True, marker)
            set_text(marker, text)
            marker.color = col
            marker.position = (sx, sy)

        def update_bomb(self, now):
            """Model bomby, tykanie i znaczniki uli."""
            r, bomb = self.round(), self.teamplay.get("b")
            shown = self.mode == MODE_BOMB and r is not None and not self.menu_open() and self.vote is None
            spots = []
            if shown:
                alight = bomb["h"] if bomb and bomb["st"] == "planted" else -1
                for i, (x, y, z, kind) in enumerate(self.map.hives):
                    far = math.hypot(x - self.view[0], y - self.view[1])
                    gone = bomb is not None and bomb["st"] == "boom" and bomb["h"] == i
                    show(2.0 < far < HIVE_NEAR and not gone, self.hives[i].letter)     # tuż przy ulu litera zasłaniałaby widok
                    if alight in (-1, i) and not gone:
                        spots.append((x, y, z + 2.3, HIVES[kind], color.rgb32(255, 90, 60) if alight == i else color.rgb32(255, 225, 90)))
                if bomb and bomb["st"] == "dropped" and self.team == r["at"]:
                    spots.append((bomb["x"], bomb["y"], bomb["z"] + 0.8, "BOMBA", color.rgb32(255, 150, 60)))
            else:
                for hive in self.hives:
                    show(False, hive.letter)
            for row, spot in enumerate((spots + [None] * len(markers))[:len(markers)]):
                if spot is None:
                    show(False, markers[row])
                else:
                    x, y, z, text, col = spot
                    far = math.hypot(x - self.view[0], y - self.view[1])
                    self.place_marker(row, x, y, z, f"{text}  {round(far)}", col, far < HIVE_NEAR and text != "BOMBA")
            visible = bomb is not None and self.mode == MODE_BOMB and bomb["st"] in ("carried", "dropped", "planted", "defused") \
                and not (bomb["st"] == "carried" and bomb["c"] == self.my_id)
            if visible and self.bomb is None:
                self.bomb = make_bomb(scene)
            if self.bomb is None:
                return
            show(visible, self.bomb)
            if not visible:
                return
            carrier = self.bears.get(bomb["c"]) if bomb["st"] == "carried" else None
            if carrier is not None:                    # na plecach misia
                a = math.radians(carrier.rotation_y)
                self.bomb.position = carrier.position + Vec3(-math.sin(a) * 0.36, 0.62, -math.cos(a) * 0.36)
            else:
                self.bomb.position = map_to_world(bomb["x"], bomb["y"], self.map.floor_at(bomb["x"], bomb["y"], bomb["z"]))
            left = r["t"] if r else 0.0
            period = 0.18 if left < 5 else 0.45 if left < 12 else 1.0
            if bomb["st"] == "planted" and r["s"] == "play" and now >= self.next_beep:
                self.next_beep = now + period
                sounds.play("pik", 0.7, where=self.bomb.world_position, listener=camera.world_position, hear_range=45.0, quietest=0.25)
            show(bomb["st"] != "defused" and (bomb["st"] != "planted" or self.next_beep - now > period / 2), self.bomb.lamp)

        def round_hud(self, now):
            """Napisy trybów rundowych: czas i ile misiów zostało (u góry), co robić (na dole)."""
            r, bomb, names = self.round(), self.teamplay.get("b"), {pl["id"]: pl["n"] for pl in self.players}
            left = math.ceil(r["t"])
            clock_text = f"{left // 60}:{left % 60:02d}"
            planted = bomb is not None and bomb["st"] == "planted"
            if r["s"] == "wait":
                set_text(flag_text, "Czekamy na przeciwników – runda zacznie się sama")
            elif r["s"] == "play" and planted:
                set_text(flag_text, f"Runda {r['n']}     BOMBA PRZY ULU {self.hive_name(bomb['h'])}: {left} s     Zostało misiów: {r['al'][0]} na {r['al'][1]}")
            else:
                set_text(flag_text, f"Runda {r['n']}     {'Czas ' + clock_text + '     ' if r['s'] == 'play' else ''}Zostało misiów: {r['al'][0]} na {r['al'][1]}")
            text = ""
            if self.watch is not None:
                text = f"Oglądasz: {names.get(self.watch, '?')}     (kliknięcie – następny miś)"
            elif self.alive and bomb is not None and r["s"] in ("start", "play"):
                attack, kind = self.team == r["at"], self.work_kind()
                if kind and not self.using:
                    text = "Trzymaj E, żeby podłożyć bombę" if kind == "plant" else "Trzymaj E, żeby rozbroić bombę"
                elif self.using:
                    text = "Podkładasz bombę – nie puszczaj E!" if kind == "plant" else "Rozbrajasz bombę – nie puszczaj E!"
                elif planted:
                    hive = self.hive_name(bomb["h"])
                    text = f"Pilnujcie bomby przy ulu {hive}, aż wybuchnie!" if attack else f"Biegnij do ula {hive} i rozbrój bombę!"
                elif not attack:
                    text = "Brońcie uli A i B!"
                elif bomb["c"] == self.my_id:
                    text = "Masz bombę! Zanieś ją do ula A albo B"
                elif bomb["st"] == "dropped":
                    text = "Bomba leży na ziemi – podnieś ją!"
                else:
                    text = f"Bombę niesie {names.get(bomb['c'], '?')} – osłaniaj go w drodze do ula"
            set_text(info_text, text)
            working = self.using and bomb is not None
            show(working, work_bar_bg, work_bar)
            if working:
                work_bar.scale_x = 0.4 * bomb["w"].get(self.my_id, 0.0)

        def round_center(self, now):
            """Duży napis na środku: odliczanie, wynik rundy, śmierć. None = nie ma nic do powiedzenia."""
            r = self.round()
            if r["s"] == "start":
                left = math.ceil(r["t"])
                if left != self.count_shown:
                    self.count_shown = left
                    if left <= 3:
                        sounds.play("pik", 0.5)
                role = ""
                if self.mode == MODE_BOMB and r["at"] is not None:
                    role = "Twoja drużyna podkłada bombę!\n" if self.team == r["at"] else "Twoja drużyna broni uli!\n"
                return f"Runda {r['n']}\n{role}Zaczynamy za {left}"
            if r["s"] == "pause":
                if self.bomb_state == "boom" and honey_blast.active:      # wybuch mówi sam za siebie: tylko kto wygrał
                    return f"Rundę wygrywają\nmisie {TEAM_NAMES[r['w']].lower()}!" if r["w"] >= 0 else ""
                return "\n".join(textwrap.wrap(r["x"], 38))
            if self.alive or self.spawn_id < 0 or r["s"] == "wait":
                return None
            if self.changing_team:
                return "Zmieniasz drużynę!\nZagrasz w następnej rundzie"
            if now - self.died_at < WATCH_DELAY:
                return "Twój miś padł!\nWrócisz w następnej rundzie"
            return "" if self.watch is not None else "Poczekaj na następną rundę"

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

        def muzzle_start(self, sh, offset, reach=0.6):
            """Wylot lufy przy strzale: własny – z broni ustawionej jak w chwili strzału, cudzy – reach przed misiem.

            Własny strzał: wiadomość od serwera przychodzi chwilę później; gdyby wziąć lufę z obecnej klatki
            (pozycja lufy w świecie), to po szybkim obrocie kulka startowałaby z boku i leciała w poprzek ekranu
            do celu wyznaczonego starym kierunkiem. offset – wylot lufy względem oczu (w prawo, w górę, do przodu)."""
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
            if self.bears.get(sh["o"]) is not None:       # lufa obok misia, nie z jego oczu
                start = start + Vec3(math.cos(a), 0, math.sin(a)) * reach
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
            offset = SHOT_LOOK[sh["w"]][0]
            if sh["w"] == WEAPON_SNIPER and self.scope_on:
                offset = (0.0, -0.06, 0.5)                # strzał z lunety: kulka leci środkiem widoku
            start = self.muzzle_start(sh, offset, reach=0.35)
            end = map_to_world(sh["x"] + math.cos(a) * d, sh["y"] + math.sin(a) * d,
                               sh["z"] + math.tan(p) * d)
            _, ball, name, volume = SHOT_LOOK[sh["w"]]
            hit_something = bool(sh["h"]) or d < WEAPON_STATS[sh["w"]].range - 0.05
            own = sh["o"] == self.my_id
            rgb = ball_color(sh["w"])              # kolor broni (psikacz: None = różnokolorowe)
            effects.shoot(start, end, burst=hit_something, tag=bool(own and sh["h"]), rgb=rgb, **ball)
            if not own:                           # własny strzał gra od razu przy kliknięciu
                sounds.play(name, volume, where=start, listener=camera.world_position)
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
                show(False, map_bar_bg, map_bar, map_bar_text)
                return
            show(True, map_bar_bg, map_bar, map_bar_text)
            map_bar.scale_x = MAP_BAR_W * max(0.0, min(1.0, progress))
            set_text(map_bar_text, f"Trwa pobieranie nowej mapy... „{name}”  {int(progress * 100)}%")

        # --- pętla klatki ---
        def guard(self, work, *args):
            """0.3.0.12: pojedynczy błąd w klatce albo przy klawiszu trafia do gra.log, a gra toczy się dalej. Dopiero
            seria (FRAME_ERRORS w FRAME_ERRORS_WINDOW s, czyli gra stoi na dobre) zamyka ją z komunikatem (show_crash)."""
            try:
                work(*args)
            except Exception:                              # noqa: BLE001
                if self.errors.add() >= FRAME_ERRORS:
                    raise

        def update(self):
            self.guard(self.frame)

        def input(self, key):
            self.guard(self.key_pressed, key)

        def frame(self):
            """Jedna klatka gry."""
            now = clock()
            dt = min(utime.dt, 0.1)
            if host and server is None and find_server():
                self.heard, self.next_hello = now, 0.0     # na odpowiedź czekamy dopiero od teraz
            self.poll_network()
            self.poll_servers(now)
            if self.download is not None and now - self.download_seen > 8.0:
                self.download = None                   # serwer zamilkł w trakcie pobierania – zaczniemy od nowa
                set_text(status_text, "Brak odpowiedzi serwera – próbuję połączyć się ponownie...")
            if self.download is not None:
                request = self.download.request(now)   # prośba o brakujące kawałki (ponawiana)
                if request:
                    send(request)
                set_text(status_text, (f"Pobieram mapę „{self.download.name}” z serwera... "
                                    f"{int(self.download.progress * 100)}%"))
            elif self.idle_kicked and look.captured:
                self.idle_kicked = ""                  # gracz kliknął w grę: wchodzimy od nowa
                self.next_hello = 0.0
                set_text(status_text, "Wracam do gry...")
            elif (self.my_id is None or self.vip_asked) and now >= self.next_hello and not self.idle_kicked \
                    and (not self.password_open() or (self.vip_box == "full" and not self.password_box.field.text)):
                send({"t": "hello", "v": PROTOCOL_VERSION, "name": self.name, "map": self.map_sha,
                      "mf": MAP_VERSION, "sid": SESSION_ID})
                self.next_hello = now + 0.5
            patience = CONNECT_TIME if server is not None or (search and search.failed) else ServerProbe.FIND_NAME
            if self.picked and not self.password_open() and now - self.heard > patience:
                self.leave_server(f"Serwer {server_key()} nie odpowiada." if server is not None
                                  else f"Nie mogę znaleźć komputera „{host}”.")
            self.update_map_bar(now)
            if self.chat.opened and (self.choosing() or not look.captured):
                self.chat.close()                      # okienko drużyny, menu itp. mają pierwszeństwo
            self.chat.update_chat(now, self.world is not None and not self.menu_open() and not self.password_open()
                                  and not map_bar_bg.enabled)
            if self.console is not None:
                self.console.refresh()
            show(self.banned and not self.menu_open(), ban_text)
            if self.password_box is not None:
                show(self.password_open() and not self.menu_open(), self.password_box)
            if self.settings_open():
                self.menu.refresh_team()
            elif self.card is not None and self.card.enabled:
                self.card.refresh()
            if self.menu is not None:
                note = self.menu.name_problem or (ban_text.text + "  Wpisz inną nazwę:" if self.banned else "")
                set_text(self.menu.ban_note, note)
            connected = self.my_id is not None and now - self.last_state < 2.0
            if connected:
                others = len(self.other_servers())
                set_text(status_text, (f"Serwer {link['name'] or server_name()}   graczy: {len(self.players)}"
                                    + (f"\nopóźnienie: {self.lag} ms" if self.lag is not None else "")
                                    + (f"\nEsc – inne serwery w sieci: {others}" if others else "")))
            elif self.my_id is not None:
                set_text(status_text, "Brak odpowiedzi serwera...")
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
            playing = look.captured and not self.chat.opened
            watched = self.watched_bear(now)
            self.using = bool(playing and held_keys["e"] and self.work_kind())
            r = self.round()
            armed = playing and self.can_shoot() and not self.using      # w czasie odliczania i z zajętymi łapami miś nie strzela
            walking = playing and not self.using and not (r is not None and r["s"] == "start")

            if self.alive:
                old_x, old_y, was_air = self.x, self.y, self.grounded_z < 0
                fwd = held_keys["w"] - held_keys["s"]
                side = held_keys["d"] - held_keys["a"]
                if walking and (fwd or side):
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
                if walking and held_keys["space"] and self.grounded_z >= 0:
                    self.vz = JUMP_SPEED
                    self.z += 1e-3
                    self.grounded_z = -1.0
                st = WEAPON_STATS[self.weapon]
                if st.fire == "reload" and self.owns(self.weapon):
                    # pompka, bazia i snajpa: tylko pojedyncze strzały – każdy wymaga nowego kliknięcia; kliknięcie
                    # w czasie przeładowania przepada (nie strzeli samo po przeładowaniu)
                    if armed and self.trigger and now - self.last_fire.get(self.weapon, -10.0) >= st.cooldown:
                        fired = self.weapon                 # use_ammo może zmienić broń (ostatni pocisk)
                        self.last_fire[fired] = now
                        if fired == WEAPON_SNIPER and self.zoomed:
                            self.scoped_shot_at = now      # strzał z lunety: luneta zostaje chwilę, żeby było widać trafienie
                        self.shot_seq += 1
                        self.use_ammo(now)
                        self.recoil = 1.0
                        name, volume, reload_name, reload_volume, reload_delay = RELOAD_SOUNDS[fired]
                        sounds.play(name, volume)
                        if reload_name:
                            invoke(sounds.play, reload_name, reload_volume, delay=reload_delay)
                elif st.fire == "auto" and self.owns(self.weapon):
                    # szturmak i polewaczka: seria, dopóki trzymasz lewy przycisk, ale najwyżej st.burst kulek –
                    # potem trzeba puścić przycisk i kliknąć jeszcze raz. Odrzut podbija celownik (AUTO_FIRE).
                    if self.trigger or not held_keys["left mouse"]:
                        self.burst = 0
                    if armed and held_keys["left mouse"] and self.burst < st.burst \
                            and now - self.last_shot >= st.cooldown:
                        carry, recoil, kick, name, volume = AUTO_FIRE[self.weapon]
                        # równe tempo niezależnie od liczby klatek: spóźnienie klatki nie przepada
                        # (ale bez nadrabiania długich przerw)
                        self.last_shot = max(self.last_shot + st.cooldown, now - st.cooldown * carry)
                        self.shot_seq += 1
                        self.use_ammo(now)
                        self.burst += 1
                        self.recoil = recoil
                        kick(self)
                        sounds.play(name, volume)
                elif armed and held_keys["left mouse"] and now - self.last_shot >= FIRE_COOLDOWN:
                    self.last_shot = now
                    self.shot_seq += 1
                    self.recoil = 1.0
                    sounds.play("strzal", 0.55)
            self.trigger = False

            # kamera
            standing = self.alive or self.choosing()
            eye = EYE_HEIGHT if standing else 0.25
            # 0.0.6.24: na stopniach, schodach i pagórkach pozycja misia zmienia wysokość skokiem (o 0,5) –
            # kamera nie skacze razem z nią, tylko dojeżdża w ok. 0,2 s (zostaje najwyżej jeden stopień w tyle)
            self.step_smooth = max(-STEP_UP, min(STEP_UP, self.step_smooth))
            left = abs(self.step_smooth) * math.exp(-dt * 12) - dt * 0.8
            self.step_smooth = math.copysign(left, self.step_smooth) if left > 0 and self.alive else 0.0
            camera.position = map_to_world(self.x, self.y, self.z + eye + self.step_smooth)
            camera.rotation_y = angle_to_rot_y(self.a)
            camera.rotation_x = -math.degrees(self.p)
            camera.rotation_z = 0 if standing else 25
            self.view = self.x, self.y, self.z + eye, self.a, self.p
            if watched is not None:                    # tryby rundowe: po śmierci oglądamy kolegę z drużyny
                self.watched_at = watched.x, watched.z, watched.y, math.radians(90.0 - watched.rotation_y)
                self.view = self.watch_camera(dt)
                camera.position = map_to_world(*self.view[:3])
                camera.rotation = Vec3(-math.degrees(self.view[4]), angle_to_rot_y(self.view[3]), 0)
            up, side, roll = honey_blast.shake()
            if up or side or roll:
                camera.rotation = camera.rotation + Vec3(up, side, roll)
            self.recoil = max(0.0, self.recoil - dt * 8)
            held = self.weapon if self.owns(self.weapon) else WEAPON_PISTOL
            with_shotgun = held == WEAPON_SHOTGUN
            with_rifle = held == WEAPON_RIFLE
            gun.z = PISTOL_VIEW_Z - self.recoil * 0.05
            show(self.alive and held == WEAPON_PISTOL, gun)
            show(self.alive and with_rifle, rifle)
            rifle.z = RIFLE_VIEW_POS[2] - self.recoil * 0.05
            series = RIFLE_BURST if with_rifle else SMG_BURST
            kick = min(self.burst, series) / series if held_keys["left mouse"] else 0.0
            self.rifle_kick += (kick - self.rifle_kick) * min(1.0, dt * 12)
            show(self.alive and held == WEAPON_SMG, smg)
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
            show(self.zoomed, scope_view)
            show(held != WEAPON_SNIPER and watched is None, crosshair)      # sniperka bez lunety: bez krzyżyka (życzenie autora)
            show(self.alive and held == WEAPON_SNIPER and not self.zoomed, sniper)
            since_sniper = now - self.last_fire.get(WEAPON_SNIPER, -10.0)
            sniper.z = SNIPER_VIEW_POS[2] - self.recoil * 0.1
            sniper.rotation_x = -self.recoil * 5 + (10 * math.sin(math.pi * min(1.0, since_sniper / SNIPER_RELOAD))
                                                    if since_sniper < SNIPER_RELOAD else 0.0)   # przeładowanie: broń w górę
            show(self.alive and held == WEAPON_BAZOOKA, bazooka)
            bazooka.z = BAZOOKA_VIEW_POS[2] - self.recoil * 0.1
            bazooka.rotation_x = -self.recoil * 5
            rifle.rotation_x = -self.recoil * 2.5 - self.rifle_kick * 6     # w serii lufa idzie w górę...
            rifle.rotation_y = self.rifle_kick * 4                          # ...i w prawo
            rifle.x = RIFLE_VIEW_POS[0] + self.rifle_kick * 0.02
            rifle.y = RIFLE_VIEW_POS[1] + self.rifle_kick * 0.025
            show(self.alive and with_shotgun, shotgun)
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
            show(reloading, reload_bar_bg, reload_bar)
            if reloading:
                reload_bar.scale_x = 0.19 * since / reload_time
                reload_bar.color = {WEAPON_BAZOOKA: color.rgb32(70, 150, 255),
                                    WEAPON_SNIPER: color.rgb32(185, 185, 190)}.get(held, color.rgb32(150, 225, 40))
            if self.alive and self.my_id is not None:
                owned = [w for w in WEAPONS if self.owns(w)]
                def label(w):
                    return f"{w} {WEAPON_NAMES[w]}" + (f" ({self.ammo.get(w, 0)})" if w != WEAPON_PISTOL else "")
                set_text(weapon_text, "    ".join(f"<yellow>[{label(w)}]<default>" if w == self.weapon
                                               else label(w) for w in owned))
            else:
                set_text(weapon_text, "")
            set_text(pickup_text, self.pickup_msg if now < self.pickup_until else "")
            self.update_pickups(dt, now)

            # wysyłka pozycji
            if self.my_id is not None and now >= self.next_send:
                self.next_send = now + 1.0 / SEND_RATE
                self.input_seq += 1                  # 0.0.6.32: numer kolejny – serwer pomija pakiety, które przyszły za późno
                msg = {"t": "input", "q": self.input_seq, "x": round(self.x, 3), "y": round(self.y, 3), "z": round(self.z, 3),
                       "a": round(self.a, 3), "p": round(self.p, 3), "sp": self.spawn_id,
                       "shot": self.shot_seq, "w": self.weapon, "zm": 1 if self.zoomed else 0, "f": self.fix, "g": self.gas_seq}
                if self.using:
                    msg["u"] = 1                     # 0.3.0.0: podkłada albo rozbraja bombę
                if self.menu_open() or self.console_open() or self.chat.opened:
                    msg["mn"] = 1                    # 0.0.6.40: menu Esc (albo konsola, pasek wiadomości) otwarte – serwer czeka 2 min, zanim wyrzuci za bezczynność
                if self.render_tick is not None:
                    msg["rt"] = round(self.render_tick, 2)   # 0.0.6.25: serwer cofa misie dokładnie do tej chwili
                send(msg)

            # inni gracze: położenie między dwoma ostatnimi stanami serwera (płynnie, nawet gdy pakiety
            # przychodzą nierówno); bez stanów – płynne dociąganie do ostatniej pozycji jak dawniej
            sampled = self.sample_bears(now)
            k = min(1.0, dt * 15)
            for pid, bear in self.bears.items():
                tx, ty, tz, ta, alive, tp = (sampled.get(pid) if sampled else None) or self.targets[pid]
                target = map_to_world(tx, ty, tz)
                if sampled is not None or (bear.position - target).length() > 2:
                    bear.position = target          # odrodzenie: bez przesuwania przez pół mapy
                else:
                    bear.position += (target - bear.position) * k
                bear.rotation_y = angle_to_rot_y(ta)
                airborne = tz - self.map.floor_at(tx, ty, tz) > 0.12
                if animate_bear(bear, dt, now, alive, airborne, tp):
                    footstep(bear)
                hidden = bool(smokes.clouds) and smokes.hides(camera.world_position, bear.position)   # nick nie zdradza misia w mgiełce
                show(alive and bear is not watched and not hidden, bear.tag)     # nick oglądanego misia jest w napisie na dole
                show(bear.seen, bear)

            # flagi
            for f in self.teamplay.get("fl", []):
                flag = self.flags.get(f["t"])
                if flag is None:
                    continue
                carrier = self.bears.get(f["c"]) if f["st"] == "carried" else None
                if f["st"] == "carried" and f["c"] == self.my_id:
                    show(False, flag)             # niesiemy ją sami – widać komunikat na HUD
                elif carrier is not None:
                    show(True, flag)
                    flag.position = carrier.position + Vec3(0, 0.2, 0)
                    flag.scale = 0.8
                else:
                    show(True, flag)
                    h = self.map.floor_at(f["x"], f["y"], f.get("z", 0.0))
                    flag.position = map_to_world(f["x"], f["y"], h + (0.12 if f["st"] == "base" else 0.0))
                    flag.scale = 1.0
                flag.cloth.rotation_y += dt * 90
            if self.mode != MODE_CTF:         # walka drużynowa na mapie z flagami: flagi ukryte
                for flag in self.flags.values():
                    show(False, flag)

            self.update_bomb(now)

            # HUD
            effects.update(dt)
            smokes.update(dt)
            set_text(gas_text, "P – puść bąka (raz na rundę)" if self.alive and self.gassed is False else "")
            if self.bees is not None:
                self.bees.update(dt, camera.world_position)
            self.update_team_hud()
            if now < self.team_note_until and not self.menu_open():
                set_text(info_text, self.team_note)
            self.update_teams(now)
            damage_flash.color = color.rgba(1, 0, 0, max(0.0, damage_flash.color.a - dt * 1.2))
            dead = self.my_id is not None and not self.alive and not self.round_text and not self.choosing() and self.can_return()
            self.respawn_left = max(0.0, self.respawn_left - dt)
            show(dead and self.respawn_left > 0, respawn_bar_bg, respawn_bar)
            if respawn_bar.enabled:
                respawn_bar.scale_x = 0.6 * min(1.0, self.respawn_left / self.respawn_total)
            set_text(hp_text, f"HP {self.hp}")
            hp_text.color = color.white if self.hp > 34 else color.red
            me = next((pl for pl in self.players if pl["id"] == self.my_id), None)
            if me:
                set_text(score_text, f"Fragi {me['s']}   Zgony {me['d']}")
            self.update_vote(now)
            if self.choosing():
                set_text(center_text, "")
            elif self.round_text:
                set_text(center_text, self.round_text + ("" if self.vote else ("\nZa chwilę nowy mecz..." if self.round() else "\nZa chwilę nowa runda...")))
            elif self.my_id is not None and self.round() and self.round_center(now) is not None:
                set_text(center_text, self.round_center(now))
            elif self.my_id is not None and not self.alive:
                if self.spawn_id < 0:                  # zaraz po połączeniu – miś jeszcze nie wszedł do gry
                    set_text(center_text, "")
                else:
                    set_text(center_text, ("Zmieniasz drużynę!" if self.changing_team else "Twój miś padł!")
                             + f"\nWracasz za {math.ceil(self.respawn_left)} s")
            elif self.menu_open() or self.password_open() or self.console_open():
                set_text(center_text, "")
            elif self.banned:
                set_text(center_text, "Esc – menu: tam zmienisz nazwę misia")
            elif self.idle_kicked:
                set_text(center_text, self.idle_kicked + "\nWyleciałeś z gry. Kliknij, by wrócić.")
            elif self.connecting():
                set_text(center_text, "Esc – lista serwerów")
            elif not look.captured:
                set_text(center_text, "Kliknij, by grać\nEsc – menu")
            else:
                set_text(center_text, "")
            covered = self.menu_open() or self.console_open() or self.password_open()
            if show(held_keys["tab"] and not covered and self.world is not None, board):
                board.fill(self.map.name, self.mode, self.players, self.teamplay.get("ts"), TEAM_TAG_COLORS,
                           rounds=self.round() is not None)
            honey_blast.update(dt, covered or board.enabled or self.choosing())
            quiet = honey_blast.active and honey_blast.age < BLAST_QUIET      # najpierw sam wybuch, potem napis
            show(not board.enabled and not quiet, center_text)       # duży napis na środku przebijałby przez tabelę
            if show(center_text.enabled and bool(center_text.text) and honey_blast.active, center_bg):
                center_bg.scale = Vec3(text_width(center_text) + 0.08, len(center_text.text.split("\n")) * 0.064 + 0.045, 1)
            map_intro.update_intro(dt, look.captured and not covered and not board.enabled and not self.choosing()
                                   and self.world is not None and not self.round_text, self.map.name, self.mode)

            # sprzątanie zapamiętanych strzałów
            if len(self.seen_shots) > 200:
                self.seen_shots = {kk: t for kk, t in self.seen_shots.items() if now - t < 1.0}
            if len(self.rockets) > 20:            # kule bazi, których wybuch nie dotarł (zgubione pakiety)
                self.rockets = {kk: v for kk, v in self.rockets.items() if now - v[1] < BAZOOKA_RANGE / BAZOOKA_SPEED + 1}

        def update_team_hud(self):
            if not self.teamplay or self.team is None:
                for hud in (flag_text, team_text, info_text):
                    set_text(hud, "")
                set_text(team_score_text, "")
                if self.frag_limit and self.players:      # „każdy na każdego”: do ilu fragów i kto prowadzi
                    lead = max(self.players, key=lambda pl: (pl["s"], -pl["d"]))
                    set_text(team_score_text, f"Gramy do {self.frag_limit} fragów")
                    set_text(flag_text, f"Prowadzi: {lead['n']} ({lead['s']})")
                return
            ts = self.teamplay["ts"]
            set_text(team_score_text, f"Brunatne {ts[0]} : {ts[1]} Polarne   (do {self.teamplay['lim']}{' rund' if self.round() else ''})")
            set_text(team_text, f"Drużyna: {TEAM_NAMES[self.team]}")
            team_text.color = TEAM_TAG_COLORS[self.team]
            if self.round():
                self.round_hud(now=clock())
                return
            show(False, work_bar_bg, work_bar)
            if self.mode != MODE_CTF:
                set_text(flag_text, "")
                set_text(info_text, "")
                return
            names = {pl["id"]: pl["n"] for pl in self.players}
            flags = {f["t"]: f for f in self.teamplay["fl"]}
            own, enemy = flags.get(self.team), flags.get(1 - self.team)
            if not own or not enemy:
                return
            status = {"base": "w bazie", "dropped": "leży na ziemi"}
            own_s = status.get(own["st"]) or f"porwana przez {names.get(own['c'], '?')}!"
            enemy_s = status.get(enemy["st"]) or f"niesie ją {names.get(enemy['c'], '?')}"
            set_text(flag_text, f"Nasza flaga: {own_s}     Flaga wroga: {enemy_s}")
            if enemy["c"] == self.my_id:
                set_text(info_text, ("Masz flagę wroga! Biegnij do swojej bazy" if own["st"] == "base"
                                  else "Masz flagę! Najpierw odzyskajcie swoją, potem wróć do bazy"))
            elif own["st"] == "carried":
                set_text(info_text, f"{names.get(own['c'], '?')} ucieka z naszą flagą!")
            elif own["st"] == "dropped":
                set_text(info_text, "Nasza flaga leży na ziemi – dotknij jej, żeby wróciła do bazy")
            else:
                set_text(info_text, "")

        # --- wybór drużyny (0.1.1.0) ---
        def take_teams(self, teams):
            if self.my_id is None or self.world is None:
                return
            if teams["ask"] and not self.choosing():       # nasz miś nie jest jeszcze w grze
                self.alive, self.team, self.respawn_left = False, None, 0.0
                x, y, z = self.map.spawn_points[0]
                self.x, self.y, self.z, self.p = x, y, self.map.ground_height(x, y, z), 0.0
            self.teams, self.teams_at = teams, clock()
            if not teams["ask"] and self.team_wish is not None and self.team_wish in (-1, self.team):
                self.team_wish = None
            elif teams["ask"] and self.team_wish in (0, 1) and not teams["ok"][self.team_wish]:
                self.team_wish = None                      # ktoś nas ubiegł – trzeba wybrać jeszcze raz

        def team_info(self):
            """Aktualny spis drużyn; None, gdy serwer sam dobiera drużyny (nic nie przysyła) albo gra bez drużyn."""
            fresh = self.teams is not None and clock() - self.teams_at < 2.5
            return self.teams if fresh and self.my_id is not None else None

        def choosing(self):
            info = self.team_info()
            return info is not None and info["ask"]

        def wish_team(self, team):
            """Kliknięta drużyna: prośba do serwera (ponawiana w update_teams, aż serwer odpowie)."""
            info = self.team_info()
            if info is None or (team in (0, 1) and not info["ok"][team]):
                return
            self.changing_team = not info["ask"]
            self.team_wish, self.wish_until, self.next_wish_send = team, clock() + 2.0, 0.0

        def update_teams(self, now):
            if self.team_wish is not None and now > self.wish_until:
                self.team_wish = None
                if self.alive:
                    self.changing_team = False
            if self.team_wish is not None and now >= self.next_wish_send:
                self.next_wish_send = now + 0.3
                send({"t": "team", "i": self.team_wish})
            asking = self.choosing() and not self.menu_open()
            if asking and self.picker is None:
                self.picker = TeamPicker(self)
            if self.picker is None:
                return
            if asking:
                if look.captured:
                    look.capture(False)                    # kursor wolny: drużynę wybiera się myszą albo klawiszem
                self.picker.refresh(self.teams, max(0.0, self.teams["s"] - (now - self.teams_at)))
            elif self.picker.enabled and self.my_id is not None and not self.menu_open() and not self.console_open() \
                    and (screenshot_path or app.win.getProperties().getForeground()):
                look.capture(True)                         # wybrane – od razu gramy
            show(asking, self.picker)

        # --- głosowanie po rundzie ---
        def update_vote(self, now):
            v = self.vote
            show(v is not None and not self.menu_open(), vote_text, vote_bg)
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
                set_text(vote_text, text)                  # nazwy map są bez „<” i „>” (clean_vote)
                vote_text.x = -text_width(vote_text) / 2
                # wysokość z liczby wierszy (Text.height nie liczy wierszy ze znacznikami koloru)
                vote_bg.scale = (text_width(vote_text) + 0.06, len(lines) * 0.042 + 0.035)

        def cast_vote(self, i):
            v = self.vote
            if v is None or not 0 <= i < len(v["o"]):
                return
            self.my_vote = (v["id"], i)
            self.next_vote_send = 0.0                  # wysyłamy od razu (w update_vote)

        # --- menu ustawień ---
        def settings_open(self):
            return self.menu is not None and self.menu.enabled

        def menu_open(self):
            """Ustawienia albo karta wyboru serwera."""
            return self.settings_open() or (self.card is not None and self.card.enabled)

        def connecting(self):
            """Serwer wybrany, ale nie ma nas jeszcze w grze."""
            return bool(host) and self.my_id is None and self.world is None

        def show_hud(self, on):
            for t in (feed_text, flag_text, team_score_text, info_text):
                t.enabled = on
            if not on:
                for t in (vote_text, vote_bg, work_bar_bg, work_bar, *markers):
                    t.enabled = False

        def open_menu(self):
            self.close_console()
            look.capture(False)
            self.show_hud(False)
            if self.card is not None:
                self.card.enabled = False
            if self.menu is None:
                self.menu = SettingsMenu(self)
            self.menu.refresh()
            self.menu.enabled = True

        def close_menu(self):
            if self.menu is not None:
                if not self.menu.commit_name():
                    return                         # nazwa z „Bot-”: menu zostaje z wyjaśnieniem, następny Esc już je zamknie
                self.menu.enabled = False
            settings.save(cfg)                     # od teraz to już nie jest pierwsze uruchomienie
            unsaved["sliders"] = False
            if not host:                           # ustawienia otwarte z karty: wracamy do niej
                self.open_card(self.card_note)
                return
            self.show_hud(True)
            look.capture(not self.password_open())    # do okienka z hasłem potrzebny jest kursor

        # --- karta wyboru serwera (0.3.0.18) ---
        def open_card(self, note=""):
            if self.settings_open():
                self.menu.commit_name()
                self.menu.enabled = False
                settings.save(cfg)
                unsaved["sliders"] = False
            self.close_console()
            look.capture(False)
            self.show_hud(False)
            if self.card is None:
                self.card = ServerCard(self, finder, cfg, is_current, here, updater, my_addresses)
            self.card_note = ""
            self.card.open(note)

        def close_card(self):
            """Powrót do gry; gdy nie ma serwera, karta zostaje."""
            if self.world is None:
                return
            self.card.enabled = False
            self.show_hud(True)
            look.capture(not self.password_open())

        def quit(self):
            send({"t": "bye"})
            application.quit()

        def set_name(self, new_name):
            """Zmienia nazwę misia. Zwraca False, gdy nie wolno jej użyć („Bot-”, „[VIP]”, „Admin”) – wtedy zostaje stara."""
            new_name = settings.clean_name(new_name)
            if settings.honest_name(new_name) != new_name:
                return False
            if new_name == cfg["name"] and new_name == self.name:
                return True
            cfg["name"] = new_name
            settings.save(cfg)
            if new_name != self.name:          # 0.0.6.40: także pusta – serwer nada „Wstydliwy_N”
                self.name = new_name
                send({"t": "name", "name": new_name})
            return True

        def key_pressed(self, key):
            if self.chat.opened and key != "f11":
                self.chat.key(key)                         # litery idą do paska same (text_input)
                return
            if key == CONSOLE_KEY or (key == "escape" and self.console_open()):
                self.toggle_console()
                return
            if self.console_open() and key != "f11":
                self.console.key(key)                      # strzałki, Enter…; litery idą do konsoli same (text_input)
                return
            if self.password_open() and not self.menu_open() and key not in ("escape", "f11"):
                return                                     # litery hasła i kliknięcia należą do okienka
            if key == "right mouse down" and look.captured and not self.menu_open() and self.alive \
                    and self.weapon == WEAPON_SNIPER and self.owns(WEAPON_SNIPER):
                self.scope_on = not self.scope_on          # luneta: kliknięcie włącza, następne wyłącza
            if key == "escape":
                if self.settings_open():
                    self.close_menu()
                elif self.menu_open():
                    if not self.card.close_update():
                        self.close_card()
                elif self.vip_box == "play":
                    self.wait_for_seat()
                elif self.connecting() and not self.banned:
                    self.leave_server()                # jeszcze nie gramy: z powrotem do listy serwerów
                else:
                    self.open_menu()
            elif key == "f11":
                set_fullscreen(not cfg["fullscreen"])
                if self.settings_open():
                    self.menu.refresh()
            elif self.choosing() and not self.menu_open():
                if key in ("1", "2", "3"):                 # to samo co przyciski okienka
                    self.wish_team({"1": 0, "2": 1, "3": -1}[key])
            elif key == "left mouse down" and not look.captured and not self.menu_open():
                if not self.connecting() or self.idle_kicked:
                    look.capture(True)
            elif key == "p" and look.captured and not self.menu_open():
                self.pass_gas()
            elif key == CHAT_KEY:
                self.open_chat()
            elif key in ("1", "2", "3", "4", "5", "6", "7", "8", "9") and self.vote is not None \
                    and not self.menu_open():
                self.cast_vote(int(key) - 1)
            elif key == "left mouse down" and look.captured:
                if self.watch is not None:
                    self.watch_next(1)                 # oglądamy kolegów: następny miś
                    return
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

    class TeamPicker(Entity):
        """Okienko „Wybierz drużynę” przy wejściu do gry (0.1.1.0): dwie drużyny i „Losowo”. Drużyna, w której
        byłoby za dużo misiów, jest szara. Klawisze 1, 2, 3 działają tak samo jak przyciski."""

        def __init__(self, game):
            super().__init__(parent=camera.ui, z=-4, enabled=False)
            self.game, self.shown = game, None
            Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.88), scale=(1.1, 0.72), z=1)
            Text("Wybierz drużynę", parent=self, y=0.28, origin=(0, 0), scale=2.4)
            self.cards, self.notes = [], []
            for team, x in ((0, -0.265), (1, 0.265)):
                self.cards.append(Button(parent=self, text=f"{team + 1}.  {TEAM_NAMES[team]}", scale=(0.49, 0.22),
                                         x=x, y=0.09, text_size=1.7, on_click=functools.partial(game.wish_team, team)))
                self.notes.append(Text("", parent=self, x=x, y=-0.055, origin=(0, 0), scale=1.0))
            Button(parent=self, text="3.  Losowo", scale=(0.49, 0.075), y=-0.15, text_size=1.2,
                   color=color.rgb32(60, 130, 60), on_click=functools.partial(game.wish_team, -1))
            for card in self.cards:                    # bez cieniowania 3D – inaczej białe pole Polarnych jest szare
                card.shader = unlit_shader
            self.foot = Text("", parent=self, y=-0.265, origin=(0, 0), scale=1.0, color=color.light_gray)

        def refresh(self, info, left):
            wish = self.game.team_wish
            now = (tuple(info["ok"]), tuple(info["h"]), tuple(info["b"]), math.ceil(left), wish)
            if now == self.shown:                      # przebudowa napisów kosztuje – tylko po zmianie
                return
            self.shown = now
            for team, (card, note) in enumerate(zip(self.cards, self.notes)):
                ok = info["ok"][team]
                card.color = rgb(FLAG_CLOTH[team]) if ok else color.rgb32(70, 70, 70)
                card.highlight_color = card.color.tint(0.1 if ok else 0.0)       # kolor pod kursorem myszy
                card.text_color = card.highlight_text_color = (color.black if team else color.white) if ok else color.gray
                note.text = (f"ludzi: {info['h'][team]}, botów: {info['b'][team]}" if ok else
                             "Tu jest już dość misiów")
            self.foot.text = ("Wchodzisz do gry..." if wish is not None else
                              f"Kliknij albo naciśnij 1, 2 lub 3.  Za {math.ceil(left)} s wybierze serwer.")

    class PasswordBox(Entity):
        """Okienko „Ten serwer wymaga hasła” (0.3.0.17). Hasło widać: dziecku łatwiej je wpisać bez pomyłki."""

        def __init__(self, game):
            super().__init__(parent=camera.ui, z=-4, enabled=False)
            self.game = game
            Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.92), scale=(1.0, 0.5), z=1)
            self.title = Text("", parent=self, y=0.17, origin=(0, 0), scale=2.2)
            self.note = Text("", parent=self, y=0.09, origin=(0, 0), scale=1.1)
            self.field = InputField(parent=self, character_limit=settings.PASSWORD_LIMIT, y=0.0, scale=(0.8, 0.065))
            self.field.submit_on = ["enter"]
            self.field.on_submit = self.done
            self.enter_btn = Button(parent=self, text="", color=color.rgb32(60, 130, 60), scale=(0.38, 0.07), y=-0.1,
                                    on_click=self.done)
            self.wait_btn = Button(parent=self, text="", scale=(0.38, 0.05), y=-0.18, text_size=0.8, on_click=game.wait_for_seat)
            self.leave_btn = Button(parent=self, text="Wróć do listy serwerów (Esc)", scale=(0.38, 0.05), y=-0.18, text_size=0.8,
                                    on_click=game.leave_server)

        def show(self, note, title="Hasło serwera"):
            kind = self.game.vip_box
            self.title.text, self.note.text = title, note
            self.enter_btn.text = {"full": "Wejdź jako VIP", "play": "Zostań VIP-em"}.get(kind, "Wejdź do gry")
            self.wait_btn.text = "Wróć do gry (Esc)" if kind == "play" else "Poczekaj na wolne miejsce"
            self.wait_btn.x, self.leave_btn.x = (-0.21, 0.21) if kind == "full" else (0, 0)
            self.wait_btn.enabled, self.leave_btn.enabled = bool(kind), kind != "play"
            self.enabled = True
            self.field.text = ""                   # po złym haśle wpisuje się od nowa
            self.field.active = True

        def done(self):
            self.game.enter_password(self.field.text)

    class SettingsMenu(Entity):
        """Menu pod klawiszem Esc. Każda zmiana od razu trafia do pliku ustawień."""

        def __init__(self, game):
            super().__init__(parent=camera.ui, z=-5)
            self.game, self.name_problem = game, ""
            Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.88), scale=(0.95, 0.97), z=1)
            Text("Miśki LL – ustawienia", parent=self, y=0.445, origin=(0, 0), scale=2)
            self.ban_note = Text("", parent=self, y=0.395, origin=(0, 0), scale=1.2, color=color.red)
            Text("Nazwa misia:", parent=self, x=-0.4, y=0.345, origin=(-0.5, 0))
            self.name_field = InputField(parent=self, default_value=game.name or cfg["name"], character_limit=settings.NAME_LIMIT,
                                         x=0.08, y=0.345, scale=(0.5, 0.06))
            self.name_field.submit_on = ["enter"]
            self.name_field.on_submit = self.commit_name
            self.sens = Slider(settings.SENS_MIN, settings.SENS_MAX, default=cfg["sensitivity"], step=0.05,
                               text="Czułość myszy", dynamic=True, parent=self, x=-0.15, y=0.265, scale=1.1)
            self.sens.on_value_changed = self.sens_changed
            self.fov = Slider(settings.FOV_MIN, settings.FOV_MAX, default=cfg["fov"], step=1,
                              text="Pole widzenia", dynamic=True, parent=self, x=-0.15, y=0.19, scale=1.1)
            self.fov.on_value_changed = self.fov_changed
            self.invert_btn = Button(parent=self, text="", scale=(0.42, 0.055), x=-0.22, y=0.115,
                                     on_click=self.toggle_invert)
            self.fullscreen_btn = Button(parent=self, text="", scale=(0.42, 0.055), x=0.22, y=0.115,
                                         on_click=self.toggle_fullscreen)
            self.res_btn = Button(parent=self, text="", scale=(0.86, 0.055), y=0.052, on_click=self.next_resolution)
            self.server_btn = Button(parent=self, text="", color=color.rgb32(70, 80, 130), scale=(0.86, 0.055), y=-0.05,
                                     on_click=self.change_server)      # 0.3.0.18: karta wyboru serwera
            self.team_btn = Button(parent=self, text="", scale=(0.86, 0.045), y=-0.13, text_size=0.8, enabled=False,
                                   on_click=self.change_team)     # 0.1.1.0
            self.vip_btn = Button(parent=self, text="", scale=(0.86, 0.045), y=-0.19, text_size=0.8, enabled=False,
                                  on_click=game.become_vip)       # 0.5.4.0
            self.back_btn = Button(parent=self, text="Wróć do gry (Esc)", color=color.rgb32(60, 130, 60), scale=(0.42, 0.065),
                   x=-0.22, y=-0.33, on_click=game.close_menu)
            Button(parent=self, text="Wyjdź z gry", color=color.rgb32(150, 50, 40), scale=(0.42, 0.065),
                   x=0.22, y=-0.33, on_click=self.quit)
            self.hint = Text("", parent=self, y=-0.42, origin=(0, 0), scale=0.8, color=color.light_gray)
            # 0.1.0.10: w czasie próby rozdzielczości menu znika (jego ciemne tło zasłaniało prawie cały obraz 3D
            # i zmiany nie było widać) – zostaje tylko mały pasek z pytaniem na dole ekranu.
            self.body = list(self.children)
            self.confirm_bg = Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.85),
                                     scale=(1.1, 0.2), y=-0.36, z=1, enabled=False)
            self.confirm_text = Text("", parent=self, y=-0.3, origin=(0, 0), scale=1.05, enabled=False)
            self.confirm_yes = Button(parent=self, text="Tak, zostaw", color=color.rgb32(60, 130, 60),
                                      scale=(0.3, 0.06), x=-0.34, y=-0.4, enabled=False,
                                      on_click=lambda: end_trial(True))
            self.confirm_next = Button(parent=self, text="Następna rozdzielczość", scale=(0.34, 0.06),
                                       y=-0.4, enabled=False, on_click=self.next_resolution)
            self.confirm_no = Button(parent=self, text="Nie, przywróć", color=color.rgb32(150, 50, 40),
                                     scale=(0.3, 0.06), x=0.34, y=-0.4, enabled=False,
                                     on_click=lambda: end_trial(False))
            self.confirm_n = None

        def refresh(self):
            if not self.enabled:
                self.name_problem = ""            # menu otwierane od nowa
            self.invert_btn.text = "Odwrócona oś Y: " + ("TAK" if cfg["invert_y"] else "NIE")
            self.fullscreen_btn.text = "Pełny ekran (F11): " + ("TAK" if cfg["fullscreen"] else "NIE")
            self.res_btn.text = "Rozdzielczość: " + resolution_label(current_resolution()) + "  (kliknij, by zmienić)"
            self.hint.text = ("Ustawienia zapisują się same w pliku:\n" + settings.settings_path())
            self.server_btn.text = f"Zmień serwer (teraz: {server_name()})" if host else "Wybierz serwer"
            self.back_btn.text = "Wróć do gry (Esc)" if host else "Wróć do serwerów (Esc)"
            self.refresh_team()
            if not self.game.name:
                self.name_field.active = True     # pierwsze uruchomienie: od razu wpisz nazwę

        def commit_name(self):
            """Zapisuje nazwę z pola. Zwraca False, gdy nie wolno jej użyć: w pole wraca stara nazwa i widać, dlaczego."""
            typed = self.name_field.text
            if self.game.set_name(typed):
                self.name_problem = ""
                return True
            self.name_problem = ("Dopisek [VIP] daje serwer. Wpisz nazwę bez niego:" if settings.strip_vip_tag(typed) != typed.strip()
                                 else "Nazwa nie może udawać administratora ani serwera. Wpisz inną:"
                                 if settings.strip_admin_word(typed) != typed.strip()
                                 else "„Bot-” na początku nazwy mają tylko boty. Wpisz inną nazwę:")
            self.name_field.text = self.game.name
            invoke(setattr, self.name_field, "active", True, delay=0.05)     # po Enterze pole Ursiny samo się wyłącza
            return False

        def change_server(self):
            if self.commit_name():
                self.game.open_card()

        def show_confirm(self, n):
            """n – sekundy do powrotu ustawień fabrycznych, None = nie ma próby rozdzielczości."""
            if n == self.confirm_n:
                return
            was = self.confirm_n
            self.confirm_n = n
            if n is not None:
                self.confirm_text.text = (f"Obraz 3D: {resolution_label(trial['value'])}. Czy jest dobry?  "
                                          f"Bez odpowiedzi za {n} s wrócą ustawienia fabryczne.")
            if (was is None) != (n is None):
                for e in (self.confirm_bg, self.confirm_text, self.confirm_yes, self.confirm_next, self.confirm_no):
                    e.enabled = n is not None
                for e in self.body:
                    e.enabled = n is None
                if n is None:
                    self.refresh()

        def refresh_team(self):
            """Wiersz VIP (gdy serwer ma hasło VIP) i wiersz z drużyną (tylko tryby drużynowe): zmiana, gdy serwer na nią pozwala, inaczej – dlaczego nie."""
            if self.confirm_n is not None:
                return
            vip = self.game.vip_state
            if show(vip in ("ok", "ask"), self.vip_btn):
                text = "Jesteś VIP-em na tym serwerze" if vip == "ok" else "Mam hasło VIP  (wejście na pełny serwer)"
                if self.vip_btn.text != text:
                    self.vip_btn.text = text
                    self.vip_btn.color = color.rgb32(60, 60, 60) if vip == "ok" else color.rgb32(70, 80, 130)
            team, info = self.game.team, self.game.team_info()
            show(team is not None and self.game.mode in TEAMPLAY_MODES, self.team_btn)
            if not self.team_btn.enabled:
                return
            can = info is not None and info["ok"][1 - team]
            text = f"Twoja drużyna: {TEAM_NAMES[team]}   " + (
                "(dobiera ją serwer)" if info is None else
                f"– kliknij, by przejść do: {TEAM_NAMES[1 - team]}" if can else
                f"(w drużynie {TEAM_NAMES[1 - team]} jest już dość misiów)")
            if self.team_btn.text != text:
                self.team_btn.text = text
                self.team_btn.color = color.rgb32(70, 80, 130) if can else color.rgb32(60, 60, 60)

        def change_team(self):
            info, team = self.game.team_info(), self.game.team
            if info is None or team is None or not info["ok"][1 - team]:
                return
            self.game.wish_team(1 - team)
            self.game.close_menu()

        def sens_changed(self):
            cfg["sensitivity"] = round(self.sens.value, 2)
            unsaved["sliders"] = True              # zapis dopiero przy zamknięciu menu, a nie przy każdym ruchu suwaka

        def fov_changed(self):
            cfg["fov"] = int(self.fov.value)
            camera.fov = cfg["fov"]
            unsaved["sliders"] = True

        def next_resolution(self):
            choices = resolution_choices()
            current = current_resolution()
            i = choices.index(current) if current in choices else 0
            try_resolution(choices[(i + 1) % len(choices)])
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
            self.game.quit()

    game = Game()
    game.name = name

    ask_name = {"wait": first_run or not name, "later": False}   # czy zapytać o nazwę misia; "later" = dopiero po haśle

    def start_playing():
        if game.password_open():
            return
        game.close_console()
        if not host:                            # zwykły start: najpierw wybór serwera
            if not game.menu_open():            # serwer ze skrótu mógł nas już odrzucić: karta z powodem zostaje
                game.open_card()
            return
        if game.menu_open():                    # np. serwer odrzucił nazwę misia – menu już czeka
            ask_name["wait"] = False
            return
        if ask_name["wait"]:
            ask_name["wait"] = False
            game.open_menu()                    # pierwsze uruchomienie: menu z polem na nazwę
        else:
            look.capture(True)
    splash.finish_when(lambda: not host or game.world is not None or game.password_open(), start_playing)

    if screenshot_path:
        # Tryb testowy: stań 3 kratki przed bazą wroga (CTF) albo innym misiem i patrz tam.
        def face_other():
            view = os.environ.get("MISKI_WIDOK")         # (test) "x,y,z,kąt,pochylenie" – stań dokładnie tu
            if view:
                game.x, game.y, game.z, game.a, game.p = (float(v) for v in view.split(","))
                return
            others = [(pl["x"], pl["y"]) for pl in game.players if pl["id"] != game.my_id]
            targets = [game.map.flag_bases[1 - game.team]] if game.mode == MODE_CTF and game.team is not None else others[:1]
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
        if os.environ.get("MISKI_DRUZYNA"):              # (test) "s:drużyna,…" – po s sekundach poproś o drużynę (-1 = losowo)
            for step in os.environ["MISKI_DRUZYNA"].split(","):
                delay, team = step.split(":")
                invoke(game.wish_team, int(team), delay=float(delay))
        if os.environ.get("MISKI_GLOS"):                 # (test) "numer" – zagłosuj, gdy trwa głosowanie
            def auto_vote():
                if game.vote is not None:
                    game.cast_vote(int(os.environ["MISKI_GLOS"]) - 1)
                invoke(auto_vote, delay=0.3)
            invoke(auto_vote, delay=1.0)
        invoke(shot, delay=float(os.environ.get("MISKI_ZRZUT_PO", "4")))   # (test) po ilu sekundach zrzut

    app.run()


def show_crash():
    """Gra bez konsoli (.exe) nie pokaże błędu – mówimy, gdzie jest dziennik (0.0.6.41)."""
    import traceback
    traceback.print_exc()
    if sys.platform == "win32" and getattr(sys, "frozen", False):
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(
                None, "Gra Miśki LL zakończyła się błędem.\n\nSzczegóły są w pliku:\n" + dziennik.log_path("gra"),
                "Miśki LL", 0x10)
        except (OSError, AttributeError):
            pass


if __name__ == "__main__":
    try:
        main()
    except SystemExit:
        raise
    except BaseException:
        show_crash()
        sys.exit(1)
