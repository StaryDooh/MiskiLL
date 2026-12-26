# Miśki LL – problemy do rozwiązania i plany

Stan na **26.12.2026, wersja 0.3.0.21**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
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
| V1, V3–V6 | Plan: serwer na VPS w internecie | 🌐 |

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

**Cel:** ten sam serwer działa na wynajętym komputerze z Linuksem albo Windows Server, bez okna i bez nikogo przy klawiaturze,
a gracze łączą się z domu. Etapy są w kolejności prac.
Etap V2 (bezpieczeństwo) jest zrobiony w 0.3.0.17, więc port można otworzyć, gdy będzie VPS i pomiar z V1.

> Serwer ma mieć interfejs graficzny w menu Start, ale ma też istnieć wersja uruchamiana w konsoli na wypadek stawiania serwera na Linuxie, serwerze Windows czy hostowana u dostawcy serwerów wirtualnych.

**Co już działa:**
- `python server.py --konsola --cfg PLIK` startuje bez klawiatury i o nic nie pyta (sprawdzone na Linuksie, Python 3.11, 3.12 i 3.13;
  potrzebny jest tylko standardowy Python);
- wszystkie ustawienia są w `serwer.cfg`, dziennik w pliku z limitem rozmiaru, serwer wstrzymuje grę, gdy nikogo nie ma;
- gra łączy się z adresem i portem z listy zapamiętanych serwerów albo podanym w `--host`, `--port` i `--haslo`, także po nazwie;
- serwer ma opcjonalne hasło, limity graczy, znacznik w każdym pakiecie i pilnuje ruchu misia.

**Jaki VPS wystarczy (z pomiarów):** 1 procesor, 1 GB pamięci, publiczny adres IPv4 (gra i serwer nie obsługują IPv6).
Ruch wychodzący to ok. 20 KB/s na gracza, czyli ok. 2,5 Mbit/s przy 16 graczach. Ważniejsze od mocy jest położenie blisko graczy:
gra wyrównuje opóźnienie przy strzale do 0,3 s, z czego 0,1 s zajmuje płynne rysowanie, więc na sieć zostaje ok. 0,2 s.

**Linux czy Windows?** Proponuję Linuksa: nie wymaga licencji Windows, a automatyczny start jest tam wbudowany i prosty.
Kod serwera jest ten sam, różni się tylko etap V5, więc Windows można dołożyć później.

### V1. Odporność (najpierw)
1. Na wybranym VPS uruchomić `python3 zmierz_serwer.py` (jest w paczce serwera). Mierzy czas ticka (limit to 33 ms) i przerwę
   przy zmianie mapy. Na słabszym procesorze będą dłuższe niż w pomiarach w domu.

### V3. Serwer bez okna
1. Komendy w konsoli, których brakuje: `wyrzuc`, `mapa`, `tryb`, `restart`, `koniec` (dziś są tylko w oknie albo wcale).
2. Zdalne zarządzanie: lista graczy, wyrzucanie i blokady nicków oraz IP w oknie „Serwer w internecie” (dziś są tam ustawienia, restart i mapy).
3. Opcja `--dane FOLDER`: blokady, dziennik i ustawienia w jednym wskazanym miejscu. Dziś `--cfg` przenosi tylko ustawienia, więc dwa serwery na jednym
   komputerze piszą do tego samego dziennika i mają wspólne blokady.
4. Ustawienie `rozglaszaj` (tak/nie). Na VPS wyłączone, bo wołanie co sekundę po sieci lokalnej dostawcy nic nie daje.

### V4. Gra: łączenie z serwerem w internecie
1. Szukanie adresu po nazwie w osobnym wątku także przy łączeniu. Karta wyboru serwera już tak robi, ale gdy nazwy nie znajdzie, a gracz
   mimo to kliknie „Połącz”, gra szuka jej w pętli obrazu i może go na chwilę zatrzymać.
2. Komunikat o innej wersji gry z informacją, skąd pobrać nową.
3. Próba z udawanym internetem: opóźnienie 50, 100 i 200 ms, nierówne pakiety i 2% zgubionych.

### V5. Instalacja
**Linux (np. Ubuntu Server):**
1. Sprawdzić instalację z paczki (`serwer/linux/`) na prawdziwym VPS, także po jego restarcie.
2. Otworzyć serwer według `CZYTAJ.txt`: hasło, `adres ""` i zapora (`sudo ufw allow 27960/udp`; port 27961 zostaje zamknięty).

**Windows Server:**
1. Sprawdzić instalację z paczki (`serwer/windows/`) na prawdziwym Windows Server, także po restarcie i bez zalogowanego użytkownika.
2. Otworzyć serwer według `CZYTAJ.txt`: hasło, `adres ""` i reguła przychodząca dla UDP 27960.
3. Do rozważenia: program `MiskiLL-Serwer-Konsola.exe`, żeby na serwerze nie trzeba było instalować Pythona. Obecny
   `MiskiLL-Serwer.exe` jest okienkowy, więc `--konsola` nic w nim nie pokaże.

**Oba systemy:**
1. Otworzyć UDP 27960 także w zaporze w panelu dostawcy, jeśli ją ma.
2. Dopisać do `CZYTAJ.txt` w paczkach, jak zablokować gracza (po V3, punkt 2).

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

1. Serwer na VPS: V1 i V5 (potrzebny jest wynajęty serwer), potem V3, V4 i V6.
