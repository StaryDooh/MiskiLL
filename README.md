# Miśki LL – wersja 0.0.5.0

Zręcznościowa gra FPS dla dzieci w sieci lokalnej (LAN), w której rywalizują ze sobą misie:
drużyna misiów brunatnych kontra drużyna misiów polarnych. Historia zmian: [CHANGELOG.md](CHANGELOG.md).
Klient w prawdziwym 3D (Ursina / Panda3D), serwer w czystym Pythonie (UDP).

![Zrzut ekranu](zrzut_ekranu.png)

## Instalator (dla graczy)

Prosta instrukcja dla graczy (także dla dzieci) jest w pliku **`Instrukcja.txt`** – po instalacji
w menu Start: Miśki LL → Instrukcja.

Najprościej: uruchom **`MiskiLL-Instalator-<wersja>.exe`**. Instalator:

- instaluje grę (domyślnie dla wszystkich użytkowników; w okienku można wybrać „tylko dla mnie”, wtedy bez administratora),
- dodaje skróty w menu Start: **Miśki LL**, **Serwer gry**, **Edytor map**, **Instrukcja**, **Aktualizacja** (strona najnowszego wydania na GitHubie), **Moje mapy**, opcjonalnie na pulpicie,
- może dodać regułę Zapory Windows dla sieci prywatnej (sieć domowa powinna być w Windows ustawiona jako *prywatna*);
  od 0.0.4.12 po zaznaczeniu tej opcji pyta w osobnym oknie, czy zezwolić na grę także w sieciach *publicznych*
  („Tak” = reguła `profile=private,public`, domyślnie „Nie”; instalacja cicha = tylko prywatna),
- folderu na własne mapy (`Dokumenty\MiskiLL\mapy`) nie tworzy – zakłada go sama gra albo serwer przy starcie,
  zawsze w Dokumentach osoby, która gra (od 0.0.4.0; ważne, gdy grę instaluje rodzic hasłem administratora
  na koncie dziecka). Skróty „Moje mapy” i „Edytor map” uruchamiają `MiskiLL-Serwer.exe --otworz-mapy` / `--edytor`,
  który zakłada folder i otwiera go (albo edytor), bez okna serwera.

**Aktualizacja:** uruchom instalator nowszej wersji. Sam znajdzie zainstalowaną grę, zamknie ją, podmieni pliki
i zostawi ustawienia gracza (`%APPDATA%\MiskiLL`) oraz mapy z `Dokumenty\MiskiLL\mapy`.
Odinstalowanie: „Odinstaluj Miśki LL” w menu Start albo w Ustawieniach Windows.

### Budowanie instalatora

