"""Sprawdza, czy zepsute pakiety nie szkodzą serwerowi ani grze (0.2.1.0).

1. Znane złe pakiety (głęboko zagnieżdżony JSON, Infinity, ogromne liczby, złe typy) – od obcego i od gracza.
2. Tysiące losowo zepsutych wiadomości.
3. Seria złych pakietów przy działającej pętli serwera: wynik rundy ma zostać, a gra toczyć się dalej.
4. Błąd w samej obsłudze pakietu: przepada tylko ten pakiet.
5. Zepsute ogłoszenie serwera w sieci (ServerFinder) nie zamyka gry.
6. Serwer w konsoli zatrzymany na każdy sposób (Ctrl+C, SIGTERM...) zawiadamia gracza wiadomością „restart” (0.2.1.2).
7. Na Linuksie bez ekranu serwer bez opcji --konsola sam przechodzi do konsoli (0.2.1.3).
8. Zalew pakietów (0.2.1.1): serwer dalej liczy ok. 30 ticków na sekundę, a gracz dostaje stan gry i nie wylatuje.
9. Głosowanie i zmiana mapy (0.2.1.4): mapy wczytują się w tle, a serwer nie staje; błąd w tle nie psuje gry.
10. Stan gry przy 16 misiach i ciągłym strzelaniu mieści się w STATE_LIMIT bajtach, a odłożone rzeczy dochodzą (0.2.1.5).
11. Na Linuksie: folder Dokumenty z ustawień systemu i jednorazowe przeniesienie starych folderów (0.2.1.7).
12. Beczułki i boty szukające broni oraz beczułek (0.2.2.0).
13. Prawdziwe okno serwera: start, wszystkie tryby, okna blokad, [Restart] i zamknięcie (0.2.2.2).
14. Wyniki graczy w statystyki.json i wyrównywanie drużyn według skuteczności (0.2.3.0).
15. Podkładanie bomby (0.3.0.0): odliczanie, brak odradzania, wynik rundy i meczu, zamiana
    ról, podkładanie, rozbrajanie i wybuch, dołączanie w trakcie rundy; stan rundy, który czyta gra; mapy według trybu.
16. Mapy do losowania (0.3.0.9): czytanie ustawienia mapy_losowane, głosowanie na tryb i mapę tylko z wybranych map.
17. Powrót gracza po awarii w czasie zmiany mapy i błąd w myśleniu jednego bota (0.3.0.12).
18. Uszkodzone pliki: ustawienia, mapy i listy blokad; zalew ogłoszeń w wyszukiwarce serwerów (0.3.0.13).
19. Mapy do głosowania ze spisu, wspólny zapis plików i ślad po awarii poza Pythonem (0.3.0.14).
20. Bezpieczeństwo w internecie (0.3.0.17): znacznik gracza, limity miejsc, hasło, teleport i za szybki bieg, luneta,
    cofanie strzału, zmiany nicku, wiek dziennika.
21. Serwery z internetu (0.3.0.18): sprawdzanie serwera przed dodaniem do listy i lista w ustawieniach.
22. Zdalne zarządzanie (0.3.0.21): logowanie, podstawiony serwer, zgadywanie hasła, serwer.cfg, mapy i restart prawdziwego
    serwera w konsoli, okno administratora z edytorem i konfiguratorem serwer.cfg (0.3.0.22).
23. Nazwa serwera (0.3.0.24): losowa nazwa w serwer.cfg i nazwa na listach serwerów w grze.
24. Komendy administratora (0.3.0.25): kick, ban, map i inne w konsoli i w oknie „Serwer w internecie”.
25. Wiadomości graczy (0.3.0.27): trafiają do wszystkich, powtórki pokazują się raz, limit i oczyszczanie treści.
26. Osobny folder danych (--dane), ustawienie rozglaszaj i rozmiar dzienników (0.3.0.28).
27. Komunikat o innej wersji, szukanie adresu serwera w tle i strzał przy opóźnieniu 200 ms (0.3.0.29).
28. Samoaktualizacja gry (0.4.0.0) z udawaną stroną wydań: opis wydania, pobranie, suma kontrolna, zepsute i obce pliki.
29. Płaskie dachy (0.4.0.2): zapis i odczyt, wejście po schodach aż nad piętro 2, murek i otwarta krawędź, kulki, boty.
30. Trawa na piętrach (0.4.0.6): zapis i odczyt, ruch jak na każdej innej podłodze, odmowa dla starszej gry.
31. Blokady adresów IP na czas i grup adresów (0.4.0.8): komendy, koniec blokady, zapis w pliku, oba okna.
32. Zielona mgiełka (0.5.2.0): raz na rundę, tylko w czasie gry, zasłania przed botami, dochodzi do gier i mieści się w stanie.
33. Lista serwerów w internecie (0.5.3.0) z udawanym spisem: zgłoszenia serwera, pobieranie i czyszczenie listy, pytanie przy instalacji.
34. Hasło VIP (0.5.4.0): wejście na pełny serwer, kto traci miejsce, zgadywanie hasła, status VIP w czasie gry, starsze gry.

Uruchomienie: python sprawdz_serwer.py [liczba losowych wiadomości]  – kod wyjścia 0 = dobrze, 1 = znaleziono błąd.
Trwa ok. minuty, działa na wolnym porcie tego komputera i nie rusza ustawień ani list blokad (folder tymczasowy).
Komunikaty są bez polskich znaków (konsola Windows).
"""
import argparse
import contextlib
import functools
import glob
import hashlib
import http.client
import http.server
import importlib.util
import io
import itertools
import json
import math
import os
import random
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import zipfile
import zlib

TEMP = tempfile.mkdtemp(prefix="miski-test-")
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = TEMP      # przed importem serwera: ustawienia i blokady

import aktualizacja  # noqa: E402
import common  # noqa: E402
import mapa  # noqa: E402
import sejf  # noqa: E402
import server  # noqa: E402
import settings  # noqa: E402
import siec  # noqa: E402
import spis  # noqa: E402
from common import GAME_PORT, MAP_MODES, MODE_BOMB, MODE_CTF, MODE_DM, MODE_TDM, PLAYER_FIELDS, TICK_RATE, PROTOCOL_VERSION, decode, encode, read_json, write_file, write_json  # noqa: E402
import serwer_cfg  # noqa: E402
from serwer_cfg import BY_NAME, ServerConfig  # noqa: E402
from siec import BEACON_TYPE, AddressSearch, ServerFinder, ServerProbe, parse_address, password_key, password_proof, rejected_version, version_note  # noqa: E402
from statystyki import PlayerStats, split_teams  # noqa: E402
import zarzadzanie  # noqa: E402

NESTED = zlib.compress(b"[" * 200000, 9)
STRANGER, PLAYER = ("10.0.0.9", 5000), ("10.0.0.1", 5000)
errors = []


def check(ok, text):
    print(("[OK]   " if ok else "[BLAD] ") + text)
    if not ok:
        errors.append(text)


def new_server():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    game = server.GameServer(port, mapa.builtin_map(), MODE_CTF, bot_slots=4)
    game.log = lambda text: None
    return game


def close(game):
    game.sock.close()
    game.beacon.close()


def hello(game, addr=None):
    """Prośba o wejście do gry spod addr (domyślnie PLAYER), już ze znacznikiem, który serwer dał temu adresowi."""
    return {"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": game.map_package.sha, "sid": "test",
            "k": game.token(addr or PLAYER)}


def say(game, msg, addr):
    """Wiadomość gracza ze znacznikiem, tak jak wysyła ją gra."""
    game.handle({**msg, "k": game.token(addr)}, addr)


def join(game, sock, name="Test", password=""):
    """Prawdziwe wejście do gry przez gniazdo: najpierw znacznik, potem powitanie. Zwraca znacznik."""
    addr = ("127.0.0.1", game.port)
    msg = {**hello(game), "name": name}
    del msg["k"]
    sock.sendto(encode(msg), addr)
    sock.setblocking(True)
    sock.settimeout(3)
    msg["k"] = (decode(sock.recv(65536)) or {}).get("k")
    if password:
        msg["pw"] = password_proof(password_key(password), msg["k"])
    sock.sendto(encode(msg), addr)
    return msg["k"]


def input_text(token="", **fields):
    """Pakiet ruchu jako tekst; wartości pól są wklejane wprost, więc mogą być np. Infinity."""
    base = {"k": f'"{token}"', "x": "5", "y": "5", "a": "0", "z": "0", "p": "0", "sp": "1", "shot": "1", "q": "1"}
    return ('{"t":"input",' + ",".join(f'"{k}":{v}' for k, v in {**base, **fields}.items()) + "}").encode()


def known_packets(token=""):
    yield "zagniezdzony JSON (zlib)", NESTED
    yield "zagniezdzone slowniki (zlib)", zlib.compress(b'{"a":' * 40000, 9)
    yield "zagniezdzony JSON", b"[" * 4000
    yield "uciety zlib", NESTED[:50]
    yield "pusty pakiet", b""
    yield "zly UTF-8", b'{"t":"\xff\xfe"}'
    huge = "9" * 1000
    for field in ("x", "y", "a", "z", "p", "sp", "shot", "q", "w", "rt"):
        for value in ("Infinity", "-Infinity", "NaN", "1e999", huge, "null", '"tekst"', "[]", "{}"):
            yield f"input {field}={value[:12]}", input_text(token, **{field: value})


def feed(game, data, addr):
    """Jeden pakiet tą samą drogą co w grze (decode + handle). Zwraca opis wyjątku albo None."""
    try:
        msg = decode(data)
        if msg:
            game.handle(msg, addr)
    except Exception as exc:                          # noqa: BLE001 – właśnie tego szukamy
        return f"{type(exc).__name__}: {str(exc)[:60]}"
    return None


def test_known():
    game = new_server()
    game.send = lambda data, addr: True               # nic nie wysyłamy w sieć
    game.handle(hello(game), PLAYER)
    bad = []
    for name, data in known_packets(game.token(PLAYER)):
        for addr in (STRANGER, PLAYER):
            error = feed(game, data, addr)
            if error:
                bad.append(f"{name}: {error}")
    for line in bad[:10]:
        print("       " + line)
    check(not bad, f"znane zle pakiety: {len(bad)} wyjatkow")
    close(game)


def random_value(rng, depth=0):
    kind = rng.randrange(11 if depth < 2 else 9)
    if kind == 9:
        return [random_value(rng, depth + 1) for _ in range(rng.randrange(4))]
    if kind == 10:
        return {rng.choice("abtxi"): random_value(rng, depth + 1) for _ in range(rng.randrange(4))}
    return (None, True, rng.randint(-3, 40), rng.uniform(-100, 100), float("inf"), float("nan"),
            10 ** rng.choice((3, 20, 400)), "", rng.choice(("Bot-", "<red>", "Mis", "\ud800", "x" * 300)))[kind]


def test_random(count):
    game = new_server()
    game.join_limit = 0                  # losowe pakiety w kółko wyrzucają gracza z gry
    game.send = lambda data, addr: True
    seed = random.randrange(10 ** 9)
    rng = random.Random(seed)
    fields = ("x", "y", "a", "z", "p", "sp", "shot", "q", "w", "zm", "mn", "rt", "i", "id", "sha", "name", "v", "map", "sid", "f", "n", "pw")
    bad = []
    for n in range(count):
        if PLAYER not in game.players:
            game.handle(hello(game), PLAYER)
        t = rng.choice(("input", "input", "input", "hello", "mapget", "name", "vote", "team", "chat", "bye", None, 7))
        msg = {"t": t}
        if t == "input":
            msg = json.loads(input_text(game.token(PLAYER), shot=str(n), q=str(n), sp=str(game.players[PLAYER].spawn_id)))
        elif t in ("hello", "mapget") and rng.random() < 0.7:
            msg = {**hello(game), "sha": game.map_package.sha, "t": t}
        else:
            msg["k"] = game.token(PLAYER)
        for field in rng.sample(fields, rng.randrange(4)):
            msg[field] = random_value(rng)
        data = encode(msg)
        if rng.random() < 0.1:
            data = bytearray(data)
            data[rng.randrange(len(data))] = rng.randrange(256)
            data = bytes(data)
        error = feed(game, data, rng.choice((PLAYER, PLAYER, STRANGER)))
        if error is None and n % 20 == 0:
            try:
                game.tick += 1
                game.update()
                game.state_message()
            except Exception as exc:                  # noqa: BLE001
                error = f"tick po pakiecie: {type(exc).__name__}: {str(exc)[:60]}"
        if error:
            bad.append(f"{error} <- {data[:120]!r}")
    for line in bad[:10]:
        print("       " + line)
    check(not bad, f"losowe pakiety ({count}, ziarno {seed}): {len(bad)} wyjatkow")
    close(game)


def run_with(game, packets):
    """Prawdziwa pętla serwera w wątku i pakiety przez gniazdo; zwraca (wynik drużyn, ile ticków policzył)."""
    stop = threading.Event()
    thread = threading.Thread(target=game.run, args=(stop,), daemon=True)
    addr = ("127.0.0.1", game.port)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer, \
            socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as stranger, \
            contextlib.redirect_stderr(io.StringIO()):
        thread.start()
        join(game, gamer)
        time.sleep(0.3)
        game.team_score, tick = [2, 1], game.tick
        for data in packets:
            stranger.sendto(data, addr)
            time.sleep(0.06)                          # tak, żeby każdy trafił do osobnego obrotu pętli
        time.sleep(0.3)
        result = list(game.team_score), game.tick - tick
        stop.set()
        thread.join(5)
    close(game)
    return result


def test_loop():
    score, ticks = run_with(new_server(), [NESTED] * 25)
    check(score == [2, 1], f"25 zlych pakietow od obcego: wynik rundy {score[0]}:{score[1]} (ma byc 2:1)")
    check(ticks > 30, f"gra toczy sie dalej ({ticks} tickow)")

    game = new_server()
    original = game.handle

    def broken(msg, addr, size=None):                            # udawany błąd w kodzie: wyjątek przy obsłudze pakietu
        if msg.get("t") == "wybuch":
            raise RuntimeError("test")
        original(msg, addr, size)
    game.handle = broken
    score, _ = run_with(game, [encode({"t": "wybuch"})] * 25)
    check(score == [2, 1] and not game.crashes, "wyjatek w obsludze pakietu: przepada tylko pakiet, runda trwa")


class FakeSocket:
    """Gniazdo wyszukiwarki serwerów z przygotowanymi pakietami (bez zajmowania portu 27961)."""

    def __init__(self, packets):
        self.packets = list(packets)

    def recvfrom(self, _size):
        if not self.packets:
            raise BlockingIOError
        return self.packets.pop(0), ("192.168.1.5", 27961)

    def close(self):
        pass


def test_finder():
    finder = ServerFinder()
    finder.close()
    finder.sock = FakeSocket(data for _, data in known_packets())
    try:
        finder.poll()
        check(True, "zepsute ogloszenia serwerow nie zamykaja gry")
    except Exception as exc:                          # noqa: BLE001
        check(False, f"ServerFinder.poll rzuca {type(exc).__name__}")


def test_finder_flood():
    """0.3.0.13: gniazdo, w którym ogłoszenia nigdy się nie kończą – poll ma i tak szybko wrócić, a lista nie rosnąć."""
    class Endless(FakeSocket):
        count = 0

        def recvfrom(self, _size):
            Endless.count += 1
            if Endless.count > 200000:                # bez limitu w poll test kończy się błędem, a nie wisi
                raise BlockingIOError
            packet = encode({"t": BEACON_TYPE, "id": str(Endless.count), "port": 27960, "h": "x", "pv": PROTOCOL_VERSION})
            return packet, (f"10.1.{Endless.count // 9 % 250}.1", 27961)

    finder = ServerFinder()
    finder.close()
    good = encode({"t": BEACON_TYPE, "id": "dobry", "port": 27960, "h": "tata", "pv": PROTOCOL_VERSION})
    finder.sock = FakeSocket([good])
    finder.poll()
    finder.sock = Endless([])
    started, polls = time.perf_counter(), 20
    for _ in range(polls):
        finder.poll()
    took = (time.perf_counter() - started) / polls * 1000
    check(took < 30, f"zalew ogloszen: jeden odczyt trwa {took:.1f} ms")
    check(len(finder.servers) == 64 and "dobry" in finder.servers, f"zalew ogloszen: serwerow na liscie {len(finder.servers)}, dobry zostaje")
    finder.servers.clear()
    finder.sock = FakeSocket([encode({"t": BEACON_TYPE, "id": str(i), "port": 27960}) for i in range(100)])
    finder.poll()
    check(len(finder.servers) == 8, f"z jednego adresu na liscie najwyzej 8 serwerow (jest {len(finder.servers)})")


def test_damaged_files():
    """0.3.0.13: uszkodzone ustawienia, mapy i listy blokad."""
    nested = "[" * 100000
    path = settings.settings_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bad = []
    for text in ('{"fov": Infinity, "name": "Ola"}', '{"fov": 1e999}', '{"fov": 1' + "0" * 400 + "}",
                 '{"sensitivity": 1' + "0" * 400 + "}", nested, '{"name": ' + nested, "{", ""):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            if settings.load()["fov"] != settings.DEFAULTS["fov"]:
                bad.append(text[:20])
        except Exception as exc:                      # noqa: BLE001
            bad.append(f"{text[:20]}: {type(exc).__name__}")
    os.remove(path)
    check(not bad, "zepsute ustawienia: gra bierze domyslne" + (f" {bad}" if bad else ""))

    folder = tempfile.mkdtemp(dir=TEMP)
    path = os.path.join(folder, "zla.json")
    with open(path, "w", encoding="utf-8") as f:
        f.write(nested)
    shutil.copy(mapa.find_map("lesna_polana_32_21"), folder)
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            names = [os.path.basename(p) for p, _, _ in mapa.scan_maps([folder])]
        result = names == ["lesna_polana_32_21.json"] and server.read_map(path, MODE_DM)[0] is None
    except Exception as exc:                          # noqa: BLE001
        result = False
        print("       " + type(exc).__name__)
    check(result, "zepsuta mapa jest pomijana, a dobre zostaja")

    for cls, first, second in ((server.BanList, "Lobuz", "Drugi"), (server.IpBanList, "10.0.0.7", "10.0.0.8")):
        path = os.path.join(folder, cls.__name__ + ".json")
        bans = cls(path)
        bans.add(first)
        with open(path, encoding="utf-8") as f:
            saved = f.read()
        ok = not bans.warning and not cls(path).warning and first in cls(path)
        for damaged in (saved[:-4], nested, "{}"):
            with open(path, "w", encoding="utf-8") as f:
                f.write(damaged)
            with contextlib.redirect_stdout(io.StringIO()):
                bans = cls(path)
            bans.add(second)
            with open(path + ".zepsute", encoding="utf-8") as f:
                ok = ok and f.read() == damaged and bool(bans.warning) and second in cls(path) and first not in cls(path)
        check(ok, f"zepsuta lista blokad ({cls.__name__}) jest odkladana, a nie nadpisywana")


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def stop_console_server(number, options=("--konsola",), env=None, script=None):
    """Uruchamia prawdziwy serwer (domyślnie w konsoli), wchodzi do gry i zatrzymuje go sygnałem. Zwraca (kod wyjścia, typy wiadomości)."""
    port = free_port()
    flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {}
    process = subprocess.Popen(
        [sys.executable, script or os.path.abspath(server.__file__), *options, "--port", str(port),
         "--cfg", os.path.join(TEMP, f"serwer-{port}.cfg")],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=env, **flags)
    sha, token, joined, got = "", "", False, []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer:
            gamer.settimeout(0.3)
            end = time.monotonic() + 15
            while not joined and time.monotonic() < end:     # serwer wstaje chwilę: pytamy, aż odpowie
                with contextlib.suppress(OSError):
                    gamer.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": sha, "mf": common.MAP_VERSION, "k": token}), ("127.0.0.1", port))
                    msg = decode(gamer.recv(65536)) or {}
                    sha, token = msg.get("sha", sha), msg.get("k", token)
                    joined = msg.get("t") == "welcome"
            process.send_signal(number)
            code = process.wait(5)
            with contextlib.suppress(OSError):
                while True:
                    got.append((decode(gamer.recv(65536)) or {}).get("t"))
    except subprocess.TimeoutExpired:
        code = "nie zatrzymal sie"
    finally:
        if process.poll() is None:
            process.kill()
    return code, got


def test_stop():
    names = ("CTRL_BREAK_EVENT",) if sys.platform == "win32" else ("SIGINT", "SIGTERM", "SIGHUP")
    for name in names:
        code, got = stop_console_server(getattr(signal, name))
        check(code == 0 and "restart" in got, f"serwer w konsoli, {name}: kod {code}, gracz "
                                              + ("zawiadomiony" if "restart" in got else "NIE zawiadomiony"))
    # zamknięcie okna konsoli w Windows: funkcja ma ustawić stop i poczekać, aż serwer zawiadomi graczy
    stop, closed = threading.Event(), threading.Event()
    threading.Thread(target=lambda: (stop.wait(5), time.sleep(0.2), closed.set()), daemon=True).start()
    waited = server.console_closing(2, stop, closed) and stop.is_set() and closed.is_set()
    check(waited and not server.console_closing(0, stop, closed), "zamkniecie okna konsoli czeka na zawiadomienie graczy")


def replies(game):
    """Zbiera to, co serwer wysyła: lista (wiadomość, adres, rozmiar)."""
    out = []
    game.send = lambda data, addr: out.append((decode(data) or {}, addr, len(data))) or True
    return out


def test_token():
    """0.3.0.17: bez znacznika serwer niczego nie wysyła na cudzy adres i nie słucha nikogo w imieniu gracza."""
    game = new_server()
    out = replies(game)
    first = {k: v for k, v in hello(game).items() if k != "k"}
    small = []
    for msg in (first, {**first, "name": "", "map": "", "sid": ""}, {**first, "v": 24, "map": ""}, {"t": "hello"}, {"t": "hello", "v": PROTOCOL_VERSION},
                {"t": "mapget", "sha": game.map_package.sha, "i": list(range(8))}, {"t": "input"}, {"t": "bye"}):
        out.clear()
        size = len(encode(msg))
        game.handle(msg, STRANGER, size)
        small.append(sum(s for _, _, s in out) <= size)
    check(all(small) and not game.players, "bez znacznika: odpowiedz nigdy wieksza niz pytanie, nikt nie wchodzi do gry")
    out.clear()
    game.handle({**first, "v": 24}, STRANGER)
    check([m.get("t") for m, _, _ in out] == ["reject"], "gra w starej wersji dostaje informacje o wersji")
    out.clear()
    game.handle(first, PLAYER)
    token = out[0][0].get("k")
    game.handle({**first, "k": token}, STRANGER)
    check(token == game.token(PLAYER) and not game.players, "znacznik dziala tylko ze swojego adresu")
    game.handle({**first, "k": token}, PLAYER)
    p = game.players.get(PLAYER)
    game.handle({"t": "name", "name": "Lobuz"}, PLAYER)
    game.handle({"t": "bye", "k": "0" * 16}, PLAYER)
    check(p is not None and game.players.get(PLAYER) is p and p.name == "Test", "podszywanie sie pod gracza bez znacznika nic nie daje")
    close(game)


def test_room():
    """0.3.0.17: limit graczy i limit na adres IP; wracający po awarii i gry z komputera serwera mieszczą się zawsze."""
    game = new_server()
    out = replies(game)

    def enter(ip, port, name):
        addr = (ip, port)
        out.clear()
        game.handle({**hello(game, addr), "name": name, "sid": f"{port:016x}"}, addr)
        return addr in game.players

    home = [enter("10.0.0.1", 5000 + i, f"Dom{i}") for i in range(6)]
    check(home == [True] * 4 + [False] * 2 and out[-1][0].get("full") == 1, f"z jednego adresu wchodzi {sum(home)} graczy (limit 4)")
    check(sum([enter("127.0.0.1", 7000 + i, f"Tu{i}") for i in range(6)]) == 6, "gry z komputera serwera nie maja limitu na adres")
    others = [enter(f"10.0.1.{i}", 5000, f"Gosc{i}") for i in range(20)]
    check(sum(others) == 6 and len(game.humans()) == 16, f"wszystkich graczy jest {len(game.humans())} (limit 16)")
    bear = game.players[("10.0.0.1", 5000)]
    addr = ("10.0.0.1", 9999)
    game.handle({**hello(game, addr), "name": "Dom0", "sid": f"{5000:016x}"}, addr)
    check(game.players.get(addr) is bear, "pelny serwer: ta sama gra z nowego portu wraca do swojego misia")
    close(game)


def test_password():
    now = [1000.0]
    real, server.clock = server.clock, lambda: now[0]
    try:
        game = server.GameServer(free_port(), mapa.builtin_map(), MODE_CTF, password="Miód 7")
        game.log = lambda text: None
        out = replies(game)

        def enter(password, addr=PLAYER):
            out.clear()
            msg = hello(game, addr)
            if password:
                msg["pw"] = password_proof(password_key(password), msg["k"])
            game.handle(msg, addr)
            return "gra" if addr in game.players else out[-1][0].get("pw")

        check(enter("") == "ask" and enter("miód 7") == "wrong", "serwer z haslem: pyta o haslo, a zle odrzuca")
        out.clear()
        game.handle({"t": "mapget", "sha": game.map_package.sha, "i": [0], "k": game.token(PLAYER)}, PLAYER)
        check(not out, "bez hasla serwer nie daje mapy")
        check([enter("miód 7") for _ in range(20)] == ["wrong"] * 20, "powtorzony pakiet to nie nastepna proba")
        tries = [enter(f"proba{i}") for i in range(4)]
        check(tries == ["wrong"] * 3 + ["wait"] and enter("Miód 7") == "wait", "5 zlych hasel: przerwa, takze dla dobrego hasla")
        check(enter("Miód 7", STRANGER) == "gra", "przerwa dotyczy tylko jednego adresu")
        now[0] += server.PASSWORD_PAUSE + 1
        check(enter("Miód 7") == "gra", "po przerwie dobre haslo wpuszcza")
        proof = password_proof(password_key("Miód 7"), game.token(PLAYER))
        addr = ("10.0.0.50", 1)
        game.handle({**hello(game, addr), "pw": proof}, addr)
        check(addr not in game.players, "podsluchany skrot hasla nie dziala z innego adresu")
        close(game)
    finally:
        server.clock = real


