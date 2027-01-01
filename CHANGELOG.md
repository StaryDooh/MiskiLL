# Changelog – Miśki LL

Wszystkie istotne zmiany w grze Miśki LL są opisane w tym pliku.

Format opiera się na [Keep a Changelog](https://keepachangelog.com/pl/1.1.0/).
Numery wersji mają cztery liczby, np. `0.3.0.14`: ostatnia rośnie przy każdym wydaniu, a wcześniejsze przy większych
zmianach w grze.

## [Nieopublikowane]

### Planowane
- Poprawa sterowania i wyglądu.

## [0.5.5.0] - 2027-01-01

### Dodano
- **Administrator zaloguje się zawsze, także podczas ataku.** Obce połączenia, które się nie logują, szybko tracą miejsce i nie mogą zająć wszystkich.
- **Lista graczy, którzy niedawno wyszli.** Jest pod listą graczy w oknie „Serwer w internecie” i w komendzie `last`. Kto narozrabiał i uciekł,
  tego można zablokować także po wyjściu.
- **Wyciszanie gracza.** Gra dalej, ale nikt nie widzi jego wiadomości. Służy do tego przycisk „Wycisz” w obu oknach serwera oraz komendy `mute` i `unmute`.
- **Wiadomości graczy można wyłączyć.** Robi to ustawienie `czat` w `serwer.cfg` i w konfiguratorze albo komenda `czat nie`, która działa od razu.

### Zmieniono
- **Po złym haśle administratora przerwa jest coraz dłuższa.** Po 1. i 2. błędzie trwa 30 sekund, po 3., 4. i 5. 5 minut, a po każdym następnym dobę.
  Okno i konsola mówią, ile trzeba poczekać. Dobre hasło zeruje licznik.
- **Nikt nie może udawać administratora.** Gra i serwer nie przyjmują nazw ze słowem „Admin”, „Administrator” albo „Moderator” ani nazwy „Serwer”.
- **Dziennik serwera zapisuje adres IP każdego, kto wchodzi do gry.** Treści wiadomości nadal nie zapisuje.
- **Paczki serwera do internetu mają jaśniejsze nazwy:** `MiskiLL-Serwer-Internetowy-Linux-0.5.5.0.zip` i `MiskiLL-Serwer-Internetowy-Windows-0.5.5.0.zip`.

### Techniczne
- Na zalogowanie jest 5 sekund (było 10). Czekać mogą naraz 64 połączenia (było 8), po 3 z adresu IP. Przy braku miejsca ustępuje połączenie z adresu, który ma ich
  najwięcej: najpierw takie, które nic nie wysłało, potem najstarsze. Zalogowani nie zajmują miejsc, a adresy, z których administrator już się logował, ustępują ostatnie.
- Przerwa dotyczy adresu IP, a nie loginu. W jej czasie serwer odrzuca też dobre hasło, ale prób nie liczy. Zatrzymanie i uruchomienie serwera kasuje przerwy.
- Okno „Serwer w internecie” przestaje odświeżać listę, gdy serwer odrzuci hasło, żeby samo nie wydłużało przerwy. Zrywanie połączenia przez starszy serwer opisuje osobny komunikat.
- Wyciszenie i lista „Niedawno wyszli” (7 dni, 60 graczy, 5 z jednego adresu) są tylko w pamięci serwera: przetrwają zdalny restart, ale nie zatrzymanie programu.
  Wyciszonego serwer poznaje po adresie IP razem z nickiem albo uruchomieniem gry; ktoś nowy z tego adresu też jest wyciszony, gdy tamtego nie ma w grze.
- Odmowę wysłania wiadomości pokazuje zwykła wiadomość od „Serwer”, więc widzą ją też starsze gry. Protokół (25) i format mapy (10) bez zmian.
- Nowe stałe testy: `test_admin_crowd`, `test_admin_names`, `test_mute_and_left`.

## [0.5.4.1] - 2027-01-01

### Dodano
- **Dopisek [VIP] po nazwie gracza.** Gracz ze statusem VIP nazywa się np. „Stanisław[VIP]”: nad misiem, w tabeli wyników, w zdarzeniach, w wiadomościach
  i na liście graczy administratora. Dopisek daje tylko serwer, nikt nie wpisze go sobie sam.

### Zmieniono
- **Gdy administrator zmieni hasło VIP, gra od razu prosi o nowe.** Dotąd na serwerze z wolnym miejscem wchodziło się wtedy po cichu bez VIP.

### Techniczne
- Gra i serwer usuwają z nicku słowo „VIP” w każdej postaci („[VIP]”, „(vip)”, „V1P”, litery z innych alfabetów); „Vipek” i „Vip2” zostają.
  Blokady, statystyki i komendy używają nicku bez dopisku. Protokół (25) i format mapy (10) bez zmian; dopisek widzą też starsze gry.

## [0.5.4.0] - 2027-01-01

### Dodano
- **Wejście VIP na pełny serwer.** Gdy nie ma wolnych miejsc, gra pokazuje „Serwer zapchany” i prosi o hasło VIP. Kto je zna, wchodzi od razu,
  a z gry wylatuje losowy gracz, który nie jest VIP-em. Kto go nie zna, może poczekać na wolne miejsce: gra wejdzie wtedy sama.
- **Hasło VIP można wpisać też wcześniej.** W menu Esc jest przycisk „Mam hasło VIP”. VIP nie traci miejsca, gdy wchodzi następny VIP. Gra zapamiętuje hasło.
- **Administrator ustawia hasło VIP w `haslo_vip`** w `serwer.cfg` albo w konfiguratorze okna „Serwer w internecie”. Puste = bez VIP-ów. VIP-a nie dotyczy
  `limit_z_adresu`, więc cała rodzina może wejść z jednego domu.

### Techniczne
- Hasło VIP ma od 8 do 40 znaków i musi być inne niż `haslo`; inaczej jest wyłączone, a serwer pisze o tym w dzienniku. Po 5 złych hasłach adres IP czeka 30 s.
- Miejsce zwalnia się dopiero wtedy, gdy VIP ma już mapę serwera i naprawdę wchodzi. Wyrzucony gracz widzi powód i może wrócić, gdy zrobi się miejsce.
- VIP-ów pokazują komenda `status` i zakładka „Gracze”. W sieci: pole "vip" w "hello", "welcome" i "reject"; protokół (25) i format mapy (10) bez zmian.
  Starsze gry wchodzą na nowy serwer jak dotąd, tylko bez pytania o hasło VIP.
- Nowy stały test: `test_vip`.

## [0.5.3.0] - 2026-12-31

### Dodano
- **Lista serwerów w internecie.** Zakładka „Internet” sama pokazuje włączone serwery, nie trzeba już znać ich adresu. Jedno kliknięcie wchodzi do gry,
  a „Zapamiętaj” dopisuje serwer do własnej listy.
- **Od razu widać, który serwer ma hasło.** Po jego nazwie jest „(hasło)”, a zielone tło ma odcień czerwieni. Tak samo w zakładce „Sieć lokalna”.
- **Serwer na VPS sam trafia na listę.** Instalator paczki (Linux i Windows) pyta o to raz, także przy aktualizacji starszej wersji. Domyślna odpowiedź to „tak”,
  a wyłącza to `lista_internet "nie"` w `serwer.cfg`. Serwer uruchamiany z okna niczego nie zgłasza.

### Techniczne
- Spis prowadzi program `cloudflare/spis.js` (Cloudflare Workers i baza D1). Jego adres jest w pliku `spis-serwerow.json` na GitHubie; dopóki jest pusty,
  lista nie działa, a reszta gry tak. Uruchomienie opisuje `cloudflare/CZYTAJ.md`.
- Serwer wysyła do spisu tylko numer portu, co ok. 5 minut i zawsze przez IPv4, a adres IP dopisuje Cloudflare. Serwer z adresem 127.0.0.1 nic nie wysyła.
- Gra przyjmuje z listy tylko publiczne adresy IPv4, najwyżej 200, i sama pyta każdy serwer o nazwę, mapę i hasło. Serwerów, które milczą, nie pokazuje.
- Nowy plik `spis.py`; sprawdzanie serwera (`ServerProbe`) wysyła skrót hasła dopiero wtedy, gdy serwer o nie poprosi. `Licencja.txt` wymienia też CustomTkinter.
- Protokół (25) i format mapy (10) bez zmian. Nowe stałe testy: `test_package_setup`, `test_public_list`, `test_listing`.

## [0.5.2.5] - 2026-12-31

### Zmieniono
- **Porządek w ustawieniach drużyn.** W oknie serwera są teraz dwa niezależne przełączniki Tak/Nie: „Drużyny wybierają użytkownicy” i „Autobalans”.
- **Autobalans działa zawsze, gdy jest włączony.** Co 5–20 meczów (suwak) wyrównuje skuteczność drużyn, także wtedy, gdy drużyny wybierają gracze.
  Dotąd włączenie go zabierało graczom wybór drużyny.
- **Autobalans liczy ludzi i boty.** Gdy drużyny wybierają gracze, koledzy mogą po wyrównaniu dalej grać razem przeciw botom, jeśli siły są podobne.
  Liczebność drużyn (ludzie i boty) różni się zawsze najwyżej o 1.

### Techniczne
- W `serwer.cfg` nazwy i wartości są takie same (`druzyny`: `wybor` albo `auto`, `wyrownywanie`: 0 albo 5–20), zmieniły się tylko opisy; serwer poprawia je
  w istniejącym pliku przy starcie. Jedyna różnica: `druzyny "wybor"` razem z `wyrownywanie` od 5 do 20 działało dotąd jak `auto`, a teraz działa jedno i drugie.
- Opcja `--druzyny wybor` nie wyłącza już autobalansu zapisanego w pliku.
- Gdy autobalans wypada przy przejściu z „każdy na każdego” do trybu z drużynami, gracze nie wybierają drużyn, tylko od razu dzieli ich serwer.
- Zmiany działają na serwerze 0.5.2.5. Protokół (25) i format mapy (10) bez zmian. Nowy stały test `test_choice_and_balance` w `sprawdz_serwer.py`.

## [0.5.2.4] - 2026-12-30

### Zmieniono
- **Więcej drzewek na czterech mapach.** Na „Domku Babci Jadzi” przybyło 121 drzewek, a na „Miodowej ulicy”, „Miodowych polach” i „Wiosce na dachach”
  pojawiły się pierwsze: 13, 12 i 9. Jest się za czym schować na otwartej trawie.

### Techniczne
- Mapy poprawione przez autora, poza drzewkami bez zmian. „Miodowa ulica”, „Miodowe pola” i „Wioska na dachach” mają teraz format 10 (drzewka), więc wymagają
  gry i serwera 0.5.1.0 lub nowszych. Protokół (25) i format mapy (10) bez zmian.

## [0.5.2.3] - 2026-12-30

### Zmieniono
- **Jeszcze szybsza bazia z większym wybuchem.** Kula leci o 20% szybciej niż w 0.5.2.2, a odłamki dolatują o 15% dalej: do 5,75 kratki zamiast 5.

### Techniczne
- `BAZOOKA_SPEED` 18,48 → 22,18, `BAZOOKA_FRAG_RANGE` 5 → 5,75. Protokół (25) i format mapy (10) bez zmian. Zmiany działają na serwerze 0.5.2.3.

## [0.5.2.2] - 2026-12-30

### Dodano
- **Nowa mapa „Domek Babci Jadzi”** (64×64): domek na środku lasu z drzewek. Da się na niej grać w „każdy na każdego”, walkę drużynową
  i podkładanie bomby.

### Zmieniono
- **Szturmak słabszy z daleka.** Kulki serii bardziej się rozlatują: na 15 kratkach trafia o 20% mniej kulek niż dotąd. Do 5 kratek trafia jak dawniej.
- **Polewaczka słabsza z daleka.** Na 10 kratkach trafia o 25% mniej kulek niż dotąd. Do 4 kratek trafia jak dawniej.
- **Szybsza i silniejsza bazia.** Kula leci o 20% szybciej, a trafienie i odłamki zabierają o 10% więcej zdrowia (odłamek 55 HP zamiast 50).

### Techniczne
- `RIFLE_SPREAD` 0,022 → 0,03, `SMG_SPREAD` 0,03 → 0,045, `BAZOOKA_SPEED` 15,4 → 18,48, `BAZOOKA_DAMAGE` 400 → 440. Protokół (25) i format mapy (10) bez zmian.
- O sile broni decyduje serwer, więc zmiany działają na serwerze 0.5.2.2. Starsza gra może na nim grać, tylko kulę bazi rysuje wolniej, niż leci naprawdę.
- Nowy stały test `test_weapon_power` w `sprawdz_serwer.py`.

## [0.5.2.1] - 2026-12-30

### Zmieniono
- **Zielone tło serwerów w sieci lokalnej.** Na karcie wyboru serwera dostępny serwer z zakładki „Sieć lokalna” ma teraz jasnozielone tło, tak jak w zakładce „Internet”.
  Serwer z inną wersją gry ma tło jasnoczerwone.

### Techniczne
- Zmiana tylko w grze (`karta_serwerow.py`). Protokół (25), format mapy (10) i serwer bez zmian.

## [0.5.2.0] - 2026-12-30

### Dodano
- **Zielona mgiełka pod klawiszem `P`.** Raz na rundę Twój miś może puścić bąka: przez 8 sekund otacza go zielona chmura, w której znika przeciwnikom z oczu.
  Sam też widzi wtedy słabo, więc ucieka po omacku. Kulki przelatują przez mgiełkę.
- Boty nie widzą przez mgiełkę i nie strzelają do misia, który się w niej schował, chyba że stoją tuż obok. Nick nad misiem też znika.

### Techniczne
- O mgiełce decyduje serwer: licznik `g` w pakiecie `input`, listy `sm` (chmury) i `su` (kto już puścił) w stanie gry, wysyłane po zmianie i co 0,5 s.
  Protokół (25) i format mapy (10) bez zmian. Mgiełka wymaga serwera 0.5.2.0; starsza gra wejdzie na taki serwer, ale mgiełki nie zobaczy.
- Rysowanie w `mgielka.py`: jedna chmura to jedno polecenie rysowania i 7 przezroczystych warstw. Nie przechodzi przez ściany i stropy.
  Nowe dźwięki `bak1.wav`–`bak3.wav` i stały test `test_smoke` w `sprawdz_serwer.py`.

## [0.5.1.0] - 2026-12-30

### Dodano
- **Drzewka, za którymi można się schować.** W edytorze map, razem ze ścianami, jest nowe narzędzie „Drzewko” (klawisz `T`): mały świerk na całą kratkę.
  Zatrzymuje kulki i misie tak jak ściana, a boty go obchodzą. Z wyższego piętra można strzelać nad jego czubkiem.

### Zmieniono
- **Poprawione mapy „Leśna polana” i „Biegajnik”.** Na środku „Leśnej polany” jest płaski dach, na który wchodzi się po schodach.
  Na „Biegajniku” są dachy i więcej broni.

### Techniczne
- Nowy znak mapy `T`, przeszkoda na całą kratkę o wysokości 2,3 (`TREE_HEIGHT`). Mapa z drzewkiem ma format 10, pozostałe zachowują dotychczasowy format i skrót.
- Protokół (25) bez zmian. Mapa z drzewkiem wymaga serwera i gry 0.5.1.0; starsza gra dostaje na niej odmowę z numerem wersji i propozycję aktualizacji.
- Model w `drzewko.py`: 512 trójkątów, bez tekstur, sąsiednie drzewka rysowane jako jedna bryła. Nowy stały test `test_trees` w `sprawdz_serwer.py`.

## [0.5.0.6] - 2026-12-30

### Naprawiono
- **Bezpieczniejsza gra na cudzych serwerach.** Napisy przysłane przez serwer (nazwy misiów, zdarzenia, wynik rundy, powód wyrzucenia z gry) są teraz
  zawsze zwykłym tekstem. Wcześniej złośliwie przerobiony serwer mógł nimi zepsuć wygląd ekranu, pokazać graczowi obraz z jego własnego dysku
  albo przyciąć grę. Nie mógł w ten sposób uruchomić programu ani zabrać plików.

### Techniczne
- Wszystkie napisy ze stanu gry, odmów i błędów mapy przechodzą przez `clean_text`. Nowy stały test `test_server_texts` w `sprawdz_serwer.py`.
- Zmiana tylko w grze. Protokół (25) i format mapy (9) bez zmian, więc serwera nie trzeba aktualizować.

## [0.5.0.5] - 2026-12-29

### Dodano
- **Konsola w grze może pamiętać login i hasło administratora.** Po zalogowaniu wpisz `remember`. Od tej pory na tym komputerze konsola (klawisz `~`)
  loguje się sama, także po ponownym włączeniu gry. Komenda `logout` kasuje zapisane dane.
- Gdy na serwerze zmienisz login albo hasło administratora, konsola to powie, zapyta o nowe i sama je zapamięta.

### Techniczne
- Dane są w pliku `konsola_administratora.json` w folderze ustawień gry, osobno dla każdego serwera. Bez komendy `remember` plik nie powstaje.
  Hasło w pliku szyfruje Windows (tak jak w oknie „Serwer w internecie”); na Linuksie plik czyta tylko właściciel.
- Zmiana tylko w grze. Protokół (25) i format mapy (9) bez zmian; wystarczy serwer 0.3.0.25 lub nowszy.

## [0.5.0.4] - 2026-12-29

### Dodano
- **Limit wejść do gry z jednego adresu IP** (`limit_wejsc`). Nikt już nie zasypie innym ekranu i dziennika serwera, wchodząc i wychodząc bez przerwy.
  Limit rośnie razem z `limit_z_adresu`: przy 4 osobach z adresu to 8 wejść od razu, a potem 4 na minutę, przy 20 osobach (np. klasa) 40 od razu,
  a potem 20 na minutę. Powrót po zerwanym połączeniu się nie liczy. Kto przekroczy limit, widzi, za ile sekund wejdzie, a gra sama próbuje dalej.
- **Limit wiadomości gracza** (`limit_wiadomosci`) można teraz ustawić; na początku są to 4 wiadomości w 8 sekund, tak jak dotąd.
- Oba limity oraz `limit_graczy` i `limit_z_adresu` zmienia się w oknie serwera, w konfiguratorze „Serwer w internecie”, ręcznie w `serwer.cfg`
  albo komendą, np. `limit_wejsc 2`. **Komenda działa od razu, bez restartu, i zapisuje zmianę w `serwer.cfg`.** Bez liczby pokazuje, co jest ustawione.

### Zmieniono
- Wyjście i ponowne wejście, także z innym nickiem, nie zeruje limitu wiadomości.
- Napis o wejściu albo wyjściu gracza zastępuje jego poprzedni taki napis.

### Techniczne
- Dla gry na tym samym komputerze co serwer limitu wejść nie ma, tak jak dotąd limitu osób z adresu.
- Protokół (25) i format mapy (9) bez zmian. Limity działają na serwerze, więc obowiązują też starsze gry; do limitów potrzebny jest serwer 0.5.0.4.

## [0.5.0.3] - 2026-12-29

### Zmieniono
- **Nowe ule.** Na kratce stoją teraz trzy: dwa drewniane z szarymi daszkami i jeden słomiany na stołku. Przy ulu A drewniane są żółte, przy ulu B zielone,
  więc z daleka widać, który jest który. Dla gry nic się nie zmieniło: ul nadal zajmuje całą kratkę i jest tak samo wysoki.
- **Przy ulach latają pszczoły.** Wylatują z otworów i wracają do nich. Naraz jest ich najwyżej 10, a razem z tymi przy ścianach z miodem najwyżej 14, i tylko blisko gracza.
- Pszczoły mają nowy, pasiasty wygląd z czułkami i ok. 260 trójkątów zamiast 3800, a kratka z ulami ok. 2200 zamiast 7100, więc karta ma mniej pracy niż przedtem.
- Przy wybuchu bomby lecą deski w kolorze ula, słoma i kawałki daszków.
- Edytor map pokazuje ule w nowych kolorach i kształcie.

### Techniczne
- Nowy plik `ule.py`. Gra nie potrzebuje nowych bibliotek.
- Tylko wygląd po stronie gracza. Protokół (25) i format mapy (9) bez zmian, więc gra 0.5.0.3 działa z serwerami 0.5.0.0–0.5.0.2 i odwrotnie.

## [0.5.0.2] - 2026-12-29

### Zmieniono
- **Nowa beczułka z miodkiem.** Jest z jasnego drewna, ma napis „MIÓD” i biały krzyż na zielonym kółku (z trzech stron), a miód spływa po niej z góry.
  Nadal dodaje 60 HP i stoi w tych samych miejscach.
- Beczułka ma ok. 2 tysięcy trójkątów zamiast 12 tysięcy, więc karta ma mniej pracy.

### Techniczne
- Nowy plik `beczulka.py`: cała beczułka to jedna siatka z kolorami w wierzchołkach, bez tekstur. Gra nie potrzebuje nowych bibliotek.
- Tylko wygląd po stronie gracza. Protokół (25) i format mapy (9) bez zmian, więc gra 0.5.0.2 działa z serwerami 0.5.0.0 i 0.5.0.1 i odwrotnie.

## [0.5.0.1] - 2026-12-29

### Zmieniono
- **Misie wyglądają jak prawdziwe pluszaki.** Mają gładkie futro bez szwów, jasny brzuszek, uszy z wgłębieniem, uśmiech, żywsze oczy i poduszeczki pod łapami. Kolory drużyn,
  wzrost misia i trafienia są takie same.
- **Misie biegają naturalniej.** Zginają kolana, łapa staje na ziemi, a ciało lekko się kołysze. Przy biegu w bok nogi skręcają w stronę ruchu, a do tyłu miś stawia kroki wstecz.
- Po skoku miś ląduje na ugiętych nogach, a pokonany przewraca się płynnie, a nie w jednej chwili. Głowa patrzy tam, gdzie miś celuje.
- **Gra ma mniej do rysowania.** 16 misiów z bronią to ok. 200 tysięcy trójkątów zamiast 525 tysięcy, a ruch misiów liczy się prawie 4 razy szybciej.

### Techniczne
- Nowe pliki: `model_misia.py` (kształt misia, narzędzie autora), `mis_siatka.py` (gotowe siatki) i `ruch_misia.py` (ruch, wyjęty z `client.py`). Gra nie potrzebuje nowych bibliotek.
- Kule w broniach trzymanych przez misie i leżących na ziemi mają mniej trójkątów (`light_ball` w `efekty.py`).
- Tylko wygląd po stronie gracza. Protokół (25) i format mapy (9) bez zmian, więc gra 0.5.0.1 działa z serwerem 0.5.0.0 i odwrotnie.

## [0.5.0.0] - 2026-12-29

### Dodano
- **Miód chlapie na ekran gracza po wybuchu bomby.** Plamy zlewają się, spływają zaciekami i po kilku sekundach znikają. Im bliżej ula stoi miś, tym więcej miodu. Miś daleko
  albo za ścianą dostaje tylko kilka kropel. Przed następną rundą ekran jest czysty.
- **Rozzłoszczony rój pszczół** krąży tam, gdzie stał ul, i głośno brzęczy.

### Zmieniono
- **Wybuch bomby jest dużo efektowniejszy.** Jest błysk, wstrząs, fontanna miodu i latające kawałki ula. Na ziemi i ścianach zostają plamy miodu, które znikają przed następną rundą.
- **Zamiast napisu o miodzie z ula jest krótka informacja, kto wygrał rundę.** Pojawia się dopiero po chwili, żeby nie zasłaniać wybuchu.
- Bomba ma własny dźwięk: głębokie „BUM”, chlust i kapiący miód.

### Naprawiono
- Ciemne tło głosowania po meczu jest tak szerokie jak napisy. Wcześniej dłuższe wiersze wystawały poza nie.

### Techniczne
- Nowy plik `wybuch.py`. Wybuch to tylko grafika po stronie gracza: nikogo nie rani i nie zmienia zasad.
- Protokół (25) i format mapy (9) bez zmian, więc gra 0.5.0.0 i serwer 0.4.0.9 działają ze sobą w obie strony.

## [0.4.0.9] - 2026-12-29

### Naprawiono
- **Na mapie „Osiedle” da się wejść po schodach na piętro 2 w czterech ceglanych domach.** Schody kończyły się w rogu przy ścianie, więc na górę można było tylko doskoczyć,
  a boty tam nie wchodziły.

### Techniczne
- Protokół (25) i format mapy (9) bez zmian. W mapie zmieniły się tylko cztery kratki podłogi na piętrze 2, więc gra pobierze ją z serwera jeszcze raz, jeśli serwer ma inną wersję.

## [0.4.0.8] - 2026-12-29

### Dodano
- **Blokady adresów IP na czas.** W oknach wybiera się: na stałe, 15 minut, 1 godzina, 1 dzień, 7 dni albo 30 dni, a w komendzie dowolny czas: `banip 5 30m`, `banip 203.0.113.7 2h`.
  Po tym czasie blokada sama znika z listy. Działa też po restarcie serwera.
- **Blokowanie całej grupy 256 adresów** jednym polem wyboru przy graczu, na stałe albo na czas. Pomaga, gdy ktoś wraca z podobnym adresem. W komendzie: `banip 5/24` albo `banip 203.0.113.*`.
- Zablokowany na czas gracz widzi, kiedy może wrócić: „Spróbuj za 2 godz. 30 min.”.
- Listy blokad pokazują, do kiedy działa każda blokada adresu i czy to grupa.
- Okno „Serwer w internecie” i konsola w grze ostrzegają, gdy nowa blokada objęła też Twój adres.

### Zmieniono
- Ponowne zablokowanie adresu, który jest już na liście, zmienia czas blokady. Wcześniej nic nie robiło.
- `unban` z adresem z zablokowanej grupy podpowiada, którą grupę odblokować.

### Techniczne
- Protokół (25) i format mapy (9) bez zmian. Blokady na czas wymagają serwera 0.4.0.8. Nowe okno nie wysyła ich do starszego serwera, tylko prosi o aktualizację.
- `zablokowane_ip.json`: blokada na czas ma pole `do` (czas uniksowy). Starszy serwer go nie zna i taką blokadę traktuje jak stałą.
- `parse_ip`, `ip_label` i czasy blokad są w `zarzadzanie.py`, bo używają ich serwer i oba okna. Nowy test w `sprawdz_serwer.py`.

## [0.4.0.7] - 2026-12-29

### Zmieniono
- **Nazwa misia nie może zaczynać się od „Bot-”.** Gra nie przyjmuje takiej nazwy: w menu Esc widać wyjaśnienie, a w pole wraca poprzednia nazwa. Wielkość liter,
  kropki i podobne znaki („B.o.t-”, „80T-”) nie pomagają. „Botek” czy „Robot” są dozwolone.
- Gdy taka nazwa jest już zapisana w ustawieniach gry albo podana w skrócie (`--name`), gra sama usuwa przedrostek.

### Naprawiono
- **Dopisanie „Bot-” nie omija już blokady nicków.** Zablokowany „Psotnik” mógł wejść jako „Bot-Psotnik”, a serwer zdejmował przedrostek i wpuszczał go jako „Psotnika”.
- Serwer zdejmuje też przedrostek zaczynający się od podkreślenia („_Bot-”) i pisany z cyfrą 8 („80T-”).

### Techniczne
- Protokół (25) i format mapy (9) bez zmian. Starsza gra działa z nowym serwerem: przedrostek zdejmuje jej serwer. Poprawka blokady wymaga aktualizacji serwera.
- `strip_bot_prefix` i `plain_letters` są teraz w `settings.py`, bo używa ich i gra, i serwer. Nowy test w `sprawdz_serwer.py`.

## [0.4.0.6] - 2026-12-29

### Dodano
- **Trawa na piętrach w edytorze map.** Można teraz robić mapy z podziemiami: piętro 1 z trawą jest poziomem ziemi, a parter pod nim to podziemia.
  Trawa jest w „Rodzaju podłogi” na piętrze 1 i 2, a „Zmień tylko rodzaj” zamienia na nią gotową podłogę. W grze to ta sama łąka co na ziemi, a od spodu widać betonowy sufit.
- **Nowa mapa „Osiedle”** (64×64) z domami, dachami i podziemiami. Da się na niej grać w „każdy na każdego”, walkę drużynową i podkładanie bomby.

### Techniczne
- Format mapy 9, ale tylko dla map z trawą na piętrze. Pozostałe zapisują się jak dotąd, więc działają też w starszej grze.
- Mapa z trawą na piętrze wymaga gry i serwera 0.4.0.6. Starsza gra dostaje na niej komunikat o innej wersji i proponuje aktualizację.
- Protokół (25) bez zmian. Gra 0.4.0.6 działa z serwerem 0.4.0.3 i nowszym.
- `sprawdz_edytor.py` i `sprawdz_serwer.py` sprawdzają też trawę na piętrach.

## [0.4.0.5] - 2026-12-28

### Dodano
- **Na starcie mapy widać jej nazwę i typ rozgrywki**, dużymi, pogrubionymi literami u góry ekranu przez 5 sekund. Napis pokazuje się po wejściu do gry,
  po zmianie mapy albo trybu i na początku każdego następnego meczu. Gdy zasłania go menu albo wybór drużyny, poczeka.
- **Tabela wyników pod Tab pokazuje nazwę mapy i typ rozgrywki.**
- **Cztery nowe mapy:** „Miodowa ulica” (64×38), „Po sąsiedzku” (40×24), „Sześć domków” (48×36) i „Wioska na dachach” (48×40). Na każdej są domki z piętrami i dachami.

### Naprawiono
- **W tabeli wyników widać wszystkich graczy.** Wcześniej przy więcej niż 16 graczach w trybie z drużynami koniec listy wychodził poza ekran.
  Teraz drużyny stoją obok siebie, a tabela sama się zmniejsza, gdy brakuje miejsca (sprawdzone dla 32 graczy).
- Tabela wyników ma ciemne tło i równe kolumny, więc da się ją czytać także na jasnych ścianach.

### Techniczne
- Protokół (25) i format mapy (8) bez zmian, zmieniła się tylko gra. Gra 0.4.0.5 działa z serwerem 0.4.0.3 i 0.4.0.4.
- Nowy plik `tabela_wynikow.py`.

## [0.4.0.4] - 2026-12-28

### Zmieniono
- **Deski są dużo jaśniejsze** i wyglądają jak świeże deski z sosny albo świerku: jasne drewno, delikatne słoje, rudobrązowe sęki i nowe gwoździe.
  Dotyczy ścian z drewna, podłóg i sufitów z desek. Na drewnianych ścianach nie ma już mchu ani wilgoci.
- **Cegły są delikatnie jaśniejsze**, najbardziej te najciemniejsze.
- W trybie „każdy na każdego” beżowy miś jest teraz miodowożółty, bo na jasnych deskach było go słabo widać.
- Edytor map pokazuje cegłę, drewno i deski w jaśniejszych kolorach, podobnych do tych w grze.

### Techniczne
- Format mapy (8) i protokół (25) bez zmian, mapy działają bez poprawek. Zmienił się tylko wygląd, więc gra 0.4.0.4 działa z serwerem 0.4.0.3.
- `python tekstury.py sciany` zapisuje same cegły i deski. Jasność cegieł ustawia `BRICK_GAMMA` w `tekstury.py`.

## [0.4.0.3] - 2026-12-28

### Zmieniono
- **Murek na dachu jest o połowę niższy i cienki.** Stoi przy samej krawędzi, więc miś podchodzi do brzegu i strzela nad murkiem w dół.
  Wcześniej murek zajmował całą kratkę.
- **Na murek da się wskoczyć**, a z niego zeskoczyć na ziemię. Idący miś dalej się na nim zatrzymuje, więc nie spada z dachu przez przypadek.
- Murek sam ustawia się tam, gdzie jest przepaść, także przy otworze na schody, i zostawia przejście przy szczycie schodów. Map z dachami
  zrobionych w edytorze 0.4.0.2 nie trzeba poprawiać.
- Edytor rysuje murek jako jasną kreskę przy krawędzi dachu, a w podglądzie 3D tak jak w grze.

### Techniczne
- Format mapy (8) i protokół (25) bez zmian. Znak `=` to teraz zwykła kratka dachu z murkiem przy krawędzi (`GameMap.rails`). Serwer i gra muszą mieć
  tę samą wersję, żeby na mapach z murkiem ruch był płynny.
- `sprawdz_edytor.py` porównuje też położenie murków, a `sprawdz_serwer.py` sprawdza skok na murek i strzały nad nim.

## [0.4.0.2] - 2026-12-28

### Dodano
- **Płaskie dachy w edytorze map.** Narzędzie „Dach nad budynkiem” (klawisz `D`) przykrywa zaznaczony budynek i samo zostawia otwór nad schodami.
  Prawy przycisk myszy zdejmuje dach.
- **Na dach wchodzi się po schodach**, a chodzi się po nim jak po każdym piętrze. Można na nim postawić starty, bronie, beczułki, flagi i ule.
- Dwa pokrycia: czerwona dachówka i ciemna papa.
- Brzeg dachu do wyboru: niski murek, przez który da się strzelać, albo otwarta krawędź, z której można zeskoczyć.
- **Dach także nad piętrem 2.** Edytor ma na to czwartą zakładkę „Dachy”. Na tym poziomie są tylko dachy, bez ścian i podwyższeń.
- Sprawdzenie mapy w edytorze pisze, czy na każdy dach da się wejść i czy miś zmieści się na schodach pod stropem albo dachem.

### Naprawiono
- **Miś nie klinuje się już na schodach tuż przy niskim stropie.** Wcześniej wchodził na stopień, na którym się nie mieścił, i nie mógł się ruszyć.
  Dotyczyło to też botów.

### Techniczne
- Format mapy 8: podłogi `r` (dachówka) i `a` (papa), murek `=` i czwarty poziom na dachy nad piętrem 2. Mapa bez dachów zapisuje się dalej
  w formacie 6 albo 7 i ma ten sam skrót.
- Protokół (25) bez zmian. Gdy serwer gra na mapie z dachem, starsza gra dostaje odmowę „Inna wersja gry” i proponuje aktualizację.
- `sprawdz_edytor.py` porównuje też słupki kratek i format mapy oraz dokłada losowe dachy, a `sprawdz_serwer.py` sprawdza ruch, strzały i drogę
  botów na dachu.

## [0.4.0.1] - 2026-12-28

### Dodano
- **Betonowe ściany w edytorze map.** Przycisk „Ściana: beton” (klawisz `B`) jest obok cegły, drewna i miodu, na parterze i na piętrach. Dla misiów,
  kulek i botów to taka sama ściana jak każda inna.

### Zmieniono
- **Misie brunatne mają jaśniejsze futro**, żeby było je widać na tle ciemnych ścian tak dobrze jak polarne. W trybie „każdy na każdego” jaśniejsze są
  wszystkie brązowe misie.

### Techniczne
- Format mapy 7: nowy znak ściany `C`. Mapa bez betonowych ścian zapisuje się dalej w formacie 6 i ma ten sam skrót, więc wczyta ją też gra 0.4.0.0.
- Protokół (25) bez zmian. Gra podaje w „hello” najnowszy format mapy, jaki zna (`mf`). Gdy serwer gra na mapie z betonem, starsza gra dostaje odmowę
  „Inna wersja gry” i proponuje aktualizację.

## [0.4.0.0] - 2026-12-27

### Dodano
- **Gra aktualizuje się sama z GitHuba, zawsze za zgodą gracza.** Po uruchomieniu sprawdza w tle, czy jest nowsza wersja, i pokazuje, co się w niej
  zmieniło. Do wyboru jest „Aktualizuj”, „Później” i „Pomiń tę wersję”.
- Po kliknięciu „Aktualizuj” gra pobiera instalator, sprawdza jego sumę kontrolną, zamyka się i włącza znowu po instalacji. Ustawienia i mapy zostają.
- Ostrzeżenie, gdy po aktualizacji gra nie weszłaby na któryś z zapamiętanych serwerów, bo nie jest on jeszcze zaktualizowany.
- Gdy serwer ma nowszą wersję niż gra, przycisk „Aktualizuj grę” od razu proponuje aktualizację. O tym, co się instaluje, decyduje tylko wydanie
  na GitHubie, nigdy serwer.
- Okno „Serwer w internecie” pisze, gdy jest nowsza wersja serwera. Sam serwer się nie aktualizuje, bo przerwałoby to grę.

### Techniczne
- Gry starsze niż 0.4.0.0 nie mają samoaktualizacji: tę wersję trzeba zainstalować ręcznie. Bez internetu gra działa jak dotąd.
- `Buduj_Instalator.bat` tworzy też `MiskiLL-Aktualizacja.json` (wersja, protokół, rozmiar i suma kontrolna instalatora, lista zmian). Trzeba go dołączyć
  do wydania razem z instalatorem. `python aktualizacja.py --sprawdz` sprawdza gotowe wydanie.
- Instalator: parametr `/uruchomgre=1` przy cichej instalacji włącza grę na koniec.
- Nowe pliki: `aktualizacja.py`, `okno_aktualizacji.py`. Protokół (25) i format mapy (6) bez zmian.

## [0.3.0.29] - 2026-12-27

### Dodano
- Gdy serwer ma inną wersję, gra mówi, **kto ma pobrać nową** (gracz czy właściciel serwera), i podaje adres strony z grą. Przycisk „Otwórz stronę”
  otwiera ją w przeglądarce.
- `sprawdz_internet.py`: udawany internet z opóźnieniem, nierównymi i zgubionymi pakietami. Sprawdza grę przy 50, 100 i 200 ms, a z opcją `--serwer`
  można przez niego pograć samemu.

### Naprawiono
- **Strzały przy opóźnieniu ok. 200 ms**: serwer nie uwzględniał opóźnienia, gdy razem z rysowaniem przekraczało 0,3 s, więc dobrze wycelowany strzał
  w biegnącego misia zwykle pudłował. Teraz granica to 0,4 s. W próbie z 200 ms trafiało 22% takich strzałów, a po poprawce 91%.
- Gra nie zatrzymuje się na kilka sekund, gdy łączy się z serwerem po nazwie, a system długo jej szuka.
- Serwer podany w skrócie (`--host`), który odmówił wejścia: powód odmowy nie znika już po logo gry.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian: gry od 0.3.0.17 łączą się z nowym serwerem, a nowa gra z serwerami od 0.3.0.17. Poprawka strzałów jest
  w serwerze, więc **serwer na VPS warto zaktualizować**.
- Sprawdzone prawdziwą grą: po restarcie serwera trwającym 25 s gracz wraca do gry sam, także na inną mapę i gdy serwer zniknął bez zapowiedzi.

## [0.3.0.28] - 2026-12-27

### Dodano
- Serwer: opcja **`--dane FOLDER`**. Ustawienia, blokady, wyniki graczy i dziennik są wtedy w jednym wskazanym folderze, więc dwa serwery na jednym komputerze
  niczego nie mieszają. „Moje mapy” zostają wspólne.
- Serwer: ustawienie **`rozglaszaj`** (`tak` albo `nie`) w `serwer.cfg`, w konfiguratorze okna „Serwer w internecie” i jako opcja `--rozglaszaj`. Z `nie`
  serwer nie ogłasza się co sekundę w sieci lokalnej. Paczki serwera dla Linuksa i Windows Server wpisują `nie` przy instalacji i przy aktualizacji, jeśli
  tego ustawienia jeszcze nie ma. **Serwer z paczki w domu:** wpisz `tak`, żeby gry dalej znajdowały go same.
- **Nowa mapa „Schody”** od autora gry (64×34, parter i piętro 1): „każdy na każdego”, walka drużynowa i flagi.

### Zmieniono
- Dziennik gry i serwera (`gra.log`, `serwer.log`) zajmuje najwyżej ok. 2 MB także wtedy, gdy piszą do niego dwa programy naraz.
- Linux: serwer z paczki przekazuje do dziennika systemu (`journalctl`) najwyżej 2000 wierszy na godzinę. Wszystko jest nadal w `serwer.log`.

### Naprawiono
- Serwer bez okna, uruchomiony na zajętym porcie, kończy się zrozumiałym komunikatem zamiast śladem błędu.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian. Paczki serwera używają teraz `--dane`; pliki zostają tam, gdzie były.

## [0.3.0.27] - 2026-12-27

### Dodano
- **Wiadomości w czasie gry**: klawisz `T` otwiera na dole ekranu pasek, `Enter` wysyła wiadomość do wszystkich graczy, a `Esc` zamyka pasek bez wysyłania.
- Wiadomość z nickiem nadawcy widać na dole ekranu przez 8 sekund (najwyżej 4 linie naraz). W trybach drużynowych nick ma kolor drużyny.
- Gdy piszesz, miś stoi i nie strzela, ale można się rozglądać. Pisanie nie liczy się jako bezczynność.
- Wiadomość ma najwyżej 100 znaków, a gracz może wysłać najwyżej 4 w ciągu 8 sekund. Serwer nie zapisuje treści wiadomości.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian: starsze gry łączą się z nowym serwerem, a nowa gra ze starszym. Wiadomości działają, gdy serwer ma co
  najmniej 0.3.0.27, więc **serwer na VPS trzeba zaktualizować**. Widzą je tylko gry w tej samej lub nowszej wersji.
- Nowy pakiet `chat` w obie strony: gra powtarza wiadomość, aż serwer ją potwierdzi, a serwer wysyła każdą 4 razy z numerem, po którym gra pomija powtórki.
- Nowy plik `czat.py`; test wiadomości w `sprawdz_serwer.py`.

## [0.3.0.26] - 2026-12-27

### Dodano
- **Konsola administratora w grze**: klawisz `~` (pod Esc) otwiera konsolę, w której po podaniu loginu i hasła administratora działają komendy serwera
  (`status`, `kick`, `ban`, `map`…). Tylko w niej są komendy `clear` i `logout`.
- Gra nie zapisuje hasła administratora: zapomina je po zamknięciu, po `logout` i po zmianie serwera.
- Instrukcja: rozdział „Konsola i komendy administratora” z wykazem wszystkich komend.

### Techniczne
- Zmiana tylko w grze. Protokół (25) i format mapy (6) bez zmian. Konsola działa z serwerem bez okna w wersji co najmniej 0.3.0.25, tym samym szyfrowanym
  połączeniem TCP co okno „Serwer w internecie”.

## [0.3.0.25] - 2026-12-27

### Dodano
- **Komendy serwera nazwane jak w innych strzelankach**: `status`, `kick`, `ban`, `banip`, `unban`, `banlist`, `maps`, `map`, `mode`, `restart`, `quit`,
  `help`. Dawne polskie komendy działają dalej, a obok nich są nowe: `wyrzuc`, `mapy`, `mapa`, `tryb`, `koniec`.
- `kick` wyrzuca gracza bez blokady: widzi on „Administrator wyrzucił Cię z gry.” i może wrócić.
- `map` i `mode` zmieniają mapę i tryb od razu, bez restartu serwera i bez zmiany `serwer.cfg`.
- Okno **„Serwer w internecie”**: zakładka „Gracze” (lista, „Wyrzuć”, „Zablokuj…”), zakładka „Blokady” (nicki i adresy IP) oraz pole „Komenda”.
- Okno serwera: po kliknięciu gracza można go też tylko wyrzucić.

### Zmieniono
- Mapy w oknie „Serwer w internecie” są na osobnej zakładce.
- `CZYTAJ.txt` w paczkach serwera opisuje wyrzucanie i blokowanie graczy.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian. Starsze gry (od 0.3.0.17) łączą się z nowym serwerem, a `kick` działa także na nie.
- Nowe polecenia zdalnego zarządzania: `gracze` i `komenda`. **Serwer na VPS trzeba zaktualizować**, żeby działały; ze starszym serwerem okno robi
  to, co dotąd.
- `quit` nie działa z domu, bo wyłączonego serwera nie dałoby się z domu włączyć.

## [0.3.0.24] - 2026-12-27

### Dodano
- **Nazwa serwera**: ustawienie `nazwa` w `serwer.cfg` (najwyżej 24 znaki), pole „Nazwa” w oknie serwera i w konfiguratorze okna „Serwer
  w internecie”.
- Gdy nazwa jest pusta, serwer losuje nazwę z 8 dużych i małych liter i zapisuje ją w `serwer.cfg`, więc po restarcie zostaje ta sama.
- Gra pokazuje nazwę w obu zakładkach karty wyboru serwera i u góry ekranu w czasie gry. Na karcie obok zostaje adres albo nazwa komputera, bo nazwy mogą się powtórzyć.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian: starsze gry łączą się z nowym serwerem, a nowa gra ze starszym. Nazwę widać tylko wtedy, gdy
  i gra, i serwer mają co najmniej 0.3.0.24, więc **serwer na VPS trzeba zaktualizować**, żeby ją pokazywał.
- Nowe pole `srv` w wiadomościach `welcome`, `map`, `reject` i w ogłoszeniu w sieci lokalnej.

## [0.3.0.23] - 2026-12-27

### Dodano
- Okno „Serwer w internecie” zapamiętuje hasło administratora na tym komputerze (pole „Zapamiętaj hasło”, na początku zaznaczone).
  Odznaczenie pola od razu kasuje zapisane hasło.

### Bezpieczeństwo
- Na Windows zapisane hasło szyfruje system kluczem konta, więc nie odczyta go inne konto ani inny komputer. Na Linuksie plik z hasłem
  czyta tylko jego właściciel.

### Techniczne
- Serwer działa tak samo jak w 0.3.0.21, więc na VPS nie trzeba go aktualizować. Nowy plik `sejf.py`.

## [0.3.0.22] - 2026-12-27

### Dodano
- **Konfigurator `serwer.cfg`** w oknie „Serwer w internecie”, pod edytorem tekstu. Wszystkie ustawienia są tam listami, polami wyboru,
  suwakami i polami do wpisywania.
- Edytor i konfigurator działają razem: ręczna zmiana w pliku od razu przestawia pola, a kliknięcie od razu zmienia plik i podświetla linię.
- Pod edytorem widać na bieżąco pomyłki w pliku, a przy mapie ostrzeżenie, gdy nie ma jej na serwerze albo nie pasuje do trybu gry.
- Przycisk „Nowy plik”. Plik można przygotować i zapisać także bez połączenia z serwerem.
- W instrukcji: jak zrobić skrót, który od razu łączy z serwerem (`--host`, `--port`, `--haslo`).

### Zmieniono
- „Połącz” nie zastępuje ustawień przygotowanych w oknie, tylko pyta, czy je zostawić.

### Techniczne
- Serwer działa tak samo jak w 0.3.0.21, więc na VPS nie trzeba go aktualizować. Protokół (25) i format mapy (6) bez zmian.
- Nowy plik `konfigurator.py`. Pola powstają z listy ustawień w `serwer_cfg.py`.

## [0.3.0.21] - 2026-12-26

### Dodano
- **Zarządzanie serwerem w internecie z domu.** W oknie serwera jest przycisk „Serwer w internecie…”. Po zalogowaniu można:
  - zmienić ustawienia serwera na VPS albo wgrać swój plik `serwer.cfg`,
  - uruchomić serwer ponownie z nowymi ustawieniami (gracze widzą ostrzeżenie i łączą się sami),
  - wgrywać nowe mapy, kasować niechciane i przywracać skasowane mapy z gry.
- Ustawienia `admin_login` i `admin_haslo` w `serwer.cfg`. Dopóki są puste, zdalne zarządzanie jest wyłączone, a jego port zamknięty.
- W instrukcji część „Zarządzaj serwerem z domu”.

### Bezpieczeństwo
- Połączenie administratora jest szyfrowane (TLS 1.3), a hasło nie idzie przez sieć. Po 5 złych hasłach z jednego adresu IP jest
  15 minut przerwy. Hasło administratora musi mieć co najmniej 12 znaków.
- Portu, adresu oraz loginu i hasła administratora nie da się zmienić zdalnie, więc pomyłka w pliku nie odetnie dostępu do serwera.

### Zmieniono
- Serwer na Windows Server trzyma własne mapy w `C:\ProgramData\MiskiLL-Serwer\MiskiLL\mapy`.

### Usunięto
- Dawne osobne instrukcje `Instrukcja.txt` i `Instrukcja_VPS.md`. Całą ich treść ma `Instrukcja_MiskiLL.md` i `.pdf`.

### Techniczne
- Zdalne zarządzanie działa na porcie TCP o tym samym numerze co port gry. Trzeba go otworzyć w zaporze.
- Nowe pliki: `zarzadzanie.py`, `certyfikat.py`, `okno_zarzadzania.py`. Serwer dalej potrzebuje tylko Pythona.
- Protokół (25) i format mapy (6) bez zmian: gra działa też z serwerem od 0.3.0.17.

## [0.3.0.20] - 2026-12-26

### Dodano
- **Jedna wspólna instrukcja** zamiast dwóch: `Instrukcja_MiskiLL.pdf` i ta sama treść w `Instrukcja_MiskiLL.md`. Ma spis treści i dwie
  części: gra w domu oraz własny serwer na VPS.

### Zmieniono
- Instalator kopiuje instrukcję PDF. Otwiera ją skrót „Instrukcja” w menu Start i pole „Pokaż instrukcję” na końcu instalacji.
  Stary plik `Instrukcja.txt` znika z folderu gry przy aktualizacji.
- `Buduj_Instalator.bat` przerywa pracę, gdy brakuje instrukcji PDF.
- Gra i serwer działają tak samo jak w 0.3.0.19. Protokół (25) i format mapy (6) bez zmian.

## [0.3.0.19] - 2026-12-26

### Zmieniono
- Na karcie wyboru serwera nagłówki „Dodaj nowy serwer” i „Zapamiętane serwery” są pogrubione.
- Od tej wersji każde wydanie to trzy pliki z tym samym numerem: źródła, serwer dla Linuksa i serwer dla Windows Server.
- Gra działa też z serwerem 0.3.0.17 i 0.3.0.18. Protokół (25) i format mapy (6) bez zmian.

## [0.3.0.18] - 2026-12-26

Zmieniła się tylko gra. Działa też z serwerem 0.3.0.17, więc serwera nie trzeba aktualizować.

### Dodano
- **Karta wyboru serwera** po włączeniu gry, z zakładkami „Sieć lokalna” i „Internet”. Gra nie łączy się już sama.
- **Sieć lokalna:** lista serwerów w domu, która odświeża się sama. Kliknięcie serwera łączy z nim grę.
- **Internet:** „Dodaj nowy serwer” z polami IP, Port (od razu 27960) i Hasło. Czerwony przycisk „Sprawdź” pyta serwer, czy działa, czy
  ma pasującą wersję i czy hasło jest dobre. Gdy wszystko się zgadza, zmienia się w zielony „Dodaj”.
- **Zapamiętane serwery** (do 30): jasnozielony wiersz to serwer, który odpowiada, a jasnoczerwony to niedostępny. Gra sprawdza je co 5 s.
  Kliknięcie wiersza albo „Połącz” wchodzi do gry, „Modyfikuj” zmienia adres, port i hasło, a „Usuń” kasuje po drugim kliknięciu.

### Zmieniono
- W menu Esc zamiast listy serwerów i pól „Adres i port” jest przycisk „Zmień serwer”, który otwiera tę samą kartę.
- Gdy serwer nie odpowiada, odrzuca grę albo blokuje komputer, gra wraca do karty i pisze dlaczego. Esc w czasie łączenia też do niej wraca.
- Adres wpisany w 0.3.0.17 przechodzi na listę zapamiętanych serwerów razem z hasłem.

### Naprawiono
- Okienko „Hasło serwera” chowało się pod otwartym menu Esc i nie było widać, gdzie wpisać hasło. Teraz pokazuje się od razu.

### Techniczne
- Protokół (25) i format mapy (6) bez zmian. Nowy plik `karta_serwerow.py`, a w `siec.py` klasa `ServerProbe`.
- `python client.py --host ADRES` łączy od razu, bez karty.
- `sprawdz_serwer.py` sprawdza pytanie o serwer (hasło, inna wersja, brak odpowiedzi) i listę zapamiętanych serwerów.

## [0.3.0.17] - 2026-12-25

**Grę i serwer trzeba zaktualizować razem** (protokół 25). Stara gra nie wejdzie na nowy serwer i odwrotnie.

### Dodano
- **Zmiana portu serwera** w oknie serwera, z przyciskiem „Domyślny (27960)”. Nowy port działa od razu po [Restart], a gracze, którzy
  właśnie grają, sami za nim przechodzą. Zajęty port okno zgłasza, zanim zatrzyma grę.
- **Adres i port serwera w menu gry** (Esc), z przyciskiem „Domyślny 27960”. Gra zapamiętuje wpisany adres i następnym razem
  łączy się z nim od razu.
- **Hasło serwera, opcjonalne:** pole w oknie serwera, `haslo` w `serwer.cfg` i opcja gry `--haslo`. Gra pyta o hasło i zapamiętuje je
  dla danego serwera. Hasło nie jest wysyłane wprost, a po 5 złych próbach adres czeka 30 s.
- **Limit graczy** `limit_graczy` (16) i limit na jeden adres IP `limit_z_adresu` (4). Pełny serwer mówi o tym graczowi.
- Ustawienie `adres` w `serwer.cfg` (to samo co `--adres`).
- Gra pokazuje opóźnienie do serwera w milisekundach.

### Bezpieczeństwo
- Serwer wysyła mapę i stan gry dopiero, gdy gra powtórzy losowy znacznik. Nie da się już skierować tych danych na cudzy adres ani
  podszyć się pod innego gracza. Bez znacznika odpowiedź nigdy nie jest większa niż pytanie.
- Przerobiona gra nie przeniesie misia na drugi koniec mapy: serwer przyjmuje tylko miejsca, do których miś mógł dobiec, a w innym
  razie odsyła grze poprawną pozycję.
- Lunetę i cofnięcie czasu przy strzale ogranicza serwer według zmierzonego opóźnienia.
- Nick można zmienić raz na 5 s.
- Dziennik serwera (są w nim adresy IP) leży na dysku najwyżej ok. 14 dni.

### Zmieniono
- Serwer z paczki nadal jest na początku zamknięty na internet, ale decyduje o tym `adres` w `serwer.cfg`, a nie opcja w plikach
  instalacji. `CZYTAJ.txt` mówi, jak go otworzyć.
- Po całkowitej przerwie w sieci dłuższej niż ok. 1 s miś może wrócić do miejsca, które zna serwer.

### Techniczne
- Protokół 25, format mapy (6) bez zmian.
- `sprawdz_serwer.py` sprawdza znacznik, limity, hasło, teleport, za szybki i zwykły bieg na słabej sieci, porty i dziennik.

## [0.3.0.16] - 2026-12-25

### Dodano
- **Paczki z samym serwerem** dla Linuksa i Windows Server, bez gry, okna, grafiki i dźwięków (ok. 0,1 MB). Buduje je
  `python serwer/buduj_paczki.py`. Kod serwera jest wspólny, a w folderze `serwer/` leży tylko to, czym systemy się różnią:
  instalacja jako usługa systemd albo zadanie Harmonogramu, ze startem razem z komputerem.
- **Pomiar komputera pod serwer:** `python zmierz_serwer.py` sprawdza z udawanymi graczami czas ticka i przerwę przy zmianie mapy.
- Opcja serwera `--adres IP`. Z `--adres 127.0.0.1` serwer przyjmuje tylko gry z tego samego komputera i nie rozgłasza się w sieci.

### Bezpieczeństwo
- Serwer z paczek jest zamknięty na internet (`--adres 127.0.0.1`), dopóki nie ma zabezpieczeń z etapu V2.

### Techniczne
- `sprawdz_serwer.py` buduje obie paczki, rozpakowuje je i sprawdza, czy serwer z nich startuje.
- Gra, protokół (24) i format mapy (6) bez zmian.

## [0.3.0.15] - 2026-12-24

### Zmieniono
- Okno serwera może działać z biblioteką CustomTkinter 6 (`customtkinter>=5.2,<7`). Wersja 5.2 nadal wystarcza, więc nie trzeba
  niczego instalować od nowa.
- Gra, protokół (24) i format mapy (6) bez zmian.

## [0.3.0.14] - 2026-12-24

### Dodano
- **Ślad po awarii silnika 3D albo sterownika karty graficznej.** Gdy taka awaria nagle zamknie grę, w `gra.log` zostaje
  miejsce programu, w którym to się stało. Wcześniej dziennik po prostu się urywał. Tak samo działa `serwer.log`.

### Zmieniono
- **Głosowanie nie wczytuje już wszystkich map.** Serwer bierze nazwy i tryby ze spisu map, a z dysku czyta tylko mapę, która
  wygrała. Gdy jej plik w tym czasie zniknie albo się zmieni, gra zostaje na obecnej mapie.
- **Suwaki czułości myszy i pola widzenia** zapisują ustawienia raz, przy zamknięciu menu albo gry, a nie przy każdym ruchu.

### Techniczne
- `common.write_file` i `write_json`: jeden bezpieczny zapis pliku dla ustawień, blokad, statystyk, `serwer.cfg` i map.
- `server.own_ips` zastąpione przez `siec.local_addresses`, krótkie nazwy trybów są w `common.MODE_SHORT`, usunięte
  nieużywane `GameMap.reachable`, opis formatu mapy w `mapa.py` mówi o wersji 6.
- Okno serwera z CustomTkinter 6 na Linuksie nie przewija się podwójnie.
- `sprawdz_serwer.py` sprawdza spis map, zapis plików i ślad po awarii.
- Zmieniły się gra i serwer. Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.13] - 2026-12-24

