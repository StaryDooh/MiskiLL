# Miśki LL – problemy do rozwiązania

Przegląd kodu wersji **0.0.2.3** (16.12.2026): serwer, klient, protokół, boty, okno serwera,
edytor map, instalator i skrypt budowania. Kod gry nie był zmieniany – to tylko lista
spraw do załatwienia w kolejnych wersjach.

**Priorytety:**
- 🔴 **Wysoki** – może popsuć grę albo blokuje „Plany na przyszłość”; warto zrobić najpierw.
- 🟠 **Średni** – realny kłopot w niektórych sytuacjach (inna sieć, więcej graczy, nietypowa instalacja).
- 🟢 **Niski** – porządki, wygoda, drobne niespójności.
- ⏸ **Odłożone** – ważne dopiero dla serwera w konsoli i gry przez internet (najdalsze plany).

Na końcu jest sekcja **„Plany na przyszłość”** (punkty od autora gry) z uwagami technicznymi.

**Rozwiązane:** 1 (w 0.0.2.4), 3 (w 0.0.2.5), 4 (w 0.0.3.0), 5 (w 0.0.2.6), 7 (w 0.0.3.2), 8 (w 0.0.3.3), 10 (w 0.0.3.4), 12 (w 0.0.3.5), 13 (w 0.0.3.8), 14 (w 0.0.3.7). **Zrobione z planów:** plan 1 – parter i piętro 1 (w 0.0.3.0).

**Aktualizacja priorytetów (16.12.2026, decyzja autora):** najważniejsza jest gra z **parterem i piętrem 1**.
Piętro 2 na razie odpada. Serwer konsolowy i gra przez internet trafiają na sam koniec planów.

---

## Podsumowanie

| # | Problem | Priorytet |
|---|---------|-----------|
| 1 | ~~Na Windows dwa serwery mogą działać na tym samym porcie (SO_REUSEADDR)~~ – **rozwiązane w 0.0.2.4** | ✅ |
| 2 | Okno serwera na Linuksie bez ekranu kończy się błędem zamiast przejść do konsoli | ⏸ |
| 3 | ~~Mapa jest globalną, podmienianą zmienną (`common.MAP`) – przeszkoda dla pięter i trybów~~ – **rozwiązane w 0.0.2.5** | ✅ |
| 4 | ~~Plik mapy nie ma sprawdzanej wersji formatu – stara gra „spłaszczy” nową mapę~~ – **rozwiązane w 0.0.3.0** | ✅ |
| 5 | ~~Mapa w powitaniu to jeden duży pakiet UDP (13 KB, z piętrem 1 ok. 26 KB)~~ – **rozwiązane w 0.0.2.6** | ✅ |
| 6 | Brak limitu graczy i ochrony przed zalewem pakietów „hello” | ⏸ |
| 7 | ~~Klient przyjmuje pakiety od każdego nadawcy, nie tylko od serwera~~ – **rozwiązane w 0.0.3.2** | ✅ |
| 8 | ~~Zły pakiet od serwera (brak pola) może wysypać grę~~ – **rozwiązane w 0.0.3.3** | ✅ |
| 9 | Serwer po 1 s przyjmuje dowolną pozycję klienta (teleport) | ⏸ |
| 10 | ~~Wyszukiwanie serwera: pierwszy znaleziony wygrywa, broadcast tylko na jedną kartę sieciową~~ – **rozwiązane w 0.0.3.4** | ✅ |
| 11 | Stan gry przy 16 misiach to ok. 3,2 KB × 30/s – kilka fragmentów IP na pakiet | ⏸ |
| 12 | ~~`time.time()` zamiast `time.monotonic()` w logice gry~~ – **rozwiązane w 0.0.3.5** | ✅ |
| 13 | ~~Blokada nicków łatwa do obejścia, brak blokady duplikatów i podszywania pod boty~~ – **rozwiązane w 0.0.3.8** | ✅ |
| 14 | ~~Mapy o tej samej nazwie pliku w obu folderach – mapy gracza nie da się wybrać~~ – **rozwiązane w 0.0.3.7** | ✅ |
| 15 | Instalator „dla wszystkich”: folder „Moje mapy” powstaje w Dokumentach administratora | 🟠 |
| 16 | Reguła zapory tylko dla sieci prywatnej | 🟢 |
| 17 | Wydajność botów (BFS co chwilę, wiele botów naraz) | 🟢 |
| 18 | Efekty strzałów tworzą i kasują obiekty zamiast używać puli | 🟢 |
| 19 | Nicki mogą zawierać znaczniki tekstu Ursiny (`<red>` itp.) | 🟢 |
| 20 | Niespójne numery wersji (edytor_map.html, MiskiLL.iss) | 🟢 |
| 21 | `requirements.txt` bez górnych ograniczeń wersji | 🟢 |
| 22 | Drobne: kolejność pakietów, „duchy” po ponownym połączeniu, folder Dokumenty na Linuksie i inne | 🟢 |

---

## 🔴 Wysoki priorytet

