"""Wspólny kod Miśki LL: stałe, mapa, protokół i ruch z kolizjami.

Układ współrzędnych: mapa to siatka (x, y) widziana z góry, a z to wysokość
stóp misia (podłoga na danym poziomie albo na piętrze plus ewentualny skok). Kąt "a" to obrót w poziomie w radianach
(0 = wzdłuż +x, rośnie w stronę +y), "p" to pochylenie wzroku (dodatnie = w górę).

Używany zarówno przez serwer, jak i klienta, żeby obie strony liczyły
ruch i kolizje identycznie.
"""
import base64
import hashlib
import os
import random
import shutil
import socket
import sys
import json
import math
import time
import unicodedata
import zlib
from collections import OrderedDict, deque

# --- Zegar gry -----------------------------------------------------------
# Do odmierzania czasu w grze (odrodzenia, flagi, limity połączeń, strzały, animacje) używamy
# zegara, który zawsze idzie równo do przodu. time.time() to godzina na zegarku komputera:
# skacze, gdy Windows ją zsynchronizuje albo ktoś ją przestawi (wtedy np. misie nie wracały
# do gry albo serwer wyrzucał wszystkich). perf_counter jest też dokładny na Windowsie
# (time.monotonic w starszych Pythonach na Windowsie tyka co 15,6 ms – za rzadko dla 30 ticków/s).
# Wartość tego zegara nic nie znaczy sama w sobie – liczą się tylko różnice. Godzinę do napisów
# (dziennik serwera) bierzemy dalej z time.strftime.
clock = time.perf_counter


# --- Sieć ---------------------------------------------------------------
GAME_PORT = 27960          # UDP: gra
DISCOVERY_PORT = 27961     # UDP: rozgłaszanie serwera w LAN
TICK_RATE = 30             # ile razy na sekundę serwer liczy świat i wysyła stan
CLIENT_TIMEOUT = 5.0       # po tylu sekundach ciszy gracz jest usuwany
GHOST_SILENCE = 1.0        # gracz cichy dłużej niż tyle s może zostać przejęty przez swoją uruchomioną ponownie grę
IDLE_TIMEOUT = 30          # po tylu sekundach bez ruchu (chodzenie, obrót, strzał) gracz wylatuje z gry
MAX_PLAYERS = 16              # 0.3.0.17: tylu ludzi naraz wpuszcza serwer (ustawienie limit_graczy)...
MAX_PER_ADDRESS = 4           # ...i tylu z jednego adresu IP, np. rodzeństwo w jednym domu (limit_z_adresu)
JOIN_LIMIT = 1                # 0.5.0.4: tyle wejść do gry na minutę przypada na każde miejsce z limit_z_adresu (limit_wejsc)
CHAT_BURST, CHAT_WINDOW = 4, 8.0   # 0.3.0.27: gracz może wysłać najwyżej tyle wiadomości (limit_wiadomosci) w tylu sekundach
PROTOCOL_VERSION = 25         # 0.3.0.17: znacznik "k" w każdym pakiecie gracza ("token"), hasło ("pw"), "ping"/"pong", poprawki pozycji ("pos", "f"); 24 = 0.3.0.1–0.3.0.16, 0.3.0.1: bez trybu wyniszczenia; 23 = 0.3.0.0: tryby rundowe ("r", "b" w stanie, "u" w "input"), ule na mapach (format 6); 22 = 0.2.2.0–0.2.3.0, 0.2.2.0: beczułki (kratka '+', format mapy 5); 21 = 0.1.3.2–0.2.1.7, 0.1.3.2: format mapy 4 (tryby dokładnie takie, jak zaznaczył autor); 20 = 0.1.3.0–0.1.3.1, 0.1.3.0: tryb "tdm" (walka drużynowa); 19 = 0.1.1.0–0.1.2.2, 0.1.1.0: wybór drużyny ("teams" od serwera, "team" od gry); 18 = 0.1.0.1–0.1.0.10, 0.1.0.1: strzał w 3 stanach i jako lista (SHOT_FIELDS), "ev" tylko po zmianie, rzadkie pola misia (PLAYER_SLOW) po zmianie i co 0,5 s; 17 = 0.0.6.33–0.1.0.0, 0.0.6.33: misie w stanie jako listy (PLAYER_FIELDS), "dr" tylko po zmianie i co 0,5 s; 16 = 0.0.6.26–0.0.6.32, 0.0.6.26: numer strzału "n" w "sh"; 15 = 0.0.6.25: stan gry pakowany zlib, "rt" w "input"; 14 = 0.0.6.10–0.0.6.24, 0.0.6.10: sniperka (broń 6), luneta w "input" ("zm"); 13 = 0.0.6.9: amunicja ("am") i broń po zabitym misiu ("dr"); 12 = 0.0.6.7–0.0.6.8: polewaczka (4) i bazia (5), lista posiadanych broni "ow"; 11 = 0.0.6.4–0.0.6.6: karabin szturmowy (broń 3); 10 = 0.0.6.2–0.0.6.3; 0.0.6.2: szerszy rozrzut śrutu (klient i serwer liczą kierunki kulek tak samo); 9 = 0.0.6.0–0.0.6.1, 8 = 0.0.4.4–0.0.5.0
PLAYS_WITH = (PROTOCOL_VERSION,)   # 0.4.0.0: z serwerami o tych protokołach ta gra umie grać; trafia do opisu wydania (aktualizacja.py)
GAME_VERSION = "0.5.2.4"
GAME_PAGE = "github.com/StaryDooh/MiskiLL/releases/latest"   # stąd pobiera się nową wersję (z https:// na początku)
TEST_BUILD = False            # True = wersja testowa: napis „WERSJA TESTOWA” w grze, w oknie serwera i w edytorze

# --- Rozgrywka ----------------------------------------------------------
MAX_HP = 100
DAMAGE = 7                 # 15 trafień = koniec misia (7 × 15 = 105; 0.0.5.0: było 34, czyli 3 trafienia)
FIRE_COOLDOWN = 0.30       # sekundy między strzałami

# --- Bronie (plan 4, od 0.0.6.0) ----------------------------------------
# 1 = pistolecik (każdy miś ma go zawsze), 2 = strzelba na kulki (trzeba ją znaleźć na mapie).
WEAPON_PISTOL, WEAPON_SHOTGUN, WEAPON_RIFLE, WEAPON_SMG, WEAPON_BAZOOKA, WEAPON_SNIPER = 1, 2, 3, 4, 5, 6
WEAPONS = (WEAPON_PISTOL, WEAPON_SHOTGUN, WEAPON_RIFLE, WEAPON_SMG, WEAPON_BAZOOKA, WEAPON_SNIPER)   # klawisze 1–6
SHOTGUN_CHAR = "G"         # kratka mapy: podłoga, na której leży strzelba
RIFLE_CHAR = "K"           # kratka mapy: podłoga, na której leży karabin szturmowy (0.0.6.4)
RIFLE_COOLDOWN = 0.1       # szturmak: seria – 10 strzałów na sekundę, dopóki trzymasz przycisk
RIFLE_BURST = 9            # 0.0.6.5: najwyżej tyle kulek w jednej serii, potem nowe kliknięcie
RIFLE_DAMAGE = 12          # HP za jedno trafienie (0.1.3.8; wcześniej 7, 20, 10, 6) – 9 trafień (cała seria) = miś
RIFLE_SPREAD = 0.03        # losowe odchylenie każdej kulki serii (radiany, ~1,7°; 0.5.2.2; było 0.022): na 15 kratkach trafia o 20% mniej kulek
SMG_CHAR = "U"             # kratka mapy: podłoga, na której leży polewaczka (uzi, 0.0.6.7)
SMG_COOLDOWN = 1 / 30      # polewaczka: 30 kulek na sekundę (0.0.6.14; było 20) – kulki lecą jedna za drugą
SMG_BURST = 17             # najwyżej tyle kulek w jednej serii, potem nowe kliknięcie (0.0.6.35; było 20)
SMG_AMMO = 100             # pociski polewaczki z podłogi (do 0.0.6.34: 5 serii po 20; zostaje 100)
SMG_DAMAGE = 10            # HP za jedną kulkę (0.1.3.8; było 5) – 10 trafień = miś
SMG_SPREAD = 0.045         # losowe odchylenie kulki (radiany, ~2,6°; 0.5.2.2; było 0.03): na 10 kratkach trafia o 25% mniej kulek
BAZOOKA_CHAR = "Z"         # kratka mapy: podłoga, na której leży bazia (bazooka, 0.0.6.7)
BAZOOKA_RELOAD = 3.0       # bazia: jeden strzał co 3 sekundy
BAZOOKA_SPEED = 22.18      # wielka kula leci wolniej niż inne (kratki na sekundę; 0.5.2.3: +20%, wcześniej 18.48 i 15.4; kulki innych broni – 38)
BAZOOKA_RADIUS = 0.11      # promień kuli (0.0.6.14: +10%, było 0.1)
BAZOOKA_DAMAGE = 440       # trafienie prosto w misia: 440 HP (0.5.2.2: +10%; wcześniej 400, 300 i 200; każdy miś odpada)
BAZOOKA_FRAGMENTS = 8      # po uderzeniu kula pęka na tyle odłamków...
BAZOOKA_FRAG_DAMAGE = BAZOOKA_DAMAGE // BAZOOKA_FRAGMENTS   # ...każdy zabiera 440 / 8 = 55 HP
BAZOOKA_FRAG_RANGE = 5.75  # odłamki lecą najwyżej tyle kratek (0.5.2.3: +15%, było 5)
BAZOOKA_RANGE = 40.0       # dalej kula pęka sama (w powietrzu)
SNIPER_CHAR = "N"          # kratka mapy: podłoga, na której leży sniperka (karabin snajperski, 0.0.6.10)
SNIPER_RELOAD = 1.5        # snajpa: po każdym strzale samo przeładowanie 1,5 s (bez lunety; 0.0.6.21, było 1 s)
SNIPER_DAMAGE = 100        # celny strzał zabiera 100 HP (0.0.6.35; było 1000) – miś z pełnym zdrowiem odpada
SNIPER_RANGE = 100.0       # kulka sniperki leci przez całą mapę
SNIPER_HIP_SPREAD = 0.035  # strzał bez lunety: losowe odchylenie (radiany, ~2°); z lunetą – dokładnie w krzyż
SHOTGUN_RELOAD = 1.0       # sekundy przeładowania; strzelba nie strzela seriami (każdy strzał = nowe kliknięcie)
SHOTGUN_PELLETS = 10       # tyle kulek śrutu leci w jednym strzale
SHOTGUN_PELLET_DAMAGE = 12 # z bliska każda kulka zabiera 12 HP (0.3.0.4; było 10): 9 celnych z 10 = cały miś (100 HP)
SHOTGUN_FULL_RANGE = 3.0   # do tej odległości (kratki) kulka ma pełną siłę
SHOTGUN_FALLOFF_END = 12.0 # stąd kulka zabiera już tylko SHOTGUN_MIN_DAMAGE
SHOTGUN_MIN_DAMAGE = 1
SHOTGUN_RANGE = 18.0       # dalej kulki śrutu nie dolatują
SHOTGUN_SPREAD = 0.0975    # rozrzut (radiany, promień stożka ~5,6°; 0.0.6.2: +30%, było 0.075): kulki rozchodzą się z odległością
HEALTH_CHAR = "+"          # kratka mapy: podłoga, na której stoi beczułka z miodkiem (0.2.2.3; w 0.2.2.0–0.2.2.2 apteczka)
HEALTH_PICKUP = 60         # tyle HP dodaje beczułka (najwyżej do MAX_HP); miś z pełnym zdrowiem jej nie zabiera
ITEM_RESPAWN = 30.0        # po tylu sekundach podniesiona broń albo beczułka znowu leży na swojej kratce (0.0.6.9: było 15)
# Amunicja (0.0.6.9): psikacz strzela bez końca; inne bronie mają zapas pocisków (kulek). Podniesienie broni z kratki
# daje AMMO_PICKUP, a gdy miś już ją ma – dokłada tyle samo (najwyżej do AMMO_MAX). Pusta broń znika z łapy.
DROP_LIFE = 30.0           # tyle sekund leży na ziemi broń po zabitym misiu (z jego pociskami)
ITEM_TOUCH = 0.7           # z jakiej odległości miś podnosi broń z podłogi
RESPAWN_TIME = 6.0         # sekundy po śmierci (0.0.1.1: było 2,5)
MOVE_SPEED = 4.5           # kratki na sekundę (0.0.0.4: szybciej, było 3.6)
PLAYER_RADIUS = 0.22       # promień kolizji ze ścianą
HIT_RADIUS = 0.33          # promień trafienia (trochę większy, misie są puchate)
BEAR_SPACING = 0.75        # najmniejsza odległość środków dwóch misiów (nie wchodzą na siebie)
MAX_SHOT_RANGE = 40.0
EYE_HEIGHT = 1.25          # wysokość oczu misia nad podłogą
BEAR_HEIGHT = 1.5          # wysokość misia (trafienie, gdy pocisk jest między stopami a czubkiem uszu)
JUMP_SPEED = 5.5           # prędkość wybicia przy skoku
GRAVITY = 16.0
MAX_JUMP_Z = 1.2           # serwer nie przyjmie stóp wyżej niż tyle nad podłogą

