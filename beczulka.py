"""Beczułka z miodkiem (0.5.0.2): jasne drewno, miód spływający z góry, napis „MIÓD” i biały krzyż na zielonym kółku.

Cała beczułka to jedna siatka z kolorami w wierzchołkach, bez tekstur (litery też są z trójkątów), więc karta rysuje ją
jednym poleceniem. Dno jest na y = 0. Znak: NIE czerwony krzyż na białym tle – chroni go ustawa o Polskim Czerwonym Krzyżu.
"""
import math
from array import array

H = 0.5
SEG = 36
WOOD = [(222, 164, 96), (206, 146, 80), (232, 178, 110), (212, 154, 88)]
STEEL, HONEY, HONEY_L = (98, 104, 116), (250, 164, 16), (255, 206, 70)
INK, WHITE = (74, 38, 16), (252, 250, 244)
GREEN = (18, 140, 74)


def radius(y):
    return 0.215 - 0.05 * ((y - H / 2) / (H / 2)) ** 2


class Siatka:
    def __init__(self):
        self.pos, self.nor, self.col, self.tri = [], [], bytearray(), []

    def v(self, p, n, c):
        self.pos += p
        self.nor += n
        self.col += bytes((*(max(0, min(255, int(k))) for k in c), 255))
        return len(self.pos) // 3 - 1

    def grid(self, rows):
        """rows: rzędy (od dołu) numerów wierzchołków, w rzędzie rosnący kąt; ściana na zewnątrz."""
        for a, b in zip(rows, rows[1:]):
            for i in range(len(a) - 1):
                for t in ((a[i], a[i + 1], b[i]), (a[i + 1], b[i + 1], b[i])):
                    if len(set(t)) == 3:
                        self.tri += t

    def wrap(self, ang, y, out, c, ny=0.0):
        r = radius(y) + out
        k = math.sqrt(1 - ny * ny)
        return self.v((math.cos(ang) * r, y, math.sin(ang) * r), (math.cos(ang) * k, ny, math.sin(ang) * k), c)


def shade(c, k):
    return tuple(x * k for x in c)


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def ring(cx, cy, rx, ry, w, n=16):
    P = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    return [[(cx + a[0] * (rx - w), cy + a[1] * (ry - w)), (cx + a[0] * rx, cy + a[1] * ry),
             (cx + b[0] * rx, cy + b[1] * ry), (cx + b[0] * (rx - w), cy + b[1] * (ry - w))] for a, b in zip(P, P[1:])]


def napis():
    """MIÓD: czworokąty, wysokość liter 1, środek w x = 0."""
    w = 0.25
    q = []
    m = -1.98
    q += [rect(m, 0, m + w, 1), rect(m + 0.85, 0, m + 0.85 + w, 1)]
    q += [[(m + .02, 1), (m + 0.425, 0.28), (m + 0.675, 0.28), (m + 0.3, 1)], [(m + .425, .28), (m + .675, .28), (m + 1.08, 1), (m + .8, 1)]]
    i = m + 1.33
    q += [rect(i, 0, i + w, 1)]
    o = i + 0.93
    q += ring(o, 0.5, 0.46, 0.52, 0.24)
    q += [[(o - .1, 1.1), (o + .08, 1.1), (o + .28, 1.36), (o + .02, 1.36)]]
    d = o + 0.68
    q += [rect(d, 0, d + w, 1)]
    n = 8
    A = [(-math.pi / 2 + math.pi * k / n) for k in range(n + 1)]
    out = [(d + .36 + .46 * math.cos(a), .5 + .5 * math.sin(a)) for a in A]
    inn = [(d + .34 + .24 * math.cos(a), .5 + .28 * math.sin(a)) for a in A]
    out, inn = [(d + w - .04, 0)] + out + [(d + w - .04, 1)], [(d + w - .04, .22)] + inn + [(d + w - .04, .78)]
    q += [[a, b, c, e] for a, b, c, e in zip(inn, out, out[1:], inn[1:])]
    return q


def etykieta(s, ang, quads, cx, cy, k, out, col):
    """Czworokąty z płaskiego rysunku na beczułkę; szerokie dzieli, żeby szły po krzywiźnie."""
    for a, b, c, d in quads:
        wide = max(p[0] for p in (a, b, c, d)) - min(p[0] for p in (a, b, c, d))
        n = max(1, math.ceil(wide * k / 0.034))

        def at(p, r, t):
            return (p[0] + (r[0] - p[0]) * t, p[1] + (r[1] - p[1]) * t)

        lo, hi = [], []
        for i in range(n + 1):
            for row, p in ((lo, at(a, b, i / n)), (hi, at(d, c, i / n))):
                y = cy + p[1] * k
                row.append(s.wrap(ang + (cx + p[0] * k) / 0.21, y, out, col))      # x w prawo dla patrzącego z zewnątrz
        for i in range(n):
            for t in ((lo[i], lo[i + 1], hi[i]), (lo[i + 1], hi[i + 1], hi[i])):
                P = [s.pos[3 * j:3 * j + 3] for j in t]
                u, w = [[P[m][z] - P[0][z] for z in range(3)] for m in (1, 2)]
                cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
                N = s.nor[3 * t[0]:3 * t[0] + 3]
                s.tri += t if sum(x * y for x, y in zip(cr, N)) < 0 else (t[0], t[2], t[1])


def kolo(r, n=20):
    # poziome paski: dobrze układają się na krzywiźnie
    h = n // 2
    up = [(-r * math.cos(math.pi * i / h), r * math.sin(math.pi * i / h)) for i in range(h + 1)]
    return [[(a[0], -a[1]), (b[0], -b[1]), b, a] for a, b in zip(up, up[1:])]


