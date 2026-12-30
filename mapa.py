"""Pliki map Miśki LL: wczytywanie, zapis, lista i sprawdzanie poprawności.

Mapy to pliki .json w folderze "mapy" obok gry (w wersji .exe – obok plików .exe)
albo we własnym folderze gracza Dokumenty/MiskiLL/mapy. Mapy pobrane z cudzych serwerów gra
odkłada do Dokumenty/MiskiLL/mapy/pobrane – można potem postawić z nimi własny serwer (od 0.0.3.6).
Tworzy się je w edytorze edytor_map.html (otwierany w przeglądarce, bez internetu).

Format pliku (wersja 6, od 0.3.0.0):
{
  "format": "miski-ll-mapa", "version": 6,
  "name": "Leśna Polana", "author": "Krzysztof Markowski",
  "width": 32, "height": 21,
  "modes": ["dm", "tdm", "ctf", "bomb"],   # do jakich trybów gry autor przeznaczył mapę (każdy osobno)
  "stories": [                     # piętra: najpierw parter, potem (opcjonalnie) piętro 1
    {"tiles":   ["#####...", ...],   # znak na kratkę, opis znaków w common.py
     "heights": ["00000...", ...],   # poziom podłogi 0–6 na kratkę
     "floors":  ["ttttc...", ...]},  # rodzaj podłogi: t = trawa, c = beton, d = deski
    {"tiles":   ["#####...", ...],   # piętro 1: '-' = pusto (brak stropu, otwór na schody)
     "heights": [...], "floors": [...]},  # na piętrze podłoga: d = deski (domyślnie), c = beton, t = trawa
    {...}                            # piętro 2 (opcjonalnie, od 0.0.3.1) – jak piętro 1, 3 m wyżej
  ]
}
Wersja 10 (od 0.5.1.0) różni się od 9 tylko drzewkami (znak 'T'): stoją na podłodze, zajmują całą kratkę i zasłaniają przed strzałami.
Wersja 9 (od 0.4.0.6) różni się od 8 tylko trawą na piętrach (podłoga 't'): piętro 1 jest wtedy poziomem ziemi, a parter to podziemia.
Wersja 8 (od 0.4.0.2) ma płaskie dachy. Dach leży na następnym piętrze: to kratki z podłogą 'r' (dachówka) albo 'a' (papa),
a na jego brzegu może stać cienki murek (kratka dachu o znaku '='). Czwarty poziom w "stories" to dachy nad piętrem 2: bez ścian i podwyższeń.
Wersja 7 (od 0.4.0.1) różni się od 6 tylko ścianami z betonu (znak 'C'); mapę bez nich i bez dachów zapisujemy dalej jako 6.
Wersja 5 (do 0.2.3.0) wygląda tak samo, tylko nie ma w niej uli do podkładania bomby (znaki '1' i '2').
Wersja 4 (do 0.2.1.7) wygląda tak samo, tylko nie ma w niej beczułek (znak '+').
Wersje 2 i 3 (do 0.1.3.1) wyglądają tak samo, ale nadają się zawsze do dm, a z ctf – także do tdm.
Wersja 1 (do 0.0.2.7) miała "tiles"/"heights"/"floors" na wierzchu – to sam parter; gra dalej ją wczytuje.
Mapę w wersji nowszej niż gra odrzucamy z komunikatem „ta mapa jest z nowszej wersji gry”.
"""
import functools
import glob
import json
import os
import re
import sys
import threading
import unicodedata

import settings
from common import HIVES, MODE_BOMB, MODE_CTF, MODE_DM, MODE_NAMES, MODE_TDM, TEAMPLAY_MODES, GameMap, map_bytes, map_hash, mirror_rows, parse_json, read_json, write_file, write_json

BUILTIN_NAME = "Leśna Polana"


def maps_dir():
    """Folder "mapy" obok gry (mapy dołączone do gry; w wersji .exe – obok plików .exe)."""
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(
        os.path.abspath(__file__))
    return os.path.join(base, "mapy")


