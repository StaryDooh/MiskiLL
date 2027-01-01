"""Plik ustawień serwera serwer.cfg (0.1.2.0) – zwykły tekst do ręcznej edycji, w stylu server.cfg z dawnych strzelanek.

    // komentarz
    boty "6"

Plik: Windows – %APPDATA%\\MiskiLL\\serwer.cfg, Linux – ~/.config/miski-ll/serwer.cfg, albo dowolny inny (--cfg ŚCIEŻKA).
Serwer czyta go przy starcie, a okno serwera także przy [Restart]. To jedyne miejsce z ustawieniami: stary
serwer.json jest raz przenoszony do serwer.cfg i dostaje nazwę serwer-stary.json.

Zapis zmienia tylko wartości, które naprawdę się zmieniły – komentarze, kolejność i reszta pliku zostają takie,
jakie zostawił właściciel. Błędna wartość nie zatrzymuje serwera: dostaje wartość domyślną (liczba spoza zakresu –
najbliższą dozwoloną), a do dziennika trafia ostrzeżenie z numerem linii.
"""
import difflib
import ipaddress
import os
import re
import secrets
import string
import sys

import settings
from ai import LEVEL_MAX, LEVEL_MIN
from common import BOMB_FUSE, BOTS_ALONE, CAPTURE_LIMIT, CHAT_BURST, CHAT_WINDOW, DISCOVERY_PORT, FRAG_LIMIT, GAME_PORT, IDLE_TIMEOUT, JOIN_LIMIT, MAX_PER_ADDRESS, MAX_PLAYERS, MODE_BOMB, MODE_CTF, MODE_DM, MODE_TDM, ROUNDS_LIMIT, TEAM_FRAG_LIMIT, read_json, write_file

FILE_NAME = "serwer.cfg"
FRAG_LIMIT_MAX = 50                          # najwięcej fragów do wygranej, jakie da się ustawić
TEAM_FRAG_LIMIT_MAX = 100                    # ...i fragów całej drużyny (walka drużynowa)
BOMB_FUSE_MIN, BOMB_FUSE_MAX = 15, 180       # podkładanie bomby: ile sekund od podłożenia do wybuchu
BOTS_ALONE_MIN, BOTS_ALONE_MAX = 5, 120      # podkładanie bomby: ile sekund boty grają bez ludzi
ROUNDS_LIMIT_MAX = 20                        # ...i wygranych krótkich rund (podkładanie bomby)
JOIN_LIMIT_MAX = 20                          # 0.5.0.4: limit_wejsc
CHAT_LIMIT_MAX = 20                          # ...i limit_wiadomosci
TEAMS_AUTO, TEAMS_CHOICE = "auto", "wybor"   # 0.1.1.0: kto dobiera drużyny
ADMIN_PASSWORD_MIN = 12                      # 0.3.0.21: krótszego hasła administratora serwer nie przyjmuje
VIP_PASSWORD_MIN = 8                          # 0.5.4.0: krótsze hasło VIP nie działa
FIRST_MAP = "lesna_polana_32_21.json"        # pierwsze uruchomienie: mała, prosta mapa


def clean_address(text):
    """(adres, opis błędu albo None). Pomyłka nie może otworzyć serwera na internet, więc zły adres = tylko ten komputer."""
    try:
        return (str(ipaddress.IPv4Address(text)) if text else ""), None
    except ValueError:
        return "127.0.0.1", "to nie jest adres IPv4; przyjmuję 127.0.0.1, czyli tylko gry z tego komputera"


def random_name():
    """Nazwa serwera, któremu nikt jej nie nadał: 8 przypadkowych dużych i małych liter."""
    return "".join(secrets.choice(string.ascii_letters) for _ in range(8))


