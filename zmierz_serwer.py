"""Pomiar serwera Miśki LL na danym komputerze (etap V1 planu serwera na VPS).

Uruchom:  python3 zmierz_serwer.py            (ok. 2 minuty)
          python3 zmierz_serwer.py --szybko   (ok. 1 minuta, mniej dokładnie)

Mierzy prawdziwy kod serwera (server.py) z udawanymi graczami:
  1. czas jednego ticka – serwer musi się zmieścić w 33 ms (30 ticków na sekundę);
  2. najdłuższą przerwę między tickami przy zmianie mapy.
Wynik wypisuje na ekranie i zapisuje w pliku wynik_pomiaru.txt (bez nazwy komputera i adresów).

Bezpieczne na VPS: gniazdo działa tylko pod adresem 127.0.0.1, więc z internetu nic się nie połączy, a zapory nie trzeba
zmieniać. Ustawienia, blokady i statystyki prawdziwego serwera nie są ruszane (pomiar ma własny folder tymczasowy).
Potrzebny jest tylko Python 3.11 lub nowszy. Na czas pomiaru zatrzymaj prawdziwy serwer gry – zabierałby procesor.
"""
import argparse
import contextlib
import io
import math
import os
import platform
import random
import select
import socket
import subprocess
import sys
import tempfile
import time

LOCAL = "127.0.0.1"
PLAYERS = 16                # najwięcej misiów na serwerze w pomiarze
SMOOTH_MS = 100             # tyle ruchu gra ma w zapasie (INTERP_TICKS = 3): krótszej przerwy nie widać


# --- udawani gracze (osobny proces, żeby nie obciążali wątku serwera) -----
def run_players(port, count):
    from common import MAP_VERSION, MOVE_SPEED, PROTOCOL_VERSION, TICK_RATE, clock, decode, encode, player_from_list
    server = (LOCAL, port)
    socks = []
    for _ in range(count):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.setblocking(False)
        socks.append(s)
    ids, tokens, sha = [None] * count, [""] * count, ""
    angles = [random.uniform(-math.pi, math.pi) for _ in range(count)]
    bears, last_pos, tick, seq = {}, {}, 0, 0
    ready = set()                                   # kto ma mapę, na której teraz gra serwer
    next_send, next_hello = clock(), 0.0
    while True:
        now = clock()
        if now >= next_send:
            next_send = max(next_send + 1 / TICK_RATE, now)
            seq += 1
            for i, s in enumerate(socks):
                me = bears.get(ids[i])
                if i not in ready or me is None:
                    if now >= next_hello:
                        s.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": f"Pomiar {i + 1}", "map": sha,
                                         "mf": MAP_VERSION, "sid": f"{i:016x}", "k": tokens[i]}), server)
                    continue
                if seq % 10 == i % 10:              # miś utknął na ścianie – skręca
                    old = last_pos.get(i)
                    if old and math.hypot(me["x"] - old[0], me["y"] - old[1]) < 0.4 or random.random() < 0.05:
                        angles[i] = random.uniform(-math.pi, math.pi)
                    last_pos[i] = (me["x"], me["y"])
                step = MOVE_SPEED / TICK_RATE * 2           # pozycja jest sprzed ticka, stąd dwa kroki
                s.sendto(encode({"t": "input", "q": seq, "x": round(me["x"] + math.cos(angles[i]) * step, 3),
                                 "y": round(me["y"] + math.sin(angles[i]) * step, 3), "z": me["z"],
                                 "a": round(angles[i], 3), "p": 0.0, "sp": me["sp"], "shot": seq, "rt": tick - 3,
                                 "k": tokens[i], "f": 10 ** 9}), server)
            if now >= next_hello:
                next_hello = now + 0.25
        readable, _, _ = select.select(socks, [], [], max(0.0, next_send - clock()))
        for s in readable:
            i = socks.index(s)
            data = None
            with contextlib.suppress(OSError):
                while True:
                    data = s.recv(65536)
                    if data[:1] == b"x" or data.startswith(b'{"t":"state"'):
                        if i:                       # stan jest dla wszystkich taki sam – czyta go tylko pierwszy gracz
                            continue
                        msg = decode(data) or {}
                        if msg.get("t") != "state":
                            continue
                        tick = msg["tick"]
                        if not sha.startswith(msg["ms"]):
                            ready.clear()
                        for row in msg["p"]:
                            bear = player_from_list(row)
                            bears.setdefault(bear["id"], {}).update(bear)
                        continue
                    msg = decode(data) or {}
                    if msg.get("t") == "token":
                        tokens[i], next_hello = msg["k"], 0.0
                    elif msg.get("t") == "ping":
                        s.sendto(encode({"t": "pong", "n": msg["n"], "k": tokens[i]}), server)
                    elif msg.get("t") == "map":
                        if msg["sha"] != sha:
                            sha, bears = msg["sha"], {}
                            ready.clear()
                        s.sendto(encode({"t": "mapget", "sha": sha, "i": list(range(8)), "k": tokens[i]}), server)
                    elif msg.get("t") == "welcome" and msg.get("map") == sha:
                        ids[i] = msg["id"]
                        ready.add(i)


