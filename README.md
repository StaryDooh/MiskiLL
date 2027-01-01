# Miśki LL

Zręcznościowa gra FPS dla dzieci w sieci lokalnej (LAN), w której rywalizują ze sobą misie:
drużyna misiów brunatnych kontra drużyna misiów polarnych albo każdy na każdego.
Klient w prawdziwym 3D (Ursina / Panda3D), serwer w czystym Pythonie (UDP).
Historia zmian: [CHANGELOG.md](CHANGELOG.md).

![Walka misiów na mapie „Miodowy most”](zrzut_ekranu.png)

**W skrócie:**

- do 16 misiów naraz – ludzie i boty; boty zajmują wolne miejsca, więc da się grać także w pojedynkę,
- cztery tryby: **przechwytywanie flagi**, **walka drużynowa**, **każdy na każdego** i **podkładanie bomby**; po meczu gracze głosują na tryb i mapę,
- sześć broni na kolorowe kulki: psikacz, pompka, szturmak, polewaczka, bazia i snajpa,
- beczułki z miodkiem, które dodają misiowi zdrowia,
- 18 map, część z jednym albo dwoma piętrami, podziemiami i z dachami, po których da się chodzić, i **edytor map** w przeglądarce; nową mapę gracze dostają od serwera sami,
- okno serwera: tryb i pasująca do niego mapa, boty i ich poziom, podział na drużyny, blokowanie graczy,
- gra sama znajduje serwery w sieci lokalnej i pamięta serwery z internetu; instalator dla Windows.

## Instalator (dla graczy)

Prosta instrukcja dla graczy (także dla dzieci) jest w pliku **[`Instrukcja_MiskiLL.pdf`](Instrukcja_MiskiLL.pdf)** – po
instalacji w menu Start: Miśki LL → Instrukcja. Ta sama treść do czytania na GitHubie:
[`Instrukcja_MiskiLL.md`](Instrukcja_MiskiLL.md). Jest w niej też uruchomienie własnego serwera na VPS.

Najprościej: uruchom **`MiskiLL-Instalator-<wersja>.exe`**. Instalator:

- instaluje grę (domyślnie dla wszystkich użytkowników; w okienku można wybrać „tylko dla mnie”, wtedy bez administratora),
- dodaje skróty w menu Start: **Miśki LL**, **Serwer gry**, **Edytor map**, **Instrukcja**, **Aktualizacja** (strona najnowszego wydania na GitHubie), **Zgłoś problem z grą** (zgłoszenia na GitHubie), **Moje mapy**, opcjonalnie na pulpicie,
- może dodać regułę Zapory Windows – dwa pola wyboru: **„Zezwalaj na grę w sieciach prywatnych”** (zaznaczone)
  i **„Zezwalaj na grę w sieciach publicznych”** (odznaczone). Instalacja cicha bez `/TASKS` albo z
  `/TASKS="desktopicon,firewall"` = tylko sieci prywatne. Przy aktualizacji wcześniejsza zgoda na sieci publiczne
  zostaje (zwykła instalacja ma wtedy to pole zaznaczone, cicha jej nie zabiera),
- folderu na własne mapy (`Dokumenty\MiskiLL\mapy`) nie tworzy – zakłada go sama gra albo serwer przy starcie,
  zawsze w Dokumentach osoby, która gra (ważne, gdy grę instaluje rodzic hasłem administratora
  na koncie dziecka). Skróty „Moje mapy” i „Edytor map” uruchamiają `MiskiLL-Serwer.exe --otworz-mapy` / `--edytor`,
  który zakłada folder i otwiera go (albo edytor), bez okna serwera.