class Setting:
    """Jedno ustawienie: nazwa, wartość domyślna, opis (komentarz w pliku) i dozwolone wartości:
    zakres (low, high) dla liczb (z off_zero także 0 = wyłączone), lista choices dla słów, bool = tak/nie, inaczej dowolny tekst."""

    def __init__(self, name, default, about, low=None, high=None, choices=None, off_zero=False, clean=None, forbidden=None, optional=False):
        self.name, self.default, self.about = name, default, about
        self.low, self.high, self.choices, self.off_zero = low, high, choices, off_zero
        self.forbidden = forbidden   # liczba z zakresu, której nie wolno użyć
        self.optional = optional     # nie dopisuje się samo do pliku (serwer z oknem go nie ma), wpisuje je package_setup
        self.clean = clean       # dla tekstu: funkcja tekst -> (wartość, opis błędu albo None)

    def clamp(self, number):
        """Najbliższa dozwolona liczba."""
        return 0 if self.off_zero and number <= 0 else max(self.low, min(self.high, number))

    def parse(self, text):
        """(wartość, opis błędu albo None)."""
        if isinstance(self.default, bool):
            word = text.casefold()
            if word in ("tak", "1", "true", "yes", "on"):
                return True, None
            if word in ("nie", "0", "false", "no", "off"):
                return False, None
            return self.default, f"może być tylko „tak” albo „nie”; przyjmuję „{self.to_text(self.default)}”"
        if self.low is not None:
            allowed = f"od {self.low} do {self.high}" + (" albo 0" if self.off_zero else "")
            if not re.fullmatch(r"[+-]?[0-9]{1,9}", text):
                return self.default, f"to musi być liczba {allowed}; przyjmuję {self.default}"
            if int(text) == self.forbidden:
                return self.default, f"tej liczby nie można użyć; przyjmuję {self.default}"
            value = self.clamp(int(text))
            if value != int(text):
                return value, f"dozwolone są liczby {allowed}; przyjmuję {value}"
            return value, None
        if self.choices:
            word = text.casefold().replace("ó", "o")
            if word in self.choices:
                return word, None
            allowed = " albo ".join(f"„{c}”" for c in self.choices)
            return self.default, f"może być tylko {allowed}; przyjmuję „{self.default}”"
        return self.clean(text) if self.clean else (text, None)

    def valid(self, value):
        """Czy wartość ze starego serwer.json (już z typem) nadaje się do przeniesienia."""
        if type(value) is not type(self.default):
            return False
        if self.low is not None:
            return self.clamp(value) == value != self.forbidden
        return not self.choices or value in self.choices

    @staticmethod
    def to_text(value):
        return ("tak" if value else "nie") if isinstance(value, bool) else str(value)

    def line(self, value):
        return f"{self.name} {quoted(self.to_text(value))}"


