"""Udawany internet: gra i serwer na jednym komputerze, a między nimi opóźnienie, nierówne i zgubione pakiety (0.3.0.29).

1. Bez opcji: sprawdza grę przy opóźnieniu 50, 100 i 200 ms (tam i z powrotem), z nierównymi pakietami i 2% zgubionych.
   Prawdziwy serwer z hasłem, do tego gracze z bot.py. Każdy ma wejść, pobrać mapę, nie wylecieć z gry i nie być cofany.
   Kod wyjścia 0 = dobrze, 1 = znaleziono błąd. Trwa ok. pół minuty.
2. Do pogrania samemu: python sprawdz_internet.py --serwer 127.0.0.1:27960 --opoznienie 100
   Potem w drugim oknie: python client.py --host 127.0.0.1 --port 27970

Komunikaty są bez polskich znaków (konsola Windows).
"""
import argparse
import heapq
import itertools
import os
import random
import select
import shutil
import socket
import sys
import tempfile
import threading
import time

LOSS = 0.02                 # tyle pakietów ginie, w każdą stronę osobno
JITTER = 0.15               # zwykłe wahanie: do takiej części opóźnienia...
SPIKES, SPIKE = 0.02, 0.06  # ...a co pięćdziesiąty pakiet spóźnia się jeszcze o tyle sekund
PLAYERS, TIME = 4, 20.0     # ilu graczy i ile sekund gry przy każdym opóźnieniu
PASSWORD = "Miod-7"


class FakeInternet:
    """Pośrednik UDP: gra łączy się z jego portem, a on przekazuje pakiety serwerowi i z powrotem. lag: sekundy tam i z powrotem."""

    def __init__(self, target, lag, loss=LOSS, port=0, seed=1):
        self.target, self.lag, self.loss = target, lag, loss
        self.random = random.Random(seed)
        self.sock = self._socket(port)
        self.port = self.sock.getsockname()[1]
        self.ways, self.players = {}, {}            # adres gry -> jej gniazdo do serwera i odwrotnie
        self.waiting, self.number = [], itertools.count()
        self.sent = self.lost = 0
        self.stop = threading.Event()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    @staticmethod
    def _socket(port=0):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", port))
        s.setblocking(False)
        return s

    def _delay(self):
        extra = self.random.random() * JITTER * self.lag + (SPIKE if self.random.random() < SPIKES else 0.0)
        return self.lag / 2 + extra

    def _take(self, sock):
        while True:
            try:
                data, addr = sock.recvfrom(65536)
            except BlockingIOError:
                return
            except OSError:                         # Windows: „port nieosiągalny”, gdy serwer jest wyłączony
                continue
            if sock is self.sock:
                if addr not in self.ways:
                    self.ways[addr] = self._socket()
                    self.players[self.ways[addr]] = addr
                way = self.ways[addr], self.target
            else:
                way = self.sock, self.players[sock]
            self.sent += 1
            if self.random.random() < self.loss:
                self.lost += 1
            else:
                heapq.heappush(self.waiting, (time.perf_counter() + self._delay(), next(self.number), data, *way))

    def _run(self):
        while not self.stop.is_set():
            now = time.perf_counter()
            while self.waiting and self.waiting[0][0] <= now:
                _, _, data, sock, addr = heapq.heappop(self.waiting)
                try:
                    sock.sendto(data, addr)
                except OSError:
                    pass
            pause = min(0.05, max(0.0, self.waiting[0][0] - now)) if self.waiting else 0.05
            for sock in select.select([self.sock, *self.players], [], [], pause)[0]:
                self._take(sock)

    def close(self):
        self.stop.set()
        self.thread.join(2)
        for sock in (self.sock, *self.players):
            sock.close()


def start_server(server, game_map, port):
    """Działający serwer z hasłem i dwoma botami. Zwraca (serwer, funkcja, która go zatrzymuje)."""
    game = server.GameServer(port, game_map, server.MODE_DM, bot_slots=PLAYERS + 2, password=PASSWORD, announce=False)
    game.happened = []
    game.log = game.happened.append
    stop = threading.Event()
    thread = threading.Thread(target=game.run, args=(stop,), kwargs={"console": False}, daemon=True)
    thread.start()

    def finish():
        stop.set()
        thread.join(5)
        game.close()                                # tak samo kończy się serwer w konsoli: gracze dostają „restart”
    return game, finish


