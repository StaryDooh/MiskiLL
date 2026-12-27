# Miśki LL – problemy do rozwiązania i plany

Stan na **27.12.2026, wersja 0.4.0.0**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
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
| V6 | Plan: serwer na VPS w internecie | 🌐 |
| V8–V9 | Plan: serwery publiczne (zabezpieczenia, wspólna lista) | 🌐 |
| P5 | Betonowe ściany w edytorze map | 🟢 |
| P6 | Dachy w edytorze map, z wejściem po schodach | 🟢 |
| P7 | Skórki: inny wygląd postaci, uli i beczułek | 🟢 |
| V5 | Odłożone: serwer na Windows Server | 🟢 |

---

# Część 1. Stabilność

Na razie nic do zrobienia. Nowe sprawy dostaną numery od S12.

---

# Część 2. Wydajność

Na razie nic do zrobienia. Nowe sprawy dostaną numery od W6.

---

# Część 3. Drobiazgi

Na razie nic do zrobienia. Nowe sprawy dostaną numery od D7.

---

# Część 4. Plan: serwer na VPS w internecie

**Cel:** ten sam serwer działa na wynajętym komputerze z Linuksem, bez okna i bez nikogo przy klawiaturze,
a gracze łączą się z domu. Etapy są w kolejności prac.
Serwer działa na VPS z Linuksem od 25.12.2026, z hasłem od początku (decyzje autora). Windows Server jest odłożony, patrz część 6.

> Serwer ma mieć interfejs graficzny w menu Start, ale ma też istnieć wersja uruchamiana w konsoli na wypadek stawiania serwera na Linuxie, serwerze Windows czy hostowana u dostawcy serwerów wirtualnych.

**Co już działa:**
- na VPS z Ubuntu serwer zainstalowany z paczki sam wstaje po restarcie całego VPS (po ok. 25 s), a gra z hasłem i zdalne zarządzanie
  działają przez internet (sprawdzone w wersji 0.3.0.28);
- `python server.py --konsola --cfg PLIK` startuje bez klawiatury i o nic nie pyta (sprawdzone na Linuksie, Python 3.11, 3.12 i 3.13;
  potrzebny jest tylko standardowy Python);
- wszystkie ustawienia są w `serwer.cfg`, dziennik w pliku z limitem rozmiaru, serwer wstrzymuje grę, gdy nikogo nie ma;
- gra łączy się z adresem i portem z listy zapamiętanych serwerów albo podanym w `--host`, `--port` i `--haslo`, także po nazwie;
- przy udawanym opóźnieniu 50, 100 i 200 ms, z nierównymi pakietami i 2% zgubionych, gra działa płynnie, a po restarcie serwera trwającym
  25 s gracz wraca do niej sam (sprawdzone prawdziwą grą w wersji 0.3.0.29, `sprawdz_internet.py`);
- serwer ma opcjonalne hasło, limity graczy, znacznik w każdym pakiecie i pilnuje ruchu misia.
- na VPS sprawdzone są też: powrót graczy do gry po restarcie całego VPS, kopia zapasowa ustawień, list blokad i własnych map
  oraz zepsute pakiety wysyłane przez internet. Przy zalewie pakietów wysyłanych wewnątrz VPS serwer trzyma pełne 30 kroków na sekundę.

**Jaki VPS wystarczy (z pomiarów):** 1 procesor, 1 GB pamięci, publiczny adres IPv4 (gra i serwer nie obsługują IPv6).
Ruch wychodzący to ok. 20 KB/s na gracza, czyli ok. 2,5 Mbit/s przy 16 graczach. Ważniejsze od mocy jest położenie blisko graczy:
gra wyrównuje opóźnienie przy strzale do 0,4 s, z czego 0,1 s zajmuje płynne rysowanie, więc na sieć zostaje ok. 0,3 s.

Pomiar na VPS w serwervps.pl (2 rdzenie Xeon 2,1 GHz, wersja 0.3.0.24, 16 misiów): 99% ticków poniżej 9 ms, a na mapie Domki z 15 botami
poniżej ok. 20 ms (limit 33 ms). Przerwa przy zmianie mapy zwykle poniżej 100 ms, w 2 z 33 zmian dłuższa: 116 i 184 ms. Pamięć 50 MB.

### V6. Próba i uruchomienie
1. Kilka dni prób z hasłem i znajomymi graczami. Obserwować dziennik, pamięć, procesor i ruch.
2. Zalew pakietów z drugiego komputera przez internet. Najpierw zapytać dostawcę VPS o zgodę, bo jego regulamin nic nie mówi
   o takich testach. Bez zgody tego nie robić.

---

# Część 4a. Plan: serwery publiczne

**Cel:** gracz włącza grę i od razu widzi wszystkie dostępne serwery publiczne, bez wpisywania adresów. Etapy są w kolejności prac:
zabezpieczenia muszą być gotowe, zanim adresy serwerów bez hasła trafią na wspólną listę.