1. Zainstaluj [Inno Setup](https://jrsoftware.org/isdl.php) w wersji 7 (działa też 6.3 lub nowsza).
   Skrypt sam znajdzie kompilator (typowe foldery, rejestr Windows, PATH); można też podać go ręcznie:
   `set ISCC=C:\ścieżka\ISCC.exe` przed uruchomieniem skryptu.
2. Kliknij dwukrotnie **`Buduj_Instalator.bat`** (jeden skrypt do wszystkiego). Użyje zainstalowanego
   Pythona z Ursiną, sprawdzi wersje bibliotek (`sprawdz_biblioteki.py` – według `requirements.txt`
   i `requirements-narzedzia.txt`), a pip uruchomi tylko wtedy, gdy czegoś brakuje albo wersja jest spoza zakresu.
   Potem zbuduje pliki .exe
   w trybie katalogu, a potem instalator z `MiskiLL.iss`. Wynik: `MiskiLL-Instalator-<wersja>.exe` w głównym folderze projektu.
   Opcja `Buduj_Instalator.bat /bezexe` używa już zbudowanego `dist\MiskiLL`.
3. Numer wersji instalatora jest brany z `wersja.txt`. Przy nowej wersji zmień go tam i w `common.py` (`GAME_VERSION`) –
   skrypt przerwie budowanie, jeśli numery w tych dwóch plikach się różnią. Po przebudowaniu edytora map uruchamia też
   `sprawdz_wersje.py`, który porównuje numer (i dopisek „wersja testowa”) w `common.py`, `wersja.txt`,
   `edytor_map.html` i najnowszym wpisie `CHANGELOG.md`. Można go uruchomić samemu: `python sprawdz_wersje.py`.
   **Nie zmieniaj `AppId` w `MiskiLL.iss`** – po nim instalator rozpoznaje grę do aktualizacji.

## Uruchamianie ze źródeł

Potrzebny Python 3.11 lub nowszy (3.10 na Windows nierówno odmierza ticki serwera).

```
pip install -r requirements.txt
```

Wersje bibliotek mają górną granicę (od 0.0.6.36): Ursina 8.3 (szybsza pętla klatki `efekty.install_fast_update`
zna tylko tę wersję), Panda3D 1.10, CustomTkinter 5. Nowszą wersję dopuszczać świadomie, po sprawdzeniu gry.
Narzędzia autora (PyInstaller, Pillow dla `tekstury.py`) są w `requirements-narzedzia.txt`;
`python sprawdz_biblioteki.py` pokazuje, czy zainstalowane biblioteki pasują.

Ursina jest potrzebna tylko klientowi. Serwer potrzebuje CustomTkintera (okno serwera); bez niego
(albo z opcją `--konsola`) działa w konsoli na samym standardowym Pythonie.

## Wersja .exe bez instalatora (Windows, bez instalowania Pythona)

`Buduj_Instalator.bat` (wyżej) przy okazji zostawia gotową grę w katalogu `dist\`:

- `dist\MiskiLL\` – `MiskiLL.exe` (gra), `MiskiLL-Serwer.exe` (serwer z botami, w okienku), folder `mapy`,
  `edytor_map.html`, katalog `_internal` z bibliotekami oraz `wersja.txt`, README i CHANGELOG.

Ten katalog można też po prostu skopiować na inny komputer i uruchomić `MiskiLL.exe` – bez instalatora.

**Dziennik (od 0.0.6.41):** gra i serwer w wersji .exe nie mają okna konsoli. Komunikaty i błędy zapisują się
w `%APPDATA%\MiskiLL\gra.log` i `serwer.log` (ze źródeł – także w konsoli). Plik większy niż 1 MB staje się
`gra.1.log` (starszy jest kasowany), więc na dysku leżą najwyżej ok. 2 MB na program (`dziennik.py`).
Gdy gra .exe zakończy się błędem, okienko podaje ścieżkę do dziennika.
Od 0.0.6.42 gra zapisuje tam też wiersze `EKRAN […]` (DPI, monitory, rozmiar okna) – przy kłopotach z pełnym
ekranem warto przysłać `gra.log`.

**Odporność serwera (od 0.1.0.0):** błąd sieci (np. chwilowo wyłączone Wi-Fi) ani nieprzewidziany błąd w grze
nie zatrzymują serwera – trafiają do `serwer.log`, a gra trwa. Gdyby serwer mimo to stanął, okno serwera samo
uruchomi go ponownie (najwyżej 3 razy w ciągu 5 minut).
Katalog `_internal` musi zostać obok plików .exe. Windows może ostrzec przed nieznanym wydawcą
(pliki nie są podpisane): „Więcej informacji” → „Uruchom mimo to”.

Numer wersji i autor są w `wersja.txt`; numer wersji w kodzie to `GAME_VERSION` w `common.py`.

## Gra w sieci lokalnej

1. Na jednym komputerze uruchom serwer. Otwiera się **okno serwera** (CustomTkinter) i serwer od razu
   działa z ostatnimi ustawieniami; przy pierwszym uruchomieniu: „Leśna Polana 32-21”, 6 botów, poziom 30.
   W oknie zmienia się mapę, tryb (flagi / każdy na każdego), limit flag albo fragów, liczbę botów i ich poziom;
   **[Restart]** uruchamia serwer z nowymi ustawieniami po 5 sekundach (gracze dostają ostrzeżenie
   w grze, a potem same łączą się ponownie i wczytują nową mapę). Okno pokazuje też graczy z wynikami,
   dziennik i adres komputera. Ustawienia są w pliku `serwer.cfg` (niżej: „Plik ustawień
   serwera”).
   **Blokowanie nicków:** kliknięcie nicka gracza na liście w oknie serwera (i potwierdzenie) blokuje
   ten nick na stałe – gracz od razu wylatuje z gry, a przy próbie wejścia widzi
   „Widzę Cię!!! Zmień nazwę użytkownika!” i menu z polem na nową nazwę. Wielkość liter i spacje
   nie mają znaczenia („Zły Miś” = „złymiś”), a od 0.0.3.8 także kropki i inne znaki, liczba na końcu, ogonki,
   powtórzone litery, cyfry udające litery („Z1y M1ś”) i podobne litery z cyrylicy lub greki.
   Blokada nicku z numerem („Miś 2”) nie wpuści też „Misia” – to ta sama rodzina nicków.
   **Nicki bez powtórzeń (od 0.0.3.8):** gdy nick jest już zajęty (albo prawie taki sam), serwer dopisuje numer
   („Miś 2”); przedrostek „Bot-” mają tylko boty – człowiekowi serwer go zdejmuje („Bot-Panda” → „Panda”).
   Gdy nick się zwolni, „Miś 2” sam wraca do nicku „Miś”.
   **Przedrostek „Bot-” (od 0.0.6.37):** w oknie serwera pole „Przedrostek „Bot-” przed imionami botów” (albo opcja
   `--przedrostek tak|nie`, w `serwer.cfg`: `przedrostek`). Bez przedrostka boty nazywają się „Gumiś”,
   „Mariola”…; gracz, który chce imię bota, dostaje je – ten bot ustępuje mu miejsca pierwszy. Imion botów jest 16
   (`ai.BOT_NAMES`) – tyle, ile miejsc w grze.
   **Drużyny w trybie flag (od 0.1.1.0):** przełącznik „Przydział do drużyn:” w oknie serwera (albo opcja
   `--druzyny auto|wybor`, w `serwer.cfg`: `druzyny`). „Autobalans” – drużyny dobiera serwer;
   „Wybierają gracze” – gra pyta o drużynę przy wejściu, a w menu Esc można ją zmienić. Zasady – niżej, w „Zasady trybu CTF”.
   **Powrót po awarii (od 0.0.4.3):** gdy gra się wysypie albo zostanie zamknięta bez wychodzenia z menu,
   a gracz od razu uruchomi ją znowu z tym samym nickiem, dostaje z powrotem swojego misia (wynik, drużyna,
   miejsce na mapie) – zamiast nowego misia z numerem obok „ducha”.
   **Konsola (`--konsola`):** komendy `lista`, `zablokuj <nr albo nick>` (nick z samych cyfr: `zablokuj "5"`; sam numer bez takiego gracza – komunikat, od 0.0.6.41), `odblokuj <nick>`, `zablokowane`, `pomoc`.
   Przycisk **Zablokowane nicki** pokazuje listę,
   pozwala odblokować nick albo dopisać go ręcznie. Lista leży w `zablokowane.json` obok `serwer.cfg`.
   **Blokowanie adresów IP (od 0.0.3.10):** dla graczy, którzy notorycznie łamią zasady. Kliknięcie gracza
   na liście pyta: „Zablokuj nick”, „Zablokuj IP” albo „Nick i IP” (lista graczy pokazuje adres IP każdego
   człowieka). Zablokowany komputer nie wejdzie pod żadną nazwą i widzi „Ten komputer ma zakaz gry na tym
   serwerze!” (od razu, mapy też nie dostaje). Przycisk **Zablokowane IP** pokazuje listę (adres, nick
   gracza w chwili blokady, data), pozwala odblokować adres albo dopisać go ręcznie – pojedynczy adres
   (`192.168.1.23`) albo całą sieć (`192.168.1.0/24`). Lista leży w `zablokowane_ip.json` obok
   `zablokowane.json`. Adresu tego komputera (i `127.0.0.1`) nie da się zablokować – gra na komputerze
   z serwerem też by nie weszła. Uwaga: router (DHCP) może po czasie dać komputerowi inny adres.
   Konsola: `zablokujip <nr albo adres>`, `odblokujip <adres>`, `zablokowaneip`.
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
   python server.py --poziom 40    # celność botów 40%
   python server.py --mapa miodowe_wzgorza_32_21   # mapa z folderu mapy
   python server.py --limit 5      # CTF do 5 przechwyceń
   python server.py --mode dm      # każdy na każdego
   python server.py --fragi 20     # każdy na każdego do 20 fragów (domyślnie 15)
   python server.py --przedrostek nie   # boty bez przedrostka „Bot-” („Gumiś” zamiast „Bot-Gumiś”)
   python server.py --druzyny wybor     # tryb flag: drużyny wybierają gracze (auto = dobiera serwer)
   python server.py --bezczynnosc 60   # wyrzucaj stojących bez ruchu po 60 s (domyślnie 30, 0 = nigdy)
   python server.py --konsola      # bez okna (pyta o ustawienia: Enter = jak ostatnio, Z = zmień)
   python server.py --otworz-mapy  # tylko otwórz folder „Moje mapy” (założy go) – skrót z menu Start
   python server.py --edytor       # tylko otwórz edytor map w przeglądarce (najpierw założy „Moje mapy”)
   ```
   **Wyrzucanie nieaktywnych (od 0.0.3.9):** kto przez 30 s nie chodzi, nie skacze, nie obraca się
   i nie strzela, wylatuje z gry (to nie blokada). Czas, gdy miś czeka na odrodzenie albo trwa przerwa
   po rundzie, się nie liczy. Wyrzucony widzi napis „Twój miś za długo stał bez ruchu” i wraca do gry
   jednym kliknięciem w okno (gra łączy się wtedy od nowa). Na jego miejsce wchodzi bot.
   Od 0.0.6.40: z otwartym menu Esc (ustawienia, wpisywanie nicku) gra wysyła w `input` pole `"mn": 1`, a serwer
   czeka wtedy 2 minuty (`MENU_IDLE_TIMEOUT`); otwarcie i zamknięcie menu liczy się jako ruch.
   **Pusta nazwa (od 0.0.6.40):** gracz bez nazwy (albo z samym „Bot-”) dostaje „Wstydliwy_1”, „Wstydliwy_2”…
   (pierwszy wolny numer) – także po zmianie nazwy na pustą w menu.
2. Na każdym komputerze (także na tym z serwerem) uruchom klienta:
   ```
   python client.py             # pełny ekran
   python client.py --okno      # w oknie
   ```
   Przy pierwszym uruchomieniu otworzy się menu: wpisz nazwę misia i kliknij „Wróć do gry”.
   Klient sam szuka serwerów w LAN (ok. 2–3 sekundy) i łączy się z ostatnio wybranym albo pierwszym
   w tej samej wersji. Gdy w sieci jest kilka serwerów, **lista jest w menu Esc** (komputer, mapa, tryb,
   liczba misiów; serwer w innej wersji jest oznaczony) – kliknięcie przełącza grę na inny serwer.
   Gdy przy starcie nie ma żadnego serwera, gra szuka dalej i sama połączy się z pierwszym, który się pojawi.
   Jeśli to nie pomoże, podaj adres ręcznie:
   `python client.py --host 192.168.1.20` (albo nazwa komputera z serwerem, np. `--host pokoj-tata`).
   Gra przyjmuje pakiety tylko od tego serwera (od 0.0.3.2) – inny komputer w sieci nie podrzuci fałszywego stanu gry.
   Uszkodzony pakiet (np. od serwera z innej wersji) gra pomija i działa dalej (od 0.0.3.3).
3. Firewall musi przepuszczać **UDP 27960** (gra) i **UDP 27961** (wyszukiwanie serwera).
   Windows zwykle zapyta o to przy pierwszym uruchomieniu – zezwól dla sieci prywatnej.

### Plik ustawień serwera – `serwer.cfg` (od 0.1.2.0)

Zwykły plik tekstowy: jedno ustawienie w linii, komentarze po `//`. Serwer tworzy go przy pierwszym uruchomieniu
(z opisem każdego ustawienia) i czyta przy każdym starcie, w oknie i w konsoli.

- Windows: `%APPDATA%\MiskiLL\serwer.cfg` – otwiera go przycisk **serwer.cfg** w oknie serwera.
- Linux: `~/.config/miskill/serwer.cfg`.
- Inne miejsce: `python server.py --cfg PLIK`. Każdy serwer na tym samym komputerze może mieć własny plik i port.

| Ustawienie | Wartości | Na początku | Co robi |
|---|---|---|---|
| `port` | 1–65535 | 27960 | port UDP serwera |
| `mapa` | plik z folderu `mapy`, `moje/…`, `pobrane/…` albo pełna ścieżka | `lesna_polana_32_21.json` | mapa na start |
| `tryb` | `ctf`, `dm` | `ctf` | flagi albo każdy na każdego |
| `limit` | 1–20 | 3 | flagi: ile przechwyceń wygrywa rundę |
| `fragi` | 1–50 | 15 | każdy na każdego: ile fragów wygrywa rundę |
| `druzyny` | `auto`, `wybor` | `auto` | przydział do drużyn: serwer albo gracze |
| `boty` | 0–16 | 6 | miejsca dla botów |
| `poziom` | 1–100 | 30 | celność botów w procentach |
| `przedrostek` | `tak`, `nie` | `tak` | „Bot-” przed imionami botów |
| `bezczynnosc` | 0–3600 | 30 | po ilu sekundach bez ruchu gracz wylatuje (0 = nigdy) |

- Po ręcznej zmianie uruchom serwer ponownie; w oknie wystarczy **[Restart]** (tylko `port` wymaga zamknięcia okna).
- [Restart] zapisuje do pliku tylko to, co zmieniono w oknie. Komentarze i ręczne zmiany zostają. Gdy to samo
  ustawienie zmieniono w oknie i w pliku, wygrywa okno.
- Pomyłka w pliku nie zatrzymuje serwera: w dzienniku jest ostrzeżenie z numerem linii, a serwer bierze wartość
  początkową (za duża albo za mała liczba – najbliższa dozwolona). Brakujące ustawienia serwer dopisze na końcu pliku.
- Ustawienia ze starszej wersji (`serwer.json`) przechodzą same przy pierwszym starcie; stary plik dostaje nazwę
  `serwer-stary.json` i nie jest już używany.
- Konsola: `python server.py --konsola` pokazuje ustawienia i czeka na Enter; z `--cfg PLIK` albo bez klawiatury
  (usługa w systemie) startuje od razu, bez pytań.
- Listy blokad (`zablokowane.json`, `zablokowane_ip.json`) są osobno, w folderze ustawień.

## Edytor map

Otwórz **`edytor_map.html`** w przeglądarce (dwuklik; działa bez internetu).

- Wybierz narzędzie po lewej (albo klawisz 1–9, 0) i maluj lewym przyciskiem myszy; prawy przywraca podłogę.
- **Niezapisane zmiany (od 0.0.6.39):** zamknięcie albo odświeżenie karty z niezapisaną mapą – przeglądarka pyta,
  czy na pewno. Co chwilę mapa trafia też do kopii roboczej przeglądarki (`localStorage`): po zamknięciu bez zapisu
  edytor przy następnym otwarciu proponuje jej przywrócenie. Nowa mapa, przykład albo plik zamiast niezapisanej
  mapy – też pytanie. Mapa od 4×4 do 64×64 kratek (jak w grze; wcześniej edytor pozwalał od 8×8).
- **Bronie** (od 0.0.6.0) – osobna grupa narzędzi. **Pompka** (`G`), **Szturmak** (`K`), **Polewaczka** (`U`), **Bazia** (`Z`) i **Snajpa** (`N`) to podłoga, na której leży ta broń do podniesienia.
  Mapa z bronią zapisuje się w formacie 3 (starsze wersje gry jej nie wczytają, napiszą, że jest z nowszej wersji);
  mapa bez broni – dalej w formacie 2.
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
- **Tryby gry** – zaznacz, do jakich trybów nadaje się mapa („każdy na każdego” zawsze, „przechwytywanie flagi”
  do wyboru). Serwer nie uruchomi trybu flagi na mapie, która nie jest do niego oznaczona.
- **Wysokość** maluje poziom podłogi 0–6 (pół misia na poziom). Różnica 1 poziomu to schody,
  2 poziomy trzeba przeskoczyć, wyższe stopnie są nie do przejścia (ale zeskoczyć można z każdej wysokości).
  Podwyższenia i schody są betonowe. W grze miś wchodzi na stopień od razu, a kamera dojeżdża płynnie
  (od 0.0.6.24, `step_smooth` w `client.py`: ok. 0,2 s, najwyżej jeden stopień w tyle).
- **Rodzaj podłogi** maluje się osobno – zmienia tylko wygląd: na parterze trawa, beton albo deski, na piętrze deski albo beton.
- **Symetria** lewo↔prawo sama stawia odbicie dla drugiej drużyny – mapa CTF jest uczciwa.
- Po prawej jest obracany podgląd 3D (z piętrem albo bez) i **Sprawdzenie mapy** (flagi, starty, czy da się dojść
  do flag także po schodach, czy na całe piętro da się wejść, czy miś mieści się pod stropem).
- **Zapisz mapę** zapisuje plik `.json`. Włóż go do folderu **`Dokumenty\MiskiLL\mapy`** (skrót „Moje mapy”
  w menu Start) albo do folderu `mapy` obok serwera i uruchom serwer:
  wybierz mapę z listy w oknie serwera (i kliknij [Restart]) albo podaj `--mapa nazwa_pliku`. Gracze dostają mapę od serwera automatycznie.

**Rozpowszechnianie map (od 0.0.3.6):** mapa pobrana z cudzego serwera trafia też do
`Dokumenty\MiskiLL\mapy\pobrane`. Okno serwera pokazuje ją na liście z dopiskiem „(pobrana)”, więc każdy,
kto zagrał na tej mapie, może postawić z nią własny serwer (a od niego pobiorą ją kolejni). Nowsza wersja
mapy o tej samej nazwie zastępuje starszą; mapy, które gracz już ma w swoich folderach, nie są kopiowane.
Mapy pobrane przed 0.0.3.6 (ze schowka) są kopiowane raz, przy pierwszym otwarciu listy map w serwerze.

**Mapy o tej samej nazwie pliku (od 0.0.3.7):** serwer zapamiętuje mapę razem z folderem:
`plik.json` – mapa dołączona do gry, `moje/plik.json` – „Moje mapy”, `pobrane/plik.json` – mapa pobrana.
Na liście w oknie serwera mapy z „Moich map” mają dopisek „(moja)”, a pobrane – „(pobrana)”, więc przerobiona
`lesna_polana_32_21.json` w „Moich mapach” to osobna pozycja i serwer wczyta właśnie ją.
Te same nazwy działają w `--mapa` (np. `--mapa moje/lesna_polana_32_21`); sama nazwa pliku, jak dawniej,
oznacza najpierw folder gry, potem „Moje mapy”.

Jak gra dostaje mapę od serwera: serwer podaje tylko nazwę mapy i jej **skrót SHA-256** (kilkadziesiąt bajtów).
Gra sprawdza, czy ma już mapę z tym skrótem – w schowku `%APPDATA%\MiskiLL\mapy_pobrane`
(Linux: `~/.config/miskill/mapy_pobrane`), w folderach map albo jako mapę wbudowaną – i wtedy od razu wchodzi do gry.
Jeśli nie ma, pobiera ją w małych kawałkach (spakowanych zlib, każdy mieści się w jednym pakiecie UDP),
prosi ponownie o zgubione, sprawdza skrót i zapisuje mapę w schowku na następny raz.
W czasie pobierania na dole ekranu widać zielony pasek postępu z napisem „Trwa pobieranie nowej mapy...”.
Skrót liczony jest z zawartości, więc mapa poprawiona w edytorze pod tą samą nazwą to dla gry nowa mapa –
nikt nie zagra na starej wersji. Do gry (i pod kule botów) miś wchodzi dopiero, gdy ma już mapę.
W schowku zostaje 100 ostatnio używanych map.
Żeby nie wczytywać przy tym wszystkich map z folderów, gra pamięta skrót każdego pliku mapy (ścieżka, czas
zmiany i rozmiar pliku → nazwa i skrót) w `%APPDATA%\MiskiLL\skroty_map.json` (Linux: `~/.config/miskill/`).
Wczytywane są tylko pliki nowe albo zmienione; plik spisu można bez obaw usunąć – gra zbuduje go od nowa.
- Mapy domyślne (także przykłady w edytorze) – od 0.0.6.12 przerobione przez autora pod nowe bronie
  (bronie leżą na podłodze): „Biegajnik” 64×64, „Leśna polana” 32×21, „Miodowa wieża” 32×21 (piętra 1 i 2),
  „Miodowe pola” 50×40, „Miodowe wzgórza” 32×21, „Miodowy most” 32×21 (piętro 1), „Podniesienie” 32×21
  (piętra 1 i 2), „Smaczne popołudnie” 41×41 (piętro 1) i „Wielki las” 64×64. Instalator przed kopiowaniem
  usuwa cały folder `mapy` w folderze gry, więc stare mapy nie zostają.

Edytor to plik złożony przez `python mapa.py` ze źródła `edytor_map_zrodlo.html`
(wstawia przykładowe mapy, numer wersji i rozmiary mapy z `common.py`). Format pliku mapy jest opisany w `mapa.py`.
Edytor ma własną (JavaScript) kopię zasad ruchu i sprawdzania mapy (`buildWorld`, `reachable`, `check`).
`python sprawdz_edytor.py` (wymaga Node.js) uruchamia ją na wszystkich mapach z `mapy/` i setkach ich losowo
zepsutych odmian i porównuje werdykt z grą (`mapa.problems`) – po każdej zmianie zasad ruchu lub sprawdzania.

**Wersja formatu mapy.** Od 0.0.3.0 edytor zapisuje mapy w formacie **2** (`"version": 2`): lista pięter
`stories` (parter, piętro 1, od 0.0.3.1 także piętro 2) i tryby gry `modes`. Gra i edytor dalej wczytują stare mapy (format 1 = sam parter).
Mapa z formatu nowszego niż gra jest odrzucana komunikatem „ta mapa jest z nowszej wersji gry” – nie wczyta się
po cichu bez pięter. Starsze wersje gry (do 0.0.2.7) nie wczytają mapy w formacie 2 (zgłoszą błąd, zamiast jej spłaszczyć).

### Boty

Boty działają wewnątrz serwera. Liczba podana przy starcie to **miejsca dla botów**:
każdy człowiek, który dołącza, zajmuje miejsce jednego bota, a gdy wychodzi, bot wraca.
Przykład: `--boty 6`, gra 2 ludzi → na mapie są 4 boty; dołącza trzeci człowiek → 3 boty.
W CTF boty dopełniają drużyny ludzi do równych; bot może przejść do drugiej drużyny. Samotny człowiek ma w CTF
zawsze choć jednego bota przeciwko sobie (jeśli miejsc dla botów jest więcej niż 0).
W trybie każdy na każdego boty walczą w ruchu (bieg na boki, trzymanie dystansu, pościg za celem)
i wędrują po całej mapie. Na mapach z piętrem boty chodzą po schodach, wchodzą na piętro, zeskakują
z niego i strzelają w dół albo w górę – ale tylko tam, gdzie nie zasłania strop (przez otwory i z krawędzi).
Boty nie skaczą: na podwyższenie wyższe o 2 poziomy nie wejdą. Gdy flaga leży w takim miejscu, czekają,
aż wróci do bazy. Drogę liczą po grafie mapy, który serwer buduje raz przy starcie, a odległości do celu
(flagi, bazy) są wspólne dla wszystkich botów – nawet 16 botów na mapie 64×64 zajmuje serwerowi ułamek
milisekundy na tick.

**Gdy nikt nie gra, gra stoi** (od 0.0.4.14). Bez żadnego człowieka na serwerze boty zatrzymują się tam, gdzie są,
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
| Lewy przycisk myszy | strzał (psikacz: trzymanie = seria; szturmak: seria do 9 kulek, polewaczka: seria do 17 kulek, potem nowe kliknięcie; pompka, bazia i snajpa: każdy strzał to osobne kliknięcie) |
| Prawy przycisk myszy | luneta snajpy: kliknięcie włącza, następne wyłącza (przybliżenie, wolne celowanie, lufa się kołysze) |
| 1–6, kółko myszy | broń: 1 psikacz (różnokolorowy), 2 pompka (zielona), 3 szturmak (pomarańczowy), 4 polewaczka (czerwona), 5 bazia (niebieska), 6 snajpa (szaro-brązowa); bronie 2–6 trzeba podnieść z podłogi |
| W A S D | ruch |
| Spacja | skok |
| Tab (przytrzymaj) | tabela wyników |
| Esc | menu ustawień (nazwa, czułość myszy, pole widzenia, oś Y, pełny ekran, rozdzielczość, serwery w sieci, wyjście) |
| F11 | pełny ekran / okno |

## Ustawienia

Ustawienia zapisują się same przy każdej zmianie w menu (Esc), w pliku `ustawienia.json`:

- Windows: `%APPDATA%\MiskiLL\ustawienia.json`
- Linux: `~/.config/miskill/ustawienia.json`

Plik leży w folderze użytkownika, a nie w katalogu gry, więc ustawienia zostają po wgraniu
nowszej wersji. Czułość 1,0 oznacza 0,03° obrotu na każdy piksel ruchu myszy (zakres 0,1–10).
Do wersji 0.0.0.7 czułość 1,0 była ponad 3 razy szybsza; zapisane ustawienia są przeliczane automatycznie.
**Pole widzenia** (70–120°, domyślnie 100°) – im większe, tym szerzej widać i tym mniejsze są misie z bliska.
**Rozdzielczość**: „natywna” (rozdzielczość monitora) albo jedna z typowych mniejszych. Pełny ekran to zawsze
okno bez ramek na cały monitor – gra nie zmienia trybu monitora. Mniejsza rozdzielczość na pełnym ekranie dotyczy
tylko obrazu 3D (rozciąganego na cały ekran; napisy i menu zostają ostre) – przydaje się na słabym komputerze;
w oknie to rozmiar okna. Nowa rozdzielczość działa na próbę: gra pyta „Czy obraz jest dobry?” i bez potwierdzenia
w 10 s wraca do ustawienia fabrycznego: 1280x720 (na mniejszym monitorze – jego rozdzielczość). Od tego ustawienia
gra zaczyna przy pierwszym uruchomieniu; zapisane wcześniej ustawienia zostają. Na Windowsie z powiększeniem ekranu (125%, 150%) gra rysuje w pełnej
rozdzielczości monitora (wcześniej system rozciągał mniejszy obraz).
Opcja `--name Uszatek` zmienia nazwę tylko na jedną grę.

## Zasady trybu CTF (przechwytywanie flagi)

- Drużyny: **Brunatne** (baza po lewej) i **Polarne** (po prawej). Zależnie od ustawienia serwera dobiera je serwer
  (autobalans) albo wybierają gracze: okienko przy wejściu (klawisze 1, 2, 3 = losowo; po 20 s wybiera serwer),
  a potem zmiana w menu Esc (miś wraca po 6 s w nowej bazie, bez zgonu na koncie).
- Drużyny (ludzie i boty) różnią się najwyżej o 1 misia i żadna nie jest pusta. Przy autobalansie także sami ludzie są
  podzieleni po równo; przy wyborze koledzy mogą grać razem przeciw botom. Gdy ktoś wyjdzie, serwer przenosi
  jednego gracza do mniejszej drużyny: przy odrodzeniu, najpóźniej po 10 s, a do pustej drużyny od razu.
- Podejdź do flagi wroga, żeby ją porwać, i donieś ją na podest swojej bazy.
  Punkt liczy się tylko wtedy, gdy wasza flaga stoi w bazie.
- Zabity miś gubi flagę. Dotknij własnej leżącej flagi, a wróci do bazy; nietknięta wraca sama po 20 s.
- Wygrywa drużyna, która pierwsza zdobędzie 3 punkty (zmienisz to opcją `--limit` albo w oknie serwera).
- Nie da się zranić misia z własnej drużyny.

## Koniec rundy i głosowanie (od 0.0.4.4)

- **Każdy na każdego** ma teraz koniec rundy: wygrywa miś, który pierwszy zdobędzie 15 fragów (suwak
  „Wygrana po fragach” w oknie serwera, 1–50, albo opcja `--fragi`). Na górze ekranu: „Gramy do 15 fragów”
  i kto prowadzi.
- Po wygranej rundzie przez 3 s widać napis o zwycięzcy, potem gracze głosują klawiszami (od 0.1.2.2 – najpierw tryb):
  1. **na tryb gry** – tylko tryby, w które da się grać na choć jednej mapie serwera; gdy jest jeden taki tryb,
     tego głosowania nie ma;
  2. **na następną mapę** (klawisze 1–6) – opcja 1 to **„Nie zmieniaj”** (obecna mapa), pod nią 5 map losowanych
     od nowa w każdej rundzie spośród pozostałych map serwera, które mają wybrany tryb (`VOTE_MAPS`). Gdy obecna mapa
     nie ma wybranego trybu, „Nie zmieniaj” nie ma, a losowanych map jest 6. Gdy pasujących map jest mniej,
     widać wszystkie; gdy nie ma z czego wybierać, głosowania na mapę nie ma.
- Każde głosowanie trwa najwyżej 10 s (`VOTE_TIME`, od 0.1.2.2; było 5 s) albo kończy się od razu, gdy zagłosują wszyscy gracze. Głos można
  zmienić do końca głosowania. Boty nie głosują. Wygrywa najwięcej głosów; remis – losowo spośród map (trybów)
  z największą liczbą głosów. Gdy na mapę nikt nie zagłosuje, mapa zostaje
  (napis „Nikt nie zagłosował – mapa zostaje”); gdy nikt nie
  zagłosuje na tryb, tryb się nie zmienia.
- Nowa mapa trafia do graczy tak jak przy wejściu na serwer (ze schowka albo przez pobieranie z paskiem
  postępu). Gdy na serwerze są same boty, głosowania nie ma – po 8 s zaczyna się nowa runda na tej samej mapie.
- Okno serwera pokazuje u góry mapę i tryb, na których serwer gra teraz; ustawienia po lewej to dalej to,
  z czym serwer wystartuje po [Restart].

## Zasady walki

- Każdy miś ma 100 HP, trafienie zabiera 7 HP (15 trafień = frag).
- Strzał jest natychmiastowy, najwyżej ~3 strzały na sekundę. Kolorowa kulka (każda w innym kolorze) pokazuje, dokąd
  poleciał strzał, i rozpada się na kawałki w miejscu trafienia.
- Dźwięki: „pyk” przy strzale, „plask” przy rozpadzie kulki (cichszy, im dalej), mokre „chlap” w futro, gdy Twoja
  kulka trafi przeciwnika, i ciche, miękkie tupnięcie łap misiów przy każdym kroku (w rytm ruchu nóg; cudze kroki
  słychać do ok. 15 kratek, im bliżej, tym głośniej, zza ściany tak samo jak na otwartej przestrzeni; własne kroki
  są jeszcze cichsze). Kroki słychać na każdej podłodze: na parterze, na piętrach i na schodach.
- Po śmierci miś wraca po 6 s w punkcie najdalszym od przeciwników; pasek na środku ekranu
  pokazuje, ile czasu zostało, i znika, gdy miś wraca do gry.
- Pocisk trafia tylko, jeśli na swojej wysokości przechodzi przez misia,
  więc skok potrafi uratować życie.
- Kompensacja opóźnienia (od 0.0.6.18): klient wysyła w `input` pole `"vt"` – numer ticku ostatniego stanu, który
  widzi. Serwer pamięta pozycje misiów z 16 ostatnich ticków (`history`) i przy strzale człowieka sprawdza trafienie
  w pozycjach z ticku `vt − 2,5` (`VIEW_LAG_TICKS`: płynne dociąganie misiów na ekranie ≈ 2 ticki), najwyżej
  9 ticków (0,3 s) wstecz. Dotyczy strzałów natychmiastowych; kula bazi i strzały botów – bez cofania.

### Polewaczka i bazia (od 0.0.6.7)

- **Kolory kulek (od 0.0.6.14):** kulki mają dominujący kolor broni – pompka zielone, szturmak pomarańczowe,
  polewaczka czerwone, bazia niebieskie (kula, kawałki i odłamki), snajpa szare i brązowe; psikacz dalej
  różnokolorowe. Kulki pompki, polewaczki, snajpy i odłamki bazi są wielkości kulek szturmaka (0,06);
  kulki psikacza zostały większe (0,08), wielka kula bazi – 0,22.

- **Polewaczka** (uzi, czerwona, klawisz `4`, kratka `U`): 30 kulek na sekundę (`SMG_COOLDOWN` 1/30 s, od 0.0.6.14; było 20), czerwone
  kulki, 5 HP za kulkę, seria najwyżej 17 kulek (`SMG_BURST`, od 0.0.6.35; było 20), 100 pocisków z podłogi (`SMG_AMMO`), losowe odchylenie ~1,7°. Odrzut łukiem: kulka nr k serii
  podnosi celownik o 0,006·(1,3 − 0,8·k/20) rad i obraca w lewo o 0,01·k/20 rad (`SMG_KICK_SPAN` 20 – odrzut na kulkę jak przy serii 20).
  Trafia: 3–6 kratek ~100%, 10 kratek ~86%, 15 kratek ~60%.
- **Bazia** (bazooka, niebieska, klawisz `5`, kratka `Z`): jedna wielka kula co 3 s (`BAZOOKA_RELOAD`), leci wolno
  (`BAZOOKA_SPEED` 15,4 kratki/s, od 0.0.6.14; było 14) – serwer przesuwa ją co tick i sprawdza zderzenie z misiem
  (promień kuli 0,11; od 0.0.6.14 kula jest o 10% większa).
  Trafienie prosto: 400 HP (od 0.0.6.13; wcześniej 300 i 200). Po uderzeniu (miś, ściana, podłoga, koniec zasięgu 40) – 8 odłamków (`BAZOOKA_FRAGMENTS`)
  prawie poziomo dookoła, do 5 kratek, po 50 HP (400 / 8). Odłamki nie ranią strzelca ani kolegów z drużyny.
  Klient dostaje dwa wpisy strzału: wystrzał (`"r"` – numer kuli) i wybuch (`"e":1`, kierunki i odległości odłamków).
- Obie leżą na podłodze i odnawiają się po 30 s jak pompka; giną z misiem. Protokół 12.

### Snajpa – karabin snajperski (od 0.0.6.10; do 0.0.6.12 „Sniperka”)

- Klawisz `6`, kratka `N`, 6 kul (`AMMO_PICKUP`), szara i ciemnobrązowa w łaty. Celny strzał: `SNIPER_DAMAGE` 100 HP (od 0.0.6.35; było 1000),
  zasięg 100 kratek. Po strzale samo przeładowanie `SNIPER_RELOAD` 1,5 s (od 0.0.6.21; było 1 s); w tym czasie bez lunety.
- Prawy przycisk myszy = luneta (od 0.0.6.11 przełącznik: kliknięcie włącza, następne wyłącza; w lunecie celownik sam się kołysze – `SNIPER_SWAY`, suma trzech sinusów do ~0,028 rad; od 0.0.6.22 od razu (`SNIPER_SWAY_DELAY` 0; w 0.0.6.19 lufa stała 0,3 s, w 0.0.6.20–0.0.6.21 – 0,1 s) kołysze się tak szybko jak do 0.0.6.18 (`SNIPER_SWAY_SPEED` 1,0 od 0.0.6.21; w 0.0.6.19 było 0,3 s i 0,8, w 0.0.6.20 – 0,95); po strzale z lunety widok zostaje 0,5 s (`SNIPER_SCOPE_HOLD`), żeby było widać trafienie, potem przeładowanie bez lunety): pole widzenia / 3 (`SNIPER_ZOOM`, od 0.0.6.13; było / 5), czułość myszy × 0,6 / 3, widok z `tekstury/luneta.png`.
  Gra wysyła `"zm": 1`; z lunety kulka leci dokładnie w krzyż, bez niej – odchylenie `SNIPER_HIP_SPREAD` (~2°;
  trafienie bez lunety: 10 kratek ~75%, 18 kratek ~43%). Ze snajpą w łapie i bez lunety nie ma krzyżyka.
- Boty: snajpa na cele dalsze niż 6 kratek po 0,9 s celowania. Protokół 14.
- Kulka snajpy (sam obraz) leci 240 kratek/s (od 0.0.6.17; było 120). Trafienie liczy serwer w chwili strzału.

### Amunicja i broń po zabitym misiu (od 0.0.6.9)

- Psikacz strzela bez końca. Broń z kratki daje zapas `AMMO_PICKUP`: pompka 6, szturmak 45 (5 × 9), polewaczka 100 (5 × 20),
  bazia 6, snajpa 6 (od 0.0.6.10). Każda kulka serii zużywa jeden pocisk. Pusta broń znika z łapy (wraca psikacz).
- Kratka z bronią, którą miś już ma, dokłada drugi taki zapas; limit `AMMO_MAX` = 2 × zapas z kratki. Z pełnym zapasem
  kratka zostaje dla innych. Broń na kratce odnawia się po 30 s (`ITEM_RESPAWN`, wcześniej 15 s).
- Zabity miś zostawia każdą broń z pociskami (`Drop`, białe kółko) na `DROP_LIFE` = 30 s; podnieść ją można po 0,6 s.
  Podniesienie bierze tyle pocisków, ile się zmieści, reszta leży dalej. Protokół 13 (`"am"`, `"dr"`).

### Szturmak – karabin szturmowy (od 0.0.6.4; nazwa i kolory od 0.0.6.5)

- Leży na podłodze na kratkach `K` (edytor: **Bronie** → **Szturmak**), podnoszony i odnawiany tak jak pompka. Klawisz `3`.
- Seria: 10 strzałów na sekundę, dopóki trzymasz lewy przycisk, ale najwyżej 9 kulek (`RIFLE_BURST`) – potem nowe kliknięcie.
  Odrzut: każda kulka serii podbija celownik o 0,012 rad w górę i 0,006 rad w prawo (9 kulek ≈ 6° i 3°), broń w widoku też idzie w górę i w prawo; 7 HP za trafienie (od 0.0.6.23; wcześniej 20, 10 i 6; 15 trafień = miś).
  Każda kulka ma losowe odchylenie ~1,3° (z daleka seria się rozsiewa: na 15 kratkach trafia ~78%). Zasięg jak psikacz.
- Boty z karabinem strzelają krótkimi seriami; pompkę wolą z bliska (do 7 kratek).
- Kolory, po których rozróżnia się bronie (0.0.6.5): psikacz różnokolorowy, pompka zielona, szturmak pomarańczowy.
- Psikacz od 0.0.6.4 jest o 40% mniejszy, od 0.0.6.5 jeszcze o 15% mniejszy i bliżej gracza.

### Pompka – strzelba (od 0.0.6.0; nazwy „psikacz” i „pompka” od 0.0.6.3)

- Leży na podłodze na kratkach `G` (w edytorze: grupa **Bronie** → **Pompka**). Miś podnosi ją, przechodząc
  przez kratkę (do 0,7 kratki od środka), i od razu bierze do łapy. Po 30 s (od 0.0.6.9) na kratce leży nowa. Śmierć = utrata pompki (zostaje na ziemi, jeśli miała pociski).
- Klawisz `2` (albo kółko myszy) – pompka, `1` – psikacz. Inne misie i boty widać z pompką w łapach.
- Strzał to 10 kulek śrutu w stożku o promieniu ~5,6° (od 0.0.6.2; wcześniej ~4,3°). Każda kulka liczy się osobno (hitscan na serwerze):
  do 3 kratek zabiera 10 HP (wszystkie 10 kulek = cały miś), dalej coraz mniej (liniowo do 1 HP na 12 kratkach),
  a kulki lecą najwyżej 18 kratek. Średnio (pomiar 200 strzałów): 3 kratki – 99 HP, 4 – 73, 6 – 33, 8 – 17, 10 – 8, 12 – 2.
- Bez serii: każdy strzał wymaga nowego kliknięcia, przeładowanie (pompka) trwa 1 s – kliknięcie w trakcie przepada.
- Boty, które podniosą pompkę, strzelają z niej do celu bliżej niż 7 kratek, dalej – z psikacza.
- Kierunki kulek liczy serwer i klienci z numeru strzału (`pellet_offsets` w `common.py`), więc w stanie gry idzie tylko
  numer strzału i odległości kulek. Protokół 10.

## Sieć i płynność gry (0.0.6.25)

- Serwer liczy świat 30 razy na sekundę i tyle razy wysyła stan każdemu graczowi. Stan od 600 B jest pakowany zlib
  (`common.encode_packed`, `decode` rozpoznaje go po pierwszym bajcie) – nawet z 16 misiami mieści się w jednym
  kawałku sieci (ok. 1 KB). Protokół 15.
- Inne misie gra rysuje z opóźnieniem `INTERP_TICKS` (3 ticki = 0,1 s), licząc położenie między dwoma ostatnimi
  stanami (`Game.add_snapshot`, `Game.sample_bears`); gdy stan się spóźnia, najwyżej 2 ticki ruchu jest zgadywane.
  Chwilę, którą rysuje (tick z ułamkiem), gra wysyła w `input` jako `"rt"` – serwer cofa misie dokładnie do niej
  przy sprawdzaniu trafienia (`rewind_positions`).
- `efekty.install_fast_update` podmienia pętlę klatki Ursiny 8.3 na taką, która nie przegląda wszystkich encji;
  `efekty.destroy_tree` usuwa encję razem z jej częściami (sam `destroy()` Ursiny zostawia części na liście).
- 0.0.6.26: broń na podłodze i w łapach misiów to jedna bryła (`efekty.shared_model`: model składany raz,
  `combine`, potem kopiowany); `KOLOR_SHADER` mnoży kolor przez kolor wierzchołków. Każdy strzał w `"sh"` ma numer
  `"n"` – gra rozpoznaje powtórzenia po (miś, numer). Protokół 16.
- 0.0.6.27: miś to 6 brył na stawach (tułów, nogi, głowa, ręce – `make_bear`, `shared_model` z kluczem koloru futra).
  `efekty.merge_parts` skleja części w C++ Pandy (`transformVertices`, `setColor`, doklejanie bajtów) – ok. 0,01 s
  zamiast 0,2–0,6 s przy `combine()` Ursiny. `flattenStrong()` się nie nadaje: nie skleja brył większych niż limit
  sterownika (np. 3000 wierzchołków), a kula Ursiny ma 2880.
- 0.0.6.28: `efekty.ShotEffects` bierze kulki i kawałki z zapasu (`_Pool`: `stash`/`unstash` zamiast tworzenia
  i kasowania encji), pozycję, obrót i skalę ustawia metodami Pandy (`setPos`, `setHpr`, `setScale`).
- 0.0.6.33: miś w stanie gry to lista w kolejności `common.PLAYER_FIELDS` (`Player.to_list`, odbiór
  `player_from_list`). Broń po zabitych misiach (`"dr"`) idzie tylko przez `DROPS_REPEAT` ticków po zmianie i co
  `DROPS_REFRESH` (0,5 s) – brak `"dr"` znaczy „bez zmian” (`GameServer.drops_due`, w grze `Game.take_drops`).
  Protokół 17.
- 0.1.0.1: stan gry ok. 2× mniejszy (16 misiów: średnio ~1300 → ~600 B, nie jest już dzielony na kawałki IP).
  Strzał idzie w `SHOT_REPEAT` (3) stanach jako lista `common.SHOT_FIELDS` (`shot_to_list` / `shot_from_list`);
  zdarzenia (`"ev"`) jak `"dr"` – po zmianie i co 0,5 s (`events_due`, `Game.take_events`); rzadkie pola misia
  (`common.PLAYER_SLOW`: nick, wynik, bronie, amunicja) po zmianie i co 0,5 s, poza tym krótka lista `PLAYER_FAST`
  (`slow_due`, `Player.to_fast_list`; gra uzupełnia je w `Game.merge_players`). Strzały ze stanów pominiętych
  w tej samej klatce gra rysuje razem z najnowszym. Protokół 18.

## Spis broni (0.0.6.30)

- `common.WEAPON_STATS[broń]`: nazwa, znak kratki, rodzaj strzału (`"pistol"`, `"reload"` – pojedyncze strzały
  z przeładowaniem, `"auto"` – seria), `cooldown` (tempo / przeładowanie), `slack` (serwer przyjmuje strzał po
  `cooldown × slack`), `burst`, `damage`, `spread`, `range`, `ammo`. Z niego powstają `WEAPON_NAMES`, `AMMO_PICKUP`,
  `AMMO_MAX`, `RELOAD_TIMES`, `ITEM_WEAPONS` i `ITEM_CHARS`; korzystają `server.can_fire`/`fire`, `ai` i gra.
- W `client.py` tylko wygląd i dźwięk: `AUTO_FIRE` (odrzut, dźwięk serii), `RELOAD_SOUNDS`, `SHOT_LOOK` (wylot lufy,
  kulka, dźwięk cudzego strzału), modele broni. Pompka (śrut) i bazia (wolna kula) mają osobny kod strzału.
- Nowa broń: stałe + wiersz w `WEAPON_STATS`, model (`make_...`, `BEAR_WEAPONS`, `PICKUP_MODELS`), kolor kulek
  (`BALL_COLORS`), wpis w `AUTO_FIRE`/`RELOAD_SOUNDS` i `SHOT_LOOK`, boty (`ai.pick_weapon`, `BOT_BURSTS`).
- 0.1.1.0: drużyny. Serwer co 0,5 s wysyła graczowi `"teams"` (`ask` – ma wybrać, `ok` – które drużyny są otwarte,
  `h`/`b` – ilu tam ludzi i botów, `s` – sekundy do wyboru), gra odpowiada `"team"` z `i` = 0, 1 albo -1 (losowo)
  i ponawia prośbę. Miś gracza, który wybiera (`Player.choosing`), nie jest w grze. Podział: `team_open`,
  `bot_targets`, `balance_teams` w `GameServer`; okienko: `TeamPicker` w `client.py`. Protokół 19.

## Pliki

- `common.py` – stałe rozgrywki, protokół (JSON w UDP, z pobieraniem mapy w kawałkach) i klasa `GameMap`: mapa razem z ruchem z kolizjami,
  wysokością podłogi, raycastem, lotem pocisku i szukaniem drogi (każdy serwer, bot i klient ma własny obiekt mapy).
- `server.py` – serwer: gracze, strzały, trafienia, HP, śmierć, odrodzenie, wyniki.
- `siec.py` – wyszukiwanie serwerów w LAN: beacon serwera (co 1 s na 255.255.255.255 i adres rozgłoszeniowy
  każdej karty sieciowej; z wersją gry i protokołu, nazwą komputera, mapą, trybem) i lista serwerów w grze.
- `serwer_okno.py` – okno serwera (CustomTkinter): ustawienia, [Restart], gracze, blokowanie nicków i dziennik.
- `serwer_cfg.py` – plik ustawień serwera `serwer.cfg`: lista ustawień z zakresami i opisami, czytanie, zapis samych zmian.
- `settings.py` – zapis i odczyt ustawień gracza.
- `dziennik.py` – dziennik gry i serwera w pliku (`gra.log`, `serwer.log`) z ograniczeniem rozmiaru.
- `mapa.py` – pliki map: wczytywanie, zapis, lista, sprawdzanie, schowek map pobranych z serwerów; `mapy/` – mapy.
- `edytor_map.html` – edytor map (źródło: `edytor_map_zrodlo.html`).
- `client.py` – klient 3D: arena, ruch misiów (chód, bieg, skok), strzelanie, HUD, feed zabójstw.
- `modele.py` – modele broni i misiów z prostych brył (od 0.0.6.31; stałe wylotów luf bez Ursiny, modele po `modele.init()`).
- `efekty.py` – efekty strzałów: kolorowe kulki z lufy i ich rozpad na kawałki, odtwarzanie dźwięków, pszczółki przy plastrach miodu, shadery łąki i ścian.
- `tekstury.py` – generator tekstur (trawa łąki, stary ceglany mur, stare deski, plaster miodu, beton); gotowe pliki .png są w `tekstury/`.
- `dzwieki.py` – generator dźwięków (czysty Python); gotowe pliki .wav są w `dzwieki/`.
- `ai.py` – mózg botów działających w serwerze (w CTF biegają po flagę, odnoszą ją i bronią swojej).
- `bot.py` – narzędzie testowe: boty łączące się z serwerem przez sieć.
- `sprawdz_biblioteki.py` – sprawdza wersje zainstalowanych bibliotek według `requirements*.txt` (nic nie instaluje).
- `sprawdz_edytor.py` – porównuje sprawdzanie map w edytorze (JS, przez Node.js) i w grze.
- `sprawdz_wersje.py` – sprawdza, czy numer wersji jest ten sam w `common.py`, `wersja.txt`, `edytor_map.html` i `CHANGELOG.md`.
- `LICENSE`, `Licencja.txt` – licencja MIT (oryginał i polska wersja z listą licencji bibliotek).
- `Instrukcja.txt` – prosta instrukcja dla graczy (UTF-8 z BOM, CRLF – dla Notatnika).
- `CHANGELOG.md` – historia wersji.
- `Buduj_Instalator.bat` – jeden skrypt: buduje pliki .exe (PyInstaller) i instalator (`MiskiLL.iss`, Inno Setup 7 lub 6).
  Przepis PyInstallera (`MiskiLL.spec`) jest zapisany na końcu tego skryptu – skrypt tworzy z niego plik `.spec`
  na czas budowania i potem go kasuje, więc `.spec` nie trafia do repozytorium.
- `miski.ico` – ikona.
- `wersja.txt` – nazwa programu, wersja i autor.

Mapy tworzy się w edytorze (wyżej). Plik mapy ma listę pięter `stories`; w każdym piętrze `tiles` to znaki kratek:
`#` cegła, `W` drewno, `M` miód, `.` podłoga, `S` wspólny start, `b`/`p` starty drużyn, `B`/`P` flagi,
a na piętrze także `-` (pusto); `heights` to cyfry 0–6 (poziom podłogi), `floors` to `t` (trawa), `c` (beton)
albo `d` (deski). `modes` to tryby gry (`dm`, `ctf`). Liczby (obrażenia, prędkość itd.) też są w `common.py`.

## Założenia prototypu

- **Ruch liczy klient**, a serwer tylko pilnuje, żeby miś nie teleportował się ani nie wchodził w ściany.
  Dzięki temu ruch jest płynny bez kodu przewidywania; w LAN ze znajomymi to wystarcza.
  Strzały, trafienia i życie liczy wyłącznie serwer.
- Skuteczność graczy nie ma wpływu na podział drużyn – liczy się tylko liczba misiów.
- Punkt za przechwycenie wymaga własnej flagi w bazie (jak w klasycznym CTF).
- Mapa ma parter i najwyżej dwa piętra (piętro 1 i piętro 2).
  W środku gry każda kratka to „słupek” z listą pełnych odcinków (podłoga, ściana, strop), więc pod mostem
  da się przejść, a strzały, skoki i boty liczą się tak samo na parterze, na piętrze i pod stropem.
- **Jedna broń**, bez amunicji, apteczek i power-upów.
- **Dźwięki bez kierunku i bez ścian** – głośność zależy tylko od odległości (nie słychać, z której strony
  ktoś idzie, a ściana nie tłumi dźwięku).
- Misie są złożone z kul (bez gotowego modelu 3D); kończyny animuje kod, bez szkieletu i plików animacji.
- Prosty shader oświetlenia (`basic_lighting_shader`), bo ładniejszy shader z cieniami
  wywracał się na programowym OpenGL; na zwykłych kartach można go później włączyć.
- Kod sieciowy nie ma szyfrowania ani logowania – tylko do zaufanej sieci lokalnej.

## Licencja

Gra jest darmowa i udostępniona na licencji **MIT** – zob. [LICENSE](LICENSE) (wiążący tekst angielski)
i [Licencja.txt](Licencja.txt) (polskie tłumaczenie, wyłączenie odpowiedzialności, licencje użytych bibliotek).
Copyright (c) 2026 Krzysztof Markowski. Kod źródłowy: repozytorium **MiskiLL** na GitHubie.

Użyte biblioteki zachowują własne licencje: Ursina (MIT), Panda3D (zmodyfikowana BSD, z bibliotekami
zewnętrznymi m.in. na LGPL), Pillow (MIT-CMU), PyInstaller (GPL z wyjątkiem dla budowanych programów) i inne.


Autor: Krzysztof Markowski (StaryDooh)