def test_vip():
    """0.5.4.0: hasło VIP wpuszcza na pełny serwer na miejsce losowego gracza, który VIP-em nie jest."""
    now = [1000.0]
    real, server.clock = server.clock, lambda: now[0]
    good = "misie-gora"

    def make(**more):
        game = server.GameServer(free_port(), mapa.builtin_map(), MODE_CTF, **{"vip_password": good, "max_players": 6, "bot_slots": 4, **more})
        logs = []
        game.log = logs.append
        return game, replies(game), logs

    def enter(game, out, ip, name, vip="", port=5000, **more):
        """Ostatnia odpowiedź serwera dla tej gry."""
        addr = (ip, port)
        out.clear()
        msg = {**hello(game, addr), "name": name, "sid": f"{name}{port}", **more}
        if vip:
            msg["vip"] = password_proof(password_key(vip), msg["k"])
        game.handle(msg, addr)
        return [m for m, to, _ in out if to == addr][-1]

    def names(game):
        return {p.name for p in game.humans()}

    try:
        game, out, logs = make()
        strangers = {f"Obcy{i}" for i in range(6)}
        first = [enter(game, out, f"10.0.1.{i}", f"Obcy{i}") for i in range(6)]
        check(all(m["t"] == "welcome" and m["vip"] == "ask" for m in first), "zwykly gracz wchodzi i wie, ze serwer ma VIP-ow")
        got = enter(game, out, "10.0.9.1", "Siodmy")
        check((got["t"], got.get("full"), got.get("vip")) == ("reject", 1, "ask") and "pełny" in got["why"] and "home" not in got, "pelny serwer pyta o haslo VIP")
        got = enter(game, out, "10.0.9.1", "Siodmy", "zle-haslo-vip")
        check(got.get("vip") == "wrong" and names(game) == strangers, "zle haslo VIP nikogo nie wyrzuca")
        # gra bez mapy: najpierw mapa, a miejsce zwalnia sie dopiero przy wejsciu
        got = enter(game, out, "10.0.2.1", "Vip0", good, map="")
        check(got["t"] == "map" and names(game) == strangers, "VIP bez mapy najpierw ja pobiera i nikt jeszcze nie traci miejsca")
        bots = len(game.players) - len(game.humans())
        got = enter(game, out, "10.0.2.1", "Vip0", good)
        lost = strangers - names(game)
        kicked = [m for m, to, _ in out if m.get("kick")]
        check(got["t"] == "welcome" and got["vip"] == "ok" and len(lost) == 1 and len(game.humans()) == 6, "VIP wchodzi na miejsce jednego gracza")
        check(len(kicked) == 2 and "VIP" in kicked[0]["why"] and len(kicked[0]["why"]) <= 120, "wyrzucony gracz widzi, dlaczego")
        check(len(game.players) - len(game.humans()) == bots and lost.pop() in " ".join(logs), "liczba botow bez zmian, a w dzienniku jest slad")
        # piecioro VIP-ow z jednego domu: limit_z_adresu (4) ich nie dotyczy
        for i in range(1, 5):
            enter(game, out, "10.0.2.1", f"Vip{i}", good, 5000 + i)
        check({f"Vip{i}" for i in range(5)} < names(game) and len(game.humans()) == 6, "5 VIP-ow z jednego adresu IP: wyrzuconych 5 obcych")
        enter(game, out, "10.0.2.9", "Vip5", good)
        check(names(game) == {f"Vip{i}" for i in range(6)}, "VIP nigdy nie traci miejsca na rzecz VIP-a")
        got = enter(game, out, "10.0.2.8", "Vip6", good)
        check(got["t"] == "reject" and got.get("full") == 1 and "vip" not in got and len(game.humans()) == 6, "sami VIP-y: nastepny czeka")
        check("Vip0[VIP]  (" in server.player_lines(game), "komenda status pokazuje VIP-ow")
        # powrot z nowego portu (ta sama gra)
        got = enter(game, out, "10.0.2.9", "Vip5", good, 6000, sid="Vip55000")
        check(got["vip"] == "ok" and game.players["10.0.2.9", 6000].vip and len(game.humans()) == 6, "VIP po zerwanym polaczeniu dalej jest VIP-em")
        close(game)

        # kogo serwer wyrzuca: losowo
        unlucky = set()
        for _ in range(40):
            game, out, logs = make(bot_slots=0)
            for i in range(6):
                enter(game, out, f"10.0.1.{i}", f"Obcy{i}")
            enter(game, out, "10.0.2.1", "Vip", good)
            unlucky |= strangers - names(game)
            close(game)
        check(len(unlucky) >= 4, f"miejsce traci losowy gracz (w 40 probach {len(unlucky)} roznych z 6)")

        # status VIP w czasie gry, limit na adres i zgadywanie hasla
        game, out, logs = make()
        enter(game, out, "10.0.3.1", "Tata")
        check(enter(game, out, "10.0.3.1", "Tata", "zle-haslo-vip")["vip"] == "wrong" and not game.players["10.0.3.1", 5000].vip, "zle haslo VIP w czasie gry")
        check(enter(game, out, "10.0.3.1", "Tata", good)["vip"] == "ok" and enter(game, out, "10.0.3.1", "Tata")["vip"] == "ok", "haslo VIP mozna podac w czasie gry")
        for i in range(1, 4):
            enter(game, out, "10.0.3.1", f"Dom{i}", port=5000 + i)
        got = enter(game, out, "10.0.3.1", "Dom4", port=5004)
        check(got.get("home") == 1 and got["vip"] == "ask" and len(game.humans()) == 4, "pelny limit z adresu: tez mozna podac haslo VIP")
        check(enter(game, out, "10.0.3.1", "Dom4", good, 5004)["t"] == "welcome" and len(game.humans()) == 5, "...i wtedy nikt nie traci miejsca")
        enter(game, out, "10.0.1.1", "Obcy")
        tries = [enter(game, out, "10.0.4.1", "Zgaduje", f"proba-haslo{i}").get("vip") for i in range(5)]
        check(tries == ["wrong"] * 4 + ["wait"] and enter(game, out, "10.0.4.1", "Zgaduje", good)["vip"] == "wait", "5 zlych hasel VIP: przerwa")
        check(enter(game, out, "10.0.4.1", "Zgaduje")["vip"] == "ask", "przerwa nie dotyczy tych, ktorzy hasla VIP nie podaja")
        say(game, {"t": "bye"}, ("10.0.1.1", 5000))
        check(enter(game, out, "10.0.4.1", "Zgaduje", good)["vip"] == "wait" and "Zgaduje" in names(game), "w czasie przerwy wolne miejsce jest dostepne jak zwykle")
        now[0] += server.PASSWORD_PAUSE + 1
        check(enter(game, out, "10.0.4.1", "Zgaduje", good)["vip"] == "ok", "po przerwie dobre haslo VIP dziala")
        game.max_players = 3                                    # administrator zmniejszyl limit w czasie gry
        before = len(game.humans())
        enter(game, out, "10.0.5.1", "Nowy", good)
        check(len(game.humans()) == before, "po zmniejszeniu limitu VIP dalej zajmuje miejsce jednego gracza")
        close(game)

        # 0.5.4.1: dopisek [VIP] po nicku, ktorego nikt nie wpisze sobie sam
        for tricky, right in (("Jaś [VIP]", "Jaś"), ("Jaś(vip)", "Jaś"), ("Jaś[VІP]", "Jaś"), ("Jaś [V1P", "Jaś"), ("JaśVIP]", "Jaś"), ("Jaś［ＶＩＰ］", "Jaś"), ("V.I.P. Jan", "Jan"),
                              ("V[VIP]IP Ola", "Ola"), ("Bot-[VIP]Ola", "Ola"), ("[VIP]", ""), ("Vipek", "Vipek"), ("Vip2", "Vip2"), ("[klan]Jan", "[klan]Jan"), ("Żółw", "Żółw")):
            check(settings.honest_name(tricky) == right, "nick " + ascii(tricky))
        rng = random.Random(7)
        names_seen = {settings.honest_name("".join(rng.choices("VvIi1l|!Pp[](). _-BbOoTt0Ⅵﬁß\u0301\u0338ІРŁ㎏a", k=rng.randint(0, 20)))) for _ in range(20000)}
        check(all(settings.strip_vip_tag(n) == n == settings.strip_bot_prefix(n) for n in names_seen), "20000 losowych nickow: dopisek nigdy nie zostaje")
        game, out, logs = make()
        enter(game, out, "10.0.1.1", "Jaś[VIP]")
        enter(game, out, "10.0.2.1", "Stanisław", good)
        fake, vip = game.players["10.0.1.1", 5000], game.players["10.0.2.1", 5000]
        check((fake.shown, vip.shown, vip.name) == ("Jaś", "Stanisław[VIP]", "Stanisław") and vip.to_list()[1] == "Stanisław[VIP]", "dopisek [VIP] ma tylko VIP")
        say(game, {"t": "name", "name": "Ja VIP"}, fake.addr)
        now[0] += server.RENAME_EVERY + 1
        game.rename_waiting(fake, now[0])
        say(game, {"t": "chat", "n": 1, "x": "hej"}, vip.addr)
        check("VIP" not in fake.shown and decode(game.chats[-1][0])["who"] == "Stanisław[VIP]", "zmiana nicku nie daje dopisku, a w wiadomosci jest")
        check(any("Stanisław[VIP] wchodzi do gry" in text for _, text in game.events), "zdarzenia pokazuja dopisek")
        check(server.command_player(game, "stanisław[VIP]")[0] is vip and server.command_player(game, "Stanisław")[0] is vip, "kick dziala z dopiskiem i bez")
        close(game)
        # administrator zmienil haslo VIP: stare jest zle, a gracz wchodzi bez VIP
        game, out, logs = make(vip_password="nowe-haslo-vip")
        got = enter(game, out, "10.0.2.1", "Stanisław", good)
        check(got["t"] == "welcome" and got["vip"] == "wrong" and game.players["10.0.2.1", 5000].shown == "Stanisław", "po zmianie hasla VIP stare juz nie dziala")
        close(game)

        # oba hasla, serwer bez VIP-ow, za krotkie haslo
        game, out, logs = make(password="dla-graczy")
        check(enter(game, out, "10.0.1.1", "Obcy", good).get("pw") == "ask", "haslo VIP nie zastepuje hasla do gry")
        close(game)
        for more in ({"vip_password": ""}, {"vip_password": "krotki7"}, {"password": good}):
            game, out, logs = make(**{"max_players": 1, **more})
            if "password" not in more:
                welcome, got = enter(game, out, "10.0.1.1", "Obcy"), enter(game, out, "10.0.1.2", "Drugi", more["vip_password"])
                check("vip" not in welcome and "vip" not in got and got.get("full") == 1, "bez (dobrego) hasla VIP wszystko jak w 0.5.3.0")
            check(not game.vip_key and bool(game.vip_problem) == (more != {"vip_password": ""}), "zle haslo_vip wylacza VIP-ow: " + ascii(more))
            close(game)
    finally:
        server.clock = real


class Runner:
    """Gracz na serwerze z udawanym zegarem: gra podaje pozycję 30 razy na sekundę."""

    def __init__(self, map_name="domki_64_64"):
        self.now = 1000.0
        self.real_clock, server.clock = server.clock, lambda: self.now
        self.game = server.GameServer(free_port(), mapa.load_file(mapa.find_map(map_name)), MODE_DM)
        self.game.log = lambda text: None
        self.out = replies(self.game)
        self.game.handle(hello(self.game), PLAYER)
        self.bear = self.game.players[PLAYER]
        self.number = self.fix = 0

    def send(self, x, y, z=None, wait=1 / 30, **more):
        self.now += wait
        self.number += 1
        p = self.bear
        say(self.game, {"t": "input", "q": self.number, "x": x, "y": y, "z": p.z if z is None else z, "a": 0, "sp": p.spawn_id, "shot": 0,
                        "f": self.fix, **more}, PLAYER)

    def close(self):
        server.clock = self.real_clock
        close(self.game)


def test_movement():
    """0.3.0.17: przerobiona gra nie przenosi misia, a zwykły bieg – także po dziurach w sieci – działa bez poprawek."""
    random.seed(5)                                       # te same miejsca startu za każdym razem
    run = Runner()
    try:
        p, m = run.bear, run.game.map
        start, goal = (p.x, p.y), max(m.spawn_points, key=lambda s: math.hypot(s[0] - p.x, s[1] - p.y))
        far = math.hypot(goal[0] - p.x, goal[1] - p.y)
        for _ in range(90):                              # 3 s: cały czas „jestem na drugim końcu mapy”
            run.send(goal[0], goal[1], goal[2])
        moved = math.hypot(p.x - start[0], p.y - start[1])
        fixes = [m_ for m_, _, _ in run.out if m_.get("t") == "pos"]
        check(far > 20 and moved < 3 and fixes, f"teleport o {far:.0f} kratek: mis przesunal sie o {moved:.1f}, gra dostala poprawke")
        run.fix = p.fix
        spot = p.x, p.y
        run.send(p.x, p.y)
        check(not p.fix_waits and (p.x, p.y) == spot, "gra potwierdza poprawke i gra dalej")

        run.game.respawn(p)
        goal = max(m.spawn_points, key=lambda s: math.hypot(s[0] - p.x, s[1] - p.y))
        x, y, z = p.x, p.y, p.z                          # gra biegnie 3 razy za szybko prawdziwą drogą i przyjmuje poprawki
        path, length, began, run.fix = m.find_path(x, y, goal[0], goal[1], z, goal[2]), 0.0, run.now, p.fix
        while path and run.now - began < 60:
            left = server.MOVE_SPEED * 3 / 30
            while path and left > 0:
                d = math.hypot(path[0][0] - x, path[0][1] - y)
                step = min(left, d)
                if d > 1e-6:
                    x, y = x + (path[0][0] - x) / d * step, y + (path[0][1] - y) / d * step
                left -= step
                if d - step < 1e-6:
                    path.pop(0)
            z = m.ground_height(x, y, z)
            before = p.x, p.y
            run.send(x, y, z)
            length += math.hypot(p.x - before[0], p.y - before[1])
            if p.fix != run.fix:
                run.fix, x, y, z = p.fix, p.x, p.y, p.z
                path = m.find_path(x, y, goal[0], goal[1], z, goal[2])
        speed = length / (run.now - began)
        check(length > 20 and speed < server.MOVE_SPEED * server.RUN_SLACK + 0.5,
              f"za szybki bieg (x3): {length:.0f} kratek, {speed:.1f} kratki/s (zwykly {server.MOVE_SPEED})")
    finally:
        run.close()

    worst, fixes, long_fixes, runs, silences = 0.0, 0, 0, 0, 0
    rng = random.Random(5)
    for map_name in ("domki_64_64", "dwie_wieze_64_64", "miodowe_pola_50_40", "podniesienie_32_21"):
        run = Runner(map_name)
        try:
            p, m = run.bear, run.game.map
            for _ in range(12):                          # zwykły gracz: droga przez mapę, 60 klatek i 30 pakietów na sekundę
                run.game.respawn(p)
                x, y, z = p.x, p.y, p.z
                run.fix = p.fix
                goal = rng.choice(m.roam_places()[0])
                path = m.find_path(x, y, goal[0], goal[1], z, goal[2])
                frame, held, run.out[:], stop = 0, [], [], rng.choice((0, 0.15, 0.6, 1.5))
                runs += stop < 1
                while path and frame < 1500:
                    frame += 1
                    left = server.MOVE_SPEED / 60
                    d = math.hypot(path[0][0] - x, path[0][1] - y)
                    if d < 0.12:
                        path.pop(0)
                        continue
                    x, y = m.move_with_collision(x, y, (path[0][0] - x) / d * min(left, d), (path[0][1] - y) / d * min(left, d), z)
                    ground = m.ground_height(x, y, z)
                    z = ground if ground >= z else max(ground, z - 0.1)
                    if frame % 2 == 0:
                        if rng.random() < 0.02:          # 2% pakietów ginie
                            run.now += 1 / 30
                            continue
                        held.append((x, y, z))
                        if stop and frame % 240 < stop * 60:   # sieć milczy, potem pakiety przychodzą naraz albo giną
                            run.now += 1 / 30
                            continue
                        lost = stop >= 0.6
                        for i, place in enumerate(held[-1:] if lost else held):
                            run.send(*place, wait=1 / 30 if i == 0 else 0.0)
                        silences += stop > 1 and (frame - 2) % 240 < stop * 60
                        held = []
                        if p.fix != run.fix:             # jak prawdziwa gra: przyjmuje pozycję z serwera i biegnie dalej
                            run.fix, x, y, z = p.fix, p.x, p.y, p.z
                            path = m.find_path(x, y, goal[0], goal[1], z, goal[2])
                            fixes, long_fixes = fixes + (stop < 1), long_fixes + (stop > 1)
                        if frame % 240 > stop * 60 + 150:
                            worst = max(worst, math.hypot(p.x - x, p.y - y))
        finally:
            run.close()
    check(runs > 20 and fixes == 0, f"zwykly bieg, zgubione pakiety i cisza do 0,6 s ({runs} tras): poprawek {fixes}")
    # po 1,5 s całkowitej ciszy serwer nie wie, za który róg pobiegł gracz – wtedy poprawka jest w porządku, byle nie za każdym razem
    check(silences > 20 and long_fixes <= silences / 3 and worst < 0.05,
          f"cisza 1,5 s ({silences} razy): poprawek {long_fixes}, rozjazd po dogonieniu {worst:.2f} kratki")


def test_ports():
    """0.3.0.17: adres i port wpisane w grze, port w serwer.cfg."""
    cases = {("10.0.0.5", "28000"): ("10.0.0.5", 28000), ("10.0.0.5:28001", "27960"): ("10.0.0.5", 28001), ("", ""): ("teraz", GAME_PORT),
             (" serwer.pl ", " 1 "): ("serwer.pl", 1), ("<red>a", "5"): ("reda", 5)}
    bad = [("a", "0"), ("a", "65536"), ("a", "27961"), ("a", "123456"), ("a:", "5"), ("a:b", "5"), ("a:1:2", "5"), ("a", "²"), ("a", "-5")]
    good = all(parse_address(*typed, "teraz") == (*wanted, "") for typed, wanted in cases.items())
    check(good and all(parse_address(*typed, "teraz")[2] for typed in bad), "adres i port wpisane w menu gry")
    setting = BY_NAME["port"]
    check(setting.parse("28000") == (28000, None) and all(setting.parse(t)[0] == GAME_PORT and setting.parse(t)[1] for t in ("27961", "abc")),
          "port w serwer.cfg: zly wraca do domyslnego")
    busy = server.open_game_socket(0)
    taken = busy.getsockname()[1]
    check(str(taken) in server.port_problem(taken) and server.port_problem(free_port()) == "", "zajety port: serwer mowi o tym przed restartem")
    busy.close()
    game = new_server()
    game.handle(hello(game), PLAYER)
    out = replies(game)
    game.close(28123)
    check(out[-1][0] == {"t": "restart", "port": 28123}, "restart na innym porcie: gracze dostaja nowy numer")


def ask(game, probe):
    """Pyta serwer (None = nikt nie odpowiada), aż będzie wynik."""
    probe.again()
    end = time.monotonic() + 6
    while probe.busy and time.monotonic() < end:
        with contextlib.suppress(BlockingIOError):
            while game is not None:
                data, addr = game.sock.recvfrom(4096)
                game.handle(decode(data), addr, len(data))
        probe.poll()
        time.sleep(0.002)
    return probe.state


def test_probe():
    """0.3.0.18: „Sprawdź” na karcie serwerów mówi prawdę, a pytający nie wchodzi do gry."""
    game = server.GameServer(free_port(), mapa.builtin_map(), MODE_CTF, password="Miód 7", max_players=1)
    game.log = lambda text: None
    probes = [ServerProbe("127.0.0.1", game.port, password) for password in ("", "zle", "Miód 7")]
    states = [ask(game, p) for p in probes]
    check(states == ["password", "password", "ok"] and probes[2].text == game.map.name, f"sprawdzanie serwera: haslo {states}")
    check(all(p.locked for p in probes), "sprawdzanie serwera: wiadomo, ze ma haslo, takze gdy je znamy")
    game.password_key = b""
    check(ask(game, probes[2]) == "ok" and not probes[2].locked, "sprawdzanie serwera: bez hasla, choc gra jakies pamieta")
    game.password_key = password_key("Miód 7")
    check(not game.players, "sprawdzanie serwera: pytajacy nie wchodzi do gry")
    again = [ask(game, probes[1]) for _ in range(10)]
    check(again == ["password"] * 10 and probes[1].text == "złe hasło" and ask(game, probes[2]) == "ok",
          "zle haslo na liscie serwerow nie konczy sie przerwa dla calego domu")
    game.handle({**hello(game), "pw": password_proof(password_key("Miód 7"), game.token(PLAYER))}, PLAYER)
    check(len(game.players) == 1 and ask(game, probes[2]) == "ok" and "pełny" in probes[2].text, "pelny serwer tez dziala")
    game.banned_ips = server.IpBanList(os.path.join(tempfile.mkdtemp(dir=TEMP), "ip.json"))
    game.banned_ips.add("127.0.0.1")
    check(ask(game, probes[2]) == "refused" and not probes[2].available, "serwer, ktory blokuje ten komputer")
    close(game)
    check(ask(None, probes[2]) == "off", "wylaczony serwer: nie odpowiada")
    nobody = ServerProbe("nie-ma-takiego.invalid", GAME_PORT)
    check(ask(None, nobody) == "off", "nazwa, ktorej nie ma")
    old = server.PROTOCOL_VERSION
    server.PROTOCOL_VERSION = old + 1
    try:
        game = new_server()
        newer = ServerProbe("127.0.0.1", game.port)
        check(ask(game, newer) == "refused" and rejected_version(newer.text) == version_note(server.GAME_VERSION), "serwer w innej wersji")
        close(game)
    finally:
        server.PROTOCOL_VERSION = old
    for p in [*probes, nobody, newer]:
        p.close()


def test_versions():
    """0.3.0.29: co gra mówi o serwerze w innej wersji; szukanie nazwy serwera nie zatrzymuje gry."""
    page = siec.GAME_PAGE
    check("nowszą" in version_note("99.0") and "za starą" in version_note("0.3.0.2") and "inną" in version_note("?")
          and all(version_note(v).endswith(page) for v in ("99.0", "0.3.0.2", "?")), "inna wersja: co zrobic i skad pobrac gre")
    check("nowszą" in rejected_version("Inna wersja gry (serwer 99.0)") and page in rejected_version("Inna wersja gry")
          and not rejected_version("Serwer jest pełny") and not rejected_version(None), "powod odmowy serwera: wersja albo cos innego")
    check(AddressSearch("127.0.0.1", 5).addr == ("127.0.0.1", 5), "numer IP znany od razu")
    real, answers = siec.resolve_server, [None, ("127.0.0.1", 7)]

    def slow(host, port):
        time.sleep(0.2)
        return answers.pop(0)
    siec.resolve_server = slow
    try:
        started = time.perf_counter()
        search = AddressSearch("wolna-nazwa", 7)
        search.RETRY = 0.05
        quick = time.perf_counter() - started < 0.1 and search.addr is None and not search.failed
        ended = time.perf_counter() + 5
        while search.addr is None and time.perf_counter() < ended:
            time.sleep(0.01)
        check(quick and search.failed and search.addr == ("127.0.0.1", 7), "nazwa serwera szukana w tle, az sie znajdzie")
    finally:
        siec.resolve_server = real


class QuietPages(http.server.SimpleHTTPRequestHandler):
    """Udawana strona wydań. „/obcy” odsyła na inny komputer."""

    def do_GET(self):
        if self.path.startswith("/obcy/"):
            self.send_response(302)
            self.send_header("Location", "http://localhost:9/" + self.path[6:])
            self.end_headers()
        else:
            super().do_GET()

    def log_message(self, *args):
        pass


def refused(work):
    """Tekst UpdateError, którym kończy się work(), albo "" gdy błędu nie było."""
    try:
        work()
    except aktualizacja.UpdateError as exc:
        return str(exc)
    return ""


def test_update():
    """0.4.0.0: aktualizacja gry z GitHuba, sprawdzona z udawaną stroną wydań."""
    au, root = aktualizacja, tempfile.mkdtemp(dir=TEMP)
    pages = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(QuietPages, directory=root))
    threading.Thread(target=pages.serve_forever, daemon=True).start()
    latest, safe = au.LATEST, au.SAFE
    check(latest == "https://github.com/StaryDooh/MiskiLL/releases/latest/download/" and not refused(lambda: au.check_url(latest))
          and not refused(lambda: au.check_url("https://release-assets.githubusercontent.com/x"))
          and all(refused(lambda u=u: au.check_url(u)) for u in ("http://github.com/x", "https://github.com.zly.pl/x", "https://zlygithubusercontent.com/x",
                                                               "file:///etc/passwd")), "aktualizacja: tylko z GitHuba i tylko https")
    check(au.newer("0.4.0.10", "0.4.0.9") and not au.newer("0.4.0.9", "0.4.0.9") and not au.newer("?", "0.4.0.9") and not au.newer("9.9", "0.4"),
          "aktualizacja: porownanie wersji")
    au.LATEST, au.SAFE = f"http://127.0.0.1:{pages.server_port}/", (("http", "127.0.0.1"),)
    installer = os.urandom(300_000)
    name = "MiskiLL-Instalator-99.0.0.1.exe"
    good = {"wersja": "99.0.0.1", "protokoly": [PROTOCOL_VERSION], "rozmiar": len(installer), "sha256": hashlib.sha256(installer).hexdigest(),
            "zmiany": [{"wersja": "99.0.0.1", "lista": ["Nowa <b>mapa"]}, {"wersja": "0.0.0.1", "lista": ["Stare"]}, 5]}

    def publish(news, data=installer):
        write_file(os.path.join(root, au.NEWS_FILE), json.dumps(news).encode())
        write_file(os.path.join(root, name), data)

    def run():
        up = au.Updater()
        up.news = au.fetch_news()
        up.download()
        wait_for(lambda: up.state != "download")
        return up
    try:
        check("nie ma pliku" in refused(au.fetch_news), "aktualizacja: wydanie bez opisu")
        publish(good)
        news = au.fetch_news()
        check(news["file"] == name and au.changes_since(news) == ["Nowa bmapa"], "aktualizacja: opis nowszej wersji")
        up = au.Updater()
        up.check()
        wait_for(lambda: not up.checking)
        check(up.news == news and up.state == "" and not os.path.exists(os.path.join(au.folder(), name)), "aktualizacja: bez zgody nic nie pobiera")
        up = run()
        with open(up.path, "rb") as f:
            check(up.state == "ready" and f.read() == installer, "aktualizacja: pobrany instalator")
        os.remove(os.path.join(root, name))
        check(run().state == "ready", "aktualizacja: gotowego instalatora nie pobiera drugi raz")
        write_file(up.path, b"podmieniony")
        check(run().state == "failed", "aktualizacja: podmieniony plik na dysku nie jest uzywany")
        states = []
        for data in (installer[:-1], installer + b"x", installer[:-1] + bytes([installer[-1] ^ 1])):
            publish(good, data)
            up = run()
            states.append((up.state, sorted(os.listdir(au.folder()))))
        check(states == [("failed", [name])] * 3 and au.file_sha(os.path.join(au.folder(), name)) != good["sha256"],
              f"aktualizacja: za krotki, za dlugi albo zmieniony instalator {states}")
        write_file(os.path.join(au.folder(), "MiskiLL-Instalator-0.0.0.1.exe"), b"x")
        au.clean_folder()
        check(os.listdir(au.folder()) == [name], "aktualizacja: stare instalatory znikaja")
        for change in ({"wersja": "1"}, {"wersja": "../../1.0.0.0"}, {"wersja": None}, {"rozmiar": 0}, {"rozmiar": True}, {"rozmiar": 10 ** 12}, {"sha256": "A" * 64},
                       {"sha256": None}, {"protokoly": []}, {"protokoly": ["25"]}, {"protokoly": None}):
            publish({**good, **change})
            check("zepsuty" in refused(au.fetch_news), f"aktualizacja: zly opis {change}")
        for data in (b"", b"[]", b"\xff", b"[" * 100_000, b" " * (au.NEWS_LIMIT + 1)):
            write_file(os.path.join(root, au.NEWS_FILE), data)
            check(refused(au.fetch_news), f"aktualizacja: zepsuty plik {data[:5]}")
        publish({**good, "zmiany": "x"})
        check(au.fetch_news()["changes"] == [], "aktualizacja: brak listy zmian nie przeszkadza")
        au.LATEST += "obcy/"
        check("nieznane" in refused(au.fetch_news), "aktualizacja: odeslanie w obce miejsce")
    finally:
        pages.shutdown()
        pages.server_close()
        au.LATEST, au.SAFE = latest, safe
    au.LATEST, au.SAFE = "http://127.0.0.1:9/", (("http", "127.0.0.1"),)
    try:
        check("połączyć" in refused(au.fetch_news), "aktualizacja: brak internetu")
    finally:
        au.LATEST, au.SAFE = latest, safe
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copy(os.path.join(here, "CHANGELOG.md"), root)
    write_file(os.path.join(root, f"MiskiLL-Instalator-{server.GAME_VERSION}.exe"), installer)
    with open(au.save_news(root), "rb") as f:
        news = au.parse_news(f.read())
    check(news["version"] == server.GAME_VERSION and PROTOCOL_VERSION in news["protocols"] and news["sha256"] == good["sha256"]
          and len(news["changes"]) == au.VERSIONS and all(texts for _, texts in news["changes"][:5]), "aktualizacja: opis wydania z CHANGELOG.md")
    # czy serwer wpusci nowsza gre: pyta sie go z protokolem nowej wersji
    game = new_server()
    probes = [ServerProbe("127.0.0.1", game.port, protocol=p) for p in (PROTOCOL_VERSION, PROTOCOL_VERSION + 1)]
    check([ask(game, p) for p in probes] == ["ok", "refused"] and rejected_version(probes[1].text), "aktualizacja: serwer jeszcze niezaktualizowany")
    close(game)
    for p in probes:
        p.close()


def test_bot_prefix():
    """0.4.0.7: „Bot-” mają tylko boty, a dopisanie go nie omija blokady nicków."""
    for name, want in (("BOT-Panda", "Panda"), ("bot Panda", "Panda"), ("_B.o.t_Panda", "Panda"), ("b_o_t-Panda", "Panda"), ("[BOT]Panda", "Panda"),
                       ("Bot-Bot-Panda", "Panda"), ("ВОТ-Panda", "Panda"), ("80T-Panda", "Panda"), ("Bo\u0301t-Panda", "Panda"), ("BOT", ""), ("Bot-", ""),
                       ("Botek", "Botek"), ("Robot", "Robot"), ("Robot-Panda", "Robot-Panda"), ("Boberek", "Boberek"), ("Miś Bot", "Miś Bot"), ("", "")):
        got = settings.strip_bot_prefix(name)
        check(got == want, f"przedrostek „Bot-”: {name!r} -> {got!r}")
    check([settings.normalize({"name": n})["name"] for n in ("BOT-Panda", "Bot-", "Miś")] == ["Panda", "", "Miś"], "„Bot-” z zapisanych ustawien gry znika")
    game = new_server()
    game.banned = server.BanList(os.path.join(tempfile.mkdtemp(dir=TEMP), "nicki.json"))
    game.banned.add("Psotnik")
    for i, (name, enters) in enumerate((("Psotnik", False), ("Bot-Psotnik", False), ("bot psotn1k", False), ("BOT-Panda", True))):
        addr = ("127.0.0.1", 41000 + i)
        game.handle({**hello(game, addr), "name": name}, addr)
        check((addr in game.players) == enters, f"wejscie z nazwa {name!r}: {'wpuszczony' if enters else 'zablokowany'}")
    check(game.players[addr].name == "Panda", "serwer zdejmuje „BOT-” przy wejsciu")
    game.players[addr].renamed_at = -100.0
    say(game, {"t": "name", "name": "BOT-Miodek"}, addr)
    check(game.players[addr].name == "Miodek", "serwer zdejmuje „BOT-” przy zmianie nazwy")
    say(game, {"t": "name", "name": "Bot-Psotnik"}, addr)
    check(addr not in game.players, "zmiana na zablokowany nick z „Bot-” wyrzuca z gry")
    close(game)