# --- Zielona mgiełka (0.5.2.0): miś puszcza bąka klawiszem P, raz na rundę ---
SMOKE_RADIUS = 2.6         # promień chmury (kratki)
SMOKE_MIDDLE = 1.0         # środek chmury tyle nad stopami misia, który ją puścił
SMOKE_GROW = 0.7           # w tyle sekund chmura rośnie do pełnej wielkości
SMOKE_LIFE = 8.0           # po tylu sekundach znika...
SMOKE_FADE = 2.0           # ...a przez tyle ostatnich rzednie
SMOKE_DEPTH = 1.2          # tyle kratek gęstej mgiełki między oczami a misiem wystarcza, żeby go nie było widać
SMOKE_CLOSE = 1.2          # z takiej odległości widać misia nawet w mgiełce


# --- Spis broni (0.0.6.30) -----------------------------------------------
# Jedno miejsce, w którym każda broń jest opisana: z niego korzystają serwer (can_fire, fire), gra (strzał, pasek
# przeładowania) i boty. Nowa broń = nowe stałe wyżej + wiersz tutaj + model i wygląd kulek w client.py.
# fire: "pistol" – pojedyncze strzały co cooldown (psikacz), "reload" – pojedyncze strzały, każdy = nowe
#       kliknięcie, potem przeładowanie (pasek), "auto" – seria przy trzymanym przycisku (najwyżej burst kulek).
# cooldown – sekundy między strzałami (przeładowanie); slack – serwer przyjmuje strzał już po cooldown × slack
# (pakiety przychodzą nierówno); damage – HP za trafienie (pompka: za kulkę z bliska, bazia: prosto w misia);
# spread – losowe odchylenie kulki (radiany); range – zasięg; ammo – pociski z broni z podłogi (0 = bez końca).
class WeaponStats:
    __slots__ = ("name", "char", "fire", "cooldown", "slack", "burst", "damage", "spread", "range", "ammo")

    def __init__(self, name, char, fire, cooldown, slack, burst, damage, spread, range, ammo):
        self.name, self.char, self.fire, self.cooldown, self.slack = name, char, fire, cooldown, slack
        self.burst, self.damage, self.spread, self.range, self.ammo = burst, damage, spread, range, ammo


WEAPON_STATS = {   # nazwy od autora (0.0.6.13: „Sniperka” -> „Snajpa”)
    WEAPON_PISTOL: WeaponStats("Psikacz", None, "pistol", FIRE_COOLDOWN, 0.9, 0, DAMAGE, 0.0, MAX_SHOT_RANGE, 0),
    WEAPON_SHOTGUN: WeaponStats("Pompka", SHOTGUN_CHAR, "reload", SHOTGUN_RELOAD, 0.9, 0, SHOTGUN_PELLET_DAMAGE,
                                SHOTGUN_SPREAD, SHOTGUN_RANGE, 6),
    WEAPON_RIFLE: WeaponStats("Szturmak", RIFLE_CHAR, "auto", RIFLE_COOLDOWN, 0.8, RIFLE_BURST, RIFLE_DAMAGE,
                              RIFLE_SPREAD, MAX_SHOT_RANGE, 5 * RIFLE_BURST),
    # polewaczka: serwer liczy średnie tempo (Player.smg_ready) z zapasem 0,6 strzału – patrz server.can_fire
    WEAPON_SMG: WeaponStats("Polewaczka", SMG_CHAR, "auto", SMG_COOLDOWN, 0.6, SMG_BURST, SMG_DAMAGE,
                            SMG_SPREAD, MAX_SHOT_RANGE, SMG_AMMO),
    WEAPON_BAZOOKA: WeaponStats("Bazia", BAZOOKA_CHAR, "reload", BAZOOKA_RELOAD, 0.9, 0, BAZOOKA_DAMAGE,
                                0.0, BAZOOKA_RANGE, 6),
    # snajpa: spread = strzał bez lunety (z lunetą – dokładnie w krzyż)
    WEAPON_SNIPER: WeaponStats("Snajpa", SNIPER_CHAR, "reload", SNIPER_RELOAD, 0.9, 0, SNIPER_DAMAGE,
                               SNIPER_HIP_SPREAD, SNIPER_RANGE, 6),
}
WEAPON_NAMES = {w: st.name for w, st in WEAPON_STATS.items()}
# Amunicja (0.0.6.9): podniesienie broni z kratki daje AMMO_PICKUP, a gdy miś już ją ma – dokłada tyle samo
# (najwyżej do AMMO_MAX). Pusta broń znika z łapy.
AMMO_PICKUP = {w: st.ammo for w, st in WEAPON_STATS.items() if st.ammo}
AMMO_MAX = {w: 2 * n for w, n in AMMO_PICKUP.items()}   # najwięcej w zapasie: dwa razy tyle, ile daje broń z podłogi
RELOAD_TIMES = {w: st.cooldown for w, st in WEAPON_STATS.items() if st.fire == "reload"}   # bronie z przeładowaniem

# --- Tryby gry i drużyny -----------------------------------------------
MODE_CTF = "ctf"           # przechwytywanie flagi: misie brunatne kontra polarne
MODE_DM = "dm"             # każdy na każdego
MODE_TDM = "tdm"           # walka drużynowa (0.1.3.0): brunatne kontra polarne bez flag, liczą się fragi całej drużyny
MODE_BOMB = "bomb"         # podkładanie bomby (0.3.0.0): krótkie rundy bez odradzania; jedna drużyna podkłada bombę przy ulu, druga broni uli
TEAMPLAY_MODES = (MODE_CTF, MODE_TDM, MODE_BOMB)   # tryby, w których misie grają w drużynach
ROUND_MODES = (MODE_BOMB,)              # mecz z krótkich rund: zabity miś wraca dopiero w następnej rundzie
TEAM_BROWN, TEAM_POLAR = 0, 1
TEAM_NAMES = ["Brunatne", "Polarne"]
TEAM_FUR = [(200, 138, 76), (236, 236, 230)]  # kolor futra drużyny (0.4.0.1: jaśniejszy brąz, było 139, 90, 43 – ginął na ciemnych ścianach)
FLAG_TOUCH = 0.8           # z jakiej odległości miś podnosi / oddaje flagę
FLAG_RETURN_TIME = 20.0    # po tylu sekundach porzucona flaga sama wraca do bazy
CAPTURE_LIMIT = 3          # tyle przechwyceń wygrywa rundę
FRAG_LIMIT = 15            # „każdy na każdego”: tyle fragów wygrywa rundę (0.0.4.4)
TEAM_FRAG_LIMIT = 30       # walka drużynowa: tyle fragów całej drużyny wygrywa rundę (0.1.3.0)
# --- Podkładanie bomby (0.3.0.0): krótkie rundy ---
ROUNDS_LIMIT = 5           # tyle wygranych rund daje drużynie wygrany mecz
BOTS_ALONE = 20            # tyle sekund po odpadnięciu ostatniego człowieka odpadają też wszystkie boty (0.3.0.5)
ROUND_COUNTDOWN = 5.0      # przed rundą misie stoją na starcie: odliczanie
ROUND_TIME = 120.0         # tyle jest czasu na podłożenie bomby
ROUND_PAUSE = 5.0          # po rundzie: napis, kto wygrał, potem następna
BOMB_REACH = 1.7           # z takiej odległości od środka ula podkłada się bombę (sąsiednie kratki) i od bomby – rozbraja
BOMB_PLANT_TIME = 3.0      # tyle sekund trzeba trzymać E, żeby podłożyć bombę
BOMB_DEFUSE_TIME = 6.0     # ...i tyle, żeby ją rozbroić
BOMB_FUSE = 30.0           # tyle sekund od podłożenia do wybuchu (domyślnie; ustawia się na serwerze)
WORK_MOVE = 0.35           # kto odejdzie dalej w czasie podkładania albo rozbrajania, zaczyna od nowa

ROUND_END_PAUSE = 8.0      # przerwa po wygranej rundzie, gdy nie ma głosowania (same boty)
VOTE_DELAY = 3.0           # po wygranej: tyle sekund sam napis o zwycięzcy, potem głosowanie
VOTE_TIME = 10.0           # najdłuższy czas głosowania na tryb gry i (osobno, potem) na mapę (0.1.2.2; było 5)
VOTE_MAPS = 5              # tyle losowych innych map w głosowaniu (pod opcją 1 „Nie zmieniaj”; 0.1.2.2)
MODE_NAMES = {MODE_CTF: "Przechwytywanie flagi", MODE_TDM: "Walka drużynowa", MODE_DM: "Każdy na każdego",
              MODE_BOMB: "Podkładanie bomby"}
