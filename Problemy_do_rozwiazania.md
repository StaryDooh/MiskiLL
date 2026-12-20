# Miśki LL – problemy do rozwiązania

Ponowny przegląd kodu wersji **0.0.4.0** (17.12.2026): serwer, boty, klient, protokół, mapy, wyszukiwanie
serwerów, okno serwera, edytor map, instalator i skrypt budowania. Sprawdzone też pomiarami (symulacja
serwera z 16 botami na mapach z folderu `mapy`). Kod gry nie był zmieniany – to tylko lista spraw
na kolejne wersje.

Z listy usunięte są sprawy już rozwiązane (opis, jak je rozwiązano, jest w `CHANGELOG.md`, a poprzednia
wersja tej listy – w `miski-ll-0.0.4.0-zrodla.zip`). Numeracja zaczyna się od nowa.

**Priorytety:**
- 🔴 **Wysoki** – może popsuć grę; warto zrobić najpierw.
- 🟠 **Średni** – błąd, który gracze zobaczą w zwykłej grze.
- 🟢 **Niski** – porządki, wygoda, drobne niespójności, wydajność na słabszych komputerach.
- ⏸ **Odłożone** – ważne dopiero dla serwera w konsoli i gry przez internet (najdalsze plany).

Na końcu jest sekcja **„Plany na przyszłość”** (punkty od autora gry) z uwagami technicznymi.

---

## Podsumowanie

| # | Problem | Priorytet |
|---|---------|-----------|
| 1 | ~~Boty w trybie flag potrafią zatrzymać serwer~~ – **rozwiązane w 0.0.4.1** | ✅ |
| 2 | ~~Nick nad misiem nie zmienia się po zmianie nazwy~~ – **rozwiązane w 0.0.4.2** | ✅ |
| 3 | ~~Powrót do gry po awarii: „duch” przez 5 s i nick z numerem („Kasia 2”)~~ – **rozwiązane w 0.0.4.3** | ✅ |
| 4 | ~~Reguła zapory tylko dla sieci prywatnej~~ – **rozwiązane w 0.0.4.12** | ✅ |
| 5 | Wydajność gry: napisy budowane od nowa w każdej klatce, misie z ~30 części, efekty bez puli | 🟢 |
| 6 | ~~Nicki i nazwy map mogą zawierać znaczniki tekstu Ursiny (`<red>` itp.)~~ – **rozwiązane w 0.0.4.9** | ✅ |
| 7 | ~~Mapy wczytywane wiele razy (przycięcie przy wejściu na serwer, wolna lista map)~~ – **rozwiązane w 0.0.4.11** | ✅ |
| 8 | Niespójny numer wersji w `edytor_map.html` | 🟢 |
| 9 | Wersje bibliotek: `requirements.txt` bez górnych granic, skrypt budowania nie sprawdza wersji | 🟢 |
| 10 | ~~Pętla serwera: ciągłe budzenie co 2 ms i nierówne ticki z Pythonem 3.10 na Windows~~ – **rozwiązane w 0.0.4.14** | ✅ |
| 11 | Edytor map: brak ostrzeżenia o niezapisanej mapie, sprawdzanie mapy napisane drugi raz w JS | 🟢 |
| 12 | Drobiazgi (kolejność pakietów, pusta nazwa, Dokumenty na Linuksie, konsola obok gry i inne) | 🟢 |
| 13 | Okno serwera na Linuksie bez ekranu kończy się błędem zamiast przejść do konsoli | ⏸ |
| 14 | Brak limitu graczy i ochrony przed zalewem pakietów | ⏸ |
| 15 | Serwer po 1 s przyjmuje dowolną pozycję klienta (teleport) | ⏸ |
| 16 | Pakiet stanu przy 16 misiach to ok. 2,5–2,9 KB – 2 fragmenty IP na pakiet | ⏸ |
| 17 | Na niektórych komputerach pełny ekran nie mieści się na monitorze (nie widać całego obrazu) | 🟠 |

**Kolejność prac (propozycja):** 1, 2, 3, 4, 6, 7 i 10 są już zrobione (0.0.4.1, 0.0.4.2, 0.0.4.3, 0.0.4.12, 0.0.4.9, 0.0.4.11, 0.0.4.14), potem 17 (pełny ekran), dalej 🟢 przy okazji wersji, które dotykają tych samych plików. Sprawy ⏸ – razem z planem 2
(serwer konsolowy i gra przez internet).

---

## 🔴 Wysoki priorytet

### 1. ✅ Boty w trybie flag potrafią zatrzymać serwer – rozwiązane w 0.0.4.1
- **Było:** gdy flaga leżała tam, gdzie boty nie dojdą, każdy bot w każdym ticku szukał drogi od nowa
  (tick ok. 110 ms na „Biegajniku”), a wszystkie boty przeliczały drogę w tym samym ticku (co 0,5 s
  przestój ok. 100 ms).
- **Zrobione** (opis i pomiary przed/po w `CHANGELOG.md`, wersja 0.0.4.1):
  - `ai.BotBrain.follow_path`: drogi nie liczy częściej niż co `REPLAN_EVERY`, także gdy wyszła pusta;
    od razu – tylko gdy cel przejdzie do innej kratki.
  - Planowanie botów rozłożone na różne ticki (pierwsze losowo z 0–0,5 s, potem co 0,4–0,6 s).
  - `common.GameMap`: graf drogi liczony raz na mapę (`nav_graph`, serwer buduje go przy starcie)
    i zapamiętane mapy odległości od celu (`distance_field`, 48 ostatnich), wspólne dla wszystkich botów.
    `find_path` schodzi po mapie odległości – drogi tak samo krótkie jak w starym BFS.
  - `server.GameServer.step`: zaległe ticki liczone od razu, stan do graczy wysyłany raz.
  - Limit planowania na tick okazał się niepotrzebny: najdłuższy tick z 16 botami to teraz ok. 2–3 ms
    w trybie flag i ok. 16 ms w trybie każdy na każdego (losowanie celów wędrówki).