### Naprawiono
- **Nietypowo uszkodzony plik nie blokuje już startu.** Dotyczy ustawień z nieskończonością w polu widzenia oraz ustawień
  i map z tysiącami zagnieżdżonych nawiasów. Zepsuta mapa jest pomijana, a zamiast zepsutych ustawień gra bierze domyślne.
- **Uszkodzona lista blokad nie znika.** Serwer odkłada ją jako `zablokowane.json.zepsute` albo `zablokowane_ip.json.zepsute`
  i pisze o tym w dzienniku. Wcześniej następna blokada nadpisywała ją bez śladu.
- **Zalew pakietów w sieci nie zatrzymuje obrazu w grze.** Gra odbiera najwyżej 256 pakietów i przez najwyżej 5 ms naraz,
  a lista serwerów ma do 64 pozycji (do 8 z jednego adresu).

### Zmieniono
- Do budowania i uruchamiania ze źródeł potrzebny jest Python 3.12 (wymaga go Ursina 8.3). Sam serwer w konsoli działa także
  na 3.11.

### Techniczne
- `common.parse_json` i `read_json`: zepsuty JSON to zawsze `ValueError`. `siec.received`: wspólny odbiór pakietów z limitem.
- `sprawdz_serwer.py` sprawdza zepsute ustawienia, mapy i listy blokad oraz zalew ogłoszeń.
- Zmieniły się gra i serwer. Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.12] - 2026-12-24

