@echo off
rem ================================================================
rem  Buduj_Instalator.bat - buduje gre "Miski LL" i jej instalator
rem
rem  1) sprawdza Pythona i wersje bibliotek (sprawdz_biblioteki.py;
rem     pip tylko dla brakujacych albo zlych wersji),
rem  2) buduje pliki .exe w trybie katalogu (PyInstaller)
rem     -> dist\MiskiLL\,
rem  3) buduje instalator (Inno Setup 7 lub 6, MiskiLL.iss)
rem     -> MiskiLL-Instalator-<wersja>.exe (w tym folderze),
rem  4) zapisuje MiskiLL-Aktualizacja.json: opis wydania dla
rem     samoaktualizacji gry. Oba pliki dolacza sie do wydania
rem     na GitHubie.
rem
rem  Plik MiskiLL.spec (przepis dla PyInstallera) NIE lezy w repozytorium:
rem  jego tresc jest na koncu tego pliku. Skrypt zapisuje go na czas
rem  budowania i na koniec kasuje.
rem  Numer wersji: wersja.txt i GAME_VERSION w common.py musza byc takie same.
rem
rem  Opcja /bezexe: pomin krok 2 i uzyj gotowego dist\MiskiLL.
rem  Wymaga: Python 3.12+ z Ursina oraz Inno Setup 7 (albo 6.3+)
rem          (https://jrsoftware.org/isdl.php).
rem  Autor: Krzysztof Markowski
rem ================================================================
setlocal
cd /d "%~dp0"
title Budowanie Miski LL

rem --- Wersja z pliku wersja.txt (linia "Wersja: 0.0.0.x") ---------
set "VER="
for /f "tokens=2" %%V in ('findstr /b /c:"Wersja:" wersja.txt') do set "VER=%%V"
if not defined VER (
    echo [BLAD] Nie znaleziono numeru wersji w pliku wersja.txt
    goto :fail
)
findstr /b /c:"GAME_VERSION = " common.py | findstr /l /c:"\"%VER%\"" >nul
if errorlevel 1 (
    echo [BLAD] Wersja w wersja.txt ^(%VER%^) jest inna niz GAME_VERSION w common.py:
    findstr /b /c:"GAME_VERSION = " common.py
    echo        Popraw numer w obu plikach, zeby byl taki sam.
    goto :fail
)
echo Wersja gry: %VER%

rem --- Inno Setup 7 albo 6 (sprawdzane od razu, zeby nie budowac na prozno)
rem     Mozna tez wskazac recznie:  set ISCC=C:\sciezka\ISCC.exe  przed uruchomieniem.
if defined ISCC if not exist "%ISCC%" set "ISCC="
rem 1) typowe foldery instalacji
for %%N in (7 6) do (
    for %%P in ("%ProgramFiles(x86)%\Inno Setup %%N\ISCC.exe" "%ProgramFiles%\Inno Setup %%N\ISCC.exe" "%LOCALAPPDATA%\Programs\Inno Setup %%N\ISCC.exe") do (
        if not defined ISCC if exist "%%~P" set "ISCC=%%~P"
    )
)
rem 2) rejestr Windows (gdy Inno Setup jest zainstalowany w innym folderze)
if not defined ISCC (
    for %%K in ("HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall" "HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall" "HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall") do (
        for %%N in (7 6) do (
            for /f "tokens=2,*" %%A in ('reg query "%%~K\Inno Setup %%N_is1" /v InstallLocation 2^>nul ^| findstr /i "InstallLocation"') do (
                if not defined ISCC if exist "%%~B\ISCC.exe" set "ISCC=%%~B\ISCC.exe"
            )
        )
    )
)
rem 3) PATH
if not defined ISCC (
    for /f "delims=" %%P in ('where iscc 2^>nul') do if not defined ISCC set "ISCC=%%P"
)
if not defined ISCC (
    echo [BLAD] Nie znaleziono kompilatora Inno Setup 7 ani 6 ^(ISCC.exe^).
    echo        Pobierz i zainstaluj: https://jrsoftware.org/isdl.php
    echo        albo wskaz go recznie: set ISCC=C:\sciezka\do\ISCC.exe
    goto :fail
)
echo Inno Setup: %ISCC%