- **Zostaje na później (rozgrywka):** boty nie skaczą, więc na podwyższenia o 2 poziomy nie wejdą – gdy
  flaga tam leży, boty stoją i czekają, aż wróci do bazy (do 20 s). Rozwiązaniem byłby skok botów.
- Uwaga do rozgrywki (bez zmian): boty widzą dookoła (360°), także za plecami.

---

## 🟠 Średni priorytet

### 2. ✅ Nick nad misiem nie zmienia się po zmianie nazwy – rozwiązane w 0.0.4.2
- **Było:** napis `tag` nad misiem tworzony raz w `make_bear`; po zmianie nazwy (menu Esc albo numer
  od serwera) nad misiem zostawał stary nick, choć w tabeli pod Tab był już nowy.
- **Zrobione:** miś pamięta nick z napisu (`bear.nick`), a `apply_state` przy innym `pl["n"]` ustawia
  `bear.tag.text` – tylko przy zmianie, nie w każdym stanie gry (patrz problem 5).

### 17. Pełny ekran nie mieści się na monitorze

Zgłoszenie autora (zapisane wiernie, 18.12.2026):

> * Na niektórych komputerach w trybie pełnoekranowym obraz nie mieści się na całym monitorze (nie widać całego obrazu).

**Uwagi techniczne (do sprawdzenia, przyczyna jeszcze nieznana):**
- Pełny ekran z rozdzielczością „natywna” to dziś okno bez ramek na cały monitor (`apply_display()` w `client.py`:
  `borderless` + `fullscreen` Ursiny). Rozmiar monitora Ursina bierze z `window.main_monitor` przy starcie;
  jeśli zwróci zły rozmiar albo zły monitor, okno wyjdzie poza ekran.
- **Najbardziej podejrzane: powiększenie ekranu w Windows (125%, 150%).** `enable_dpi_awareness()` włącza
  świadomość DPI przed Ursiną, ale gdy się nie uda (albo `MiskiLL.exe` ma inne ustawienia zgodności, np. ręcznie
  ustawione „Zastąp skalowanie DPI”), Ursina dostaje rozmiar „logiczny” (np. 1536x864 przy 1920x1080 i 125%)
  i obraz jest przycięty albo przesunięty. Dodatkowo skala myszy liczona jest z `GetDpiForSystem()` – przy
  dwóch monitorach o różnym powiększeniu może się nie zgadzać z monitorem, na którym jest gra.
- **Kilka monitorów:** gra może ustawić rozmiar głównego monitora, a pojawić się na drugim (inny rozmiar/pozycja).
- **Telewizor przez HDMI (overscan):** telewizor sam przycina brzegi obrazu – wtedy to nie błąd gry, ale gracz widzi
  to samo. Pomaga ustawienie w telewizorze („Dopasuj do ekranu”, „Just Scan”) albo w sterowniku karty.
- **Prawdziwy pełny ekran (mniejsza rozdzielczość):** `window.size` + `requestProperties`; niektóre sterowniki
  odmawiają trybu albo zostawiają stary rozmiar okna, a Ursina liczy ekran dla nowego.
- Co zebrać od gracza, u którego to występuje: rozdzielczość i powiększenie w Windows, liczba monitorów
  (czy to telewizor), ustawienie „Rozdzielczość” w menu Esc, zrzut ekranu. Warto dopisać do dziennika gry przy starcie:
  rozmiar monitora wg Ursiny, `app.win.getXSize()/getYSize()`, wynik `enable_dpi_awareness()` i DPI systemu.
- Możliwe poprawki: po przejściu na pełny ekran porównać rzeczywisty rozmiar okna (`app.win`) z rozmiarem monitora
  i poprawić go; pozycja okna jawnie (0, 0) monitora, na którym jest gra; DPI czytać dla monitora gry
  (`GetDpiForWindow`); w razie kłopotów przełącznik „tryb zgodności pełnego ekranu” w menu Esc.

---

## 🟢 Niski priorytet Niski priorytet

### 3. ✅ Powrót do gry po awarii: „duch” i nick z numerem – rozwiązane w 0.0.4.3
- **Zrobione:** klient losuje przy starcie identyfikator sesji (`SESSION_ID`) i wysyła go w `hello` jako
  `"sid"`. Serwer (`find_ghost`, `take_over`) przy `hello` z nowego portu oddaje gościowi jego starego misia
  (wynik, drużyna, flaga, miejsce), gdy: ma ten sam `sid` i ten sam adres IP (od razu), albo ma ten sam
  adres IP i ten sam nick, a ze starego połączenia nic nie przyszło od ponad `GHOST_SILENCE` = 1 s
  (także dla starszych gier bez `sid`). Gdy nick się zwolni, gracz z dopisanym numerem („Kasia 2”)
  odzyskuje swój nick (`restore_names`). Protokół bez zmian (7) – `sid` jest dodatkowym polem.
