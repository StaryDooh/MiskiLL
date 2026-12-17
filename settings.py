"""Ustawienia gracza zapisywane na dysku (nazwa, czułość myszy, pełny ekran...).

Plik: Windows  – %APPDATA%\\MiskiLL\\ustawienia.json
      inne     – ~/.config/miskill/ustawienia.json
Folder użytkownika, a nie folder gry, bo tam zapis działa zawsze (także gdy gra
leży w "Program Files" albo na pendrivie) i każdy użytkownik ma swoje ustawienia.
"""
import json
import os
import sys

DEFAULTS = {
    "name": "",              # nazwa misia w grze ("" = serwer wylosuje)
    "sensitivity": 1.0,      # czułość myszy: 1.0 = 0,03° obrotu na piksel ruchu (od 0.0.0.8)
    "invert_y": False,       # odwrócona oś pionowa myszy
    "fullscreen": True,      # pełny ekran
    "sens_scale": 2,         # skala czułości: 1 = do 0.0.0.7 (0,1°/px), 2 = od 0.0.0.8 (0,03°/px)
    "fov": 100,              # pole widzenia w stopniach (w poziomie); do 0.0.1.2 na sztywno 90
    "resolution": "",        # "" = natywna rozdzielczość monitora, albo np. "1920x1080"
    "last_server": "",       # ostatnio wybrany serwer z listy w menu: "nazwa-komputera:port" (od 0.0.3.4)
}
FOV_MIN, FOV_MAX = 70, 120
NAME_LIMIT = 16
SENS_MIN, SENS_MAX = 0.1, 10.0
DEG_PER_PIXEL = 0.03         # przy czułości 1.0 (do 0.0.0.7 było 0.1 – za szybko)
OLD_DEG_PER_PIXEL = 0.1


def parse_resolution(text):
    """"1920x1080" -> (1920, 1080); "" albo błędny tekst -> None (natywna)."""
    try:
        w, h = (int(v) for v in str(text).lower().split("x"))
    except ValueError:
        return None
    return (w, h) if 320 <= w <= 16384 and 240 <= h <= 16384 else None


def settings_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "MiskiLL")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "miskill")


def settings_path():
    return os.path.join(settings_dir(), "ustawienia.json")


def clean_name(name):
    """Nick bez znaków niedrukowalnych i bez < > – Ursina czyta „<red>”, „<scale:…>” itp. jako znaczniki
    wyglądu napisu, więc nick z nawiasami ostrymi mógłby zmienić kolor/rozmiar tabeli wyników czy zdarzeń."""
    name = "".join(ch for ch in str(name) if ch.isprintable() and ch not in "<>").strip()
    return name[:NAME_LIMIT]


def normalize(data):
    out = dict(DEFAULTS)
    if isinstance(data, dict):
        out.update({k: data[k] for k in DEFAULTS if k in data})
    out["name"] = clean_name(out["name"])
    try:
        out["sensitivity"] = round(min(SENS_MAX, max(SENS_MIN, float(out["sensitivity"]))), 2)
    except (TypeError, ValueError):
        out["sensitivity"] = DEFAULTS["sensitivity"]
    out["sens_scale"] = 2
    out["invert_y"] = bool(out["invert_y"])
    out["fullscreen"] = bool(out["fullscreen"])
    try:
        out["fov"] = int(min(FOV_MAX, max(FOV_MIN, round(float(out["fov"])))))
    except (TypeError, ValueError):
        out["fov"] = DEFAULTS["fov"]
    if parse_resolution(out["resolution"]) is None:
        out["resolution"] = ""
    out["last_server"] = str(out["last_server"] or "")[:64]
    return out


def exists():
    _migrate_old_name()
    return os.path.exists(settings_path())


def _migrate_old_name():
    """Gra nazywała się wcześniej „Miśkillerzy”: przenieś ustawienia ze starego folderu (raz)."""
    if sys.platform == "win32":
        old = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "Miskillerzy", "ustawienia.json")
    else:
        old = os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config"),
                           "miskillerzy", "ustawienia.json")
    if not os.path.exists(settings_path()) and os.path.exists(old):
        try:
            os.makedirs(settings_dir(), exist_ok=True)
            with open(old, encoding="utf-8") as src, open(settings_path(), "w", encoding="utf-8") as dst:
                dst.write(src.read())
        except OSError:
            pass


def load():
    _migrate_old_name()
    try:
        with open(settings_path(), encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return dict(DEFAULTS)
    if isinstance(data, dict) and data.get("sens_scale") != 2:
        data = _convert_old_sensitivity(data)
        save(data)
    return normalize(data)


def _convert_old_sensitivity(data):
    """Do 0.0.0.7 czułość 1 była dużo za szybka. Domyślne stare 1 staje się nowym 1,
    a czułość ustawioną ręcznie przeliczamy tak, żeby mysz obracała tak samo jak wcześniej."""
    data = dict(data)
    try:
        old = float(data.get("sensitivity", 1.0))
    except (TypeError, ValueError):
        old = 1.0
    if abs(old - 1.0) > 1e-6:
        data["sensitivity"] = old * OLD_DEG_PER_PIXEL / DEG_PER_PIXEL
    else:
        data["sensitivity"] = DEFAULTS["sensitivity"]
    data["sens_scale"] = 2
    return data


def save(data):
    """Zapisuje ustawienia (najpierw do pliku tymczasowego, żeby nie zepsuć starego)."""
    data = normalize(data)
    path = settings_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
        return True
    except OSError as exc:
        print("Nie udało się zapisać ustawień:", exc)
        return False
