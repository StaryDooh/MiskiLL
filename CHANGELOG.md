# Changelog – Miśki LL

Wszystkie istotne zmiany w grze Miśki LL (do wersji 0.0.0.5: „Miśkillerzy”) są opisane w tym pliku.

Format opiera się na [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/).
Numery wersji mają postać `0.0.0.N` i rosną o jeden przy każdym wydaniu prototypu.

## [Nieopublikowane]

### Planowane
- Poprawa sterowania i wyglądu.

## [0.0.2.3] - 2026-12-16

### Dodano
- **Blokowanie nicków w oknie serwera.** Kliknięcie nicka gracza na liście graczy (po najechaniu
  wiersz się podświetla) i potwierdzenie blokuje ten nick na stałe:
  - gracz od razu wylatuje z gry, a jego miejsce zajmuje bot;
  - przy próbie wejścia z tym nickiem gra pokazuje duży czerwony napis
    „Widzę Cię!!! Zmień nazwę użytkownika!” i otwiera menu z polem „Nazwa misia”; po wpisaniu innej
    nazwy gracz wchodzi do gry sam;
  - zmiana nazwy w trakcie gry na zablokowaną też wyrzuca z gry;
  - porównanie nie zwraca uwagi na wielkość liter ani spacje („Zły Miś” = „ZŁY MIŚ” = „złymiś”);
  - przycisk **Zablokowane nicki** otwiera listę, w której można nick odblokować albo dopisać ręcznie;
  - lista zapisuje się w `zablokowane.json` obok ustawień serwera i działa też w trybie `--konsola`;
  - próba wejścia z zablokowanym nickiem trafia do dziennika serwera (najwyżej raz na 30 s).
  Starsze wersje gry też nie wejdą z zablokowanym nickiem, ale pokażą napis tylko małymi literami
  na górze ekranu.

## [0.0.2.2] - 2026-12-16

### Naprawiono
- **Kulki czasem leciały w bok albo do tyłu** (najczęściej w trybie CTF, np. na mapie „Wielki las 64-64”).
  Przyczyna: gdy dwa misie z tej samej drużyny odrodziły się w tym samym punkcie, gra odpychała
  gracza od kolegi o ponad pół kratki naraz. Serwer uznawał taki skok za zbyt szybki ruch, odrzucał
  go – i od tej chwili nie przyjmował już żadnej pozycji gracza aż do jego śmierci. Dla serwera miś
  stał w starym miejscu, więc stamtąd leciały strzały: kulka startowała z lufy, ale celowała
  w punkt wyliczony od starego miejsca. W teście (CTF, 8 botów, 3 minuty) serwer potrafił „zgubić”
  gracza nawet o 36 kratek. Przy okazji z tego starego miejsca liczyły się też trafienia
  w gracza i podnoszenie flag.
  - Serwer, gdy gracz jest dalej, niż pozwala szybkość, dochodzi do niego krokami (zamiast stać),
    a gdy rozjazd trwa dłużej niż 1 sekundę, przyjmuje pozycję gracza.
  - Punkt odrodzenia zajęty przez innego misia (także kolegę z drużyny) jest wybierany tylko
    w ostateczności.
- Własna kulka po szybkim obrocie myszą nie przecina już ekranu w poprzek: startuje z lufy
  ustawionej tak, jak w chwili strzału, a nie z lufy z chwili, gdy przyszła odpowiedź serwera.

### Zmieniono
- Mapa „Wielki las 64-64” (nowa wersja od autora): po 12 punktów odrodzenia na drużynę zamiast 4,
  dzięki czemu misie rodzą się dalej od siebie.

## [0.0.2.1] - 2026-12-15

### Zmieniono
- **Boty w trybie „Każdy na każdego” walczą w ruchu.** Dotąd stawały naprzeciw siebie i strzelały
  w miejscu. Teraz:
  - w walce biegają na boki i co chwilę zmieniają kierunek, dzięki czemu trudniej je trafić;
  - trzymają dystans: do dalekiego przeciwnika podchodzą, od bliskiego odskakują;
  - gdy cel zniknie im z oczu, idą tam, gdzie widziały go ostatnio (do 4 sekund);
  - bez przeciwnika wędrują po całej mapie do losowo wybranych miejsc (zamiast kręcić się w kółko)
    i patrzą tam, dokąd idą;
  - gdy w biegu na boki trafią na ścianę, zawracają.
  W symulacji 6 botów przez 3 minuty: boty w walce stały 100% czasu, teraz około 1%; średnia prędkość
  wzrosła z 1,1 do 2,5 kratki na sekundę. Tryb CTF działa jak dotąd.