### Naprawiono
- **Miś nie zostaje już poza grą**, gdy gra padnie w czasie zmiany mapy, a gracz szybko wróci. Wcześniej przejmował swojego
  dawnego misia, który w nieskończoność „czekał na mapę” i się nie odradzał.
- **Pojedynczy błąd nie zamyka gry.** Trafia do `gra.log`, a gra toczy się dalej. Dopiero seria 60 błędów w 10 sekund zamyka
  grę, z takim samym komunikatem jak dotąd.
- **Błąd jednego bota nie zatrzymuje gry pozostałym.** Zepsuty bot stoi, a reszta gra dalej.
- **Okno serwera odświeża się także po błędzie**, więc dalej działa samoczynne uruchamianie serwera po awarii.
  Błąd trafia do `serwer.log`.

### Techniczne
- `dziennik.ErrorSeries`: wspólne zapisywanie błędów, po których program działa dalej (z serii tylko 3 pełne ślady na 10 s).
- `sprawdz_serwer.py` sprawdza powrót po awarii w czasie zmiany mapy, zepsutego bota i błąd w oknie serwera.
- Zmieniły się gra i serwer. Protokół (24) i format mapy (6) bez zmian, więc nowa gra współpracuje z serwerem
  od 0.3.0.1 i odwrotnie.

## [0.3.0.11] - 2026-12-24

### Zmieniono
- Ekran startowy ma czarne tło, napis „StaryDooh” jest biały, a adres strony czerwony jak logo.

### Techniczne
- Zmieniła się tylko gra (klient). Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.10] - 2026-12-24

### Dodano
- **Ekran startowy z logo autora** i napisem „StaryDooh, https://starydooh.github.io”. Widać go od otwarcia okna do wejścia
  do gry, co najmniej 3 sekundy.

### Zmieniono
- Okno gry otwiera się od razu, a serwera w sieci gra szuka już pod ekranem startowym (wcześniej przez 2–3 sekundy
  nie było nic widać).

### Techniczne
- Nowe pliki `ekran_startowy.py` i `tekstury/logo.png`. Zmieniła się tylko gra (klient). Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.9] - 2026-12-24

### Dodano
- **Wybieranie map do losowania.** Na końcu ustawień w oknie serwera jest lista map z polami do zaznaczania, w `serwer.cfg`
  ustawienie `mapy_losowane` (puste = wszystkie), a w wierszu poleceń opcja `--mapy-losowane`. Głosowanie po rundzie losuje
  tylko z wybranych map, a w głosowaniu na tryb są tylko tryby, które ma choć jedna z nich.
- Okno serwera ostrzega, gdy żadna wybrana mapa nie ma któregoś trybu, i nie uruchamia serwera bez żadnej wybranej mapy.
- Gdy mapa, na której serwer zaczyna, nie jest wybrana do losowania, w głosowaniu po pierwszej rundzie nie ma „Nie zmieniaj”.

### Zmieniono
- **Ustawienia w oknie serwera się przewijają** (paskiem albo kółkiem myszy). Nagłówek i [Restart] są zawsze widoczne.
- Suwaki bomby znowu są jeden pod drugim, z pełnymi podpisami.
- Okno serwera można zmniejszyć do 480 punktów wysokości (było 700), a na niskim ekranie samo otwiera się niższe.
- Gdy po głosowaniu na tryb pasuje tylko jedna mapa, gracze widzą napis „Następna mapa: …”.

### Techniczne
- Zmienił się tylko serwer. Protokół (24) i format mapy (6) bez zmian.
- `sprawdz_serwer.py` sprawdza też mapy do losowania i przewijanie okna.

## [0.3.0.8] - 2026-12-23

### Dodano
- **Podkładanie bomby: ustawienie, po ilu sekundach od podłożenia wybucha bomba** (15–180 s, domyślnie 30). Suwak „Wybuch bomby”
  w oknie serwera, `wybuch` w `serwer.cfg` i opcja `--wybuch`.

### Zmieniono
- Okno serwera: suwak czasu botów bez ludzi stoi obok suwaka wybuchu i ma krótszy podpis „Boty bez ludzi”. Okno nie urosło.

### Techniczne
- Zmienił się tylko serwer. Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.7] - 2026-12-23

### Zmieniono
- Podkładanie bomby: bomba wybucha po 30 s od podłożenia (było 25).
- Okno serwera otwiera się na środku i u góry ekranu.

### Techniczne
- Zmienił się tylko serwer. Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.6] - 2026-12-23

### Zmieniono
- Podkładanie bomby: literki A i B nad ulami, odległości do uli i napis „BOMBA” większe o 15%.

### Techniczne
- Zmieniła się tylko gra (klient). Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.5] - 2026-12-23

### Dodano
- **Podkładanie bomby: ustawienie, po ilu sekundach od odpadnięcia ostatniego człowieka odpadają też wszystkie boty** (5–120 s,
  domyślnie 20). Suwak „Bez ludzi w rundzie boty odpadają po” w oknie serwera (widoczny tylko w tym trybie), `boty_same`
  w `serwer.cfg` i opcja `--boty-same`. Wygrywa drużyna, która miała w tej rundzie więcej fragów (remis = wygrywa obrona).
  Gdy bomba jest podłożona albo właśnie podkładana, gra czeka na wybuch albo rozbrojenie. Gracze widzą na liście zdarzeń, ile sekund boty jeszcze grają.

### Techniczne
- Protokół (24) i format mapy (6) bez zmian – wystarczy nowy serwer.

## [0.3.0.4] - 2026-12-23

### Zmieniono
- **Pompka mocniejsza z bliska: 12 HP za kulkę (było 10), razem do 120 HP.** Do 3 kratek miś z pełnym zdrowiem odpada od
  jednego strzału nawet wtedy, gdy jedna kulka chybi. Średnio za strzał z celownikiem na wysokości oczu: 3 kratki – 119 HP
  (było 99), 4 – 90 (było 74), 6 – 42 (było 33). Rozrzut, zasięg, przeładowanie i zapas strzałów bez zmian.

### Techniczne
- Protokół (24) i format mapy (6) bez zmian – obrażenia liczy serwer, więc wystarczy nowy serwer.

## [0.3.0.3] - 2026-12-23

### Zmieniono
- **Zapora Windows w instalatorze: dwa pola wyboru zamiast okna z pytaniem.** Na stronie zadań (instalacja dla wszystkich)
  są teraz pola „Zezwalaj na grę w sieciach prywatnych (domowych)” – zaznaczone – i „Zezwalaj na grę w sieciach
  publicznych” – odznaczone. Okno „Zezwolić na grę w sieci także wtedy, gdy Windows uzna sieć za PUBLICZNĄ?” zniknęło.
- Instalacja cicha (np. mkAktualizator z `/TASKS="desktopicon,firewall"`) niczego nie pyta i zezwala na grę w sieciach
  prywatnych, jak dotąd.
- Odznaczenie pola naprawdę zabiera zgodę: reguła „Miski LL” jest przy każdej instalacji dla wszystkich usuwana
  i zakładana od nowa według zaznaczonych pól (oba odznaczone = brak reguły).
- **Aktualizacja u kogoś, kto wcześniej odpowiedział „Tak”:** instalator sprawdza, czy obecna reguła obejmuje sieci
  publiczne. Jeśli tak, przy zwykłej instalacji pole „publiczne” jest już zaznaczone, a instalacja cicha tej zgody
  nie zabiera.
- Instrukcja: w „Gra nie znajduje serwera?” zamiast pytania jest pole „Zezwalaj na grę w sieciach publicznych”.

### Techniczne
- Zmienił się tylko instalator (`MiskiLL.iss`). Protokół (24) i format mapy (6) bez zmian.

## [0.3.0.2] - 2026-12-23

### Usunięto
- Tryb „Podkładanie bomby” i ule z czterech małych map: „Leśna polana”, „Miodowa wieża”, „Miodowe wzgórza” i „Miodowy most”.
  Bomba zostaje na siedmiu pozostałych mapach.

### Naprawiono
- Serwer w konsoli z opcją `--mode`, gdy zapamiętana mapa nie pasuje do trybu, bierze pierwszą pasującą mapę, zamiast się zamykać.

### Techniczne
- Protokół (24) i format mapy (6) bez zmian – wystarczy nowy serwer, gry 0.3.0.1 działają z nim dalej.

## [0.3.0.1] - 2026-12-23

### Usunięto
- **Tryb „Wyniszczenie”.** Zniknął z gry, serwera, głosowania i edytora map. Mapa, na której był zaznaczony, dalej się wczytuje,
  a ten jeden tryb jest pomijany. Serwer z `tryb elim` w `serwer.cfg` wypisze ostrzeżenie i uruchomi tryb flag.

### Zmieniono
- Litery A i B nad ulami oraz odległości do uli są o 35% mniejsze.

### Techniczne
- Protokół 24 – **grę i serwer trzeba zaktualizować razem**. Format mapy (6) bez zmian.

## [0.3.0.0] - 2026-12-23

### Dodano
- **Tryb „Wyniszczenie”.** Krótkie rundy bez odradzania: rundę wygrywa drużyna, w której został choć jeden miś. Gdy skończy się czas
  (2 minuty), liczy się, ile misiów zostało, a przy równej liczbie – ich zdrowie.
- **Tryb „Podkładanie bomby”.** Jedna drużyna podkłada bombę przy ulu A albo B, druga broni uli; po każdej rundzie zamiana ról.
  Podkładanie (3 s) i rozbrajanie (6 s) to trzymanie klawisza `E` przy ulu. Bomba wybucha po 25 s.
- Mecz w obu trybach wygrywa drużyna, która pierwsza wygra 5 rund (1–20: suwak w oknie serwera, `rundy` w `serwer.cfg`, `--rundy`).
  Przed każdą rundą jest odliczanie 5 s, a kto odpadnie, ogląda kolegów z drużyny (kliknięcie – następny miś).
- **Ule** na wszystkich 11 mapach. W edytorze map jest grupa „Ule” (A i B) i dwa nowe tryby do zaznaczenia. Edytor i serwer
  sprawdzają, czy mapa do bomby ma po jednym ulu A i B i czy obie drużyny mogą do nich dojść.
- Boty podkładają bombę, bronią uli, rozbrajają bombę i podnoszą zgubioną.
- Dźwięki tykania i rozbrojenia bomby, na ekranie znaczniki uli z odległością.

### Zmieniono
- **Okno serwera: najpierw tryb gry, potem mapa.** Lista map pokazuje tylko te, na których da się grać w wybrany tryb.
  Tak samo pyta serwer w konsoli.

### Naprawiono
- Boty czasem stawały w miejscu przy dziurze w podłodze piętra, zamiast zeskoczyć na dół.

### Techniczne
- Zasady wszystkich trybów są w nowym pliku `tryby.py`; `server.py` zajmuje się tylko tym, co wspólne.
- Protokół 23 i format mapy 6 (ule `1` i `2`) – **grę i serwer trzeba zaktualizować razem**. Stare mapy wczytują się dalej.
- `sprawdz_serwer.py` sprawdza przebieg rund, bombę, listy map według trybu i wybór w oknie serwera; `sprawdz_edytor.py` – ule.

## [0.2.3.0] - 2026-12-23

### Dodano
- **Balansowanie drużyn według skuteczności graczy.** Co 5–20 meczów (do wyboru), przed nową rundą, serwer dzieli graczy na
  dwie drużyny o podobnej sile i przenosi przy tym jak najmniej osób. Domyślnie wyłączone. Włącza je suwak
  „Według skuteczności” w oknie serwera, `wyrownywanie` w `serwer.cfg` albo opcja `--wyrownywanie N`.
- Skuteczność to fragi na minutę, fragi do zgonów i (w trybie flag) przechwycone flagi, w porównaniu ze średnią serwera.
  Kto zagrał mniej niż 3 mecze albo 5 minut, dostaje średnią.
- Serwer zapisuje wyniki ostatnich 20 meczów każdego nicku w pliku `statystyki.json` obok `serwer.cfg`, także przy
  wyłączonym balansowaniu.
- Przy włączonym balansowaniu gracz nie wybiera ani nie zmienia drużyny.

### Techniczne
- Nowy plik `statystyki.py` (wyniki, skuteczność, podział). `sprawdz_serwer.py` sprawdza zapis wyników i podział drużyn.
- Protokół (22) i format mapy (5) bez zmian – wystarczy nowy serwer, gry od 0.2.2.0 działają z nim dalej.

## [0.2.2.3] - 2026-12-23

### Zmieniono
- **Zamiast apteczek są małe beczułeczki z miodkiem.** Stoją na ziemi, nie unoszą się i nie obracają. Działają tak samo:
  60 HP, najwyżej do 100, a po 30 s w tym samym miejscu stoi nowa. Miejsca na mapach są te same.
- W edytorze map narzędzie nazywa się „Beczułka miodu” i wybiera je klawisz `M` (wcześniej `A`).

### Techniczne
- Model `make_honey_barrel` w `modele.py`; `turned_mesh` robi bryły toczone. Znak kratki (`+`) i nazwy stałych (`HEALTH_CHAR`,
  `HEALTH_PICKUP`) zostają.
- Protokół (22) i format mapy (5) bez zmian – gra 0.2.2.3 współpracuje z serwerem od 0.2.2.0.

## [0.2.2.2] - 2026-12-23

### Naprawiono
- **Okno serwera znów się uruchamia.** Od 0.2.1.7 serwer z oknem kończył się przy starcie błędem
  `module 'server' has no attribute 'FRAG_LIMIT_MAX'`. Serwer w konsoli działał.

### Techniczne
- `serwer_okno.py` bierze największe limity fragów prosto z `serwer_cfg.py`.
- Nowy `sprawdz_nazwy.py` sprawdza, czy pliki gry nie sięgają po nazwy, których w innych plikach już nie ma. Woła go też
  `Buduj_Instalator.bat`, więc z takim błędem instalator się nie zbuduje.
- `sprawdz_serwer.py` otwiera prawdziwe okno serwera, przełącza tryby, blokuje gracza, klika [Restart] i zamyka okno.
- Protokół (22) i format mapy (5) bez zmian – gra 0.2.2.0 i 0.2.2.1 współpracuje z serwerem 0.2.2.2.

## [0.2.2.1] - 2026-12-23

### Dodano
- **Apteczki na wszystkich 11 mapach dołączonych do gry**: po 4 na mapach 32×21, po 6 na „Miodowych polach” i „Smacznym
  popołudniu”, po 8 na mapach 64×64. Obie drużyny mają do nich tak samo daleko, a reszta układu map się nie zmieniła.

### Techniczne
- Mapy są zapisane w formacie 5. Protokół (22) bez zmian – gra 0.2.2.1 współpracuje z serwerem 0.2.2.0.

## [0.2.2.0] - 2026-12-23

### Dodano
- **Apteczki.** Biała walizeczka z zielonym krzyżem dodaje misiowi 60 HP, najwyżej do 100. Miś z pełnym zdrowiem jej
  nie zabiera, a po 30 s w tym samym miejscu leży nowa.
- **Apteczka w edytorze map**: w grupie „Bronie i apteczki” (kratka `+`, klawisz `A`), widać ją też w podglądzie 3D.
- **Boty szukają broni i apteczek**, gdy nie walczą: z samym psikaczem idą po najbliższą broń (także po zabitym misiu),
  a mając najwyżej 40 HP – po najbliższą apteczkę. W trybie flag biorą broń, która leży po drodze,
  a po apteczkę zbaczają tylko kawałek, żeby dalej zdobywać tyle samo flag.

### Techniczne
- **Protokół 22, format mapy 5** – grę i serwer trzeba zaktualizować razem. Stare mapy działają dalej bez zmian.
- Mapy dołączone do gry nie mają jeszcze apteczek.
- `HEALTH_PICKUP` i `HEALTH_CHAR` w `common.py`, `LOW_HP`, `KIT_DETOUR` i `GUN_DETOUR` w `ai.py`; `GameMap.walk_from` szuka najbliższych miejsc.
- `sprawdz_serwer.py` sprawdza apteczki i boty, a `sprawdz_edytor.py` także mapy z apteczkami.

## [0.2.1.7] - 2026-12-23

### Zmieniono
- **Linux: folder Dokumenty jest brany z ustawień systemu**, więc po polsku mapy gracza są w `~/Dokumenty/MiskiLL/mapy`,
  a nie w `~/Documents`.
- **Linux: ustawienia są w `~/.config/miski-ll`.** Stary folder ustawień i folder z mapami przenoszą się same przy pierwszym
  uruchomieniu gry albo serwera.

### Techniczne
- `mapa.documents_dir` czyta zmienną `XDG_DOCUMENTS_DIR`, potem plik `user-dirs.dirs`; bez nich zostaje `~/Documents`.
- `settings.moved_dir` przenosi folder tylko wtedy, gdy nowego jeszcze nie ma. Gdy są oba, starego nie rusza. Gdy przeniesienie
  się nie uda, program dalej używa starego.
- Jeśli serwer jest uruchamiany z `--cfg` i ścieżką do starego folderu, trzeba ją poprawić.
- `server.py`: usunięte dwa nieużywane importy.
- `sprawdz_serwer.py` sprawdza na Linuksie sześć przypadków folderów.
- Na Windows nic się nie zmienia. Protokół (21) i format mapy (4) bez zmian – gra i serwer współpracują z wersjami od 0.1.3.2.

## [0.2.1.6] - 2026-12-23

### Zmieniono
- **Mapy z dużą liczbą broni mniej obciążają komputer gracza.** Gra pokazuje i obraca tylko broń do 25 kratek od gracza,
  a w lunecie snajpy do 75 kratek.

### Naprawiono
- Kółko pod bronią leżącą na betonie nie jest już poszarpane.

