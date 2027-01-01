// Miśki LL – spis serwerów w internecie (0.5.3.0). Program dla Cloudflare Workers z bazą D1.
//
// Serwer gry co ok. 5 minut wysyła POST /zglos {"port": 27960}. Adres IP dopisuje Cloudflare (nagłówek CF-Connecting-IP), więc nikt
// nie zgłosi cudzego komputera. Gra pobiera GET /lista: {"serwery": ["203.0.113.10:27960", ...]} i sama pyta każdy serwer o resztę.
// W bazie są tylko: adres IP, port i godzina ostatniego zgłoszenia. Wpis starszy niż 15 minut znika.
//
// Ustawienia programu w Cloudflare (Bindings):  BAZA = baza D1.
// Nieobowiązkowa zmienna BLOKADA (Settings -> Variables): adresy IP po przecinku, których nie chcesz na liście.

const WAZNE = 15 * 60;          // tyle sekund od ostatniego zgłoszenia serwer zostaje na liście
const NAJCZESCIEJ = 60;         // częstszych zgłoszeń tego samego serwera nie zapisujemy (oszczędza limit bazy)
const Z_ADRESU = 4;             // najwięcej serwerów z jednego adresu IP
const WSZYSTKICH = 200;         // najwięcej serwerów w spisie (tyle samo przyjmuje gra: spis.py)
const PAMIEC = 30;              // tyle sekund ta sama lista idzie do wszystkich graczy bez pytania bazy
const PORT_SZUKANIA = 27961;    // zajęty przez wyszukiwanie w sieci domowej, serwer go nie używa

const TABELA = "CREATE TABLE IF NOT EXISTS serwery (ip TEXT NOT NULL, port INTEGER NOT NULL, czas INTEGER NOT NULL, PRIMARY KEY (ip, port)) WITHOUT ROWID";

let pamiec = { czas: 0, tekst: "" };

function odpowiedz(dane, status = 200) {
  return new Response(typeof dane === "string" ? dane : JSON.stringify(dane), {
    status,
    headers: { "Content-Type": "application/json; charset=utf-8", "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff" },
  });
}

const blad = (tekst, status) => odpowiedz({ blad: tekst }, status);

async function zTabela(baza, praca) {
  try {
    return await praca();
  } catch (e) {
    if (!String(e).includes("no such table")) throw e;
    await baza.prepare(TABELA).run();       // pierwsze użycie: tabela powstaje sama
    return await praca();
  }
}

async function maleCialo(request, limit) {
  // czyta najwyżej limit bajtów, także gdy ktoś nie poda długości
  const czytnik = request.body?.getReader();
  let tekst = "", ile = 0;
  const dekoder = new TextDecoder();
  while (czytnik) {
    const { done, value } = await czytnik.read();
    if (done) break;
    ile += value.length;
    if (ile > limit) {
      await czytnik.cancel();
      return null;
    }
    tekst += dekoder.decode(value, { stream: true });
  }
  return tekst;
}

async function zglos(request, env, teraz) {
  const ip = request.headers.get("CF-Connecting-IP") || "";
  if (!/^\d{1,3}(\.\d{1,3}){3}$/.test(ip)) return blad("Zgłoszenie musi przyjść przez IPv4.", 400);
  if ((env.BLOKADA || "").split(/[\s,;]+/).includes(ip)) return blad("Ten adres jest zablokowany w spisie.", 403);
  let port;
  try {
    port = JSON.parse(await maleCialo(request, 200)).port;
  } catch {
    port = null;
  }
  if (!Number.isInteger(port) || port < 1 || port > 65535 || port === PORT_SZUKANIA) return blad("Zły numer portu.", 400);

  return await zTabela(env.BAZA, async () => {
    const { results: moje } = await env.BAZA.prepare("SELECT port, czas FROM serwery WHERE ip = ? AND czas > ?").bind(ip, teraz - WAZNE).all();
    const ten = moje.find((s) => s.port === port);
    if (!ten) {
      if (moje.length >= Z_ADRESU) return blad(`Z jednego adresu IP mogą być najwyżej ${Z_ADRESU} serwery.`, 429);
      const ile = await env.BAZA.prepare("SELECT COUNT(*) AS n FROM serwery WHERE czas > ?").bind(teraz - WAZNE).first("n");
      if (ile >= WSZYSTKICH) return blad("Spis jest pełny.", 503);
    }
    if (!ten || ten.czas <= teraz - NAJCZESCIEJ) {
      await env.BAZA.batch([
        env.BAZA.prepare("DELETE FROM serwery WHERE czas <= ?").bind(teraz - WAZNE),
        env.BAZA.prepare("INSERT OR REPLACE INTO serwery (ip, port, czas) VALUES (?, ?, ?)").bind(ip, port, teraz),
      ]);
    }
    return odpowiedz({ ip, port });
  });
}

async function lista(env, teraz) {
  if (!pamiec.tekst || teraz - pamiec.czas >= PAMIEC) {
    const { results } = await zTabela(env.BAZA, () =>
      env.BAZA.prepare("SELECT ip, port FROM serwery WHERE czas > ? ORDER BY czas DESC LIMIT ?").bind(teraz - WAZNE, WSZYSTKICH).all());
    pamiec = { czas: teraz, tekst: JSON.stringify({ serwery: results.map((s) => `${s.ip}:${s.port}`) }) };
  }
  return odpowiedz(pamiec.tekst);
}

export default {
  async fetch(request, env) {
    const sciezka = new URL(request.url).pathname;
    const teraz = Math.floor(Date.now() / 1000);
    try {
      if (sciezka === "/zglos" && request.method === "POST") return await zglos(request, env, teraz);
      if (sciezka === "/lista" && request.method === "GET") return await lista(env, teraz);
      if (sciezka === "/" && request.method === "GET") return odpowiedz({ program: "Miski LL - spis serwerow", lista: "/lista" });
    } catch (e) {
      console.error(String(e));             // np. brak bazy BAZA albo wyczerpany dzienny limit; szczegóły tylko w dzienniku Cloudflare
      return blad("Spis chwilowo nie działa.", 503);
    }
    return blad("Nie ma takiej strony.", 404);
  },
};