- **Gdzie:** `server.py` – `CLIENT_TIMEOUT` (5 s), `free_name`, obsługa `hello`.
- **Problem:** gdy gra się wysypie albo zostanie zamknięta z Menedżera zadań, nie zdąży wysłać `bye`
  (wyjście z menu je wysyła). Po ponownym uruchomieniu klient ma nowy port,
  więc dla serwera to nowy gracz.
  Stary miś („duch”) stoi jeszcze 5 s w grze i można do niego strzelać. Od 0.0.3.8 serwer nie pozwala na dwa
  takie same nicki, więc gracz, który wraca w tym czasie, dostaje **„Kasia 2”** – i zostaje z tym numerem
  do końca gry, także gdy duch już zniknie.
- **Propozycja:** gdy przychodzi `hello` z tego samego adresu IP i z tym samym nickiem co gracz, od którego
  serwer nic nie słyszy od ponad ~1 s, przejąć tamtego gracza (wynik, drużyna) albo usunąć ducha przed
  nadaniem nicka. Dodatkowo klient mógłby przy starcie losować identyfikator sesji i wysyłać go w `hello`.

### 4. ✅ Zapora tylko dla sieci prywatnej – rozwiązane w 0.0.4.12
**Rozwiązanie (decyzja autora):** instalator, oprócz dotychczasowego pytania o sieć prywatną (zadanie
„Zezwól na grę w sieci domowej”), pokazuje okno z pytaniem, czy zezwolić na grę także w sieciach publicznych.
„Tak” = reguły `profile=private,public`, „Nie” (domyślnie) = tylko `private`. Ostrzeżenia w oknie serwera
i w grze z 0.0.4.10 zostały wycofane (autor uznał, że sprawiały więcej problemów). Instrukcja dalej opisuje
zmianę typu sieci i wspomina o pytaniu w instalatorze.

**Opis problemu:**
Reguły w `MiskiLL.iss` mają `profile=private`. Gdy Windows uzna sieć domową za „publiczną”
(częste przy nowym Wi‑Fi), gra nie znajdzie serwera. Wystarczy dopisać w Instrukcji, jak zmienić
typ sieci na prywatną, ewentualnie pokazać to w oknie serwera, gdy nikt się nie łączy.
Przy instalacji „tylko dla mnie” reguły nie powstają wcale – Windows zapyta przy pierwszym starcie.

### 5. Wydajność gry na słabszych komputerach
Nie mierzone na Windows (w kontenerze nie ma karty graficznej) – do sprawdzenia licznikiem FPS na słabym laptopie.
- **Napisy w każdej klatce:** `Game.update` ustawia co klatkę `hp_text`, `score_text`, `center_text`,
  `status_text`, napisy CTF (`update_ctf_hud`), a `apply_state` 30 razy na sekundę `feed_text`. W Ursinie 8
  każde przypisanie `Text.text` kasuje i buduje napis od nowa (nie sprawdza, czy tekst się zmienił) – to ok.
  10 przebudów napisów na klatkę. Propozycja: mała funkcja `set_text(t, tekst)`, która zmienia napis
  tylko wtedy, gdy jest inny.
- **Misie z wielu części:** każdy miś to ok. 30 osobnych brył (`make_bear`), więc 16 misiów to ok. 500 osobno
  rysowanych obiektów. Części, które się nie ruszają względem siebie (np. głowa z uszami i oczkami, tułów),
  można złączyć (`combine`/`flattenStrong`) – zostaną tylko stawy.
- **Efekty strzałów bez puli:** `efekty.ShotEffects` tworzy nowe `Entity` dla każdej kulki (2 bryły) i każdego
  kawałka (9 na trafienie) i kasuje je po chwili (limit 260 kawałków). Pszczółki (`Bees`) już mają pulę –
  kulki i kawałki mogą działać tak samo.
- Drobne: `build_world` przy każdej ścianie buduje od nowa `set(covered)` (pętla w pętli) – przy dużej mapie
  z piętrami wydłuża wczytanie mapy; wystarczy zbudować zbiór raz.

### 6. ✅ Znaczniki w nickach i nazwach map – rozwiązane w 0.0.4.9
- **Zrobione:** `settings.clean_name` usuwa `<` i `>` z nicków (serwer przepuszcza przez nią każdy nick
  z `hello` i ze zmiany nazwy, klient – własny nick). Nowa funkcja `common.clean_text` robi to samo
  z nazwą i autorem mapy (`GameMap.from_dict` – mapy z plików, pobrane z serwera i głosowanie), z nazwą
  w pasku pobierania mapy (`MapDownload`) oraz z nazwą komputera, mapy i wersją w liście serwerów
  (`siec.parse_beacon`). Mapa bez nazwy albo z samymi `<>` dostaje „Bez nazwy”. Protokół bez zmian (8).
Tekst w Ursinie rozumie znaczniki w nawiasach ostrych (np. `<red>`, `<scale:…>`) – `use_tags` jest domyślnie
włączone. `settings.clean_name` ich nie usuwa, więc nick z `<` i `>` może zmienić wygląd napisu nad misiem,
tabeli wyników, listy zdarzeń i napisów w HUD (nick trafia też do zdarzeń, np. „X porywa flagę”).
To samo dotyczy nazwy mapy (pasek pobierania mapy, lista serwerów). Propozycja: usuwać `<` i `>` z nicków
i nazw map po stronie serwera (`free_name`, `GameMap.from_dict`) albo tworzyć te napisy z `use_tags=False`.