### Techniczne
- `Game.update_pickups` co 0,2 s wybiera broń w zasięgu (`PICKUP_RANGE`), a potem obraca tylko ją, wprost przez Pandę.
- Pomiar na mapie „Dwie wieże” (86 broni, bez karty graficznej): rysowanych broni 43–49 zamiast 84–86, obliczenia dla broni
  0,2 ms zamiast 1,0–1,2 ms na klatkę, cała klatka krótsza o 14–30%. Na „Leśnej polanie” (12 broni) bez zauważalnej różnicy.
- Zmiana jest tylko w grze. Protokół (21) i format mapy (4) bez zmian – gra 0.2.1.6 współpracuje z serwerem od 0.1.3.2.

## [0.2.1.5] - 2026-12-23

### Naprawiono
- **Stan gry zawsze mieści się w jednym kawałku sieci** przy 16 misiach: najwyżej 1200 bajtów. Wcześniej w dużym tłoku miał
  do 1,7 KB i był dzielony, a dzielony pakiet łatwiej ginie, zwłaszcza przez Wi-Fi i internet.

### Techniczne
- Pomiar: w największych stanach najwięcej miejsca (ok. 40%) zajmuje lista broni leżącej po zabitych misiach, a strzały tylko ok. 10%.
- Gdy stan przekracza `STATE_LIMIT` (1200 bajtów), `GameServer.fit_state` wybiera, co wysłać od razu. Pozycje misiów, flagi i wynik drużyn
  są zawsze. Nicki, wyniki misiów, amunicja, zdarzenia, broń na ziemi i powtórki strzałów mogą poczekać na następny stan.
- `Resend` pamięta, ile kopii rzadko zmieniającej się części zostało do wysłania, więc odłożona część nie przepada.
- Gdy broni na ziemi jest tak dużo, że sama lista się nie mieści, gra dostaje najnowsze sztuki.
- Stany, które mieszczą się w granicy, są takie same jak w 0.2.1.4.
- `sprawdz_serwer.py` sprawdza wielkość stanu w dużym tłoku.
- Zmiana jest w serwerze. Protokół (21) i format mapy (4) bez zmian – gra od 0.1.3.2 współpracuje z serwerem 0.2.1.5.

## [0.2.1.4] - 2026-12-22

### Dodano
- Skrót **„Zgłoś problem z grą”** w menu Start (grupa Miśki LL). Otwiera stronę zgłoszeń gry na GitHubie.

### Naprawiono
- **Głosowanie i zmiana mapy nie zatrzymują już serwera.** Wcześniej przy pierwszym głosowaniu i przy zmianie na dużą mapę
  gra stawała na 0,1–0,3 sekundy. Teraz przerwa między krokami gry jest prawie taka jak zwykle.

### Techniczne
- Mapy do głosowania wczytują się w osobnym wątku zaraz po starcie serwera i jeszcze raz po każdej rundzie (`Background`,
  `GameServer.load_maps`). Gdy nie są gotowe, głosowanie czeka na nie najwyżej 10 sekund.
- Zwycięska mapa jest przygotowywana w osobnym wątku (`prepare_map`), a serwer przełącza się na nią, gdy jest gotowa.
  Gdy przygotowanie się nie uda, gra toczy się dalej na starej mapie.
- Lista podłóg dla botów jest liczona raz na mapę (`GameMap.roam_places`), a nie osobno przez każdego bota.
- W jednym ticku najwyżej 2 boty liczą drogę do nowego celu wędrówki (`BOT_PLANS`).
- `sprawdz_serwer.py` sprawdza głosowanie i zmianę mapy, także z błędem w tle; trwa teraz ok. 30 sekund.
- Zmiana jest w serwerze i w instalatorze. Protokół (21) i format mapy (4) bez zmian – gra od 0.1.3.2 współpracuje
  z serwerem 0.2.1.4.

## [0.2.1.3] - 2026-12-22

### Naprawiono
- **Serwer na komputerze bez ekranu** (np. Linux przez SSH albo VPS) sam przechodzi do konsoli i pisze dlaczego.
  Wcześniej, gdy był zainstalowany `customtkinter`, kończył się błędem. Opcja `--konsola` nie jest już tam potrzebna.

### Techniczne
- `server.has_screen` sprawdza na Linuksie `DISPLAY` i `WAYLAND_DISPLAY`. Gdy ekran jest podany, ale okna nie da się otworzyć
  (`TclError`), `serwer_okno.run` zwraca opis błędu, a serwer rusza w konsoli.
- `sprawdz_serwer.py` sprawdza na Linuksie oba przypadki (drugi tylko, gdy jest zainstalowany `customtkinter`).
- Zmiana jest w serwerze. Protokół (21) i format mapy (4) bez zmian – gra od 0.1.3.2 współpracuje z serwerem 0.2.1.3.

## [0.2.1.2] - 2026-12-22

### Naprawiono
- **Zamknięcie serwera w konsoli zawiadamia graczy.** Po Ctrl+C, zamknięciu okna konsoli albo zatrzymaniu przez system
  gry od razu dowiadują się o tym i łączą się same, gdy serwer wróci. Wcześniej gracze dopiero po chwili widzieli
  „Brak odpowiedzi serwera”.
- Serwer w konsoli zatrzymany przez Ctrl+C nie kończy się już błędem Pythona (zdarzało się np. w Pythonie 3.11).

### Techniczne
- `server.catch_stop_signals`: SIGINT, SIGTERM, SIGHUP i SIGBREAK kończą pętlę serwera, a `main()` zawsze woła `game.close()`.
  Zamknięcie okna konsoli, wylogowanie i wyłączenie Windows obsługuje `console_closing` (`SetConsoleCtrlHandler`).
- Serwer zatrzymany przez system (SIGTERM) kończy się kodem 0.
- `sprawdz_serwer.py` uruchamia prawdziwy serwer w konsoli i zatrzymuje go na każdy z tych sposobów; trwa teraz ok. 25 sekund.
- Zmiana jest w serwerze (tryb `--konsola`). Protokół (21) i format mapy (4) bez zmian – gra od 0.1.3.2 współpracuje
  z serwerem 0.2.1.2.

## [0.2.1.1] - 2026-12-22

### Naprawiono
- **Zalew pakietów nie zatrzymuje już gry.** Program, który bez przerwy wysyłał pakiety do serwera, zatrzymywał grę
  wszystkim. Teraz serwer dalej liczy 30 ticków na sekundę, a nadmiar pomija i wpisuje do dziennika, skąd przychodzi.

### Techniczne
- `GameServer.step`: najwyżej 256 pakietów albo 5 ms na jeden obrót pętli, potem zawsze pora na tick (`STEP_PACKETS`, `STEP_TIME`).
- `GameServer.accept_packet`: najwyżej 120 pakietów na sekundę od gracza (gra wysyła ok. 30), a osobno 120 od wszystkich obcych
  z jednego adresu IP. Nadmiar jest odrzucany przed rozpakowaniem.
- Pakiety spakowane (zlib) serwer przyjmuje tylko od graczy, którzy są w grze, i rozpakowuje najwyżej 8 KB (było 256 KB od każdego).
- `sprawdz_serwer.py` sprawdza też limity i trzy rodzaje zalewu; trwa teraz ok. 20 sekund.
- Zmiana jest w serwerze – potrzebny jest serwer 0.2.1.1. Protokół (21) i format mapy (4) bez zmian – gra
  od 0.1.3.2 współpracuje z serwerem 0.2.1.1.

## [0.2.1.0] - 2026-12-22

### Naprawiono
- **Zepsute pakiety nie zerują już rundy.** Seria celowo zepsutych pakietów, nawet od kogoś spoza gry, wywoływała błędy
  w serwerze, a po 20 błędach w 10 sekund runda zaczynała się od nowa. Teraz przepada tylko zepsuty pakiet,
  a wynik i gra toczą się dalej.
- **Zepsute ogłoszenie serwera w sieci nie zamyka już gry**, gdy gra szuka serwerów.
- Napis po podniesieniu polewaczki i `Instrukcja.txt` podają właściwą długość serii: 17 kulek (było napisane 20).
  Sama broń się nie zmienia.

### Dodano
- **`sprawdz_serwer.py`** (narzędzie autora): wysyła do serwera znane złe pakiety i 20 000 losowych, a potem sprawdza, czy
  wynik rundy został i gra toczy się dalej. Trwa kilka sekund: `python sprawdz_serwer.py`.

### Techniczne
- `common.decode` łapie `RecursionError`, `server.apply_input` łapie `OverflowError`, a `GameServer.step` obsługuje każdy pakiet
  w osobnym `try` (`packet_error`): taki błąd nie liczy się do `CRASH_LIMIT`, a do dziennika trafia najwyżej raz na 10 s.
- Protokół (21) i format mapy (4) bez zmian – gra i serwer od 0.1.3.2 współpracują z 0.2.1.0. Poprawka rundy jest w serwerze,
  poprawka szukania serwerów w grze, więc najlepiej zaktualizować oba programy.

## [0.1.3.9] - 2026-12-22

### Zmieniono
- **Boty nie biegną już gęsiego.** Najbardziej było to widać w trybie flag: cała drużyna biegła tą samą drogą,
  miś za misiem. Teraz każdy bot skręca w innym miejscu, biegnie własnym torem i trochę inną szybkością,
  a do dalekiej flagi (i z flagą do domu) wybiera drogę, którą biegnie najmniej kolegów – czasem okrężną.
- Bot, który mimo to znajdzie się tuż za kolegą, zbacza na bok i biegnie obok niego. W wąskich przejściach
  i na schodach, gdzie nie ma miejsca, misie dalej mogą biec jeden za drugim.

### Techniczne
- `GameMap.route_points` (14 miejsc na mapie z gotowymi mapami odległości, liczone raz przy starcie i zmianie mapy),
  `find_path(..., taste=)`, a w `ai.py`: `choose_route`, `sidestep`, `new_habits`. Obciążenie serwera bez zmian.
- Zmiana jest w serwerze – potrzebny jest serwer 0.1.3.9. Protokół (21) i format mapy (4) bez zmian – gra
  od 0.1.3.2 współpracuje z serwerem 0.1.3.9.

## [0.1.3.8] - 2026-12-22

### Zmieniono
- **Szturmak (3): 12 HP za kulkę** (było 7). Miś odpada po 9 trafieniach (było 15), czyli po całej celnej serii.
- **Polewaczka (4): 10 HP za kulkę** (było 5). Miś odpada po 10 trafieniach (było 20).

### Techniczne
- Obrażenia liczy serwer – potrzebny jest serwer 0.1.3.8. Protokół (21) i format mapy (4) bez zmian – gra
  od 0.1.3.2 współpracuje z serwerem 0.1.3.8.

## [0.1.3.7] - 2026-12-22

### Zmieniono
- **Mapy „Biegajnik” i „Miodowe pola” poprawione przez autora gry:** dużo więcej miejsc, w których odradzają się misie.
  Na „Biegajniku” każda drużyna ma ich teraz 15 (było 1), a na „Miodowych polach” 6 (było 3).

### Techniczne
- Protokół (21) i format mapy (4) bez zmian – gra i serwer od 0.1.3.2 współpracują z 0.1.3.7.

## [0.1.3.6] - 2026-12-22

### Dodano
- **Dwie nowe mapy** od autora gry: „Domki” i „Dwie wieże” (obie 64×64, parter i piętra 1 i 2).
  Na obu da się grać we wszystkich trybach.

### Techniczne
- Protokół (21) i format mapy (4) bez zmian – gra i serwer od 0.1.3.2 współpracują z 0.1.3.6.

## [0.1.3.5] - 2026-12-22

### Naprawiono
- **Rozłączanie z serwerem na dużych mapach** (np. 64×64 z betonem prawie na całym parterze i dwoma piętrami).
  Gra budowała taki świat ponad 5 sekund, w tym czasie nie odzywała się do serwera i serwer uznawał,
  że gracz stracił połączenie. Teraz ta sama mapa wczytuje się w ułamku sekundy, a wygląd map się nie zmienił.

### Techniczne
- `modele.blocks_mesh`: ściany, podłogi i podwyższenia jako gotowa siatka bez niewidocznych ścianek, zamiast osobnego
  obiektu na każdą kratkę i `combine()` (czas rósł z kwadratem liczby kratek).
- Protokół (21) i format mapy (4) bez zmian. Poprawka jest w grze, nie w serwerze – zaktualizować trzeba ją
  na komputerach graczy; serwer od 0.1.3.2 współpracuje z 0.1.3.5.

## [0.1.3.4] - 2026-12-22

### Dodano
- **Edytor map: powiększanie rysowanej mapy** – kółkiem myszy (w miejscu kursora), przyciskami „−” i „+” nad mapą
  albo klawiszami `-` i `+`. Przycisk „Cała mapa” wraca do widoku całości. Na dużych mapach (64×64) kratki nie są już za małe.
- **Przesuwanie powiększonej mapy:** środkowy przycisk myszy, spacja z lewym przyciskiem, strzałki albo paski przewijania.

### Zmieniono
- Środkowy przycisk myszy w edytorze już nie rysuje – przesuwa widok.

### Techniczne
- Protokół (21) i format mapy (4) bez zmian – gra i serwer od 0.1.3.2 współpracują z 0.1.3.4.

## [0.1.3.3] - 2026-12-22

### Naprawiono
- **Edytor map: „Podłoga” rysuje od razu wybranym rodzajem** (trawa, beton, deski), także na pustych kratkach piętra.
  Wcześniej nowa podłoga na piętrze była zawsze z desek i trzeba było ją potem przemalować na beton.
  Kolejność klikania („Podłoga” i „Beton”) nie ma znaczenia, a kolor przy „Podłodze” pokazuje wybrany rodzaj.
- Start, flaga albo broń postawiona na pustej kratce piętra też dostaje podłogę wybranego rodzaju.

### Dodano
- **Przycisk „Zmień tylko rodzaj”** w edytorze: przemalowuje gotową podłogę, a starty, flagi, bronie i ściany zostawia.

### Techniczne
- Protokół (21) i format mapy (4) bez zmian – gra i serwer 0.1.3.2 współpracują z 0.1.3.3.

## [0.1.3.2] - 2026-12-22

### Zmieniono
- **Edytor map: każdy tryb gry włącza się i wyłącza osobno**, także „Każdy na każdego”. Zaznaczenie „Przechwytywania flagi”
  nie zaznacza już samo „Walki drużynowej”. W pliku mapy są dokładnie te tryby, które wybrał autor.
- **Serwer i głosowanie trzymają się wyboru autora:** mapa bez „Każdy na każdego” nie pojawi się w tym trybie.
  Gdy mapa nie pasuje do wybranego trybu, serwer pisze, do jakich trybów jest przeznaczona.

### Dodano
- **Przypomnienie w edytorze:** dopóki nie zaznaczysz przynajmniej jednego trybu, nad mapą widać napis „Zaznacz tryb gry!”,
  a „Sprawdzenie mapy” pokazuje błąd. Nowa mapa zaczyna bez zaznaczonych trybów. Zapisać można także mapę bez trybu
  (np. niedokończoną), ale nie da się na niej grać.

### Techniczne
- **Format mapy 4** (`"version": 4`): `modes` to dokładna lista trybów. Mapy ze starszych wersji działają jak dotąd:
  zawsze „każdy na każdego”, a mapy z flagami także walka drużynowa. Edytor zapisuje każdą mapę już w nowym formacie;
  starsze wersje gry jej nie wczytają.
- **Protokół 21** – gra i serwer muszą być w wersji 0.1.3.2.

## [0.1.3.1] - 2026-12-22

### Zmieniono
- **Edytor map tworzy mapy od 8×8 do 64×64 kratek** (było od 4×4). Gdy wpiszesz inny rozmiar, edytor ustawi najbliższy
  dozwolony i to napisze. Stare, mniejsze mapy dalej działają w grze; edytor je wczyta, ale przed zapisem poprosi o powiększenie.
- **README opisuje obecną grę:** trzy tryby, sześć broni (tabela z klawiszami, obrażeniami i pociskami), amunicja,
  bronie botów i format map z bronią. Zniknęły numer wersji z tytułu i dopiski „od wersji…” – historia zmian jest tylko tutaj.
- **Nowe zrzuty ekranu** gry, menu ustawień i edytora map; wszystkie trzy są teraz w README.

### Naprawiono
- `Instrukcja.txt` znowu ma końce linii Windows (CRLF).

### Techniczne
- Protokół bez zmian (20) – gra i serwer 0.1.3.0 współpracują z 0.1.3.1.

## [0.1.3.0] - 2026-12-22

### Dodano
- **Nowy tryb gry: „Walka drużynowa” (`tdm`).** Misie brunatne kontra polarne, bez flag. Każde zestrzelenie misia
  z drugiej drużyny to punkt całej drużyny; wygrywa drużyna, która pierwsza zdobędzie 30 punktów. Trafiony miś wraca
  po 6 s, swoich nie da się zranić.
  - Drużyny działają jak w trybie flag: autobalans albo wybór przez graczy, różnica najwyżej 1 miś, żadna drużyna
    nie jest pusta. Gdy po głosowaniu tryb zmienia się z flag na walkę drużynową (albo odwrotnie), drużyny zostają.
  - Tryb jest w oknie serwera („Drużynowa”), w `serwer.cfg` (`tryb "tdm"`), w opcji `--mode tdm` i w głosowaniu po rundzie.
  - Limit punktów (1–100) ustawia suwak w oknie serwera, `fragi_druzyn` w `serwer.cfg` albo opcja `--fragi-druzyn`.
- **Na każdej mapie z flagami da się grać w walkę drużynową** – flagi i podesty baz są wtedy ukryte. Dotyczy to też
  własnych map zapisanych w starszym edytorze: nie trzeba ich zapisywać od nowa.
- **Edytor map: oznaczenie „Walka drużynowa”.** Zaznaczenie „Przechwytywania flagi” samo zaznacza też walkę drużynową.
  Mapa tylko z „Walką drużynową” nie potrzebuje flag (wystarczą starty obu drużyn) i nie nadaje się do trybu flag.
  Gdy na takiej mapie zostały flagi, edytor podpowiada, że w grze nie będzie ich widać.

### Zmieniono
- Wszystkie 9 map dołączonych do gry ma oznaczenie „Walka drużynowa”.

### Techniczne
- **Protokół 20** – gra i serwer muszą być w wersji 0.1.3.0.
- Format mapy bez zmian (3). Nowe oznaczenie zmienia skróty map z flagami, więc spis skrótów (`skroty_map.json`) liczy się raz od nowa.

## [0.1.2.2] - 2026-12-22

### Zmieniono
- **Po rundzie najpierw głosuje się na tryb gry, a potem na mapę.** Każde głosowanie trwa do 10 s (było 5 s)
  albo krócej, gdy zagłosują wszyscy.
- **Głosowanie na mapę: 6 pozycji – „Nie zmieniaj” (obecna mapa) i 5 losowych innych map** (było „Mapa zostaje”
  i 6 map). Mapy losują się od nowa w każdej rundzie i są tylko takie, na których da się grać w wybranym trybie.
  - Gdy obecna mapa nie pasuje do wybranego trybu, „Nie zmieniaj” nie ma, a losowych map jest 6.
  - Gdy pasujących map jest mniej, widać wszystkie; gdy nie ma z czego wybierać, głosowania na mapę nie ma.
- Gdy nikt nie zagłosuje: tryb zostaje i mapa zostaje (napisy „Nikt nie zagłosował – …”). Remis dalej jest losowany.

### Techniczne
- Protokół bez zmian (19) – starsza gra połączy się z serwerem 0.1.2.2 i zagłosuje.

## [0.1.2.1] - 2026-12-22

### Zmieniono
- Dwa nowe imiona botów: **Paczaj** i **Mruk**. Imion jest teraz 16, więc 15. i 16. bot nie nazywają się już
  „Miś” (albo „Bot-”) z numerem.

### Techniczne
- Protokół bez zmian (19) – gra 0.1.1.0 i 0.1.2.0 połączy się z serwerem 0.1.2.1.

## [0.1.2.0] - 2026-12-22

### Dodano
- **Plik ustawień serwera `serwer.cfg`.** Zwykły tekst w stylu dawnych strzelanek (`boty "6"`, komentarze po `//`),
  z polskim opisem każdego ustawienia. Są w nim wszystkie ustawienia serwera: port, mapa, tryb, limit flag i fragów,
  przydział do drużyn, boty, ich poziom i przedrostek oraz czas bezczynności (port i bezczynność dało się dotąd
  zmienić tylko opcjami przy uruchamianiu).
  - Serwer czyta plik przy starcie, a okno serwera także przy [Restart].
  - Okno zapisuje w pliku tylko to, co w nim zmieniono; komentarze i ręczne zmiany zostają.
  - Pomyłka w pliku nie zatrzymuje serwera – ostrzeżenie z numerem linii jest w dzienniku.
- Przycisk **serwer.cfg** w oknie serwera otwiera plik w Notatniku.
- Opcja `--cfg PLIK`: inny plik ustawień (np. na serwerze z Linuksem albo dla drugiego serwera na innym porcie).
  W konsoli serwer startuje wtedy bez pytań.

### Zmieniono
- W oknie serwera napis „Drużyny (tryb flag)” to teraz „Przydział do drużyn:”.
- `serwer.cfg` zastępuje `serwer.json`. Dotychczasowe ustawienia przechodzą same przy pierwszym starcie, a stary plik
  dostaje nazwę `serwer-stary.json`.
- Opcje przy uruchamianiu (np. `--boty 3`) działają tylko na to uruchomienie i nie zmieniają zapisanych ustawień.

### Techniczne
- Nowy plik `serwer_cfg.py`. Protokół bez zmian (19) – gra 0.1.1.0 połączy się z serwerem 0.1.2.0.

## [0.1.1.0] - 2026-12-22

Koniec wersji testowej: z gry, okna serwera i edytora znika napis „WERSJA TESTOWA”. Balans broni i pełny ekran
z wyborem rozdzielczości autor uznał za gotowe.

### Dodano
- **Wybór drużyny (tryb flag, plan 5).** W oknie serwera nowy przełącznik „Drużyny (tryb flag)”:
  - „Autobalans” (ustawienie początkowe) – drużyny dobiera serwer, bez pytania graczy;
  - „Wybierają gracze” – po wejściu na serwer gra pokazuje okienko „Wybierz drużynę”: Brunatne, Polarne albo
    Losowo (mysz albo klawisze 1, 2, 3). Bez wyboru przez 20 s drużynę daje serwer.
  W konsoli: opcja `--druzyny auto|wybor`, w `serwer.json` pole `"druzyny"`.
- **Zmiana drużyny w trakcie gry** – w menu Esc, gdy serwer pozwala wybierać. Miś wraca po 6 s w bazie nowej
  drużyny; nie liczy się to jako zgon, a niesiona flaga zostaje na ziemi.
- Gdy po głosowaniu tryb zmienia się na flagi, gra pyta o drużynę wszystkich graczy.

### Poprawiono
- **Zawsze są przeciwnicy (problem 29).** Ludzie w jednej drużynie, a druga pusta – już się nie zdarza:
  - Autobalans rozdziela ludzi po równo (różnica najwyżej 1), a boty dopełniają drużyny.
  - Przy wyborze przez graczy całe drużyny (ludzie i boty) różnią się najwyżej o 1 misia. Koledzy mogą grać razem
    przeciw botom, ale drużyna, w której byłoby za dużo misiów, jest szara i nie da się jej wybrać.
  - Gdy ktoś wyjdzie i drużyny są nierówne, jeden gracz przechodzi do drugiej przy najbliższym odrodzeniu,
    najpóźniej po 10 s, a gdy druga drużyna jest pusta – od razu. Widzi napis „Wyrównanie drużyn – grasz teraz…”.
  - Samotny człowiek w trybie flag ma zawsze przeciwnika, jeśli serwer ma choć jedno miejsce na bota.
- Okno serwera nie da się zmniejszyć tak, żeby zniknął przycisk [Restart].

### Techniczne
- Protokół 19: wiadomość `"teams"` od serwera (co 0,5 s, tylko gdy wolno wybierać) i `"team"` od gry.
  **Potrzebna nowa gra i nowy serwer na wszystkich komputerach.**

## [0.1.0.10] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Nowa rozdzielczość widoczna od razu (test autora 0.1.0.9).** Dziennik pokazał, że obraz 3D zmieniał się już
  w chwili wyboru, ale prawie cały ekran zasłaniało ciemne tło menu. Teraz po kliknięciu „Rozdzielczość” menu
  znika, a na dole ekranu zostaje pasek: „Obraz 3D: WxH. Czy jest dobry?” z przyciskami „Tak, zostaw”,
  „Następna rozdzielczość” i „Nie, przywróć” oraz odliczaniem 10 s. Po decyzji menu wraca.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.9] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Zmiana rozdzielczości w trakcie gry – druga próba (test autora 0.1.0.8: obraz dalej zmieniał się dopiero po
  ponownym starcie).** Przy samej zmianie rozdzielczości na pełnym ekranie gra nie rusza już okna (na Windowsie
  każda zmiana ustawień okna mogła zgubić nowy obraz 3D), a nowy obraz buduje chwilę później. W `gra.log` nowe
  wiersze `EKRAN: bufor obrazu 3D …` pokazują, w jakiej rozdzielczości naprawdę rysuje się obraz.
- Czas na potwierdzenie nowej rozdzielczości: 10 s (było 15 s, życzenie autora).
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.8] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Zmiana rozdzielczości widoczna od razu (test autora 0.1.0.7).** Na Windowsie nowa rozdzielczość obrazu 3D
  działała dopiero po ponownym uruchomieniu gry – gra tylko zmieniała rozmiar starego obrazu. Teraz przy każdej
  zmianie buduje go od nowa.