## [0.0.2.0] - 2026-12-15

### Dodano
- **Okno serwera** (CustomTkinter, `serwer_okno.py`). Serwer startuje od razu, bez pytań, z ostatnimi
  ustawieniami; przy pierwszym uruchomieniu: mapa nr 1 z listy, 6 botów, poziom botów 30.
  W oknie można wybrać mapę (z odświeżaniem listy), tryb gry (flagi / każdy na każdego), liczbę flag
  potrzebnych do wygranej, liczbę miejsc dla botów (0–16) i ich poziom (1–100).
- **Przycisk [Restart]**: sprawdza mapę, ostrzega graczy w grze („Serwer uruchomi się ponownie za 5 s”)
  i po 5 sekundach uruchamia serwer z nowymi ustawieniami. Ustawienia zapisują się na następny raz.
- Okno pokazuje działającą mapę i ustawienia, adres komputera w sieci, listę graczy i botów
  z wynikiem drużyn, fragami, śmierciami i flagami oraz dziennik serwera.
- Gra po restarcie serwera sama łączy się ponownie i wczytuje nową mapę. Robi to też, gdy serwer
  zniknie na dłużej niż 8 sekund (np. zamknięty i włączony od nowa).
- Opcja `--konsola`: serwer bez okna, jak dotąd (pytania przy starcie).

### Zmieniono
- `MiskiLL-Serwer.exe` jest teraz programem okienkowym (bez czarnej konsoli).
- `Buduj_Instalator.bat` instaluje brakujący `customtkinter` i sprawdza, czy Python ma Tcl/Tk.
- Wersja protokołu 4 (nowa wiadomość „restart”) – wszyscy gracze muszą mieć wersję 0.0.2.0.
- Pierwszy strzał gracza po wejściu do gry nie jest już liczony podwójnie przy ponownym połączeniu.

## [0.0.1.5] - 2026-12-14

### Zmieniono
- **Nowy wygląd misiów.** Okrągły tułów z jaśniejszym brzuszkiem, duża głowa z policzkami, pyszczkiem,
  noskiem, uśmiechem i błyszczącymi oczkami, uszka z jasnym środkiem, ogonek i stopy z poduszeczkami.
  Białe misie mają kremowy pyszczek i brzuszek. Wszystkie części używają `KOLOR_SHADER` (kolory jak trzeba
  także na Windowsie).

### Dodano
- **Ruchome kończyny.** Misie chodzą i biegają: nogi i wolna ręka machają w rytm kroków (szybciej
  i szerzej w biegu), ciało lekko podskakuje i pochyla się do przodu. W skoku miś podkula nogi i unosi
  rękę. Na postoju spokojnie oddycha i kiwa głową. Ręka z Miodomiotem celuje tam, gdzie miś patrzy
  (w górę i w dół). Animacja liczy się u każdego gracza z ruchu misia – serwer i protokół się nie zmieniły.

## [0.0.1.4] - 2026-12-14

### Zmieniono
- **Podłoga to teraz soczyście zielona łąka.** Nowa tekstura trawy (`tekstury/trawa.png`): plamy jaśniejszej
  i ciemniejszej zieleni, tysiące źdźbeł w różnych odcieniach i drobne kwiatki (stokrotki, jaskry, koniczyna).
  Tekstura jest bezszwowa, a dodatkowe duże, rozmyte plamy koloru rozbijają powtarzający się wzór.
  W oddali łąka lekko blednie (mgiełka), co dodaje głębi. Trawa jest ostra także daleko i nie migocze
  (mipmapy i filtrowanie anizotropowe). Koszt dla płynności jest pomijalny – to wciąż jedna płaszczyzna.
- Wcześniej powtarzanie tekstury podłogi nie działało (shader Ursiny go nie obsługuje), więc podłoga była
  jednym rozciągniętym kafelkiem. Łąka ma własny shader (`TRAWA_SHADER` w `efekty.py`).
