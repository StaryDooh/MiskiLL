"""Sprawdza, czy pliki gry nie siegaja po nazwy, ktorych w innych plikach gry juz nie ma (0.2.2.2).

Szuka w kodzie `modul.nazwa` i `from modul import nazwa` dla wszystkich plikow .py z tego folderu i porownuje z tym,
co modul naprawde definiuje albo importuje. Czyta sam tekst programow, wiec nie potrzebuje ekranu ani bibliotek.

Uruchomienie: python sprawdz_nazwy.py  - kod wyjscia 0 = dobrze, 1 = czegos brakuje.
Wywoluje go tez Buduj_Instalator.bat. Komunikaty sa bez polskich znakow (konsola Windows).
"""
import ast
import glob
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)


def load():
    """Nazwa modulu -> drzewo programu, dla plikow .py z folderu gry."""
    trees = {}
    for path in sorted(glob.glob(os.path.join(ROOT, "*.py"))):
        with open(path, encoding="utf-8-sig") as f:
            trees[os.path.splitext(os.path.basename(path))[0]] = ast.parse(f.read(), path)
    return trees


def defined(tree):
    """Nazwy, ktore modul ma na wierzchu: stale, funkcje, klasy, importy i zmienne ustawiane przez `global`."""
    names = {"__file__", "__name__", "__doc__"}

    def walk(node):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, SCOPES):
                names.add(getattr(child, "name", ""))
                continue                             # nazwy ze srodka funkcji i klas nie naleza do modulu
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                names.update((a.asname or a.name).split(".")[0] for a in child.names)
            elif isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
                names.add(child.id)
            walk(child)

    walk(tree)
    for node in ast.walk(tree):
        if isinstance(node, ast.Global):
            names.update(node.names)
    return names


def problems(trees):
    """Opisy brakujacych nazw (pusta lista = wszystko w porzadku)."""
    names = {module: defined(tree) for module, tree in trees.items()}
    found = []
    for module, tree in trees.items():
        aliases = {}                                 # jak ten plik nazywa inne moduly gry
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                aliases.update({a.asname or a.name: a.name for a in node.names if a.name in names})
            elif isinstance(node, ast.ImportFrom) and node.module in names:
                found += [f"{module}.py:{node.lineno}: from {node.module} import {a.name}" for a in node.names
                          if a.name != "*" and a.name not in names[node.module]]
        for node in ast.walk(tree):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id in aliases:
                target = aliases[node.value.id]
                if node.attr not in names[target]:
                    found.append(f"{module}.py:{node.lineno}: {target}.{node.attr}")
    return found


def main():
    trees = load()
    found = problems(trees)
    if found:
        print("[BLAD] Te nazwy nie istnieja w innych plikach gry:")
        for line in found:
            print("       - " + line)
        return 1
    print(f"Nazwy miedzy plikami zgodne ({len(trees)} plikow).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