- Napis z odliczaniem próby rozdzielczości (przy zamkniętym menu) niżej, żeby nie zasłaniał zdarzeń z prawej.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.7] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Na początek mniejsza rozdzielczość (życzenie autora).** Ustawienie początkowe i fabryczne to obraz 3D 1280x720
  (na monitorze nie większym niż 1280x720 – rozdzielczość monitora). W menu ma dopisek „(fabryczna)”. Brak
  potwierdzenia nowej rozdzielczości wraca do niej. Ustawienia już zapisane na komputerach się nie zmieniają.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.6] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Pełny ekran nigdy nie zmienia trybu monitora (problem 17, decyzja autora).** Pełny ekran to zawsze okno bez
  ramek na cały monitor. Mniejsza „Rozdzielczość” z menu dotyczy tylko obrazu 3D: gra rysuje scenę w mniejszym
  obrazie, a karta graficzna rozciąga go na cały ekran (napisy, menu i celownik zostają ostre). Bez okna w rogu,
  bez migania, szybkie Alt+Tab. W teście 960x540 na ekranie 1920x1080 dało 2 razy więcej klatek.
- **Nowa rozdzielczość na próbę.** Po zmianie rozdzielczości w menu gra pyta „Czy obraz jest dobry?” i odlicza 15 s.
  „Tak, zostaw” zapisuje ją w ustawieniach tego komputera; „Nie, przywróć” albo brak odpowiedzi przywraca ustawienie
  fabryczne (rozdzielczość monitora). Przy zamkniętym menu odliczanie widać u góry ekranu.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.5] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Pełny ekran zawsze na cały monitor (problem 17, po teście autora 0.1.0.4).** Silnik gry potrafił zgłosić, że
  przełączył monitor na wybraną rozdzielczość, choć Windows dalej pokazywał starą – i okno zostawało w lewym górnym
  rogu. Teraz gra pyta Windows o prawdziwy rozmiar ekranu; jeśli obraz go nie wypełnia, od razu przechodzi na okno
  bez ramek na cały monitor (bez zmiany trybu monitora i bez migania).
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.4] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Pełny ekran bez migania (problem 17, po teście autora 0.1.0.3).** Gdy Windows nie zmienił trybu monitora na
  wybraną rozdzielczość, ale obraz i tak wypełniał cały ekran, gra niepotrzebnie przełączała ekran jeszcze 2 razy.
  Teraz poprawia tylko obraz, który nie wypełnia monitora (okno w rogu) – raz, a potem zostaje okno bez ramek na
  cały monitor. Start jak dawniej: od razu okno na cały monitor, zmiana trybu monitora chwilę później.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.3] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Pełny ekran w wybranej rozdzielczości – druga poprawka (problem 17, po teście autora).** W 0.1.0.2 kroki
  przełączania (okno → pełny ekran → sprawdzenie) potrafiły wykonać się naraz i w złej kolejności, bo pierwsze klatki
  i wczytywanie mapy trwają długo. Teraz idą po kolei według zegara i liczby narysowanych klatek, a pełny ekran
  włącza się dokładnie tak jak przy F11 (przez okno bez ramek na cały monitor). Wynik sprawdzenia jest w `gra.log`.
- **Strzałka myszy na środku ekranu obok celownika** po przełączeniu pełnego ekranu: zmiana okna przywracała
  widoczny kursor. Teraz kursor zostaje ukryty (w menu – widoczny).
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.2] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Pełny ekran w wybranej rozdzielczości (problem 17).** Na niektórych komputerach okno gry stawało w lewym
  górnym rogu (np. 1600x900), a ekran zostawał w 1920x1080 – z marginesem na dole i z prawej; pomagało dopiero F11
  dwa razy. Dziennik od autora pokazał, że to nie powiększenie ekranu (DPI), tylko kolejność przy starcie: gra
  otwierała okno na cały monitor i od razu prosiła o zmianę trybu, a Windows nie zawsze to przyjmował. Teraz gra
  otwiera zwykłe okno i włącza pełny ekran chwilę później (tak jak F11), a po 1,5 s sprawdza, czy się udało – jeśli
  nie, sama ponawia (najwyżej 2 razy, wpis w `gra.log`). Sprawdzenie działa też po F11 i zmianie rozdzielczości.

### Zmieniono
- `README.md` w wersji od autora; z dokumentów usunięte wzmianki o dawnej nazwie gry.
- Protokół bez zmian (18) – wystarczy nowa gra.

## [0.1.0.1] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Stan gry o połowę mniejszy (problem 28).** Przy 16 misiach paczka ze stanem gry miała średnio ~1300 B,
  a co 5.–7. była większa niż jeden pakiet sieci i system dzielił ją na 2 kawałki (zgubiony kawałek = zgubiony
  stan, częste na Wi-Fi). Teraz średnio ~600 B, najwięcej ~1000 B – nic nie jest dzielone. 8 misiów: ~810 → ~430 B.
  - strzał jest w 3 kolejnych stanach (było 9) i zapisany krócej (lista zamiast pól z nazwami),
  - napisy o zdarzeniach idą tylko po zmianie i co 0,5 s,
  - nick, wynik, bronie i amunicja misiów – tylko po zmianie i co 0,5 s (pozycja, HP, broń w łapie – jak dotąd
    w każdym stanie).
- Gra rysuje też strzały ze stanów, które przyszły w tej samej klatce co nowszy (po chwilowym zacięciu).
- **Protokół 18 – potrzebna nowa gra i nowy serwer** (starsze się nie połączą).

### Sprawdzone
- Gra z 30% zgubionych stanów i zmienioną kolejnością: nick, wynik i bronie innych misiów najwyżej ~0,5 s
  nieaktualne; nienarysowanych strzałów ~3,6% (tylko obraz kulki – trafienia liczy serwer); bez gubienia – 0.

## [0.1.0.0] - 2026-12-21 – WERSJA TESTOWA

Nowy numer 0.1.0.0 (zamiast 0.0.6.43) – decyzja autora: duża zmiana, podsumowanie prac nad wersją 0.0.6
(nowe bronie, wydajność, sieć) i odporność serwera.

### Poprawiono
- **Serwer nie zatrzymuje się po błędzie sieci (problem 27).** Dotąd jeden błąd zgłoszony przez Windows przy
  odbiorze lub wysyłce pakietu – np. przy chwilowo wyłączonej karcie Wi-Fi, uśpieniu, zmianie sieci albo obcym,
  zbyt dużym pakiecie – kończył pracę serwera na dobre: okno dalej pisało „Działa”, a gracze tracili połączenie.
  Teraz pakiet po prostu przepada (jak każdy zgubiony), wpis trafia do dziennika (najwyżej co 10 s), a gra trwa.
- **Serwer przeżywa nieprzewidziany błąd w grze:** pełny opis błędu trafia do `serwer.log`, serwer gra dalej;
  przy serii błędów (20 w ciągu 10 s) sam zaczyna rundę od nowa.
- **Okno serwera pilnuje serwera:** gdyby mimo to serwer się zatrzymał, okno to pokazuje i samo uruchamia go
  ponownie na tej samej mapie (gracze łączą się sami). Po 3 takich restartach w ciągu 5 minut przestaje
  i prosi o [Restart], wskazując `serwer.log`.
- Windows: gniazda gry i serwera nie zgłaszają już błędami komunikatów sieci „port nieosiągalny” i „czas
  życia pakietu minął”. Gra już wcześniej łapała te błędy; `bot.py` (narzędzie testowe) – teraz też.
- Protokół bez zmian (17) – nowa gra łączy się ze starym serwerem i odwrotnie, ale poprawka działa
  w nowym serwerze.

## [0.0.6.42] - 2026-12-21 – WERSJA TESTOWA

### Dodano
- **Dane o ekranie w dzienniku (problem 17 – pełny ekran nie mieści się na monitorze):** przy starcie i po każdej
  zmianie pełnego ekranu lub rozdzielczości gra zapisuje do `%APPDATA%\MiskiLL\gra.log` wiersz `EKRAN […]`:
  czy Windows przyjął świadomość DPI (i co odpowiedział), DPI systemu i okna, monitory wg gry, rozmiar ekranu
  widziany przez grę, rozmiar i pozycję okna oraz monitor, na którym okno leży. Gra działa tak samo – to tylko
  zapis, potrzebny do znalezienia przyczyny na komputerze z problemem.
- Gra i protokół bez zmian (17).

## [0.0.6.41] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Gra bez okna konsoli:** `MiskiLL.exe` nie otwiera już czarnego okna obok gry (dzieciom wyglądało jak błąd).
  Komunikaty i błędy zapisują się w dzienniku `%APPDATA%\MiskiLL\gra.log`; serwer – w `serwer.log`.
  Uruchomione ze źródeł piszą i do konsoli, i do pliku. Gdy gra .exe zakończy się błędem, okienko pokazuje,
  gdzie jest dziennik.
- **Dziennik nie rośnie bez końca:** plik większy niż 1 MB zostaje jako `gra.1.log` / `serwer.1.log` (poprzedni
  starszy plik jest kasowany) i dziennik zaczyna się od nowa – najwyżej ok. 2 MB na program.

### Poprawiono
- Konsola serwera: `zablokuj 5`, gdy nie ma gracza nr 5, nie blokuje już po cichu nicku „5” – pisze
  „Nie ma gracza nr 5” i podpowiada `zablokuj "5"` (nick z samych cyfr w cudzysłowie).
- Gra i protokół bez zmian (17).

## [0.0.6.40] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Pusta nazwa:** gracz bez nazwy (albo z nazwą, z której zostaje sam przedrostek „Bot-”) dostaje „Wstydliwy_1”,
  „Wstydliwy_2”… (pierwszy wolny numer; wcześniej losowe imię misia). Zmiana nazwy na pustą w menu Esc trafia teraz
  do serwera (wcześniej zostawała stara nazwa).
- **Bezczynność przy otwartym menu Esc:** gra wysyła, że menu jest otwarte (`"mn"` w pakiecie ruchu), a serwer
  wyrzuca dopiero po 2 minutach bez ruchu (zamiast 30 s) – np. przy zmianie ustawień albo wpisywaniu nicku przy
  pierwszym uruchomieniu. Otwarcie i zamknięcie menu liczy się jako ruch, więc po zamknięciu jest znowu pełne 30 s.
- Protokół bez zmian (17). Pełne działanie – nowa gra i nowy serwer (stara gra z nowym serwerem: 30 s jak dotąd).

## [0.0.6.39] - 2026-12-21 – WERSJA TESTOWA

### Dodano (edytor map)
- **Pytanie przed utratą mapy:** zamknięcie albo odświeżenie karty z niezapisaną mapą – przeglądarka pyta, czy na
  pewno. Nowa mapa, przykładowa mapa albo wczytanie pliku zamiast niezapisanej mapy – też pytanie.
- **Kopia robocza:** edytor co chwilę zapisuje mapę w pamięci przeglądarki (`localStorage`). Gdy zostanie zamknięty
  bez zapisu, przy następnym otwarciu proponuje przywrócenie mapy (OK = przywróć, Anuluj = usuń kopię).
- **`sprawdz_edytor.py`** (narzędzie autora, wymaga Node.js): uruchamia sprawdzanie map z edytora na wszystkich
  mapach z `mapy/` i ich losowo zepsutych odmianach i porównuje wynik z grą (`mapa.problems`).

### Poprawiono (edytor map)
- Test znalazł 2 różnice między edytorem a grą – poprawione w edytorze:
  - „każdy na każdego”: edytor sprawdzał dojście do innego „pierwszego startu” niż gra (najpierw starty brunatne,
    potem polarne, potem wspólne; gra – w kolejności kratek), więc przy stopniach, z których da się tylko zeskoczyć,
    werdykty mogły się różnić;
  - broń w ciasnym miejscu (za nisko pod stropem) była błędem, choć gra przyjmuje taką mapę – teraz to ostrzeżenie.
- Najmniejsza mapa 4×4 jak w grze (było 8×8); rozmiary edytor dostaje z `common.py` przy budowaniu (`python mapa.py`).
- Gra i protokół bez zmian (17).

## [0.0.6.38] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Tryb gry w liście serwerów** (menu Esc): pole trybu z ogłoszenia serwera w sieci jest czyszczone jak nazwa mapy
  (`clean_text` – bez `<` i `>`). Obcy program w sieci nie zmieni już wyglądu wiersza znacznikami Ursiny (np. `<red>`).
- Protokół bez zmian (17); wystarczy nowa gra.

## [0.0.6.37] - 2026-12-21 – WERSJA TESTOWA

### Dodano
- **Nowe imiona botów:** Mariola i Kolanija (razem 14 imion; 15. i 16. bot dostaje numer).
- **Przedrostek „Bot-” do wyboru:** w oknie serwera pole „Przedrostek „Bot-” przed imionami botów” (domyślnie
  włączone, jak dotąd), w konsoli opcja `--przedrostek tak|nie`; zapamiętywane w `serwer.json`, działa po [Restart].
  Bez przedrostka boty nazywają się „Gumiś”, „Mariola”… Gracz, który chce imię bota, dostaje je – ten bot ustępuje mu
  miejsca pierwszy (wcześniej gracz dostawał „Gumiś 2”).
- Zwykły gracz nadal nie może mieć przedrostka „Bot-” (także „bot ”, „B0t_”, „B.o.t-” itp.) – serwer go zdejmuje.
- Protokół bez zmian (17); wystarczy nowy serwer.

## [0.0.6.36] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Wersje bibliotek z górną granicą** (`requirements.txt`): `ursina>=8.3,<8.4` (szybsza pętla klatki działa
  tylko z Ursiną 8.3), `panda3d>=1.10.15,<1.11`, `customtkinter>=5.2,<6`. CustomTkinter 6.0 (nowy) uruchamia okno
  serwera poprawnie, ale okienek blokowania nie sprawdzono – na razie zostaje 5.
- Nowy plik `requirements-narzedzia.txt`: PyInstaller i Pillow (dla `tekstury.py`).
- Nowy `sprawdz_biblioteki.py`: sprawdza, czy zainstalowane wersje pasują (nic nie instaluje).
  `Buduj_Instalator.bat` woła go zamiast sprawdzania „czy się importuje”; `pip install -r ...` uruchamia tylko,
  gdy czegoś brakuje albo wersja jest spoza zakresu (wtedy pip zmienia tylko te biblioteki).
- Gra bez zmian (protokół 17).

## [0.0.6.35] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono (balans broni, decyzja autora)
- **Snajpa** zabiera 100 HP za trafienie (było 1000). Miś z pełnym zdrowiem dalej odpada od jednego strzału.
- **Polewaczka:** seria najwyżej 17 kulek (było 20), potem nowe kliknięcie. Odrzut na kulkę bez zmian, z podłogi
  dalej 100 pocisków. Seria z bliska zadaje teraz do 85 HP (było 100) – nie zabija już misia jedną serią.
  Z 10 kratek bez prowadzenia myszą ~43 HP, z 20 – ~15 HP (jak dotąd, bo końcówka serii i tak pudłowała).
- Potrzebne nowa gra i nowy serwer (serię liczy gra, obrażenia – serwer). Protokół bez zmian (17).

## [0.0.6.34] - 2026-12-21 – WERSJA TESTOWA

### Dodano
- **`sprawdz_wersje.py`** – sprawdza, czy numer wersji (i dopisek „wersja testowa”) jest ten sam w `common.py`,
  `wersja.txt`, `edytor_map.html` i najnowszym wpisie `CHANGELOG.md`; przy niezgodności wypisuje, co poprawić,
  i kończy się kodem 1. `Buduj_Instalator.bat` uruchamia go po przebudowaniu edytora map i przerywa budowanie,
  gdy coś się nie zgadza (np. zapomniany wpis w CHANGELOG).
- Gra i protokół bez zmian (17) – wystarczy wersja 0.0.6.33, jeśli nie budujesz instalatora.

## [0.0.6.33] - 2026-12-21 – WERSJA TESTOWA

### Zmieniono
- **Mniejszy pakiet stanu gry.** Broń po zabitych misiach (pole `"dr"`) serwer wysyła tylko przez 3 ticki po zmianie
  i dla pewności co 0,5 s, a nie 30 razy na sekundę – leżąca broń się nie rusza. Każdy miś w stanie gry to teraz lista
  wartości w stałej kolejności (`common.PLAYER_FIELDS`) zamiast słownika, więc nazwy pól nie lecą w każdym ticku.
- Pomiar (16 botów, 2 minuty): w zwykłej grze stan średnio 0,77 KB zamiast 0,88 KB. Z bronią rozdawaną botom
  co 3 s (dużo broni na ziemi) średnio ~1 KB zamiast ~1,4 KB, a stanów większych niż jeden kawałek sieci jest
  ok. 10% zamiast 50–70%.
- Gra pamięta ostatnią listę broni na ziemi i bierze ją także ze stanu pominiętego w tej samej klatce; starszy
  stan nie cofa nowszej listy. Test z 30% zgubionych stanów: broń na ziemi w grze zawsze zgodna z serwerem
  (z opóźnieniem najwyżej 0,5 s).
- **Protokół 17** – potrzebne nowa gra i nowy serwer (stara gra nie połączy się z nowym serwerem i odwrotnie).

## [0.0.6.32] - 2026-12-21 – WERSJA TESTOWA

### Poprawiono
- **Pakiety ruchu w złej kolejności nie cofają już misia.** Gra numeruje każdy pakiet z pozycją (pole `"q"`),
  a serwer pomija pakiet starszy niż ostatni przyjęty (sieć czasem zamienia kolejność, zwłaszcza Wi-Fi) – wcześniej
  taki spóźniony pakiet cofał misia na serwerze na chwilę. Numer to kilka bajtów, a sprawdzenie to jedno porównanie,
  więc gra nie zwalnia. Gdy gra zacznie liczyć od nowa (np. po ponownym uruchomieniu), serwer to rozpoznaje.
- Protokół bez zmian (16): stara gra działa z nowym serwerem i odwrotnie, ale poprawka działa dopiero, gdy nowe
  są i gra, i serwer.

## [0.0.6.31] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Porządki w kodzie (reszta listy z przeglądu).** Wylot lufy własnego strzału liczony w jednym miejscu; serwer
  składa opis strzału jedną funkcją; modele broni korzystają ze wspólnych pomocników (kostka, kula, rurka, krążek);
  modele broni i misiów są w nowym pliku `modele.py` (`client.py` krótszy o ok. 600 linii). Usunięty nieużywany kod
  i stare zgodności: przenoszenie ustawień ze starego folderu (0.0.0.x), przeliczanie starej czułości myszy,
  jednorazowe kopiowanie map pobranych przed 0.0.3.6, lista protokołów serwerów 0.0.2.6–0.0.3.8, pole `"vt"`
  wysyłane przez grę (serwer od 0.0.6.25 używa `"rt"`). Wygląd i działanie bez zmian – sprawdzone zrzutami broni
  (w ręce, w łapach misiów, na podłodze) i porównaniem stanu gry z botami tick po ticku.
- **Boty:** licznik serii zaczyna się od nowa, gdy bot zmieni broń (wcześniej był wspólny dla szturmaka
  i polewaczki, więc po zmianie broni seria bywała krótsza).
- Krążek w wylocie bazii jest widoczny z obu stron także w broni na podłodze i w łapach misiów (po złączeniu brył
  w 0.0.6.27 był widoczny tylko z jednej strony).
- Najlepiej zmienić grę i serwer (0.0.6.31). Protokół bez zmian (16).

## [0.0.6.30] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Porządki w kodzie: jeden spis broni.** Tempo, przeładowanie, seria, obrażenia, rozrzut, zasięg, zapas pocisków
  i nazwa każdej broni są teraz w jednym miejscu (`WEAPON_STATS` w `common.py`). Serwer, gra i boty biorą je
  stamtąd zamiast z osobnych łańcuchów „jeśli broń to…”. Nowa broń (np. przy apteczkach i nowych trybach) to
  odtąd jeden wiersz w spisie plus model i wygląd kulek. Gra działa dokładnie tak samo: na wszystkich 9 mapach
  w obu trybach z botami stan gry wyszedł identyczny tick po ticku przed i po zmianie.
- Gra i serwer mogą być w dowolnych wersjach od 0.0.6.26 (protokół bez zmian, 16).

## [0.0.6.29] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Szybsze budowanie ścian przy wczytaniu mapy.** Przy każdej ścianie gra od nowa układała listę ścian przykrytych
  piętrem wyżej – teraz robi to raz. Świat wychodzi dokładnie taki sam (sprawdzone na wszystkich 9 mapach).
  Na dzisiejszych mapach zysk jest mały (najwięcej „Smaczne popołudnie”: 6,5 → 1,3 ms), ale rośnie szybko
  z wielkością mapy z piętrami.
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.27). Protokół bez zmian (16).

## [0.0.6.28] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Kulki i kawałki z zapasu.** Każda kulka (z połyskiem) i każdy kawałek rozpadającej się kulki był nową częścią
  świata, tworzoną i kasowaną po chwili – a polewaczka to 30 kulek na sekundę na misia, każda rozpada się na
  9 kawałków. Teraz gra trzyma gotowe kulki i kawałki w zapasie: bierze schowane, a po użyciu chowa je z powrotem
  (tak jak pszczółki). Wygląd bez zmian. W teście (gęsta strzelanina, 260 kawałków naraz) liczenie efektów trwało
  ok. 2 razy krócej: 6,1 → 3,1 ms na klatkę.
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.27). Protokół bez zmian (16).

## [0.0.6.27] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Misie rysowane z mniejszej liczby brył.** Każdy miś był złożony z ok. 30 osobnych kul (brzuszek, uszy, oczka,
  nosek, łapy...). Teraz części, które nie ruszają się względem siebie, są jedną bryłą: tułów, każda noga, głowa
  i każda ręka – razem 6 brył plus broń. Nogi, ręce i głowa ruszają się tak samo jak wcześniej, wygląd jest ten sam
  (sprawdzony na zrzutach). Na każdego misia karta graficzna ma ok. 20 poleceń rysowania mniej.
- **Szybsze składanie brył.** Złączenie broni albo misia w jedną bryłę trwało 0,2–0,6 s (gra na chwilę stawała,
  gdy wchodził gracz w nowym kolorze albo miś pierwszy raz brał broń). Teraz ok. 0,01 s.

### Poprawiono
- **Gra nie staje na chwilę, gdy misie strzelają z bardzo bliska.** Gdy strzelający miś stał „wtulony” w innego
  (np. przy odrodzeniu w bazie w trybie flag), serwer wysyłał ujemną odległość strzału, a gry odrzucały wtedy cały
  stan gry przez 0,3 s – misie stawały, potem skakały. Błąd był też w starszych wersjach.
- Najlepiej zmienić grę i serwer (0.0.6.27). Protokół bez zmian (16) – stara gra połączy się z nowym serwerem i odwrotnie,
  ale poprawka zacięć działa dopiero z nowym serwerem.

## [0.0.6.26] - 2026-12-20 – WERSJA TESTOWA

### Poprawiono
- **Własna bazia znów słychać, a snajpa nie gra dźwięku bazii.** Od 0.0.6.10 wystrzał z bazii był cichy,
  a snajpa grała jednocześnie swój dźwięk i dźwięk bazii. Ostatni nabój każdej broni też ma już właściwy dźwięk.
- **Każdy strzał innego misia jest rysowany.** Gdy miś stał w miejscu i strzelał w ten sam punkt (psikacz, pompka,
  bazia), drugi taki sam strzał gra uznawała za powtórzenie i go nie rysowała. Teraz każdy strzał ma swój numer.
- **Szturmak strzela równo 10 razy na sekundę** (było ok. 8,6–9,2, zależnie od liczby klatek na sekundę).
- Po zmianie mapy albo serwera znikają kulki i kawałki z poprzedniej gry.

### Zmieniono
- **Szybsze rysowanie broni.** Broń leżąca na podłodze i broń w łapie innego misia była złożona z ok. 40 osobnych
  części – teraz to jedna bryła (wygląd bez zmian, sprawdzony na zrzutach). Na mapie „Smaczne popołudnie”
  liczba rysowanych brył spadła ok. 3,5 raza (12 botów z bronią: ok. 3000 → ok. 500–750, elementów świata
  ok. 5000 → ok. 1200).
- **Potrzebne są nowa gra i nowy serwer (0.0.6.26).** Protokół 16 – starsza gra nie połączy się z nowym serwerem.

## [0.0.6.25] - 2026-12-20 – WERSJA TESTOWA

### Poprawiono
- **Płynniejsza gra przez sieć (LAN, zwłaszcza Wi-Fi).** Inne misie nie szarpią już, gdy pakiety przychodzą nierówno
  (czasem dwa naraz, czasem żaden). Gra rysuje je tak, jak stały 0,1 s temu, i liczy położenie między dwoma
  stanami od serwera, zamiast gonić ostatni. Zmierzone przy sztucznym „Wi-Fi” (opóźnienia 2–45 ms, czasem 80 ms):
  wahania prędkości biegnącego misia na ekranie spadły z ok. 16% do ok. 4%.
- **Mniejsze pakiety.** Stan gry z 8 i więcej misiami był większy niż to, co sieć przenosi w jednym kawałku
  (1,7–4,4 KB): dzielił się na 2–3 części i ginął cały, gdy zginęła choć jedna. Teraz serwer go pakuje
  (0,5–1,1 KB). Gra i serwer mają też większy bufor na pakiety.
- **Gra nie zwalnia w trakcie meczu.** Części kulek, broni na podłodze i misiów po zniknięciu zostawały w pamięci
  gry (ok. 30 na sekundę w czasie walki) i każda klatka trwała coraz dłużej. Usunięte.