### 7. ✅ Mapy wczytywane wiele razy – rozwiązane w 0.0.4.11
- **Zrobione:** spis skrótów map w `mapa.py` (ścieżka + czas zmiany + rozmiar → nazwa i skrót), trzymany
  w pamięci i w `%APPDATA%\MiskiLL\skroty_map.json`; `scan_maps`/`list_maps`, `cached_map`, `share_download`,
  `find_map` i lista map w oknie serwera korzystają z niego i wczytują tylko pliki nowe albo zmienione.
  Klient buduje spis w tle zaraz po starcie. 50 map: `cached_map` ok. 350 ms → poniżej 2 ms.
- **Gdzie:** `mapa.cached_map`, `mapa.share_download`, `mapa.find_map`, `server.map_choices`/`map_label`.
- **Problem:** gdy gra nie ma mapy serwera w schowku, `cached_map` wczytuje i sprawdza **wszystkie** mapy
  z folderów (`list_maps` już raz je parsuje, a potem każda jest wczytywana drugi raz), a po pobraniu
  `share_download` robi to jeszcze raz. Dzieje się to w pętli klatki Ursiny, więc przy wielu mapach
  (folder „pobrane” rośnie z każdym nowym serwerem) gra na chwilę staje przy wejściu na serwer.
  Mapa 64×64 wczytuje się ok. 4 ms (zmierzone), więc 50 map to ok. 0,2 s, i to dwa razy. Podobnie okno
  serwera: lista map, `canonical_key` i szukanie mapy po nazwie wczytują wszystkie pliki od nowa.
- **Propozycja:** pamiętać skróty map z folderów (ścieżka + czas zmiany pliku → skrót), wtedy szukanie mapy
  po skrócie nie wymaga wczytywania; listę map w oknie serwera budować raz (i po kliknięciu ↻).

### 8. Niespójny numer wersji w edytorze
- `edytor_map.html` w folderze i w `miski-ll-0.0.4.0-zrodla.zip` ma `GAME_VERSION = "0.0.3.10"` – nie został
  przebudowany (`python mapa.py`) dla 0.0.4.0. Instalator jest poprawny, bo `Buduj_Instalator.bat`
  przebudowuje edytor, ale ktoś, kto otworzy edytor z folderu źródeł, zobaczy starą wersję.
- Propozycja: krótki test (w `.bat` albo osobny skrypt), który sprawdza zgodność wersji we wszystkich plikach
  (`common.py`, `wersja.txt`, `MiskiLL.iss`, `edytor_map.html`, CHANGELOG), i przebudowa edytora przy każdym wydaniu.

### 9. Wersje bibliotek
- `requirements.txt`: `ursina>=8.3` i `customtkinter>=5.2` bez górnej granicy – przyszła duża wersja Ursiny
  może zmienić API (shadery, `Text`, `Texture`) i nowy komputer zbuduje grę, która nie działa.
  Propozycja: zapisać wersje, z którymi gra była testowana (np. `ursina>=8.3,<9`), i zmieniać je świadomie.
- `Buduj_Instalator.bat` (`:need`) sprawdza tylko, czy biblioteka się importuje – nie jej wersję. Na komputerze
  ze starszą Ursiną (np. 7) skrypt nic nie doinstaluje i zbuduje grę ze starą biblioteką. Propozycja:
  `pip install -r requirements.txt` (pip sam pominie to, co już pasuje) albo sprawdzanie wersji.
- `tekstury.py` (generator tekstur) potrzebuje Pillow, którego nie ma w `requirements.txt` – wystarczy
  dopisek w komentarzu albo osobny `requirements-narzedzia.txt`.

### 10. ✅ Pętla serwera – rozwiązane w 0.0.4.14
- **Było:** pętla (`server.GameServer.run`) spała po 2 ms, czyli budziła się ok. 500 razy na sekundę, także gdy
  nikt nie grał; Python 3.10 na Windows śpi co najmniej ok. 15,6 ms, więc ticki wychodziły nierówne (31/47 ms).
- **Jest:** serwer czeka na pakiet w `select()` z limitem czasu do następnego ticku albo beaconu (`GameServer.wait`);
  na Windows ostatnie ~16 ms dosypia przez `time.sleep` (dokładny od Pythona 3.11). Gdy nie ma żadnego człowieka,
  gra stoi (`update_pause`): boty czekają w miejscu, ticków nie ma, serwer budzi się tylko na pakiety i co sekundę
  na beacon. Skrypt budowania wymaga Pythona 3.11+.
- **Pomiar** (Linux, 8 miejsc na boty, Wielki las 64×64, CTF): bez graczy 3,3% → 0,1% rdzenia; z jednym graczem
  3,5% → 1,8%; odchylenie odstępu ticków 1,0 ms → 0,07 ms.

### 11. Edytor map
- **Brak ostrzeżenia o niezapisanej mapie:** zamknięcie karty przeglądarki (albo jej odświeżenie) kasuje
  narysowaną mapę bez pytania; nie ma też autozapisu. Dla dziecka to łatwa strata godziny pracy.
  Propozycja: `beforeunload` z pytaniem, gdy są niezapisane zmiany, i kopia robocza w `localStorage`.
