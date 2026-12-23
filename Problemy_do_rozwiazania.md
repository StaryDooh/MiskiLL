# Miśki LL – problemy do rozwiązania i plany

Stan na **23.12.2026, wersja 0.2.1.7**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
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
| V1–V6 | Plan: serwer na VPS w internecie | 🌐 |
| P1–P4 | Plany rozwoju gry (bomba, apteczki, balansowanie drużyn, mapy do losowania) | – |

---

# Część 1. Stabilność

Na razie nic do zrobienia. Nowe sprawy dostaną numery od S5.

---

# Część 2. Wydajność

Na razie nic do zrobienia. Nowe sprawy dostaną numery od W4.

---

# Część 3. Drobiazgi

Na razie nic do zrobienia. Nowe sprawy dostaną numery od D3.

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

Punkty od autora są zapisane wiernie, pod każdym jest to, co jeszcze zostało.

### P1. Balansowanie drużyn według skuteczności (dawny plan 5)

> * Możliwość włączania na serwerze automatycznego balansowania drużyn na podstawie skuteczności graczy mierzonej co 5-20 meczy.

Wybór drużyny i równa liczebność są gotowe (0.1.1.0). **Kroki:**
1. Zapisywać wyniki graczy (ostatnie 20 meczów na nick) w `statystyki.json` obok `serwer.cfg`.
2. Policzyć skuteczność: fragi na minutę, fragi do zgonów, flagi. Kto zagrał mało, dostaje średnią serwera.
3. Co N meczów (5–20), między rundami, podzielić graczy na dwie drużyny o podobnej sumie, przenosząc jak najmniej osób.
4. Opcja w oknie serwera i w `serwer.cfg`, domyślnie wyłączona.
- **Do decyzji:** czy przy włączonym balansowaniu gracz może sam zmienić drużynę.

### P2. Wybieranie map do losowania (dawny plan 6)

> Wybieranie map do losowania z listy dostępnych. Przemyśleć co zrobić, jeżeli gracze zagłosują na tryb rozgrywki, do którego nie ma mapy wśród wybranych do losowania?

**Propozycja odpowiedzi:** w głosowaniu pokazywać tylko tryby, do których jest choć jedna wybrana mapa. Wtedy taki przypadek nie wystąpi.
Serwer już tak działa dla wszystkich map (`start_mode_vote`), wystarczy podać mu krótszą listę. **Kroki:**
1. Ustawienie `mapy_losowane` w `serwer.cfg` (puste = wszystkie).
2. Lista z zaznaczaniem w oknie serwera, a przy niej ostrzeżenie „żadna wybrana mapa nie ma trybu flag”.
3. Głosowanie losuje tylko z wybranych map.

### P3. Apteczki i boty szukające broni (dawny plan 4)

> * Dodanie apteczek przywracających HP.

Bronie są gotowe. **Kroki:**
1. Apteczka: nowa kratka w edytorze, np. `+`, przywraca 50 HP, wraca po czasie jak broń. Miś z pełnym zdrowiem jej nie zabiera.
   Zmienia się format mapy i protokół.
2. Boty: gdy nie walczą, idą po najbliższą broń (mając tylko psikacza) albo apteczkę (mając mało HP).

### P4. Nowe tryby gry: bomba i wyniszczenie (dawny plan 1)

> Dodanie trybów gry: podłożenie bomby i walka drużynowa na wyniszczenie. Warto aby po wybraniu trybu gry widoczne były jedynie mapy dla tego trybu. Wprowadzić w edytorze map oznaczenie do jakich trybów się nadają. Czyli mapy z podkładaniem bomby muszą mieć miejsce na podłożenie bomby, mapy z przejęciem flagi muszą mieć miejsce na flagę. Twórca mapy powinien mieć możliwość zaznaczenia do jakich trybów przeznaczona jest mapa. Tryb każdy na każdego obejmowałby wszystkie mapy.

Oznaczanie trybów w edytorze i walka drużynowa na punkty (z odradzaniem) są gotowe. Od 0.1.3.2, decyzją autora, także „każdy na każdego”
zaznacza się osobno. **Kroki:**
1. Okno serwera: najpierw wybór trybu, potem tylko pasujące mapy.
2. Wydzielić zasady trybów do osobnego pliku (`tryby.py`), żeby nowe tryby nie rozrastały się po całym kodzie.
3. Tryb rundowy bez odradzania: stan rundy, odliczanie, oglądanie kolegi po śmierci. Na tym powstaje **wyniszczenie**.
4. **Bomba:** strefy A i B w edytorze i ich sprawdzanie na mapie, podkładanie, rozbrajanie, nowe zadania botów.

---

# Proponowana kolejność

Do wyboru autora: serwer na VPS (V1 do V6) albo plany gry (P1 do P4). Są od siebie niezależne.