- **Szybsza każda klatka.** Ursina co klatkę przeglądała wszystkie ok. 3000 elementów świata – teraz tylko
  kilkanaście, które naprawdę coś robią. Napisy na ekranie i włączanie broni zmieniają się tylko wtedy, gdy coś
  się zmieniło. W teście (12 botów) praca procesora na klatkę spadła ok. 3,5 raza, a klatek było ok. 1,8 raza więcej.
- Trafienia z poprawki 0.0.6.18 liczone są teraz dokładnie do chwili, którą widzisz na ekranie.
- **Potrzebne są nowa gra i nowy serwer (0.0.6.25).** Protokół 15 – starsza gra nie połączy się z nowym serwerem.

## [0.0.6.24] - 2026-12-20 – WERSJA TESTOWA

### Poprawiono
- **Płynny obraz przy bieganiu po schodach, stopniach i pagórkach.** Wysokość podłogi zmienia się co pół misia,
  więc dotąd przy każdym wejściu na stopień albo zejściu z niego obraz skakał od razu o cały stopień
  (na schodach i pagórkach – podskakiwanie przy biegu). Teraz miś dalej staje od razu na nowej wysokości,
  ale oczy (kamera) dojeżdżają do niej płynnie w ok. 0,2 s. Największy skok obrazu w jednej klatce spadł
  z 0,5 do ok. 0,1 wysokości stopnia (60 klatek/s). Skoki i spadanie bez zmian.
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.23). Protokół bez zmian (14).

## [0.0.6.23] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Szturmak (3): 7 HP za kulkę** (było 20) – od poprawki trafień w 0.0.6.18 kulki częściej trafiają biegnące misie,
  więc szturmak był za mocny. Teraz trzeba 15 trafień na misia (pełna seria 9 kulek = 63 HP).
- Obrażenia liczy serwer – potrzebny jest nowy serwer (0.0.6.23). Protokół bez zmian (14).

## [0.0.6.22] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Snajpa: lufa w lunecie ucieka od razu** – bez chwili spokoju na początku (było 0,1 s). Szybkość ucieczki,
  przeładowanie 1,5 s i widok trafienia przez 0,5 s bez zmian.
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.21). Protokół bez zmian (14).

## [0.0.6.21] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Snajpa jeszcze trudniejsza:** lufa w lunecie ucieka znów tak szybko jak w 0.0.6.18 (o 5% szybciej niż w 0.0.6.20);
  spokojne 0,1 s na początku zostaje.
- **Snajpa przeładowuje się 1,5 s** (było 1 s). Trafienie dalej widać w lunecie przez 0,5 s po strzale.
- Przeładowanie liczy też serwer – potrzebne są nowa gra i nowy serwer (0.0.6.21). Protokół bez zmian (14).

## [0.0.6.20] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Snajpa trudniejsza niż w 0.0.6.19:** po spojrzeniu w lunetę celownik stoi spokojnie tylko 0,1 s (było 0,3 s),
  a potem ucieka szybciej – już tylko o 5% wolniej niż w 0.0.6.18 (w 0.0.6.19 było o 20% wolniej).
- Trafienie dalej widać w lunecie przez 0,5 s po strzale.
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.18). Protokół bez zmian (14).

## [0.0.6.19] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Snajpa: trafienie widać przez lunetę.** Po strzale z lunety widok zostaje jeszcze 0,5 s (lufa wtedy nie ucieka),
  a dopiero potem luneta znika na czas przeładowania. Przeładowanie dalej trwa 1 s od strzału.
- **Snajpa: lufa ucieka wolniej.** Po spojrzeniu w lunetę celownik stoi spokojnie przez 0,3 s, a potem ucieka
  o 20% wolniej niż dotąd (tak samo daleko).
- Zmienia się tylko gra (serwer może zostać w wersji 0.0.6.18). Protokół bez zmian (14).

## [0.0.6.18] - 2026-12-20 – WERSJA TESTOWA

### Poprawiono
- **Celny strzał w biegnącego misia trafia** (wszystkie bronie strzelające kulkami: psikacz, pompka, szturmak,
  polewaczka, snajpa). Na ekranie miś jest zawsze o ok. 0,1 s za swoim prawdziwym miejscem, bo jego ruch dochodzi
  przez sieć. Dotąd serwer sprawdzał trafienie tam, gdzie miś był już w chwili, gdy strzał doszedł, więc dobrze
  wycelowany strzał w biegnącego misia często pudłował. Teraz serwer pamięta, gdzie misie były w ostatnich chwilach,
  i sprawdza trafienie tam, gdzie widziałeś misia na swoim ekranie (najwyżej 0,3 s wstecz).
- Bazia bez zmian – jej kula leci wolno i serwer sprawdza ją w czasie lotu. Strzały botów bez zmian.
- Potrzebne są nowa gra i nowy serwer (0.0.6.18). Ze starszą grą albo starszym serwerem wszystko działa jak dotąd,
  tylko bez tej poprawki. Protokół bez zmian (14).

## [0.0.6.17] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Kulka snajpy leci 2 razy szybciej** (240 kratek/s, było 120) – dolatuje do celu prawie od razu.
- Zmienia się tylko to, co widać na ekranie: o trafieniu snajpy serwer decyduje od razu w chwili strzału
  (tak jak dotąd). Wystarczy gra w wersji 0.0.6.17, serwer może zostać. Protokół bez zmian (14).

## [0.0.6.16] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Poziom botów zmienia też ich ruch w walce, nie tylko celność.** Im niższy poziom, tym bot wolniej biega na boki,
  rzadziej zmienia kierunek i słabiej odskakuje, gdy podejdziesz blisko. Zmienia się to równo od poziomu 1 do 100:
  - poziom 1: około 1,5 kratki/s, kierunek co 1,6–2,6 s, prawie nie odskakuje – wolno człapie, ale nigdy nie stoi w miejscu,
  - poziom 30 (domyślny): około 2 kratek/s, kierunek co 1,3–2,2 s,
  - poziom 100: tak jak dotąd wszystkie boty (około 3,1 kratki/s, kierunek co 0,45–1,3 s).
- Dotyczy walki w trybie „każdy na każdego”. Wędrówka po mapie i bieg w trybie flag są bez zmian.
- Ruch botów liczy serwer – wystarczy serwer w wersji 0.0.6.16. Protokół bez zmian (14).

## [0.0.6.15] - 2026-12-20 – WERSJA TESTOWA

### Zmieniono
- **Głosowanie na mapę: opcja 1 to zawsze „Mapa zostaje”** (obecna mapa, w nawiasie jej nazwa), a pod nią
  **6 losowych innych map** (było 4 losowe, wśród nich czasem obecna). Głosuje się klawiszami 1–7.
- **Gdy nikt nie zagłosuje na mapę, mapa zostaje** – napis „Nikt nie zagłosował – mapa zostaje: …”
  (wcześniej serwer losował jedną z pokazanych map). Remis dalej jest losowany spośród map z największą liczbą głosów.
- Serwer i gracze powinni mieć wersję 0.0.6.15 (starsza gra pokaże wszystkie 7 opcji, ale zagłosuje tylko klawiszami 1–4).
  Protokół bez zmian (14).

## [0.0.6.14] - 2026-12-19 – WERSJA TESTOWA

### Zmieniono
- **Kulki mają kolor swojej broni:** pompka – zielone, szturmak – pomarańczowe, polewaczka – czerwone (zamiast różowych),
  bazia – niebieska kula, niebieskie kawałki i odłamki, snajpa – szare i brązowe. Psikacz dalej strzela różnokolorowymi kulkami.
- **Większe kulki:** pompka, polewaczka, snajpa i odłamki bazi mają kulki wielkości kulek szturmaka.
- **Polewaczka strzela szybciej:** 30 kulek na sekundę (było 20). Seria dalej ma najwyżej 20 kulek.
- **Bazia:** kula o 10% większa (także przy trafianiu misia) i o 10% szybsza (15,4 kratki/s, było 14).
- Serwer musi być w wersji 0.0.6.14 (tempo polewaczki i bazia liczy serwer). Protokół bez zmian (14).

## [0.0.6.13] - 2026-12-19 – WERSJA TESTOWA

### Zmieniono
- **Szturmak (3): 20 HP za kulkę** (było 10) – 5 trafień = miś.
- **Bazia (5): trafienie prosto w misia – 400 HP** (było 300); odłamki dzielą 400 HP: 8 odłamków **po 50 HP** (było 37).
- **Broń nr 6 nazywa się teraz „Snajpa”** (było „Sniperka”) – w grze, w edytorze map i w instrukcji.
- **Luneta snajpy przybliża o 40% mniej:** 3 razy zamiast 5 (widać więcej dookoła celu).
- Obrażenia liczy serwer – serwer musi być w wersji 0.0.6.13. Protokół bez zmian (14).

## [0.0.6.12] - 2026-12-19 – WERSJA TESTOWA

Wersja testowa do publikacji na GitHub: sześć broni (psikacz, pompka, szturmak, polewaczka, bazia, sniperka),
amunicja i broń zostawiana przez zabitego misia (szczegóły – wersje 0.0.6.0–0.0.6.11 niżej).

### Zmieniono
- **Mapy przerobione przez autora pod nowe bronie** – w grze zostają tylko one (format 3, bronie na podłodze):
  „Biegajnik” (64×64), „Leśna polana” (32×21), „Miodowa wieża” (32×21, piętra 1 i 2), „Miodowe pola” (50×40),
  „Miodowe wzgórza” (32×21), „Miodowy most” (32×21, piętro 1), „Podniesienie” (32×21, piętra 1 i 2),
  „Smaczne popołudnie” (41×41, piętro 1) i „Wielki las” (64×64). Każda ma tryby „każdy na każdego” i flagi.

### Usunięto
- Mapa „Testowa” i stara mapa „Smaczne popołudnie II” (zastąpiona przez „Smaczne popołudnie”).
- **Instalator usuwa cały folder `mapy` w folderze gry przed skopiowaniem nowych map**, więc po aktualizacji
  nie zostaje żadna stara mapa. Własne mapy w `Dokumenty\MiskiLL\mapy` zostają.

## [0.0.6.11] - 2026-12-19 – WERSJA TESTOWA

### Zmieniono
- **Luneta sniperki włącza się kliknięciem prawego przycisku myszy, a wyłącza następnym kliknięciem**
  (nie trzeba już trzymać przycisku). Po strzale luneta znika na czas przeładowania (1 s) i sama wraca.
  Zmiana broni albo śmierć wyłącza lunetę.
- **W lunecie lufa sama „ucieka”**: celownik płynnie i nieregularnie kołysze się w różne strony
  (do ok. 1,6° w poziomie i 1,2° w pionie, kilka nałożonych wolnych ruchów), więc przed strzałem trzeba
  go poprawiać myszą. Kula leci tam, gdzie krzyż jest w chwili strzału. Protokół bez zmian (14).

## [0.0.6.10] - 2026-12-19 – WERSJA TESTOWA

### Dodano
- **Sniperka – karabin snajperski (broń nr 6, klawisz `6`)** według obrazka autora, bez dwójnogu i bez pasa:
  długa lufa, zamek z rączką, duża luneta na obejmach, kolba z chwytem pistoletowym. Kolory **szary
  i ciemnobrązowy, w łaty**.
- **Luneta pod prawym przyciskiem myszy:** obraz przybliżony 5 razy, widok przez okrągłą lunetę z krzyżem
  i podziałką, dookoła czarno. W lunecie celownik przesuwa się wolno (mysz obraca ok. 8 razy wolniej niż zwykle).
- **Celny strzał = przeciwnik od razu odpada** (1000 HP). Z lunety kulka leci dokładnie w środek krzyża;
  bez lunety (z biodra) ma losowe odchylenie ok. 2°, więc z daleka łatwo spudłować.
- **Bez lunety nie ma krzyżyka** na środku ekranu, gdy w łapie jest sniperka.
- **Przeładowanie po każdym strzale – samo, 1 s, bez lunety** (luneta wraca sama po przeładowaniu, jeśli
  trzymasz prawy przycisk; szary pasek na dole ekranu).
- **6 kul** (doładowanie z kratki do 12, jak inne bronie). Leży na podłodze na kratkach **`N`**
  (edytor: Bronie → Sniperka); na mapie „Testowa” – dwie, przy górnej i dolnej ścianie.
- Dźwięk `sniperka.wav` (ostry trzask z pogłosem), po nim dźwięk zamka. Tekstura `tekstury/luneta.png`
  (`python tekstury.py luneta`).
- Boty strzelają ze sniperki do celów dalszych niż 6 kratek, gdy celują w nie co najmniej 0,9 s.

### Zmieniono
- **Protokół 14** (sniperka i luneta – `"zm"` w danych od gracza): gra i serwer muszą być w wersji 0.0.6.10.

## [0.0.6.9] - 2026-12-18 – WERSJA TESTOWA

### Dodano
- **Amunicja.** Psikacz (1) strzela bez końca. Pozostałe bronie mają zapas pocisków:
  **pompka 6 strzałów**, **szturmak 5 magazynków = 45 kulek** (magazynek = pełna seria 9 kulek),
  **polewaczka 5 magazynków = 100 kulek** (magazynek = pełna seria 20 kulek), **bazia 6 kul**.
  Zapas widać przy nazwie broni na dole ekranu, np. „4 Polewaczka (80)”. Gdy pociski się skończą, pusta broń
  znika z łapy (napis „… – koniec pocisków!”) i miś wraca do psikacza.
- **Doładowanie:** gdy miś ma już daną broń i wejdzie na kratkę z taką samą bronią, dostaje drugi taki zapas
  (napis np. „Pompka: +6 (masz 12)”). Najwięcej można mieć **dwa razy tyle, ile daje broń z podłogi**
  (pompka 12, szturmak 90, polewaczka 200, bazia 12). Z pełnym zapasem kratki się nie zbiera – broń zostaje dla innych.
- **Broń po zabitym misiu:** zabity miś zostawia na ziemi każdą broń, w której miał jeszcze pociski (nad mniejszym,
  białym kółkiem), razem z tymi pociskami. Leży **30 sekund**. Kto przez nią przejdzie, bierze ją albo doładowuje nią
  własną broń tego samego rodzaju (do limitu; jeśli się wszystko nie zmieści, reszta leży dalej). Przez pierwsze 0,6 s
  nikt jej nie podniesie. Boty też ją zbierają, gdy przez nią przechodzą.

### Zmieniono
- **Broń na kratce odnawia się po 30 sekundach** (było 15).
- **Protokół 13** (zapas pocisków `"am"` w stanie gracza, broń na ziemi `"dr"`) – gra i serwer muszą być w wersji 0.0.6.9.

## [0.0.6.8] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Bazia mocniejsza: trafienie prosto w misia zabiera 300 HP** (było 200). Odłamki dzielą 300 HP między siebie:
  8 odłamków po **37 HP** (było 25). Obrażenia liczy serwer – serwer musi być w wersji 0.0.6.8. Protokół bez zmian (12).

## [0.0.6.7] - 2026-12-18 – WERSJA TESTOWA

### Dodano
- **Polewaczka (broń nr 4, klawisz `4`)** – czerwony pistolet maszynowy (uzi) wg obrazka autora: kanciasta komora,
  krótka gwintowana lufa, kolimator, magazynek w chwycie, składana ażurowa kolba, limonkowe dodatki.
  Bardzo szybkostrzelna: **20 kulek na sekundę**, małe **jaskraworóżowe** kulki lecą jedna za drugą,
  **5 HP za kulkę**, **seria najwyżej 20 kulek** (potem nowe kliknięcie; pełna seria w cel = 100 HP).
  **Odrzut łukiem w górę i w lewo:** na początku serii celownik idzie głównie w górę, potem coraz bardziej w lewo
  (cała seria ≈ 5° w górę i 6° w lewo); broń w widoku też podskakuje w górę i w lewo.
- **Bazia (broń nr 5, klawisz `5`, nazwa od autora)** – niebieska bazooka wg obrazka autora: gruba rura z rozszerzonym
  wylotem, luneta, dwie obejmy, przedni chwyt, chwyt ze spustem, kolba i okienko z kolorowymi kulami (bez butli z gazem).
  Strzela **jedną wielką kulą co 3 sekundy** (niebieski pasek przeładowania). Kula jest wielkości wylotu rury i leci
  **wolno** (14 kratek/s, kulki innych broni – 38), więc można przed nią uskoczyć. **Trafienie prosto w misia – 200 HP.**
  Po uderzeniu (w misia, ścianę, podłogę albo na końcu zasięgu 40 kratek) kula **pęka na 8 odłamków**, które lecą
  dookoła do 5 kratek; **każdy odłamek zabiera 200 / 8 = 25 HP**. Własne odłamki nie ranią strzelca (ani kolegów w CTF).
  Wybuch: dużo kolorowych kawałków i głośne „plaś-bum”.
- Obie bronie leżą na podłodze jak pompka i szturmak: kratki **`U` (polewaczka)** i **`Z` (bazia)**, w edytorze map
  w grupie **„Bronie”**. Na mapie „Testowa”: dwie polewaczki na górze środka mapy i dwie bazie na dole.
- Dźwięki `polewaczka.wav` (krótkie, wysokie „pyk”), `bazia.wav` (głębokie „fuuum”), `wybuch.wav`.
- Boty: bazia z 2,5–14 kratek (gdy naładowana), pompka z bliska, potem polewaczka (serie 8–20 kulek), szturmak, psikacz.

### Zmieniono
- Serwer zapamiętuje podniesione bronie jako listę (`"ow"` w stanie gracza zamiast `"hw"`/`"hr"`).
  **Protokół 12** – gra i serwer muszą być w wersji 0.0.6.7.
- Polewaczka: serwer przyjmuje do 2 strzałów w jednym pakiecie i liczy średnie tempo (pakiety przychodzą 30 razy
  na sekundę, a strzały 20 razy – przy nierównych odstępach żaden strzał serii nie ginie).

## [0.0.6.6] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Szturmak mocniejszy: 10 HP za kulkę** (było 6). 10 trafień = miś; pełna seria 9 kulek w cel zabiera 90 HP.
  Dotyczy też botów. Obrażenia liczy serwer – serwer musi być w wersji 0.0.6.6. Protokół bez zmian (11).

## [0.0.6.5] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Bronie rozróżnia się po kolorze:** psikacz (1) zostaje różnokolorowy, **pompka (2) jest zielona**
  (ciemnozielona kolba, zielony zamek, zielona lufa i rura, zielona pompka), **szturmak (3) jest pomarańczowy**
  (z żółtymi dodatkami i brązowymi paskami). Także w łapach misiów, na podłodze i w edytorze map.
- Broń nr 3 nazywa się teraz **„Szturmak”**.
- **Szturmak strzela serią najwyżej 9 kulek**, potem trzeba puścić przycisk i kliknąć jeszcze raz.
  Boty też strzelają seriami do 9 kulek z krótką przerwą.
- **Odrzut szturmaka:** w czasie serii celownik idzie w górę i w prawo (każda kulka ≈ 0,7° w górę i 0,35° w prawo,
  cała seria ≈ 6° i 3°), a broń w widoku podskakuje w górę i w prawo. Długą serię trzeba prowadzić myszą w dół i w lewo.
- **Psikacz jeszcze o 15% mniejszy i o 20% bliżej gracza.**
- Protokół bez zmian (11) – gra 0.0.6.5 dogada się z serwerem 0.0.6.4 (boty strzelają seriami tylko na serwerze 0.0.6.5).

## [0.0.6.4] - 2026-12-18 – WERSJA TESTOWA

### Dodano
- **Karabin szturmowy** („Karabin”, klawisz **3**) – wzorowany na obrazku od autora: niebiesko-fioletowy
  „kamuflaż” w różowe i pomarańczowe chlapnięcia, żółte dodatki, kolimator na górze, różowe łoże z otworami,
  pionowy chwyt, długi magazynek, ażurowa kolba, różowy tłumik płomienia. Inne misie i boty też go noszą.
  - **Strzela seriami:** trzymasz lewy przycisk – 10 kulek na sekundę (kulki trochę mniejsze niż z psikacza).
  - 6 HP za trafienie (17 trafień = miś, ok. 1,7 s ciągłej serii). Każda kulka ma małe losowe odchylenie (~1,3°),
    więc z daleka seria się rozsiewa (15 kratek – ok. 78% trafień).
  - Leży na podłodze jak pompka (kratka `K`, w edytorze „Bronie” → „Karabin”), po podniesieniu od razu w łapie,
    po 15 s leży nowy, ginie razem z misiem. Boty strzelają z niego krótkimi seriami.
  - Nowy dźwięk krótkiego, suchego „tak” (`dzwieki/karabin.wav`).
  - Mapa „Testowa”: 2 karabiny na środku (w rzędzie z flagami).
- Kółko myszy przełącza po kolei wszystkie bronie, które miś ma.

### Zmieniono
- **Psikacz o 40% mniejszy** (w widoku z pierwszej osoby i w łapach misiów) – był wielki jak karabin.
- Protokół 11 – gra i serwer muszą być w wersji 0.0.6.4.

## [0.0.6.3] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Nowe nazwy broni:** pierwsza (kolorowy pistolecik) to **„Psikacz”**, druga (strzelba) to **„Pompka”** –
  na dole ekranu, w napisie po podniesieniu („Masz pompkę!”), w edytorze map (grupa „Bronie” → „Pompka”) i w Instrukcji.
- **Na próbę:** psikacz nie ma już przezroczystego zasobnika z kolorowymi kulkami na górze (także w łapach
  innych misiów), a w widoku z pierwszej osoby nie widać łapek misia przy broni.
- **Broń bliżej gracza:** psikacz i pompka są cofnięte w stronę gracza tak, że widać ok. 2/3 broni (tył chowa się
  za krawędzią ekranu). Kulki dalej wylatują z wylotu lufy.
- Protokół bez zmian (10) – gra 0.0.6.3 dogada się z serwerem 0.0.6.2.

## [0.0.6.2] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Strzelba ma grubszą lufę** (średnica o ok. 30% większa, razem z hamulcem wylotowym).
- **Rozrzut śrutu większy o 30%** (promień stożka ~4,3° → ~5,6°). Z bliska (do 3 kratek) dalej zabiera całego
  misia, dalej trafia mniej kulek. Średnio (200 strzałów): 3 kratki – 99 HP, 4 – 73, 6 – 33, 8 – 17, 10 – 8, 12 – 2
  (było 100, 88, 47, 24, 10, 3).
- Protokół 10: gra i serwer liczą kierunki kulek tak samo, więc obie strony muszą być w wersji 0.0.6.2.

## [0.0.6.1] - 2026-12-18 – WERSJA TESTOWA

### Zmieniono
- **Nowy wygląd strzelby** wg drugiego obrazka od autora i **krótsza** (ok. 0,82 zamiast 1,08 długości): czarna kolba
  z chwytem pistoletowym, ciemny zamek w kolorowe chlapnięcia farby z czarną ząbkowaną szyną, bez magazynka;
  lufa fioletowo-turkusowa z otworami, fioletowym hamulcem wylotowym i muszką; rura pod lufą turkusowo-złota
  z fioletową zaślepką i obejmą; pompka zielono-turkusowo-niebieska.
- **Bez błysku ognia przy wystrzale** z pistoleciku i ze strzelby – widać tylko kulki.
- Protokół bez zmian (9), gra w 0.0.6.1 dogada się z serwerem 0.0.6.0.

## [0.0.6.0] - 2026-12-18 – WERSJA TESTOWA

Wersja testowa: próba nowych broni (plan 4 „Apteczki i zróżnicowane bronie”). W grze, w oknie serwera
i w edytorze map widać napis „wersja testowa”. Po testach mapy zostaną przerobione i dodane od nowa.

### Dodano
- **Strzelba na kulki** – kolorowa strzelba z pompką, wzorowana na obrazku od autora (bez butli z gazem):
  niebieska kolba w kolorowe chlapnięcia z różowym grzbietem, jasny zamek z „graffiti”, czarny magazynek,
  niebiesko-pomarańczowa rączka, fioletowa lufa z różowo-turkusową dziurkowaną osłoną i fioletowym hamulcem
  wylotowym, a pod nią rura z zielono-niebieską pompką. Inne misie i boty też ją noszą.
  - **Klawisz 2** – strzelba, **klawisz 1** – pistolecik (także kółko myszy). Na dole ekranu widać, która broń
    jest w łapie.
  - Strzał to **10 małych kulek**, które rozchodzą się coraz szerzej (stożek o promieniu ~4,3°).
    **Z bliska (do 3 kratek) trafiają wszystkie i zabierają całe 100 HP.** Dalej każda kulka boli coraz mniej
    (10 HP → 1 HP na 12 kratkach), a i trafia ich mniej. Średnio: 4 kratki – 88 HP, 6 – 47, 8 – 24, 10 – 10, 12 – 3.
    Kulki lecą najwyżej 18 kratek.
  - **Bez serii:** każdy strzał to osobne kliknięcie, potem **1 s przeładowania** (łapa przeciąga pompkę,
    zielony pasek na dole ekranu). Kliknięcie w czasie przeładowania przepada.
  - Nowe dźwięki: „pfump” strzelby, „szczęk-szczęk” pompki, „dzyń-dzyń” przy podniesieniu
    (`python dzwieki.py nowe` tworzy tylko je – stare pliki zostają bez zmian).
- **Broń na podłodze.** Strzelba leży na kratce (obraca się nad złotym kółkiem). Miś, który przez nią przejdzie,
  podnosi ją i od razu bierze do łapy (napis „Masz strzelbę!”). Po 15 s na kratce leży nowa. Gdy miś padnie,
  traci strzelbę. Boty też ją podnoszą i strzelają z niej z bliska (do 7 kratek).