def test_admin_names():
    """0.5.5.0: nikt nie udaje administratora ani serwera, a zwykłe nicki z podobnymi literami zostają."""
    bad = {"Administrator": "", "ADMIN Kuba": "Kuba", "AdminKuba": "Kuba", "SuperAdmin": "Super", "Superadministrator": "Super", "4dm1n": "", "A.d.m.i.n": "",
           "_admin_": "", "\u0410dmin": "", "\u0104dmin": "", "M0derator Ola": "Ola", "Serwer": "", "server 1": "", "Bot-Admin": "", "[VIP]Admin": "", "AdBot-min": "AdBot-min"}
    good = ("Badminton", "Badmintonista", "KonradMinecraft", "Konrad Minecraft", "Vlad Miner", "Admirał", "Serwetka", "Radmila", "Magda", "Miś", "Wstydliwy_1")
    wrong = {name: settings.honest_name(name) for name, want in {**bad, **{n: n for n in good}}.items() if settings.honest_name(name) != want}
    check(not wrong, "nicki udajace administratora: " + ascii(wrong))
    rng = random.Random(7)
    names = {settings.honest_name("".join(rng.choices("AaDdMmIi1Nn4 ._-xXsSeErRwWvBboOtTVpP", k=rng.randint(0, 20)))) for _ in range(20000)}
    check(all(settings.honest_name(n) == n == settings.strip_admin_word(n) for n in names), "20000 losowych nickow: po oczyszczeniu nic juz nie udaje")
    game = new_server()
    said = []
    game.log = said.append
    addr = ("10.0.0.9", 5000)
    game.handle({**hello(game, addr), "name": "Administrator"}, addr)
    p = game.players[addr]
    check(p.name.startswith("Wstydliwy") and any("nie wolno udawać" in line for line in said), f"serwer nie wpuszcza jako Administrator: {p.name}")
    p.renamed_at = -100.0
    say(game, {"t": "name", "name": "Admin Jan"}, addr)
    check(p.name == "Jan", "ani po zmianie nazwy w grze")
    close(game)


def test_server_name():
    """0.3.0.24: nazwa serwera w serwer.cfg (pusta = losowa, zapisana na stałe) i w grze, także bez hasła i na pełnym serwerze."""
    folder = tempfile.mkdtemp(dir=TEMP)
    path = os.path.join(folder, "nazwa.cfg")
    names = []
    for text in (None, 'boty "3"\n', '// moje\nnazwa ""\nboty "3"\n', 'nazwa\n', 'nazwa "<>"\n'):
        if os.path.exists(path):
            os.remove(path)
        if text is not None:
            write_file(path, text.encode("utf-8"))
        first, again = ServerConfig(path).load()["nazwa"], ServerConfig(path).load()["nazwa"]
        with open(path, encoding="utf-8") as f:
            saved = f.read()
        check(re.fullmatch("[A-Za-z]{8}", first) and first == again and saved.count(f'nazwa "{first}"') == 1
              and (text is None or "boty" not in text or 'boty "3"' in saved), f"losowa nazwa serwera zostaje w pliku ({text!r} -> {first})")
        names.append(first)
    check(len(set(names)) == len(names), "kazdy serwer losuje inna nazwe")
    write_file(path, 'nazwa " Miodowa <red>Dolina u Kuby i Zosi "\n'.encode("utf-8"))
    name = ServerConfig(path).load()["nazwa"]
    check(name == "Miodowa redDolina u Kuby", f"nazwa serwera: bez znacznikow i nie za dluga ({name})")

    game = server.GameServer(free_port(), mapa.builtin_map(), MODE_CTF, password="x", max_players=1, name="Miodowa Dolina")
    game.log = lambda text: None
    good, bad = ServerProbe("127.0.0.1", game.port, "x"), ServerProbe("127.0.0.1", game.port)
    states = ask(game, good), ask(game, bad)
    check(states == ("ok", "password") and good.name == bad.name == "Miodowa Dolina", "nazwa na liscie zapamietanych serwerow")
    game.handle({**hello(game), "pw": password_proof(password_key("x"), game.token(PLAYER))}, PLAYER)
    fresh = ServerProbe("127.0.0.1", game.port, "x")
    check(ask(game, fresh) == "ok" and "pełny" in fresh.text and fresh.name == "Miodowa Dolina", "nazwa pelnego serwera")
    close(game)
    check(ask(None, good) == "off" and good.name == "Miodowa Dolina", "nazwa zostaje, gdy serwer przestaje odpowiadac")
    game = new_server()
    plain = ServerProbe("127.0.0.1", game.port)
    check(ask(game, plain) == "ok" and plain.name == "", "serwer bez nazwy (starsza wersja)")
    close(game)
    for p in (good, bad, fresh, plain):
        p.close()
    beacon = siec.beacon_message("a", 27960, 5, MODE_CTF, "Las", "POKOJ", name="Miodowa <b>")
    new = siec.parse_beacon(beacon, ("1.2.3.4", 5), 0.0)
    del beacon["srv"]
    old = siec.parse_beacon(beacon, ("1.2.3.4", 5), 0.0)
    check(siec.server_label(new).startswith("Miodowa b – POKOJ – Las") and siec.server_label(old).startswith("POKOJ – Las"),
          "nazwa w sieci lokalnej, takze serwer bez nazwy")


def test_saved_servers():
    """0.3.0.18: lista zapamiętanych serwerów w ustawieniach."""
    old = settings.normalize({"server_address": "83.0.0.1:28000", "last_server": "x:1", "passwords": {"83.0.0.1:28000": "a"}})
    check(old["servers"] == ["83.0.0.1:28000"] and old["passwords"] == {"83.0.0.1:28000": "a"} and "server_address" not in old,
          "adres z 0.3.0.17 przechodzi na liste")
    check(settings.normalize({"servers": [], "server_address": "a:1"})["servers"] == [], "usuniety serwer nie wraca")
    bad = settings.normalize({"servers": [None, 5, "a", "a:", ":5", "a:0", "a:99999", "<b>:5", "a:b:5", "dobry.pl:5", "dobry.pl:5"]})
    check(bad["servers"] == ["dobry.pl:5"], f"zepsuta lista serwerow {bad['servers']}")
    many = settings.normalize({"servers": [f"s{i}:1" for i in range(30)],
                               "passwords": {f"{n}{i}:1": "h" for n in "sx" for i in range(40)}})["passwords"]
    check(all(f"s{i}:1" in many for i in range(30)) and len(many) == 60, "hasla serwerow z listy nie znikaja")


def test_trust():
    """0.3.0.17: luneta i cofanie strzału według serwera, nick raz na 5 s."""
    run = Runner()
    try:
        game, p = run.game, run.bear
        p.owned.add(server.WEAPON_SNIPER)
        p.ammo[server.WEAPON_SNIPER] = 5
        run.send(p.x, p.y, w=server.WEAPON_SNIPER, zm=1)
        first = p.zoom
        run.send(p.x, p.y, w=server.WEAPON_SNIPER, zm=1)
        second = p.zoom
        p.last_fire[server.WEAPON_SNIPER] = run.now
        run.send(p.x, p.y, w=server.WEAPON_SNIPER, zm=1)
        check(not first and second and not p.zoom, "luneta: nie od razu ze strzalem i nie w czasie przeladowania")

        other = ("10.0.0.2", 5000)
        game.handle({**hello(game, other), "name": "Cel"}, other)
        target = game.players[other]
        game.history = [(100 + i, {target.id: (10.0 + i * 0.1, 5.0, 0.0, True)}) for i in range(16)]
        run.out.clear()
        game.measure_lag(p, run.now)
        ping = next(m for m, _, _ in run.out if m.get("t") == "ping")
        run.now += 0.02
        say(game, {"t": "pong", "n": ping["n"] + 1}, PLAYER)
        say(game, {"t": "pong", "n": ping["n"]}, PLAYER)
        check(len(p.lags) == 1 and abs(p.lags[0] - 0.02) < 1e-6, "serwer mierzy opoznienie gracza")
        near = game.rewind_positions(p, 115 - 4)[target.id][0]
        old = game.rewind_positions(p, 115 - 9)[target.id][0]
        check(abs(near - 11.1) < 1e-6 and abs(old - (11.5 - 0.66)) < 1e-6, "cofanie strzalu tylko o zmierzone opoznienie (0,02 s) i zapas")
        p.lags.append(0.24)                          # 200 ms i nierówne pakiety: gra rysuje obraz sprzed 10 ticków
        far = game.rewind_positions(p, 115 - 10)[target.id][0]
        late = game.rewind_positions(p, 115 - 14)[target.id][0]
        check(abs(far - 10.5) < 1e-6 and abs(late - 10.3) < 1e-6 and game.rewind_positions(p, 115 - 500) is None,
              "strzal przy opoznieniu 200 ms trafia tam, gdzie gracz widzial misia (najdalej 0,4 s wstecz)")

        for i in range(300):
            say(game, {"t": "name", "name": f"Nick{i}"}, PLAYER)
        early, events = p.name, len(game.events)
        run.now += server.RENAME_EVERY + 0.1
        game.rename_waiting(p, run.now)
        check(early == "Nick0" and p.name == "Nick299" and events < 5, "300 zmian nicku naraz: pierwsza od razu, ostatnia po 5 s")
    finally:
        run.close()


def test_old_log():
    """0.3.0.17: dziennik serwera (są w nim adresy IP) nie leży dłużej niż dwa razy LOG_DAYS dni."""
    folder = tempfile.mkdtemp(dir=TEMP)
    path = os.path.join(folder, "stary.log")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n===== 2020-01-01 10:00:00 Serwer\nstary wpis\n")
    code = f"import settings; settings.settings_dir = lambda: {folder!r}; import dziennik; dziennik.setup('stary'); dziennik.tidy(7); print('nowy wpis'); dziennik.tidy(7)"
    subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=30, cwd=os.path.dirname(os.path.abspath(__file__)))
    old = os.path.join(folder, "stary.1.log")
    with open(path, encoding="utf-8") as f:
        text = f.read()
    ok = os.path.isfile(old) and "nowy wpis" in text and "stary wpis" not in text
    os.utime(old, (0, 0))
    subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=30, cwd=os.path.dirname(os.path.abspath(__file__)))
    check(ok and not os.path.exists(old), "za stary dziennik zaczyna sie od nowa, a poprzedni znika")


def test_log_size():
    """0.3.0.28: dziennik nie rośnie bez końca, także gdy piszą do niego dwa programy naraz; nic innego w folderze nie przybywa."""
    folder = tempfile.mkdtemp(dir=TEMP)
    code = ("import settings, sys; settings.use_data_dir(sys.argv[1]); import dziennik; sys.stdout = None; "
            "dziennik.setup('duzy', max_bytes=20000)\nfor i in range(4000): print(sys.argv[2], i, 'x' * 80)")
    root = os.path.dirname(os.path.abspath(__file__))
    writers = [subprocess.Popen([sys.executable, "-c", code, folder, name], cwd=root, stderr=subprocess.DEVNULL) for name in ("A", "B")]
    biggest = 0
    while any(w.poll() is None for w in writers):
        biggest = max(biggest, sum(size_of(os.path.join(folder, name)) for name in os.listdir(folder)))
        time.sleep(0.002)
    codes = [w.wait(30) for w in writers]
    files = sorted(os.listdir(folder))
    biggest = max(biggest, sum(size_of(os.path.join(folder, name)) for name in files))
    check(codes == [0, 0] and set(files) <= {"duzy.1.log", "duzy.log"} and 10000 < biggest < 45000,
          f"dziennik: dwa programy wypisaly 700 KB, na dysku najwyzej {biggest} B (limit 2 x 20000) {files} {codes}")


def size_of(path):
    try:
        return os.path.getsize(path)
    except OSError:                                # plik właśnie zmienił nazwę
        return 0


def test_data_dir():
    """0.3.0.28: --dane – dwa serwery na jednym komputerze mają osobne ustawienia, blokady, wyniki i dzienniki."""
    home = tempfile.mkdtemp(dir=TEMP)
    env = {**os.environ, "HOME": home, "APPDATA": home, "XDG_CONFIG_HOME": os.path.join(home, "zwykle"),
           "MISKI_MAPY": os.path.join(home, "mapy"), "PYTHONUTF8": "1", "PYTHONUNBUFFERED": "1"}
    script = os.path.abspath(server.__file__)
    servers, folders = [], [os.path.join(home, name) for name in ("pierwszy", "drugi serwer")]
    ports = []
    for i, folder in enumerate(folders):
        ports.append(free_port())
        os.makedirs(folder)
        write_file(os.path.join(folder, "serwer.cfg"), f'port "{ports[i]}"\nnazwa "Serwer {i}"\nadres "127.0.0.1"\n')
        servers.append(subprocess.Popen([sys.executable, script, "--konsola", "--dane", folder], env=env, cwd=home,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding="utf-8"))
    logs = [os.path.join(folder, "serwer.log") for folder in folders]

    def log(i):
        try:
            with open(logs[i], encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""
    try:
        ready = wait_for(lambda: all("Miejsca dla ludzi" in log(i) for i in (0, 1)), 20)
        again = subprocess.run([sys.executable, script, "--konsola", "--dane", os.path.join(home, "trzeci"), "--port", str(ports[0])],
                               env=env, stdin=subprocess.DEVNULL, capture_output=True, encoding="utf-8", timeout=20)
    finally:
        for process in servers:
            process.terminate()
        for process in servers:
            process.communicate(timeout=20)
    own = all(f"Nazwa serwera: Serwer {i}" in log(i) and f"Serwer {1 - i}" not in log(i) for i in (0, 1))
    check(ready and own and not os.path.exists(os.path.join(home, "zwykle")) and not os.path.exists(os.path.join(home, "MiskiLL")),
          f"--dane: dwa serwery, kazdy ze swoim dziennikiem i ustawieniami, nic w zwyklym folderze {sorted(os.listdir(home))}")
    check(again.returncode == 1 and "Traceback" not in again.stdout + again.stderr and str(ports[0]) in again.stdout,
          "--dane: drugi serwer na zajetym porcie konczy sie zrozumialym komunikatem")
    code = ("import settings, sys; settings.use_data_dir(sys.argv[1]); import server\n"
            "server.BanList().add(sys.argv[2]); server.IpBanList().add('203.0.113.7')")
    for folder, nick in zip(folders, ("Psotnik", "Urwis")):
        subprocess.run([sys.executable, "-c", code, folder, nick], env=env, cwd=os.path.dirname(script), capture_output=True, timeout=20)
    names = [server.BanList(os.path.join(folder, "zablokowane.json")).names for folder in folders]
    check(names == [["Psotnik"], ["Urwis"]] and all(os.path.isfile(os.path.join(f, "zablokowane_ip.json")) for f in folders),
          f"--dane: osobne blokady {names}")
    busy = os.path.join(home, "plik")
    write_file(busy, "to nie folder")
    out = subprocess.run([sys.executable, script, "--konsola", "--dane", busy], env=env, stdin=subprocess.DEVNULL, capture_output=True,
                         encoding="utf-8", timeout=20)
    check(out.returncode == 1 and "--dane" in out.stdout and "Traceback" not in out.stderr, "--dane: zly folder = zrozumialy komunikat")


def test_announce():
    """0.3.0.28: rozglaszaj nie – serwer przyjmuje graczy z sieci, ale się w niej nie ogłasza."""
    said, port = [], free_port()
    with contextlib.redirect_stdout(io.StringIO()):
        game = server.GameServer(port, mapa.builtin_map(), MODE_CTF, announce=False, log_fn=said.append)
        game.start()
        game.send_beacon(0.0)
    check(game.sock.getsockname()[0] == "0.0.0.0" and not game.beacon_targets and any("rozglaszaj" in line for line in said),
          "rozglaszaj nie: serwer otwarty, ale sie nie oglasza")
    close(game)
    check(BY_NAME["rozglaszaj"].default is True and ServerConfig.parse_text('rozglaszaj "nie"\n')[0].get("rozglaszaj") is False, "rozglaszaj: domyslnie tak, w pliku tak albo nie")


def test_address():
    """0.3.0.16: --adres 127.0.0.1 zamyka serwer na sieć: słucha tylko u siebie i się nie rozgłasza."""
    port = free_port()
    with contextlib.redirect_stdout(io.StringIO()):
        game = server.GameServer(port, mapa.builtin_map(), MODE_CTF, address="127.0.0.1")
        game.send_beacon(0.0)
    check(game.sock.getsockname() == ("127.0.0.1", port) and not game.beacon_targets, "--adres 127.0.0.1: tylko ten komputer")
    close(game)
    game = new_server()
    game.send_beacon(0.0)
    check(game.sock.getsockname()[0] == "0.0.0.0" and "255.255.255.255" in game.beacon_targets, "bez --adres: cala siec")
    close(game)


def test_packages():
    """0.3.0.16: serwer rozpakowany z paczki (same jej pliki, bez reszty repozytorium) startuje i wpuszcza gracza."""
    root = os.path.dirname(os.path.abspath(__file__))
    script = os.path.join(root, "serwer", "buduj_paczki.py")
    if not os.path.isfile(script):
        print("[--]   paczki serwera: pominiete (brak folderu serwer)")
        return
    spec = importlib.util.spec_from_file_location("buduj_paczki", script)
    packer = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(packer)
    for system, (_folder, newline) in packer.SYSTEMS.items():
        target = os.path.join(TEMP, "paczka-" + system)
        os.makedirs(target)
        with zipfile.ZipFile(packer.build(system, "test", target)) as z:
            names = z.namelist()
            good = all((b"\r\n" in z.read(n)) == (newline == "\r\n") for n in names)
            z.extractall(target)
        good = good and not any(n.endswith(("client.py", "serwer_okno.py", ".png", ".wav")) for n in names)
        code, got = stop_console_server(getattr(signal, "CTRL_BREAK_EVENT", signal.SIGTERM), ("--konsola", "--adres", "127.0.0.1"),
                                        script=os.path.join(target, packer.FOLDER, "server.py"))
        check(good and code == 0 and "restart" in got, f"paczka serwera {system}: {len(names)} plikow, serwer startuje (kod {code})")


def test_closed_at_first():
    """0.3.0.17: serwer z paczki jest zamknięty, dopóki właściciel sam nie ustawi adresu; aktualizacja tego nie zmienia."""
    folder = tempfile.mkdtemp(dir=TEMP)
    results = []
    for i, text in enumerate((None, 'boty "3"\n', 'boty "3"\nadres ""\n', 'adres "10.0.0.7"\nrozglaszaj "tak"\n', "adres\n")):
        path = os.path.join(folder, f"{i}.cfg")
        if text is not None:
            write_file(path, text.encode("utf-16" if i == 1 else "utf-8"))
        ServerConfig(path).closed_at_first()
        cfg = ServerConfig(path).closed_at_first().read()
        results.append((cfg["adres"], cfg["boty"], cfg["rozglaszaj"]))
    check(results == [("127.0.0.1", 6, False), ("127.0.0.1", 3, False), ("", 3, False), ("10.0.0.7", 6, True), ("", 6, False)], f"paczka: na poczatku zamkniety, potem wybor wlasciciela {results}")


def test_package_setup():
    """0.5.3.0: instalator paczki pyta o wspólną listę tylko raz; Enter i brak klawiatury = tak, a serwer dalej jest zamknięty."""
    class Keyboard(io.StringIO):
        def isatty(self):
            return True

    folder, results, real = tempfile.mkdtemp(dir=TEMP), [], sys.stdin
    cases = ((None, "\n"), (None, "co?\nN\n"), ('adres ""\nboty "3"\n', "nie\n"), ('adres ""\nlista_internet "nie"\n', "t\n"), ('adres ""\n', None))
    try:
        for i, (text, keys) in enumerate(cases):
            path = os.path.join(folder, f"{i}.cfg")
            if text is not None:
                write_file(path, text)
            sys.stdin = io.StringIO("nie\n") if keys is None else Keyboard(keys)
            with contextlib.redirect_stdout(io.StringIO()) as said:
                serwer_cfg.package_setup(path)
                asked = "Cloudflare" in said.getvalue()
                sys.stdin = Keyboard("n\n")
                serwer_cfg.package_setup(path)              # następna aktualizacja o nic już nie pyta
            cfg = ServerConfig(path).load()
            results.append((cfg["adres"], cfg["lista_internet"], asked))
    finally:
        sys.stdin = real
    check(results == [("127.0.0.1", True, True), ("127.0.0.1", False, True), ("", False, True), ("", False, False), ("", True, True)],
          f"paczka: pytanie o wspolna liste {results}")
    path = os.path.join(folder, "okno.cfg")
    ServerConfig(path).load()
    ServerConfig(path).load()
    with open(path, encoding="utf-8") as f:
        check("lista_internet" not in f.read(), "serwer z oknem nie dopisuje do pliku ustawienia listy")


class ListPages(http.server.BaseHTTPRequestHandler):
    """Udawany GitHub (/adres) i spis (/spis/lista, /spis/zglos)."""
    answers, reports = {}, []

    def do_GET(self):
        if self.command == "POST":
            self.reports.append((self.path, json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        status, body = self.answers.get(self.path, (404, b""))
        self.send_response(status)
        self.send_header("Location", "/adres")
        self.end_headers()
        with contextlib.suppress(OSError):
            self.wfile.write(body)

    do_POST = do_GET

    def log_message(self, *args):
        pass


@contextlib.contextmanager
def list_pages():
    """Moduł spis łączy się z udawaną stroną zamiast z internetem (bez TLS; prawdziwe połączenie sprawdza się osobno)."""
    web = http.server.ThreadingHTTPServer(("127.0.0.1", 0), ListPages)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    real = spis.IPv4Connection, spis.ADDRESS_FILE
    spis.IPv4Connection = lambda _host, _port, timeout, source_address, context: http.client.HTTPConnection(
        "127.0.0.1", web.server_port, timeout=timeout, source_address=source_address)
    spis.ADDRESS_FILE = "https://pliki.test/adres"
    ListPages.answers, ListPages.reports = {"/adres": (200, b'{"adres": "https://spis.test/spis"}')}, []
    try:
        yield ListPages.answers
    finally:
        spis.IPv4Connection, spis.ADDRESS_FILE = real
        web.shutdown()
        web.server_close()


def test_public_list():
    """0.5.3.0: lista dla gry – tylko publiczne adresy, zły spis niczego nie psuje, a ostatnia lista zostaje na dysku."""
    bad = ["192.168.1.5:27960", "127.0.0.1:27960", "10.0.0.1:27960", "0.0.0.0:1", "224.0.0.1:27960", "gra.example:27960", "8.8.8.8", "8.8.8.8:0", "8.8.8.8:27961",
           "8.8.8.8:99999", "<red>:1", "[::1]:27960", "2001:db8::1:27960", 7, None, ["8.8.8.8:1"], {}]
    check(spis.parse_list({"serwery": [*bad, "8.8.8.8:27960", "8.8.8.8:027960", "1.1.1.1:5"]}) == ["8.8.8.8:27960", "1.1.1.1:5"], "lista z internetu: tylko publiczne adresy IPv4")
    check(all(spis.parse_list(d) == [] for d in (None, [], {}, {"serwery": 5}, {"serwery": "8.8.8.8:1"})), "lista z internetu: zepsuta = pusta")
    check(len(spis.parse_list({"serwery": [f"8.8.{i // 250}.{i % 250}:27960" for i in range(900)]})) == spis.LISTED, "lista z internetu: ma limit")
    for url in ("http://a.pl", "https://", "https://a.pl@b.pl", "https://a.pl/?x", "ftp://a.pl", "https://a.pl:99999", "https://a .pl", 5, "https://" + "a" * 300):
        try:
            spis.check_url(url)
            check(False, f"zly adres spisu przyjety: {str(url)[:40]}")
        except spis.ListError:
            pass

    def load(public):
        public.asked = server.clock() - spis.FRESH
        public.refresh()
        ended = time.perf_counter() + 5
        while public.busy and time.perf_counter() < ended:
            time.sleep(0.01)
        return public.state, public.servers

    with list_pages() as answers, contextlib.redirect_stdout(io.StringIO()):
        answers["/spis/lista"] = (200, b'{"serwery": ["8.8.8.8:27960"]}')
        good = load(spis.PublicList())
        results = []
        for answer in ((503, b'{"blad": "Spis chwilowo nie dziala."}'), (200, b"<html>"), (200, b"[" * 60000), (200, b" " * 200000), (302, b"")):
            answers["/spis/lista"] = answer
            results.append(load(spis.PublicList()))
        answers["/adres"] = (200, b'{"adres": ""}')
        none = load(spis.PublicList())
        del answers["/adres"]                               # pliku z adresem nie ma jeszcze na GitHubie
        missing = load(spis.PublicList())
    check(good == ("ok", ["8.8.8.8:27960"]) and results == [("old", ["8.8.8.8:27960"])] * 5, f"lista z internetu: przy awarii zostaje ostatnia {good} {results}")
    check(none == missing == ("none", []), "lista z internetu: spis jeszcze nie dziala")


def test_listing():
    """0.5.3.0: do spisu zgłasza się tylko serwer otwarty, którego administrator tego chce; awaria spisu nie zasypuje dziennika."""
    said = []
    with list_pages() as answers:
        answers["/spis/zglos"] = (200, b'{"ip": "8.8.8.8", "port": 5}')
        reporter = spis.Reporter(5, "127.0.0.1", said.append)
        waits = [reporter.report(), reporter.report()]
        check(waits == [spis.REPORT_EVERY] * 2 and ListPages.reports == [("/spis/zglos", {"port": 5})] * 2 and len(said) == 1 and "8.8.8.8:5" in said[0], f"zgloszenie serwera do spisu {said}")
        answers["/spis/zglos"] = (503, b'{"blad": "Spis chwilowo nie dziala."}')
        waits = [reporter.report() for _ in range(8)]
        check(waits[:3] == [60, 120, 240] and waits[-1] == spis.RETRY_LAST and len(said) == 2, f"awaria spisu: coraz rzadsze proby, jeden wpis {waits}")
        answers["/adres"] = (200, b'{"adres": ""}')
        check(reporter.report() == spis.NO_LIST_WAIT and len(said) == 3, "spis jeszcze nie dziala: pytanie co godzine")
        reporter.close()
    made, real = [], spis.Reporter
    spis.Reporter = lambda *args: made.append(args) or reporter
    try:
        args = argparse.Namespace(port=0, adres="", config=ServerConfig(os.path.join(TEMP, "lista.cfg")))
        with contextlib.redirect_stdout(io.StringIO()):
            host = server.RemoteHost(args, threading.Event())
            for address, wanted in (("", True), ("", False), ("127.0.0.1", True)):
                args.port, args.adres = free_port(), address
                host.start_game({**serwer_cfg.DEFAULTS, "adres": address, "lista_internet": wanted}, mapa.builtin_map())
                close(host.game)
    finally:
        spis.Reporter = real
    check(len(made) == 1 and not serwer_cfg.DEFAULTS["lista_internet"], f"zglasza sie tylko otwarty serwer z lista_internet tak ({len(made)})")


ADMIN, SECRET = "szef", "tajne-haslo-ąę-123"


def admin_error(*args, **data):
    """Opis błędu, z jakim kończy się polecenie administratora ("" = udało się)."""
    try:
        zarzadzanie.call(*args, **data)
    except zarzadzanie.AdminError as exc:
        return str(exc)
    return ""


def test_admin_login():
    """Kto nie zna hasła, nic nie zrobi; podstawiony serwer nie dostaje polecenia; po kilku złych hasłach jest przerwa."""
    done, logs = [], []
    port = free_port()
    admin = zarzadzanie.AdminServer(port, "127.0.0.1", ADMIN, SECRET, lambda *args: done.append(args) or {"ok": 1}, logs.append)
    here = ("127.0.0.1", port)
    ok = zarzadzanie.call(*here, ADMIN, SECRET, "stan") == {"ok": 1} and len(done) == 1
    # inny serwer na tym samym komputerze nie zna hasła; przekazanie dowodu dalej też nic nie daje (inny certyfikat)
    fake_port = free_port()
    fake = zarzadzanie.AdminServer(fake_port, "127.0.0.1", ADMIN, "zupelnie-inne-haslo", lambda *args: done.append(args) or {}, logs.append)
    fake._check_login = lambda sock, ip: relay(sock, here)
    text = admin_error("127.0.0.1", fake_port, ADMIN, SECRET, "restart")
    check(ok and len(done) == 1 and "Zły login" in text, f"administrator: dowod przekazany przez podstawiony serwer nie dziala ({text[:40]})")
    fake._check_login = lambda sock, ip: (zarzadzanie.send_message(sock, {"t": "miski-admin", "v": 1, "gra": "", "sol": "00", "liczba": "00"}),
                                          zarzadzanie.receive_message(sock, 4096), zarzadzanie.send_message(sock, {"dowod": "ą"}), True)[-1]
    text = admin_error("127.0.0.1", fake_port, ADMIN, SECRET, "restart")
    check(len(done) == 1 and "nie jest Twój serwer" in text, "administrator: serwer, ktory nie zna hasla, nie dostaje polecenia")
    fake.close()
    # smieci zamiast TLS i zawieszone polaczenia nie blokuja administratora z innego adresu
    for data in (b"GET / HTTP/1.0\r\n\r\n", b"", b"\x16\x03\x01" + b"\xff" * 500):
        with socket.create_connection(here, timeout=3) as sock:
            sock.sendall(data)
    time.sleep(0.3)
    # 0.5.5.0: po złym haśle coraz dłuższa przerwa, w której nie wchodzi nawet dobre hasło, a próby się nie liczą
    admin.wrong.clear()                              # przekazany dowód też był złym hasłem
    pauses, waits = [], []
    for who in ((ADMIN, "zle-haslo-zle-haslo"), ("inny", SECRET)) * 4:
        texts = admin_error(*here, *who, "stan"), admin_error(*here, ADMIN, SECRET, "stan"), admin_error(*here, *who, "stan")
        pauses.append(round(admin.wrong["127.0.0.1"][1] - time.monotonic(), -1))
        waits.append("Zły login" in texts[0] and all("Po złym haśle trzeba poczekać" in t for t in texts[1:]) and texts[0].split("za ")[1])
        admin.wrong["127.0.0.1"][1] = time.monotonic()
    check(pauses == [30, 30, 300, 300, 300, 86400, 86400, 86400] and waits == ["30 s."] * 2 + ["5 min."] * 3 + ["24 godz."] * 3,
          f"administrator: przerwy po zlym hasle {pauses} {waits}")
    check(len(done) == 1 and not any(SECRET in line for line in logs) and sum("nieudane logowanie z 127.0.0.1" in line for line in logs) == 9,
          "administrator: w przerwie nic nie wykonuje i nie zasypuje dziennika, hasla tam nie ma")
    check(admin_error(*here, ADMIN, SECRET, "stan") == "" and not admin.wrong and wait_for(lambda: not admin.guests, 3),
          "administrator: po przerwie znowu wchodzi, licznik od zera, polaczenia zamkniete")
    for i in range(zarzadzanie.WRONG_MEMORY + 50):
        admin._count_wrong(f"ip{i}")
    check(len(admin.wrong) == zarzadzanie.WRONG_MEMORY and f"ip{i}" in admin.wrong, "administrator: pamiec zlych hasel nie rosnie bez konca")
    admin.wrong.clear()
    test_admin_crowd(admin, here)
    admin.close()
    problems = [zarzadzanie.login_problem(*pair) for pair in (("", ""), ("a", ""), ("", SECRET), ("a", "krotkie"), ("a", zarzadzanie.HIDDEN_PASSWORD), (ADMIN, SECRET))]
    check(problems[0] is None and problems[-1] == "" and all(problems[1:-1]), "administrator: bez loginu albo z krotkim haslem wylaczone")
    hidden = zarzadzanie.hide_admin_password(f'admin_haslo "{SECRET}"\n// admin_haslo={SECRET}\n  ADMIN_HASLO\t{SECRET}\n#; admin_haslo"{SECRET}" // x\nhaslo "gra"')
    check(SECRET not in hidden and hidden.endswith('haslo "gra"'), "administrator: pobrany serwer.cfg nie ma hasla administratora")


def test_admin_crowd(admin, here):
    """0.5.5.0: obce połączenia, które się nie logują, nie zamykają drogi administratorowi. Adresy 127.0.x.y udają obce komputery."""
    end, threads, made = time.monotonic() + 6, [], [0]

    def hold(ip, tls):
        while time.monotonic() < end:
            with contextlib.suppress(OSError), socket.socket() as sock:
                sock.settimeout(8)
                sock.bind((ip, 0))
                sock.connect(here)
                made[0] += 1
                if tls:                              # dokańcza powitanie TLS i dopiero wtedy milczy
                    context = zarzadzanie.ssl.SSLContext(zarzadzanie.ssl.PROTOCOL_TLS_CLIENT)
                    context.check_hostname, context.verify_mode = False, zarzadzanie.ssl.CERT_NONE
                    sock = context.wrap_socket(sock)
                    zarzadzanie.receive_message(sock, 4096)
                sock.recv(1)
            time.sleep(0.02)
    admin.friends.clear()
    for i in range(120):                             # 40 komputerów po 3 połączenia, czyli więcej niż miejsc
        threads.append(threading.Thread(target=hold, args=(f"127.0.{2 + i % 2}.{1 + i // 3}", i % 4 == 0), daemon=True))
        threads[-1].start()
    time.sleep(1.5)
    full, results = len(admin.guests), []
    while time.monotonic() < end - 0.5:
        admin.friends.clear()                        # za każdym razem jak pierwsze logowanie
        results.append(admin_error(*here, ADMIN, SECRET, "stan"))
        time.sleep(0.1)
    check(full >= zarzadzanie.WAITING - 8 and len(results) >= 5 and not any(results),
          f"administrator: wchodzi, gdy obcy zajmuja miejsca ({full} miejsc, {made[0]} polaczen): {len(results) - sum(map(bool, results))} z {len(results)} prob")
    for thread in threads:
        thread.join(10)
    check(bool(wait_for(lambda: not admin.guests, zarzadzanie.LOGIN_TIME + 3)), "administrator: milczace polaczenia same znikaja")


def relay(sock, target):
    """Podstawiony serwer: przekazuje logowanie administratora prawdziwemu serwerowi."""
    context = zarzadzanie.ssl.SSLContext(zarzadzanie.ssl.PROTOCOL_TLS_CLIENT)
    context.check_hostname, context.verify_mode = False, zarzadzanie.ssl.CERT_NONE
    with context.wrap_socket(socket.create_connection(target, timeout=5)) as real:
        zarzadzanie.send_message(sock, zarzadzanie.receive_message(real, 4096))
        zarzadzanie.send_message(real, zarzadzanie.receive_message(sock, 4096))
        answer = zarzadzanie.receive_message(real, 4096)
    zarzadzanie.send_message(sock, answer)
    return "blad" not in answer


@contextlib.contextmanager
def console_server(text):
    """Prawdziwy serwer w konsoli z takim serwer.cfg i własnym folderem na wszystko. Daje (port, folder)."""
    port, folder = free_port(), tempfile.mkdtemp(dir=TEMP)
    path = os.path.join(folder, "serwer.cfg")
    write_file(path, f'// moj serwer\nport "{port}"\nadres "127.0.0.1"\n{text}')
    env = {**os.environ, "APPDATA": folder, "XDG_CONFIG_HOME": folder, "MISKI_MAPY": os.path.join(folder, "mapy"), "PYTHONUTF8": "1"}
    with open(os.path.join(folder, "wyjscie.txt"), "wb") as out:
        process = subprocess.Popen([sys.executable, os.path.abspath(server.__file__), "--konsola", "--cfg", path], env=env,
                                   stdin=subprocess.DEVNULL, stdout=out, stderr=out)
    try:
        yield port, folder
    finally:
        process.terminate()
        process.wait(10)


def wait_for(test, seconds=20):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        with contextlib.suppress(zarzadzanie.AdminError):
            result = test()
            if result:
                return result
        time.sleep(0.2)
    return None


def test_console_memory():
    """0.5.0.5: login i hasło konsoli w grze zapamiętane na zaufanym komputerze, osobno dla każdego serwera."""
    old, one, two = settings._data_dir, ("203.0.113.10", 27960), ("203.0.113.10", 27970)
    settings.use_data_dir(tempfile.mkdtemp(dir=TEMP))
    try:
        path = sejf.console_path()
        check(sejf.console_login(one) is None and not sejf.forget_console(one) and not os.path.exists(path), "konsola: bez remember nic nie jest zapisane")
        sejf.remember_console(one, ADMIN, SECRET)
        sejf.remember_console(two, "inny", SECRET + "2")
        sejf.remember_console(one, "nowy login", SECRET)
        private = sys.platform == "win32" or os.stat(path).st_mode & 0o777 == 0o600
        check((sejf.console_login(one), sejf.console_login(two)) == (("nowy login", SECRET), ("inny", SECRET + "2")) and private,
              "konsola: kazdy serwer ma swoj login i haslo, plik czyta tylko wlasciciel")
        first = sejf.forget_console(one), sejf.console_login(one), sejf.console_login(two)
        last = sejf.forget_console(two), os.path.exists(path)
        check(first == (True, None, ("inny", SECRET + "2")) and last == (True, False), "konsola: logout kasuje dane tylko tego serwera, z ostatnim znika plik")
        broken = []
        for text in ("{", "[]", json.dumps({"203.0.113.10:27960": 5}), json.dumps({"203.0.113.10:27960": {"login": ADMIN, "haslo": {}}})):
            write_file(path, text)
            broken.append(sejf.console_login(one))
        sejf.remember_console(one, ADMIN, SECRET)
        check(broken == [None] * 4 and sejf.console_login(one) == (ADMIN, SECRET), "konsola: zepsuty plik = pytanie o login, potem zapis dziala")
    finally:
        settings._data_dir = old


def test_remote():
    """Cała droga na prawdziwym serwerze: ustawienia, mapy i restart, bez utraty dostępu."""
    with console_server(f'admin_login "{ADMIN}"\nadmin_haslo "{SECRET}"\nhaslo "dla-graczy"\nboty "4"\n') as (port, folder):
        def ask(command, **data):
            return zarzadzanie.call("127.0.0.1", port, ADMIN, SECRET, command, **data)

        def fails(command, **data):
            return admin_error("127.0.0.1", port, ADMIN, SECRET, command, **data)
        path = os.path.join(folder, "serwer.cfg")
        first = wait_for(lambda: ask("stan"))
        if not first:
            with open(os.path.join(folder, "wyjscie.txt"), encoding="utf-8") as f:
                check(False, "zdalny serwer nie wstal: " + f.read()[-600:])
            return
        text = ask("ustawienia")["tekst"]
        check("// moj serwer" in text and SECRET not in text and 'haslo "dla-graczy"' in text, "zdalnie: pobrany serwer.cfg")
        # mapy: dobra, zepsuta, z podstępną nazwą, podmiana
        good = json.dumps({**mapa.builtin_map().to_dict(), "name": "Zdalna"}, ensure_ascii=False)
        got = ask("wgraj_mape", nazwa="..\\..\\../Moja Łąka.json", tekst=good)
        again = ask("wgraj_mape", nazwa="moja_laka.json", tekst=good)
        check(got["klucz"] == again["klucz"] == "moje/moja_laka.json" and not got["podmieniona"] and again["podmieniona"]
              and os.listdir(os.path.join(folder, "mapy")) == ["moja_laka.json"], f"zdalnie: wgrana mapa {got['klucz']}")
        no_modes = json.dumps({**mapa.builtin_map().to_dict(), "modes": []})
        bad = [fails("wgraj_mape", nazwa="x.json", tekst=t) for t in ("", "[]", "{}", "[" * 100000, no_modes, "x" * (zarzadzanie.MAP_LIMIT + 1))]
        bad += [fails("usun_mape", klucz=k) for k in ("../serwer.cfg", path, "moje/../../serwer.cfg", "")] + [fails("usun_mape"), fails("cos"), fails(["a"])]
        check(all(bad) and not any("Błąd na serwerze" in b for b in bad) and os.path.isfile(path), f"zdalnie: zle mapy i polecenia odrzucone {[b[:25] for b in bad if 'Błąd' in b]}")
        # mapa z gry znika z listy, jej plik zostaje; można ją przywrócić
        ask("usun_mape", klucz="domki_64_64.json")
        gone = ask("mapy")
        ask("przywroc_mapy")
        back = ask("mapy")
        check("domki_64_64.json" not in [m["klucz"] for m in gone["mapy"]] and gone["ukryte"] == ["domki_64_64.json"]
              and "domki_64_64.json" in [m["klucz"] for m in back["mapy"]] and not back["ukryte"], "zdalnie: usuniecie i przywrocenie mapy z gry")
        # ustawienia z domu: inny port, adres i dane administratora nie mogą odciąć administratora; brak linii haslo = hasło zostaje
        answer = ask("wgraj_ustawienia", tekst='\ufeff// z domu\r\nport "5"\r\nadres "10.1.1.1"\r\nadmin_login ""\r\nadmin_haslo "(ukryte)"\r\n'
                                               'mapa "moje/moja_laka.json"\r\ntryb "dm"\r\nboty "2"\r\npoziom "abc"\r\n')
        cfg = ServerConfig(path).read()
        check((cfg["port"], cfg["adres"], cfg["admin_login"], cfg["admin_haslo"], cfg["haslo"], cfg["boty"]) == (port, "127.0.0.1", ADMIN, SECRET, "dla-graczy", 2)
              and "boty: 4 → 2" in answer["zmiany"] and len(answer["uwagi"]) == 1 and "poziom" in answer["uwagi"][0]
              and os.path.isfile(path + ".poprzedni") and not os.path.exists(path + ".nowy"), f"zdalnie: wgrany serwer.cfg {answer}")
        check(fails("wgraj_ustawienia", tekst="{}") and fails("wgraj_ustawienia", tekst="x" * 70000) and fails("wgraj_ustawienia")
              and ServerConfig(path).read() == cfg, "zdalnie: zly serwer.cfg niczego nie zmienia")
        answer = ask("wgraj_ustawienia", tekst='haslo ""\nmapa "moje/nie_ma.json"')
        renamed = ask("wgraj_ustawienia", tekst='nazwa "Miodowa Dolina"')["zmiany"], ServerConfig(path).read()["nazwa"]
        cleared = ask("wgraj_ustawienia", tekst='nazwa ""')["zmiany"], ServerConfig(path).read()["nazwa"]
        check(renamed[0][0].endswith("→ Miodowa Dolina") and renamed[1] == "Miodowa Dolina" and re.fullmatch("[A-Za-z]{8}", cleared[1])
              and cleared[0] == [f"nazwa: Miodowa Dolina → {cleared[1]}"], f"zdalnie: nazwa serwera {renamed} {cleared}")
        check("haslo: usunięte" in answer["zmiany"] and len(answer["uwagi"]) == 2, "zdalnie: uwaga o braku mapy i hasla")
        ask("wgraj_ustawienia", tekst='mapa "moje/moja_laka.json"')
        # restart z graczem w środku
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer:
            gamer.settimeout(3)
            token = sha = ""
            types, asked, busy = [], None, ""
            end = time.monotonic() + 15
            while "restart" not in types and time.monotonic() < end:
                gamer.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": sha, "mf": common.MAP_VERSION, "k": token,
                                     "pw": password_proof(password_key("dla-graczy"), token)}), ("127.0.0.1", port))
                msg = decode(gamer.recv(65536)) or {}
                sha, token = msg.get("sha", sha), msg.get("k", token)
                types.append(msg.get("t"))
                if "welcome" in types and asked is None:
                    who = ask("gracze")
                    check([(p["nick"], p["ip"], p["ja"]) for p in who["gracze"]] == [("Test", "127.0.0.1", True)] and who["stan"]["ludzie"] == 1, "zdalnie: lista graczy")
                    asked = ask("restart")["za"]
                    busy = fails("restart")
        second = wait_for(lambda: (lambda s: s["start"] != first["start"] and s)(ask("stan")))
        check(asked == 5 and busy and "restart" in types and second and second["mapa"] == "Zdalna" and second["boty"] == 2 and not second["restart"],
              f"zdalnie: restart z nowymi ustawieniami {second}, gracz zawiadomiony")
        ask("komenda", linia='ban "Zly Mis"')
        ask("komenda", linia="banip 203.0.113.7 Zly Mis")
        after = ask("gracze")
        check(after["nicki"] == ["Zly Mis"] and after["ip"][0]["ip"] == "203.0.113.7" and after["ip"][0]["nick"] == "Zly Mis", "zdalnie: blokady nicku i IP")
        check("domki_64_64.json" in ask("komenda", linia="maps")["odpowiedz"] and fails("komenda", linia="kick 77") and fails("komenda", linia="quit")
              and fails("komenda", linia="  ") and fails("komenda") and fails("komenda", linia="banip 127.0.0.1"), "zdalnie: komendy konsoli")
        ask("komenda", linia="map domki tdm")
        check(bool(wait_for(lambda: ask("stan")["mapa"] == "Domki")) and ask("stan")["start"] == second["start"], "zdalnie: zmiana mapy bez restartu i bez graczy")
        third = ask("restart")["za"] == 1 and wait_for(lambda: (lambda s: s["start"] != second["start"] and s)(ask("stan")))
        check(bool(third), "zdalnie: drugi restart, bez graczy")
        with open(os.path.join(folder, "wyjscie.txt"), encoding="utf-8") as f:
            log = f.read()
        check("Traceback" not in log and SECRET not in log and "dla-graczy" not in log and "usunięta mapa domki_64_64.json" in log,
              "zdalnie: dziennik bez bledow i bez hasel")
    # bez danych administratora port TCP jest zamkniety
    with console_server("") as (port, folder):
        wait_for(lambda: ServerProbe and os.path.exists(os.path.join(folder, "serwer.log")) and "Mapa:" in open(os.path.join(folder, "serwer.log"), encoding="utf-8").read())
        check("Nie da się połączyć" in admin_error("127.0.0.1", port, ADMIN, SECRET, "stan"), "bez admin_login i admin_haslo port TCP jest zamkniety")


