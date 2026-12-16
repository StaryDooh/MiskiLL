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
import math
import socket
import time as pytime

import settings

from common import (
    DISCOVERY_PORT, EYE_HEIGHT, FIRE_COOLDOWN, FLAG_BASES, GAME_PORT, GAME_VERSION, GRAVITY,
    JUMP_SPEED, LEVEL_HEIGHT, MAP, MAX_HP, MAX_SHOT_RANGE, MODE_CTF, MOVE_SPEED, PROTOCOL_VERSION, RESPAWN_TIME,
    STEP_UP,
    TEAM_FUR, TEAM_NAMES, WALL_CHARS, GameMap, decode, encode, floor_at, ground_height,
    keep_apart, move_with_collision, set_map,
)

SEND_RATE = 30              # wysyłki pozycji na sekundę
MUZZLE_OFFSET = (0.32, -0.3, 0.98)   # wylot lufy względem oczu: w prawo, w górę, do przodu (broń + błysk)

BEAR_COLORS = [
    (139, 90, 43), (240, 240, 235), (60, 60, 60), (205, 133, 63),
    (120, 72, 40), (222, 184, 135), (95, 60, 35), (170, 110, 60),
]


# ---------------------------------------------------------------------------
# Wyszukanie serwera w sieci lokalnej (przed otwarciem okna)
# ---------------------------------------------------------------------------
def discover_server(timeout=3.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
        s.bind(("", DISCOVERY_PORT))
    except OSError:
        return None
    s.settimeout(0.3)
    end = pytime.time() + timeout
    while pytime.time() < end:
        try:
            data, addr = s.recvfrom(1024)
        except socket.timeout:
            continue
        msg = decode(data)
        if msg and msg.get("t") == "miski-ll":
            s.close()
            return addr[0], int(msg.get("port", GAME_PORT))
    s.close()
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

    host, port = args.host, args.port
    if host == "auto":
        print("Szukam serwera Miśki LL w sieci lokalnej...")
        found = discover_server()
        if found:
            host, port = found
            print(f"Znaleziono serwer: {host}:{port}")
        else:
            host = "127.0.0.1"
            print("Nie znaleziono serwera w LAN, próbuję 127.0.0.1")

    # Ursinę importujemy dopiero tutaj, żeby wyszukiwanie serwera działało bez okna.
    cfg = settings.load()
    first_run = not settings.exists()
    if args.okno:
        cfg["fullscreen"] = False
    elif args.fullscreen:
        cfg["fullscreen"] = True
    name = settings.clean_name(args.name) if args.name is not None else cfg["name"]
    run_game(host, port, cfg, name, first_run, args.screenshot)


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


def run_game(host, port, cfg, name, first_run, screenshot_path):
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

    # Świat budujemy dopiero, gdy serwer przyśle mapę (razem z powitaniem).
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

    def build_world():
        root = Entity()
        if grass_tex is not None:
            Entity(parent=root, model="plane", texture=grass_tex, color=color.white, shader=TRAWA_SHADER,
                   scale=(MAP.width, 1, MAP.height), position=(MAP.width / 2, 0, MAP.height / 2),
                   texture_scale=(MAP.width / GRASS_TILE, MAP.height / GRASS_TILE))
        else:
            Entity(parent=root, model="plane", texture="white_cube", color=rgb(LEVEL_COLORS[0]),
                   scale=(MAP.width, 1, MAP.height), position=(MAP.width / 2, 0, MAP.height / 2),
                   texture_scale=(MAP.width, MAP.height))

        def block_group(cells, height, texture, col, shader=None, inputs=None):
            if not cells:
                return
            group = Entity(parent=root)
            for ix, iy in cells:
                Entity(parent=group, model="cube", position=(ix + 0.5, height / 2, iy + 0.5),
                       scale=(1, height, 1))
            group.combine(include_normals=True)
            group.texture = texture
            group.color = col
            group.texture_scale = (1, max(1, round(height)))
            if shader is not None:
                group.shader = shader
                for key, value in (inputs or {}).items():
                    group.set_shader_input(key, value)

        # betonowa podłoga na ziemi (płyta 2 cm nad łąką, żeby nie migotała)
        if concrete_tex is not None:
            cells = [(ix, iy) for iy in range(MAP.height) for ix in range(MAP.width)
                     if MAP.floor_kind(ix, iy) == "c" and MAP.level(ix, iy) == 0 and MAP.cell(ix, iy) not in WALL_CHARS]
            block_group(cells, 0.02, concrete_tex, color.white, MUR_SHADER, {"aging": 0.0})
        # podwyższenia podłogi (piętra i schody): betonowy słupek od ziemi do poziomu
        for lvl in range(1, MAP.max_level() + 1):
            cells = [(ix, iy) for iy in range(MAP.height) for ix in range(MAP.width)
                     if MAP.level(ix, iy) == lvl and MAP.cell(ix, iy) not in WALL_CHARS]
            if concrete_tex is not None:
                block_group(cells, lvl * LEVEL_HEIGHT, concrete_tex, color.white, MUR_SHADER, {"moss_at": 0.535})
            else:
                block_group(cells, lvl * LEVEL_HEIGHT, "white_cube", rgb(LEVEL_COLORS[min(lvl, 6)]))
        wall_h = MAP.wall_height()
        for ch, style in WALL_STYLES.items():
            cells = [(ix, iy) for iy in range(MAP.height) for ix in range(MAP.width) if MAP.cell(ix, iy) == ch]
            block_group(cells, wall_h, style["texture"], style["color"], style.get("shader"), style.get("inputs"))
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
        root.walk = 0.0           # faza kroku (rośnie z przebytą drogą)
        root.speed = 0.0          # wygładzona prędkość pozioma
        root.last = None          # poprzednia pozycja (do liczenia prędkości)
        return root

    STRIDE = 1.25                 # tyle kratek miś przechodzi na jeden pełny cykl kroków

    def animate_bear(bear, dt, alive, airborne, pitch):
        """Chód i bieg (kończyny wahadłowo, ciało lekko podskakuje), skok (podkulone nogi)."""
        pos = bear.position
        if bear.last is None:
            bear.last = Vec3(pos)
        moved = math.hypot(pos.x - bear.last.x, pos.z - bear.last.z)
        bear.last = Vec3(pos)
        if moved > 1.5:                         # odrodzenie / teleport – to nie był krok
            moved = 0.0
        bear.speed += (moved / max(dt, 1e-3) - bear.speed) * min(1.0, dt * 10)
        if not alive:
            for joint in (*bear.legs, *bear.arms[:1]):
                joint.rotation_x = 0
            bear.body.rotation_z, bear.body.y = 85, 0.3
            return
        bear.body.rotation_z = 0
        amount = min(1.0, bear.speed / MOVE_SPEED)          # 0 = stoi, 1 = pełny bieg
        bear.walk += moved * 2 * math.pi / STRIDE
        swing = math.sin(bear.walk)
        gun_arm = bear.arms[1]
        gun_arm.rotation_x = -math.degrees(pitch) * 0.8      # celuje w górę i w dół
        if airborne:                                         # skok: nogi podkulone, wolna ręka w górze
            bear.legs[0].rotation_x, bear.legs[1].rotation_x = -40, 15
            bear.arms[0].rotation_x, bear.arms[0].rotation_z = -120, -20
            bear.body.y = 0.0
            bear.neck.rotation_x = 0
            return
        legs_amp = 38 * amount
        bear.legs[0].rotation_x = swing * legs_amp
        bear.legs[1].rotation_x = -swing * legs_amp
        bear.arms[0].rotation_x = -swing * 42 * amount
        bear.arms[0].rotation_z = -6 * amount
        gun_arm.rotation_x += swing * 5 * amount            # broń lekko kołysze się w biegu
        bear.body.y = abs(math.cos(bear.walk)) * 0.06 * amount
        bear.body.rotation_x = 8 * amount                    # w biegu miś pochyla się do przodu
        # na postoju: spokojny oddech i lekko kiwająca się głowa
        breath = math.sin(pytime.time() * 2.2 + id(bear) % 7)
        bear.neck.rotation_x = breath * 3 * (1 - amount)
        bear.neck.rotation_z = breath * 2 * (1 - amount)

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

    def make_base(team):
        x, y = FLAG_BASES[team]
        h = floor_at(x, y)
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
    # Pasek odrodzenia: pokazuje się po śmierci i kurczy do zera, gdy miś wraca do gry.
    respawn_bar_bg = Entity(parent=camera.ui, model="quad", color=color.rgba(0, 0, 0, 0.55), shader=KOLOR_SHADER,
                            scale=(0.62, 0.045), position=(0, -0.07), enabled=False)
    respawn_bar = Entity(parent=camera.ui, model="quad", color=color.rgb32(255, 215, 70), shader=KOLOR_SHADER,
                         origin=(-0.5, 0), scale=(0.6, 0.03), position=(-0.3, -0.07, -0.01), enabled=False)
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

    effects = ShotEffects(floor_height=lambda wx, wz: floor_at(wx, wz), on_burst=ball_burst)
    flash = Entity(parent=gun, model="quad", color=color.rgb32(255, 230, 120), scale=0.22, z=0.33,
                   shader=KOLOR_SHADER, enabled=False)

    # --- Sieć -----------------------------------------------------------
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setblocking(False)
    server = (host, port)

    def send(msg):
        try:
            sock.sendto(encode(msg), server)
        except OSError:
            pass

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
            self.x, self.y, self.z, self.vz = MAP.width / 2, MAP.height / 2, 0.0, 0.0
            self.grounded_z = 0.0      # wysokość podłogi, na której stoimy (-1 = w powietrzu)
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
            self.flags = {}            # powstaną, gdy serwer przyśle mapę
            self.bases = []
            self.world = None
            self.bees = None           # pszczółki przy plastrach miodu (po wczytaniu mapy)
            self.menu = None
            self.banned = False        # serwer nie wpuszcza nas z tym nickiem

        # --- odbiór stanu ---
        def poll_network(self):
            while True:
                try:
                    data, _ = sock.recvfrom(65536)
                except (BlockingIOError, ConnectionResetError):
                    break
                except OSError:
                    break
                msg = decode(data)
                if not msg:
                    continue
                t = msg.get("t")
                if t == "welcome":
                    if self.world is None and not self.load_map(msg.get("map")):
                        continue
                    self.my_id = msg["id"]
                    self.last_state = pytime.time()
                    self.banned = False
                elif t == "reject" and msg.get("ban"):
                    # zablokowany nick: wylatujemy z gry, dopóki miś nie dostanie innej nazwy
                    if self.world is not None:
                        self.reset_world("")
                    ban_text.text = str(msg.get("why") or "Zmień nazwę użytkownika!")
                    if not self.banned:
                        self.banned = True
                        self.open_menu()               # od razu pole „Nazwa misia” z napisem
                    status_text.text = "Naciśnij Esc i wpisz inną nazwę misia."
                elif t == "reject":
                    status_text.text = "Serwer odrzucił połączenie: " + str(msg.get("why"))
                elif t == "restart":
                    if self.world is not None:
                        self.reset_world("Serwer uruchamia się ponownie z nowymi ustawieniami...")
                elif t == "state":
                    self.apply_state(msg)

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
            self.my_id, self.alive, self.spawn_id = None, False, -1
            self.next_hello = pytime.time() + 1.0
            self.last_state = 0.0
            status_text.text = text

        def load_map(self, data):
            """Buduje świat z mapy przysłanej przez serwer."""
            try:
                set_map(GameMap.from_dict(data or {}))
            except ValueError as exc:
                status_text.text = f"Serwer przysłał błędną mapę: {exc}"
                return False
            self.world = build_world()
            # pszczółki: domki na każdej ścianie z plastrem miodu, która wychodzi na wolne pole
            homes = []
            for iy in range(MAP.height):
                for ix in range(MAP.width):
                    if MAP.cell(ix, iy) != "M":
                        continue
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        if MAP.cell(ix + dx, iy + dy) not in WALL_CHARS:
                            homes.append((ix + 0.5 + dx * 0.52, iy + 0.5 + dy * 0.52, dx, dy))
            self.bees = Bees(homes, lambda x, y: MAP.cell(int(math.floor(x)), int(math.floor(y))) not in WALL_CHARS,
                             floor_at, MAP.wall_height()) if homes else None
            if len(FLAG_BASES) == 2:
                self.flags = {0: make_flag(0), 1: make_flag(1)}
                self.bases = [make_base(0), make_base(1)]
            print(f"Mapa: {MAP.name} ({MAP.width}x{MAP.height})", flush=True)
            return True

        def apply_state(self, msg):
            if self.world is None:
                return
            self.last_state = pytime.time()
            self.players = msg.get("p", [])
            self.mode = msg.get("m", "")
            is_ctf = self.mode == MODE_CTF
            self.ctf = {"fl": msg.get("fl", []), "ts": msg.get("ts", [0, 0]),
                        "lim": msg.get("lim", 0), "win": msg.get("win", -1)} if is_ctf else {}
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
                self.targets[pid] = (pl["x"], pl["y"], pl.get("z", 0.0), pl["a"], pl["al"], pl.get("p", 0.0))
            for pid in list(self.bears):
                if pid not in present:
                    destroy(self.bears.pop(pid))
                    self.targets.pop(pid, None)
            feed_text.text = "\n".join(msg.get("ev", []))
            for sh in msg.get("sh", []):
                key = (sh["o"], sh["x"], sh["y"], sh["a"], sh["p"])
                if key in self.seen_shots:
                    continue
                self.seen_shots[key] = pytime.time()
                self.draw_tracer(sh)

        def apply_own(self, pl):
            if pl["sp"] != self.spawn_id:   # odrodzenie: serwer ustawia pozycję
                self.spawn_id = pl["sp"]
                self.x, self.y, self.a = pl["x"], pl["y"], pl["a"]
                self.z, self.vz, self.p = ground_height(self.x, self.y), 0.0, 0.0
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

        # --- pętla klatki ---
        def update(self):
            now = pytime.time()
            dt = min(utime.dt, 0.1)
            self.poll_network()
            if self.my_id is None and now >= self.next_hello:
                send({"t": "hello", "v": PROTOCOL_VERSION, "name": self.name})
                self.next_hello = now + 0.5
            ban_text.enabled = self.banned and not self.menu_open()
            if self.menu is not None:
                self.menu.ban_note.text = ban_text.text + "  Wpisz inną nazwę:" if self.banned else ""
            connected = self.my_id is not None and now - self.last_state < 2.0
            if connected:
                status_text.text = f"Serwer {host}:{port}   graczy: {len(self.players)}"
            elif self.my_id is not None:
                status_text.text = "Brak odpowiedzi serwera..."
                if now - self.last_state > 8.0 and self.world is not None:   # serwer zamknięty i otwarty na nowo?
                    self.reset_world("Brak odpowiedzi serwera – próbuję połączyć się ponownie...")

            if look.captured and not app.win.getProperties().getForeground():
                self.open_menu()                       # Alt+Tab: oddaj kursor systemowi
            dx, dy = look.delta()
            if dx or dy:
                k = math.radians(settings.DEG_PER_PIXEL * cfg["sensitivity"])
                self.a -= dx * k
                self.p -= dy * k * (-1 if cfg["invert_y"] else 1)
                self.p = max(-1.4, min(1.4, self.p))
            playing = look.captured

            if self.alive:
                fwd = held_keys["w"] - held_keys["s"]
                side = held_keys["d"] - held_keys["a"]
                if playing and (fwd or side):
                    ca, sa = math.cos(self.a), math.sin(self.a)
                    dx = ca * fwd + sa * side
                    dy = sa * fwd - ca * side
                    n = math.hypot(dx, dy)
                    step = MOVE_SPEED * dt / n
                    self.x, self.y = move_with_collision(self.x, self.y, dx * step, dy * step, self.z)
                # nie wchodź na inne misie (także gdy to one podchodzą do Ciebie)
                others = [(t[0], t[1], t[2]) for pid, t in self.targets.items() if pid != self.my_id and t[4]]
                px, py = keep_apart(self.x, self.y, self.z, others)
                if (px, py) != (self.x, self.y):
                    self.x, self.y = move_with_collision(self.x, self.y, px - self.x, py - self.y, self.z)
                # pionowo: wejście na stopień, zejście po schodach, spadanie i skok
                ground = ground_height(self.x, self.y)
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
                self.grounded_z = ground if self.z <= ground + 1e-6 else -1.0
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
                airborne = tz - floor_at(tx, ty) > 0.12
                animate_bear(bear, dt, alive, airborne, tp)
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
                    h = floor_at(f["x"], f["y"])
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
            dead = self.my_id is not None and not self.alive and self.ctf.get("win", -1) < 0
            self.respawn_left = max(0.0, self.respawn_left - dt)
            respawn_bar_bg.enabled = respawn_bar.enabled = dead and self.respawn_left > 0
            if respawn_bar.enabled:
                respawn_bar.scale_x = 0.6 * min(1.0, self.respawn_left / self.respawn_total)
            hp_text.text = f"HP {self.hp}"
            hp_text.color = color.white if self.hp > 34 else color.red
            me = next((pl for pl in self.players if pl["id"] == self.my_id), None)
            if me:
                score_text.text = f"Fragi {me['s']}   Zgony {me['d']}"
            if self.ctf.get("win", -1) >= 0:
                center_text.text = f"Misie {TEAM_NAMES[self.ctf['win']].lower()} wygrywają rundę!\nZa chwilę nowa runda..."
            elif self.my_id is not None and not self.alive:
                center_text.text = f"Twój miś padł!\nWracasz za {math.ceil(self.respawn_left)} s"
            elif self.menu_open():
                center_text.text = ""
            elif self.banned:
                center_text.text = "Esc – menu: tam zmienisz nazwę misia"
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
                team_score_text.text = flag_text.text = team_text.text = info_text.text = ""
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

        # --- menu ustawień ---
        def menu_open(self):
            return self.menu is not None and self.menu.enabled

        def open_menu(self):
            look.capture(False)
            for t in (feed_text, flag_text, team_score_text, info_text):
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

    class SettingsMenu(Entity):
        """Menu pod klawiszem Esc. Każda zmiana od razu trafia do pliku ustawień."""

        def __init__(self, game):
            super().__init__(parent=camera.ui, z=-5)
            self.game = game
            Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.88), scale=(0.95, 0.9), z=1)
            Text("Miśki LL – ustawienia", parent=self, y=0.39, origin=(0, 0), scale=2)
            self.ban_note = Text("", parent=self, y=0.325, origin=(0, 0), scale=1.2, color=color.red)
            Text("Nazwa misia:", parent=self, x=-0.4, y=0.27, origin=(-0.5, 0))
            self.name_field = InputField(parent=self, default_value=game.name or cfg["name"], character_limit=settings.NAME_LIMIT,
                                         x=0.08, y=0.27, scale=(0.5, 0.06))
            self.name_field.submit_on = ["enter"]
            self.name_field.on_submit = self.commit_name
            self.sens = Slider(settings.SENS_MIN, settings.SENS_MAX, default=cfg["sensitivity"], step=0.05,
                               text="Czułość myszy", dynamic=True, parent=self, x=-0.15, y=0.17, scale=1.1)
            self.sens.on_value_changed = self.sens_changed
            self.fov = Slider(settings.FOV_MIN, settings.FOV_MAX, default=cfg["fov"], step=1,
                              text="Pole widzenia", dynamic=True, parent=self, x=-0.15, y=0.08, scale=1.1)
            self.fov.on_value_changed = self.fov_changed
            self.invert_btn = Button(parent=self, text="", scale=(0.42, 0.06), x=-0.22, y=-0.02,
                                     on_click=self.toggle_invert)
            self.fullscreen_btn = Button(parent=self, text="", scale=(0.42, 0.06), x=0.22, y=-0.02,
                                         on_click=self.toggle_fullscreen)
            self.res_btn = Button(parent=self, text="", scale=(0.86, 0.06), y=-0.1, on_click=self.next_resolution)
            Button(parent=self, text="Wróć do gry (Esc)", color=color.rgb32(60, 130, 60), scale=(0.42, 0.07),
                   x=-0.22, y=-0.21, on_click=game.close_menu)
            Button(parent=self, text="Wyjdź z gry", color=color.rgb32(150, 50, 40), scale=(0.42, 0.07),
                   x=0.22, y=-0.21, on_click=self.quit)
            self.hint = Text("", parent=self, y=-0.34, origin=(0, 0), scale=0.8, color=color.light_gray)

        def refresh(self):
            self.invert_btn.text = "Odwrócona oś Y: " + ("TAK" if cfg["invert_y"] else "NIE")
            self.fullscreen_btn.text = "Pełny ekran (F11): " + ("TAK" if cfg["fullscreen"] else "NIE")
            self.res_btn.text = "Rozdzielczość: " + resolution_label(cfg["resolution"]) + "  (kliknij, by zmienić)"
            self.hint.text = ("Ustawienia zapisują się same w pliku:\n" + settings.settings_path())
            if not self.game.name:
                self.name_field.active = True     # pierwsze uruchomienie: od razu wpisz nazwę

        def commit_name(self):
            self.game.set_name(self.name_field.text)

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
            from common import cast_ray  # noqa: F811
            others = [(pl["x"], pl["y"]) for pl in game.players if pl["id"] != game.my_id]
            targets = [FLAG_BASES[1 - game.team]] if game.team is not None else others[:1]
            for tx, ty in targets:
                for ang in [i * math.pi / 8 for i in range(16)]:
                    if cast_ray(tx, ty, ang)[0] > 3.3:
                        game.x, game.y = tx + math.cos(ang) * 3, ty + math.sin(ang) * 3
                        game.a, game.p = ang + math.pi, -0.15
                        return
        invoke(face_other, delay=2.5)

        # Tryb testowy: ustaw kamerę, zrób zrzut i zakończ.
        def shot():
            from panda3d.core import Filename
            app.win.saveScreenshot(Filename.fromOsSpecific(screenshot_path))
            print("Zapisano zrzut:", screenshot_path, flush=True)
            send({"t": "bye"})
            application.quit()
        invoke(shot, delay=4)

    app.run()


if __name__ == "__main__":
    main()
