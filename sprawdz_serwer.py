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
    serwera w konsoli, okno administratora.

Uruchomienie: python sprawdz_serwer.py [liczba losowych wiadomości]  – kod wyjścia 0 = dobrze, 1 = znaleziono błąd.
Trwa ok. minuty, działa na wolnym porcie tego komputera i nie rusza ustawień ani list blokad (folder tymczasowy).
Komunikaty są bez polskich znaków (konsola Windows).
"""
import contextlib
import importlib.util
import io
import itertools
import json
import math
import os
import random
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

import mapa  # noqa: E402
import server  # noqa: E402
import settings  # noqa: E402
from common import GAME_PORT, MAP_MODES, MODE_BOMB, MODE_CTF, MODE_DM, MODE_TDM, PLAYER_FIELDS, TICK_RATE, PROTOCOL_VERSION, decode, encode, read_json, write_file, write_json  # noqa: E402
from serwer_cfg import BY_NAME, ServerConfig  # noqa: E402
from siec import BEACON_TYPE, ServerFinder, ServerProbe, parse_address, password_key, password_proof  # noqa: E402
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
    game.send = lambda data, addr: True
    seed = random.randrange(10 ** 9)
    rng = random.Random(seed)
    fields = ("x", "y", "a", "z", "p", "sp", "shot", "q", "w", "zm", "mn", "rt", "i", "id", "sha", "name", "v", "map", "sid", "f", "n", "pw")
    bad = []
    for n in range(count):
        if PLAYER not in game.players:
            game.handle(hello(game), PLAYER)
        t = rng.choice(("input", "input", "input", "hello", "mapget", "name", "vote", "team", "bye", None, 7))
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
                    gamer.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": sha, "k": token}), ("127.0.0.1", port))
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
    check(not game.players, "sprawdzanie serwera: pytajacy nie wchodzi do gry")
    again = [ask(game, probes[1]) for _ in range(10)]
    check(again == ["password"] * 10 and probes[1].text == "złe hasło" and ask(game, probes[2]) == "ok",
          "zle haslo na liscie serwerow nie konczy sie przerwa dla calego domu")
    game.handle({**hello(game), "pw": password_proof(password_key("Miód 7"), game.token(PLAYER))}, PLAYER)
    check(len(game.players) == 1 and ask(game, probes[2]) == "ok" and "pełny" in probes[2].text, "pelny serwer tez dziala")
    game.banned_ips = {"127.0.0.1"}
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
        check(ask(game, newer) == "refused" and "wersja" in newer.text, "serwer w innej wersji")
        close(game)
    finally:
        server.PROTOCOL_VERSION = old
    for p in [*probes, nobody, newer]:
        p.close()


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
    for i, text in enumerate((None, 'boty "3"\n', 'boty "3"\nadres ""\n', 'adres "10.0.0.7"\n', "adres\n")):
        path = os.path.join(folder, f"{i}.cfg")
        if text is not None:
            write_file(path, text.encode("utf-16" if i == 1 else "utf-8"))
        ServerConfig(path).closed_at_first()
        cfg = ServerConfig(path).closed_at_first().read()
        results.append((cfg["adres"], cfg["boty"]))
    check(results == [("127.0.0.1", 6), ("127.0.0.1", 3), ("", 3), ("10.0.0.7", 6), ("", 6)], f"paczka: na poczatku zamkniety, potem wybor wlasciciela {results}")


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
    admin.wrong.clear()                              # przekazany dowód też był złym hasłem
    texts = [admin_error(*here, *who, "stan") for who in ((ADMIN, "zle-haslo-zle-haslo"), ("inny", SECRET)) * 3]
    check(all("Zły login" in t for t in texts[:5]) and "minut" in texts[4] and "przerwał" in texts[5] and admin_error(*here, ADMIN, SECRET, "stan")
          and len(done) == 1 and not any(SECRET in line for line in logs), "administrator: po 5 zlych haslach przerwa, hasla nie ma w dzienniku")
    admin.wrong["127.0.0.1"][1] -= zarzadzanie.LOGIN_PAUSE + 1
    check(admin_error(*here, ADMIN, SECRET, "stan") == "" and admin.open == [], "administrator: po przerwie znowu wchodzi, polaczenia zamkniete")
    admin.close()
    problems = [zarzadzanie.login_problem(*pair) for pair in (("", ""), ("a", ""), ("", SECRET), ("a", "krotkie"), ("a", zarzadzanie.HIDDEN_PASSWORD), (ADMIN, SECRET))]
    check(problems[0] is None and problems[-1] == "" and all(problems[1:-1]), "administrator: bez loginu albo z krotkim haslem wylaczone")
    hidden = zarzadzanie.hide_admin_password(f'admin_haslo "{SECRET}"\n// admin_haslo={SECRET}\n  ADMIN_HASLO\t{SECRET}\n#; admin_haslo"{SECRET}" // x\nhaslo "gra"')
    check(SECRET not in hidden and hidden.endswith('haslo "gra"'), "administrator: pobrany serwer.cfg nie ma hasla administratora")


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
        check("haslo: usunięte" in answer["zmiany"] and len(answer["uwagi"]) == 2, "zdalnie: uwaga o braku mapy i hasla")
        ask("wgraj_ustawienia", tekst='mapa "moje/moja_laka.json"')
        # restart z graczem w środku
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer:
            gamer.settimeout(3)
            token = sha = ""
            types, asked, busy = [], None, ""
            end = time.monotonic() + 15
            while "restart" not in types and time.monotonic() < end:
                gamer.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": sha, "k": token,
                                     "pw": password_proof(password_key("dla-graczy"), token)}), ("127.0.0.1", port))
                msg = decode(gamer.recv(65536)) or {}
                sha, token = msg.get("sha", sha), msg.get("k", token)
                types.append(msg.get("t"))
                if "welcome" in types and asked is None:
                    asked = ask("restart")["za"]
                    busy = fails("restart")
        second = wait_for(lambda: (lambda s: s["start"] != first["start"] and s)(ask("stan")))
        check(asked == 5 and busy and "restart" in types and second and second["mapa"] == "Zdalna" and second["boty"] == 2 and not second["restart"],
              f"zdalnie: restart z nowymi ustawieniami {second}, gracz zawiadomiony")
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


REMOTE_WINDOW = """
import json, os, sys, time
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
for name, value in (("adres", "127.0.0.1"), ("port", str(port)), ("login", "szef"), ("haslo", "zle-haslo-zle")):
    window.entries[name].delete(0, "end")
    window.entries[name].insert(0, value)
