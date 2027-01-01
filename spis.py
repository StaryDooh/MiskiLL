"""Wspólna lista serwerów w internecie (0.5.3.0).

Spis prowadzi mały program w usłudze Cloudflare Workers (cloudflare/spis.js). Serwer zgłasza mu co ok. 5 minut swój port
(Reporter), a gra po kliknięciu „Internet” pobiera listę adresów (PublicList) i sama pyta każdy serwer o nazwę, mapę i hasło.
Adres spisu jest w pliku ADDRESS_FILE na GitHubie, więc spis można przenieść bez wydawania nowej gry.

Zgłasza się tylko serwer w konsoli z ustawieniem lista_internet "tak" (paczki dla VPS); serwer z oknem nigdy.
Dane z listy są niezaufane: gra przyjmuje tylko publiczne numery IPv4 z portem, a po sieci wysyła im to samo pytanie, co serwerom
dodanym ręcznie.
"""
import http.client
import ipaddress
import json
import os
import random
import socket
import ssl
import threading
import time
import urllib.parse

import settings
from common import DISCOVERY_PORT, clean_text, clock, parse_json, read_json, write_json

ADDRESS_FILE = "https://raw.githubusercontent.com/StaryDooh/MiskiLL/HEAD/spis-serwerow.json"
TIMEOUT = 10                       # tyle sekund ciszy przerywa połączenie...
DEADLINE = 30                      # ...i tyle może trwać cała odpowiedź
ANSWER_LIMIT = 64 * 1024           # najwięcej bajtów odpowiedzi
LISTED = 200                       # najwięcej serwerów z listy (tyle samo ma spis.js)
REPORT_EVERY = 300                 # co tyle sekund serwer się zgłasza (spis zapomina go po 15 minutach)
RETRY_FIRST, RETRY_LAST = 60, 1800     # po nieudanym zgłoszeniu: za minutę, potem coraz rzadziej, najrzadziej co pół godziny
NO_LIST_WAIT = 3600                # spis jeszcze nie działa (pusty adres na GitHubie): pytamy co godzinę
ADDRESS_AGE = 24 * 3600            # po tylu sekundach pytamy GitHuba o adres jeszcze raz
FRESH = 60.0                       # młodszej listy gra nie pobiera ponownie
CACHE_FILE = "lista_serwerow.json"     # ostatnia pobrana lista, na wypadek awarii spisu


class ListError(Exception):
    """Opis kłopotu ze spisem."""


class NoPage(ListError):
    """Strona działa, ale nie ma na niej tego pliku."""


class NoList(ListError):
    """Spis jeszcze nie działa: na GitHubie nie ma jego adresu."""


# --- pobieranie ---------------------------------------------------------------
class IPv4Connection(http.client.HTTPSConnection):
    """Połączenie HTTPS tylko przez IPv4: spis zapisuje adres, z którego przyszło zgłoszenie, a gra i serwer nie znają IPv6."""

    def connect(self):
        error = OSError("nie ma adresu IPv4")
        for *_, addr in socket.getaddrinfo(self.host, self.port, socket.AF_INET, socket.SOCK_STREAM):
            try:
                sock = socket.create_connection(addr, self.timeout, self.source_address)
                break
            except OSError as exc:
                error = exc
        else:
            raise error
        try:
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
        except BaseException:
            sock.close()
            raise


def check_url(url):
    """Adres strony bez / na końcu; tylko https, bez nazwy użytkownika i bez dopisków. Zły = ListError."""
    bad = ListError("Adres spisu serwerów jest zapisany z błędem.")
    if not isinstance(url, str) or len(url) > 200 or not url.isascii() or not url.isprintable() or " " in url:
        raise bad
    try:
        parts = urllib.parse.urlsplit(url)
        port = parts.port
    except ValueError:
        raise bad from None
    if parts.scheme != "https" or not parts.hostname or "@" in parts.netloc or parts.query or parts.fragment or port == 0:
        raise bad
    return url.rstrip("/")


def fetch(url, data=None, source=""):
    """Odpowiedź strony jako słownik; data: co wysłać (wtedy POST), source: adres IP tego komputera, z którego ma wyjść połączenie.
    Przekierowań nie ma. Każdy błąd = ListError."""
    parts = urllib.parse.urlsplit(check_url(url))
    conn = IPv4Connection(parts.hostname, parts.port or 443, timeout=TIMEOUT, source_address=(source, 0) if source else None,
                          context=ssl.create_default_context())
    try:
        body = None if data is None else json.dumps(data).encode()
        conn.request("GET" if data is None else "POST", parts.path or "/", body, {"User-Agent": "MiskiLL", "Content-Type": "application/json"})
        answer, ended, raw = conn.getresponse(), time.monotonic() + DEADLINE, b""
        while block := answer.read1(16 * 1024):
            raw += block
            if len(raw) > ANSWER_LIMIT or time.monotonic() > ended:
                raise ListError("Odpowiedź spisu serwerów jest za duża albo za wolna.")
        status = answer.status
    except (OSError, http.client.HTTPException, ValueError) as exc:      # OSError: także brak sieci i zły certyfikat
        raise ListError(f"Nie udało się połączyć ze stroną {parts.hostname} ({clean_text(exc, 100)}).") from None
    finally:
        conn.close()
    try:
        result = parse_json(raw.decode("utf-8"))
    except ValueError:
        result = None
    if status == 404:
        raise NoPage(f"Strona {parts.hostname} nie ma tego adresu.")
    if status != 200:
        why = result.get("blad") if isinstance(result, dict) else None
        raise ListError(clean_text(why, 100) if isinstance(why, str) and why else f"Strona {parts.hostname} odpowiada błędem {status}.")
    if not isinstance(result, dict):
        raise ListError(f"Strona {parts.hostname} odpowiada niezrozumiale.")
    return result