def krzyz(a, w):
    return [rect(-a, -w, a, w), rect(-w, -a, w, -w + .001), rect(-w, w - .001, w, a)]


def zbuduj(pasy=3):
    """Cała beczułka; pasy – ile razy dookoła powtarza się napis ze znakiem."""
    s = Siatka()
    # klepki: 12, każda jaśniejsza w środku i ciemniejsza na brzegu (szpara)
    ys = [0, 0.1, 0.25, 0.4, H]
    for k in range(12):
        a0 = 2 * math.pi * k / 12
        da = 2 * math.pi / 12
        c = WOOD[k * 7 % 4 if k % 2 else (k // 2) % 4]
        rows = []
        for y in ys:
            dark = 0.8 if y == 0 else 1.0
            rows.append([s.wrap(a0 + da * t, y, 0, shade(c, m * dark), 0.0) for t, m in ((0, .55), (.09, 1), (.5, 1.04), (.91, 1), (1, .55))])
        s.grid(rows)
    # obręcze
    for y0, y1 in ((0.035, 0.08), (0.425, 0.47)):
        A = [2 * math.pi * i / SEG for i in range(SEG + 1)]
        s.grid([[s.wrap(a, y0, 0, shade(STEEL, .6), -.7) for a in A], [s.wrap(a, y0 + .003, .011, STEEL) for a in A],
                [s.wrap(a, y1 - .003, .011, shade(STEEL, 1.25)) for a in A], [s.wrap(a, y1, 0, shade(STEEL, 1.4), .7) for a in A]])
    # miód: czapka z zaciekami; długie zacieki tylko między etykietami
    def drip(a):
        best = 0.02 + 0.006 * math.sin(5 * a)
        for c, w, l in DRIPS:
            d = abs((a - c + math.pi) % (2 * math.pi) - math.pi)
            if d < w:
                best = max(best, l * (1 - (d / w) ** 3))
        return best
    DRIPS = []
    for i in range(pasy):
        mid = 2 * math.pi * (i + .5) / pasy
        DRIPS += [(mid - .02, .19, (.2, .15, .24)[i % 3]), (mid + .36, .15, (.09, .12, .08)[i % 3]), (mid - .39, .15, (.1, .07, .11)[i % 3]),
                  (mid + math.pi / pasy + .1, .17, .05)]
    n = 90
    A = [2 * math.pi * i / n for i in range(n + 1)]
    rows = [[] for _ in range(6)]
    for a in A:
        l = drip(a)
        yb = H - l
        rows[0].append(s.wrap(a, yb, .002, shade(HONEY, .8), -.5))
        rows[1].append(s.wrap(a, yb + min(.018, l * .4), .021, HONEY, 0))
        rows[2].append(s.wrap(a, yb + max(l * .5, min(.018, l * .4) + .001), .021, HONEY, 0))
        rows[3].append(s.wrap(a, H - .002, .018, HONEY_L, .5))
        for row, r, y, c in ((rows[4], .14, H + .022, HONEY), (rows[5], .0, H + .034, HONEY_L)):
            row.append(s.v((math.cos(a) * r, y, math.sin(a) * r), (math.cos(a) * .2, .98, math.sin(a) * .2), c))
    s.grid(rows)
    # etykiety
    for i in range(pasy):
        a = 2 * math.pi * i / pasy
        etykieta(s, a, napis(), 0, .292, .088, .005, INK)
        etykieta(s, a, kolo(.082), 0, .185, 1, .004, shade(GREEN, .55))
        etykieta(s, a, kolo(.075), 0, .185, 1, .007, GREEN)
        etykieta(s, a, krzyz(.054, .019), 0, .185, 1, .010, WHITE)
    return s


def wezel(s):
    """Siatka jako gotowa bryła Pandy (jedno polecenie rysowania)."""
    from panda3d.core import (Geom, GeomEnums, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData, GeomVertexFormat)
    fmt = GeomVertexFormat()
    fmt.addArray(GeomVertexArrayFormat("vertex", 3, GeomEnums.NT_float32, GeomEnums.C_point))
    fmt.addArray(GeomVertexArrayFormat("normal", 3, GeomEnums.NT_float32, GeomEnums.C_normal))
    fmt.addArray(GeomVertexArrayFormat("color", 4, GeomEnums.NT_uint8, GeomEnums.C_color))
    vd = GeomVertexData("beczulka", GeomVertexFormat.registerFormat(fmt), Geom.UHStatic)
    vd.setNumRows(len(s.pos) // 3)
    for i, d in enumerate((array("f", s.pos).tobytes(), array("f", s.nor).tobytes(), bytes(s.col))):
        vd.modifyArray(i).modifyHandle().setData(d)
    pr = GeomTriangles(Geom.UHStatic)
    pr.setIndexType(GeomEnums.NT_uint16)
    ar = pr.modifyVertices()
    ar.setNumRows(len(s.tri))
    ar.modifyHandle().setData(array("H", s.tri).tobytes())
    g = Geom(vd)
    g.addPrimitive(pr)
    node = GeomNode("beczulka")
    node.addGeom(g)
    return node


_gotowa = None


def make_honey_barrel(parent, **kw):
    """Beczułka stojąca na ziemi (kw: położenie, obrót...). Wszystkie beczułki dzielą jedną siatkę."""
    global _gotowa
    from panda3d.core import NodePath
    from ursina import Entity
    from efekty import MIS_SHADER
    if _gotowa is None:
        _gotowa = NodePath(wezel(zbuduj()))
    entity = Entity(parent=parent, shader=MIS_SHADER, scale=1.15, **kw)
    _gotowa.copyTo(entity)
    return entity
