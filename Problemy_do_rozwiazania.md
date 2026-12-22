# Miśki LL – problemy do rozwiązania

Przegląd kodu wersji **0.0.6.25** (20.12.2026), przed zamknięciem wersji 0.0.6 (nowe bronie). Sprawdzone:
serwer, boty, klient, efekty, protokół, mapy i pobieranie map, wyszukiwanie serwerów, okno serwera, skrypt budowania.
Kod gry nie był zmieniany – to lista spraw z propozycjami poprawek.

**Aktualizacja 0.0.6.26 (20.12.2026):** za zgodą autora rozwiązane 18, 19, 21, punkt A problemu 5 (bronie jako
jedna bryła) i kulki poprzedniego serwera z problemu 12.
**Aktualizacja 0.0.6.27:** rozwiązany punkt B problemu 5 (misie z 6 brył) i nowy problem 26 (ujemna odległość strzału).
**Aktualizacja 0.0.6.28:** rozwiązany punkt C problemu 5 (pula efektów strzałów).
**Aktualizacja 0.0.6.29:** rozwiązany punkt D – problem 5 zamknięty.
**Aktualizacja 0.0.6.30:** problem 24 – zrobiony jeden spis broni (`WEAPON_STATS`).
**Aktualizacja 0.0.6.31:** problem 24 rozwiązany w całości.
**Aktualizacja 0.0.6.32:** z problemu 12 rozwiązana kolejność pakietów (numer `"q"` w `input`).
**Aktualizacja 0.0.6.33:** problem 22 rozwiązany (`"dr"` tylko po zmianie i co 0,5 s, misie jako listy; protokół 17).
**Aktualizacja 0.0.6.34:** problem 8 rozwiązany (`sprawdz_wersje.py`, wywoływany w `Buduj_Instalator.bat`).
**Aktualizacja 0.0.6.35:** problem 23 – decyzja autora: snajpa 100 HP (było 1000), seria polewaczki 17 kulek (było 20).
**Aktualizacja 0.0.6.36:** problem 9 rozwiązany (górne granice w `requirements.txt`, `requirements-narzedzia.txt`, `sprawdz_biblioteki.py` w `.bat`).
**Aktualizacja 0.0.6.37:** z problemu 25 – imiona botów (Mariola, Kolanija) i przedrostek „Bot-” do wyboru w oknie serwera.
**Aktualizacja 0.0.6.38:** problem 25 rozwiązany (tryb w liście serwerów czyszczony `clean_text`).
**Aktualizacja 0.0.6.39:** problem 11 rozwiązany (pytanie i kopia robocza w edytorze, `sprawdz_edytor.py`, mapa od 4×4).
**Aktualizacja 0.0.6.40:** z problemu 12 rozwiązane: pusta nazwa („Wstydliwy_N”) i bezczynność przy otwartym menu (2 min).
**Aktualizacja 0.0.6.41:** z problemu 12 rozwiązane: gra bez konsoli (dziennik w pliku z limitem rozmiaru) i `zablokuj <numer>`.
**Aktualizacja 0.0.6.42:** problem 17 – gra zapisuje dane o ekranie i DPI do `gra.log` (p. 1 propozycji); poprawka po dzienniku od gracza z problemem.
**21.12 (bez nowej wersji):** z problemu 12 usunięty punkt „Edytor map w Firefoksie” – decyzja autora: to nie problem.; punkt „Kod w repozytorium” też – autor trzyma kod na GitHubie.
**21.12 – analiza awarii serwera (bez zmian w kodzie):** nowy problem 27 🔴 – jeden błąd sieci Windows zatrzymuje serwer na dobre.
**Aktualizacja 0.1.0.0:** problem 27 rozwiązany (decyzja autora: A+B+C+D). Numer 0.1.0.0 zamiast 0.0.6.43 – decyzja autora.
**21.12 – analiza wydajności sieci (bez zmian w kodzie):** nowy problem 28 – stan gry przy 16 misiach bywa większy niż jeden pakiet.
**Aktualizacja 0.1.0.1:** problem 28 rozwiązany (decyzja autora: A+B+C+D; protokół 18). 16 misiów: stan ~1300 → ~600 B, nic nie jest dzielone.
**Aktualizacja 0.1.0.2:** problem 17 – poprawka na podstawie `gra.log` od autora (do potwierdzenia); dopisane problemy 29 i 30.
**Aktualizacja 0.1.0.3:** problem 17 – druga poprawka po teście autora (kroki zmiany ekranu po kolei, strzałka myszy); 30 usunięty (pomyłka).
**Aktualizacja 0.1.0.4:** problem 17 – bez migania: poprawiamy tylko obraz, który nie wypełnia monitora.
**Aktualizacja 0.1.0.5:** problem 17 – sprawdzenie według rozmiaru ekranu z Windows; gdy tryb monitora się nie zmienił – okno bez ramek na cały monitor.
**Aktualizacja 0.1.0.6:** problem 17 – decyzja autora: pełny ekran bez zmiany trybu monitora, rozdzielczość tylko obrazu 3D, nowa rozdzielczość na próbę (15 s).
**Aktualizacja 0.1.0.7:** problem 17 – na początek i jako fabryczna mniejsza rozdzielczość obrazu 3D (1280x720).
**Aktualizacja 0.1.0.8:** problem 17 – zmiana rozdzielczości w menu widoczna bez ponownego startu.
**Aktualizacja 0.1.0.9:** problem 17 – druga próba (bez ruszania okna, dziennik bufora), potwierdzenie 10 s.
**Aktualizacja 0.1.0.10:** problem 17 – w czasie próby rozdzielczości menu znika (zasłaniało obraz), pytanie na pasku na dole.
**Aktualizacja 0.1.1.0 (22.12.2026):** koniec wersji testowej. Rozwiązane: 17 (potwierdzone przez autora), 23 (balans broni – decyzja autora)
i 29 (równe drużyny). Z planu 5 zrobiony wybór drużyny; zostało balansowanie według skuteczności.
**Aktualizacja 0.1.2.0 (22.12.2026):** plik ustawień `serwer.cfg` (`--cfg PLIK`) – pierwszy krok do planu 2 (serwer na VPS).
**Aktualizacja 0.1.3.1 (22.12.2026):** edytor tworzy i zapisuje mapy od 8×8 (decyzja autora; od 0.0.6.39 było od 4×4). Gra dalej wczytuje mniejsze.
**Aktualizacja 0.1.3.2 (22.12.2026):** każdy tryb gry zaznacza się w edytorze osobno (decyzja autora), format mapy 4; protokół 21. Dopisany plan 6.
**Aktualizacja 0.1.3.5 (22.12.2026):** duże mapy rozłączały gracza (budowa świata ponad 5 s ciszy) – rozwiązane, budowa świata w ułamku sekundy.
**Aktualizacja 0.1.3.0 (22.12.2026):** z planu 1 zrobiona walka drużynowa (`tdm`: fragi drużyny, z odrodzeniem) i oznaczenie map; protokół 20.

