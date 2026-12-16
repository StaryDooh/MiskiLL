# Miśki LL – wersja 0.0.2.3

Autor: Krzysztof Markowski. Gra nazywała się wcześniej „Miśkillerzy”.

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
- może dodać regułę Zapory Windows dla sieci prywatnej (sieć domowa powinna być w Windows ustawiona jako *prywatna*),
- tworzy folder na własne mapy: `Dokumenty\MiskiLL\mapy`.

**Aktualizacja:** uruchom instalator nowszej wersji. Sam znajdzie zainstalowaną grę, zamknie ją, podmieni pliki
i zostawi ustawienia gracza (`%APPDATA%\MiskiLL`) oraz mapy z `Dokumenty\MiskiLL\mapy`.
Odinstalowanie: „Odinstaluj Miśki LL” w menu Start albo w Ustawieniach Windows.

### Budowanie instalatora

1. Zainstaluj [Inno Setup](https://jrsoftware.org/isdl.php) w wersji 7 (działa też 6.3 lub nowsza).
   Skrypt sam znajdzie kompilator (typowe foldery, rejestr Windows, PATH); można też podać go ręcznie:
   `set ISCC=C:\ścieżka\ISCC.exe` przed uruchomieniem skryptu.
2. Kliknij dwukrotnie **`Buduj_Instalator.bat`** (jeden skrypt do wszystkiego). Użyje zainstalowanego
   Pythona z Ursiną, doinstaluje tylko brakujące biblioteki (np. PyInstaller), zbuduje pliki .exe
   w trybie katalogu, a potem instalator z `MiskiLL.iss`. Wynik: `MiskiLL-Instalator-<wersja>.exe` w głównym folderze projektu.
   Opcja `Buduj_Instalator.bat /bezexe` używa już zbudowanego `dist\MiskiLL`.
3. Numer wersji instalatora jest brany z `wersja.txt`. Przy nowej wersji zmień go tam i w `common.py` (`GAME_VERSION`) –
   skrypt przerwie budowanie, jeśli numery w tych dwóch plikach się różnią.
   **Nie zmieniaj `AppId` w `MiskiLL.iss`** – po nim instalator rozpoznaje grę do aktualizacji.

## Uruchamianie ze źródeł

Potrzebny Python 3.10 lub nowszy.

```
pip install -r requirements.txt
```

Ursina jest potrzebna tylko klientowi. Serwer potrzebuje CustomTkintera (okno serwera); bez niego
(albo z opcją `--konsola`) działa w konsoli na samym standardowym Pythonie.

## Wersja .exe bez instalatora (Windows, bez instalowania Pythona)

`Buduj_Instalator.bat` (wyżej) przy okazji zostawia gotową grę w katalogu `dist\`:

- `dist\MiskiLL\` – `MiskiLL.exe` (gra), `MiskiLL-Serwer.exe` (serwer z botami, w okienku), folder `mapy`,
  `edytor_map.html`, katalog `_internal` z bibliotekami oraz `wersja.txt`, README i CHANGELOG.

Ten katalog można też po prostu skopiować na inny komputer i uruchomić `MiskiLL.exe` – bez instalatora.
Katalog `_internal` musi zostać obok plików .exe. Windows może ostrzec przed nieznanym wydawcą
(pliki nie są podpisane): „Więcej informacji” → „Uruchom mimo to”.

Numer wersji i autor są w `wersja.txt`; numer wersji w kodzie to `GAME_VERSION` w `common.py`.

## Gra w sieci lokalnej

1. Na jednym komputerze uruchom serwer. Otwiera się **okno serwera** (CustomTkinter) i serwer od razu
   działa z ostatnimi ustawieniami; przy pierwszym uruchomieniu: mapa nr 1 z listy, 6 botów, poziom 30.
   W oknie zmienia się mapę, tryb (flagi / każdy na każdego), limit flag, liczbę botów i ich poziom;
   **[Restart]** uruchamia serwer z nowymi ustawieniami po 5 sekundach (gracze dostają ostrzeżenie
   w grze, a potem same łączą się ponownie i wczytują nową mapę). Okno pokazuje też graczy z wynikami,
   dziennik i adres komputera. Ustawienia zapisują się w `%APPDATA%\MiskiLL\serwer.json`
   (Linux: `~/.config/miskill/serwer.json`).
   **Blokowanie nicków:** kliknięcie nicka gracza na liście w oknie serwera (i potwierdzenie) blokuje
   ten nick na stałe – gracz od razu wylatuje z gry, a przy próbie wejścia widzi
   „Widzę Cię!!! Zmień nazwę użytkownika!” i menu z polem na nową nazwę. Wielkość liter i spacje
   nie mają znaczenia („Zły Miś” = „złymiś”). Przycisk **Zablokowane nicki** pokazuje listę,
   pozwala odblokować nick albo dopisać go ręcznie. Lista leży w `zablokowane.json` obok `serwer.json`.
   ```
   python server.py                # okno serwera, start od razu
   python server.py --boty 6       # opcje nadpisują zapisane ustawienia (też w oknie)
   python server.py --poziom 40    # celność botów 40%
   python server.py --mapa miodowe_wzgorza_32_21   # mapa z folderu mapy
   python server.py --limit 5      # CTF do 5 przechwyceń
   python server.py --mode dm      # każdy na każdego
   python server.py --konsola      # bez okna (pyta o ustawienia: Enter = jak ostatnio, Z = zmień)
   ```
2. Na każdym komputerze (także na tym z serwerem) uruchom klienta:
   ```
   python client.py             # pełny ekran
   python client.py --okno      # w oknie
   ```
   Przy pierwszym uruchomieniu otworzy się menu: wpisz nazwę misia i kliknij „Wróć do gry”.
   Klient sam szuka serwera w LAN przez 3 sekundy. Jeśli go nie znajdzie, podaj adres ręcznie:
   `python client.py --host 192.168.1.20`
3. Firewall musi przepuszczać **UDP 27960** (gra) i **UDP 27961** (wyszukiwanie serwera).
   Windows zwykle zapyta o to przy pierwszym uruchomieniu – zezwól dla sieci prywatnej.

## Edytor map

Otwórz **`edytor_map.html`** w przeglądarce (dwuklik; działa bez internetu).

- Wybierz narzędzie po lewej (albo klawisz 1–9, 0) i maluj lewym przyciskiem myszy; prawy przywraca podłogę.
- **Wysokość** maluje poziom podłogi 0–6 (pół misia na poziom). Różnica 1 poziomu to schody,
  2 poziomy trzeba przeskoczyć, wyższe stopnie są nie do przejścia (ale zeskoczyć można z każdej wysokości).
  Podwyższenia i schody są betonowe.
- **Rodzaj podłogi** (trawa albo beton) maluje się osobno – zmienia tylko wygląd podłogi na ziemi.
- **Symetria** lewo↔prawo sama stawia odbicie dla drugiej drużyny – mapa CTF jest uczciwa.
- Po prawej jest obracany podgląd 3D i **Sprawdzenie mapy** (flagi, starty, czy da się dojść do flag).
- **Zapisz mapę** zapisuje plik `.json`. Włóż go do folderu **`Dokumenty\MiskiLL\mapy`** (skrót „Moje mapy”
  w menu Start) albo do folderu `mapy` obok serwera i uruchom serwer:
  wybierz mapę z listy w oknie serwera (i kliknij [Restart]) albo podaj `--mapa nazwa_pliku`. Gracze dostają mapę od serwera automatycznie.
- Mapy domyślne (także przykłady w edytorze): „Leśna Polana 32-21”, „Miodowe Wzgórza 32-21”
  i duży „Wielki las 64-64”.

Edytor to plik złożony przez `python mapa.py` ze źródła `edytor_map_zrodlo.html`
(wstawia przykładowe mapy i numer wersji). Format pliku mapy jest opisany w `mapa.py`.

### Boty

Boty działają wewnątrz serwera. Liczba podana przy starcie to **miejsca dla botów**:
każdy człowiek, który dołącza, zajmuje miejsce jednego bota, a gdy wychodzi, bot wraca.
Przykład: `--boty 6`, gra 2 ludzi → na mapie są 4 boty; dołącza trzeci człowiek → 3 boty.
W CTF serwer zabiera bota z liczniejszej drużyny, żeby drużyny były równe.
W trybie każdy na każdego boty walczą w ruchu (bieg na boki, trzymanie dystansu, pościg za celem)
i wędrują po całej mapie.

**Poziom botów (1–100)** to ich celność w procentach: przy każdym strzale bot losuje, czy trafi.
Poziom 30 (domyślny) = średnio 30 trafień na 100 strzałów, 100 = każdy strzał trafia, 1 = prawie nigdy.
Ustawia się go w oknie serwera albo opcją `--poziom`.

Gra w pojedynkę: uruchom serwer z botami (np. `--boty 5`) i klienta.
`bot.py` to osobne narzędzie testowe (boty łączące się przez sieć, opcja `--passive` – boty nie strzelają).

## Sterowanie

| Klawisz | Akcja |
|---|---|
| Mysz | rozglądanie się (także w górę i w dół); kliknij w okno, żeby przechwycić mysz |
| Lewy przycisk myszy | strzał z Miodomiotu |
| W A S D | ruch |
| Spacja | skok |
| Tab (przytrzymaj) | tabela wyników |
| Esc | menu ustawień (nazwa, czułość myszy, pole widzenia, oś Y, pełny ekran, rozdzielczość, wyjście) |
| F11 | pełny ekran / okno |

## Ustawienia

Ustawienia zapisują się same przy każdej zmianie w menu (Esc), w pliku `ustawienia.json`:

- Windows: `%APPDATA%\MiskiLL\ustawienia.json`
- Linux: `~/.config/miskill/ustawienia.json`

Plik leży w folderze użytkownika, a nie w katalogu gry, więc ustawienia zostają po wgraniu
nowszej wersji. Czułość 1,0 oznacza 0,03° obrotu na każdy piksel ruchu myszy (zakres 0,1–10).
Do wersji 0.0.0.7 czułość 1,0 była ponad 3 razy szybsza; zapisane ustawienia są przeliczane automatycznie.
**Pole widzenia** (70–120°, domyślnie 100°) – im większe, tym szerzej widać i tym mniejsze są misie z bliska.
**Rozdzielczość**: „natywna” (rozdzielczość monitora; na pełnym ekranie okno bez ramek) albo jedna z typowych
mniejszych. Mniejsza rozdzielczość na pełnym ekranie przełącza monitor w ten tryb (przydaje się na słabym
komputerze); w oknie to rozmiar okna. Na Windowsie z powiększeniem ekranu (125%, 150%) gra rysuje w pełnej
rozdzielczości monitora (wcześniej system rozciągał mniejszy obraz).
Opcja `--name Uszatek` zmienia nazwę tylko na jedną grę.

## Zasady trybu CTF (przechwytywanie flagi)

- Gracze trafiają do mniej licznej drużyny: **Brunatne** (baza po lewej) albo **Polarne** (po prawej).
- Podejdź do flagi wroga, żeby ją porwać, i donieś ją na podest swojej bazy.
  Punkt liczy się tylko wtedy, gdy wasza flaga stoi w bazie.
- Zabity miś gubi flagę. Dotknij własnej leżącej flagi, a wróci do bazy; nietknięta wraca sama po 20 s.
- Wygrywa drużyna, która pierwsza zdobędzie 3 punkty (zmienisz to opcją `--limit`).
  Po 8 s przerwy zaczyna się nowa runda.
- Nie da się zranić misia z własnej drużyny.

## Zasady walki

- Każdy miś ma 100 HP, trafienie zabiera 34 HP (3 trafienia = frag).
- Strzał jest natychmiastowy, najwyżej ~3 strzały na sekundę. Kolorowa kulka (każda w innym kolorze) pokazuje, dokąd
  poleciał strzał, i rozpada się na kawałki w miejscu trafienia.
- Dźwięki: „pyk” przy strzale, „plask” przy rozpadzie kulki (cichszy, im dalej), mokre „chlap” w futro, gdy Twoja
  kulka trafi przeciwnika.
- Po śmierci miś wraca po 6 s w punkcie najdalszym od przeciwników; pasek na środku ekranu
  pokazuje, ile czasu zostało, i znika, gdy miś wraca do gry.
- Pocisk trafia tylko, jeśli na swojej wysokości przechodzi przez misia,
  więc skok potrafi uratować życie.

## Pliki

- `common.py` – mapa, stałe rozgrywki, ruch z kolizjami, raycast, protokół (JSON w UDP).
- `server.py` – serwer: gracze, strzały, trafienia, HP, śmierć, odrodzenie, wyniki, rozgłaszanie w LAN.
- `serwer_okno.py` – okno serwera (CustomTkinter): ustawienia, [Restart], gracze, blokowanie nicków i dziennik.
- `settings.py` – zapis i odczyt ustawień gracza.
- `mapa.py` – pliki map: wczytywanie, zapis, lista, sprawdzanie; `mapy/` – mapy.
- `edytor_map.html` – edytor map (źródło: `edytor_map_zrodlo.html`).
- `client.py` – klient 3D: arena, misie z ruchomymi kończynami (chód, bieg, skok), broń, HUD, feed zabójstw.
- `efekty.py` – efekty strzałów: kolorowe kulki z lufy i ich rozpad na kawałki, odtwarzanie dźwięków, pszczółki przy plastrach miodu, shadery łąki i ścian.
- `tekstury.py` – generator tekstur (trawa łąki, stary ceglany mur, stare deski, plaster miodu, beton); gotowe pliki .png są w `tekstury/`.
- `dzwieki.py` – generator dźwięków (czysty Python); gotowe pliki .wav są w `dzwieki/`.
- `ai.py` – mózg botów działających w serwerze (w CTF biegają po flagę, odnoszą ją i bronią swojej).
- `bot.py` – narzędzie testowe: boty łączące się z serwerem przez sieć.
- `LICENSE`, `Licencja.txt` – licencja MIT (oryginał i polska wersja z listą licencji bibliotek).
- `Instrukcja.txt` – prosta instrukcja dla graczy (UTF-8 z BOM, CRLF – dla Notatnika).
- `CHANGELOG.md` – historia wersji.
- `Buduj_Instalator.bat` – jeden skrypt: buduje pliki .exe (PyInstaller) i instalator (`MiskiLL.iss`, Inno Setup 7 lub 6).
  Przepis PyInstallera (`MiskiLL.spec`) jest zapisany na końcu tego skryptu – skrypt tworzy z niego plik `.spec`
  na czas budowania i potem go kasuje, więc `.spec` nie trafia do repozytorium.
- `miski.ico` – ikona.
- `wersja.txt` – nazwa programu, wersja i autor.

Mapy tworzy się w edytorze (wyżej). W pliku mapy `tiles` to znaki kratek: `#` cegła, `W` drewno, `M` miód,
`.` podłoga, `S` wspólny start, `b`/`p` starty drużyn, `B`/`P` flagi; `heights` to cyfry 0–6 (poziom podłogi),
`floors` to `t` (trawa) albo `c` (beton) – bez tego pola cała podłoga jest trawą. Liczby (obrażenia, prędkość itd.) też są w `common.py`.

## Założenia prototypu

- **Ruch liczy klient**, a serwer tylko pilnuje, żeby miś nie teleportował się ani nie wchodził w ściany.
  Dzięki temu ruch jest płynny bez kodu przewidywania; w LAN ze znajomymi to wystarcza.
  Strzały, trafienia i życie liczy wyłącznie serwer.
- Gracz nie wybiera drużyny – serwer przydziela go do mniej licznej.
- Punkt za przechwycenie wymaga własnej flagi w bazie (jak w klasycznym CTF).
- Piętra są „słupkami”: kratka ma jeden poziom podłogi, więc nie ma przejść pod mostami ani balkonów.
- **Jedna broń**, bez amunicji, apteczek i power-upów.
- **Brak dźwięku**.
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