- **Edytor map: nowa grupa narzędzi „Bronie”** z kratką **Strzelba** (`G`), na mapie 2D i w podglądzie 3D,
  w sprawdzeniu mapy (liczba strzelb, czy miś się tam zmieści). Mapa ze strzelbą zapisuje się w formacie 3;
  mapa bez broni dalej w formacie 2 (starsze wersje gry ją wczytają).
- **Mapa „Testowa”** (24×15, flaga i każdy na każdego) z 4 strzelbami – na razie jedyna mapa z bronią.

### Zmieniono
- Protokół 9 (stan gry niesie broń w łapie, czy miś ma strzelbę, które strzelby leżą i kulki śrutu).
  Gra i serwer muszą być w wersji 0.0.6.0.

## [0.0.5.0] - 2026-12-18

### Zmieniono
- **Nowy wygląd broni: kolorowy pistolecik na kulki** (zamiast kanciastego Miodomiotu), wzorowany na obrazku
  od autora. Ma grafitowy korpus z szyną na górze, turkusowy przód i turkusową rączkę z pomarańczowymi okładkami
  i stopką, okrągłą lufę z pomarańczowym pierścieniem, różowe pokrętła, kabłąk z pomarańczowym spustem
  i **przezroczysty zasobnik pełen kolorowych kulek** na górze. Taki sam pistolecik (trochę mniejszy) trzymają
  w łapach inne misie i boty.
- **Kulki są o połowę mniejsze** (także kawałki, na które się rozpadają).
- **Trafienie jest dużo słabsze:** zabiera 7 HP zamiast 34, więc miś odpada po 15 trafieniach (było 3).
  Dotyczy też botów.
- Tempo strzałów bez zmian. Protokół bez zmian (8), ale obrażenia liczy serwer – grać razem z serwerem 0.0.5.0.

## [0.0.4.14] - 2026-12-18

### Zmieniono
- **Serwer nie męczy procesora** (problem 10). Pętla serwera nie budzi się już co 2 ms (ok. 500 razy na sekundę),
  tylko czeka na pakiet od gracza z limitem czasu do następnego ticku (`select()`). Na Windows ostatnie ~16 ms
  przed tickiem dosypia przez `time.sleep`, bo `select()` odmierza czas tylko co ok. 15,6 ms.
- **Gdy nikt nie gra, gra stoi.** Bez żadnego człowieka na serwerze boty zatrzymują się w miejscu, serwer nie liczy
  ticków i budzi się tylko na pakiety oraz raz na sekundę, żeby rozgłosić się w sieci. Pierwszy gracz, który
  wejdzie, od razu wznawia grę (w dzienniku serwera: „gra wstrzymana” / „gra wznowiona”). Boty nie są usuwane,
  więc nie ma serii komunikatów „wchodzi do gry” przy każdym wejściu.
- Pomiar (8 miejsc na boty, Wielki las 64×64, CTF): bez graczy **3,3% → 0,1%** rdzenia, z jednym graczem
  3,5% → 1,8%, ticki równe co do 0,1 ms (wcześniej rozrzut ok. 1 ms).
- `Buduj_Instalator.bat` wymaga **Pythona 3.11 lub nowszego** (3.10 na Windows śpi zawsze co najmniej ok. 15,6 ms,
  więc ticki wychodziły nierówne: 31 albo 47 ms zamiast 33). Skrypt szuka też `py -3.14`.
- Protokół bez zmian (8).

## [0.0.4.13] - 2026-12-18

### Naprawiono
- **Cicha instalacja się zatrzymywała** (np. aktualizacja przez mkAktualizator z `/VERYSILENT /TASKS="desktopicon,firewall"`).
  Okno z pytaniem o sieci publiczne (od 0.0.4.12) pokazywało się też przy instalacji cichej – Inno Setup
  „klika Dalej” sam, a zwykłe okno z pytaniem nie jest wyciszane przez `/SUPPRESSMSGBOXES`. Okno pojawiało się
  tam, gdzie nikt go nie widział, i instalator czekał na odpowiedź. Teraz przy instalacji cichej pytania nie ma,
  a reguła zapory obejmuje tylko sieć prywatną (poprawka od autora: `and not WizardSilent`).
- Protokół bez zmian (8).

## [0.0.4.12] - 2026-12-17

### Zmieniono
- **Zapora w sieci publicznej – inne rozwiązanie** (problem 4, decyzja autora). Gdy w instalatorze zaznaczona
  jest reguła Zapory Windows („Zezwól na grę w sieci domowej”), po kliknięciu „Dalej” pokazuje się **okno
  z pytaniem, czy zezwolić na grę także w sieciach PUBLICZNYCH** (Windows często tak oznacza nowe Wi‑Fi).
  „Tak” – reguły dla sieci prywatnej i publicznej, „Nie” (domyślnie, także przy instalacji cichej) – jak
  dotąd, tylko prywatnej.
- Instrukcja: w „Gra nie znajduje serwera?” dopisane, że można zainstalować grę jeszcze raz i odpowiedzieć „Tak”.

### Usunięto
- Wszystkie zmiany z 0.0.4.10: żółta/szara ramka w oknie serwera, sprawdzanie typu sieci przez PowerShell,
  napis o sieci publicznej w grze i w menu Esc, okienko na końcu instalacji „tylko dla mnie” i dopiski
  w Instrukcji z 0.0.4.10. Zmiany z 0.0.4.11 (szybsze wczytywanie map) zostają.
- Protokół bez zmian (8).

## [0.0.4.11] - 2026-12-17

### Zmieniono
- **Szybsze wejście na serwer i lista map** (problem 7). Gra pamięta skróty map z folderów (ścieżka + czas
  zmiany + rozmiar pliku → nazwa i skrót SHA-256) w pliku `%APPDATA%\MiskiLL\skroty_map.json`. Dzięki temu:
  - szukanie mapy serwera po skrócie (`cached_map`) nie wczytuje już wszystkich map z folderów, tylko tę jedną,
    która pasuje (i sprawdza ją skrótem). Wcześniej działo się to w pętli klatki, więc przy wielu mapach
    w „pobranych” gra na chwilę stawała. Pomiar na 50 mapach: **ok. 350 ms → poniżej 2 ms**;
  - zapis pobranej mapy w „Moich mapach\pobrane” (`share_download`) nie czyta wszystkich map drugi raz
    (ok. 30 ms → poniżej 1 ms);
  - lista map w oknie serwera, szukanie mapy po nazwie i zapamiętany wybór mapy nie wczytują plików od nowa
    (szukanie po nazwie na 60 mapach: ok. 150 ms → poniżej 1 ms). Lista budowana jest przy starcie okna
    i po kliknięciu ↻;
  - gra zaraz po starcie przegląda foldery map w tle, więc nawet za pierwszym razem wejście na serwer nie czeka.
  Wczytywane są tylko pliki nowe albo zmienione. Zły wpis w spisie nic nie psuje – mapa znaleziona po skrócie
  jest zawsze wczytywana i sprawdzana. Plik spisu można usunąć, gra zbuduje go od nowa.
- Protokół bez zmian (8).

## [0.0.4.10] - 2026-12-17

### Dodano
- **Ostrzeżenie o sieci publicznej** (problem 4). Instalator dodaje regułę Zapory Windows tylko dla sieci
  prywatnej, a nowe Wi‑Fi Windows często uznaje za *publiczne* – wtedy gra nie widzi serwera i nikt nie wie
  dlaczego. Teraz:
  - **okno serwera** co 15 s sprawdza typ sieci (tylko karta, przez którą działa serwer – karty VirtualBoxa,
    Hyper-V czy VPN się nie liczą). W sieci publicznej pokazuje na górze **żółtą ramkę** z opisem, jak zmienić
    sieć na prywatną, i przyciskami **„Otwórz ustawienia sieci”** (strona Wi‑Fi albo Ethernet w Ustawieniach)
    i **„Instrukcja”**; do dziennika trafia wpis. Ramka znika sama po zmianie sieci;
  - gdy przez **2 minuty nikt się nie połączy**, okno serwera (szara ramka) podpowiada, co sprawdzić;
  - **gra** po 6 s bez serwera w sieci publicznej pisze w lewym górnym rogu, co zrobić, a w menu Esc zamiast
    „Serwery w sieci: szukam...” – że Windows uznał sieć za publiczną.
  Sprawdzanie: PowerShell `Get-NetConnectionProfile` w tle, bez administratora, bez okna konsoli.
- **Instalator „tylko dla mnie”** na końcu mówi, że nie dodał reguły zapory (bez administratora się nie da),
  że Windows zapyta przy pierwszym starcie i żeby nie klikać „Anuluj”.

### Zmieniono
- **Instrukcja**: dokładny opis zmiany sieci na prywatną w Windows 10 i 11, co znaczy żółta ramka, co zrobić
  po kliknięciu „Anuluj” w pytaniu zapory, i ostrzeżenie, żeby nie robić tego w kawiarni czy szkole.
- Reguła zapory dalej tylko dla sieci prywatnej (celowo – w sieci publicznej gra nie powinna być otwarta
  na obcych).
- Protokół bez zmian (8).

## [0.0.4.9] - 2026-12-17

### Naprawiono
- **Znaczniki w nickach i nazwach map** (problem 6): napisy w grze rozumieją znaczniki w nawiasach ostrych
  (np. `<red>`, `<scale:5>`), więc nick albo nazwa mapy z `<` i `>` mogły zmienić kolor i rozmiar napisu nad
  misiem, tabeli wyników, listy zdarzeń, HUD-u, paska pobierania mapy i listy serwerów. Teraz znaki `<` i `>`
  są usuwane:
  - z nicków – na serwerze (każdy nick od gracza i przy zmianie nazwy) i w grze (własny nick w ustawieniach);
  - z nazwy i autora mapy przy jej wczytaniu (pliki map, mapy pobrane z serwera, głosowanie na mapę)
    i z nazwy w pasku pobierania mapy;
  - z nazwy komputera, nazwy mapy i wersji gry na liście serwerów.
  Np. nick `<red>Zły` staje się `redZły`. Mapa, której nazwa po oczyszczeniu jest pusta, nazywa się „Bez nazwy”.
- Protokół bez zmian (8).

## [0.0.4.8] - 2026-12-17

### Zmieniono
- **Kroki o 30% ciszej** – kroki innych misiów i własne (uwaga po 0.0.4.7: dalej za głośno).
- **Nowy dźwięk kroków: miękkie tupnięcie** zamiast sztucznie brzmiącego „człap”. Zamiast tonów i filtrów
  z rezonansem – sam przytłumiony szum, jak prawdziwe uderzenie miękkiej łapy: głuche „tup”, krótkie
  osiadanie poduszki łapy i ledwie słyszalny szelest futra. **5 odmian** (`dzwieki/krok1–5.wav`), każda
  trochę inna, plus lekko zmienna wysokość – kroki mniej się powtarzają. Większość dźwięku w paśmie
  ok. 0,2–0,9 kHz (bez dudnienia poniżej 150 Hz).
- Protokół bez zmian (8).

## [0.0.4.7] - 2026-12-17

### Zmieniono
- **Człapanie dopracowane** (uwagi po 0.0.4.6):
  - **tempo kroków pasuje do dźwięku**: misie stawiają dłuższe, spokojniejsze kroki (w biegu 4,5 kroku na
    sekundę zamiast ok. 7 – nogi nie przebierają już tak szybko), a „człap” słychać przy **każdym** postawieniu
    łapy, dokładnie w rytm ruchu nóg;
  - **nowy, miękki dźwięk tuptania**: dwa przytłumione stuknięcia – pięta i zaraz po niej poduszka łapy –
    z łagodnym początkiem (bez trzasku) i niskim „bum” pod spodem; większość dźwięku w paśmie ok. 0,25–0,8 kHz.

### Dodano
- **Słychać też własne kroki** – ciszej niż kroki innych misiów (mniej więcej o połowę), żeby nie męczyły
  i nie zagłuszały cudzych; także przy lądowaniu po skoku. Głośność: stała `OWN_STEP_VOLUME` w `client.py`.
- Sprawdzone pod Xvfb na mapie Miodowa Wieża z 10 botami: własne i cudze kroki słychać na parterze,
  na piętrze i na schodach; własny „człap” co ok. 0,22 s w biegu.
- Protokół bez zmian (8).

## [0.0.4.6] - 2026-12-17

### Zmieniono
- **Człapanie wolniejsze i niższe** (uwaga po 0.0.4.5: za szybkie i za wysokie tony):
  - „człap” słychać raz na pełny krok misia (co drugie postawienie łapy) – w biegu ok. 3,6 razy na sekundę
    zamiast ok. 7;
  - dźwięk kroków jest niższy (ok. 0,3–0,9 kHz zamiast 0,5–1,7 kHz), trochę dłuższy i bardziej miękki,
    z cichym „bum” łapy pod spodem. Głośność i zasięg (15 kratek) bez zmian.
- Protokół bez zmian (8).

## [0.0.4.5] - 2026-12-17

### Dodano
- **Ciche człapanie misiów** – gdy inny miś (gracz albo bot) idzie albo biegnie w pobliżu, przy każdym kroku
  słychać miękkie „człap” jego łapy; po skoku – przy lądowaniu. Dzięki temu słychać, że ktoś się zbliża.
  - Kroki są **ciche**: przy samym misiu mniej więcej o połowę ciszej niż jego strzał, dalej coraz ciszej,
    a dalej niż ok. **15 kratek** nie słychać ich wcale. Własnych kroków nie słychać.
  - Trzy odmiany dźwięku (`dzwieki/krok1–3.wav`, z `dzwieki.py`) i lekko zmienna wysokość – człapanie nie jest
    monotonne. Stojący miś i miś, który ledwo się porusza, nie człapią.
  - Głośność i zasięg ustawiają stałe `STEP_VOLUME` i `STEP_RANGE` w `client.py`.
- Sprawdzone: gra pod Xvfb z serwerem i 6 botami (kroki botów wykrywane w rytm animacji nóg, głośność maleje
  do zera z odległością).

### Zmieniono
- Protokół bez zmian (8) – gra 0.0.4.5 działa z serwerem 0.0.4.4.

## [0.0.4.4] - 2026-12-17

### Dodano
- **Głosowanie po zakończeniu rundy** (plan 3 z `Problemy_do_rozwiazania.md`):
  - po wygranej rundzie przez 3 s widać napis o zwycięzcy, a potem gracze głosują klawiszami **1–4**
    **na następną mapę** – serwer losuje 4 mapy spośród wszystkich swoich map (obecna też może się trafić);
  - potem **na tryb gry** – do wyboru tylko tryby, które zwycięska mapa obsługuje (pole `modes` z formatu
    mapy 2); gdy mapa obsługuje jeden tryb, tego głosowania nie ma;
  - każde głosowanie trwa najwyżej **5 s** albo kończy się od razu, gdy zagłosują wszyscy gracze; głos można
    zmienić do końca. Wygrywa najwięcej głosów, **remis – losowo** spośród opcji z największą liczbą głosów.
    Gdy nikt nie zagłosuje na mapę – mapa losowana z tych 4; gdy nikt nie zagłosuje na tryb – **tryb się nie
    zmienia**. Boty nie głosują; gdy na serwerze są same boty, głosowania nie ma (nowa runda po 8 s, jak dotąd);
  - na ekranie: okienko z listą, liczbą głosów, czasem do końca i „Zagłosowało: 1 z 2”; nasz wybór na żółto;
  - nowa mapa trafia do graczy tak jak przy wejściu na serwer (ze schowka albo przez pobieranie z paskiem);
    do czasu, aż gracz ją ma, jego miś czeka poza grą i nie jest wyrzucany za bezczynność ani brak odpowiedzi.
- **Koniec rundy w trybie „każdy na każdego”**: wygrywa miś, który pierwszy zdobędzie **15 fragów**
  („Bot-Pluszak wygrywa rundę! (15 fragów)”). Na górze ekranu „Gramy do 15 fragów” i kto prowadzi.
  Limit ustawia się w oknie serwera (suwak „Wygrana po fragach”, 1–50 – ten sam suwak w trybie flag
  ustawia liczbę flag) albo opcją `--fragi`; zapisuje się w `serwer.json` (`"fragi"`).
- Okno serwera pokazuje u góry mapę i tryb, na których serwer gra **teraz** (po głosowaniu mogą być inne niż
  w ustawieniach po lewej – te dalej obowiązują po [Restart]).
- Sprawdzone: test serwera z symulowanym zegarem (koniec rundy po fragach, głosowanie wszystkich = koniec od
  razu, głos ze złym numerem głosowania się nie liczy, zmiana mapy, pobieranie i wejście na nową mapę, wybór
  CTF, remis losowany, same boty bez głosowania), gra pod Xvfb z dwoma graczami (okienko głosowania, zmiana
  mapy na Miodowy Most i trybu na flagi w trakcie gry), okno serwera (suwak fragów/flag, [Restart],
  napis po zmianie trybu) i serwer w konsoli z `--fragi 2`.

### Zmieniono
- **Protokół w wersji 8** – gra 0.0.4.4 nie połączy się z serwerem 0.0.4.3 i starszym (i odwrotnie):
  trzeba zaktualizować grę na wszystkich komputerach.

## [0.0.4.3] - 2026-12-17

### Naprawiono
- **Powrót do gry po awarii bez „ducha” i bez numeru przy nicku** (problem 3 z `Problemy_do_rozwiazania.md`).
  Gdy gra się wysypała albo została zamknięta z Menedżera zadań, serwer nie dostawał wiadomości o wyjściu.
  Po ponownym uruchomieniu gra łączyła się z nowego portu, więc serwer brał ją za nowego gracza: stary miś
  („duch”) stał jeszcze 5 s w grze, a wracający gracz dostawał nick z numerem („Kasia 2”) i zostawał z nim
  do końca gry. Teraz serwer oddaje wracającemu graczowi jego misia – z wynikiem, drużyną, niesioną flagą
  i miejscem na mapie – gdy:
  - to ta sama gra (ten sam losowy **identyfikator sesji**, który gra wysyła przy wejściu) z tego samego
    komputera – od razu;
  - albo to ten sam komputer (adres IP) i ten sam nick, a ze starej gry od ponad 1 s nic nie przychodzi
    (działa też z gry w starszej wersji). Dwie działające gry z tym samym nickiem na jednym komputerze
    dalej są dwoma graczami („Kasia” i „Kasia 2”).
- **Nick z numerem wraca do zwykłego**, gdy gracz o tym nicku wyjdzie z gry albo straci połączenie
  („Kasia 2 odzyskuje swój nick: Kasia”).
- Sprawdzone: serwer z botami i miś testowy zabity w trakcie gry (`kill -9`) i uruchomiony ponownie po 1,5 s
  – w dzienniku „Gumiś wraca do gry”, bez „Gumiś 2”; oraz test serwera z symulowanym zegarem (przejęcie po
  ciszy, ten sam identyfikator sesji, inny komputer z tym samym nickiem, żywa druga gra, odzyskanie nicku).

### Zmieniono
- Protokół bez zmian (**wersja 7**) – można grać razem z wersjami 0.0.3.10–0.0.4.2 (identyfikator sesji
  to dodatkowe pole, które starsze serwery pomijają).

## [0.0.4.2] - 2026-12-17

### Naprawiono
- **Nick nad misiem zmienia się razem z nazwą** (problem 2 z `Problemy_do_rozwiazania.md`). Gdy gracz
  zmienił nazwę w menu Esc (albo serwer dopisał mu numer), napis nad jego misiem zostawał stary – nowy nick
  był tylko w tabeli pod Tab i w zdarzeniach, a nad misiem pojawiał się dopiero, gdy miś zniknął z gry
  i wrócił. Teraz gra pamięta nick na napisie i gdy serwer przyśle inny, od razu go podmienia. Napis jest
  budowany od nowa tylko przy zmianie nazwy, a nie w każdej klatce.
- Sprawdzone w grze: miś testowy wszedł jako „Stary Miś” i po chwili zmienił nazwę na „Nowy Kudłacz” –
  napis nad nim zmienił się w tej samej chwili (raz, bez ponownego budowania w kolejnych klatkach).

### Zmieniono
- Protokół bez zmian (**wersja 7**) – można grać razem z wersjami 0.0.3.10–0.0.4.1 (u gracza ze starszą
  wersją nicki nad misiami dalej odświeżają się po staremu).

## [0.0.4.1] - 2026-12-17

### Naprawiono
- **Boty w trybie flag nie zatrzymują już serwera** (problem 1 z `Problemy_do_rozwiazania.md`).
  Gdy flaga leżała tam, gdzie boty nie dojdą (np. na podwyższeniu o 2 poziomy – boty nie skaczą), każdy bot
  w każdym ticku szukał do niej drogi od nowa i tick trwał ok. 110 ms zamiast najwyżej 33 ms – serwer robił
  ok. 9 ticków na sekundę i gra mocno lagowała. Do tego wszystkie boty przeliczały drogę w tym samym ticku,
  więc na dużych mapach co pół sekundy serwer stał ok. 100 ms i misie szarpały. Teraz:
  - bot, który nie może dojść do celu, sprawdza to znowu dopiero przy następnym planowaniu (co ok. 0,5 s),
    a nie w każdym ticku;
  - boty planują drogę w różnych tickach (pierwsze planowanie w losowej chwili, potem co 0,4–0,6 s);
  - drogę liczy się na **grafie mapy** budowanym raz przy starcie serwera, a **mapa odległości od celu**
    (flagi, bazy, ostatnie cele) jest zapamiętana i wspólna dla wszystkich botów – 16 botów biegnących
    po tę samą flagę to jedno przejście po mapie zamiast szesnastu. Nawet bez tej pamięci szukanie drogi
    jest ok. 5 razy szybsze. Drogi są tak samo krótkie jak wcześniej (sprawdzone na 300 losowych parach
    miejsc na każdej mapie).
- **Pomiary** (16 botów, zegar gry symulowany, 600 ticków; na tick serwer ma 33 ms):

  | Mapa, tryb | 0.0.4.0: średnio / 95% / najdłuższy | 0.0.4.1: średnio / 95% / najdłuższy |
  |---|---|---|
  | Biegajnik 64-64, flagi | 6,5 / 83 / 118 ms | 0,2 / 0,6 / 2,1 ms |
  | Miodowe pola 50-40, flagi | 2,3 / 18 / 50 ms | 0,2 / 0,5 / 1,1 ms |
  | Podniesienie 32-21, flagi | 1,7 / 8,5 / 44 ms | 0,3 / 0,5 / 3,1 ms |
  | Smaczne popołudnie II 41-41, flagi | 1,8 / 12 / 46 ms | 0,3 / 0,8 / 1,5 ms |
  | Wielki las 64-64, każdy na każdego | 1,2 / 5,2 / 48 ms | 0,3 / 0,8 / 16 ms |
  | Biegajnik 64-64, flaga w miejscu, do którego boty nie dojdą | **109 / 113 / 127 ms** | 0,1 / 0,1 / 0,2 ms |
  | Podniesienie 32-21, flaga w miejscu, do którego boty nie dojdą | 48 / 48 / 50 ms | 0,1 / 0,1 / 0,3 ms |

  W 3-minutowych meczach botów wyniki są podobne jak przed zmianą (porwania flag, przechwycenia, fragi).

### Dodano
- **Nowa mapa „Smaczne popołudnie II 41-41”** od autora gry (parter i piętro 1, tryby: flagi i każdy
  na każdego). Jest też przykładem w edytorze map. Boty zdobywają na niej flagi.

### Zmieniono
- Gdy serwer na chwilę nie nadąży (np. komputer czymś zajęty), zaległe ticki liczy od razu, ale stan gry
  wysyła graczom **raz**, a nie serią kilku paczek naraz.
- Protokół bez zmian (**wersja 7**) – można grać razem z wersjami 0.0.3.10 i 0.0.4.0.

## [0.0.4.0] - 2026-12-17

Wyższy poziom wersji: rozwiązane są już wszystkie poważne (🔴 i 🟠) problemy z przeglądu kodu
(`Problemy_do_rozwiazania.md`). Zostały tylko drobne porządki i sprawy na grę przez internet.

### Naprawiono
- **Folder „Moje mapy” przy instalacji „dla wszystkich”.** Instalator zakładał `Dokumenty\MiskiLL\mapy`
  w Dokumentach osoby, która wpisała hasło administratora (np. rodzica), a nie dziecka, które gra – skrót
  „Moje mapy” prowadził do cudzego folderu i zapisana mapa nie pojawiała się w grze. Teraz folder zakłada
  **sama gra i serwer przy starcie**, zawsze na koncie, na którym są uruchomione.

### Zmieniono
- Skróty w menu Start **„Moje mapy”** i **„Edytor map”** uruchamiają serwer z parametrem
  (`MiskiLL-Serwer.exe --otworz-mapy` / `--edytor`): najpierw zakłada on folder „Moje mapy” osoby, która
  kliknęła, a potem otwiera go w Eksploratorze (albo edytor w przeglądarce) i od razu się kończy – okno
  serwera się nie pokazuje.
- Instalator nie tworzy już żadnych folderów w Dokumentach i ma z powrotem włączone ostrzeżenie Inno Setup
  o folderach użytkownika (`UsedUserAreasWarning`). Mapy zapisane wcześniej zostają na miejscu.
- Edytor map podpowiada skrót „Moje mapy” przy zapisie mapy.
- Protokół bez zmian (**wersja 7**) – można grać razem z wersją 0.0.3.10.

## [0.0.3.10] - 2026-12-17