rem --- 1. Python: najpierw taki, ktory ma juz Ursine ----------------
set "PY="
for %%C in ("python" "py -3.14" "py -3.13" "py -3.12" "py -3") do (
    if not defined PY (
        %%~C -c "import sys, ursina; sys.exit(sys.version_info < (3, 12))" >nul 2>nul && set "PY=%%~C"
    )
)
if not defined PY (
    for %%C in ("python" "py -3.14" "py -3.13" "py -3.12" "py -3") do (
        if not defined PY (
            %%~C -c "import sys; sys.exit(sys.version_info < (3, 12))" >nul 2>nul && set "PY=%%~C"
        )
    )
)
if not defined PY (
    echo [BLAD] Nie znaleziono Pythona 3.12 lub nowszego. Zainstaluj go z https://www.python.org/downloads/
    echo        i zaznacz opcje "Add python.exe to PATH".
    goto :fail
)
echo [1/4] Uzywam Pythona:
%PY% -c "import sys; print('      ' + sys.executable, sys.version.split()[0])"
%PY% -c "import sys; sys.exit(0 if sys.version_info[:2] >= (3,12) else 1)"
if errorlevel 1 (
    echo [BLAD] Potrzebny Python 3.12 lub nowszy.
    goto :fail
)

if /i "%~1"=="/bezexe" (
    echo [2/4] [3/4] Pomijam budowanie .exe ^(/bezexe^).
    goto :installer
)

rem --- 2. Biblioteki: pip tylko dla brakujacych ----------------------
echo [2/4] Sprawdzam biblioteki ...
rem okno serwera: CustomTkinter (wymaga Tcl/Tk, ktory jest w zwyklym instalatorze Pythona)
%PY% -c "import tkinter" >nul 2>nul
if errorlevel 1 (
    echo [BLAD] Ten Python nie ma modulu tkinter (Tcl/Tk^), a potrzebuje go okno serwera.
    echo        Uruchom ponownie instalator Pythona z python.org: Modify - zaznacz "tcl/tk and IDLE".
    goto :fail
)
rem wersje bibliotek z requirements.txt i requirements-narzedzia.txt; pip tylko, gdy cos nie pasuje
rem (pip zmienia wtedy tylko to, czego brak albo co ma wersje spoza zakresu)
%PY% sprawdz_biblioteki.py
if errorlevel 1 (
    echo       Instaluje: pip install -r requirements.txt -r requirements-narzedzia.txt
    %PY% -m pip install -r requirements.txt -r requirements-narzedzia.txt
    if errorlevel 1 goto :fail
    %PY% sprawdz_biblioteki.py
    if errorlevel 1 goto :fail
)

rem --- 3. Pliki .exe w trybie katalogu -------------------------------
echo [3/4] Buduje pliki .exe (to potrwa kilka minut) ...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
rem edytor map z aktualnym numerem wersji (edytor_map.html z edytor_map_zrodlo.html)
%PY% mapa.py >nul
if errorlevel 1 goto :fail
rem numer wersji ma byc ten sam w common.py, wersja.txt, edytor_map.html i CHANGELOG.md
%PY% sprawdz_wersje.py
if errorlevel 1 goto :fail
rem pliki gry nie moga siegac po nazwy, ktorych w innych plikach juz nie ma
%PY% sprawdz_nazwy.py
if errorlevel 1 goto :fail
rem przepis MiskiLL.spec jest zapisany na koncu tego pliku (za znacznikiem)
%PY% -c "import sys; m='### '+'MiskiLL.spec ###'; t=open(sys.argv[1], encoding='ascii').read(); open('MiskiLL.spec', 'w', encoding='ascii').write(t.split(m)[-1].lstrip())" "%~f0"
if errorlevel 1 goto :fail
%PY% -m PyInstaller --noconfirm --clean MiskiLL.spec
if errorlevel 1 goto :fail
if exist MiskiLL.spec del /q MiskiLL.spec

:installer
if not exist "dist\MiskiLL\MiskiLL.exe" (
    echo [BLAD] Brak dist\MiskiLL\MiskiLL.exe - gra nie zostala zbudowana.
    goto :fail
)
if not exist "dist\MiskiLL\Instrukcja_MiskiLL.pdf" (
    echo [BLAD] Brak dist\MiskiLL\Instrukcja_MiskiLL.pdf - otwiera ja skrot "Instrukcja" w menu Start.
    echo        Sprawdz, czy plik jest obok tego skryptu, i zbuduj gre od nowa, bez /bezexe.
    goto :fail
)

rem --- 4. Instalator -------------------------------------------------
echo [4/4] Buduje instalator ...
"%ISCC%" /Q /DAppVersion=%VER% MiskiLL.iss
if errorlevel 1 goto :fail
rem opis wydania dla samoaktualizacji gry (rozmiar i suma kontrolna instalatora, lista zmian)
%PY% aktualizacja.py --zapisz
if errorlevel 1 goto :fail