- **Sprawdzanie mapy napisane dwa razy:** edytor ma własną kopię modelu pięter, murków i osiągalności
  (`buildWorld`, `reachable`, `check` w JS), niezależną od `common.py`/`mapa.py`. Każda zmiana zasad ruchu
  musi być zrobiona w obu miejscach, inaczej edytor powie „OK”, a serwer mapę odrzuci (albo odwrotnie).
  Już teraz jest drobna różnica: edytor pozwala na mapy od 8×8, gra – od 4×4. Propozycja: test, który
  sprawdza wszystkie mapy z `mapy/` w obu wersjach (np. Node.js albo przeglądarka w teście) i porównuje wynik.

### 12. Drobiazgi
- **Kolejność pakietów:** wiadomości `input` nie mają numeru – stary pakiet, który przyjdzie po nowszym,
  cofa misia na serwerze. W LAN rzadkie; numer kolejny w `input` to rozwiązuje.
- **Pusta nazwa:** zmiana nazwy na pustą w menu nie trafia do serwera (zostaje stara) – drobna niekonsekwencja.
- **Wyrzucenie za bezczynność przy otwartym menu Esc:** kto 30 s zmienia ustawienia albo wpisuje nick
  (pierwsze uruchomienie), wylatuje z gry. Po zamknięciu menu gra sama wchodzi z powrotem, ale z zerowym wynikiem.
  Można liczyć czas w menu łagodniej (np. 2 min), jeśli klient wyśle, że ma otwarte menu.
- **Kulki poprzedniego serwera:** `reset_world` (restart serwera, zmiana serwera) nie czyści lecących kulek
  i kawałków (`effects.clear()` nie jest wołane) – przez ułamek sekundy widać je na nowej mapie.
- **Dokumenty na Linuksie:** `mapa.documents_dir` używa `~/Documents`, a na polskim Linuksie folder
  nazywa się zwykle `~/Dokumenty` (`XDG_DOCUMENTS_DIR`).
- **Edytor map w Firefoksie:** zapis przez pobieranie ląduje w „Pobranych” (Chrome i Edge pytają o folder) –
  edytor o tym mówi, ale dziecko może nie umieć przenieść pliku; serwer mógłby też przeglądać folder
  „Pobrane” w poszukiwaniu map `.json` z formatem `miski-ll-mapa`.
- **Konsola obok gry:** `MiskiLL.exe` jest budowany z konsolą (komunikaty), co dla dzieci wygląda jak błąd –
  można ją ukryć i pisać dziennik do pliku w `%APPDATA%\MiskiLL`.
- **Konsola serwera – `zablokuj <numer>`:** gdy nie ma gracza o takim numerze, blokowany jest nick „5”
  zamiast komunikatu „nie ma gracza nr 5”.
- **Kod w repozytorium:** źródłem prawdy jest folder `miski-ll/` i zip źródeł. Warto trzymać kod
  w repozytorium GitHub (MiskiLL, adres jest już w `MiskiLL.iss`) i budować z niego.

---

## ⏸ Odłożone – serwer konsolowy i gra przez internet

Te sprawy mają znaczenie dopiero wtedy, gdy serwer będzie stawiany w konsoli (Linux, Windows Server,
VPS) albo gdy będzie się grało przez internet. Decyzja z 16.12.2026: to najdalsze plany, w najbliższym
czasie się tym nie zajmujemy. W domowej sieci LAN nie przeszkadzają.

### 13. Okno serwera na Linuksie bez ekranu
- **Gdzie:** `server.py` → `main()` łapie tylko `ImportError` przy `import serwer_okno`.
- **Problem:** na Linuksie z zainstalowanym tkinterem i customtkinterem, ale **bez ekranu**
  (serwer w szafie, VPS, SSH), import się udaje, a błąd przychodzi dopiero przy tworzeniu okna
  (`_tkinter.TclError: no display name`). Serwer kończy się wyjątkiem zamiast przejść do trybu konsoli.
- **Propozycja:** łapać też `TclError` przy tworzeniu okna, a na Linuksie sprawdzać `DISPLAY` /
  `WAYLAND_DISPLAY` przed próbą otwarcia okna.
- Przy okazji: `MiskiLL-Serwer.exe` jest okienkowy (bez konsoli), więc opcja `--konsola` w nim nic nie pokaże
  i nie zada pytań – potrzebny osobny serwer konsolowy (plan 2).

### 14. Brak limitu graczy i ochrony przed zalewem pakietów
- **Gdzie:** `server.handle` (hello, name), `GameServer.step`.
- **Problem:**
  - każdy pakiet `hello` z nowego adresu/portu tworzy nowego gracza – nie ma limitu, a każdy dostaje stan 30 razy na sekundę;
  - odpowiedź na `hello` (opis mapy, a potem kawałki mapy po ok. 1,2 KB) jest wielokrotnie większa niż zapytanie,
    więc serwer w internecie z podrobionym adresem nadawcy mógłby posłużyć do ataku „wzmocnienia” na kogoś innego;
  - `step` odbiera pakiety, dopóki są – zalew pakietów zagłodzi ticki gry;
  - zmiana nazwy (`name`) nie ma limitu – można zasypać dziennik i listę zdarzeń;
  - słownik `ban_logged` (ostatnia próba wejścia zablokowanego) rośnie z każdym nowym portem i nigdy nie jest czyszczony.
- **Propozycja:** limit graczy (np. 16, ustawiany w oknie serwera), mapa i powitanie dopiero po krótkim
  „uścisku dłoni” (serwer odsyła mały token, klient go powtarza), limit pakietów na adres i na jeden obrót
  pętli, limit zmian nazwy (np. raz na 5 s), sprzątanie `ban_logged`. W LAN dla dzieci ryzyko jest małe,
  ale **dla serwera w internecie to konieczne**.