### 1. Dwa serwery na tym samym porcie (Windows) – ✅ ROZWIĄZANE w 0.0.2.4
> **Rozwiązanie (0.0.2.4):** zrobione oba zabezpieczenia. (1) Gniazdo gry bez `SO_REUSEADDR`,
> na Windows z `SO_EXCLUSIVEADDRUSE` (`server.open_game_socket`) – drugi program na tym porcie
> dostaje błąd, więc „Port … jest zajęty” w oknie serwera naprawdę się pokazuje. Uwaga: na Linuksie
> `SO_REUSEADDR` dla UDP też nie był bezpieczny (dwa gniazda z tą opcją mogą zająć ten sam port),
> dlatego usunięty wszędzie. (2) Tylko jedna kopia serwera na porcie (`server.acquire_single_instance`):
> Windows – nazwany mutex `Local\MiskiLL-Serwer-<port>`, Linux – `flock` na `serwer-<port>.lock`
> w folderze ustawień. Druga kopia pokazuje okienko „Serwer już działa” i wysuwa okno pierwszej
> (w `--konsola` – napis). Opis problemu poniżej zostaje dla historii.

- **Gdzie:** `server.py` – `GameServer.__init__` (`SO_REUSEADDR` na gnieździe gry).
- **Problem:** na Windows `SO_REUSEADDR` dla UDP pozwala **drugiemu programowi** zająć ten sam port
  bez błędu. Gdy ktoś przypadkiem uruchomi drugi serwer (np. „Serwer gry” z menu Start dwa razy),
  oba ruszą, a pakiety graczy rozjadą się losowo między nimi. Komunikat z okna serwera
  „Port … jest zajęty” w praktyce nigdy się nie pokaże na Windows.
- **Propozycja:** na Windows użyć `SO_EXCLUSIVEADDRUSE` (a `SO_REUSEADDR` zostawić tylko na Linuksie,
  gdzie dla UDP działa bezpiecznie), albo nie ustawiać go wcale. Ewentualnie w oknie serwera
  pilnować, żeby działała tylko jedna kopia programu.

### 3. Mapa jako globalna, podmieniana zmienna – ✅ ROZWIĄZANE w 0.0.2.5
> **Rozwiązanie (0.0.2.5):** funkcje ruchu, kolizji, podłogi, raycastu, lotu pocisku i BFS są metodami
> `GameMap`; punkty odrodzenia i bazy to pola mapy (`spawn_points`, `team_spawns`, `flag_bases`).
> Globalne `MAP`, `SPAWN_POINTS`, `TEAM_SPAWNS`, `FLAG_BASES` i `set_map()` usunięte. Serwer dostaje
> mapę w `GameServer(port, mapa, …)`, boty biorą ją od serwera, klient trzyma ją w `game.map`.
> `problems()` nic nie podmienia, a okno serwera sprawdza mapę bez blokady. Symulacja na wszystkich
> mapach (CTF i każdy na każdego) daje identyczny przebieg jak w 0.0.2.4; sprawdzone też dwa serwery
> w jednym procesie na różnych mapach. Opis problemu poniżej zostaje dla historii.

- **Gdzie:** `common.py` – `MAP`, `SPAWN_POINTS`, `TEAM_SPAWNS`, `FLAG_BASES`, `set_map()`;
  `mapa.problems()` na chwilę podmienia mapę i potem ją przywraca.
- **Problem:** wszystkie funkcje ruchu, kolizji, strzałów i BFS czytają jedną wspólną mapę.
  Dlatego okno serwera musi brać blokadę przy sprawdzaniu mapy (inaczej serwer przez chwilę
  grałby na „cudzej” mapie), a sprawdzanie mapy w tle czy dwa serwery w jednym procesie są niemożliwe.
  Przy piętrach (plan 1) i trybach z własnymi strefami (plan 2) liczba takich globalnych danych urośnie.
- **Propozycja:** przed planem nr 1 przerobić funkcje z `common.py` tak, żeby dostawały mapę jako
  argument (albo były metodami `GameMap`). `problems()` nie będzie wtedy niczego podmieniać.

### 4. Brak sprawdzania wersji formatu mapy – ✅ ROZWIĄZANE w 0.0.3.0
> **Rozwiązanie (0.0.3.0):** format mapy ma teraz `"version": 2` i jest naprawdę sprawdzany – w grze, serwerze
> (`GameMap.from_dict`) i edytorze (`fromJSON`). Mapa z wersji wyższej niż gra jest odrzucana komunikatem
> „ta mapa jest z nowszej wersji gry – zaktualizuj Miśki LL”. Mapy w wersji 1 dalej się wczytują (jako sam parter).
> W formacie 2 piętra są listą `"stories"` (a nie polami na wierzchu), więc gra do 0.0.2.7 nie wczyta takiej mapy
> po cichu bez pięter, tylko zgłosi brak `tiles`. Od razu doszło pole `"modes"` (tryby gry, do których nadaje się mapa,
> zaznaczane w edytorze) – przyda się w planie 2. Sam znacznik trybów nie wystarczyłby jako znak nowego formatu
> (stara gra pominęłaby nieznane pole), dlatego właściwym znacznikiem jest numer wersji. Opis problemu poniżej zostaje dla historii.

- **Gdzie:** `common.GameMap.from_dict`, `edytor_map_zrodlo.html` → `fromJSON`.
- **Problem:** plik ma pole `"version": 1`, ale nikt go nie sprawdza, a nieznane pola są pomijane.
  Gdy pojawią się mapy z piętrami (plan 1) czy z oznaczeniem trybów (plan 2), starsza gra lub
  starszy edytor wczyta taką mapę „po cichu” bez pięter – gra będzie wyglądała na zepsutą.
