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

Uruchomienie: python sprawdz_serwer.py [liczba losowych wiadomości]  – kod wyjścia 0 = dobrze, 1 = znaleziono błąd.
Trwa ok. 30 sekund, działa na wolnym porcie tego komputera i nie rusza ustawień ani list blokad (folder tymczasowy).
Komunikaty są bez polskich znaków (konsola Windows).
"""
import contextlib
import io
import json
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
import zlib

TEMP = tempfile.mkdtemp(prefix="miski-test-")
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = TEMP      # przed importem serwera: ustawienia i blokady

import mapa  # noqa: E402
import server  # noqa: E402
from common import MODE_CTF, PLAYER_FIELDS, TICK_RATE, PROTOCOL_VERSION, decode, encode  # noqa: E402
from siec import ServerFinder  # noqa: E402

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


def hello(game):
    return {"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": game.map_package.sha, "sid": "test"}


def input_text(**fields):
    """Pakiet ruchu jako tekst; wartości pól są wklejane wprost, więc mogą być np. Infinity."""
    base = {"x": "5", "y": "5", "a": "0", "z": "0", "p": "0", "sp": "1", "shot": "1", "q": "1"}
    return ('{"t":"input",' + ",".join(f'"{k}":{v}' for k, v in {**base, **fields}.items()) + "}").encode()


def known_packets():
    yield "zagniezdzony JSON (zlib)", NESTED
    yield "zagniezdzone slowniki (zlib)", zlib.compress(b'{"a":' * 40000, 9)
    yield "zagniezdzony JSON", b"[" * 4000
    yield "uciety zlib", NESTED[:50]
    yield "pusty pakiet", b""
    yield "zly UTF-8", b'{"t":"\xff\xfe"}'
    huge = "9" * 1000
    for field in ("x", "y", "a", "z", "p", "sp", "shot", "q", "w", "rt"):
        for value in ("Infinity", "-Infinity", "NaN", "1e999", huge, "null", '"tekst"', "[]", "{}"):
            yield f"input {field}={value[:12]}", input_text(**{field: value})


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
    for name, data in known_packets():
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
    fields = ("x", "y", "a", "z", "p", "sp", "shot", "q", "w", "zm", "mn", "rt", "i", "id", "sha", "name", "v", "map", "sid")
    bad = []
    for n in range(count):
        if PLAYER not in game.players:
            game.handle(hello(game), PLAYER)
        t = rng.choice(("input", "input", "input", "hello", "mapget", "name", "vote", "team", "bye", None, 7))
        msg = {"t": t}
        if t == "input":
            msg = json.loads(input_text(shot=str(n), q=str(n), sp=str(game.players[PLAYER].spawn_id)))
        elif t in ("hello", "mapget") and rng.random() < 0.7:
            msg = {**hello(game), "sha": game.map_package.sha, "t": t}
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
        gamer.sendto(encode(hello(game)), addr)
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

    def broken(msg, addr):                            # udawany błąd w kodzie: wyjątek przy obsłudze pakietu
        if msg.get("t") == "wybuch":
            raise RuntimeError("test")
        original(msg, addr)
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


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def stop_console_server(number, options=("--konsola",), env=None):
    """Uruchamia prawdziwy serwer (domyślnie w konsoli), wchodzi do gry i zatrzymuje go sygnałem. Zwraca (kod wyjścia, typy wiadomości)."""
    port = free_port()
    flags = {"creationflags": subprocess.CREATE_NEW_PROCESS_GROUP} if sys.platform == "win32" else {}
    process = subprocess.Popen(
        [sys.executable, os.path.abspath(server.__file__), *options, "--port", str(port),
         "--cfg", os.path.join(TEMP, f"serwer-{port}.cfg")],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        env=env, **flags)
    sha, joined, got = "", False, []
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as gamer:
            gamer.settimeout(0.3)
            end = time.monotonic() + 15
            while not joined and time.monotonic() < end:     # serwer wstaje chwilę: pytamy, aż odpowie
                with contextlib.suppress(OSError):
                    gamer.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": "Test", "map": sha}), ("127.0.0.1", port))
                    msg = decode(gamer.recv(65536)) or {}
                    sha = msg.get("sha", sha)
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
        gamer.sendto(encode(hello(game)), addr)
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
            gamer.sendto(input_text(q=str(first + sent), sp=str(me.spawn_id), shot="0"), addr)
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
                game.handle({"t": "vote", "id": game.vote.id, "i": len(game.vote.values) - 1}, PLAYER)
            start = time.perf_counter()
            game.step()
            longest = max(longest, time.perf_counter() - start)
            game.wait()
    finally:
        server.VOTE_DELAY, server.ROUND_END_PAUSE, server.prepare_map, sys.stderr = saved
        close(game)
    return game, game.map_package.sha, longest


def test_map_change():
    new = mapa.load_file(mapa.find_map("domki_64_64"))
    entry = (server.MapPackage(new).sha, new, list(new.modes))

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
    game, sha, _ = change_map(broken)
    check(sha != entry[0] and not game.round_over, "blad wczytywania map: gra toczy sie dalej")
    game, sha, _ = change_map(slow_source, voters=False)
    check(sha != entry[0] and not game.round_over, "nikt nie glosuje: ta sama mapa, nowa runda")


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


def main():
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 20000
    try:
        test_known()
        test_random(count)
        test_loop()
        test_finder()
        test_limits()
        test_map_change()
        test_state_size()
        test_folders()
        test_stop()
        test_no_screen()
        test_flood()
    finally:
        shutil.rmtree(TEMP, ignore_errors=True)
    print("Wszystko dobrze." if not errors else f"Znalezione bledy: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
