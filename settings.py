"""Ustawienia gracza zapisywane na dysku (nazwa, czułość myszy, pełny ekran...).

Plik: Windows  – %APPDATA%\\MiskiLL\\ustawienia.json
      inne     – ~/.config/miski-ll/ustawienia.json
Folder użytkownika, a nie folder gry, bo tam zapis działa zawsze (także gdy gra
leży w "Program Files" albo na pendrivie) i każdy użytkownik ma swoje ustawienia.
"""
import os
import re
import sys
import tempfile
import unicodedata

from common import read_json, write_json

DEFAULTS = {
    "name": "",              # nazwa misia w grze ("" = serwer wylosuje)
    "sensitivity": 1.0,      # czułość myszy: 1.0 = 0,03° obrotu na piksel ruchu (od 0.0.0.8)
    "invert_y": False,       # odwrócona oś pionowa myszy
    "fullscreen": True,      # pełny ekran
    "sens_scale": 2,         # skala czułości: 2 = od 0.0.0.8 (0,03°/px); zostaje w pliku, żeby stara gra nie przeliczała
    "fov": 100,              # pole widzenia w stopniach (w poziomie); do 0.0.1.2 na sztywno 90
    "resolution": "1280x720",  # "" = natywna rozdzielczość monitora, albo np. "1920x1080"; od 0.1.0.7 na start
                               # mniejsza (obraz 3D na pełnym ekranie) – zapisanych ustawień to nie zmienia
    "servers": [],           # 0.3.0.18: zapamiętane serwery z internetu, każdy jako "adres:port"
    "passwords": {},         # 0.3.0.17: hasła serwerów: "adres:port" -> hasło (zwykłym tekstem)
    "vip_passwords": {},     # 0.5.4.0: hasła VIP serwerów, tak samo
    "skip_version": "",      # 0.4.0.0: wersja gry, której gracz nie chce („Pomiń tę wersję”); o następnej gra znowu powie
}
PASSWORD_LIMIT = 40
ADDRESS_LIMIT = 100          # adres serwera wpisany w grze (bez portu)
SAVED_SERVERS = 30           # tyle serwerów mieści lista zapamiętanych
SAVED_PASSWORDS = 30         # tyle haseł innych serwerów (z sieci lokalnej) pamięta gra (najstarsze znikają)
FOV_MIN, FOV_MAX = 70, 120
NAME_LIMIT = 16
SERVER_NAME_LIMIT = 24       # nazwa serwera (nazwa w serwer.cfg)
SENS_MIN, SENS_MAX = 0.1, 10.0
DEG_PER_PIXEL = 0.03         # przy czułości 1.0 (do 0.0.0.7 było 0.1 – za szybko)


def parse_resolution(text):
    """"1920x1080" -> (1920, 1080); "" albo błędny tekst -> None (natywna)."""
    try:
        w, h = (int(v) for v in str(text).lower().split("x"))
    except ValueError:
        return None
    return (w, h) if 320 <= w <= 16384 and 240 <= h <= 16384 else None


_moved = {}                  # (stary folder, nowy folder) -> którego używać; przenosimy najwyżej raz na uruchomienie


def moved_dir(old, new):
    """0.2.1.7: folder, który zmienił miejsce. Gdy jest tylko stary, przenosi go w całości; gdy nowy już jest, starego
    nie rusza. Zwraca folder do użycia: nowy, a jeśli przeniesienie się nie udało (np. brak praw) – dalej stary."""
    if (old, new) not in _moved:
        use = new
        if os.path.isdir(old) and not os.path.lexists(new):
            try:
                os.makedirs(os.path.dirname(new), exist_ok=True)
                os.rename(old, new)
            except OSError as exc:
                # gra i serwer uruchomione w tej samej chwili: folder mógł właśnie przenieść drugi program
                if not os.path.isdir(new):
                    print(f"Nie udało się przenieść folderu {old} do {new}:", exc)
                    use = old
        _moved[old, new] = use
    return _moved[old, new]


_data_dir = None             # folder z opcji --dane serwera (0.3.0.28); None = zwykły folder ustawień


def use_data_dir(folder):
    """0.3.0.28: od tej chwili ustawienia, blokady i dziennik są w tym folderze. Wołać na samym początku programu, zanim
    cokolwiek je przeczyta. Zwraca pełną ścieżkę; folderu nie da się założyć albo nie można w nim pisać = OSError."""
    global _data_dir
    folder = os.path.abspath(os.path.expanduser(folder))
    os.makedirs(folder, exist_ok=True)
    with tempfile.TemporaryFile(dir=folder):
        pass
    _data_dir = folder
    return folder


def settings_dir():
    if _data_dir is not None:
        return _data_dir
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return os.path.join(base, "MiskiLL")
    base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
    return moved_dir(os.path.join(base, "miskill"), os.path.join(base, "miski-ll"))   # pierwszy: nazwa do 0.2.1.6