SETTINGS = [
    Setting("nazwa", "", [f"Nazwa serwera, którą gracze widzą na liście serwerów (najwyżej {settings.SERVER_NAME_LIMIT} znaki, bez cudzysłowu i znaków < >).",
                          "Puste = serwer przy starcie wylosuje nazwę z 8 liter i wpisze ją tutaj."],
            clean=lambda text: (settings.clean_server_name(text), None)),
    Setting("port", GAME_PORT, [f"Port UDP, na którym działa serwer: 1–65535, zwykle {GAME_PORT} (nie {DISCOVERY_PORT} – tam gra szuka serwerów w sieci domowej).",
                                "Na serwerze z zaporą trzeba ten port otworzyć dla UDP."], 1, 65535, forbidden=DISCOVERY_PORT),
    Setting("adres", "", ["Na którym adresie IP tego komputera serwer przyjmuje graczy: puste = na każdym,",
                          "127.0.0.1 = tylko gry z tego komputera (z sieci i z internetu nikt nie wejdzie)."], clean=clean_address),
    Setting("rozglaszaj", True, ["Czy serwer co sekundę ogłasza się w sieci lokalnej, żeby gry w domu znalazły go same: tak albo nie.",
                                 "Na serwerze w internecie (VPS) wpisz nie: gracze i tak łączą się po adresie."]),
    Setting("lista_internet", False, ["Czy pokazywać serwer na wspólnej liście, którą gry mają w zakładce „Internet”: tak albo nie. Serwer z hasłem też może na niej być.",
                                      "Wpisując tak, zgadzasz się, że adres IP i port serwera trafiają do usługi Cloudflare i widzi je każdy.",
                                      "Działa tylko w serwerze bez okna, otwartym na internet (adres inny niż 127.0.0.1). Po wyłączeniu serwer znika z listy w 15 minut."],
            optional=True),
    Setting("haslo", "", [f"Hasło do serwera (najwyżej {settings.PASSWORD_LIMIT} znaków, bez cudzysłowu); puste = serwer bez hasła.",
                          "Gra zapyta o nie przy wejściu. Nie używaj tu hasła, które masz gdzieś indziej."],
            clean=lambda text: (settings.clean_password(text), None)),
    Setting("haslo_vip", "", [f"Hasło VIP ({VIP_PASSWORD_MIN}–{settings.PASSWORD_LIMIT} znaków, bez cudzysłowu, inne niż haslo); puste = bez VIP-ów.",
                              "Kto je zna, wejdzie także na pełny serwer: wylatuje wtedy losowy gracz, który nie jest VIP-em. VIP-a nie dotyczy limit_z_adresu.",
                              "Podaj je tylko znajomym. Gra zapamiętuje je po pierwszym wpisaniu."],
            clean=lambda text: (settings.clean_password(text), None)),
    Setting("limit_graczy", MAX_PLAYERS, ["Ilu ludzi może grać naraz (1–32); boty się nie liczą"], 1, 32),
    Setting("limit_z_adresu", MAX_PER_ADDRESS, ["Ilu ludzi może grać naraz z jednego adresu IP (1–32). W internecie cały dom ma zwykle jeden adres,",
                                                "a w sieci domowej każdy komputer ma własny."], 1, 32),
    Setting("limit_wejsc", JOIN_LIMIT, ["Ile razy na minutę można wchodzić do gry z jednego adresu IP, w przeliczeniu na jedno miejsce z limit_z_adresu",
                                        f"(1–{JOIN_LIMIT_MAX}, 0 = bez limitu). Przy 1 i limit_z_adresu 4: 8 wejść od razu, a potem 4 na minutę;",
                                        "przy 1 i limit_z_adresu 20: 40 od razu, a potem 20 na minutę. Powrót po zerwanym połączeniu się nie liczy."],
            1, JOIN_LIMIT_MAX, off_zero=True),
    Setting("czat", True, ["Czy gracze mogą pisać do siebie wiadomości w czasie gry (klawisz T): tak albo nie.",
                           "Jednego gracza wycisza komenda mute, bez wyłączania wiadomości wszystkim."]),
    Setting("limit_wiadomosci", CHAT_BURST, [f"Ile wiadomości jeden gracz może wysłać w ciągu {CHAT_WINDOW:.0f} sekund (1–{CHAT_LIMIT_MAX}).",
                                             "Wyjście z gry i ponowne wejście nie zeruje tego limitu."], 1, CHAT_LIMIT_MAX),
    Setting("mapa", FIRST_MAP, ["Mapa na start: nazwa pliku z folderu „mapy” obok serwera.",
                                "Mapa z folderu Dokumenty/MiskiLL/mapy: moje/plik.json, pobrana z innego serwera: pobrane/plik.json",
                                "Można też podać pełną ścieżkę do pliku."]),
    Setting("mapy_losowane", "", ["Mapy, z których losuje głosowanie po rundzie: nazwy plików (jak wyżej) po przecinku; puste = wszystkie.",
                                  "Np. domki_64_64.json, moje/plik.json. W głosowaniu na tryb są tylko tryby, które ma choć jedna z tych map."]),
    Setting("tryb", MODE_CTF, ["Tryb gry: ctf = flagi (dwie drużyny), tdm = walka drużynowa (dwie drużyny, bez flag),",
                               "dm = każdy na każdego, bomb = podkładanie bomby przy ulach (krótkie rundy bez odradzania)"], choices=(MODE_CTF, MODE_TDM, MODE_DM, MODE_BOMB)),
    Setting("limit", CAPTURE_LIMIT, ["Tryb flag: ile przechwyceń wygrywa rundę (1–20)"], 1, 20),
    Setting("fragi", FRAG_LIMIT, [f"Każdy na każdego: ile fragów wygrywa rundę (1–{FRAG_LIMIT_MAX})"], 1, FRAG_LIMIT_MAX),
    Setting("fragi_druzyn", TEAM_FRAG_LIMIT, [f"Walka drużynowa: ile fragów całej drużyny wygrywa rundę (1–{TEAM_FRAG_LIMIT_MAX})"],
            1, TEAM_FRAG_LIMIT_MAX),
    Setting("rundy", ROUNDS_LIMIT, [f"Podkładanie bomby: ile wygranych rund daje wygrany mecz (1–{ROUNDS_LIMIT_MAX})"],
            1, ROUNDS_LIMIT_MAX),
    Setting("wybuch", int(BOMB_FUSE), [f"Podkładanie bomby: po ilu sekundach od podłożenia wybucha bomba ({BOMB_FUSE_MIN}–{BOMB_FUSE_MAX})"],
            BOMB_FUSE_MIN, BOMB_FUSE_MAX),
    Setting("boty_same", BOTS_ALONE, ["Podkładanie bomby: po ilu sekundach od odpadnięcia z rundy ostatniego człowieka odpadają też",
                                      f"wszystkie boty i runda się kończy ({BOTS_ALONE_MIN}–{BOTS_ALONE_MAX})"], BOTS_ALONE_MIN, BOTS_ALONE_MAX),
    Setting("druzyny", TEAMS_AUTO, ["Czy drużyny wybierają użytkownicy (tryby poza dm): wybor = tak, auto = nie, dobiera je serwer. Drużyny są zawsze równe (+/-1 miś)."],
            choices=(TEAMS_AUTO, TEAMS_CHOICE)),
    Setting("wyrownywanie", 0, ["Autobalans: co ile meczów wyrównać skuteczność drużyn (5–20, 0 = bez autobalansu).",
                                "Skuteczność to fragi, zgony i flagi z ostatnich meczów (plik statystyki.json obok tego pliku).",
                                "Liczą się ludzie i boty. Działa także wtedy, gdy drużyny wybierają użytkownicy."],
            5, 20, off_zero=True),
    Setting("boty", 6, ["Miejsca dla botów (0–16); każdy człowiek zajmuje miejsce jednego bota, 0 = bez botów"], 0, 16),
    Setting("poziom", 30, [f"Poziom botów, czyli ile strzałów na 100 trafiają ({LEVEL_MIN}–{LEVEL_MAX})"], LEVEL_MIN, LEVEL_MAX),
    Setting("przedrostek", True, ["Przedrostek „Bot-” przed imionami botów: tak = „Bot-Gumiś”, nie = „Gumiś”"]),
    Setting("bezczynnosc", IDLE_TIMEOUT, ["Po ilu sekundach bez ruchu gracz wylatuje z gry (0 = nigdy)"], 0, 3600),
    Setting("admin_login", "", ["Zdalne zarządzanie serwerem bez okna (np. na VPS): login administratora; puste = wyłączone.",
                                "Łączy się z nim okno serwera na innym komputerze: przycisk „Serwer w internecie”.",
                                "Działa na porcie TCP o tym samym numerze co port gry; trzeba go otworzyć w zaporze."],
            clean=lambda text: (settings.clean_password(text), None)),
    Setting("admin_haslo", "", [f"Hasło administratora ({ADMIN_PASSWORD_MIN}–{settings.PASSWORD_LIMIT} znaków, bez cudzysłowu). Musi być inne niż hasło do gry",
                                "i trudne do zgadnięcia: kto je zna, może zmienić ustawienia i mapy. Nie podawaj go graczom."],
            clean=lambda text: (settings.clean_password(text), None)),
]
BY_NAME = {s.name: s for s in SETTINGS}
# 0.5.2.5: opisy w pliku użytkownika, które mówiłyby nieprawdę; przy starcie serwera zamieniają się na nowe (linia za linię)
OLD_ABOUT = dict(zip(("Przydział do drużyn (we wszystkich trybach poza dm): auto = dobiera serwer, wybor = wybierają gracze",
                      "Co ile meczów podzielić graczy na drużyny o podobnej skuteczności (5–20, 0 = nigdy).",
                      "Gdy włączone, drużyny zawsze dobiera serwer – gracze ich nie wybierają ani nie zmieniają."),
                     (*BY_NAME["druzyny"].about, BY_NAME["wyrownywanie"].about[0], BY_NAME["wyrownywanie"].about[2])))
