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
    clock, keep_apart,
)
from mapa import builtin_map, cached_map, ensure_user_maps_dir, save_cached, scan_maps, share_download
from siec import ServerFinder, choose_server, local_addresses, same_server, server_label, server_pref

# Losowy identyfikator tego uruchomienia gry (wysyłany w "hello"). Gdy ta sama gra połączy się
# z nowego portu, serwer od razu oddaje jej tego samego misia zamiast tworzyć drugiego.
SESSION_ID = secrets.token_hex(8)

SERVER_ROWS = 3             # ile serwerów z sieci mieści się w menu Esc
SEND_RATE = 30              # wysyłki pozycji na sekundę
MUZZLE_OFFSET = (0.32, -0.3, 0.98)   # wylot lufy względem oczu: w prawo, w górę, do przodu (broń + błysk)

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
    }


def clean_flag(f):
    if f["st"] not in FLAG_STATES:
        raise ValueError(f"nieznany stan flagi: {f['st']!r}")
    return {"t": _team(f["t"]), "st": f["st"], "x": _num(f["x"]), "y": _num(f["y"]),
            "z": _num(f.get("z", 0.0)), "c": _int(f.get("c", 0))}


def clean_shot(sh):
    return {"o": _int(sh["o"]), "x": _num(sh["x"]), "y": _num(sh["y"]), "z": _num(sh["z"]),
            "a": _num(sh["a"]), "p": _num(sh["p"], -2.0, 2.0), "d": _num(sh["d"], 0.0, MAX_COORD),
            "h": _int(sh.get("h", 0))}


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
        Button, Entity, InputField, Sky, Slider, Text, Texture, Ursina, Vec3, application, camera, color, destroy,
        held_keys, invoke, time as utime, window,
    )
    from pathlib import Path

    from ursina.shaders import basic_lighting_shader

    from efekty import KOLOR_SHADER, MUR_SHADER, TRAWA_SHADER, Bees, ShotEffects, Sounds   # efekty strzałów (importują Ursinę, więc dopiero tutaj)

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
        # ręce (staw w barku). Prawa trzyma Miodomiot i celuje tam, gdzie patrzy miś.
        arms = []
        for side in (-1, 1):
            shoulder = Entity(parent=body, x=0.29 * side, y=0.98)
            if side == 1:
                part(shoulder, scale=(0.15, 0.15, 0.34), z=0.12, y=-0.06)
                part(shoulder, scale=0.15, z=0.3, y=-0.08)
                part(shoulder, model="cube", col=color.rgb32(60, 50, 40), scale=(0.08, 0.1, 0.42), z=0.44, y=-0.02)
                part(shoulder, model="cube", col=color.rgb32(240, 180, 40), scale=(0.11, 0.11, 0.14), z=0.36,
                     y=-0.02)
            else:
                part(shoulder, scale=(0.15, 0.36, 0.15), y=-0.16)
                part(shoulder, scale=0.15, y=-0.34, z=0.02)
            arms.append(shoulder)
        tag = Text(text=label, parent=root, y=1.75, scale=8, origin=(0, 0), billboard=True,
                   color=color.white if team is None else TEAM_TAG_COLORS[team])
        root.team = team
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
    Text("+", origin=(0, 0), scale=2, color=color.white)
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
    # Głosowanie po rundzie (0.0.4.4): lista map albo trybów, wybór klawiszami 1–4.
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

    # Broń w łapie (widok z pierwszej osoby): "Miodomiot"
    gun = Entity(parent=camera, position=(0.32, -0.3, 0.65), shader=KOLOR_SHADER)   # + błysk z=0.33 = MUZZLE_OFFSET
    Entity(parent=gun, model="cube", color=color.rgb32(60, 50, 40), scale=(0.1, 0.11, 0.55), shader=KOLOR_SHADER)
    Entity(parent=gun, model="cube", color=color.rgb32(240, 180, 40), scale=(0.13, 0.13, 0.18), z=-0.05,
           shader=KOLOR_SHADER)
    paw = Entity(parent=gun, model="sphere", color=color.rgb32(139, 90, 43), scale=0.17, y=-0.08, z=-0.25,
                 shader=KOLOR_SHADER)
    sounds = Sounds(app.loader, os.path.join(here, "dzwieki"))

    def ball_burst(position, own_hit):
        sounds.play("plask", 0.8, where=position, listener=camera.world_position)
        if own_hit:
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
    flash = Entity(parent=gun, model="quad", color=color.rgb32(255, 230, 120), scale=0.22, z=0.33,
                   shader=KOLOR_SHADER, enabled=False)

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
            self.a, self.p = 0.0, 0.0
            self.alive = False
            self.spawn_id = -1
            self.hp = MAX_HP
            self.respawn_left = 0.0         # sekundy do odrodzenia (z serwera, odliczane co klatkę)
            self.respawn_total = RESPAWN_TIME
            self.shot_seq = 0
            self.last_shot = 0.0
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
                paw.color = rgb(TEAM_FUR[team] if team is not None else BEAR_COLORS[0])

        def draw_tracer(self, sh):
            """Kolorowa kulka z lufy do miejsca trafienia; tam rozpada się na kawałki."""
            a, p, d = sh["a"], sh["p"], max(sh["d"], 0.05)
            if sh["o"] == self.my_id and self.alive:
                # Własny strzał: z lufy Miodomiotu, ale ustawionej tak, jak w chwili strzału.
                # Wiadomość od serwera przychodzi chwilę później; gdyby wziąć lufę z obecnej
                # klatki (flash.world_position), to po szybkim obrocie kulka startowałaby z boku
                # i leciała w poprzek ekranu do celu wyznaczonego starym kierunkiem.
                ca, sa, cp, spp = math.cos(a), math.sin(a), math.cos(p), math.sin(p)
                fwd = (cp * ca, cp * sa, spp)                # przód (x, y mapy, wysokość)
                right = (sa, -ca, 0.0)
                up = (-spp * ca, -spp * sa, cp)
                ox, oy, oz = MUZZLE_OFFSET                   # w prawo, w górę, do przodu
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
            hit_something = bool(sh["h"]) or d < MAX_SHOT_RANGE - 0.05
            own = sh["o"] == self.my_id
            effects.shoot(start, end, burst=hit_something, tag=bool(own and sh["h"]))
            if not own:                           # własny strzał gra od razu przy kliknięciu
                sounds.play("strzal", 0.75, where=start, listener=camera.world_position)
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
                self.a -= dx * k
                self.p -= dy * k * (-1 if cfg["invert_y"] else 1)
                self.p = max(-1.4, min(1.4, self.p))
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
                    self.z, self.vz = ground, 0.0                  # weszliśmy stopień wyżej
                elif on_ground and self.z - ground <= STEP_UP + 1e-6:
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
                if playing and held_keys["left mouse"] and now - self.last_shot >= FIRE_COOLDOWN:
                    self.last_shot = now
                    self.shot_seq += 1
                    self.recoil = 1.0
                    flash.enabled = True
                    invoke(setattr, flash, "enabled", False, delay=0.05)
                    sounds.play("strzal", 0.55)

            # kamera
            eye = EYE_HEIGHT if self.alive else 0.25
            camera.position = map_to_world(self.x, self.y, self.z + eye)
            camera.rotation_y = angle_to_rot_y(self.a)
            camera.rotation_x = -math.degrees(self.p)
            camera.rotation_z = 0 if self.alive else 25
            self.recoil = max(0.0, self.recoil - dt * 8)
            gun.z = 0.65 - self.recoil * 0.08
            gun.enabled = self.alive

            # wysyłka pozycji
            if self.my_id is not None and now >= self.next_send:
                self.next_send = now + 1.0 / SEND_RATE
                send({"t": "input", "x": round(self.x, 3), "y": round(self.y, 3), "z": round(self.z, 3),
                      "a": round(self.a, 3), "p": round(self.p, 3), "sp": self.spawn_id,
                      "shot": self.shot_seq})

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
            elif key in ("1", "2", "3", "4") and self.vote is not None and not self.menu_open():
                self.cast_vote(int(key) - 1)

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