class CommandHost:
    """Atrapa RemoteHost do komend konsoli."""

    def __init__(self, game):
        self.game, self.lock, self.stop, self.restarting, self.restarts = game, threading.Lock(), threading.Event(), False, 0

    def restart(self):
        self.restarts += 1
        return 5


def test_timed_bans():
    """Blokady adresów IP na czas i grup adresów (0.4.0.8)."""
    game = new_server()
    path = os.path.join(tempfile.mkdtemp(dir=TEMP), "ip.json")
    game.banned_ips = bans = server.IpBanList(path)
    game.start()
    host, sent, logs = CommandHost(game), [], []
    game.send = lambda data, addr: sent.append((decode(data), addr)) or True
    game.log = logs.append
    real, shift = time.time, [0.0]

    def run(line):
        try:
            return server.console_command(host, line)
        except zarzadzanie.AdminError as exc:
            return f"BLAD {exc}"

    def join(name, ip, port=5000):
        game.handle({**hello(game, (ip, port)), "name": name, "sid": name}, (ip, port))
        return game.players.get((ip, port))
    try:
        time.time = lambda: real() + shift[0]
        a, _, c = join("Raz", "203.0.113.1"), join("Dwa", "203.0.113.200"), join("Trzy", "198.51.100.3")
        # na czas: gracz wylatuje, widzi, kiedy moze wrocic, a po tym czasie wchodzi
        check(run(f"banip {c.id} 30m") == "Zablokowano adres IP 198.51.100.3 na 30 min (gracz „Trzy”)." and c.addr not in game.players, "banip na czas")
        why = [m["why"] for m, addr in sent if addr == c.addr and m.get("ipban")]
        check(why and why[0] == server.IP_BAN_MESSAGE + " Spróbuj za 30 min.", "gracz widzi, na jak dlugo jest blokada")
        shift[0] = 29 * 60
        check(join("Trzy", "198.51.100.3") is None and "jeszcze 1 min" in run("listip"), "minute przed koncem blokada dziala")
        check(server.IpBanList(path).entries == bans.entries and "198.51.100.3" in server.IpBanList(path), "blokada na czas zostaje po restarcie")
        shift[0] = 30 * 60 + 2
        check(join("Trzy", "198.51.100.3") is not None, "po czasie gracz wchodzi")
        game.step()
        check(not bans.entries and server.read_json(path) == [] and any("Koniec blokady adresu IP 198.51.100.3" in x for x in logs), "skonczona blokada znika z listy i z pliku")
        # grupa adresow
        answer = run(f"banip {a.id}/24 2h")
        check("203.0.113.0/24 (grupa adresów: 256) na 2 godz. (gracz „Raz”)" in answer and [p.name for p in game.humans()] == ["Trzy"], "grupa adresow na czas wyrzuca wszystkich z grupy")
        check(join("Cztery", "203.0.113.77") is None and join("Piec", "203.0.114.77") is not None, "nowy adres z grupy nie wchodzi, a spoza grupy wchodzi")
        check("unban 203.0.113.0/24" in run("unban 203.0.113.77"), "unban adresu z grupy podpowiada grupe")
        run("banip 203.0.113.9")
        check("Nadal obejmuje" in run("unban 203.0.113.9"), "unban adresu, ktory jest tez w grupie")
        check("na stałe" in run("banip 203.0.113.*") and len(bans) == 1 and "do" not in bans.entries[0] and bans.entries[0]["nick"] == "Raz", "nowy czas zastepuje stary")
        check("203.0.0.0/16" in run("banip 203.0.*.* 7d Zly Mis") and bans.until("203.0.113.5") == math.inf and 0 < bans.until("203.0.5.5") < math.inf, "dwie grupy: liczy sie dluzsza blokada")
        run("unban 203.0.113.*"), run("unban 203.0.*.*")
        check(not bans.entries, "unban grup")
        # zapisy komendy
        for line, end in (("banip 9.9.9.9 0", None), ("addip 30 9.9.9.9", 1800), ("addip 0 9.9.9.9", None), ("ban 9.9.9.9 1D", 86400), ("banip 9.9.9.9 0 7d", None), ("banip 9.9.9.9 Mis 7", None)):
            ok = run(line).startswith("Zablokowano") and len(bans) == 1
            left = bans.entries[0].get("do") if ok else -1
            check(ok and (left is None if end is None else left is not None and abs(left - time.time() - end) < 3), "czas w komendzie: " + line)
        before = list(bans.entries)
        for line in ("banip 9.9.9.8 30", "banip 9.9.9.8 99999d", "banip 9.9.9.8 " + "9" * 90 + "m", "banip 30m", "banip 777/24", "banip 1.2.3.4/99", "banip 1.*.3.*", "banip 0.0.0.0/0", "banip 127.0.0.* 5m", "ban Mis 30m"):
            check(run(line).startswith("BLAD") and bans.entries == before and not game.banned.names, "zly zapis: " + line[:30])
    finally:
        time.time = real
        game.sock.close()
    # plik: stare wpisy, zepsuty czas
    with open(path, "w", encoding="utf-8") as f:
        json.dump(["10.0.0.1", {"ip": "10.0.0.2", "nick": "x", "data": "2026-12-17"}, {"ip": "10.0.0.3", "do": "jutro"}, {"ip": "10.0.0.4", "do": True}, {"ip": "10.0.0.5", "do": 5}], f)
    bans = server.IpBanList(path)
    check([bans.until(f"10.0.0.{i}") for i in range(1, 6)] == [math.inf] * 4 + [0], "stare i zepsute wpisy blokuja na stale, dawno skonczone wcale")
    texts = [zarzadzanie.ban_time_text(s) for s in (1, 60, 3600, 5400, 86400, 2 * 86400, 7 * 86400 - 1, 60 * 3600)]
    check(texts == ["1 min", "1 min", "1 godz.", "1 godz. 30 min", "24 godz.", "2 dni", "7 dni", "2 dni 12 godz."], f"czas po polsku {texts}")
    check(all(zarzadzanie.ban_seconds(t) is not None for t in zarzadzanie.BAN_TIMES.values()), "czasy z okien sa dobre")


def test_commands():
    """Komendy konsoli (0.3.0.25): kick, ban, map i inne, także po polsku."""
    game = new_server()
    game.start()
    host, sent = CommandHost(game), []
    game.send = lambda data, addr: sent.append((decode(data), addr)) or True

    def run(line, remote=False):
        try:
            return server.console_command(host, line, remote)
        except zarzadzanie.AdminError as exc:
            return f"BLAD {exc}"

    def join(name, ip, port=5000):
        game.handle({**hello(game, (ip, port)), "name": name, "sid": name}, (ip, port))
        return game.players[ip, port]
    miś, five, bad = join("Miś", "203.0.113.1"), join("5", "203.0.113.2"), join("Zły Miś", "203.0.113.3")
    listing = run("status")
    check(run("lista") == run("USERS") == listing and f"{bad.id}. Zły Miś  (203.0.113.3)" in listing and "(ctf)" in listing, "komenda status")
    # kick: gracz dostaje wiadomosc, znika z gry i moze wrocic
    sent.clear()
    answer = run(f"kick {miś.id}")
    got = [m for m, addr in sent if addr == miś.addr and m["t"] == "reject"]
    check("Wyrzucono: Miś" in answer and miś.addr not in game.players and [m.get("kick") for m in got] == [1, 1, None] and "ban" not in got[0], "komenda kick")
    check(join("Miś", "203.0.113.1").name == "Miś", "kick to nie blokada: gracz wraca")
    check("Wyrzucono: 5" in run('wyrzuc "5"') and five.addr not in game.players, "kick: nick z samych cyfr")
    check(all(run(line).startswith("BLAD") for line in ("kick", "kick 999", "kick Nikt", 'kick ""', "ban", "ban 999", "ban ...", "banip abc", "banip 999", "banip 127.0.0.1",
                                                         "ban 127.0.0.1", "unban Nikt", "unbanip 1.2.3.4", "map", "map nie-ma", "mode", "mode cs", "maps cs", "cos")), "zle komendy")
    # blokady nicku i adresu
    answer = run("ban zły miś")
    check("Zły Miś" in answer or "zły miś" in answer, "komenda ban")
    check(bad.addr not in game.players and "ZŁY MIŚ." in game.banned and "zły miś" in run("banlist").casefold(), "ban wyrzuca i zostaje na liscie")
    miś = next(p for p in game.humans() if p.name == "Miś")
    check(run(f"banip {miś.id}") == 'Zablokowano adres IP 203.0.113.1 na stałe (gracz „Miś”).' and not game.humans(), "komenda banip z numerem gracza")
    run("banip 203.0.113.9 Zły Nick"), run("ban 198.51.100.0/24")
    check([(e["ip"], e["nick"]) for e in game.banned_ips.entries] == [("203.0.113.1", "Miś"), ("203.0.113.9", "Zły Nick"), ("198.51.100.0/24", "")]
          and "203.0.113.9" in run("zablokowaneip") and "203.0.113.9" not in run("listid"), "banip z nickiem, ban z adresem sieci")
    for line in ("unban zły miś", "unban 203.0.113.1", "odblokujip 203.0.113.9", "removeip 198.51.100.0/24"):
        check(run(line).startswith("Odblokowano"), "komenda " + ascii(line))
    check(not game.banned.names and not game.banned_ips.entries, "lista blokad jest pusta")
    # mapa i tryb, gdy nikt nie gra i gdy ktos gra
    game.update_pause(server.clock())
    number = next(line.split(".")[0].strip() for line in run("maps").splitlines() if "[domki_64_64.json]" in line)
    check(f" {number}. " in run("maps tdm") and "[domki_64_64.json]" in run("mapy tdm"), "komenda maps, numery te same przy wybranym trybie")

    def play(until, seconds=20):
        end = time.monotonic() + seconds
        while not until() and time.monotonic() < end:
            for p in game.humans():
                p.last_seen = server.clock()
            game.step()
            time.sleep(0.01)
        return until()
    check(game.paused and run(f"map {number} tdm").startswith("Zmieniam") and run("map domki").startswith("BLAD")
          and play(lambda: game.phase is None) and (game.map.name, game.mode, game.round_over) == ("Domki", "tdm", False), "komenda map bez graczy")
    player = join("Miś", "203.0.113.1")
    player.score = 7
    check(run("mode dm").startswith("Zmieniam") and (game.mode, player.score, game.round_over) == ("dm", 0, False), "komenda mode zmienia tryb i zaczyna runde")
    game.end_round("koniec")
    play(lambda: game.phase in ("mode", "map"), 8)
    check(game.vote is not None and run('changelevel "Leśna polana" ctf').startswith("Zmieniam") and play(lambda: game.phase is None)
          and game.map.name.startswith("Le") and game.mode == "ctf" and player.waiting_map, "komenda map w czasie glosowania")
    game.handle({**hello(game, player.addr), "map": game.map_package.sha, "name": "Miś", "sid": "Miś"}, player.addr)
    check(player.alive and not player.waiting_map and play(lambda: game.tick % 30 == 0), "gracz wchodzi na mape z komendy")
    unfit = next(((mapa.map_key(p), m) for p, _n, _s, m in mapa.map_entries() if m and game.mode not in m), None)
    if unfit:
        check("Dopisz tryb" in run(f"map {unfit[0]}") and game.phase is None, "map: ostrzezenie, ze mapa nie ma obecnego trybu")
    # restart, quit, pomoc
    check(run("restart").startswith("Serwer uruchomi") and host.restarts == 1, "komenda restart")
    host.restarting = True
    check(all(run(line).startswith("BLAD") for line in ("restart", "map domki", "mode dm")), "w czasie restartu nie zmienia mapy")
    check(run("quit", remote=True).startswith("BLAD") and not host.stop.is_set(), "z domu nie da sie wylaczyc serwera")
    check(run("koniec") == "Wyłączam serwer." and host.stop.is_set(), "komenda quit")
    words = {line.split()[0] for line in run("help").splitlines() if line.startswith("  ")}
    check(words <= set(server.COMMAND_NAMES) and run("?") == run("pomoc") == run("help"), "help pokazuje tylko prawdziwe komendy")
    close(game)