- **Ściany z cegieł wyglądają jak stary ceglany mur.** Nowa tekstura `tekstury/cegly.png`: cegły w różnych
  odcieniach czerwieni i brązu, wgłębiona ciemna zaprawa, obtłuczone rogi, odpryski, rysy, zacieki brudu
  i białe wykwity soli. Ściany mają własny shader (`MUR_SHADER` w `efekty.py`): cegły mają stały rozmiar
  niezależnie od wielkości ściany (współrzędne świata), a przy ziemi mur jest zawilgocony i miejscami
  porośnięty mchem.
- **Ściany drewniane wyglądają jak stare deski.** Nowa tekstura `tekstury/deski.png`: pionowe deski
  w różnych odcieniach brązu, słoje omijające sęki, pęknięcia wzdłuż włókien, szpary między deskami,
  miejsca posiwiałe od deszczu i słońca oraz zardzewiałe gwoździe z rdzawymi zaciekami. Deski używają
  tego samego shadera co mur, więc też mają stały rozmiar i są zawilgocone przy ziemi.
- **Ściany z miodem wyglądają jak plastry miodu.** Nowa tekstura `tekstury/miod.png`: sześciokątne
  komórki z woskowymi ściankami, pełne lśniącego miodu, zasklepione woskiem albo puste, a tu i ówdzie
  miód spływa w dół.
- **Podwyższenia i schody są betonowe** (`tekstury/beton.png`: płyty z fugami, porami, przebarwieniami
  i rysami; przy ziemi trochę mchu). W edytorze podwyższenia są teraz szare, jak w grze.

### Dodano
- **Dwa rodzaje podłogi: trawa i beton.** W edytorze map jest nowe narzędzie „Rodzaj podłogi”; maluje się
  nim podłogę na ziemi (widać to też w podglądzie 3D). W pliku mapy to nowe, opcjonalne pole `floors`
  (`t` = trawa, `c` = beton); starsze mapy bez niego mają całą podłogę z trawy. Serwer wysyła rodzaj
  podłogi razem z mapą.

