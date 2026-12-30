# Miśki LL – problemy do rozwiązania i plany

Stan na **30.12.2026, wersja 0.5.2.4**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
są opisane w `CHANGELOG.md`.

**Jak czytać:** każda sprawa ma numer i jest rozbita na kroki, które można robić po kolei.

- 🔴 **Wysoki** – może popsuć grę wszystkim graczom.
- 🟠 **Średni** – gracze mogą to zauważyć w zwykłej grze.
- 🟢 **Niski** – porządki i drobiazgi.
- 🌐 **Przed internetem** – w domowej sieci nie przeszkadza, na serwerze w internecie jest konieczne.

## Spis

| Nr | Sprawa | Priorytet |
|----|--------|-----------|
| V8 | Zabezpieczenia serwerów publicznych bez hasła (3 poprawki) | 🌐 |
| V6 | Próba serwera na VPS | 🌐 |
| V9 | Wspólna lista serwerów publicznych | 🌐 |
| V5 | Odłożone: serwer na Windows Server | 🟢 |

Sprawy są w proponowanej kolejności prac. W częściach „Stabilność”, „Wydajność”, „Drobiazgi” i „Plany gry” nie ma teraz nic do zrobienia.
Nowe sprawy dostaną numery od S12, W6, D7, P8 i V10.

---

# Część 1. Serwery publiczne i VPS

**Cel:** serwer w internecie, na który może wejść każdy bez hasła, działa całą dobę, a gracz od razu widzi go na liście w grze.

### V8. Zabezpieczenia serwerów publicznych bez hasła
> Przemyśleć zabezpieczenia, aby można było tworzyć serwery publiczne, bez haseł z ograniczoną liczbą graczy.

Analiza wersji 0.5.0.3 (29.12.2026) pokazała, że wydajność wystarcza, a brakuje ochrony przed dokuczaniem. Do czasu tych poprawek
serwer bez hasła powinien działać tylko wtedy, gdy administrator pilnuje gry.

1. **Ślad po graczu, który już wyszedł.** Dziś dziennik nie zapisuje adresu IP przy wejściu ani treści wiadomości, więc po wyjściu gracza
   nie wiadomo, kogo zablokować.
   - zapisywać w dzienniku nick i adres IP przy wejściu do gry;
   - pokazać ostatnich graczy, którzy wyszli, w oknie „Serwer w internecie” i pozwolić ich zablokować;
   - do decyzji autora: czy zapisywać też treść wiadomości.
2. **Zarządzanie z domu dostępne także w czasie ataku.** Dziś obce połączenia mogą zająć wszystkie miejsca i administrator się nie zaloguje.
   Gra i logowanie do VPS przez SSH działają wtedy dalej.
   - połączenia, które się nie logują, mają szybko zwalniać miejsce i nie mogą blokować administratora.
3. **Wiadomości.** Dziś nie da się ich wyłączyć ani wyciszyć gracza, a obcy może nazwać się „Administrator”.
   - ustawienie `czat` (tak/nie) w `serwer.cfg` i w konfiguratorze;
   - wyciszanie gracza przez administratora;
   - zakaz nicków udających administratora, tak jak teraz „Bot-”.
4. Testy tych trzech poprawek w `sprawdz_serwer.py`, a potem opis w instrukcji.

### V6. Próba serwera na VPS
1. Kilka dni prób z hasłem i znajomymi graczami. Obserwować dziennik, pamięć, procesor i ruch.
2. Zalew pakietów z drugiego komputera przez internet. Najpierw zapytać dostawcę VPS o zgodę, bo jego regulamin nic nie mówi
   o takich testach. Bez zgody tego nie robić.

**Jaki VPS wystarczy (z pomiarów):** 1 procesor, 1 GB pamięci, publiczny adres IPv4 (gra i serwer nie obsługują IPv6).
Ruch wychodzący to ok. 20 KB/s na gracza, czyli ok. 2,5 Mbit/s przy 16 graczach. Ważniejsze od mocy jest położenie blisko graczy:
gra wyrównuje opóźnienie przy strzale do 0,4 s, z czego 0,1 s zajmuje płynne rysowanie, więc na sieć zostaje ok. 0,3 s.

### V9. Samoaktualizująca się lista serwerów
Dopiero po V8: zabezpieczenia muszą być gotowe, zanim adresy serwerów bez hasła trafią na wspólną listę.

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

**Do decyzji autora:** sposób A, B czy C; czy na listę może zgłosić się każdy serwer, czy tylko zatwierdzony przez autora.

---

# Część 2. Odłożone

### V5. Serwer na Windows Server
Tylko gdyby ktoś chciał postawić serwer na Windows Server. Paczka jest gotowa, ale nie była sprawdzona na prawdziwym Windows Server.
1. Sprawdzić instalację z paczki (`serwer/windows/`), także po restarcie i bez zalogowanego użytkownika.
2. Otworzyć serwer według `CZYTAJ.txt`: hasło, `adres ""` i reguła przychodząca dla UDP 27960, także w zaporze w panelu dostawcy, jeśli ją ma.
3. Do rozważenia: program `MiskiLL-Serwer-Konsola.exe`, żeby na serwerze nie trzeba było instalować Pythona. Obecny
   `MiskiLL-Serwer.exe` jest okienkowy, więc `--konsola` nic w nim nie pokaże.
