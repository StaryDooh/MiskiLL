"""Ule do podkładania bomby (0.5.0.3): na jednej kratce stoją dwa drewniane ule z daszkami i słomiany ul na stołku.

Ul A ma ule żółte, ul B zielone – po tym widać z daleka, który jest który. Cała kratka to jedna siatka z kolorami
w wierzchołkach, bez tekstur (tak jak beczułka), więc karta rysuje ją jednym poleceniem. Dno jest na y = 0, a całość
mieści się w kratce i ma wysokość common.HIVE_HEIGHT, bo dla gry ul nadal jest przeszkodą na całą kratkę.
"""
import math

from beczulka import Siatka, shade, wezel

PAINT = {"1": (250, 190, 34), "2": (92, 160, 74)}       # ul A jest żółty, ul B zielony
ROOF, WOOD, HOLE = (128, 134, 142), (142, 96, 56), (58, 36, 20)
STRAW = (226, 176, 92)

# (x, z, obrót w stopniach, szerokość, wysokość do okapu, wysokość daszku): przód ula patrzy na zewnątrz kratki
BOXES = ((-0.235, 0.2, 0, 0.40, 1.42, 0.16), (0.235, 0.2, 0, 0.40, 1.16, 0.16))
SKEP = (0.0, -0.225, 0.262, 0.34, 0.98)                 # x, z, promień, wysokość stołka, wysokość słomianego ula
# Otwory, z których wylatują pszczoły: (x, z, wysokość, kierunek na zewnątrz)
HOLES = ((-0.235, 0.42, 0.34, 0, 1), (0.235, 0.42, 0.34, 0, 1), (0.0, -0.5, 0.5, 0, -1),
         (-0.45, 0.2, 0.75, -1, 0), (0.45, 0.2, 0.75, 1, 0))


class _Miejsce:
    """Dokłada do siatki płaskie ściany przesunięte i obrócone o wielokrotność 90 stopni."""

    def __init__(self, s, x, z, turn):
        self.s, self.x, self.z = s, x, z
        self.c, self.d = round(math.cos(math.radians(turn))), round(math.sin(math.radians(turn)))

    def face(self, points, normal, colors):
        """Wypukły wielokąt; colors – jeden kolor albo po jednym na wierzchołek."""
        s, c, d = self.s, self.c, self.d
        P = [(self.x + p[0] * c + p[2] * d, p[1], self.z - p[0] * d + p[2] * c) for p in points]
        n = (normal[0] * c + normal[2] * d, normal[1], -normal[0] * d + normal[2] * c)
        if not isinstance(colors, list):
            colors = [colors] * len(P)
        ids = [s.v(p, n, col) for p, col in zip(P, colors)]
        u, w = ([P[k][i] - P[0][i] for i in range(3)] for k in (1, 2))
        cross = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
        front = sum(a * b for a, b in zip(cross, n)) < 0
        for i in range(1, len(ids) - 1):
            s.tri += (ids[0], ids[i], ids[i + 1]) if front else (ids[0], ids[i + 1], ids[i])

    def box(self, x0, y0, z0, x1, y1, z1, col, dark=1.0, top=True, bottom=False):
        """Prostopadłościan; dark – o ile ciemniejszy jest dół ścian (udaje cień)."""
        low, high = shade(col, dark), col
        for n, a, b in (((0, 0, -1), (x0, z0), (x1, z0)), ((0, 0, 1), (x0, z1), (x1, z1)),
                        ((-1, 0, 0), (x0, z0), (x0, z1)), ((1, 0, 0), (x1, z0), (x1, z1))):
            self.face([(a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), (a[0], y1, a[1])], n, [low, low, high, high])
        if top:
            self.face([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], (0, 1, 0), col)
        if bottom:
            self.face([(x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)], (0, -1, 0), low)