- **Propozycja:** w nowym formacie podnieść `version` do 2 i odrzucać mapy z wyższą wersją
  komunikatem „Ta mapa jest z nowszej wersji gry”. Mapy w wersji 1 dalej wczytywać (jako sam parter).

---

## 🟠 Średni priorytet

### 5. Mapa w jednym dużym pakiecie UDP – ✅ ROZWIĄZANE w 0.0.2.6
> **Rozwiązanie (0.0.2.6):** zrobione oba sposoby i jeszcze schowek. Serwer w powitaniu podaje tylko nazwę
> i skrót SHA-256 mapy (`map`). Gra bierze mapę o tym skrócie ze schowka `%APPDATA%\MiskiLL\mapy_pobrane`
> (albo z folderów map), a jeśli jej nie ma – prosi o kawałki (`mapget`, do 8 naraz, ponawiane co 0,25 s)
> i dostaje je (`mapcz`): mapa spakowana zlib, po 900 bajtów + base64, każdy w jednym pakiecie bez fragmentów IP.
> Mapa 64×64 (13 KB) mieści się teraz w jednym kawałku ok. 1,2 KB. Skrót jest sprawdzany po sklejeniu,
> a do gry miś wchodzi dopiero z mapą. Protokół 5. Opis problemu poniżej zostaje dla historii.

- **Gdzie:** `server.handle` – odpowiedź `welcome` zawiera całą mapę.
- **Problem:** dla mapy 64×64 to **13 054 bajty** w jednym datagramie (zmierzone), czyli ok. 9 fragmentów IP.
  Zgubienie jednego fragmentu (Wi-Fi) gubi całe powitanie – klient ponawia co 0,5 s, więc w LAN
  zwykle działa. Ale: z piętrem 1 mapa urośnie ok. 2× (ok. 26 KB), więc fragmentów będzie ok. 18 i na słabym Wi‑Fi
  wejście do gry może trwać dłużej. (W internecie pofragmentowany UDP bywa całkiem odrzucany – to sprawa na później.)
- **Propozycja:** wysyłać mapę w kawałkach (np. po 1000 bajtów, z numerem części i sumą kontrolną,
  klient prosi o brakujące) albo skompresować (`zlib` + base64 zmniejszy ją kilkukrotnie). Najlepiej oba. Przy pracy nad piętrem wystarczy sama kompresja.

### 7. Klient przyjmuje pakiety od każdego – ✅ ROZWIĄZANE w 0.0.3.2
> **Jak:** `client.resolve_server` zamienia adres (także nazwę komputera) na IP raz przy starcie;
> `poll_network` pomija pakiety, których nadawca (IP i port) nie jest serwerem. Gdy nazwy nie da się
> znaleźć, gra ponawia próbę co 3 s i pisze o tym na ekranie. `0.0.0.0` jest traktowane jak `127.0.0.1`.

- **Gdzie:** `client.py` → `poll_network` (`data, _ = sock.recvfrom(...)` – nadawca jest pomijany).
- **Problem:** dowolny komputer w sieci może wysłać do gracza fałszywy `state`, `restart` albo
  `reject` z blokadą (wtedy gracz zobaczy „Widzę Cię!!!”). Wymaga znajomości portu, więc to raczej psota niż zagrożenie.
- **Propozycja:** przyjmować pakiety tylko z adresu serwera (adres rozwiązany raz przy starcie –
  uwaga, gdy użytkownik poda nazwę komputera zamiast IP).

### 8. Zły pakiet może wysypać grę – ✅ ROZWIĄZANE w 0.0.3.3
> **Jak:** `poll_network` przetwarza każdą wiadomość w `try/except BAD_PACKET_ERRORS` (KeyError, TypeError,
> ValueError, AttributeError, IndexError, OverflowError) i pomija tylko złą. Dodatkowo `clean_state` sprawdza
> i przepisuje cały stan (liczby skończone i w zakresie, drużyna 0/1, stan flagi, listy) **zanim** cokolwiek
> się zmieni – inaczej zły gracz zostałby w `targets` i psuł każdą klatkę. Test: pośrednik psujący 30–50%
> pakietów `state`/`welcome` – 0.0.3.2 padała po 2 pakietach, 0.0.3.3 gra dalej.

- **Gdzie:** `client.apply_state`, `apply_own`, `draw_tracer` – odwołania typu `pl["id"]`, `sh["o"]`.
- **Problem:** brak pola albo zły typ (np. z innej wersji serwera lub z punktu 7) daje wyjątek w pętli
  klatki Ursiny – gra może się zamknąć albo zawiesić.
- **Propozycja:** obsłużyć błąd dla pojedynczej wiadomości (`try/except (KeyError, TypeError, ValueError)`
  wokół przetwarzania jednego pakietu) i pominąć tylko ten pakiet.