MODE_SHORT = {**{mode: name.lower() for mode, name in MODE_NAMES.items()}, MODE_CTF: "flagi"}   # do krótkich napisów (lista serwerów)

# --- Mapa ---------------------------------------------------------------
# Mapa to siatka kratek na jednym albo dwóch piętrach (parter i piętro 1).
# Każda kratka ma znak (rodzaj), poziom podłogi i rodzaj podłogi.
# Znaki: '#' ściana z cegły, 'W' ściana z drewna, 'M' ściana z miodem, 'C' ściana z betonu (od 0.4.0.1, format mapy 7),
# '.' podłoga, 'S' wspólny punkt odrodzenia, 'b' / 'p' odrodzenie misiów
# brunatnych / polarnych, 'B' / 'P' baza z flagą brunatnych / polarnych.
# 'G' = podłoga, na której leży strzelba do podniesienia (od 0.0.6.0, format mapy 3);
# 'K' – szturmak (0.0.6.4), 'U' – polewaczka, 'Z' – bazia (0.0.6.7), 'N' – sniperka (0.0.6.10).
# '+' = podłoga, na której leży beczułka (od 0.2.2.0, format mapy 5).
# '1' / '2' = ul A / ul B (od 0.3.0.0, format mapy 6): stoi na podłodze i zajmuje całą kratkę; przy ulach podkłada się bombę.
# 'T' = drzewko (od 0.5.1.0, format mapy 10): stoi na podłodze, zajmuje całą kratkę i zasłania przed strzałami.
# Na piętrze 1 jest jeszcze '-' = pusto (nie ma tu stropu: widać parter, można spaść,
# tędy wchodzą schody z parteru).
# Płaski dach (od 0.4.0.2, format mapy 8) to kratki następnego piętra z podłogą 'r' (dachówka) albo 'a' (papa), więc chodzi się
# po nim jak po każdym piętrze. '=' to kratka dachu z niskim, cienkim murkiem przy samej krawędzi (GameMap.rails):
# murek zatrzymuje idącego misia, ale da się na niego wskoczyć i strzelać nad nim w dół.
# Nad piętrem 2 jest dodatkowy poziom tylko na dachy (bez ścian i podwyższeń).
# Poziom podłogi 0–6 (cyfra): każdy poziom to LEVEL_HEIGHT w górę. Kratki
# różniące się o jeden poziom tworzą schody. Piętro 1 leży dokładnie na wysokości
# poziomu 6 parteru, więc schody z parteru (0, 1, 2 … 6) prowadzą prosto na piętro.
# Mapy z edytora leżą w folderze "mapy" jako pliki .json (patrz mapa.py).
WALL_CHARS = "#WMC"
CONCRETE_CHAR = "C"
EMPTY_CHAR = "-"           # tylko na piętrze: brak stropu (dziura, otwór na schody)
EDGE_CHAR = "="            # tylko na piętrze: kratka dachu z murkiem przy krawędzi (od 0.4.0.2)
ITEM_WEAPONS = {st.char: w for w, st in WEAPON_STATS.items() if st.char}   # która broń leży na kratce o danym znaku
ITEM_CHARS = "".join(ITEM_WEAPONS) + HEALTH_CHAR   # kratki z bronią i z beczułką do podniesienia
HIVES = {"1": "A", "2": "B"}   # znaki uli i ich nazwy w grze
HIVE_CHARS = "".join(HIVES)
HIVE_HEIGHT = 1.6          # ul jest przeszkodą: nie da się przez niego przejść, wskoczyć na niego ani strzelać przez niego
TREE_CHAR = "T"
TREE_HEIGHT = 2.3          # drzewko (0.5.1.0) działa jak ul, tylko jest wyższe: nawet skacząc, nie strzeli się nad nim z tej samej podłogi
OBSTACLES = {**{ch: HIVE_HEIGHT for ch in HIVE_CHARS}, TREE_CHAR: TREE_HEIGHT}   # rzeczy stojące na podłodze i zajmujące całą kratkę: znak -> wysokość
TILE_CHARS = WALL_CHARS + ".SbpBP" + ITEM_CHARS + HIVE_CHARS + TREE_CHAR
FLOOR_CHARS = "tcd"         # rodzaje podłogi: t = trawa, c = beton, d = deski
ROOF_CHARS = "ra"           # podłoga dachu (tylko nad parterem): r = dachówka, a = papa
UPPER_FLOOR_CHARS = FLOOR_CHARS + ROOF_CHARS   # na piętrze domyślnie deski; trawa (0.4.0.6) robi z piętra poziom ziemi, a niżej są podziemia
LEVEL_HEIGHT = 0.5         # wysokość jednego poziomu podłogi
MAX_LEVEL = 6
STEP_UP = 0.55             # na tyle wysoki stopień miś wchodzi bez skakania
MIN_MAP_SIZE = 4           # najmniejsza mapa (z brzegiem), którą gra i edytor wczytają
EDITOR_MIN_MAP_SIZE = 8    # 0.1.3.1: najmniejsza mapa, którą edytor tworzy i zapisuje (mniejsze stare mapy dalej działają)
MAX_MAP_SIZE = 64
STORY_HEIGHT = MAX_LEVEL * LEVEL_HEIGHT   # 3.0 – wysokość podłogi piętra 1 nad ziemią
SLAB = 0.2                 # grubość stropu (podłogi piętra)
MAX_STORIES = 3            # parter, piętro 1 i piętro 2 (nad nimi może być jeszcze jeden poziom: same dachy)
MAP_FORMAT = "miski-ll-mapa"
MAP_VERSION = 10           # 10 = na mapie mogą stać drzewka ('T', 0.5.1.0);
                           # 9 = na piętrach może być trawa (podłoga 't', 0.4.0.6);
                           # 8 = na mapie mogą być dachy (podłogi 'r' i 'a', brzeg z murkiem '=', poziom nad piętrem 2; 0.4.0.2);
                           # 7 = na mapie mogą być ściany z betonu ('C', 0.4.0.1);
                           # 6 = na mapie mogą stać ule ('1', '2') i jest tryb "bomb" (0.3.0.0);
                           # 5 = na mapie mogą leżeć beczułki ('+', 0.2.2.0);
                           # 4 = "modes" to dokładnie te tryby, które zaznaczył autor (0.1.3.2; także żadnego);
                           # 3 = mapa z bronią na podłodze ('G'); 2 = lista pięter ("stories") i tryby gry ("modes");
                           # 1 = sam parter. Zapisujemy najstarszą wersję, w której mapa się mieści (GameMap.format_version).
GRASS_MAP_VERSION = 9
ROOF_MAP_VERSION = 8
CONCRETE_MAP_VERSION = 7
PLAIN_MAP_VERSION = 6      # 0.4.0.1: mapa bez betonowych ścian i dachów ma dalej format 6 i ten sam skrót, więc wczyta ją też gra 0.4.0.0
MAP_MODES = (MODE_DM, MODE_TDM, MODE_CTF, MODE_BOMB)   # tryby, które mapa może mieć zaznaczone, każdy osobno (nieznane są pomijane)
RAIL_SLACK = 0.02          # stopy tyle poniżej wierzchu murka dachu to jeszcze „na murku” (pozycje w pakietach są zaokrąglone)
HEADROOM = BEAR_HEIGHT + 0.05     # tyle miejsca nad podłogą potrzebuje miś, żeby tam stanąć
# Na mapie z piętrem ściana (parteru albo piętra 1), nad którą nie ma wyższego piętra, kończy się murkiem
# PARAPET nad podłogą następnego piętra: z góry widać parter i można strzelać w dół, a na murek nie da się wejść ani wskoczyć.
# None = taka ściana idzie „do nieba” (jak na mapach bez piętra).
PARAPET = 1.0
EDGE_HEIGHT = 0.5          # murek na brzegu dachu (0.4.0.3; wcześniej 1.0 i gruby na całą kratkę): da się na niego wskoczyć,
EDGE_WIDTH = 0.15          # a że jest cienki, miś stoi tuż przy krawędzi i strzela nad murkiem w dół
SIDES = ((1, 0), (-1, 0), (0, 1), (0, -1))   # sąsiednie kratki
_INF = 1e9

# Wbudowana mapa "Leśna Polana" (płaska, symetryczna): lewa połowa to baza
# brunatnych, prawa to lustrzane odbicie dla polarnych; dół odbija górę.
_LEFT_TOP = [
    "################",
    "#b.....#........",
    "#......#....M...",
    "#..WW..#........",
    "#..WW......WW...",
    "#......#...WW...",
    "###.####........",
    "#......#...#....",
    "#.b....#...#....",
    "#......##.......",
    "#..B......M.....",   # środkowy wiersz (oś symetrii)
]


def mirror_rows(left_top):
    """Składa pełną mapę z lewej górnej ćwiartki (odbicia: dół i prawa strona z zamianą drużyn)."""
    left = left_top + left_top[-2::-1]
    swap = str.maketrans("bpBP", "pbPB")
    return [row + row[::-1].translate(swap) for row in left]


class Story:
    """Jedno piętro mapy: znaki kratek, poziomy podłogi i rodzaje podłogi.
    base – wysokość, na której leży podłoga tego piętra (parter 0, piętro 1 STORY_HEIGHT)."""

    def __init__(self, tiles, heights=None, floors=None, base=0.0, default_floor="t"):
        self.tiles = list(tiles)
        self.base = base
        h, w = len(self.tiles), len(self.tiles[0])
        self.levels = [[int(ch) for ch in row] for row in heights] if heights else [[0] * w for _ in range(h)]
        self.floors = [list(row) for row in floors] if floors else [[default_floor] * w for _ in range(h)]

    def cell(self, ix, iy):
        if ix < 0 or iy < 0 or iy >= len(self.tiles) or ix >= len(self.tiles[0]):
            return "#"
        return self.tiles[iy][ix]

    def level(self, ix, iy):
        if ix < 0 or iy < 0 or iy >= len(self.levels) or ix >= len(self.levels[0]):
            return 0
        return self.levels[iy][ix]

    def surface(self, ix, iy):
        """Wysokość podłogi w tej kratce (w świecie)."""
        return self.base + self.level(ix, iy) * LEVEL_HEIGHT


def old_map_modes(modes):
    """Tryby mapy zapisanej przed 0.1.3.2 (format 1–3): „każdy na każdego” zawsze, a ctf oznaczało też tdm."""
    return [MODE_DM, *modes] + ([MODE_TDM] if MODE_CTF in modes else [])


