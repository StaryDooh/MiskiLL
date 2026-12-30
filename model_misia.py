"""Kształt misia (narzędzie autora) – zapisuje gotowe siatki do mis_siatka.py (0.5.0.1).

Uruchomienie po zmianie kształtu:  python model_misia.py   (wymaga numpy; gra go NIE potrzebuje)

Miś był sklejony z kul po 960 trójkątów, więc między kulami było widać ostre szwy, a karta graficzna rysowała
ok. 30 tysięcy trójkątów na misia. Tu każda część (tułów, głowa, noga...) jest jedną gładką bryłą: kule i kapsułki
zlewają się ze sobą jak z plasteliny (pole odległości i „gładka suma”), a potem pole zamieniane jest na siatkę.
W siatce zapisane są też: jasne plamy futra i cienie w zagłębieniach (policzone tutaj, więc w grze nic nie kosztują).

Układ: x w bok, y w górę, z do przodu. Każda część ma początek w swoim stawie (patrz STAWY)."""
import base64
import zlib

import numpy as np

# Miejsca stawów w misiu stojącym (te same liczby bierze modele.make_bear)
HIP, KNEE, NECK, SHOULDER = (0.15, 0.46, 0.0), (0.0, -0.21, 0.0), (0.0, 1.05, 0.0), (0.29, 0.98, 0.0)
FUR, INK, WHITE = 0, 1, 2          # rodzaj koloru wierzchołka


def V(*p):
    return np.array(p, float)


def ellipsoid(p, c, r):
    q, r = p - V(*c), V(*r)
    k0 = np.linalg.norm(q / r, axis=-1)
    k1 = np.linalg.norm(q / (r * r), axis=-1)
    return k0 * (k0 - 1) / np.maximum(k1, 1e-9)


def capsule(p, a, b, ra, rb):
    a, b = V(*a), V(*b)
    t = np.clip(((p - a) @ (b - a)) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - a - t[..., None] * (b - a), axis=-1) - (ra + (rb - ra) * t)


def union(k, *ds):
    d = ds[0]
    for e in ds[1:]:
        h = np.clip(0.5 + 0.5 * (e - d) / k, 0, 1)
        d = e + (d - e) * h - k * h * (1 - h)
    return d


def carve(k, d, hole):
    return -union(k, -d, hole)


def soft(d, width):
    """1 w środku plamy (d < 0), 0 na zewnątrz, z miękkim brzegiem."""
    t = np.clip(0.5 - d / width, 0, 1)
    return t * t * (3 - 2 * t)


# --- Części misia: (pole odległości, jasność plam) ------------------------------------------------
def torso(p):
    d = union(0.16, ellipsoid(p, (0, 0.63, 0.015), (0.305, 0.29, 0.265)), ellipsoid(p, (0, 0.9, 0), (0.235, 0.23, 0.19)))
    d = union(0.07, d, *(ellipsoid(p, (0.225 * s, 0.965, 0), (0.1, 0.09, 0.1)) for s in (-1, 1)))
    return union(0.03, d, ellipsoid(p, (0, 0.55, -0.285), (0.075, 0.075, 0.07)))


def torso_light(p):
    return soft(ellipsoid(p, (0, 0.65, 0.3), (0.205, 0.245, 0.24)), 0.05)


def muzzle(p):
    return ellipsoid(p, (0, 0.085, 0.215), (0.125, 0.092, 0.115))


def head(p):
    d = union(0.1, ellipsoid(p, (0, 0.2, 0), (0.255, 0.225, 0.225)), ellipsoid(p, (0, 0.095, 0.02), (0.245, 0.15, 0.195)))
    for s in (-1, 1):
        d = union(0.045, d, ellipsoid(p, (0.195 * s, 0.375, -0.01), (0.092, 0.092, 0.05)))
    for s in (-1, 1):
        d = carve(0.02, d, ellipsoid(p, (0.2 * s, 0.38, 0.055), (0.055, 0.055, 0.04)))
    return union(0.035, d, muzzle(p))


