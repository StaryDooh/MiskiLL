"""Efekty strzałów: kolorowe kulki lecące z lufy i ich rozpad na kawałki po trafieniu.

To wyłącznie oprawa graficzna po stronie gracza. O trafieniu dalej decyduje serwer
(strzał natychmiastowy), a kulka tylko pokazuje, dokąd poleciał strzał.

KOLOR_SHADER: kolory efektów (i broni) rysujemy własnym prostym shaderem.
Bez shadera (shader=None) Panda3D używa starego "stałego potoku" OpenGL, który mnoży
kolor przez kolory wierzchołków modelu i bywa różnie obsługiwany przez sterowniki –
na Windowsie kulki wychodziły przez to czarne (0.0.0.9). Ten shader bierze tylko kolor
encji (p3d_ColorScale) i lekko przyciemnia boki, żeby kulka wyglądała na okrągłą.
"""
import colorsys
import math
import os
import random

from ursina import Entity, Vec2, Vec3, color, destroy
from ursina.shader import Shader

KOLOR_SHADER = Shader(name="miski_kolor_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
in vec3 p3d_Normal;
out vec2 texcoord;
out vec3 world_normal;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    texcoord = p3d_MultiTexCoord0;
    world_normal = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
in vec2 texcoord;
in vec3 world_normal;
out vec4 fragColor;

void main() {
    float shade = clamp(0.82 + 0.28 * world_normal.y, 0.6, 1.0);
    vec4 c = texture(p3d_Texture0, texcoord) * p3d_ColorScale;
    fragColor = vec4(c.rgb * shade, c.a);
}
""", geometry="")

# Shader łąki: tekstura trawy powtarzana texture_scale razy (shader basic_lighting z Ursiny
# nie obsługuje powtarzania). Duże, rozmyte plamy jaśniejszej i ciemniejszej zieleni rozbijają
# widoczny wzór kafelków, a delikatna mgiełka w oddali dodaje głębi.
TRAWA_SHADER = Shader(name="miski_trawa_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform vec2 texture_scale;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 uv;
out float view_dist;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uv = p3d_MultiTexCoord0 * texture_scale;
    view_dist = length((p3d_ModelViewMatrix * p3d_Vertex).xyz);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
in vec2 uv;
in float view_dist;
out vec4 fragColor;

void main() {
    vec3 c = texture(p3d_Texture0, uv).rgb;
    // duże plamy jaśniejszej/ciemniejszej łąki: ta sama tekstura, mocno rozmyta (wysoki poziom mipmapy)
    vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.21 + vec2(0.37, 0.71);
    float patch = texture(p3d_Texture0, uv2, 6.0).g;
    c *= mix(0.8, 1.2, smoothstep(0.6, 0.68, patch)) * p3d_ColorScale.rgb;
    float haze = clamp((view_dist - 18.0) / 60.0, 0.0, 0.35);
    c = mix(c, vec3(0.62, 0.78, 0.6), haze);
    fragColor = vec4(c, 1.0);
}
""", geometry="", default_input={"texture_scale": Vec2(1, 1)})

