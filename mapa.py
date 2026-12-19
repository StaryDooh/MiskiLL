"""Pliki map Miśki LL: wczytywanie, zapis, lista i sprawdzanie poprawności.

Mapy to pliki .json w folderze "mapy" obok gry (w wersji .exe – obok plików .exe)
albo we własnym folderze gracza Dokumenty/MiskiLL/mapy. Mapy pobrane z cudzych serwerów gra
odkłada do Dokumenty/MiskiLL/mapy/pobrane – można potem postawić z nimi własny serwer (od 0.0.3.6).
Tworzy się je w edytorze edytor_map.html (otwierany w przeglądarce, bez internetu).

Format pliku (wersja 2, od 0.0.3.0):
{
  "format": "miski-ll-mapa", "version": 2,
  "name": "Leśna Polana", "author": "Krzysztof Markowski",
  "width": 32, "height": 21,
  "modes": ["dm", "ctf"],          # do jakich trybów gry nadaje się mapa (dm – zawsze)
  "stories": [                     # piętra: najpierw parter, potem (opcjonalnie) piętro 1
    {"tiles":   ["#####...", ...],   # znak na kratkę, opis znaków w common.py
     "heights": ["00000...", ...],   # poziom podłogi 0–6 na kratkę
     "floors":  ["ttttc...", ...]},  # rodzaj podłogi: t = trawa, c = beton, d = deski
    {"tiles":   ["#####...", ...],   # piętro 1: '-' = pusto (brak stropu, otwór na schody)
     "heights": [...], "floors": [...]},  # na piętrze podłoga: d = deski (domyślnie), c = beton
    {...}                            # piętro 2 (opcjonalnie, od 0.0.3.1) – jak piętro 1, 3 m wyżej
  ]
}
Wersja 1 (do 0.0.2.7) miała "tiles"/"heights"/"floors" na wierzchu – to sam parter; gra dalej ją wczytuje.
Mapę w wersji nowszej niż gra odrzucamy z komunikatem „ta mapa jest z nowszej wersji gry”.
"""
import glob
import json
import os
import sys
import threading
import unicodedata

from common import EMPTY_CHAR, MODE_CTF, WALL_CHARS, GameMap, map_bytes, map_hash, mirror_rows

BUILTIN_NAME = "Leśna Polana"


def maps_dir():
    """Folder "mapy" obok gry (mapy dołączone do gry; w wersji .exe – obok plików .exe)."""
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(
        os.path.abspath(__file__))
    return os.path.join(base, "mapy")


def user_maps_dir():
    """Folder na własne mapy gracza: Dokumenty/MiskiLL/mapy. Tu zapis działa zawsze,
    także gdy gra jest zainstalowana w Program Files."""
    return os.path.join(documents_dir(), "MiskiLL", "mapy")


def ensure_user_maps_dir():
    """Zakłada Dokumenty/MiskiLL/mapy osoby, która uruchomiła grę, serwer albo edytor (od 0.0.4.0 –
    wcześniej robił to instalator, a przy instalacji „dla wszystkich” trafiał do Dokumentów
    administratora). Zwraca ścieżkę albo None, gdy folderu nie da się założyć."""
    folder = user_maps_dir()
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError:
        return None
    return folder


def open_in_system(path):
    """Otwiera folder w Eksploratorze (plik – w domyślnym programie, np. przeglądarce). True = udało się."""
    try:
        if sys.platform == "win32":
            os.startfile(path)                      # noqa: S606 – tylko nasze własne ścieżki
        else:
            import subprocess
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", path])
    except OSError:
        return False
    return True


def documents_dir():
    """Folder Dokumenty (na Windows prawdziwy, także gdy jest przeniesiony np. do OneDrive)."""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:   # 5 = CSIDL_PERSONAL
                return buf.value
        except (OSError, AttributeError):
            pass
    return os.path.join(os.path.expanduser("~"), "Documents")


def maps_dirs():
    return [maps_dir(), user_maps_dir()]


DOWNLOADS = "pobrane"      # podfolder „Moich map” na mapy pobrane z serwerów


def downloads_dir():
    """Dokumenty/MiskiLL/mapy/pobrane – mapy, które gra dostała od cudzych serwerów."""
    return os.path.join(user_maps_dir(), DOWNLOADS)


MINE = "moje"              # przedrostek kluczy map z „Moich map” (Dokumenty/MiskiLL/mapy)


def _same_dir(path, folder):
    return os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(os.path.abspath(folder))


def is_downloaded(path):
    return bool(path) and _same_dir(path, downloads_dir())


