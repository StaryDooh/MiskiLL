# Miśki LL – problemy do rozwiązania i plany

Stan na **24.12.2026, wersja 0.3.0.11**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
są opisane w `CHANGELOG.md`.

**Jak czytać:** każda sprawa ma numer i jest rozbita na kroki, które można robić po kolei. W obrębie części najważniejsze są
na górze. Numer w nawiasie, np. (dawny 14), to numer z poprzedniej wersji tej listy.

- 🔴 **Wysoki** – może popsuć grę wszystkim graczom.
- 🟠 **Średni** – gracze mogą to zauważyć w zwykłej grze.
- 🟢 **Niski** – porządki i drobiazgi.
- 🌐 **Przed internetem** – w domowej sieci nie przeszkadza, na serwerze w internecie jest konieczne.

## Spis

| Nr | Sprawa | Priorytet |
|----|--------|-----------|
| S5 | Miś zostaje poza grą po awarii w czasie zmiany mapy | 🟠 |
| S6 | Jeden błąd zamyka grę u gracza | 🟠 |
| S7 | Błąd jednego bota zatrzymuje grę wszystkim | 🟠 |
| S8 | Okno serwera przestaje się odświeżać po jednym błędzie | 🟠 |
| S9 | Nietypowo uszkodzony plik nie pozwala uruchomić gry albo okna serwera | 🟢 |
| S10 | Uszkodzona lista blokad znika | 🟢 |
| S11 | Zalew ogłoszeń w sieci zatrzymuje obraz w grze | 🟢 |
| W4 | Głosowanie wczytuje wszystkie mapy drugi raz | 🟢 |
| W5 | Suwaki zapisują ustawienia przy każdym ruchu | 🟢 |
| D3 | Do budowania potrzebny jest Python 3.12, a nie 3.11 | 🟢 |
| D4 | CustomTkinter 6 | 🟢 |
| D5 | Powtórzony kod | 🟢 |
| D6 | Opisy i ślad po awarii silnika 3D | 🟢 |
| V1–V6 | Plan: serwer na VPS w internecie | 🌐 |

---

# Część 1. Stabilność

Sprawy z kontroli kodu 0.3.0.11, sprawdzone w działaniu na Linuksie. W S6, S7 i S8 błąd był wywołany sztucznie: nie jest
znana usterka, która dziś by go powodowała.

### S5. Miś zostaje poza grą po awarii w czasie zmiany mapy 🟠
Gra pada, gdy serwer przeszedł już na nową mapę, a gracz jeszcze jej nie wczytał. Po szybkim powrocie dostaje dawnego misia,
który dalej „czeka na mapę” i nigdy się nie odradza.
1. `server.take_over` ma kasować `waiting_map` i wprowadzać misia do gry tak jak zwykłe powitanie.
2. Dopisać ten przypadek do `sprawdz_serwer.py`.

### S6. Jeden błąd zamyka grę u gracza 🟠
Złe pakiety są pomijane, ale błąd w pozostałej części klatki (`Game.update`) kończy cały program.
1. Błąd w klatce zapisać w gra.log i grać dalej.
2. Dopiero seria błędów zamyka grę, z komunikatem jak dziś.

### S7. Błąd jednego bota zatrzymuje grę wszystkim 🟠
Wyjątek w myśleniu bota przerywa cały tick. Przy stale zepsutym bocie gracz przez 6 s nie dostał żadnego stanu, a runda
zaczęła się od nowa 5 razy.
1. W `GameServer.update` zabezpieczyć każdego misia osobno: zepsuty bot stoi, reszta gra.

### S8. Okno serwera przestaje się odświeżać po jednym błędzie 🟠
`refresh` zamawia następne odświeżenie dopiero na końcu. Po błędzie nie działa już lista graczy, dziennik ani samoczynny
restart serwera po awarii. Sam serwer gra dalej.
1. Zamawiać następne odświeżenie zawsze, także po błędzie, a błąd zapisać w serwer.log.

### S9. Nietypowo uszkodzony plik nie pozwala uruchomić gry albo okna serwera 🟢
Zwykłe uszkodzenia (ucięty plik, złe wartości) są obsłużone. Zostały dwa rzadkie przypadki.
1. `settings.normalize`: nieskończoność w polu widzenia (`OverflowError`).
2. Tysiące zagnieżdżonych nawiasów w pliku ustawień albo mapy (`RecursionError`): `settings.load`, `mapa._info` i inne miejsca,
   które wczytują mapy.

