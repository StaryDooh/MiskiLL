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

from ursina import Entity, Vec3, color, destroy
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

BALL_SPEED = 38.0          # jednostki mapy na sekundę
BALL_SIZE = 0.16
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
    __slots__ = ("entity", "start", "direction", "length", "travelled", "rgb", "burst", "tag")

    def __init__(self, start, end, rgb, burst, tag=None):
        self.tag = tag
        self.start = start
        delta = end - start
        self.length = delta.length()
        self.direction = delta / self.length if self.length > 1e-6 else Vec3(0, 0, 1)
        self.travelled = 0.0
        self.rgb = rgb
        self.burst = burst
        self.entity = Entity(model="sphere", color=color.rgb32(*rgb), scale=BALL_SIZE,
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
        # floor_height(x_mapy, y_mapy) -> wysokość podłogi; kawałki odbijają się od niej
        self.floor_height = floor_height

    def shoot(self, start, end, burst=True, rgb=None, tag=None):
        """Nowa kulka od start do end (Vec3 w świecie Ursiny). burst – czy na końcu się rozpada,
        tag – dowolna informacja przekazywana do on_burst."""
        self.balls.append(_Ball(Vec3(start), Vec3(end), rgb or vivid_color(), burst, tag))

    def explode(self, position, rgb, back):
        """Rozpad kulki: kawałki lecą głównie w stronę, z której przyleciała (odbicie)."""
        room = MAX_PIECES - len(self.pieces)
        for _ in range(min(PIECES, room)):
            spread = Vec3(random.uniform(-1, 1), random.uniform(-0.3, 1.2), random.uniform(-1, 1))
            velocity = (back * random.uniform(1.0, 3.0) + spread * random.uniform(1.5, 3.5))
            size = BALL_SIZE * random.uniform(0.35, 0.6)
            self.pieces.append(_Piece(position + back * 0.05, velocity, rgb, size))

    def update(self, dt):
        for ball in list(self.balls):
            ball.travelled += BALL_SPEED * dt
            if ball.travelled >= ball.length:
                end = ball.start + ball.direction * ball.length
                if ball.burst:
                    self.explode(end, ball.rgb, -ball.direction)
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
                floor = self.floor_height(pos.x, pos.z) + piece.size * 0.5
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

    def __init__(self, loader, folder, names=("strzal", "plask", "trafienie")):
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

    def play(self, name, volume=1.0, where=None, listener=None):
        copies = self.sounds.get(name)
        if not copies:
            return
        if where is not None and listener is not None:
            dist = (Vec3(where) - Vec3(listener)).length()
            volume *= max(0.12, 1.0 - dist / self.HEAR_RANGE) ** 1.5
        i = self.turn[name]
        self.turn[name] = (i + 1) % len(copies)
        snd = copies[i]
        snd.stop()
        snd.setVolume(max(0.0, min(1.0, volume * self.volume)))
        snd.setPlayRate(random.uniform(0.94, 1.06))   # lekka zmiana wysokości – mniej monotonnie
        snd.play()
