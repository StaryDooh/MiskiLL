"""Generator tekstur Miśki LL (Pillow, które i tak instaluje się z Ursiną; wpisane w requirements-narzedzia.txt).

Uruchom:  python tekstury.py   – zapisuje tekstury do folderu "tekstury".
Tekstury są rysowane od zera w kodzie, więc są częścią gry (ta sama licencja).
Gotowe pliki .png leżą w repozytorium – budowanie gry nie wymaga tego skryptu.

  trawa.png – soczyście zielona łąka: tło z plamami jaśniejszej i ciemniejszej zieleni,
              tysiące źdźbeł w różnych odcieniach i rzadkie, drobne kwiatki.
              Tekstura jest „bezszwowa” (krawędzie pasują do siebie), więc kafelkuje się bez kresek.
  cegly.png – stary ceglany mur: cegły w wiązaniu pospolitym, każda w innym odcieniu (czerwone,
              brązowe, wypalone, wyblakłe), z ziarnem, przetarciami, wyszczerbionymi rogami,
              rysami, wpuszczoną zaprawą i zabrudzeniami. Też bezszwowa (1 kafelek = 1 kratka muru).
  deski.png – świeże deski z drzew iglastych (0.4.0.4): pionowe, jasne, każda w trochę innym odcieniu, ze słojami
              omijającymi rudobrązowe sęki, szparami i nowymi gwoździami. Bezszwowa.
  miod.png  – plaster miodu: sześciokątne komórki z woskowymi ściankami, pełne lśniącego miodu,
              zasklepione woskiem albo puste, z kroplami miodu spływającymi w dół. Bezszwowa.
  beton.png – betonowa płyta (1 płyta = 1 kratka) z fugami, przebarwieniami, porami, kruszywem
              i rysami – na betonową podłogę, podwyższenia i schody.
  dachowka.png – czerwona dachówka na dachy (0.4.0.2): rzędy zaokrąglonych dachówek, każda w innym odcieniu. Bezszwowa,
              1 kafelek na 2 x 2 kratki.
  papa.png  – papa na dachy (0.4.0.2): ciemnoszare pasy z posypką, zakładami i smugami lepiku. Bezszwowa, 1 kafelek na 2 x 2 kratki.
  luneta.png – widok przez lunetę sniperki (0.0.6.10): przezroczyste okrągłe okno z cienkim krzyżem,
              kreskami podziałki i lekkim przyciemnieniem brzegu, dookoła czarno.

`python tekstury.py luneta`, `python tekstury.py dachy` albo `python tekstury.py sciany` (cegły i deski) zapisuje tylko te tekstury (reszta plików zostaje bez zmian).
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw, ImageFilter

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tekstury")
SIZE = 512
BRICK_GAMMA = 0.74          # jasność cegieł: 1 = jak przed 0.4.0.4, mniej = jaśniej (po zmianie poprawić moss_at muru w client.py)


def tileable_noise(size, cells, rnd):
    """Gładki szum wartości 0..1, zawinięty na krawędziach (bezszwowy)."""
    grid = [[rnd.random() for _ in range(cells)] for _ in range(cells)]

    def smooth(t):
        return t * t * (3 - 2 * t)

    out = []
    for y in range(size):
        gy = y / size * cells
        y0, ty = int(gy), smooth(gy - int(gy))
        row = []
        for x in range(size):
            gx = x / size * cells
            x0, tx = int(gx), smooth(gx - int(gx))
            a = grid[y0 % cells][x0 % cells]
            b = grid[y0 % cells][(x0 + 1) % cells]
            c = grid[(y0 + 1) % cells][x0 % cells]
            d = grid[(y0 + 1) % cells][(x0 + 1) % cells]
            row.append((a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty)
        out.append(row)
    return out


def wrapped(draw_fn, x, y, margin=24):
    """Rysuje element także po drugiej stronie krawędzi, żeby kafelek był bezszwowy."""
    for ox in (-SIZE, 0, SIZE):
        for oy in (-SIZE, 0, SIZE):
            if -margin <= x + ox <= SIZE + margin and -margin <= y + oy <= SIZE + margin:
                draw_fn(x + ox, y + oy)


def grass():
    rnd = random.Random(2026)
    low = tileable_noise(SIZE, 4, rnd)      # duże plamy (łąka nie jest jednolita)
    mid = tileable_noise(SIZE, 16, rnd)     # mniejsze kępy
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            v = 0.65 * low[y][x] + 0.35 * mid[y][x]
            # od ciemniejszej, chłodnej zieleni do jasnej, ciepłej – wszystko soczyste
            r = int(40 + 45 * v)
            g = int(120 + 70 * v)
            b = int(28 + 18 * v)
            px[x, y] = (r, g, b)

    draw = ImageDraw.Draw(img)
    # źdźbła: krótkie, lekko pochylone kreski w wielu odcieniach zieleni
    greens = [(52, 140, 34), (66, 160, 40), (84, 178, 46), (104, 196, 56), (124, 206, 66),
              (44, 118, 30), (96, 170, 38), (140, 214, 80)]
    for _ in range(14000):
        x, y = rnd.uniform(0, SIZE), rnd.uniform(0, SIZE)
        length = rnd.uniform(4, 11)
        ang = math.radians(rnd.uniform(-115, -65))
        dx, dy = math.cos(ang) * length, math.sin(ang) * length
        base = rnd.choice(greens)
        shade = 0.85 + 0.3 * low[int(y) % SIZE][int(x) % SIZE]
        col = tuple(min(255, int(c * shade)) for c in base)
        wrapped(lambda X, Y: draw.line((X, Y, X + dx, Y + dy), fill=col, width=1), x, y)

    # lekkie zmiękczenie – mniej migotania z daleka; filtrujemy kafelek otoczony swoimi
    # kopiami, żeby na krawędziach nie powstała kreska
    big = Image.new("RGB", (SIZE * 3, SIZE * 3))
    for i in range(3):
        for j in range(3):
            big.paste(img, (i * SIZE, j * SIZE))
    img = big.filter(ImageFilter.SMOOTH).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    draw = ImageDraw.Draw(img)

    # rzadkie kwiatki łąkowe: białe stokrotki, żółte jaskry, fioletowe koniczyny
    flowers = [((250, 250, 245), (250, 215, 60)), ((255, 220, 40), (255, 170, 20)),
               ((200, 140, 230), (170, 100, 210)), ((255, 255, 255), (255, 230, 120))]
    for _ in range(46):
        x, y = rnd.uniform(0, SIZE), rnd.uniform(0, SIZE)
        petal, center = rnd.choice(flowers)
        r = rnd.uniform(1.6, 2.6)

        def flower(X, Y, petal=petal, center=center, r=r):
            for k in range(5):
                a = k * 2 * math.pi / 5
                cx, cy = X + math.cos(a) * r, Y + math.sin(a) * r
                draw.ellipse((cx - r * 0.75, cy - r * 0.75, cx + r * 0.75, cy + r * 0.75), fill=petal)
            draw.ellipse((X - r * 0.55, Y - r * 0.55, X + r * 0.55, Y + r * 0.55), fill=center)
        wrapped(flower, x, y)
    return img


def blurred_noise(rnd, radius):
    """Bezszwowy szum pikselowy rozmyty o radius (do ziarna cegieł i zaprawy), wartości ~0..1."""
    small = Image.new("L", (SIZE, SIZE))
    small.putdata([rnd.randint(0, 255) for _ in range(SIZE * SIZE)])
    big = Image.new("L", (SIZE * 3, SIZE * 3))
    for i in range(3):
        for j in range(3):
            big.paste(small, (i * SIZE, j * SIZE))
    big = big.filter(ImageFilter.GaussianBlur(radius)).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    lo, hi = big.getextrema()
    data = big.tobytes()
    return [[(data[y * SIZE + x] - lo) / max(1, hi - lo) for x in range(SIZE)] for y in range(SIZE)]


def bricks():
    rnd = random.Random(1888)
    rows, per_row = 8, 4                    # 8 warstw po 4 cegły na kafelek
    bh, bw = SIZE // rows, SIZE // per_row  # 64 x 128 px
    mortar = 9
    grime = tileable_noise(SIZE, 4, rnd)    # duże zabrudzenia
    salt = tileable_noise(SIZE, 6, rnd)     # wykwity (białawe naloty soli)
    grain = blurred_noise(rnd, 1.2)         # drobne ziarno
    pores = blurred_noise(rnd, 3.0)         # większe nierówności

    # zaprawa: ciemna, szarobeżowa, wykruszona (leży głębiej niż cegły)
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            v = 0.5 * grain[y][x] + 0.5 * pores[y][x]
            g = int(78 + 50 * v)
            px[x, y] = (g, int(g * 0.94), int(g * 0.84))
    mask = Image.new("L", (SIZE, SIZE), 0)  # gdzie są cegły (do ziarna i relief)
    draw = ImageDraw.Draw(img)
    mdraw = ImageDraw.Draw(mask)
    palette = [(150, 62, 44), (166, 74, 50), (138, 58, 40), (176, 88, 60), (120, 52, 38),
               (158, 92, 66), (110, 46, 34), (184, 104, 74), (146, 80, 58), (128, 66, 48)]
    for row in range(rows):
        shift = (bw // 2) if row % 2 else 0
        for k in range(per_row + 1):
            x0, y0 = k * bw - shift, row * bh
            base = rnd.choice(palette)
            fade = rnd.uniform(0.82, 1.1)
            if rnd.random() < 0.1:
                fade *= 0.68                     # czasem zakopcona, bardzo ciemna cegła
            col = tuple(min(255, int(c * fade)) for c in base)
            j = [rnd.randint(-2, 2) for _ in range(4)]   # stare cegły nie są równe
            rect = (x0 + mortar // 2 + j[0], y0 + mortar // 2 + j[1],
                    x0 + bw - mortar // 2 + j[2], y0 + bh - mortar // 2 + j[3])
            # wyszczerbione rogi: odcinamy losowe trójkąty
            cut = [rnd.choice((0, 0, rnd.randint(4, 11))) for _ in range(4)]
            spall = rnd.random() < 0.22          # odprysk lica (jaśniejsza, szorstka łata)
            sp = (rnd.uniform(0.15, 0.6), rnd.uniform(0.2, 0.7), rnd.uniform(14, 30), rnd.uniform(9, 18))

            def brick(X, Y, col=col, rect=rect, cut=cut, spall=spall, sp=sp, x0=x0, y0=y0):
                dx, dy = X - x0, Y - y0
                x1, y1, x2, y2 = rect[0] + dx, rect[1] + dy, rect[2] + dx, rect[3] + dy
                poly = [(x1 + cut[0], y1), (x2 - cut[1], y1), (x2, y1 + cut[1] * 0.6), (x2, y2 - cut[2] * 0.6),
                        (x2 - cut[2], y2), (x1 + cut[3], y2), (x1, y2 - cut[3] * 0.6), (x1, y1 + cut[0] * 0.6)]
                draw.polygon(poly, fill=col)
                mdraw.polygon(poly, fill=255)
                if spall:
                    cx, cy = x1 + (x2 - x1) * sp[0], y1 + (y2 - y1) * sp[1]
                    pts = [(cx + math.cos(a) * sp[2] * rnd.uniform(0.6, 1.0),
                            cy + math.sin(a) * sp[3] * rnd.uniform(0.6, 1.0)) for a in
                           [i * 2 * math.pi / 9 for i in range(9)]]
                    draw.polygon(pts, fill=tuple(min(255, int(c * 1.18)) for c in col))
            wrapped(brick, x0, y0, margin=bw)

    # ziarno, relief krawędzi (cień na dole i z prawej, światło u góry) i zabrudzenia
    m = mask.load()
    for y in range(SIZE):
        for x in range(SIZE):
            r, g, b = px[x, y]
            if m[x, y]:
                n = 0.66 + 0.46 * grain[y][x] + 0.2 * pores[y][x]
                if not m[x, (y - 2) % SIZE]:
                    n *= 1.15                      # górna krawędź łapie światło
                elif not m[x, (y + 3) % SIZE] or not m[(x + 2) % SIZE, y]:
                    n *= 0.7                       # dolna / prawa krawędź w cieniu
            else:
                n = 1.0
                if m[x, (y - 3) % SIZE]:
                    n = 0.6                        # cień cegły na zaprawie pod nią
            d = 0.72 + 0.36 * grime[y][x]
            r, g, b = r * n * d, g * n * d, b * n * d
            w = max(0.0, salt[y][x] - 0.68) * 1.3 * grain[y][x]   # plamiste, białawe wykwity
            r, g, b = r + (205 - r) * w, g + (198 - g) * w, b + (185 - b) * w
            px[x, y] = (int(min(255, r)), int(min(255, g)), int(min(255, b)))

    draw = ImageDraw.Draw(img)
    # rysy: krótkie, łamane, ciemne linie przez cegły
    for _ in range(16):
        x, y = rnd.uniform(0, SIZE), rnd.uniform(0, SIZE)
        pts = [(0.0, 0.0)]
        for _ in range(rnd.randint(3, 7)):
            pts.append((pts[-1][0] + rnd.uniform(-8, 8), pts[-1][1] + rnd.uniform(3, 9)))
        wrapped(lambda X, Y, pts=pts: draw.line([(X + a, Y + b) for a, b in pts], fill=(48, 28, 22), width=1),
                x, y, margin=80)
    # pionowe zacieki brudu spływające z zaprawy
    px = img.load()
    for _ in range(22):
        sx, sy, length = rnd.uniform(0, SIZE), rnd.uniform(0, SIZE), rnd.uniform(40, 160)
        width = rnd.uniform(2, 6)
        for yy in range(int(length)):
            k = 1 - 0.16 * (1 - yy / length)
            for xx in range(-int(width), int(width) + 1):
                X, Y = int(sx + xx) % SIZE, int(sy + yy) % SIZE
                f = 1 - (1 - k) * (1 - abs(xx) / (width + 1))
                r, g, b = px[X, Y]
                px[X, Y] = (int(r * f), int(g * f), int(b * f))
    # 0.4.0.4: mur delikatnie jaśniejszy – najbardziej podnoszą się najciemniejsze cegły i zaprawa
    img = img.point([round(255 * (v / 255) ** BRICK_GAMMA) for v in range(256)] * 3)
    big = Image.new("RGB", (SIZE * 3, SIZE * 3))
    for i in range(3):
        for j in range(3):
            big.paste(img, (i * SIZE, j * SIZE))
    return big.filter(ImageFilter.SMOOTH).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def streaks(rnd, rows):
    """Bezszwowe pionowe smugi (słoje drewna): szum o `rows` wierszach rozciągnięty w pionie, 0..1."""
    small = Image.new("L", (SIZE, rows))
    small.putdata([rnd.randint(0, 255) for _ in range(SIZE * rows)])
    big = Image.new("L", (SIZE * 3, rows * 3))
    for i in range(3):
        for j in range(3):
            big.paste(small, (i * SIZE, j * rows))
    big = big.resize((SIZE * 3, SIZE * 3), Image.BICUBIC).filter(ImageFilter.GaussianBlur(0.8))
    big = big.crop((SIZE, SIZE, SIZE * 2, SIZE * 2))
    lo, hi = big.getextrema()
    data = big.tobytes()
    return [[(data[y * SIZE + x] - lo) / max(1, hi - lo) for x in range(SIZE)] for y in range(SIZE)]


def planks():
    rnd = random.Random(1907)
    boards = 4                               # 4 pionowe deski na kafelek (kafelek = 1 kratka ściany)
    bw = SIZE // boards                      # 128 px
    gap = 5                                  # szpara między deskami
    fine = streaks(rnd, 24)                  # drobne, długie słoje
    coarse = streaks(rnd, 6)                 # szersze pasma słojów
    tone = tileable_noise(SIZE, 4, rnd)      # łagodne różnice odcienia
    honey = tileable_noise(SIZE, 5, rnd)     # gdzie drewno jest cieplejsze, bardziej żywiczne
    grain = blurred_noise(rnd, 1.0)          # drobna faktura włókien

    # deski: każda w trochę innym odcieniu świeżej sosny i świerku (0.4.0.4; wcześniej stare, ciemnobrązowe)
    palette = [(238, 204, 150), (232, 194, 138), (242, 212, 162), (228, 188, 130), (236, 200, 152),
               (240, 206, 146), (230, 196, 146), (234, 192, 132)]
    info = []
    for k in range(boards):
        base = rnd.choice(palette)
        fade = rnd.uniform(0.98, 1.06)
        joint = rnd.uniform(0, SIZE) if rnd.random() < 0.6 else None   # łączenie desek na długości
        knots = [(rnd.uniform(0.25, 0.75) * bw, rnd.uniform(0, SIZE), rnd.uniform(7, 13))
                 for _ in range(rnd.choice((0, 1, 1, 2)))]
        info.append(dict(col=[c * fade for c in base], joint=joint, knots=knots,
                         phase=rnd.uniform(0, 6.3), freq=rnd.uniform(0.22, 0.34),
                         wl=rnd.randint(0, 3), wr=rnd.randint(0, 3)))

    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            k = x // bw
            b = info[k]
            lx = x - k * bw
            # szpara między deskami (brązowa, w głębi) – krawędzie desek są lekko nierówne
            left, right = gap // 2 + b["wl"] * (0.5 + 0.5 * fine[y][x]), bw - gap // 2 - b["wr"] * fine[y][x]
            if lx < left or lx > right:
                v = 74 + 26 * grain[y][x]
                px[x, y] = (int(v * 1.2), int(v * 0.88), int(v * 0.58))
                continue
            # słoje: falujące linie, które omijają sęki
            t = lx
            dk = 0.0                                               # 0 = czyste drewno, 1 = środek sęka
            for kx, ky, kr in b["knots"]:
                dy = min(abs(y - ky), SIZE - abs(y - ky))
                d2 = ((lx - kx) / kr) ** 2 + (dy / (kr * 2.2)) ** 2
                t += (lx - kx) * 1.6 * math.exp(-d2 * 0.35)        # słoje rozchodzą się wokół sęka
                if d2 < 1.0:
                    dk = 0.85 - 0.25 * d2 - 0.12 * math.sin(d2 * 14)   # rudobrązowy sęk ze słojami
                elif d2 < 1.6:
                    dk = 0.35                                      # obwódka sęka
            wave = math.sin(t * b["freq"] + coarse[y][x] * 7.0 + b["phase"])
            line = max(0.0, wave) ** 2                             # rudawe linie słojów
            n = 0.86 + 0.12 * fine[y][x] + 0.06 * grain[y][x]
            # krawędzie deski: lewa łapie światło, prawa w cieniu
            if lx - left < 3:
                n *= 1.05
            elif right - lx < 4:
                n *= 0.82
            # łączenie desek: ciemna pozioma szczelina
            if b["joint"] is not None:
                dj = (y - b["joint"]) % SIZE
                if dj < 3:
                    n *= 0.45
                elif dj < 6:
                    n *= 1.05
            n *= 0.93 + 0.1 * tone[y][x]
            r, g, bb = (c * n for c in b["col"])
            # słoje i żywiczne miejsca są cieplejsze (mniej zieleni i niebieskiego), sęki rudobrązowe
            w = 0.5 * line + 0.35 * max(0.0, honey[y][x] - 0.4)
            r, g, bb = r * (1 - 0.13 * w), g * (1 - 0.25 * w), bb * (1 - 0.42 * w)
            r, g, bb = r + (128 - r) * dk, g + (74 - g) * dk, bb + (38 - bb) * dk
            px[x, y] = (int(min(255, r)), int(min(255, g)), int(min(255, bb)))

    draw = ImageDraw.Draw(img)
    # nieliczne, cienkie pęknięcia wzdłuż włókien
    for _ in range(5):
        k = rnd.randrange(boards)
        x = k * bw + rnd.uniform(14, bw - 14)
        y, length = rnd.uniform(0, SIZE), rnd.uniform(30, 120)
        pts = [(0.0, 0.0)]
        while pts[-1][1] < length:
            pts.append((pts[-1][0] + rnd.uniform(-1.2, 1.2), pts[-1][1] + rnd.uniform(6, 12)))
        wrapped(lambda X, Y, pts=pts: draw.line([(X + a, Y + c) for a, c in pts], fill=(150, 104, 62), width=1),
                x, y, margin=130)
    # nowe, stalowe gwoździe (rząd na poprzecznej łacie)
    nail_y = 40
    for k in range(boards):
        for fx in (0.3, 0.7):
            nx, ny = int(k * bw + fx * bw + rnd.uniform(-4, 4)), nail_y + rnd.randint(-3, 3)
            draw.ellipse((nx - 5, ny - 5, nx + 5, ny + 5), fill=(136, 98, 62))
            draw.ellipse((nx - 4, ny - 4, nx + 3, ny + 3), fill=(142, 144, 148))
            draw.ellipse((nx - 3, ny - 3, nx, ny), fill=(206, 208, 212))
    big = Image.new("RGB", (SIZE * 3, SIZE * 3))
    for i in range(3):
        for j in range(3):
            big.paste(img, (i * SIZE, j * SIZE))
    return big.filter(ImageFilter.SMOOTH).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def honeycomb():
    """Plaster miodu: sześciokątne komórki z woskowymi ściankami – z miodem, zasklepione albo puste."""
    rnd = random.Random(1951)
    cols, rows = 8, 10                       # komórek w poziomie i rzędów (parzyście: wzór się powtarza)
    w = 64.0                                 # odstęp komórek w poziomie
    r = w / math.sqrt(3)                     # promień sześciokąta (wierzchołek u góry)
    W, H = int(cols * w), int(round(rows * 1.5 * r))
    wax = blurred_noise(rnd, 1.5)

    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):                       # wosk między komórkami: złoty, z fakturą
        for x in range(W):
            v = 0.85 + 0.3 * wax[y % SIZE][x % SIZE]
            px[x, y] = (int(min(255, 214 * v)), int(min(255, 158 * v)), int(min(255, 52 * v)))
    draw = ImageDraw.Draw(img)

    def hexagon(cx, cy, rad):
        return [(cx + rad * math.cos(math.radians(90 + 60 * i)), cy + rad * math.sin(math.radians(90 + 60 * i)))
                for i in range(6)]

    def mix(a, b, t):
        return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

    for row in range(rows):
        for col in range(cols):
            cx = col * w + (w / 2 if row % 2 else 0)
            cy = row * 1.5 * r
            kind = rnd.random()
            fill = rnd.uniform(0.85, 1.1)
            for ox in (-W, 0, W):
                for oy in (-H, 0, H):
                    x, y = cx + ox, cy + oy
                    if x < -w or x > W + w or y < -w or y > H + w:
                        continue
                    draw.polygon(hexagon(x, y, r - 1), fill=(150, 100, 28))          # cień ścianki
                    inner = r - 6
                    if kind < 0.58:                                               # komórka z miodem
                        edge, mid = (150, 66, 8), (246, 168, 30)
                        mid = tuple(min(255, int(c * fill)) for c in mid)
                        for i in range(12):                                       # miód: ciemny przy ściankach
                            t = i / 11
                            draw.polygon(hexagon(x + t * 3, y + t * 3, inner * (1 - 0.8 * t)), fill=mix(edge, mid, t))
                        draw.ellipse((x - inner * 0.55, y - inner * 0.6, x - inner * 0.05, y - inner * 0.25),
                                     fill=(255, 226, 140))                        # połysk
                        draw.ellipse((x - inner * 0.45, y - inner * 0.52, x - inner * 0.22, y - inner * 0.36),
                                     fill=(255, 246, 210))
                    elif kind < 0.86:                                             # zasklepiona woskiem
                        edge, mid = (196, 138, 44), (246, 214, 120)
                        for i in range(10):
                            t = i / 9
                            draw.polygon(hexagon(x - t * 2, y - t * 2, inner * (1 - 0.75 * t)), fill=mix(edge, mid, t))
                    else:                                                         # pusta, głęboka
                        edge, mid = (120, 76, 22), (70, 40, 12)
                        for i in range(8):
                            t = i / 7
                            draw.polygon(hexagon(x + t * 2, y + t * 3, inner * (1 - 0.7 * t)), fill=mix(edge, mid, t))
    # tu i ówdzie miód wycieka z komórek i spływa w dół
    px = img.load()
    for _ in range(9):
        sx, sy, length = rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(25, 90)
        width = rnd.uniform(6, 10)
        for yy in range(int(length)):
            wd = width * (0.6 + 0.4 * math.sin(yy * 0.15)) * (1 - 0.4 * yy / length)
            for xx in range(-int(wd), int(wd) + 1):
                X, Y = int(sx + xx) % W, int(sy + yy) % H
                t = 1 - abs(xx) / (wd + 1)
                col = (236, 148, 20) if abs(xx) > wd * 0.35 else (255, 196, 70)
                r0, g0, b0 = px[X, Y]
                px[X, Y] = mix((r0, g0, b0), col, 0.85 * t)
        draw.ellipse((sx - width - 1, sy + length - width, sx + width + 1, sy + length + width + 2),
                     fill=(240, 160, 30))
    img = img.resize((SIZE, SIZE), Image.LANCZOS)
    big = Image.new("RGB", (SIZE * 3, SIZE * 3))
    for i in range(3):
        for j in range(3):
            big.paste(img, (i * SIZE, j * SIZE))
    return big.filter(ImageFilter.SMOOTH).crop((SIZE, SIZE, SIZE * 2, SIZE * 2))


def concrete():
    """Beton: płyty (1 płyta = 1 kratka) z fugami, plamami, porami, ziarnem kruszywa i rysami."""
    rnd = random.Random(1962)
    stains = tileable_noise(SIZE, 4, rnd)     # duże zacieki i przebarwienia
    blotch = tileable_noise(SIZE, 11, rnd)    # mniejsze plamy
    grain = blurred_noise(rnd, 0.8)           # drobne ziarno cementu
    sand = blurred_noise(rnd, 2.2)            # kruszywo
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    joint = 7                                 # fuga na krawędzi płyty (po pół z każdej strony)
    for y in range(SIZE):
        for x in range(SIZE):
            v = 0.74 + 0.16 * stains[y][x] + 0.1 * blotch[y][x] + 0.1 * grain[y][x]
            if sand[y][x] > 0.78:
                v *= 0.88                     # ciemniejsze ziarenka kruszywa
            elif sand[y][x] < 0.16:
                v *= 1.06
            ex = min(x, SIZE - 1 - x)
            ey = min(y, SIZE - 1 - y)
            e = min(ex, ey)
            if e < joint // 2 + (1 if grain[y][x] > 0.6 else 0):
                v *= 0.45                     # fuga
            elif e < joint // 2 + 3:
                v *= 0.86 if (ex == e and x > SIZE // 2) or (ey == e and y > SIZE // 2) else 1.08
            g = 150 * v
            px[x, y] = (int(min(255, g * 1.0)), int(min(255, g * 0.99)), int(min(255, g * 0.95)))
    draw = ImageDraw.Draw(img)
    for _ in range(260):                      # pory (pęcherzyki powietrza)
        x, y, r = rnd.uniform(8, SIZE - 8), rnd.uniform(8, SIZE - 8), rnd.choice((1, 1, 1.5, 2, 2.5))
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(78, 76, 72))
        draw.arc((x - r, y - r, x + r, y + r), 200, 340, fill=(190, 188, 182))
    for _ in range(4):                        # rysy
        x, y = rnd.uniform(40, SIZE - 40), rnd.uniform(40, SIZE - 40)
        pts = [(x, y)]
        a = rnd.uniform(0, 6.3)
        for _ in range(rnd.randint(5, 10)):
            a += rnd.uniform(-0.7, 0.7)
            nx, ny = pts[-1][0] + math.cos(a) * rnd.uniform(6, 14), pts[-1][1] + math.sin(a) * rnd.uniform(6, 14)
            pts.append((min(SIZE - 6, max(6, nx)), min(SIZE - 6, max(6, ny))))
        draw.line(pts, fill=(70, 68, 64), width=1)
    for _ in range(3):                        # ciemne plamy (olej, woda)
        x, y, r = rnd.uniform(60, SIZE - 60), rnd.uniform(60, SIZE - 60), rnd.uniform(18, 40)
        spot = Image.new("L", (SIZE, SIZE), 0)
        ImageDraw.Draw(spot).ellipse((x - r, y - r * 0.7, x + r, y + r * 0.7), fill=60)
        spot = spot.filter(ImageFilter.GaussianBlur(r * 0.4))
        img = Image.composite(Image.new("RGB", (SIZE, SIZE), (70, 68, 64)), img, spot)
        draw = ImageDraw.Draw(img)
    return img.filter(ImageFilter.SMOOTH)


def roof_tiles():
    """Dachówka: rzędy karpiówek w wiązaniu (co drugi rząd przesunięty o pół), od dołu zaokrąglonych, z cieniem pod krawędzią."""
    rnd = random.Random(1874)
    dirt = tileable_noise(SIZE, 5, rnd)
    grain = blurred_noise(rnd, 0.9)
    cols, rows = 8, 8
    tw, th = SIZE // cols, SIZE // rows
    tone = [[(rnd.uniform(0.82, 1.12), rnd.uniform(-10, 12)) for _ in range(cols)] for _ in range(rows)]
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    round_from = th * 0.55                                  # stąd w dół dachówka się zwęża
    for y in range(SIZE):
        for x in range(SIZE):
            row = y // th
            for up in (0, 1):                               # widać dachówkę z tego rzędu albo (przy rogach) z następnego pod nią
                r = (row + up) % rows
                fx = (x + (tw // 2 if r % 2 else 0)) % SIZE
                fy = y - row * th
                u = (fx % tw) / tw * 2 - 1
                if up:
                    break
                low = (fy - round_from) / (th - round_from)
                edge = math.sqrt(max(0.0, 1 - low * low)) if low > 0 else 1.0
                if abs(u) <= edge:
                    break
            k, warm = tone[r][fx // tw % cols]
            v = k * (0.9 + 0.12 * grain[y][x]) * (0.84 + 0.26 * dirt[y][x])
            v *= 1.0 - 0.16 * u * u                         # lekko wypukła
            if up:
                v *= 0.5                                    # w cieniu dachówki leżącej wyżej
            else:
                if abs(u) > 0.93 and low <= 0:
                    v *= 0.55                               # szpara między dachówkami
                gap = (edge - abs(u)) * tw / 2 if low > 0 else th
                if gap < 3:
                    v *= 1.18                               # jaśniejszy brzeg
                if fy < 5:
                    v *= 0.55 + 0.09 * fy                   # cień rzędu powyżej
            px[x, y] = tuple(int(max(0, min(255, c * v))) for c in (186 + warm, 84 + warm * 0.6, 56 + warm * 0.3))
    return img


def tar_paper():
    """Papa: szerokie pasy z drobną posypką, zakład na krawędzi każdego pasa i nierówne smugi lepiku."""
    rnd = random.Random(1931)
    stains = tileable_noise(SIZE, 4, rnd)
    wave = tileable_noise(SIZE, 9, rnd)
    grain = blurred_noise(rnd, 0.7)
    sand = blurred_noise(rnd, 1.4)
    strip = SIZE // 2                                       # pas = 1 kratka
    img = Image.new("RGB", (SIZE, SIZE))
    px = img.load()
    for y in range(SIZE):
        for x in range(SIZE):
            v = 0.8 + 0.22 * stains[y][x] + 0.26 * (grain[y][x] - 0.5)
            if sand[y][x] > 0.8:
                v *= 1.22                                   # jaśniejsze ziarenka posypki
            d = x % strip
            tar = 9 + 9 * wave[y][x]
            if d < 3:
                v *= 1.25                                   # krawędź zakładu
            elif d < 3 + tar:
                v *= 0.5                                    # lepik wypłynął spod zakładu
            if (y + (x // strip) * SIZE // 2) % SIZE < 4:
                v *= 0.6                                    # koniec rolki
            px[x, y] = tuple(int(max(0, min(255, c * v))) for c in (92, 95, 102))
    return img


def scope(size=1024):
    """Luneta: czarny kwadrat z przezroczystym kołem (promień 0,47), cienki czarny krzyż z przerwą
    w środku i grubszymi końcówkami, kreski podziałki, przyciemniony brzeg koła."""
    big = size * 2                                     # rysujemy w 2× i zmniejszamy (gładkie krawędzie)
    img = Image.new("RGBA", (big, big), (0, 0, 0, 255))
    alpha = Image.new("L", (big, big), 255)
    da = ImageDraw.Draw(alpha)
    c, r = big / 2, big * 0.47
    for k in range(40):                                # brzeg koła: od czarnego do przezroczystego
        rr = r - k * big * 0.0015
        da.ellipse((c - rr, c - rr, c + rr, c + rr), fill=int(255 * (1 - (k + 1) / 40) ** 2.2))
    img.putalpha(alpha)
    d = ImageDraw.Draw(img)
    thin, thick, gap = max(2, big // 700), big // 110, big * 0.012
    col = (10, 10, 10, 255)
    for sx, sy in ((1, 0), (0, 1)):                    # krzyż: cienkie linie przy środku, grube przy brzegu
        for sign in (-1, 1):
            a0, a1, a2 = gap, r * 0.55, r
            for (u0, u1, w) in ((a0, a1, thin), (a1, a2, thick)):
                x0, y0 = c + sign * u0 * sx, c + sign * u0 * sy
                x1, y1 = c + sign * u1 * sx, c + sign * u1 * sy
                d.rectangle((min(x0, x1) - w * sy, min(y0, y1) - w * sx, max(x0, x1) + w * sy, max(y0, y1) + w * sx), fill=col)
            for i in range(1, 6):                      # podziałka
                u = gap + i * (a1 - gap) / 6
                L = big * (0.012 if i % 2 else 0.02)
                x, y = c + sign * u * sx, c + sign * u * sy
                d.rectangle((x - L * sy - thin * sx, y - L * sx - thin * sy, x + L * sy + thin * sx, y + L * sx + thin * sy), fill=col)
    d.ellipse((c - thin * 1.5, c - thin * 1.5, c + thin * 1.5, c + thin * 1.5), fill=(200, 20, 20, 255))   # czerwona kropka
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    os.makedirs(FOLDER, exist_ok=True)
    roofs = (("dachowka.png", roof_tiles), ("papa.png", tar_paper))
    only = {"luneta": (("luneta.png", scope),), "dachy": roofs, "sciany": (("cegly.png", bricks), ("deski.png", planks))}.get(sys.argv[1] if len(sys.argv) == 2 else "")
    for name, make in only or (("trawa.png", grass), ("cegly.png", bricks), ("deski.png", planks), ("miod.png", honeycomb), ("beton.png", concrete),
                               *roofs, ("luneta.png", scope)):
        path = os.path.join(FOLDER, name)
        make().save(path)
        print(path)