window.connect_btn.invoke()
expect(ready(), "Zły login")
window.entries["haslo"].delete(0, "end")
window.entries["haslo"].insert(0, password)
window.connect_btn.invoke()
expect(ready(), "Połączono")
expect(window.cfg_text(), 'boty "4"', "(ukryte)")
path = os.path.join(folder, "z domu.json")
with open(path, "w", encoding="utf-8") as f:
    json.dump({**mapa.builtin_map().to_dict(), "name": "Z domu"}, f)
bad = os.path.join(folder, "zla.json")
with open(bad, "w") as f:
    f.write("{}")
filedialog.askopenfilenames = lambda **k: (bad, path)
window.add_btn.invoke()
expect(ready(), "NIE wgrano zla.json", "Wgrana: Z domu")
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
window.restart_btn.invoke()              # pyta o niewgrane zmiany, wgrywa i uruchamia od nowa
expect(ready(), "działa po restarcie", "bez hasła do gry")
expect(window.status.cget("text"), "Z domu", "botów 3")
expect(window.cfg_text(), 'port "%d"' % port, "żółw")
if len(sys.argv) > 4:
    window.lift(); wait(0.5)
    import subprocess; subprocess.run(["import", "-window", "root", sys.argv[4]])
saved = open(okno_zarzadzania.memory_path(), encoding="utf-8").read()
if password in saved or "szef" not in saved:
    errors.append("zapamietane dane: " + saved)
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
    check(players[0].team == team, "przy wyrownywaniu gracz nie zmienia druzyny")
    close(game)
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
    window.skill.set(7)                            # 0.2.3.0: wyrównywanie co 7 meczów, ale tylko z autobalansem
    window.teams_btn.set("Wybierają gracze")
    window.update_labels()
    if window.chosen_cfg()["wyrownywanie"] != 0:
        errors.append("wyrownywanie wlaczone, choc druzyny wybieraja gracze")
    window.teams_btn.set("Autobalans")
    window.update_labels()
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
    elif window.game.skill_every != 7 or ServerConfig().read()["wyrownywanie"] != 7:
        errors.append("wyrownywanie co 7 meczow nie zadzialalo po [Restart]")
    elif window.game.vote_maps != {wanted} or ServerConfig().read()["mapy_losowane"] != wanted:
        errors.append("mapy do losowania nie zadzialaly po [Restart]")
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
        test_map_index()
        test_write_file()
        test_crash_log()
        test_vote_maps()
        test_state_size()
        test_items()
        test_skill()
        test_rounds()
        test_folders()
        test_window()
        test_stop()
        test_token()
        test_room()
        test_password()
        test_movement()
        test_ports()
        test_probe()
        test_saved_servers()
        test_trust()
        test_old_log()
        test_address()
        test_packages()
        test_closed_at_first()
        test_admin_login()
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
