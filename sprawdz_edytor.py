"""Porównuje sprawdzanie map w edytorze (JavaScript) i w grze (Python) – 0.0.6.39, problem 11.

Edytor map ma własną kopię zasad ruchu (słupki kratek, murki, osiągalność: buildWorld, reachable, check),
a serwer – common.GameMap i mapa.problems. Ten skrypt wycina model z edytor_map_zrodlo.html, uruchamia go
w Node.js i dla każdej mapy z folderu mapy/ (oba tryby) oraz dla wielu jej losowo zepsutych odmian
(ściany, wysokości, usunięte starty i flagi) porównuje werdykt: „da się grać” / „nie da się”.

Uruchomienie:  python sprawdz_edytor.py [ile_odmian_na_mapę=40]
Kod wyjścia 0 = edytor i gra zgadzają się wszędzie, 1 = są różnice (wypisuje przykłady), 2 = brak Node.js.
Wymaga Node.js (https://nodejs.org) – to narzędzie autora, gra go nie potrzebuje.
"""
import copy
import glob
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

from common import GameMap, MODE_CTF  # noqa: E402
import mapa  # noqa: E402

JS_START = '"use strict";'
JS_END = 'const grid = document.getElementById("grid")'
JS_RUNNER = r"""
const document = { getElementById: () => ({ innerHTML: "", value: "" }) };
%MODEL%
const cases = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const out = [];
for (const c of cases) {
  let msgs = [], ok;
  try {
    map = fromJSON(c.data); map.ctf = c.ctf; world = buildWorld(map);
    const holder = { innerHTML: "" };
    document.getElementById = () => holder;
    ok = check();
    msgs = [...holder.innerHTML.matchAll(/<li class="bad">(.*?)<\/li>/g)].map(m => m[1]);
  } catch (e) { ok = null; msgs = ["wyjątek: " + e.message]; }
  out.push({ ok, msgs });
}
process.stdout.write(JSON.stringify(out));
"""


def editor_model():
    with open(os.path.join(ROOT, "edytor_map_zrodlo.html"), encoding="utf-8") as f:
        html = f.read()
    start, end = html.index(JS_START) + len(JS_START), html.index(JS_END)
    # let/const na górze modelu muszą być widoczne dla kodu poniżej – zostają jak w przeglądarce
    return html[start:end]


def python_verdict(data, ctf):
    try:
        gm = GameMap.from_dict(copy.deepcopy(data))
    except ValueError as exc:
        return None, [f"wyjątek: {exc}"]
    errors = mapa.problems(gm, ctf)
    return not errors, errors


def mutate(data, rng):
    """Losowo zepsuta kopia mapy: ściany, wysokości, usunięte starty/flagi – w środku mapy, bez brzegu."""
    d = copy.deepcopy(data)
    stories = d["stories"] if "stories" in d else [d]
    w, h = len(stories[0]["tiles"][0]), len(stories[0]["tiles"])
    for _ in range(rng.randint(1, 25)):
        k = rng.randrange(len(stories))
        st = stories[k]
        x, y = rng.randint(1, w - 2), rng.randint(1, h - 2)
        tiles = [list(r) for r in st["tiles"]]
        heights = [list(r) for r in st.get("heights") or ["0" * w] * h]
        kind = rng.random()
        if kind < 0.35:
            tiles[y][x] = rng.choice("#WM")
        elif kind < 0.7:
            if tiles[y][x] not in "#WM-":
                heights[y][x] = str(rng.randint(0, 6))
        elif kind < 0.85:
            tiles[y][x] = "." if k == 0 or tiles[y][x] != "-" else "-"
        else:                                   # zabierz start albo flagę
            for yy in range(h):
                for xx in range(w):
                    if tiles[yy][xx] in "SbpBP" and rng.random() < 0.2:
                        tiles[yy][xx] = "."
        st["tiles"] = ["".join(r) for r in tiles]
        st["heights"] = ["".join(r) for r in heights]
    return d


def main(argv):
    variants = int(argv[0]) if argv else 40
    node = shutil.which("node") or shutil.which("nodejs")
    if not node:
        print("Brak Node.js – zainstaluj go (https://nodejs.org), żeby porównać edytor z grą.")
        return 2
    rng = random.Random(1)
    cases = []
    for path in sorted(glob.glob(os.path.join(ROOT, "mapy", "*.json"))):
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        name = os.path.basename(path)
        modes = data.get("modes") or ["dm", "ctf"]
        for ctf in ([False, True] if MODE_CTF in modes else [False]):
            cases.append((f"{name} {'ctf' if ctf else 'dm'}", data, ctf))
            for i in range(variants):
                cases.append((f"{name} {'ctf' if ctf else 'dm'} odmiana {i + 1}", mutate(data, rng), ctf))
    with tempfile.TemporaryDirectory() as tmp:
        js = os.path.join(tmp, "model.js")
        with open(js, "w", encoding="utf-8") as f:
            f.write(JS_RUNNER.replace("%MODEL%", editor_model()))
        inp = os.path.join(tmp, "cases.json")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump([{"data": d, "ctf": c} for _, d, c in cases], f)
        res = subprocess.run([node, js, inp], capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print("Node.js zakończył się błędem:\n" + res.stderr[-2000:])
        return 1
    js_out = json.loads(res.stdout)
    differ, ok_count = [], 0
    for (label, data, ctf), js in zip(cases, js_out):
        py_ok, py_msgs = python_verdict(data, ctf)
        if py_ok == js["ok"]:
            ok_count += 1
        else:
            differ.append((label, py_ok, py_msgs, js["ok"], js["msgs"]))
    good = sum(1 for (_, d, c), js in zip(cases, js_out) if js["ok"])
    print(f"Przypadków: {len(cases)} (map w folderze mapy/: {len(glob.glob(os.path.join(ROOT, 'mapy', '*.json')))}, "
          f"po {variants} odmian na tryb); grywalnych według edytora: {good}; zgodnych werdyktów: {ok_count}")
    if differ:
        print(f"RÓŻNICE: {len(differ)}")
        for label, py_ok, py_msgs, js_ok, js_msgs in differ[:15]:
            print(f"- {label}: gra {'OK' if py_ok else 'błąd'}, edytor {'OK' if js_ok else 'błąd'}")
            for m in (py_msgs or [])[:2]:
                print("    gra:    " + m)
            for m in (js_msgs or [])[:2]:
                print("    edytor: " + m)
        return 1
    print("Edytor i gra oceniają wszystkie mapy tak samo.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