**Aktualizacja:** uruchom instalator nowszej wersji. Sam znajdzie zainstalowaną grę, zamknie ją, podmieni pliki
i zostawi ustawienia gracza (`%APPDATA%\MiskiLL`) oraz mapy z `Dokumenty\MiskiLL\mapy`.
Gra zainstalowana instalatorem proponuje nowe wersje sama, patrz [Samoaktualizacja gry](#samoaktualizacja-gry).
Odinstalowanie: „Odinstaluj Miśki LL” w menu Start albo w Ustawieniach Windows.

### Budowanie instalatora

1. Zainstaluj [Inno Setup](https://jrsoftware.org/isdl.php) w wersji 7 (działa też 6.3 lub nowsza).
   Skrypt sam znajdzie kompilator (typowe foldery, rejestr Windows, PATH); można też podać go ręcznie:
   `set ISCC=C:\ścieżka\ISCC.exe` przed uruchomieniem skryptu.
2. Kliknij dwukrotnie **`Buduj_Instalator.bat`** (jeden skrypt do wszystkiego). Użyje zainstalowanego
   Pythona z Ursiną, sprawdzi wersje bibliotek (`sprawdz_biblioteki.py` – według `requirements.txt`
   i `requirements-narzedzia.txt`), a pip uruchomi tylko wtedy, gdy czegoś brakuje albo wersja jest spoza zakresu.
   Potem zbuduje pliki .exe
   w trybie katalogu, a potem instalator z `MiskiLL.iss`. Wynik: `MiskiLL-Instalator-<wersja>.exe` i `MiskiLL-Aktualizacja.json` w głównym folderze projektu.
   Opcja `Buduj_Instalator.bat /bezexe` używa już zbudowanego `dist\MiskiLL`.
3. Numer wersji instalatora jest brany z `wersja.txt`. Przy nowej wersji zmień go tam i w `common.py` (`GAME_VERSION`) –
   skrypt przerwie budowanie, jeśli numery w tych dwóch plikach się różnią. Po przebudowaniu edytora map uruchamia też
   `sprawdz_wersje.py`, który porównuje numer (i dopisek „wersja testowa”) w `common.py`, `wersja.txt`,
   `edytor_map.html` i najnowszym wpisie `CHANGELOG.md`. Można go uruchomić samemu: `python sprawdz_wersje.py`.
   **Nie zmieniaj `AppId` w `MiskiLL.iss`** – po nim instalator rozpoznaje grę do aktualizacji.

### Samoaktualizacja gry

Przy starcie gra pobiera w tle mały plik `MiskiLL-Aktualizacja.json` z najnowszego wydania na GitHubie. Jeśli jest w nim nowsza wersja,
karta wyboru serwera pokazuje listę zmian i przyciski „Aktualizuj”, „Później” i „Pomiń tę wersję”. Bez zgody gracza nic się nie pobiera ani nie
instaluje. Po zgodzie gra pobiera instalator do `%APPDATA%\MiskiLL\aktualizacja`, sprawdza jego rozmiar i sumę SHA-256, zamyka się i uruchamia go
z `/SILENT /uruchomgre=1`. Do pominiętej albo odłożonej wersji wraca się przyciskiem u góry karty.

- Pliki są brane tylko z GitHuba, przez HTTPS. Serwer gry o niczym nie decyduje: gdy ma nowszą wersję, gra tylko proponuje aktualizację.
- Gdy nowa wersja ma inny protokół, gra pyta zapamiętane serwery i serwery w sieci lokalnej, czy ją wpuszczą, i ostrzega, jeśli nie.
- Bez internetu nic się nie dzieje. Gra uruchomiona ze źródeł albo skopiowana bez instalatora tylko odsyła na stronę wydania.

**Wydanie na GitHubie (dla autora).** Najpierw wyślij na GitHuba źródła nowej wersji, potem utwórz wydanie:

1. Zbuduj instalator (`Buduj_Instalator.bat`). Powstaną dwa pliki z tego samego budowania.
2. Nowe wydanie: tag `v<wersja>`, np. `v0.4.0.0`, i w **Assets** pliki, bez zmiany nazw:
   - `MiskiLL-Instalator-<wersja>.exe`,
   - `MiskiLL-Aktualizacja.json` (bez niego gry nie zobaczą nowej wersji),
   - `MiskiLL-Serwer-Internetowy-Linux-<wersja>.zip` i `MiskiLL-Serwer-Internetowy-Windows-<wersja>.zip`.
3. Zostaw zaznaczone „Set as the latest release”. Wersję próbną oznacz „Set as a pre-release”, wtedy gry jej nie zaproponują.
4. Po publikacji uruchom `python aktualizacja.py --sprawdz`. Pobiera wydanie tak samo jak gra i mówi, czy wszystko się zgadza.

Po każdym nowym budowaniu instalatora trzeba podmienić **oba** pliki, bo suma kontrolna jest wtedy inna.

**Zmiana protokołu.** Lista `PLAYS_WITH` w `common.py` mówi, z serwerami o jakich protokołach gra umie grać, i trafia do opisu wydania. Zasada: nowa gra
i nowy serwer obsługują też poprzedni protokół, a serwery aktualizuje się przed opublikowaniem gry.

## Uruchamianie ze źródeł

Potrzebny Python 3.12 lub nowszy (tego wymaga Ursina 8.3). Sam serwer w konsoli (`server.py --konsola`) działa także na 3.11.

```
pip install -r requirements.txt
```

Wersje bibliotek mają górną granicę: Ursina 8.3 (szybsza pętla klatki `efekty.install_fast_update`
zna tylko tę wersję), Panda3D 1.10, CustomTkinter 5.2 albo 6. Nowszą wersję dopuszczać świadomie, po sprawdzeniu gry.
Narzędzia autora (PyInstaller, Pillow dla `tekstury.py`) są w `requirements-narzedzia.txt`;
`python sprawdz_biblioteki.py` pokazuje, czy zainstalowane biblioteki pasują.

Ursina jest potrzebna tylko klientowi. Serwer potrzebuje CustomTkintera (okno serwera); bez niego
(albo z opcją `--konsola`) działa w konsoli na samym standardowym Pythonie.

### Sam serwer (Linux, Windows Server)

Na wynajętym komputerze (VPS) nie trzeba instalować gry. `python serwer/buduj_paczki.py` robi dwie małe paczki z samym
serwerem i mapami: `MiskiLL-Serwer-Internetowy-Linux-<wersja>.zip` i `MiskiLL-Serwer-Internetowy-Windows-<wersja>.zip`. W każdej jest `CZYTAJ.txt`
z instrukcją instalacji i aktualizacji. Potrzebny jest tylko Python 3.11 lub nowszy.

`python zmierz_serwer.py` (jest też w paczkach) sprawdza w ok. 2 minuty, czy komputer wystarczy na serwer.

Serwer z paczki przyjmuje na początku połączenia tylko z tego samego komputera (`adres "127.0.0.1"` w `serwer.cfg`).
Jak otworzyć go na internet, jest w `CZYTAJ.txt`. Zalecane jest wtedy hasło.

## Wersja .exe bez instalatora (Windows, bez instalowania Pythona)

`Buduj_Instalator.bat` (wyżej) przy okazji zostawia gotową grę w katalogu `dist\`:

- `dist\MiskiLL\` – `MiskiLL.exe` (gra), `MiskiLL-Serwer.exe` (serwer z botami, w okienku), folder `mapy`,
  `edytor_map.html`, katalog `_internal` z bibliotekami oraz `wersja.txt`, README i CHANGELOG.

Ten katalog można też po prostu skopiować na inny komputer i uruchomić `MiskiLL.exe` – bez instalatora.

**Dziennik:** gra i serwer w wersji .exe nie mają okna konsoli. Komunikaty i błędy zapisują się
w `%APPDATA%\MiskiLL\gra.log` i `serwer.log` (ze źródeł – także w konsoli). Plik większy niż 1 MB staje się
`gra.1.log` (starszy jest kasowany), więc na dysku leżą najwyżej ok. 2 MB na program (`dziennik.py`), nawet gdy do tego samego pliku piszą dwa programy.
W dzienniku serwera są nazwy i adresy IP graczy (treści wiadomości nie ma), więc nie publikuj go. Po 7 dniach zaczyna się od nowa, a poprzedni znika po
następnych 7.
Gdy gra .exe zakończy się błędem, okienko podaje ścieżkę do dziennika.
Gra zapisuje tam też wiersze `EKRAN […]` (DPI, monitory, rozmiar okna) – przy kłopotach z pełnym
ekranem warto przysłać `gra.log`.

**Odporność serwera:** błąd sieci (np. chwilowo wyłączone Wi-Fi) ani nieprzewidziany błąd w grze
nie zatrzymują serwera – trafiają do `serwer.log`, a gra trwa. Gdyby serwer mimo to stanął, okno serwera samo
uruchomi go ponownie (najwyżej 3 razy w ciągu 5 minut).
Katalog `_internal` musi zostać obok plików .exe. Windows może ostrzec przed nieznanym wydawcą
(pliki nie są podpisane): „Więcej informacji” → „Uruchom mimo to”.

Numer wersji i autor są w `wersja.txt`; numer wersji w kodzie to `GAME_VERSION` w `common.py`.

## Gra w sieci lokalnej

1. Na jednym komputerze uruchom serwer. Otwiera się **okno serwera** (CustomTkinter) i serwer od razu
   działa z ostatnimi ustawieniami; przy pierwszym uruchomieniu: „Leśna Polana 32-21”, 6 botów, poziom 30.
   W oknie wybiera się najpierw tryb, a potem mapę (lista pokazuje tylko mapy, na których da się grać w ten tryb), dalej limit
   flag, fragów albo rund, liczbę botów i ich poziom;
   **[Restart]** uruchamia serwer z nowymi ustawieniami po 5 sekundach (gracze dostają ostrzeżenie
   w grze, a potem same łączą się ponownie i wczytują nową mapę). Okno pokazuje też graczy z wynikami,
   dziennik i adres komputera. Ustawienia są w pliku `serwer.cfg` (niżej: „Plik ustawień
   serwera”).
   Ustawienia się przewijają, a [Restart] jest zawsze widoczny pod nimi.
   **Nazwę** (pusta = losowa z 8 liter), **hasło** (puste = bez hasła) i **port** też ustawia się w oknie. Przycisk **Domyślny (27960)** przywraca port. Po [Restart]
   gracze, którzy właśnie grają, sami przechodzą na nowy port.
   **Mapy do losowania:** na końcu ustawień zaznacza się mapy, z których losuje głosowanie po rundzie (albo opcja
   `--mapy-losowane "domki_64_64.json, moje/plik.json"`, w `serwer.cfg`: `mapy_losowane`). Gdy zaznaczone są wszystkie, losowane będą
   też mapy dodane później. Okno ostrzega, gdy żadna zaznaczona mapa nie ma któregoś trybu.
   **Blokowanie nicków:** kliknięcie nicka gracza na liście w oknie serwera (i potwierdzenie) blokuje
   ten nick na stałe – gracz od razu wylatuje z gry, a przy próbie wejścia widzi
   „Widzę Cię!!! Zmień nazwę użytkownika!” i menu z polem na nową nazwę. Wielkość liter i spacje
   nie mają znaczenia („Zły Miś” = „złymiś”), a także kropki i inne znaki, liczba na końcu, ogonki,
   powtórzone litery, cyfry udające litery („Z1y M1ś”) i podobne litery z cyrylicy lub greki.
   Blokada nicku z numerem („Miś 2”) nie wpuści też „Misia” – to ta sama rodzina nicków.
   **Nicki bez powtórzeń:** gdy nick jest już zajęty (albo prawie taki sam), serwer dopisuje numer
   („Miś 2”); przedrostek „Bot-” mają tylko boty – gra nie przyjmuje takiej nazwy (od 0.4.0.7),
   a serwer i tak go zdejmuje („Bot-Panda” → „Panda”). Tak samo znikają słowa „Admin”, „Administrator” i „Moderator” oraz nazwa „Serwer”. Zablokowany nick z dopisanym „Bot-” dalej jest zablokowany.
   Gdy nick się zwolni, „Miś 2” sam wraca do nicku „Miś”.
   **Przedrostek „Bot-”:** w oknie serwera pole „Przedrostek „Bot-” przed imionami botów” (albo opcja
   `--przedrostek tak|nie`, w `serwer.cfg`: `przedrostek`). Bez przedrostka boty nazywają się „Gumiś”,
   „Mariola”…; gracz, który chce imię bota, dostaje je – ten bot ustępuje mu miejsca pierwszy. Imion botów jest 16
   (`ai.BOT_NAMES`) – tyle, ile miejsc w grze.
   **Drużyny (każdy tryb poza „każdy na każdego”):** w oknie serwera są dwa niezależne przełączniki Tak/Nie.
   „Drużyny wybierają użytkownicy” (opcja `--druzyny wybor|auto`, w `serwer.cfg`: `druzyny`): „Tak” – gra pyta o drużynę
   przy wejściu, a w menu Esc można ją zmienić; „Nie” – drużyny dobiera serwer.
   „Autobalans” (opcja `--wyrownywanie N`, w `serwer.cfg`: `wyrownywanie`): „Tak” – co 5–20 meczów (suwak) serwer wyrównuje
   skuteczność drużyn, także wtedy, gdy wybierają je użytkownicy. Liczebność drużyn (ludzie i boty) zawsze różni się najwyżej o 1.
   Szczegóły – niżej, w „Zasady trybu CTF”.
   **Powrót po awarii:** gdy gra się wysypie albo zostanie zamknięta bez wychodzenia z menu,
   a gracz od razu uruchomi ją znowu z tym samym nickiem, dostaje z powrotem swojego misia (wynik, drużyna,
   miejsce na mapie) – zamiast nowego misia z numerem obok „ducha”.
   **Konsola (`--konsola`):** komendy nazwane jak w innych strzelankach. Te same działają w oknie „Serwer w internecie” (pole „Komenda”) i w konsoli w grze (klawisz `~`).
   `status` (lista graczy z numerami), `kick <nr|nick>`, `ban <nr|nick>`, `banip <nr|IP> [czas]`, `unban <nick|IP>`, `banlist`, `last` (kto niedawno wyszedł),
   `mute <nr|nick> [czas]`, `unmute <nr|nick>`, `czat [tak|nie]`, `maps [tryb]`,
   `map <nr|mapa> [tryb]`, `mode <ctf|tdm|dm|bomb>`, `restart`, `quit`, `help`. Komendy `limit_wejsc`, `limit_wiadomosci`, `limit_graczy` i `limit_z_adresu`
   bez liczby pokazują limit, a z liczbą zmieniają go od razu i zapisują w `serwer.cfg`. Nick z samych cyfr wpisuje się w cudzysłowie: `kick "5"`.
   `kick` nie blokuje: gracz może wrócić. `map` i `mode` zmieniają grę od razu, bez restartu, i nie zapisują nic w `serwer.cfg`. `restart` czyta `serwer.cfg` od nowa.
   Działają też nazwy `users`, `banid`, `addip`, `removeid`, `removeip`, `listid`, `listip`, `changelevel`, `exit` oraz polskie: `lista`, `wyrzuc`, `zablokuj`,
   `zablokujip`, `odblokuj`, `odblokujip`, `zablokowane`, `zablokowaneip`, `mapy`, `mapa`, `tryb`, `koniec`, `pomoc`.
   Przycisk **Zablokowane nicki** pokazuje listę,
   pozwala odblokować nick albo dopisać go ręcznie. Lista leży w `zablokowane.json` obok `serwer.cfg`.
   Uszkodzony plik z blokadami (także `zablokowane_ip.json`) serwer odkłada z dopiskiem `.zepsute` i pisze o tym w dzienniku.
   **Blokowanie adresów IP:** dla graczy, którzy notorycznie łamią zasady. Kliknięcie gracza
   na liście pyta: „Zablokuj nick”, „Zablokuj IP”, „Nick i IP”, „Wycisz” (gra dalej, ale nikt nie widzi jego wiadomości) albo „Wyrzuć” (bez blokady; lista graczy pokazuje adres IP każdego
   człowieka). Zablokowany komputer nie wejdzie pod żadną nazwą i widzi „Ten komputer ma zakaz gry na tym
   serwerze!” (od razu, mapy też nie dostaje). Przycisk **Zablokowane IP** pokazuje listę (adres, nick
   gracza w chwili blokady, data), pozwala odblokować adres albo dopisać go ręcznie – pojedynczy adres
   (`192.168.1.23`) albo całą grupę (`192.168.1.0/24` lub `192.168.1.*`). Lista leży w `zablokowane_ip.json` obok
   `zablokowane.json`. Adresu tego komputera (i `127.0.0.1`) nie da się zablokować – gra na komputerze
   z serwerem też by nie weszła. Uwaga: router (DHCP) może po czasie dać komputerowi inny adres.
   **Na stałe albo na czas:** przy blokadzie adresu wybiera się czas (15 minut, 1 godzina, 1 dzień, 7 albo 30 dni) i to, czy objąć nią całą
   grupę 256 podobnych adresów. Po tym czasie blokada sama znika, a gracz przy próbie wejścia widzi, ile musi poczekać.
   W konsoli: `banip 5` (na stałe), `banip 5 30m`, `banip 203.0.113.7 2h`, `banip 5/24 7d` (grupa) i `unban`. Jednostki: `m`, `h`, `d`.
   **Tylko jeden serwer na porcie:** drugie uruchomienie serwera na tym samym komputerze i porcie
   (np. dwa kliknięcia „Serwer gry”) pokazuje okienko „Serwer już działa” i wysuwa okno działającego
   serwera (Windows: nazwany mutex, Linux: blokada pliku `serwer-27960.lock` w folderze ustawień).
   Gniazdo gry jest zajmowane na wyłączność (Windows: `SO_EXCLUSIVEADDRUSE`, bez `SO_REUSEADDR`),
   więc gdy port trzyma inny program, okno serwera pokaże „Port … jest zajęty”. Serwery z różnym
   `--port` mogą działać obok siebie.
   ```
   python server.py                # okno serwera, start od razu
   python server.py --boty 6       # opcje wygrywają z serwer.cfg, ale tylko na to uruchomienie
   python server.py --cfg /home/gra/serwer.cfg   # inny plik ustawień (powstanie, jeśli go nie ma)
   python server.py --dane /home/gra/serwer2   # wszystko, co zapisuje serwer, w tym folderze: drugi serwer na tym komputerze
   python server.py --rozglaszaj nie   # nie ogłaszaj się w sieci lokalnej (serwer w internecie)
   python server.py --poziom 40    # celność botów 40%
   python server.py --mapa miodowe_wzgorza_32_21   # mapa z folderu mapy
   python server.py --limit 5      # CTF do 5 przechwyceń
   python server.py --mode dm      # każdy na każdego
   python server.py --mode tdm     # walka drużynowa (bez flag)
   python server.py --fragi-druzyn 40   # walka drużynowa do 40 fragów drużyny (domyślnie 30)
   python server.py --mode bomb    # podkładanie bomby przy ulach
   python server.py --rundy 7      # podkładanie bomby: mecz do 7 wygranych rund (domyślnie 5)
   python server.py --mapy-losowane "domki_64_64.json, moje/plik.json"   # głosowanie losuje tylko z tych map
   python server.py --wybuch 45    # podkładanie bomby: tyle sekund od podłożenia do wybuchu (domyślnie 30)
   python server.py --boty-same 15 # podkładanie bomby: tyle sekund boty grają po odpadnięciu wszystkich ludzi (domyślnie 20)
   python server.py --fragi 20     # każdy na każdego do 20 fragów (domyślnie 15)
   python server.py --przedrostek nie   # boty bez przedrostka „Bot-” („Gumiś” zamiast „Bot-Gumiś”)
   python server.py --druzyny wybor     # drużyny wybierają użytkownicy (auto = dobiera serwer)
   python server.py --wyrownywanie 10   # autobalans: co 10 meczów (5–20) drużyny o podobnej skuteczności (0 = nie)
   python server.py --bezczynnosc 60   # wyrzucaj stojących bez ruchu po 60 s (domyślnie 30, 0 = nigdy)
   python server.py --adres 127.0.0.1   # tylko gry z tego komputera (domyślnie z całej sieci)
   python server.py --port 28000   # inny port UDP na to uruchomienie (na stałe: serwer.cfg albo okno serwera)
   python server.py --konsola      # bez okna (pyta o ustawienia: Enter = jak ostatnio, Z = zmień)
   python server.py --otworz-mapy  # tylko otwórz folder „Moje mapy” (założy go) – skrót z menu Start
   python server.py --edytor       # tylko otwórz edytor map w przeglądarce (najpierw założy „Moje mapy”)
   ```
   **Wyrzucanie nieaktywnych:** kto przez 30 s nie chodzi, nie skacze, nie obraca się
   i nie strzela, wylatuje z gry (to nie blokada). Czas, gdy miś czeka na odrodzenie albo trwa przerwa
   po rundzie, się nie liczy. Wyrzucony widzi napis „Twój miś za długo stał bez ruchu” i wraca do gry
   jednym kliknięciem w okno (gra łączy się wtedy od nowa). Na jego miejsce wchodzi bot.
   Z otwartym menu Esc (ustawienia, wpisywanie nicku) gra wysyła w `input` pole `"mn": 1`, a serwer
   czeka wtedy 2 minuty (`MENU_IDLE_TIMEOUT`); otwarcie i zamknięcie menu liczy się jako ruch.
   **Pusta nazwa:** gracz bez nazwy (albo z samym „Bot-”) dostaje „Wstydliwy_1”, „Wstydliwy_2”…
   (pierwszy wolny numer) – także po zmianie nazwy na pustą w menu.
2. Na każdym komputerze (także na tym z serwerem) uruchom klienta:
   ```
   python client.py             # pełny ekran
   python client.py --okno      # w oknie
   ```
   Przy pierwszym uruchomieniu otworzy się menu: wpisz nazwę misia i kliknij „Wróć do gry”.
   Po logo pokazuje się **karta wyboru serwera**:
   - **Sieć lokalna** – serwery w domu (nazwa serwera, komputer, mapa, tryb, liczba misiów). Pojawiają się same, a kliknięcie łączy z serwerem.
     Jasnozielony czeka na graczy, a jasnoczerwony ma inną wersję, z którą ta gra nie zagra.
   - **Internet** – lista serwerów z nazwą, adresem i mapą: najpierw Twoje zapamiętane (do 30), potem włączone serwery ze wspólnej listy.
     Jasnozielony czeka na graczy, zielony z odcieniem czerwieni i dopiskiem „(hasło)” wymaga hasła, a jasnoczerwony nie odpowiada albo ma inną wersję.
     Kliknięcie wiersza albo **Połącz** wchodzi do gry, **Zapamiętaj** dopisuje serwer do Twoich, a przy Twoich są **Modyfikuj** i **Usuń** (kliknij dwa razy).
     Serwer spoza listy dodaje się u góry: IP (albo nazwa), port (zwykle 27960) i hasło, jeśli serwer je ma. **Sprawdź** pyta serwer,
     a gdy wszystko jest w porządku, zmienia się w zielone **Dodaj**.

   Kartę otwiera też menu Esc → **Zmień serwer**. Gdy z serwerem nie da się połączyć, gra sama do niej wraca.
   Jeśli powodem jest inna wersja, karta mówi, kto ma pobrać nową, a przycisk „Otwórz stronę” otwiera stronę z grą.
   Po restarcie serwera gracze wracają do gry sami, także gdy trwa kilkadziesiąt sekund.
   Od razu na wybrany serwer, bez karty (z wiersza poleceń albo w skrócie): `python client.py --host 192.168.1.20 --port 28000 --haslo HASŁO` (albo nazwa komputera z serwerem, np. `--host pokoj-tata`).
   Gra przyjmuje pakiety tylko od tego serwera – inny komputer w sieci nie podrzuci fałszywego stanu gry.
   Uszkodzony pakiet (np. od serwera z innej wersji) gra pomija i działa dalej.
   **Hasło serwera:** gra pyta o nie przy wejściu i zapamiętuje je dla tego adresu w `ustawienia.json` (zwykłym tekstem).
   Hasło w skrócie widzi każdy, kto używa tego komputera.
   **Hasło VIP:** gdy serwer jest pełny, a jego administrator ustawił `haslo_vip`, gra pokazuje „Serwer zapchany” i prosi o nie. VIP wchodzi na miejsce losowego
   gracza, który nie jest VIP-em. Hasło VIP można wpisać też w czasie gry (menu Esc → **Mam hasło VIP**), a gra je zapamiętuje, dopóki administrator go nie zmieni.
   VIP ma po nazwie dopisek, np. „Stanisław[VIP]”. Daje go tylko serwer: z wpisanej nazwy słowo „VIP” znika.
3. Firewall musi przepuszczać **UDP 27960** (gra; po zmianie portu – nowy port) i **UDP 27961** (wyszukiwanie serwera).
   Windows zwykle zapyta o to przy pierwszym uruchomieniu – zezwól dla sieci prywatnej.

### Plik ustawień serwera – `serwer.cfg`

Zwykły plik tekstowy: jedno ustawienie w linii, komentarze po `//`. Serwer tworzy go przy pierwszym uruchomieniu
(z opisem każdego ustawienia) i czyta przy każdym starcie, w oknie i w konsoli.

- Windows: `%APPDATA%\MiskiLL\serwer.cfg` – otwiera go przycisk **serwer.cfg** w oknie serwera.
- Linux: `~/.config/miski-ll/serwer.cfg`.
- Inne miejsce: `python server.py --cfg PLIK` (tylko plik ustawień i wyniki graczy) albo `--dane FOLDER` (wszystko, co zapisuje serwer).

**Dwa serwery na jednym komputerze:** uruchom każdy z własnym `--dane FOLDER` i ustaw w ich plikach `serwer.cfg` różne porty. W folderze są:
`serwer.cfg`, `zablokowane.json`, `zablokowane_ip.json`, `statystyki.json`, `mapy_ukryte.json` i `serwer.log`. Folder powstanie, jeśli go nie ma.
Własne mapy („Moje mapy”) są wspólne; inny folder na nie podaje zmienna `MISKI_MAPY`. Gdy podasz też `--cfg`, plik ustawień będzie w tamtym miejscu.

| Ustawienie | Wartości | Na początku | Co robi |
|---|---|---|---|
| `port` | 1–65535, bez 27961 | 27960 | port UDP serwera (na 27961 gra szuka serwerów w sieci domowej) |
| `nazwa` | do 24 znaków | losowa | nazwa na liście serwerów w grze; pusta = serwer losuje nazwę z 8 liter i wpisuje ją do pliku |
| `adres` | adres IP tego komputera | puste | na którym adresie serwer przyjmuje graczy; puste = na każdym, `127.0.0.1` = tylko gry z tego komputera |
| `rozglaszaj` | `tak`, `nie` | `tak` (paczki serwera: `nie`) | czy serwer co sekundę ogłasza się w sieci lokalnej, żeby gry znalazły go same; na VPS niepotrzebne |
| `lista_internet` | `tak`, `nie` | `nie` (paczki serwera pytają, domyślnie `tak`) | czy serwer bez okna, otwarty na internet, ma być na [wspólnej liście](#lista-serwerów-w-internecie) w grze; serwer z oknem pomija to ustawienie |
| `haslo` | do 40 znaków | puste | hasło do serwera (puste = bez hasła) |
| `haslo_vip` | 8–40 znaków, inne niż `haslo` | puste | kto je zna, wejdzie także na pełny serwer, na miejsce losowego gracza bez VIP; VIP-a nie dotyczy `limit_z_adresu` (puste = bez VIP-ów) |
| `limit_graczy` | 1–32 | 16 | ilu ludzi może grać naraz |
| `limit_z_adresu` | 1–32 | 4 | ilu ludzi może grać naraz z jednego adresu IP (gier z komputera serwera to nie dotyczy) |
| `limit_wejsc` | 0–20 | 1 | wejścia do gry na minutę z jednego adresu IP, na każde miejsce z `limit_z_adresu`; zapas wystarcza na dwie minuty, więc przy 1 i 4 miejscach jest 8 wejść od razu, a potem 4 na minutę (0 = bez limitu); powrót po zerwanym połączeniu się nie liczy |
| `czat` | `tak`, `nie` | `tak` | czy gracze mogą pisać do siebie wiadomości (klawisz T) |
| `limit_wiadomosci` | 1–20 | 4 | ile wiadomości jeden gracz może wysłać w 8 sekund |
| `mapa` | plik z folderu `mapy`, `moje/…`, `pobrane/…` albo pełna ścieżka | `lesna_polana_32_21.json` | mapa na start |
| `mapy_losowane` | nazwy plików map po przecinku | puste | mapy, z których losuje głosowanie po rundzie (puste = wszystkie) |
| `tryb` | `ctf`, `tdm`, `dm`, `bomb` | `ctf` | flagi, walka drużynowa, każdy na każdego albo podkładanie bomby |
| `limit` | 1–20 | 3 | flagi: ile przechwyceń wygrywa rundę |
| `fragi` | 1–50 | 15 | każdy na każdego: ile fragów wygrywa rundę |
| `fragi_druzyn` | 1–100 | 30 | walka drużynowa: ile fragów całej drużyny wygrywa rundę |
| `rundy` | 1–20 | 5 | podkładanie bomby: ile wygranych rund daje wygrany mecz |
| `wybuch` | 15–180 | 30 | podkładanie bomby: po ilu sekundach od podłożenia wybucha bomba |
| `boty_same` | 5–120 | 20 | podkładanie bomby: po ilu sekundach od odpadnięcia ostatniego człowieka odpadają też boty |
| `druzyny` | `auto`, `wybor` | `auto` | czy drużyny wybierają użytkownicy: `wybor` = tak, `auto` = nie, dobiera je serwer |
| `wyrownywanie` | 0, 5–20 | 0 | autobalans: co ile meczów wyrównać skuteczność drużyn (0 = bez autobalansu); działa przy obu wartościach `druzyny` |
| `boty` | 0–16 | 6 | miejsca dla botów |
| `poziom` | 1–100 | 30 | celność botów w procentach |
| `przedrostek` | `tak`, `nie` | `tak` | „Bot-” przed imionami botów |
| `bezczynnosc` | 0–3600 | 30 | po ilu sekundach bez ruchu gracz wylatuje (0 = nigdy) |
| `admin_login` | do 40 znaków | puste | zdalne zarządzanie serwerem bez okna: login administratora (puste = wyłączone) |
| `admin_haslo` | 12–40 znaków | puste | hasło administratora, inne niż hasło do gry |

- Po ręcznej zmianie uruchom serwer ponownie; w oknie wystarczy **[Restart]**. Ustawienie domyślne wraca, gdy skasujesz jego linię.
- [Restart] zapisuje do pliku tylko to, co zmieniono w oknie. Komentarze i ręczne zmiany zostają. Gdy to samo
  ustawienie zmieniono w oknie i w pliku, wygrywa okno.
- Pomyłka w pliku nie zatrzymuje serwera: w dzienniku jest ostrzeżenie z numerem linii, a serwer bierze wartość
  początkową (za duża albo za mała liczba – najbliższa dozwolona). Brakujące ustawienia serwer dopisze na końcu pliku.
- Ustawienia ze starszej wersji (`serwer.json`) przechodzą same przy pierwszym starcie; stary plik dostaje nazwę
  `serwer-stary.json` i nie jest już używany.
- Konsola: `python server.py --konsola` pokazuje ustawienia i czeka na Enter; z `--cfg PLIK`, z `--dane FOLDER` albo bez klawiatury
  (usługa w systemie) startuje od razu, bez pytań.
- Listy blokad (`zablokowane.json`, `zablokowane_ip.json`) są osobno, w folderze ustawień (albo w folderze z `--dane`).
- Wyniki graczy (`statystyki.json`) leżą obok `serwer.cfg`. Skasowanie tego pliku przy wyłączonym serwerze zeruje statystyki.

### Lista serwerów w internecie

- **Skąd się bierze:** serwer zgłasza się co ok. 5 minut do małego programu w usłudze Cloudflare, a gra po kliknięciu „Internet” pobiera stamtąd listę adresów
  i sama pyta każdy serwer o nazwę, mapę i hasło. Serwer, który zamilknie, znika z listy po 15 minutach.
- **Kto się zgłasza:** tylko serwer z paczki (Linux, Windows Server) otwarty na internet, z `lista_internet "tak"`. Serwer z hasłem też jest na liście. Serwer
  uruchomiony z okna, w domu, nie wysyła niczego.
- **Zgoda administratora:** włączając tę opcję, zgadzasz się, że adres IP i port serwera trafiają do Cloudflare i widzi je każdy. Instalator paczki o to pyta,
  a `lista_internet "nie"` i ponowny start serwera to wyłączają.
- **Dla graczy:** po kliknięciu „Internet” gra łączy się z GitHubem (adres listy), z Cloudflare i z serwerami z listy, więc widzą one Twój adres IP.
  Samo włączenie gry i zakładka „Sieć lokalna” nie łączą się z listą.
- **Gdy lista nie działa:** gra pokazuje ostatnią zapamiętaną, a serwery zapamiętane i sieć lokalna działają bez zmian.
- Program listy: `cloudflare/spis.js`, uruchomienie krok po kroku (dla autora): `cloudflare/CZYTAJ.md`. Adres listy: `spis-serwerow.json`.

### Zdalne zarządzanie serwerem (np. na VPS)

Przycisk **„Serwer w internecie…”** w oknie serwera otwiera zarządzanie serwerem na innym komputerze: zmiana i wgranie `serwer.cfg`,
restart z nowymi ustawieniami, wgrywanie i kasowanie map, wyrzucanie i blokowanie graczy. Jak je włączyć krok po kroku, jest w `Instrukcja_MiskiLL.md` („Zarządzaj
serwerem z domu”).

- Plik `serwer.cfg` można pisać ręcznie w edytorze albo wyklikać w konfiguratorze pod nim. Zmiany widać od razu w obu miejscach, a konfigurator
  zmienia tylko swoją linię: komentarze i kolejność zostają. Plik da się też przygotować i zapisać bez połączenia z serwerem.
- Działa z serwerem bez okna (`--konsola`), który ma w `serwer.cfg` ustawione `admin_login` i `admin_haslo`, na porcie **TCP** o tym samym
  numerze co port gry. Bez nich port TCP jest zamknięty.
- Połączenie szyfruje TLS 1.3. Hasło nie idzie przez sieć: obie strony dowodzą sobie, że je znają, a dowód jest związany z certyfikatem
  połączenia, więc podstawiony serwer nic nie zyska. Po złym haśle ten adres IP czeka: po 1. i 2. błędzie 30 sekund,
  po 3., 4. i 5. 5 minut, po każdym następnym dobę. Połączenia, które się nie logują, po 5 sekundach znikają i nie zajmą wszystkich miejsc.
- `port`, `adres`, `admin_login` i `admin_haslo` zmienia się tylko na serwerze. Zdalny restart ich nie wczytuje, a we wgranym pliku są
  pomijane. Ustawienia, których w pliku brakuje, zostają bez zmian. Poprzedni plik zostaje jako `serwer.cfg.poprzedni`.
- Zakładki „Gracze” i „Blokady”: lista graczy (odświeża się co 10 s), gracze, którzy niedawno wyszli, wyciszanie, wyrzucanie, blokady nicków i adresów IP. Pole „Komenda” przyjmuje te same
  komendy co konsola serwera (`kick`, `ban`, `map`…); tylko `quit` z domu nie działa, bo wyłączonego serwera nie dałoby się włączyć.
- **Konsola w grze:** klawisz `~` (pod Esc) otwiera konsolę administratora z tymi samymi komendami. Gra pyta o login i hasło administratora, trzyma je
  tylko w pamięci i zapomina po zamknięciu gry albo zmianie serwera. Na zaufanym komputerze komenda `remember` zapisuje je
  w `konsola_administratora.json` (osobno dla każdego serwera) i konsola loguje się sama; `logout` kasuje zapis. Kod: `konsola_gry.py`, `sejf.py`.
- Restart odbywa się wewnątrz programu. Gdy z nowymi ustawieniami nie da się wystartować, serwer gra dalej ze starymi.
- Wgrane mapy trafiają do „Moich map” serwera. Skasowana mapa z gry zostaje na dysku, a serwer jej nie używa (`mapy_ukryte.json`).

## Edytor map

Otwórz **`edytor_map.html`** w przeglądarce (dwuklik; działa bez internetu).

![Edytor map](zrzut_edytora.png)

- Wybierz narzędzie po lewej (albo klawisz 1–9, 0) i maluj lewym przyciskiem myszy; prawy przywraca podłogę.
- **Niezapisane zmiany:** zamknięcie albo odświeżenie karty z niezapisaną mapą – przeglądarka pyta,
  czy na pewno. Co chwilę mapa trafia też do kopii roboczej przeglądarki (`localStorage`): po zamknięciu bez zapisu
  edytor przy następnym otwarciu proponuje jej przywrócenie. Nowa mapa, przykład albo plik zamiast niezapisanej
  mapy – też pytanie. Mapa ma od 8×8 do 64×64 kratek. Starą, mniejszą mapę
  gra i edytor dalej wczytują, ale przed zapisem w edytorze trzeba ją powiększyć.
- **Bronie i beczułki** – osobna grupa narzędzi. **Pompka** (`G`), **Szturmak** (`K`), **Polewaczka** (`U`), **Bazia** (`Z`) i **Snajpa** (`N`) to podłoga, na której leży ta broń do podniesienia. **Beczułka miodu** (`+`, klawisz `M`) działa tak samo: podłoga, na której stoi beczułka z miodkiem.
- **Ściany** – cegła, drewno, miód i beton (klawisz `B`). Różnią się tylko wyglądem, a przy miodzie latają pszczółki. Brzeg mapy jest zawsze z cegły.
- **Ule** – `Ul A` i `Ul B`: miejsca na bombę, po jednym na mapie. Na kratce stoją razem trzy ule; przy A drewniane są żółte, przy B zielone. Ul to przeszkoda wysoka jak miś, stoi na mapie w każdym trybie. Sprawdzenie
  mapy pilnuje, żeby dało się do niego dojść, i podpowiada, gdy jedna drużyna ma do uli dużo dalej niż druga.
- **Drzewko** (klawisz `T`, w narzędziach razem ze ścianami) – mały świerk na całą kratkę. Osłania jak ściana: nie da się przez niego przejść ani przestrzelić,
  ale z wyższego piętra strzela się nad jego czubkiem. Można malować je pędzlem, także z symetrią, i stawiać na piętrach (poza dachami nad piętrem 2).
- **Parter, Piętro 1 i Piętro 2** – zakładki nad siatką (albo klawisz `P`). Każde piętro maluje się osobno.
  Piętro 1 leży na wysokości poziomu 6 parteru, piętro 2 – na wysokości poziomu 6 piętra 1. Na piętrze jest dodatkowe narzędzie **Pusto (dziura)** –
  tam nie ma stropu: widać parter i można spaść. W pustych kratkach piętra edytor pokazuje tylko
  **schody z parteru** (numery poziomów, `↑` = górny stopień, obok którego kładzie się podłogę piętra).
  Na parterze kreski pokazują, gdzie nad głową jest strop – pod nim podłoga może mieć najwyżej poziom 2,
  żeby miś się zmieścił.
- **Schody na piętro** robi się piętro niżej narzędziem Wysokość: 1, 2, 3, 4, 5, 6 w rzędzie, a nad nimi ma być „Pusto”
  (z parteru na piętro 1, z piętra 1 na piętro 2).
- Ściana (na parterze albo piętrze 1), nad którą nie ma wyższego piętra, kończy się **murkiem** 1 m nad podłogą następnego piętra: z piętra widać
  cały parter i można strzelać w dół, ale na murek nie da się wejść ani wskoczyć. Wyższą ścianę stawia się na piętrze.
- **Podziemia** – pomaluj podłogę piętra 1 trawą: piętro 1 jest wtedy poziomem ziemi, a parter to podziemia. Domy stoją na piętrze 1,
  a zejście pod ziemię to schody 1…6 na parterze z „Pusto” nad nimi. Pod trawą jest betonowy sufit. Tak jest zbudowana mapa „Osiedle”.
- **Dachy** – wejdź na piętro, na którym stoi budynek, wybierz **Dach nad budynkiem** (klawisz `D`) i przeciągnij myszą po budynku razem ze
  ścianami. Płaski dach przykryje go i zostawi otwór nad schodami. Prawy przycisk zdejmuje dach. Pokrycie to dachówka albo papa, a brzeg to niski murek
  albo otwarta krawędź. Murek jest cienki i zatrzymuje idącego misia, ale można na niego wskoczyć i strzelać nad nim w dół. Budynek w kształcie litery L
  przykrywa się dwoma prostokątami – murek między nimi sam zniknie.
  - Wejście na dach to schody 1…6 w budynku albo obok niego, tak samo jak na piętro. Murek zostawia przejście przy szczycie schodów (poziomy 5 i 6).
  - Dach leży na następnym piętrze: w jego zakładce stawia się na nim starty, bronie i beczułki albo poprawia pojedyncze kratki
    (podłogi „Dachówka” i „Papa”, „Murek dachu”, „Pusto”).
  - Dachy nad piętrem 2 mają osobną zakładkę **Dachy**. Są tam tylko dachy, bez ścian i podwyższeń.
  - Gdy na mapie jest dach, ściany na tym samym poziomie co budynek, nad którymi nic nie ma, kończą się murkiem (jak na mapach z piętrem).
- **Tryby gry** – zaznacz, do jakich trybów przeznaczasz mapę: „każdy na każdego”, „walka drużynowa”,
  „przechwytywanie flagi”, „podkładanie bomby” – każdy osobno. Dopóki nie ma żadnego, edytor pokazuje nad mapą przypomnienie.
  Do walki drużynowej wystarczą starty obu drużyn (flagi, jeśli są na mapie, są wtedy ukryte), do przechwytywania
  flagi potrzebne są też obie flagi, a do podkładania bomby – ule A i B. Serwer nie uruchomi trybu na mapie, która nie jest do niego oznaczona.
- **Wysokość** maluje poziom podłogi 0–6 (pół misia na poziom). Różnica 1 poziomu to schody,
  2 poziomy trzeba przeskoczyć, wyższe stopnie są nie do przejścia (ale zeskoczyć można z każdej wysokości).
  Podwyższenia i schody są betonowe. W grze miś wchodzi na stopień od razu, a kamera dojeżdża płynnie
  (`step_smooth` w `client.py`: ok. 0,2 s, najwyżej jeden stopień w tyle).
- **Powiększanie:** kółko myszy nad mapą (w miejscu kursora), przyciski **−** / **+** albo klawisze `-` / `+`;
  **Cała mapa** wraca do widoku całości. Powiększoną mapę przesuwa się środkowym przyciskiem myszy, spacją z lewym przyciskiem,
  strzałkami albo paskami przewijania.
- **Rodzaj podłogi** (tylko wygląd): na parterze trawa, beton albo deski, na piętrze trawa, deski, beton, dachówka albo papa. Wybierz rodzaj i rysuj –
  narzędzie „Podłoga” maluje od razu wybranym. **Zmień tylko rodzaj** zmienia gotową podłogę, a starty, flagi, bronie, beczułki, drzewka i ściany zostawia.
- **Symetria** lewo↔prawo sama stawia odbicie dla drugiej drużyny – mapa drużynowa jest uczciwa.
- Po prawej jest obracany podgląd 3D (z piętrem albo bez) i **Sprawdzenie mapy** (flagi, starty, czy da się dojść
  do flag także po schodach, czy na całe piętro i na każdy dach da się wejść, czy miś mieści się pod stropem i na schodach).
- **Zapisz mapę** zapisuje plik `.json`. Włóż go do folderu **`Dokumenty\MiskiLL\mapy`** (skrót „Moje mapy”
  w menu Start) albo do folderu `mapy` obok serwera i uruchom serwer:
  wybierz mapę z listy w oknie serwera (i kliknij [Restart]) albo podaj `--mapa nazwa_pliku`. Gracze dostają mapę od serwera automatycznie.

**Rozpowszechnianie map:** mapa pobrana z cudzego serwera trafia też do
`Dokumenty\MiskiLL\mapy\pobrane`. Okno serwera pokazuje ją na liście z dopiskiem „(pobrana)”, więc każdy,
kto zagrał na tej mapie, może postawić z nią własny serwer (a od niego pobiorą ją kolejni). Nowsza wersja
mapy o tej samej nazwie zastępuje starszą; mapy, które gracz już ma w swoich folderach, nie są kopiowane.

**Mapy o tej samej nazwie pliku:** serwer zapamiętuje mapę razem z folderem:
`plik.json` – mapa dołączona do gry, `moje/plik.json` – „Moje mapy”, `pobrane/plik.json` – mapa pobrana.
Na liście w oknie serwera mapy z „Moich map” mają dopisek „(moja)”, a pobrane – „(pobrana)”, więc przerobiona
`lesna_polana_32_21.json` w „Moich mapach” to osobna pozycja i serwer wczyta właśnie ją.
Te same nazwy działają w `--mapa` (np. `--mapa moje/lesna_polana_32_21`); sama nazwa pliku
oznacza najpierw folder gry, potem „Moje mapy”.

**Na Linuksie** folder Dokumenty jest brany z ustawień systemu (zmienna `XDG_DOCUMENTS_DIR` albo plik
`~/.config/user-dirs.dirs`), więc po polsku to zwykle `~/Dokumenty/MiskiLL/mapy`. Gdy system go nie podaje – `~/Documents`.

Jak gra dostaje mapę od serwera: serwer podaje tylko nazwę mapy i jej **skrót SHA-256** (kilkadziesiąt bajtów).
Gra sprawdza, czy ma już mapę z tym skrótem – w schowku `%APPDATA%\MiskiLL\mapy_pobrane`
(Linux: `~/.config/miski-ll/mapy_pobrane`), w folderach map albo jako mapę wbudowaną – i wtedy od razu wchodzi do gry.
Jeśli nie ma, pobiera ją w małych kawałkach (spakowanych zlib, każdy mieści się w jednym pakiecie UDP),
prosi ponownie o zgubione, sprawdza skrót i zapisuje mapę w schowku na następny raz.
W czasie pobierania na dole ekranu widać zielony pasek postępu z napisem „Trwa pobieranie nowej mapy...”.
Skrót liczony jest z zawartości, więc mapa poprawiona w edytorze pod tą samą nazwą to dla gry nowa mapa –
nikt nie zagra na starej wersji. Do gry (i pod kule botów) miś wchodzi dopiero, gdy ma już mapę.
W schowku zostaje 100 ostatnio używanych map.
Żeby nie wczytywać przy tym wszystkich map z folderów, gra pamięta skrót każdego pliku mapy (ścieżka, czas
zmiany i rozmiar pliku → nazwa i skrót) w `%APPDATA%\MiskiLL\skroty_map.json` (Linux: `~/.config/miski-ll/`).
Wczytywane są tylko pliki nowe albo zmienione; plik spisu można bez obaw usunąć – gra zbuduje go od nowa.

**Mapy dołączone do gry** (także przykłady w edytorze; na każdej leżą bronie i beczułki i na każdej da się grać
we wszystkich trybach, a na sześciu – „Leśna polana”, „Miodowa ulica”, „Miodowa wieża”, „Miodowe wzgórza”, „Miodowy most” i „Schody” –
we wszystkich poza podkładaniem bomby; „Sześć domków” jest tylko do „każdy na każdego” i walki drużynowej, a „Domek Babci Jadzi” i „Osiedle” do wszystkich poza przechwytywaniem flagi): „Biegajnik” 64×64 (dachy), „Domek Babci Jadzi” 64×64 (drzewka, dach), „Domki” 64×64 (piętra 1 i 2), „Dwie wieże” 64×64 (piętra 1 i 2),
„Leśna polana” 32×21 (dach), „Miodowa ulica” 64×38 (drzewka, piętra 1 i 2, dachy), „Miodowa wieża” 32×21 (piętra 1 i 2),
„Miodowe pola” 50×40 (drzewka), „Miodowe wzgórza” 32×21, „Miodowy most” 32×21 (piętro 1), „Osiedle” 64×64 (podziemia, piętra 1 i 2, dachy), „Po sąsiedzku” 40×24 (piętra 1 i 2, dachy), „Podniesienie” 32×21
(piętra 1 i 2), „Schody” 64×34 (piętro 1), „Smaczne popołudnie” 41×41 (piętro 1), „Sześć domków” 48×36 (piętro 1, dachy),
„Wielki las” 64×64 i „Wioska na dachach” 48×40 (drzewka, piętro 1, dachy). Instalator przed kopiowaniem
usuwa cały folder `mapy` w folderze gry, więc stare mapy nie zostają.

Edytor to plik złożony przez `python mapa.py` ze źródła `edytor_map_zrodlo.html`
(wstawia przykładowe mapy, numer wersji i rozmiary mapy z `common.py`). Format pliku mapy jest opisany w `mapa.py`.
Edytor ma własną (JavaScript) kopię zasad ruchu i sprawdzania mapy (`buildWorld`, `reachable`, `check`).
`python sprawdz_edytor.py` (wymaga Node.js) uruchamia ją na wszystkich mapach z `mapy/` i setkach ich losowo
zepsutych odmian i porównuje werdykt z grą (`mapa.problems`) – po każdej zmianie zasad ruchu lub sprawdzania.

**Wersja formatu mapy.** Edytor zapisuje format **6** (`"version": 6`), mapę z betonową ścianą jako **7**, z dachem jako **8**, z trawą na piętrze jako **9**, a z drzewkiem jako **10**: lista pięter
`stories` (parter, piętro 1, piętro 2, dachy) i tryby gry `modes` – dokładnie te, które zaznaczył autor. Gra i edytor dalej
wczytują stare mapy: format 1 = sam parter, formaty 2 i 3 (z bronią) nadają się zawsze do „każdy na każdego”,
a z flagami także do walki drużynowej; format 4 = 5 bez beczułek, format 5 = 6 bez uli, format 6 = 7 bez betonowych ścian,
format 7 = 8 bez dachów, format 8 = 9 bez trawy na piętrach, format 9 = 10 bez drzewek.
Mapa z formatu nowszego niż gra jest odrzucana komunikatem „ta mapa jest z nowszej wersji gry” – nie wczyta się
po cichu bez pięter, broni albo beczułek.

### Boty

Boty działają wewnątrz serwera. Liczba podana przy starcie to **miejsca dla botów**:
każdy człowiek, który dołącza, zajmuje miejsce jednego bota, a gdy wychodzi, bot wraca.
Przykład: `--boty 6`, gra 2 ludzi → na mapie są 4 boty; dołącza trzeci człowiek → 3 boty.
W trybach drużynowych (flagi, walka drużynowa) boty dopełniają drużyny ludzi do równych; bot może przejść do drugiej
drużyny. Samotny człowiek ma wtedy zawsze choć jednego bota przeciwko sobie (jeśli miejsc dla botów jest więcej niż 0).
W trybach bez flag boty walczą w ruchu (bieg na boki, trzymanie dystansu, pościg za celem)
i wędrują po całej mapie. Na mapach z piętrem boty chodzą po schodach, wchodzą na piętro, zeskakują
z niego i strzelają w dół albo w górę – ale tylko tam, gdzie nie zasłania strop (przez otwory i z krawędzi).
Gdy bot nie walczy, szuka rzeczy z podłogi: mając tylko psikacza – najbliższej broni (z kratki albo po zabitym misiu), a mając
najwyżej 40 HP – najbliższej beczułki (gdy żadna nie leży, a bot nie ma broni – broni). W trybie flag bierze broń,
która leży najwyżej 6 kroków od niego i nie wydłuża mu drogi, a po beczułkę nadkłada najwyżej 6 kroków. Po tę samą rzecz nie idzie dwóch kolegów z drużyny. Ustawienia:
`LOW_HP`, `KIT_DETOUR`, `GUN_DETOUR`, `ITEM_REACH` w `ai.py`.
W trybie bomby atakujący prowadzą misia z bombą do ula wylosowanego na tę rundę
i po podłożeniu jej pilnują, a obrońcy rozstawiają się przy obu ulach i biegną rozbroić bombę, jeśli zdążą
(`GUARD_RANGE`, `DEFUSE_RUSH`, `GUN_TIME` w `ai.py`).
Boty podnoszą też bronie, przez które przechodzą, i dobierają je do odległości: bazia 2,5–14 kratek, snajpa od 6 kratek
(po 0,9 s celowania), pompka do 7 kratek, poza tym polewaczka, szturmak albo psikacz (`ai.pick_weapon`).
Boty nie skaczą: na podwyższenie wyższe o 2 poziomy nie wejdą. Gdy flaga leży w takim miejscu, czekają,
aż wróci do bazy. Drogę liczą po grafie mapy, który serwer buduje raz przy starcie, a odległości do celu
(flagi, bazy) są wspólne dla wszystkich botów – nawet 16 botów na mapie 64×64 zajmuje serwerowi ułamek
milisekundy na tick.

**Boty nie biegną gęsiego:** każdy skręca w innym miejscu, biegnie własnym torem i trochę inną szybkością, a do dalekiej
flagi (i z flagą do domu) wybiera drogę, którą biegnie najmniej kolegów – najwyżej o 35% dłuższą od najkrótszej (z flagą
o 20%). Bot, który znajdzie się tuż za kolegą, zbacza na bok i biegnie obok, jeśli jest tam miejsce. Ustawienia: stałe
`LANE`, `RUN_SPEED`, `DETOUR`, `TAIL_RANGE` w `ai.py`.

**Gdy nikt nie gra, gra stoi**. Bez żadnego człowieka na serwerze boty zatrzymują się tam, gdzie są,
serwer nie liczy ticków i nie zużywa procesora – budzi się tylko na pakiety i raz na sekundę, żeby rozgłosić się
w sieci. Pierwszy gracz, który wejdzie, od razu wznawia grę. Między pakietami serwer śpi w `select()` aż do
następnego ticku (zamiast budzić się co 2 ms).

**Poziom botów (1–100)** to ich celność w procentach: przy każdym strzale bot losuje, czy trafi.
Poziom 30 (domyślny) = średnio 30 trafień na 100 strzałów, 100 = każdy strzał trafia, 1 = prawie nigdy.
Poziom zmienia też ruch bota w walce: im niższy, tym bot wolniej biega na boki, rzadziej zmienia kierunek
i słabiej odskakuje z bliska (na poziomie 1 wolno człapie, ale nigdy nie stoi w miejscu; 100 = najszybsze uniki).
Ustawia się go w oknie serwera albo opcją `--poziom`.

Gra w pojedynkę: uruchom serwer z botami (np. `--boty 5`) i klienta.
`bot.py` to osobne narzędzie testowe (boty łączące się przez sieć, opcja `--passive` – boty nie strzelają).

## Sterowanie

| Klawisz | Akcja |
|---|---|
| Mysz | rozglądanie się (także w górę i w dół); kliknij w okno, żeby przechwycić mysz |
| Lewy przycisk myszy | strzał; gdy Twój miś odpadł z rundy – oglądanie następnego kolegi (psikacz: trzymanie = seria; szturmak: seria do 9 kulek, polewaczka: seria do 17 kulek, potem nowe kliknięcie; pompka, bazia i snajpa: każdy strzał to osobne kliknięcie) |
| Prawy przycisk myszy | luneta snajpy: kliknięcie włącza, następne wyłącza (przybliżenie, wolne celowanie, lufa się kołysze) |
| 1–6, kółko myszy | broń: 1 psikacz (różnokolorowy), 2 pompka (zielona), 3 szturmak (pomarańczowy), 4 polewaczka (czerwona), 5 bazia (niebieska), 6 snajpa (szaro-brązowa); bronie 2–6 trzeba podnieść z podłogi |
| W A S D | ruch |
| Spacja | skok |
| E (przytrzymaj) | podłożenie albo rozbrojenie bomby (przy ulu) |
| Tab (przytrzymaj) | tabela wyników, a nad nią nazwa mapy i typ rozgrywki |
| P | zielona mgiełka: miś puszcza bąka i na 8 s znika w chmurze (raz na rundę; kulki przez nią przelatują) |
| T | wiadomość do wszystkich graczy: Enter wysyła, Esc zamyka pasek; wiadomość widać na dole ekranu przez 8 s |
| Esc | menu ustawień (nazwa, czułość myszy, pole widzenia, oś Y, pełny ekran, rozdzielczość, zmiana serwera, wyjście) |
| F11 | pełny ekran / okno |

## Ustawienia

![Menu ustawień](zrzut_menu.png)

Ustawienia zapisują się same przy każdej zmianie w menu (Esc), w pliku `ustawienia.json`:

- Windows: `%APPDATA%\MiskiLL\ustawienia.json`
- Linux: `~/.config/miski-ll/ustawienia.json`

Plik leży w folderze użytkownika, a nie w katalogu gry, więc ustawienia zostają po wgraniu
nowszej wersji. Czułość 1,0 oznacza 0,03° obrotu na każdy piksel ruchu myszy (zakres 0,1–10).
**Pole widzenia** (70–120°, domyślnie 100°) – im większe, tym szerzej widać i tym mniejsze są misie z bliska.
**Rozdzielczość**: „natywna” (rozdzielczość monitora) albo jedna z typowych mniejszych. Pełny ekran to zawsze
okno bez ramek na cały monitor – gra nie zmienia trybu monitora. Mniejsza rozdzielczość na pełnym ekranie dotyczy
tylko obrazu 3D (rozciąganego na cały ekran; napisy i menu zostają ostre) – przydaje się na słabym komputerze;
w oknie to rozmiar okna. Nowa rozdzielczość działa na próbę: gra pyta „Czy obraz jest dobry?” i bez potwierdzenia
w 10 s wraca do ustawienia fabrycznego: 1280x720 (na mniejszym monitorze – jego rozdzielczość). Od tego ustawienia
gra zaczyna przy pierwszym uruchomieniu. Na Windowsie z powiększeniem ekranu (125%, 150%) gra rysuje w pełnej
rozdzielczości monitora.
Opcja `--name Uszatek` zmienia nazwę tylko na jedną grę.

## Zasady trybu CTF (przechwytywanie flagi)

- Drużyny: **Brunatne** (baza po lewej) i **Polarne** (po prawej). Zależnie od ustawienia serwera dobiera je serwer
  albo wybierają gracze: okienko przy wejściu (klawisze 1, 2, 3 = losowo; po 20 s wybiera serwer),
  a potem zmiana w menu Esc (miś wraca po 6 s w nowej bazie, bez zgonu na koncie).
- Drużyny (ludzie i boty) różnią się najwyżej o 1 misia i żadna nie jest pusta. Gdy drużyny dobiera serwer, także sami ludzie
  są podzieleni po równo; przy wyborze koledzy mogą grać razem przeciw botom, np. 2 ludzi przeciw 2 botom. Gdy ktoś wyjdzie, serwer przenosi
  jednego gracza do mniejszej drużyny: przy odrodzeniu, najpóźniej po 10 s, a do pustej drużyny od razu.
- Autobalans (domyślnie wyłączony): co 5–20 meczów, przed nową rundą, serwer dzieli graczy na dwie
  drużyny o podobnej sile (liczą się ludzie i boty) i przenosi jak najmniej osób. Liczą się fragi na minutę, fragi do zgonów i przechwycone flagi
  z ostatnich meczów. Kto grał mniej niż 3 mecze albo 5 minut, dostaje średnią serwera. Działa także
  wtedy, gdy drużyny wybierają gracze. Liczą się tylko mecze rozegrane do końca, a gracze bez nazwy („Wstydliwy”) nie mają statystyk.
- Podejdź do flagi wroga, żeby ją porwać, i donieś ją na podest swojej bazy.
  Punkt liczy się tylko wtedy, gdy wasza flaga stoi w bazie.
- Zabity miś gubi flagę. Dotknij własnej leżącej flagi, a wróci do bazy; nietknięta wraca sama po 20 s.
- Wygrywa drużyna, która pierwsza zdobędzie 3 punkty (zmienisz to opcją `--limit` albo w oknie serwera).
- Nie da się zranić misia z własnej drużyny.

## Zasady walki drużynowej

- Brunatne kontra Polarne, bez flag. Podział na drużyny działa tak samo jak w trybie flag (wyżej).
- Każdy frag to punkt całej drużyny. Wygrywa drużyna, która pierwsza zdobędzie 30 punktów (suwak „Wygrana po fragach
  całej drużyny” w oknie serwera, 1–100, albo opcja `--fragi-druzyn`). Wynik widać na górze ekranu.
- Trafiony miś wraca po 6 s na starcie swojej drużyny. Swoich nie da się zranić.
- Gra się na mapach oznaczonych „Walka drużynowa” (jeśli mapa ma flagi, są ukryte).

## Zasady podkładania bomby

- Mecz składa się z krótkich rund. Wygrywa go drużyna, która pierwsza wygra 5 rund (suwak „Wygrana po wygranych rundach”, 1–20,
  albo `--rundy`). Podział na drużyny działa tak samo jak w trybie flag, ale misie zmieniają drużynę tylko między rundami.
- Przed rundą jest odliczanie 5 s (`ROUND_COUNTDOWN`): misie stoją na startach, można się rozglądać. Na podłożenie bomby
  są 2 minuty (`ROUND_TIME`), a po rundzie przez 5 s widać wynik.
- **Zabity miś nie wraca do końca rundy.** Po chwili widzi grę zza pleców kolegi z drużyny; kliknięcie pokazuje następnego. Kto wejdzie
  na serwer w trakcie rundy, też czeka na następną (chyba że grały same boty – wtedy runda zaczyna się od nowa).
- **Gdy odpadną wszyscy ludzie, boty grają jeszcze 20 s**, a potem też odpadają i runda się kończy (suwak „Boty bez ludzi”, 5–120 s, `boty_same` w `serwer.cfg` albo `--boty-same`). Wygrywa drużyna, która miała
  w tej rundzie więcej fragów, a przy remisie obrona. Gdy bomba jest podłożona albo ktoś ją właśnie podkłada, boty nie odpadają:
  gra czeka, czy bomba wybuchnie, czy zostanie rozbrojona.
- Każda runda zaczyna się z samym psikaczem i pełnym zdrowiem; bronie i beczułki leżą na swoich miejscach.
- Jedna drużyna atakuje, druga broni uli A i B. Co rundę zamiana ról.
- Bombę dostaje losowy miś z atakujących. Zabity ją gubi, a podnosi ją każdy z jego drużyny, kto na nią wejdzie.
- Miś z bombą podkłada ją przy ulu (do 1,7 kratki): trzyma `E` przez 3 s i nie odchodzi. Bomba wybucha po 30 s
  (suwak „Wybuch bomby”, 15–180 s, `wybuch` w `serwer.cfg` albo `--wybuch`). Wybuch nikogo nie rani, ale chlapie miodem
  na ekrany graczy.
- Obrońca rozbraja ją tak samo, trzymając `E` przez 6 s. Kto podkłada albo rozbraja, ten nie strzela.
- Atak wygrywa, gdy bomba wybuchnie albo odpadną wszyscy obrońcy. Obrona wygrywa, gdy rozbroi bombę, gdy skończy się czas na jej
  podłożenie albo gdy atakujący odpadną, zanim ją podłożą.
- Ule A i B mają na ekranie znaczniki z odległością. Czasy i zasięgi: `BOMB_PLANT_TIME`, `BOMB_DEFUSE_TIME`, `BOMB_REACH`
  w `common.py`.

## Koniec rundy i głosowanie

- **Każdy na każdego**: rundę wygrywa miś, który pierwszy zdobędzie 15 fragów (suwak
  „Wygrana po fragach” w oknie serwera, 1–50, albo opcja `--fragi`). Na górze ekranu: „Gramy do 15 fragów”
  i kto prowadzi.
- **Flagi** i **walka drużynowa**: rundę wygrywa drużyna, która pierwsza zdobędzie limit punktów (wyżej).
- **Podkładanie bomby**: głosowanie jest po całym meczu, a nie po każdej krótkiej rundzie.
- Po wygranej rundzie przez 3 s widać napis o zwycięzcy, potem gracze głosują klawiszami:
  1. **na tryb gry** – tylko tryby, w które da się grać na choć jednej mapie wybranej do losowania (na początku: wszystkie mapy serwera); gdy jest jeden taki tryb,
     tego głosowania nie ma;
  2. **na następną mapę** (klawisze 1–6) – opcja 1 to **„Nie zmieniaj”** (obecna mapa), pod nią 5 map losowanych
     od nowa w każdej rundzie spośród pozostałych map do losowania, które mają wybrany tryb (`VOTE_MAPS`). Gdy obecna mapa
     nie ma wybranego trybu albo nie jest wybrana do losowania, „Nie zmieniaj” nie ma, a losowanych map jest 6. Gdy pasujących map jest mniej,
     widać wszystkie; gdy nie ma z czego wybierać, głosowania na mapę nie ma.
- Każde głosowanie trwa najwyżej 10 s (`VOTE_TIME`) albo kończy się od razu, gdy zagłosują wszyscy gracze. Głos można
  zmienić do końca głosowania. Boty nie głosują. Wygrywa najwięcej głosów; remis – losowo spośród map (trybów)
  z największą liczbą głosów. Gdy na mapę nikt nie zagłosuje, mapa zostaje
  (napis „Nikt nie zagłosował – mapa zostaje”); gdy nikt nie
  zagłosuje na tryb, tryb się nie zmienia.
- Nowa mapa trafia do graczy tak jak przy wejściu na serwer (ze schowka albo przez pobieranie z paskiem
  postępu). Gdy na serwerze są same boty, głosowania nie ma – po 8 s zaczyna się nowa runda na tej samej mapie.
- Okno serwera pokazuje u góry mapę i tryb, na których serwer gra teraz; ustawienia po lewej to dalej to,
  z czym serwer wystartuje po [Restart].

## Zasady walki

- Każdy miś ma 100 HP. Ile zabiera trafienie, zależy od broni (tabela niżej).
- **Beczułka z miodkiem** (mała, drewniana, z napisem „MIÓD” i białym krzyżem na zielonym kółku, stoi na ziemi) dodaje 60 HP (`HEALTH_PICKUP`), najwyżej do 100. Miś podnosi ją,
  przechodząc przez kratkę; z pełnym zdrowiem jej nie zabiera. Po 30 s (`ITEM_RESPAWN`) leży nowa.
- Kolorowa kulka pokazuje, dokąd poleciał strzał, i rozpada się na kawałki w miejscu trafienia.
  Strzały są natychmiastowe (trafienie liczy serwer w chwili strzału) – oprócz wolnej kuli bazi.
- Dźwięki: strzał (każda broń ma swój), „plask” przy rozpadzie kulki (cichszy, im dalej), mokre „chlap” w futro, gdy Twoja
  kulka trafi przeciwnika, i ciche, miękkie tupnięcie łap misiów przy każdym kroku (w rytm ruchu nóg; cudze kroki
  słychać do ok. 15 kratek, im bliżej, tym głośniej, zza ściany tak samo jak na otwartej przestrzeni; własne kroki
  są jeszcze cichsze). Kroki słychać na każdej podłodze: na parterze, na piętrach i na schodach.
- Po śmierci miś wraca (poza trybem bomby) po 6 s w punkcie najdalszym od przeciwników; pasek na środku ekranu
  pokazuje, ile czasu zostało, i znika, gdy miś wraca do gry.
- Pocisk trafia tylko, jeśli na swojej wysokości przechodzi przez misia,
  więc skok potrafi uratować życie.
- Kompensacja opóźnienia: serwer pamięta pozycje misiów z 16 ostatnich ticków (`history`) i strzał człowieka sprawdza
  w pozycjach, które gracz widział na ekranie, najwyżej 9 ticków (0,3 s) wstecz. Dotyczy strzałów natychmiastowych;
  kula bazi i strzały botów – bez cofania.

## Bronie

| Klawisz | Broń | Kolor | Kratka mapy | Strzał | Obrażenia | Pociski z podłogi |
|---|---|---|---|---|---|---|
| `1` | **Psikacz** | różnokolorowy | – (ma go każdy miś) | co 0,3 s | 7 HP | bez końca |
| `2` | **Pompka** (strzelba) | zielona | `G` | 10 kulek śrutu naraz, przeładowanie 1 s | do 12 HP za kulkę | 6 |
| `3` | **Szturmak** (karabin szturmowy) | pomarańczowy | `K` | seria do 9 kulek, 10 na sekundę | 12 HP za kulkę | 45 |
| `4` | **Polewaczka** (uzi) | czerwona | `U` | seria do 17 kulek, 30 na sekundę | 10 HP za kulkę | 100 |
| `5` | **Bazia** (bazooka) | niebieska | `Z` | jedna wolna, wielka kula co 3 s | 440 HP wprost, odłamek 55 HP | 6 |
| `6` | **Snajpa** (karabin snajperski) | szaro-brązowa | `N` | jeden strzał, przeładowanie 1,5 s; luneta | 100 HP | 6 |

Kulki mają kolor broni (psikacz – różne kolory). Liczby są w `common.py` (`WEAPON_STATS`).

### Podnoszenie broni i amunicja

- Bronie 2–6 leżą na podłodze na swoich kratkach. Miś podnosi broń, przechodząc przez kratkę (do 0,7 kratki od środka),
  i od razu bierze ją do łapy. Po 30 s (`ITEM_RESPAWN`) na kratce leży nowa. Broń w łapach widać też u innych misiów.
- Każda kulka serii zużywa jeden pocisk (strzał z pompki – też jeden). Pusta broń znika z łapy i wraca psikacz.
- Kratka z bronią, którą miś już ma, dokłada drugi taki zapas, najwyżej do dwóch zapasów (`AMMO_MAX`). Z pełnym zapasem
  broń na kratce zostaje dla innych.
- Zabity miś traci bronie. Każda z pociskami leży po nim na ziemi (białe kółko) przez 30 s (`DROP_LIFE`); podnieść ją można
  po 0,6 s. Miś bierze tyle pocisków, ile się zmieści, reszta leży dalej.

### Pompka

- 10 kulek śrutu leci w stożku o promieniu ~5,6°. Każda liczy się osobno: do 3 kratek zabiera 12 HP
  (9 celnych = cały miś, wszystkie 10 = 120 HP), dalej coraz mniej (liniowo do 1 HP na 12 kratkach); zasięg 18 kratek.
  Średnio za strzał (pomiar 3000 strzałów, celownik na wysokości oczu): 3 kratki – 119 HP, 4 – 90, 6 – 42, 8 – 19,
  10 – 10, 12 – 2. Przy celowaniu w środek misia trafia więcej kulek: 4 kratki – 102 HP, 6 – 57.
- Bez serii: każdy strzał to nowe kliknięcie; kliknięcie w czasie przeładowania przepada.
- Kierunki kulek serwer i gra liczą z numeru strzału (`pellet_offsets` w `common.py`), więc w stanie gry idzie tylko
  numer strzału i odległości kulek.

### Szturmak

- Seria trwa, dopóki trzymasz lewy przycisk, ale najwyżej 9 kulek (`RIFLE_BURST`) – potem nowe kliknięcie.
- Odrzut: każda kulka podbija celownik o 0,012 rad w górę i 0,006 rad w prawo (cała seria ≈ 6° i 3°).
- Losowe odchylenie kulki ~1,7° (`RIFLE_SPREAD`): z daleka seria się rozsiewa. Trafia: do 5 kratek ~100%, 10 kratek ~86%, 15 kratek ~65%, 20 kratek ~49%.

### Polewaczka

- Seria najwyżej 17 kulek (`SMG_BURST`), losowe odchylenie ~2,6° (`SMG_SPREAD`). Trafia: do 4 kratek ~100%, 6 kratek ~91%, 10 kratek ~65%, 15 kratek ~43%.
- Odrzut łukiem: kulka nr k serii podnosi celownik o 0,006·(1,3 − 0,8·k/20) rad i obraca w lewo o 0,01·k/20 rad
  (`SMG_KICK_SPAN` = 20).

### Bazia

- Kula leci 22,2 kratki/s (`BAZOOKA_SPEED`), więc można przed nią uskoczyć. Serwer przesuwa ją co tick i sprawdza
  zderzenie z misiem (promień kuli 0,11).
- Po uderzeniu (miś, ściana, podłoga albo koniec zasięgu 40 kratek) pęka na 8 odłamków (`BAZOOKA_FRAGMENTS`), które lecą
  prawie poziomo dookoła, do 5,75 kratki (`BAZOOKA_FRAG_RANGE`). Odłamki nie ranią strzelca ani kolegów z drużyny.
- Gra dostaje dwa wpisy strzału: wystrzał (`"r"` – numer kuli) i wybuch (`"e":1`, kierunki i odległości odłamków).

### Snajpa

- Zasięg 100 kratek. Bez lunety strzał ma odchylenie ~2° (`SNIPER_HIP_SPREAD`; trafienie: 10 kratek ~75%,
  18 kratek ~43%), a na ekranie nie ma krzyżyka.
- Prawy przycisk myszy włącza i wyłącza lunetę: pole widzenia / 3 (`SNIPER_ZOOM`), wolniejsza mysz, kulka leci dokładnie
  w krzyż. Celownik sam się kołysze (`SNIPER_SWAY`, do ~0,028 rad) – trzeba go poprawiać myszą.
- Po strzale z lunety widok zostaje jeszcze 0,5 s (`SNIPER_SCOPE_HOLD`), potem broń przeładowuje się bez lunety.

## Sieć i płynność gry

Numer protokołu to `PROTOCOL_VERSION` w `common.py` (teraz 25). Gra i serwer muszą mieć ten sam.

- Serwer liczy świat 30 razy na sekundę i tyle razy wysyła stan każdemu graczowi. Stan od 600 B jest pakowany zlib
  (`common.encode_packed`, `decode` rozpoznaje go po pierwszym bajcie). Przy 16 misiach to średnio ok. 600 B,
  więc mieści się w jednym kawałku sieci.
- Żeby stan był mały: miś to lista w kolejności `common.PLAYER_FIELDS`; rzadko zmieniane pola (`PLAYER_SLOW`: nick, wynik,
  bronie, amunicja), zdarzenia (`"ev"`) i broń po zabitych misiach (`"dr"`) idą tylko po zmianie i co 0,5 s – ich brak
  znaczy „bez zmian”. Strzał (`common.SHOT_FIELDS`) idzie w 3 kolejnych stanach (`SHOT_REPEAT`) i ma numer `"n"`,
  po którym gra rozpoznaje powtórzenia.
- Inne misie gra rysuje z opóźnieniem `INTERP_TICKS` (3 ticki = 0,1 s), licząc położenie między dwoma ostatnimi
  stanami (`Game.add_snapshot`, `Game.sample_bears`); gdy stan się spóźnia, najwyżej 2 ticki ruchu jest zgadywane.
  Chwilę, którą rysuje (tick z ułamkiem), gra wysyła w `input` jako `"rt"` – serwer cofa misie dokładnie do niej
  przy sprawdzaniu trafienia (`rewind_positions`), najwyżej o 0,4 s (`REWIND_MAX`).
- Drużyny: serwer co 0,5 s wysyła graczowi `"teams"` (`ask` – ma wybrać, `ok` – które drużyny są otwarte,
  `h`/`b` – ilu tam ludzi i botów, `s` – sekundy do wyboru), gra odpowiada `"team"` z `i` = 0, 1 albo -1 (losowo)
  i ponawia prośbę. Miś gracza, który wybiera (`Player.choosing`), nie jest w grze. Podział: `team_open`,
  `bot_targets`, `balance_teams` w `GameServer`; okienko: `TeamPicker` w `client.py`.
- Tryby: `TEAMPLAY_MODES` w `common.py` = tryby z drużynami; `ROUND_MODES` = tryby z krótkich rund (`bomb`), `MAP_MODES` = tryby do zaznaczenia na mapie.
  W stanie gry `"ts"`, `"lim"`, `"win"` są we wszystkich trybach drużynowych, `"fl"` tylko w `ctf`, `"r"` (stan rundy, jej numer, czas,
  ilu misiów zostało, wynik, kto atakuje) w trybach rundowych, a `"b"` (bomba i kto przy niej pracuje) w `bomb`. Gra wysyła w `input`
  pole `"u": 1`, dopóki gracz trzyma `E` przy ulu.
- `efekty.install_fast_update` podmienia pętlę klatki Ursiny 8.3 na taką, która nie przegląda wszystkich encji;
  `efekty.destroy_tree` usuwa encję razem z jej częściami (sam `destroy()` Ursiny zostawia części na liście).
- Broń to jedna bryła, a miś to 6 brył na stawach (tułów, nogi, głowa, ręce – `make_bear`). Modele są składane raz
  i potem kopiowane (`efekty.shared_model`). `efekty.merge_parts` skleja części w C++ Pandy – ok. 0,01 s
  zamiast 0,2–0,6 s przy `combine()` Ursiny. `flattenStrong()` się nie nadaje: nie skleja brył większych niż limit
  sterownika (np. 3000 wierzchołków), a kula Ursiny ma 2880.
- `efekty.ShotEffects` bierze kulki i kawałki z zapasu (`_Pool`) zamiast tworzyć i kasować encje, a pozycję, obrót
  i skalę ustawia metodami Pandy (`setPos`, `setHpr`, `setScale`).

## Dodawanie trybu

- Zasady trybu to jedna klasa w `tryby.py` (na początku pliku jest opis, o co pyta ją serwer) i wpis w `RULES`.
- W `common.py`: stała i nazwa trybu (`MODE_NAMES`) oraz miejsce w `TEAMPLAY_MODES`, `ROUND_MODES` i `MAP_MODES`.
- Czego tryb wymaga od mapy: `mapa.problems` i `check` w edytorze. Zadania botów: `ai.py`. Napisy i rysowanie: `client.py`.
- Lista trybów w oknie serwera, głosowanie i pytania w konsoli biorą tryby z `MODE_NAMES`; nazwy na liście serwerów są w `siec.MODE_LABELS`.

## Dodawanie broni

- `common.WEAPON_STATS[broń]`: nazwa, znak kratki, rodzaj strzału (`"pistol"`, `"reload"` – pojedyncze strzały
  z przeładowaniem, `"auto"` – seria), `cooldown` (tempo / przeładowanie), `slack` (serwer przyjmuje strzał po
  `cooldown × slack`), `burst`, `damage`, `spread`, `range`, `ammo`. Z niego powstają `WEAPON_NAMES`, `AMMO_PICKUP`,
  `AMMO_MAX`, `RELOAD_TIMES`, `ITEM_WEAPONS` i `ITEM_CHARS`; korzystają `server.can_fire`/`fire`, `ai` i gra.
- W `client.py` tylko wygląd i dźwięk: `AUTO_FIRE` (odrzut, dźwięk serii), `RELOAD_SOUNDS`, `SHOT_LOOK` (wylot lufy,
  kulka, dźwięk cudzego strzału), modele broni. Pompka (śrut) i bazia (wolna kula) mają osobny kod strzału.
- Nowa broń: stałe + wiersz w `WEAPON_STATS`, model (`make_...`, `BEAR_WEAPONS`, `PICKUP_MODELS`), kolor kulek
  (`BALL_COLORS`), wpis w `AUTO_FIRE`/`RELOAD_SOUNDS` i `SHOT_LOOK`, boty (`ai.pick_weapon`, `BOT_BURSTS`).

## Pliki

- `common.py` – stałe rozgrywki, protokół (JSON w UDP, z pobieraniem mapy w kawałkach) i klasa `GameMap`: mapa razem z ruchem z kolizjami,
  wysokością podłogi, raycastem, lotem pocisku i szukaniem drogi (każdy serwer, bot i klient ma własny obiekt mapy).
- `server.py` – serwer: gracze, strzały, trafienia, HP, śmierć, odrodzenie, głosowanie (zasady trybów są w `tryby.py`).
- `tryby.py` – zasady wszystkich trybów gry: punkty, flagi, rundy, bomba, koniec meczu.
- `siec.py` – wyszukiwanie serwerów w LAN: beacon serwera (co 1 s na 255.255.255.255 i adres rozgłoszeniowy
  każdej karty sieciowej; z wersją gry i protokołu, nazwą komputera, mapą, trybem) i lista serwerów w grze; sprawdzanie serwerów z internetu (`ServerProbe`).
- `spis.py` – wspólna lista serwerów w internecie: zgłaszanie serwera i pobieranie listy w grze; `cloudflare/` – program tej listy, `spis-serwerow.json` – jej adres.
- `serwer_okno.py` – okno serwera (CustomTkinter): ustawienia, [Restart], gracze, blokowanie nicków i dziennik.
- `serwer_cfg.py` – plik ustawień serwera `serwer.cfg`: lista ustawień z zakresami i opisami, czytanie, zapis samych zmian.
- `zarzadzanie.py` – zdalne zarządzanie: połączenie, logowanie i polecenia (strona serwera i administratora); `certyfikat.py` – jednorazowy
  certyfikat TLS; `okno_zarzadzania.py` – okno „Serwer w internecie”; `konfigurator.py` – konfigurator `serwer.cfg` w tym oknie; `konsola_gry.py` – konsola administratora w grze; `czat.py` – wiadomości graczy w czasie gry;
  `sejf.py` – zapamiętane hasło administratora (na Windows zaszyfrowane kluczem konta).
- `statystyki.py` – wyniki graczy (`statystyki.json`, ostatnie 20 meczów na nick), skuteczność i podział na równe drużyny.
- `settings.py` – zapis i odczyt ustawień gracza.
- `dziennik.py` – dziennik gry i serwera w pliku (`gra.log`, `serwer.log`) z ograniczeniem rozmiaru.
- `mapa.py` – pliki map: wczytywanie, zapis, lista, sprawdzanie, schowek map pobranych z serwerów; `mapy/` – mapy.
- `edytor_map.html` – edytor map (źródło: `edytor_map_zrodlo.html`).
- `client.py` – klient 3D: arena, ruch misiów (chód, bieg, skok), strzelanie, HUD, feed zabójstw.
- `ekran_startowy.py` – ekran z logo autora (`tekstury/logo.png`) w czasie wczytywania gry.
- `tabela_wynikow.py` – nazwa mapy i typ rozgrywki na starcie mapy oraz tabela wyników pod Tab.
- `karta_serwerow.py` – karta wyboru serwera: zakładki „Sieć lokalna” i „Internet”.
- `aktualizacja.py` – aktualizacja gry z GitHuba: sprawdzenie, pobranie, suma kontrolna, opis wydania; `okno_aktualizacji.py` – okno „Jest nowa wersja gry”.
- `modele.py` – modele broni z prostych brył i misie z gotowych siatek (stałe wylotów luf bez Ursiny, modele po `modele.init()`).
- `model_misia.py` – kształt misia (narzędzie autora; wymaga `pip install numpy`, którego gra i instalator nie potrzebują). Po zmianie kształtu uruchom `python model_misia.py`, a zapisze nowy `mis_siatka.py`.
- `beczulka.py` – beczułka z miodkiem: jedna siatka z napisem i znakiem, bez tekstur.
- `ule.py` – ule do podkładania bomby: trzy na kratce, jedna siatka bez tekstur.
- `ruch_misia.py` – ruch misia: bieg, skok, lądowanie, upadek i oddech.
- `efekty.py` – efekty strzałów: kolorowe kulki z lufy i ich rozpad na kawałki, odtwarzanie dźwięków, pszczółki przy plastrach miodu i ulach, shadery łąki i ścian.
- `tekstury.py` – generator tekstur (trawa łąki, stary ceglany mur, świeże deski, plaster miodu, beton, dachówka, papa); gotowe pliki .png są w `tekstury/`.
- `mgielka.py` – zielona mgiełka po bąku misia (klawisz P), tylko grafika; zasady są w `server.py`.
- `wybuch.py` – wybuch bomby przy ulu: fontanna miodu, plamy na mapie i na ekranie gracza, rój pszczół (tylko grafika).
- `dzwieki.py` – generator dźwięków (czysty Python); gotowe pliki .wav są w `dzwieki/`.
- `ai.py` – mózg botów działających w serwerze (flagi, bomba i obrona uli; wybór broni, szukanie broni i beczułek).
- `bot.py` – narzędzie testowe: boty łączące się z serwerem przez sieć.
- `sprawdz_biblioteki.py` – sprawdza wersje zainstalowanych bibliotek według `requirements*.txt` (nic nie instaluje).
- `sprawdz_edytor.py` – porównuje sprawdzanie map w edytorze (JS, przez Node.js) i w grze.
- `sprawdz_serwer.py` – wysyła do serwera zepsute i losowe pakiety i sprawdza, czy gra toczy się dalej (`python sprawdz_serwer.py`).
- `sprawdz_internet.py` – udawany internet (opóźnienie, nierówne i zgubione pakiety): sprawdza grę przy 50, 100 i 200 ms albo pozwala tak pograć (`--serwer`).
- `zmierz_serwer.py` – mierzy z udawanymi graczami, czy komputer wystarczy na serwer (czas ticka, zmiana mapy).
- `serwer/` – paczki z samym serwerem: `buduj_paczki.py`, a w `linux/` i `windows/` instalacja i instrukcja dla danego systemu.
- `sprawdz_wersje.py` – sprawdza, czy numer wersji jest ten sam w `common.py`, `wersja.txt`, `edytor_map.html` i `CHANGELOG.md`.
- `sprawdz_nazwy.py` – sprawdza, czy pliki gry nie sięgają po nazwy, których w innych plikach już nie ma (woła go też `Buduj_Instalator.bat`).
- `LICENSE`, `Licencja.txt` – licencja MIT (oryginał i polska wersja z listą licencji bibliotek).
- `Instrukcja_MiskiLL.md`, `Instrukcja_MiskiLL.pdf` – instrukcja dla graczy i do serwera na VPS. PDF jest kopią pliku .md
  i to on trafia do instalatora.
- `CHANGELOG.md` – historia wersji.
- `Buduj_Instalator.bat` – jeden skrypt: buduje pliki .exe (PyInstaller) i instalator (`MiskiLL.iss`, Inno Setup 7 lub 6).
  Przepis PyInstallera (`MiskiLL.spec`) jest zapisany na końcu tego skryptu – skrypt tworzy z niego plik `.spec`
  na czas budowania i potem go kasuje, więc `.spec` nie trafia do repozytorium.
- `miski.ico` – ikona.
- `wersja.txt` – nazwa programu, wersja i autor.

Mapy tworzy się w edytorze (wyżej). Plik mapy ma listę pięter `stories`; w każdym piętrze `tiles` to znaki kratek:
`#` cegła, `W` drewno, `M` miód, `C` beton, `.` podłoga, `S` wspólny start, `b`/`p` starty drużyn, `B`/`P` flagi,
`G`/`K`/`U`/`Z`/`N` bronie (pompka, szturmak, polewaczka, bazia, snajpa), `+` beczułka z miodkiem, `1`/`2` ule A i B,
a na piętrze także `-` (pusto) i `=` (kratka dachu z murkiem przy krawędzi); `heights` to cyfry 0–6 (poziom podłogi), `floors` to `t` (trawa), `c` (beton)
albo `d` (deski), a na dachu `r` (dachówka) albo `a` (papa). `modes` to tryby gry (`dm`, `tdm`, `ctf`, `bomb`). Liczby (obrażenia, prędkość itd.) też są w `common.py`.

## Założenia i ograniczenia

- **Ruch liczy klient**, a serwer pilnuje, żeby miś był tylko tam, dokąd mógł dobiec. Gdy gra podaje inne miejsce, serwer
  odsyła jej poprawną pozycję. Po całkowitej przerwie w sieci dłuższej niż ok. 1 s gracz może się więc cofnąć.
  Dzięki temu ruch jest płynny bez kodu przewidywania.
  Strzały, trafienia i życie liczy wyłącznie serwer.
- Punkt za przechwycenie wymaga własnej flagi w bazie (jak w klasycznym CTF).
- Mapa ma parter i najwyżej dwa piętra (piętro 1 i piętro 2), a nad piętrem 2 mogą być jeszcze dachy. Dachy są tylko płaskie.
  W środku gry każda kratka to „słupek” z listą pełnych odcinków (podłoga, ściana, strop), więc pod mostem
  da się przejść, a strzały, skoki i boty liczą się tak samo na parterze, na piętrze i pod stropem.
- Nie ma power-upów.
- **Dźwięki bez kierunku i bez ścian** – głośność zależy tylko od odległości (nie słychać, z której strony
  ktoś idzie, a ściana nie tłumi dźwięku).
- Misie są złożone z kul (bez gotowego modelu 3D); kończyny animuje kod, bez szkieletu i plików animacji.
- Prosty shader oświetlenia (`basic_lighting_shader`), bo ładniejszy shader z cieniami
  wywracał się na programowym OpenGL; na zwykłych kartach można go później włączyć.
- **Zabezpieczenia:** serwer wpuszcza grę dopiero, gdy powtórzy losowy znacznik wysłany na jej adres, a potem wymaga go w każdym
  pakiecie. Hasło nie jest wysyłane wprost, tylko jako skrót; po 5 złych hasłach adres czeka 30 s. Lunetę i cofanie strzału
  ogranicza serwer.
- **Czego nie ma:** pakiety nie są szyfrowane. Kto podsłucha sieć, widzi grę i może próbować odgadnąć słabe hasło, więc wybierz
  długie i nieużywane nigdzie indziej. Serwer nie rozpozna gry, która sama celuje albo biega do 25% za szybko.

## Licencja

Gra jest darmowa i udostępniona na licencji **MIT** – zob. [LICENSE](LICENSE) (wiążący tekst angielski)
i [Licencja.txt](Licencja.txt) (polskie tłumaczenie, wyłączenie odpowiedzialności, licencje użytych bibliotek).
Copyright (c) 2026 Krzysztof Markowski. Kod źródłowy: repozytorium **MiskiLL** na GitHubie.

Użyte biblioteki zachowują własne licencje: Ursina (MIT), Panda3D (zmodyfikowana BSD, z bibliotekami
zewnętrznymi m.in. na LGPL), CustomTkinter (MIT), Pillow (MIT-CMU), PyInstaller (GPL z wyjątkiem dla budowanych programów) i inne.


Autor: Krzysztof Markowski (StaryDooh)
