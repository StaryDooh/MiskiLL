"""Drzewko (0.5.1.0): mały świerk, który stoi na jednej kratce i zasłania przed strzałami.

Gałęzie zaczynają się tuż nad ziemią i wypełniają prawie całą kratkę (przekrój to kwadrat z zaokrąglonymi rogami), bo dla gry
drzewko jest przeszkodą na całą kratkę do wysokości common.TREE_HEIGHT: gdzie widać gałęzie, tam zatrzymują się kulki.
Siatka ma kolory w wierzchołkach i żadnych tekstur (tak jak ule i beczułka). Sąsiednie drzewka są sklejane w jedną bryłę,
więc nawet las to dla karty graficznej kilka poleceń rysowania.
"""
import math

from beczulka import Siatka, shade, wezel
from common import SLAB, STORY_HEIGHT

HEIGHT = 2.72                      # z czubkiem; pod stropem piętra jest 2,8 miejsca
GREEN, TRUNK = (62, 146, 66), (134, 88, 52)
# piętra gałęzi: (wysokość dołu, promień dołu, wysokość góry, promień góry, jasność)
TIERS = ((0.20, 0.52, 1.06, 0.27, 0.84), (0.78, 0.50, 1.62, 0.23, 0.95), (1.34, 0.42, 2.12, 0.15, 1.06), (1.88, 0.30, HEIGHT, 0.0, 1.18))
SEG = 20
PATCH = 8                          # drzewka z kwadratu tylu kratek to jedna bryła (karta pomija te, których nie widać)


def _square(ang):
    """Przekrój: kwadrat z zaokrąglonymi rogami zamiast koła, żeby w rogach kratki nie było prześwitów."""
    return (math.cos(ang) ** 4 + math.sin(ang) ** 4) ** -0.25


def zbuduj():
    s = Siatka()
    rows = []
    for y, r, k in ((0.0, 0.17, 0.62), (0.07, 0.12, 0.9), (0.5, 0.1, 0.7)):
        rows.append([s.v((math.cos(math.tau * j / 8) * r, y, math.sin(math.tau * j / 8) * r),
                         (math.cos(math.tau * j / 8), 0.1, math.sin(math.tau * j / 8)), shade(TRUNK, k)) for j in range(9)])
    s.grid(rows)
    for t, (y0, r0, y1, r1, light) in enumerate(TIERS):
        turn = math.pi / SEG * (t % 2)                               # zęby gałęzi mijają się na kolejnych piętrach
        rows = [[] for _ in range(4)]
        for j in range(SEG + 1):
            a = math.tau * j / SEG + turn
            c, d, q = math.cos(a), math.sin(a), _square(a)
            tip = j % 2 == 0                                         # co drugi punkt to koniec gałęzi: dalej, niżej i jaśniej
            wave = 0.03 * math.sin(3 * a + 2 * t)
            hem = r0 * q * (1.07 if tip else 0.93)
            low = y0 + wave + (0.0 if tip else 0.09)
            up = 0.5
            n = (c * (1 - up), up, d * (1 - up))
            size = math.sqrt(sum(v * v for v in n))
            n = tuple(v / size for v in n)
            for row, rr, y, normal, k in ((rows[0], 0.08, y0 + 0.2, (0, -1, 0), 0.4),       # spód gałęzi, w cieniu
                                          (rows[1], hem, low, n, 1.16 if tip else 0.8),
                                          (rows[2], (r0 * 0.5 + r1 * 0.5) * (1.0 if r1 else 0.9) * (1 + (q - 1) * 0.6), (y0 + y1) / 2 + 0.03, n, 0.98 if tip else 0.86),
                                          (rows[3], r1, y1, n, 0.7 if r1 else 1.15)):
                row.append(s.v((c * rr, y, d * rr), normal, shade(GREEN, light * k)))
        s.grid(rows)
    return s


_gotowe = None


def plant_trees(parent, m):
    """Sadzi wszystkie drzewka mapy m (GameMap.trees) w bryle świata parent."""
    global _gotowe
    from panda3d.core import NodePath
    from ursina import Entity
    from efekty import MIS_SHADER
    if m.trees and _gotowe is None:
        _gotowe = NodePath(wezel(zbuduj()))
    patches = {}
    for x, y, z in m.trees:
        patches.setdefault((int(x) // PATCH, int(y) // PATCH, int((z + 0.01) // STORY_HEIGHT)), []).append((x, y, z))
    for trees in patches.values():
        group = Entity(parent=parent, shader=MIS_SHADER)
        all_in_one = group.attachNewNode("drzewka")
        for x, y, z in trees:
            seed = int(x) * 7 + int(y) * 13                          # każde trochę inne, ale zawsze tak samo na tym samym miejscu
            tree = _gotowe.copyTo(all_in_one)
            high = 0.93 + 0.07 * (seed % 5) / 4
            story = min(len(m.stories) - 1, int((z + 0.01) // STORY_HEIGHT))
            above = m.stories[story + 1:story + 2]
            if above and above[0].cell(int(x), int(y)) != "-":       # pod stropem: na podwyższeniu drzewko jest niższe
                high = min(high, ((story + 1) * STORY_HEIGHT - SLAB - z) / HEIGHT)
            tree.setPos(x, z, y)
            tree.setH(90 * (seed % 4))
            tree.setSy(max(0.05, high))
        all_in_one.flattenStrong()