def settings_path():
    return os.path.join(settings_dir(), "ustawienia.json")


# Litery z innych alfabetów, które wyglądają jak łacińskie (cyrylica, greka), i cyfry udające litery.
LOOKALIKES = str.maketrans({
    "а": "a", "в": "b", "е": "e", "ё": "e", "к": "k", "м": "m", "н": "h", "о": "o", "р": "p", "с": "c",
    "т": "t", "у": "y", "х": "x", "і": "i", "ї": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "ɡ": "g", "ⅼ": "l",
    "α": "a", "β": "b", "ε": "e", "η": "n", "ι": "i", "κ": "k", "ν": "v", "ο": "o", "ρ": "p", "τ": "t",
    "υ": "u", "χ": "x", "ω": "w", "ł": "l", "ø": "o", "ß": "ss",
})


def plain_letters(name):
    """Małe litery bez ogonków i bez udających je znaków z innych alfabetów („Zły Мiś” → „zly mis”)."""
    text = unicodedata.normalize("NFKC", str(name)).casefold().translate(LOOKALIKES)
    text = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in text if not unicodedata.combining(ch)).translate(LOOKALIKES)


BOT_PREFIX = re.compile(r"^[\W_]*[b8][\W_]*[o0][\W_]*t(?:[\W_]|$)")   # „Bot-…”, „bot …”, „_B.o.t_…”, „B0t:…”, „80T-…”


def strip_bot_prefix(name):
    """Przedrostek „Bot-” mają tylko boty serwera: człowiekowi go zdejmujemy („Bot-Panda” → „Panda”).
    Zwraca nick bez zmian (poza spacjami na brzegach), gdy przedrostka nie ma. Używa go i serwer, i gra (0.4.0.7)."""
    name = str(name).strip()
    while True:
        m = BOT_PREFIX.match(plain_letters(name))
        if not m:
            return name
        # ogonki i ligatury zmieniają długość napisu, więc miejsce cięcia liczymy w prawdziwym nicku
        end = next(i for i in range(1, len(name) + 1) if len(plain_letters(name[:i])) >= m.end())
        while end < len(name) and unicodedata.combining(name[end]):
            end += 1
        name = name[end:].strip()


VIP_TAG = "[VIP]"            # 0.5.4.1: dopisek po nicku, który serwer daje graczom ze statusem VIP
# „[VIP]”, „(vip)”, „_V.I.P_”, „V1P”… jako osobne słowo (także sklejone z nickiem, gdy za nim jest nawias); „Vipek” i „Vip2” są w porządku
VIP_WORD = re.compile(r"(?:(?:^|[\W_])[\W_]*v[\W_]*[i1l|!][\W_]*p(?:[\W_]+|$)|v[\W_]*[i1l|!][\W_]*p[\W_]*[\])}][\W_]*)")


def strip_vip_tag(name):
    """Dopisek „[VIP]” daje tylko serwer: nikt nie może wpisać go sobie sam („Jaś [VIP]” → „Jaś”)."""
    return _cut(name, VIP_WORD)


def _cut(name, word):
    """Nick bez każdego miejsca, które pasuje do wzoru word (w postaci z plain_letters)."""
    name = str(name).strip()
    while True:
        m = word.search(plain_letters(name))
        if not m:
            return name
        ends = [len(plain_letters(name[:i])) for i in range(len(name) + 1)]      # jak w strip_bot_prefix: cięcie w prawdziwym nicku
        start = next(i for i in range(len(name)) if ends[i + 1] > m.start())
        end = next(i for i in range(len(name) + 1) if ends[i] >= m.end())
        while end < len(name) and unicodedata.combining(name[end]):
            end += 1
        name = (name[:start] + " " + name[max(end, start + 1):]).strip()


# 0.5.5.0: słowa, którymi ktoś udawałby administratora: „Admin”, „SuperAdmin”, „4dm1n”, „A.d.m.i.n”, „AdminKuba”, „Moderator”…
# „admin” liczy się na początku albo na końcu słowa, więc „Badminton” i „KonradMinecraft” są w porządku.
_ADMIN = "[a4@]dm[i1l|!]n"
ADMIN_WORD = re.compile(rf"{_ADMIN}[i1l|!]st\w*|x{_ADMIN}x|(?<![^\W\d_]){_ADMIN}|{_ADMIN}(?![^\W\d_])|"
                        r"(?<![^\W\d_])[a4@][\W_]+d[\W_]+m[\W_]+[i1l|!][\W_]+n(?![^\W\d_])|m[o0]der[a4@]t[o0]r(?:k[a4@])?")
SERVER_NAME = re.compile(r"^[\W\d_]*(?:serwer|server)[\W\d_]*$")     # cały nick „Serwer”: tak podpisane są odpowiedzi serwera w wiadomościach