def test_join_limit():
    """0.5.0.4: limit wejść z adresu IP, powrót po zerwanym połączeniu i limit wiadomości po ponownym wejściu."""
    now, real = [1000.0], server.clock
    server.clock = lambda: now[0]
    game = new_server()
    out, logs = replies(game), []
    game.log = logs.append

    def enter(ip, port, name="Psotnik", sid=None):
        addr = (ip, port)
        out.clear()
        game.handle({**hello(game, addr), "name": name, "sid": sid or f"{port:016x}"}, addr)
        return game.players.get(addr)

    def leave(p):
        game.handle({"t": "bye", "k": game.token(p.addr)}, p.addr)

    def cycles(ip, count, start=5000):
        """Ile razy z rzędu da się wejść i wyjść, za każdym razem jako inna gra z innym nickiem."""
        done = 0
        for i in range(count):
            p = enter(ip, start + i, f"Psotnik{i}")
            if p is None:
                break
            leave(p)
            done += 1
        return done

    def chat(p, count):
        """Ile z tylu wiadomości serwer przyjął."""
        out.clear()
        for n in range(count):
            game.handle({"t": "chat", "k": game.token(p.addr), "n": 1000 * p.id + n + int(now[0] * 10), "x": "a"}, p.addr)
        return sum(m.get("ok", 0) for m, *_ in out)
    try:
        check(cycles("10.0.0.1", 50) == 8, "limit wejsc: 8 od razu przy limicie 4 osob z adresu")
        check(out[-1][0].get("full") == 1 and out[-1][0]["wait"] == 15 and "15 s" in out[-1][0]["why"] and len(out[-1][0]["why"]) <= 120, "odmowa mowi, ile czekac")
        for _ in range(200):
            enter("10.0.0.1", 6000)
        check(sum("Za dużo wejść" in line for line in logs) == 1, "odmowy nie zasypuja dziennika")
        check(cycles("10.0.0.2", 1) == 1, "limit jednego adresu nie dotyczy innych")
        now[0] += 15
        check(cycles("10.0.0.1", 9) == 1, "co 15 s przybywa jedno wejscie")
        now[0] += 60
        check(cycles("10.0.0.1", 9) == 4, "potem 4 na minute")
        now[0] += 1000
        check(cycles("10.0.0.1", 50) == 8 and len(game.visits) == 1, "zapas nie rosnie ponad 8, stare adresy znikaja z pamieci")
        check(cycles("127.0.0.1", 30) == 30, "gry z komputera serwera bez limitu")
        # zdarzenia: jeden gracz to najwyzej jeden napis o wejsciu i wyjsciu
        now[0] += 1000
        game.events.clear()
        for _ in range(3):
            leave(enter("10.0.0.3", 5000, "Miotacz"))
        check(sum("Miotacz" in text and "ustępuje" not in text for _, text in game.events) == 1 and "wychodzi" in [t for _, t in game.events if t.startswith("Miotacz")][0],
              "wejscia i wyjscia jednego gracza to jeden napis")
        # klasa: 20 osob z jednego adresu, wszyscy wychodza i wracaja
        now[0] += 1000
        game.max_players = game.max_per_address = 20
        kids = [enter("10.0.0.4", 5000 + i, f"Uczen{i}") for i in range(20)]
        check(all(kids) and enter("10.0.0.4", 9000, "Nadmiar") is None, "20 osob z jednego adresu wchodzi naraz, 21. nie")
        for p in kids:
            leave(p)
        kids = [enter("10.0.0.4", 5000 + i, f"Uczen{i}") for i in range(20)]
        check(all(kids), "cala klasa moze wyjsc i zaraz wrocic")
        # zerwane polaczenie calej klasy: powrot nie zuzywa zapasu (ten jest juz pusty)
        def drop(players):
            now[0] += server.CLIENT_TIMEOUT + 0.1
            for p in players:
                game.update_bear(p.addr, p, now[0])
        empty = game.join_supply("10.0.0.4", now[0])[0]
        drop(kids)
        check(empty < 1 and not game.humans(), "zapas klasy jest pusty, polaczenia zerwane")
        kids = [enter("10.0.0.4", 7000 + i, f"Uczen{i}", f"{5000 + i:016x}") for i in range(20)]
        check(all(kids) and game.join_supply("10.0.0.4", now[0])[0] >= empty, "powrot po zerwanym polaczeniu nie zuzywa zapasu")
        check(enter("10.0.0.4", 9000, "Obcy") is None, "nowa gra dalej ma limit")
        # udawane zerwane polaczenia: najwyzej drugie tyle wejsc co limit
        game.max_players, game.max_per_address = 16, 4
        now[0] += 1000
        for p in game.humans():
            leave(p)
        game.lost.clear()
        entered, end = 0, now[0] + 600
        while now[0] < end:
            p = enter("10.0.0.5", 5000, "Udawacz")
            if p is None:
                now[0] += 1
                continue
            entered += 1
            drop([p])
        check(entered <= 2 * (8 + 4 * 10), f"udawane zerwania: {entered} wejsc w 10 minut")
        # przejmowanie wlasnego misia w kolko tez nie zasypuje zdarzen
        now[0] += 1000
        logs.clear()
        for i in range(100):
            enter("10.0.0.6", 5000 + i, f"Nick{i}", "tasamagra")
        check(len(game.humans()) == 1 and sum("Nick" in line and "ustępuje" not in line for line in logs) <= 5, "to samo polaczenie z wielu portow nie zasypuje zdarzen")
        now[0] += server.RENAME_EVERY
        game.rename_waiting(game.humans()[0], now[0])
        check(game.humans()[0].name == "Nick99", "ostatni nick wchodzi po chwili")
        leave(game.humans()[0])
        # wiadomosci
        now[0] += 1000
        p = enter("10.0.0.7", 5000, "Gadula")
        first = chat(p, 9)
        leave(p)
        p = enter("10.0.0.7", 5001, "Ktos inny")
        again = chat(p, 9)
        other = chat(enter("10.0.0.7", 5002, "Kolega"), 9)
        check((first, again, other) == (4, 0, 4), f"limit wiadomosci po ponownym wejsciu z innym nickiem, kolega z tego samego adresu pisze {first, again, other}")
        now[0] += server.CHAT_WINDOW
        check(chat(p, 9) == 4, "po 8 s mozna pisac dalej")
        now[0] += 1000
        for q in game.humans():
            leave(q)
        total = 0
        for i in range(60):                          # wchodzi, pisze i wychodzi przez 6 s
            p = enter("10.0.0.8", 5000 + i, f"Spam{i}")
            if p is not None:
                total += chat(p, 9)
                leave(p)
            now[0] += 0.1
        check(total == 4, f"wchodzenie i wychodzenie nie daje wiecej wiadomosci ({total})")
        # komendy: dzialaja od razu i zapisuja serwer.cfg
        path = os.path.join(tempfile.mkdtemp(dir=TEMP), "serwer.cfg")
        write_file(path, '// moj plik\nboty "3"\nlimit_wejsc "1"   // moj komentarz\n')
        config = ServerConfig(path)
        config.load()
        host = CommandHost(game)
        host.args = argparse.Namespace(config=config)

        def run(line):
            try:
                return server.console_command(host, line, True)
            except zarzadzanie.AdminError as exc:
                return f"BLAD {exc}"
        before = open(path, encoding="utf-8").read()
        check('limit_wejsc "1"' in run("limit_wejsc") and "8 od razu, potem 4 na minutę" in run("limit_wejsc") and open(path, encoding="utf-8").read() == before,
              "komenda bez liczby tylko pokazuje limit")
        check(all(run(line).startswith("BLAD") for line in ("limit_wejsc 21", "limit_wejsc duzo", "limit_wejsc -1", "limit_wiadomosci 0", "limit_graczy 33", "limit_z_adresu 0"))
              and open(path, encoding="utf-8").read() == before and game.chat_limit == 4, "zle liczby nic nie zmieniaja")
        check(cycles("10.0.0.9", 50) == 8, "przed zmiana 8 wejsc")
        answers = [run(line) for line in ("limit_wejsc 3", 'LIMIT_WIADOMOSCI "2"', "limit_z_adresu 20", "limit_graczy 24")]
        saved = ServerConfig(path).read()
        check(all("zapisane w serwer.cfg" in a for a in answers) and (game.join_limit, game.chat_limit, game.max_per_address, game.max_players) == (3, 2, 20, 24)
              and (saved["limit_wejsc"], saved["limit_wiadomosci"], saved["limit_z_adresu"], saved["limit_graczy"], saved["boty"]) == (3, 2, 20, 24, 3)
              and 'limit_wejsc "3"   // moj komentarz' in open(path, encoding="utf-8").read(), "komendy zmieniaja gre i serwer.cfg, komentarze zostaja")
        check("120 od razu, potem 60 na minutę" in answers[2] and "limit_graczy to 16" in answers[2], "odpowiedz tlumaczy limity")
        check(cycles("10.0.0.9", 200) == 120, "nowy limit dziala od razu")
        check(chat(enter("10.0.0.10", 5000, "Mowca"), 9) == 2, "nowy limit wiadomosci dziala od razu")
        run("limit_wejsc 0")
        check(cycles("10.0.0.9", 300, 20000) == 300 and "bez limitu" in run("limit_wejsc"), "0 wylacza limit wejsc")
        host.restarting = True
        check(run("limit_wejsc 5").startswith("BLAD") and not run("limit_wejsc").startswith("BLAD"), "w czasie restartu limitu nie da sie zmienic")
    finally:
        server.clock = real
    close(game)


def test_chat():
    """Wiadomości graczy (0.3.0.27)."""
    game = new_server()
    game.start()
    sent, now = [], [server.clock()]
    game.send = lambda data, addr: sent.append((decode(data), addr)) or True
    real, server.clock = server.clock, lambda: now[0]

    def say(player, number, text):
        game.handle({"t": "chat", "k": game.token(player.addr), "n": number, "x": text}, player.addr)
        return [m["ok"] for m, addr in sent if addr == player.addr and m["t"] == "chat" and m.get("n") == number]

    def shown(player):
        return [(m["id"], m["who"], m["x"]) for m, addr in sent if addr == player.addr and m["t"] == "chat" and "id" in m]

    def ticks(count):
        for _ in range(count):
            game.tick += 1
            game.send_chats()
    try:
        for i, name in enumerate(("Miś", "Ola")):
            addr = (f"203.0.113.{i + 1}", 5000)
            game.handle({**hello(game, addr), "name": name, "sid": name}, addr)
        first, second = game.humans()
        say(first, 5, "Cześć!")
        check(say(first, 5, "Cześć!") == [1, 1], "wiadomosc i jej powtorka sa potwierdzone")
        ticks(40)
        got = shown(second)
        check(got == shown(first) and len(got) == len(server.CHAT_REPEAT) and set(got) == {(got[0][0], "Miś", "Cześć!")} and not game.chats,
              "wiadomosc idzie do wszystkich kilka razy z jednym numerem")
        sent.clear()
        check([say(first, n, "a") for n in range(6, 11)] == [[1], [1], [1], [0], [0]] and say(second, 1, "b") == [1], "limit wiadomosci kazdego gracza")
        now[0] += server.CHAT_WINDOW + 0.1
        check(say(first, 10, "a") == [0, 0] and say(first, 11, "a") == [1], "po chwili mozna pisac dalej, odrzucona nie wraca")
        ticks(40)
        sent.clear()
        now[0] += server.CHAT_WINDOW + 0.1
        say(first, 20, "  <red>Z" + "\u0301\u0335" * 50 + "a\n\n\u202eb  " + "x" * 500)
        ticks(1)
        text = shown(second)[0][2]
        check(text.startswith("redŹa b xxx") and len(text) == 100, "tresc bez znacznikow, stosow znakow i nowych linii: " + ascii(text[:20]))
        sent.clear()
        for number, text in ((21, "   "), (22, "<>"), (23, None), (24, ["a"]), ("25", "a"), (True, "a"), (None, "a")):
            say(first, number, text)
        game.handle({"t": "chat", "k": game.token(STRANGER), "n": 1, "x": "obcy"}, STRANGER)
        ticks(40)
        check(all("id" not in m or m["x"].startswith("red") for m, _ in sent) and not any(addr == STRANGER for _, addr in sent), "puste, zle i obce wiadomosci przepadaja")
    finally:
        server.clock = real
    close(game)


def test_mute_and_left():
    """0.5.5.0: ślad po graczu, który wyszedł, wyciszanie i wyłączanie wiadomości."""
    game, now, real = new_server(), [5000.0], server.clock
    server.clock = lambda: now[0]
    sent, said = [], []
    game.send = lambda data, addr: sent.append((decode(data), addr)) or True
    game.log = said.append
    path = os.path.join(tempfile.mkdtemp(dir=TEMP), "serwer.cfg")
    config = ServerConfig(path)
    config.load()
    host = CommandHost(game)
    host.args = argparse.Namespace(config=config)
    numbers = iter(range(1, 10 ** 6))

    def run(line):
        try:
            return server.console_command(host, line, True)
        except zarzadzanie.AdminError as exc:
            return f"BLAD {exc}"

    def enter(name, ip, port, sid):
        game.handle({**hello(game, (ip, port)), "name": name, "sid": sid}, (ip, port))
        return game.players[ip, port]

    def leave(p):
        game.handle({"t": "bye", "k": game.token(p.addr)}, p.addr)

    def chat(p, text="tajna tresc", number=None):
        """(kto to zobaczył, co odpowiedział sam Serwer)."""
        now[0] += server.CHAT_WINDOW
        sent.clear()
        game.handle({"t": "chat", "k": game.token(p.addr), "n": number or next(numbers), "x": text}, p.addr)
        acks = [m["ok"] for m, addr in sent if addr == p.addr and "n" in m]
        notes = [m["x"] for m, addr in sent if m.get("who") == "Serwer" and addr == p.addr]
        for _ in range(40):
            game.tick += 1
            game.send_chats()
        return {addr for m, addr in sent if m["t"] == "chat" and m.get("x") == text}, notes, acks
    try:
        bad, ola = enter("Psotnik", "203.0.113.7", 5000, "aa"), enter("Ola", "203.0.113.8", 5000, "bb")
        check("Wejście: „Psotnik”, adres IP 203.0.113.7" in said and not any("203.0.113" in text for _, text in game.events),
              "adres IP jest w dzienniku, a gracze go nie widza")
        check(chat(bad)[0] == {bad.addr, ola.addr} and not any("tajna" in line for line in said), "wiadomosc dochodzi, a jej tresci nie ma w dzienniku")
        check(all(run(line).startswith("BLAD") for line in ("mute", "mute 99", "mute Nikt", "mute Nikt 2h", "unmute Ola", "mute Ola 9999d", "czat moze")), "zle komendy wyciszania")
        check("Wyciszono: Psotnik" in run(f"mute {bad.id}") and "wyciszony" in run("status") and "Psotnik  203.0.113.7" in run("banlist"), "komenda mute")
        number = next(numbers)
        seen, notes, acks = chat(bad, number=number)
        again = chat(bad, number=number)
        check(seen == set() and len(notes) == 1 and "wyciszył" in notes[0] and acks == [1] and again[1:] == (notes, [1]), "wyciszonego nikt nie widzi, a on wie dlaczego")
        check(chat(ola)[0] == {bad.addr, ola.addr}, "inni pisza dalej")
        leave(bad)
        check([(e["nick"], e["ip"]) for e in game.left.recent()] == [("Psotnik", "203.0.113.7")] and "Psotnik  (203.0.113.7)" in run("last"), "komenda last: kto wyszedl")
        bad = enter("Psotnik", "203.0.113.7", 5001, "cc")
        check(chat(bad)[0] == set() and not game.left.recent(), "po powrocie dalej wyciszony i znika z listy tych, ktorzy wyszli")
        brother = enter("Brat", "203.0.113.7", 5002, "dd")
        check(len(chat(brother)[0]) == 3, "brat z tego samego domu pisze, gdy wyciszony gra obok")
        leave(bad), leave(brother)
        bad = enter("Zupelnie Inny", "203.0.113.7", 5003, "ee")
        check(chat(bad)[0] == set(), "nowa nazwa i nowe uruchomienie gry nie omijaja wyciszenia")
        other = enter("Zupelnie Inny", "203.0.113.99", 5003, "ff")
        check(len(chat(other)[0]) == 3, "ten sam nick z innego adresu pisze")
        check("znowu pisać" in run("odcisz Psotnik") and len(chat(bad)[0]) == 3 and run("unmute Psotnik").startswith("BLAD"), "komenda unmute")
        run("gag Ola 30m")
        first = chat(ola)[0]
        now[0] += 1801
        check(first == set() and len(chat(ola)[0]) == 3 and not game.mutes.active(), "wyciszenie na czas samo sie konczy")
        check('czat "tak"' in run("czat") and "zapisane" in run("czat nie") and not ServerConfig(path).read()["czat"], "komenda czat zapisuje serwer.cfg")
        seen, notes, acks = chat(ola)
        check(seen == set() and "wyłączone" in notes[0] and acks == [1] and "zapisane" in run("czat tak") and len(chat(ola)[0]) == 3, "wylaczone i wlaczone wiadomosci")
        # lista tych, ktorzy wyszli: limit na adres, limit calosci, czas
        left = server.LeftList()
        left.add("Dawny", "203.0.113.50")
        for i in range(30):
            left.add(f"Psotnik{i:02}x", "203.0.113.7")
        check(len(left.recent()) == 1 + server.LEFT_PER_IP and left.recent()[0]["nick"] == "Psotnik29x", "jeden adres nie wypycha innych z listy")
        for i in range(200):
            left.add("Miś", f"198.51.100.{i}")
        check(len(left.recent()) == server.LEFT_MAX, "lista ma ograniczona dlugosc")
        left.entries[0]["kiedy"] -= server.LEFT_DAYS * 86400
        check(len(left.recent()) == server.LEFT_MAX - 1, "po tygodniu znikaja")
        host.restarted = game.humans()
        names = {p.name for p in host.restarted}
    finally:
        server.clock = real
    game.close()
    check(names <= {e["nick"] for e in game.left.recent()}, "restart tez zostawia slad po graczach")


REMOTE_WINDOW = """
import json, os, subprocess, sys, time
import customtkinter as ctk
import mapa, okno_zarzadzania
from tkinter import filedialog, messagebox
port, password, folder = int(sys.argv[1]), sys.argv[2], sys.argv[3]
errors, asked = [], []
messagebox.askyesno = lambda *a, **k: asked.append(a) or True
messagebox.askyesnocancel = lambda *a, **k: asked.append(a) or True
root = ctk.CTk()
window = okno_zarzadzania.RemoteWindow(root, os.path.join(folder, "serwer.cfg"))
def wait(seconds, until=lambda: False):
    end = time.time() + seconds
    while time.time() < end and not until():
        window.update()
        time.sleep(0.02)
def ready():
    wait(0.1)
    wait(60, lambda: not window.busy)
    wait(0.2)
    return window.note.get("1.0", "end")
def expect(text, *words):
    if not all(w in text for w in words):
        errors.append((words, text))
if window.restart_btn.cget("state") != "disabled":
    errors.append("restart bez polaczenia")
# konfigurator bez polaczenia: pierwsze klikniecie tworzy caly plik, a kazde nastepne zmienia tylko swoja linie
from serwer_cfg import DEFAULTS, SETTINGS, ServerConfig
form, fields = window.form, window.form.fields
if set(fields) != {s.name for s in SETTINGS}:
    errors.append("brakuje pol")
def lines_changed(work):
    before = window.cfg_text().split("\\n")
    work()
    after = window.cfg_text().split("\\n")
    return [b for a, b in zip(before, after) if a != b] if len(before) == len(after) else "inna liczba linii"
def want(got, right):
    if got != right:
        errors.append((got, right))
def type_in(name, text):
    fields[name].entry.delete(0, "end")
    fields[name].entry.insert(0, text)
    fields[name].typed()
fields["przedrostek"].widget.toggle()
values, present, warnings = ServerConfig.parse_text(window.cfg_text())
want((values, len(present), warnings), ({**DEFAULTS, "przedrostek": False}, len(SETTINGS), []))
fields["tryb"].widget._dropdown_callback("Podkładanie bomby")
if "nie da się grać" not in form.map_warning.cget("text"):
    errors.append("brak ostrzezenia: mapa bez trybu")
want(lines_changed(lambda: fields["mapa"].widget._dropdown_callback("Domki")), ['mapa "domki_64_64.json"'])
want(lines_changed(lambda: fields["wyrownywanie"].widget._dropdown_callback("Tak, co 7 meczów")), ['wyrownywanie "7"'])
want(lines_changed(lambda: fields["boty"].slid(9.0)), ['boty "9"'])
want(lines_changed(lambda: type_in("bezczynnosc", "120")), ['bezczynnosc "120"'])
want(lines_changed(lambda: type_in("bezczynnosc", "9999")), [])
want(lines_changed(lambda: type_in("haslo", 'mi"sie')), ['haslo "misie"'])
want(lines_changed(lambda: type_in("haslo_vip", "misie-gora")), ['haslo_vip "misie-gora"'])
wait(0.5)
want(fields["haslo"].entry.get(), 'mi"sie')          # pole, w ktorym ktos pisze, zostaje nietkniete
first = list(form.maps)[0]
want(lines_changed(lambda: fields["mapy_losowane"].checks[first].toggle()), ['mapy_losowane "' + ", ".join(list(form.maps)[1:]) + '"'])
want(lines_changed(lambda: fields["mapy_losowane"].checks[first].toggle()), ['mapy_losowane ""'])
want(lines_changed(fields["mapy_losowane"].only_first), ['mapy_losowane "domki_64_64.json"'])
want(lines_changed(fields["mapy_losowane"].checks["domki_64_64.json"].toggle), [])       # ostatniej mapy nie da sie odznaczyc
# tekst -> konfigurator: reczna edycja, blad, cofniecie
def rewrite(old, new):
    at = window.cfg.search(old, "1.0")
    window.cfg.delete(at, f"{at}+{len(old)}c")
    window.cfg.insert(at, new)
    wait(0.5)
rewrite('boty "9"', 'boty = 3   // komentarz')
want((fields["boty"].value, fields["boty"].entry.get(), round(fields["boty"].slider.get())), (3, "3", 3))
want(lines_changed(lambda: fields["boty"].slid(4.0)), ['boty = "4"   // komentarz'])
rewrite('tryb "bomb"', 'tryb "dm"')
rewrite('mapa "domki_64_64.json"', 'mapa "biegajnik_64_64"')
rewrite('mapy_losowane "domki_64_64.json"', 'mapy_losowane "Biegajnik, nieznana.json"')
rewrite('przedrostek "nie"', 'przedrostek "tak"')
want((fields["tryb"].widget.get(), fields["mapa"].widget.get(), fields["przedrostek"].widget.get()), ("Każdy na każdego", "Biegajnik", 1))
want(([k for k, c in fields["mapy_losowane"].checks.items() if c.get()], fields["mapy_losowane"].unknown), (["biegajnik_64_64.json"], ["nieznana.json"]))
rewrite('poziom "30"', 'poziom "abc"')
if "poziom" not in window.cfg_error.cget("text") or not window.cfg_error.winfo_ismapped():
    errors.append("brak bledu pod edytorem")
want(lines_changed(lambda: fields["poziom"].slid(44.0)), ['poziom "44"'])
wait(0.5)
want(window.cfg_error.winfo_ismapped(), 0)
window.cfg.edit_undo()
wait(0.5)
want(fields["poziom"].value, ServerConfig.parse_text(window.cfg_text())[0]["poziom"])
window.show_cfg("", on_server=False)
want((fields["tryb"].value, window.unsent()), ("ctf", False))
rng = __import__("random").Random(5)
for _ in range(60):                                   # losowe klikanie: tekst i konfigurator zawsze mowia to samo
    s = rng.choice([s for s in SETTINGS if s.low is not None and hasattr(fields[s.name], "entry")])
    type_in(s.name, str(rng.randint(s.low, min(s.high, 60000))))
    if rng.random() < 0.2:
        window.sync_form()
parsed = ServerConfig.parse_text(window.cfg_text())
want(({n: f.value for n, f in fields.items()}, parsed[2]), (parsed[0], []))
window.show_cfg("", on_server=False)
for name, value in (("adres", "127.0.0.1"), ("port", str(port)), ("login", "szef"), ("haslo", password)):
    window.entries[name].delete(0, "end")
    window.entries[name].insert(0, value)
window.connect_btn.invoke()
expect(ready(), "Połączono")
expect(window.cfg_text(), 'boty "4"', "(ukryte)")
want((fields["boty"].value, fields["admin_haslo"].value, form.where), (4, "(ukryte)", "na serwerze"))
# polaczenie nie kasuje przygotowanych ustawien
fields["boty"].slid(5.0)
window.connect_btn.invoke()
expect(ready(), "niewgrane ustawienia")
expect(window.cfg_text(), 'boty "5"')
window.fetch_cfg()
expect(ready(), "z serwera")
want(fields["boty"].value, 4)
path = os.path.join(folder, "z domu.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump({**mapa.builtin_map().to_dict(), "name": "Z domu"}, f)
bad = os.path.join(folder, "zla.json")
with open(bad, "w") as f:
    f.write("{}")
filedialog.askopenfilenames = lambda **k: (bad, path)
window.add_btn.invoke()
expect(ready(), "NIE wgrano zla.json", "Wgrana: Z domu")
# gracze i blokady
gamer = subprocess.Popen([sys.executable, "bot.py", "--host", "127.0.0.1", "--port", str(port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
okno_zarzadzania.PLAYERS_EVERY = 700
window.refresh_players()
wait(20, lambda: len(window.player_buttons) == 3)      # lista odswieza sie sama
want((len(window.player_buttons), window.busy), (3, False))
nick = window.players["gracze"][0]["nick"]
window.player_buttons[0].invoke()                      # 0.5.5.0: wyciszanie
expect(ready(), "Wyciszono: " + nick)
want(([b.cget("text") for b in window.player_buttons], len(window.ban_buttons)), (["Odcisz", "Wyrzuć", "Zablokuj…"], 1))
window.ban_buttons[0].invoke()
expect(ready(), "znowu pisać")
want((window.player_buttons[0].cget("text"), window.ban_buttons), ("Wycisz", []))
if len(sys.argv) > 4:
    window.lift(); wait(0.5)
    subprocess.run(["import", "-window", "root", sys.argv[4].replace(".png", "-gracze.png")])
window.player_buttons[2].invoke()
wait(0.5)
want([b.cget("state") for b in window.dialog.buttons], ["normal"] * 3)
if len(sys.argv) > 4:
    subprocess.run(["import", "-window", "root", sys.argv[4].replace(".png", "-pytanie.png")])
window.dialog.buttons[0].invoke()
expect(ready(), "Zablokowano nick „%s”" % nick)
gamer.kill()
want((window.players["gracze"], window.players["nicki"], len(window.ban_buttons)), ([], [nick], 1))
want(([p["nick"] for p in window.players["wyszli"]], [b.cget("text") for b in window.player_buttons]), ([nick], ["Zablokuj…"]))
if len(sys.argv) > 4:
    window.lift(); wait(0.5)
    subprocess.run(["import", "-window", "root", sys.argv[4].replace(".png", "-wyszli.png")])
window.tabs.set("Blokady")
window.ban_entry.insert(0, "203.0.113.0/24")
window.ban_btn.invoke()
expect(ready(), "Zablokowano adres IP 203.0.113.0/24", "na stałe")
expect(window.ban_list.winfo_children()[-2].cget("text"), "grupa adresów", "na stałe")
window.ban_time.set("1 godzina")
window.ban_entry.insert(0, "nick na czas")
window.ban_typed()
expect(window.note.get("1.0", "end"), "tylko adres IP")
window.ban_entry.delete(0, "end")
window.ban_entry.insert(0, "203.0.113.*")
window.ban_typed()
expect(ready(), "Zablokowano adres IP 203.0.113.0/24", "na 1 godz.")
expect(window.ban_list.winfo_children()[-2].cget("text"), "grupa adresów", "do ")
if len(sys.argv) > 4:
    window.lift(); wait(0.5)
    subprocess.run(["import", "-window", "root", sys.argv[4].replace(".png", "-blokady.png")])
sent_lines, real_command = [], window.command      # pytanie o gracza: czas i grupa
window.command = lambda *lines, done=None: sent_lines.append(lines)
stranger = {"nick": "Zly 5", "ip": "198.51.100.7", "ja": False}
for times, how_long, group in ((1, "7 dni", True), (1, "Na stałe", False), (0, "Na stałe", False), (0, "7 dni", False)):
    window.players["czas"] = times
    window.ask_block(stranger)
    window.dialog.time.set(how_long)
    if group:
        window.dialog.group.select()
    wait(0.2)
    window.dialog.buttons[2].invoke()
want(sent_lines, [('ban "Zly 5"', "banip 198.51.100.0/24 7d Zly 5"), ('ban "Zly 5"', "banip 198.51.100.7 0 Zly 5"), ('ban "Zly 5"', "banip 198.51.100.7 Zly 5")])
expect(window.note.get("1.0", "end"), "0.4.0.8")   # stary serwer: blokada na czas nie wychodzi z okna
window.command, window.players["czas"] = real_command, 1
window.ban_time.set("Na stałe")
want((len(window.ban_buttons), window.ban_entry.get()), (2, ""))
window.ban_entry.insert(0, "777")
window.ban_typed()
expect(ready(), "Zablokowano nick „777”")
for _ in range(3):
    window.ban_buttons[0].invoke()
    expect(ready(), "Odblokowano")
want((window.players["nicki"], window.players["ip"], window.ban_buttons), ([], [], []))
window.line.insert(0, "kick 99")
window.send_line()
expect(ready(), "Nie ma gracza nr 99")
window.recall(-1)
want(window.line.get(), "kick 99")
window.line.delete(0, "end")
window.line.insert(0, "help")
window.send_btn.invoke()
expect(ready(), "banip", "map")
window.tabs.set("Mapy")
count = len(window.map_buttons)
window.map_buttons[0].invoke()
expect(ready(), "Usunięto")
if len(window.map_buttons) != count - 1 or window.back_btn.cget("state") != "normal":
    errors.append("lista map po usunieciu")
window.back_btn.invoke()
expect(ready(), "znowu")
mine = os.path.join(folder, "moj.cfg")
with open(mine, "w", encoding="cp1250") as f:
    f.write('// żółw\\nport "1"\\nboty "3"\\nmapa "moje/z_domu.json"\\ntryb "dm"\\nhaslo ""\\n')
filedialog.askopenfilename = lambda **k: mine
window.open_cfg()
expect(window.cfg_text(), "żółw")
want((fields["boty"].value, fields["mapa"].widget.get(), fields["port"].value), (3, "Z domu", 1))
want((form.titles["boty"][0].cget("text"), "brak w pliku" in form.titles["poziom"][0].cget("text")), ("Miejsca dla botów", True))
window.restart_btn.invoke()              # pyta o niewgrane zmiany, wgrywa i uruchamia od nowa
expect(ready(), "działa po restarcie", "bez hasła do gry")
expect(window.status.cget("text"), "Z domu", "botów 3")
expect(window.cfg_text(), 'port "%d"' % port, "żółw")
if len(sys.argv) > 4:
    window.lift(); wait(0.5)
    subprocess.run(["import", "-window", "root", sys.argv[4]])
# zapamietane haslo: nowe okno ma je od razu wpisane, a odznaczenie pola kasuje je z pliku
def saved():
    with open(okno_zarzadzania.memory_path(), encoding="utf-8") as f:
        return json.load(f)
import sejf
want((sejf.unlock(saved()["haslo"]), saved()["login"]), (password, "szef"))
if sys.platform != "win32":
    want(os.stat(okno_zarzadzania.memory_path()).st_mode & 0o777, 0o600)
elif password in str(saved()):
    errors.append("haslo zapisane zwyklym tekstem")
want([sejf.unlock(x) for x in (None, {}, {"tekst": None}["tekst"], {"windows": "%%%"}, "x")], [""] * 5)
window.destroy()
window = okno_zarzadzania.RemoteWindow(root, os.path.join(folder, "serwer.cfg"))
want(window.entries["haslo"].get(), password)
window.connect_btn.invoke()
expect(ready(), "Połączono")
window.remember.toggle()
want(("haslo" in saved(), saved()["pamietaj"]), (False, False))
window.remember.toggle()
want("haslo" in saved(), True)
window.destroy()
window = okno_zarzadzania.RemoteWindow(root, os.path.join(folder, "serwer.cfg"))
window.remember.toggle()                              # bez polaczenia tez kasuje
want("haslo" in saved(), False)
window.destroy()
window = okno_zarzadzania.RemoteWindow(root, os.path.join(folder, "serwer.cfg"))
want((window.entries["haslo"].get(), window.entries["login"].get(), window.remember.get()), ("", "szef", 0))
# 0.5.5.0: haslo zmienione na serwerze – odswiezanie w tle probuje raz i przestaje, a nie wydluza przerwy w kolko
window.entries["haslo"].insert(0, password)
window.connect_btn.invoke()
expect(ready(), "Połączono")
window.target = window.target[:3] + ("zle-haslo-zle",)
window.refresh_players()
wait(10, lambda: window.target is None)
expect(window.note.get("1.0", "end"), "Zły login", "za 30 s", "aktualny login")
want((window.target, window.status.cget("text")), (None, "Brak połączenia"))
window.connect_btn.invoke()                            # dobre haslo w czasie przerwy
expect(ready(), "trzeba poczekać")
root.destroy()
print("OKNO", errors)
"""