DEFAULTS = {s.name: s.default for s in SETTINGS}

HEADER = """\
// Miśki LL – ustawienia serwera
//
// Ten plik można zmieniać w Notatniku albo dowolnym innym edytorze tekstu.
// W każdej linii jest jedno ustawienie: nazwa "wartość". Linie zaczynające się od // to komentarze.
// Zmiany działają po ponownym uruchomieniu serwera (w oknie serwera wystarczy [Restart]).
// Ustawienie domyślne wraca, gdy skasujesz jego linię.
// Gdy skasujesz ten plik, serwer utworzy nowy z ustawieniami początkowymi.
"""

def vip_problem(vip_password, password):
    """Dlaczego hasło VIP nie może działać; "" = może albo go nie ma."""
    if not vip_password:
        return ""
    if len(vip_password) < VIP_PASSWORD_MIN:
        return f"haslo_vip jest za krótkie (najmniej {VIP_PASSWORD_MIN} znaków)"
    return "haslo_vip jest takie samo jak haslo, więc VIP-em byłby każdy" if vip_password == password else ""


# nazwa, potem wartość w cudzysłowie albo bez, potem ewentualny komentarz
_LINE = re.compile(r'^(\s*)([^\s"=]+)(\s*=\s*|\s+|(?="))(?:"([^"]*)"|(.*?))(\s*(?:(?<=[\s"])(?://|#|;).*)?)$')


