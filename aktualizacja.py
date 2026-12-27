"""Aktualizacja gry z GitHuba (0.4.0.0), zawsze za zgodą gracza.

Gra (klasa Updater) przy starcie pobiera w tle mały plik NEWS_FILE z najnowszego wydania. Gdy jest w nim nowsza wersja,
karta wyboru serwera pokazuje okno (okno_aktualizacji.py). Instalator jest pobierany dopiero po kliknięciu „Aktualizuj”.
O tym, co się instaluje, decyduje tylko wydanie na GitHubie, nigdy serwer gry. Wydań oznaczonych „pre-release” GitHub
nie podaje pod adresem „latest”, więc gra ich nie proponuje.

Dla autora:
    python aktualizacja.py --zapisz     tworzy NEWS_FILE dla gotowego instalatora (woła to Buduj_Instalator.bat)
    python aktualizacja.py --sprawdz    po publikacji: pobiera wszystko z GitHuba tak jak gra i mówi, czy wydanie jest dobre
"""
import argparse
import hashlib
import http.client
import json
import os
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request

import settings
from common import GAME_PAGE, GAME_VERSION, PLAYS_WITH, clean_text, parse_json, write_file

NEWS_FILE = "MiskiLL-Aktualizacja.json"          # dołączany do każdego wydania obok instalatora
LATEST = "https://" + GAME_PAGE + "/download/"   # stały adres plików z najnowszego wydania
SAFE = (("https", "github.com"), ("https", ".githubusercontent.com"))     # tylko stąd (kropka: dowolna poddomena)
TIMEOUT = 15                                     # tyle sekund ciszy przerywa pobieranie
NEWS_LIMIT = 256 * 1024                          # najwięcej bajtów NEWS_FILE...
INSTALLER_LIMIT = 1024 ** 3                      # ...i instalatora
BLOCK = 64 * 1024
CHANGE_LENGTH, CHANGES, VERSIONS = 150, 12, 20   # długość opisu zmiany, zmian na wersję i wersji w NEWS_FILE
PARTS = ("Dodano", "Zmieniono", "Naprawiono", "Usunięto")       # te części CHANGELOG.md widzi gracz
INSTALLER = re.compile(r"MiskiLL-Instalator-(\d{1,5}(?:\.\d{1,5}){3})\.exe")
# /SILENT: bez pytań, widać tylko pasek postępu; pola wyboru i folder zostają z poprzedniej instalacji.
# /uruchomgre=1 to nasz parametr (MiskiLL.iss): po instalacji gra włącza się sama.
INSTALLER_OPTIONS = "/SP- /SILENT /NORESTART /uruchomgre=1"


class UpdateError(Exception):
    """Opis błędu dla gracza."""


class NoFile(UpdateError):
    """W najnowszym wydaniu nie ma takiego pliku."""


def numbers(version):
    """„0.4.0.0” -> (0, 4, 0, 0); zły tekst = ()."""
    text = str(version)
    return tuple(map(int, text.split("."))) if re.fullmatch(r"[0-9]{1,5}(\.[0-9]{1,5}){3}", text) else ()


def newer(version, than=GAME_VERSION):
    return numbers(version) > numbers(than)


# --- pobieranie -------------------------------------------------------------
def check_url(url):
    parts = urllib.parse.urlsplit(url)
    host = parts.hostname or ""
    if not any(parts.scheme == scheme and (host == name or name[0] == "." and host.endswith(name)) for scheme, name in SAFE):
        raise UpdateError("Strona z aktualizacją odesłała w nieznane miejsce.")


