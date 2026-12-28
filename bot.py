"""Proste boty-misie do gry w pojedynkę lub testów sieci.

Uruchom:  python bot.py [--host 127.0.0.1] [--count 3] [--passive]

Bot łączy się jak zwykły klient. W trybie CTF biegnie po flagę
przeciwników, odnosi ją do swojej bazy i goni misia, który porwał flagę
jego drużyny. W trybach bez flag (każdy na każdego, walka drużynowa) łazi po mapie. Zawsze strzela do
widocznych przeciwników (z lekkim rozrzutem, żeby dało się z nim wygrać).
"""
import argparse
import json
import math
import random
import secrets
import socket
import threading
import time

from common import EYE_HEIGHT, GAME_PORT, MAP_VERSION, MODE_CTF, TEAMPLAY_MODES, MOVE_SPEED, PROTOCOL_VERSION, GameMap, player_from_list, MapDownload, clock, decode, encode
from siec import password_key, password_proof

BOT_NAMES = ["Bot-Gumiś", "Bot-Kudłacz", "Bot-Pluszak", "Bot-Mruczek", "Bot-Łapa", "Bot-Futrzak",
             "Bot-Miodek", "Bot-Pazur"]


class Bot:
    def __init__(self, host, port, name, aggressive=True, want_team=-1, password=""):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.02)
        self.srv = (host, port)
        self.name = name
        self.token, self.key = "", password_key(password)   # 0.3.0.17: znacznik od serwera i hasło
        self.fix = 0                          # ostatnia poprawka pozycji od serwera
        self.session = secrets.token_hex(8)   # jak w kliencie: identyfikator uruchomienia
        self.aggressive = aggressive
        self.want_team = want_team            # drużyna, o którą prosi (0/1); -1 = losowo
        self.my_id, self.spawn_id, self.alive, self.team = None, -1, False, 0
        self.x = self.y = self.a = self.z = 0.0
        self.shot_seq, self.next_shot, self.wander_until = 0, 0.0, 0.0
        self.input_seq = 0
        self.players, self.flags, self.mode = [], [], ""
        self.path, self.path_goal, self.next_plan = [], None, 0.0
        self.map = None            # GameMap serwera (pobrana w kawałkach przed wejściem do gry)
        self.map_sha = ""
        self.download = None

    def send(self, msg):
        if self.token:
            msg["k"] = self.token
            if self.key and msg["t"] in ("hello", "mapget"):
                msg["pw"] = password_proof(self.key, self.token)
        try:
            self.sock.sendto(encode(msg), self.srv)
        except OSError:          # 0.1.0.0: chwilowy błąd sieci nie kończy bota
            pass

    def receive(self):
        try:
            while True:
                data, _ = self.sock.recvfrom(65536)
                msg = decode(data) or {}
                if msg.get("t") == "welcome":
                    if self.map is not None and msg.get("map") == self.map_sha:
                        self.my_id = msg["id"]
                elif msg.get("t") == "token":
                    self.token = str(msg.get("k"))
                elif msg.get("t") == "ping":
                    self.send({"t": "pong", "n": msg.get("n")})
                elif msg.get("t") == "pos" and msg["sp"] == self.spawn_id and msg["n"] > self.fix:
                    self.fix, self.x, self.y, self.z, self.path = msg["n"], msg["x"], msg["y"], msg["z"], []
                elif msg.get("t") == "reject":
                    print(f"{self.name}: serwer nie wpuszcza ({msg.get('why') or 'hasło: ' + str(msg.get('pw'))})")
                    time.sleep(3)
                elif msg.get("t") == "map":
                    if self.download is None or self.download.sha != msg.get("sha"):
                        self.download = MapDownload(msg)
                elif msg.get("t") == "mapcz" and self.download is not None:
                    if self.download.add(msg):
                        raw = self.download.result()
                        if raw is not None:                     # każdy bot ma własny obiekt mapy
                            self.map = GameMap.from_dict(json.loads(raw.decode("utf-8")))
                            self.map_sha, self.download = self.download.sha, None
                elif msg.get("t") == "teams" and msg.get("ask"):   # 0.1.1.0: serwer pyta o drużynę
                    self.send({"t": "team", "i": self.want_team})
                elif msg.get("t") == "state":
                    self.players = [player_from_list(pl) for pl in msg.get("p", [])]
                    self.flags = msg.get("fl", [])
                    self.mode = msg.get("m", "")
                    for pl in self.players:
                        if pl["id"] == self.my_id:
                            self.alive, self.team = pl["al"], pl.get("tm", 0)
                            if pl["sp"] != self.spawn_id:
                                self.spawn_id, self.x, self.y, self.a = pl["sp"], pl["x"], pl["y"], pl["a"]
                                self.z = pl.get("z", 0.0)
                                self.path = []
        except OSError:          # brak danych, „port nieosiągalny” i inne błędy sieci (0.1.0.0)
            pass

    def is_enemy(self, pl):
        return pl["id"] != self.my_id and (self.mode not in TEAMPLAY_MODES or pl.get("tm") != self.team)

    def ctf_goal(self):
        """Dokąd biec w CTF."""
        flags = {f["t"]: f for f in self.flags}
        if not flags:
            return None
        own, enemy = flags[self.team], flags[1 - self.team]
        if enemy["c"] == self.my_id:
            return self.map.flag_bases[self.team]                 # niosę flagę – do domu
        if own["st"] != "base":
            return own["x"], own["y"], own.get("z", 0.0)        # ratuj własną flagę
        return enemy["x"], enemy["y"], enemy.get("z", 0.0)      # leć po flagę wroga

    def step(self, dt, now):
        target = None
        for pl in self.players:
            if not self.is_enemy(pl) or not pl["al"]:
                continue
            d = math.hypot(pl["x"] - self.x, pl["y"] - self.y)
            ang = math.atan2(pl["y"] - self.y, pl["x"] - self.x)
            eye = self.z + EYE_HEIGHT
            pitch = math.atan2(pl.get("z", 0.0) + 0.8 - eye, max(d, 0.01))
            if d < 14 and self.map.trace_shot(self.x, self.y, eye, ang, pitch, d + 1) > d - 0.35 \
                    and (target is None or d < target[0]):
                target = (d, ang)
        goal = self.ctf_goal() if self.mode == MODE_CTF else None
        if goal:
            if now >= self.next_plan or not self.path:
                self.path = self.map.find_path(self.x, self.y, goal[0], goal[1], self.z, goal[2])
                self.next_plan = now + 0.5
            while self.path and math.hypot(self.path[0][0] - self.x, self.path[0][1] - self.y) < 0.15:
                self.path.pop(0)
            move_ang = math.atan2(self.path[0][1] - self.y, self.path[0][0] - self.x) if self.path else None
        else:
            if now >= self.wander_until:
                self.a += random.uniform(-1.5, 1.5)
                self.wander_until = now + random.uniform(0.8, 2.0)
            move_ang = self.a
        if target and self.aggressive:
            self.a = target[1] + random.uniform(-0.06, 0.06)
            if now >= self.next_shot:
                self.shot_seq += 1
                self.next_shot = now + random.uniform(0.5, 0.9)
            if not goal:
                move_ang = None                          # w DM stoi i strzela
        elif goal and move_ang is not None:
            self.a = move_ang
        if move_ang is not None:
            step = MOVE_SPEED * (0.8 if goal else 0.6) * dt
            nx, ny = self.map.move_with_collision(self.x, self.y, math.cos(move_ang) * step,
                                                  math.sin(move_ang) * step, self.z)
            if not goal and abs(nx - self.x) + abs(ny - self.y) < step * 0.3:
                self.a += random.uniform(1.0, 2.5)        # ściana – skręć
            self.x, self.y = nx, ny
            self.z = self.map.ground_height(self.x, self.y, self.z)

    def run(self, stop):
        last = clock()
        while not stop.is_set():
            now = clock()
            dt, last = min(now - last, 0.1), now
            if self.download is not None:
                request = self.download.request(now)
                if request:
                    self.send(request)
            elif self.my_id is None:
                self.send({"t": "hello", "v": PROTOCOL_VERSION, "name": self.name,
                                         "map": self.map_sha, "mf": MAP_VERSION, "sid": self.session})
            self.receive()
            if self.my_id is None:
                time.sleep(0.05 if self.download is not None else 0.3)
                continue
            if self.alive:
                self.step(dt, now)
            self.input_seq += 1
            self.send({"t": "input", "q": self.input_seq, "x": round(self.x, 3), "y": round(self.y, 3), "z": round(self.z, 3),
                                     "a": round(self.a, 3), "p": 0.0, "sp": self.spawn_id,
                                     "shot": self.shot_seq, "f": self.fix})
            time.sleep(1 / 30)
        self.send({"t": "bye"})


def main():
    ap = argparse.ArgumentParser(description="Boty Miśki LL")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=GAME_PORT)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--passive", action="store_true", help="boty nie strzelają (do ćwiczeń)")
    ap.add_argument("--haslo", default="", help="hasło serwera")
    ap.add_argument("--druzyna", type=int, choices=[-1, 0, 1], default=-1,
                    help="gdy serwer pozwala wybierać: 0 = brunatne, 1 = polarne, -1 = losowo")
    args = ap.parse_args()
    stop = threading.Event()
    threads = []
    for i in range(args.count):
        bot = Bot(args.host, args.port, BOT_NAMES[i % len(BOT_NAMES)], not args.passive, args.druzyna, args.haslo)
        t = threading.Thread(target=bot.run, args=(stop,), daemon=True)
        t.start()
        threads.append(t)
    print(f"Uruchomiono botów: {args.count}. Ctrl+C kończy.")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        stop.set()
        for t in threads:
            t.join(1)


if __name__ == "__main__":
    main()