def head_light(p):
    ears = [soft(ellipsoid(p, (0.2 * s, 0.38, 0.05), (0.062, 0.062, 0.05)), 0.02) for s in (-1, 1)]
    return np.maximum.reduce([soft(muzzle(p) - 0.006, 0.022), *ears])


def thigh(p):
    return capsule(p, (0, -0.02, 0), (0, -0.21, 0.0), 0.128, 0.09)     # w kolanie węższe niż łydka, żeby bryły nie migotały


def shin(p):
    d = union(0.06, capsule(p, (0, 0, 0), (0, -0.15, 0), 0.096, 0.088), ellipsoid(p, (0, -0.185, 0.055), (0.112, 0.075, 0.155)))
    return carve(0.03, d, p[..., 1] + 0.25)           # płaska podeszwa


def shin_light(p):                                    # poduszeczki pod łapą
    d = np.minimum(ellipsoid(p, (0, -0.26, 0.02), (0.062, 0.04, 0.062)),
                   np.minimum.reduce([ellipsoid(p, (x, -0.245, z), (0.024, 0.05, 0.026))
                                      for x, z in ((-0.058, 0.115), (0, 0.142), (0.058, 0.115))]))
    return soft(d, 0.02)


def free_arm(p):                                      # lewa ręka, lekko zgięta w łokciu
    d = union(0.05, capsule(p, (0, -0.01, 0), (0, -0.17, -0.015), 0.09, 0.075),
              capsule(p, (0, -0.17, -0.015), (0, -0.29, 0.075), 0.073, 0.066))
    return union(0.03, d, ellipsoid(p, (0, -0.315, 0.095), (0.078, 0.078, 0.078)))


def gun_arm(p):                                       # prawa ręka wyciągnięta do przodu
    d = union(0.05, capsule(p, (0, -0.01, 0), (0, -0.075, 0.12), 0.09, 0.076),
              capsule(p, (0, -0.075, 0.12), (0, -0.08, 0.27), 0.074, 0.066))
    return union(0.03, d, ellipsoid(p, (0, -0.08, 0.3), (0.077, 0.075, 0.075)))


def none(p):
    return np.zeros(p.shape[:-1])


PARTS = {   # nazwa: (kształt, plamy, wielkość oczka siatki, położenie w całym misiu)
    "tulow": (torso, torso_light, 0.044, [(0, 0, 0)]),
    "glowa": (head, head_light, 0.029, [NECK]),
    "udo": (thigh, none, 0.036, [HIP, (-HIP[0], *HIP[1:])]),
    "lydka": (shin, shin_light, 0.03, [(s * HIP[0], HIP[1] + KNEE[1], 0) for s in (1, -1)]),
    "reka": (free_arm, none, 0.031, [(-SHOULDER[0], *SHOULDER[1:])]),
    "reka_z_bronia": (gun_arm, none, 0.031, [SHOULDER]),
}


# Bez cienia od tych części: ręka w biegu odchodzi od tułowia, a kolano się zgina – zostawałyby tam szare plamy
NO_SHADE = {"tulow": ("reka", "reka_z_bronia"), "udo": ("lydka",), "lydka": ("udo",)}


def whole(p, name):
    """Cały stojący miś, taki jak widzi go część name (do cieni w zagłębieniach)."""
    return np.minimum.reduce([part[0](p - V(*at)) for other, part in PARTS.items() if other not in NO_SHADE.get(name, ())
                              for at in part[3]])


def gradient(f, p, e=1e-3):
    g = np.stack([f(p + e * axis) - f(p - e * axis) for axis in np.eye(3)], -1)
    return g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)