class GameMap:
    """Mapa gry: piętra (parter i ewentualnie piętro 1), punkty odrodzenia i bazy oraz wszystko,
    co od mapy zależy – ruch z kolizjami, wysokość podłogi, lot pocisku i szukanie drogi.

    Każdy serwer, bot i klient trzyma własny obiekt mapy i woła jego metody, więc można mieć
    kilka map naraz (np. sprawdzać nową mapę, gdy serwer gra na innej). Obiektu nie zmieniamy
    po utworzeniu – nowa mapa to nowy obiekt.

    W środku każda kratka to „słupek” z listą pełnych odcinków w pionie (lo, hi): podłoga
    z podwyższeniem, ściana, strop piętra. Ruch, grawitacja, strzały i szukanie drogi
    patrzą tylko na te odcinki, więc działają tak samo na parterze, na piętrze i pod stropem.
    """

    def __init__(self, tiles, heights=None, name="Bez nazwy", author="", floors=None, upper=None, modes=None):
        """upper – piętro 1 (słownik tiles/heights/floors) albo lista pięter nad parterem [piętro 1, piętro 2]."""
        self.name, self.author = name, author
        self.stories = [Story(tiles, heights, floors, 0.0, "t")]
        uppers = [] if upper is None else [upper] if isinstance(upper, dict) else list(upper)
        for k, up in enumerate(uppers, 1):
            self.stories.append(Story(up["tiles"], up.get("heights"), up.get("floors"), k * STORY_HEIGHT, "d"))
        ground = self.stories[0]
        self.tiles, self.levels, self.floors = ground.tiles, ground.levels, ground.floors   # parter
        self.height = len(self.tiles)
        self.width = len(self.tiles[0])
        self._build_columns()
        self._nav = None                        # graf drogi dla botów (liczony przy pierwszym szukaniu drogi)
        self._fields = OrderedDict()            # zapamiętane mapy odległości do celów (najnowsze na końcu)
        self._roam_places = None                # podłogi, po których boty wędrują (roam_places)
        self._hive_places = None                # miejsca przy ulach, do których da się dojść (hive_places)
        self._route_points = None               # miejsca okrężnych dróg botów (route_points)
        self._route_fields = {}                 # mapy odległości do tych miejsc (na stałe, poza FIELD_CACHE)
        # punkty odrodzenia: wszystkie (tryb każdy na każdego) i drużynowe (CTF, walka drużynowa); bazy z flagami.
        # Punkt to (x, y, z): środek kratki i wysokość podłogi, na której stoi.
        self.spawn_points = self.cells("Sbp") or self.cells(".")
        self.team_spawns = {TEAM_BROWN: self.cells("b") or self.spawn_points,
                            TEAM_POLAR: self.cells("p") or self.spawn_points}
        self.flag_bases = {}
        for team, ch in ((TEAM_BROWN, "B"), (TEAM_POLAR, "P")):
            found = self.cells(ch)
            if found:
                self.flag_bases[team] = found[0]
        self.hives = [(x, y, z, ch) for ch in HIVE_CHARS for x, y, z in self.cells(ch)]   # ul A, ul B: (x, y, podłoga, znak)
        self.trees = self.cells(TREE_CHAR)      # drzewka: (x, y, podłoga)
        # przedmioty do podniesienia (bronie i beczułki): [(x, y, z, znak)] w stałej kolejności –
        # serwer wysyła w stanie gry, które z nich leżą (lista 0/1 w tej samej kolejności)
        self.items = [(x, y, z, ch) for ch in ITEM_CHARS for x, y, z in self.cells(ch)]
        if modes is None:                       # stara mapa (wersja 1): tryby wg tego, co na niej jest
            modes = old_map_modes([MODE_CTF] if len(self.flag_bases) == 2 else [])
        self.modes = [m for m in MAP_MODES if m in modes]

    @property
    def has_upper(self):
        return len(self.stories) > 1

    def _build_columns(self):
        """Dla każdej kratki: posortowane, połączone odcinki pełne (lo, hi) i podłogi, na których da się stać."""
        self.columns, self.surfaces, self.parapets = [], [], []
        for iy in range(self.height):
            col_row, surf_row, par_row = [], [], []
            for ix in range(self.width):
                raw = []
                tops = []                       # wierzchy murków, uli i drzewek w tej kratce: na nich nikt nie stanie
                for k, st in enumerate(self.stories):
                    ch = st.tiles[iy][ix]
                    if ch == EMPTY_CHAR:
                        continue
                    lo = -_INF if k == 0 else st.base - SLAB
                    if ch in WALL_CHARS:
                        hi, parapet = self.wall_end(k, ix, iy)
                        if parapet:
                            tops.append(hi)
                    else:
                        hi = st.surface(ix, iy)
                        if ch in OBSTACLES:
                            hi += OBSTACLES[ch]
                            tops.append(hi)
                    raw.append((lo, hi))
                raw.sort()
                merged = []
                for lo, hi in raw:
                    if merged and lo <= merged[-1][1]:
                        merged[-1] = (merged[-1][0], max(merged[-1][1], hi))
                    else:
                        merged.append((lo, hi))
                col = tuple(merged)
                surf = []
                for i, (lo, hi) in enumerate(col):
                    if hi >= _INF or hi in tops:
                        continue
                    room = (col[i + 1][0] if i + 1 < len(col) else _INF) - hi
                    if room >= HEADROOM:
                        surf.append(hi)
                col_row.append(col)
                surf_row.append(tuple(surf))
                par_row.append(tuple(tops))
            self.columns.append(col_row)
            self.surfaces.append(surf_row)
            self.parapets.append(par_row)
        self._build_rails()

    def _build_rails(self):
        """Cienkie murki na brzegach dachów: rails[(ix, iy)] = [(dx, dy, x0, y0, x1, y1, lo, hi)] (0.4.0.3).
        Murek stoi w kratce '=', przy tym jej boku (dx, dy), za którym jest przepaść: pusta kratka bez podłogi, na którą da się
        po prostu wejść albo zejść. Przy szczycie schodów sam zostawia więc przejście. Gdy przepaść jest tylko na ukos
        (wewnętrzny róg dachu w kształcie litery L), dx i dy są niezerowe, a w rogu stoi słupek łączący murki sąsiadów."""
        self.rails = {}
        for st in self.stories[1:]:
            for iy, row in enumerate(st.tiles):
                for ix, ch in enumerate(row):
                    if ch != EDGE_CHAR:
                        continue
                    floor = st.surface(ix, iy)
                    drops = [side for side in SIDES if self._drop(st, ix + side[0], iy + side[1], floor)]
                    for dx in (1, -1):
                        for dy in (1, -1):
                            if (st.cell(ix + dx, iy) == st.cell(ix, iy + dy) == EDGE_CHAR
                                    and self._drop(st, ix + dx, iy + dy, floor)):
                                drops.append((dx, dy))
                    if drops:
                        self.rails.setdefault((ix, iy), []).extend(
                            (dx, dy, ix + 1 - EDGE_WIDTH if dx > 0 else ix, iy + 1 - EDGE_WIDTH if dy > 0 else iy,
                             ix + EDGE_WIDTH if dx < 0 else ix + 1, iy + EDGE_WIDTH if dy < 0 else iy + 1,
                             floor, floor + EDGE_HEIGHT) for dx, dy in drops)

    def _drop(self, story, ix, iy, floor):
        """Czy z dachu o wysokości floor spada się na kratkę (ix, iy): jest pusta, nie zasłania jej ściana i nie ma w niej
        podłogi najwyżej o stopień niżej lub wyżej."""
        return (story.cell(ix, iy) == EMPTY_CHAR and not self.solid_at(ix, iy, floor + EDGE_HEIGHT / 2)
                and not any(abs(s - floor) <= STEP_UP for s in self.cell_surfaces(ix, iy)))

    def wall_end(self, k, ix, iy):
        """Dokąd sięga ściana piętra k w kratce (ix, iy): (wysokość, czy to murek). Pod wyższym piętrem albo dachem kończy się
        pod stropem, na najwyższym piętrze i na brzegu mapy idzie do nieba, a bez piętra nad sobą kończy się murkiem."""
        if k == len(self.stories) - 1:
            return _INF, False
        above = self.stories[k + 1]
        if above.tiles[iy][ix] != EMPTY_CHAR:
            return above.base - SLAB, False
        if PARAPET is None or not (0 < ix < self.width - 1 and 0 < iy < self.height - 1):
            return _INF, False
        return above.base + PARAPET, True       # murek: nie da się na niego wejść

    # --- kratki ---------------------------------------------------------
    def cell(self, ix, iy):
        """Znak kratki na parterze."""
        return self.stories[0].cell(ix, iy)

    def level(self, ix, iy):
        """Poziom podłogi kratki na parterze."""
        return self.stories[0].level(ix, iy)

    def column(self, ix, iy):
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return ((-_INF, _INF),)
        return self.columns[iy][ix]

    def parapet_tops(self, ix, iy):
        """Wierzchy murków (ściana bez piętra nad sobą) i uli w kratce, od najniższego; () = nie ma żadnego."""
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return ()
        return self.parapets[iy][ix]

    def cell_surfaces(self, ix, iy):
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return ()
        return self.surfaces[iy][ix]

    def hive_spots(self, hive):
        """Podłogi, z których sięga się do ula hive (element hives): [(x, y, z)] – tam boty podkładają bombę."""
        x, y, z, _ = hive
        spots = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                s = self.surface_in_cell(int(x) + dx, int(y) + dy, z)
                if s is not None and abs(s - z) <= STEP_UP and (dx or dy):
                    spots.append((x + dx, y + dy, s))
        return spots

    def hive_places(self):
        """hive_spots każdego ula, ale tylko te, do których da się dojść ze startów misiów. Liczone raz na mapę."""
        if self._hive_places is None:
            start = self.node_at(*self.spawn_points[0])
            nodes = self.nav_graph()[1]
            reached = {nodes[i] for i, _ in self.walk_from(start)} if start is not None and self.hives else set()
            self._hive_places = [[(x, y, z) for x, y, z in self.hive_spots(h) if (int(x), int(y), z) in reached] or [h[:3]]
                                 for h in self.hives]
        return self._hive_places

    def cells(self, chars):
        """Środki kratek o danych znakach na wszystkich piętrach: [(x, y, z)], z = wysokość podłogi."""
        return [(x + 0.5, y + 0.5, st.surface(x, y)) for st in self.stories
                for y, row in enumerate(st.tiles) for x, ch in enumerate(row) if ch in chars]

    def floor_kind(self, ix, iy, story=0):
        st = self.stories[story]
        if ix < 0 or iy < 0 or ix >= self.width or iy >= self.height:
            return st.floors[0][0] if story else "t"
        return st.floors[iy][ix]

    def max_level(self, story=0):
        st = self.stories[story]
        return max([v for lv, row in zip(st.levels, st.tiles) for v, ch in zip(lv, row) if ch != EMPTY_CHAR] or [0])

    def wall_height(self):
        """Ściany parteru zawsze wyraźnie wyższe niż najwyższe podwyższenie na parterze."""
        return max(3.0, self.max_level() * LEVEL_HEIGHT + 2.5)

    def wall_top(self):
        """Wysokość, do której sięgają ściany „do nieba” (rysowanie w grze)."""
        if not self.has_upper:
            return self.wall_height()
        top = len(self.stories) - 1
        return self.stories[top].base + max(3.0, self.max_level(top) * LEVEL_HEIGHT + 2.5)

    # --- punkty w świecie ----------------------------------------------
    def solid_at(self, x, y, z):
        """True, jeśli punkt (x, y, z) leży w ścianie, w stropie albo poza mapą."""
        return any(lo < z < hi for lo, hi in self.column(int(math.floor(x)), int(math.floor(y))))

    def floor_at(self, x, y, z=None):
        """Wysokość podłogi w punkcie (x, y): najwyższej, na którą da się wejść ze stóp na wysokości z
        (bez z – najwyższej w ogóle)."""
        ix, iy = int(math.floor(x)), int(math.floor(y))
        limit = _INF / 2 if z is None else z + STEP_UP
        best = None
        tops = self.parapet_tops(ix, iy)
        for lo, hi in self.column(ix, iy):
            if hi <= limit and (best is None or hi > best) and hi not in tops:
                best = hi
        return best if best is not None else self.stories[0].surface(ix, iy)

    def ground_height(self, x, y, z=None, r=PLAYER_RADIUS):
        """Najwyższa podłoga pod misiem (bierzemy cztery rogi, żeby nie zapadał się w krawędź)."""
        best = 0.0
        for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            if not self.solid_at(cx, cy, (z if z is not None else _INF / 2) + STEP_UP):
                best = max(best, self.floor_at(cx, cy, z))
        if self.rails and z is not None:        # miś w powietrzu nad murkiem dachu staje na murku
            for *_, hi in self._rails_at(x, y, r):
                if best < hi <= z + RAIL_SLACK:
                    best = hi
        return best

    def _rails_at(self, x, y, r):
        """Murki dachu, które zachodzą na misia stojącego w (x, y) (na dowolnej wysokości)."""
        cells = {(math.floor(cx), math.floor(cy)) for cx in (x - r, x + r) for cy in (y - r, y + r)}
        return [rail for c in cells for rail in self.rails.get(c, ())
                if rail[2] < x + r and x - r < rail[4] and rail[3] < y + r and y - r < rail[5]]

    def _rail_stops(self, x, y, nx, ny, r, z):
        """Czy murek dachu zatrzymuje misia idącego z (x, y) do (nx, ny) ze stopami na wysokości z. Murka, na który miś już
        zachodzi (np. serwer poprawił mu wysokość), nie liczymy – inaczej nie mógłby się ruszyć."""
        ahead = [rail for rail in self._rails_at(nx, ny, r) if rail[6] < z + BEAR_HEIGHT and z + RAIL_SLACK < rail[7]]
        return bool(ahead) and any(rail not in self._rails_at(x, y, r) for rail in ahead)

    def ceiling_height(self, x, y, z, r=PLAYER_RADIUS):
        """Najniższy strop nad stopami misia (na wysokości z) – albo bardzo dużo, gdy nad nim jest niebo."""
        best = _INF
        for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            for lo, hi in self.column(int(math.floor(cx)), int(math.floor(cy))):
                if z <= lo < best:
                    best = lo
        return best

    def surface_in_cell(self, ix, iy, z=None):
        """Podłoga w kratce, na której stanie miś mający stopy na wysokości z (None = najwyższa)."""
        best = None
        limit = _INF if z is None else z + STEP_UP
        for s in self.cell_surfaces(ix, iy):
            if s <= limit:
                best = s
        return best

    def _cell_blocked(self, ix, iy, z):
        tops = self.parapet_tops(ix, iy)
        col = self.column(ix, iy)
        for i, (lo, hi) in enumerate(col):
            if hi > z + STEP_UP and lo < z + BEAR_HEIGHT:
                return True
            if hi in tops and lo < z + BEAR_HEIGHT and (i + 1 == len(col) or z < col[i + 1][0]):
                return True       # na murek ani ul nie da się wejść, wskoczyć ani spaść z góry (po stropie nad ulem – można chodzić)
        return False

    # --- ruch -----------------------------------------------------------
    def _neighbours(self, cx, cy, here):
        """Miejsca (kratka_x, kratka_y, podłoga), na które miś przejdzie z (cx, cy) o podłodze here:
        w górę najwyżej o jeden poziom, w dół z każdej wysokości, pod strop trzeba się zmieścić.
        Wchodząc na stopień, miś stoi już wyżej, ale tyłem jest jeszcze w starej kratce, więc i tam strop musi mu na to pozwolić
        (jak w _can_stand; 0.4.0.2: wcześniej bot próbował wejść np. z poziomu 2 pod stropem na poziom 3 i utykał)."""
        out = []
        ceiling = min((lo for lo, _ in self.column(cx, cy) if lo >= here), default=_INF)
        for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
            if self._cell_blocked(nx, ny, here) or self.rails and self._rail_between(cx, cy, nx, ny, here):
                continue
            land = self.surface_in_cell(nx, ny, here)
            if land is not None and land + BEAR_HEIGHT <= ceiling:
                out.append((nx, ny, land))
        return out

    def _rail_between(self, cx, cy, nx, ny, here):
        """Czy między sąsiednimi kratkami stoi murek dachu, przez który miś ze stopami na wysokości here nie przejdzie bez skoku."""
        dx, dy = nx - cx, ny - cy
        return any((rail[0], rail[1]) == side and rail[6] < here + BEAR_HEIGHT and here + RAIL_SLACK < rail[7]
                   for cell, side in (((cx, cy), (dx, dy)), ((nx, ny), (-dx, -dy))) for rail in self.rails.get(cell, ()))

    def nav_graph(self):
        """Graf drogi liczony raz na mapę: węzeł = podłoga w kratce, krawędź = jeden krok misia.
        Zwraca (numery węzłów, węzły wg numerów, poprzedniki, następniki)."""
        if self._nav is None:
            ids = {}
            for iy in range(self.height):
                for ix in range(self.width):
                    for s in self.cell_surfaces(ix, iy):
                        ids[(ix, iy, s)] = len(ids)
            succ = [[] for _ in ids]
            pred = [[] for _ in ids]
            for (ix, iy, s), i in ids.items():
                for node in self._neighbours(ix, iy, s):
                    j = ids.get(node)
                    if j is not None:
                        succ[i].append(j)
                        pred[j].append(i)
            self._nav = (ids, list(ids), pred, succ)
        return self._nav

    FIELD_CACHE = 48                            # tyle map odległości pamiętamy (flagi, bazy, ostatnie cele)

    def distance_field(self, goals):
        """Mapa odległości (w krokach) od każdego węzła do najbliższego z celów `goals` (krotka numerów
        węzłów); -1 = stamtąd nie da się dojść. Jedno przejście BFS „od celu”, wspólne dla wszystkich
        botów biegnących w to samo miejsce – zapamiętane, bo graf mapy się nie zmienia."""
        field = self._route_fields.get(goals)
        if field is not None:
            return field
        field = self._fields.get(goals)
        if field is not None:
            self._fields.move_to_end(goals)
            return field
        ids, _, pred, _ = self.nav_graph()
        field = [-1] * len(ids)
        queue = list(goals)
        for g in goals:
            field[g] = 0
        i = 0
        while i < len(queue):
            cur = queue[i]
            i += 1
            d = field[cur] + 1
            for p in pred[cur]:
                if field[p] < 0:
                    field[p] = d
                    queue.append(p)
        self._fields[goals] = field
        if len(self._fields) > self.FIELD_CACHE:
            self._fields.popitem(last=False)
        return field

    def roam_places(self):
        """Podłogi, między którymi wędrują boty: (wszystkie [(x, y, z)], te same podzielone na piętra, wagi pięter).
        Liczone raz na mapę, wspólne dla wszystkich botów (0.2.1.4; wcześniej każdy bot liczył je sam)."""
        if self._roam_places is None:
            cells = [(x + 0.5, y + 0.5, s) for y in range(self.height) for x in range(self.width)
                     for s in self.cell_surfaces(x, y)]
            by_story = {}
            for c in cells:
                by_story.setdefault(min(len(self.stories) - 1, int((c[2] + 0.01) // STORY_HEIGHT)), []).append(c)
            stories = list(by_story.values())
            self._roam_places = cells, stories, [math.sqrt(len(c)) for c in stories]
        return self._roam_places

    ROUTE_POINTS = 14                           # tyle miejsc na mapie, przez które bot może pójść okrężną drogą

    def route_points(self):
        """Miejsca rozrzucone po całej mapie razem z mapami odległości do nich: [(numer węzła, mapa odległości)].
        Boty wybierają przez nie różne drogi do tego samego celu. Liczone raz na mapę (przy starcie serwera
        i zmianie mapy), więc w czasie gry wybór drogi to tylko kilka odczytów z tablic."""
        if self._route_points is None:
            nodes = self.nav_graph()[1]
            rng = random.Random(len(nodes))     # własny generator: te same punkty przy każdym uruchomieniu
            rest = rng.sample(range(len(nodes)), min(400, len(nodes)))
            picked = []
            while rest and len(picked) < self.ROUTE_POINTS:   # każdy następny punkt jak najdalej od wybranych
                best = max(rest, key=lambda i: min((abs(nodes[i][0] - nodes[j][0]) + abs(nodes[i][1] - nodes[j][1])
                                                    + 3 * abs(nodes[i][2] - nodes[j][2]) for j in picked), default=0))
                rest.remove(best)
                picked.append(best)
            # distance_field zapamiętuje mapy w _fields – te trzymamy osobno, żeby nie wypychały map flag i baz
            fields, self._fields = self._fields, OrderedDict()
            self._route_points = [(i, self.distance_field((i,))) for i in picked]
            self._fields = fields
            self._route_fields = {(i,): field for i, field in self._route_points}
        return self._route_points

    def node_at(self, x, y, z=None):
        """Numer węzła grafu drogi pod misiem albo None (np. miś przyciśnięty do rogu ściany)."""
        ix, iy = int(x), int(y)
        return self.nav_graph()[0].get((ix, iy, self.surface_in_cell(ix, iy, z)))

    def walk_from(self, start, limit=None):
        """Miejsca, do których da się dojść z węzła start, od najbliższych: kolejne (numer węzła, liczba kroków).
        limit – najwyżej tyle kroków. Boty szukają tak najbliższej broni i beczułki (0.2.2.0)."""
        succ = self.nav_graph()[3]
        seen, queue = {start}, deque([(start, 0)])
        while queue:
            cur, steps = queue.popleft()
            yield cur, steps
            if limit is not None and steps >= limit:
                continue
            for j in succ[cur]:
                if j not in seen:
                    seen.add(j)
                    queue.append((j, steps + 1))

    def find_path(self, sx, sy, tx, ty, sz=None, tz=None, taste=None):
        """Najkrótsza droga po kratkach mapy z uwzględnieniem schodów i pięter: w górę można wejść
        najwyżej o jeden poziom, w dół zeskoczyć z każdej wysokości, pod strop trzeba się zmieścić.
        sz / tz – wysokość stóp na starcie i w celu (ważne na mapach z piętrem).
        Zwraca listę środków kratek od startu do celu (bez startowej) albo [].
        Liczy mapę odległości od celu (distance_field, zapamiętaną) i schodzi po niej z kratki startu.
        taste – „gust” bota (liczba): gdy kilka dróg jest równie krótkich, każdy gust skręca w innym miejscu,
        zawsze tak samo dla tej samej liczby (droga nie skacze przy przeliczaniu). None = jak dawniej."""
        scx, scy, gcx, gcy = int(sx), int(sy), int(tx), int(ty)
        s0 = self.surface_in_cell(scx, scy, sz)
        if s0 is None:                          # start w ścianie (np. bot przyciśnięty do rogu)
            s0 = sz if sz is not None else self.stories[0].surface(scx, scy)
        g0 = self.surface_in_cell(gcx, gcy, tz)
        if (scx, scy) == (gcx, gcy) and (g0 is None or abs(g0 - s0) < 0.01):
            return [(tx, ty)]
        ids, nodes, _, succ = self.nav_graph()
        goals = tuple(ids[(gcx, gcy, s)] for s in self.cell_surfaces(gcx, gcy) if g0 is None or abs(s - g0) < 0.01)
        if not goals:
            return []
        field = self.distance_field(goals)
        cur = ids.get((scx, scy, s0))
        if cur is not None:
            if field[cur] < 0:
                return []
            if field[cur] == 0:
                return [(tx, ty)]
            steps = succ[cur]
        else:                                   # start poza grafem: pierwszy krok liczymy na miejscu
            steps = [ids[n] for n in self._neighbours(scx, scy, s0) if n in ids]
        path = []
        cx, cy = scx, scy
        while True:
            best = None
            for j in steps:
                if field[j] >= 0 and (best is None or field[j] < field[best]):
                    best = j
            if taste is not None and best is not None:
                # kierunek (wzdłuż x albo y) wspólny dla kwadratu 4x4 kratki – bez zygzaków co krok
                along_x = hash((taste, cx >> 2, cy >> 2)) >> 7 & 1
                for j in steps:
                    if field[j] == field[best] and (nodes[j][1] == cy) == along_x:
                        best = j
                        break
            if best is None:
                return []
            nx, ny, _ = nodes[best]
            path.append((nx + 0.5, ny + 0.5))
            cx, cy = nx, ny
            if field[best] == 0:
                break
            steps = succ[best]
        path[-1] = (tx, ty)
        return path

    def _blocked(self, x, y, r, z):
        for cx, cy in ((x - r, y - r), (x + r, y - r), (x - r, y + r), (x + r, y + r)):
            if self._cell_blocked(int(math.floor(cx)), int(math.floor(cy)), z):
                return True
        return False

    def move_with_collision(self, x, y, dx, dy, z=None, r=PLAYER_RADIUS):
        """Przesuwa misia osobno w osi X i Y, żeby ślizgał się po ścianach.
        z = wysokość stóp: zbyt wysoki stopień (bez skoku) i za niski strop też blokują ruch."""
        if z is None:
            z = self.ground_height(x, y, None, r)
        if self._can_stand(x + dx, y, r, z) and not (self.rails and self._rail_stops(x, y, x + dx, y, r, z)):
            x += dx
        if self._can_stand(x, y + dy, r, z) and not (self.rails and self._rail_stops(x, y, x, y + dy, r, z)):
            y += dy
        return x, y

    def _can_stand(self, x, y, r, z):
        """Czy miś ze stopami na wysokości z może stanąć w (x, y). 0.4.0.2: gdy wchodzi przy tym na stopień, musi się zmieścić
        pod stropem także wyżej. Wcześniej wchodził na schody tuż przy niskim stropie i nie mógł się stamtąd ruszyć."""
        if self._blocked(x, y, r, z):
            return False
        ground = self.ground_height(x, y, z, r)
        return ground <= z or not self._blocked(x, y, r, ground)

    # --- promienie i strzały ----------------------------------------------
    def cast_ray(self, ox, oy, angle, max_dist=MAX_SHOT_RANGE):
        """Algorytm DDA: odległość do pierwszej ściany wzdłuż promienia.

        Zwraca (dystans, strona, kratka_x, kratka_y, punkt_trafienia_na_ścianie 0..1).
        strona = 0 gdy trafiona ściana pionowa (oś X), 1 gdy pozioma (oś Y).
        """
        dir_x, dir_y = math.cos(angle), math.sin(angle)
        map_x, map_y = int(ox), int(oy)
        delta_x = abs(1.0 / dir_x) if dir_x != 0 else 1e30
        delta_y = abs(1.0 / dir_y) if dir_y != 0 else 1e30
        if dir_x < 0:
            step_x, side_x = -1, (ox - map_x) * delta_x
        else:
            step_x, side_x = 1, (map_x + 1.0 - ox) * delta_x
        if dir_y < 0:
            step_y, side_y = -1, (oy - map_y) * delta_y
        else:
            step_y, side_y = 1, (map_y + 1.0 - oy) * delta_y
        side = 0
        dist = 0.0
        while dist < max_dist:
            if side_x < side_y:
                dist = side_x
                side_x += delta_x
                map_x += step_x
                side = 0
            else:
                dist = side_y
                side_y += delta_y
                map_y += step_y
                side = 1
            if self.cell(map_x, map_y) in WALL_CHARS:
                if side == 0:
                    hit = oy + dist * dir_y
                else:
                    hit = ox + dist * dir_x
                return dist, side, map_x, map_y, hit - math.floor(hit)
        return max_dist, 0, map_x, map_y, 0.0

    def trace_shot(self, ox, oy, oz, angle, pitch, max_dist=MAX_SHOT_RANGE):
        """Lot pocisku w 3D: zwraca odległość (w poziomie), na której pocisk trafi
        w ścianę, w bok/wierzch podwyższenia podłogi, w murek dachu albo w strop piętra (od dołu lub od góry)."""
        dir_x, dir_y = math.cos(angle), math.sin(angle)
        slope = math.tan(pitch)
        map_x, map_y = int(math.floor(ox)), int(math.floor(oy))
        delta_x = abs(1.0 / dir_x) if dir_x != 0 else 1e30
        delta_y = abs(1.0 / dir_y) if dir_y != 0 else 1e30
        if dir_x < 0:
            step_x, side_x = -1, (ox - map_x) * delta_x
        else:
            step_x, side_x = 1, (map_x + 1.0 - ox) * delta_x
        if dir_y < 0:
            step_y, side_y = -1, (oy - map_y) * delta_y
        else:
            step_y, side_y = 1, (map_y + 1.0 - oy) * delta_y
        t0 = 0.0
        while t0 < max_dist:
            t1 = min(side_x, side_y, max_dist)
            h0, h1 = oz + slope * t0, oz + slope * t1
            best = None
            for lo, hi in self.column(map_x, map_y):
                if lo < h0 < hi:
                    return t0                                       # ściana albo bok podwyższenia / stropu
                if h0 >= hi > h1:                                   # z góry na wierzch podłogi
                    t = t0 + (h0 - hi) / (h0 - h1) * (t1 - t0)
                elif h0 <= lo < h1:                                 # z dołu w spód stropu
                    t = t0 + (lo - h0) / (h1 - h0) * (t1 - t0)
                else:
                    continue
                if best is None or t < best:
                    best = t
            if self.rails:
                for _, _, x0, y0, x1, y1, lo, hi in self.rails.get((map_x, map_y), ()):
                    near, far = t0, t1                              # odcinek lotu wewnątrz murka dachu
                    for o, d, a, b in ((ox, dir_x, x0, x1), (oy, dir_y, y0, y1), (oz, slope, lo, hi)):
                        if abs(d) < 1e-12:
                            if not a < o < b:
                                far = -1.0
                        else:
                            ta, tb = (a - o) / d, (b - o) / d
                            near, far = max(near, min(ta, tb)), min(far, max(ta, tb))
                    if near < far and (best is None or near < best):
                        best = near
            if best is not None:
                return best
            t0 = t1
            if side_x < side_y:
                side_x += delta_x
                map_x += step_x
            else:
                side_y += delta_y
                map_y += step_y
        return max_dist

    # --- zapis i odczyt ---------------------------------------------------
    @property
    def format_version(self):
        """Najstarszy format, w którym da się zapisać tę mapę: 10 tylko z drzewkami, 9 z trawą na piętrze, 8 z dachem, 7 z betonową ścianą, inaczej 6."""
        if any(TREE_CHAR in row for st in self.stories for row in st.tiles):
            return MAP_VERSION
        if any("t" in kinds for st in self.stories[1:] for kinds in st.floors):
            return GRASS_MAP_VERSION
        if self.has_roofs:
            return ROOF_MAP_VERSION
        concrete = any(CONCRETE_CHAR in row for st in self.stories for row in st.tiles)
        return CONCRETE_MAP_VERSION if concrete else PLAIN_MAP_VERSION

    @property
    def has_roofs(self):
        return len(self.stories) > MAX_STORIES or any(
            EDGE_CHAR in row or any(ch in ROOF_CHARS for ch in kinds)
            for st in self.stories[1:] for row, kinds in zip(st.tiles, st.floors))

    def to_dict(self):
        """Mapa w formacie pliku: lista pięter i dokładne tryby gry."""
        stories = [{"tiles": st.tiles,
                    "heights": ["".join(str(v) for v in row) for row in st.levels],
                    "floors": ["".join(row) for row in st.floors]} for st in self.stories]
        return {"format": MAP_FORMAT, "version": self.format_version, "name": self.name, "author": self.author,
                "width": self.width, "height": self.height, "modes": list(self.modes), "stories": stories}

    @classmethod
    def from_dict(cls, data):
        """Tworzy mapę z danych (plik .json albo mapa pobrana z serwera); sprawdza poprawność.

        Wersja 1 (do 0.0.2.7): siatki "tiles"/"heights"/"floors" na wierzchu – sam parter.
        Wersja 2 (od 0.0.3.0): "stories" – lista pięter (parter, piętro 1) i "modes" – tryby gry.
        Wersja 3 (od 0.0.6.0): jak 2, ale na kratkach może leżeć broń ('G' – strzelba).
        Wersja 4 (od 0.1.3.2): "modes" to dokładnie tryby zaznaczone przez autora. W starszych mapach „każdy na
        każdego” był zawsze, a mapa z flagami nadawała się też do walki drużynowej – patrz old_map_modes.
        Wersja 5 (od 0.2.2.0): jak 4, ale na kratkach mogą też leżeć beczułki ('+').
        Wersja 6 (od 0.3.0.0): jak 5, ale mogą też stać ule ('1' = A, '2' = B).
        Wersja 7 (od 0.4.0.1): jak 6, ale ściany mogą też być z betonu ('C').
        Wersja 8 (od 0.4.0.2): jak 7, ale mogą też być dachy: podłogi 'r' i 'a', murek '=' i czwarty poziom na same dachy.
        Wersja 9 (od 0.4.0.6): jak 8, ale na piętrach może też być trawa ('t').
        Wersja 10 (od 0.5.1.0): jak 9, ale mogą też stać drzewka ('T').
        Mapy z wersji nowszej niż ta gra są odrzucane z czytelnym komunikatem, zamiast wczytać je po cichu źle."""
        if not isinstance(data, dict):
            raise ValueError("to nie jest plik mapy")
        version = data.get("version", 1)
        if not isinstance(version, int) or version < 1:
            raise ValueError("zły numer wersji mapy")
        if version > MAP_VERSION:
            raise ValueError(f"ta mapa jest z nowszej wersji gry (format {version}) – zaktualizuj Miśki LL")
        if version == 1:
            stories, modes = [data], None
        else:
            stories, modes = data.get("stories"), data.get("modes")
            if not isinstance(stories, list) or not stories or not all(isinstance(s, dict) for s in stories):
                raise ValueError("brak listy pięter 'stories'")
            if len(stories) > MAX_STORIES + 1:
                raise ValueError(f"mapa ma {len(stories)} poziomów – ta wersja gry obsługuje parter, piętro 1, piętro 2 i dachy nad nim")
            if modes is not None and (not isinstance(modes, list) or not all(isinstance(m, str) for m in modes)):
                raise ValueError("pole 'modes' musi być listą trybów gry")
            if modes is not None and version < 4:
                modes = old_map_modes(modes)
        parsed = []
        size = None
        for k, story in enumerate(stories):
            only_roofs = k == MAX_STORIES
            where = "" if k == 0 else " (dachy nad piętrem 2)" if only_roofs else f" (piętro {k})"
            tiles = story.get("tiles")
            if not isinstance(tiles, list) or not tiles or not all(isinstance(r, str) for r in tiles):
                raise ValueError("brak siatki 'tiles'" + where)
            w, h = len(tiles[0]), len(tiles)
            if size is None:
                if not (MIN_MAP_SIZE <= w <= MAX_MAP_SIZE and MIN_MAP_SIZE <= h <= MAX_MAP_SIZE) \
                        or any(len(r) != w for r in tiles):
                    raise ValueError(f"siatka musi być prostokątem od {MIN_MAP_SIZE}x{MIN_MAP_SIZE} "
                                     f"do {MAX_MAP_SIZE}x{MAX_MAP_SIZE}")
                size = (w, h)
            elif (w, h) != size or any(len(r) != w for r in tiles):
                raise ValueError("piętro musi mieć ten sam rozmiar co parter")
            allowed = TILE_CHARS + (EMPTY_CHAR + EDGE_CHAR if k else "")
            # obwódka mapy zawsze jest ścianą (także na piętrze – ściany brzegowe idą do góry)
            tiles = [row if 0 < y < h - 1 else "#" * w for y, row in enumerate(tiles)]
            tiles = ["#" + row[1:-1] + "#" for row in tiles]
            if only_roofs and any(ch in WALL_CHARS + TREE_CHAR for row in tiles[1:-1] for ch in row[1:-1]):
                raise ValueError("nad piętrem 2 mogą być tylko dachy, bez ścian i drzewek")
            bad = {ch for row in tiles for ch in row} - set(allowed)
            if bad:
                raise ValueError(f"nieznane znaki na mapie{where}: {''.join(sorted(bad))}")
            heights = story.get("heights")
            if heights is not None:
                if not isinstance(heights, list) or len(heights) != h or any(
                        not isinstance(r, str) or len(r) != w or any(c not in "0123456" for c in r) for r in heights):
                    raise ValueError("siatka 'heights' musi mieć ten sam rozmiar i cyfry 0–6" + where)
                if only_roofs and any(c != "0" for r in heights for c in r):
                    raise ValueError("nad piętrem 2 mogą być tylko płaskie dachy, bez podwyższeń")
            floors = story.get("floors")
            kinds = UPPER_FLOOR_CHARS if k else FLOOR_CHARS
            if floors is not None:
                if not isinstance(floors, list) or len(floors) != h or any(
                        not isinstance(r, str) or len(r) != w or any(c not in kinds for c in r) for r in floors):
                    raise ValueError(f"siatka 'floors' musi mieć ten sam rozmiar i znaki {', '.join(kinds)}" + where)
            parsed.append({"tiles": tiles, "heights": heights, "floors": floors})
        ground = parsed[0]
        return cls(ground["tiles"], ground["heights"], clean_text(data.get("name") or "", 40) or "Bez nazwy",
                   clean_text(data.get("author") or "", 40), ground["floors"],
                   parsed[1:] or None, modes)


def keep_apart(x, y, z, others, min_dist=BEAR_SPACING):
    """Odsuwa misia od innych misiów, żeby nie wchodziły na siebie (i kamera nie wchodziła w futro).

    others: [(x, y, z)] pozostałych żywych misiów. Zwraca nową pozycję (bez sprawdzania ścian –
    przesunięcie trzeba potem przepuścić przez move_with_collision)."""
    for ox, oy, oz in others:
        if abs(oz - z) >= BEAR_HEIGHT:
            continue                      # jeden nad drugim (piętra) – nie przeszkadzają sobie
        ddx, ddy = x - ox, y - oy
        d = math.hypot(ddx, ddy)
        if 1e-6 < d < min_dist:
            k = (min_dist - d) / d
            x, y = x + ddx * k, y + ddy * k
    return x, y


def ray_circle_distance(ox, oy, angle, cx, cy, radius):
    """Odległość wzdłuż promienia do okręgu (gracza) albo None, gdy pudło."""
    dx, dy = math.cos(angle), math.sin(angle)
    fx, fy = cx - ox, cy - oy
    t = fx * dx + fy * dy          # rzut środka okręgu na promień
    if t < 0:
        return None
    closest_sq = (fx * fx + fy * fy) - t * t
    if closest_sq > radius * radius:
        return None
    return t - math.sqrt(radius * radius - closest_sq)


def smoke_size(age):
    """(promień, gęstość 0–1) chmury mgiełki, która ma age sekund."""
    grow = 1.0 - (1.0 - min(1.0, max(0.0, age) / SMOKE_GROW)) ** 2
    return SMOKE_RADIUS * (0.25 + 0.75 * grow), max(0.0, min(1.0, (SMOKE_LIFE - age) / SMOKE_FADE))


def smoke_hides(clouds, ax, ay, ah, bx, by, bh):
    """Czy mgiełka zasłania punkt b przed okiem w punkcie a (h – wysokość). clouds: [(x, y, wysokość środka, wiek)].
    Tak samo liczą to boty na serwerze i gra (nick nad misiem)."""
    dx, dy, dh = bx - ax, by - ay, bh - ah
    dist = math.sqrt(dx * dx + dy * dy + dh * dh)
    if dist < SMOKE_CLOSE:
        return False
    dx, dy, dh = dx / dist, dy / dist, dh / dist
    depth = 0.0
    for x, y, h, age in clouds:
        radius, strength = smoke_size(age)
        radius *= 0.85                                   # brzeg chmury jest rzadki
        ox, oy, oh = x - ax, y - ay, h - ah
        along = ox * dx + oy * dy + oh * dh
        half = radius * radius - (ox * ox + oy * oy + oh * oh - along * along)
        if half > 0.0:
            half = math.sqrt(half)
            depth += max(0.0, min(dist, along + half) - max(0.0, along - half)) * strength
    return depth >= SMOKE_DEPTH


def pellet_offsets(seed, count=SHOTGUN_PELLETS, spread=SHOTGUN_SPREAD):
    """Kierunki kulek śrutu jednego strzału: [(odchylenie kąta, odchylenie pochylenia)] w radianach.

    Liczone z numeru strzału (seed), więc serwer i każdy klient dostają te same kierunki, a w stanie
    gry wystarczy wysłać sam numer i odległości. Pierwsza kulka leci prosto, reszta równo po kole
    (z odrobiną losowości), więc z bliska trafiają wszystkie, a z daleka coraz mniej."""
    rng = random.Random(int(seed))
    out = [(0.0, 0.0)]
    rest = count - 1
    for i in range(rest):
        ang = 2 * math.pi * (i + rng.uniform(-0.3, 0.3)) / max(rest, 1)
        r = spread * math.sqrt(rng.uniform(0.15, 1.0))
        out.append((r * math.cos(ang), r * math.sin(ang)))
    return out[:count]


def pellet_damage(dist):
    """Obrażenia jednej kulki śrutu na danej odległości: pełne z bliska, potem mocno spadają."""
    if dist <= SHOTGUN_FULL_RANGE:
        return SHOTGUN_PELLET_DAMAGE
    if dist >= SHOTGUN_FALLOFF_END:
        return SHOTGUN_MIN_DAMAGE
    k = (dist - SHOTGUN_FULL_RANGE) / (SHOTGUN_FALLOFF_END - SHOTGUN_FULL_RANGE)
    return max(SHOTGUN_MIN_DAMAGE, int(round(SHOTGUN_PELLET_DAMAGE - k * (SHOTGUN_PELLET_DAMAGE - SHOTGUN_MIN_DAMAGE))))


# --- Mapa przez sieć: skrót, kawałki, pobieranie ------------------------
# Serwer nie wysyła już całej mapy w powitaniu (13 KB i więcej w jednym pakiecie UDP).
# Zamiast tego podaje jej nazwę i skrót SHA-256 ("map"), a klient, który takiej mapy
# jeszcze nie ma u siebie, prosi o brakujące kawałki ("mapget") i dostaje je ("mapcz").
# Kawałki to mapa spakowana zlib, pocięta po MAP_CHUNK bajtów i zapisana base64,
# więc każdy pakiet mieści się w jednej ramce sieci (bez fragmentów IP).
MAP_CHUNK = 900            # bajtów spakowanej mapy w jednym pakiecie (base64 ~1200 B)
MAP_REQUEST_PARTS = 8      # o ile kawałków naraz klient prosi serwer
MAP_REQUEST_EVERY = 0.25   # co tyle sekund klient ponawia prośbę o brakujące kawałki
MAX_MAP_BYTES = 512 * 1024  # górna granica rozmiaru mapy (zabezpieczenie przed złym pakietem)


def map_bytes(game_map):
    """Mapa jako bajty JSON w stałej postaci – od nich liczony jest skrót mapy."""
    return json.dumps(game_map.to_dict(), ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")


def map_hash(data):
    return hashlib.sha256(data).hexdigest()


class MapPackage:
    """Mapa przygotowana przez serwer do wysłania: skrót, rozmiar i spakowane kawałki."""

    def __init__(self, game_map):
        raw = map_bytes(game_map)
        self.name = game_map.name
        self.format = game_map.format_version
        self.sha = map_hash(raw)
        self.size = len(raw)
        packed = zlib.compress(raw, 9)
        self.parts = [base64.b64encode(packed[i:i + MAP_CHUNK]).decode("ascii")
                      for i in range(0, len(packed), MAP_CHUNK)] or [""]

    def info(self):
        """Krótka wiadomość "map": wystarczy, żeby klient sprawdził, czy ma już tę mapę."""
        return {"t": "map", "name": self.name, "sha": self.sha, "size": self.size, "n": len(self.parts)}

    def chunk(self, i):
        return {"t": "mapcz", "sha": self.sha, "i": i, "n": len(self.parts), "d": self.parts[i]}


def clean_text(text, limit):
    """Napis z sieci albo z pliku mapy do pokazania w grze: tylko znaki drukowalne, bez < > (Ursina czyta
    „<red>”, „<scale:…>” itp. jako znaczniki wyglądu) i przycięty do `limit` znaków."""
    return "".join(ch for ch in str(text) if ch.isprintable() and ch not in "<>").strip()[:limit]


CHAT_LIMIT = 100           # tyle znaków ma najwyżej wiadomość gracza (0.3.0.27)


def chat_text(text):
    """Wiadomość gracza w jednej postaci na serwerze i w grze: jak clean_text, z pojedynczymi spacjami i bez znaków
    doczepianych do liter (ich stos zasłaniałby pół ekranu); „ą” z dwóch znaków = „ą” z jednego."""
    text = unicodedata.normalize("NFC", str(text)[:CHAT_LIMIT * 4])
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return clean_text(" ".join(text.split()), CHAT_LIMIT)


class MapDownload:
    """Pobieranie mapy po stronie klienta (gra i bot.py): pamięta, które kawałki już są,
    mówi, o które poprosić, a na końcu skleja je i sprawdza skrót."""

    def __init__(self, info):
        self.name = clean_text(info.get("name") or "", 40)
        self.sha = str(info.get("sha") or "")
        self.size = int(info.get("size") or 0)
        self.count = int(info.get("n") or 0)
        if len(self.sha) != 64 or not 0 < self.size <= MAX_MAP_BYTES or not 0 < self.count <= MAX_MAP_BYTES // 100:
            raise ValueError("zły opis mapy")
        self.parts = {}
        self.next_request = 0.0

    @property
    def progress(self):
        return len(self.parts) / self.count

    def missing(self, limit=MAP_REQUEST_PARTS):
        return [i for i in range(self.count) if i not in self.parts][:limit]

    def request(self, now):
        """Wiadomość z prośbą o kolejne brakujące kawałki albo None, jeśli jeszcze za wcześnie."""
        if now < self.next_request:
            return None
        self.next_request = now + MAP_REQUEST_EVERY
        return {"t": "mapget", "sha": self.sha, "i": self.missing()}

    def add(self, msg):
        """Przyjmuje kawałek; zwraca True, gdy mapa jest już kompletna."""
        i = msg.get("i")
        if msg.get("sha") != self.sha or not isinstance(i, int) or not 0 <= i < self.count:
            return False
        try:
            self.parts[i] = base64.b64decode(str(msg.get("d", "")), validate=True)
        except ValueError:
            return False
        return len(self.parts) == self.count

    def result(self):
        """Sklejona mapa jako bajty JSON (sprawdzone skrótem) albo None, gdy coś się nie zgadza."""
        try:
            d = zlib.decompressobj()
            raw = d.decompress(b"".join(self.parts[i] for i in range(self.count)), MAX_MAP_BYTES + 1)
        except (zlib.error, KeyError):
            raw = None
        if raw is None or len(raw) != self.size or map_hash(raw) != self.sha:
            self.parts = {}                  # coś przyszło uszkodzone – pobieramy od nowa
            return None
        return raw


# --- Protokół: JSON w datagramach UDP -----------------------------------
# 0.0.6.25: duże wiadomości (stan gry) są pakowane zlib. Stan z 8 i więcej misiami miał 1,7–4,4 KB, a sieć
# przenosi w jednym kawałku najwyżej ~1470 B: większy pakiet dzielił się na 2–3 części i ginął cały, gdy zginęła
# choć jedna (Wi-Fi!). Spakowany ma 0,5–1,2 KB. Spakowana wiadomość zaczyna się od bajtu 0x78 („x”),
# zwykła od „{” – decode rozpoznaje to sam.
PACK_FROM = 600            # mniejsze wiadomości idą bez pakowania (i tak mieszczą się w jednym kawałku)
UNPACK_LIMIT = 256 * 1024  # najwięcej bajtów po rozpakowaniu (zepsuty pakiet nie zapcha pamięci)
SOCKET_BUFFER = 1 << 20    # bufor gniazda UDP: zapas na pakiety, gdy gra na chwilę się zatnie


# Kolejność pól misia w stanie gry (0.0.6.33): serwer wysyła każdego misia jako listę wartości w tej kolejności
# zamiast słownika – nazwy pól nie lecą już w każdym ticku. Odbiorca składa słownik z powrotem (player_from_list).
PLAYER_FIELDS = ("id", "n", "tm", "x", "y", "a", "z", "p", "hp", "al", "sp", "s", "d", "c", "b", "w", "ow", "am", "rs")


# 0.1.0.1: pola, które zmieniają się rzadko (nick, wynik, bot, bronie i amunicja). Serwer wysyła je tylko przez kilka
# stanów po zmianie i co 0,5 s; w pozostałych stanach miś jest krótką listą PLAYER_FAST (odbiorca pamięta resztę).
PLAYER_SLOW = ("n", "s", "d", "c", "b", "ow", "am")
PLAYER_FAST = tuple(f for f in PLAYER_FIELDS if f not in PLAYER_SLOW)


def player_from_list(row):
    """Miś ze stanu gry jako słownik: pełna lista (PLAYER_FIELDS) albo krótka (PLAYER_FAST – bez pól z PLAYER_SLOW);
    zła lista -> ValueError."""
    if isinstance(row, list) and len(row) == len(PLAYER_FIELDS):
        return dict(zip(PLAYER_FIELDS, row))
    if isinstance(row, list) and len(row) == len(PLAYER_FAST):
        return dict(zip(PLAYER_FAST, row))
    raise ValueError("zły miś w stanie gry")


# 0.1.0.1: strzał w stanie gry to lista w tej kolejności, a na końcu – tylko gdy broń ma dodatkowe pola (pompka,
# bazia) – słownik z nimi. Wcześniej słownik z nazwami wszystkich pól w każdym stanie.
SHOT_FIELDS = ("o", "x", "y", "z", "a", "p", "d", "h", "w", "n")


def shot_to_list(shot):
    row = [shot.get(f, 0) for f in SHOT_FIELDS]
    extra = {k: v for k, v in shot.items() if k not in SHOT_FIELDS}
    return row + [extra] if extra else row


def shot_from_list(row):
    """Strzał ze stanu gry jako słownik; zła lista -> ValueError."""
    if not isinstance(row, list) or len(row) not in (len(SHOT_FIELDS), len(SHOT_FIELDS) + 1):
        raise ValueError("zły strzał w stanie gry")
    shot = dict(zip(SHOT_FIELDS, row))
    if len(row) > len(SHOT_FIELDS):
        if not isinstance(row[-1], dict):
            raise ValueError("zły strzał w stanie gry")
        shot.update({k: v for k, v in row[-1].items() if k not in SHOT_FIELDS})
    return shot


def encode(msg):
    return json.dumps(msg, separators=(",", ":")).encode("utf-8")


def encode_packed(msg):
    """Jak encode, ale duża wiadomość jest spakowana zlib (rozpakowuje ją decode)."""
    data = encode(msg)
    return zlib.compress(data, 6) if len(data) >= PACK_FROM else data


def parse_json(text):
    """json.loads, które zły tekst zgłasza zawsze jako ValueError – także tysiące zagnieżdżonych nawiasów (0.3.0.13;
    Python rzuca wtedy RecursionError, na który wczytywanie plików nie było przygotowane)."""
    try:
        return json.loads(text)
    except RecursionError:
        raise ValueError("za dużo zagnieżdżonych nawiasów") from None


def read_json(path):
    """Dane z pliku .json. Brak pliku = OSError, zepsuty plik = ValueError."""
    with open(path, encoding="utf-8") as f:
        return parse_json(f.read())


def write_file(path, data):
    """Bezpieczny zapis całego pliku (tekst albo bajty): najpierw plik tymczasowy obok, potem podmiana – przerwany zapis nie
    psuje starego pliku. Zakłada brakujące foldery, dowiązanie zostaje dowiązaniem. Błąd zapisu = OSError."""
    path = os.path.realpath(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    try:
        with open(tmp, "wb") if isinstance(data, bytes) else open(tmp, "w", encoding="utf-8") as f:
            f.write(data)
        if os.path.exists(path):
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def write_json(path, data, indent=None):
    write_file(path, json.dumps(data, ensure_ascii=False, indent=indent))


def decode(data, unpack_limit=UNPACK_LIMIT):
    """Wiadomość z pakietu (słownik) albo None, gdy pakiet jest zepsuty – nigdy nie rzuca wyjątku. 0.2.1.0: także dla JSON-a
    z tysiącami zagnieżdżonych nawiasów (RecursionError). unpack_limit – najwięcej bajtów po rozpakowaniu."""
    try:
        if data[:1] == b"x":
            d = zlib.decompressobj()
            data = d.decompress(data, unpack_limit)
            if d.unconsumed_tail:
                return None
        msg = parse_json(data.decode("utf-8"))
        return msg if isinstance(msg, dict) else None
    except (ValueError, zlib.error):
        return None


def enlarge_buffers(sock):
    """Większy bufor odbioru i wysyłki gniazda UDP (Windows ma domyślnie mały: kilka spóźnionych
    pakietów i następne przepadały). System może dać mniej – wtedy zostaje to, co da."""
    for opt in (socket.SO_RCVBUF, socket.SO_SNDBUF):
        try:
            sock.setsockopt(socket.SOL_SOCKET, opt, SOCKET_BUFFER)
        except OSError:
            pass


SIO_UDP_CONNRESET = 0x9800000C   # _WSAIOW(IOC_VENDOR, 12)
SIO_UDP_NETRESET = 0x9800000F    # _WSAIOW(IOC_VENDOR, 15)


def quiet_udp_errors(sock):
    """Windows (0.1.0.0, problem 27): gniazdo UDP nie zgłasza błędami komunikatów ICMP („port nieosiągalny”
    po wyjściu gracza, „czas życia pakietu minął”). Bez tego recvfrom rzuca ConnectionResetError / WSAENETRESET,
    choć z gniazdem wszystko jest w porządku. To tylko dodatek – pętle i tak łapią OSError.
    socket.ioctl w Pythonie nie przyjmuje tych kodów, więc wołamy WSAIoctl przez ctypes."""
    if sys.platform != "win32":
        return
    try:
        import ctypes
        from ctypes import wintypes
        ws2 = ctypes.windll.ws2_32
        ws2.WSAIoctl.argtypes = [ctypes.c_size_t, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p,
                                 wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p, ctypes.c_void_p]
        for code in (SIO_UDP_CONNRESET, SIO_UDP_NETRESET):
            off = wintypes.BOOL(False)
            returned = wintypes.DWORD(0)
            ws2.WSAIoctl(sock.fileno(), code, ctypes.byref(off), ctypes.sizeof(off), None, 0,
                         ctypes.byref(returned), None, None)
    except Exception:                           # noqa: BLE001 – stary Windows / brak funkcji: zostaje łapanie błędów
        pass
