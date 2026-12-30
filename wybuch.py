"""Wybuch bomby przy ulu (0.5.0.0): fontanna miodu, plamy na ziemi i ścianach, rój pszczół i miód na ekranie gracza.

To wyłącznie oprawa graficzna po stronie gracza: nikogo nie rani i niczego nie zasłania w trakcie walki (po wybuchu runda
jest już skończona). Wszystko znika przed następną rundą.

Plama miodu to jeden prostokąt, a jej kształt liczy karta graficzna (PLAMA_SHADER): kilka kulek zlewa się w jedną
kałużę, a wybrane spływają w dół i ciągną za sobą zaciek. Ten sam shader rysuje plamy na mapie i na ekranie.
Moduł wczytywać po utworzeniu okna Ursiny (tak jak efekty.py).
"""
import math
import random

from panda3d.core import ColorBlendAttrib, PTA_LVecBase4f, LVecBase4f, TransparencyAttrib
from ursina import Entity, Mesh, Vec3, Vec4, camera, color
from ursina.shader import Shader

from common import HIVE_HEIGHT
from efekty import KOLOR_SHADER, Bees, destroy_tree
from ule import PAINT, ROOF, STRAW, WOOD

BLOB_GRAVITY = 13.0
MAX_PUDDLES = 34           # plamy na ziemi i ścianach
SPLAT_BALLS = 12           # z ilu kulek składa się plama (stała tablica w shaderze)
FLASH_TIME = 0.3
SHAKE_TIME = 0.9
SCREEN_LIFE = 3.4          # po tylu sekundach od ochlapania miód na ekranie zaczyna znikać (przerwa po rundzie: 5 s)
SCREEN_FADE = 1.0
CLEAR_TIME = 0.4           # nowa runda: reszta miodu znika z ekranu w tyle sekund

MIOD_SHADER = Shader(name="miski_miod_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat3 p3d_NormalMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
out vec3 n;
out vec3 v;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    n = p3d_NormalMatrix * p3d_Normal;
    v = -(p3d_ModelViewMatrix * p3d_Vertex).xyz;
}
""", fragment="""
#version 140
in vec3 n;
in vec3 v;
out vec4 fragColor;
void main() {
    vec3 N = normalize(n), V = normalize(v), L = normalize(vec3(-0.35, 0.8, 0.5));
    float facing = clamp(dot(N, V), 0.0, 1.0);
    // gruby środek jest bursztynowy, a cienkie brzegi prześwitują na żółto
    vec3 c = mix(vec3(1.0, 0.78, 0.2), vec3(0.96, 0.56, 0.04), smoothstep(0.1, 0.9, facing));
    c *= 0.72 + 0.34 * dot(N, L);
    c += vec3(1.0, 0.95, 0.75) * pow(max(dot(N, normalize(L + V)), 0.0), 48.0) * 0.9;
    fragColor = vec4(c, 1.0);
}
""", geometry="")

PLAMA_SHADER = Shader(name="miski_plama_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform vec4 frame;           // lewy dolny róg i rozmiar prostokąta w układzie plamy
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 p;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    p = frame.xy + p3d_MultiTexCoord0 * frame.zw;
}
""", fragment="""
#version 140
uniform vec4 balls[12];       // x, y, promień, o ile kulka spłynie w dół
uniform vec4 state;           // wielkość (0-1), spływanie (0-1), znikanie (0-1), krycie
in vec2 p;
out vec4 fragColor;
void main() {
    float f = 0.0;
    vec2 g = vec2(0.0);
    for (int i = 0; i < 12; i++) {
        vec4 b = balls[i];
        if (b.z <= 0.0) continue;
        float len = b.w * state.y;
        vec2 q = p - vec2(b.x, b.y - len);
        float h = len > 0.001 ? clamp(q.y / len, 0.0, 1.0) : 0.0;     // zaciek nad spływającą kroplą
        q.y -= h * len;
        float R = 2.0 * b.z * state.x * mix(1.0, 0.62, h);
        float k = max(0.0, 1.0 - dot(q, q) / max(R * R, 1e-6));
        f += k * k * k;
        g -= 6.0 * k * k * q / max(R * R, 1e-6);
    }
    float e = f - 0.42 - 0.9 * state.z;
    float edge = max(fwidth(e), 1e-4);
    float a = clamp(e / edge + 0.5, 0.0, 1.0);
    if (a <= 0.0) discard;
    // wypukły brzeg i płaski środek, jak u prawdziwej kropli
    vec3 N = normalize(vec3(-g * 0.55 * exp(-3.2 * max(e, 0.0)), 1.0));
    vec3 L = normalize(vec3(-0.4, 0.75, 0.6));
    vec3 c = mix(vec3(1.0, 0.76, 0.16), vec3(0.95, 0.56, 0.05), smoothstep(0.0, 0.8, e));
    c *= 0.7 + 0.42 * dot(N, L);
    c += vec3(1.0, 0.72, 0.15) * 0.35 * max(0.0, -N.y);               // światło prześwieca dolnym brzegiem
    c += vec3(1.0, 0.97, 0.85) * pow(max(dot(N, normalize(L + vec3(0.0, 0.0, 1.0))), 0.0), 70.0) * 0.85;
    fragColor = vec4(c, a * state.w * mix(0.86, 1.0, smoothstep(0.0, 0.5, e)));
}
""", geometry="")