### 15. Serwer po 1 s przyjmuje dowolną pozycję klienta
- **Gdzie:** `server.follow_client` (`FOLLOW_GRACE`).
- **Problem:** zmodyfikowany klient może wysłać pozycję w drugim końcu mapy i po sekundzie tam „przeskoczyć”
  (np. prosto do flagi). Sprawdzane jest tylko, czy środek misia nie jest w ścianie (`solid_at`), nie to, czy
  da się tam dojść. Podobnie stopy można trzymać stale `MAX_JUMP_Z` nad podłogą (unoszenie się).
- **Propozycja:** po `FOLLOW_GRACE` przyjmować pozycję tylko w rozsądnym promieniu albo gdy jest
  osiągalna (BFS po kratkach – `GameMap.find_path`); w pozostałych przypadkach wysłać klientowi
  korektę pozycji (nowy typ wiadomości). Dla gry dzieci w domu – niski priorytet; dla serwera publicznego – średni.

### 16. Rozmiar pakietu stanu
- **Gdzie:** `server.state_message`.
- **Problem:** przy 16 misiach stan ma ok. **2,5–2,9 KB** (zmierzone na mapach z folderu `mapy`), wysyłany
  30 razy na sekundę do każdego gracza – to 2 fragmenty IP na pakiet (z wieloma zdarzeniami i strzałami naraz – 3).
  W LAN to nie problem, w internecie zwiększa straty. Przy nowych trybach pakiet jeszcze urośnie.
- **Propozycja:** krótsze dane misia (np. lista zamiast słownika), zdarzenia wysyłane tylko raz (z numerem),
  rzadziej wysyłane pola, które się nie zmieniają (fragi, zgony, nazwy).

---

## Plany na przyszłość

Punkty od autora gry (zapisane wiernie), pod każdym krótkie uwagi techniczne. Plan „mapy z parterem
i piętrami” jest zrobiony (0.0.3.0 – piętro 1, 0.0.3.1 – piętro 2) i zniknął z listy.

### 1. Nowe tryby gry i mapy oznaczone trybami

> Dodanie trybów gry: podłożenie bomby i walka drużynowa na wyniszczenie. Warto aby po wybraniu trybu gry widoczne były jedynie mapy dla tego trybu. Wprowadzić w edytorze map oznaczenie do jakich trybów się nadają. Czyli mapy z podkładaniem bomby muszą mieć miejsce na podłożenie bomby, mapy z przejęciem flagi muszą mieć miejsce na flagę. Twórca mapy powinien mieć możliwość zaznaczenia do jakich trybów przeznaczona jest mapa. Tryb każdy na każdego obejmowałby wszystkie mapy.

**Uwagi techniczne:**
- Już jest (od 0.0.3.0): pole `"modes"` w formacie mapy 2, zaznaczane w edytorze (na razie `dm` i `ctf`),
  a serwer odrzuca mapę bez `ctf` w trybie flag. Stare mapy bez pola dostają tryby automatycznie.
- Dziś tryb to `if self.ctf` w wielu miejscach serwera, klienta i botów. Przed dodaniem dwóch trybów warto
  wydzielić tryb do osobnej klasy (np. `tryby.py`: `KazdyNaKazdego`, `Flaga`, `Bomba`, `Wyniszczenie`)
  z metodami: wybór punktu odrodzenia, czy można strzelać do kogo, co robić co tick, co wysłać klientom, cele botów.
- Nowe wartości w `modes` (np. `"bomb"`, `"tdm"`) i nowe znaki na mapie: miejsca podłożenia bomby
  (np. 2 strefy A/B). `mapa.problems()` sprawdza, czy mapa ma to, czego wymaga zaznaczony tryb
  (flaga → bazy B/P, bomba → co najmniej jedna strefa, drużyny → odrodzenia b/p), a edytor pokazuje to od razu
  na liście „Sprawdzanie mapy” (pamiętać o kopii tej logiki w JS – problem 11).
- Okno serwera: najpierw wybór trybu, potem lista tylko pasujących map (dziś lista pokazuje wszystkie mapy,
  a niepasująca jest odrzucana dopiero po kliknięciu [Restart]).
- Bomba i wyniszczenie to tryby rundowe (bez odrodzenia w trakcie rundy) – potrzebny jest stan rundy,
  odliczanie, widz po śmierci (kamera na koledze z drużyny) oraz nowe zachowania botów (podłóż / rozbrój / pilnuj).
  Nowe cele botów to kolejne BFS – najpierw poprawić problem 1 (mapa odległości od celu).
- Każdy nowy tryb zmienia protokół – podnieść `PROTOCOL_VERSION`.

### 2. Serwer z oknem i serwer w konsoli – NAJDALSZE PLANY

> Serwer ma mieć interfejs graficzny w menu Start, ale ma też istnieć wersja uruchamiana w konsoli na wypadek stawiania serwera na Linuxie, serwerze Windows czy hostowana u dostawcy serwerów wirtualnych.

**Zmiana z 16.12.2026 (decyzja autora):** serwer konsolowy i gra przez internet są przesunięte
na sam koniec planów – w najbliższym czasie się tym nie zajmujemy. Na razie zostaje okno serwera i gra w LAN.

