"""Zielona mgiełka po bąku misia (0.5.2.0, klawisz P): wygląd chmur po stronie gracza.

Kiedy chmura powstaje i znika, decyduje serwer (server.Smoke), a jej wielkość i gęstość liczy common.smoke_size.
Jedna chmura to jedno polecenie rysowania: SLICES przezroczystych warstw ustawionych przodem do kamery, od najdalszej do
najbliższej. Kształt i kłęby liczy karta graficzna. Liczba warstw jest stała, więc nawet gracz stojący w środku chmury ma na
ekranie najwyżej kilka warstw. Mgiełka nie przechodzi przez ściany, stropy i podłogi: shader dostaje mały obrazek z kratkami,
do których z miejsca bąka da się dojść.
Moduł importuje Ursinę, więc wczytuje go tylko gra (tak jak efekty.py).
"""
import math

from panda3d.core import (BoundingSphere, Geom, GeomNode, GeomTriangles, GeomVertexData, GeomVertexFormat, GeomVertexWriter,
                          Point3, SamplerState, Texture, TransparencyAttrib)
from ursina import Entity, Vec4
from ursina.shader import Shader

from common import BEAR_HEIGHT, SMOKE_LIFE, SMOKE_MIDDLE, SMOKE_RADIUS, smoke_hides, smoke_size

SLICES = 7
CELLS = 8                  # obrazek ścian: tyle na tyle kratek dookoła chmury