def is_mine(path):
    return bool(path) and _same_dir(path, user_maps_dir())


def map_key(path):
    """Jak zapamiętać mapę w ustawieniach serwera, razem z folderem – bo w różnych folderach
    mogą być pliki o tej samej nazwie (np. przerobiona lesna_polana_32_21.json):
    mapa dołączona do gry: „plik.json”, „Moje mapy”: „moje/plik.json”, pobrana: „pobrane/plik.json”."""
    if not path:
        return ""
    name = os.path.basename(path)
    if is_downloaded(path):
        return f"{DOWNLOADS}/{name}"
    if is_mine(path):
        return f"{MINE}/{name}"
    if _same_dir(path, maps_dir()):
        return name
    return os.path.abspath(path)                 # plik spoza folderów map (np. --mapa C:\\mapy\\x.json)


def map_tag(path):
    """Dopisek na liście map w serwerze."""
    return " (pobrana)" if is_downloaded(path) else " (moja)" if is_mine(path) else ""


def canonical_key(name):
    """Klucz mapy z dowolnego zapisu (stary serwer.json z samą nazwą pliku, --mapa, nazwa mapy)
    albo "" (mapa wbudowana) / None (nie ma takiej mapy)."""
    if not name:
        return ""
    path = find_map(name)
    return map_key(path) if path else None


def slug(text):
    """'Miodowe Wzgórza' -> 'miodowe_wzgorza' (nazwa pliku bez polskich znaków)."""
    text = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    out = "".join(ch if ch.isalnum() else "_" for ch in text)
    return "_".join(part for part in out.split("_") if part) or "mapa"


def load_file(path):
    with open(path, encoding="utf-8") as f:
        return GameMap.from_dict(json.load(f))