def quoted(text):
    return text if '"' in text else f'"{text}"'


def parse_line(line):
    """Dopasowanie linii z ustawieniem albo None (pusta linia, komentarz, sama nazwa)."""
    if not line.strip() or line.lstrip().startswith(("//", "#", ";")):
        return None
    return _LINE.match(line)


def default_path():
    return os.path.join(settings.settings_dir(), FILE_NAME)


class ServerConfig:
    """Plik serwer.cfg: load() czyta ustawienia, save() zapisuje tylko zmienione wartości."""

    def __init__(self, path=None):
        self.is_default = path is None
        self.path = os.path.abspath(os.path.expanduser(path)) if path else default_path()
        self.warnings = []       # ostrzeżenia z ostatniego czytania (do dziennika)
        self.values = dict(DEFAULTS)   # ostatnio przeczytane ustawienia
        self.created = False     # plik powstał przy tym starcie z ustawień początkowych (nie z serwer.json)

    # --- czytanie ---------------------------------------------------------
    def _read(self):
        """(linie bez końców, kodowanie, znak końca linii). Notatnik mógł dodać BOM albo zapisać w cp1250."""
        with open(self.path, "rb") as f:
            raw = f.read()
        encodings = ["utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8", "cp1250", "latin-1"]
        if raw.startswith((b"\xff\xfe", b"\xfe\xff")):          # Notatnik: „Unicode” (UTF-16)
            encodings.insert(0, "utf-16")
        for encoding in encodings:
            try:
                text = raw.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        eol = "\r\n" if "\r\n" in text else "\n"
        return text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), encoding, eol

    def _parse(self, lines):
        """{nazwa: (wartość, numer linii od 0)}; gdy nazwa się powtarza, liczy się ostatnia."""
        found = {}
        for i, line in enumerate(lines):
            if not line.strip() or line.lstrip().startswith(("//", "#", ";")):
                continue
            m = parse_line(line)
            name = m.group(2).casefold() if m else line.split()[0].casefold()
            setting = BY_NAME.get(name)
            if setting is None:
                near = difflib.get_close_matches(name, BY_NAME, 1)
                self._warn(i, f"nie ma ustawienia „{name}”" + (f" (może „{near[0]}”?)" if near else "") + " – pomijam")
                continue
            text = "" if m is None else (m.group(4) if m.group(4) is not None else m.group(5)).strip()
            if text.startswith('"') and text.count('"') == 1:      # zapomniany drugi cudzysłów
                text = text[1:].strip()
            value, error = setting.parse(text)
            if error:
                self._warn(i, f"{name} „{text}” – {error}")
            if name in found:
                self._warn(i, f"„{name}” jest już w linii {found[name][1] + 1} – liczy się ta późniejsza")
            found[name] = (value, i)
        return found

    def _warn(self, i, text):
        self.warnings.append(f"{os.path.basename(self.path)}, linia {i + 1}: {text}")

    def read(self):
        """Ustawienia z pliku; brakujące – domyślne. Rzuca OSError, gdy pliku nie da się przeczytać."""
        return self._values(self._read()[0])

    def _values(self, lines):
        self.warnings = []
        found = self._parse(lines)
        self.values = {s.name: found[s.name][0] if s.name in found else s.default for s in SETTINGS}
        return dict(self.values)

    def load(self):
        """Start serwera: czyta plik, a gdy go nie ma – tworzy (z serwer.json starszej wersji albo początkowy).
        Ustawienia, których w pliku brakuje (np. nowe w tej wersji), dopisuje na końcu. Serwer bez nazwy dostaje losową;
        jest zapisana w pliku, więc po restarcie zostaje ta sama."""
        self.warnings, self.created = [], False
        if not os.path.exists(self.path):
            old = self._old_json() if self.is_default else None
            values = {**DEFAULTS, **(old or {}), "nazwa": random_name()}
            self.values = dict(values)
            self.created = old is None
            if self._write(self.template(values)) and old is not None:
                self._retire_json()
            return values
        try:
            values = self.read()
        except OSError as exc:
            self.warnings.append(f"Nie da się przeczytać {self.path} ({exc}) – gram z ustawieniami początkowymi.")
            return {**DEFAULTS, "nazwa": random_name()}
        if not values["nazwa"]:
            values["nazwa"] = self.values["nazwa"] = random_name()
        self.save({"nazwa": values["nazwa"]}, add_missing=True)
        return values

    # --- zapis --------------------------------------------------------------
    @staticmethod
    def _block(setting, value):
        return ["", *("// " + line for line in setting.about), setting.line(value)]

    def template(self, values, everything=False):
        """Cały plik z opisami; everything: także ustawienia optional (plik dla serwera na VPS)."""
        lines = HEADER.rstrip("\n").split("\n")
        for s in SETTINGS:
            if everything or not s.optional or values[s.name] != s.default:
                lines += self._block(s, values[s.name])
        return "\n".join(lines) + "\n"

    def closed_at_first(self):
        """Paczki z samym serwerem (0.3.0.17): dopóki w pliku nie ma ustawienia „adres”, serwer przyjmuje tylko gry z tego
        komputera. Otwarcie na internet to decyzja właściciela, a nie skutek instalacji albo aktualizacji.
        Tak samo „rozglaszaj” (0.3.0.28): paczki są na VPS, więc dopóki go w pliku nie ma, serwer się nie ogłasza."""
        chosen = self._parse(self._read()[0]) if os.path.exists(self.path) else {}
        self.load()
        first = {name: value for name, value in (("adres", "127.0.0.1"), ("rozglaszaj", False)) if name not in chosen}
        if first:
            self.save(first)
        return self

    def save(self, changes, add_missing=False):
        """Wpisuje do pliku zmienione wartości ({nazwa: wartość}); reszta pliku zostaje bez zmian. True = zapisane."""
        if not os.path.exists(self.path):
            return self._write(self.template({**self.values, **changes}))   # ktoś skasował plik w trakcie gry
        kept, self.warnings = self.warnings, []      # ostrzeżenia z tego czytania już były przy load()/read()
        try:
            lines, encoding, eol = self._read()
            before = list(lines)
            self._change(lines, changes, add_missing)
        except OSError as exc:
            print("Nie udało się zapisać ustawień serwera:", exc)
            return False
        finally:
            self.warnings = kept
        if lines == before:
            return True
        return self._write("\n".join(lines), encoding, eol)

    def _change(self, lines, changes, add_missing=False):
        """Wpisuje zmienione wartości do listy linii pliku; pozostałych linii nie rusza."""
        if add_missing:
            lines[:] = ["// " + OLD_ABOUT[line[3:]] if line[:3] == "// " and line[3:] in OLD_ABOUT else line for line in lines]
        found = self._parse(lines)
        for s in SETTINGS:
            if s.name in found:
                value, i = found[s.name]
                if s.name in changes and changes[s.name] != value:
                    m = parse_line(lines[i])
                    if m is None:                           # sama nazwa bez wartości
                        lines[i] = s.line(changes[s.name])
                    else:
                        gap = m.group(3) or " "
                        lines[i] = m.group(1) + m.group(2) + gap + quoted(s.to_text(changes[s.name])) + m.group(6)
            elif s.name in changes or (add_missing and not s.optional):
                while lines and not lines[-1].strip():
                    lines.pop()
                lines += self._block(s, changes.get(s.name, s.default)) + [""]

    def _write(self, text, encoding="utf-8", eol=os.linesep):
        """Zapis w kodowaniu i z końcami linii, jakie miał plik."""
        text = text.replace("\n", eol)
        try:
            data = text.encode(encoding)
        except UnicodeEncodeError:
            data = text.encode("utf-8")
        try:
            write_file(self.path, data)
            return True
        except OSError as exc:
            print("Nie udało się zapisać ustawień serwera:", exc)
            return False

    # --- sam tekst, bez pliku (konfigurator w oknie „Serwer w internecie”, 0.3.0.22) ---
    @classmethod
    def parse_text(cls, text):
        """(ustawienia, nazwy ustawień, które są w tekście, ostrzeżenia)."""
        config, lines = cls(FILE_NAME), text.split("\n")
        present = set(config._parse(lines))
        return config._values(lines), present, config.warnings

    @classmethod
    def change_text(cls, text, changes):
        """Tekst z wpisanymi zmianami; pusty zamienia się w cały plik z opisami."""
        config = cls(FILE_NAME)
        if not text.strip():
            return config.template({**DEFAULTS, **changes}, everything=True)
        lines = text.split("\n")
        config._change(lines, changes)
        return "\n".join(lines)

    # --- serwer.json (do 0.1.1.0) ---------------------------------------------
    @staticmethod
    def _json_path():
        return os.path.join(settings.settings_dir(), "serwer.json")

    def _old_json(self):
        """Dobre wartości ze starego serwer.json albo None, gdy go nie ma (lub jest zepsuty)."""
        try:
            data = read_json(self._json_path())
        except (OSError, ValueError):
            return None
        if not isinstance(data, dict):
            return None
        return {s.name: data[s.name] for s in SETTINGS if s.name in data and s.valid(data[s.name])}

    def _retire_json(self):
        try:
            os.replace(self._json_path(), os.path.join(settings.settings_dir(), "serwer-stary.json"))
        except OSError:
            pass                                             # zostaje, ale nikt go już nie czyta