### S10. Uszkodzona lista blokad znika 🟢
Ucięty `zablokowane.json` jest czytany jako pusty, a następna blokada go nadpisuje. `zablokowane_ip.json` jest czytany podobnie (z kodu, bez próby).
1. Odkładać uszkodzony plik jako `.zepsute`, tak jak `statystyki.json`.

### S11. Zalew ogłoszeń w sieci zatrzymuje obraz w grze 🟢
Gra czyta ogłoszenia serwerów i pakiety od serwera bez limitu. Przy sztucznym zalewie ogłoszeń jedna klatka trwała 5,6 s.
1. Limit pakietów na klatkę w `ServerFinder.poll` i `poll_network`, jak na serwerze.
2. Limit długości listy serwerów.

Nowe sprawy dostaną numery od S12.

---

# Część 2. Wydajność

### W4. Głosowanie wczytuje wszystkie mapy drugi raz 🟢
Lista map korzysta ze spisu na dysku, a `server.vote_candidates` ma własną pamięć i przy każdym uruchomieniu serwera czyta oraz sprawdza wszystkie
mapy jeszcze raz (ok. 0,2 s dla 11 map, w tle, bez zacięć gry).
1. Skróty i tryby brać ze spisu w `mapa.py`, a wczytywać tylko wylosowane mapy.

### W5. Suwaki zapisują ustawienia przy każdym ruchu 🟢
60 zmian pola widzenia to 60 zapisów pliku. Tak samo działa czułość myszy.
1. Zapisywać dopiero przy zamknięciu menu (ono i tak zapisuje ustawienia).

Nowe sprawy dostaną numery od W6.

---

# Część 3. Drobiazgi

### D3. Do budowania potrzebny jest Python 3.12, a nie 3.11 🟢
Ursina 8.3 nie instaluje się na Pythonie 3.11, a `Buduj_Instalator.bat` i README go dopuszczają.
1. Zmienić wymaganie na 3.12 w obu plikach. Sam serwer w konsoli działa także na 3.11.

### D4. CustomTkinter 6 🟢
Wersja 6.0.0 przeszła test okna serwera na Linuksie, razem z oknami blokad.
1. Obejrzeć okno serwera na Windows, a potem dopuścić wersję 6 w `requirements.txt`.

### D5. Powtórzony kod 🟢
1. Bezpieczny zapis pliku (przez plik tymczasowy) jest napisany osobno w `server.py`, `mapa.py`, `settings.py`, `serwer_cfg.py`
   i `statystyki.py`. Zrobić jedną funkcję.
2. `server.own_ips` zastąpić przez `siec.local_addresses`.
3. Nazwy trybów są w `siec.MODE_LABELS` i `common.MODE_NAMES`. Zostawić jedno miejsce.
4. Usunąć nieużywane `GameMap.reachable`.

### D6. Opisy i ślad po awarii silnika 3D 🟢
1. Opis w `mapa.py`: format mapy to 6, a nie 5.
2. Wstęp `CHANGELOG.md`: numeracja to już nie `0.0.0.N`.
3. Włączyć `faulthandler`, żeby awaria silnika 3D albo sterownika karty zostawiała ślad w gra.log.

Nowe sprawy dostaną numery od D7.

---

# Część 4. Plan: serwer na VPS w internecie

**Cel:** ten sam serwer działa na wynajętym komputerze z Linuksem albo Windows Server, bez okna i bez nikogo przy klawiaturze,
a gracze łączą się z domu. Etapy są w kolejności prac. **Portu nie otwieramy na internet przed końcem etapu V2.**

> Serwer ma mieć interfejs graficzny w menu Start, ale ma też istnieć wersja uruchamiana w konsoli na wypadek stawiania serwera na Linuxie, serwerze Windows czy hostowana u dostawcy serwerów wirtualnych.

**Co już działa:**
- `python server.py --konsola --cfg PLIK` startuje bez klawiatury i o nic nie pyta (sprawdzone na Linuksie, Python 3.11, 3.12 i 3.13;
  potrzebny jest tylko standardowy Python);
- wszystkie ustawienia są w `serwer.cfg`, dziennik w pliku z limitem rozmiaru, serwer wstrzymuje grę, gdy nikogo nie ma;
- gra łączy się z podanym adresem przez `--host` i `--port`, także po nazwie.