### 10. Wyszukiwanie serwera w LAN – ✅ ROZWIĄZANE w 0.0.3.4
> **Jak:** nowy `siec.py`. Serwer wysyła beacon (z `pv`, `h` – nazwa komputera, `id`) na 255.255.255.255 i na adres
> rozgłoszeniowy każdej karty (Windows: `GetIpAddrTable`, Linux: ioctl, zapasowo /24). Gra słucha cały czas
> (`ServerFinder`), w menu Esc lista do 3 serwerów z przełączaniem; niezgodna wersja oznaczona i nie do wybrania.
> Start: ostatnio wybrany (`last_server`) albo pierwszy zgodny; bez serwera – łączy się z pierwszym, który się pojawi.
> Uwaga: kod Windows (`GetIpAddrTable`) nie był uruchomiony w kontenerze – gdy zawiedzie, zostaje 255.255.255.255 + /24.

- **Gdzie:** `server.send_beacon` (wysyłka na `255.255.255.255`), `client.discover_server`.
- **Problem:**
  - klient bierze **pierwszy** usłyszany serwer – przy dwóch serwerach w domu nie da się wybrać;
  - wersja z beacona (`"v"`) nie jest porównywana – klient połączy się ze starym serwerem i dopiero wtedy dostanie odmowę;
  - na Windows z kilkoma kartami sieciowymi (VirtualBox, VPN, Hyper‑V) broadcast na `255.255.255.255`
    często wychodzi tylko jedną kartą – gra „nie widzi” serwera.
- **Propozycja:** lista znalezionych serwerów w menu gry (nazwa mapy, tryb, liczba graczy, wersja),
  broadcast na adres rozgłoszeniowy każdej karty (np. `192.168.1.255`), w beaconie także `PROTOCOL_VERSION`.

### 12. Czas ścienny w logice gry – ✅ ROZWIĄZANE w 0.0.3.5
> **Jak:** `common.clock = time.perf_counter` (monotoniczny i dokładny także na Windowsie, gdzie `time.monotonic`
> w Pythonie < 3.13 tyka co 15,6 ms) zamiast `time.time()` w `server.py`, `client.py`, `siec.py`, `bot.py`
> (`ai.py` dostaje czas od serwera). `time.strftime` zostaje do godziny w dzienniku. Test: symulacja serwera,
> w której zegar systemowy skacze o ±1 h – 0.0.3.4 po cofnięciu zegara: 0 walk (nikt się nie odradza),
> 0.0.3.5: wynik identyczny jak bez skoku.

- **Gdzie:** `server.py`, `ai.py`, `client.py` – `time.time()`.
- **Problem:** gdy Windows zsynchronizuje zegar (albo ktoś go zmieni), czas skacze. Skutki: odrodzenia,
  powrót flag, limity czasu połączenia i cooldown strzałów mogą się „zawiesić” albo zadziałać naraz,
  a gracze mogą zostać wyrzuceni.
- **Propozycja:** do odmierzania czasu w grze używać `time.monotonic()`; `time.time()` zostawić do napisów z godziną.

### 13. Nicki: blokada, duplikaty, podszywanie – ✅ ROZWIĄZANE w 0.0.3.8
> **Jak:** `server.name_key` (blokada): NFKC, bez wielkości liter i ogonków, podobne litery cyrylicy/greki → łacińskie,
> liczba na końcu pomijana, cyfry „leet” → litery, tylko litery, powtórzenia raz. `same_name_key` (duplikaty) – to samo,
> ale cyfry zostają. `GameServer.free_name`: bez przedrostka „Bot-” (`strip_bot_prefix`), zajęty nick → „ Nr”.
> `ban()` wyrzuca tylko dokładnie ten nick. Konsola: `console_command` (lista, zablokuj, odblokuj, zablokowane).
> Nie zrobione: blokada po adresie IP (w domowej sieci adresy się zmieniają – zostaje na później).

- **Gdzie:** `server.BanList`, `settings.clean_name`, `server.handle` (`name`).
- **Problem:**
  - blokada działa na nick, więc wystarczy dopisać kropkę albo użyć podobnej litery z innego alfabetu (np. cyrylicy „а”);
  - dwóch graczy może mieć ten sam nick – blokada wyrzuci obu, a w tabeli nie da się ich odróżnić;
  - człowiek może nazwać się „Bot-Panda” i udawać bota;
  - tryb konsolowy serwera nie ma żadnego sposobu blokowania ani wyrzucania graczy.
- **Propozycja:** nie pozwalać na zajęty nick (serwer dopisze numer), zastrzec przedrostek „Bot-” dla botów,
  opcjonalnie blokada po adresie IP (w oknie serwera), komendy w konsoli (`kick`, `ban`, `lista`).

### 14. Mapy o tej samej nazwie pliku – ✅ ROZWIĄZANE w 0.0.3.7
> **Jak:** klucz mapy z folderem (`mapa.map_key`): `plik.json` – folder gry, `moje/plik.json` – „Moje mapy”,
> `pobrane/plik.json` – mapy pobrane (0.0.3.6), plik spoza folderów – pełna ścieżka. `find_map` z przedrostkiem
> szuka tylko w tym folderze; `canonical_key` zamienia stare zapisy (sama nazwa pliku) i `--mapa`.
> Na liście dopiski „(moja)” i „(pobrana)”. Sprawdzone: ta sama nazwa pliku w trzech folderach, okno serwera
> (wybór po restarcie), tryb konsoli, `--mapa`.

