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

## Zamknięcie wersji 0.0.6 – propozycja

Żeby zamknąć temat nowych broni i wydać płynnie działającą wersję 0.0.6 (bez napisu „WERSJA TESTOWA”):

1. ~~Naprawić błędy broni: 18, 19, 21~~ – **zrobione w 0.0.6.26**.
2. ~~Wydajność: bronie na podłodze jako jedna bryła (problem 5A) i kulki przy zmianie serwera (problem 12)~~ –
   **zrobione w 0.0.6.26** (też bronie w łapach innych misiów).
3. **Decyzja autora o balansie** (problem 23) – zestawienie z rozrzutem i odrzutem: m.in. psikacz najcelniejszy z daleka, serie tracą od 10 kratek połowę obrażeń.
4. ~~**Wersje bibliotek** (problem 9)~~ – zrobione w 0.0.6.36 (Ursina przypięta do 8.3).
5. **Test na Windows** u autora: licznik FPS (prawy górny róg) na tej samej mapie przed i po poprawkach,
   gra przez Wi-Fi, kilka minut walki.
6. Wydanie: `TEST_BUILD = False`, CHANGELOG, README, Instrukcja, przebudowany edytor (problem 8).

Apteczki i boty szukające broni (plan 4) proponuję przenieść do następnej wersji – nie są potrzebne,
żeby wersja 0.0.6 działała dobrze.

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
| 17 | Na niektórych komputerach pełny ekran nie mieści się na monitorze (od 0.0.6.42 dane w `gra.log`) | 🟠 |
| 18 | ~~Własny strzał z bazi jest cichy, a strzał ze snajpy gra dźwięk bazi~~ – **rozwiązane w 0.0.6.26** | ✅ |
| 19 | ~~Drugi taki sam strzał nie jest rysowany~~ – **rozwiązane w 0.0.6.26** (numer strzału, protokół 16) | ✅ |
| 20 | ~~(numer wolny – sprawa dopisana do problemu 5)~~ | – |
| 21 | ~~Szturmak strzela wolniej, niż powinien~~ – **rozwiązane w 0.0.6.26** | ✅ |
| 22 | ~~Stan gry: broń po zabitych misiach wysyłana 30 razy na sekundę~~ – **rozwiązane w 0.0.6.33** (protokół 17) | ✅ |
| 23 | Balans broni (do decyzji autora, to nie błąd) – zestawienie z rozrzutem i odrzutem (21.12) | 🟢 |
| 24 | ~~Nadmiarowy i powtórzony kod~~ – **rozwiązane w 0.0.6.30–0.0.6.31** (spis broni, `modele.py`, porządki) | ✅ |
| 25 | ~~Drobiazgi z przeglądu 0.0.6.25 (nazwy botów, tryb w liście serwerów)~~ – **rozwiązane w 0.0.6.37–0.0.6.38** | ✅ |
| 26 | ~~Strzał z bliska ma ujemną odległość – gry odrzucają cały stan przez 0,3 s~~ – **rozwiązane w 0.0.6.27** | ✅ |
| 27 | ~~Jeden błąd sieci Windows (albo błąd w kodzie) zatrzymuje serwer na dobre~~ – **rozwiązane w 0.1.0.0** (łapanie błędów gniazda, pętla odporna na wyjątki, okno wznawia serwer) | ✅ |
| 28 | ~~Stan gry przy 16 misiach większy niż jeden pakiet~~ – **rozwiązane w 0.1.0.1** (stan ~2× mniejszy, protokół 18) | ✅ |

**Kolejność prac (propozycja):** po 0.0.6.29 – test na Windows (FPS przed/po), decyzja o balansie (23),
~~przypięcie Ursiny (9)~~ (0.0.6.36), wydanie bez napisu „WERSJA TESTOWA”. Problem 17 – gdy uda się zebrać dane od gracza,
u którego występuje. Pozostałe 🟢 przy okazji wersji, które dotykają tych samych plików, ⏸ – razem z planem 2.

---

## 🟠 Średni priorytet

### 17. Pełny ekran nie mieści się na monitorze

Zgłoszenie autora (zapisane wiernie, 18.12.2026):

> * Na niektórych komputerach w trybie pełnoekranowym obraz nie mieści się na całym monitorze (nie widać całego obrazu).

**Stan 20.12.2026:** bez zmian w kodzie od zgłoszenia; w kontenerze (bez prawdziwego monitora) nie da się tego odtworzyć.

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

**Analiza 21.12.2026 (kod gry, Ursina 8.3, Panda3D 1.10.16, screeninfo – bez monitora, tylko z kodu bibliotek):**
- **Skąd rozmiar pełnego ekranu:** Ursina przy starcie pyta `screeninfo.get_monitors()` i bierze **główny** monitor
  (`window.main_monitor`); pełny ekran = okno bez ramek o rozmiarze tego monitora, ustawiane przed utworzeniem okna
  (`win-size`) i ponownie przy przełączeniu (`window.fullscreen` → `position` = (x, y) monitora, `size` = jego
  szerokość i wysokość).
