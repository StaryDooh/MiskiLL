"""Start serwera Miśki LL z Harmonogramu zadań (Windows Server). Zadanie zakłada instaluj.ps1.

Harmonogram nie umie ustawić zmiennych środowiska, więc robi to ten plik: wszystkie dane serwera trafiają do jednego
folderu, a nie do profilu konta systemowego.
"""
import os
import sys

DATA = os.path.join(os.environ.get("ProgramData", r"C:\ProgramData"), "MiskiLL-Serwer")
FOLDER = os.path.join(DATA, "MiskiLL")             # ustawienia, blokady, wyniki graczy i dziennik
os.environ["MISKI_MAPY"] = os.path.join(FOLDER, "mapy")   # własne mapy, także wgrane zdalnie
sys.stdin = open(os.devnull, encoding="utf-8")     # nikt nie siedzi przy klawiaturze
CONFIG = os.path.join(FOLDER, "serwer.cfg")

sys.argv = ["server.py", "--konsola", "--dane", FOLDER]

import server  # noqa: E402
from serwer_cfg import ServerConfig  # noqa: E402

ServerConfig(CONFIG).closed_at_first()         # na początku tylko gry z tego komputera (patrz CZYTAJ.txt)
server.main()