# --- serwer z pomiarem -----------------------------------------------------
def make_server(server, game_map, mode, bots):
    class Measured(server.GameServer):
        """Prawdziwy serwer; mierzy tylko czas każdego obrotu pętli, w którym był tick."""
        samples = ()
        sent = 0

        def step(self):
            before, t0 = self.tick, time.perf_counter()
            super().step()
            if self.tick != before:
                self.samples.append((t0, time.perf_counter() - t0, self.tick - before))

        def send(self, data, addr):
            self.sent += len(data) + 28             # 28 = nagłówki IP i UDP
            return super().send(data, addr)

    big = 10 ** 6                                   # runda nie może się skończyć w środku pomiaru
    game = Measured(0, game_map, mode, big, bots, 50, idle_timeout=0, frag_limit=big, team_frag_limit=big, rounds_limit=big,
                    address=LOCAL)
    game.samples = []
    game.start()
    return game


def spin(game, seconds, until=None):
    end = time.perf_counter() + seconds
    while time.perf_counter() < end and not (until and until()):
        game.step()
        game.wait()


def percentile(values, q):
    values = sorted(values)
    return values[min(len(values) - 1, int(len(values) * q))] if values else 0.0


def longest_gap(samples):
    return max((b[0] + b[1] - a[0] - a[1] for a, b in zip(samples, samples[1:])), default=0.0) * 1000


def stolen():
    """(czas zabrany przez inne maszyny na tym samym serwerze dostawcy, cały czas) z /proc/stat; None poza Linuksem."""
    try:
        with open("/proc/stat", encoding="ascii") as f:
            v = [int(n) for n in f.readline().split()[1:9]]
        return v[7], sum(v)
    except (OSError, ValueError, IndexError):
        return None


