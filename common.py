"""Wspólny kod Miśki LL: stałe, mapa, protokół i ruch z kolizjami.

Układ współrzędnych: mapa to siatka (x, y) widziana z góry, a z to wysokość
stóp misia (podłoga na danym poziomie plus ewentualny skok). Kąt "a" to obrót w poziomie w radianach
(0 = wzdłuż +x, rośnie w stronę +y), "p" to pochylenie wzroku (dodatnie = w górę).

Używany zarówno przez serwer, jak i klienta, żeby obie strony liczyły
ruch i kolizje identycznie.
"""
import json
import math

# --- Sieć ---------------------------------------------------------------
GAME_PORT = 27960          # UDP: gra
DISCOVERY_PORT = 27961     # UDP: rozgłaszanie serwera w LAN
TICK_RATE = 30             # ile razy na sekundę serwer liczy świat i wysyła stan
CLIENT_TIMEOUT = 5.0       # po tylu sekundach ciszy gracz jest usuwany
PROTOCOL_VERSION = 4
GAME_VERSION = "0.0.2.3"

# --- Rozgrywka ----------------------------------------------------------
MAX_HP = 100
DAMAGE = 34                # 3 trafienia = koniec misia
FIRE_COOLDOWN = 0.30       # sekundy między strzałami
RESPAWN_TIME = 6.0         # sekundy po śmierci (0.0.1.1: było 2,5)
MOVE_SPEED = 4.5           # kratki na sekundę (0.0.0.4: szybciej, było 3.6)
PLAYER_RADIUS = 0.22       # promień kolizji ze ścianą
HIT_RADIUS = 0.33          # promień trafienia (trochę większy, misie są puchate)
BEAR_SPACING = 0.75        # najmniejsza odległość środków dwóch misiów (nie wchodzą na siebie)
MAX_SHOT_RANGE = 40.0
EYE_HEIGHT = 1.25          # wysokość oczu misia nad podłogą
BEAR_HEIGHT = 1.5          # wysokość misia (trafienie, gdy pocisk jest między stopami a czubkiem uszu)
JUMP_SPEED = 5.5           # prędkość wybicia przy skoku
GRAVITY = 16.0
MAX_JUMP_Z = 1.2           # serwer nie przyjmie stóp wyżej niż tyle nad podłogą

# --- Tryby gry i drużyny -----------------------------------------------
MODE_CTF = "ctf"           # przechwytywanie flagi: misie brunatne kontra polarne
MODE_DM = "dm"             # każdy na każdego
TEAM_BROWN, TEAM_POLAR = 0, 1
TEAM_NAMES = ["Brunatne", "Polarne"]
TEAM_FUR = [(139, 90, 43), (236, 236, 230)]   # kolor futra drużyny
FLAG_TOUCH = 0.8           # z jakiej odległości miś podnosi / oddaje flagę
FLAG_RETURN_TIME = 20.0    # po tylu sekundach porzucona flaga sama wraca do bazy
CAPTURE_LIMIT = 3          # tyle przechwyceń wygrywa rundę
ROUND_END_PAUSE = 8.0      # przerwa po wygranej rundzie

# --- Mapa ---------------------------------------------------------------
# Mapa to siatka kratek. Każda kratka ma znak (rodzaj) i poziom podłogi.
# Znaki: '#' ściana z cegły, 'W' ściana z drewna, 'M' ściana z miodem,
# '.' podłoga, 'S' wspólny punkt odrodzenia, 'b' / 'p' odrodzenie misiów
# brunatnych / polarnych, 'B' / 'P' baza z flagą brunatnych / polarnych.
# Poziom podłogi 0–6 (cyfra): każdy poziom to LEVEL_HEIGHT w górę. Kratki
# różniące się o jeden poziom tworzą schody; ściany są zawsze wyższe niż wszystko.
# Mapy z edytora leżą w folderze "mapy" jako pliki .json (patrz mapa.py).
WALL_CHARS = "#WM"
TILE_CHARS = "#WM.Sbp" + "BP"
FLOOR_CHARS = "tc"          # rodzaje podłogi: t = trawa, c = beton
LEVEL_HEIGHT = 0.5         # wysokość jednego poziomu podłogi
MAX_LEVEL = 6
STEP_UP = 0.55             # na tyle wysoki stopień miś wchodzi bez skakania
MAX_MAP_SIZE = 64