### V8. Zabezpieczenia serwerów publicznych bez hasła
> Przemyśleć zabezpieczenia, aby można było tworzyć serwery publiczne, bez haseł z ograniczoną liczbą graczy.

**Co już jest:** limit graczy (`limit_graczy`, 16) i osób z jednego adresu (`limit_z_adresu`, 4), znacznik chroniący przed podszywaniem się
pod cudzy adres, limity pakietów, kontrola ruchu misia, wyrzucanie bezczynnych, wyrzucanie i blokady nicków oraz IP także z domu. Czatu nie ma, więc obcy może
coś „napisać” tylko nickiem albo nazwą mapy czy serwera.

**Do przemyślenia i zrobienia:**
1. Lista zakazanych słów w nickach, a do wyboru także nicki tylko z gotowej listy. To gra dla dzieci, a na serwer wejdzie każdy.
2. Głosowanie graczy nad wyrzuceniem kogoś, gdy nie ma administratora. Trzeba uważać, żeby grupa nie wyrzucała nim dla zabawy.
3. Miejsca zajmowane na złość: ile razy na minutę jeden adres może wchodzić do gry i czy limit z adresu na serwerze publicznym ma być mniejszy.
4. Blokada IP nie jest szczelna, bo adres można zmienić. Do sprawdzenia: blokady na określony czas i blokowanie całej grupy adresów.
5. Zalew z wielu adresów naraz zatrzyma tylko dostawca VPS. Sprawdzić, jaką ma ochronę, i opisać to w instrukcji.
6. Test w `sprawdz_serwer.py`: pełny serwer bez hasła, wielu obcych próbuje wejść, a gracze w środku grają bez przerw.

### V9. Samoaktualizująca się lista serwerów
> Warto stworzyć mechanizm, który będzie co pewien czas informował inne serwery o swoim istnieniu, tak, aby stworzyć rozproszoną listę
> dostępnych serwerów publicznych. Gracz uruchamiając klienta powinien mieć możliwość wejścia na wszystkie dostępne serwery publiczne.
> Jak inaczej stworzyć samoaktualizującą się listę serwerów?

| Sposób | Zalety | Wady |
|--------|--------|------|
| **A. Lista rozproszona** (pomysł autora): serwery powiadamiają się nawzajem | działa bez jednego głównego serwera | nowy serwer i tak musi znać adres choć jednego innego; fałszywe wpisy się rozchodzą i trudno je usunąć; najwięcej pracy |
| **B. Jeden spis na VPS autora** (propozycja) | prosty, zawsze świeży, zły wpis usuwa się w jednym miejscu | gdy VPS nie działa, nowych serwerów nie widać |
| **C. Plik z listą na GitHubie** | nic nie trzeba utrzymywać | sam się nie aktualizuje, autor dopisuje serwery ręcznie |

**Propozycja: B, z zabezpieczeniem na wypadek awarii.** Do serwerów z ostatnio pobranej listy gra połączy się także wtedy, gdy spis nie działa.
1. Ustawienie `publiczny` (tak/nie), **domyślnie „nie”**: adres IP trafia na listę widoczną dla wszystkich, więc serwer domowy nie może
   zgłosić się tam przypadkiem.
2. Mały program spisu, osobny od serwera gry. Serwer publiczny co minutę zgłasza nazwę, port, mapę, tryb, liczbę graczy i wersję.
   Po kilku minutach ciszy znika z listy.
3. Spis sprawdza każdy zgłoszony serwer: sam pyta go pod podanym adresem i dodaje dopiero po dobrej odpowiedzi. To odsiewa fałszywe wpisy
   i serwery z zamkniętym portem.
4. Limity: ile serwerów z jednego adresu IP, ile zgłoszeń na minutę i ile wpisów w całym spisie. Do tego lista zablokowanych adresów.
5. Gra pobiera spis w tle i pokazuje serwery publiczne w zakładce „Internet”, osobno od dodanych ręcznie. Ostatnią listę zapamiętuje.
6. Adres spisu jako nazwa (domena), a nie numer IP, żeby można było przenieść go na inny VPS bez nowej wersji gry.

**Decyzje autora:** sposób A, B czy C; czy na listę może zgłosić się każdy serwer, czy tylko zatwierdzony przez autora.

---

# Część 5. Plany rozwoju gry

### P5. Betonowe ściany w edytorze map
> Dodanie do edytora map betonowych ścian.

Dziś ściany mogą być z cegły, drewna albo miodu, a z betonu są tylko podłogi, podwyższenia i schody.
1. Nowy znak ściany w formacie mapy i w edytorze: przycisk „Ściana: beton” obok pozostałych, z kolorem innym niż betonowa podłoga.
2. Gra rysuje taką ścianę gotową teksturą `tekstury/beton.png`. Serwer i boty traktują ją jak każdą inną ścianę.
3. Nowa wersja formatu mapy (7), bo starsza gra nie zna tego znaku. Do sprawdzenia, czy trzeba też podnieść wersję protokołu.
4. Testy: mapa z betonową ścianą na parterze i na piętrze, zapis i ponowne wczytanie w edytorze, stare mapy bez zmian.