- **Gdzie:** `mapa.list_maps`, `mapa.find_map`, `serwer.json` (zapisuje samą nazwę pliku).
- **Problem:** gdy gracz zapisze w „Moje mapy” plik o tej samej nazwie co mapa dołączona do gry
  (np. przerobioną `lesna_polana_32_21.json`), lista pokaże dwie pozycje, ale serwer zawsze wczyta tę z folderu gry.
- **Propozycja:** zapamiętywać pełną ścieżkę albo dawać mapom gracza pierwszeństwo i oznaczać je na liście („moja”).

### 15. Instalator „dla wszystkich” a folder „Moje mapy”
- **Gdzie:** `MiskiLL.iss` – `[Dirs] {userdocs}\MiskiLL\mapy`, skrót „Moje mapy”.
- **Problem:** przy instalacji z uprawnieniami administratora `{userdocs}` to Dokumenty **osoby instalującej**.
  Jeśli rodzic instaluje grę, wpisując hasło administratora na koncie dziecka, folder i skrót wskażą
  Dokumenty konta administratora – dziecko zapisze mapę gdzie indziej niż szuka gra. Ostrzeżenie
  Inno Setup na ten temat jest wyłączone (`UsedUserAreasWarning=no`).
- **Propozycja:** folder `Dokumenty\MiskiLL\mapy` niech zakłada sama gra/serwer/edytor przy starcie;
  skrót „Moje mapy” w trybie admina zastąpić np. skrótem do serwera z parametrem „otwórz folder map”.

---

## 🟢 Niski priorytet

### 16. Zapora tylko dla sieci prywatnej
Reguły w `MiskiLL.iss` mają `profile=private`. Gdy Windows uzna sieć domową za „publiczną”
(częste przy nowym Wi‑Fi), gra nie znajdzie serwera. Wystarczy dopisać w Instrukcji, jak zmienić
typ sieci na prywatną, ewentualnie pokazać to w oknie serwera, gdy nikt się nie łączy.
Przy instalacji „tylko dla mnie” reguły nie powstają wcale – Windows zapyta przy pierwszym starcie.

### 17. Wydajność botów
`ai.py`: każdy bot co tick sprawdza widoczność wszystkich przeciwników (`trace_shot`), co kilka sekund
liczy BFS po całej mapie (`find_path`), a `pick_roam_goal` za każdym razem buduje listę wszystkich kratek.
Przy 16 botach na mapie 64×64 to już zauważalna praca dla Pythona, a z piętrem 1 BFS będzie ~2× większy.
Propozycja: rozłożyć przeliczanie ścieżek botów na różne ticki, zapamiętać listę wolnych kratek po
wczytaniu mapy, w przyszłości mapa odległości (jeden BFS od flagi zamiast osobnego dla każdego bota).
Uwaga do rozgrywki: boty widzą dookoła (360°), także za plecami.

### 18. Efekty strzałów bez puli obiektów
`efekty.ShotEffects` tworzy nowe `Entity` dla każdej kulki i kawałka i kasuje je po chwili
(limit 260 kawałków). Przy wielu strzelających naraz może to powodować przycięcia. Pszczółki (`Bees`)
już mają pulę – kulki i kawałki mogą działać tak samo.

### 19. Znaczniki w nickach
Tekst w Ursinie rozumie znaczniki w nawiasach ostrych (np. `<red>`, `<scale:…>`). `clean_name` ich nie usuwa,
więc nick z `<` i `>` może zmienić wygląd napisu nad misiem, tabeli wyników i listy zdarzeń
(do sprawdzenia w grze). Propozycja: usuwać `<` i `>` z nicków (i nazw map) po stronie serwera.

### 20. Niespójne numery wersji
- `edytor_map.html` (w folderze i w `miski-ll-0.0.2.3-zrodla.zip`) ma w sobie `GAME_VERSION = "0.0.2.2"`
  – nie został przebudowany (`python mapa.py`) dla 0.0.2.3. Instalator jest poprawny, bo `Buduj_Instalator.bat`
  przebudowuje edytor, ale ktoś, kto otworzy edytor z folderu źródeł, zobaczy starą wersję.
- *(0.0.2.4: edytor przebudowany i wersja w `MiskiLL.iss` poprawiona przy tym wydaniu; sprawdzanie
  zgodności wersji nadal do zrobienia.)*
- `MiskiLL.iss` ma wersję zapasową `0.0.2.2` (w komentarzu i w `#define AppVersion`). Skrypt `.bat`
  podaje właściwą, więc to tylko kosmetyka – można ją aktualizować przy wydaniu albo zostawić bez numeru.
- Propozycja: krótki test (np. w `.bat` lub osobny skrypt), który sprawdza zgodność wersji we wszystkich plikach.

### 21. requirements.txt bez górnych ograniczeń
`ursina>=8.3` i `customtkinter>=5.2` – przyszła duża wersja Ursiny może zmienić API (shadery, `Text`, `Texture`)
i nowy komputer zbuduje grę, która nie działa. Propozycja: zapisać wersje, z którymi gra była testowana
(np. `ursina>=8.3,<9`), i zmieniać je świadomie.

### 22. Drobiazgi
- **Kolejność pakietów:** wiadomości `input` nie mają numeru – stary pakiet, który przyjdzie po nowszym,
  cofa misia na serwerze. W LAN rzadkie; numer kolejny w `input` to rozwiązuje.