### Dodano
- **Blokowanie po adresie IP** – dla graczy, którzy notorycznie łamią zasady i wracają pod nowymi nickami.
  Kliknięcie gracza na liście w oknie serwera pyta, co zablokować: **nick**, **IP** albo **nick i IP**.
  Komputer z zablokowanym adresem od razu wylatuje z gry i nie wejdzie pod żadną nazwą; widzi duży napis
  „Ten komputer ma zakaz gry na tym serwerze!” (w menu: „Wybierz inny serwer.”). Serwer nie wysyła mu
  nawet mapy. Gdy adres zostanie odblokowany, gra sama wchodzi z powrotem.
- **Baza zablokowanych IP** w `zablokowane_ip.json` (obok `zablokowane.json`, zapamiętana na stałe).
  Przycisk „Zablokowane IP” w oknie serwera: lista adresów z nickiem gracza z chwili blokady i datą,
  „Odblokuj” przy każdym, pole do dopisania adresu ręcznie (jeden adres albo sieć, np. `192.168.1.0/24`).
- Lista graczy w oknie serwera ma kolumnę z adresem IP każdego człowieka.
- Komendy konsoli serwera: `zablokujip <nr albo adres>`, `odblokujip <adres>`, `zablokowaneip`.
- Dziennik serwera: „Adres IP … zablokowany (gracz „…”)”, „… wylatuje z gry (zablokowany adres IP)”,
  a próby wejścia z zablokowanego adresu – najwyżej raz na 30 s.

### Zmieniono
- Adresu komputera z serwerem (i `127.0.0.1`) nie da się zablokować – gra na tym samym komputerze
  też by nie weszła. Przycisk „Zablokuj IP” jest wtedy wyszarzony.
- Protokół bez zmian (**wersja 7**). Starsza gra (0.0.3.9 i wcześniejsze) z zablokowanym adresem też nie wejdzie,
  ale pokaże tylko „Serwer odrzucił połączenie: Ten komputer ma zakaz gry na tym serwerze!”.

## [0.0.3.9] - 2026-12-17

### Dodano
- **Wyrzucanie nieaktywnych graczy.** Kto przez **30 sekund** się nie rusza (nie chodzi, nie skacze,
  nie obraca się i nie strzela), wylatuje z rozgrywki. To nie blokada: wyrzucony widzi napis
  „Twój miś za długo stał bez ruchu. Wyleciałeś z gry. Kliknij, by wrócić.” i po kliknięciu w okno
  gry łączy się od nowa (wchodzi jak nowy gracz, z zerowym wynikiem). Gra sama już się nie łączy,
  więc zostawiony komputer nie wraca do gry.
- Czas, gdy miś leży i czeka na odrodzenie, oraz przerwa po wygranej rundzie się nie liczą.
  Po odrodzeniu odliczanie zaczyna się od nowa. Boty nie są wyrzucane, a miejsce wyrzuconego
  zajmuje bot (jak po wyjściu gracza). Wyrzucony z flagą upuszcza ją.
- W dzienniku serwera i w zdarzeniach gry: „Miś wylatuje z gry – nie ruszał się przez 30 s”.
- Opcja serwera `--bezczynnosc S` (domyślnie 30; `0` = nie wyrzucaj).

### Zmieniono
- Protokół bez zmian (**wersja 7**). Starsza gra (0.0.3.8) też zostanie wyrzucona, ale pokaże tylko
  „Serwer odrzucił połączenie” i po kilku sekundach sama wejdzie z powrotem.

## [0.0.3.8] - 2026-12-16

### Dodano
- **Trzy nowe mapy** od autora gry: „Biegajnik 64-64”, „Miodowe pola 50-40” (obie w formacie 1 – sam parter)
  i „Podniesienie 32-21” (parter, piętro 1 i piętro 2). Sprawdzone w obu trybach: wczytują się, boty grają,
  zdobywają flagi i chodzą po wszystkich piętrach. Są też przykładami w edytorze map.
- **Nicki bez powtórzeń.** Gdy ktoś już gra pod tym nickiem (albo prawie takim samym), serwer dopisuje numer:
  „Miś”, „Miś 2”, „Miś 3”. Zdarzenie w grze mówi, pod jakim nickiem gracz wszedł.
- **„Bot-” tylko dla botów.** Człowiek, który nazwie się „Bot-Panda”, gra jako „Panda”.
- **Komendy w konsoli serwera** (`--konsola`): `lista`, `zablokuj <nr albo nick>`, `odblokuj <nick>`,
  `zablokowane`, `pomoc`.

### Zmieniono
- **Blokada nicków trudniejsza do obejścia** (problem 13). Nie pomagają już: kropki i inne znaki, liczba na końcu,
  pominięte ogonki, powtórzone litery („Złyyy”), cyfry udające litery („Z1y M1ś”) ani litery z cyrylicy i greki
  wyglądające jak łacińskie. Zablokowanie nicku wyrzuca tylko gracza z dokładnie tym nickiem;
  podobne nicki nie wejdą już do gry.
- Pierwsze uruchomienie serwera startuje na „Leśnej Polanie 32-21” (lista map jest alfabetyczna,
  więc „mapą nr 1” zostałby teraz duży „Biegajnik”).
- Protokół bez zmian (**wersja 7**).

## [0.0.3.7] - 2026-12-16

### Zmieniono
- **Mapy o tej samej nazwie pliku już się nie mylą** (problem 14). Serwer zapamiętuje mapę razem
  z folderem: `plik.json` (mapy dołączone do gry), `moje/plik.json` („Moje mapy”), `pobrane/plik.json`
  (mapy pobrane z innych serwerów). Wcześniej przerobiona `lesna_polana_32_21.json` w „Moich mapach”
  była na liście, ale serwer i tak wczytywał tę z folderu gry.
- Na liście map w oknie serwera (i w trybie konsoli) mapy z „Moich map” mają dopisek **„(moja)”**,
  a pobrane – **„(pobrana)”**.
- `--mapa` rozumie te przedrostki (`--mapa moje/lesna_polana_32_21`). Stare ustawienia serwera
  (sama nazwa pliku) działają jak dawniej i są przy następnym zapisie zamieniane na nowy zapis.
- Naprawiono (z 0.0.3.6): po ponownym uruchomieniu serwera wybrana mapa „(pobrana)” zamieniała się na mapę nr 1.
- Protokół bez zmian (**wersja 7**).

## [0.0.3.6] - 2026-12-16

### Dodano
- **Rozpowszechnianie map.** Mapa pobrana z cudzego serwera jest zapisywana także w
  `Dokumenty\MiskiLL\mapy\pobrane` (folder „Moje mapy”, podfolder „pobrane”). Okno serwera pokazuje ją
  na liście map z dopiskiem **„(pobrana)”** – można od razu postawić z nią własny serwer, a gracze
  pobiorą ją od niego. Tak fajna mapa „rozchodzi się” po wszystkich komputerach w domu.
- Gdy autor poprawi mapę (ta sama nazwa), nowa wersja zastępuje starszą w folderze „pobrane”.
  Mapy, które są już w folderze gry albo w „Moich mapach”, nie są kopiowane drugi raz.
- Mapy pobrane wcześniej (do 0.0.3.5 leżały tylko w schowku `%APPDATA%\MiskiLL\mapy_pobrane`)
  są kopiowane do „pobrane” raz, przy pierwszym otwarciu listy map w oknie serwera.
  Mapę usuniętą z folderu „pobrane” gra skopiuje ponownie dopiero, gdy znowu pobierze ją z serwera.

### Zmieniono
- Ustawienia serwera zapamiętują pobraną mapę jako `pobrane/plik.json` – nie myli się z mapą
  dołączoną do gry o tej samej nazwie pliku. Działa też `--mapa pobrane/plik.json`.
- Protokół bez zmian (**wersja 7**).

## [0.0.3.5] - 2026-12-16

### Zmieniono
- **Gra nie psuje się, gdy zmieni się godzina na komputerze** (problem 12). Serwer, boty i gra odmierzają
  czas zegarem, który zawsze idzie równo do przodu (`common.clock` = `time.perf_counter`), a nie godziną
  systemową (`time.time()`). Wcześniej, gdy Windows zsynchronizował zegar albo ktoś go przestawił,
  misie mogły nie wracać do gry (zegar cofnięty), flagi i odrodzenia działały naraz (zegar do przodu),
  a gra mogła uznać, że serwer milczy. Godzina w dzienniku serwera zostaje prawdziwa.
- Naprawiono (z 0.0.3.4): serwer na tym samym komputerze był liczony jako „inny serwer w sieci”,
  gdy gra łączyła się przez 127.0.0.1. Podpowiedź „Esc – inne serwery w sieci” jest teraz w drugiej
  linijce, żeby nie zasłaniała wyniku drużyn.
- Protokół bez zmian (**wersja 7**).

## [0.0.3.4] - 2026-12-16

### Dodano
- **Lista serwerów w menu Esc** (problem 10). Gra słucha serwerów w sieci przez cały czas i pokazuje je
  w menu: nazwa komputera, mapa, tryb i liczba misiów. Obecny serwer jest na zielono („Teraz:”).
  Kliknięcie innego serwera przełącza grę na niego; wybór jest zapamiętywany (`last_server` w ustawieniach)
  i przy następnym starcie gra łączy się z nim, jeśli jest w sieci.
- Serwer w innej wersji gry jest na liście oznaczony na czerwono („wersja … – inna niż Twoja gra”) –
  gra nie łączy się z nim sama i po kliknięciu wyjaśnia, że trzeba mieć tę samą wersję.
- Gdy przy starcie nie ma żadnego serwera, gra szuka dalej i sama połączy się z pierwszym zgodnym,
  który się pojawi (wcześniej trzeba było włączyć grę jeszcze raz).
- Nowy plik `siec.py` (wyszukiwanie serwerów).

### Zmieniono
- Serwer rozgłasza się na **255.255.255.255 i na adres rozgłoszeniowy każdej karty sieciowej**
  (np. 192.168.1.255). Na Windowsie z kilkoma kartami (VirtualBox, VPN, Hyper-V) gra „nie widziała” serwera,
  bo 255.255.255.255 wychodził tylko jedną kartą. Lista kart odświeża się co 15 s.
- Beacon serwera ma nowe pola: `pv` (wersja protokołu), `h` (nazwa komputera) i `id` (ten sam serwer
  usłyszany przez dwie karty to jedna pozycja na liście). Starsze serwery (bez `pv`) gra rozpoznaje po numerze wersji.
- Gra nie bierze już pierwszego usłyszanego serwera: zbiera wszystkie i wybiera ostatnio używany
  albo pierwszy zgodny z jej wersją.
- Protokół gry bez zmian (**wersja 7**) – gra 0.0.3.4 gra na serwerach 0.0.3.1–0.0.3.3 (widzi je na liście),
  a starsze gry znajdują serwer 0.0.3.4 jak dawniej.

## [0.0.3.3] - 2026-12-16

### Zmieniono
- **Zły pakiet od serwera nie wysypuje już gry** (problem 8). Gdy w wiadomości brakuje pola albo jest
  w nim coś dziwnego (tekst zamiast liczby, „NaN”, nieznana drużyna, zły stan flagi…), gra pomija tylko
  ten jeden pakiet i gra dalej – następny stan przychodzi za 1/30 sekundy. Wcześniej gra się zamykała.
- Stan gry jest najpierw sprawdzany w całości, a dopiero potem używany, więc zły pakiet nie zostawia
  „połowy” zmian (np. misia bez pozycji, który psułby każdą następną klatkę).
- Gra wypisuje w konsoli kilka pierwszych pominiętych pakietów (potem co setny), żeby łatwo znaleźć przyczynę.
- Uszkodzona mapa od serwera (dowolny błąd w pliku) daje komunikat „Serwer przysłał błędną mapę” zamiast błędu gry.
- Protokół bez zmian (**wersja 7**) – gra 0.0.3.3 działa z serwerem 0.0.3.1 i 0.0.3.2.

## [0.0.3.2] - 2026-12-16

### Zmieniono
- **Gra przyjmuje pakiety tylko od swojego serwera** (problem 7). Wcześniej dowolny komputer w sieci
  mógł wysłać graczowi fałszywy stan gry, „restart” albo blokadę nicku („Widzę Cię!!!”). Teraz adres
  serwera jest zamieniany na numer IP raz, przy starcie, a pakiety z innych adresów są pomijane.
- Gdy w `--host` podano nazwę komputera (np. `--host pokoj-tata`), gra też ją zamienia na IP raz.
  Jeśli takiego komputera nie ma w sieci, gra pisze „Nie mogę znaleźć komputera … – próbuję dalej...”
  i próbuje ponownie co 3 sekundy.
- Protokół bez zmian (**wersja 7**) – gra 0.0.3.2 działa z serwerem 0.0.3.1 i odwrotnie.

## [0.0.3.1] - 2026-12-16

### Dodano
- **Piętro 2.** Mapa może mieć parter, piętro 1 i piętro 2 (każde 3 m wyżej). Na piętro 2 wchodzi się
  schodami z piętra 1 (poziomy 1…6 na piętrze 1 – tak samo jak z parteru na piętro 1). Ruch, skoki pod
  stropem, strzały przez dziury, boty i flagi działają na wszystkich trzech poziomach.
- Edytor map: trzecia zakładka **„Piętro 2”** (klawisz `P` przełącza po kolei parter → piętro 1 → piętro 2).
  Na piętrze 2 w pustych kratkach widać schody z piętra 1. Kreski na niższym piętrze pokazują strop wyższego.
  Sprawdzanie mapy liczy osobno każde piętro (czy da się wejść, czy pod stropem miś się mieści).
  Podgląd 3D pokazuje piętra do edytowanego włącznie albo wszystkie („pokaż wyższe piętra”).
- Nowa mapa **„Miodowa Wieża 32-21”**: jak „Miodowy Most”, ale most jest schodami na piętro 2,
  a po bokach szczytu są cztery „gniazda” na miodowych filarach – z nich widać bazy flag.
- Boty na mapach z piętrami losują cel wędrówki najpierw po piętrach (mniejsze piętra też odwiedzają).

### Zmieniono
- Murek (ściana bez wyższego piętra nad sobą) działa też na piętrze 1: kończy się 1 m nad podłogą piętra 2.
- Naprawiono: miś (albo bot) mógł przeskoczyć nad murkiem z wyższego poziomu i spaść do środka ściany.
  Teraz murek blokuje ruch także z góry.
- Format mapy dalej **2** (lista pięter może mieć 3 elementy). Gra 0.0.3.0 odrzuci mapę z piętrem 2
  komunikatem „mapa ma 3 poziomy…”; mapy z 0.0.3.0 działają w 0.0.3.1 bez zmian.
- Protokół: **wersja 7** – gra i serwer muszą być w wersji 0.0.3.1.
- Na starych mapach (bez pięter) rozgrywka dalej identyczna co do bitu jak w 0.0.2.7.
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.3.1.

## [0.0.3.0] - 2026-12-16

### Dodano
- **Mapy z parterem i piętrem 1.** Piętro leży na wysokości poziomu 6 parteru (3 m), więc schody z parteru
  (poziomy 1, 2, … 6) prowadzą prosto na nie. Pod piętrem jest prawdziwa przestrzeń: pod mostem i pod balkonem
  da się przejść, a dwa misie mogą stać jeden nad drugim.
- Ruch, grawitacja i skoki na piętrach: podłoga pod misiem to najbliższa podłoga pod stopami (parter albo
  piętro), z krawędzi piętra i przez dziury można spaść, a głowa zatrzymuje się na stropie (skok pod stropem).
- Strzały w 3D z piętrami: kulka zatrzymuje się na stropie od dołu i od góry, a przelatuje przez otwory
  (dziury, schody) i ponad murkami – z piętra można strzelać w dół, z parteru w górę.
- Boty na piętrach: szukanie drogi po kratkach **i piętrach** (wchodzenie po schodach, zeskakiwanie),
  wędrówka po parterze i po piętrze, pościg za celem na inne piętro, flagi na piętrze.
- Ściana parteru, nad którą nie ma piętra, kończy się **murkiem 1 m nad podłogą piętra**: z góry widać cały
  parter, a na murek nie da się wejść ani wskoczyć. Ściany postawione na piętrze idą do góry. Ściana parteru
  pod piętrem kończy się pod stropem (wygląda jak filar).
- **Edytor map: zakładki „Parter” i „Piętro 1”** (klawisz `P`). Każde piętro maluje się osobno; na piętrze
  jest narzędzie „Pusto (dziura)”, a w pustych kratkach widać tylko schody z parteru (`↑` = górny stopień –
  wejście na piętro). Na parterze kreski pokazują, gdzie nad głową jest strop. Podgląd 3D pokazuje piętro
  (można je ukryć).
- Edytor i serwer sprawdzają mapę z piętrem: czy z każdego startu da się dojść do flag także po schodach,
  czy starty i flagi nie są pod za niskim stropem, czy na całe piętro da się wejść i czy pod stropem
  miś się mieści (podłoga parteru najwyżej na poziomie 2).
- **Tryby gry w pliku mapy** (`"modes"`): w edytorze zaznacza się, do jakich trybów nadaje się mapa
  („każdy na każdego” zawsze, „przechwytywanie flagi” do wyboru). Serwer nie uruchomi trybu flagi na mapie,
  która nie jest do niego oznaczona. Stare mapy dostają tryby same (z flagami B i P → także flaga).
- Nowy rodzaj podłogi **deski** (na parterze i na piętrze; na piętrze domyślny).
- Nowa mapa **„Miodowy Most 32-21”** – pierwsza z piętrem: schody przy obu bazach, platformy nad środkiem
  mapy, most między nimi z podwyższeniem i filary z plastrów miodu.

### Zmieniono
- **Format mapy w wersji 2** (problem 4 z listy): `"version": 2`, lista pięter `"stories"` (parter, piętro 1)
  i tryby `"modes"`. Gra, serwer i edytor **sprawdzają wersję**: mapa z formatu nowszego niż gra jest
  odrzucana komunikatem „ta mapa jest z nowszej wersji gry – zaktualizuj Miśki LL”, zamiast wczytać ją po
  cichu bez pięter. Mapy w formacie 1 (do 0.0.2.7) dalej się wczytują – jako sam parter. Edytor zapisuje
  zawsze format 2. Starsze wersje gry nie wczytają mapy w formacie 2 (zgłoszą błąd zamiast ją spłaszczyć).
- Punkty odrodzenia i bazy flag mają wysokość (`x, y, z`), flaga w stanie gry też (`"z"`); flagę podnosi
  tylko miś z tego samego piętra.
- Pszczółki latają też przy plastrach miodu na piętrze i nie wlatują w strop.
- Rozgrywka na starych mapach się nie zmieniła: symulacja (serwer + 8 botów, 3 mapy, CTF i każdy na każdego,
  120 s gry każda) daje co do bitu ten sam przebieg co w 0.0.2.7; ruch, podłoga, strzały i drogi sprawdzone
  na 60 000 losowych próbach – identyczne.
- Protokół: **wersja 6** (mapy w formacie 2, flagi z wysokością) – gra i serwer muszą być w wersji 0.0.3.0.
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.3.0.

## [0.0.2.7] - 2026-12-16

### Dodano
- **Pasek postępu pobierania mapy** na dole ekranu z napisem „Trwa pobieranie nowej mapy... „nazwa” 42%”.
  Widać go, gdy gra pobiera od serwera mapę, której jeszcze nie ma (pierwsze wejście albo [Restart]
  z nową mapą); po pobraniu pełny pasek zostaje jeszcze na 0,8 s, żeby było widać, że się udało.

### Zmieniono
- Po ponownym połączeniu (np. [Restart] serwera) znikają zdarzenia z poprzedniej gry w prawym górnym rogu.
- Protokół bez zmian (5) – gra 0.0.2.7 łączy się z serwerem 0.0.2.6 i odwrotnie.
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.2.7.

## [0.0.2.6] - 2026-12-16

### Zmieniono
- **Mapa pobierana od serwera tylko wtedy, gdy jest nowa.** Serwer nie wysyła już całej mapy w powitaniu
  (dla mapy 64×64 to było 13 KB w jednym pakiecie UDP, czyli ok. 9 fragmentów IP). Zamiast tego podaje
  nazwę mapy i **skrót SHA-256** jej zawartości. Gra szuka mapy z tym skrótem w schowku
  `%APPDATA%\MiskiLL\mapy_pobrane` (Linux: `~/.config/miskill/mapy_pobrane`), w folderach map i wśród mapy
  wbudowanej. Jeśli ją ma – od razu wchodzi do gry. Jeśli nie – pobiera ją w kawałkach (mapa spakowana zlib,
  po 900 bajtów, każdy kawałek w jednym pakiecie), co 0,25 s prosi o brakujące, sprawdza skrót i zapisuje mapę
  w schowku. Podczas pobierania gra pokazuje „Pobieram mapę … %”.
- Identyfikatorem mapy jest skrót zawartości, a nie nazwa: mapa poprawiona w edytorze pod tą samą nazwą jest
  dla gry nową mapą i zostanie pobrana, więc gracz i serwer zawsze grają na tej samej wersji.
- Miś wchodzi do gry (i pojawia się na liście graczy) dopiero, gdy ma mapę – nikt nie strzela do pobierającego.
- Po [Restart] z inną mapą gra pobiera nową mapę (albo bierze ją ze schowka); z tą samą mapą wchodzi od razu.
- W schowku zostaje 100 ostatnio używanych map; starsze są kasowane.
- Serwer wypisuje w dzienniku początek skrótu mapy. `bot.py` też pobiera mapę w kawałkach.
- Protokół: **wersja 5** (nowe wiadomości `map`, `mapget`, `mapcz`; `hello` niesie skrót mapy) – gra 0.0.2.6
  i serwer 0.0.2.6 muszą być w tej samej wersji.
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.2.6.

## [0.0.2.5] - 2026-12-16

### Zmieniono
- **Mapa jako obiekt zamiast wspólnej, podmienianej zmiennej** (przygotowanie pod mapy z piętrem).
  W `common.py` nie ma już globalnych `MAP`, `SPAWN_POINTS`, `TEAM_SPAWNS`, `FLAG_BASES` ani `set_map()`.
  Ruch z kolizjami, wysokość podłogi, raycast, lot pocisku i szukanie drogi (BFS) są metodami klasy
  `GameMap`, a punkty odrodzenia i bazy flag – jej polami (`spawn_points`, `team_spawns`, `flag_bases`).
  Serwer (`GameServer(port, mapa, …)`), boty w serwerze, boty testowe (`bot.py`) i gra korzystają
  z własnego obiektu mapy.
- `mapa.problems()` sprawdza mapę bezpośrednio na jej obiekcie – niczego już nie podmienia.
- Okno serwera sprawdza wybraną mapę przy [Restart] **bez blokady**: serwer gra w tym czasie dalej
  i nie może trafić na „cudzą” mapę. Blokada została tylko przy odczycie listy graczy i blokowaniu nicków.
- Rozgrywka się nie zmieniła: symulacja (serwer + boty + „gracz”, wszystkie mapy, CTF i każdy na każdego,
  100 s gry każda) daje co do bitu ten sam przebieg co w 0.0.2.4. Protokół bez zmian (4).
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.2.5.

### Naprawiono
- Serwer nie wysypie się przy starcie w trybie każdy na każdego na mapie bez baz z flagami
  (wcześniej szukał baz flag zawsze, także gdy tryb ich nie używa).

## [0.0.2.4] - 2026-12-16

### Naprawiono
- **Dwa serwery na tym samym porcie (Windows).** Gniazdo gry używało `SO_REUSEADDR`, przez co na Windows
  drugi serwer (np. „Serwer gry” kliknięty dwa razy w menu Start) startował bez błędu na tym samym
  porcie, a pakiety graczy rozjeżdżały się losowo między oba serwery. Teraz gniazdo jest zajmowane
  na wyłączność (Windows: `SO_EXCLUSIVEADDRUSE`; `SO_REUSEADDR` usunięte – dla UDP niepotrzebne,
  a na Linuksie też pozwalało na dwa serwery). Gdy port trzyma inny program, okno serwera naprawdę
  pokazuje „Port … jest zajęty”.

### Dodano
- **Tylko jedna kopia serwera.** Drugie uruchomienie serwera na tym samym komputerze i porcie pokazuje
  okienko „Serwer już działa” i (na Windows) wysuwa na wierzch okno serwera, który już działa.
  W trybie `--konsola` zamiast okienka jest napis. Działa na Windows (nazwany mutex) i na Linuksie
  (blokada pliku). Serwery na różnych portach (`--port`) mogą działać obok siebie.

### Zmieniono
- `edytor_map.html` przebudowany dla tej wersji, wersja zapasowa w `MiskiLL.iss` = 0.0.2.4.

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
- **Nazwa gry: „Miśki LL”** – gra jest dla dzieci.
  Nazwa zmieniona w oknie gry, menu, logach serwera, edytorze map, metryczce plików i dokumentach.
- Pliki programu mają nazwy bez polskich znaków i spacji: `MiskiLL.exe` (gra) i `MiskiLL-Serwer.exe`;
  w menu Start widać pełną nazwę „Miśki LL”. Katalog budowania: `dist\MiskiLL`.
- Ustawienia gracza są teraz w `%APPDATA%\MiskiLL`; przy pierwszym uruchomieniu gra sama
  przenosi je ze starego folderu ustawień.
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
  (Windows: folder w `%APPDATA%`), więc działa też w wersji .exe i nie ginie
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
- Nazwa programu w oknie gry, logach i dokumentach.
- Wersja .exe zawiera już tylko grę i serwer;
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
- Budowanie wersji `.exe` dla Windows: `Buduj_Exe.bat` + plik `.spec` (PyInstaller,
  tryb katalogu). Powstają programy: gra, serwer i boty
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