Oprócz czytania kodu zrobione były testy (w kontenerze z Linuksem, bez karty graficznej):
- **Odporność serwera:** 60 000 losowych, zepsutych wiadomości (złe typy, brakujące pola, NaN, ogromne liczby
  i napisy, cudze adresy) wysłanych prosto do `GameServer.handle` – **serwer ani razu się nie wysypał**.
- **Wydajność serwera:** 16 botów przez 2 minuty na każdej z 9 map w trybie flag (z bronią rozdawaną botom co 3 s):
  tick średnio 0,4–0,6 ms, najdłuższy 3,3 ms (limit to 33 ms). Serwer ma duży zapas.
- **Rozmiar stanu gry:** 16 botów, 5 minut na mapach z dużą liczbą broni – spakowany stan średnio 0,9 KB,
  najwięcej 1,26 KB (mieści się w jednym kawałku sieci, ~1,47 KB). Od 0.0.6.33 (problem 22) średnio 0,77 KB.
- **Klient pod Xvfb** (12 botów, „Smaczne popołudnie”): bez błędów w dzienniku, bez wycieku encji
  (liczba encji rośnie, dopóki przybywa broni po zabitych misiach, potem stoi). Liczenie osobno rysowanych brył – problem 5.
- **Awarie serwera (21.12, problem 27):** ~15 godzin gry na fałszywym zegarze (9 map × tryby, 16 misiów, wejścia,
  wyjścia, głosowania, wszystkie bronie) – 0 wyjątków, pamięć stała (~70–90 MB). Tick średnio 0,5 ms, 99% < 1,6 ms.