def cpu_name():
    try:
        with open("/proc/cpuinfo", encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def cpus():
    return len(os.sched_getaffinity(0)) if hasattr(os, "sched_getaffinity") else os.cpu_count()


def memory_mb():
    try:
        import resource
    except ImportError:                             # Windows
        return None
    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


def measure(args, say):
    import mapa
    import server
    from common import GAME_VERSION, MODE_CTF, MODE_NAMES

    quiet = io.StringIO()                           # wpisy dziennika serwera nie mieszają się z wynikiem
    limit = 1000 / server.TICK_RATE
    say(f"Pomiar serwera Miśki LL {GAME_VERSION}")
    say(f"System: {platform.system()} {platform.release()}, Python {platform.python_version()}")
    say(f"Procesor: {cpu_name()}, dostępne rdzenie: {cpus()}")
    say("")
    mode = MODE_CTF
    entries = [e for e in mapa.map_entries([mapa.maps_dir()]) if mode in e[3]]
    if len(entries) < 2:
        raise SystemExit("Do pomiaru potrzebne są co najmniej 2 mapy z flagami w folderze mapy.")
    entries.sort(key=lambda e: (-os.path.getsize(e[0]), e[0]))
    steal0, worst_tick, worst_gap, problems = stolen(), 0.0, 0.0, []

    say(f"1. Czas ticka ({MODE_NAMES[mode].lower()}, {PLAYERS} misiów, limit {limit:.0f} ms)")
    for path, name, _sha, _modes in entries[:args.maps]:
        for people in (1, PLAYERS):
            with contextlib.redirect_stdout(quiet):
                game = make_server(server, mapa.load_file(path), mode, PLAYERS)
                players = start_players(game, people)
                try:
                    joined = join(game, people)
                    spin(game, 2)                   # rozgrzewka
                    game.samples, game.sent = [], 0
                    cpu, wall = time.process_time(), time.perf_counter()
                    spin(game, args.seconds)
                    cpu, wall = time.process_time() - cpu, time.perf_counter() - wall
                finally:
                    players.kill()
                    players.wait()
                    game.close()
            times = [s[1] * 1000 for s in game.samples]
            late = sum(s[2] - 1 for s in game.samples)
            ticks = sum(s[2] for s in game.samples)
            p99 = percentile(times, 0.99)
            worst_tick = max(worst_tick, p99)
            say(f"   {name}, ludzi: {people}, botów: {PLAYERS - people}")
            say(f"      zwykle {percentile(times, 0.5):.1f} ms, 99 na 100 poniżej {p99:.1f} ms, najdłuższy {max(times, default=0):.1f} ms; "
                f"{ticks / wall:.1f} ticków/s, spóźnionych {late}; procesor {100 * cpu / wall:.0f}% rdzenia; "
                f"wysyłanie {game.sent * 8 / wall / 1e6:.2f} Mbit/s")
            if joined < people:
                problems.append(f"do gry weszło tylko {joined} z {people} udawanych graczy")
            if ticks / wall < server.TICK_RATE * 0.98:
                problems.append(f"{name}: {ticks / wall:.1f} ticków/s zamiast {server.TICK_RATE}")

    say("")
    say(f"2. Zmiana mapy ({PLAYERS // 2} ludzi i {PLAYERS // 2} botów)")
    with contextlib.redirect_stdout(quiet):
        game = make_server(server, mapa.load_file(entries[0][0]), mode, PLAYERS)
        players = start_players(game, PLAYERS // 2)
    try:
        with contextlib.redirect_stdout(quiet):
            join(game, PLAYERS // 2)
            spin(game, 1)
        for _ in range(args.rounds):
            for path, name, sha, modes in entries[1:] + entries[:1]:
                with contextlib.redirect_stdout(quiet):
                    game.samples = []
                    game.end_round("Pomiar")       # jak w grze: koniec rundy i spis map w tle...
                    spin(game, 0.5)
                    began = time.perf_counter()
                    game.next_map = (sha, server.MapFile(path, name, sha), modes)
                    game.finish_vote(mode)         # ...a po głosowaniu przygotowanie mapy w tle i zmiana
                    spin(game, 30, lambda: game.phase is None)
                    took = (time.perf_counter() - began) * 1000
                    spin(game, 2)                  # gracze wchodzą na nową mapę, boty planują drogi
                if game.map_package.sha != sha:
                    problems.append(f"nie udała się zmiana mapy na: {name}")
                    continue
                gap = longest_gap(game.samples)
                worst_gap = max(worst_gap, gap)
                say(f"   {name}: najdłuższa przerwa {gap:.0f} ms, przygotowanie w tle {took:.0f} ms, "
                    f"najdłuższy tick {max(s[1] for s in game.samples) * 1000:.1f} ms")
    finally:
        players.kill()
        players.wait()
        game.close()

    say("")
    if memory_mb():
        say(f"Pamięć serwera: najwyżej {memory_mb():.0f} MB")
    steal1 = stolen()
    if steal0 and steal1 and steal1[1] > steal0[1]:
        share = 100 * (steal1[0] - steal0[0]) / (steal1[1] - steal0[1])
        say(f"Procesor zabrany przez innych klientów dostawcy: {share:.1f}%" + (" – DUŻO, serwer może się zacinać" if share > 5 else ""))
    for text in problems:
        say("UWAGA: " + text)
    if problems or worst_tick >= limit:
        verdict = "ZA SŁABY – serwer nie nadąża"
    elif worst_tick > limit / 2:
        verdict = "NA STYK – zapas jest mały, lepszy byłby mocniejszy VPS"
    else:
        verdict = f"WYSTARCZY – zostaje co najmniej {100 - 100 * worst_tick / limit:.0f}% czasu ticka"
    say(f"WYNIK, tick: {verdict} (99 na 100 poniżej {worst_tick:.1f} ms z {limit:.0f} ms)")
    say(f"WYNIK, zmiana mapy: przerwa do {worst_gap:.0f} ms – " + (
        "gracze jej nie zauważą" if worst_gap <= SMOOTH_MS else
        f"dłuższa niż {SMOOTH_MS} ms, obraz może się na chwilę zatrzymać przy zmianie mapy"))


def start_players(game, count):
    port = game.sock.getsockname()[1]
    return subprocess.Popen([sys.executable, os.path.abspath(__file__), "--gracze", str(port), str(count)])


def join(game, count):
    """Czeka, aż udawani gracze wejdą do gry; zwraca, ilu weszło."""
    spin(game, 15, lambda: len(game.voters()) >= count)
    return len(game.voters())


def main():
    ap = argparse.ArgumentParser(description="Pomiar serwera Miśki LL na tym komputerze")
    ap.add_argument("--szybko", action="store_true", help="krótszy, mniej dokładny pomiar")
    ap.add_argument("--gracze", nargs=2, type=int, metavar=("PORT", "ILU"), help=argparse.SUPPRESS)
    args = ap.parse_args()
    if args.gracze:
        with contextlib.suppress(KeyboardInterrupt):
            run_players(*args.gracze)
        return
    args.maps, args.seconds, args.rounds = (1, 8, 1) if args.szybko else (2, 15, 1)
    lines = []

    def say(text):
        print(text, file=sys.__stdout__, flush=True)
        lines.append(text)

    if hasattr(sys.stdout, "reconfigure"):          # konsola bez polskich znaków nie może przerwać pomiaru
        sys.stdout.reconfigure(errors="replace")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        # własne ustawienia i spis map; HOME także, bo tam leżą „Moje mapy”
        os.environ.update(APPDATA=folder, XDG_CONFIG_HOME=folder, HOME=folder)
        try:
            measure(args, say)
        except KeyboardInterrupt:
            raise SystemExit("\nPomiar przerwany.") from None
    try:
        with open("wynik_pomiaru.txt", "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        print(f"\nZapisano: {os.path.abspath('wynik_pomiaru.txt')}")
    except OSError as exc:
        print(f"\nNie udało się zapisać wyniku ({exc}) – skopiuj go z ekranu.")


if __name__ == "__main__":
    main()
