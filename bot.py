"""Proste boty-misie do gry w pojedynkę lub testów sieci.

Uruchom:  python bot.py [--host 127.0.0.1] [--count 3] [--passive]

Bot łączy się jak zwykły klient. W trybie CTF biegnie po flagę
przeciwników, odnosi ją do swojej bazy i goni misia, który porwał flagę
jego drużyny. W trybie każdy na każdego łazi po mapie. Zawsze strzela do
widocznych przeciwników (z lekkim rozrzutem, żeby dało się z nim wygrać).
"""
import argparse
import math
import random
import socket
import threading
import time

from common import (
    FLAG_BASES, GAME_PORT, MODE_CTF, MOVE_SPEED, PROTOCOL_VERSION,
    GameMap, cast_ray, decode, encode, find_path, ground_height, move_with_collision, set_map,
)

BOT_NAMES = ["Bot-Gumiś", "Bot-Kudłacz", "Bot-Pluszak", "Bot-Mruczek", "Bot-Łapa", "Bot-Futrzak",
             "Bot-Miodek", "Bot-Pazur"]


class Bot:
    def __init__(self, host, port, name, aggressive=True):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.settimeout(0.02)
        self.srv = (host, port)
        self.name = name
        self.aggressive = aggressive
        self.my_id, self.spawn_id, self.alive, self.team = None, -1, False, 0
        self.x = self.y = self.a = 0.0
        self.shot_seq, self.next_shot, self.wander_until = 0, 0.0, 0.0
        self.players, self.flags, self.mode = [], [], ""
        self.path, self.path_goal, self.next_plan = [], None, 0.0

    def receive(self):
        try:
            while True:
                data, _ = self.sock.recvfrom(65536)
                msg = decode(data) or {}
                if msg.get("t") == "welcome":
                    self.my_id = msg["id"]
                    if msg.get("map"):
                        set_map(GameMap.from_dict(msg["map"]))   # wspólna mapa dla wszystkich wątków-botów
                elif msg.get("t") == "state":
                    self.players = msg.get("p", [])
                    self.flags = msg.get("fl", [])
                    self.mode = msg.get("m", "")
                    for pl in self.players:
                        if pl["id"] == self.my_id:
                            self.alive, self.team = pl["al"], pl.get("tm", 0)
                            if pl["sp"] != self.spawn_id:
                                self.spawn_id, self.x, self.y, self.a = pl["sp"], pl["x"], pl["y"], pl["a"]
                                self.path = []
        except (socket.timeout, BlockingIOError, ConnectionResetError):
            pass

    def is_enemy(self, pl):
        return pl["id"] != self.my_id and (self.mode != MODE_CTF or pl.get("tm") != self.team)

    def ctf_goal(self):
        """Dokąd biec w CTF."""
        flags = {f["t"]: f for f in self.flags}
        if not flags:
            return None
        own, enemy = flags[self.team], flags[1 - self.team]
        if enemy["c"] == self.my_id:
            return FLAG_BASES[self.team]                 # niosę flagę – do domu
        if own["st"] != "base":
            return own["x"], own["y"]                    # ratuj własną flagę
        return enemy["x"], enemy["y"]                    # leć po flagę wroga

    def step(self, dt, now):
        target = None
        for pl in self.players:
            if not self.is_enemy(pl) or not pl["al"]:
                continue
            d = math.hypot(pl["x"] - self.x, pl["y"] - self.y)
            ang = math.atan2(pl["y"] - self.y, pl["x"] - self.x)
            if d < 14 and cast_ray(self.x, self.y, ang)[0] > d and (target is None or d < target[0]):
                target = (d, ang)
        goal = self.ctf_goal() if self.mode == MODE_CTF else None
        if goal:
            if now >= self.next_plan or not self.path:
                self.path = find_path(self.x, self.y, *goal)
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
            nx, ny = move_with_collision(self.x, self.y, math.cos(move_ang) * step, math.sin(move_ang) * step,
                                         ground_height(self.x, self.y))
            if not goal and abs(nx - self.x) + abs(ny - self.y) < step * 0.3:
                self.a += random.uniform(1.0, 2.5)        # ściana – skręć
            self.x, self.y = nx, ny

    def run(self, stop):
        last = time.time()
        while not stop.is_set():
            now = time.time()
            dt, last = min(now - last, 0.1), now
            if self.my_id is None:
                self.sock.sendto(encode({"t": "hello", "v": PROTOCOL_VERSION, "name": self.name}), self.srv)
            self.receive()
            if self.my_id is None:
                time.sleep(0.3)
                continue
            if self.alive:
                self.step(dt, now)
            self.sock.sendto(encode({"t": "input", "x": round(self.x, 3), "y": round(self.y, 3), "z": round(ground_height(self.x, self.y), 3),
                                     "a": round(self.a, 3), "p": 0.0, "sp": self.spawn_id,
                                     "shot": self.shot_seq}), self.srv)
            time.sleep(1 / 30)
        self.sock.sendto(encode({"t": "bye"}), self.srv)


def main():
    ap = argparse.ArgumentParser(description="Boty Miśki LL")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=GAME_PORT)
    ap.add_argument("--count", type=int, default=1)
    ap.add_argument("--passive", action="store_true", help="boty nie strzelają (do ćwiczeń)")
    args = ap.parse_args()
    stop = threading.Event()
    threads = []
    for i in range(args.count):
        bot = Bot(args.host, args.port, BOT_NAMES[i % len(BOT_NAMES)], not args.passive)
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