def _drewniany(s, x, z, turn, width, high, gable, paint):
    """Ul z pudełek na nóżkach, z szarym dwuspadowym daszkiem; przód (wejście i półeczka) od strony +z."""
    m = _Miejsce(s, x, z, turn)
    w, legs = width / 2, 0.2
    for lx in (-w + 0.045, w - 0.045):
        for lz in (-w + 0.045, w - 0.045):
            m.box(lx - 0.035, 0, lz - 0.035, lx + 0.035, legs, lz + 0.035, WOOD, 0.7, top=False)
    m.box(-w - 0.005, legs - 0.02, -w - 0.005, w + 0.005, legs + 0.05, w + 0.005, shade(WOOD, 1.1), 0.8, bottom=True)
    # pudełka: każde z dwóch desek o trochę innym odcieniu, między pudełkami ciemna szpara
    bodies = 4 if high > 1.3 else 3
    y0 = legs + 0.05
    step = (high - y0) / bodies
    for i in range(bodies):
        a, b = y0 + step * i, y0 + step * (i + 1)
        out = 0.012 if i == bodies - 1 else 0.0                     # górne pudełko (pod daszkiem) trochę szersze
        m.box(-w + 0.012, a, -w + 0.012, w - 0.012, a + 0.016, w - 0.012, shade(paint, 0.5), top=False)
        mid = a + 0.016 + (b - a - 0.016) * 0.5
        m.box(-w - out, a + 0.016, -w - out, w + out, mid, w + out, shade(paint, (0.93, 0.99, 0.95, 1.0)[i]), 0.86, top=False, bottom=True)
        m.box(-w - out, mid, -w - out, w + out, b, w + out, shade(paint, (1.02, 0.96, 1.04, 0.98)[i]), 0.95)
        if i:                                                       # uchwyty – wycięcia w deskach z każdej strony
            y, h, e = mid + 0.01, 0.034, w + out + 0.003
            for n, side in (((0, 0, 1), 0), ((0, 0, -1), 0), ((1, 0, 0), 1), ((-1, 0, 0), 1)):
                k = e * (n[0] + n[2])
                q = [(-0.07, y), (0.07, y), (0.07, y + h), (-0.07, y + h)]
                m.face([(k, v, u) if side else (u, v, k) for u, v in q], n, [shade(paint, 0.62)] * 2 + [shade(paint, 0.4)] * 2)
    # wejście i półeczka do lądowania
    m.face([(-0.1, y0 + 0.05, w + 0.004), (0.1, y0 + 0.05, w + 0.004), (0.1, y0 + 0.1, w + 0.004), (-0.1, y0 + 0.1, w + 0.004)], (0, 0, 1), HOLE)
    m.box(-w + 0.01, y0 + 0.004, w, w - 0.01, y0 + 0.03, w + 0.075, shade(paint, 1.06), 0.75, bottom=True)
    # daszek: trójkąty szczytu w kolorze ula (przód i tył), dwie szare połacie z grubością
    over, thick = w + 0.035, 0.03
    slope = gable - thick
    top = high + slope
    for sign in (1, -1):
        m.face([(-w - 0.012, high, sign * (w + 0.012)), (w + 0.012, high, sign * (w + 0.012)), (0, top, sign * (w + 0.012))], (0, 0, sign), paint)
        eave = high - slope * (over - w) / w
        size = math.hypot(slope, w)
        n = (sign * slope / size, w / size, 0)
        a, b = (0, top), (sign * over, eave)                        # spód połaci: kalenica i okap
        light = shade(ROOF, 1.1)
        for k in range(3):                                          # trzy deski, każda w trochę innym odcieniu
            p = [(b[0] * t, a[1] + (b[1] - a[1]) * t + thick) for t in (k / 3, (k + 1) / 3)]
            col = shade(ROOF, (1.12, 1.0, 1.06)[k])
            m.face([(p[0][0], p[0][1], -over), (p[1][0], p[1][1], -over), (p[1][0], p[1][1], over), (p[0][0], p[0][1], over)], n,
                   [col, shade(col, 0.88), shade(col, 0.88), col])
        m.face([(a[0], a[1], -over), (b[0], b[1], -over), (b[0], b[1], over), (a[0], a[1], over)], (-n[0], -n[1], 0), shade(ROOF, 0.6))
        m.face([(b[0], b[1], -over), (b[0], b[1] + thick, -over), (b[0], b[1] + thick, over), (b[0], b[1], over)], (sign, 0, 0), light)
        for front in (1, -1):
            m.face([(a[0], a[1], front * over), (b[0], b[1], front * over), (b[0], b[1] + thick, front * over), (a[0], a[1] + thick, front * over)],
                   (0, 0, front), light)