**Uwagi techniczne (na później):**
- Tryb `--konsola` już istnieje w `server.py` (z komendami: lista, zablokuj, odblokuj, zablokujip, odblokujip,
  zablokowane, zablokowaneip), ale: (a) `MiskiLL-Serwer.exe` jest okienkowy, więc w Windows trzeba zbudować
  osobny `MiskiLL-Serwer-Konsola.exe` (PyInstaller z `console=True`, bez customtkintera); (b) na Linuksie
  wybór okna/konsoli musi uwzględniać brak ekranu (problem 13).
- Serwer bez ekranu nie może pytać (brak klawiatury, np. usługa systemd): wszystko z pliku ustawień
  i opcji (`--mapa`, `--boty`, `--mode`, `--port`, `--limit-graczy`), ścieżka do pliku ustawień i map podawana opcją.
- Brakujące komendy w konsoli: `kick`, `mapa`, `restart`, `koniec` – to, co dziś jest tylko w oknie.
- Dla serwera w internecie konieczne są problemy 14, 15 i 16 (limit graczy, uścisk dłoni, ograniczenie
  teleportów, mniejszy pakiet stanu), a gra musi umieć łączyć się po nazwie/IP bez wyszukiwania w LAN
  (pole „Adres serwera” w menu zamiast samej opcji `--host`).
- Linux: paczka do uruchomienia z `python3 server.py --konsola` (sam standardowy Python) i przykładowy plik
  usługi systemd; opcjonalnie obraz Docker.

### 3. ~~Głosowanie po zakończeniu rundy~~ – **zrobione w 0.0.4.4**

> * głosowanie na następną mapę po zakończeniu rundy,
> * głosowanie na tryb gry po zakończeniu rundy,

Zrobione wg uwag autora z 17.12.2026: 4 losowe mapy, potem tryb (tylko tryby zwycięskiej mapy), każde
głosowanie do 5 s albo do zagłosowania przez wszystkich, remis – losowo spośród najlepszych, brak głosów na tryb
= tryb bez zmian. „Każdy na każdego” kończy się po 15 fragach (ustawiane). Szczegóły w CHANGELOG (0.0.4.4).

### 4. Apteczki i zróżnicowane bronie

Punkty od autora (zapisane wiernie, 17.12.2026):

> * Dodanie apteczek przywracających HP.
> * Dodanie zróżnicowanych broni.

Uwagi techniczne: apteczki i bronie jako przedmioty do podniesienia, stawiane w edytorze map (nowy rodzaj
kratki), z czasem odnowienia po podniesieniu; serwer pilnuje HP i rodzaju broni. Bronie różnią się
szybkostrzelnością, obrażeniami i zasięgiem kulek; boty powinny umieć szukać apteczek (kolejne BFS – patrz problem 1).

**Postęp:** 0.0.5.0 – pierwszy krok: kolorowy pistolecik jako broń domyślna (klawisz 1, bez końca pocisków,
strzał co 0,6 s, kulki o połowę mniejsze, 24 HP) i spis broni `WEAPONS` w `common.py`. Dalej: kolejne bronie i apteczki.
0.0.6.0 (wersja testowa) – **strzelba** pod klawiszem 2: 10 kulek śrutu z rozrzutem, z bliska cały miś, dalej obrażenia
mocno spadają, bez serii, przeładowanie 1 s; leży na podłodze (kratka `G`, w edytorze grupa „Bronie”), odnawia się po 15 s,
ginie z misiem; boty jej używają z bliska. Mapa „Testowa”. Po testach: przerobić i dodać od nowa wszystkie mapy (życzenie
autora). 0.0.6.3: nazwy „Psikacz” (1) i „Pompka” (2). 0.0.6.4: **karabin szturmowy** (3, kratka `K`, seria 10/s, 6 HP),
psikacz o 40% mniejszy. 0.0.6.5: kolory (psikacz różnokolorowy, pompka zielona, szturmak pomarańczowy), nazwa „Szturmak”,
seria do 9 kulek, odrzut w górę i w prawo. 0.0.6.6: szturmak 10 HP/kulkę. 0.0.6.7: **polewaczka** (4, uzi, kratka `U`, 20 kulek/s po 5 HP, seria do 20,
odrzut łukiem w górę i w lewo) i **bazia** (5, bazooka, kratka `Z`, wolna kula co 3 s, 200 HP prosto, 8 odłamków po 25 HP). 0.0.6.8: bazia 300 HP prosto, odłamki po 37 HP. 0.0.6.9: amunicja (pompka 6, szturmak 45, polewaczka 100, bazia 6; doładowanie z kratki do 2× zapasu), broń zabitego misia leży 30 s, odnowa broni na kratce 30 s. 0.0.6.10: **sniperka** (6, kratka `N`, luneta pod prawym przyciskiem, celny strzał = eliminacja, 6 kul, przeładowanie 1 s). 0.0.6.11: luneta jako przełącznik (prawy przycisk), kołysanie lufy w lunecie. 0.0.6.12: autor przerobił wszystkie mapy pod nowe bronie (9 map), mapa „Testowa” i „Smaczne popołudnie II” usunięte, instalator kasuje stary folder `mapy` – wersja testowa do publikacji na GitHub. 0.0.6.13: szturmak 20 HP, bazia 400 HP (odłamki 50), luneta 3× (było 5×), broń 6 = „Snajpa”. 0.0.6.14: kulki w kolorze broni i wielkości kulek szturmaka, polewaczka 30 kulek/s, kula bazi +10% większa i szybsza. 0.0.6.17: kulka snajpy 2× szybsza (obraz). 0.0.6.18: kompensacja opóźnienia – trafienie liczone tam, gdzie strzelec widział misia. 0.0.6.19: snajpa – trafienie widać w lunecie (0,5 s), lufa stoi 0,3 s, potem ucieka o 20% wolniej. 0.0.6.20: lufa stoi 0,1 s, ucieka o 5% wolniej niż w 0.0.6.18. 0.0.6.21: ucieczka jak w 0.0.6.18, przeładowanie 1,5 s. 0.0.6.22: lufa ucieka od razu. 0.0.6.23: szturmak 7 HP.
Dalej: apteczki (np. kratka `+`), boty szukające broni.

