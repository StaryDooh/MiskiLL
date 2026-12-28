"""Modele broni i misiów Miśki LL (0.0.6.31: wyjęte z client.py).

Wszystkie modele są z prostych brył Ursiny (kostki, kule, rurki) z KOLOR_SHADER. Stałe na górze (wylot lufy,
wielkość psikacza, kolory misiów) nie potrzebują Ursiny – client.py bierze je przy starcie. Funkcje modeli działają
dopiero po init(), które gra woła po utworzeniu okna Ursiny (tak jak efekty.py).
"""
import math
import random

from common import (BAZOOKA_CHAR, HEALTH_CHAR, RIFLE_CHAR, SHOTGUN_CHAR, SMG_CHAR, SNIPER_CHAR, TEAM_FUR,
                    WEAPON_BAZOOKA, WEAPON_PISTOL, WEAPON_RIFLE, WEAPON_SHOTGUN, WEAPON_SMG, WEAPON_SNIPER)

# --- Wymiary (w układzie modelu: z = do przodu, y = w górę) – też dla widoku z pierwszej osoby w client.py ---
PISTOL_SCALE = 0.51                  # 0.0.6.4: -40% (był wielki jak karabin), 0.0.6.5: jeszcze -15%
RIFLE_MUZZLE_Z = 0.56                 # wylot lufy karabinu w jego własnym układzie
RIFLE_BARREL_Y = 0.045
SHOTGUN_MUZZLE_Z = 0.42               # wylot lufy strzelby w jej własnym układzie (z do przodu)
SHOTGUN_BARREL_Y = 0.032
SMG_MUZZLE_Z = 0.33                   # wylot lufy polewaczki w jej własnym układzie
SMG_BARREL_Y = 0.015
BAZOOKA_TUBE = 0.17                   # średnica rury (kula bazi ma podobną wielkość)
BAZOOKA_MUZZLE_Z = 0.42
SNIPER_MUZZLE_Z = 0.7
SNIPER_BARREL_Y = 0.0

BEAR_COLORS = [
    # 0.4.0.1: brązy jaśniejsze (najciemniejszy był 95, 60, 35), bo ciemne misie ginęły na tle ścian
    # 0.4.0.4: beżowy miś (228, 192, 144) jest miodowożółty, bo ginął na tle jasnych desek
    (200, 138, 76), (240, 240, 235), (60, 60, 60), (222, 150, 74),
    (184, 116, 70), (250, 200, 72), (172, 120, 82), (212, 156, 98),
]

Entity = Mesh = Text = Vec3 = color = KOLOR_SHADER = shared_model = None   # ustawiane w init()
TEAM_TAG_COLORS = None     # kolory nicków nad misiami drużyn (init)


def init():
    """Wczytuje Ursinę i efekty (wołać po utworzeniu okna gry)."""
    global Entity, Mesh, Text, Vec3, color, KOLOR_SHADER, shared_model, TEAM_TAG_COLORS
    from ursina import Entity, Mesh, Text, Vec3, color
    from efekty import KOLOR_SHADER, shared_model
    TEAM_TAG_COLORS = [color.rgb32(255, 200, 140), color.rgb32(170, 220, 255)]


def rgb(c, k=1.0):
    return color.rgb32(int(min(255, c[0] * k)), int(min(255, c[1] * k)), int(min(255, c[2] * k)))