- **Wydajność sieci (21.12, problem 28, pomiary po 0.1.0.1):** stan gry raz na tick, ten sam dla każdego gracza.

  | Misiów (ludzi) | Stan średnio (do 0.1.0.0) | Stan średnio (0.1.0.1) | Największy (0.1.0.1) | > 1472 B | Na gracza (0.1.0.1) |
  |---|---|---|---|---|---|
  | 8 (4) | ~810 B | ~430 B | ~820 B | 0% | ~13 KB/s |
  | 16 (8) | ~1300 B (15–19% dzielonych) | ~595 B | ~1020 B | 0% | ~17 KB/s |

  Gracz wysyła ~180 B × 30/s (~5,5 KB/s). Kodowanie stanu 0,13 ms na tick. Przy 30% zgubionych stanów rzadkie
  pola misiów (nick, wynik, bronie) są nieaktualne najwyżej ~0,5 s, ~3,6% strzałów nie jest narysowanych (tylko
  obraz – trafienia liczy serwer). Wcześniej (0.0.6.25) zmierzone i poprawione: płynność ruchu przy nierównych
  pakietach, kompensacja opóźnienia przy strzale.

Z listy usunięto opisy spraw już rozwiązanych (zostały jednym wierszem w tabeli; jak je rozwiązano, opisuje
`CHANGELOG.md`, a poprzednia wersja tej listy jest w `miski-ll-0.0.6.25-zrodla.zip`). Stare numery zostają,
nowe sprawy mają numery od 18.

**Priorytety:**
- 🔴 **Wysoki** – może popsuć grę; warto zrobić najpierw.
- 🟠 **Średni** – błąd albo kłopot, który gracze zobaczą w zwykłej grze.
- 🟢 **Niski** – porządki, wygoda, drobne niespójności.
- ⏸ **Odłożone** – ważne dopiero dla serwera w konsoli i gry przez internet (najdalsze plany).

Na końcu jest sekcja **„Plany na przyszłość”** (punkty od autora gry) z uwagami technicznymi.

---

## Zamknięcie wersji testowej – zrobione w 0.1.1.0

Bronie, wydajność, biblioteki, pełny ekran i balans są zamknięte; `TEST_BUILD = False`. Apteczki i boty szukające broni – plan 4.

---

## Podsumowanie

