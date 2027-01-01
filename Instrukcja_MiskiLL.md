# Miśki LL – instrukcja

Miśki LL to strzelanka dla kilku osób. Misie brunatne grają przeciwko misiom polarnym. Można grać w domu, w tej samej sieci Wi-Fi albo kablowej, a także przez internet, na własnym serwerze VPS.

**Najkrócej, gdy gracie w domu:**

1. Na **jednym** komputerze włącz „Serwer gry”.
2. Na **każdym** komputerze (także na tym z serwerem) włącz „Miśki LL”.
3. Gra sama znajdzie serwer. Kliknij go na liście i graj!

**Chcesz grać przez internet?** Część 2 pokazuje, jak uruchomić serwer na VPS. To zadanie dla kogoś dorosłego.

Wszystkie adresy, nazwy i hasła w tej instrukcji to przykłady. Zamieniaj je na swoje, a swoich prawdziwych danych nigdzie nie publikuj.

## Spis treści

- [Część 1. Gra w domu (sieć lokalna)](#część-1-gra-w-domu-sieć-lokalna)
    - [Instalacja (raz, na każdym komputerze)](#instalacja-raz-na-każdym-komputerze)
    - [Włącz serwer (na jednym komputerze)](#włącz-serwer-na-jednym-komputerze)
    - [Włącz grę (na każdym komputerze)](#włącz-grę-na-każdym-komputerze)
    - [Skrót, który od razu łączy z serwerem](#skrót-który-od-razu-łączy-z-serwerem)
    - [Sterowanie](#sterowanie)
    - [Bronie i zdrowie](#bronie-i-zdrowie)
    - [Zasady gry](#zasady-gry)
    - [Gra nie znajduje serwera?](#gra-nie-znajduje-serwera)
    - [Własne mapy](#własne-mapy)
    - [Inne problemy](#inne-problemy)
- [Część 2. Własny serwer w internecie (VPS)](#część-2-własny-serwer-w-internecie-vps)
    - [Zanim zaczniesz](#zanim-zaczniesz)
    - [Krok 1. Pobierz serwer z GitHuba](#krok-1-pobierz-serwer-z-githuba)
    - [Krok 2. Wyślij plik na VPS](#krok-2-wyślij-plik-na-vps)
    - [Krok 3. Zaloguj się na VPS](#krok-3-zaloguj-się-na-vps)
    - [Krok 4. Zainstaluj serwer](#krok-4-zainstaluj-serwer)
    - [Krok 5. Ustaw hasło do gry i otwórz serwer](#krok-5-ustaw-hasło-do-gry-i-otwórz-serwer)
    - [Krok 6. Otwórz port w zaporze](#krok-6-otwórz-port-w-zaporze)
    - [Krok 7. Wejdź do gry](#krok-7-wejdź-do-gry)
    - [Zarządzaj serwerem z domu](#zarządzaj-serwerem-z-domu)
    - [Konsola i komendy administratora](#konsola-i-komendy-administratora)
    - [Codzienna obsługa](#codzienna-obsługa)
    - [Aktualizacja do nowszej wersji](#aktualizacja-do-nowszej-wersji)
    - [Coś nie działa na VPS](#coś-nie-działa-na-vps)
    - [Klucz SSH (tylko jeśli wymaga go dostawca)](#klucz-ssh-tylko-jeśli-wymaga-go-dostawca)
    - [Zamknięcie albo usunięcie serwera](#zamknięcie-albo-usunięcie-serwera)
    - [VPS z Windows Server](#vps-z-windows-server)

## Część 1. Gra w domu (sieć lokalna)

### Instalacja (raz, na każdym komputerze)

- Uruchom plik `MiskiLL-Instalator-….exe` i klikaj „Dalej”.
- Zostaw zaznaczone pole **„Zezwól na grę w sieci domowej”**. Bez tego inne komputery nie zobaczą serwera.
- **Ważne:** na wszystkich komputerach musi być **ta sama wersja gry**. Wersję sprawdzisz w pliku `wersja.txt` albo na pasku okna serwera.
- Nowszą wersję instalujesz tak samo, na starą. Twoje ustawienia i mapy zostaną.
- **Nowsza wersja:** gra sama powie, że jest, i pokaże, co się zmieniło. Potrzebny jest do tego internet.
  - **„Aktualizuj”**: gra pobierze nową wersję, zamknie się, zainstaluje ją i włączy się znowu. Windows zapyta o zgodę, więc może być potrzebna pomoc kogoś dorosłego.
  - **„Później”**: gra zapyta przy następnym uruchomieniu.
  - **„Pomiń tę wersję”**: gra nie będzie już o nią pytać. Gdy zmienisz zdanie, kliknij zielony przycisk „Nowa wersja…” u góry karty z serwerami.
  - Gra ostrzega, że jakiś **serwer nie jest jeszcze zaktualizowany**? Kliknij „Później” i poczekaj, bo po aktualizacji gry na niego nie wejdziesz.
- Możesz też zaktualizować grę ręcznie, a wersję starszą niż 0.4.0.0 trzeba tak zaktualizować. Menu Start → Miśki LL → **„Aktualizacja”**. Otworzy się strona z najnowszym wydaniem gry. Pobierz plik `MiskiLL-Instalator-….exe` i uruchom go.
- Coś w grze nie działa? Menu Start → Miśki LL → **„Zgłoś problem z grą”**. Otworzy się strona, na której można opisać problem. Poproś o pomoc kogoś dorosłego.

### Włącz serwer (na jednym komputerze)

Serwer to „gospodarz” gry. Wystarczy **jeden** na cały dom.

#### Uruchomienie

1. Menu Start → Miśki LL → **„Serwer gry”**.
2. Otworzy się okno serwera i serwer **od razu** zacznie działać. Za pierwszym razem: mapa nr 1, 6 botów, poziom botów 30. Później: tak jak ostatnio.
3. Po prawej stronie widać graczy (i ich wyniki) oraz dziennik, a na górze „Adres tego komputera: …”. Zapisz ten adres (przykład: `192.168.1.15`). Przyda się, gdyby coś nie działało.
4. **Nie zamykaj okna serwera!** Zamknięcie okna to koniec gry dla wszystkich. Możesz je zminimalizować.

Kliknąłeś „Serwer gry” drugi raz? Nic się nie stanie: pokaże się napis „Serwer już działa” i wróci okno serwera, który już działa.

Jeśli Windows zapyta o zgodę w zaporze, kliknij **„Zezwól”** (zaznacz „Sieci prywatne”).

#### Ustawienia serwera

Chcesz coś zmienić? Po lewej stronie okna wybierz:

- **Tryb gry**: „Flagi (CTF)”, „Walka drużynowa”, „Każdy na każdego” albo „Podkładanie bomby”.
- **Mapę** z listy. Widać na niej tylko mapy, które pasują do wybranego trybu (przycisk ze strzałką w kółku odświeża listę, gdy dodasz nową mapę).
- **Do ilu się gra**:
    - w trybie flag: ile flag,
    - w trybie „Każdy na każdego”: ile fragów (zestrzeleń misiów),
    - w trybie „Walka drużynowa”: ile fragów całej drużyny,
    - w trybie „Podkładanie bomby”: ile wygranych rund.
- **Boty** (misie sterowane przez komputer): od 0 do 16. Przykład: 6 oznacza, że w grze zawsze będzie 6 misiów. Gdy dołączy człowiek, jeden bot znika i robi mu miejsce. Gdy nikt nie gra, boty stoją i czekają, a komputer odpoczywa.
- **Poziom botów**: od 1 do 100. Tyle strzałów na 100 bot trafia. 10 = łatwo wygrać, 30 = średnio, 70 = trudno, 100 = bot trafia zawsze. Im niższy poziom, tym wolniej bot biega i robi uniki. Na poziomie 1 wolno człapie i łatwo go trafić.

Ustawienia można przewijać kółkiem myszy. Na samym dole jest lista **„Mapy do losowania po rundzie”**: odznacz mapy, których nie chcesz w głosowaniu. Gdy żadna zaznaczona mapa nie ma jakiegoś trybu gry, tego trybu też nie będzie w głosowaniu (okno o tym ostrzeże).

Potem kliknij **[Restart]**. Gracze zobaczą w grze napis, a po 5 sekundach serwer ruszy z nowymi ustawieniami. Gra u graczy sama połączy się ponownie i wczyta nową mapę. Serwer **zapamięta** ustawienia na następny raz.

- **Nazwa:** po niej gracze poznają serwer na liście, np. „Miodowa Dolina” (najwyżej 24 znaki). Puste pole = serwer sam wylosuje nazwę z 8 liter.
- **Hasło:** wpisz je w oknie serwera, a gra zapyta o nie każdego, kto chce wejść. Puste pole = serwer bez hasła.
- **Port:** zwykle zostaw `27960`. Zły numer? Kliknij „Domyślny (27960)”.
- **Ilu ludzi może grać naraz** i ilu z jednego adresu IP. W domu i w szkole każdy komputer ma zwykle własny adres, więc wystarczy zmienić pierwszą liczbę. W internecie cały dom albo cała klasa ma zwykle jeden adres.
- **Limit wejść do gry** i **limit wiadomości**: chronią przed kimś, kto dla zabawy bez przerwy wchodzi i wychodzi albo pisze. Zwykle nie trzeba ich zmieniać.
- **Dla dorosłych:** przycisk „serwer.cfg” (obok napisu „Ustawienia serwera”) otwiera plik ze wszystkimi ustawieniami. Można je tam zmienić ręcznie, zapisać plik i kliknąć [Restart].

#### Drużyny

W oknie serwera są dwa przełączniki. Każdy działa niezależnie od drugiego.

- **„Drużyny wybierają użytkownicy”**: „Tak” – każdy sam wybiera drużynę, gdy wchodzi do gry. „Nie” – drużyny dobiera serwer i o nic nie pyta.
- **„Autobalans”**: „Tak” – co kilka meczów (od 5 do 20, ustawisz to suwakiem) serwer dzieli graczy tak, żeby obie drużyny były podobnie silne. Liczą się ludzie i boty. Działa też wtedy, gdy drużyny wybierają gracze.

Drużyny zawsze są równe albo różnią się o jednego misia. Liczą się ludzie i boty, więc gdy drużyny wybierają gracze, dwóch kolegów może grać razem przeciw dwóm botom.

Po zmianie kliknij [Restart].

#### Brzydki nick albo łamanie zasad

**Brzydki nick?** Kliknij nick gracza na liście graczy w oknie serwera i wybierz **„Zablokuj nick”**. Ten gracz od razu wyleci z gry i zobaczy napis: „Widzę Cię!!! Zmień nazwę użytkownika!”. Wróci dopiero pod inną nazwą (wpisze ją w menu Esc). Nie pomogą go obejść: wielkie/małe litery, spacje, kropki, cyfry ani podobne litery z innych alfabetów.

Przycisk „Zablokowane nicki” pokazuje listę. Możesz tam nick **odblokować** albo dopisać nowy ręcznie. Lista zostaje zapamiętana na następny raz.

**Ktoś ciągle łamie zasady i wraca pod nowymi nazwami?** Kliknij go na liście i wybierz **„Zablokuj IP”** (albo „Nick i IP”). Wtedy **z tego komputera** nie wejdzie pod żadną nazwą. Zobaczy napis: „Ten komputer ma zakaz gry na tym serwerze!”. Przycisk „Zablokowane IP” pokazuje listę. Możesz tam adres **odblokować** albo dopisać nowy ręcznie (przykład: `192.168.1.23`).

**Na stałe czy na czas?** W tym samym pytaniu wybierz, jak długo ma działać blokada IP: na stałe, 15 minut, 1 godzinę, 1 dzień, 7 dni albo 30 dni. Po tym czasie zniknie sama. Gracz przy próbie wejścia zobaczy, ile musi poczekać.

**Gracz wraca z podobnym adresem?** Zaznacz **„cała grupa 256 adresów”**. Zablokujesz wszystkie adresy, które różnią się tylko ostatnią liczbą (np. `203.0.113.*`). Mogą z nich grać też inne osoby, więc najlepiej blokuj grupę na czas. W sieci domowej tego pola nie da się zaznaczyć, bo zablokowałoby też komputer z serwerem.

**Chcesz tylko upomnieć gracza?** Kliknij go na liście i wybierz **„Wyrzuć”**. Wyleci z gry, ale może od razu wrócić.

**Ktoś pisze brzydkie wiadomości?** Kliknij go na liście i wybierz **„Wycisz”**. Gra dalej, ale nikt nie widzi tego, co pisze. Przycisk „Odcisz” w tym samym miejscu cofa wyciszenie. Żeby wyłączyć wiadomości wszystkim, wpisz w pliku ustawień `czat "nie"` i kliknij [Restart].

**Nazwy misiów.** Dwa misie nie mogą mieć tej samej nazwy: drugi dostanie numer (np. „Miś 2”). Nazwy „Bot-…” mają tylko boty: gdy ktoś wpisze taką w menu Esc, gra jej nie przyjmie i poprosi o inną. Gdy pole „Przedrostek Bot-” w oknie serwera jest odznaczone, boty nazywają się bez „Bot-” (np. „Gumiś” zamiast „Bot-Gumiś”). Nikt nie może też nazwać się „Admin”, „Administrator”, „Moderator” ani „Serwer”.

### Włącz grę (na każdym komputerze)

1. Menu Start → Miśki LL → **„Miśki LL”** (albo ikona na pulpicie).
2. Najpierw widać logo autora, a potem kartę **„wybierz serwer”**. Wybierz serwer w jednej z zakładek opisanych niżej.
3. Za pierwszym razem po wejściu do gry otworzy się menu: wpisz imię swojego misia i zamknij menu klawiszem Esc. Imię zostanie zapamiętane.
4. Kliknij myszką w okno gry. Od teraz myszka obraca misia.

**Zakładka „Sieć lokalna”:** serwery w domu pojawiają się same. Kliknij ten, na którym chcesz grać. Jasnozielone tło ma serwer, na którym można grać, a jasnoczerwone serwer z inną wersją gry.

**Zakładka „Internet”:** serwery spoza domu. Włączone serwery pojawiają się same. Kliknij ten, na którym chcesz grać:

- jasnozielony: może wejść każdy,
- zielony z odcieniem czerwieni i dopiskiem „(hasło)”: gra zapyta o hasło od gospodarza serwera,
- jasnoczerwony: nie odpowiada albo ma inną wersję gry.

„Zapamiętaj” dopisuje serwer do Twojej listy. Po kliknięciu „Internet” gra łączy się z listą serwerów (GitHub i Cloudflare) i z serwerami, które na niej są,
więc widzą one Twój adres IP.

**Serwera nie ma na liście?** Dodaj go sam:

1. Wpisz IP i hasło od gospodarza serwera (port zwykle zostaje).
2. Kliknij czerwony przycisk **„Sprawdź”**. Gdy zrobi się zielony i pokaże **„Dodaj”**, kliknij go jeszcze raz.
3. Serwer jest teraz na początku listy. Kliknij go, żeby zagrać.

Obok Twoich serwerów są przyciski „Połącz”, „Modyfikuj” i „Usuń”.

Gra pyta o **hasło**? Podał je gospodarz serwera. Wpisz je raz, gra je zapamięta.

Grać można też na tym samym komputerze, na którym działa serwer.

**Uwaga:** miś, który stoi bez ruchu przez 30 sekund (nie chodzi, nie obraca się i nie strzela), wylatuje z gry. To nie kara! Wystarczy kliknąć w okno gry i grasz dalej. Gdy masz otwarte menu (klawisz Esc), serwer czeka 2 minuty. Kto nie wpisze nazwy, gra jako „Wstydliwy_1”, „Wstydliwy_2”…

### Skrót, który od razu łączy z serwerem

Zawsze grasz na tym samym serwerze? Zrób osobny skrót z jego adresem. Gra pominie wtedy kartę „wybierz serwer” i od razu się połączy. Działa to z serwerem w domu i w internecie.

1. Na pulpicie kliknij ikonę „Miśki LL” i naciśnij Ctrl+C, a potem Ctrl+V. Powstanie kopia. (Nie masz ikony na pulpicie? Znajdź „Miśki LL” w menu Start, kliknij prawym przyciskiem → „Otwórz lokalizację pliku”, skopiuj skrót i wklej go na pulpit).
2. Zmień nazwę kopii, na przykład na „Miśki LL – nasz serwer”. Zmieniaj kopię, a nie zwykłą ikonę, bo aktualizacja gry może przywrócić zwykłą ikonę do pierwotnej postaci.
3. Kliknij kopię prawym przyciskiem → **„Właściwości”** → zakładka „Skrót”.
4. W polu **„Element docelowy”** przejdź na sam koniec. Niczego nie kasuj. Za `MiskiLL.exe` (i za cudzysłowem, jeśli tam jest) wpisz **spację**, a po niej:

   ```
   --host 203.0.113.10 --port 27960 --haslo "WPISZ-TU-SWOJE-HASLO"
   ```

5. Zamień adres i hasło na swoje i kliknij „OK”.

| Co wpisujesz | Co to jest |
|---|---|
| `--host` | adres IP albo nazwa komputera z serwerem |
| `--port` | port serwera. Gdy to `27960`, możesz go pominąć |
| `--haslo` | hasło do gry, w cudzysłowie. Gdy serwer nie ma hasła, pomiń je |

- **Hasło w skrócie widać zwykłym tekstem.** Nie dawaj takiego skrótu obcym. Gdy raz wejdziesz do gry, gra zapamięta hasło i możesz usunąć ze skrótu część `--haslo "…"`.
- Wpisuj tu tylko hasło do gry. Nigdy hasła administratora ani hasła do VPS.
- Gra się nie włącza? Sprawdź, czy przed `--host`, `--port` i `--haslo` są spacje i po dwa minusy.
- Chcesz zagrać gdzie indziej? Włącz grę zwykłą ikoną albo w grze naciśnij Esc → „Zmień serwer”.

### Sterowanie

| Klawisz | Co robi |
|---|---|
| Myszka | rozglądanie się (najpierw kliknij w okno gry) |
| Lewy przycisk | strzał |
| 1 | psikacz (masz go zawsze) |
| 2 | pompka (gdy ją podniesiesz z podłogi) |
| 3 | szturmak (gdy go podniesiesz z podłogi) |
| 4 | polewaczka (gdy ją podniesiesz z podłogi) |
| 5 | bazia (gdy ją podniesiesz z podłogi) |
| 6 | snajpa (gdy ją podniesiesz z podłogi) |
| Prawy przycisk | luneta snajpy (kliknij: włącz, kliknij: wyłącz) |
| Kółko myszy | zmiana broni |
| W A S D | chodzenie (przód, lewo, tył, prawo) |
| Spacja | skok |
| E (trzymaj) | podłóż albo rozbrój bombę (przy ulu) |
| Tab | tabela wyników, nazwa mapy i typ rozgrywki |
| P | puść bąka: zielona mgiełka zasłoni Twojego misia (raz na rundę) |
| T | napisz wiadomość do wszystkich graczy |
| 1–6 | głosowanie po rundzie (tryb gry, mapa) |
| Esc | menu: imię, czułość myszy, pole widzenia, rozdzielczość, odwrócenie osi, pełny ekran, zmiana serwera, wyjście z gry |
| F11 | pełny ekran / okno |
| ~ (pod Esc) | konsola administratora serwera (dla dorosłych, opis w [części 2](#konsola-i-komendy-administratora)) |

- Za szybko albo za wolno się obracasz? Esc → „czułość myszy”.
- Misie są za blisko, za duże? Esc → „pole widzenia” (więcej = szerzej).
- Gra chodzi wolno? Esc → „Rozdzielczość” (klikaj, aż pojawi się właściwa; „natywna” = najlepsza jakość). Gra zapyta „Czy obraz jest dobry?”. Kliknij „Tak, zostaw”. Bez odpowiedzi po 10 sekundach wraca rozdzielczość fabryczna (1280x720).

**Napisz do innych!** Naciśnij **T**, wpisz wiadomość w pasku na dole ekranu i naciśnij **Enter**. Zobaczą ją wszyscy gracze, przez 8 sekund. Rozmyśliłeś się? Naciśnij Esc. Gdy piszesz, Twój miś stoi w miejscu i można go trafić, więc najpierw się schowaj. Wiadomości działają, gdy gra i serwer mają wersję co najmniej 0.3.0.27.

**Zniknij w zielonej mgiełce!** Naciśnij **P**, a Twój miś puści bąka i na 8 sekund schowa się w zielonej chmurze. Przeciwnicy i boty go nie widzą, ale Ty też widzisz słabo, więc uciekaj po omacku w inne miejsce. Uważaj: kulki przelatują przez mgiełkę, a „prrrt” słychać z daleka. Bąka możesz puścić tylko raz na rundę. Gdy masz go jeszcze w zapasie, po lewej stronie ekranu widać napis „P – puść bąka”. Mgiełka działa, gdy gra i serwer mają wersję co najmniej 0.5.2.0.

**Nasłuchuj!** Gdy inny miś idzie albo biegnie blisko Ciebie, słychać ciche „człap, człap” jego łap. Im bliżej, tym głośniej. Swoje kroki też usłyszysz, ale jeszcze ciszej.

### Bronie i zdrowie

#### Pompka

- Na mapach na podłodze leżą **zielone pompki** nad złotym kółkiem. Przejdź przez taką kratkę, a miś podniesie pompkę i od razu weźmie ją do łapy.
- Klawisz 2 = pompka, klawisz 1 = psikacz.
- Pompka wypluwa naraz 10 małych kulek, które rozchodzą się coraz szerzej. Z bliska trafiają wszystkie – jeden strzał i przeciwnik wraca na start! Z daleka trafia mało kulek i każda słabo boli. Pompka jest na bliskie spotkania.
- Każdy strzał to osobne kliknięcie, a potem 1 sekunda przeładowania (zielony pasek na dole ekranu).
- Gdy miś padnie, pompkę traci. Po 30 sekundach na kratce leży nowa.

#### Szturmak

- **Pomarańczowy szturmak** też leży na podłodze nad złotym kółkiem. Przejdź przez kratkę, a miś weźmie go do łapy.
- Klawisz 3 = szturmak. Trzymaj lewy przycisk myszy, a szturmak strzela **serią** – najwyżej 9 kulek. Potem puść przycisk i kliknij jeszcze raz.
- W czasie serii szturmak podbija celownik w górę i w prawo – prowadź myszkę w dół i w lewo, żeby trafiać.
- 9 trafień (cała seria w cel) = cały miś.
- Z daleka kulki rozlatują się na boki, więc podejdź bliżej.
- Gdy miś padnie, szturmak traci. Po 30 sekundach na kratce leży nowy.

#### Polewaczka

- **Czerwona polewaczka** leży na podłodze nad złotym kółkiem.
- Klawisz 4 = polewaczka. Trzymaj lewy przycisk myszy, a polewaczka bardzo szybko pryska **czerwonymi** kulkami – najwyżej 17 w jednej serii. Potem puść przycisk i kliknij jeszcze raz.
- W czasie serii polewaczka podbija celownik łukiem: najpierw w górę, potem w lewo – prowadź myszkę w dół i w prawo.
- 10 trafień = cały miś.
- Najlepiej działa z bliska. Z daleka dużo kulek leci obok.

#### Bazia

- **Niebieska bazia** (gruba rura) leży na podłodze nad złotym kółkiem.
- Klawisz 5 = bazia. Jedno kliknięcie = jedna **wielka** niebieska kula. Następny strzał dopiero po 3 sekundach (niebieski pasek).
- Kula leci wolno – przeciwnik może przed nią uskoczyć!
- Trafienie prosto w misia: od razu wraca na start.
- Gdy kula w coś uderzy, pęka na 8 odłamków. Każdy odłamek, który trafi misia, zabiera 55 HP. Celuj więc pod nogi albo w ścianę obok przeciwnika.
- Twoje odłamki nie bolą Ciebie ani Twojej drużyny.

#### Snajpa

- **Szaro-brązowa snajpa** w łaty leży na podłodze nad złotym kółkiem.
- Klawisz 6 = snajpa. Gdy ją trzymasz, na środku ekranu **nie ma** krzyżyka – strzał „na oko” łatwo chybia.
- Kliknij **prawy** przycisk myszy: patrzysz przez lunetę. Kliknij go jeszcze raz: wracasz do zwykłego widoku. W lunecie wszystko jest bliżej, a celownik przesuwa się wolno. Uwaga: lufa od razu zaczyna sama uciekać na boki! Poprawiaj myszką, ustaw krzyż na przeciwniku i kliknij lewy przycisk.
- Celny strzał – przeciwnik od razu wraca na start!
- Po strzale z lunety widzisz jeszcze przez pół sekundy, gdzie trafiła kulka.
- Po każdym strzale snajpa sama się przeładowuje (1,5 sekundy). Wtedy luneta znika, a potem sama wraca.

#### Naboje

- Psikacz strzela bez końca.
- Inne bronie mają naboje (liczba w nawiasie na dole ekranu):
    - pompka: 6 strzałów
    - szturmak: 5 magazynków (45 kulek)
    - polewaczka: 100 kulek (prawie 6 serii)
    - bazia: 6 kul
    - snajpa: 6 kul
- Gdy naboje się skończą, broń znika i znowu masz psikacz.
- Wejdź na taką samą broń leżącą na podłodze, a dostaniesz więcej nabojów (najwyżej dwa razy tyle, co na początku).
- Gdy miś padnie, jego bronie z nabojami zostają na ziemi (nad białym kółkiem) przez 30 sekund. Przejdź przez nie, a weźmiesz broń albo dołożysz sobie nabojów.

#### Beczułki z miodkiem

- Mała drewniana beczułka z miodkiem stoi na ziemi. Znajdziesz ją na wszystkich mapach z gry.
- Przejdź przez nią, a dostaniesz 60 HP (najwyżej do 100).
- Gdy masz pełne zdrowie, beczułka zostaje na miejscu.
- Po 30 sekundach w tym samym miejscu stoi nowa.
- Uwaga: boty też chodzą po broń i po beczułki!

### Zasady gry

#### Tryb „Zdobądź flagę”

- Drużyny: misie **brunatne** i misie **polarne**.
- Widzisz okienko „Wybierz drużynę”? Kliknij drużynę albo naciśnij 1 (Brunatne), 2 (Polarne) lub 3 (Losowo). Szara drużyna ma już dość misiów. Drużynę zmienisz potem w menu (klawisz Esc). Nie ma okienka? To znaczy, że drużyny dobiera serwer.
- Drużyny są zawsze równe albo prawie równe. Gdy ktoś wyjdzie z gry albo jedna drużyna jest za silna, serwer może przenieść Cię do drugiej drużyny – zobaczysz napis.
- Każda drużyna ma flagę w swojej bazie.
- Dobiegnij do flagi przeciwników – podniesiesz ją sam(a).
- Zanieś ją do **swojej** bazy. Punkt liczy się tylko wtedy, gdy Twoja flaga też stoi w bazie.
- Wygrywa drużyna, która pierwsza zdobędzie 3 punkty.
- Trafiony miś traci zdrowie. 15 trafień = miś wraca na start po 6 sekundach (pasek na środku ekranu pokazuje, ile jeszcze). Kto niesie flagę i oberwie, ten ją upuszcza. Upuszczona flaga po 20 sekundach sama wraca do bazy.
- Swoich nie da się zranić.

#### Tryb „Walka drużynowa”

- Misie **brunatne** kontra misie **polarne**, ale bez flag.
- Trafiaj misie z drugiej drużyny. Każdy zestrzelony miś to punkt dla **całej** Twojej drużyny.
- Wygrywa drużyna, która pierwsza zdobędzie 30 punktów (wynik widać u góry ekranu).
- Trafiony miś wraca po 6 sekundach. Swoich nie da się zranić.
- Drużyny wybiera się tak samo jak w trybie z flagami.

#### Tryb „Podkładanie bomby”

- Na mapie stoją dwa **ule**: A i B. Na ekranie widać, w którą stronę do nich iść i jak są daleko.
- Jedna drużyna **podkłada bombę**, druga **broni uli**. W następnej rundzie zamieniacie się.
- Masz bombę? Podejdź do ula A albo B i **trzymaj klawisz E** przez 3 sekundy. Nie odchodź i nie puszczaj!
- Podłożona bomba tyka i wybucha, zwykle po 30 sekundach (można to zmienić na serwerze). Drużyna, która ją podłożyła, musi jej teraz pilnować.
- Po wybuchu miód chlapie na ekran. Im bliżej ula stoisz, tym więcej go będzie. Nikogo to nie rani, a przed następną rundą miód znika.
- Bronisz uli? Podejdź do podłożonej bomby i **trzymaj klawisz E** przez 6 sekund, a ją rozbroisz.
- Kto trzyma E, ten nie strzela. Poproś kolegę o osłonę!
- Miś z bombą padł? Bomba leży na ziemi. Podniesie ją każdy z jego drużyny, kto na nią wejdzie.
- Na początku rundy jest odliczanie: 5, 4, 3, 2, 1, start!
- Kto padnie, **nie wraca** do końca rundy. Oglądasz wtedy kolegę z drużyny. Kliknij myszką, a zobaczysz następnego.
- Padli wszyscy ludzie? Boty grają jeszcze 20 sekund i też odpadają. Wygrywa drużyna, która miała w rundzie więcej fragów. Gdy bomba leży już przy ulu, gra czeka, co z nią będzie.
- Drużyna, która pierwsza wygra 5 rund, wygrywa mecz.

#### Koniec rundy i głosowanie

- W trybie „Każdy na każdego” wygrywa miś, który pierwszy zestrzeli 15 misiów (u góry ekranu widać, kto prowadzi).
- Po każdej rundzie gracze głosują (w „Podkładaniu bomby” dopiero po całym meczu):
    1. najpierw na **tryb gry**,
    2. potem na **następną mapę** – pierwsza opcja to „Nie zmieniaj” (gramy dalej na tej samej mapie), pod nią 5 losowych innych map, na których da się grać w wybranym trybie.
- Głosujesz klawiszami od 1 do 6. Twój wybór świeci na żółto. Możesz zmienić zdanie, dopóki głosowanie trwa.
- Każde głosowanie trwa najwyżej 10 sekund (krócej, gdy wszyscy już zagłosowali). Wygrywa to, co ma najwięcej głosów. Przy remisie gra losuje. Gdy nikt nie zagłosuje na mapę, mapa zostaje. Boty nie głosują.

#### Mapy z piętrem

- Na niektórych mapach (np. „Miodowy Most”) jest **piętro**. Wchodzisz na nie po betonowych schodach.
- Z piętra widać cały parter – strzelaj w dół! Z parteru możesz strzelać w górę, ale podłoga piętra zatrzymuje kulki.
- Z krawędzi piętra i przez dziury można zeskoczyć na dół.
- Pod piętrem też da się chodzić – uważaj, kto stoi nad Tobą.
- Na mapach „Miodowa Wieża” i „Podniesienie” jest jeszcze **piętro 2** – wejdziesz na nie po schodach z piętra 1.
- Własne mapy z piętrami zrobisz w Edytorze map: zakładki „Piętro 1” i „Piętro 2” (albo klawisz P). Schody na górę maluj piętro niżej narzędziem „Wysokość”: 1, 2, 3, 4, 5, 6 – poziom 6 to wysokość następnego piętra.
- Na niektórych mapach da się wejść po schodach na **dach**. Niski murek na jego brzegu nie pozwala spaść przez przypadek, ale możesz strzelać nad nim w dół albo na niego wskoczyć i stamtąd zeskoczyć na ziemię.

### Gra nie znajduje serwera?

Sprawdź po kolei:

1. Czy okno serwera jest włączone na drugim komputerze?
2. Czy oba komputery są w **tej samej** sieci Wi-Fi? (Nie w sieci „dla gości” i nie na telefonie jako hotspot z izolacją).
3. Czy wszędzie jest ta sama wersja gry?
4. Zapora Windows: na komputerze z serwerem otwórz Ustawienia → Sieć i Internet → Wi-Fi (albo Ethernet) → kliknij swoją sieć → wybierz **„Sieć prywatna”**. W sieci „publicznej” Windows blokuje grę. Albo zainstaluj grę jeszcze raz (dla wszystkich użytkowników) i zaznacz też pole „Zezwalaj na grę w sieciach publicznych”. Wtedy typ sieci nie ma znaczenia.
5. Czy w pliku `serwer.cfg` jest `rozglaszaj "tak"`? Z `nie` gra sama serwera nie znajdzie.
6. Ostatnia deska ratunku: podaj adres serwera ręcznie.
    - Na karcie „wybierz serwer” kliknij zakładkę „Internet”. (Jesteś już w grze? Esc → „Zmień serwer”).
    - W pole IP wpisz adres z okna serwera, na przykład `192.168.1.15` (można też wpisać nazwę komputera z serwerem).
    - W polu Port ma być port z okna serwera, zwykle `27960`.
    - Kliknij „Sprawdź”, potem „Dodaj” i wybierz serwer z listy.

Grasz na serwerze VPS? Zajrzyj do części [Coś nie działa na VPS](#coś-nie-działa-na-vps).

### Własne mapy

1. Menu Start → Miśki LL → **„Edytor map”**. Edytor otworzy się w przeglądarce internetowej.
2. Narysuj mapę (ściany, drzewka, podłogi z trawy albo betonu, schody, bazy, flagi, starty, bronie, beczułki i ule). Zaznacz **„Tryby gry”**, do których jest Twoja mapa: jeden, kilka albo wszystkie. Bez tego nie da się na niej zagrać. Budynek przykryjesz narzędziem **„Dach nad budynkiem”** (klawisz D): zaznacz go myszą razem ze ścianami, a otwór nad schodami zrobi się sam. Chcesz mapę z podziemiami? Pomaluj podłogę piętra 1 trawą: to będzie poziom ziemi, a parter pod nim stanie się podziemiami. Flagi są potrzebne tylko do trybu „Przechwytywanie flagi”, a ule A i B tylko do trybu „Podkładanie bomby”.
3. Kliknij **„Zapisz mapę”** i zapisz plik w folderze „Moje mapy” (Menu Start → Miśki LL → „Moje mapy”).
4. W oknie serwera wybierz tryb, potem swoją mapę z listy i kliknij [Restart]. Twoje mapy mają na liście dopisek „(moja)”.

Gdy zamkniesz edytor bez zapisu, przeglądarka zapyta, czy na pewno. A gdy mimo to go zamkniesz, przy następnym otwarciu edytor zapyta, czy przywrócić niezapisaną mapę.

Mapa jest potrzebna **tylko** na komputerze z serwerem. Gracze dostaną ją automatycznie. Gra pobiera mapę tylko za pierwszym razem (na dole ekranu widać wtedy zielony pasek „Trwa pobieranie nowej mapy…”), a potem pamięta ją w folderze `%APPDATA%\MiskiLL\mapy_pobrane`. Gdy poprawisz mapę w edytorze, gracze sami pobiorą nową wersję.

**Mapa od kolegi?** Gdy zagrasz na cudzym serwerze na nowej mapie, gra zapisze ją też w „Moich mapach”, w folderze „pobrane”. Wtedy możesz postawić z nią **własny** serwer: w oknie serwera wybierz mapę z dopiskiem „(pobrana)” i kliknij [Restart].

### Inne problemy

- Gra się zacina: włącz mniej botów albo zamknij inne programy.
- Myszka „ucieka” z okna: kliknij w okno gry.
- Chcę wyjść: Esc → „Wyjdź z gry”.
- Nie słychać strzałów: sprawdź głośność w Windows (ikona głośnika przy zegarze) i czy głośniki/słuchawki są włączone.
- Ustawienia gry są w pliku `%APPDATA%\MiskiLL\ustawienia.json` (usuń ten plik, a gra zapyta o imię jak za pierwszym razem). Gra zapisuje w nim też hasła do serwerów, więc nikomu go nie wysyłaj.

## Część 2. Własny serwer w internecie (VPS)

Ta część prowadzi od pobrania plików z GitHuba do wspólnej gry przez internet. Nie musisz znać Linuksa ani SSH.

**VPS** to wynajęty komputer, który działa cały czas i ma własny adres w internecie. Wgrasz na niego sam serwer gry. Samą grę każdy
gracz instaluje u siebie, na zwykłym komputerze.

### Zanim zaczniesz

Potrzebujesz:

- **VPS z systemem Ubuntu Server 24.04** i własnym adresem IPv4. Serwer sprawdzono na VPS z 2 rdzeniami i 2 GB pamięci.
- **Danych od dostawcy VPS**: adresu IP, nazwy użytkownika (zwykle `root` albo `ubuntu`) oraz hasła albo klucza SSH.
- **Komputera z Windows 10 lub 11.** Na Macu i Linuksie polecenia są takie same, tylko zamiast PowerShella otwórz Terminal.
- **Gry Miśki LL**, najlepiej w tej samej wersji co serwer. Jeśli wersje do siebie nie pasują, gra to powie i poda, skąd pobrać nową.

W poleceniach są przykłady. Zawsze zamieniaj je na swoje dane:

| W instrukcji | Wpisz zamiast tego |
|---|---|
| `203.0.113.10` | adres IP Twojego VPS |
| `WPISZ-TU-SWOJE-HASLO` | wymyślone przez Ciebie hasło do gry |
| `root` | nazwę użytkownika od dostawcy |
| `0.4.0.0` | wersję z nazwy pobranego pliku |

**Jak wpisywać polecenia:** skopiuj jedną linię, wklej ją (Ctrl+V albo prawy przycisk myszy), popraw dane i naciśnij Enter. Poczekaj,
aż polecenie się skończy, i dopiero wtedy wklej następne.

### Krok 1. Pobierz serwer z GitHuba

1. Otwórz stronę <https://github.com/StaryDooh/MiskiLL/releases/latest>.
2. W części **Assets** kliknij plik **`MiskiLL-Serwer-Internetowy-Linux-0.5.5.0.zip`** (numer może być nowszy).
3. Zostaw plik w folderze **Pobrane**. **Nie rozpakowuj go.**

Nie pobieraj „Source code” ani zielonego przycisku „Code”. To pliki dla programistów i ta część instrukcji z nimi nie zadziała.

### Krok 2. Wyślij plik na VPS

1. Na swoim komputerze naciśnij klawisz Windows, wpisz `powershell` i naciśnij Enter.
2. Przejdź do folderu Pobrane:

   ```
   cd $env:USERPROFILE\Downloads
   ```

   Na Macu i Linuksie: `cd ~/Downloads` (na Linuksie po polsku zwykle `cd ~/Pobrane`).
3. Wyślij plik. **Dwukropek na końcu jest ważny:**

   ```
   scp MiskiLL-Serwer-Internetowy-Linux-0.5.5.0.zip root@203.0.113.10:
   ```

4. Za pierwszym razem pojawi się pytanie „Are you sure you want to continue connecting?”. Wpisz `yes` i naciśnij Enter.
5. Jeśli pojawi się pytanie o hasło (`password`), wpisz hasło do VPS i naciśnij Enter. **Podczas pisania nic nie widać, nawet
   gwiazdek.** Tak ma być.

✅ Udało się, gdy przy nazwie pliku widać `100%`.

### Krok 3. Zaloguj się na VPS

W tym samym oknie wpisz:

```
ssh root@203.0.113.10
```

✅ Udało się, gdy początek linii zmienił się na podobny do `root@nazwa:~#`. **Od teraz polecenia wykonuje VPS, a nie Twój komputer.**

Niektórzy dostawcy każą przy pierwszym logowaniu ustawić nowe hasło. Wpisz wtedy stare hasło, a potem dwa razy nowe.

### Krok 4. Zainstaluj serwer

Wklej te trzy linie, po jednej:

```
python3 -m zipfile -e MiskiLL-Serwer-Internetowy-Linux-0.5.5.0.zip .
```

```
cd miski-ll-serwer
```

```
sudo sh instaluj.sh
```

W pierwszej linii **spacja i kropka na końcu są ważne**. Jeśli `sudo` zapyta o hasło, wpisz hasło do VPS.

Instalator zapyta: **„Pokazywać ten serwer na liście? [T/n]”**. Chodzi o listę, którą każdy gracz widzi w zakładce „Internet”.

- **Enter** = tak. Zgadzasz się wtedy, że adres IP i port serwera trafiają do usługi Cloudflare i widzi je każdy. Do gry i tak wejdą tylko ci, którzy znają hasło,
  jeśli je ustawisz.
- **n** i Enter = nie. Gracze muszą wtedy sami wpisać adres.

Zmienisz to później ustawieniem `lista_internet` (`"tak"` albo `"nie"`) w pliku `serwer.cfg`.

✅ Udało się, gdy widzisz „Serwer Miśki LL działa i będzie startował razem z komputerem”.

Serwer jest teraz **zamknięty**: z internetu nikt jeszcze nie wejdzie. Najpierw ustawisz hasło do gry.

### Krok 5. Ustaw hasło do gry i otwórz serwer

Wymyśl hasło dla graczy, najwyżej 40 znaków. Nie używaj hasła, które masz gdzieś indziej, bo gra zapisuje je na komputerach graczy.

1. Otwórz plik ustawień:

   ```
   sudo nano /var/lib/miski-ll/serwer.cfg
   ```

   W tym programie myszka nie działa. Poruszasz się strzałkami.
2. Zjedź strzałką w dół do linii `adres "127.0.0.1"`. Naciśnij **Ctrl+K** (linia zniknie), wpisz to, co niżej, i naciśnij Enter:

   ```
   adres ""
   ```

3. Kilka linii niżej jest `haslo ""`. Ustaw się na niej, naciśnij **Ctrl+K**, wpisz to ze swoim hasłem w cudzysłowie i naciśnij Enter:

   ```
   haslo "WPISZ-TU-SWOJE-HASLO"
   ```

4. Nadaj serwerowi nazwę, po której gracze poznają go na liście (najwyżej 24 znaki). Znajdź linię `nazwa "..."`. W nowym pliku jest na początku,
   a po aktualizacji ze starszej wersji na samym końcu. Serwer wpisał w niej losowe litery. Zmień je na swoją nazwę:

   ```
   nazwa "Miodowa Dolina"
   ```

5. Zapisz: **Ctrl+O**, potem Enter. Wyjdź: **Ctrl+X**.
6. Uruchom serwer ponownie, żeby wczytał zmiany:

   ```
   sudo systemctl restart miski-ll
   ```

7. Sprawdź wynik:

   ```
   sudo ss -ulpn | grep 27960
   ```

✅ Udało się, gdy w linii jest `0.0.0.0:27960`. Jeśli widzisz `127.0.0.1:27960`, serwer jest nadal zamknięty. Popraw wtedy linię `adres`.

### Krok 6. Otwórz port w zaporze

Zapora może być w dwóch miejscach. Sprawdź oba.

**Na VPS.** Wpisz:

```
sudo ufw status
```

- `Status: inactive` albo `command not found`: ta zapora nie działa, więc nic tu nie rób.
- `Status: active`: otwórz port gry:

  ```
  sudo ufw allow 27960/udp
  ```

**W panelu dostawcy**, na jego stronie internetowej. Jeśli jest tam zapora („Firewall”, „Zapora”), dodaj regułę: ruch przychodzący,
protokół **UDP** (nie TCP), port **27960**.

To koniec pracy na VPS. Wpisz `exit` i naciśnij Enter. Serwer działa dalej, także po wyłączeniu Twojego komputera.

### Krok 7. Wejdź do gry

1. Uruchom Miśki LL i kliknij zakładkę **Internet**.
2. Wpisz **IP** swojego VPS i **Hasło** do gry. **Port** zostaw `27960`.
3. Kliknij czerwony przycisk **Sprawdź**. Gdy zmieni się w zielony **Dodaj**, kliknij go.
4. Serwer jest teraz na liście z dopiskiem „(hasło)”. Kliknij go, żeby wejść do gry.

Jeśli serwer jest na wspólnej liście, w ciągu kilku minut pojawi się w tej zakładce sam. Wystarczy go wtedy kliknąć i podać hasło.

Tak jest w grze od wersji 0.3.0.18.

Gra zapamięta adres i hasło. Możesz też zrobić [skrót, który od razu łączy z serwerem](#skrót-który-od-razu-łączy-z-serwerem). Znajomym wyślij adres, port, hasło do gry i link do gry w tej samej wersji. **Nigdy nie wysyłaj im hasła
do VPS.**

Naraz może grać 16 osób, w tym najwyżej 4 z jednego domu (z jednego adresu IP). Ten limit nie dotyczy [graczy VIP](#gracze-vip-wejście-na-pełny-serwer),
którzy wejdą także na pełny serwer.


### Zarządzaj serwerem z domu

Nie musisz za każdym razem logować się na VPS. Okno serwera na Twoim komputerze może zmieniać ustawienia serwera na VPS, uruchamiać go
ponownie, wgrywać i kasować mapy oraz wyrzucać i blokować graczy. Najpierw raz włącz to na VPS:

1. Zaloguj się (krok 3) i otwórz plik ustawień jak w kroku 5. Pod koniec pliku są linie `admin_login ""` i `admin_haslo ""`.
   Wpisz w nich swój login i hasło administratora:

   ```
   admin_login "WPISZ-SWOJ-LOGIN"
   ```

   Login wymyślasz sam (do 40 znaków), nie musi to być „administrator”. Możesz go później zmienić w tym samym miejscu.

   ```
   admin_haslo "WPISZ-INNE-DLUGIE-HASLO"
   ```

   Hasło musi mieć od 12 do 40 znaków. **Wymyśl inne niż hasło do gry i nie dawaj go graczom.** Kto je zna, rządzi serwerem.
2. Zapisz plik i uruchom serwer ponownie: `sudo systemctl restart miski-ll`.
3. Otwórz port 27960 także dla **TCP**: na VPS (gdy zapora działa) poleceniem `sudo ufw allow 27960/tcp`, a w panelu dostawcy taką
   samą regułą jak w kroku 6, tylko z protokołem TCP. Gra dalej używa UDP.

Potem już zawsze z domu:

1. Menu Start → Miśki LL → „Serwer gry”. Na dole okna kliknij **„Serwer w internecie…”**.
2. Wpisz adres IP swojego VPS, port, login i hasło administratora. Kliknij **„Połącz”**.
3. Gdy zaznaczone jest **„Zapamiętaj hasło”**, następnym razem wystarczy samo „Połącz”. Hasło jest zapisane tylko na Twoim komputerze. Windows
   je szyfruje, więc nie odczyta go inne konto ani inny komputer (na Linuksie jest zwykłym tekstem w pliku, który czyta tylko Twoje konto).
   Z tego samego konta Windows korzysta ktoś jeszcze, np. dzieci? Odznacz to pole, a zapisane hasło od razu zniknie.

| Co chcesz zrobić | Jak |
|---|---|
| Zmienić ustawienia | Wyklikaj je w konfiguratorze albo popraw tekst w edytorze. Potem „Wgraj ustawienia na serwer” i „Restart serwera” |
| Wgrać swój plik `serwer.cfg` | „Wczytaj z pliku…”, „Wgraj ustawienia na serwer”, „Restart serwera” |
| Uruchomić serwer ponownie | „Restart serwera”. Gracze widzą ostrzeżenie, a po 5 sekundach ich gry łączą się same |
| Zobaczyć, kto gra | Zakładka „Gracze”. Lista odświeża się sama co 10 sekund |
| Uciszyć gracza, który brzydko pisze | „Gracze” → „Wycisz”. Gra dalej, ale nikt nie widzi jego wiadomości. „Odcisz” to cofa |
| Zablokować kogoś, kto już wyszedł | „Gracze” → „Niedawno wyszli” → „Zablokuj…”. Lista sięga 7 dni wstecz |
| Wyłączyć wiadomości wszystkim | W polu „Komenda” wpisz `czat nie`. Działa od razu. `czat tak` włącza je z powrotem |
| Wyrzucić gracza | „Gracze” → „Wyrzuć”. Gracz może wrócić |
| Zablokować gracza | „Gracze” → „Zablokuj…” i wybierz: nick, adres IP albo jedno i drugie. Przy adresie IP wybierz też czas i ewentualnie całą grupę adresów |
| Zdjąć blokadę | „Blokady” → „Odblokuj”. Na dole tej zakładki można też dopisać nick, adres IP albo grupę adresów (`203.0.113.*`). Blokady na czas znikają same |
| Zmienić mapę od razu, bez restartu | W polu „Komenda” na dole okna wpisz np. `map domki tdm` |
| Dodać mapy | Zakładka „Mapy” → „Wgraj mapy…” (można zaznaczyć kilka plików). Nowe mapy są w następnym głosowaniu |
| Skasować mapę | „Usuń” przy mapie. Mapy z gry można potem przywrócić, a wgranych już nie |

**Blokada adresu IP** obejmuje wszystkich, którzy grają z tego samego domu. Przy graczu z Twojego domu jest napis „Twój adres”: jeśli
zablokujesz ten adres, sam też nie wejdziesz do gry (zarządzać serwerem możesz dalej).

**Komendy.** Pole „Komenda” na dole okna przyjmuje komendy opisane w rozdziale [Konsola i komendy administratora](#konsola-i-komendy-administratora).

**Edytor i konfigurator.** U góry jest plik `serwer.cfg` do ręcznej edycji, a pod nim konfigurator z tymi samymi ustawieniami: listami, polami
wyboru, suwakami i polami do wpisywania. Używaj tego, co wolisz. Zmiana w jednym od razu pojawia się w drugim, a zmieniona linia pliku robi się
żółta. Pomyłkę w pliku okno pokaże na czerwono. Szary pasek między edytorem i konfiguratorem można przeciągnąć myszą.

Plik możesz przygotować też bez połączenia: „Nowy plik” albo „Wczytaj z pliku…”, a na koniec „Zapisz do pliku…”. Gdy potem klikniesz „Połącz”, okno
zapyta, czy zostawić Twoje ustawienia. Bez połączenia na listach są mapy z Twojego komputera, a po połączeniu mapy z serwera.

Portu, adresu oraz loginu i hasła administratora nie da się zmienić z domu, żeby przez pomyłkę nie odciąć sobie dostępu. Zmieniasz je
tylko na VPS. Hasło do gry (`haslo`) jest częścią ustawień: gdy wgrasz plik z pustym hasłem, okno ostrzeże, że serwer będzie bez hasła.

Żeby to wyłączyć, ustaw na VPS z powrotem `admin_login ""` i `admin_haslo ""` i uruchom serwer ponownie.

#### Gracze VIP: wejście na pełny serwer

Ty i Twoi znajomi możecie wejść do gry nawet wtedy, gdy wszystkie miejsca zajęli obcy. Ustaw na serwerze hasło VIP:

1. W oknie „Serwer w internecie” znajdź w konfiguratorze pole **„Hasło VIP”** (część „Gracze”) i wpisz hasło od 8 do 40 znaków, inne niż hasło do gry.
   W pliku `serwer.cfg` to ta linia:

   ```
   haslo_vip "WPISZ-TU-SWOJE-HASLO-VIP"
   ```

2. Kliknij „Wgraj ustawienia na serwer”, a potem „Restart serwera”.
3. Podaj to hasło tylko znajomym.

Jak to działa:

- Na pełnym serwerze gra pokazuje **„Serwer zapchany”** i pole na hasło VIP. Po dobrym haśle wchodzisz od razu, a z gry wylatuje losowy gracz bez VIP.
  Gdy wchodzi pięciu VIP-ów, miejsce traci pięciu graczy.
- VIP nie zajmie miejsca innego VIP-a. Gdy grają sami VIP-y, następny musi poczekać.
- Jesteś już w grze? Naciśnij **Esc** i kliknij **„Mam hasło VIP”**, żeby nikt nie zajął Twojego miejsca.
- Hasło VIP wpisujesz raz. Gra je zapamiętuje i następnym razem od razu jesteś VIP-em. Gdy administrator je zmieni, gra poprosi o nowe.
- VIP ma po nazwie dopisek, np. **Stanisław[VIP]** (od wersji 0.5.4.1). Daje go serwer, a nie gracz: z wpisanej nazwy słowo „VIP” znika.
- VIP-a nie dotyczy `limit_z_adresu`, więc z jednego domu może wejść więcej niż 4 VIP-ów.
- Bez hasła VIP można kliknąć **„Poczekaj na wolne miejsce”**. Gra wejdzie sama, gdy ktoś wyjdzie.
- VIP-ów widać w zakładce „Gracze” i w komendzie `status`. VIP nie ma żadnej władzy nad serwerem. Wyrzucić go możesz tak jak każdego.
- Ktoś rozdał hasło obcym? Zmień `haslo_vip` i uruchom serwer ponownie.

Gra i serwer muszą mieć wersję co najmniej 0.5.4.0. Starsza gra nie zapyta o hasło VIP, tylko poczeka na wolne miejsce.

### Konsola i komendy administratora

Komendy nazywają się tak jak w innych strzelankach. Najwygodniej wpisywać je w samej grze, bez wychodzenia z niej.

**Co musi być gotowe:** serwer bez okna (np. na VPS) w wersji co najmniej 0.3.0.25, z ustawionym `admin_login` i `admin_haslo` oraz otwartym portem TCP. Opisuje
to rozdział [Zarządzaj serwerem z domu](#zarządzaj-serwerem-z-domu), punkty 1–3 na początku. Z serwerem uruchomionym w oknie („Serwer gry”) konsola nie działa:
tam gracza klikasz na liście w oknie serwera.

#### Konsola w grze krok po kroku

1. Wejdź do gry na swoim serwerze.
2. Naciśnij klawisz **`~`** (pod Esc, na lewo od 1; bez Shift). Na górze ekranu otworzy się konsola.
3. Wpisz login administratora i naciśnij Enter. Potem wpisz hasło administratora i znów naciśnij Enter. Zamiast hasła widać gwiazdki.
4. Gdy pojawi się „Zalogowano”, wpisz komendę, np. `status`, i naciśnij Enter. Odpowiedź serwera pojawi się w konsoli.
5. Klawisz `~` albo Esc zamyka konsolę i wracasz do gry.

Gdy konsola jest otwarta, Twój miś stoi w miejscu i można go trafić.

**Logujesz się raz.** Gra pamięta login i hasło tylko do jej zamknięcia, zmiany serwera albo komendy `logout`. Sama nie zapisuje ich na dysku, więc ktoś, kto później
włączy grę na tym komputerze, nie będzie administratorem. Dajesz komuś komputer bez zamykania gry? Wpisz `logout`.

#### Zaufany komputer: konsola loguje się sama

1. Zaloguj się w konsoli tak jak wyżej.
2. Wpisz `remember` i naciśnij Enter.

Od tej pory na tym komputerze wystarczy nacisnąć `~`: konsola zaloguje się sama, także po ponownym włączeniu gry. Login i hasło są w pliku
`%APPDATA%\MiskiLL\konsola_administratora.json`, osobno dla każdego serwera. Windows szyfruje hasło, więc skopiowany plik nie zadziała na innym koncie ani
komputerze (na Linuksie hasło jest zwykłym tekstem w pliku, który czyta tylko Twoje konto).

**Uwaga:** administratorem będzie każdy, kto włączy grę na tym samym koncie Windows, np. dzieci. Na wspólnym koncie nie używaj `remember`.

**Żeby to cofnąć,** wpisz `logout`. Zapisane dane tego serwera od razu znikną.

**Zmiana loginu albo hasła:** zmień `admin_login` lub `admin_haslo` w `serwer.cfg` na serwerze i uruchom serwer ponownie poleceniem
`sudo systemctl restart miski-ll`. Konsola powie, że stare dane nie pasują, zapyta o nowe i sama je zapamięta.

**Złe hasło:** serwer każe wtedy poczekać, zanim przyjmie następne. Chroni to przed zgadywaniem hasła. Ile trzeba czekać, pokaże konsola:

| Które złe hasło z rzędu | Przerwa |
|---|---|
| 1. i 2. | 30 sekund |
| 3., 4. i 5. | 5 minut |
| 6. i każde następne | doba |

Przerwa dotyczy tylko Twojego adresu IP, więc nikt obcy nie zablokuje Cię swoimi pomyłkami. Poprawne logowanie zeruje licznik. Grać możesz dalej. Nie chcesz czekać? Zaloguj
się na VPS i uruchom serwer ponownie: `sudo systemctl restart miski-ll`.

| Klawisz w konsoli | Co robi |
|---|---|
| `~` albo Esc | zamyka konsolę |
| Enter | wysyła komendę |
| Strzałka w górę, w dół | poprzednie i następne komendy |
| Strzałka w lewo, w prawo, Home, End | przesuwa kursor w linii |
| Page Up, Page Down, kółko myszy | przewija tekst |
| Ctrl+V | wkleja tekst (także hasło) |

#### Przykład: ktoś przeszkadza w grze

1. Wpisz `status`. Zobaczysz listę graczy, a przed każdym nickiem jego numer:

   ```
     4. Miś  (203.0.113.25)  fragi 7, zgony 3
     5. Psotnik  (203.0.113.77)  fragi 0, zgony 9
   ```

2. `kick 5` wyrzuca gracza nr 5. Może od razu wrócić, więc to upomnienie.
3. Wraca i dalej przeszkadza? `ban 6` blokuje jego nick. Sprawdź najpierw numer komendą `status`, bo po powrocie gracz ma nowy.
4. Wchodzi pod innym nickiem? `banip 7 1d` blokuje jego adres IP na dzień, a `banip 7` na stałe.
5. Wraca z podobnym adresem? `banip 8/24 7d` blokuje na 7 dni całą grupę 256 adresów.
6. Uciekł, zanim zdążysz go zablokować? `last` pokazuje, kto niedawno wyszedł, razem z adresem IP. Potem wpisz np. `banip 203.0.113.77 1d`.
7. Tylko brzydko pisze? `mute 5` go wycisza.
8. Pomyłka? `banlist` pokazuje blokady, a `unban Psotnik` albo `unban 203.0.113.77` je zdejmuje.

#### Wykaz wszystkich komend

W nawiasach ostrych `< >` jest to, co musisz wpisać, a w kwadratowych `[ ]` to, co możesz pominąć. Samych nawiasów nie wpisuj. Wielkość liter w nazwie
komendy nie ma znaczenia.

**Gracze i blokady**

| Komenda | Co robi | Przykład |
|---|---|---|
| `status` | pokazuje wersję, mapę, tryb i listę graczy z numerami i adresami IP | `status` |
| `kick <nr albo nick>` | wyrzuca gracza; może od razu wrócić | `kick 5` |
| `ban <nr albo nick>` | wyrzuca gracza i na stałe blokuje jego nick, także podobne nicki | `ban Psotnik` |
| `banip <nr albo adres IP>` | wyrzuca gracza i na stałe blokuje jego adres IP, czyli wszystkich z tego samego domu | `banip 5` |
| `banip <nr albo adres IP> <czas>` | to samo, ale na czas: `30m` to 30 minut, `2h` to 2 godziny, `7d` to 7 dni | `banip 5 2h` |
| `banip <nr>/24 [czas]` | blokuje grupę 256 adresów podobnych do adresu tego gracza | `banip 5/24 7d` |
| `unban <nick albo adres IP>` | zdejmuje blokadę | `unban Psotnik` |
| `banlist` | pokazuje zablokowane nicki i adresy IP oraz wyciszonych graczy | `banlist` |
| `last` | pokazuje graczy, którzy niedawno wyszli (do 7 dni wstecz), z adresami IP | `last` |
| `mute <nr albo nick> [czas]` | wycisza gracza: gra dalej, ale nikt nie widzi jego wiadomości | `mute 5` albo `mute 5 2h` |
| `unmute <nr albo nick>` | pozwala mu znowu pisać | `unmute Psotnik` |
| `listid` | pokazuje tylko zablokowane nicki | `listid` |
| `listip` | pokazuje tylko zablokowane adresy IP | `listip` |

- Nick z samych cyfr wpisz w cudzysłowie: `kick "5"`. Bez cudzysłowu 5 to numer gracza.
- Grupę adresów można też wpisać wprost: `banip 203.0.113.*` albo `banip 203.0.113.0/24`, także z czasem. Uważaj, bo możesz zablokować też innych graczy.
- Na czas blokuje się tylko adres IP. Nick jest blokowany na stałe, do zdjęcia blokady.
- Ponowne `banip` z innym czasem zmienia czas blokady.
- Blokady zostają po restarcie serwera i po aktualizacji.
- Wyciszenie bez czasu trwa do `unmute` albo do zatrzymania serwera. Wyjście z gry i zmiana nazwy go nie zdejmują.
- Gdy wyciszony wyjdzie, a z tego samego domu wejdzie ktoś inny, też będzie wyciszony, bo serwer nie wie, czy to nie ta sama osoba. Cofa to `unmute`.
- Komendy `last`, `mute`, `unmute` i `czat` działają od wersji serwera 0.5.5.0.
- Nie blokuj adresu, z którego sam grasz. Gdyby się to stało, zdejmij blokadę w oknie „Serwer w internecie”.

**Mapa i tryb gry**

| Komenda | Co robi | Przykład |
|---|---|---|
| `maps [tryb]` | pokazuje mapy z numerami; z trybem tylko te, które go mają | `maps bomb` |
| `map <nr albo mapa> [tryb]` | od razu zmienia mapę, a jeśli podasz tryb, także tryb | `map domki tdm` |
| `mode <tryb>` | od razu zmienia tryb gry na tej samej mapie | `mode dm` |

| Tryb | Co to jest |
|---|---|
| `ctf` | przechwytywanie flagi |
| `tdm` | walka drużynowa |
| `dm` | każdy na każdego |
| `bomb` | podkładanie bomby |

- Wystarczy początek nazwy mapy. Gdy pasuje kilka map, konsola je wypisze.
- Zmiana kończy trwającą rundę, a wyniki liczą się od zera.
- `map` i `mode` nie zmieniają `serwer.cfg`. Po rundzie gracze dalej głosują, a po restarcie wraca mapa z ustawień.

**Limity**

| Komenda | Co ogranicza | Przykład |
|---|---|---|
| `limit_wejsc` | wejścia do gry na minutę z jednego adresu IP, na każde miejsce z `limit_z_adresu` (0–20, 0 = bez limitu) | `limit_wejsc 2` |
| `limit_wiadomosci` | wiadomości jednego gracza w 8 sekund (1–20) | `limit_wiadomosci 3` |
| `czat` | czy gracze mogą pisać wiadomości (`tak` albo `nie`) | `czat nie` |
| `limit_graczy` | ilu ludzi może grać naraz (1–32) | `limit_graczy 24` |
| `limit_z_adresu` | ...w tym z jednego adresu IP (1–32) | `limit_z_adresu 20` |

- Sama nazwa, bez dopisku, pokazuje, co jest ustawione.
- Zmiana działa od razu, bez restartu, i zapisuje się w `serwer.cfg`. Te same limity możesz wpisać w pliku ręcznie albo ustawić w konfiguratorze.
- Zapas wejść wystarcza na dwie minuty: przy `limit_wejsc` 1 i czterech osobach z adresu to 8 wejść od razu, a potem 4 na minutę. Powrót po zerwanym
  połączeniu się nie liczy.
- **Cała klasa z jednego adresu IP**, np. 20 osób: `limit_graczy 20` i `limit_z_adresu 20`. Limit wejść sam wtedy urośnie do 40 od razu i 20 na minutę.
- Komendy `limit_…` działają od wersji serwera 0.5.0.4.

**Serwer**

| Komenda | Co robi |
|---|---|
| `restart` | czyta `serwer.cfg` i uruchamia serwer od nowa; gracze widzą ostrzeżenie, a po 5 sekundach ich gry łączą się same |
| `quit` | wyłącza serwer; działa tylko w konsoli na komputerze z serwerem, nie z gry ani z okna „Serwer w internecie” |
| `help` | pokazuje listę komend |

**Tylko w konsoli w grze**

| Komenda | Co robi |
|---|---|
| `clear` | czyści konsolę |
| `remember` | zapamiętuje login i hasło administratora na tym komputerze (tylko na zaufanym) |
| `logout` | zapomina login i hasło administratora, także zapamiętane na tym komputerze |

**Inne nazwy tych samych komend**

| Komenda | Działa też jako |
|---|---|
| `status` | `users`, `players`, `lista`, `gracze` |
| `kick` | `wyrzuc` |
| `ban` | `banid`, `zablokuj` |
| `banip` | `addip`, `zablokujip` |
| `unban` | `removeid`, `odblokuj` |
| `unban` z adresem IP | `unbanip`, `removeip`, `odblokujip` |
| `banlist` | `bans` |
| `listid`, `listip` | `zablokowane`, `zablokowaneip` |
| `last` | `wyszli` |
| `mute`, `unmute` | `gag`, `ungag`, `wycisz`, `odcisz` |
| `maps` | `mapy` |
| `map` | `changelevel`, `mapa` |
| `mode` | `gamemode`, `tryb` |
| `quit` | `exit`, `koniec` |
| `help` | `?`, `pomoc` |
| `clear` | `cls` |

#### Gdy konsola nie działa

| Co widzisz | Co zrobić |
|---|---|
| Klawisz `~` nic nie robi | Zamknij menu (Esc). Konsola otwiera się dopiero po wejściu do gry na serwerze |
| „Nie da się połączyć…” | Serwer działa w oknie, nie ma ustawionych `admin_login` i `admin_haslo` albo port TCP jest zamknięty w zaporze |
| „Zły login albo hasło administratora” | Sprawdź `admin_login` i `admin_haslo` w `serwer.cfg` na serwerze. To nie jest hasło do gry |
| „Po złym haśle trzeba poczekać” | Poczekaj tyle, ile pokazuje napis. W tym czasie serwer nie przyjmie nawet dobrego hasła |
| „Serwer nie zna tego polecenia” | Serwer jest starszy niż 0.3.0.25. Zaktualizuj go |

Te same komendy (oprócz `clear`, `remember` i `logout`) działają w polu „Komenda” okna „Serwer w internecie” oraz na komputerze z serwerem uruchomionym ręcznie z opcją `--konsola`.

### Codzienna obsługa

Najpierw zaloguj się na VPS jak w kroku 3.

| Co chcesz zrobić | Polecenie |
|---|---|
| Sprawdzić, czy serwer działa (szukaj `active (running)`) | `sudo systemctl status miski-ll --no-pager` |
| Uruchomić ponownie, np. po zmianie ustawień | `sudo systemctl restart miski-ll` |
| Zatrzymać | `sudo systemctl stop miski-ll` |
| Włączyć po zatrzymaniu | `sudo systemctl start miski-ll` |
| Zobaczyć ostatnie wpisy dziennika | `sudo journalctl -u miski-ll -n 50 --no-pager` |
| Zmienić hasło, mapę, tryb gry lub liczbę botów | `sudo nano /var/lib/miski-ll/serwer.cfg` |

W pliku `serwer.cfg` każde ustawienie jest opisane po polsku. Zmiany działają po ponownym uruchomieniu serwera. W dzienniku są nazwy
i adresy IP graczy, więc nie publikuj go w całości. Treści wiadomości serwer nie zapisuje.

**Ile miejsca zajmują dzienniki?** Własny dziennik serwera, `/var/lib/miski-ll/serwer.log`, ma razem z poprzednim najwyżej ok. 2 MB. Stare wpisy
znikają same. Kopię wpisów trzyma też dziennik całego systemu (`journalctl`). System sam go ogranicza, ale na małym dysku możesz ustawić
mniejszy limit, na przykład 200 MB. Wystarczy raz wpisać po kolei:

```
echo "SystemMaxUse=200M" | sudo tee -a /etc/systemd/journald.conf
```

```
sudo systemctl restart systemd-journald
```

Ten limit dotyczy wpisów wszystkich programów na VPS. Ile miejsca zajmują teraz, pokazuje `journalctl --disk-usage`.

**Ustawienie `rozglaszaj`** ma na VPS wartość `nie`. Serwer nie ogłasza się wtedy w sieci lokalnej dostawcy, bo i tak nikt tam na niego nie czeka.
Gracze łączą się po adresie. Jeśli instalujesz ten serwer na komputerze w domu, wpisz `rozglaszaj "tak"`, żeby gry znajdowały go same.

**Ustawienie `lista_internet`** decyduje, czy serwer jest na wspólnej liście w grze. Po zmianie na `"nie"` i ponownym uruchomieniu serwer znika z niej
w ciągu 15 minut. Czy zgłoszenie się udało, mówi dziennik: „Serwer jest na liście serwerów w internecie jako…”.

### Aktualizacja do nowszej wersji

1. Pobierz nowy plik i wyślij go na VPS (kroki 1 i 2).
2. Zaloguj się (krok 3) i skasuj rozpakowany folder starej wersji. Ustawień w nim nie ma:

   ```
   rm -rf ~/miski-ll-serwer
   ```

3. Zainstaluj nową wersję tak samo jak w kroku 4. Przy przejściu na wersję 0.5.3.0 lub nowszą instalator raz zapyta, czy pokazywać serwer na wspólnej liście w grze.

Hasło, ustawienia, statystyki i własne mapy zostają. Kroków 5 i 6 nie powtarzasz.

Serwer nie aktualizuje się sam, bo przerwałoby to grę. O nowej wersji powie okno „Serwer w internecie”, obok numeru wersji serwera. Zrób to możliwie szybko:
gry graczy same proponują nową wersję. Zwykle nowsza gra działa też ze starszym serwerem, a gdy nie, ostrzega gracza przed aktualizacją.

### Coś nie działa na VPS

**„No such file or directory” przy `scp`**

Pliku nie ma w folderze Pobrane albo nazywa się inaczej, np. ma na końcu `(1)`. Wpisz `scp MiskiLL-Serwer`, naciśnij **Tab**, a nazwa
dopisze się sama. Potem dopisz spację i resztę polecenia.

**„Permission denied”**

Nazwa użytkownika, hasło albo klucz SSH się nie zgadza. Porównaj je z wiadomością od dostawcy. Jeśli dostawca wymaga klucza, zajrzyj
niżej do części „Klucz SSH”.

**„Connection timed out”**

Adres IP jest błędny albo VPS jest wyłączony. Sprawdź jedno i drugie w panelu dostawcy.

**„REMOTE HOST IDENTIFICATION HAS CHANGED”**

Tak jest po ponownej instalacji systemu na VPS. Jeśli to Ty go instalowałeś, wpisz na swoim komputerze `ssh-keygen -R 203.0.113.10`
i połącz się jeszcze raz. Jeśli nie, zapytaj dostawcę, zanim wpiszesz hasło.

**„sudo: command not found”**

Jeśli logujesz się jako `root`, wpisuj polecenia bez słowa `sudo`.

**„potrzebny jest Python 3.11 lub nowszy”**

Na VPS jest za stary system. Zainstaluj w panelu dostawcy Ubuntu 24.04. **Kasuje to wszystko, co jest na VPS.**

**„serwer nie wystartował”**

Wpisz `sudo journalctl -u miski-ll -n 50 --no-pager`. Przyczyna jest zwykle w ostatnich liniach.

**Gra nie może połączyć się z serwerem**

Sprawdź po kolei:
1. czy serwer działa (tabela „Codzienna obsługa”),
2. czy w wyniku z kroku 5 jest `0.0.0.0:27960`,
3. czy port 27960 jest otwarty dla **UDP** w obu zaporach (krok 6),
4. czy adres w grze jest wpisany bez pomyłki.

Zwykły `ping` tego nie sprawdzi, bo nie pokazuje, czy port gry jest otwarty.

**Okno „Serwer w internecie” nie może się połączyć**

Sprawdź, czy na VPS są ustawione `admin_login` i `admin_haslo` (co najmniej 12 znaków), czy po zmianie serwer był uruchomiony ponownie i czy
port 27960 jest otwarty dla **TCP** w obu zaporach. Po złym haśle trzeba chwilę poczekać; okno pokaże, jak długo.

**Gra pisze „Serwer czeka na hasło”, a okienka nie widać**

Naciśnij Esc, żeby zamknąć menu.

**„Inna wersja gry”**

Gra i serwer mają wersje, które do siebie nie pasują. W nawiasie widać wersję serwera. Gra pisze, kto ma pobrać nową wersję: Ty czy właściciel
serwera. Gdy to Ty, kliknij „Aktualizuj grę”. Przycisk „Otwórz stronę” otwiera <https://github.com/StaryDooh/MiskiLL/releases/latest>.

**Piąta osoba z jednego domu nie może wejść**

Podaj jej hasło VIP (jeśli serwer je ma) albo zwiększ ustawienie `limit_z_adresu`: komendą, np. `limit_z_adresu 6` (działa od razu), albo w pliku `serwer.cfg` i uruchom serwer ponownie.

**„Za dużo wejść do gry z Twojego adresu IP”**

Ktoś z Twojego domu albo szkoły wchodził i wychodził wiele razy z rzędu. Poczekaj tyle sekund, ile pokazuje napis. Gra wejdzie sama. Gdy zdarza się to
w zwykłej grze, właściciel serwera może zwiększyć `limit_wejsc`.

Nadal nie działa? Opisz problem na <https://github.com/StaryDooh/MiskiLL/issues>. Nie podawaj tam haseł ani adresu serwera.

### Klucz SSH (tylko jeśli wymaga go dostawca)

Klucz zastępuje hasło do VPS i składa się z dwóch plików. **Publiczny** podajesz dostawcy, a **prywatny** zostaje tylko u Ciebie.

1. Otwórz PowerShell na swoim komputerze i wpisz:

   ```
   ssh-keygen -t ed25519
   ```

2. Na każde pytanie naciśnij sam Enter. **Wyjątek: na „Overwrite (y/n)?” odpowiedz `n`.** Masz już klucz, a `y` by go skasowało.
3. Pokaż klucz publiczny:

   ```
   type $env:USERPROFILE\.ssh\id_ed25519.pub
   ```

   Na Macu i Linuksie: `cat ~/.ssh/id_ed25519.pub`.
4. Skopiuj całą linię zaczynającą się od `ssh-ed25519` i wklej ją w panelu dostawcy, najlepiej przy zamawianiu VPS.

Potem `scp` i `ssh` same znajdą klucz. Jeśli gdzieś widzisz słowo **PRIVATE**, to klucz prywatny. Nikomu go nie wysyłaj.

### Zamknięcie albo usunięcie serwera

**Żeby zamknąć serwer dla internetu**, ustaw w `serwer.cfg` z powrotem `adres "127.0.0.1"` i uruchom serwer ponownie.

**Żeby usunąć serwer gry z VPS**, wpisz po kolei:

```
sudo systemctl disable --now miski-ll
```

```
sudo rm -r /opt/miski-ll /etc/systemd/system/miski-ll.service
```

```
sudo systemctl daemon-reload
```

Ustawienia, statystyki i własne mapy zostają w folderze `/var/lib/miski-ll`.

### VPS z Windows Server

Jest też paczka `MiskiLL-Serwer-Internetowy-Windows-….zip`. Instaluje się ją inaczej: instrukcja jest w pliku `CZYTAJ.txt` w tej paczce.

---

Miłej zabawy!

Autor: Krzysztof Markowski