- **„Duch” po ponownym uruchomieniu gry:** nowy klient ma nowy port, więc stary miś wisi jeszcze 5 s (`CLIENT_TIMEOUT`).
  Można wyrzucać starego gracza z tym samym IP i nickiem.
- **Pusta nazwa:** zmiana nazwy na pustą w menu nie trafia do serwera (zostaje stara) – drobna niekonsekwencja.
- **Dokumenty na Linuksie:** `mapa.documents_dir` używa `~/Documents`, a na polskim Linuksie folder
  nazywa się zwykle `~/Dokumenty` (`XDG_DOCUMENTS_DIR`).
- **Okno serwera:** gdy brak jakichkolwiek plików map, `first_start` może się wysypać na `next(iter(...))` –
  warto wtedy użyć mapy wbudowanej.
- **Edytor map:** zapis przez pobieranie (Firefox) ląduje w „Pobranych” – edytor o tym mówi, ale dziecko
  może nie umieć przenieść pliku; serwer mógłby też przeglądać folder „Pobrane” w poszukiwaniu map `.json` z formatem `miski-ll-mapa`.
- **Konsola obok gry:** `MiskiLL.exe` jest budowany z konsolą (komunikaty), co dla dzieci wygląda jak błąd –
  można ją ukryć i pisać dziennik do pliku w `%APPDATA%\MiskiLL`.
- **Serwer `.exe` z `--konsola`:** `MiskiLL-Serwer.exe` jest okienkowy (bez konsoli), więc opcja `--konsola`
  w nim nic nie pokaże i nie zada pytań – patrz „Najdalsze plany”.
- **Kopia robocza z historią git** była tylko w kontenerze; źródłem prawdy jest folder `miski-ll/` i zip źródeł.
  Warto trzymać kod w repozytorium GitHub (MiskiLL) i budować z niego.

---

## ⏸ Odłożone – serwer konsolowy i gra przez internet

Te sprawy mają znaczenie dopiero wtedy, gdy serwer będzie stawiany w konsoli (Linux, Windows Server,
VPS) albo gdy będzie się grało przez internet. Decyzja z 16.12.2026: to najdalsze plany, w najbliższym
czasie się tym nie zajmujemy. W domowej sieci LAN nie przeszkadzają.

### 2. Okno serwera na Linuksie bez ekranu
- **Gdzie:** `server.py` → `main()` łapie tylko `ImportError` przy `import serwer_okno`.
- **Problem:** na Linuksie z zainstalowanym tkinterem i customtkinterem, ale **bez ekranu**
  (serwer w szafie, VPS, SSH), import się udaje, a błąd przychodzi dopiero przy tworzeniu okna
  (`_tkinter.TclError: no display name`). Serwer kończy się wyjątkiem zamiast przejść do trybu konsoli.
  (W kontenerze bez tkintera przejście do konsoli działa poprawnie – sprawdzone.)
- **Propozycja:** łapać też `TclError` przy tworzeniu okna, a na Linuksie sprawdzać `DISPLAY` /
  `WAYLAND_DISPLAY` przed próbą otwarcia okna. Wiąże się z serwerem konsolowym (najdalsze plany).

### 6. Brak limitu graczy i ochrony przed zalewem pakietów
- **Gdzie:** `server.handle` (hello), `GameServer.step`.
- **Problem:**
  - każdy pakiet `hello` z nowego adresu/portu tworzy nowego gracza – nie ma limitu, a każdy dostaje stan 30 razy na sekundę;
  - odpowiedź `welcome` jest ok. 200× większa niż zapytanie, więc serwer w internecie z podrobionym
    adresem nadawcy mógłby posłużyć do ataku „wzmocnienia” na kogoś innego;
  - zmiana nazwy (`name`) nie ma limitu – można zasypać dziennik i listę zdarzeń.
- **Propozycja:** limit graczy (np. 16, ustawiany w oknie serwera), `welcome` dopiero po krótkim
  „uścisku dłoni” (serwer odsyła mały token, klient go powtarza), limit pakietów na adres,
  limit zmian nazwy (np. raz na 5 s). W LAN dla dzieci ryzyko jest małe, ale **dla serwera w internecie to konieczne**.

### 9. Serwer po 1 s przyjmuje dowolną pozycję klienta
- **Gdzie:** `server.follow_client` (`FOLLOW_GRACE`).
- **Problem:** poprawka z 0.0.2.2 (słuszna – usunęła „kulki w bok”) ma skutek uboczny: zmodyfikowany
  klient może wysłać pozycję w drugim końcu mapy i po sekundzie tam „przeskoczyć” (np. prosto do flagi).
  Sprawdzany jest tylko środek misia (`is_wall`), nie to, czy da się tam dojść. Podobnie stopy można
  trzymać stale `MAX_JUMP_Z` nad podłogą (unoszenie się).
- **Propozycja:** po `FOLLOW_GRACE` przyjmować pozycję tylko w rozsądnym promieniu albo gdy jest
  osiągalna (BFS po kratkach, i tak jest w `common.find_path`); w pozostałych przypadkach wysłać klientowi
  korektę pozycji (nowy typ wiadomości), zamiast zgadzać się na wszystko. Dla gry dzieci w domu to niski
  priorytet; dla serwera publicznego – średni.

