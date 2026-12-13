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
    "sensitivity": 1.0,      # czułość myszy: 1.0 = 0,1° obrotu na piksel ruchu
    "invert_y": False,       # odwrócona oś pionowa myszy
    "fullscreen": True,      # pełny ekran
}
NAME_LIMIT = 16
SENS_MIN, SENS_MAX = 0.1, 5.0
DEG_PER_PIXEL = 0.1          # przy czułości 1.0


def settings_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "MiskiLL")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return os.path.join(base, "miskill")


def settings_path():
    return os.path.join(settings_dir(), "ustawienia.json")


def clean_name(name):
    name = "".join(ch for ch in str(name) if ch.isprintable()).strip()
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
    out["invert_y"] = bool(out["invert_y"])
    out["fullscreen"] = bool(out["fullscreen"])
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
            return normalize(json.load(f))
    except (OSError, ValueError):
        return dict(DEFAULTS)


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