- **screeninfo zawsze podaje piksele fizyczne:** w nowej wersji (0.9) przełącza na chwilę *tylko swój wątek* w tryb
  świadomości DPI (`SetThreadDpiAwarenessContext`), w starszej (0.8.1) – cały program. Przy 125% i 1920×1080 zwraca więc
  1920×1080 **niezależnie od tego, czy gra jest świadoma DPI**.
- **Gra i Panda3D włączają świadomość DPI** (`enable_dpi_awareness` → `SetProcessDpiAwareness(2)`; Panda3D ma
  domyślnie `dpi-aware #t` i woła to samo przy tworzeniu okna). Gdy to się uda – okno 1920×1080 w pikselach fizycznych,
  pasuje.
- **Słaby punkt (najbardziej prawdopodobna przyczyna):** `enable_dpi_awareness` **nie sprawdza wyniku**.
  `SetProcessDpiAwareness` nie rzuca wyjątku, tylko zwraca kod błędu (np. `E_ACCESSDENIED`), a gra i tak zakłada, że się
  udało. Jeśli program zostanie „nieświadomy DPI” – np. we właściwościach `MiskiLL.exe` (albo `python.exe`) ustawione
  jest „Zastąp skalowanie wysokiej rozdzielczości DPI → System / System (ulepszone)”, zasady firmy/szkoły, nakładka
  zgodności Windows – to Windows powiększa okno o 125%/150%, a rozmiar z screeninfo jest już fizyczny: okno 1920×1080
  staje się 2400×1350 pikseli na ekranie 1920×1080. **Widać wtedy tylko lewą górną część obrazu** – dokładnie objaw ze
  zgłoszenia. Przy 100% ten błąd jest niewidoczny, więc pasuje do „na niektórych komputerach”.
- **Mysz:** skala z `GetDpiForSystem()` (DPI głównego monitora) – przy dwóch monitorach z różnym powiększeniem czułość
  na drugim jest inna. Na wygląd nie wpływa.
- **Mniej prawdopodobne:** gra zawsze idzie na *główny* monitor (Ursina), nawet gdy okno startowało na drugim – obraz
  pasuje, ale na innym ekranie; telewizor z overscanem (przycięte brzegi, nie błąd gry); prawdziwy pełny ekran
  w mniejszej rozdzielczości, gdy sterownik odmówi trybu.
- **Propozycja poprawki (wersja 0.0.6.42, do zgody autora):**
  1. ✅ *(zrobione w 0.0.6.42, decyzja autora: na razie tylko to)* *Dziennik przy starcie* (`gra.log`): wynik `SetProcessDpiAwareness`, rzeczywista świadomość
     (`GetProcessDpiAwareness`), DPI systemu i monitora, monitory wg screeninfo, rozmiar ekranu tak, jak widzi go
     program (`GetSystemMetrics`), rozmiar i pozycja okna po otwarciu i po każdej zmianie trybu.
  2. *Samonaprawa:* po otwarciu okna i po każdej zmianie pełnego ekranu gra porównuje okno z prostokątem monitora,
     na którym leży, **we współrzędnych samego programu** (`MonitorFromWindow` + `GetMonitorInfoW`, bez przełączania
     DPI). Gdy okno jest większe albo przesunięte – ustawia rozmiar i pozycję dokładnie na ten prostokąt.
  3. Skala myszy z `GetDpiForWindow` (monitor, na którym jest gra), z zapasem na starsze Windowsy.
  4. Gdyby to nie wystarczyło: przełącznik w menu Esc „Pełny ekran – tryb zgodności” (okno z ramką zmaksymalizowane).
- **Co sprawdzić u gracza z problemem:** powiększenie w Ustawieniach → Ekran; Właściwości `MiskiLL.exe` → Zgodność →
  „Zmień ustawienia wysokiej rozdzielczości DPI” (czy coś jest zaznaczone); plik `gra.log` (wiersze `EKRAN […]`, od 0.0.6.42).

---

## 🟢 Niski priorytet

### 23. Balans broni (do decyzji autora)
**Zestawienie z rozrzutem i odrzutem (21.12, zamiast dawnej tabeli „bez odrzutu”).** Symulacja na prawdziwym kodzie
serwera (`fire_spray`, `fire_shotgun`, `trace_bullet`, kula bazi co tick): cel stoi, celownik na środku misia,
gracz nie rusza myszą – broń sama odchyla się o rozrzut serwera (los, σ = 0,6 × spread) i odrzut z gry
(`rifle_kick`, `smg_kick`; każda kulka serii leci już z podbitego celownika, także pierwsza). Miś trafiony, gdy kulka
przejdzie bliżej niż 0,33 kratki od jego środka. 1000–4000 prób na pole.

