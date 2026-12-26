"""Start serwera Miśki LL z Harmonogramu zadań (Windows Server). Zadanie zakłada instaluj.ps1.

Harmonogram nie umie ustawić zmiennych środowiska, więc robi to ten plik: wszystkie dane serwera trafiają do jednego
folderu, a nie do profilu konta systemowego.
"""
import os
import sys

DATA = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "MiskiLL-Serwer")
os.environ["APPDATA"] = DATA                       # blokady, dziennik i statystyki: DATA\MiskiLL
os.environ["MISKI_MAPY"] = os.path.join(DATA, "MiskiLL", "mapy")   # własne mapy, także wgrane zdalnie
sys.stdin = open(os.devnull, encoding="utf-8")     # nikt nie siedzi przy klawiaturze
CONFIG = os.path.join(DATA, "MiskiLL", "serwer.cfg")

sys.argv = ["server.py", "--konsola", "--cfg", CONFIG]

import server  # noqa: E402
from serwer_cfg import ServerConfig  # noqa: E402

ServerConfig(CONFIG).closed_at_first()         # na początku tylko gry z tego komputera (patrz CZYTAJ.txt)
server.main()