def test_remote_window(picture=()):
    if sys.platform.startswith("linux") and not server.has_screen() or importlib.util.find_spec("customtkinter") is None:
        print("[--]   okno zarzadzania: pominiete (brak ekranu albo customtkinter)")
        return
    with console_server(f'admin_login "{ADMIN}"\nadmin_haslo "{SECRET}"\nboty "4"\n') as (port, folder):
        wait_for(lambda: zarzadzanie.call("127.0.0.1", port, ADMIN, SECRET, "stan"))
        out = subprocess.run([sys.executable, "-c", REMOTE_WINDOW, str(port), SECRET, tempfile.mkdtemp(dir=TEMP), *picture], capture_output=True, timeout=120,
                             encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                             cwd=os.path.dirname(os.path.abspath(__file__)))
        result = next((line for line in out.stdout.splitlines() if line.startswith("OKNO")), out.stderr[-900:])
        check(result == "OKNO []", "okno zarzadzania: logowanie, mapy, serwer.cfg, restart" + ("" if result == "OKNO []" else ": " + result))


def test_no_screen():
    if not sys.platform.startswith("linux"):
        return
    env = {k: v for k, v in os.environ.items() if k not in ("DISPLAY", "WAYLAND_DISPLAY")}
    code, got = stop_console_server(signal.SIGTERM, (), env)
    check(code == 0 and "restart" in got, f"bez ekranu serwer rusza w konsoli (kod {code})")
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print("[--]   ekran, ktorego nie da sie otworzyc: pominiete (brak customtkinter)")
        return
    code, got = stop_console_server(signal.SIGTERM, (), {**env, "DISPLAY": ":987"})
    check(code == 0 and "restart" in got, f"ekran, ktorego nie da sie otworzyc: serwer rusza w konsoli (kod {code})")


# Osobny program, który przez kilka sekund wysyła pakiety najszybciej, jak umie: python -c FLOOD port sekundy porty dane(hex)
FLOOD = """
import socket, sys, time
port, seconds, ports, data = int(sys.argv[1]), float(sys.argv[2]), int(sys.argv[3]), bytes.fromhex(sys.argv[4])
socks = [socket.socket(socket.AF_INET, socket.SOCK_DGRAM) for _ in range(ports)]
end = time.time() + seconds
while time.time() < end:
    for s in socks:
        try:
            s.sendto(data, ("127.0.0.1", port))
        except OSError:
            pass
"""


def flood(name, data, ports=1, seconds=3.0):
    """Zalew danymi w czasie, gdy zwykły gracz gra: liczymy ticki, stany u gracza i jego pakiety przyjęte przez serwer."""
    game = new_server()
    stop = threading.Event()
    thread = threading.Thread(target=game.run, args=(stop,), daemon=True)
    addr = ("127.0.0.1", game.port)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer, contextlib.redirect_stderr(io.StringIO()):
        gamer.setblocking(False)
        thread.start()
        token = join(game, gamer)
        gamer.setblocking(False)
        time.sleep(0.3)
        me = next(iter(game.humans()))
        process = subprocess.Popen([sys.executable, "-c", FLOOD, str(game.port), str(seconds + 1), str(ports), data.hex()])
        time.sleep(0.7)                               # program zalewający musi się uruchomić
        with contextlib.suppress(OSError):            # stany z czasu uruchamiania się nie liczą
            while gamer.recv(65536):
                pass
        start, tick, states, sent, first = time.monotonic(), game.tick, 0, 0, me.input_seq or 0
        accepted, last = 0, me.input_seq
        while time.monotonic() - start < seconds - 0.5:
            sent += 1
            gamer.sendto(input_text(token, q=str(first + sent), sp=str(me.spawn_id), shot="0"), addr)
            time.sleep(1.0 / TICK_RATE)
            if me.input_seq != last:
                accepted, last = accepted + 1, me.input_seq
            with contextlib.suppress(OSError):
                while True:
                    states += (decode(gamer.recv(65536)) or {}).get("t") == "state"
        took = time.monotonic() - start
        ticks, states = (game.tick - tick) / took, states / took
        inside = me in game.players.values()
        process.wait(10)
        stop.set()
        thread.join(5)
    close(game)
    ok = ticks > TICK_RATE * 0.9 and states > TICK_RATE * 0.8 and inside
    check(ok, f"zalew: {name}: {ticks:.0f} tickow/s, {states:.0f} stanow/s u gracza, "
              f"przyjete ruchy gracza {100 * accepted // max(1, sent)}%")


def test_flood():
    flood("smieci", b'{"t":"x","a":1111}')
    flood("spakowane 250 KB", zlib.compress(b'"' + b"a" * 250000 + b'"', 9))
    flood("z wielu portow", b'{"t":"x","a":1111}', ports=200)
    flood("prosby o wejscie z wielu portow", encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Obcy", "map": "0" * 64, "sid": "0" * 16}), ports=200)


def test_limits():
    """Limity na adres: gracz i obcy z tego samego IP mają osobne; spakowane tylko od gracza."""
    game = new_server()
    game.send = lambda data, addr: True
    now = [100.0]
    real, server.clock = server.clock, lambda: now[0]
    try:
        game.handle(hello(game), PLAYER)
        others = sum(game.accept_packet(b"{}", (PLAYER[0], 6000 + i)) for i in range(1000))
        mine = sum(game.accept_packet(b"{}", PLAYER) for _ in range(1000))
        check(others == mine == server.ADDR_PACKETS, f"limit na sekunde: obcy {others}, gracz z tego samego adresu {mine}")
        now[0] += 1.0
        check(game.accept_packet(b"{}", PLAYER), "po sekundzie limit liczy sie od nowa")
        check(game.accept_packet(NESTED, PLAYER) and not game.accept_packet(NESTED, STRANGER),
              "spakowane pakiety tylko od graczy")
        big = zlib.compress(encode({"t": "name", "name": "x" * 20000}))
        check(decode(big, server.PACKED_LIMIT) is None and decode(big) is not None, "maly limit rozpakowania w serwerze")
    finally:
        server.clock = real
    close(game)


def change_map(source, prepare=None, voters=True):
    """Runda, głosowanie i zmiana mapy w prawdziwej pętli. Zwraca (serwer, skrót nowej mapy, najdłuższy krok pętli w s)."""
    saved = server.VOTE_DELAY, server.ROUND_END_PAUSE, server.prepare_map, sys.stderr
    game = new_server()
    game.map_source, game.send = source, lambda data, addr: True
    longest = 0.0
    try:
        sys.stderr = io.StringIO()                   # ślad wymuszonego błędu nie jest tu potrzebny
        game.start()
        server.VOTE_DELAY, server.ROUND_END_PAUSE = 0.2, 0.4
        server.prepare_map = prepare or server.prepare_map
        game.handle(hello(game), PLAYER)
        player = game.players[PLAYER]
        game.end_round("koniec", -1)
        end = time.time() + 4.0
        while game.round_over and time.time() < end:
            player.last_seen = time.time()
            player.waiting_map = not voters
            if game.vote is not None:                # głos na ostatnią możliwość: przy głosowaniu na mapę to nowa mapa
                say(game, {"t": "vote", "id": game.vote.id, "i": len(game.vote.values) - 1}, PLAYER)
            start = time.perf_counter()
            game.step()
            longest = max(longest, time.perf_counter() - start)
            game.wait()
    finally:
        server.VOTE_DELAY, server.ROUND_END_PAUSE, server.prepare_map, sys.stderr = saved
        close(game)
    return game, game.map_package.sha, longest


def test_map_change():
    entry = next(e for e in server.vote_candidates() if e[1].path == mapa.find_map("domki_64_64"))

    def slow_source():
        time.sleep(0.8)
        return [entry]

    def slow_prepare(game_map):
        time.sleep(0.5)
        return real_prepare(game_map)

    def broken(*_):
        raise ValueError("test")

    real_prepare = server.prepare_map
    game, sha, longest = change_map(slow_source, slow_prepare)
    check(sha == entry[0] and not game.round_over, "glosowanie zmienia mape i zaczyna nowa runde")
    check(longest < 0.3, f"serwer nie staje, gdy mapy wczytuja sie w tle (najdluzszy krok {longest * 1000:.0f} ms)")
    game, sha, _ = change_map(lambda: [entry], broken)
    check(sha != entry[0] and not game.round_over, "blad przygotowania mapy: runda na starej mapie")
    path = os.path.join(TEMP, "zmieniona.json")       # 0.3.0.14: plik zmieniony między głosowaniem a wczytaniem
    shutil.copy(mapa.find_map("lesna_polana_32_21"), path)
    game, sha, _ = change_map(lambda: [(entry[0], server.MapFile(path, "Zmieniona", entry[0]), entry[2])])
    check(sha not in (entry[0], mapa.map_hash(mapa.map_bytes(mapa.load_file(path)))) and not game.round_over,
          "plik mapy zmieniony po glosowaniu: runda na starej mapie")
    game, sha, _ = change_map(broken)
    check(sha != entry[0] and not game.round_over, "blad wczytywania map: gra toczy sie dalej")
    game, sha, _ = change_map(slow_source, voters=False)
    check(sha != entry[0] and not game.round_over, "nikt nie glosuje: ta sama mapa, nowa runda")


def test_return_after_map_change():
    """0.3.0.12: gra padła, zanim wczytała nową mapę; uruchomiona ponownie (inny port) przejmuje misia i ma nim grać."""
    new = mapa.load_file(mapa.find_map("domki_64_64"))
    for mode in (MODE_DM, MODE_BOMB):
        for sid, silence in (("test", 0), ("inny", 2)):      # ta sama gra z innego portu i gra uruchomiona od nowa
            game = new_server()
            game.send = lambda data, addr: True
            game.set_mode(mode)
            game.handle(hello(game), PLAYER)
            game.switch_map(new, server.MapPackage(new))
            bear = game.players[PLAYER]
            bear.last_seen -= silence
            back = (PLAYER[0], PLAYER[1] + 1)
            game.handle({**hello(game, back), "sid": sid}, back)
            same = game.players.get(back) is bear and PLAYER not in game.players
            check(same and not bear.waiting_map and bear.alive,
                  f"powrot po awarii w czasie zmiany mapy ({mode}, {'ta sama gra' if sid == 'test' else 'nowa gra'}): mis wraca do gry")
            close(game)


def test_broken_bot():
    """0.3.0.12: wyjątek w myśleniu jednego bota – ten bot stoi, a reszta gra i gracz dostaje stany."""
    game = new_server()
    game.start(console=False)
    states = []
    game.send = lambda data, addr: states.append(decode(data)) or True
    game.handle(hello(game), PLAYER)
    broken, *others = [p for p in game.players.values() if p.is_bot]

    def think(*_):
        raise RuntimeError("test")
    broken.brain.think = think
    game.team_score = [2, 1]
    states.clear()
    started, places = game.tick, {p: (p.x, p.y) for p in [broken, *others]}
    errors_log = io.StringIO()
    with contextlib.redirect_stderr(errors_log):
        end = time.time() + 2
        while time.time() < end:
            game.players[PLAYER].last_seen = server.clock()
            game.step()                               # wyjątek stąd = test się wywraca
            time.sleep(0.005)
    count = sum(1 for m in states if m and m.get("t") == "state")
    moved = sum((p.x, p.y) != places[p] for p in others)
    check(count > 40 and game.tick - started > 40, f"zepsuty bot: gracz dostaje stany gry ({count} w 2 s)")
    check(moved == len(others) and (broken.x, broken.y) == places[broken], "zepsuty bot stoi, a pozostale boty graja")
    check(game.team_score == [2, 1] and not game.crashes, "zepsuty bot: runda trwa dalej")
    check(errors_log.getvalue().count("Traceback") == 3, "zepsuty bot: slad w dzienniku, ale bez zalewania go")
    close(game)


def test_concrete_walls():
    """0.4.0.1: betonowa ściana ('C') na parterze i na piętrze działa jak każda inna, stare mapy zostają bez zmian, a gra,
    która jej nie zna, dostaje odmowę z numerem wersji (wtedy proponuje aktualizację), a nie mapę, której nie wczyta."""
    all_maps = [mapa.load_file(path) for path in glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "mapy", "*.json"))]
    old_maps = [m for m in all_maps if not m.has_roofs and not m.trees and not any("C" in row for story in m.stories for row in story.tiles)]
    check(len(old_maps) > 5 and all(m.to_dict()["version"] == 6 for m in old_maps), "mapy bez betonowych scian, dachow i drzewek: dalej format 6")
    plain = mapa.load_file(mapa.find_map("domki_64_64"))
    data = plain.to_dict()
    for story in data["stories"]:
        inner = [row[0] + row[1:-1].replace("W", "C").replace("#", "C") + row[-1] for row in story["tiles"][1:-1]]
        story["tiles"] = [story["tiles"][0], *inner, story["tiles"][-1]]      # brzeg mapy jest zawsze z cegły
    data["version"] = 7
    concrete = mapa.GameMap.from_dict(data)
    check(all("C" in "".join(st.tiles) for st in concrete.stories[:2]) and concrete.to_dict() == data, "betonowe sciany na parterze i pietrze: zapis i odczyt, format 7")
    check(concrete.columns == plain.columns and concrete.surfaces == plain.surfaces and concrete.parapets == plain.parapets
          and mapa.playable_modes(concrete) == mapa.playable_modes(plain), "beton zatrzymuje misie i kulki tak samo jak cegla")
    sent = []
    for known, name in (({}, "0.4.0.0"), ({"mf": 6}, "format 6"), ({"mf": "x"}, "zle pole"), ({"mf": 7}, "nowa")):
        game = new_server()
        game.send = lambda data, addr: sent.append(decode(data)) or True
        sent.clear()
        game.handle({**hello(game), "map": "", **known}, PLAYER)
        check(sent[-1]["t"] == "map", f"mapa bez betonu jest dla kazdej gry ({name})")
        game.handle({**hello(game), **known}, PLAYER)
        joined = PLAYER in game.players
        game.switch_map(concrete, server.MapPackage(concrete))
        sent.clear()
        game.handle({**hello(game), "map": "", **known}, PLAYER)
        if name == "nowa":
            check(joined and sent[-1]["t"] == "map" and PLAYER in game.players, "nowa gra dostaje mape z betonem")
        else:
            check(joined and rejected_version(sent[-1].get("why")) and PLAYER not in game.players, f"stara gra ({name}) dostaje odmowe po zmianie mapy")
            sent.clear()
            game.handle({**hello(game), "map": "", **known}, PLAYER)
            check(rejected_version(sent[-1].get("why")) and not game.humans(), "...i przy wejsciu na serwer")
        close(game)


def roof_map(edge):
    """Domek 10x6 na mapie 16x10: parter, dwa piętra i dach z papy nad piętrem 2; schody na zmianę w dwóch rzędach.
    edge – kratki brzegu dachu: "=" murek, "." otwarta krawędź."""
    w, h, stories = 16, 10, []
    for k in range(4):
        tiles = [["#" if x in (0, w - 1) or y in (0, h - 1) else "-" if k else "." for x in range(w)] for y in range(h)]
        heights = [["0"] * w for _ in range(h)]
        floors = [["d"] * w for _ in range(h)]
        for y in range(2, 8):
            for x in range(3, 13):
                rim = x in (3, 12) or y in (2, 7)
                tiles[y][x] = "." if not rim else edge if k == 3 else "W"
                floors[y][x] = "a" if k == 3 else "d"
        for i in range(6):                      # schody w górę i otwór nad schodami z niższego piętra
            if k < 3:
                heights[3 + k % 2][5 + i] = str(i + 1)
            if k and i:
                tiles[3 + (k - 1) % 2][5 + i] = "-"
        if k == 0:
            tiles[5][3] = "."
            tiles[1][1], tiles[8][14] = "b", "p"
        stories.append({"tiles": ["".join(row) for row in tiles], "heights": ["".join(row) for row in heights],
                        "floors": ["".join(row) for row in floors]})
    return {"format": "miski-ll-mapa", "version": 8, "name": "Dach", "author": "", "width": w, "height": h,
            "modes": [MODE_DM, MODE_TDM], "stories": stories}


def walk(m, x, y, z, angle, steps=120):
    """Miś idzie prosto przez steps ticków bez skakania; zwraca, gdzie stanął."""
    for _ in range(steps):
        x, y = m.move_with_collision(x, y, math.cos(angle) * 0.15, math.sin(angle) * 0.15, z)
        z = m.ground_height(x, y, z)
    return x, y, z


def test_roofs():
    """0.4.0.2: płaski dach nad piętrem 2."""
    data = roof_map("=")
    m, opened = mapa.GameMap.from_dict(data), mapa.GameMap.from_dict(roof_map("."))
    check(m.to_dict() == data and mapa.playable_modes(m) == [MODE_DM, MODE_TDM], "dach nad pietrem 2: zapis i odczyt, format 8")
    for change, what in (({"tiles": lambda row: row[:5] + "W" + row[6:]}, "sciany"), ({"heights": lambda row: row[:5] + "1" + row[6:]}, "podwyzszenia")):
        bad = json.loads(json.dumps(data))
        for field, edit in change.items():
            bad["stories"][3][field][5] = edit(bad["stories"][3][field][5])
        try:
            mapa.GameMap.from_dict(bad)
            check(False, f"nad pietrem 2 nie wolno stawiac: {what}")
        except ValueError:
            check(True, f"nad pietrem 2 nie wolno stawiac: {what}")
    top, stairs = 9.0, []
    for k in range(3):                          # po schodach: na każdym piętrze prosto przez wszystkie stopnie
        x, y, z = walk(m, 4.5, 3.5 + k % 2, 3.0 * k, 0.0)
        stairs.append(round(z, 2))
        x, y, z = walk(m, x, y, z, math.pi)
        stairs.append(round(z, 2))
    check(stairs == [3.0, 0.0, 6.0, 3.0, 9.0, 6.0], f"mis wchodzi po schodach na pietra i na dach i z nich schodzi ({stairs})")
    start = m.spawn_points[0]
    path = m.find_path(start[0], start[1], 11.5, 5.5, start[2], top)
    back = m.find_path(11.5, 5.5, start[0], start[1], top, start[2])
    check(path and back, "boty znaja droge na dach i z powrotem")
    edge = 8 - common.EDGE_WIDTH - 0.22         # środek misia opartego o murek na dolnym brzegu dachu (y = 8)
    check(walk(m, 8.5, 5.5, top, math.pi / 2)[1:] != walk(opened, 8.5, 5.5, top, math.pi / 2)[1:]
          and edge - 0.15 <= walk(m, 8.5, 5.5, top, math.pi / 2)[1] <= edge and walk(m, 8.5, 5.5, top, math.pi / 2)[2] == top
          and walk(opened, 8.5, 5.5, top, math.pi / 2)[2] == 0.0,
          "murek zatrzymuje misia na dachu, a z otwartej krawedzi mozna zeskoczyc")
    # 0.4.0.3: cienki murek o połowę niższy – da się na niego wskoczyć i strzelać nad nim stromo w dół
    rail = top + common.EDGE_HEIGHT
    x, y, z = 8.5, edge, top
    vz, highest, stood = common.JUMP_SPEED, top, False
    for _ in range(60):                         # skok w stronę krawędzi: najpierw na murek, stamtąd krok i spadek na ziemię
        x, y = m.move_with_collision(x, y, 0, 0.02 if not stood else 0.1, z)
        vz -= common.GRAVITY / 60
        ground = m.ground_height(x, y, z)
        z = max(ground, z + vz / 60)
        vz = 0.0 if z <= ground else vz
        highest, stood = max(highest, z), stood or z == rail
    check(stood and highest < top + 1 and y > 8.22 and z < top, "na murek da sie wskoczyc, a z niego zeskoczyc na ziemie")
    check(m.move_with_collision(8.5, edge, 0, 0.1, top + 0.4) == (8.5, edge)
          and m.move_with_collision(8.5, edge, 0, 0.1, rail) == (8.5, edge + 0.1), "murek zatrzymuje misia tylko ponizej swojego wierzchu")
    check(m.move_with_collision(8.5, 7.8, 0, -0.1, top)[1] < 7.8, "mis stojacy w murku moze z niego wyjsc")
    pitch, eye = -math.radians(55), top + 1.25
    down = m.trace_shot(8.5, edge, eye, math.pi / 2, pitch)
    check(abs(edge + down - 9) < 0.01 and eye + math.tan(pitch) * down < top - 0.6, "zza murka da sie strzelac stromo w dol, tuz przy budynku")
    low = m.trace_shot(8.5, 6.5, top + 0.3, math.pi / 2, 0.0)
    check(abs(low - (1.5 - common.EDGE_WIDTH)) < 1e-6 and abs(m.trace_shot(8.5, 8.5, top + 0.3, -math.pi / 2, 0.0) - 0.5) < 1e-6
          and m.trace_shot(8.5, 6.5, rail + 0.05, math.pi / 2, 0.0) > 2, "kulki odbijaja sie od murka, a nad nim leca dalej")
    outside = roof_map("=")                     # ostatni stopień schodów z zewnątrz (2, 5): przy nim nie ma murka, obok jest
    story = outside["stories"][2]
    story["tiles"][5], story["heights"][5] = "#-." + story["tiles"][5][3:], "006" + story["heights"][5][3:]
    gate = mapa.GameMap.from_dict(outside)
    check((3, 5) not in gate.rails and (3, 4) in gate.rails and walk(gate, 2.5, 5.5, top, 0.0)[0] > 5
          and walk(gate, 6.5, 5.5, top, math.pi)[0] < 2.6, "przy szczycie schodow z zewnatrz murek zostawia przejscie")
    stuck, rng = 0, random.Random(8)            # losowy bieg po domku: miś nigdy nie klinuje się pod stropem
    x, y, z = 4.5, 5.5, 0.0
    for i in range(20000):
        if i % 15 == 0:
            angle = rng.uniform(0, 2 * math.pi)
        x, y = m.move_with_collision(x, y, math.cos(angle) * 0.15, math.sin(angle) * 0.15, z)
        z = m.ground_height(x, y, z)
        stuck += m._blocked(x, y, 0.22, z)
    check(not stuck, f"mis biegajacy po schodach nigdy nie klinuje sie pod stropem ({stuck})")
    hits = []
    for _ in range(3000):                       # kulki z góry i z dołu w losowe miejsca dachu, z dala od otworu na schody
        x, y, a = rng.uniform(4.1, 11.9), rng.uniform(5.1, 6.9), rng.uniform(0, 2 * math.pi)
        for z, pitch in ((top + 1.25, -1.45), (top - 0.8, 1.45)):
            dist = m.trace_shot(x, y, z, a, pitch)
            hits.append(z + math.tan(pitch) * dist >= top - 0.01 if pitch < 0 else z + math.tan(pitch) * dist <= top - 0.19)
    check(all(hits), "kulki nie przelatuja przez dach ani z gory, ani z dolu")

    game = new_server()
    game.send = lambda data, addr: True
    game.switch_map(m, server.MapPackage(m))
    known = {**hello(game), "map": "", "mf": 7}
    sent = []
    game.send = lambda data, addr: sent.append(decode(data)) or True
    game.handle(known, PLAYER)
    check(rejected_version(sent[-1].get("why")), "gra 0.4.0.1 dostaje na mapie z dachem odmowe z numerem wersji")
    close(game)


def test_upper_grass():
    """0.4.0.6: trawa na piętrze (podziemia pod poziomem ziemi) to sam wygląd, ale starsza gra takiej mapy nie wczyta."""
    plain = mapa.GameMap.from_dict(roof_map("="))
    data = roof_map("=")
    data["version"] = 9
    for story in data["stories"][1:3]:
        story["floors"] = ["".join("t" if ch == "." else kind for ch, kind in zip(*rows)) for rows in zip(story["tiles"], story["floors"])]
    m = mapa.GameMap.from_dict(data)
    check(m.to_dict() == data and "t" in "".join(data["stories"][1]["floors"]), "trawa na pietrach: zapis i odczyt, format 9")
    check(plain.format_version == 8, "mapa z dachem, ale bez trawy na pietrze: dalej format 8")
    check(m.columns == plain.columns and m.rails == plain.rails and mapa.playable_modes(m) == mapa.playable_modes(plain), "po trawie na pietrze chodzi sie jak po deskach")
    sent = []
    for known in (8, 9):
        game = new_server()
        game.send = lambda data, addr: True
        game.switch_map(m, server.MapPackage(m))
        sent.clear()
        game.send = lambda data, addr: sent.append(decode(data)) or True
        game.handle({**hello(game), "map": "", "mf": known}, PLAYER)
        check(sent[-1]["t"] == "map" if known == 9 else rejected_version(sent[-1].get("why")),
              "nowa gra dostaje mape z trawa na pietrze" if known == 9 else "gra 0.4.0.5 dostaje na niej odmowe z numerem wersji")
        close(game)