def user_maps_dir():
    """Folder na własne mapy gracza: Dokumenty/MiskiLL/mapy. Tu zapis działa zawsze,
    także gdy gra jest zainstalowana w Program Files. Zmienna MISKI_MAPY podaje inny folder (0.3.0.21: serwer na
    Windows Server działa na koncie systemowym, które nie ma zwykłych Dokumentów)."""
    if os.environ.get("MISKI_MAPY"):
        return os.path.abspath(os.environ["MISKI_MAPY"])
    folder = os.path.join(documents_dir(), "MiskiLL")
    if sys.platform != "win32":                # do 0.2.1.6 na Linuksie zawsze ~/Documents: mapy idą za folderem
        folder = settings.moved_dir(os.path.join(os.path.expanduser("~"), "Documents", "MiskiLL"), folder)
    return os.path.join(folder, "mapy")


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


@functools.lru_cache(maxsize=8)
def _xdg_documents(home, config, value):
    """Folder Dokumenty na Linuksie: zmienna XDG_DOCUMENTS_DIR (value), potem plik user-dirs.dirs, w którym system
    zapisuje nazwy folderów w języku użytkownika (np. ~/Dokumenty). Bez nich ~/Documents (np. serwer bez pulpitu)."""
    if not value:
        try:
            with open(os.path.join(config, "user-dirs.dirs"), encoding="utf-8") as f:
                found = re.findall(r'^\s*XDG_DOCUMENTS_DIR\s*=\s*"(.*)"\s*$', f.read(), re.MULTILINE)
        except (OSError, ValueError):
            found = []
        value = re.sub(r"\\(.)", r"\1", found[-1]) if found else ""
    for prefix in ("$HOME", "${HOME}"):
        if value == prefix or value.startswith(prefix + "/"):
            value = home + value[len(prefix):]
    # sam folder domowy znaczy w tym pliku „nie ma takiego folderu”
    if os.path.isabs(value) and os.path.normpath(value) != os.path.normpath(home):
        return os.path.normpath(value)
    return os.path.join(home, "Documents")


def documents_dir():
    """Folder Dokumenty (na Windows prawdziwy, także gdy jest przeniesiony np. do OneDrive; na Linuksie z ustawień systemu)."""
    if sys.platform == "win32":
        try:
            import ctypes
            buf = ctypes.create_unicode_buffer(260)
            if ctypes.windll.shell32.SHGetFolderPathW(None, 5, None, 0, buf) == 0:   # 5 = CSIDL_PERSONAL
                return buf.value
        except (OSError, AttributeError):
            pass
        return os.path.join(os.path.expanduser("~"), "Documents")
    home = os.path.expanduser("~")
    return _xdg_documents(home, os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config"),
                          os.environ.get("XDG_DOCUMENTS_DIR", ""))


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


def is_builtin(path):
    return bool(path) and _same_dir(path, maps_dir())


# --- mapy z gry, których administrator nie chce na swoim serwerze (0.3.0.21) ---
# Zna je tylko serwer w konsoli (load_hidden); w grze i w oknie serwera zbiór jest zawsze pusty.
HIDDEN_FILE = "mapy_ukryte.json"
hidden_maps = frozenset()          # nazwy plików z folderu „mapy” obok serwera


def _hidden_path():
    return os.path.join(settings.settings_dir(), HIDDEN_FILE)


def load_hidden():
    global hidden_maps
    try:
        data = read_json(_hidden_path())
    except (OSError, ValueError):
        return
    if isinstance(data, list):
        hidden_maps = frozenset(name for name in data if isinstance(name, str))


def save_hidden(names):
    """Błąd zapisu = OSError (wtedy nic się nie zmienia)."""
    global hidden_maps
    write_json(_hidden_path(), sorted(names), indent=1)
    hidden_maps = frozenset(names)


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


def listed_maps(text, exact, similar):
    """Ustawienie mapy_losowane (nazwy po przecinku) -> (klucze map, nazwy nieznane). exact i similar zamieniają nazwę na klucz albo None;
    similar jest dla nazw zapisanych inaczej niż klucz (bez .json, nazwa mapy)."""
    parts, keys, unknown, i = text.split(","), [], [], 0
    while i < len(parts):
        # nazwa pliku też może mieć w sobie przecinek – najpierw próbujemy kilku kawałków razem
        end = next((j for j in range(len(parts), i + 1, -1) if exact(",".join(parts[i:j]).strip())), i + 1)
        name = ",".join(parts[i:end]).strip()
        i = end
        if not name:
            continue
        key = exact(name) or similar(name)
        if key is None:
            unknown.append(name)
        elif key not in keys:
            keys.append(key)
    return keys, unknown