echo.
echo ================================================================
echo  GOTOWE
echo  Instalator:  MiskiLL-Instalator-%VER%.exe
echo  Gra (katalog): dist\MiskiLL\
echo  Opis dla gry: MiskiLL-Aktualizacja.json
echo.
echo  Do wydania na GitHubie ^(tag v%VER%^) dolacz OBA te pliki, bez zmiany nazw.
echo  Bez MiskiLL-Aktualizacja.json gry nie zobacza nowej wersji.
echo  Po publikacji sprawdz wydanie:  python aktualizacja.py --sprawdz
echo.
echo  Ten sam instalator instaluje gre od zera i aktualizuje starsza wersje.
echo ================================================================
start "" explorer /select,"%~dp0MiskiLL-Instalator-%VER%.exe"
pause
exit /b 0

:fail
if exist MiskiLL.spec del /q MiskiLL.spec
echo.
echo [BLAD] Budowanie przerwane. Sprawdz komunikaty powyzej.
pause
exit /b 1

rem ================================================================
rem  Ponizej: przepis PyInstallera (MiskiLL.spec). cmd.exe go nie czyta,
rem  bo wczesniej konczy skrypt "exit /b". Nie usuwaj znacznika ponizej.
rem ================================================================
### MiskiLL.spec ###
# -*- mode: python ; coding: utf-8 -*-
# Plik budowania PyInstallera dla gry Miski LL (tryb katalogu, "onedir").
# Ten tekst jest czescia Buduj_Instalator.bat: skrypt zapisuje go jako MiskiLL.spec,
# uruchamia  pyinstaller --noconfirm --clean MiskiLL.spec  i na koniec kasuje plik .spec.
# Tylko ASCII (polskie znaki jako \uXXXX), bo to fragment pliku .bat.
#
# Wynik: dist/MiskiLL/ z dwoma programami, ktore dziela te same biblioteki:
#   MiskiLL.exe         - gra (klient 3D)
#   MiskiLL-Serwer.exe  - serwer LAN z oknem (CustomTkinter)
# (boty dzialaja wewnatrz serwera; bot.py to tylko narzedzie testowe i nie jest budowany)
import re
import sys
from pathlib import Path

from PyInstaller.utils.hooks import collect_all

ROOT = Path(SPECPATH)
APP_NAME = "Mi\u015bki LL"      # nazwa wyswietlana (okna, metryczka .exe, instalator)
DIST_NAME = "MiskiLL"      # nazwa katalogu i plikow .exe - bez polskich znakow i spacji
ICON = ROOT / "miski.ico"
AUTHOR = "Krzysztof Markowski"
VERSION = re.search(r'GAME_VERSION = "([^"]+)"', (ROOT / "common.py").read_text(encoding="utf-8")).group(1)

# Ursina i Panda3D laduja wtyczki graficzne, czcionki, tekstury i shadery dynamicznie,
# wiec dolaczamy cale pakiety, a nie tylko to, co znajdzie analiza importow.
datas, binaries, hiddenimports = [], [], []
for package in ("ursina", "panda3d", "direct", "panda3d_gltf", "simplepbr", "screeninfo", "pyperclip"):
    try:
        d, b, h = collect_all(package)
    except Exception as exc:  # pakiet opcjonalny
        print(f"[MiskiLL] pomijam {package}: {exc}")
        continue
    datas += d
    binaries += b
    hiddenimports += h

EXCLUDES = ["matplotlib", "numpy.tests", "PIL.ImageQt", "PyQt5", "PySide2", "PySide6"]

# Okno serwera: CustomTkinter ma motywy (.json) i czcionki jako pliki danych.
gui_datas, gui_binaries, gui_hidden = [], [], []
for package in ("customtkinter", "darkdetect"):
    try:
        d, b, h = collect_all(package)
    except Exception as exc:
        print(f"[MiskiLL] pomijam {package}: {exc}")
        continue
    gui_datas += d
    gui_binaries += b
    gui_hidden += h


def version_resource(description, internal_name):
    """Metryczka pliku .exe w Windows (Wlasciwosci > Szczegoly)."""
    if sys.platform != "win32":
        return None
    from PyInstaller.utils.win32.versioninfo import (
        FixedFileInfo, StringFileInfo, StringStruct, StringTable, VarFileInfo, VarStruct, VSVersionInfo,
    )
    nums = tuple((list(map(int, VERSION.split("."))) + [0, 0, 0, 0])[:4])
    return VSVersionInfo(
        ffi=FixedFileInfo(filevers=nums, prodvers=nums),
        kids=[
            StringFileInfo([StringTable("041504B0", [
                StringStruct("CompanyName", AUTHOR),
                StringStruct("FileDescription", description),
                StringStruct("FileVersion", VERSION),
                StringStruct("InternalName", internal_name),
                StringStruct("LegalCopyright", f"\u00a9 {AUTHOR}"),
                StringStruct("OriginalFilename", f"{internal_name}.exe"),
                StringStruct("ProductName", APP_NAME),
                StringStruct("ProductVersion", VERSION),
            ])]),
            VarFileInfo([VarStruct("Translation", [0x0415, 1200])]),
        ],
    )


