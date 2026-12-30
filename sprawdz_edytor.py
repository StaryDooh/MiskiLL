"""Porównuje sprawdzanie map w edytorze (JavaScript) i w grze (Python) – 0.0.6.39, problem 11.

Edytor map ma własną kopię zasad ruchu (słupki kratek, murki, osiągalność: buildWorld, reachable, check),
a serwer – common.GameMap i mapa.problems. Ten skrypt wycina model z edytor_map_zrodlo.html, uruchamia go
w Node.js i dla każdej mapy z folderu mapy/ (wszystkie tryby) oraz dla wielu jej losowo zepsutych odmian
(ściany, wysokości, usunięte starty, flagi i ule) porównuje werdykt: „da się grać” / „nie da się”.

Od 0.2.2.0 w odmianach pojawiają się też beczułki ('+'), a od 0.3.0.0 w trybie bomby ule przestawione w losowe miejsca.
Od 0.4.0.2 część odmian dostaje losowe dachy (także nad piętrem 2), z murkami i otworami w złych miejscach, a od 0.4.0.6 trawę na piętrach.

Uruchomienie:  python sprawdz_edytor.py [ile_odmian_na_mapę=40] [kawałek nazwy pliku mapy – tylko te mapy]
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

from common import MAP_VERSION, MAX_STORIES, GameMap  # noqa: E402
import mapa  # noqa: E402

JS_START = '"use strict";'
JS_END = 'const grid = document.getElementById("grid")'
JS_RUNNER = r"""
const document = { getElementById: () => ({ innerHTML: "", value: "" }) };
%MODEL%
const cases = JSON.parse(require("fs").readFileSync(process.argv[2], "utf8"));
const out = [];
for (const c of cases) {
  let msgs = [], ok, model = null;
  try {
    map = fromJSON(c.data); for (const [k] of MODES) map[k] = c.mode === k; world = buildWorld(map);
    const holder = { innerHTML: "" };
    document.getElementById = () => holder;
    ok = check();
    model = [toJSON(map).version, world.cols.map(row => row.map(col => col.map(([lo, hi]) => [lo, hi]))),
      [...world.rails].map(([id, found]) => [...id.split(",").map(Number), found])];
    msgs = [...holder.innerHTML.matchAll(/<li class="bad">(.*?)<\/li>/g)].map(m => m[1]);
  } catch (e) { ok = null; msgs = ["wyjątek: " + e.message]; }
  out.push({ ok, msgs, model });
}
process.stdout.write(JSON.stringify(out));
"""


def editor_model():
    with open(os.path.join(ROOT, "edytor_map_zrodlo.html"), encoding="utf-8") as f:
        html = f.read()
    start, end = html.index(JS_START) + len(JS_START), html.index(JS_END)
    # let/const na górze modelu muszą być widoczne dla kodu poniżej – zostają jak w przeglądarce
    return html[start:end]


def python_verdict(data, mode):
    try:
        gm = GameMap.from_dict(copy.deepcopy(data))
    except ValueError as exc:
        return None, [f"wyjątek: {exc}"]
    errors = mapa.problems(gm, mode)
    return not errors, errors


def mutate(data, rng, mode):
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
            tiles[y][x] = rng.choice("#WMCT")            # T: drzewko (0.5.1.0)
        elif kind < 0.7:
            if tiles[y][x] not in "#WMC-":
                heights[y][x] = str(rng.randint(0, 6))
        elif kind < 0.85:
            tiles[y][x] = rng.choice(".+") if k == 0 or tiles[y][x] != "-" else "-"
        else:                                   # zabierz start albo flagę
            for yy in range(h):
                for xx in range(w):
                    if tiles[yy][xx] in "SbpBP12" and rng.random() < 0.2:
                        tiles[yy][xx] = "."
        st["tiles"] = ["".join(r) for r in tiles]
        st["heights"] = ["".join(r) for r in heights]
    if "stories" in d and rng.random() < 0.5:       # dach: prostokąt na następnym piętrze, z murkiem na brzegu i dziurami
        k = rng.randint(1, len(stories))
        if k <= MAX_STORIES:
            if k == len(stories):
                stories.append({"tiles": ["#" * w] + ["#" + "-" * (w - 2) + "#"] * (h - 2) + ["#" * w],
                                "heights": ["0" * w] * h, "floors": ["d" * w] * h})
            d["version"] = MAP_VERSION
            x0, y0 = rng.randint(1, w - 3), rng.randint(1, h - 3)
            x1, y1 = min(w - 2, x0 + rng.randint(2, 12)), min(h - 2, y0 + rng.randint(2, 12))
            tiles, floors = [list(r) for r in stories[k]["tiles"]], [list(r) for r in stories[k]["floors"]]
            edge, kind, holes = rng.random() < 0.5, rng.choice("ra"), rng.random() * 0.3
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    if tiles[y][x] == "-" and rng.random() >= holes:
                        tiles[y][x] = "=" if edge and (x in (x0, x1) or y in (y0, y1)) else "."
                        floors[y][x] = kind
            stories[k]["tiles"], stories[k]["floors"] = ["".join(r) for r in tiles], ["".join(r) for r in floors]
    if "stories" in d and len(stories) > 1 and rng.random() < 0.3:      # 0.4.0.6: trawa na części podłóg piętra
        st = stories[rng.randrange(1, min(len(stories), MAX_STORIES))]
        spots = [(x, y) for y in range(1, h - 1) for x in range(1, w - 1)
                 if st["tiles"][y][x] not in "#WMC-=" and st["floors"][y][x] in "cd" and rng.random() < 0.5]
        if spots:
            d["version"] = MAP_VERSION
            floors = [list(r) for r in st["floors"]]
            for x, y in spots:
                floors[y][x] = "t"
            st["floors"] = ["".join(r) for r in floors]
    if mode == "bomb" and rng.random() < 0.6:       # ul w innym miejscu (czasem ciasnym albo odciętym)
        hive = rng.choice("12")
        for st in stories:
            st["tiles"] = [r.replace(hive, ".") for r in st["tiles"]]
        st = rng.choice(stories)
        x, y = rng.randint(1, w - 2), rng.randint(1, h - 2)
        st["tiles"][y] = st["tiles"][y][:x] + hive + st["tiles"][y][x + 1:]
    return d


def main(argv):
    variants = int(argv[0]) if argv else 40
    paths = sorted(glob.glob(os.path.join(ROOT, "mapy", f"*{argv[1] if len(argv) > 1 else ''}*.json")))
    node = shutil.which("node") or shutil.which("nodejs")
    if not node:
        print("Brak Node.js – zainstaluj go (https://nodejs.org), żeby porównać edytor z grą.")
        return 2
    rng = random.Random(1)
    cases = []
    for path in paths:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        name = os.path.basename(path)
        modes = GameMap.from_dict(copy.deepcopy(data)).modes
        for mode in modes:
            cases.append((f"{name} {mode}", data, mode))
            for i in range(variants):
                cases.append((f"{name} {mode} odmiana {i + 1}", mutate(data, rng, mode), mode))
    with tempfile.TemporaryDirectory() as tmp:
        js = os.path.join(tmp, "model.js")
        with open(js, "w", encoding="utf-8") as f:
            f.write(JS_RUNNER.replace("%MODEL%", editor_model()))
        inp = os.path.join(tmp, "cases.json")
        with open(inp, "w", encoding="utf-8") as f:
            json.dump([{"data": d, "mode": c} for _, d, c in cases], f)
        res = subprocess.run([node, js, inp], capture_output=True, text=True, encoding="utf-8")
    if res.returncode != 0:
        print("Node.js zakończył się błędem:\n" + res.stderr[-2000:])
        return 1
    js_out = json.loads(res.stdout)
    differ, ok_count = [], 0
    for (label, data, mode), js in zip(cases, js_out):
        py_ok, py_msgs = python_verdict(data, mode)
        same = py_ok == js["ok"]
        if same and py_ok is not None:              # 0.4.0.2: także ten sam format, te same słupki kratek i murki dachów
            gm = GameMap.from_dict(copy.deepcopy(data))
            columns = [[[list(seg) for seg in col] for col in row] for row in gm.columns]
            rails = [[x, y, [list(rail) for rail in found]] for (x, y), found in gm.rails.items()]
            same = [gm.format_version, columns, rails] == js["model"]
        if same:
            ok_count += 1
        else:
            differ.append((label, py_ok, py_msgs, js["ok"], js["msgs"]))
    good = sum(1 for (_, d, c), js in zip(cases, js_out) if js["ok"])
    print(f"Przypadków: {len(cases)} (map: {len(paths)}, "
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