def parts(root):
    """Pomocnicy budowy broni (wspólni dla wszystkich modeli): box (kostka), ball (kula), tube (rurka), disc (krążek).
    col – kolor (r, g, b), parent – domyślnie root; reszta (x, y, z, rotation...) idzie do Entity."""
    def box(col, scale, parent=root, **pos):
        return Entity(parent=parent, model="cube", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

    def ball(col, scale, parent=root, **pos):
        return Entity(parent=parent, model="sphere", color=color.rgb32(*col), scale=scale, shader=KOLOR_SHADER, **pos)

    def tube(col, diameter, length, parent=root, **pos):
        # każda rurka ma własną siatkę (jedną wspólną Ursina przepięłaby tylko do ostatniej)
        return Entity(parent=parent, model=tube_mesh(), color=color.rgb32(*col),
                      scale=(diameter, diameter, length), shader=KOLOR_SHADER, **pos)

    def disc(col, diameter, parent=root, **pos):
        return Entity(parent=parent, model="circle", color=color.rgb32(*col), scale=diameter, double_sided=True,
                      shader=KOLOR_SHADER, **pos)

    return box, ball, tube, disc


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


# --- Bryły świata (ściany, podłogi, podwyższenia) ---------------------
def blocks_mesh(cells, y0, y1):
    """Jedna siatka z prostopadłościanów 1×1 na kratkach cells, od wysokości y0 do y1 (0.1.3.5).

    Ścianki między sąsiednimi kratkami tej samej bryły są niewidoczne, więc ich nie ma."""
    # (sąsiad, za którym ścianka jest niewidoczna; normalna; rogi: x, góra?, z)
    faces = (
        ((0, -1), (0, 0, -1), ((0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0))),
        ((0, 1), (0, 0, 1), ((1, 0, 1), (0, 0, 1), (0, 1, 1), (1, 1, 1))),
        ((-1, 0), (-1, 0, 0), ((0, 0, 1), (0, 0, 0), (0, 1, 0), (0, 1, 1))),
        ((1, 0), (1, 0, 0), ((1, 0, 0), (1, 0, 1), (1, 1, 1), (1, 1, 0))),
        (None, (0, 1, 0), ((0, 1, 0), (1, 1, 0), (1, 1, 1), (0, 1, 1))),
        (None, (0, -1, 0), ((0, 0, 1), (1, 0, 1), (1, 0, 0), (0, 0, 0))),
    )
    corner_uvs = ((0, 0), (1, 0), (1, 1), (0, 1))
    present = set(cells)
    verts, tris, norms, uvs = [], [], [], []
    for ix, iy in cells:
        for side, normal, corners in faces:
            if side is not None and (ix + side[0], iy + side[1]) in present:
                continue
            i = len(verts)
            verts += [(ix + x, y1 if up else y0, iy + z) for x, up, z in corners]
            norms += [normal] * 4
            uvs += corner_uvs
            tris += (i, i + 1, i + 2, i + 2, i + 3, i)
    return Mesh(vertices=verts, triangles=tris, normals=norms, uvs=uvs)


def rails_mesh(rails):
    """Jedna siatka z murków dachu (GameMap.rails): prostopadłościany bez spodu, bo stoją na dachu (0.4.0.3)."""
    verts, tris, norms, uvs = [], [], [], []
    for _, _, x0, z0, x1, z1, y0, y1 in rails:
        for normal, corners in (
                ((0, 0, -1), ((x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0))),
                ((0, 0, 1), ((x1, y0, z1), (x0, y0, z1), (x0, y1, z1), (x1, y1, z1))),
                ((-1, 0, 0), ((x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1))),
                ((1, 0, 0), ((x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0))),
                ((0, 1, 0), ((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)))):
            i = len(verts)
            verts += corners
            norms += [normal] * 4
            uvs += ((0, 0), (1, 0), (1, 1), (0, 1))
            tris += (i, i + 1, i + 2, i + 2, i + 3, i)
    return Mesh(vertices=verts, triangles=tris, normals=norms, uvs=uvs)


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

    box, ball, tube, disc = parts(root)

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

    box, ball, tube, disc = parts(root)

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

    box, ball, tube, disc = parts(root)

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

    box, ball, tube, disc = parts(root)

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

    box, ball, tube, disc = parts(root)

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

    box, ball, tube, disc = parts(root)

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

    # 0.0.6.27: części, które nie ruszają się względem siebie, są jedną bryłą na każdy staw (tułów, każda noga,
    # głowa, każda ręka) – zamiast ok. 30 osobnych brył misia jest 6 (+ broń). Bryły składane są raz dla danego
    # koloru futra i kopiowane (efekty.shared_model). Wygląd ten sam.
    key = tuple(fur)

    def solid(name, build, parent, **kw):
        return shared_model(("miś-" + name, key), build, parent, KOLOR_SHADER, **kw)

    def torso(h):                         # tułów: okrągły brzuszek, szerszy na dole
        part(h, scale=(0.62, 0.62, 0.5), y=0.66)
        part(h, scale=(0.5, 0.42, 0.42), y=0.92)
        part(h, col=light, scale=(0.38, 0.42, 0.12), y=0.64, z=0.17)
        part(h, col=dark, scale=0.12, y=0.6, z=-0.25)                     # ogonek

    def leg(h):                           # udo + stopa z jasną poduszeczką (względem biodra)
        part(h, scale=(0.24, 0.36, 0.25), y=-0.16)
        part(h, scale=(0.22, 0.12, 0.3), y=-0.4, z=0.05)
        part(h, col=light, scale=(0.15, 0.08, 0.04), y=-0.4, z=0.19)

    def head(h):                          # duża, okrągła, z pyszczkiem, noskiem, oczkami i uszkami
        part(h, scale=(0.52, 0.48, 0.48), y=0.18)
        part(h, scale=(0.4, 0.3, 0.36), y=0.08)                            # policzki
        part(h, col=light, scale=(0.26, 0.18, 0.2), y=0.1, z=0.2)          # pyszczek
        part(h, col=ink, scale=(0.1, 0.07, 0.07), y=0.16, z=0.3)           # nosek
        part(h, col=ink, scale=(0.08, 0.02, 0.02), y=0.04, z=0.29)         # uśmiech
        for side in (-1, 1):
            part(h, col=ink, scale=(0.07, 0.08, 0.05), x=0.11 * side, y=0.25, z=0.2)          # oczko
            part(h, col=color.white, scale=0.025, x=0.11 * side + 0.012, y=0.27, z=0.225)    # błysk
            part(h, scale=(0.17, 0.17, 0.09), x=0.19 * side, y=0.39)                         # ucho
            part(h, col=light, scale=(0.1, 0.1, 0.05), x=0.19 * side, y=0.38, z=0.03)

    def gun_arm(h):                       # prawa ręka wyciągnięta do przodu (trzyma broń)
        part(h, scale=(0.15, 0.15, 0.34), z=0.12, y=-0.06)
        part(h, scale=0.15, z=0.3, y=-0.08)

    def free_arm(h):                      # lewa ręka w dół
        part(h, scale=(0.15, 0.36, 0.15), y=-0.16)
        part(h, scale=0.15, y=-0.34, z=0.02)

    root = Entity()
    body = Entity(parent=root)            # całe ciało: przechylane przy śmierci, bujane w biegu
    solid("tułów", torso, body)
    # nogi (staw w biodrze)
    legs = []
    for side in (-1, 1):
        hip = Entity(parent=body, x=0.15 * side, y=0.46)
        solid("noga", leg, hip)
        legs.append(hip)
    # głowa (staw w szyi)
    neck = Entity(parent=body, y=1.05)
    solid("głowa", head, neck)
    # ręce (staw w barku). Prawa trzyma kolorowy pistolecik i celuje tam, gdzie patrzy miś.
    arms = []
    for side in (-1, 1):
        shoulder = Entity(parent=body, x=0.29 * side, y=0.98)
        if side == 1:
            solid("ręka z bronią", gun_arm, shoulder)
            root_pistol = shared_model("miś-psikacz", lambda h: make_pistol(h, z=0.36, y=0.04, scale=0.8 * PISTOL_SCALE),
                                       shoulder, KOLOR_SHADER)      # jedna bryła (0.0.6.26)
            root_shoulder = shoulder
        else:
            solid("ręka", free_arm, shoulder)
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
        # 0.0.6.26: jedna bryła zamiast ok. 40 części (mniej pracy dla karty graficznej)
        bear.guns[weapon] = shared_model(("miś", weapon), lambda h, make=make, place=place: make(h, detail=False, **place),
                                         bear.shoulder, KOLOR_SHADER)
    bear.pistol.enabled = weapon == WEAPON_PISTOL
    for w, model in bear.guns.items():
        model.enabled = w == weapon

# --- Broń na podłodze (do podniesienia) -------------------------------
def turned_mesh(profile, slices=24, start=0, step=1):
    """Bryła toczona wokół osi y (np. beczułka): profile to [(wysokość, promień)] od dołu do góry.
    start, step – które z wąskich pionowych pasków zrobić (np. co drugi, żeby klepki miały dwa kolory)."""
    verts, norms, tris = [], [], []
    for i in range(start, slices, step):
        for (y0, r0), (y1, r1) in zip(profile, profile[1:]):
            n = len(verts)
            for ang in (2 * math.pi * i / slices, 2 * math.pi * (i + 1) / slices):
                for y, r in ((y0, r0), (y1, r1)):
                    verts.append(Vec3(math.cos(ang) * r, y, math.sin(ang) * r))
                    size = math.hypot(y1 - y0, r1 - r0)
                    norms.append(Vec3(math.cos(ang) * (y1 - y0) / size, (r0 - r1) / size, math.sin(ang) * (y1 - y0) / size))
            tris += [n, n + 2, n + 1, n + 1, n + 2, n + 3]
    return Mesh(vertices=verts, triangles=tris, normals=norms)


def make_honey_barrel(parent, detail=True, **kw):
    """Beczułka z miodkiem (0.2.2.3): drewniane klepki, dwie obręcze, miód wylewający się górą i drewniany nabierak.
    Stoi na ziemi: dno jest na y = 0."""
    root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
    _, ball, tube, _ = parts(root)
    honey, shine = (255, 176, 20), (255, 214, 90)

    def turned(col, profile, **which):
        Entity(parent=root, model=turned_mesh(profile, **which), color=color.rgb32(*col), shader=KOLOR_SHADER)

    def radius(y):                                       # beczułka jest najgrubsza w połowie wysokości
        return 0.205 - 0.055 * ((y - 0.23) / 0.23) ** 2

    staves = [(0.46 * i / 8, radius(0.46 * i / 8)) for i in range(9)]
    turned((176, 112, 56), staves, start=0, step=2)
    turned((150, 92, 44), staves, start=1, step=2)
    for y in (0.09, 0.37):                               # obręcze
        turned((92, 96, 104), [(y - 0.022, radius(y - 0.022)), (y - 0.022, radius(y - 0.022) + 0.009),
                               (y + 0.022, radius(y + 0.022) + 0.009), (y + 0.022, radius(y + 0.022))])
    ball(honey, (0.315, 0.09, 0.315), y=0.46)            # miód z górką
    for ang, length in ((0.3, 0.17), (1.2, 0.09), (2.2, 0.21), (3.3, 0.11), (4.1, 0.18), (5.3, 0.13)):
        x, z = math.cos(ang), math.sin(ang)              # zacieki: dłuższe i krótsze, z kroplą na końcu
        count = round(length / 0.04) + 1
        for i in range(count):                           # kulki jedna przy drugiej, po krzywiźnie beczułki
            y = 0.45 - length * i / (count - 1)
            last = i == count - 1
            ball(honey, (0.066, 0.08, 0.066) if last else (0.052, 0.13, 0.052), x=x * (radius(y) - 0.004), y=y, z=z * (radius(y) - 0.004))
    ball(shine, (0.1, 0.02, 0.07), x=-0.06, y=0.5, z=-0.05)
    stick = Entity(parent=root, x=0.03, y=0.49, z=0.02, rotation_z=24, rotation_x=-14)      # nabierak
    tube((206, 160, 100), 0.026, 0.3, parent=stick, y=0.1, rotation_x=90)
    for i in range(3):
        ball((222, 178, 116), (0.085, 0.03, 0.085), parent=stick, y=0.21 + i * 0.032)
    return root


HIVE_STRAW = {"1": (240, 190, 70), "2": (238, 146, 58)}     # ul A jest żółty, ul B pomarańczowy


def make_hive(parent, kind, **kw):
    """Ul (0.3.0.0): słomiana kopułka z wałków na drewnianej podstawce, z wejściem i zaciekami miodu; dno na y = 0,
    wysokość common.HIVE_HEIGHT. kind – znak kratki ('1' = A, '2' = B)."""
    root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)
    box, ball, _, _ = parts(root)
    straw = HIVE_STRAW[kind]
    dark = tuple(int(c * 0.8) for c in straw)
    box((120, 78, 40), (0.94, 0.1, 0.94), y=0.05)
    for x in (-0.36, 0.36):
        for z in (-0.36, 0.36):
            box((92, 58, 30), (0.14, 0.12, 0.14), x=x, y=0.02, z=z)

    def radius(y):                                       # kopułka: prawie prosta na dole, zaokrąglona u góry
        k = max(0.0, (y - 0.45) / 1.1)
        return 0.46 * math.sqrt(max(0.0, 1.0 - k * k))

    rolls = 9
    for i in range(rolls):                               # wałki słomy, na zmianę jaśniejsze i ciemniejsze
        low, high = 0.1 + 1.45 * i / rolls, 0.1 + 1.45 * (i + 1) / rolls
        r0, r1 = radius(low), radius(high)
        profile = [(low, r0 * 0.93), (low + 0.3 * (high - low), max(r0, r1) * 1.0), (low + 0.7 * (high - low), (r0 + r1) / 2 * 1.02),
                   (high, r1 * 0.93)]
        Entity(parent=root, model=turned_mesh(profile), color=color.rgb32(*(straw if i % 2 else dark)), shader=KOLOR_SHADER)
    ball(straw, (0.16, 0.1, 0.16), y=1.55)
    for ang in range(4):                                 # wejście z każdej strony – widać, skąd latają pszczoły
        x, z = math.cos(ang * math.pi / 2), math.sin(ang * math.pi / 2)
        ball((58, 34, 16), (0.2, 0.17, 0.2), x=x * 0.395, y=0.33, z=z * 0.395)
        ball((255, 176, 20), (0.13, 0.05, 0.13), x=x * 0.43, y=0.235, z=z * 0.43)
        ball((255, 190, 40), (0.06, 0.16, 0.06), x=x * 0.452, y=0.17, z=z * 0.452)
    return root