**Jaki VPS wystarczy (z pomiarów):** 1 procesor, 1 GB pamięci, publiczny adres IPv4 (gra i serwer nie obsługują IPv6).
Ruch wychodzący to ok. 20 KB/s na gracza, czyli ok. 2,5 Mbit/s przy 16 graczach. Ważniejsze od mocy jest położenie blisko graczy:
gra wyrównuje opóźnienie przy strzale do 0,3 s, z czego 0,1 s zajmuje płynne rysowanie, więc na sieć zostaje ok. 0,2 s.

**Linux czy Windows?** Proponuję Linuksa: nie wymaga licencji Windows, a automatyczny start jest tam wbudowany i prosty.
Kod serwera jest ten sam, różni się tylko etap V5, więc Windows można dołożyć później.

### V1. Odporność (najpierw)
1. Na wybranym VPS zmierzyć czas ticka i przerwę przy zmianie mapy (limit to 33 ms na tick). Na słabszym procesorze będą dłuższe
   niż w pomiarach w domu.

### V2. Bezpieczeństwo w internecie
1. **Limit graczy** (dawny 14). Dziś go nie ma: w teście weszło 150 „graczy” z jednego komputera. Zalew fałszywymi
   wejściami to ostatni znany sposób, żeby zepsuć grę innym: serwer liczy wtedy dalej 30 ticków na sekundę, ale ruchy prawdziwego
   gracza do niego nie docierały (pomiar w 0.2.1.1). Nowe ustawienie `limit_graczy`
   (domyślnie 16) i komunikat „Serwer jest pełny”. Osobny limit na jeden adres IP, ale nie mniejszy niż rodzeństwo w jednym domu (np. 4).
2. **Uścisk dłoni** (dawny 14). Serwer odsyła krótki losowy znacznik i wpuszcza gracza oraz wysyła mapę dopiero, gdy gra go powtórzy. Bez tego ktoś
   może podać cudzy adres jako swój, a serwer zasypie tę osobę danymi: prośba o mapę „Domki” ma 97 bajtów, odpowiedź ok. 1700,
   a po fałszywym wejściu do gry stan leci na ten adres przez 5 sekund. Dostawca VPS może za to zablokować serwer.
   Znacznik ma być potem w każdym pakiecie gracza, żeby nikt nie mógł się pod niego podszyć.
3. **Hasło serwera, opcjonalne** (pomysł autora z 22.12.2026):

   > Gdyby ataki na serwer w Internecie się powtarzały warto dodać opcjonalne hasło do połączenia. Użytkownik łączy się z serwerem i jest proszony o hasło (jeżeli serwer ma takie ustawione). Może można będzie w skrócie do gry podawać od razu hasło? W przyszłości trzeba będzie podawać adres serwera (IP) i port, a więc może i hasło?

   - Ustawienie `haslo` w `serwer.cfg` i w oknie serwera; puste = serwer bez hasła, jak dziś.
   - Serwer z hasłem odpowiada nowemu graczowi „podaj hasło”. Mapę i stan gry wysyła dopiero po dobrym haśle.
   - Hasła nie wysyłać wprost, tylko skrót policzony razem ze znacznikiem z punktu 2.
   - Po kilku złych hasłach z jednego adresu – przerwa, np. 30 s, żeby nie dało się zgadywać.
   - Hasło zatrzyma obcych, ale nie sam zalew pakietów. Od tego są limity z 0.2.1.1 i punkty 1–2.
4. **Mniejsze zaufanie do gry gracza** (dawny 15). Sprawdzone: przerobiona gra przenosi misia na drugi koniec mapy, prosto na flagę,
   w ok. 1 s. Po rozjeździe przyjmować tylko pozycję, do której miś mógł dobiec, a w innym razie odesłać grze poprawną. Lunetę
   liczyć na serwerze, a cofnięcie przy strzale (`rt`) ograniczyć do zmierzonego opóźnienia gracza.
5. **Drobne limity:** zmiana nicku raz na 5 s (dziś bez limitu: 300 zmian naraz przeszło), sprzątanie `ban_logged`.
6. **Prywatność:** dziennik zawiera adresy IP graczy. Ustalić, jak długo jest trzymany, i nie publikować go.
7. Zmienia się protokół, więc gra i serwer muszą być zaktualizowane razem.

### V3. Serwer bez okna
1. Komendy w konsoli, których brakuje: `wyrzuc`, `mapa`, `tryb`, `restart`, `koniec` (dziś są tylko w oknie albo wcale).
2. Zdalne sterowanie: serwer uruchomiony przez system nie ma klawiatury, więc komendy nie działają. Najprościej: plik poleceń albo
   gniazdo dostępne tylko z tego samego komputera, a do VPS logować się przez SSH albo Pulpit zdalny.
