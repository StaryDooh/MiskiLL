"""Sprawdza, czy numer wersji jest wszędzie taki sam (0.0.6.34, problem 8).

Porównuje GAME_VERSION i TEST_BUILD z common.py z:
  - wersja.txt (linia "Wersja: ..." i linia "Wersja testowa ..."),
  - edytor_map.html (stała GAME_VERSION wpisana przez `python mapa.py`),
  - CHANGELOG.md (pierwsza wersja pod "[Nieopublikowane]" i dopisek "WERSJA TESTOWA").

Uruchomienie: python sprawdz_wersje.py  – kod wyjścia 0 = wszystko zgodne, 1 = coś się nie zgadza.
Wywołuje go też Buduj_Instalator.bat. Komunikaty są bez polskich znaków (konsola Windows).
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def read(name):
    with open(os.path.join(ROOT, name), encoding="utf-8-sig") as f:
        return f.read()


def game_version():
    """(GAME_VERSION, TEST_BUILD) z common.py – czytane z tekstu, bez importu."""
    text = read("common.py")
    version = re.search(r'^GAME_VERSION = "([^"]+)"', text, re.M)
    test = re.search(r"^TEST_BUILD = (True|False)", text, re.M)
    if not version or not test:
        raise SystemExit("[BLAD] Nie znaleziono GAME_VERSION albo TEST_BUILD w common.py")
    return version.group(1), test.group(1) == "True"


def problems(version, test_build):
    """Lista opisów niezgodności (pusta = wszystko zgodne)."""
    found = []

    text = read("wersja.txt")
    m = re.search(r"^Wersja: (\S+)", text, re.M)
    if not m:
        found.append("wersja.txt: brak linii 'Wersja: ...'")
    elif m.group(1) != version:
        found.append(f"wersja.txt: {m.group(1)} (common.py: {version})")
    if bool(re.search(r"^Wersja testowa", text, re.M)) != test_build:
        found.append("wersja.txt: linia 'Wersja testowa ...' " + ("brakuje (TEST_BUILD = True)" if test_build
                                                                  else "jest, a TEST_BUILD = False"))

    expected = version + (" (wersja testowa)" if test_build else "")
    try:
        m = re.search(r'^const GAME_VERSION = "([^"]*)";', read("edytor_map.html"), re.M)
    except FileNotFoundError:
        m = None
        found.append("edytor_map.html: brak pliku (zbuduj go: python mapa.py)")
    else:
        if not m:
            found.append("edytor_map.html: brak stalej GAME_VERSION")
        elif m.group(1) != expected:
            found.append(f"edytor_map.html: '{m.group(1)}', powinno byc '{expected}' (przebuduj: python mapa.py)")

    heads = re.findall(r"^## \[([^\]]+)\](.*)$", read("CHANGELOG.md"), re.M)
    heads = [(v, rest) for v, rest in heads if v != "Nieopublikowane"]
    if not heads:
        found.append("CHANGELOG.md: brak wpisu z numerem wersji")
    else:
        top, rest = heads[0]
        if top != version:
            found.append(f"CHANGELOG.md: najnowszy wpis to {top} (common.py: {version})")
        elif ("WERSJA TESTOWA" in rest) != test_build:
            found.append(f"CHANGELOG.md: naglowek [{top}] " + ("bez dopisku 'WERSJA TESTOWA'" if test_build
                                                                else "ma dopisek 'WERSJA TESTOWA', a TEST_BUILD = False"))
    return found


def main():
    version, test_build = game_version()
    found = problems(version, test_build)
    if found:
        print(f"[BLAD] Numer wersji sie nie zgadza (common.py: {version}"
              + (", wersja testowa" if test_build else "") + "):")
        for line in found:
            print("       - " + line)
        return 1
    print(f"Wersja {version}" + (" (wersja testowa)" if test_build else "")
          + " zgodna: common.py, wersja.txt, edytor_map.html, CHANGELOG.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