BLASK_SHADER = Shader(name="miski_blask_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 p;
void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    p = p3d_MultiTexCoord0 * 2.0 - 1.0;
}
""", fragment="""
#version 140
uniform vec4 glow;            // kolor i krycie
uniform vec4 kind;            // x: 0 = obłok, 1 = pierścień, 2 = błysk; y: ziarno kształtu
in vec2 p;
out vec4 fragColor;
void main() {
    float d = length(p), a;
    vec3 c = glow.rgb;
    if (kind.x < 0.5) {                                   // obłok: miękki, z nierównym brzegiem
        float ang = atan(p.y, p.x);
        d *= 1.0 + 0.09 * sin(ang * 3.0 + kind.y) + 0.06 * sin(ang * 7.0 - kind.y * 2.0);
        a = pow(max(0.0, 1.0 - d), 1.4);
        c += 0.12 * p.y;
    } else if (kind.x < 1.5) {
        a = smoothstep(0.55, 0.9, d) * (1.0 - smoothstep(0.92, 1.0, d));
    } else {
        a = pow(max(0.0, 1.0 - d), 1.6) * 1.8;
        c = mix(c, vec3(1.0, 1.0, 0.92), clamp(1.5 - 2.5 * d, 0.0, 1.0));
    }
    fragColor = vec4(c, clamp(a, 0.0, 1.0) * glow.a);
}
""", geometry="")


def _ball_mesh(rings=8, sides=12):
    """Kula o średnicy 1 z niewielu trójkątów: kropel jest naraz kilkadziesiąt (kula Ursiny ma 2880 wierzchołków)."""
    verts, norms, tris = [], [], []
    for i in range(rings + 1):
        lat = math.pi * i / rings
        for j in range(sides + 1):
            lon = 2 * math.pi * j / sides
            n = Vec3(math.sin(lat) * math.cos(lon), math.cos(lat), math.sin(lat) * math.sin(lon))
            verts.append(n * 0.5)
            norms.append(n)
    row = sides + 1
    for i in range(rings):
        for j in range(sides):
            a, b = i * row + j, (i + 1) * row + j
            tris += [a, b, a + 1, b, b + 1, a + 1]
    return Mesh(vertices=verts, triangles=tris, normals=norms)


def _clear(entity):
    entity.setTransparency(TransparencyAttrib.MAlpha)
    entity.setDepthWrite(False)
    return entity


def _brighten(entity):
    """Kolor encji dodaje się do obrazu (jak światło), zamiast go przykrywać."""
    entity.setAttrib(ColorBlendAttrib.make(ColorBlendAttrib.MAdd, ColorBlendAttrib.OIncomingAlpha, ColorBlendAttrib.OOne))


def _balls(rows):
    data = PTA_LVecBase4f.emptyArray(SPLAT_BALLS)
    for i in range(SPLAT_BALLS):
        data.setElement(i, LVecBase4f(*(rows[i] if i < len(rows) else (0, 0, 0, 0))))
    return data


def splat_shape(drips):
    """Kształt plamy: duża kulka, kilka mniejszych dookoła, osobne kropelki i drips zacieków (x, y, promień, spływanie)."""
    r = random.uniform(0.3, 0.38)
    rows = [(0.0, 0.0, r, 0.0)]
    start = random.uniform(0, math.tau)
    around = random.randint(3, 6)
    for i in range(around):
        a = start + math.tau * i / around + random.uniform(-0.5, 0.5)
        d, size = random.uniform(0.22, 0.52), random.uniform(0.1, 0.26)
        rows.append((math.cos(a) * d, math.sin(a) * d, size, 0.0))
    for _ in range(SPLAT_BALLS - 1 - around - drips if around > 4 else 3):
        a, d = random.uniform(0, math.tau), random.uniform(0.7, 0.86)
        rows.append((math.cos(a) * d, math.sin(a) * d, random.uniform(0.035, 0.085), 0.0))
    for i in range(drips):
        x = (i - (drips - 1) / 2) * 0.36 + random.uniform(-0.1, 0.1)
        rows.append((x, -0.15, random.uniform(0.075, 0.13), random.uniform(0.5, 1.6)))
    return rows[:SPLAT_BALLS]


class _Splat:
    """Jedna plama: rośnie (chlup!), spływa i na końcu znika."""

    def __init__(self, parent, drips, seconds, alpha=1.0, **kw):
        self.entity = e = _clear(Entity(parent=parent, model="quad", shader=PLAMA_SHADER, add_to_scene_entities=False, **kw))
        tall = drips > 0
        e.setShaderInput("balls", _balls(splat_shape(drips)))
        e.setShaderInput("frame", Vec4(-1, -2, 2, 3) if tall else Vec4(-1, -1, 2, 2))
        self.age, self.seconds, self.alpha, self.fade, self.moving = 0.0, seconds, alpha, 0.0, True
        self.draw()

    def draw(self):
        t = min(1.0, self.age / 0.16)
        grow = 1.0 + 1.4 * (t - 1.0) ** 3 + 0.4 * (t - 1.0) ** 2 if t < 1.0 else 1.0     # szybko i z lekkim odbiciem
        run = 1.0 - math.exp(-max(0.0, self.age - 0.12) * 2.2 / self.seconds)
        self.entity.setShaderInput("state", Vec4(max(0.05, grow), run, self.fade, self.alpha))

    def update(self, dt):
        if self.moving:
            self.age += dt
            self.draw()
            self.moving = self.age < self.seconds * 2.5 or self.fade > 0


class _NoHive:
    """Mapa bez ula, który właśnie wybuchł: dla zasad gry ul dalej jest przeszkodą, ale krople i plamy nie mogą
    zatrzymywać się na czymś, czego już nie widać."""

    def __init__(self, m, x, y, z):
        self.m, self.cell, self.z = m, (math.floor(x), math.floor(y)), z

    def solid_at(self, x, y, z):
        if (math.floor(x), math.floor(y)) == self.cell and self.z - 0.02 < z < self.z + HIVE_HEIGHT + 0.02:
            return False
        return self.m.solid_at(x, y, z)

    def floor_at(self, x, y, z=None):
        if (math.floor(x), math.floor(y)) == self.cell and (z is None or z > self.z - 0.5):
            return self.z
        return self.m.floor_at(x, y, z)


class HoneyBlast:
    """Cały wybuch. burst() – start, update(dt) w każdej klatce, clear() – nowa runda albo nowa mapa.

    ui – rodzic obrazu na ekranie, sound(nazwa, głośność, miejsce) gra dźwięk
    (miejsce None = przy samym uchu)."""

    def __init__(self, ui, sound):
        self.ui, self.sound = ui, sound
        self.mesh = None
        self.swarm = Bees([], None, None, 0.0)          # tylko modele pszczółek
        self.flash = _clear(Entity(parent=ui, model="quad", scale=(3, 2), z=0.8, shader=KOLOR_SHADER, enabled=False,
                                   color=color.rgba32(255, 236, 170, 0)))
        _brighten(self.flash)
        self.reset()

    def reset(self):
        self.blobs, self.waiting, self.straw, self.puddles, self.glows, self.bees = [], [], [], [], [], []
        self.screen, self.screen_waiting = [], []
        self.map = None
        self.age, self.active, self.power, self.next_plop = 0.0, False, 0.0, 0.0
        self.leaving = None                              # nowa runda: ile sekund temu ekran zaczął się czyścić

    # --- start ---
    def burst(self, m, x, y, z, kind="1"):
        """Wybuch ula, który stoi na mapie m w punkcie (x, y); z – wysokość podłogi pod nim, kind – znak ula (kolor desek)."""
        self.clear()
        self.map = _NoHive(m, x, y, z)
        self.active = True
        self.at = x, y, z
        self.spot = spot = Vec3(x, z + 0.6, y)
        eye = Vec3(camera.world_position)
        far = (eye - spot).length()
        self.power = max(0.12, min(1.0, 1.15 - far / 26.0))        # wstrząs i błysk: z daleka słabsze
        self.sound("bomba", 1.0, spot)
        self.sound("roj", 0.8, spot)

        for _ in range(36):                                        # korona: na wszystkie strony
            a, speed = random.uniform(0, math.tau), random.uniform(2.5, 8.0)
            self.waiting.append((0.0, Vec3(math.cos(a) * speed, random.uniform(3.0, 8.5), math.sin(a) * speed),
                                 random.uniform(0.14, 0.42)))
        for _ in range(38):                                        # fontanna: jeszcze przez chwilę tryska w górę
            a, speed = random.uniform(0, math.tau), random.uniform(0.2, 2.6)
            when = random.uniform(0.02, 0.65)
            self.waiting.append((when, Vec3(math.cos(a) * speed, random.uniform(8.0, 13.0) * (1.05 - 0.4 * when), math.sin(a) * speed),
                                 random.uniform(0.16, 0.42)))
        self.waiting.sort(key=lambda w: -w[0])                     # najbliższe na końcu listy
        bits = (PAINT[kind], STRAW, PAINT[kind], ROOF, WOOD)       # deski ula, słoma, daszek, nóżki
        for i in range(30):                                        # kawałki rozerwanych uli
            a, speed = random.uniform(0, math.tau), random.uniform(1.5, 7.0)
            wood = i % 5 != 1
            size = Vec3(0.1, 0.05, 0.36) if wood else Vec3(random.uniform(0.05, 0.1), 0.05, random.uniform(0.14, 0.3))
            e = Entity(model="cube", shader=KOLOR_SHADER, add_to_scene_entities=False, scale=size, position=spot,
                       color=color.rgb32(*bits[i % 5]))
            e.setHpr(random.uniform(0, 360), random.uniform(0, 360), 0)
            self.straw.append([e, Vec3(math.cos(a) * speed, random.uniform(3.0, 9.0), math.sin(a) * speed),
                               Vec3(*(random.uniform(-600, 600) for _ in range(3)))])

        self.glow(2, spot + Vec3(0, 0.4, 0), 2.5, 11.0, 0.5, (1.0, 0.7, 0.2), 1.0)
        self.glow(1, Vec3(x, z + 0.07, y), 0.8, 13.0, 0.7, (1.0, 0.86, 0.45), 0.75, flat=True)
        for i in range(13):                                        # złota mgiełka
            a = math.tau * i / 13
            drift = Vec3(math.cos(a) * random.uniform(0.6, 2.0), random.uniform(0.5, 2.2), math.sin(a) * random.uniform(0.6, 2.0))
            shade = random.uniform(0.86, 1.0)
            self.glow(0, spot + drift * 0.25, 1.0, random.uniform(2.6, 4.2), random.uniform(0.7, 1.5),
                      (shade, shade * 0.8, shade * 0.36), 0.42, drift=drift)
        self.puddle_on_floor(x, y, z + 0.1, 3.4)
        for i in range(16):
            bee = self.swarm._make()
            bee.entity.enabled = False
            self.bees.append((bee, random.uniform(0.25, 0.9), random.uniform(0.5, 2.3), random.uniform(0.5, 2.7),
                              random.uniform(2.2, 4.5) * random.choice((-1, 1)), random.uniform(0, math.tau)))
        self.splash_screen(far, self.hidden_from(eye, spot, far))

    def hidden_from(self, eye, spot, far):
        """Czy między okiem a ulem jest ściana albo strop."""
        m, steps = self.map, max(2, int(far / 0.3))
        for i in range(1, steps):
            q = eye + (spot + Vec3(0, 0.4, 0) - eye) * (i / steps)
            if m.solid_at(q.x, q.z, q.y):
                return True
        return False

    def splash_screen(self, far, hidden):
        """Miód na ekranie: z bliska prawie cały, z daleka albo zza ściany tylko kilka kropel."""
        count = 9 if far < 6 else 8 if far < 11 else 6 if far < 18 else 4
        big = 0.95 if far < 6 else 0.85 if far < 11 else 0.65 if far < 18 else 0.5
        if hidden:
            count, big = max(4, count // 2), max(0.5, big * 0.7)
        half = camera.aspect_ratio / 2
        spots = [((i + 0.5) / count * 2 - 1, random.uniform(-0.18, 0.46)) for i in range(count)]    # po całej szerokości
        for i, (sx, sy) in enumerate(spots):
            size = big * random.uniform(0.36, 0.72) * (0.7 if abs(sx) < 0.35 else 1.15)          # środek mniej zasłonięty
            delay = 0.4 + min(0.5, far / 30.0) + random.uniform(0.0, 0.45)      # najpierw widać sam wybuch
            self.screen_waiting.append((delay, sx * half * 0.95 + random.uniform(-0.05, 0.05), sy, size, i))
        self.screen_waiting.sort(key=lambda s: -s[0])

    def glow(self, kind, position, size, grow_to, seconds, rgb, alpha, drift=None, flat=False):
        e = _clear(Entity(model="quad", shader=BLASK_SHADER, add_to_scene_entities=False, position=position, scale=size,
                          double_sided=True))
        if flat:
            e.rotation_x = 90
        else:
            e.setBillboardPointEye()
        if kind:                                                   # błysk i pierścień rozjaśniają obraz, mgiełka go przykrywa
            _brighten(e)
        e.setShaderInput("kind", Vec4(kind, random.uniform(0, 6), 0, 0))
        e.setShaderInput("glow", Vec4(*rgb, alpha))
        self.glows.append([e, 0.0, seconds, size, grow_to, rgb, alpha, drift])

    # --- plamy na mapie ---
    def puddle_on_floor(self, x, y, z, size):
        """Plama na podłodze pod punktem. Musi się zmieścić na równym miejscu, inaczej próbujemy mniejszej."""
        if len(self.puddles) >= MAX_PUDDLES:
            return
        m = self.map
        floor = m.floor_at(x, y, z)
        for k in (1.0, 0.7, 0.45, 0.28):
            r = size * k * 0.45
            steps = max(1, math.ceil(r))                           # duża plama: sprawdzamy też kratki w środku
            ring = [(x + r * i / steps, y + r * j / steps) for i in range(-steps, steps + 1) for j in range(-steps, steps + 1)]
            if all(abs(m.floor_at(cx, cy, floor) - floor) < 0.01 and not m.solid_at(cx, cy, floor + 0.05) for cx, cy in ring):
                # każda odrobinę wyżej od poprzedniej, żeby nakładające się plamy nie migotały
                lift = 0.012 + 0.0006 * len(self.puddles)
                self.puddles.append(_Splat(self.scene(), 0, 0.5, position=Vec3(x, floor + lift, y), scale=size * k,
                                           rotation=Vec3(90, random.uniform(0, 360), 0)))
                return

    def puddle_on_wall(self, x, y, z, axis, sign, size):
        """Plama na ścianie, z zaciekami. axis – oś (0 = x, 1 = y mapy) prostopadła do ściany, sign – strona wolnego pola."""
        if len(self.puddles) >= MAX_PUDDLES:
            return
        m = self.map
        plane = float(round((x, y)[axis]))
        for k in (1.0, 0.65, 0.4):
            s = size * k
            corners = [(d * s * 0.45, h * s) for d in (-1, 0, 1) for h in (-1.0, -0.4, 0.45)]
            ok = True
            for d, h in corners:
                inside, outside = [x + d, y + d], [x + d, y + d]
                inside[axis], outside[axis] = plane - sign * 0.05, plane + sign * 0.05
                if not m.solid_at(*inside, z + h) or m.solid_at(*outside, z + h):
                    ok = False
                    break
            if ok:
                spot = [x, y]
                spot[axis] = plane + sign * (0.012 + 0.0006 * len(self.puddles))
                # środek prostokąta jest o ćwierć szerokości niżej niż środek plamy (miejsce na zacieki)
                turn = (-90 if sign > 0 else 90) if axis == 0 else (180 if sign > 0 else 0)
                self.puddles.append(_Splat(self.scene(), 3, 1.6, position=Vec3(spot[0], z - s * 0.25, spot[1]),
                                           scale=Vec3(s, s * 1.5, 1), rotation=Vec3(0, turn, 0)))
                return

    @staticmethod
    def scene():
        from ursina import scene
        return scene

    # --- klatka ---
    def shake(self):
        """Wstrząs kamery: (obrót góra-dół, obrót na boki, przechył) w stopniach."""
        if not self.active or self.age >= SHAKE_TIME:
            return 0.0, 0.0, 0.0
        k, t = self.power * (1.0 - self.age / SHAKE_TIME) ** 2, self.age
        return 2.4 * k * math.sin(t * 47), 1.7 * k * math.sin(t * 39 + 1.3), 2.0 * k * math.sin(t * 31 + 0.6)

    def update(self, dt, hide_screen=False):
        """hide_screen – otwarte menu: miód na ekranie nie może go zasłaniać."""
        if self.leaving is not None:
            self.leaving += dt
            if self.leaving >= CLEAR_TIME:
                self.clear()
                return
        if self.active:
            self.age += dt
            self.update_world(dt)
            k = 1.0 - self.age / FLASH_TIME
            self.flash.enabled = k > 0 and not hide_screen
            if k > 0:
                self.flash.color = color.rgba(1.0, 0.86, 0.5, 0.85 * self.power * k * k)
            while self.screen_waiting and self.screen_waiting[-1][0] <= self.age:
                _, x, y, size, i = self.screen_waiting.pop()
                self.screen.append(_Splat(self.ui, random.randint(2, 3), 1.7, 0.95, position=Vec3(x, y - size * 0.25, 0.9 - 0.002 * i),
                                          scale=Vec3(size, size * 1.5, 1)))
                self.sound("plask", 0.45, None)
        for s in self.screen:
            leave = max(0.0, (s.age - SCREEN_LIFE) / SCREEN_FADE)
            if self.leaving is not None:
                leave = max(leave, self.leaving / CLEAR_TIME)
            s.fade = min(1.0, leave)
            s.alpha = 0.95 * (1.0 - s.fade)
            s.entity.enabled = not hide_screen and s.fade < 1.0
            s.entity.y -= dt * 0.018                               # cała plama powoli się zsuwa
            s.update(dt)

    def update_world(self, dt):
        m = self.map
        while self.waiting and self.waiting[-1][0] <= self.age:
            _, velocity, size = self.waiting.pop()
            if self.mesh is None:
                self.mesh = _ball_mesh()
            e = Entity(shader=MIOD_SHADER, add_to_scene_entities=False, position=self.spot, scale=size)
            self.mesh.copyTo(e)
            self.blobs.append([e, velocity, size])
        alive = []
        for blob in self.blobs:
            e, v, size = blob
            old = e.getPos()
            v.y -= BLOB_GRAVITY * dt
            new = old + v * dt
            hit = self.collide(m, old, new, v)
            if hit is None:
                e.setPos(new)
                speed = v.length()
                stretch = min(2.2, 1.0 + speed * 0.09)             # w locie kropla wydłuża się wzdłuż ruchu
                e.look_at(e.getPos() + v)
                e.setScale(size / math.sqrt(stretch), size / math.sqrt(stretch), size * stretch)
                alive.append(blob)
                continue
            axis, sign = hit
            if axis is None:
                self.puddle_on_floor(new.x, new.z, max(old.y, new.y), size * random.uniform(3.0, 4.4))
            else:
                self.puddle_on_wall(new.x, new.z, new.y, axis, sign, size * random.uniform(3.0, 4.2))
            if self.age >= self.next_plop:
                self.next_plop = self.age + 0.09
                self.sound("plask", 0.5, Vec3(new))
            destroy_tree(e)
        self.blobs = alive

        for bit in self.straw:                                     # słoma i deski: spadają i leżą
            e, v, spin = bit
            if v is None:
                continue
            old = e.getPos()
            v.y -= BLOB_GRAVITY * dt
            new = old + v * dt
            hit = self.collide(m, old, new, v)
            if hit is None:
                e.setPos(new)
                e.setHpr(e.getHpr() + spin * dt)
            elif hit[0] is not None:                               # ściana: odbicie
                v.x, v.z = -v.x * 0.3, -v.z * 0.3
            else:
                e.setPos(new.x, m.floor_at(new.x, new.z, max(old.y, new.y)) + 0.03, new.z)
                e.setHpr(random.uniform(0, 360), 0, 0)
                bit[1] = None

        glows = []
        for g in self.glows:
            e, age, seconds, size, grow_to, rgb, alpha, drift = g
            g[1] = age = age + dt
            t = age / seconds
            if t >= 1.0:
                destroy_tree(e)
                continue
            e.setScale(size + (grow_to - size) * (1.0 - (1.0 - t) ** 3))
            if drift is not None:
                e.setPos(e.getPos() + drift * dt * (1.0 - t))
            e.setShaderInput("glow", Vec4(*rgb, alpha * (1.0 - t) ** 1.3))
            glows.append(g)
        self.glows = glows
        for p in self.puddles:
            p.update(dt)

        x, y, z = self.at
        for bee, start, radius, height, speed, phase in self.bees:   # rozzłoszczony rój krąży tam, gdzie był ul
            t = self.age - start
            if t < 0:
                continue
            k = 1.0 - math.exp(-t * 1.6)
            a = phase + speed * t
            r = radius * k * (1.0 + 0.25 * math.sin(t * 2.3 + phase))
            bx, by = x + math.cos(a) * r, y + math.sin(a) * r
            bz = z + 0.5 + (height - 0.2) * k + 0.18 * math.sin(t * 5.0 + phase)
            e = bee.entity
            if m.solid_at(bx, by, bz):                             # nie wlatujemy w ściany
                e.enabled = False
                continue
            e.enabled = True
            e.setPos(bx, bz, by)
            e.rotation = Vec3(0, -math.degrees(a) - (0 if speed > 0 else 180), 0)
            flap = math.sin(t * 160.0 + phase) * 55.0
            for pivot, side in bee.wings:
                pivot.rotation_z = flap * side

    @staticmethod
    def collide(m, old, new, v):
        """W co trafiła kropla: None = leci dalej, (None, 1) = podłoga, (oś, strona) = ściana. Strop tylko ją zatrzymuje."""
        if v.y < 0 and new.y <= m.floor_at(new.x, new.z, max(old.y, new.y)) and not m.solid_at(new.x, new.z, old.y + 0.02):
            return None, 1
        if not m.solid_at(new.x, new.z, new.y):
            return None
        if m.solid_at(new.x, old.z, old.y):
            return 0, (-1 if v.x > 0 else 1)
        if m.solid_at(old.x, new.z, old.y):
            return 1, (-1 if v.z > 0 else 1)
        if v.y > 0:                                                # strop: spada z powrotem
            v.y = 0.0
            new.y = old.y
            return None
        return None, 1

    # --- koniec ---
    def leave(self):
        """Nowa runda: ekran czyści się w CLEAR_TIME, a potem znika cała reszta."""
        if self.active and self.leaving is None:
            self.leaving = 0.0

    def clear(self):
        for e in [b[0] for b in self.blobs + self.straw + self.glows] + [s.entity for s in self.puddles + self.screen] \
                + [b[0].entity for b in self.bees]:
            destroy_tree(e)
        self.flash.enabled = False
        self.reset()