def program(script, name, description, extra_datas=(), with_engine=False, window=False):
    """with_engine: gra (Ursina/Panda3D, bez tkintera); window: bez okna konsoli (dziennik w pliku)."""
    analysis = Analysis(
        [str(ROOT / script)],
        pathex=[str(ROOT)],
        binaries=binaries if with_engine else gui_binaries,
        datas=(datas if with_engine else gui_datas) + list(extra_datas),
        hiddenimports=hiddenimports if with_engine else gui_hidden + ["serwer_okno"],
        excludes=EXCLUDES + (["tkinter", "customtkinter"] if with_engine else ["ursina", "panda3d", "direct"]),
        noarchive=False,
    )
    pyz = PYZ(analysis.pure)
    exe = EXE(
        pyz, analysis.scripts, [],
        exclude_binaries=True,
        name=name,
        console=not window,  # 0.0.6.41: gra i serwer bez konsoli - komunikaty w %APPDATA%\MiskiLL\gra.log / serwer.log
        upx=False,
        version=version_resource(description, name),
        icon=str(ICON) if ICON.exists() else None,
    )
    return analysis, exe


client_a, client_exe = program("client.py", DIST_NAME, f"{APP_NAME} \u2013 gra", with_engine=True, window=True)
server_a, server_exe = program("server.py", f"{DIST_NAME}-Serwer", f"{APP_NAME} \u2013 serwer LAN", window=True)

coll = COLLECT(
    client_exe, client_a.binaries, client_a.datas,
    server_exe, server_a.binaries, server_a.datas,
    upx=False,
    name=DIST_NAME,
)

# Dokumenty obok programow i gotowe archiwum do przenoszenia na inne komputery.
import shutil  # noqa: E402

out_dir = Path(DISTPATH) / DIST_NAME
for doc in ("wersja.txt", "Instrukcja_MiskiLL.pdf", "Licencja.txt", "LICENSE", "README.md", "CHANGELOG.md", "edytor_map.html", "miski.ico"):
    if (ROOT / doc).exists():
        shutil.copy2(ROOT / doc, out_dir / doc)
# Teksty licencji uzytych bibliotek (folder "licencje" obok gry) - wymagane przez ich licencje.
from importlib import metadata  # noqa: E402

lic_dir = out_dir / "licencje"
lic_dir.mkdir(exist_ok=True)
for dist_name in ("ursina", "panda3d", "panda3d-gltf", "panda3d-simplepbr", "pillow", "screeninfo",
                  "pyperclip", "sswg", "pyinstaller", "customtkinter", "darkdetect", "packaging"):
    try:
        dist = metadata.distribution(dist_name)
    except metadata.PackageNotFoundError:
        continue
    for f in dist.files or []:
        if f.name.upper().startswith(("LICENSE", "LICENCE", "COPYING", "NOTICE")):
            src = Path(dist.locate_file(f))
            if src.is_file():
                shutil.copy2(src, lic_dir / f"{dist_name}-{f.name}")
py_license = Path(sys.base_prefix) / "LICENSE.txt"
if py_license.is_file():
    shutil.copy2(py_license, lic_dir / "python-LICENSE.txt")
# mapy obok serwera: serwer szuka ich w folderze "mapy" obok pliku .exe
if (ROOT / "mapy").is_dir():
    shutil.copytree(ROOT / "mapy", out_dir / "mapy", dirs_exist_ok=True)
# dzwieki gry (pliki .wav z dzwieki.py) - klient laduje je z folderu "dzwieki" obok .exe
if (ROOT / "dzwieki").is_dir():
    shutil.copytree(ROOT / "dzwieki", out_dir / "dzwieki", dirs_exist_ok=True)
# tekstury gry (trawa itd., z tekstury.py) - klient laduje je z folderu "tekstury" obok .exe
if (ROOT / "tekstury").is_dir():
    shutil.copytree(ROOT / "tekstury", out_dir / "tekstury", dirs_exist_ok=True)
# archiwum .zip nie jest potrzebne (jest instalator) - sprzatamy stare z poprzednich wersji
for old_zip in Path(DISTPATH).glob("MiskiLL-*.zip"):
    old_zip.unlink()
print(f"[MiskiLL] Gotowe: {out_dir}")
