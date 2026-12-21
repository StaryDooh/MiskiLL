"""Sprawdza, czy zainstalowane biblioteki pasują do plików requirements (0.0.6.36, problem 9).

Uruchomienie: python sprawdz_biblioteki.py [plik ...]   (domyślnie requirements.txt i requirements-narzedzia.txt)
Kod wyjścia 0 = wszystko pasuje, 1 = czegoś brak albo wersja jest spoza zakresu (wypisuje co).
Nic nie instaluje – Buduj_Instalator.bat woła pip dopiero wtedy, gdy ten skrypt zgłosi problem.
Komunikaty bez polskich znaków (konsola Windows).
"""
import os
import sys
from importlib import metadata

try:
    from packaging.requirements import Requirement
except ImportError:                      # zwykle nie ma osobnego packaging – pip ma własną kopię
    from pip._vendor.packaging.requirements import Requirement

ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILES = ("requirements.txt", "requirements-narzedzia.txt")


def requirements(path):
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.split("#", 1)[0].strip()
            if line:
                yield Requirement(line)


def problems(files):
    found = []
    for name in files:
        for req in requirements(os.path.join(ROOT, name)):
            try:
                have = metadata.version(req.name)
            except metadata.PackageNotFoundError:
                found.append(f"{req.name}: brak (potrzebne {req.specifier})")
                continue
            if not req.specifier.contains(have, prereleases=True):
                found.append(f"{req.name}: jest {have}, potrzebne {req.specifier}")
    return found


def main(argv):
    files = argv or DEFAULT_FILES
    found = problems(files)
    if found:
        print("[!] Biblioteki nie pasuja do " + ", ".join(files) + ":")
        for line in found:
            print("    - " + line)
        return 1
    print("Biblioteki pasuja do " + ", ".join(files))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