# Wbudowana mapa "Leśna Polana" (płaska, symetryczna): lewa połowa to baza
# brunatnych, prawa to lustrzane odbicie dla polarnych; dół odbija górę.
_LEFT_TOP = [
    "################",
    "#b.....#........",
    "#......#....M...",
    "#..WW..#........",
    "#..WW......WW...",
    "#......#...WW...",
    "###.####........",
    "#......#...#....",
    "#.b....#...#....",
    "#......##.......",
    "#..B......M.....",   # środkowy wiersz (oś symetrii)
]


def mirror_rows(left_top):
    """Składa pełną mapę z lewej górnej ćwiartki (odbicia: dół i prawa strona z zamianą drużyn)."""
    left = left_top + left_top[-2::-1]
    swap = str.maketrans("bpBP", "pbPB")
    return [row + row[::-1].translate(swap) for row in left]


class GameMap:
    """Aktualna mapa gry: rodzaje kratek, poziomy podłogi, punkty odrodzenia i bazy."""

    def __init__(self, tiles, heights=None, name="Bez nazwy", author="", floors=None):
        self.name, self.author = name, author
        self.tiles = list(tiles)
        self.height = len(self.tiles)
        self.width = len(self.tiles[0])
        self.levels = [[int(ch) for ch in row] for row in heights] if heights else \
            [[0] * self.width for _ in range(self.height)]
        # rodzaj podłogi na kratkę: "t" trawa (domyślnie), "c" beton; podwyższenia są zawsze betonowe
        self.floors = [list(row) for row in floors] if floors else \
            [["t"] * self.width for _ in range(self.height)]

    def cell(self, ix, iy):
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return "#"
        return self.tiles[iy][ix]

    def level(self, ix, iy):
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return 0
        return self.levels[iy][ix]

    def cells(self, chars):
        return [(x + 0.5, y + 0.5) for y, row in enumerate(self.tiles)
                for x, ch in enumerate(row) if ch in chars]

    def floor_kind(self, ix, iy):
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return "t"
        return self.floors[iy][ix]

    def max_level(self):
        return max(max(row) for row in self.levels)

    def wall_height(self):
        """Ściany zawsze wyraźnie wyższe niż najwyższe podwyższenie na mapie."""
        return max(3.0, self.max_level() * LEVEL_HEIGHT + 2.5)

    def to_dict(self):
        return {"format": "miski-ll-mapa", "version": 1, "name": self.name, "author": self.author,
                "width": self.width, "height": self.height, "tiles": self.tiles,
                "heights": ["".join(str(v) for v in row) for row in self.levels],
                "floors": ["".join(row) for row in self.floors]}

    @classmethod
    def from_dict(cls, data):
        """Tworzy mapę z danych (plik .json albo wiadomość od serwera); sprawdza poprawność."""
        tiles = data.get("tiles")
        if not isinstance(tiles, list) or not tiles or not all(isinstance(r, str) for r in tiles):
            raise ValueError("brak siatki 'tiles'")
        w, h = len(tiles[0]), len(tiles)
        if not (4 <= w <= MAX_MAP_SIZE and 4 <= h <= MAX_MAP_SIZE) or any(len(r) != w for r in tiles):
            raise ValueError(f"siatka musi być prostokątem od 4x4 do {MAX_MAP_SIZE}x{MAX_MAP_SIZE}")
        bad = {ch for row in tiles for ch in row} - set(TILE_CHARS)
        if bad:
            raise ValueError(f"nieznane znaki na mapie: {''.join(sorted(bad))}")
        heights = data.get("heights")
        if heights is not None:
            if not isinstance(heights, list) or len(heights) != h or any(
                    not isinstance(r, str) or len(r) != w or any(c not in "0123456" for c in r) for r in heights):
                raise ValueError("siatka 'heights' musi mieć ten sam rozmiar i cyfry 0–6")
        floors = data.get("floors")
        if floors is not None:
            if not isinstance(floors, list) or len(floors) != h or any(
                    not isinstance(r, str) or len(r) != w or any(c not in FLOOR_CHARS for c in r) for r in floors):
                raise ValueError("siatka 'floors' musi mieć ten sam rozmiar i znaki t (trawa) lub c (beton)")
        # obwódka mapy zawsze jest ścianą
        tiles = [row if 0 < y < h - 1 else "#" * w for y, row in enumerate(tiles)]
        tiles = ["#" + row[1:-1] + "#" for row in tiles]
        return cls(tiles, heights, str(data.get("name") or "Bez nazwy")[:40], str(data.get("author") or "")[:40],
                   floors)