# --- instalacja paczki z serwerem (0.5.3.0) -----------------------------------
LIST_QUESTION = """
LISTA SERWERÓW W INTERNECIE
Gry Miśki LL pokazują w zakładce „Internet” wspólną listę serwerów. Ten serwer może na niej być, także z hasłem.
Zgadzasz się wtedy, że jego adres IP i port trafiają do usługi Cloudflare i widzi je każdy gracz.
Dopóki serwer jest zamknięty (adres "127.0.0.1"), niczego nie wysyła.
Możesz to w każdej chwili wyłączyć: lista_internet "nie" w pliku serwer.cfg i ponowny start serwera."""


def package_setup(path):
    """Wołają to instalatory paczek, zanim serwer wystartuje: serwer jest na początku zamknięty (closed_at_first), a na wspólnej liście
    domyślnie widoczny. Dopóki w pliku nie ma lista_internet (nowy serwer albo aktualizacja ze starszej wersji), administrator dostaje
    pytanie; Enter = tak. Gdy nikt nie siedzi przy klawiaturze, zostaje „tak” i widoczna informacja."""
    config = ServerConfig(path)
    known = os.path.exists(config.path) and "lista_internet" in config._parse(config._read()[0])
    config.closed_at_first()
    if known:
        return
    print(LIST_QUESTION, flush=True)
    listed = True
    while sys.stdin is not None and sys.stdin.isatty():
        try:
            word = input("Pokazywać ten serwer na liście? [T/n]: ").strip().casefold()
        except EOFError:
            break
        if word in ("", "t", "tak", "y", "yes", "n", "nie", "no"):
            listed = word not in ("n", "nie", "no")
            break
    config.save({"lista_internet": listed})
    print(f"Zapisano w serwer.cfg: lista_internet \"{Setting.to_text(listed)}\"\n", flush=True)