3. Opcja `--dane FOLDER`: blokady, dziennik i ustawienia w jednym wskazanym miejscu. Dziś `--cfg` przenosi tylko ustawienia, więc dwa serwery na jednym
   komputerze piszą do tego samego dziennika i mają wspólne blokady.
4. Ustawienie `rozglaszaj` (tak/nie). Na VPS wyłączone, bo wołanie co sekundę po sieci lokalnej dostawcy nic nie daje.

### V4. Gra: łączenie z serwerem w internecie
1. W menu Esc pole „Adres serwera” (nazwa albo IP, opcjonalnie port) i lista zapamiętanych serwerów, obok serwerów z sieci domowej.
2. Hasło (V2, punkt 3):
   - okienko „Ten serwer wymaga hasła”, a przy złym haśle możliwość wpisania jeszcze raz;
   - gra pamięta hasło osobno dla każdego zapisanego serwera;
   - wszystko od razu w skrócie do gry: `MiskiLL.exe --host ADRES --port 27960 --haslo HASŁO`. Opcje `--host` i `--port`
     już działają, doszłaby `--haslo`. Hasło w skrócie widzi każdy, kto używa tego komputera, więc nie powinno być takie samo
     jak do czegoś innego.
3. Szukanie adresu po nazwie w osobnym wątku. Dziś odbywa się w pętli gry i przy kłopotach z internetem może zatrzymać obraz.
4. Zrozumiałe komunikaty: serwer pełny, złe hasło, inna wersja gry (z informacją, skąd pobrać nową).
5. Pokazywanie opóźnienia do serwera w milisekundach.
6. Próba z udawanym internetem: opóźnienie 50, 100 i 200 ms, nierówne pakiety i 2% zgubionych.

### V5. Instalacja
**Linux (np. Ubuntu Server):**
1. Paczka z samym serwerem i mapami, bez Ursiny i bez okna.
2. Osobny użytkownik bez uprawnień administratora, który uruchamia serwer.
3. Plik usługi systemd: start razem z komputerem i ponowny start po awarii.
4. Zapora: `sudo ufw allow 27960/udp` (port 27961 zostaje zamknięty).

**Windows Server:**
1. Osobny program `MiskiLL-Serwer-Konsola.exe` (PyInstaller, `console=True`, bez customtkintera). Obecny `MiskiLL-Serwer.exe`
   jest okienkowy, więc `--konsola` nic w nim nie pokaże.
2. Start razem z komputerem: Harmonogram zadań, zadanie „Przy uruchamianiu”, także bez zalogowanego użytkownika.
3. Zapora: reguła przychodząca dla UDP 27960.
4. Sprawdzić działanie bez zalogowanego użytkownika (ustawienia przez `--cfg` i `--dane`, bo konto systemowe ma inny folder).

**Oba systemy:**
1. Otworzyć UDP 27960 także w zaporze w panelu dostawcy, jeśli ją ma.
2. Krótka instrukcja krok po kroku: instalacja, aktualizacja, gdzie jest dziennik, jak zablokować gracza.
3. Aktualizacja jednym poleceniem, bez kasowania ustawień i blokad.

### V6. Próba i uruchomienie
1. Kilka dni prób z hasłem i znajomymi graczami. Obserwować dziennik, pamięć, procesor i ruch.
2. Test po restarcie VPS: serwer wstaje sam, a gracze wracają bez ponownego uruchamiania gry.
3. Test zepsutych pakietów i zalewu (jak w `sprawdz_serwer.py`) z drugiego komputera przez internet, na własnym serwerze i zgodnie z zasadami dostawcy.
4. Kopia zapasowa `serwer.cfg`, list blokad i własnych map.

**Decyzje autora przed startem:** Linux czy Windows; czy na serwerze w internecie hasło ma być ustawione od początku (moja propozycja, bo to gra dla dzieci),
czy dopiero, gdy pojawią się kłopoty. Samo hasło w programie będzie opcjonalne.

---

# Część 5. Plany rozwoju gry

Na razie nic do zrobienia. Nowe plany dostaną numery od P5.

---

# Proponowana kolejność

1. S5–S8: mogą popsuć zwykłą grę.
2. S9–S11 i D3: małe poprawki.
3. W4, W5, D4–D6: porządki.
4. Serwer na VPS: etapy V1 do V6 po kolei.
