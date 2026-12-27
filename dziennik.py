"""Dziennik programu w pliku (0.0.6.41): %APPDATA%\\MiskiLL\\gra.log albo serwer.log (Linux: ~/.config/miski-ll).

Gra w wersji .exe nie ma już okna konsoli (dzieciom wyglądało jak błąd) – wszystko, co wypisuje (print, błędy,
ślady wyjątków), trafia do pliku. Gdy konsola jest (uruchomienie ze źródeł), tekst idzie i tam, i do pliku.

Plik nie rośnie bez końca: gdy przekroczy MAX_BYTES, staje się <nazwa>.1.log (poprzedni .1.log jest kasowany),
a dziennik zaczyna się od nowa – na dysku leży więc najwyżej ok. 2 × MAX_BYTES na program. Liczy się prawdziwy rozmiar
pliku, więc limit działa też wtedy, gdy do tego samego dziennika piszą dwa programy (0.3.0.28).
Tak samo za stary plik, jeśli program tego pilnuje (tidy, 0.3.0.17) – robi to serwer, bo zapisuje adresy IP graczy.
"""
import faulthandler
import os
import re
import sys
import threading
import time
import traceback

MAX_BYTES = 1024 * 1024        # 1 MB na plik (+ jeden starszy plik .1.log)
DAY = 24 * 3600
_log = None                    # _LogFile tego programu (setup)


def _older_path(path):
    return os.path.splitext(path)[0] + ".1.log"


def _started(path):
    """Kiedy zaczyna się ten dziennik: data z jego pierwszej linii „===== …” (time.time()) albo None."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            found = re.search(r"^===== (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)", f.read(4096), re.M)
        return time.mktime(time.strptime(found.group(1), "%Y-%m-%d %H:%M:%S")) if found else None
    except (OSError, ValueError, OverflowError):
        return None


class _LogFile:
    """Plik dziennika wspólny dla stdout i stderr, z obcinaniem rozmiaru (bezpieczny dla wątków)."""

    def __init__(self, path, max_bytes):
        self.path, self.max_bytes = path, max_bytes
        self.lock = threading.Lock()
        self.file = None
        self.size = 0
        self._open()

    def _open(self):
        try:
            self.file = open(self.path, "a", encoding="utf-8", errors="replace")
            self.size = self.file.tell()
        except OSError:
            self.file = None
            return
        # 0.3.0.14: awaria silnika 3D albo sterownika karty zabija program bez wyjątku Pythona – ten moduł zdąży zapisać,
        # w którym miejscu programu to się stało („Fatal Python error”, na Windows „Windows fatal exception”)
        faulthandler.enable(self.file)

    def _rotate(self):
        """Za duży plik: zostaje jako .1.log (starszy .1.log znika), piszemy do nowego."""
        old = _older_path(self.path)
        try:                           # drugi program piszący do tego dziennika mógł już go zamienić – wtedy tylko otwieramy nowy
            moved = not os.path.samestat(os.fstat(self.file.fileno()), os.stat(self.path))
        except OSError:
            moved = False
        faulthandler.disable()         # pisze wprost do pliku, który zaraz zamkniemy; _open włączy go od nowa
        try:
            self.file.close()
        except OSError:
            pass
        try:
            if not moved:
                os.replace(self.path, old)
        except OSError:                # np. plik otwarty przez drugą kopię programu – wtedy po prostu od nowa
            try:
                open(self.path, "w", encoding="utf-8").close()
            except OSError:
                pass
        self._open()

    def write(self, text):
        with self.lock:
            if self.file is None:
                return
            try:
                self.file.write(text)
                self.size += len(text.encode("utf-8", "replace"))
                if text.endswith("\n"):
                    self.file.flush()
                    self.size = os.fstat(self.file.fileno()).st_size
                if self.size > self.max_bytes:
                    self._rotate()
            except (OSError, ValueError):
                pass

    def tidy(self, days):
        """Plik zaczęty ponad `days` dni temu staje się .1.log, a .1.log nietknięty od tylu dni znika."""
        limit = time.time() - days * DAY
        old = _older_path(self.path)
        with self.lock:
            try:
                if os.path.getmtime(old) < limit:
                    os.remove(old)
            except OSError:
                pass
            started = _started(self.path)
            if self.file is None or started is None or started > limit:
                return
            self._rotate()
            if self.file is not None:
                header = f"===== {time.strftime('%Y-%m-%d %H:%M:%S')} ciąg dalszy\n"
                self.file.write(header)
                self.file.flush()
                self.size += len(header.encode("utf-8"))

    def flush(self):
        with self.lock:
            if self.file is not None:
                try:
                    self.file.flush()
                except (OSError, ValueError):
                    pass


class _Stream:
    """sys.stdout / sys.stderr: tekst do konsoli (jeśli jest) i do wspólnego pliku dziennika."""

    def __init__(self, log, console):
        self.log, self.console = log, console

    def write(self, text):
        if self.console is not None:
            try:
                self.console.write(text)
            except (OSError, ValueError, UnicodeError):
                pass
        if text:
            self.log.write(text)
        return len(text)

    def flush(self):
        if self.console is not None:
            try:
                self.console.flush()
            except (OSError, ValueError):
                pass
        self.log.flush()

    def isatty(self):
        return False

    @property
    def encoding(self):
        return "utf-8"


class ErrorSeries:
    """Błędy, po których program działa dalej (0.3.0.12): pełny ślad trafia do dziennika, ale z serii błędów (np. ten
    sam w każdej klatce) tylko pierwsze LOGGED w ciągu window sekund – inaczej zapełniłyby cały plik."""
    LOGGED = 3

    def __init__(self, window=10.0):
        self.window = window
        self.times = []

    def __len__(self):
        return len(self.times)

    def add(self):
        """Wołać w bloku except. Zwraca, ile błędów było w ostatnich window sekundach (razem z tym)."""
        now = time.monotonic()
        self.times = [t for t in self.times if now - t < self.window] + [now]
        if len(self.times) <= self.LOGGED:
            print(traceback.format_exc(), file=sys.stderr, flush=True)
        return len(self.times)

    def clear(self):
        self.times = []


def log_path(name):
    import settings
    return os.path.join(settings.settings_dir(), f"{name}.log")


def tidy(days):
    """Dziennik nie starszy niż ok. 2 × days dni (plik i jego .1.log). Wołać co jakiś czas; bez setup() nic nie robi."""
    if _log is not None:
        _log.tidy(days)


def setup(name, header="", max_bytes=MAX_BYTES):
    """Kieruje sys.stdout i sys.stderr do dziennika `name`.log (też gdy konsoli nie ma – .exe bez konsoli).
    Zwraca ścieżkę pliku albo None, gdy pliku nie da się otworzyć (wtedy wszystko zostaje jak było)."""
    global _log
    path = log_path(name)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path) and os.path.getsize(path) > max_bytes:
            os.replace(path, os.path.splitext(path)[0] + ".1.log")
    except OSError:
        pass
    log = _LogFile(path, max_bytes)
    if log.file is None:
        return None
    _log = log
    sys.stdout, sys.stderr = _Stream(log, sys.stdout), _Stream(log, sys.stderr)
    log.write(f"\n===== {time.strftime('%Y-%m-%d %H:%M:%S')} {header}\n")
    return path