| # | Problem | Priorytet |
|---|---------|-----------|
| 1 | ~~Boty w trybie flag potrafią zatrzymać serwer~~ – **rozwiązane w 0.0.4.1** | ✅ |
| 2 | ~~Nick nad misiem nie zmienia się po zmianie nazwy~~ – **rozwiązane w 0.0.4.2** | ✅ |
| 3 | ~~Powrót do gry po awarii: „duch” i nick z numerem~~ – **rozwiązane w 0.0.4.3** | ✅ |
| 4 | ~~Reguła zapory tylko dla sieci prywatnej~~ – **rozwiązane w 0.0.4.12** | ✅ |
| 5 | ~~Wydajność na słabszych komputerach~~ – **rozwiązane w 0.0.6.25–0.0.6.29** (pętla klatki, bronie, misie, efekty, mapa) | ✅ |
| 6 | ~~Znaczniki Ursiny (`<red>` itp.) w nickach i nazwach map~~ – **rozwiązane w 0.0.4.9** | ✅ |
| 7 | ~~Mapy wczytywane wiele razy~~ – **rozwiązane w 0.0.4.11** | ✅ |
| 8 | ~~Numer wersji w `edytor_map.html` – nic tego nie pilnuje~~ – **rozwiązane w 0.0.6.34** (`sprawdz_wersje.py`) | ✅ |
| 9 | ~~Wersje bibliotek bez górnych granic~~ – **rozwiązane w 0.0.6.36** (`requirements*.txt`, `sprawdz_biblioteki.py`) | ✅ |
| 10 | ~~Pętla serwera: budzenie co 2 ms, nierówne ticki~~ – **rozwiązane w 0.0.4.14** | ✅ |
| 11 | ~~Edytor map: brak ostrzeżenia o niezapisanej mapie, sprawdzanie mapy napisane drugi raz w JS~~ – **rozwiązane w 0.0.6.39** | ✅ |
| 12 | Drobiazgi (Dokumenty na Linuksie; reszta rozwiązana w 0.0.6.26–0.0.6.41) | 🟢 |
| 13 | Okno serwera na Linuksie bez ekranu kończy się błędem zamiast przejść do konsoli | ⏸ |
| 14 | Brak limitu graczy i ochrony przed zalewem pakietów | ⏸ |
| 15 | Serwer wierzy klientowi: pozycja po 1 s, luneta, chwila cofnięcia przy strzale | ⏸ |
| 16 | ~~Pakiet stanu dzielony na 2–3 kawałki~~ – **rozwiązane w 0.0.6.25** (zlib) | ✅ |
| 17 | ~~Na niektórych komputerach pełny ekran nie mieści się na monitorze~~ – **rozwiązane w 0.1.0.2–0.1.0.10** (pełny ekran bez zmiany trybu monitora, rozdzielczość obrazu 3D na próbę; potwierdzone przez autora) | ✅ |
| 18 | ~~Własny strzał z bazi jest cichy, a strzał ze snajpy gra dźwięk bazi~~ – **rozwiązane w 0.0.6.26** | ✅ |
| 19 | ~~Drugi taki sam strzał nie jest rysowany~~ – **rozwiązane w 0.0.6.26** (numer strzału, protokół 16) | ✅ |
| 20 | ~~(numer wolny – sprawa dopisana do problemu 5)~~ | – |
| 21 | ~~Szturmak strzela wolniej, niż powinien~~ – **rozwiązane w 0.0.6.26** | ✅ |
| 22 | ~~Stan gry: broń po zabitych misiach wysyłana 30 razy na sekundę~~ – **rozwiązane w 0.0.6.33** (protokół 17) | ✅ |
| 23 | ~~Balans broni~~ – **rozwiązane** (0.0.6.35 i decyzja autora z 22.12.2026) | ✅ |
| 24 | ~~Nadmiarowy i powtórzony kod~~ – **rozwiązane w 0.0.6.30–0.0.6.31** (spis broni, `modele.py`, porządki) | ✅ |
| 25 | ~~Drobiazgi z przeglądu 0.0.6.25 (nazwy botów, tryb w liście serwerów)~~ – **rozwiązane w 0.0.6.37–0.0.6.38** | ✅ |
| 26 | ~~Strzał z bliska ma ujemną odległość – gry odrzucają cały stan przez 0,3 s~~ – **rozwiązane w 0.0.6.27** | ✅ |
| 27 | ~~Jeden błąd sieci Windows (albo błąd w kodzie) zatrzymuje serwer na dobre~~ – **rozwiązane w 0.1.0.0** (łapanie błędów gniazda, pętla odporna na wyjątki, okno wznawia serwer) | ✅ |
| 28 | ~~Stan gry przy 16 misiach większy niż jeden pakiet~~ – **rozwiązane w 0.1.0.1** (stan ~2× mniejszy, protokół 18) | ✅ |
| 29 | ~~CTF: ludzie w jednej drużynie, gdy nie ma już botów~~ – **rozwiązane w 0.1.1.0** (równy podział ludzi, boty dopełniają drużyny) | ✅ |
| 30 | ~~Serwer bez ikonki gry~~ – pomyłka (autor: ikonka jest), numer wolny | – |

---

## 🟢 Niski priorytet

### 12. Drobiazgi
- **Dokumenty na Linuksie:** `mapa.documents_dir` używa `~/Documents`, a na polskim Linuksie folder
  nazywa się zwykle `~/Dokumenty` (`XDG_DOCUMENTS_DIR`).

---

## ⏸ Odłożone – serwer konsolowy i gra przez internet