### 11. Rozmiar pakietu stanu
- **Gdzie:** `server.state_message`.
- **Problem:** przy 16 misiach, 6 zdarzeniach i 8 strzałach stan ma ok. **3,2 KB** (zmierzone), wysyłany
  30 razy na sekundę do każdego gracza – to 3 fragmenty IP na pakiet. W LAN to nie problem, w internecie
  zwiększa straty. Przy trybach z bombą i piętrach pakiet jeszcze urośnie.
- **Propozycja:** krótsze dane misia (np. lista zamiast słownika), zdarzenia wysyłane tylko raz (z numerem),
  rzadziej wysyłane pola, które się nie zmieniają (fragi, zgony, nazwy).

---

## Plany na przyszłość

Punkty od autora gry (zapisane wiernie), pod każdym krótkie uwagi techniczne. Kolejność według
priorytetów ustalonych przez autora 16.12.2026.

### 1. Mapy z parterem i piętrem 1 – PRIORYTET

Pierwotny punkt od autora (zapisany wiernie):

> Rozwinięcie map do 3 poziomów - parter, piętro 1 i piętro 2. W edytorze map każdy poziom (piętro) powinno być edytowane osobno, jedynie wejście z niższego poziomu (schodami) powinno być widoczne na piętrze wyższym.

**Zmiana z 16.12.2026 (decyzja autora):** to jest teraz najważniejsze zadanie. Robimy grę z **parterem
i piętrem 1**; piętra 2 na razie nie planujemy.

> **Zrobione w 0.0.3.0:** format mapy 2 z listą pięter, kratka jako „słupek” odcinków (podłoga, ściana, strop)
> w `GameMap` – ruch, grawitacja, strop nad głową, strzały, BFS botów (kratka + wysokość podłogi) i flagi działają
> na obu piętrach; piętro 1 na wysokości poziomu 6 parteru (schody 1…6 prowadzą na nie); ściany parteru bez piętra
> nad sobą kończą się murkiem 1 m nad podłogą piętra; edytor z zakładkami „Parter / Piętro 1”, narzędziem
> „Pusto”, podglądem schodów z parteru na piętrze i sprawdzaniem (dojście po schodach, za niski strop, piętro
> bez wejścia); nowa mapa „Miodowy Most 32-21”. Piętro 2: format już na nie pozwala (lista pięter), gra i edytor
> obsługują na razie dwa poziomy.
>
> **0.0.3.1 (decyzja autora 16.12):** dodane **piętro 2** – trzy poziomy w grze i edytorze (zakładka „Piętro 2”),
> schody z piętra 1 na 2, nowa mapa „Miodowa Wieża 32-21”. Wersja 0.0.3.0 (tylko piętro 1) zostaje jako zip do powrotu.

**Uwagi techniczne:**
- Dziś „poziomy” 0–6 to tylko wysokość podłogi w kratce – pod podwyższeniem nie ma przestrzeni.
  Prawdziwe piętro to osobna siatka (parter + piętro 1), więc w jednej kratce mogą stać dwa misie
  jeden nad drugim. Trzeba zmienić: format mapy (`"version": 2`, lista pięter – patrz problem 4),
  kolizje i grawitację (podłoga = najbliższa podłoga pod stopami), strzały (`trace_shot` musi uwzględniać
  strop), BFS botów (węzeł = kratka + piętro, przejście tylko schodami), widoczność dla botów, budowę świata
  w kliencie (strop, otwory na schody) i edytor.
- Format warto od razu zrobić jako listę pięter (a nie „parter + jedno pole na piętro”), żeby piętro 2
  dało się kiedyś dodać bez kolejnej zmiany formatu – ale edytor i gra obsłużą na razie tylko 2 poziomy.
- Zanim zaczniemy: ~~problem 3 (mapa jako argument zamiast globalnej)~~ (zrobione w 0.0.2.5), problem 4 (wersja formatu)
  i kompresja mapy z problemu 5 (mapa z piętrem to ok. 26 KB w jednym pakiecie).
- Edytor: zakładki „Parter / Piętro 1”; na piętrze 1 wyszarzone schody prowadzące z parteru
  (tylko do podglądu), sprawdzanie, czy schody mają wyjście na górze.
- Stare mapy (wersja 1) wczytywane jako sam parter.

### 2. Nowe tryby gry i mapy oznaczone trybami

> Dodanie trybów gry: podłożenie bomby i walka drużynowa na wyniszczenie. Warto aby po wybraniu trybu gry widoczne były jedynie mapy dla tego trybu. Wprowadzić w edytorze map oznaczenie do jakich trybów się nadają. Czyli mapy z podkładaniem bomby muszą mieć miejsce na podłożenie bomby, mapy z przejęciem flagi muszą mieć miejsce na flagę. Twórca mapy powinien mieć możliwość zaznaczenia do jakich trybów przeznaczona jest mapa. Tryb każdy na każdego obejmowałby wszystkie mapy.

**Uwagi techniczne:**
- Dziś tryb to `if self.ctf` w wielu miejscach serwera, klienta i botów. Przed dodaniem dwóch trybów warto
  wydzielić tryb do osobnej klasy (np. `tryby.py`: `KazdyNaKazdego`, `Flaga`, `Bomba`, `Wyniszczenie`)
  z metodami: wybór punktu odrodzenia, czy można strzelać do kogo, co robić co tick, co wysłać klientom, cele botów.