def test_trees():
    """0.5.1.0: drzewko ('T') zajmuje całą kratkę i zatrzymuje kulki, z piętra strzela się nad nim, a starsza gra dostaje odmowę."""
    size = 12
    rows = ["#" * size] + ["#" + "." * (size - 2) + "#"] * (size - 2) + ["#" * size]
    rows[5] = "#S...T...S.#"
    data = {"format": "miski-ll-mapa", "version": 10, "name": "Las", "author": "", "width": size, "height": size, "modes": ["dm"],
            "stories": [{"tiles": rows, "heights": ["0" * size] * size, "floors": ["t" * size] * size}]}
    m = mapa.GameMap.from_dict(data)
    check(m.to_dict() == data and m.trees == [(5.5, 5.5, 0.0)] and mapa.playable_modes(m) == ["dm"], "drzewko: zapis i odczyt, format 10")
    check(all(abs(m.trace_shot(2.5, 5.5, z, 0.0, 0.0) - 2.5) < 0.01 for z in (0.2, common.EYE_HEIGHT, common.EYE_HEIGHT + 0.95)),
          "drzewko zatrzymuje kulki, takze w skoku")
    check(m.trace_shot(2.5, 5.5, 3 + common.EYE_HEIGHT, 0.0, 0.0) > 7, "z wysokosci pietra strzela sie nad drzewkiem")
    x, y = 4.5, 5.5
    for _ in range(40):
        x, y = m.move_with_collision(x, y, 0.1, 0.0, 0.0)
    path = m.find_path(2.5, 5.5, 8.5, 5.5)
    check(x < 5 and path and (5.5, 5.5) not in path and not m.cell_surfaces(5, 5), "przez drzewko nie da sie przejsc, boty je obchodza")
    sent = []
    for known in (9, 10):
        game = new_server()
        game.send = lambda data, addr: True
        game.switch_map(m, server.MapPackage(m))
        sent.clear()
        game.send = lambda data, addr: sent.append(decode(data)) or True
        game.handle({**hello(game), "map": "", "mf": known}, PLAYER)
        check(sent[-1]["t"] == "map" if known == 10 else rejected_version(sent[-1].get("why")),
              "nowa gra dostaje mape z drzewkiem" if known == 10 else "gra 0.5.0.6 dostaje na niej odmowe z numerem wersji")
        close(game)
    up = dict(data, stories=data["stories"] + [{"tiles": ["#" * size] + ["#" + "-" * (size - 2) + "#"] * (size - 2) + ["#" * size]} for _ in range(3)])
    up["stories"][3] = {"tiles": [r.replace("-", "T", 1) if i == 3 else r for i, r in enumerate(up["stories"][3]["tiles"])]}
    try:
        mapa.GameMap.from_dict(up)
        check(False, "drzewko nad pietrem 2 powinno byc odrzucone")
    except ValueError:
        check(True, "nad pietrem 2 nie ma drzewek")


def test_smoke():
    """0.5.2.0: zielona mgiełka po bąku (klawisz P)."""
    size = 16
    rows = ["#" * size] + ["#" + "." * (size - 2) + "#"] * (size - 2) + ["#" * size]
    rows[1] = "#S" + "." * (size - 4) + "S#"
    m = mapa.GameMap.from_dict({"format": "miski-ll-mapa", "version": 10, "name": "Polana", "author": "", "width": size, "height": size, "modes": ["dm"],
                                "stories": [{"tiles": rows, "heights": ["0" * size] * size, "floors": ["t" * size] * size}]})
    now = [server.clock()]
    real, server.clock = server.clock, lambda: now[0]
    game = server.GameServer(0, m, MODE_DM, bot_slots=2)
    game.log = lambda text: None
    game.send = lambda data, addr: True
    try:
        game.start()
        game.handle(hello(game), PLAYER)
        p, bot = game.players[PLAYER], next(b for b in game.players.values() if b.is_bot)
        number = itertools.count(1)

        def press(gas, **more):
            say(game, {"t": "input", "q": next(number), "x": p.x, "y": p.y, "z": p.z, "a": 0, "sp": p.spawn_id, "shot": 0, "g": gas, **more}, PLAYER)

        def state():
            game.tick += 1
            return decode(game.state_message())
        press(3)
        check(not game.smokes and not p.gassed, "pierwszy pakiet gry tylko ustala licznik mgielki")
        p.x, p.y, bot.x, bot.y, bot.z = 8.0, 8.0, 2.0, 8.0, 0.0
        see = lambda: bot.brain.visible_enemy(game, now[0])  # noqa: E731
        check(see() is not None and see()[2] is p, "bot widzi misia bez mgielki")
        press(4)
        first = state()
        check(len(game.smokes) == 1 and first["sm"][0][:5] == [1, p.id, 8.0, 8.0, 0.0] and first["su"] == [p.id], "bak daje chmure, stan gry ja przekazuje")
        now[0] += 1.0
        check(see() is None, "przez mgielke bot nie widzi misia")
        bot.x = 7.2
        check(see() is not None, "z bliska bot widzi misia takze w mgielce")
        bot.x, bot.y, p.x, p.y = 2.0, 13.0, 13.0, 13.0
        check(see() is not None, "mgielka z boku nie przeszkadza")
        press(5)
        game.knock_out(p)
        game.respawn(p)
        press(6)
        press(7)
        check(len(game.smokes) == 1, "drugi bak w tej samej rundzie nie dziala, takze po odrodzeniu")
        now[0] += common.SMOKE_LIFE
        p.last_seen = now[0]
        game.update()
        rows_later = [s["sm"] for s in (state() for _ in range(20)) if "sm" in s]
        check(not game.smokes and len(rows_later) >= 3 and rows_later[-1] == [], "chmura znika po czasie")
        game.end_round("Koniec", -1)
        press(8)
        check(not game.smokes, "po koncu rundy P nie dziala")
        game.restart_round()
        check(not p.gassed, "nowa runda: znowu mozna")
        press(9)
        check(len(game.smokes) == 1, "bak w nowej rundzie")
        for bad in ("x", None, [1], 1e400):
            press(bad)
        press(-5)
        check(len(game.smokes) == 1, "zepsuty licznik nic nie robi")
        game.clear_floor()
        for b in list(game.players.values()):
            b.alive = True
            game.pass_gas(b, now[0])
        check(len(game.smokes) == len(game.players), "kazdy mis ma swoja mgielke")
    finally:
        server.clock = real
        close(game)


def test_map_index():
    """0.3.0.14: spis map do głosowania nie wczytuje plików, które gra już zna."""
    server.map_choices()
    loaded, real = [], mapa.load_file
    mapa.load_file = lambda path: loaded.append(path) or real(path)
    try:
        found = server.vote_candidates()
        check(len(found) > 5 and not loaded, f"mapy do glosowania ze spisu: {len(found)}, wczytanych plikow {len(loaded)}")
    finally:
        mapa.load_file = real
    good = all(sha == mapa.map_hash(mapa.map_bytes(gm)) and modes == mapa.playable_modes(gm) and entry.name == gm.name
               for sha, entry, modes in found for gm in [mapa.load_file(entry.path)])
    check(good, "...a skroty, nazwy i tryby zgadzaja sie z plikami")


def test_write_file():
    """0.3.0.14: wspólny bezpieczny zapis pliku; nieudany zostawia stary plik i nie śmieci."""
    folder = tempfile.mkdtemp(dir=TEMP)
    path = os.path.join(folder, "nowy", "plik.json")
    write_json(path, {"miś": 1})
    write_json(path, {"miś": 2})
    try:
        write_file(path, "\ud800")                    # tego nie da się zapisać w UTF-8
        failed = False
    except ValueError:
        failed = True
    check(failed and read_json(path) == {"miś": 2} and os.listdir(os.path.dirname(path)) == ["plik.json"],
          "zapis pliku: podmiana w calosci, po bledzie zostaje stary")


def test_crash_log():
    """0.3.0.14: awaria poza Pythonem (tu: wymuszona) zostawia ślad w dzienniku, także po jego skróceniu."""
    code = ("import faulthandler, dziennik; dziennik.setup('awaria', max_bytes=200); print('x' * 300); print('po skroceniu'); "
            "faulthandler._sigsegv()")
    subprocess.run([sys.executable, "-c", code], capture_output=True, timeout=30, cwd=os.path.dirname(os.path.abspath(__file__)))
    path = os.path.join(settings.settings_dir(), "awaria.log")
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    check("po skroceniu" in text and "atal" in text and "File" in text, "awaria silnika zostawia slad w dzienniku")


def test_vote_maps():
    """0.3.0.9: głosowanie na tryb i mapę tylko z map wybranych w ustawieniu mapy_losowane."""
    small, big = "miodowy_most_32_21.json", "domki_64_64.json"      # mała mapa nie ma bomby
    comma = os.path.join(mapa.user_maps_dir(), "a, b.json")
    os.makedirs(os.path.dirname(comma), exist_ok=True)
    shutil.copy(mapa.find_map(small), comma)
    try:
        read = server.chosen_maps
        check(read("") == (None, []) and read(" , ") == (None, []), "mapy_losowane: puste = wszystkie mapy")
        check(read(f"{small},domki_64_64 , moje/a, b.json") == ({small, big, "moje/a, b.json"}, []),
              "...nazwy z .json i bez, przecinek w nazwie pliku")
        keys, warnings = read(f"{small}, nie_ma.json")
        check(keys == {small} and len(warnings) == 1, "...nieznana mapa: ostrzezenie, reszta dziala")
        keys, warnings = read("nie_ma.json")
        check(keys is None and len(warnings) == 2, "...same nieznane: ostrzezenie i wszystkie mapy")
    finally:
        os.remove(comma)

    def vote(keys, current, mode=None):
        """(tryby w głosowaniu, nazwy map w głosowaniu albo następna mapa bez głosowania, czy jest „Nie zmieniaj”)"""
        game = new_server()
        game.vote_maps, game.map = keys, mapa.load_file(mapa.find_map(current))
        game.map_package = server.MapPackage(game.map)
        game.load_maps()
        while not game.maps_ready():
            time.sleep(0.01)
        game.start_mode_vote(server.clock())
        modes = game.vote.values if game.vote is not None and game.vote.kind == "mode" else []
        game.vote = None
        game.start_map_vote(server.clock(), mode or modes[0])
        if game.vote is not None:
            names, stay = {m.name for _, m, _ in game.vote.values}, game.vote.labels[0].startswith("Nie zmieniaj")
        else:
            names, stay = {game.prepare_job[1].name if game.prepare_job else game.map.name}, False
        close(game)
        return modes, names, stay

    name = {key: mapa.load_file(mapa.find_map(key)).name for key in (small, big, "wielki_las_64_64.json", "lesna_polana_32_21.json")}
    modes, names, stay = vote({small, "lesna_polana_32_21.json"}, small)
    check(MODE_BOMB not in modes and modes and names == {name[small], name["lesna_polana_32_21.json"]} and stay,
          "glosowanie: tylko wybrane mapy i tylko ich tryby")
    modes, names, stay = vote({small, big}, "wielki_las_64_64.json", MODE_DM)
    check(MODE_BOMB in modes and names == {name[small], name[big]} and not stay, "...obecna mapa spoza wybranych nie zostaje")
    modes, names, stay = vote({small, big}, small, MODE_BOMB)
    check(names == {name[big]}, "...jedna wybrana mapa z trybem: bez glosowania na mape")
    modes, names, stay = vote({"zniknela.json"}, big, MODE_DM)
    check(names == {name[big]}, "...wybrane pliki zniknely: gra zostaje na obecnej mapie")
    modes, names, stay = vote(None, big, MODE_DM)
    check(set(modes) == set(MAP_MODES) and len(names) == server.VOTE_MAPS + 1 and stay, "...bez wyboru: losuje ze wszystkich map")


def test_state_size():
    """Dużo gorzej niż w prawdziwej grze: 16 misiów strzela co tick, na ziemi leży 90 broni, zmieniają się wyniki i zdarzenia."""
    game = new_server()
    game.bot_slots = 16
    game.sync_bots()
    bears, rng = list(game.players.values()), random.Random(5)
    for i in range(90):
        game.drops.append(server.Drop(1000 + i, rng.uniform(0, 60), rng.uniform(0, 60), 0.0, rng.randint(2, 6), 5, 1e12, 0.0))
    biggest, places, drops, shots, fired = 0, True, 0, set(), 0
    scores, events, last_drops = {}, None, 0
    for i in range(90):
        game.tick += 1
        if i < 60:
            for p in bears:
                p.x, p.y, p.a, p.score = rng.uniform(0, 60), rng.uniform(0, 60), rng.uniform(0, 6), p.score + (i % 10 == 0)
                game.add_shot(server.clock(), p, p.x, p.y, 1.0, p.a, 0.1, rng.uniform(1, 30), None, w=4)
                fired += 1
            if i % 5 == 0:
                game.add_event(f"Bardzo długie zdarzenie z polskimi literami ąęśćż numer {rng.random()}")
        data = game.state_message()
        msg = decode(data)
        biggest, places = max(biggest, len(data)), places and len(msg["p"]) == 16
        drops += "dr" in msg
        shots.update(row[9] for row in msg["sh"])
        if "dr" in msg:
            last_drops = len(msg["dr"])
        if "ev" in msg:
            events = msg["ev"]
        for row in msg["p"]:
            if len(row) == len(PLAYER_FIELDS):
                scores[row[0]] = row[PLAYER_FIELDS.index("s")]
    check(biggest <= server.STATE_LIMIT and places,
          f"duzy tlok: najwiekszy stan {biggest} bajtow (granica {server.STATE_LIMIT}), wszystkie misie w kazdym")
    check(drops > 3 and last_drops == 90 and events == [e for _, e in game.events]
          and scores == {p.id: p.score for p in bears}, "odlozone wyniki, zdarzenia i bron na ziemi dochodza")
    print(f"       (narysowane strzaly: {100 * len(shots) // fired}%)")
    close(game)


def test_items():
    """Beczułka: ile dodaje, kto jej nie bierze, kiedy wraca. Boty: ranny idzie po beczułkę, z samym psikaczem – po broń."""
    from common import GameMap, HEALTH_PICKUP, ITEM_RESPAWN, MAX_HP, MODE_DM, MODE_TDM
    rows = ["#" * 24] + ["#" + "." * 22 + "#" for _ in range(8)] + ["#" * 24]
    rows[1] = "#b" + "." * 20 + "p#"
    rows[4] = "#...G" + "." * 13 + "+....#"
    arena = GameMap.from_dict({"version": 5, "name": "Test", "modes": ["dm", "tdm"], "stories": [{"tiles": rows}]})
    copy = GameMap.from_dict(arena.to_dict())
    check([i[3] for i in copy.items] == ["G", "+"], "beczulka w pliku mapy")
    real, now = server.clock, [1000.0]
    server.clock = lambda: now[0]
    try:
        def start(mode, bots):
            old = new_server()
            close(old)
            game = server.GameServer(old.port, arena, mode, bot_slots=bots)
            game.log = lambda text: None
            game.sync_bots()
            return game, list(game.players.values())

        def play(game, seconds, done):
            for _ in range(int(seconds * TICK_RATE)):
                now[0] += 1 / TICK_RATE
                game.tick += 1
                game.update()
                if done():
                    return True
            return False

        game, (bear,) = start(MODE_DM, 1)
        kit = 1
        x, y, z, _ = arena.items[kit]

        def step_on(hp):
            bear.hp, bear.x, bear.y, bear.z = hp, x, y, z
            game.update_items(now[0])
            return bear.hp

        check(step_on(MAX_HP) == MAX_HP and game.items_back[kit] == 0, "zdrowy mis nie zabiera beczulki")
        check(step_on(10) == 10 + HEALTH_PICKUP and step_on(10) == 10, f"beczulka dodaje {HEALTH_PICKUP} HP i znika")
        now[0] += ITEM_RESPAWN + 0.1
        check(step_on(70) == MAX_HP, "po czasie lezy nowa, a zdrowie nie przekracza 100")
        now[0] += ITEM_RESPAWN + 0.1
        bear.hp, bear.x, bear.y = MAX_HP, 12.5, 7.5
        check(play(game, 12, lambda: bool(bear.owned)), "bot z samym psikaczem idzie po bron")
        bear.hp = 30
        check(play(game, 12, lambda: bear.hp == 90), "ranny bot idzie po beczulke")
        close(game)

        game, bears = start(MODE_TDM, 4)
        mates = [p for p in bears if p.team == bears[0].team]
        for p in bears:
            p.x, p.y = (3.5, 7.5) if p in mates else (20.5, 1.5)
            p.owned, p.ammo = set(), {}
        for p in mates:
            p.brain.server, game.bot_plans = game, 2
            p.brain.item_move(game, now[0])
        check(sum(1 for p in mates if p.brain.item) == 1, "po te sama bron idzie tylko jeden z druzyny")
        close(game)
    finally:
        server.clock = real


def test_weapon_power():
    """Szturmak: z bliska trafia zawsze, na 15 kratkach ok. 65% kulek. Polewaczka: tyle samo na 10 kratkach. Bazia: prędkość kuli, trafienie wprost i odłamki."""
    import random
    from common import GameMap, BAZOOKA_DAMAGE, BAZOOKA_FRAG_DAMAGE, BAZOOKA_SPEED, MODE_DM, WEAPON_BAZOOKA, WEAPON_RIFLE, WEAPON_SMG
    rows = ["#" * 40] + ["#" + "." * 38 + "#" for _ in range(10)] + ["#" * 40]
    rows[1] = "#b" + "." * 36 + "p#"
    arena = GameMap.from_dict({"version": 5, "name": "Test", "modes": ["dm"], "stories": [{"tiles": rows}]})
    real, now, state = server.clock, [1000.0], random.getstate()
    server.clock = lambda: now[0]
    try:
        random.seed(1)
        old = new_server()
        close(old)
        game = server.GameServer(old.port, arena, MODE_DM, bot_slots=2)
        game.log = lambda text: None
        game.sync_bots()
        shooter, target = list(game.players.values())
        shooter.x, shooter.y, shooter.z, shooter.a, shooter.p = 3.5, 5.5, 0.0, 0.0, 0.0
        hurts = []
        game.hurt = lambda who, victim, damage: hurts.append((now[0], damage))

        def hits(weapon, distance, shots=4000):
            target.x, target.y, target.z = shooter.x + distance, shooter.y, 0.0
            hurts.clear()
            for _ in range(shots):
                shooter.owned, shooter.weapon, shooter.ammo = {weapon}, weapon, {weapon: 9}
                game.fire(shooter)
            game.shots.clear()
            return len(hurts) / shots

        near, far = hits(WEAPON_RIFLE, 4), hits(WEAPON_RIFLE, 15)
        check(near > 0.99 and 0.61 < far < 0.69, f"szturmak: z bliska {near:.0%}, na 15 kratkach {far:.0%} trafien")
        near, far = hits(WEAPON_SMG, 4), hits(WEAPON_SMG, 10)
        check(near > 0.97 and 0.61 < far < 0.69, f"polewaczka: z bliska {near:.0%}, na 10 kratkach {far:.0%} trafien")

        def rocket(x, y):
            target.x, target.y, target.z = x, y, 0.0
            hurts.clear()
            shooter.owned, shooter.weapon, shooter.ammo = {WEAPON_BAZOOKA}, WEAPON_BAZOOKA, {WEAPON_BAZOOKA: 6}
            start = now[0]
            game.fire(shooter)
            while game.rockets:
                now[0] += 1 / TICK_RATE
                game.update_rockets(now[0])
            return [(t - start, damage) for t, damage in hurts]

        (flight, damage), = rocket(shooter.x + 20, shooter.y)
        check(damage == BAZOOKA_DAMAGE == 440 and abs(flight - 19.6 / BAZOOKA_SPEED) < 0.06, f"bazia: 20 kratek w {flight:.2f} s, wprost {damage} HP")
        shards = [damage for _ in range(40) for _, damage in rocket(38.0, 6.6)]
        check(BAZOOKA_FRAG_DAMAGE == 55 and shards and all(d % 55 == 0 for d in shards), "bazia: odlamek zabiera 55 HP")

        def burst(distance, count=600):              # wybuch przy podłodze, miś w podanej odległości
            target.x, target.y, target.z = 10.0 + distance, 5.5, 0.0
            hurts.clear()
            for _ in range(count):
                shot = server.Rocket(1, shooter, 10.0, 5.5, 0.3, 0.0, 0.0, 30.0, now[0])
                game.rockets.append(shot)
                game.explode_rocket(shot, 0.0, None)
            game.shots.clear()
            return len(hurts)

        check(burst(5.9) > 0 and burst(6.2) == 0, "bazia: odlamki dolatuja na 5,75 kratki")
        close(game)
    finally:
        server.clock = real
        random.setstate(state)


def test_choice_and_balance():
    """Drużyny wybierają użytkownicy i jednocześnie działa autobalans (0.5.2.5)."""
    game = new_server()
    game.bot_slots, game.skill_every, game.team_choice = 6, 5, True
    game.send = lambda data, addr: True
    addresses = [("127.0.0.1", 43000 + i) for i in range(5)]

    def people():
        return sorted(game.team_people())

    def even():
        total = [h + b for h, b in zip(game.team_people(), game.team_bots())]
        return abs(total[0] - total[1]) <= 1

    def join(i, team):
        game.handle({**hello(game, addresses[i]), "name": f"Gracz{'ABCDE'[i]}", "sid": f"{i:016x}"}, addresses[i])
        p = game.players[addresses[i]]
        asked = p.choosing
        say(game, {"t": "team", "i": team}, addresses[i])
        return p, asked

    a, asked = join(0, 0)
    check(asked and not a.choosing and a.team == 0, "autobalans wlaczony: gracz dalej wybiera druzyne")
    b, _ = join(1, 0)
    check(not b.choosing and b.team == 0 and even(), "drugi gracz wchodzi do druzyny kolegi: dwoch ludzi przeciw botom")
    say(game, {"t": "team", "i": 1}, addresses[1])
    c, _ = join(2, 0)
    d, _ = join(3, 1)
    check([p.team for p in (a, b, c, d)] == [0, 1, 0, 1], "gracze sami wybrali druzyny, po dwoch")
    game.bot_slots = 4                               # sami ludzie, bez botow, ktore wyrownalyby roznice
    game.sync_bots()
    say(game, {"t": "team", "i": 1}, addresses[0])
    check(a.team == 0 and not game.bots(), "bez botow przy rownych druzynach nikt nie przechodzi do drugiej")
    changes = []
    for _ in range(5):
        for p, frags in zip((a, b, c, d), (20, 4, 18, 2)):        # najlepsi (A i C) są razem
            p.played, p.score, p.deaths = 200.0, frags, 10
        game.end_round("koniec", 0)
        before = [p.team for p in (a, b, c, d)]
        game.restart_round()
        changes.append(before != [p.team for p in (a, b, c, d)])
    check(changes == [False] * 4 + [True] and a.team != c.team and people() == [2, 2], "autobalans rozdziela najlepszych, choc druzyny wybieraja gracze")

    e, _ = join(4, 0)
    game.stats.since = 5                             # autobalans w chwili, gdy ktoś dopiero wybiera drużynę
    game.ask_team(e)
    game.restart_round()
    check(e.choosing and people() == [2, 2] and game.stats.since == 0, "autobalans pomija gracza, ktory wybiera druzyne")
    say(game, {"t": "team", "i": -1}, addresses[4])
    check(people() == [2, 3] and even(), "po wyborze druzyny sa rowne (najwyzej 1 roznicy)")

    for due, choosing in ((0, True), (5, False)):    # z „każdy na każdego” do flag
        game.set_mode(MODE_DM)
        for p in game.humans():
            p.choosing = False
        game.stats.since = due
        game.start_next_round(MODE_CTF)
        check(all(p.choosing == choosing for p in game.humans()) and (choosing or people() == [2, 3]),
              "po dm " + ("gracze wybieraja druzyny" if choosing else "autobalans od razu dzieli graczy"))

    path = os.path.join(TEMP, "stary-opis.cfg")      # serwer.cfg z wersji do 0.5.2.4: wartości zostają, opisy są nowe
    with open(path, "w", encoding="utf-8") as f:
        f.write("// moja notatka\n// Przydział do drużyn (we wszystkich trybach poza dm): auto = dobiera serwer, wybor = wybierają gracze\n"
                'druzyny "wybor"\n// Gdy włączone, drużyny zawsze dobiera serwer – gracze ich nie wybierają ani nie zmieniają.\nwyrownywanie "10"\n')
    values = ServerConfig(path).load()
    with open(path, encoding="utf-8") as f:
        text = f.read()
    check((values["druzyny"], values["wyrownywanie"]) == ("wybor", 10) and "zawsze dobiera" not in text and "Przydział" not in text
          and text.startswith("// moja notatka\n// Czy drużyny"), "stary serwer.cfg: ustawienia zostaja, opisy sa aktualne")

    rng, state = random.Random(5), random.getstate()
    random.seed(5)
    now, real = [server.clock()], server.clock
    server.clock = lambda: now[0]
    game.join_limit, game.bot_slots = 0, 6
    try:
        for choice in (True, False):
            game.team_choice, bad, together = choice, 0, 0
            for address in list(game.players):
                game.remove(address, "wychodzi")
            for _ in range(2000):                    # losowe wejścia, wyjścia, prośby o zmianę drużyny i nowe mecze
                i, what = rng.randrange(5), rng.random()
                if addresses[i] not in game.players:
                    join(i, rng.choice((0, 1, -1)))
                elif what < 0.3:
                    game.remove(addresses[i], "wychodzi")
                    game.sync_bots()
                elif what < 0.4:
                    game.stats.since = 5
                    game.restart_round()
                else:
                    say(game, {"t": "team", "i": rng.choice((0, 1, -1))}, addresses[i])
                game.balance_teams(now[0])
                now[0] += server.BALANCE_WAIT + 1
                game.balance_teams(now[0])
                bad += not even() or (not choice and people()[1] - people()[0] > 1)
                together += people()[0] == 0 and people()[1] > 1
            check(not bad and (together > 0) == choice, f"2000 losowych zdarzen, wybor druzyn {choice}: druzyny zawsze rowne")
    finally:
        server.clock = real
        random.setstate(state)
    close(game)

    friends = [("a", 0, 1.0), ("b", 0, 1.0)]        # dwoch ludzi razem przeciw dwom botom
    check(split_teams(friends, 2, 1.0, 3)[0] == [] and len(split_teams(friends, 2, 0.3, 3)[0]) == 1 and len(split_teams(friends, 2, 1.0)[0]) == 1,
          "autobalans liczy boty: rowne sily = koledzy zostaja razem, slabe boty = rozdziela")
    rng, bad, worst = random.Random(7), 0, 0.0
    for _ in range(200):
        group = [(i, rng.randint(0, 1), rng.uniform(0.2, 3.0)) for i in range(rng.randint(2, 7))]
        bots, bot = rng.randint(0, 6), rng.uniform(0.2, 2.0)
        moved, brown, power = split_teams(group, bots, bot, 1 + bots)
        size = sum((t == 0) != (i in moved) for i, t, _ in group) + brown
        bad += abs(2 * size - len(group) - bots) > 1 or not 0 <= brown <= bots
        best = min(abs(sum(p[2] if c else -p[2] for p, c in zip(group, sides)) + (2 * b - bots) * bot)
                   for sides in itertools.product((0, 1), repeat=len(group)) for b in range(bots + 1)
                   if abs(2 * (sum(sides) + b) - len(group) - bots) <= 1)
        worst = max(worst, (abs(power[0] - power[1]) - best) / sum(power))
    check(not bad and worst <= 0.0501, f"podzial z botami: cale druzyny rowne, sily bliskie najlepszym (najwyzej {worst:.1%} gorzej)")


def test_skill():
    """Wyrównywanie drużyn według skuteczności (0.2.3.0)."""
    rng, worst, uneven = random.Random(3), 0.0, 0
    for _ in range(300):
        people = [(i, rng.randint(0, 1), rng.uniform(0.2, 3.0)) for i in range(rng.randint(2, 9))]
        bots, bot = rng.randint(0, 6), rng.uniform(0.2, 2.0)
        moved, brown_bots, power = split_teams(people, bots, bot)
        teams = [1 - t if i in moved else t for i, t, _ in people]
        sizes = [teams.count(0), teams.count(1)]
        full = [sizes[0] + brown_bots, sizes[1] + bots - brown_bots]
        uneven += abs(sizes[0] - sizes[1]) > 1 or abs(full[0] - full[1]) > 1
        best = min(abs(sum(p[2] if c else -p[2] for p, c in zip(people, sides)) + (2 * b - bots) * bot)
                   for sides in itertools.product((0, 1), repeat=len(people)) if abs(2 * sum(sides) - len(people)) <= 1
                   for b in range(bots + 1) if abs(2 * (sum(sides) + b) - len(people) - bots) <= 1)
        worst = max(worst, (abs(power[0] - power[1]) - best) / sum(power))
    check(not uneven, "podzial wedlug skutecznosci: druzyny rowne liczebnie")
    check(worst <= 0.0501, f"podzial wedlug skutecznosci: sily bliskie najlepszym (najwyzej {worst:.1%} gorzej)")
    check(split_teams([("a", 0, 1.0), ("b", 0, 1.0), ("c", 1, 1.0), ("d", 1, 1.0)], 0, 1.0)[0] == [],
          "rowne druzyny: nikt nie zmienia druzyny")

    path = os.path.join(TEMP, "statystyki.json")
    game = new_server()
    game.bot_slots, game.skill_every, game.team_choice = 0, 5, False
    game.stats = PlayerStats(path)
    game.send = lambda data, addr: True
    addresses = [("127.0.0.1", 41000 + i) for i in range(4)]
    for i, address in enumerate(addresses):
        game.handle({**hello(game, address), "name": f"Gracz{'ABCD'[i]}", "sid": f"{i:016x}"}, address)
    players = [game.players[a] for a in addresses]
    for p, team in zip(players, (0, 0, 1, 1)):
        p.team = team                                # dwaj najlepsi (A i B) razem
    changes = []
    for number in range(5):
        for p, frags in zip(players, (20, 18, 4, 2)):
            p.played, p.score, p.deaths = 200.0, frags, 10
        game.end_round("koniec", 0)
        before = [p.team for p in players]
        game.restart_round()
        changes.append(before != [p.team for p in players])
    check(changes == [False] * 4 + [True] and players[0].team != players[1].team, "co 5 meczow najlepsi trafiaja do roznych druzyn")
    team = players[0].team
    say(game, {"t": "team", "i": 1 - team}, addresses[0])
    check(players[0].team == team, "druzyny dobiera serwer: gracz nie zmienia druzyny")
    close(game)
    test_choice_and_balance()
    again = PlayerStats(path)
    check(len(again.players) == 4 and all(len(e["mecze"]) == 5 for e in again.players.values()) and again.since == 0,
          "wyniki graczy wracaja z pliku")
    again.path = None
    for _ in range(30):
        again.add_match(MODE_CTF, [("graczd", "D\"}, ", 200, 50, 0, 0), ("nowy", "Nowy", 10, 5, 0, 0)], [], 30)
    check(len(again.players["graczd"]["mecze"]) == 20 and "nowy" not in again.players, "pamietamy 20 meczow; krotka gra sie nie liczy")
    again.path = path
    again.save()
    check(PlayerStats(path).players == again.players, "zapis i odczyt pliku wynikow: dokladnie to samo")
    check(again.skills(["nieznany"], 30, MODE_CTF, 5)[0]["nieznany"] == 1.0, "nieznany gracz ma srednia")
    saved = sys.stdout
    for text in ("{", "[]", '{"gracze": {"a": 5}, "boty": {}}', "[" * 100000):
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        try:
            sys.stdout = io.StringIO()
            broken = PlayerStats(path)
            broken.add_match(MODE_CTF, [("a", "A", 100, 1, 1, 0)], [], 30)
        finally:
            sys.stdout = saved
        check(len(PlayerStats(path).players) == 1, "zepsuty plik wynikow: serwer liczy od nowa")