MGIELKA_SHADER = Shader(name="miski_mgielka_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ProjectionMatrix;
uniform mat4 p3d_ViewMatrix;
uniform mat4 p3d_ViewMatrixInverse;
uniform mat4 p3d_ModelMatrix;
uniform vec4 puff;            // promień, gęstość, ziarno kształtu, wiek
in vec4 p3d_Vertex;           // x, y: miejsce na warstwie, z: która warstwa (-1 = najbliższa, 1 = najdalsza)
out vec3 d;                   // miejsce względem środka chmury
out vec3 world;
out float view_dist;
void main() {
    float size = sqrt(1.0 - p3d_Vertex.z * p3d_Vertex.z) * puff.x * 1.08;
    d = p3d_ViewMatrixInverse[0].xyz * p3d_Vertex.x * size + p3d_ViewMatrixInverse[1].xyz * p3d_Vertex.y * size
        - p3d_ViewMatrixInverse[2].xyz * p3d_Vertex.z * puff.x;
    world = p3d_ModelMatrix[3].xyz + d;
    vec4 eye = p3d_ViewMatrix * vec4(world, 1.0);
    view_dist = -eye.z;
    gl_Position = p3d_ProjectionMatrix * eye;
}
""", fragment="""
#version 140
uniform sampler2D walls;      // 1 = kratka, w której może być mgiełka
uniform vec4 area;            // lewy dolny róg obrazka ścian (x, z świata), podłoga, strop
uniform vec4 puff;
in vec3 d;
in vec3 world;
in float view_dist;
out vec4 fragColor;
void main() {
    float r = length(d) / puff.x;
    float a = puff.y * smoothstep(0.35, 1.1, view_dist);          // tuż przed oczami (i na broni) mgiełki nie ma
    a *= smoothstep(area.z - 0.2, area.z + 0.35, world.y) * (1.0 - smoothstep(area.w - 0.25, area.w, world.y));
    if (r > 1.25 || a <= 0.0) discard;
    a *= smoothstep(0.5, 0.72, texture(walls, (world.xz - area.xy) / 8.0).r);
    // kłęby: kilka pofalowanych sinusów, powoli unoszą się i kręcą
    vec3 p = d * 1.9 + vec3(puff.z, puff.z * 1.7 - puff.w * 0.55, puff.z * 0.6);
    p += 0.8 * sin(p.yzx * 1.25 + vec3(0.0, 1.3, 2.6) + puff.w * 0.5);
    float n = sin(p.x) * sin(p.y * 1.1) + 0.55 * sin(p.z * 1.9 + p.x) * sin(p.y * 2.3 - p.z);
    a *= smoothstep(1.0, 0.62, r + 0.13 * n) * (0.8 + 0.1 * n);
    if (a < 0.004) discard;
    vec3 c = mix(vec3(0.38, 0.56, 0.17), vec3(0.76, 0.88, 0.42), clamp(0.5 + 0.34 * n + 0.22 * d.y / puff.x, 0.0, 1.0));
    fragColor = vec4(c, a);
}
""", geometry="")

_slices = None


def _model():
    """Warstwy chmury: kwadraty od najdalszego do najbliższego (tak trzeba rysować przezroczyste rzeczy)."""
    global _slices
    if _slices is None:
        data = GeomVertexData("mgielka", GeomVertexFormat.getV3(), Geom.UHStatic)
        put, tris = GeomVertexWriter(data, "vertex"), GeomTriangles(Geom.UHStatic)
        for i in range(SLICES):
            z = 1.0 - (2 * i + 1) / SLICES
            for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                put.addData3(x, y, z)
            tris.addVertices(4 * i, 4 * i + 1, 4 * i + 2)
            tris.addVertices(4 * i, 4 * i + 2, 4 * i + 3)
        geom = Geom(data)
        geom.addPrimitive(tris)
        _slices = GeomNode("mgielka")
        _slices.addGeom(geom)
        _slices.setBounds(BoundingSphere(Point3(0, 0, 0), SMOKE_RADIUS * 1.2))      # miejsca warstw liczy dopiero shader
        _slices.setFinal(True)
    return _slices


def reachable(m, x, y, z):
    """Kratki (x, y), do których mgiełka dochodzi z miejsca (x, y) na podłodze z, i wysokość najniższej podłogi (nie niżej niż 1,6 pod chmurą) i najniższego stropu."""
    cx, cy = math.floor(x), math.floor(y)
    found, todo = {(cx, cy)}, [(cx, cy)]
    while todo:
        ix, iy = todo.pop()
        for nx, ny in ((ix + 1, iy), (ix - 1, iy), (ix, iy + 1), (ix, iy - 1)):
            if (nx, ny) not in found and -CELLS // 2 <= nx - cx < CELLS // 2 and -CELLS // 2 <= ny - cy < CELLS // 2 \
                    and math.hypot(nx + 0.5 - x, ny + 0.5 - y) < SMOKE_RADIUS + 0.7 and not m.solid_at(nx + 0.5, ny + 0.5, z + 1.2):
                found.add((nx, ny))
                todo.append((nx, ny))
    floors = [f for f in (m.floor_at(ix + 0.5, iy + 0.5, z) for ix, iy in found) if f > z - 1.6]
    return found, min(floors, default=z), min(m.ceiling_height(ix + 0.5, iy + 0.5, z + 0.5, 0.0) for ix, iy in found)


class _Cloud:
    def __init__(self, m, sid, x, y, z, age):
        self.x, self.y, self.h, self.age, self.leaving = x, y, z + SMOKE_MIDDLE, age, None
        self.seed = sid * 2.39 % 40.0
        cells, low, top = reachable(m, x, y, z)
        ox, oy = math.floor(x) - CELLS // 2, math.floor(y) - CELLS // 2
        walls = Texture("mgielka")
        walls.setup2dTexture(CELLS, CELLS, Texture.T_unsigned_byte, Texture.F_red)
        walls.setRamImage(bytes(255 if (ox + i, oy + j) in cells else 0 for j in range(CELLS) for i in range(CELLS)))
        walls.setMagfilter(SamplerState.FT_linear)
        walls.setMinfilter(SamplerState.FT_linear)
        walls.setWrapU(SamplerState.WM_clamp)
        walls.setWrapV(SamplerState.WM_clamp)
        self.entity = e = Entity(shader=MGIELKA_SHADER, position=(x, self.h, y), add_to_scene_entities=False)
        e.attachNewNode(_model())
        e.setTransparency(TransparencyAttrib.MAlpha)
        e.setDepthWrite(False)
        e.setTwoSided(True)
        e.setShaderInput("walls", walls)
        e.setShaderInput("area", Vec4(ox, oy, low, min(top, 1000.0)))
        self.draw()

    def draw(self):
        radius, strength = smoke_size(self.age)
        if self.leaving is not None:
            strength *= self.leaving
        self.entity.setShaderInput("puff", Vec4(radius, strength, self.seed, self.age))


class SmokeClouds:
    """Wszystkie mgiełki na mapie. take() – lista z serwera, update(dt) – w każdej klatce, clear() – nowa mapa."""

    def __init__(self):
        self.clouds = {}           # numer -> _Cloud
        self.gone = []             # serwer już ich nie ma (nowa runda): szybko rzedną

    def take(self, rows, m):
        """rows: [(numer, kto, x, y, z, wiek)]. Zwraca wiersze chmur, które właśnie powstały (dźwięk)."""
        new = [row for row in rows if row[0] not in self.clouds and row[5] < SMOKE_LIFE]
        for sid, _owner, x, y, z, age in new:
            self.clouds[sid] = _Cloud(m, sid, x, y, z, age)
        for sid in self.clouds.keys() - {row[0] for row in rows}:
            cloud = self.clouds.pop(sid)
            cloud.leaving = 1.0
            self.gone.append(cloud)
        return [row for row in new if row[5] < 1.0]

    def hides(self, eye, bear):
        """Czy mgiełka zasłania misia, który stoi w bear, przed okiem eye (miejsca w układzie Ursiny)."""
        return smoke_hides([(c.x, c.y, c.h, c.age) for c in self.clouds.values()],
                           eye[0], eye[2], eye[1], bear[0], bear[2], bear[1] + BEAR_HEIGHT * 0.55)

    def update(self, dt):
        for cloud in self.clouds.values():
            cloud.age += dt
            cloud.draw()
        for cloud in self.gone:
            cloud.leaving -= dt * 3
            if cloud.leaving > 0:
                cloud.draw()
            else:
                cloud.entity.removeNode()
        self.gone = [c for c in self.gone if c.leaving > 0]

    def clear(self):
        for cloud in [*self.clouds.values(), *self.gone]:
            cloud.entity.removeNode()
        self.clouds, self.gone = {}, []