# Shader starych ścian i betonu (ceglany mur, stare deski, plaster miodu, beton): współrzędne tekstury liczone ze współrzędnych świata (każda ściana
# dostaje cegły w tej samej skali, niezależnie od wysokości bloku – bez rozciągania),
# cieniowanie jak w basic_lighting oraz zawilgocenie i mech przy samej ziemi.
MUR_SHADER = Shader(name="miski_mur_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
out vec3 world_pos;
out vec3 world_normal;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    world_pos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    world_normal = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform float tile_size;
uniform float aging;          // 1 = stara ściana (wilgoć i mech przy ziemi), 0 = bez
uniform float moss_at;        // próg mchu (zależy od jasności zieleni w teksturze)
in vec3 world_pos;
in vec3 world_normal;
out vec4 fragColor;

void main() {
    vec3 n = abs(world_normal);
    vec2 uv;
    if (n.y > 0.5) uv = world_pos.xz;                 // wierzch muru
    else if (n.x > n.z) uv = vec2(world_pos.z, world_pos.y);
    else uv = vec2(world_pos.x, world_pos.y);
    uv /= tile_size;
    vec3 c = texture(p3d_Texture0, uv).rgb * p3d_ColorScale.rgb;

    // cieniowanie ścian według kierunku (jak basic_lighting_shader)
    vec3 l = world_normal * 0.5 + 0.5;
    c *= 0.21 * l.r + 0.71 * l.g + 0.07 * l.b + 0.1;

    // stara ściana: ciemniejsza i wilgotna przy ziemi, a tam gdzieniegdzie mech
    float side = n.y > 0.5 ? 0.0 : 1.0;
    float low = aging * side * (1.0 - smoothstep(0.0, 0.9, world_pos.y));
    c *= 1.0 - 0.3 * low;
    float spots = texture(p3d_Texture0, uv * 0.37 + vec2(0.13, 0.57), 5.0).g;
    float moss = low * smoothstep(moss_at - 0.02, moss_at + 0.02, spots);
    c = mix(c, vec3(0.26, 0.36, 0.13) * (0.7 + 0.6 * texture(p3d_Texture0, uv * 3.0).g), moss * 0.75);
    fragColor = vec4(c, 1.0);
}
""", geometry="", default_input={"tile_size": 1.0, "aging": 1.0, "moss_at": 0.29})

BALL_SPEED = 38.0          # jednostki mapy na sekundę
BALL_SIZE = 0.08           # 0.0.5.0: kulki o połowę mniejsze (było 0.16)
RIFLE_BALL_SIZE = 0.06     # 0.0.6.4: kulki karabinu szturmowego (serie – trochę mniejsze)
PELLET_SIZE = RIFLE_BALL_SIZE   # 0.0.6.14: kulki śrutu jak w szturmaku (było 0.045)
SMG_BALL_SIZE = RIFLE_BALL_SIZE # 0.0.6.14: kulki polewaczki jak w szturmaku (było 0.045)
BAZOOKA_BALL_SIZE = 0.22   # wielka kula bazi (0.0.6.14: +10%, było 0.2)
FRAGMENT_SIZE = RIFLE_BALL_SIZE # odłamki kuli bazi (0.0.6.14: jak kulki szturmaka, było 0.07)
PIECES = 9                 # na ile kawałków rozpada się kulka
PIECE_LIFE = 0.75          # sekundy życia kawałka
PIECE_GRAVITY = 14.0
MAX_PIECES = 260           # bezpiecznik na wypadek bardzo gęstej strzelaniny

GOLDEN = 0.618033988749895   # krok odcienia: kolejne kulki mają wyraźnie różne kolory


def vivid_color(state=[random.random()]):
    """Pełny, nasycony kolor kulki (bez szarości, bieli, czerni, pasteli i bardzo ciemnych/jasnych).

    Odcień przesuwa się przy każdym strzale o „złoty” krok, więc dwie kolejne kulki
    nigdy nie mają podobnego koloru. Nasycenie 85–100%, jasność 90–100% (HSV).
    """
    state[0] = (state[0] + GOLDEN + random.uniform(-0.04, 0.04)) % 1.0
    sat, val = random.uniform(0.85, 1.0), random.uniform(0.9, 1.0)
    r, g, b = colorsys.hsv_to_rgb(state[0], sat, val)
    # Czysty niebieski i fiolet są dla oka bardzo ciemne: rozjaśniamy je odrobinę (wciąż pełny kolor).
    while 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.33 and sat > 0.7:
        sat -= 0.03
        r, g, b = colorsys.hsv_to_rgb(state[0], sat, val)
    return (int(r * 255), int(g * 255), int(b * 255))


def _shade(rgb, k):
    """Jaśniejszy (k > 1) albo ciemniejszy (k < 1) odcień koloru."""
    return color.rgb32(*(max(0, min(255, int(c * k))) for c in rgb))


class _Ball:
    __slots__ = ("entity", "start", "direction", "length", "travelled", "rgb", "burst", "tag", "size", "pieces", "speed")

    def __init__(self, start, end, rgb, burst, tag=None, size=BALL_SIZE, pieces=PIECES, speed=BALL_SPEED):
        self.size, self.pieces, self.speed = size, pieces, speed
        self.tag = tag
        self.start = start
        delta = end - start
        self.length = delta.length()
        self.direction = delta / self.length if self.length > 1e-6 else Vec3(0, 0, 1)
        self.travelled = 0.0
        self.rgb = rgb
        self.burst = burst
        self.entity = Entity(model="sphere", color=color.rgb32(*rgb), scale=size,
                             position=start, shader=KOLOR_SHADER)
        # jasny "połysk", żeby kulka wyglądała na okrągłą także bez cieniowania
        Entity(parent=self.entity, model="sphere", color=_shade(rgb, 1.3), scale=0.45,
               position=(-0.2, 0.22, -0.2), shader=KOLOR_SHADER)


class _Piece:
    __slots__ = ("entity", "velocity", "age", "spin", "size")

    def __init__(self, position, velocity, rgb, size):
        shape = random.choice(("cube", "sphere", "cube"))
        self.entity = Entity(model=shape, color=_shade(rgb, random.uniform(0.85, 1.12)),
                             scale=size, position=position, shader=KOLOR_SHADER,
                             rotation=(random.uniform(0, 360), random.uniform(0, 360), 0))
        self.velocity = velocity
        self.age = 0.0
        self.spin = Vec3(random.uniform(-720, 720), random.uniform(-720, 720), random.uniform(-720, 720))
        self.size = size


class ShotEffects:
    """Kulki i kawałki. Wywołuj update(dt) w każdej klatce."""

    def __init__(self, floor_height=None, on_burst=None):
        self.balls = []
        self.pieces = []
        # on_burst(pozycja, tag) – wołane, gdy kulka doleci i się rozpada (np. dźwięk „plask”)
        self.on_burst = on_burst
        # floor_height(x_mapy, y_mapy, wysokość) -> podłoga pod tym punktem; kawałki odbijają się od niej
        self.floor_height = floor_height

    def shoot(self, start, end, burst=True, rgb=None, tag=None, size=BALL_SIZE, pieces=PIECES, speed=BALL_SPEED):
        """Nowa kulka od start do end (Vec3 w świecie Ursiny). burst – czy na końcu się rozpada,
        tag – dowolna informacja przekazywana do on_burst; size – średnica kulki, pieces – na ile kawałków się rozpada,
        speed – prędkość (kula bazi leci wolno). Zwraca kulkę (do remove)."""
        ball = _Ball(Vec3(start), Vec3(end), rgb or vivid_color(), burst, tag, size, pieces, speed)
        self.balls.append(ball)
        return ball

    def remove(self, ball):
        """Kulka znika w locie (np. kula bazi pękła na misiu wcześniej, niż doleciała do ściany).
        Zwraca jej obecną pozycję albo None, gdy już jej nie ma."""
        if ball not in self.balls:
            return None
        pos = Vec3(ball.entity.position)
        destroy(ball.entity)
        self.balls.remove(ball)
        return pos

    def blast(self, position, rgb, count=44, size=BAZOOKA_BALL_SIZE):
        """Wybuch kuli bazi: dużo kolorowych kawałków na wszystkie strony (głównie w górę)."""
        room = MAX_PIECES - len(self.pieces)
        for _ in range(min(count, room)):
            direction = Vec3(random.uniform(-1, 1), random.uniform(-0.2, 1.3), random.uniform(-1, 1))
            velocity = direction * random.uniform(2.5, 6.0)
            k = random.uniform(0.75, 1.25)
            piece_rgb = tuple(max(0, min(255, int(c * k))) for c in rgb)   # 0.0.6.14: kawałki w kolorze kuli bazi
            self.pieces.append(_Piece(Vec3(position), velocity, piece_rgb, size * random.uniform(0.35, 0.7)))

    def explode(self, position, rgb, back, count=PIECES, ball_size=BALL_SIZE):
        """Rozpad kulki: kawałki lecą głównie w stronę, z której przyleciała (odbicie)."""
        room = MAX_PIECES - len(self.pieces)
        for _ in range(min(count, room)):
            spread = Vec3(random.uniform(-1, 1), random.uniform(-0.3, 1.2), random.uniform(-1, 1))
            velocity = (back * random.uniform(1.0, 3.0) + spread * random.uniform(1.5, 3.5))
            size = ball_size * random.uniform(0.35, 0.6)
            self.pieces.append(_Piece(position + back * 0.05, velocity, rgb, size))

    def update(self, dt):
        for ball in list(self.balls):
            ball.travelled += ball.speed * dt
            if ball.travelled >= ball.length:
                end = ball.start + ball.direction * ball.length
                if ball.burst:
                    self.explode(end, ball.rgb, -ball.direction, ball.pieces, ball.size)
                    if self.on_burst:
                        self.on_burst(end, ball.tag)
                destroy(ball.entity)
                self.balls.remove(ball)
            else:
                ball.entity.position = ball.start + ball.direction * ball.travelled
        for piece in list(self.pieces):
            piece.age += dt
            if piece.age >= PIECE_LIFE:
                destroy(piece.entity)
                self.pieces.remove(piece)
                continue
            piece.velocity.y -= PIECE_GRAVITY * dt
            pos = piece.entity.position + piece.velocity * dt
            if self.floor_height is not None:
                floor = self.floor_height(pos.x, pos.z, pos.y) + piece.size * 0.5
                if pos.y < floor and piece.velocity.y < 0:
                    pos.y = floor
                    piece.velocity = Vec3(piece.velocity.x * 0.6, -piece.velocity.y * 0.35, piece.velocity.z * 0.6)
            piece.entity.position = pos
            piece.entity.rotation += piece.spin * dt
            left = 1.0 - piece.age / PIECE_LIFE
            piece.entity.scale = piece.size * (0.3 + 0.7 * math.sqrt(left))

    def clear(self):
        for item in self.balls + self.pieces:
            destroy(item.entity)
        self.balls.clear()
        self.pieces.clear()


class Sounds:
    """Dźwięki gry (pliki .wav z folderu "dzwieki"). Brak karty dźwiękowej albo plików nie psuje gry.

    Każdy dźwięk ma kilka kopii, żeby szybkie strzały mogły się na siebie nakładać.
    Dźwięki innych misiów są cichsze, im dalej od kamery.
    """
    COPIES = 6
    HEAR_RANGE = 28.0        # dalej niż tyle kratek dźwięk jest już bardzo cichy

    def __init__(self, loader, folder, names=("strzal", "plask", "trafienie", "krok1", "krok2", "krok3", "krok4", "krok5")):
        from panda3d.core import Filename
        self.sounds = {}
        self.turn = {}
        for name in names:
            path = os.path.join(folder, name + ".wav")
            if not os.path.isfile(path):
                print("Brak dźwięku:", path)
                continue
            copies = []
            for _ in range(self.COPIES):
                try:
                    snd = loader.loadSfx(Filename.fromOsSpecific(path))
                except Exception as exc:  # brak audio w systemie – gramy bez dźwięku
                    print("Nie da się wczytać dźwięku", path, exc)
                    break
                if snd is not None:
                    copies.append(snd)
            if copies:
                self.sounds[name] = copies
                self.turn[name] = 0
        self.volume = 1.0

    def play(self, name, volume=1.0, where=None, listener=None, hear_range=None, quietest=0.12):
        """hear_range – zasięg tego dźwięku (dom. HEAR_RANGE); quietest – ile zostaje daleko (0 = cisza)."""
        copies = self.sounds.get(name)
        if not copies:
            return
        if where is not None and listener is not None:
            dist = (Vec3(where) - Vec3(listener)).length()
            volume *= max(quietest, 1.0 - dist / (hear_range or self.HEAR_RANGE)) ** 1.5
            if volume <= 0.005:
                return
        i = self.turn[name]
        self.turn[name] = (i + 1) % len(copies)
        snd = copies[i]
        snd.stop()
        snd.setVolume(max(0.0, min(1.0, volume * self.volume)))
        snd.setPlayRate(random.uniform(0.94, 1.06))   # lekka zmiana wysokości – mniej monotonnie
        snd.play()


# --- Pszczółki przy ścianach z plastrami miodu -------------------------------------------
BEE_MAX = 10               # najwięcej pszczółek naraz (na całej mapie)
BEE_RANGE = 24.0           # pszczółki pojawiają się tylko w pobliżu gracza
BEE_SPEED = 1.6            # jednostki mapy na sekundę


class _Bee:
    __slots__ = ("entity", "wings", "home", "pos", "target", "age", "life", "retarget", "phase")


class Bees:
    """Małe pszczółki, które od czasu do czasu wylatują z plastra miodu, krążą chwilę przed nim
    i wracają. Tylko grafika (nie wpływają na grę). Wywołuj update(dt, pozycja_gracza) w każdej klatce.

    homes – lista (x, y, nx, ny, z, sufit): środek ściany z plastrem miodu, kierunek na zewnątrz
    (współrzędne mapy), wysokość podłogi przed plastrem i najwyższa wysokość lotu (strop piętra albo niebo).
    is_open(x, y, z) – czy w tym punkcie jest wolne miejsce (nie ściana, nie strop).
    floor_height(x, y, z) – podłoga pod punktem; top – najwyższa wysokość lotu w ogóle.
    """

    def __init__(self, homes, is_open, floor_height, top):
        self.homes = [dict(x=h[0], y=h[1], nx=h[2], ny=h[3], z=h[4], top=min(h[5], top),
                           next=random.uniform(1.0, 12.0)) for h in homes]
        self.is_open = is_open
        self.floor_height = floor_height
        self.top = top
        self.active = []
        self.pool = []

    def _make(self):
        bee = _Bee()
        root = Entity(shader=KOLOR_SHADER, scale=1.7)       # trochę większe niż prawdziwe – żeby było je widać
        Entity(parent=root, model="sphere", color=color.rgb32(255, 196, 24), scale=(0.09, 0.08, 0.14),
               shader=KOLOR_SHADER)
        for z in (-0.02, 0.025):                                     # czarne paski
            Entity(parent=root, model="sphere", color=color.rgb32(30, 22, 12), scale=(0.093, 0.083, 0.022),
                   z=z, shader=KOLOR_SHADER)
        Entity(parent=root, model="sphere", color=color.rgb32(30, 22, 12), scale=0.06, z=0.07,
               shader=KOLOR_SHADER)                                  # główka
        bee.wings = []
        for side in (-1, 1):
            pivot = Entity(parent=root, y=0.035, x=0.015 * side)
            Entity(parent=pivot, model="quad", color=color.rgba32(235, 245, 255, 170), scale=(0.1, 0.06),
                   x=0.05 * side, rotation_x=90, double_sided=True, shader=KOLOR_SHADER)
            bee.wings.append((pivot, side))
        bee.entity = root
        return bee

    def _pick_target(self, bee):
        h = bee.home
        tx, ty = -h["ny"], h["nx"]                                   # wzdłuż ściany
        for _ in range(6):
            out, side = random.uniform(0.3, 1.6), random.uniform(-1.0, 1.0)
            x, y = h["x"] + h["nx"] * out + tx * side, h["y"] + h["ny"] * out + ty * side
            if self.is_open(x, y, h["z"] + 1.0):
                break
        else:
            x, y = h["x"] + h["nx"] * 0.4, h["y"] + h["ny"] * 0.4
        floor = self.floor_height(x, y, h["z"] + 0.5)
        z = min(h["top"] - 0.3, floor + random.uniform(0.5, 2.4))
        bee.target = Vec3(x, z, y)
        bee.retarget = random.uniform(0.6, 1.4)

    def _spawn(self, home):
        bee = self.pool.pop() if self.pool else self._make()
        bee.home = home
        floor = self.floor_height(home["x"] + home["nx"] * 0.3, home["y"] + home["ny"] * 0.3, home["z"] + 0.5)
        bee.pos = Vec3(home["x"], min(home["top"] - 0.3, floor + random.uniform(0.6, 2.2)), home["y"])
        bee.age, bee.life, bee.phase = 0.0, random.uniform(5.0, 10.0), random.uniform(0, 6.3)
        bee.entity.position = bee.pos
        bee.entity.enabled = True
        self._pick_target(bee)
        self.active.append(bee)

    def destroy(self):
        """Usuwa wszystkie pszczółki (np. gdy serwer zmienia mapę)."""
        for bee in self.active + self.pool:
            destroy(bee.entity)
        self.active, self.pool, self.homes = [], [], []

    def update(self, dt, listener):
        lx, lz = listener.x, listener.z
        for home in self.homes:
            home["next"] -= dt
            if home["next"] <= 0:
                home["next"] = random.uniform(4.0, 14.0)             # „od czasu do czasu”
                if len(self.active) < BEE_MAX and (home["x"] - lx) ** 2 + (home["y"] - lz) ** 2 < BEE_RANGE ** 2:
                    self._spawn(home)
        for bee in list(self.active):
            bee.age += dt
            bee.retarget -= dt
            if bee.age > bee.life:                                   # wraca do plastra
                h = bee.home
                bee.target = Vec3(h["x"], bee.target.y, h["y"])
                if (bee.pos - bee.target).length() < 0.15:
                    bee.entity.enabled = False
                    self.active.remove(bee)
                    self.pool.append(bee)
                    continue
            elif bee.retarget <= 0 or (bee.pos - bee.target).length() < 0.1:
                self._pick_target(bee)
            step = bee.target - bee.pos
            dist = step.length()
            if dist > 1e-4:
                bee.pos += step / dist * min(dist, BEE_SPEED * dt)
            bee.phase += dt * 9.0
            wobble = Vec3(0, math.sin(bee.phase) * 0.04, 0)          # lekkie bujanie w locie
            bee.entity.position = bee.pos + wobble
            if dist > 0.05:
                bee.entity.look_at(bee.target)
            flap = math.sin(bee.age * 160.0) * 55.0                  # szybkie machanie skrzydełkami
            for pivot, side in bee.wings:
                pivot.rotation_z = flap * side
