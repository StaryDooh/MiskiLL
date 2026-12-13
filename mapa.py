"""Pliki map Miśki LL: wczytywanie, zapis, lista i sprawdzanie poprawności.

Mapy to pliki .json w folderze "mapy" obok gry (w wersji .exe – obok plików .exe)
albo we własnym folderze gracza Dokumenty/MiskiLL/mapy.
Tworzy się je w edytorze edytor_map.html (otwierany w przeglądarce, bez internetu).

Format pliku:
{
  "format": "miski-ll-mapa", "version": 1,
  "name": "Leśna Polana", "author": "Krzysztof Markowski",
  "width": 32, "height": 21,
  "tiles":   ["#####...", ...],   # znak na kratkę, opis znaków w common.py
  "heights": ["00000...", ...]    # poziom podłogi 0–6 na kratkę (opcjonalnie)
}
"""
import json
import os
import sys
import unicodedata

from common import MAP, GameMap, find_path, mirror_rows, set_map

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


def list_maps():
    """[(ścieżka, nazwa mapy)] z obu folderów map, posortowane po nazwie pliku."""
    found = []
    for folder in maps_dirs():
        if not os.path.isdir(folder):
            continue
        for fn in sorted(os.listdir(folder)):
            if fn.lower().endswith(".json"):
                path = os.path.join(folder, fn)
                try:
                    found.append((path, load_file(path).name))
                except (OSError, ValueError) as exc:
                    print(f"Pomijam {fn}: {exc}")
    return found


def find_map(name):
    """Szuka mapy po ścieżce, nazwie pliku (z .json lub bez) albo nazwie z pliku."""
    if os.path.isfile(name):
        return name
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
    count = {ch: sum(row.count(ch) for row in m.tiles) for ch in "BPbpS"}
    if ctf:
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
    # osiągalność: z każdego punktu odrodzenia da się dojść do obu baz
    old = GameMap(MAP.tiles, ["".join(map(str, r)) for r in MAP.levels], MAP.name, MAP.author)
    set_map(m)
    try:
        targets = m.cells("BP") if ctf else m.cells("Sbp")[:1]
        for sx, sy in m.cells("Sbp"):
            for tx, ty in targets:
                if (int(sx), int(sy)) != (int(tx), int(ty)) and not find_path(sx, sy, tx, ty):
                    errors.append(f"z punktu odrodzenia ({int(sx)},{int(sy)}) nie da się dojść do "
                                  f"({int(tx)},{int(ty)}) – za wysoki stopień albo zamurowane przejście")
                    break
    finally:
        set_map(old)
    return errors[:5]


def _example_hills():
    """Przykładowa mapa z piętrami i schodami (lewa górna ćwiartka + odbicia)."""
    tiles = [
        "################",
        "#b..............",
        "#.......#...M...",
        "#..WW...#.......",
        "#..WW...........",
        "#.......#.......",
        "###.#####.......",
        "#.......#....W..",
        "#.b.....#....W..",
        "#.......##......",
        "#..B............",
    ]
    heights = [
        "0000000000000000",
        "0444444444444444",
        "0444444403333333",
        "0444004402222222",
        "0444004401111111",
        "0444444400000000",
        "0000000000000000",
        "0000000000000000",
        "0000000000123444",
        "0000000000123444",
        "0000000000123444",
    ]
    # baza brunatnych na dole po lewej, podwyższona platforma pośrodku z dwoma schodami
    return GameMap(mirror_rows(tiles), [r + r[::-1] for r in heights + heights[-2::-1]],
                   name="Miodowe Wzgórza", author="Krzysztof Markowski")


def build_editor(examples):
    """Składa edytor_map.html z szablonu, wstawiając przykładowe mapy i numer wersji."""
    from common import GAME_VERSION
    here = os.path.dirname(os.path.abspath(__file__))
    with open(os.path.join(here, "edytor_map_zrodlo.html"), encoding="utf-8") as f:
        html = f.read()
    data = json.dumps([m.to_dict() for m in examples], ensure_ascii=False)
    html = html.replace("/*EXAMPLES*/[]", data).replace("/*VERSION*/", GAME_VERSION)
    out = os.path.join(here, "edytor_map.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(html)
    return out


if __name__ == "__main__":
    # python mapa.py  – zapisuje przykładowe mapy do folderu mapy, sprawdza je
    # i buduje edytor_map.html z wbudowanymi przykładami
    examples = [builtin_map(), _example_hills()]
    for gm in examples:
        gm.author = gm.author or "Krzysztof Markowski"
        path = os.path.join(maps_dir(), slug(gm.name) + ".json")
        save_file(gm, path)
        print(path, problems(gm) or "OK")
    print(build_editor(examples))