class RoundGame:
    """Serwer w trybie rundowym z udawanym zegarem, bez botów. Gracze stoją tam, gdzie postawi ich test."""

    def __init__(self, mode, people=2, limit=2):
        self.now, self.count = 1000.0, 0
        self.real_clock, server.clock = server.clock, lambda: self.now
        self.game = server.GameServer(free_port(), mapa.load_file(mapa.find_map("miodowe_pola_50_40")), mode, bot_slots=0, rounds_limit=limit)
        self.game.log = lambda text: None
        self.game.send = lambda data, addr: True
        self.people = [self.join() for _ in range(people)]

    def join(self):
        address = ("127.0.0.1", 42000 + self.count)
        self.game.handle({**hello(self.game, address), "name": f"Gracz{'ABCDEF'[self.count]}", "sid": f"{self.count:016x}"}, address)
        self.count += 1
        return self.game.players[address]

    @property
    def rules(self):
        return self.game.rules

    def run(self, seconds, until=lambda: False):
        for _ in range(int(seconds * TICK_RATE)):
            self.now += 1 / TICK_RATE
            self.game.tick += 1
            for p in self.game.players.values():
                p.last_seen = p.last_active = self.now
            self.game.update()
            if until():
                return True
        return False

    def stage(self, name, seconds=30.0):
        """Czeka na stan rundy: "start", "play" albo "pause"."""
        return self.rules.stage == name or self.run(seconds, lambda: self.rules.stage == name)

    def team(self, team):
        return [p for p in self.game.players.values() if p.team == team]

    def kill(self, victim):
        shooter = self.team(1 - victim.team)[0]
        victim.hp = 1
        self.game.hurt(shooter, victim, 50)

    def close(self):
        server.clock = self.real_clock
        close(self.game)


def test_rounds():
    """Podkładanie bomby: krótkie rundy bez odradzania (0.3.0.0)."""
    from common import BOMB_DEFUSE_TIME, BOMB_FUSE, BOMB_PLANT_TIME, ROUND_COUNTDOWN, ROUND_TIME
    try:
        from client import clean_state
    except ImportError:                              # brak Ursiny: sprawdzamy sam serwer
        clean_state = None

    def seen(run):
        return clean_state(decode(run.game.state_message()))["tp"] if clean_state else None

    run = RoundGame(MODE_BOMB)
    game, rules = run.game, run.rules
    try:
        a, b = run.people
        check(a.team != b.team and run.stage("start", 1), "bomba: dwoch graczy w dwoch druzynach, runda startuje")
        began = run.now
        run.kill(b)
        check(run.stage("play") and abs(run.now - began - ROUND_COUNTDOWN) < 0.2, "odliczanie trwa ROUND_COUNTDOWN s")
        check(a.alive and b.alive, "w czasie odliczania strzaly nie rania")
        run.kill(b)
        run.run(0.1)
        check(rules.stage == "pause" and rules.winner == a.team and game.team_score[a.team] == 1, "ostatni mis wygrywa runde")
        run.run(2.0)
        check(not b.alive, "zabity mis nie wraca w trakcie rundy")
        check(run.stage("start") and b.alive, "w nastepnej rundzie wraca")
        run.stage("play")
        late = run.join()
        run.run(1.0)
        check(not late.alive, "kto dolaczy w trakcie rundy, czeka na nastepna")
        state = seen(run)
        if state:
            check(state["r"]["s"] == "play" and state["r"]["al"] == [1, 1] and state["b"]["st"] == "carried", "gra rozumie stan rundy")
        run.run(ROUND_TIME + 1, lambda: rules.stage != "play")
        check(rules.winner == 1 - rules.attackers, "koniec czasu bez podlozonej bomby: wygrywa obrona")
    finally:
        run.close()

    run = RoundGame(MODE_BOMB, people=4, limit=3)
    game, rules = run.game, run.rules

    def place(p, x, y, z):
        p.x, p.y, p.z = x, y, z

    def plant():
        """Miś z bombą podchodzi do pierwszego ula i trzyma E."""
        p = rules.bomb.carrier
        place(p, *game.map.hive_spots(game.map.hives[0])[0][:3])
        p.using = True
        return p

    try:
        run.stage("play")
        first = rules.attackers
        carrier = rules.bomb.carrier
        check(carrier in run.team(first), "bombe dostaje ktos z atakujacych")
        carrier.using = True
        run.run(BOMB_PLANT_TIME + 0.5)
        check(rules.bomb.state == "carried", "z dala od ula nie da sie podlozyc bomby")
        plant()
        run.run(BOMB_PLANT_TIME - 0.5)
        check(rules.bomb.state == "carried" and rules.working(carrier), "podkladanie trwa")
        state = seen(run)
        if state:
            check(state["b"]["c"] == carrier.id and 0.7 < state["b"]["w"][carrier.id] < 1, "gra rozumie stan bomby")
        carrier.using = False
        run.run(0.2)
        carrier.using = True
        run.run(BOMB_PLANT_TIME - 0.5)
        check(rules.bomb.state == "carried", "puszczenie E = od nowa")
        run.run(1.0)
        check(rules.bomb.state == "planted" and rules.bomb.hive == 0, "bomba podlozona przy ulu A")
        for p in run.team(first):
            run.kill(p)
        run.run(0.5)
        check(rules.stage == "play", "po podlozeniu smierc atakujacych nie konczy rundy")
        saver = run.team(1 - first)[0]
        place(saver, rules.bomb.x, rules.bomb.y, rules.bomb.z)
        saver.using = True
        run.run(BOMB_DEFUSE_TIME - 0.5)
        check(rules.bomb.state == "planted", "rozbrajanie trwa")
        run.run(1.0)
        check(rules.bomb.state == "defused" and rules.winner == 1 - first and saver.captures == 1, "obrona rozbraja bombe i wygrywa")
        run.stage("start")
        check(rules.attackers == 1 - first, "w nastepnej rundzie zamiana rol")
        run.stage("play")
        plant()
        run.run(BOMB_PLANT_TIME + 0.2)
        planted = run.now
        check(rules.bomb.state == "planted", "druga bomba podlozona")
        run.stage("pause", BOMB_FUSE + 2)
        check(rules.bomb.state == "boom" and rules.winner == 1 - first and BOMB_FUSE - 1 < run.now - planted < BOMB_FUSE + 1,
              "bomba wybucha po BOMB_FUSE s i wygrywa atak")
        run.stage("start")
        run.stage("play")
        carrier = rules.bomb.carrier
        mate = next(p for p in run.team(carrier.team) if p is not carrier)
        place(mate, 1.5, 1.5, 0.0)
        run.kill(carrier)
        run.run(0.2)
        check(rules.bomb.state == "dropped", "zabity mis gubi bombe")
        place(mate, rules.bomb.x, rules.bomb.y, rules.bomb.z)
        run.run(0.2)
        check(rules.bomb.carrier is mate, "kolega ja podnosi")
        del game.players[mate.addr]
        rules.lost(mate)
        run.run(0.2)
        check(rules.stage == "pause" and rules.winner == 1 - carrier.team, "bez atakujacych wygrywa obrona")
        check(game.round_over, "3 wygrane rundy koncza mecz")
    finally:
        run.close()

    # 0.3.0.5: po odpadnięciu wszystkich ludzi boty grają jeszcze bots_alone sekund
    for case in ("fragi", "remis", "podkladana", "podlozona"):
        run = RoundGame(MODE_BOMB, people=4, limit=5)
        try:
            game, rules = run.game, run.rules
            game.bots_alone, game.bomb_fuse = 5, 20
            run.stage("play")
            bot = rules.bomb.carrier                           # udaje bota: stoi, gdzie go postawi test
            foe = run.team(1 - bot.team)[0]
            run.run(1)
            for p in run.people:
                if p not in (bot, foe):
                    p.alive = False
            game.humans = lambda run=run, bots=(bot, foe): [p for p in run.people if p not in bots]
            rules.frags = [1, 1]
            if case == "fragi":
                rules.frags[bot.team] = 2
            place(foe, 1.5, 1.5, 0.0)
            start = run.now
            if case in ("fragi", "remis"):
                run.stage("pause", 10)
                check(rules.stage == "pause" and 4.9 < run.now - start < 5.2 and not bot.alive and not foe.alive
                      and rules.winner == (bot.team if case == "fragi" else foe.team), f"same boty odpadaja po 5 s ({case})")
                continue
            x, y, z, _ = game.map.hives[0]
            place(bot, x, y + 1.2, z)
            run.run(3.5 if case == "podkladana" else 0.1)
            bot.using = True
            run.run(2.5)
            check(rules.stage == "play" and bot.alive, f"podkladana bomba wstrzymuje koniec ({case})")
            if case == "podkladana":
                bot.using = False
                run.run(0.2)
                check(rules.stage == "pause" and rules.bomb.state != "planted", "przerwane podkladanie: boty odpadaja od razu")
                continue
            run.run(10)
            check(rules.stage == "play" and rules.bomb.state == "planted" and bot.alive, "podlozona bomba: gra czeka")
            planted = rules.until - 20
            run.stage("pause", 22)
            check(rules.bomb.state == "boom" and rules.winner == bot.team and 19.5 < run.now - planted < 20.5,
                  "...az wybuchnie po czasie ustawionym na serwerze")
        finally:
            run.close()

    # mapa po głosowaniu może zmienić tryb w trakcie rundy
    run = RoundGame(MODE_BOMB)
    try:
        run.stage("play")
        for mode in (MODE_CTF, MODE_DM, MODE_BOMB, MODE_TDM):
            run.game.round_over = False
            run.game.set_mode(mode)
            run.game.restart_round()
            run.run(1.0)
            seen(run)
            check(run.game.mode == mode and all(p.alive for p in run.people), f"zmiana trybu na {mode}")
    finally:
        run.close()

    bridge = mapa.load_file(mapa.find_map("smaczne_popoludnie_41_41"))
    over = [(int(x), int(y), s) for x, y, z, _ in bridge.hives for s in bridge.cell_surfaces(int(x), int(y)) if s > z]
    reached = {bridge.nav_graph()[1][i] for i, _ in bridge.walk_from(bridge.node_at(*bridge.spawn_points[0]))}
    check(len(over) == 2 and reached.issuperset(over), "po pietrze nad ulem da sie przejsc")
    check(all(bridge._cell_blocked(int(x), int(y), z) for x, y, z, _ in bridge.hives), "przez ul nie da sie przejsc")

    old = {**bridge.to_dict(), "modes": ["dm", "elim", "bomb"]}          # 0.3.0.1: mapa z usuniętym trybem „elim”
    check(type(bridge).from_dict(old).modes == ["dm", "bomb"], "mapa z nieznanym trybem wczytuje sie bez niego")

    for mode in MAP_MODES:
        keys = [path for path, _ in server.map_choices(mode)]
        good = all(not mapa.problems(mapa.load_file(path) if path else mapa.builtin_map(), mode) for path in keys)
        check(good and len(keys) >= (7 if mode == MODE_BOMB else 11), f"lista map do trybu {mode}: {len(keys)}, na kazdej da sie grac")


def test_server_texts():
    """0.5.0.6: żaden napis ze stanu gry nie może być znacznikiem Ursiny, nawet z przerobionego serwera."""
    try:
        from client import clean_state, clean_vote
    except ImportError:
        print("[--]   napisy od serwera: pominiete (brak Ursiny)")
        return
    tag = "<image:nic>\nA<scale:9>"

    def texts(value):
        """Wszystkie napisy z wiadomości, także z list i słowników w środku."""
        if isinstance(value, str):
            return [value]
        parts = value.values() if isinstance(value, dict) else value if isinstance(value, (list, tuple)) else ()
        return [text for part in parts for text in texts(part)]

    def spoiled(value):
        """Kopie wiadomości; w każdej jeden napis (na dowolnej głębokości) jest zamieniony na znacznik."""
        if isinstance(value, str):
            yield tag
        elif isinstance(value, (dict, list)):
            for key in value if isinstance(value, dict) else range(len(value)):
                for bad in spoiled(value[key]):
                    copy = value.copy()
                    copy[key] = bad
                    yield copy

    run = RoundGame(MODE_BOMB)
    try:
        run.stage("play")
        state = {**decode(run.game.state_message()), "ev": ["Miś wchodzi do gry"], "rw": "Wygrywa Miś!",
                 "vote": {"k": "map", "id": 1, "o": ["Las", "Domki"], "c": [0, 0], "t": 5, "n": 1}}
    finally:
        run.close()
    good = clean_state(state)
    check(good["ev"] == state["ev"] and good["rw"] == state["rw"] and any(pl["n"] for pl in good["p"]), "zwykle napisy od serwera bez zmian")
    passed, dirty = 0, []
    for bad in spoiled(state):
        try:
            found = texts(clean_state(bad))
        except (ValueError, KeyError, TypeError):
            continue                                 # cała wiadomość odrzucona: też dobrze
        passed += 1
        dirty += [text for text in found if set(text) & set("<>\n")]
    check(passed >= 4 and not dirty, f"napisy od serwera bez znacznikow (sprawdzone miejsca: {passed})")
    check(not any(set(o) & set("<>") for o in clean_vote({**state["vote"], "o": [tag, tag]})["o"]), "opcje glosowania bez znacznikow")


def test_folders():
    """Foldery ustawień i map na Linuksie: każdy przypadek w osobnym programie i osobnym folderze domowym."""
    if sys.platform == "win32":
        print("[--]   foldery na Linuksie: pominiete (Windows)")
        return
    script = "import mapa, settings; print(settings.settings_dir()); print(mapa.user_maps_dir())"

    def case(name, dirs="", files=(), env=None, want_settings=".config/miski-ll", want_maps="Documents/MiskiLL/mapy", moved=()):
        home = os.path.join(TEMP, "dom-" + name)
        for path in files:
            os.makedirs(os.path.join(home, os.path.dirname(path)))
            with open(os.path.join(home, path), "w", encoding="utf-8") as f:
                f.write(path)
        if dirs:
            os.makedirs(os.path.join(home, ".config"), exist_ok=True)
            with open(os.path.join(home, ".config", "user-dirs.dirs"), "w", encoding="utf-8") as f:
                f.write("# komentarz\n" + dirs + "\n")
        clean = {k: v for k, v in os.environ.items() if k not in ("XDG_CONFIG_HOME", "XDG_DOCUMENTS_DIR")}
        clean.update({"HOME": home, "PYTHONIOENCODING": "utf-8"}, **(env or {}))
        ok = True
        for _ in range(2):                           # drugie uruchomienie: nic się już nie zmienia
            out = subprocess.run([sys.executable, "-c", script], env=clean, capture_output=True, encoding="utf-8",
                                 cwd=os.path.dirname(os.path.abspath(__file__))).stdout.splitlines()
            ok = ok and out == [os.path.join(home, want_settings), os.path.join(home, want_maps)]
        for old, new in moved:
            with open(os.path.join(home, new), encoding="utf-8") as f:
                ok = ok and f.read() == old
        check(ok, "foldery: " + name)

    polish = 'XDG_DOCUMENTS_DIR="$HOME/Dokumenty"'
    old_settings, old_map = ".config/miskill/serwer.cfg", "Documents/MiskiLL/mapy/moja.json"
    case("bez-ustawien-systemu")
    case("po-polsku", polish, want_maps="Dokumenty/MiskiLL/mapy")
    case("zmienna", polish, env={"XDG_DOCUMENTS_DIR": "$HOME/Papiery"}, want_maps="Papiery/MiskiLL/mapy")
    case("brak-dokumentow", 'XDG_DOCUMENTS_DIR="$HOME/"')
    case("stare-pliki", polish, (old_settings, old_map), want_maps="Dokumenty/MiskiLL/mapy",
         moved=((old_settings, ".config/miski-ll/serwer.cfg"), (old_map, "Dokumenty/MiskiLL/mapy/moja.json")))
    new_settings, new_map = ".config/miski-ll/serwer.cfg", "Dokumenty/MiskiLL/mapy/moja.json"
    same = [(path, path) for path in (old_settings, new_settings, old_map, new_map)]
    case("stare-i-nowe", polish, [path for path, _ in same], want_maps="Dokumenty/MiskiLL/mapy", moved=same)


# Osobny program: prawdziwe okno serwera, w którym test sam klika wszystkie tryby, okna blokad i [Restart].
WINDOW = """
import sys, time
import serwer_okno, server
from serwer_cfg import ServerConfig

NEW_PORT = int(sys.argv[2])
errors = []

def use(window):
    window.report_callback_exception = lambda kind, value, trace: errors.append(repr(value))
    def wait(seconds, until=lambda: False):
        end = time.time() + seconds
        while time.time() < end and not until():
            window.update()
            time.sleep(0.02)
    wait(10, lambda: window.game is not None)
    wait(1)
    for label in serwer_okno.MODES:
        window.mode_menu.set(label)
        window.mode_changed()
        wait(0.1)
        mode = serwer_okno.MODES[label]
        fits = [key for key, _, modes in window.maps if mode in modes]     # 0.3.0.0: na liście tylko pasujące mapy
        if list(window.map_files.values()) != fits or window.chosen_cfg()["mapa"] not in fits:
            errors.append("zla lista map do trybu " + mode)
    everything = window.maps
    window.maps = [(key, name, modes if i == 2 else ["dm"]) for i, (key, name, modes) in enumerate(everything)]
    window.mode_changed()                          # ostatni tryb (bomba) ma teraz jedną mapę
    if window.chosen_cfg()["mapa"] != everything[2][0]:
        errors.append("jedyna pasujaca mapa nie jest wybrana")
    window.maps = everything
    window.mode_changed()
    window.ban("Lobuz")
    window.ban_ip("10.0.0.77", "Lobuz")
    window.open_ban_window()
    window.open_ip_window()
    wait(0.5)
    window.unban("Lobuz")
    window.unban_ip("10.0.0.77")
    window.ip_window.entry.insert(0, "203.0.113.*")   # 0.4.0.8: grupa na czas
    window.ip_window.time.set("15 minut")
    window.ip_typed()
    if [(e["ip"], "do" in e) for e in window.banned_ips.entries] != [("203.0.113.0/24", True)]:
        errors.append("grupa na czas z okna IP")
    window.banned_ips.entries[0]["do"] = 1
    window.banned_ips.changed()
    wait(1.5)
    if window.banned_ips.entries or window.ip_window.shown:
        errors.append("skonczona blokada zostala w oknie IP")
    window.ask_block("Obcy", "203.0.113.5")
    dialog = [w for w in window.winfo_children() if hasattr(w, "group")][-1]
    dialog.time.set("1 dzień")
    dialog.group.select()
    dialog.buttons[1].invoke()
    if [(e["ip"], e["nick"], "do" in e) for e in window.banned_ips.entries] != [("203.0.113.0/24", "Obcy", True)]:
        errors.append("grupa na czas z pytania o gracza")
    window.unban_ip("203.0.113.0/24")
    for name, value in (("limit_graczy", 20), ("limit_z_adresu", 20), ("limit_wejsc", 0), ("limit_wiadomosci", 7)):      # 0.5.0.4
        window.people[name][1].set(value)
    window.update_labels()
    if "bez limitu" not in window.people["limit_wejsc"][0].cget("text"):
        errors.append("napis o wylaczonym limicie wejsc")
    window.people["limit_wejsc"][1].set(2)
    window.update_labels()
    if "80 od razu, potem 40 na minutę" not in window.people["limit_wejsc"][0].cget("text"):
        errors.append("napis o limicie wejsc")
    window.skill.set(7)                            # 0.5.2.5: dwa niezależne przełączniki Tak/Nie
    for choice, balance in (("Nie", "Nie"), ("Nie", "Tak"), ("Tak", "Nie"), ("Tak", "Tak")):
        window.choice_btn.set(choice)
        window.balance_btn.set(balance)
        window.update_labels()
        wait(0.1)
        got = [window.chosen_cfg()[n] for n in ("druzyny", "wyrownywanie")]
        if got != ["wybor" if choice == "Tak" else "auto", 7 if balance == "Tak" else 0] or window.skill_box.winfo_ismapped() != (balance == "Tak"):
            errors.append(f"druzyny {choice}, autobalans {balance}: {got}")
    # 0.3.0.9: mapy do losowania
    if window.chosen_cfg()["mapy_losowane"] != "" or window.vote_warning.cget("text"):
        errors.append("na poczatku nie sa wybrane wszystkie mapy")
    window.check_all_maps(False)
    window.on_restart()
    if window.countdown or "przynajmniej" not in window.note.cget("text"):
        errors.append("restart bez zadnej mapy do losowania")
    window.vote_checks[0][2].toggle()              # jak kliknięcie
    window.load_map_list()                         # odświeżenie listy nie gubi wyboru
    if window.chosen_cfg()["mapy_losowane"] != window.vote_checks[0][0]:
        errors.append("zly wybor map do losowania")
    if window.chosen_cfg()["nazwa"] != window.game.name or len(window.game.name) != 8:
        errors.append("okno nie pokazuje losowej nazwy serwera")
    first_name = window.game.name
    window.show_name("")                           # 0.3.0.24: puste pole = nowa losowa nazwa po [Restart]
    window.password.insert(0, "Miód 7")            # 0.3.0.17: hasło serwera
    if window.chosen_cfg()["haslo"] != "Miód 7":
        errors.append("haslo z okna nie trafia do ustawien")
    window.password.delete(0, "end")
    old_port, new_port = window.args.port, NEW_PORT      # 0.3.0.17: nowy port działa od razu po [Restart]
    window.set_port("27961")
    window.on_restart()
    if window.countdown or "27961" not in window.note.cget("text"):
        errors.append("okno przyjmuje port wyszukiwania")
    told = []
    real_close = window.game.close
    window.game.close = lambda port=None: (told.append(port), real_close(port))
    window.set_port(new_port)
    window.check_all_maps(True)
    window.on_restart()
    wait(12, lambda: window.args.port == new_port)
    if window.game is None or window.game.sock.getsockname()[1] != new_port or str(new_port) not in window.address.cget("text"):
        errors.append("nowy port nie dziala po restarcie")
    name = window.game.name if window.game else ""
    if len(name) != 8 or name == first_name or window.name.get() != name or ServerConfig().read()["nazwa"] != name:
        errors.append("pusta nazwa w oknie nie daje nowej losowej")
    if told != [new_port]:
        errors.append("gracze nie wiedza o nowym porcie")
    if 'port "' + str(new_port) + '"' not in open(window.args.config.path, encoding="utf-8").read():
        errors.append("nowy port nie trafil do serwer.cfg")
    if server.port_problem(old_port) or not server.acquire_single_instance(new_port):
        errors.append("stary port nie jest wolny")
    window.set_port(5)
    window.port.master.winfo_children()[-1].invoke()             # przycisk „Domyślny”
    if window.chosen_cfg()["port"] != 27960:
        errors.append("przywracanie domyslnego portu nie dziala")
    window.set_port(new_port)
    window.check_all_maps(False)
    small = next(c for k, m, c in window.vote_checks if "bomb" not in m)
    window.check_all_maps(False)
    small.toggle()
    if "podkładania bomby" not in window.vote_warning.cget("text"):
        errors.append("brak ostrzezenia o trybie bez mapy")
    wanted = window.chosen_cfg()["mapy_losowane"]
    wait(0.3)
    if window.form._parent_canvas.yview() == (0.0, 1.0):
        errors.append("ustawienia sie nie przewijaja")
    button = window.restart_btn
    if button.winfo_rooty() + button.winfo_height() > window.winfo_rooty() + window.winfo_height():
        errors.append("[Restart] nie miesci sie w oknie")
    # 0.3.0.12: jeden błąd w odświeżaniu nie zatrzymuje okna, a stały błąd nie wyłącza pilnowania serwera
    seen = []
    real_players, real_watch = window.show_players, window.watch_server
    def broken():
        raise RuntimeError("test")
    window.show_players = broken
    window.watch_server = lambda: (seen.append(1), real_watch())
    wait(1.7)
    if len(seen) < 2:
        errors.append("okno nie odswieza sie po bledzie")
    window.lines.put("po bledzie")
    wait(0.7)
    if "po bledzie" not in window.log.get("1.0", "end") or "okno działa dalej" not in window.log.get("1.0", "end"):
        errors.append("dziennik w oknie nie dziala po bledzie")
    stopped = window.game                          # wątek serwera pada, a lista graczy dalej jest zepsuta
    stopped.step = lambda: sys.exit()
    wait(6, lambda: window.game is not None and window.game is not stopped)
    if window.game is stopped or window.game is None:
        errors.append("okno nie uruchomilo ponownie serwera po bledzie")
    window.show_players, window.watch_server = real_players, real_watch
    first = window.game
    window.on_restart()
    wait(12, lambda: window.game is not None and window.game is not first)
    wait(1)
    if window.game is None or window.game is first or window.game.tick is None:
        errors.append("serwer nie wstal po [Restart]: " + window.note.cget("text"))
    elif not window.game.team_choice or window.game.skill_every != 7 or [ServerConfig().read()[n] for n in ("druzyny", "wyrownywanie")] != ["wybor", 7]:
        errors.append("wyrownywanie co 7 meczow nie zadzialalo po [Restart]")
    elif window.game.vote_maps != {wanted} or ServerConfig().read()["mapy_losowane"] != wanted:
        errors.append("mapy do losowania nie zadzialaly po [Restart]")
    elif [ServerConfig().read()[n] for n in window.people] != [getattr(window.game, server.LIVE_SETTINGS[n]) for n in window.people] or window.game.join_limit != 2 or window.game.chat_limit != 7:
        errors.append("limity z okna nie zadzialaly po [Restart]")
    elif window.game.mode != "bomb":
        errors.append("po [Restart] nie dziala wybrany tryb")
    window.on_close()

serwer_okno.ServerWindow.mainloop = use
sys.argv = ["server.py", "--port", sys.argv[1]]
server.main()
print("OKNO", errors)
"""


def test_window():
    """Okno serwera naprawdę się otwiera i działa (0.2.2.2). Wymaga ekranu i biblioteki customtkinter."""
    if sys.platform.startswith("linux") and not server.has_screen():
        print("[--]   okno serwera: pominiete (brak ekranu)")
        return
    try:
        import customtkinter  # noqa: F401
    except ImportError:
        print("[--]   okno serwera: pominiete (brak customtkinter)")
        return
    try:
        out = subprocess.run([sys.executable, "-c", WINDOW, str(free_port()), str(free_port())], capture_output=True, timeout=60,
                             encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"},
                             cwd=os.path.dirname(os.path.abspath(__file__)))
        result = next((line for line in out.stdout.splitlines() if line.startswith("OKNO")), out.stderr[-600:])
    except subprocess.TimeoutExpired:
        result = "nie zamknelo sie po 60 s"
    check(result == "OKNO []", "okno serwera: start, tryby, blokady, [Restart], zamkniecie"
          + ("" if result == "OKNO []" else ": " + result))


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    try:
        test_known()
        test_random(count)
        test_loop()
        test_finder()
        test_finder_flood()
        test_damaged_files()
        test_limits()
        test_map_change()
        test_return_after_map_change()
        test_broken_bot()
        test_concrete_walls()
        test_roofs()
        test_upper_grass()
        test_trees()
        test_map_index()
        test_write_file()
        test_crash_log()
        test_vote_maps()
        test_state_size()
        test_items()
        test_weapon_power()
        test_skill()
        test_rounds()
        test_server_texts()
        test_folders()
        test_window()
        test_stop()
        test_token()
        test_room()
        test_password()
        test_vip()
        test_movement()
        test_ports()
        test_probe()
        test_versions()
        test_update()
        test_bot_prefix()
        test_admin_names()
        test_mute_and_left()
        test_server_name()
        test_saved_servers()
        test_trust()
        test_old_log()
        test_log_size()
        test_data_dir()
        test_announce()
        test_address()
        test_packages()
        test_closed_at_first()
        test_package_setup()
        test_public_list()
        test_listing()
        test_admin_login()
        test_timed_bans()
        test_commands()
        test_chat()
        test_smoke()
        test_join_limit()
        test_console_memory()
        test_remote()
        test_remote_window()
        test_no_screen()
        test_flood()
    finally:
        shutil.rmtree(TEMP, ignore_errors=True)
    print("Wszystko dobrze." if not errors else f"Znalezione bledy: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
