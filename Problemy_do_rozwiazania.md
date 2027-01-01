# Miśki LL – problemy do rozwiązania i plany

Stan na **1.01.2027, wersja 0.5.5.0**. W tym pliku jest tylko to, co zostało do zrobienia. Rozwiązane sprawy
są opisane w `CHANGELOG.md`.

**Jak czytać:** każda sprawa ma numer i jest rozbita na kroki, które można robić po kolei.

- 🔴 **Wysoki** – może popsuć grę wszystkim graczom.
- 🟠 **Średni** – gracze mogą to zauważyć w zwykłej grze.
- 🟢 **Niski** – porządki i drobiazgi.
- 🌐 **Przed internetem** – w domowej sieci nie przeszkadza, na serwerze w internecie jest konieczne.

## Spis

| Nr | Sprawa | Priorytet |
|----|--------|-----------|
| V6 | Próba serwera na VPS | 🌐 |
| V5 | Odłożone: serwer na Windows Server | 🟢 |

Sprawy są w proponowanej kolejności prac. W częściach „Stabilność”, „Wydajność”, „Drobiazgi” i „Plany gry” nie ma teraz nic do zrobienia.
Nowe sprawy dostaną numery od S12, W6, D7, P8 i V10.

---

# Część 1. Serwery publiczne i VPS

**Cel:** serwer w internecie, na który może wejść każdy bez hasła, działa całą dobę, a gracz od razu widzi go na liście w grze.

### V6. Próba serwera na VPS
1. Kilka dni prób z hasłem i znajomymi graczami. Obserwować dziennik, pamięć, procesor i ruch.
2. Zalew pakietów z drugiego komputera przez internet. Najpierw zapytać dostawcę VPS o zgodę, bo jego regulamin nic nie mówi
   o takich testach. Bez zgody tego nie robić.

**Jaki VPS wystarczy (z pomiarów):** 1 procesor, 1 GB pamięci, publiczny adres IPv4 (gra i serwer nie obsługują IPv6).
Ruch wychodzący to ok. 20 KB/s na gracza, czyli ok. 2,5 Mbit/s przy 16 graczach. Ważniejsze od mocy jest położenie blisko graczy:
gra wyrównuje opóźnienie przy strzale do 0,4 s, z czego 0,1 s zajmuje płynne rysowanie, więc na sieć zostaje ok. 0,3 s.

---

# Część 2. Odłożone

### V5. Serwer na Windows Server
Tylko gdyby ktoś chciał postawić serwer na Windows Server. Paczka jest gotowa, ale nie była sprawdzona na prawdziwym Windows Server.
1. Sprawdzić instalację z paczki (`serwer/windows/`), także po restarcie i bez zalogowanego użytkownika.
2. Otworzyć serwer według `CZYTAJ.txt`: hasło, `adres ""` i reguła przychodząca dla UDP 27960, także w zaporze w panelu dostawcy, jeśli ją ma.
3. Do rozważenia: program `MiskiLL-Serwer-Konsola.exe`, żeby na serwerze nie trzeba było instalować Pythona. Obecny
   `MiskiLL-Serwer.exe` jest okienkowy, więc `--konsola` nic w nim nie pokaże.