def list_address():
    """Adres spisu z GitHuba. Pusty = NoList."""
    try:
        address = fetch(ADDRESS_FILE).get("adres")
    except NoPage:                               # pliku z adresem jeszcze nie ma na GitHubie
        address = ""
    if address in ("", None):
        raise NoList("Wspólna lista serwerów jeszcze nie działa.")
    return check_url(address)


# --- strona serwera -------------------------------------------------------------
class Reporter:
    """Zgłasza serwer do spisu w osobnym wątku, aż do close(). Do dziennika pisze tylko wtedy, gdy coś się zmienia."""

    def __init__(self, port, address, log):
        self.port, self.log = port, log
        self.source = address                    # serwer słucha na jednym adresie: zgłoszenie też ma z niego wyjść
        self.stop = threading.Event()
        self.url, self.url_time, self.failures, self.said = "", 0.0, 0, None
        threading.Thread(target=self._run, daemon=True).start()

    def close(self):
        self.stop.set()

    def say(self, text):
        if text != self.said and not self.stop.is_set():
            self.said = text
            self.log(text)

    def report(self):
        """Jedno zgłoszenie. Zwraca, za ile sekund następne."""
        try:
            if not self.url or self.failures or time.monotonic() - self.url_time > ADDRESS_AGE:
                self.url, self.url_time = list_address(), time.monotonic()
            answer = fetch(self.url + "/zglos", {"port": self.port}, self.source)
        except NoList as exc:
            self.say(str(exc) + " Serwer zapyta o nią znowu za godzinę.")
            return NO_LIST_WAIT
        except ListError as exc:
            wait = min(RETRY_LAST, RETRY_FIRST * 2 ** min(self.failures, 10))
            self.failures += 1
            self.say(f"Serwera nie udało się zgłosić na listę serwerów w internecie: {exc} Spróbuję znowu, gra działa normalnie.")
            return wait
        self.failures = 0
        self.say(f"Serwer jest na liście serwerów w internecie jako {clean_text(answer.get('ip'), 40)}:{self.port} "
                 "(wyłącza to lista_internet \"nie\" w serwer.cfg).")
        return REPORT_EVERY

    def _run(self):
        wait = 3.0                               # najpierw niech serwer wystartuje
        while not self.stop.wait(wait):
            wait = self.report() * random.uniform(0.95, 1.05)      # serwery nie zgłaszają się wszystkie naraz


# --- strona gry -------------------------------------------------------------------
def public_ip(text):
    """Czy to numer IPv4 komputera w internecie. Lista nie może skierować gry do sieci domowej gracza."""
    try:
        ip = ipaddress.IPv4Address(text)
    except ValueError:
        return False
    return ip.is_global and not ip.is_multicast


def parse_list(data):
    """[„adres:port”] z odpowiedzi spisu albo z pliku; złe wpisy i powtórki przepadają."""
    entries = data.get("serwery") if isinstance(data, dict) else None
    good = []
    for key in entries[:LISTED] if isinstance(entries, list) else ():
        if settings.good_server(key) and public_ip(key.rpartition(":")[0]):
            host, _, port = key.rpartition(":")
            if int(port) != DISCOVERY_PORT:
                good.append(f"{host}:{int(port)}")
    return list(dict.fromkeys(good))


class PublicList:
    """Lista serwerów dla karty w grze; pobiera ją w tle.

    servers: [„adres:port”]. state: "" (jeszcze nie pytano), "wait", "ok", "none" (spis jeszcze nie działa) albo "old" (spis nie
    odpowiada; servers to ostatnia zapamiętana lista)."""

    def __init__(self):
        self.servers, self.state = [], ""
        self.busy, self.asked = False, -FRESH
        self.url = ""

    def refresh(self):
        """Wołać, dopóki listę widać; pyta najwyżej co FRESH sekund."""
        now = clock()
        if self.busy or now - self.asked < FRESH:
            return
        self.busy, self.asked = True, now
        if not self.state:
            self.state = "wait"
        threading.Thread(target=self._fetch, daemon=True).start()

    def _fetch(self):
        path = os.path.join(settings.settings_dir(), CACHE_FILE)
        try:
            self.url = self.url or list_address()
            servers = parse_list(fetch(self.url + "/lista"))
            if servers != self.servers or self.state != "ok":
                try:
                    write_json(path, {"serwery": servers})
                except OSError:
                    pass                         # bez zapisu lista działa do zamknięcia gry
            self.servers, self.state = servers, "ok"
        except NoList:
            self.servers, self.state = [], "none"
        except ListError as exc:
            print("Lista serwerów:", exc, flush=True)
            self.url = ""                        # spis mógł się przenieść: następnym razem pytamy GitHuba
            if self.state != "ok" or not self.servers:
                try:
                    self.servers = parse_list(read_json(path))
                except (OSError, ValueError):
                    pass
            self.state = "old"
        finally:
            self.busy = False
