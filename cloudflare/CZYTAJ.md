# Wspólna lista serwerów – jak ją uruchomić

Listę serwerów w internecie prowadzi mały program `spis.js` w usłudze Cloudflare Workers. Robi to **tylko autor gry i tylko raz**.
Gracze i administratorzy serwerów nie potrzebują konta. Wystarczy darmowy plan, bez podawania karty.

Panel Cloudflare jest po angielsku, więc nazwy przycisków są niżej w oryginale. Mogą się z czasem trochę zmienić.

## 1. Konto

1. Wejdź na <https://dash.cloudflare.com/sign-up>, podaj e-mail i hasło (inne niż wszędzie indziej).
2. Potwierdź e-mail z wiadomości, którą dostaniesz.
3. Włącz logowanie dwuetapowe: ikona osoby u góry → **My Profile** → **Authentication**. Kto przejmie konto, może zmienić listę serwerów.

Nie dodawaj żadnej domeny ani strony. Jeśli panel to proponuje, pomiń ten krok.

## 2. Baza

1. W menu po lewej: **Storage & Databases** → **D1 SQL database**.
2. **Create Database**, nazwa `miski-lista`, potem **Create**.

Tabel nie twórz. Program zrobi to sam.

## 3. Program

1. W menu po lewej znajdź **Workers & Pages**. Bywa schowane w rozwijanej części **Compute** (albo **Build**). Gdy go nie widać, wpisz `Workers` w wyszukiwarkę
   u góry panelu.
2. **Create application** → **Start with Hello World!**. Jeśli pojawi się jeszcze przycisk **Get started**, kliknij go; nie zawsze jest.
3. Nazwa: `miski-lista`. **Jeszcze nie klikaj Deploy**, najpierw sprawdź poddomenę.
4. Obok **Your subdomain** jest poddomena `workers.dev`, którą Cloudflare proponuje sam. Może zawierać Twoje nazwisko albo część adresu e-mail, a **zobaczy ją każdy**.
   Kliknij **Change** i wpisz coś neutralnego, np. swój pseudonim.
5. Kliknij **Deploy**.

## 4. Połączenie programu z bazą

1. Otwórz program `miski-lista` i zakładkę **Bindings**.
2. **Add binding** → **D1 database** → **Add binding**.
3. **Variable name**: `BAZA` (dokładnie tak, wielkimi literami). Baza: `miski-lista`. Zatwierdź.

## 5. Wklejenie programu

1. W programie `miski-lista` kliknij **Edit code**.
2. Skasuj całą zawartość `worker.js` i wklej całą zawartość pliku `spis.js` z tego folderu.
3. Kliknij **Deploy**. Jeśli jest tylko **Save**, kliknij je, a potem: **Deployments** → **Deploy version** → **Deploy**.

## 6. Sprawdzenie

Adres programu wygląda tak: `https://miski-lista.TWOJA-PODDOMENA.workers.dev`. Dopisz do niego `/lista` i otwórz w przeglądarce.

- `{"serwery":[]}` – działa. Lista jest pusta, bo żaden serwer się jeszcze nie zgłosił.
- `Spis chwilowo nie działa.` – prawie zawsze zła nazwa w kroku 4. Ma być `BAZA`.

## 7. Adres listy na GitHubie

Gra i serwery czytają adres listy z pliku `spis-serwerow.json` w głównym folderze repozytorium. Wpisz w nim swój adres, **bez** `/lista`:

```
{
  "adres": "https://miski-lista.TWOJA-PODDOMENA.workers.dev"
}
```

Po kilku minutach lista działa u wszystkich, bez nowej wersji gry. Tak samo można ją kiedyś przenieść w inne miejsce.

**Uwaga:** wpisz ten adres także w swojej kopii źródeł. Inaczej przy następnym wgraniu źródeł pusty plik zastąpi ten z adresem.

## Potem

- **Usunięcie złego serwera:** program `miski-lista` → **Settings** → **Variables and Secrets** → **Add**, nazwa `BLOKADA`, wartość: adresy IP
  po przecinku. Zablokowany serwer zniknie z listy najpóźniej po 15 minutach.
- **Limity darmowego planu:** 100 000 zapytań i 100 000 zapisów w bazie dziennie. Jeden serwer zużywa ok. 300 zapytań i ok. 600 zapisów dziennie.
  Po przekroczeniu limitu lista przestaje się odświeżać do północy czasu UTC, a gry pokazują ostatnią zapamiętaną.
- **Wyłączenie listy:** wpisz `"adres": ""` w pliku `spis-serwerow.json`.
