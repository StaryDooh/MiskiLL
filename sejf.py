"""Hasło administratora zapamiętane na tym komputerze: okno „Serwer w internecie” (0.3.0.23) i konsola w grze (0.5.0.5).

Windows: szyfruje je sam system (DPAPI) kluczem konta, więc odczyta je tylko to samo konto Windows na tym samym komputerze; skopiowany plik
jest bezużyteczny. Linux nie ma takiej funkcji bez dodatkowych bibliotek: hasło jest zapisane zwykłym tekstem, a plik czyta tylko właściciel.
"""
import base64
import os
import sys

import settings
from common import read_json, write_json

CONSOLE_FILE = "konsola_administratora.json"      # 0.5.0.5: {"adres:port": {"login": …, "haslo": lock()}}


def _dpapi(data, protect):
    """Szyfruje (protect) albo odszyfrowuje bajty na koncie, na którym działa program. Niepowodzenie = OSError."""
    import ctypes
    from ctypes import wintypes

    class Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.c_void_p)]

    crypt32 = ctypes.WinDLL("crypt32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    work = crypt32.CryptProtectData if protect else crypt32.CryptUnprotectData
    # opis, dodatkowy sekret, zarezerwowane i okno pytania – niepotrzebne
    work.argtypes = [ctypes.POINTER(Blob), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(Blob)]
    work.restype = wintypes.BOOL
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    buffer = ctypes.create_string_buffer(data, len(data))
    source, target = Blob(len(data), ctypes.cast(buffer, ctypes.c_void_p)), Blob()
    if not work(ctypes.byref(source), None, None, None, None, 1, ctypes.byref(target)):      # 1 = bez żadnych okienek
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return ctypes.string_at(target.data, target.size)
    finally:
        kernel32.LocalFree(target.data)


def lock(password):
    """Hasło w postaci do zapisania w pliku (słownik). Niepowodzenie = OSError."""
    data = password.encode("utf-8")
    if sys.platform == "win32":
        return {"windows": base64.b64encode(_dpapi(data, True)).decode("ascii")}
    return {"tekst": password}


def unlock(saved):
    """Hasło z lock() albo "", gdy go nie ma lub nie da się odczytać (inne konto, inny komputer, zepsuty plik)."""
    if not isinstance(saved, dict):
        return ""
    try:
        if sys.platform == "win32":
            return _dpapi(base64.b64decode(saved["windows"]), False).decode("utf-8")
        return str(saved["tekst"])
    except (OSError, KeyError, ValueError, TypeError):
        return ""


def write_private(path, data):
    """write_json do pliku, który na Linuksie od początku czyta tylko właściciel."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.close(os.open(path, os.O_CREAT | os.O_WRONLY, 0o600))
    os.chmod(path, 0o600)
    write_json(path, data)


# --- konsola w grze (0.5.0.5): plik powstaje dopiero po komendzie remember -------
def console_path():
    return os.path.join(settings.settings_dir(), CONSOLE_FILE)


def _console_logins():
    """Zapisane logowania. Brak pliku albo zepsuty plik = nic nie zapisano; inny błąd odczytu = OSError."""
    try:
        saved = read_json(console_path())
    except (FileNotFoundError, ValueError):
        return {}
    return saved if isinstance(saved, dict) else {}


def _server_key(target):
    return f"{target[0]}:{target[1]}"


def console_login(target):
    """(login, hasło) zapamiętane dla serwera (adres, port) albo None."""
    try:
        entry = _console_logins().get(_server_key(target))
    except OSError:
        return None
    if not isinstance(entry, dict):
        return None
    login, password = entry.get("login"), unlock(entry.get("haslo"))
    return (login, password) if login and isinstance(login, str) and password else None


def remember_console(target, login, password):
    """Niepowodzenie = OSError."""
    write_private(console_path(), {**_console_logins(), _server_key(target): {"login": login, "haslo": lock(password)}})


def forget_console(target):
    """Kasuje zapisane logowanie do tego serwera; z ostatnim znika cały plik. True = coś było zapisane. Niepowodzenie = OSError."""
    saved = _console_logins()
    if saved.pop(_server_key(target), None) is None:
        return False
    if saved:
        write_private(console_path(), saved)
    else:
        os.remove(console_path())
    return True