| Broń | 3 kratki | 10 kratek | 20 kratek | Uwagi |
|------|----------|-----------|-----------|-------|
| Psikacz (7 HP, co 0,3 s) | 100% – 23 HP/s | 100% – 23 HP/s | 100% – 23 HP/s | **bez rozrzutu i odrzutu** – trafia zawsze do 40 kratek |
| Pompka (10 kulek po 10→1 HP) | 10 z 10 kulek – **100 HP** | 3 z 10 – **9 HP** | 0 (zasięg 18 kratek) | 1 strzał/s |
| Szturmak, seria 9 (0,9 s) | 9 z 9 – **63 HP** | 4,4 z 9 – **31 HP** | 1,5 z 9 – **11 HP** | bez odrzutu byłoby 63 / 62 / 49 HP |
| Polewaczka, seria 20 (0,67 s) | 19,3 z 20 – **97 HP** | 8,7 z 20 – **43 HP** | 3,0 z 20 – **15 HP** | bez odrzutu byłoby 100 / 94 / 62 HP |
| Polewaczka od 0.0.6.35, seria 17 (0,57 s) | 17 z 17 – **85 HP** | 8,5 z 17 – **43 HP** | 2,9 z 17 – **15 HP** | |
| Bazia (400 HP, co 3 s) | 100% | 100% | 100% | cel stoi; lot kuli 0,2 / 0,65 / 1,3 s |
| Snajpa z biodra | 100% | 88% | 53% | rozrzut ~2° |
| Snajpa z lunetą, strzał po 0,5 / 1 / 2 s | 100 / 100 / 100% | 100 / 94 / 88% | 80 / 59 / 46% | lufa sama się kołysze |

Trafienia kolejnych kulek serii (10 kratek): szturmak 98, 95, 88, 74, 51, 24, 7, 0, 0%; polewaczka – pierwsze 6 kulek
~90%, od 10. poniżej 45%, od 15. prawie nic. Z 20 kratek szturmak trafia głównie 1.–2. kulką, polewaczka 1.–5.

Wnioski:
- **Odrzut decyduje** o broni z serią: od 10 kratek „puszczona” seria traci połowę obrażeń, z 20 – ¾. Odrzut nie
  wraca sam – po serii celownik zostaje wyżej (szturmak +6° w górę, +3° w prawo), więc następna seria bez ruchu myszą
  trafia jeszcze mniej.
- **Psikacz jest najcelniejszy w grze**: z 20 kratek w 0,9 s zadaje 21 HP – więcej niż cała seria szturmaka (11 HP)
  i prawie tyle co polewaczki (15 HP). Z daleka opłaca się zmienić broń na psikacz – jeśli ma tak nie być, psikacz
  może dostać mały rozrzut (np. 0,01–0,015 rad).
- **Polewaczka a szturmak**: z bliska polewaczka zabija w jednej serii (97 HP w 0,67 s), szturmak nie (63 HP);
  z 10 kratek polewaczka nadal ~1,4× mocniejsza. Dawna różnica „2×” dotyczyła strzałów bez rozrzutu i odrzutu.
- Pompka – broń tylko z bliska (z 10 kratek 9 HP), snajpa z lunetą najlepsza zaraz po spojrzeniu (lufa jeszcze
  nie uciekła), bazia trafia stojącego zawsze, a biegnący miś (4,5 kr./s) z 20 kratek ucieka o ~6 kratek w czasie lotu.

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
szturmak 7 HP (0.0.6.23). Zamknięcie broni – patrz „Zamknięcie wersji 0.0.6” na początku i problemy 18, 19, 21, 23.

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
    ciągłego tasowania. Boty mają „skuteczność” zależną od poziomu (1–100).
  - Gracza rozpoznaje się po nicku (jak blokady), więc statystyki w pliku obok `serwer.json`
    (np. `statystyki.json`, ostatnie 20 meczów na nick); po restarcie serwera nie znikają. Zmiana nicku = nowy gracz.
- Klient: okienko wyboru drużyny, pozycja w menu Esc, komunikat o przeniesieniu do innej drużyny. Zmienia się
  protokół (prośba o drużynę, informacja o opcjach serwera) – podnieść `PROTOCOL_VERSION`.
- Ma sens razem z planem 1 (walka drużynowa na wyniszczenie, bomba) – warto, żeby nowe tryby od razu korzystały
  ze wspólnego przydziału drużyn (np. w klasie trybu z planu 1).

---

**Kolejność prac (po przeglądzie z 20.12.2026):**
1. Zamknięcie wersji 0.0.6: problemy 18, 19, 21, problem 5 (punkt A), kulki z problemu 12, decyzja o balansie (23),
   ~~przypięcie Ursiny (9)~~ (0.0.6.36), test na Windows, wydanie bez napisu „WERSJA TESTOWA”.
2. Problem 17 (pełny ekran) – gdy będą dane od gracza, u którego występuje.
3. ~~Porządki z problemu 24 (spis broni)~~ – zrobione w 0.0.6.30–0.0.6.31.
4. Plan 4 (apteczki, boty szukające broni), potem plan 1 (nowe tryby i lista map według trybu) razem z planem 5
   (wybór i balansowanie drużyn).
5. Pozostałe sprawy 🟢 – przy okazji wersji, które dotykają tych samych plików.
6. Na końcu (najdalsze plany): plan 2 – serwer konsolowy i gra przez internet razem z problemami 13–15.