def free_port():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def wait_for(ready, seconds):
    """Ile sekund trwało, zanim ready() się spełniło; None = za długo."""
    started = time.perf_counter()
    while time.perf_counter() - started < seconds:
        if ready():
            return time.perf_counter() - started
        time.sleep(0.02)
    return None


def test_lag(lag, check):
    import bot
    import mapa
    import server
    port = free_port()
    game_map = mapa.builtin_map()
    game, finish = start_server(server, game_map, port)
    net = FakeInternet(("127.0.0.1", port), lag)
    players = [bot.Bot("127.0.0.1", net.port, f"Gracz{i}", password=PASSWORD) for i in range(PLAYERS)]
    stop = threading.Event()
    for p in players:
        threading.Thread(target=p.run, args=(stop,), daemon=True).start()
    try:
        name = f"{round(lag * 1000)} ms"
        entered = wait_for(lambda: len(game.humans()) == PLAYERS and all(p.my_id is not None for p in players), 15)
        check(entered is not None, f"{name}: wejscie z haslem i pobranie mapy" + (f" ({entered:.1f} s)" if entered else ""))
        ids = {p.id for p in game.humans()}
        lags = []
        ended = time.perf_counter() + TIME
        while time.perf_counter() < ended:
            time.sleep(0.5)
            lags += [p.lags[-1] * 1000 for p in game.humans() if p.lags]
        humans = game.humans()
        fixes = sum(p.fix for p in humans)
        check({p.id for p in humans} == ids and len(ids) == PLAYERS, f"{name}: nikt nie wylecial z gry przez {TIME:.0f} s")
        check(fixes == 0, f"{name}: poprawki pozycji: {fixes}")
        average = sum(lags) / max(1, len(lags))
        check(lag * 1000 <= average <= lag * 1000 * (1 + JITTER) + 45, f"{name}: opoznienie zmierzone przez serwer: srednio {average:.0f} ms")
        print(f"       pakiety: {net.sent}, zgubione: {net.lost} ({100 * net.lost / max(1, net.sent):.1f}%)")
    finally:
        stop.set()
        time.sleep(0.2)
        net.close()
        finish()


def main():
    ap = argparse.ArgumentParser(description="Udawany internet dla Miskow LL")
    ap.add_argument("--serwer", default="", help="adres:port serwera; wtedy program tylko przekazuje pakiety")
    ap.add_argument("--port", type=int, default=27970, help="port, z ktorym laczy sie gra")
    ap.add_argument("--opoznienie", type=int, default=100, help="ms tam i z powrotem")
    ap.add_argument("--zgubione", type=float, default=LOSS * 100, help="procent zgubionych pakietow")
    args = ap.parse_args()
    if args.serwer:
        host, _, port = args.serwer.partition(":")
        net = FakeInternet((socket.gethostbyname(host), int(port or 27960)), args.opoznienie / 1000, args.zgubione / 100, args.port)
        print(f"Gra: python client.py --host 127.0.0.1 --port {net.port}   (Ctrl+C konczy)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            net.close()
        return 0
    errors, done = [], []

    def check(ok, text):
        done.append(text)
        print(("[OK]   " if ok else "[BLAD] ") + text, flush=True)
        if not ok:
            errors.append(text)

    folder = tempfile.mkdtemp(prefix="miski-internet-")
    os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = folder     # przed importem serwera: nie ruszamy ustawien
    try:
        import server                                                  # noqa: F401 – raz, zanim ruszą wątki
        tests = [threading.Thread(target=test_lag, args=(lag, check)) for lag in (0.05, 0.1, 0.2)]
        for t in tests:
            t.start()
        for t in tests:
            t.join()
        # wyjątek w wątku też jest błędem: każde opóźnienie ma dać tyle samo wyników
        check(len(done) == 4 * len(tests), "wszystkie proby doszly do konca")
    finally:
        shutil.rmtree(folder, ignore_errors=True)
    print("Wszystko dobrze." if not errors else f"Znalezione bledy: {len(errors)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