def slug(text):
    """'Miodowe Wzgórza' -> 'miodowe_wzgorza' (nazwa pliku bez polskich znaków)."""
    text = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).lower()
    out = "".join(ch if ch.isalnum() else "_" for ch in text)
    return "_".join(part for part in out.split("_") if part) or "mapa"


def load_file(path):
    """GameMap z pliku. Brak pliku = OSError, zepsuty plik albo zła mapa = ValueError."""
    return GameMap.from_dict(read_json(path))


def save_file(game_map, path):
    write_json(path, game_map.to_dict(), indent=1)


# --- Skróty map z folderów (od 0.0.4.11) ----------------------------------
# Gra pamięta, jaką nazwę i jaki skrót (SHA-256) ma każdy plik mapy: ścieżka + czas zmiany + rozmiar
# pliku -> (nazwa, skrót). Lista map, szukanie mapy po nazwie i po skrócie nie muszą więc wczytywać
# wszystkich plików od nowa – wczytywane są tylko pliki nowe albo zmienione. Spis leży też na dysku
# (%APPDATA%\MiskiLL\skroty_map.json), więc gra uruchomiona drugi raz od razu wie, jakie ma mapy.
# Przy trafieniu po skrócie mapa jest i tak wczytywana i sprawdzana – stary wpis nikogo nie oszuka.
INDEX_FILE = "skroty_map.json"
INDEX_VERSION = 11         # podnieść, gdy zmieni się GameMap.to_dict (inne skróty map), from_dict albo problems(): 11 = format mapy 10 (drzewka, 0.5.1.0), 10 = format mapy 9 (trawa na piętrach, 0.4.0.6), 9 = cienki murek dachu (0.4.0.3), 8 = format mapy 8 (dachy, 0.4.0.2), 7 = format mapy 7 (0.4.0.1; starsza gra zapisała mapy z betonem jako złe), 6 = bez trybu usuniętego w 0.3.0.1, 5 = format mapy 6 i tryby "m" (0.3.0.0), 4 = format mapy 5 (0.2.2.0), 3 = format mapy 4 (0.1.3.2)
_index = None              # ścieżka -> {"t": czas zmiany w ns, "s": rozmiar, "n": nazwa, "h": skrót, "m": tryby} (None = zła mapa)
_index_dirty = False
_index_lock = threading.Lock()   # okno serwera i wątek serwera (głosowanie) mogą pytać naraz
_builtin_sha = None


def _index_path():
    return os.path.join(settings.settings_dir(), INDEX_FILE)


def _load_index():
    global _index
    if _index is not None:
        return _index
    _index = {}
    try:
        data = read_json(_index_path())
        entries = data.get("mapy") if data.get("wersja") == INDEX_VERSION else None
        for path, e in (entries or {}).items():
            if isinstance(e, dict) and isinstance(e.get("t"), int) and isinstance(e.get("s"), int):
                ok = isinstance(e.get("h"), str) and len(e["h"]) == 64 and isinstance(e.get("n"), str) \
                    and isinstance(e.get("m"), list)
                _index[path] = {k: e[k] for k in "tsnhm"} if ok else {"t": e["t"], "s": e["s"], "n": None, "h": None}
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
    try:
        write_json(_index_path(), {"wersja": INDEX_VERSION, "mapy": _index})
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
            e = {"t": stamp[0], "s": stamp[1], "n": gm.name, "h": map_hash(map_bytes(gm)), "m": playable_modes(gm)}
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
        _load_index()[path] = {"t": stamp[0], "s": stamp[1], "n": game_map.name, "h": sha, "m": playable_modes(game_map)}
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
            if fn.lower().endswith(".json") and not (fn in hidden_maps and _same_dir(os.path.join(folder, fn), maps_dir())):
                yield os.path.join(folder, fn)


def map_entries(folders=None):
    """[(ścieżka, nazwa, skrót, tryby)] dobrych map z folderów (domyślnie: gra, „Moje mapy”, pobrane) – ze spisu."""
    with _index_lock:
        found = []
        for path in _map_files(maps_dirs() + [downloads_dir()] if folders is None else folders):
            info = _info(path)
            if info is not None:
                found.append((path, *info, _load_index()[os.path.abspath(path)]["m"]))
        _save_index()
        return found