class SafeRedirects(urllib.request.HTTPRedirectHandler):
    """GitHub odsyła do swojego magazynu plików; gdzie indziej gra nie idzie."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def blocks(name, limit, stop=None):
    """Kolejne kawałki pliku z najnowszego wydania. Każdy błąd = UpdateError."""
    url = LATEST + name
    check_url(url)
    request = urllib.request.Request(url, headers={"User-Agent": "MiskiLL", "Cache-Control": "no-cache"})
    got = 0
    try:
        with urllib.request.build_opener(SafeRedirects).open(request, timeout=TIMEOUT) as answer:
            while block := answer.read(BLOCK):
                got += len(block)
                if got > limit:
                    raise UpdateError("Plik na stronie jest za duży.")
                if stop is not None and stop.is_set():
                    return
                yield block
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise NoFile("Najnowsze wydanie nie ma pliku z aktualizacją.") from None
        raise UpdateError(f"Strona z grą odpowiada błędem {exc.code}.") from None
    except (OSError, http.client.HTTPException, ValueError):       # OSError: także brak sieci i zły certyfikat
        raise UpdateError("Nie udało się połączyć ze stroną gry.") from None


# --- opis wydania ---------------------------------------------------------------
def parse_news(data):
    """Opis wydania z NEWS_FILE, sprawdzony pole po polu. Zły plik = UpdateError."""
    bad = UpdateError("Opis nowej wersji na stronie jest zepsuty.")
    try:
        news = parse_json(data.decode("utf-8"))
    except ValueError:
        raise bad from None
    if not isinstance(news, dict):
        raise bad
    version, size, sha, protocols = (news.get(k) for k in ("wersja", "rozmiar", "sha256", "protokoly"))
    good = isinstance(version, str) and numbers(version) and type(size) is int and 0 < size <= INSTALLER_LIMIT \
        and isinstance(sha, str) and re.fullmatch(r"[0-9a-f]{64}", sha) \
        and isinstance(protocols, list) and 0 < len(protocols) <= 8 and all(type(p) is int for p in protocols)
    if not good:
        raise bad
    changes = []
    for entry in news["zmiany"][:VERSIONS] if isinstance(news.get("zmiany"), list) else ():
        if isinstance(entry, dict) and numbers(entry.get("wersja")) and isinstance(entry.get("lista"), list):
            texts = [clean_text(t, CHANGE_LENGTH) for t in entry["lista"][:CHANGES] if isinstance(t, str)]
            changes.append((entry["wersja"], [t for t in texts if t]))
    return {"version": version, "size": size, "sha256": sha, "protocols": protocols, "changes": changes,
            "file": f"MiskiLL-Instalator-{version}.exe"}


def fetch_news():
    return parse_news(b"".join(blocks(NEWS_FILE, NEWS_LIMIT)))


def changes_since(news, version=GAME_VERSION):
    """Opisy zmian ze wszystkich wersji nowszych od podanej, najnowsze na początku."""
    return [text for v, texts in news["changes"] if newer(v, version) for text in texts]


# --- pobrany instalator -------------------------------------------------------------
def folder():
    return os.path.join(settings.settings_dir(), "aktualizacja")


def file_sha(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def clean_folder():
    """Kasuje instalatory, które już nie są potrzebne, i niedokończone pobrania."""
    try:
        names = os.listdir(folder())
    except OSError:
        return
    for name in names:
        found = INSTALLER.fullmatch(name)
        if name.endswith(".part") or (found and not newer(found[1])):
            try:
                os.remove(os.path.join(folder(), name))
            except OSError:
                pass                             # jeszcze używany – zniknie przy następnym uruchomieniu


def can_install(here):
    """Czy ta kopia gry pochodzi z instalatora (inaczej aktualizuje się ją ręcznie)."""
    return sys.platform == "win32" and bool(getattr(sys, "frozen", False)) and os.path.isfile(os.path.join(here, "unins000.exe"))


def run_installer(path):
    """Uruchamia instalator. O zgodę administratora pyta już Windows. Nie da się uruchomić = OSError."""
    import ctypes
    ctypes.windll.kernel32.SetDllDirectoryW(None)            # instalator nie ma szukać bibliotek w folderze gry
    os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"        # gra włączona przez instalator startuje jak nowa
    os.startfile(path, "open", INSTALLER_OPTIONS, os.path.dirname(path))


class Updater:
    """Sprawdzanie i pobieranie w osobnych wątkach; okno gry tylko czyta pola.

    news: opis nowszej wersji (parse_news) albo None. state: "" (nic się nie dzieje), "download", "ready" (path: sprawdzony
    instalator) albo "failed" (error: opis)."""

    def __init__(self):
        self.news, self.state, self.error, self.path = None, "", "", ""
        self.got = 0                             # pobrane bajty instalatora
        self.checking = False
        self.stop = threading.Event()

    def check(self):
        """Pyta GitHuba o nową wersję. Bez internetu po prostu nic się nie zmienia."""
        if not self.checking and self.state != "download":
            self.checking = True
            threading.Thread(target=self._check, daemon=True).start()

    def _check(self):
        try:
            clean_folder()
            news = fetch_news()
            print(f"Aktualizacja: najnowsze wydanie to {news['version']}", flush=True)
            if newer(news["version"]) and self.state != "download":
                self.news = news
        except UpdateError as exc:
            print("Aktualizacja:", exc, flush=True)
        finally:
            self.checking = False

    def download(self):
        if self.state == "download" or self.news is None:
            return
        self.state, self.error, self.got, self.stop = "download", "", 0, threading.Event()
        threading.Thread(target=self._download, args=(self.news, self.stop), daemon=True).start()

    def cancel(self):
        self.stop.set()
        self.state = ""

    def _download(self, news, stop):
        path = os.path.join(folder(), news["file"])
        part = f"{path}.{os.getpid()}.{id(stop)}.part"       # nowa próba nie wchodzi w drogę przerwanej
        state, error = "ready", ""
        try:
            os.makedirs(folder(), exist_ok=True)
            if not os.path.isfile(path) or file_sha(path) != news["sha256"]:
                with open(part, "wb") as f:
                    for block in blocks(news["file"], news["size"], stop):
                        f.write(block)
                        if not stop.is_set():
                            self.got += len(block)
                if stop.is_set():
                    return
                if os.path.getsize(part) != news["size"] or file_sha(part) != news["sha256"]:
                    raise UpdateError("Pobrany plik jest uszkodzony, więc gra go nie uruchomi. Spróbuj jeszcze raz.")
                os.replace(part, path)
        except NoFile:
            state, error = "failed", "Na stronie nie ma tego instalatora. Spróbuj jeszcze raz za chwilę."
            try:
                fresh = fetch_news()             # może w tej chwili pojawiło się następne wydanie
                if newer(fresh["version"]):
                    self.news = fresh
            except UpdateError:
                pass
        except UpdateError as exc:
            state, error = "failed", str(exc)
        except OSError as exc:
            state, error = "failed", f"Nie udało się zapisać instalatora: {exc.strerror or exc}"
        finally:
            try:
                os.remove(part)
            except OSError:
                pass
            if not stop.is_set():
                self.path, self.error, self.state = path, error, state

    def install(self):
        """Uruchamia pobrany instalator. Zwraca, czy się udało (wtedy gra ma się zamknąć)."""
        try:
            run_installer(self.path)
            return True
        except OSError as exc:
            self.state, self.error = "failed", f"Nie udało się uruchomić instalatora: {exc.strerror or exc}"
            return False


# --- narzędzia autora -----------------------------------------------------------
def plain(text):
    """Pierwsze zdanie punktu z CHANGELOG.md, bez znaczników Markdown."""
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", " ".join(text.split()))
    text = text.replace("**", "").replace("`", "")
    text = re.split(r"(?<=[.!?])\s+(?=[A-ZĄĆĘŁŃÓŚŹŻ„])", text)[0]
    return text if len(text) <= CHANGE_LENGTH else text[:CHANGE_LENGTH - 1].rsplit(" ", 1)[0] + "…"


def changelog(text):
    """[{"wersja", "lista"}] najnowszych wersji z CHANGELOG.md."""
    out = []
    for section in re.split(r"^## ", text, flags=re.M)[1:]:
        head = re.match(r"\[([0-9.]+)\]", section)
        if not head:
            continue
        points = []
        for part in re.split(r"^### ", section, flags=re.M)[1:]:
            title, _, body = part.partition("\n")
            if title.strip() in PARTS:
                points += [plain(p) for p in re.split(r"^- ", body, flags=re.M)[1:]]
        out.append({"wersja": head[1], "lista": points[:CHANGES]})
        if len(out) == VERSIONS:
            break
    return out


def save_news(root):
    """Tworzy NEWS_FILE dla instalatora obecnej wersji leżącego w folderze root."""
    installer = os.path.join(root, f"MiskiLL-Instalator-{GAME_VERSION}.exe")
    with open(os.path.join(root, "CHANGELOG.md"), encoding="utf-8-sig") as f:
        changes = changelog(f.read())
    data = json.dumps({"wersja": GAME_VERSION, "protokoly": list(PLAYS_WITH), "rozmiar": os.path.getsize(installer),
                       "sha256": file_sha(installer), "zmiany": changes}, ensure_ascii=False, indent=1).encode("utf-8")
    parse_news(data)                             # gra musi umieć to przeczytać
    path = os.path.join(root, NEWS_FILE)
    write_file(path, data)
    return path


def check_release():
    """Pobiera najnowsze wydanie tak jak gra; zwraca opis albo rzuca UpdateError."""
    news = fetch_news()
    sha, size = hashlib.sha256(), 0
    for block in blocks(news["file"], INSTALLER_LIMIT):
        sha.update(block)
        size += len(block)
    if size != news["size"] or sha.hexdigest() != news["sha256"]:
        raise UpdateError(f"{news['file']} nie pasuje do {NEWS_FILE}. Dolacz oba pliki z tego samego budowania.")
    return news


def main():
    ap = argparse.ArgumentParser(description="Pliki do samoaktualizacji gry")
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--zapisz", action="store_true", help=f"utworz {NEWS_FILE} dla gotowego instalatora")
    what.add_argument("--sprawdz", action="store_true", help="sprawdz najnowsze wydanie na GitHubie")
    args = ap.parse_args()
    # konsola Windows moze nie znac polskich liter
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(errors="replace")
    try:
        if args.zapisz:
            print("Utworzono", save_news(os.path.dirname(os.path.abspath(__file__))))
        else:
            print("Sprawdzam najnowsze wydanie na GitHubie (pobiera caly instalator)...")
            news = check_release()
            print(f"Wydanie {news['version']} jest dobre: gry zobacza te aktualizacje i pobiora wlasciwy instalator.")
            if numbers(news["version"]) != numbers(GAME_VERSION):
                print(f"UWAGA: w tym folderze jest wersja {GAME_VERSION}, a na GitHubie najnowsza to {news['version']}.")
    except (OSError, UpdateError) as exc:
        print("[BLAD]", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
