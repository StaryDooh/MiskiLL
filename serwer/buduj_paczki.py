"""Buduje paczki z samym serwerem gry (bez gry, okna, grafiki i dźwięków): jedną dla Linuksa i jedną dla Windows Server.

Uruchom:  python serwer/buduj_paczki.py
Wynik:    MiskiLL-Serwer-Internetowy-Linux-<wersja>.zip i MiskiLL-Serwer-Internetowy-Windows-<wersja>.zip w głównym folderze.

Kod serwera jest w repozytorium tylko raz, w głównym folderze. Tutaj leży tylko to, czym systemy się różnią:
  serwer/linux/    – instalacja jako usługa systemd,
  serwer/windows/  – instalacja jako zadanie Harmonogramu.
Potrzebne pliki .py skrypt znajduje sam: zaczyna od server.py i idzie za importami, więc nowego modułu nie trzeba
nigdzie dopisywać. Potrzebny jest tylko Python.
"""
import ast
import glob
import os
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import sprawdz_wersje  # noqa: E402

FOLDER = "miski-ll-serwer"                       # folder w środku paczki
START = ("server.py", "zmierz_serwer.py")
SKIP = {"serwer_okno"}                           # okno serwera: bez niego server.py działa w konsoli
EXTRA = ("LICENSE", "Licencja.txt", "wersja.txt")
SYSTEMS = {"Linux": ("linux", "\n"), "Windows": ("windows", "\r\n")}   # nazwa: (folder, koniec linii)
BOM = "\ufeff"


def read(path):
    with open(path, encoding="utf-8-sig") as f:  # każdy koniec linii czyta jako \n
        return f.read()


def modules():
    """Pliki .py potrzebne serwerowi: START i wszystko z głównego folderu, co importują."""
    found, todo = [], list(START)
    while todo:
        name = todo.pop()
        if name in found:
            continue
        found.append(name)
        for node in ast.walk(ast.parse(read(os.path.join(ROOT, name)))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else \
                [node.module] if isinstance(node, ast.ImportFrom) and node.module else []
            todo += [n + ".py" for n in names if n not in SKIP and os.path.isfile(os.path.join(ROOT, n + ".py"))]
    return sorted(found)


def contents(system):
    """{ścieżka w paczce: bajty}. Końce linii są zawsze takie jak w systemie serwera: skrypt .sh z końcami linii
    Windows (tak pobiera pliki git na Windows) nie uruchomiłby się na Linuksie."""
    folder, newline = SYSTEMS[system]
    out = {}

    def add(path, name):
        text = read(path).replace("\n", newline)
        if system == "Windows" and name.endswith(".txt"):
            text = BOM + text                     # Notatnik na starszych Windows
        out[f"{FOLDER}/{name}"] = text.encode("utf-8")

    for name in [*modules(), *EXTRA]:
        add(os.path.join(ROOT, name), name)
    for path in sorted(glob.glob(os.path.join(ROOT, "mapy", "*.json"))):
        add(path, "mapy/" + os.path.basename(path))
    for path in sorted(glob.glob(os.path.join(HERE, folder, "*"))):
        if os.path.isfile(path):
            add(path, os.path.basename(path))
    return out


def build(system, version, target=ROOT):
    path = os.path.join(target, f"MiskiLL-Serwer-Internetowy-{system}-{version}.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in contents(system).items():
            info = zipfile.ZipInfo.from_file(os.path.join(ROOT, "wersja.txt"), name)   # data wydania
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = (0o755 if name.endswith(".sh") else 0o644) << 16
            z.writestr(info, data)
    return path


def main():
    if sprawdz_wersje.main():
        return 1
    version, _test = sprawdz_wersje.game_version()
    for system in SYSTEMS:
        path = build(system, version)
        print(f"{os.path.basename(path)}  ({os.path.getsize(path) // 1024} KB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