def scan_maps(folders=None):
    """[(ścieżka, nazwa, skrót)] dobrych map z folderów (domyślnie jak w map_entries)."""
    return [entry[:3] for entry in map_entries(folders)]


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
    if os.path.isfile(name) and not (os.path.basename(name) in hidden_maps and is_builtin(name)):
        return name
    # sama nazwa pliku (tak zapisywał serwer do 0.0.3.6): najpierw folder gry, potem „Moje mapy”
    for folder in maps_dirs():
        for candidate in (name, name + ".json", slug(name) + ".json"):
            path = os.path.join(folder, candidate)
            if os.path.isfile(path) and not (candidate in hidden_maps and is_builtin(path)):
                return path
    for path, map_name in list_maps():
        if map_name.lower() == name.lower():
            return path
    return None


def builtin_map():
    from common import _LEFT_TOP
    return GameMap(mirror_rows(_LEFT_TOP), name=BUILTIN_NAME, modes=[MODE_DM, MODE_TDM, MODE_CTF])


def playable_modes(game_map):
    """Tryby, w które da się grać na mapie: zaznaczone przez autora i bez błędów ([] – nie da się grać wcale).
    Sprawdzenie dużej mapy trwa, a mapa się nie zmienia, więc wynik zostaje przy niej (0.2.1.4)."""
    if getattr(game_map, "playable_modes", None) is None:
        game_map.playable_modes = [m for m in game_map.modes if not problems(game_map, m)]
    return game_map.playable_modes


def modes_of(path):
    """Tryby, w które da się grać na mapie z pliku ("" = mapa wbudowana) – ze spisu map, bez wczytywania pliku (0.3.0.0)."""
    if not path:
        return playable_modes(builtin_map())
    with _index_lock:
        if _info(path) is None:
            return []
        return _load_index()[os.path.abspath(path)]["m"]


def problems(game_map, mode=MODE_CTF):
    """Lista błędów, przez które na mapie nie da się grać w trybie mode (pusta = w porządku)."""
    ctf, bomb = mode == MODE_CTF, mode == MODE_BOMB
    errors = []
    m = game_map
    count = {ch: sum(row.count(ch) for st in m.stories for row in st.tiles) for ch in "BPbpS" + "".join(HIVES)}
    if not m.modes:
        errors.append("mapa nie ma zaznaczonego żadnego trybu gry (zaznacz przynajmniej jeden w edytorze map)")
    elif mode not in m.modes:
        errors.append(f"mapa nie jest oznaczona do trybu „{MODE_NAMES[mode].lower()}”, tylko do: "
                      + ", ".join(MODE_NAMES[k].lower() for k in m.modes) + " (można to zmienić w edytorze map)")
    if mode in TEAMPLAY_MODES:
        for ch, team in (("B", "brunatnych"), ("P", "polarnych")):
            if ctf and count[ch] != 1:
                errors.append(f"mapa musi mieć dokładnie jedną bazę z flagą misiów {team} (jest {count[ch]})")
        if count["b"] + count["S"] == 0:
            errors.append("brak punktu odrodzenia dla misiów brunatnych")
        if count["p"] + count["S"] == 0:
            errors.append("brak punktu odrodzenia dla misiów polarnych")
        for ch, name in HIVES.items() if bomb else ():
            if count[ch] != 1:
                errors.append(f"mapa musi mieć dokładnie jeden ul {name} (jest {count[ch]})")
    elif count["b"] + count["p"] + count["S"] == 0:
        errors.append("brak punktów odrodzenia")
    if errors:
        return errors
    # punkty odrodzenia i bazy muszą stać tam, gdzie miś się mieści (nie w ścianie, nie pod za niskim stropem)
    for x, y, z in m.cells("SbpBP"):
        if z not in m.cell_surfaces(int(x), int(y)):
            errors.append(f"punkt ({int(x)},{int(y)}, {story_name(m, z)}): miś się tu nie zmieści – za nisko pod stropem")
    for hive in m.hives if bomb else ():
        if not m.hive_spots(hive):
            errors.append(f"ul {HIVES[hive[3]]} ({int(hive[0])},{int(hive[1])}): nie ma przy nim miejsca, żeby stanąć i podłożyć bombę")
    if errors:
        return errors[:5]
    # osiągalność: z każdego punktu odrodzenia da się dojść do obu baz (bez flag: do pierwszego punktu odrodzenia; bomba: do obu uli)
    # (liczone na samym obiekcie mapy – nic nie podmieniamy, serwer może w tym czasie grać)
    targets = m.cells("BP") if ctf else m.cells("Sbp")[:1]
    for sx, sy, sz in m.cells("Sbp"):
        for tx, ty, tz in targets:
            if ((int(sx), int(sy)) != (int(tx), int(ty)) or sz != tz) and not m.find_path(sx, sy, tx, ty, sz, tz):
                errors.append(f"z punktu odrodzenia ({int(sx)},{int(sy)}) nie da się dojść do "
                              f"({int(tx)},{int(ty)}) – za wysoki stopień, brak schodów albo zamurowane przejście")
                break
        for hive in m.hives if bomb else ():
            if not any((int(sx), int(sy), sz) == (int(x), int(y), z) or m.find_path(sx, sy, x, y, sz, z)
                       for x, y, z in m.hive_spots(hive)):
                errors.append(f"z punktu odrodzenia ({int(sx)},{int(sy)}) nie da się dojść do ula {HIVES[hive[3]]}")
    return errors[:5]