- Mapa dostaje pole `"modes": ["dm", "ctf", "bomb", "tdm"]` (zaznaczane w edytorze) oraz nowe znaki:
  miejsca podłożenia bomby (np. 2 strefy A/B) i strefy startu drużyn. `mapa.problems()` sprawdza, czy mapa ma
  to, czego wymaga zaznaczony tryb (flaga → bazy B/P, bomba → co najmniej jedna strefa, drużyny → odrodzenia b/p),
  a edytor pokazuje to od razu na liście „Sprawdzanie mapy”.
- Okno serwera: najpierw wybór trybu, potem lista tylko pasujących map (dla „każdy na każdego” – wszystkie mapy).
  Stare mapy bez pola `modes` można przypisać automatycznie: z bazami B/P → flaga + drużyny + każdy na każdego.
- Bomba i wyniszczenie to tryby rundowe (bez odrodzenia w trakcie rundy) – potrzebny jest stan rundy,
  odliczanie, widz po śmierci (kamera na koledze z drużyny) oraz nowe zachowania botów (podłóż / rozbrój / pilnuj).
- Każdy nowy tryb zmienia protokół – podnieść `PROTOCOL_VERSION`.

### 3. Serwer z oknem i serwer w konsoli – NAJDALSZE PLANY

> Serwer ma mieć interfejs graficzny w menu Start, ale ma też istnieć wersja uruchamiana w konsoli na wypadek stawiania serwera na Linuxie, serwerze Windows czy hostowana u dostawcy serwerów wirtualnych.

**Zmiana z 16.12.2026 (decyzja autora):** serwer konsolowy i gra przez internet są przesunięte
na sam koniec planów – w najbliższym czasie się tym nie zajmujemy. Na razie zostaje okno serwera i gra w LAN.

**Uwagi techniczne (na później):**
- Tryb `--konsola` już istnieje w `server.py`, ale: (a) `MiskiLL-Serwer.exe` jest okienkowy, więc w Windows
  trzeba zbudować osobny `MiskiLL-Serwer-Konsola.exe` (PyInstaller z `console=True`, bez customtkintera);
  (b) na Linuksie wybór okna/konsoli musi uwzględniać brak ekranu (problem 2).
- Serwer bez ekranu nie może pytać (brak klawiatury, np. usługa systemd): wszystko z pliku ustawień
  i opcji (`--mapa`, `--boty`, `--tryb`, `--port`, `--limit-graczy`), ścieżka do pliku ustawień i map podawana opcją.
- Komendy w konsoli: `lista`, `kick`, `ban`, `odbanuj`, `mapa`, `restart`, `koniec` – to, co dziś jest tylko w oknie.
- Dla serwera w internecie konieczne są problemy 5, 6, 7, 9 i 11 (sekcja „Odłożone”) (pakiety w kawałkach, limit graczy, uścisk dłoni,
  ograniczenie teleportów), a gra musi umieć łączyć się po nazwie/IP bez wyszukiwania w LAN
  (pole „Adres serwera” w menu zamiast samej opcji `--host`).
- Linux: paczka do uruchomienia z `python3 server.py --konsola` (sam standardowy Python) i przykładowy plik
  usługi systemd; opcjonalnie obraz Docker.

### 4. Głosowanie po zakończeniu rundy

Punkty od autora (zapisane wiernie, 17.12.2026):

> * głosowanie na następną mapę po zakończeniu rundy,
> * głosowanie na tryb gry po zakończeniu rundy,

Uwagi techniczne: po końcu rundy serwer wysyła listę map (i trybów, które dana mapa obsługuje – pole trybów
z formatu mapy 2), gracze głosują przez kilkanaście sekund, wygrywa większość (remis – losowo). Boty nie głosują.
Nowa mapa trafia do graczy przez istniejące pobieranie map.

### 5. Apteczki i zróżnicowane bronie

Punkty od autora (zapisane wiernie, 17.12.2026):

> * Dodanie apteczek przywracających HP.
> * Dodanie zróżnicowanych broni.

Uwagi techniczne: apteczki i bronie jako przedmioty do podniesienia, stawiane w edytorze map (nowy rodzaj
kratki), z czasem odnowienia po podniesieniu; serwer pilnuje HP i rodzaju broni. Bronie różnią się
szybkostrzelnością, obrażeniami i zasięgiem kulek; boty powinny umieć szukać apteczek.

---

**Kolejność prac (po decyzji z 16.12.2026):**
1. Porządki pod piętro: problemy 3 i 4 (mapa jako argument, wersja formatu mapy) oraz kompresja mapy z problemu 5.
   Przy okazji szybkie poprawki z 🔴: problem 1 (port na Windows).
2. **Plan 1 – parter i piętro 1** (format mapy, ruch, strzały, boty, świat w grze, edytor z zakładkami).
3. Plan 2 – nowe tryby (bomba, walka drużynowa na wyniszczenie) i mapy oznaczone trybami; tryby od razu
   będą korzystały z pięter.
4. Pozostałe sprawy 🟠 i 🟢 – na bieżąco, przy okazji wersji, które dotykają tych samych plików.
5. Na końcu (najdalsze plany): plan 3 – serwer konsolowy i gra przez internet razem z problemami z sekcji „Odłożone”.