### 5. Wybór drużyny i balansowanie drużyn

Punkty od autora (zapisane wiernie, 18.12.2026):

> * Możliwość wybierania drużyny (włączana i wyłączana na serwerze, połączona ze zbalansowaniem liczebności drużyn.
> * Możliwość włączania na serwerze automatycznego balansowania drużyn na podstawie skuteczności graczy mierzonej co 5-20 meczy.

**Uwagi techniczne:**
- Dziś drużynę przydziela serwer: `choose_team()` w `server.py` daje nowego gracza do mniej licznej drużyny
  (przy remisie losowo), a `remove_bot()` przy wejściu człowieka usuwa bota z liczniejszej drużyny. Gracz nie ma
  wpływu na drużynę i drużyny nie są tasowane między rundami.
- **Wybór drużyny:** nowa opcja serwera (okno, `serwer.json`, opcja w konsoli), domyślnie wyłączona. Po wejściu
  na serwer w trybie drużynowym gracz widzi okienko „Brązowe / Polarne / Losowo” (Losowo = dzisiejsze
  `choose_team()`), a w trakcie gry może zmienić drużynę z menu Esc. Zmiana drużyny = śmierć bez punktu karnego
  i odrodzenie w bazie nowej drużyny; flaga niesiona przez gracza wraca na ziemię.
- **Połączenie z liczebnością:** serwer nie pozwala wybrać drużyny, która miałaby więcej niż 1 gracza przewagi
  (przycisk wyszarzony z podpowiedzią). Boty liczą się jako „miejsca”: zamiast odmawiać człowiekowi, serwer
  przenosi albo usuwa bota z liczniejszej drużyny (rozszerzenie `remove_bot()` / `sync_bots()`). Gdy ktoś
  wyjdzie i różnica urośnie do 2+, serwer najpierw przenosi bota, a człowieka dopiero na początku następnej rundy
  (z napisem, kto i dlaczego zmienia drużynę).
- **Balansowanie wg skuteczności:** osobna opcja serwera (np. „Wyrównuj drużyny co N meczów”, N = 5–20),
  wyłączona domyślnie; gdy jest włączona, ręczny wybór drużyny jest zablokowany (albo działa tylko do najbliższego
  tasowania – do decyzji).
  - Miara skuteczności liczona przez serwer dla każdego gracza z ostatnich N meczów, np. średnia z: fragów na minutę,
    stosunku fragi/zgony i punktów za flagi (w przyszłości bomba). Trzeba ją wygładzać (minimum rozegranych minut,
    gracze z małą liczbą meczów dostają średnią serwera), żeby jeden mecz nie przestawiał wszystkiego.
  - Co N meczów (po głosowaniu, przed startem rundy) serwer dzieli graczy na dwie drużyny o możliwie równej sumie
    skuteczności przy równej liczebności – dla ≤16 graczy wystarczy proste przypisanie „najlepszy do słabszej
    drużyny” z poprawką przez zamiany par. Ograniczyć liczbę przenoszonych graczy, żeby dzieci nie miały wrażenia
    ciągłego tasowania. Boty mają stałą „skuteczność” zależną od poziomu trudności (jeśli powstanie).
  - Gracza rozpoznaje się po nicku (jak blokady), więc statystyki w pliku obok `serwer.json`
    (np. `statystyki.json`, ostatnie 20 meczów na nick); po restarcie serwera nie znikają. Zmiana nicku = nowy gracz.
- Klient: okienko wyboru drużyny, pozycja w menu Esc, komunikat o przeniesieniu do innej drużyny. Zmienia się
  protokół (prośba o drużynę, informacja o opcjach serwera) – podnieść `PROTOCOL_VERSION`.
- Ma sens razem z planem 1 (walka drużynowa na wyniszczenie, bomba) – warto, żeby nowe tryby od razu korzystały
  ze wspólnego przydziału drużyn (np. w klasie trybu z planu 1).

---

**Kolejność prac (po decyzji z 16.12.2026 i przeglądzie z 17.12.2026):**
1. Problem 1 (boty a wydajność serwera) – przed nowymi trybami, bo każdy tryb dokłada botom celów.
2. ✅ Problem 2 – zrobione w 0.0.4.2.
3. Plan 1 – nowe tryby (bomba, walka drużynowa na wyniszczenie) i lista map według trybu.
4. ✅ Plan 3 (głosowanie) – zrobione w 0.0.4.4. Plan 4 (apteczki i bronie) oraz pozostałe sprawy 🟢 – na bieżąco,
   przy okazji wersji, które dotykają tych samych plików.
   Plan 5 (wybór i balansowanie drużyn) – razem z planem 1 albo zaraz po nim, bo dotyczy tych samych trybów drużynowych.
5. Na końcu (najdalsze plany): plan 2 – serwer konsolowy i gra przez internet razem z problemami 13–16.