def _slomiany(s, x, z, r, stool, high):
    """Słomiana kopułka z wałków, na drewnianym stołku; wejście od strony -z."""
    m = _Miejsce(s, x, z, 0)
    w = r - 0.01
    for lx in (-w + 0.06, w - 0.06):
        for lz in (-w + 0.06, w - 0.06):
            m.box(lx - 0.035, 0, lz - 0.035, lx + 0.035, stool - 0.05, lz + 0.035, WOOD, 0.7, top=False)
    m.box(-w, stool - 0.055, -w, w, stool, w, shade(WOOD, 1.2), 0.8, bottom=True)
    rolls, seg = 9, 24
    height = high - 0.025

    def radius(t):                                                  # t: 0 = dół, 1 = czubek
        k = max(0.0, (t - 0.2) / 0.8)
        return r * (0.93 + 0.07 * min(1.0, t / 0.2)) * math.sqrt(1.0 - 0.9 * k ** 2.7)

    rows = []
    for i in range(rolls):
        a, b = i / rolls, (i + 1) / rolls
        ra, rb = radius(a), radius(b)
        lean = math.atan2(ra - rb, (b - a) * height)
        for t, out, tilt, light in ((a, -0.016, lean - 0.8, 0.62), (a + (b - a) * 0.3, 0.0, lean - 0.3, 0.98),
                                    (a + (b - a) * 0.72, 0.0, lean + 0.4, 1.06), (b, -0.016, lean + 0.9, 0.74)):
            rr = max(0.01, ra + (rb - ra) * (t - a) / (b - a) + out)
            row = []
            for j in range(seg + 1):
                ang = math.tau * j / seg
                stitch = 0.86 if (j % seg + i) % 3 == 0 else 1.0     # przeszycia wałków
                row.append(s.v((x + math.cos(ang) * rr, stool + height * t, z + math.sin(ang) * rr),
                               (math.cos(ang) * math.cos(tilt), math.sin(tilt), math.sin(ang) * math.cos(tilt)),
                               shade(STRAW, light * stitch * (0.97 if i % 2 else 1.03))))
            rows.append(row)
    tip = s.v((x, stool + high, z), (0, 1, 0), shade(STRAW, 1.05))
    rows.append([tip] * (seg + 1))
    s.grid(rows)
    # wejście: ciemny łuk tuż przed słomą, w jasnej obwódce
    for size, depth, col in ((0.082, 0.004, shade(STRAW, 0.72)), (0.06, 0.008, HOLE)):
        arc = [(-size, 0.004)] + [(-size * math.cos(math.pi * k / 8), size + size * math.sin(math.pi * k / 8)) for k in range(9)] + [(size, 0.004)]
        m.face([(u, stool + v, -math.sqrt(r * r - u * u) - depth) for u, v in arc], (0, 0, -1), col)


def zbuduj(kind):
    """Siatka całej kratki; kind – znak kratki ('1' = ul A, '2' = ul B)."""
    s = Siatka()
    for x, z, turn, width, high, gable in BOXES:
        _drewniany(s, x, z, turn, width, high, gable, PAINT[kind])
    _slomiany(s, *SKEP)
    return s


_gotowe = {}


def make_hive(parent, kind, **kw):
    """Ule stojące na ziemi (kw: położenie, obrót...)."""
    from panda3d.core import NodePath
    from ursina import Entity
    from efekty import MIS_SHADER
    if kind not in _gotowe:
        _gotowe[kind] = NodePath(wezel(zbuduj(kind)))
    entity = Entity(parent=parent, shader=MIS_SHADER, **kw)
    _gotowe[kind].copyTo(entity)
    return entity