Te sprawy mają znaczenie dopiero wtedy, gdy serwer będzie stawiany w konsoli (Linux, Windows Server,
VPS) albo gdy będzie się grało przez internet. Decyzja z 16.12.2026: to najdalsze plany. W domowej sieci LAN
nie przeszkadzają. Test z 20.12.2026: zepsute pakiety nie wywracają serwera (60 000 prób) – zostaje tylko to, co niżej.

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
  - `step` odbiera pakiety, dopóki są – zalew pakietów zagłodzi ticki gry; serwer rozpakowuje też (zlib, do 256 KB)
    każdy pakiet zaczynający się od „x”, także od obcych;
  - zmiana nazwy (`name`) nie ma limitu – można zasypać dziennik i listę zdarzeń;
  - słownik `ban_logged` (ostatnia próba wejścia zablokowanego) rośnie z każdym nowym portem i nigdy nie jest czyszczony;
  - gra: lista serwerów (`ServerFinder`) przyjmuje beacony z dowolnym znacznikiem – obcy program może ją zapchać.
- **Propozycja:** limit graczy (np. 16, ustawiany w oknie serwera), mapa i powitanie dopiero po krótkim
  „uścisku dłoni” (serwer odsyła mały token, klient go powtarza), limit pakietów na adres i na jeden obrót
  pętli, rozpakowywanie tylko od graczy, limit zmian nazwy (np. raz na 5 s), sprzątanie `ban_logged`.
  W LAN dla dzieci ryzyko jest małe, ale **dla serwera w internecie to konieczne**.

### 15. Serwer wierzy klientowi
- **Gdzie:** `server.follow_client` (`FOLLOW_GRACE`), `apply_input` (`"zm"`, `"rt"`).
- **Problem:** zmodyfikowany klient może:
  - wysłać pozycję w drugim końcu mapy i po sekundzie tam „przeskoczyć” (np. prosto do flagi) – sprawdzane jest tylko,
    czy środek misia nie jest w ścianie (`solid_at`); stopy można też trzymać stale `MAX_JUMP_Z` nad podłogą;
  - zawsze wysyłać „patrzę przez lunetę” (`"zm"`) – snajpa strzela wtedy bez odchylenia także z biodra;
  - wybierać chwilę cofnięcia misiów przy strzale (`"rt"`, do 0,3 s wstecz) – łatwiej trafić biegnącego.
- **Propozycja:** po `FOLLOW_GRACE` przyjmować pozycję tylko w rozsądnym promieniu albo gdy jest osiągalna
  (`GameMap.find_path`), w pozostałych przypadkach korekta pozycji dla klienta (nowy typ wiadomości); lunetę liczyć
  na serwerze (np. czas od włączenia), `"rt"` ograniczać do zmierzonego opóźnienia gracza. Dla gry dzieci w domu – niski
  priorytet; dla serwera publicznego – średni.

---

## Plany na przyszłość

Punkty od autora gry (zapisane wiernie), pod każdym krótkie uwagi techniczne. Plan „mapy z parterem
i piętrami” jest zrobiony (0.0.3.0 – piętro 1, 0.0.3.1 – piętro 2) i zniknął z listy.

### 1. Nowe tryby gry i mapy oznaczone trybami

> Dodanie trybów gry: podłożenie bomby i walka drużynowa na wyniszczenie. Warto aby po wybraniu trybu gry widoczne były jedynie mapy dla tego trybu. Wprowadzić w edytorze map oznaczenie do jakich trybów się nadają. Czyli mapy z podkładaniem bomby muszą mieć miejsce na podłożenie bomby, mapy z przejęciem flagi muszą mieć miejsce na flagę. Twórca mapy powinien mieć możliwość zaznaczenia do jakich trybów przeznaczona jest mapa. Tryb każdy na każdego obejmowałby wszystkie mapy.

**Uwagi techniczne:**
- Już jest (od 0.0.3.0): pole `"modes"` w formacie mapy 2, zaznaczane w edytorze (`dm`, `tdm`, `ctf`, od 0.1.3.2
  każdy osobno), a serwer odrzuca mapę bez oznaczenia wybranego trybu. Stare mapy bez pola dostają tryby automatycznie.