STORY_NAMES = ["parter", "piętro 1", "piętro 2", "dach nad piętrem 2"]


def story_name(game_map, z):
    """Nazwa piętra, na którym leży podłoga na wysokości z."""
    k = max(i for i, st in enumerate(game_map.stories) if st.base <= z + 0.01)
    return STORY_NAMES[k]


def build_editor(examples):
    """Składa edytor_map.html z szablonu, wstawiając przykładowe mapy i numer wersji."""
    from common import EDITOR_MIN_MAP_SIZE, GAME_VERSION, MAX_MAP_SIZE, MIN_MAP_SIZE
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "edytor_map_zrodlo.html"), encoding="utf-8") as f:
        html = f.read()
    data = json.dumps([m.to_dict() for m in examples], ensure_ascii=False)
    from common import TEST_BUILD
    version = GAME_VERSION + (" (wersja testowa)" if TEST_BUILD else "")
    html = html.replace("/*EXAMPLES*/[]", data).replace("/*VERSION*/", version)
    # 0.0.6.39: rozmiary mapy z common.py – edytor i gra nie mogą się rozjechać
    html = html.replace("/*MIN_SIZE*/4", str(MIN_MAP_SIZE)).replace("/*MAX_SIZE*/64", str(MAX_MAP_SIZE))
    html = html.replace("/*NEW_MIN_SIZE*/8", str(EDITOR_MIN_MAP_SIZE))
    out = os.path.join(here, "edytor_map.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out


# --- Schowek map pobranych z serwerów ------------------------------------
# Klient trzyma tu mapy, które przysłał mu serwer: %APPDATA%\MiskiLL\mapy_pobrane\<skrót>.json
# (na Linuksie ~/.config/miski-ll/mapy_pobrane). Nazwa pliku to skrót SHA-256 zawartości,
# więc poprawiona w edytorze mapa o tej samej nazwie jest dla gry inną mapą i zostanie pobrana.
CACHE_KEEP = 100           # tyle ostatnio używanych map zostaje w schowku


def cache_dir():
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
            return GameMap.from_dict(parse_json(data.decode("utf-8")))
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
        write_file(_cache_path(sha), data)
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
            save_file(game_map, path)
        except OSError as exc:
            print(f"Nie udało się zapisać pobranej mapy w {downloads_dir()}: {exc}", flush=True)
            return None
        _remember(path, game_map, sha)
        _save_index()
    print(f"Pobrana mapa „{game_map.name}” zapisana w: {path}", flush=True)
    return path


if __name__ == "__main__":
    # python mapa.py  – sprawdza mapy z folderu mapy i buduje edytor_map.html,
    # w którym są one do wczytania jako przykłady
    examples = []
    for path in sorted(glob.glob(os.path.join(maps_dir(), "*.json"))):
        gm = load_file(path)
        wrong = [e for mode in gm.modes or [MODE_CTF] for e in problems(gm, mode)]
        print(path, ", ".join(gm.modes), wrong or "OK")
        examples.append(gm)
    print(build_editor(examples or [builtin_map()]))