def make_bomb(parent, **kw):
    """Bomba (0.3.0.0): okrągła, granatowa, z uśmiechem, lontem i czerwoną lampką (root.lamp – gra nią mruga). Środek na y = 0.17."""
    root = Entity(parent=parent, shader=KOLOR_SHADER, **kw)

    def body(h):
        _, ball, tube, _ = parts(h)
        ball((46, 52, 84), 0.34, y=0.17)
        ball((120, 128, 170), (0.08, 0.06, 0.05), x=-0.08, y=0.27, z=0.1)
        tube((235, 150, 40), 0.35, 0.05, y=0.17, rotation_x=90)
        tube((90, 94, 110), 0.12, 0.06, y=0.345, rotation_x=90)
        tube((214, 190, 140), 0.03, 0.12, y=0.42, x=0.02, rotation_x=90, rotation_z=20)
    shared_model("bomba", body, root, KOLOR_SHADER)
    root.lamp = Entity(parent=root, model="sphere", color=color.rgb32(255, 50, 40), scale=0.09, x=0.045, y=0.5, shader=KOLOR_SHADER)
    return root


PICKUP_MODELS = {HEALTH_CHAR: make_honey_barrel, SHOTGUN_CHAR: make_shotgun, RIFLE_CHAR: make_rifle, SMG_CHAR: make_smg, BAZOOKA_CHAR: make_bazooka,
                 SNIPER_CHAR: make_sniper}