### Usunięto
- `Buduj_Instalator.bat` nie tworzy już archiwum `dist\MiskiLL-<wersja>-win32.zip` (nie było potrzebne –
  jest instalator, a gra bez instalatora leży w `dist\MiskiLL\`). Stare archiwa z poprzednich budowań skrypt usuwa.
- **Pszczółki.** Od czasu do czasu z plastra miodu wylatuje mała pszczółka, krąży chwilę przed ścianą,
  machając skrzydełkami, i wraca. To tylko ozdoba (nie przeszkadza w grze); pszczółki pojawiają się
  wyłącznie w pobliżu gracza i jest ich najwyżej 10 naraz, więc nie spowalniają gry (`Bees` w `efekty.py`).
- `tekstury.py` – generator tekstur (Pillow); gotowe tekstury są w repozytorium i trafiają do gry i instalatora.

## [0.0.1.3] - 2026-12-14

### Dodano
- **Wybór rozdzielczości** w menu Esc: „natywna” (rozdzielczość monitora) albo jedna z typowych mniejszych
  (np. 1920x1080, 1600x900, 1280x720 – tylko nie większe niż monitor). Na pełnym ekranie mniejsza rozdzielczość
  przełącza monitor w ten tryb, w oknie zmienia rozmiar okna. Wybór zapisuje się w ustawieniach.
- **Suwak „Pole widzenia”** (70–120°) w menu Esc; domyślnie 100° (wcześniej na sztywno 90°). Szersze pole
  widzenia sprawia, że misie z bliska nie zasłaniają całego ekranu.

### Naprawiono
- **Ostry obraz na Windowsie z powiększeniem ekranu** (125%, 150%...). Gra nie zgłaszała Windowsowi, że sama
  obsługuje wysoką rozdzielczość, więc system rysował ją w mniejszej rozdzielczości i rozciągał (rozmazany obraz).
  Teraz gra rysuje w pełnej rozdzielczości monitora; czułość myszy jest przeliczana, żeby się nie zmieniła.
- **Misie nie wchodzą już na siebie.** Twój miś nie wejdzie w innego misia (ani inny miś w Ciebie – wtedy
  zostajesz lekko odsunięty), więc kamera nie ląduje w środku cudzego futra. Boty nie wchodzą na ludzi.
  Misie na różnych piętrach nie przeszkadzają sobie.

## [0.0.1.2] - 2026-12-14

### Dodano
- **Dźwięki.** Wesołe, syntetyzowane odgłosy (bez cudzych plików, licencja jak cała gra):
  - „pyk” przy wystrzale kulki – własny strzał słychać od razu po kliknięciu,
  - „plask”, gdy kulka trafia w misia, ścianę albo podłogę i rozpada się na kawałki,
  - mokre „chlap” w futro, gdy Twoja kulka trafi przeciwnika.
  Strzały i plaski innych misiów są cichsze, im dalej od Ciebie; każdy dźwięk ma lekko losową wysokość,
  żeby seria nie brzmiała monotonnie. Gdy komputer nie ma karty dźwiękowej, gra działa bez dźwięku.
  Dźwięki mają główną energię w paśmie ok. 0,5–3 kHz, więc są dobrze słyszalne także w małych głośnikach
  laptopa (sam niski „bum” w nich ginie).
- Skrót **„Aktualizacja”** w menu Start: otwiera stronę najnowszego wydania gry na GitHubie
  (https://github.com/StaryDooh/MiskiLL/releases/latest). Ten sam adres widać w „Aplikacjach” Windows.
- `dzwieki.py` – generator dźwięków w czystym Pythonie; gotowe pliki są w folderze `dzwieki`
  (`strzal.wav`, `plask.wav`, `trafienie.wav`) i trafiają do gry oraz instalatora.

## [0.0.1.1] - 2026-12-14

### Zmieniono
- **Odrodzenie po 6 sekundach** (wcześniej 2,5 s) – dotyczy ludzi i botów.

### Dodano
- **Pasek odrodzenia.** Po śmierci na środku ekranu pojawia się żółty pasek, który kurczy się do zera,
  oraz napis „Wracasz za N s”. Gdy miś wraca do gry, pasek znika. Czas podaje serwer
  (nowe pole `rs` w stanie gracza), więc pasek zgadza się z faktycznym odrodzeniem.

## [0.0.1.0] - 2026-12-14

### Dodano
- **Poziom botów 1–100 = ich celność w procentach.** Przy każdym strzale bot losuje, czy trafi:
  gdy ma trafić, celuje dokładnie w misia, gdy ma spudłować – wyraźnie obok. Poziom 30 (domyślny)
  to średnio 30 trafień na 100 strzałów. Ustawia się go przy starcie serwera (pytanie) albo opcją `--poziom`.
  Wcześniej boty celowały z małym rozrzutem i z bliska trafiały prawie zawsze, więc trudno było z nimi wygrać.
- **Serwer pamięta ustawienia.** Mapa, liczba botów i poziom botów zapisują się w folderze użytkownika
  (`%APPDATA%\MiskiLL\serwer.json`). Przy następnym starcie serwer je pokazuje: Enter = graj tak samo,
  `Z` = przejdź pytania jeszcze raz (z zapamiętanymi wartościami jako domyślnymi).
  Opcje `--mapa`, `--boty`, `--poziom` nadal działają i pomijają pytania.
- **Nowa duża mapa „Wielki las 64-64”** (autor: Krzysztof Markowski). Dodano na niej po cztery punkty
  odrodzenia każdej drużyny przy bazach (w pliku ich brakowało, a bez nich serwer odrzucał mapę).

### Zmieniono
- **Nowe mapy domyślne** od Krzysztofa Markowskiego: `lesna_polana_32_21.json`, `miodowe_wzgorza_32_21.json`
  i `wielki_las_64_64.json` (rozmiar w nazwie). Stare `lesna_polana.json` i `miodowe_wzgorza.json` usunięto;
  instalator kasuje je przy aktualizacji. Edytor map ma te trzy mapy jako przykłady.
- Mapa wbudowana w kod jest już tylko awaryjna (gdy folder `mapy` jest pusty).
- `python mapa.py` nie nadpisuje już map – sprawdza mapy z folderu `mapy` i buduje z nich edytor.

### Naprawiono
- Boty w CTF nie utykają już w bazie, gdy obie drużyny niosą flagi: bot z flagą, który doszedł do domu,
  a własnej flagi tam nie ma, rusza ją odbić.

## [0.0.0.10] - 2026-12-13

### Naprawiono
- **Czarne kulki na Windowsie.** Kulki, ich kawałki i broń w łapie były rysowane bez shadera, czyli starym
  „stałym potokiem” OpenGL. Ten potok mnoży kolor przez kolory wierzchołków modelu i zależy od sterownika
  karty graficznej, więc na Windowsie kulki wychodziły czarne. Teraz rysuje je własny prosty shader
  (`KOLOR_SHADER` w `efekty.py`), który bierze tylko kolor kulki i lekko przyciemnia jej boki.

### Zmieniono
- **Każda kulka ma inny, pełny kolor.** Odcień zmienia się przy każdym strzale o duży krok, więc kolejne
  kulki zawsze wyraźnie się różnią. Kolory są nasycone (bez szarości, bieli, czerni, pasteli oraz bardzo
  ciemnych i bardzo jasnych odcieni); kawałki po rozpadzie mają odcienie koloru swojej kulki.

## [0.0.0.9] - 2026-12-13

### Dodano
- **Kolorowe kulki zamiast żółtej kreski.** Po strzale z lufy Miodomiotu wylatuje kulka w losowym, wesołym
  kolorze (czerwona, pomarańczowa, żółta, zielona, błękitna, niebieska, fioletowa albo różowa) i leci do
  miejsca trafienia. Kulki innych misiów wylatują obok nich, a nie z ich oczu.
- **Rozpad kulki.** Gdy kulka trafi w misia, ścianę albo podłogę, rozpada się na kilka kawałków (kostki
  i kuleczki w odcieniach jej koloru), które odskakują, kręcą się, odbijają od podłogi i po chwili znikają.
- Nowy plik `efekty.py` z efektami strzałów.

### Uwagi
- To wyłącznie oprawa graficzna: o trafieniu nadal decyduje serwer w chwili strzału, więc zasady
  i obrażenia się nie zmieniły (kulka leci szybko, ok. 38 kratek na sekundę).

## [0.0.0.8] - 2026-12-13

### Zmieniono
- **Spokojniejsza mysz.** Nowa skala czułości: domyślne 1 obraca misia 0,3 razy tak szybko jak dawne 1
  (0,03° zamiast 0,1° na piksel). Dawne 1 to teraz ok. 3,3. Suwak w menu Esc ma zakres 0,1–10.
- Zapisane ustawienia graczy są przeliczane przy pierwszym uruchomieniu: kto miał domyślne 1, dostaje
  nowe, wolniejsze 1, a ręcznie ustawiona czułość jest przeliczana tak, żeby mysz obracała tak samo jak wcześniej.

## [0.0.0.7] - 2026-12-13

Pierwsze wydanie przeznaczone do publikacji na GitHubie (repozytorium „MiskiLL”).

### Dodano
- **Licencja MIT** (`LICENSE`, oryginał angielski) oraz **`Licencja.txt`** po polsku: tłumaczenie licencji,
  wyłączenie odpowiedzialności autora i lista użytych bibliotek z ich licencjami (Python, Ursina, Panda3D
  i jej biblioteki zewnętrzne, Pillow, PyInstaller i inne). Gra jest darmowa.
- Instalator pokazuje `Licencja.txt` do akceptacji; obok gry instalowane są `LICENSE`, `Licencja.txt`
  i folder `licencje` z oryginalnymi tekstami licencji bibliotek (kopiuje je `MiskiLL.spec` podczas budowania).
- **`Instrukcja.txt`** – prosta instrukcja „krok po kroku” (serwer, boty, uruchomienie gry, szukanie serwera,
  sterowanie, zasady, zapora, własne mapy, typowe problemy). Skrót „Instrukcja” w menu Start; instalator
  może ją pokazać na koniec instalacji.
- Serwer przy starcie wypisuje adres IP komputera w sieci, żeby w razie kłopotów można go było podać grze
  ręcznie (`--host <adres>`).

### Zmieniono
- Krótsze nazwy skrótów w menu Start: **„Serwer gry”** i **„Edytor map”**. Aktualizacja usuwa skróty
  o starych nazwach.
- Instalator powstaje w głównym folderze projektu (`MiskiLL-Instalator-<wersja>.exe`), a nie w podfolderze
  `instalator`.
- `MiskiLL.spec` nie leży już w repozytorium: jego treść jest na końcu `Buduj_Instalator.bat`, skrypt zapisuje
  ją jako plik `.spec` tylko na czas budowania i na koniec kasuje.
- `Buduj_Instalator.bat` sprawdza, czy numer wersji w `wersja.txt` zgadza się z `GAME_VERSION` w `common.py`,
  i przerywa budowanie, gdy są różne (żeby nie powstał instalator ze starym numerem).

## [0.0.0.6] - 2026-12-13

### Zmieniono
- **Nowa nazwa gry: „Miśki LL”** (wcześniej „Miśkillerzy”) – gra jest dla dzieci.
  Nazwa zmieniona w oknie gry, menu, logach serwera, edytorze map, metryczce plików i dokumentach.
- Pliki programu mają nazwy bez polskich znaków i spacji: `MiskiLL.exe` (gra) i `MiskiLL-Serwer.exe`;
  w menu Start widać pełną nazwę „Miśki LL”. Katalog budowania: `dist\MiskiLL`.
- Ustawienia gracza są teraz w `%APPDATA%\MiskiLL`; przy pierwszym uruchomieniu gra sama
  przenosi je ze starego folderu `%APPDATA%\Miskillerzy`.
- Rozgłaszanie serwera w LAN ma nową nazwę – gry 0.0.0.5 i 0.0.0.6 nie znajdą się nawzajem
  (i tak nie połączyłyby się przez różnicę wersji).

### Dodano
- **Instalator Inno Setup** (`MiskiLL.iss`): po polsku, skróty w menu Start
  (gra, serwer, edytor map, Moje mapy, odinstalowanie), opcjonalny skrót na pulpicie,
  opcjonalna reguła Zapory Windows dla sieci prywatnej, wybór instalacji dla wszystkich albo tylko dla siebie.
- **Aktualizacja tym samym instalatorem**: stały `AppId`, ta sama ścieżka instalacji, zamykanie działającej gry,
  usuwanie starych bibliotek przed wgraniem nowych; ustawienia i własne mapy gracza zostają.
- Ikona misia (`miski.ico`) dla gry, serwera, okna gry i instalatora.
- Drugi folder map: `Dokumenty\MiskiLL\mapy` – tu zapisuje się własne mapy z edytora
  (zapis do folderu w Program Files wymagałby uprawnień administratora). Serwer czyta mapy z obu folderów.
- **Jeden skrypt `Buduj_Instalator.bat`** zamiast dwóch: sprawdza Pythona i biblioteki (doinstalowuje
  tylko brakujące), buduje pliki .exe w trybie katalogu i od razu instalator. `Buduj_Exe.bat` usunięty.
  Opcja `/bezexe` buduje sam instalator z gotowego `dist\MiskiLL`.
- Skrypt znajduje kompilator **Inno Setup 7** (np. 7.0.2) albo 6: w typowych folderach, w rejestrze
  Windows i w PATH; można go też wskazać zmienną `ISCC`. Wcześniej szukał tylko Inno Setup 6.

## [0.0.0.5] - 2026-12-12

### Dodano
- **Edytor map** `edytor_map.html` – jeden plik otwierany w przeglądarce, działa bez internetu
  i bez instalacji:
  - malowanie myszą: podłoga, trzy rodzaje ścian, wysokość podłogi (poziomy 0–6),
    starty drużyn i wspólne, flagi obu drużyn; pędzel 1–5 kratek, prawy przycisk przywraca podłogę;
  - symetria lewo↔prawo (z zamianą drużyn) oraz lewo↔prawo i góra↔dół – uczciwe mapy CTF w połowie czasu;
  - podgląd 3D mapy obracany myszą (WebGL, bez bibliotek);
  - na bieżąco sprawdza mapę: jedna flaga na drużynę, starty, czy z każdego startu da się dojść do obu flag;
  - zapis do pliku `.json` (w Chrome/Edge od razu do wybranego folderu), wczytywanie, cofanie (Ctrl+Z),
    zmiana rozmiaru 8×8 – 64×64, dwie przykładowe mapy do wczytania.
- **Piętra i schody w grze.** Każda kratka ma poziom podłogi (co pół misia). Na stopień o jeden poziom
  wchodzi się normalnie, wyżej trzeba podskoczyć (do 2 poziomów), z każdej wysokości można zeskoczyć.
  Podwyższenia zasłaniają strzały, a ściany zawsze są wyższe niż najwyższe piętro.
- Folder `mapy` z mapami: `lesna_polana.json` i nowa `miodowe_wzgorza.json` (piętra, schody, platforma pośrodku).
- Serwer: opcja `--mapa nazwa` albo wybór mapy z listy przy starcie. Serwer sprawdza mapę i odmawia
  startu z mapą, na której nie da się grać, podając powód.
- Serwer wysyła mapę graczom przy połączeniu – gracze nie potrzebują pliku mapy.
- Boty chodzą po schodach (szukanie drogi uwzględnia wysokości) i celują w górę i w dół.
- `mapa.py` – wczytywanie, zapis i sprawdzanie map; `python mapa.py` odtwarza przykładowe mapy
  i składa `edytor_map.html` ze źródła `edytor_map_zrodlo.html`.

### Zmieniono
- Protokół w wersji 3 (mapa w powitaniu, wysokość stóp liczona od poziomu 0):
  klienci i serwery 0.0.0.4 nie połączą się z 0.0.0.5.
- Budowa .exe kopiuje do gotowego katalogu folder `mapy` i `edytor_map.html`.

## [0.0.0.4] - 2026-12-12

### Dodano
- **Pełny ekran** domyślnie (bez ramek, na cały monitor, więc Alt+Tab działa szybko).
  F11 przełącza pełny ekran / okno; opcja `--okno` uruchamia w oknie.
- **Menu ustawień pod klawiszem Esc**: nazwa misia, czułość myszy (suwak 0,1–5,0),
  odwrócona oś Y, pełny ekran, „Wróć do gry” i „Wyjdź z gry”.
- **Zapis ustawień** w pliku `ustawienia.json` w folderze użytkownika
  (Windows: `%APPDATA%\Miskillerzy\`), więc działa też w wersji .exe i nie ginie
  po podmianie katalogu gry na nowszą wersję. Każda zmiana zapisuje się od razu.
- Przy pierwszym uruchomieniu gra otwiera menu z polem na nazwę misia.
- Zmiana nazwy w trakcie gry: serwer ogłasza „X zmienia nazwę na Y”.

### Zmieniono
- **Nowa obsługa myszy.** Ruch jest czytany w pikselach prosto z okna (wcześniej przez
  przeliczenie Ursiny, które gubiło część ruchów po skosie). Czułość 1,0 = 0,1° obrotu na piksel,
  niezależnie od rozdzielczości i liczby klatek.
- Szybszy ruch misia: 4,5 zamiast 3,6 kratki na sekundę.
- Alt+Tab albo utrata okna otwiera menu i oddaje kursor systemowi.
- Usunięto wyjście klawiszem Q (jest przycisk „Wyjdź z gry” w menu).
- `--name` ustawia nazwę tylko na jedną grę; na stałe zmienia się ją w menu.

### Uwagi
- Protokół nadal w wersji 2; serwer 0.0.0.3 zignoruje tylko zmianę nazwy w trakcie gry.

## [0.0.0.3] - 2026-12-12

### Dodano
- **Boty wbudowane w serwer.** Przy starcie serwer pyta: „Ile botów ma grać na serwerze?”
  (Enter = 0). Liczbę można też podać od razu: `--boty 6`.
- Podana liczba to miejsca dla botów: każdy dołączający człowiek zajmuje miejsce jednego bota,
  a gdy człowiek wychodzi, bot wraca. Przykład: `--boty 6` i 2 ludzi = 4 boty.
- W CTF serwer usuwa bota z liczniejszej drużyny, żeby drużyny zostały wyrównane,
  i nie zabiera w pierwszej kolejności bota, który niesie flagę.
- Boty serwerowe mają czas reakcji (0,35 s) przed pierwszym strzałem i strzelają wolniej niż człowiek.
- Feed zdarzeń: „Bot-… ustępuje miejsca graczowi …”.
- Stan gracza zawiera znacznik bota (`b`), na przyszłość dla tabeli wyników.

### Zmieniono
- Nazwa programu w oknie gry, logach i dokumentach: „Miśkillerzy”.
- Wersja .exe zawiera już tylko `Miśkillerzy.exe` i `Miśkillerzy-Serwer.exe`;
  osobny program z botami nie jest potrzebny (`bot.py` zostaje jako narzędzie do testów sieci).

- `Buduj_Exe.bat` buduje z zainstalowanego Pythona i bibliotek, które już są
  (bez osobnego środowiska `.venv_build`). Wybiera Pythona, który ma Ursinę,
  a `pip` uruchamia tylko dla brakujących pakietów (ursina, panda3d, PyInstaller).

### Uwagi
- Protokół się nie zmienił (wersja 2): klient 0.0.0.2 połączy się z serwerem 0.0.0.3.
- Ludzi serwer nie przenosi między drużynami. Gdy wyjdą sami ludzie z jednej drużyny,
  a botów nie ma do uzupełnienia, drużyny mogą być nierówne.

## [0.0.0.2] - 2026-12-12

### Dodano
- Tryb **CTF (przechwytywanie flagi)**: misie brunatne kontra misie polarne.
  - Każda drużyna ma bazę z flagą. Trzeba porwać flagę wroga i donieść ją do swojej bazy,
    a punkt liczy się tylko wtedy, gdy własna flaga stoi w bazie.
  - Zabity miś gubi niesioną flagę. Dotknięcie własnej leżącej flagi odsyła ją do bazy;
    nietknięta wraca sama po 20 s.
  - Runda kończy się po 3 przechwyceniach (`--limit`), potem 8 s przerwy i nowa runda.
  - Pociski przelatują przez misie z własnej drużyny (brak ognia bratobójczego).
  - Gracze trafiają do mniej licznej drużyny i odradzają się we własnej bazie.
- Nowa symetryczna mapa „Leśna Polana” (32×21) z bazami drużyn po obu stronach.
- Flagi i podesty baz w 3D; flaga niesiona przez misia jest widoczna nad nim.
- HUD trybu CTF: wynik drużyn, stan obu flag, nazwa drużyny, podpowiedzi
  („Masz flagę wroga!…”, „…ucieka z naszą flagą!”), ekran zwycięstwa.
- Tabela wyników (Tab) podzielona na drużyny, z liczbą przechwyceń.
- Boty grają w CTF: wyszukują drogę (BFS) do flagi wroga, odnoszą ją do bazy
  i ścigają misia, który porwał ich flagę. Nie strzelają do swoich.
- Opcja serwera `--mode dm` przywraca tryb każdy na każdego.
- `CHANGELOG.md` z historią wersji.
- Budowanie wersji `.exe` dla Windows: `Buduj_Exe.bat` + `Miskillerzy.spec` (PyInstaller,
  tryb katalogu). Powstają `Miśkillerzy.exe` (gra), `Miśkillerzy-Serwer.exe` i `Miśkillerzy-Boty.exe`
  ze wspólnymi bibliotekami oraz archiwum .zip do przenoszenia na komputery bez Pythona.
- `wersja.txt` z nazwą programu, numerem wersji i autorem; metryczka wersji i autora w plikach .exe.
- `.gitignore` dla katalogów budowania.

### Zmieniono
- Futro misiów w CTF ma kolor drużyny (brązowe lub białe), podpisy nad głowami też.
- Wersja protokołu podniesiona do 2: klient 0.0.0.1 nie połączy się z serwerem 0.0.0.2
  (dostanie czytelny komunikat).
- Wersja gry widoczna w tytule okna i w logu serwera.

## [0.0.0.1] - 2026-12-12

### Dodano
- Pierwszy grywalny prototyp: serwer UDP i klienci 3D (Ursina) w sieci lokalnej.
- Automatyczne wyszukiwanie serwera w LAN (rozgłaszanie na porcie UDP 27961).
- Ruch WASD, rozglądanie myszą (także w pionie), skok.
- Strzał natychmiastowy z Miodomiotu, trafienia liczone przez serwer z uwzględnieniem wysokości.
- 100 HP, 34 obrażeń na trafienie, fragi, zgony, odrodzenie po 2,5 s.
- Tryb każdy na każdego, feed zabójstw, tabela wyników pod Tab.
- Misie z prostych brył jako placeholder, broń w widoku pierwszoosobowym.
- Boty-misie (`bot.py`) do gry w pojedynkę i testów.

[Nieopublikowane]: #
[0.0.2.2]: #
[0.0.2.1]: #
[0.0.2.0]: #
[0.0.1.5]: #
[0.0.1.4]: #
[0.0.1.3]: #
[0.0.1.2]: #
[0.0.1.1]: #
[0.0.1.0]: #
[0.0.0.10]: #
[0.0.0.9]: #
[0.0.0.8]: #
[0.0.0.7]: #
[0.0.0.6]: #
[0.0.0.5]: #
[0.0.0.4]: #
[0.0.0.3]: #
[0.0.0.2]: #
[0.0.0.1]: #