MAP = GameMap(mirror_rows(_LEFT_TOP), name="Leśna Polana")
SPAWN_POINTS = []      # tryb każdy na każdego (wszystkie punkty odrodzenia)
TEAM_SPAWNS = {}
FLAG_BASES = {}


def set_map(new_map):
    """Podmienia aktualną mapę. Zmienia obiekty w miejscu, więc moduły, które
    zaimportowały MAP, SPAWN_POINTS, TEAM_SPAWNS i FLAG_BASES, widzą nową mapę."""
    MAP.__dict__.update(new_map.__dict__)
    SPAWN_POINTS[:] = MAP.cells("Sbp") or MAP.cells(".")
    TEAM_SPAWNS.clear()
    TEAM_SPAWNS.update({TEAM_BROWN: MAP.cells("b") or SPAWN_POINTS,
                        TEAM_POLAR: MAP.cells("p") or SPAWN_POINTS})
    FLAG_BASES.clear()
    for team, ch in ((TEAM_BROWN, "B"), (TEAM_POLAR, "P")):
        found = MAP.cells(ch)
        if found:
            FLAG_BASES[team] = found[0]


set_map(GameMap(list(MAP.tiles), name=MAP.name))


def is_wall(x, y):
    """True, jeśli punkt (x, y) leży w ścianie albo poza mapą."""
    return MAP.cell(int(math.floor(x)), int(math.floor(y))) in WALL_CHARS


def wall_char(ix, iy):
    return MAP.cell(ix, iy)


def floor_at(x, y):
    """Wysokość podłogi w punkcie (x, y)."""
    return MAP.level(int(math.floor(x)), int(math.floor(y))) * LEVEL_HEIGHT


def ground_height(x, y, r=PLAYER_RADIUS):
    """Najwyższa podłoga pod misiem (bierzemy cztery rogi, żeby nie zapadał się w krawędź)."""
    best = 0.0
    for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
        if not is_wall(cx, cy):
            best = max(best, floor_at(cx, cy))
    return best


def find_path(sx, sy, tx, ty):
    """BFS po kratkach mapy z uwzględnieniem schodów: w górę można wejść
    najwyżej o jeden poziom, w dół zeskoczyć z każdej wysokości.
    Zwraca listę środków kratek od startu do celu (bez startowej) albo []."""
    from collections import deque
    start, goal = (int(sx), int(sy)), (int(tx), int(ty))
    if start == goal:
        return [(tx, ty)]
    prev = {start: None}
    queue = deque([start])
    while queue:
        cur = queue.popleft()
        if cur == goal:
            break
        cx, cy = cur
        here = MAP.level(cx, cy)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if (nx, ny) in prev or MAP.cell(nx, ny) in WALL_CHARS:
                continue
            if (MAP.level(nx, ny) - here) * LEVEL_HEIGHT > STEP_UP:
                continue
            prev[(nx, ny)] = cur
            queue.append((nx, ny))
    if goal not in prev:
        return []
    path, cur = [], goal
    while cur != start:
        path.append((cur[0] + 0.5, cur[1] + 0.5))
        cur = prev[cur]
    path.reverse()
    path[-1] = (tx, ty)
    return path


def _blocked(x, y, r, z):
    for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
        if is_wall(cx, cy) or floor_at(cx, cy) > z + STEP_UP:
            return True
    return False


def keep_apart(x, y, z, others, min_dist=BEAR_SPACING):
    """Odsuwa misia od innych misiów, żeby nie wchodziły na siebie (i kamera nie wchodziła w futro).

    others: [(x, y, z)] pozostałych żywych misiów. Zwraca nową pozycję (bez sprawdzania ścian –
    przesunięcie trzeba potem przepuścić przez move_with_collision)."""
    for ox, oy, oz in others:
        if abs(oz - z) >= BEAR_HEIGHT:
            continue                      # jeden nad drugim (piętra) – nie przeszkadzają sobie
        ddx, ddy = x - ox, y - oy
        d = math.hypot(ddx, ddy)
        if 1e-6 < d < min_dist:
            k = (min_dist - d) / d
            x, y = x + ddx * k, y + ddy * k
    return x, y


def move_with_collision(x, y, dx, dy, z=None, r=PLAYER_RADIUS):
    """Przesuwa misia osobno w osi X i Y, żeby ślizgał się po ścianach.
    z = wysokość stóp: zbyt wysoki stopień (bez skoku) też blokuje ruch."""
    if z is None:
        z = ground_height(x, y, r)
    if not _blocked(x + dx, y, r, z):
        x += dx
    if not _blocked(x, y + dy, r, z):
        y += dy
    return x, y