- **Zrobione w 0.1.3.0:** walka drużynowa na punkty (`tdm`, misie się odradzają). Zostaje bomba i ewentualnie wersja
  „na wyniszczenie” (bez odrodzenia w rundzie).
- Dziś tryb to `if self.ctf` / `if self.teamplay` w serwerze, kliencie i botach. Przed trybami rundowymi warto
  wydzielić tryb do osobnej klasy (np. `tryby.py`: `KazdyNaKazdego`, `Flaga`, `Bomba`, `Wyniszczenie`)
  z metodami: wybór punktu odrodzenia, czy można strzelać do kogo, co robić co tick, co wysłać klientom, cele botów.
- Nowe wartości w `modes` (np. `"bomb"`) i nowe znaki na mapie: miejsca podłożenia bomby
  (np. 2 strefy A/B). `mapa.problems()` sprawdza, czy mapa ma to, czego wymaga zaznaczony tryb
  (flaga → bazy B/P, bomba → co najmniej jedna strefa, drużyny → odrodzenia b/p), a edytor pokazuje to od razu
  na liście „Sprawdzanie mapy” (pamiętać o kopii tej logiki w JS – problem 11).
- Okno serwera: najpierw wybór trybu, potem lista tylko pasujących map (dziś lista pokazuje wszystkie mapy,
  a niepasująca jest odrzucana dopiero po kliknięciu [Restart]).
- Bomba i wyniszczenie to tryby rundowe (bez odrodzenia w trakcie rundy) – potrzebny jest stan rundy,
  odliczanie, widz po śmierci (kamera na koledze z drużyny) oraz nowe zachowania botów (podłóż / rozbrój / pilnuj).
  Nowe cele botów korzystają z map odległości (`GameMap.distance_field`, problem 1) – są tanie.
- Każdy nowy tryb zmienia protokół – podnieść `PROTOCOL_VERSION`.
- Spis broni z problemu 24 jest gotowy (`common.WEAPON_STATS`, 0.0.6.30) – tryby rundowe (np. zakup broni) mogą z niego korzystać.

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
- Dla serwera w internecie konieczne są problemy 14 i 15 (limit graczy, uścisk dłoni, ograniczenie
  zaufania do klienta), a gra musi umieć łączyć się po nazwie/IP bez wyszukiwania w LAN
  (pole „Adres serwera” w menu zamiast samej opcji `--host`).
- Linux: paczka do uruchomienia z `python3 server.py --konsola` (sam standardowy Python) i przykładowy plik
  usługi systemd; opcjonalnie obraz Docker.

### 3. ~~Głosowanie po zakończeniu rundy~~ – **zrobione w 0.0.4.4**

> * głosowanie na następną mapę po zakończeniu rundy,
> * głosowanie na tryb gry po zakończeniu rundy,

Zrobione wg uwag autora z 17.12.2026: losowe mapy, potem tryb (tylko tryby zwycięskiej mapy), każde
głosowanie do 5 s albo do zagłosowania przez wszystkich, remis – losowo spośród najlepszych, brak głosów na tryb
= tryb bez zmian. „Każdy na każdego” kończy się po 15 fragach (ustawiane). Szczegóły w CHANGELOG (0.0.4.4).

### 4. Apteczki i zróżnicowane bronie

Punkty od autora (zapisane wiernie, 17.12.2026):

> * Dodanie apteczek przywracających HP.
> * Dodanie zróżnicowanych broni.

**Bronie – zrobione w wersjach 0.0.5.0–0.0.6.25** (szczegóły w CHANGELOG): psikacz (1, bez końca pocisków),
pompka (2, kratka `G`), szturmak (3, `K`), polewaczka (4, `U`), bazia (5, `Z`), snajpa (6, `N`, luneta pod prawym
przyciskiem); amunicja i broń po zabitym misiu (0.0.6.9), kulki w kolorze broni (0.0.6.14), trafienie liczone tam,
gdzie strzelec widział misia (0.0.6.18, 0.0.6.25), autor przerobił wszystkie mapy pod nowe bronie (0.0.6.12).
Ostatnie zmiany balansu: snajpa – lufa w lunecie ucieka od razu, przeładowanie 1,5 s (0.0.6.21–0.0.6.22),
szturmak 7 HP (0.0.6.23). Balans zamknięty decyzją autora (22.12.2026).