### P6. Dachy w edytorze map
> Dodanie do edytora map dachów (na które będzie można wejść po schodach).

Dziś płaski dach da się tylko udawać: nad budynkiem maluje się podłogę następnego piętra, a schody robi się piętro niżej. Nad piętrem 2
nie da się tego zrobić, bo mapa ma najwyżej parter i dwa piętra.
1. Narzędzie „Dach” w edytorze: przykrywa zaznaczony budynek i zostawia otwór nad schodami. Dach ma własny wygląd, np. dachówkę albo papę.
2. Dach nad piętrem 2, czyli dodatkowy poziom tylko na dachy. Trzeba sprawdzić wysokość ścian „do nieba”, boty i szybkość gry.
3. Brzeg dachu: niski murek albo otwarta krawędź, z której można zeskoczyć.
4. Sprawdzenie mapy w edytorze: czy na każdy dach da się wejść i czy miś mieści się na schodach pod nim.
5. Boty wchodzą na dach i z niego schodzą, a kulki przez dach nie przelatują.
6. Nowa wersja formatu mapy. Najlepiej zrobić to razem z P5, żeby format zmienić tylko raz.

**Decyzja autora:** czy dachy mają być tylko płaskie (prostsze, propozycja na początek), czy także spadziste.

### P7. Skórki jako dodatki do gry
> Czy możliwe będzie dodanie mechanizmu skórek, które zmienią wygląd miśków na inne postacie oraz uli i beczek z miodem na apteczki
> i zwykłe beczki? Gracz mógłby zmieniać wygląd gry instalując je w formie odpowiedniego dodatku do gry.

**Zasada:** skórka zmienia tylko to, co widzi i słyszy jej właściciel. Serwer, mapy, zasady i protokół zostają bez zmian, więc gracze
z różnymi skórkami grają razem.

Dziś misie, ule, beczułki i bronie nie są plikami, tylko powstają w kodzie (`modele.py`) z kul, kostek i brył. Najwięcej pracy będzie więc
z punktem 1. Tekstury i dźwięki już są w osobnych plikach.
1. Gra wczytuje model postaci, ula i beczułki z pliku. Gdy skórka czegoś nie ma albo plik jest zepsuty, zostaje zwykły wygląd.
2. Postać składa się z tych samych części co miś (tułów, głowa, nogi, ręce), żeby działał ruch i trzymanie broni.
3. Dodatek to jeden plik zip z modelami, obrazkami, dźwiękami, napisami i plikiem opisu (nazwa, autor, dla jakiej wersji gry).
4. Bezpieczeństwo: w dodatku nie może być żadnego kodu, tylko dozwolone rodzaje plików i ograniczony rozmiar. Gra sprawdza też nazwy
   plików w zipie, żeby nic nie zapisało się poza folderem skórek.
5. Folder `skorki` w danych gracza (nie w `Program Files`), wybór skórki w menu Esc i powrót do zwykłego wyglądu jednym kliknięciem.
6. Uczciwa gra: postać ma wymiary misia, bo trafienia liczy serwer, a kolory obu drużyn są zawsze dobrze widoczne.
7. Napisy ze skórki, np. „apteczka” zamiast „beczułka” i „skrzynia” zamiast „ul”. Dziś są wpisane na stałe w kodzie gry.
8. Jedna przykładowa skórka i krótki opis, jak zrobić własną.
9. Testy: gracze z różnymi skórkami na jednym serwerze, zepsuty zip, brakujące pliki, szybkość gry przy 16 postaciach.

**Decyzja autora:** jakie postacie mają być w pierwszej skórce. W skórkach dołączanych do gry tylko własne postacie, nie z cudzych gier i filmów.

Nowe plany dostaną numery od P8.

---

# Część 6. Odłożone

### V5. Serwer na Windows Server
Tylko gdyby ktoś chciał postawić serwer na Windows Server. Paczka jest gotowa, ale nie była sprawdzona na prawdziwym Windows Server.
1. Sprawdzić instalację z paczki (`serwer/windows/`), także po restarcie i bez zalogowanego użytkownika.
2. Otworzyć serwer według `CZYTAJ.txt`: hasło, `adres ""` i reguła przychodząca dla UDP 27960, także w zaporze w panelu dostawcy, jeśli ją ma.
3. Do rozważenia: program `MiskiLL-Serwer-Konsola.exe`, żeby na serwerze nie trzeba było instalować Pythona. Obecny
   `MiskiLL-Serwer.exe` jest okienkowy, więc `--konsola` nic w nim nie pokaże.

---

# Proponowana kolejność

1. Serwer na VPS: V6.
2. Serwery publiczne: V8 (zabezpieczenia), na końcu V9 (wspólna lista).
3. Betonowe ściany (P5) i dachy (P6) nie zależą od serwerów, więc można je zrobić w dowolnej chwili, najlepiej razem.
4. Skórki (P7) też są niezależne, ale to duża praca. Zacząć od punktów 1 i 2.
5. Windows Server (V5) tylko w razie potrzeby.