def cast_ray(ox, oy, angle, max_dist=MAX_SHOT_RANGE):
    """Algorytm DDA: odległość do pierwszej ściany wzdłuż promienia.

    Zwraca (dystans, strona, kratka_x, kratka_y, punkt_trafienia_na_ścianie 0..1).
    strona = 0 gdy trafiona ściana pionowa (oś X), 1 gdy pozioma (oś Y).
    """
    dir_x, dir_y = math.cos(angle), math.sin(angle)
    map_x, map_y = int(ox), int(oy)
    delta_x = abs(1.0 / dir_x) if dir_x != 0 else 1e30
    delta_y = abs(1.0 / dir_y) if dir_y != 0 else 1e30
    if dir_x < 0:
        step_x, side_x = -1, (ox - map_x) * delta_x
    else:
        step_x, side_x = 1, (map_x + 1.0 - ox) * delta_x
    if dir_y < 0:
        step_y, side_y = -1, (oy - map_y) * delta_y
    else:
        step_y, side_y = 1, (map_y + 1.0 - oy) * delta_y
    side = 0
    dist = 0.0
    while dist < max_dist:
        if side_x < side_y:
            dist = side_x
            side_x += delta_x
            map_x += step_x
            side = 0
        else:
            dist = side_y
            side_y += delta_y
            map_y += step_y
            side = 1
        if wall_char(map_x, map_y) in WALL_CHARS:
            if side == 0:
                hit = oy + dist * dir_y
            else:
                hit = ox + dist * dir_x
            return dist, side, map_x, map_y, hit - math.floor(hit)
    return max_dist, 0, map_x, map_y, 0.0


def trace_shot(ox, oy, oz, angle, pitch, max_dist=MAX_SHOT_RANGE):
    """Lot pocisku w 3D: zwraca odległość (w poziomie), na której pocisk trafi
    w ścianę albo w bok/wierzch podwyższenia podłogi."""
    dir_x, dir_y = math.cos(angle), math.sin(angle)
    slope = math.tan(pitch)
    map_x, map_y = int(math.floor(ox)), int(math.floor(oy))
    delta_x = abs(1.0 / dir_x) if dir_x != 0 else 1e30
    delta_y = abs(1.0 / dir_y) if dir_y != 0 else 1e30
    if dir_x < 0:
        step_x, side_x = -1, (ox - map_x) * delta_x
    else:
        step_x, side_x = 1, (map_x + 1.0 - ox) * delta_x
    if dir_y < 0:
        step_y, side_y = -1, (oy - map_y) * delta_y
    else:
        step_y, side_y = 1, (map_y + 1.0 - oy) * delta_y
    t0 = 0.0
    while t0 < max_dist:
        t1 = min(side_x, side_y, max_dist)
        floor = MAP.level(map_x, map_y) * LEVEL_HEIGHT
        h0, h1 = oz + slope * t0, oz + slope * t1
        if MAP.cell(map_x, map_y) in WALL_CHARS:
            return t0
        if h0 < floor:
            return t0                                  # bok podwyższenia
        if h1 < floor:
            return t0 + (h0 - floor) / (h0 - h1) * (t1 - t0)   # wierzch podłogi
        t0 = t1
        if side_x < side_y:
            side_x += delta_x
            map_x += step_x
        else:
            side_y += delta_y
            map_y += step_y
    return max_dist


def ray_circle_distance(ox, oy, angle, cx, cy, radius):
    """Odległość wzdłuż promienia do okręgu (gracza) albo None, gdy pudło."""
    dx, dy = math.cos(angle), math.sin(angle)
    fx, fy = cx - ox, cy - oy
    t = fx * dx + fy * dy          # rzut środka okręgu na promień
    if t < 0:
        return None
    closest_sq = (fx * fx + fy * fy) - t * t
    if closest_sq > radius * radius:
        return None
    return t - math.sqrt(radius * radius - closest_sq)


# --- Protokół: JSON w datagramach UDP -----------------------------------
def encode(msg):
    return json.dumps(msg, separators=(",", ":")).encode("utf-8")


def decode(data):
    try:
        msg = json.loads(data.decode("utf-8"))
        return msg if isinstance(msg, dict) else None
    except (ValueError, UnicodeDecodeError):
        return None
