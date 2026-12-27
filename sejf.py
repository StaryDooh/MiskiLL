"""Hasło administratora zapamiętane na tym komputerze (0.3.0.23, okno „Serwer w internecie”).

Windows: szyfruje je sam system (DPAPI) kluczem konta, więc odczyta je tylko to samo konto Windows na tym samym komputerze; skopiowany plik
jest bezużyteczny. Linux nie ma takiej funkcji bez dodatkowych bibliotek: hasło jest zapisane zwykłym tekstem, a plik czyta tylko właściciel.
"""
import base64
import os
import sys

from common import write_json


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