def surface(f, cell):
    """Siatka powierzchni f = 0: jeden wierzchołek na oczko, przez które przechodzi powierzchnia („surface nets”)."""
    lo, hi = V(-0.5, -0.5, -0.5), V(0.5, 1.4, 0.5)
    n = np.ceil((hi - lo) / cell).astype(int) + 1
    lo = V(-(n[0] // 2) * cell - cell / 2, lo[1], lo[2])           # symetrycznie w x
    n[0] = 2 * (n[0] // 2) + 2
    grid = np.stack(np.meshgrid(*[lo[i] + cell * np.arange(n[i]) for i in range(3)], indexing="ij"), -1)
    d = f(grid)
    inside = d < 0
    corners = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = lambda a, c: a[tuple(slice(o, a.shape[i] - 1 + o) for i, o in enumerate(c))]
    count = sum(cut(inside, c).astype(int) for c in corners)
    active = (count > 0) & (count < 8)
    total, points = np.zeros(active.shape), np.zeros((*active.shape, 3))
    for a in corners:
        for ax in range(3):
            if a[ax]:
                continue
            b = tuple(1 if i == ax else a[i] for i in range(3))
            da, db = cut(d, a), cut(d, b)
            cross = (da < 0) != (db < 0)
            t = np.where(cross, da / np.where(cross, da - db, 1), 0)
            q = np.stack([a[i] + (t if i == ax else 0 * t) for i in range(3)], -1)
            points += q * cross[..., None]
            total += cross
    index = -np.ones(active.shape, int)
    index[active] = np.arange(active.sum())
    cells = np.argwhere(active)
    p = lo + cell * (cells + points[active] / total[active][:, None])
    for _ in range(4):                                             # dokładnie na powierzchnię
        p = p - gradient(f, p) * f(p)[:, None] * 0.9
    tris = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3
        a = inside
        s0 = tuple(slice(0, -1) if i == ax else slice(1, -1) for i in range(3))
        s1 = tuple(slice(1, None) if i == ax else slice(1, -1) for i in range(3))
        for flip in (False, True):
            here = a[s0] & ~a[s1] if not flip else ~a[s0] & a[s1]
            for c in np.argwhere(here):
                c = c + [0 if i == ax else 1 for i in range(3)]
                quad = []
                for du, dv in ((1, 1), (0, 1), (0, 0), (1, 0)):
                    q = c.copy()
                    q[u] -= du
                    q[v] -= dv
                    quad.append(index[tuple(q)])
                if flip:
                    quad.reverse()
                # krótsza przekątna = gładszy zarys
                if np.linalg.norm(p[quad[0]] - p[quad[2]]) <= np.linalg.norm(p[quad[1]] - p[quad[3]]):
                    tris += [quad[:3], [quad[0], quad[2], quad[3]]]
                else:
                    tris += [[quad[0], quad[1], quad[3]], quad[1:]]
    return p, np.array(tris)


def bead(center, radius, turn=0.0, slices=12, rings=7):
    """Mała kulka (oko, nos, uśmiech); turn – obrót wokół osi z w stopniach."""
    u, v = np.meshgrid(np.arange(slices), np.linspace(0, np.pi, rings + 1))
    ang = 2 * np.pi * u / slices
    n = np.stack([np.sin(v) * np.cos(ang), np.cos(v), np.sin(v) * np.sin(ang)], -1).reshape(-1, 3)
    p, n = n * V(*radius), n / V(*radius)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    rot = np.array([[c, s, 0], [-s, c, 0], [0, 0, 1]])
    tris = []
    for r in range(rings):
        for i in range(slices):
            a, b = r * slices + i, r * slices + (i + 1) % slices
            tris += [[a, b, a + slices]] if r == 0 else [[a, b, a + slices], [b, b + slices, a + slices]][:2 if r < rings - 1 else 1]
    return p @ rot + V(*center), n @ rot, np.array(tris)


FACE = [(INK, (0, 0.142, 0.318), (0.052, 0.036, 0.03), 0),                         # nosek
        (WHITE, (-0.016, 0.158, 0.34), (0.014, 0.007, 0.006), 0),
        (INK, (0, 0.092, 0.325), (0.006, 0.026, 0.008), 0)]                       # kreska pod noskiem
for side in (-1, 1):
    FACE += [(INK, (0.108 * side, 0.232, 0.198), (0.036, 0.043, 0.024), 0),        # oczko i dwa błyski
             (WHITE, (0.108 * side + 0.012, 0.25, 0.2195), (0.0125, 0.0135, 0.006), 0),
             (WHITE, (0.108 * side - 0.011, 0.217, 0.2205), (0.006, 0.0065, 0.004), 0),
             (INK, (0.026 * side, 0.066, 0.316), (0.03, 0.0065, 0.009), 24 * side)]   # uśmiech


def build(name):
    shape, light, cell, places = PARTS[name]
    p, tris = surface(shape, cell)
    n = gradient(shape, p)
    # kolejność trójkątów: przodem na zewnątrz (układ Ursiny jest lewoskrętny, stąd znak)
    face = np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    wrong = (face * n[tris].sum(1)).sum(-1) > 0
    tris[wrong] = tris[wrong][:, ::-1]
    # cień w zagłębieniach; część używana po obu stronach misia (noga) dostaje mniejszy z cieni lewej i prawej
    occ = np.minimum.reduce([sum((h - np.clip(whole(p + V(*at) + n * h, name), -h, h)) / h * w
                                 for h, w in ((0.03, 0.2), (0.07, 0.3), (0.13, 0.3))) for at in places])
    # ręce ruszają się najwięcej, więc cień od tułowia jest na nich słabszy (podniesiona łapa byłaby szara)
    shade = 1 - (0.2 if name.startswith("reka") else 0.42) * np.clip(occ, 0, 1.2)
    rng = np.random.default_rng(7)                                 # futro nie jest idealnie równe
    shade *= 1 + 0.025 * rng.uniform(-1, 1, len(p))
    kind, mix = np.full(len(p), FUR), light(p)
    if name == "glowa":
        for col, center, radius, turn in FACE:
            tiny = max(radius) < 0.02
            q, m, t = bead(center, radius, turn, *((6, 4) if tiny else (12, 7)))
            tri_n = np.cross(q[t[:, 1]] - q[t[:, 0]], q[t[:, 2]] - q[t[:, 0]])
            bad = (tri_n * m[t].sum(1)).sum(-1) > 0
            t[bad] = t[bad][:, ::-1]
            tris = np.concatenate([tris, t + len(p)])
            p, n = np.concatenate([p, q]), np.concatenate([n, m])
            kind = np.concatenate([kind, np.full(len(q), col)])
            mix, shade = np.concatenate([mix, np.zeros(len(q))]), np.concatenate([shade, np.ones(len(q))])
    return p, n, kind, mix, np.clip(shade, 0, 1), tris


def main():
    out = ['"""Siatki misia – plik zrobiony przez model_misia.py, nie poprawiać ręcznie (0.5.0.1)."""', "", "PARTS = {"]
    for name in PARTS:
        p, n, kind, mix, shade, tris = build(name)
        assert len(p) < 65536 and np.abs(p).max() < 1.99
        raw = b"".join((np.round(p * 16384).astype("<i2").tobytes(), np.round(n * 127).astype("i1").tobytes(),
                        kind.astype("u1").tobytes(), np.round(mix * 255).astype("u1").tobytes(),
                        np.round(shade * 255).astype("u1").tobytes(), tris.astype("<u2").tobytes()))
        text = base64.b64encode(zlib.compress(raw, 9)).decode()
        print(f"{name}: {len(p)} wierzchołków, {len(tris)} trójkątów")
        out.append(f'    "{name}": ({len(p)}, {len(tris)}, (')
        out += [f'        "{text[i:i + 150]}"' for i in range(0, len(text), 150)]
        out.append("    )),")
    out.append("}")
    with open("mis_siatka.py", "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