def save_file(game_map, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(game_map.to_dict(), f, ensure_ascii=False, indent=1)


# --- Skróty map z folderów (od 0.0.4.11) ----------------------------------
# Gra pamięta, jaką nazwę i jaki skrót (SHA-256) ma każdy plik mapy: ścieżka + czas zmiany + rozmiar
# pliku -> (nazwa, skrót). Lista map, szukanie mapy po nazwie i po skrócie nie muszą więc wczytywać
# wszystkich plików od nowa – wczytywane są tylko pliki nowe albo zmienione. Spis leży też na dysku
# (%APPDATA%\MiskiLL\skroty_map.json), więc gra uruchomiona drugi raz od razu wie, jakie ma mapy.
# Przy trafieniu po skrócie mapa jest i tak wczytywana i sprawdzana – stary wpis nikogo nie oszuka.
INDEX_FILE = "skroty_map.json"
_index = None              # ścieżka -> {"t": czas zmiany w ns, "s": rozmiar, "n": nazwa, "h": skrót} (None = zła mapa)
_index_dirty = False
_index_lock = threading.Lock()   # okno serwera i wątek serwera (głosowanie) mogą pytać naraz
_builtin_sha = None


def _index_path():
    import settings
    return os.path.join(settings.settings_dir(), INDEX_FILE)


def _load_index():
    global _index
    if _index is not None:
        return _index
    _index = {}
    try:
        with open(_index_path(), encoding="utf-8") as f:
            data = json.load(f)
        for path, e in (data.get("mapy") or {}).items():
            if isinstance(e, dict) and isinstance(e.get("t"), int) and isinstance(e.get("s"), int):
                ok = isinstance(e.get("h"), str) and len(e["h"]) == 64 and isinstance(e.get("n"), str)
                _index[path] = {"t": e["t"], "s": e["s"], "n": e["n"], "h": e["h"]} if ok else \
                    {"t": e["t"], "s": e["s"], "n": None, "h": None}
    except (OSError, ValueError, AttributeError):
        pass                                       # brak albo zepsuty spis – zbudujemy go od nowa
    return _index


def _save_index():
    """Zapisuje spis, jeśli się zmienił (bez wpisów plików, których już nie ma)."""
    global _index_dirty
    if not _index_dirty:
        return
    _index_dirty = False
    for path in [p for p in _index if not os.path.isfile(p)]:
        del _index[path]
    target = _index_path()
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        tmp = f"{target}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump({"wersja": 1, "mapy": _index}, f, ensure_ascii=False)
        os.replace(tmp, target)
    except OSError:
        pass                                       # bez spisu gra działa tak samo, tylko wolniej


def _stamp(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return st.st_mtime_ns, st.st_size


def _info(path, loaded=None):
    """(nazwa, skrót) mapy z pliku albo None (zła mapa / brak pliku). Wczytuje plik tylko wtedy,
    gdy go nie zna albo plik się zmienił. loaded – lista, do której trafia świeżo wczytana mapa."""
    global _index_dirty
    path = os.path.abspath(path)
    stamp = _stamp(path)
    if stamp is None:
        return None
    index = _load_index()
    e = index.get(path)
    if e is None or (e["t"], e["s"]) != stamp:
        try:
            gm = load_file(path)
            e = {"t": stamp[0], "s": stamp[1], "n": gm.name, "h": map_hash(map_bytes(gm))}
            if loaded is not None:
                loaded.append(gm)
        except (OSError, ValueError) as exc:
            print(f"Pomijam {os.path.basename(path)}: {exc}")
            e = {"t": stamp[0], "s": stamp[1], "n": None, "h": None}
        index[path] = e
        _index_dirty = True
    return (e["n"], e["h"]) if e["h"] else None


def _remember(path, game_map, sha):
    """Właśnie zapisany plik mapy: wpis do spisu bez wczytywania go od nowa."""
    global _index_dirty
    path = os.path.abspath(path)
    stamp = _stamp(path)
    if stamp is not None:
        _load_index()[path] = {"t": stamp[0], "s": stamp[1], "n": game_map.name, "h": sha}
        _index_dirty = True


def builtin_sha():
    global _builtin_sha
    if _builtin_sha is None:
        _builtin_sha = map_hash(map_bytes(builtin_map()))
    return _builtin_sha


def _map_files(folders):
    for folder in folders:
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.lower().endswith(".json"):
                yield os.path.join(folder, fn)


def scan_maps(folders=None):
    """[(ścieżka, nazwa, skrót)] dobrych map z folderów (domyślnie: gra, „Moje mapy”, pobrane)."""
    with _index_lock:
        found = []
        for path in _map_files(maps_dirs() + [downloads_dir()] if folders is None else folders):
            info = _info(path)
            if info is not None:
                found.append((path, info[0], info[1]))
        _save_index()
        return found


def list_maps():
    """[(ścieżka, nazwa mapy)] z obu folderów map (posortowane po nazwie pliku), a na końcu mapy pobrane."""
    return [(path, name) for path, name, _sha in scan_maps()]


def find_map(name):
    """Szuka mapy po ścieżce, nazwie pliku (z .json lub bez) albo nazwie z pliku."""
    name = name.replace("\\", "/")
    for prefix, folder in ((MINE + "/", user_maps_dir()), (DOWNLOADS + "/", downloads_dir())):
        if name.startswith(prefix):      # klucz z folderem: szukamy TYLKO w tym folderze
            rest = name[len(prefix):]
            for candidate in (rest, rest + ".json", slug(rest) + ".json"):
                path = os.path.join(folder, candidate)
                if os.path.isfile(path):
                    return path
            return None
    if os.path.isfile(name):
        return name
    # sama nazwa pliku (tak zapisywał serwer do 0.0.3.6): najpierw folder gry, potem „Moje mapy”
    for folder in maps_dirs():
        for candidate in (name, name + ".json", slug(name) + ".json"):
            path = os.path.join(folder, candidate)
            if os.path.isfile(path):
                return path
    for path, map_name in list_maps():
        if map_name.lower() == name.lower():
            return path
    return None


def builtin_map():
    from common import _LEFT_TOP
    return GameMap(mirror_rows(_LEFT_TOP), name=BUILTIN_NAME)


def problems(game_map, ctf=True):
    """Lista błędów, przez które na mapie nie da się grać (pusta = w porządku)."""
    errors = []
    m = game_map
    count = {ch: sum(row.count(ch) for st in m.stories for row in st.tiles) for ch in "BPbpS"}
    if ctf:
        if MODE_CTF not in m.modes:
            errors.append("mapa nie jest oznaczona do trybu „przechwytywanie flagi” (zaznacz to w edytorze map)")
        for ch, team in (("B", "brunatnych"), ("P", "polarnych")):
            if count[ch] != 1:
                errors.append(f"mapa musi mieć dokładnie jedną bazę z flagą misiów {team} (jest {count[ch]})")
        if count["b"] + count["S"] == 0:
            errors.append("brak punktu odrodzenia dla misiów brunatnych")
        if count["p"] + count["S"] == 0:
            errors.append("brak punktu odrodzenia dla misiów polarnych")
    elif count["b"] + count["p"] + count["S"] == 0:
        errors.append("brak punktów odrodzenia")
    if errors:
        return errors
    # punkty odrodzenia i bazy muszą stać tam, gdzie miś się mieści (nie w ścianie, nie pod za niskim stropem)
    for x, y, z in m.cells("SbpBP"):
        if z not in m.cell_surfaces(int(x), int(y)):
            errors.append(f"punkt ({int(x)},{int(y)}, {story_name(m, z)}): miś się tu nie zmieści – za nisko pod stropem")
    if errors:
        return errors[:5]
    # osiągalność: z każdego punktu odrodzenia da się dojść do obu baz
    # (liczone na samym obiekcie mapy – nic nie podmieniamy, serwer może w tym czasie grać)
    targets = m.cells("BP") if ctf else m.cells("Sbp")[:1]
    for sx, sy, sz in m.cells("Sbp"):
        for tx, ty, tz in targets:
            if ((int(sx), int(sy)) != (int(tx), int(ty)) or sz != tz) and not m.find_path(sx, sy, tx, ty, sz, tz):
                errors.append(f"z punktu odrodzenia ({int(sx)},{int(sy)}) nie da się dojść do "
                              f"({int(tx)},{int(ty)}) – za wysoki stopień, brak schodów albo zamurowane przejście")
                break
    return errors[:5]


STORY_NAMES = ["parter", "piętro 1", "piętro 2"]


def story_name(game_map, z):
    """Nazwa piętra, na którym leży podłoga na wysokości z."""
    k = max(i for i, st in enumerate(game_map.stories) if st.base <= z + 0.01)
    return STORY_NAMES[k]


def warnings(game_map):
    """Uwagi, które nie przeszkadzają w grze, ale pewnie są pomyłką (pokazuje je edytor i okno serwera)."""
    m = game_map
    out = []
    if not m.has_upper:
        return out
    for k in range(1, len(m.stories)):
        below, upper = m.stories[k - 1], m.stories[k]
        low = [(x, y) for y in range(m.height) for x in range(m.width)
               if upper.cell(x, y) != EMPTY_CHAR and below.cell(x, y) not in WALL_CHARS + EMPTY_CHAR
               and not any(below.base - 0.01 <= s < upper.base - 0.5 for s in m.cell_surfaces(x, y))]
        if low:
            out.append(f"{STORY_NAMES[k - 1]}: {len(low)} kratek jest za nisko pod stropem (miś się nie zmieści), "
                       f"np. ({low[0][0]},{low[0][1]}) – obniż tam podłogę do poziomu 2 albo usuń strop nad nią")
    starts = m.cells("Sbp")
    reach = m.reachable(starts[0]) if starts else set()
    for k in range(1, len(m.stories)):
        upper = m.stories[k]
        floors = [(x, y) for y in range(m.height) for x in range(m.width)
                  if upper.cell(x, y) not in WALL_CHARS + EMPTY_CHAR]
        if floors and starts:
            lost = [(x, y) for x, y in floors if (x, y, upper.surface(x, y)) not in reach]
            if lost:
                out.append(f"{STORY_NAMES[k]}: na {len(lost)} kratek nie da się wejść (brak schodów z niższego "
                           f"piętra), np. ({lost[0][0]},{lost[0][1]})")
    return out


def build_editor(examples):
    """Składa edytor_map.html z szablonu, wstawiając przykładowe mapy i numer wersji."""
    from common import GAME_VERSION
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "edytor_map_zrodlo.html"), encoding="utf-8") as f:
        html = f.read()
    data = json.dumps([m.to_dict() for m in examples], ensure_ascii=False)
    from common import TEST_BUILD
    version = GAME_VERSION + (" (wersja testowa)" if TEST_BUILD else "")
    html = html.replace("/*EXAMPLES*/[]", data).replace("/*VERSION*/", version)
    out = os.path.join(here, "edytor_map.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out


# --- Schowek map pobranych z serwerów ------------------------------------
# Klient trzyma tu mapy, które przysłał mu serwer: %APPDATA%\MiskiLL\mapy_pobrane\<skrót>.json
# (na Linuksie ~/.config/miskill/mapy_pobrane). Nazwa pliku to skrót SHA-256 zawartości,
# więc poprawiona w edytorze mapa o tej samej nazwie jest dla gry inną mapą i zostanie pobrana.
CACHE_KEEP = 100           # tyle ostatnio używanych map zostaje w schowku


def cache_dir():
    import settings
    return os.path.join(settings.settings_dir(), "mapy_pobrane")


def _cache_path(sha):
    return os.path.join(cache_dir(), sha + ".json")


def cached_map(sha):
    """Mapa o danym skrócie, jeśli gra już ją ma: ze schowka albo z folderów map
    (mapy dołączone do gry, „Moje mapy”, mapa wbudowana). Zwraca GameMap albo None."""
    if len(sha) != 64 or not all(c in "0123456789abcdef" for c in sha):
        return None
    try:
        with open(_cache_path(sha), "rb") as f:
            data = f.read()
        if map_hash(data) == sha:
            os.utime(_cache_path(sha))       # świeżo używana – nie wypadnie przy sprzątaniu
            return GameMap.from_dict(json.loads(data.decode("utf-8")))
    except (OSError, ValueError):
        pass
    if sha == builtin_sha():
        return builtin_map()
    for path, _name, file_sha in scan_maps():     # spis skrótów: bez wczytywania wszystkich map
        if file_sha != sha:
            continue
        try:
            gm = load_file(path)
        except (OSError, ValueError):
            continue
        if map_hash(map_bytes(gm)) == sha:
            return gm
        with _index_lock:                          # wpis nieaktualny (plik zmieniony w tej samej chwili)
            _load_index().pop(os.path.abspath(path), None)
    return None


def save_cached(sha, data):
    """Zapisuje pobraną mapę (bajty JSON sprawdzone skrótem) i sprząta najstarsze."""
    folder = cache_dir()
    try:
        os.makedirs(folder, exist_ok=True)
        tmp = _cache_path(sha) + ".tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, _cache_path(sha))
        files = sorted((os.path.getmtime(os.path.join(folder, fn)), fn)
                       for fn in os.listdir(folder) if fn.endswith(".json"))
        for _mtime, fn in files[:-CACHE_KEEP]:
            os.remove(os.path.join(folder, fn))
    except OSError as exc:
        print(f"Nie udało się zapisać mapy w schowku: {exc}", flush=True)


# --- Rozpowszechnianie map pobranych z serwerów --------------------------
def share_download(game_map, sha=None):
    """Kopia pobranej mapy w „Moich mapach\\pobrane”, żeby dało się z nią postawić własny serwer.

    Plik nazywa się jak mapa (slug), więc nowsza wersja tej samej mapy (autor ją poprawił)
    zastępuje starszą. Mapy, które już są w folderach gry albo „Moich mapach”, nie są kopiowane.
    Do sprawdzenia służy spis skrótów – pliki map nie są wczytywane od nowa.
    Zwraca ścieżkę zapisanego pliku albo None."""
    sha = sha or map_hash(map_bytes(game_map))
    if sha == builtin_sha() or any(file_sha == sha for _p, _n, file_sha in scan_maps(maps_dirs())):
        return None                              # tę mapę gracz już ma
    path = os.path.join(downloads_dir(), slug(game_map.name) + ".json")
    with _index_lock:
        info = _info(path) if os.path.isfile(path) else None
        if info is not None and info[1] == sha:
            _save_index()
            return path                          # ta wersja już tam jest
        try:                                     # zepsuty albo starszy plik – nadpiszemy go
            tmp = path + ".tmp"
            save_file(game_map, tmp)
            os.replace(tmp, path)
        except OSError as exc:
            print(f"Nie udało się zapisać pobranej mapy w {downloads_dir()}: {exc}", flush=True)
            return None
        _remember(path, game_map, sha)
        _save_index()
    print(f"Pobrana mapa „{game_map.name}” zapisana w: {path}", flush=True)
    return path


def share_old_downloads():
    """Jednorazowo (0.0.3.6): mapy pobrane wcześniej – leżące tylko w schowku – trafiają do
    „Moich map\\pobrane”. Znacznik w schowku pilnuje, żeby usunięte przez gracza nie wracały."""
    folder = cache_dir()
    marker = os.path.join(folder, ".udostepnione")
    if not os.path.isdir(folder) or os.path.exists(marker):
        return
    files = sorted((os.path.getmtime(os.path.join(folder, fn)), fn)
                   for fn in os.listdir(folder) if fn.endswith(".json"))
    for _mtime, fn in files:                     # od najstarszej: najnowsza wersja mapy wygrywa
        try:
            share_download(load_file(os.path.join(folder, fn)))
        except (OSError, ValueError):
            pass
    try:
        with open(marker, "w", encoding="utf-8") as f:
            f.write("Mapy z tego schowka skopiowano do Dokumenty/MiskiLL/mapy/pobrane (0.0.3.6).\n")
    except OSError:
        pass


if __name__ == "__main__":
    # python mapa.py  – sprawdza mapy z folderu mapy i buduje edytor_map.html,
    # w którym są one do wczytania jako przykłady
    examples = []
    for path in sorted(glob.glob(os.path.join(maps_dir(), "*.json"))):
        gm = load_file(path)
        print(path, problems(gm) or "OK")
        examples.append(gm)
    print(build_editor(examples or [builtin_map()]))