**Zostało (proponuję do następnej wersji):**
- **Apteczki:** przedmiot do podniesienia (np. kratka `+` w edytorze), przywraca np. 50 HP do `MAX_HP`, odnawia się
  jak broń (`ITEM_RESPAWN`); miś z pełnym HP jej nie zabiera. Serwer: `update_items` (dziś tylko bronie),
  klient: model i napis, edytor: nowy znak. Format mapy: nowy znak = podnieść `MAP_VERSION` tylko dla map z apteczką.
- **Boty szukające broni i apteczek:** cel „najbliższa leżąca broń/apteczka” z mapy odległości (`distance_field`),
  gdy bot nie walczy i ma tylko psikacza albo mało HP.

### 5. Wybór drużyny i balansowanie drużyn

Punkty od autora (zapisane wiernie, 18.12.2026):

> * Możliwość wybierania drużyny (włączana i wyłączana na serwerze, połączona ze zbalansowaniem liczebności drużyn.
> * Możliwość włączania na serwerze automatycznego balansowania drużyn na podstawie skuteczności graczy mierzonej co 5-20 meczy.

**Zrobione w 0.1.1.0:** wybór drużyny przy wejściu i w menu Esc, przełącznik „Autobalans / Wybierają gracze” na serwerze,
równe drużyny (różnica najwyżej 1 miś, żadna nie jest pusta). Szczegóły w CHANGELOG.

**Zostało – balansowanie według skuteczności. Uwagi techniczne:**
- **Balansowanie wg skuteczności:** osobna opcja serwera (np. „Wyrównuj drużyny co N meczów”, N = 5–20),
  wyłączona domyślnie; gdy jest włączona, ręczny wybór drużyny jest zablokowany (albo działa tylko do najbliższego
  tasowania – do decyzji).
  - Miara skuteczności liczona przez serwer dla każdego gracza z ostatnich N meczów, np. średnia z: fragów na minutę,
    stosunku fragi/zgony i punktów za flagi (w przyszłości bomba). Trzeba ją wygładzać (minimum rozegranych minut,
    gracze z małą liczbą meczów dostają średnią serwera), żeby jeden mecz nie przestawiał wszystkiego.
  - Co N meczów (po głosowaniu, przed startem rundy) serwer dzieli graczy na dwie drużyny o możliwie równej sumie
    skuteczności przy równej liczebności – dla ≤16 graczy wystarczy proste przypisanie „najlepszy do słabszej
    drużyny” z poprawką przez zamiany par. Ograniczyć liczbę przenoszonych graczy, żeby dzieci nie miały wrażenia
    ciągłego tasowania. Boty mają „skuteczność” zależną od poziomu (1–100).
  - Gracza rozpoznaje się po nicku (jak blokady), więc statystyki w pliku obok `serwer.cfg`
    (np. `statystyki.json`, ostatnie 20 meczów na nick); po restarcie serwera nie znikają. Zmiana nicku = nowy gracz.
- Podział drużyn jest w jednym miejscu (`GameServer`: `choose_team`, `team_open`, `bot_targets`, `balance_teams`) –
  nowe tryby drużynowe z planu 1 mogą z niego korzystać.

### 6. Wybieranie map do losowania

Punkt od autora (zapisany wiernie, 22.12.2026):

> Wybieranie map do losowania z listy dostępnych. Przemyśleć co zrobić, jeżeli gracze zagłosują na tryb rozgrywki, do którego nie ma mapy wśród wybranych do losowania?

---

**Kolejność prac (stan na 22.12.2026, propozycja):**
1. Plan 5 – reszta: balansowanie według skuteczności graczy (co 5–20 meczów).
2. Plan 4 (apteczki, boty szukające broni), potem plan 1 (nowe tryby i lista map według trybu).
3. Pozostałe sprawy 🟢 – przy okazji wersji, które dotykają tych samych plików.
4. Na końcu (najdalsze plany): plan 2 – serwer konsolowy i gra przez internet razem z problemami 13–15.