def strip_admin_word(name):
    """Nikt nie może udawać administratora ani serwera („Admin Kuba” → „Kuba”, „Administrator” → „”)."""
    name = str(name).strip()
    if SERVER_NAME.match(plain_letters(name)):
        return ""
    better = _cut(name, ADMIN_WORD)
    return better if better == name or any(ch.isalnum() for ch in better) else ""      # „_admin_” → „”, a nie „_ _”


def honest_name(name):
    """Nick, którego człowiek może używać: oczyszczony, bez „Bot-” na początku, bez „[VIP]” i bez słowa „admin”. Używa go i serwer, i gra."""
    name = clean_name(name)
    while True:
        better = clean_name(strip_bot_prefix(strip_vip_tag(strip_admin_word(name))))
        if better == name:
            return name
        name = better


def clean_name(name):
    """Nick bez znaków niedrukowalnych i bez < > – Ursina czyta „<red>”, „<scale:…>” itp. jako znaczniki
    wyglądu napisu, więc nick z nawiasami ostrymi mógłby zmienić kolor/rozmiar tabeli wyników czy zdarzeń."""
    name = "".join(ch for ch in str(name) if ch.isprintable() and ch not in "<>").strip()
    return name[:NAME_LIMIT]


def clean_password(text):
    """Hasło serwera w jednej postaci w grze, w oknie serwera i w serwer.cfg: bez spacji na brzegach, znaków
    niedrukowalnych i cudzysłowu (w serwer.cfg zamyka wartość); „ą” z dwóch znaków = „ą” z jednego."""
    text = unicodedata.normalize("NFC", str(text))
    return "".join(ch for ch in text if ch.isprintable() and ch != '"').strip()[:PASSWORD_LIMIT].strip()


def clean_server_name(text):
    """Nazwa serwera w jednej postaci w serwer.cfg, w oknie serwera i w grze: jak hasło, ale też bez < > (znaczniki Ursiny)."""
    return clean_password("".join(ch for ch in str(text) if ch not in "<>"))[:SERVER_NAME_LIMIT].strip()


def good_server(key):
    """Czy to „adres:port” z listy zapamiętanych serwerów."""
    host, _, port = key.rpartition(":") if isinstance(key, str) else ("", "", "")
    return bool(host) and len(host) <= ADDRESS_LIMIT and host.isprintable() and not set(host) & set("<>: ") \
        and port.isascii() and port.isdigit() and len(port) < 6 and 0 < int(port) < 65536


def normalize(data):
    out = dict(DEFAULTS)
    if isinstance(data, dict):
        out.update({k: data[k] for k in DEFAULTS if k in data})
    out["name"] = honest_name(out["name"])      # 0.4.0.7: „Bot-” mają tylko boty, 0.5.4.1: „[VIP]” daje serwer, 0.5.5.0: nikt nie udaje administratora
    try:
        out["sensitivity"] = round(min(SENS_MAX, max(SENS_MIN, float(out["sensitivity"]))), 2)
    except (TypeError, ValueError, OverflowError):
        out["sensitivity"] = DEFAULTS["sensitivity"]
    out["sens_scale"] = 2
    out["invert_y"] = bool(out["invert_y"])
    out["fullscreen"] = bool(out["fullscreen"])
    try:
        out["fov"] = int(min(FOV_MAX, max(FOV_MIN, round(float(out["fov"])))))
    except (TypeError, ValueError, OverflowError):      # OverflowError: nieskończoność (0.3.0.13)
        out["fov"] = DEFAULTS["fov"]
    if parse_resolution(out["resolution"]) is None:
        out["resolution"] = ""
    out["skip_version"] = str(out["skip_version"])[:24]
    servers = out["servers"] if isinstance(out["servers"], list) else []
    if isinstance(data, dict) and "servers" not in data:
        servers = [data.get("server_address")]          # 0.3.0.17 pamiętała tylko ostatni wpisany adres
    out["servers"] = list(dict.fromkeys(k for k in servers if good_server(k)))[:SAVED_SERVERS]
    for name in ("passwords", "vip_passwords"):
        saved = out[name] if isinstance(out[name], dict) else {}
        saved = {str(k)[:ADDRESS_LIMIT + 6]: clean_password(v) for k, v in saved.items() if isinstance(v, str) and clean_password(v)}
        others = [k for k in saved if k not in out["servers"]]
        out[name] = {k: saved[k] for k in others[-SAVED_PASSWORDS:] + [k for k in out["servers"] if k in saved]}
    return out


def exists():
    return os.path.exists(settings_path())


def load():
    try:
        data = read_json(settings_path())
    except (OSError, ValueError):
        return normalize({})
    return normalize(data)


def save(data):
    """Zapisuje ustawienia. Zwraca, czy się udało."""
    try:
        write_json(settings_path(), normalize(data), indent=2)
        return True
    except OSError as exc:
        print("Nie udało się zapisać ustawień:", exc)
        return False
