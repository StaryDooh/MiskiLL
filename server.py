"""Serwer Miśki LL (UDP, LAN).

Uruchom:  python server.py                 (okno serwera; start od razu z ostatnimi ustawieniami)
          python server.py --konsola       (bez okna, w konsoli – pyta o ustawienia: Enter = jak ostatnio)
          python server.py --boty 6        (6 miejsc dla botów; każdy człowiek zajmuje miejsce jednego)
          python server.py --poziom 50     (celność botów 1–100: procent trafionych strzałów)
          python server.py --mapa miodowe_wzgorza_32_21   (mapa z folderu "mapy")
          python server.py --mode dm       (każdy na każdego)
          python server.py --limit 5       (ile przechwyceń wygrywa rundę)

Okno serwera (serwer_okno.py, CustomTkinter) pozwala zmienić mapę, tryb, boty i ich poziom;
[Restart] uruchamia serwer z nowymi ustawieniami po 5 sekundach (gracze przechodzą sami).
Ustawienia zapisują się w folderze użytkownika (serwer.json obok ustawień gry). Przy pierwszym
uruchomieniu: mapa nr 1 z listy, 6 botów, poziom 30.

Założenia:
- grafika jest po stronie klienta (Ursina); serwer zna tylko mapę z góry
  plus wysokość skoku i pochylenie wzroku, więc nie potrzebuje silnika 3D;
- ruch liczy klient (jest płynny), serwer tylko sprawdza, czy miś nie
  przeskoczył za daleko ani nie wszedł w ścianę;
- strzały, trafienia, życie, śmierć, odrodzenie, flagi i wyniki liczy wyłącznie serwer;
- boty działają wewnątrz serwera (ai.py). Liczba botów N podana przy starcie to liczba
  miejsc: botów jest zawsze N minus liczba ludzi (nie mniej niż 0). Gdy człowiek
  wychodzi, bot wraca na jego miejsce.
"""
import argparse
import json
import math
import os
import random
import socket
import sys
import time

from ai import BOT_NAMES, DEFAULT_LEVEL, LEVEL_MAX, LEVEL_MIN, BotBrain, clamp_level
from common import (
    BEAR_HEIGHT, BEAR_SPACING, CAPTURE_LIMIT, CLIENT_TIMEOUT, DAMAGE, DISCOVERY_PORT, EYE_HEIGHT, FIRE_COOLDOWN,
    FLAG_BASES, FLAG_RETURN_TIME, FLAG_TOUCH, GAME_PORT, GAME_VERSION, HIT_RADIUS, MAX_HP, MAX_JUMP_Z,
    MODE_CTF, MODE_DM, MOVE_SPEED, PROTOCOL_VERSION, RESPAWN_TIME, ROUND_END_PAUSE, SPAWN_POINTS,
    TEAM_BROWN, TEAM_NAMES, TEAM_POLAR, TEAM_SPAWNS, TICK_RATE,
    MAP, decode, encode, ground_height, is_wall, move_with_collision, ray_circle_distance, set_map, trace_shot,
)
import mapa
import settings

BAN_MESSAGE = "Widzę Cię!!! Zmień nazwę użytkownika!"   # widzi gracz z zablokowanym nickiem
FOLLOW_GRACE = 1.0         # po tylu sekundach rozjazdu serwer przyjmuje pozycję klienta

BEAR_NAMES = ["Brunatny", "Polarny", "Panda", "Koala", "Grizzly", "Uszatek", "Baribal", "Malajski"]


def name_key(name):
    """Postać nicka do porównań: bez wielkości liter i bez spacji („Zły Miś” = „złymiś”)."""
    return "".join(str(name).casefold().split())


class BanList:
    """Zablokowane nicki, zapisane trwale w zablokowane.json (obok serwer.json).
    Porównanie nie zwraca uwagi na wielkość liter ani spacje."""

    def __init__(self, path=None):
        self.path = path or os.path.join(settings.settings_dir(), "zablokowane.json")
        self.names = []                 # nicki tak, jak zostały zablokowane (do pokazania w oknie)
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, list):
                self.names = [str(n) for n in data if name_key(n)]
        except (OSError, ValueError):
            pass

    def __contains__(self, name):
        key = name_key(name)
        return bool(key) and any(name_key(n) == key for n in self.names)

    def add(self, name):
        if name_key(name) and name not in self:
            self.names.append(str(name))
            self.save()

    def remove(self, name):
        key = name_key(name)
        self.names = [n for n in self.names if name_key(n) != key]
        self.save()

    def save(self):
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self.names, f, ensure_ascii=False, indent=2)
            os.replace(tmp, self.path)
        except OSError as exc:
            print("Nie udało się zapisać listy zablokowanych nicków:", exc)


class Player:
    def __init__(self, pid, name, addr, team, brain_cls=None):
        self.id = pid
        self.brain = brain_cls(self) if brain_cls else None   # tylko boty mają mózg
        self.name = name[:16] or f"Miś{pid}"
        self.addr = addr
        self.team = team
        self.x, self.y, self.a = SPAWN_POINTS[0][0], SPAWN_POINTS[0][1], 0.0
        self.z, self.p = 0.0, 0.0  # wysokość stóp (skok) i pochylenie wzroku
        self.hp = MAX_HP
        self.alive = True
        self.respawn_at = 0.0
        self.spawn_id = 0          # rośnie przy każdym odrodzeniu: klient wtedy przyjmuje pozycję z serwera
        self.score = 0             # fragi
        self.deaths = 0
        self.captures = 0          # przechwycone flagi
        self.last_seen = time.time()
        self.last_shot = 0.0
        self.shot_seq = None       # licznik strzałów od klienta (odporny na zgubione pakiety); None = nieznany
        self.last_move = time.time()
        self.behind_since = None    # od kiedy serwer nie nadąża za pozycją klienta

    def to_dict(self):
        return {
            "id": self.id, "n": self.name, "tm": self.team,
            "x": round(self.x, 3), "y": round(self.y, 3), "a": round(self.a, 3),
            "z": round(self.z, 3), "p": round(self.p, 3), "hp": self.hp, "al": self.alive,
            "sp": self.spawn_id, "s": self.score, "d": self.deaths, "c": self.captures,
            "b": 1 if self.is_bot else 0,
            # ile sekund do odrodzenia (tylko gdy miś nie żyje) – klient rysuje z tego pasek
            "rs": 0.0 if self.alive else round(max(0.0, self.respawn_at - time.time()), 2),
        }

    @property
    def is_bot(self):
        return self.brain is not None


class Flag:
    """Flaga drużyny: w bazie, niesiona przez misia przeciwników albo porzucona."""
    AT_BASE, CARRIED, DROPPED = "base", "carried", "dropped"

    def __init__(self, team):
        self.team = team
        self.reset()

    def reset(self):
        self.state = Flag.AT_BASE
        self.x, self.y = FLAG_BASES[self.team]
        self.carrier = None
        self.dropped_at = 0.0

    def to_dict(self):
        return {"t": self.team, "st": self.state, "x": round(self.x, 2), "y": round(self.y, 2),
                "c": self.carrier.id if self.carrier else 0}


class GameServer:
    def __init__(self, port, mode=MODE_CTF, capture_limit=CAPTURE_LIMIT, bot_slots=0, bot_level=DEFAULT_LEVEL,
                 log_fn=None, banned=None):
        self.port = port
        self.banned = banned if banned is not None else BanList()   # zablokowane nicki
        self.ban_logged = {}       # addr -> czas ostatniego wpisu o próbie wejścia z zablokowanym nickiem
        self.log_fn = log_fn       # okno serwera dostaje tu każdy wpis dziennika
        self.bot_slots = max(0, bot_slots)
        self.bot_level = clamp_level(bot_level)     # celność botów w procentach (1–100)
        self.mode = mode
        self.capture_limit = capture_limit
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("0.0.0.0", port))
        self.sock.setblocking(False)
        self.beacon = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.beacon.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        self.players = {}          # addr -> Player
        self.next_id = 1
        self.events = []           # [(czas, tekst)] – feed zdarzeń
        self.shots = []            # [(czas, dict)] – smugi strzałów do narysowania przez klientów
        self.flags = {TEAM_BROWN: Flag(TEAM_BROWN), TEAM_POLAR: Flag(TEAM_POLAR)}
        self.team_score = [0, 0]
        self.winner = -1           # drużyna, która wygrała rundę (w trakcie przerwy)
        self.round_restart_at = 0.0
        self.tick = 0

    @property
    def ctf(self):
        return self.mode == MODE_CTF

    # --- pomocnicze -----------------------------------------------------
    def log(self, text):
        line = time.strftime("[%H:%M:%S] ") + text
        print(line, flush=True)            # w wersji okienkowej .exe nie ma konsoli – print nic nie robi
        if self.log_fn:
            self.log_fn(line)

    def add_event(self, text):
        self.events.append((time.time(), text))
        self.events = self.events[-6:]
        self.log(text)

    def enemies(self, a, b):
        return a is not b and (not self.ctf or a.team != b.team)

    def choose_team(self):
        counts = [0, 0]
        for p in self.players.values():
            counts[p.team] += 1
        if counts[TEAM_BROWN] != counts[TEAM_POLAR]:
            return TEAM_BROWN if counts[TEAM_BROWN] < counts[TEAM_POLAR] else TEAM_POLAR
        return random.choice((TEAM_BROWN, TEAM_POLAR))

    def pick_spawn(self, me):
        """Wybiera punkt odrodzenia (w CTF – we własnej bazie) najdalej od żywych przeciwników."""
        points = TEAM_SPAWNS[me.team] if self.ctf else SPAWN_POINTS
        others = [p for p in self.players.values() if self.enemies(me, p) and p.alive]
        # punkt zajęty przez innego misia (np. kolegę z drużyny) tylko w ostateczności –
        # inaczej misie odrodzone jeden w drugim odpychają się nawzajem
        taken = [(p.x, p.y) for p in self.players.values() if p is not me and p.alive]

        def free(sp):
            return all(math.hypot(sp[0] - tx, sp[1] - ty) >= BEAR_SPACING for tx, ty in taken)

        def score(sp):
            far = min(math.hypot(sp[0] - o.x, sp[1] - o.y) for o in others) if others else 0.0
            return (free(sp), far + random.random())
        return max(points, key=score)

    def respawn(self, p):
        p.x, p.y = self.pick_spawn(p)
        p.a = random.uniform(-math.pi, math.pi)
        p.z, p.p = ground_height(p.x, p.y), 0.0
        p.hp = MAX_HP
        p.alive = True
        p.spawn_id += 1
        p.last_move = time.time()
        p.behind_since = None
        if p.brain:
            p.brain.reset()

    # --- boty -----------------------------------------------------------
    def bots(self):
        return [p for p in self.players.values() if p.is_bot]

    def humans(self):
        return [p for p in self.players.values() if not p.is_bot]

    def add_bot(self):
        used = {p.name for p in self.players.values()}
        free = [n for n in BOT_NAMES if f"Bot-{n}" not in used]
        name = f"Bot-{free[0]}" if free else f"Bot-{self.next_id}"
        p = Player(self.next_id, name, ("bot", self.next_id), self.choose_team(), BotBrain)
        self.next_id += 1
        self.players[p.addr] = p
        self.respawn(p)
        team = f" (drużyna {TEAM_NAMES[p.team]})" if self.ctf else ""
        self.add_event(f"{p.name} wchodzi do gry{team}")

    def remove_bot(self, newcomer=None):
        """Usuwa bota z liczniejszej drużyny; najchętniej takiego, który nie niesie flagi."""
        bots = self.bots()
        if self.ctf:
            counts = [0, 0]
            for p in self.players.values():
                counts[p.team] += 1
            bigger = TEAM_BROWN if counts[TEAM_BROWN] > counts[TEAM_POLAR] else \
                TEAM_POLAR if counts[TEAM_POLAR] > counts[TEAM_BROWN] else \
                (newcomer.team if newcomer else None)
            if bigger is not None and any(b.team == bigger for b in bots):
                bots = [b for b in bots if b.team == bigger]
        carrying = {f.carrier for f in self.flags.values()}
        bots.sort(key=lambda b: (b in carrying, b.id))
        bot = bots[-1] if all(b in carrying for b in bots) else bots[0]
        who = f" graczowi {newcomer.name}" if newcomer else ""
        self.remove(bot.addr, f"{bot.name} ustępuje miejsca{who}")

    def sync_bots(self, newcomer=None):
        """Pilnuje, żeby botów było: miejsca na boty minus liczba ludzi."""
        wanted = max(0, self.bot_slots - len(self.humans()))
        while len(self.bots()) > wanted:
            self.remove_bot(newcomer)
        while len(self.bots()) < wanted:
            self.add_bot()

    # --- flagi ----------------------------------------------------------
    def drop_flag_of(self, p):
        """Miś zginął albo wyszedł: niesiona flaga zostaje na ziemi."""
        for flag in self.flags.values():
            if flag.carrier is p:
                flag.state = Flag.DROPPED
                flag.carrier = None
                flag.x, flag.y = p.x, p.y
                flag.dropped_at = time.time()
                self.add_event(f"{p.name} gubi flagę drużyny {TEAM_NAMES[flag.team]}")

    def update_flags(self, now):
        if self.winner >= 0:
            return
        for flag in self.flags.values():
            if flag.state == Flag.CARRIED:
                flag.x, flag.y = flag.carrier.x, flag.carrier.y
            elif flag.state == Flag.DROPPED and now - flag.dropped_at > FLAG_RETURN_TIME:
                flag.reset()
                self.add_event(f"Flaga drużyny {TEAM_NAMES[flag.team]} wraca do bazy")
        for p in self.players.values():
            if not p.alive:
                continue
            for flag in self.flags.values():
                near = math.hypot(p.x - flag.x, p.y - flag.y) < FLAG_TOUCH
                if flag.team != p.team:
                    if near and flag.state in (Flag.AT_BASE, Flag.DROPPED):
                        flag.state, flag.carrier = Flag.CARRIED, p
                        self.add_event(f"{p.name} porywa flagę drużyny {TEAM_NAMES[flag.team]}!")
                elif near and flag.state == Flag.DROPPED:
                    flag.reset()
                    self.add_event(f"{p.name} odzyskuje flagę drużyny {TEAM_NAMES[flag.team]}")
            # przechwycenie: niesie flagę wroga, stoi przy swojej bazie, a jego flaga jest w bazie
            own = self.flags[p.team]
            enemy = self.flags[1 - p.team]
            if enemy.carrier is p and own.state == Flag.AT_BASE and \
                    math.hypot(p.x - own.x, p.y - own.y) < FLAG_TOUCH:
                enemy.reset()
                p.captures += 1
                self.team_score[p.team] += 1
                self.add_event(f"{p.name} zdobywa punkt dla drużyny {TEAM_NAMES[p.team]}! "
                               f"({self.team_score[0]}:{self.team_score[1]})")
                if self.team_score[p.team] >= self.capture_limit:
                    self.winner = p.team
                    self.round_restart_at = now + ROUND_END_PAUSE
                    self.add_event(f"Misie {TEAM_NAMES[p.team].lower()} wygrywają rundę!")

    def restart_round(self):
        self.winner = -1
        self.team_score = [0, 0]
        for flag in self.flags.values():
            flag.reset()
        for p in self.players.values():
            p.score = p.deaths = p.captures = 0
            self.respawn(p)
        self.add_event("Nowa runda!")

    # --- obsługa wiadomości ---------------------------------------------
    def handle(self, msg, addr):
        t = msg.get("t")
        p = self.players.get(addr)
        if t == "hello":
            if msg.get("v") != PROTOCOL_VERSION:
                self.sock.sendto(encode({"t": "reject", "why": f"Inna wersja gry (serwer {GAME_VERSION})"}), addr)
                return
            if p is None:
                name = settings.clean_name(msg.get("name") or "") or random.choice(BEAR_NAMES)
                if name in self.banned:
                    self.send_ban(addr)
                    now = time.time()
                    if now - self.ban_logged.get(addr, 0.0) > 30:
                        self.ban_logged[addr] = now
                        self.log(f"Zablokowany nick „{name}” próbuje wejść – nie wpuszczam")
                    return
                p = Player(self.next_id, name, addr, self.choose_team())
                self.next_id += 1
                self.players[addr] = p
                self.respawn(p)
                team = f" (drużyna {TEAM_NAMES[p.team]})" if self.ctf else ""
                self.add_event(f"{p.name} wchodzi do gry{team}")
                self.sync_bots(newcomer=p)
            # mapa jedzie razem z powitaniem: klient nie musi mieć pliku mapy
            self.sock.sendto(encode({"t": "welcome", "id": p.id, "m": self.mode, "map": MAP.to_dict()}), addr)
        elif p is None:
            return
        elif t == "input":
            p.last_seen = time.time()
            self.apply_input(p, msg)
        elif t == "name":
            new = settings.clean_name(msg.get("name", ""))
            if new and new in self.banned:
                self.add_event(f"{p.name} zmienia nazwę na zablokowaną i wylatuje z gry")
                self.kick(p)
            elif new and new != p.name:
                self.add_event(f"{p.name} zmienia nazwę na {new}")
                p.name = new
        elif t == "bye":
            self.remove(addr, f"{p.name} wychodzi")
            self.sync_bots()

    def send_ban(self, addr):
        msg = encode({"t": "reject", "why": BAN_MESSAGE, "ban": 1})
        for _ in range(2):                        # UDP może zgubić pakiet
            try:
                self.sock.sendto(msg, addr)
            except OSError:
                pass

    def kick(self, p):
        """Wyrzuca gracza z zablokowanym nickiem; jego gra pokaże BAN_MESSAGE."""
        self.send_ban(p.addr)
        if p.addr in self.players:
            self.remove(p.addr, f"{p.name} wylatuje z gry (zablokowany nick)")
        self.sync_bots()

    def ban(self, name):
        """Blokuje nick (na stałe) i od razu wyrzuca wszystkich graczy, którzy go noszą."""
        self.banned.add(name)
        self.log(f"Nick „{name}” zablokowany")
        for p in [p for p in self.humans() if p.name in self.banned]:
            self.kick(p)

    def remove(self, addr, text):
        p = self.players.pop(addr)
        self.drop_flag_of(p)
        self.add_event(text)

    def apply_input(self, p, msg):
        now = time.time()
        try:
            x, y, a = float(msg["x"]), float(msg["y"]), float(msg["a"])
            z, pitch = float(msg.get("z", 0.0)), float(msg.get("p", 0.0))
            sp, seq = int(msg["sp"]), int(msg["shot"])
        except (KeyError, TypeError, ValueError):
            return
        if not all(math.isfinite(v) for v in (x, y, a, z, pitch)):
            return
        p.a = a
        p.p = max(-1.4, min(1.4, pitch))
        if not p.alive or p.shot_seq is None:      # martwy albo pierwsza wiadomość: tylko zapamiętaj licznik
            p.shot_seq = seq
            if not p.alive:
                return
        # Pozycja ze starego życia (przed odrodzeniem) jest ignorowana.
        if sp == p.spawn_id:
            self.follow_client(p, x, y, now)
            # stopy nie niżej niż podłoga i nie wyżej niż skok (spadać wolno z każdej wysokości)
            ground = ground_height(p.x, p.y)
            p.z = max(ground, min(z, max(p.z, ground + MAX_JUMP_Z)))
            p.last_move = now
        # Nowe strzały: różnica liczników (maks. 1 na raz, kontrola szybkostrzelności).
        if seq > p.shot_seq:
            p.shot_seq = seq
            if now - p.last_shot >= FIRE_COOLDOWN * 0.9 and self.winner < 0:
                p.last_shot = now
                self.fire(p)

    def follow_client(self, p, x, y, now):
        """Przyjmuje pozycję od klienta, ale nie szybciej niż miś może biec.

        Gdy klient jest dalej niż pozwala szybkość (np. odepchnął go inny miś stojący w tym samym
        punkcie odrodzenia), serwer dochodzi do niego krokami zamiast stać w miejscu. Wcześniej
        (do 0.0.2.1) serwer odrzucał taki ruch i już nigdy nie doganiał gracza: misia widziano
        w starym miejscu, a strzały leciały stamtąd – kulki pędziły w bok albo do tyłu.
        Jeśli mimo to rozjazd trwa dłużej niż FOLLOW_GRACE s (np. ściana po drodze),
        serwer przyjmuje pozycję klienta.
        """
        dt = now - p.last_move
        max_step = MOVE_SPEED * max(dt, 1.0 / TICK_RATE) * 1.5 + 0.2
        gap = math.hypot(x - p.x, y - p.y)
        if is_wall(x, y):
            pass
        elif gap <= max_step:
            p.x, p.y = x, y
            p.behind_since = None
        else:
            if p.behind_since is None:
                p.behind_since = now
            if now - p.behind_since >= FOLLOW_GRACE:
                p.x, p.y = x, y
                p.behind_since = None
            else:
                k = max_step / gap
                p.x, p.y = move_with_collision(p.x, p.y, (x - p.x) * k, (y - p.y) * k, p.z)

    def fire(self, shooter):
        """Strzał natychmiastowy (hitscan) w 3D.

        Odległości liczymy w poziomie (rzut na mapę), a wysokość pocisku na
        danym dystansie to: oczy strzelca + tan(pochylenie) * dystans.
        W CTF pocisk przelatuje przez misie z własnej drużyny.
        """
        eye = shooter.z + EYE_HEIGHT
        wall_dist = trace_shot(shooter.x, shooter.y, eye, shooter.a, shooter.p)
        slope = math.tan(shooter.p)
        best, best_d = None, wall_dist
        for p in self.players.values():
            if not self.enemies(shooter, p) or not p.alive:
                continue
            d = ray_circle_distance(shooter.x, shooter.y, shooter.a, p.x, p.y, HIT_RADIUS)
            if d is None or d >= best_d:
                continue
            h = eye + slope * max(d, 0.0)
            if p.z <= h <= p.z + BEAR_HEIGHT:
                best, best_d = p, d
        self.shots.append((time.time(), {
            "o": shooter.id, "x": round(shooter.x, 2), "y": round(shooter.y, 2), "z": round(eye, 2),
            "a": round(shooter.a, 3), "p": round(shooter.p, 3), "d": round(best_d, 2),
            "h": best.id if best else 0,
        }))
        if best is None:
            return
        best.hp -= DAMAGE
        if best.hp <= 0:
            best.hp = 0
            best.alive = False
            best.deaths += 1
            best.respawn_at = time.time() + RESPAWN_TIME
            shooter.score += 1
            self.add_event(f"{shooter.name} rozprawił się z {best.name}")
            self.drop_flag_of(best)

    # --- pętla główna ---------------------------------------------------
    def update(self):
        now = time.time()
        for addr, p in list(self.players.items()):
            if addr not in self.players:
                continue                    # usunięty przed chwilą przez sync_bots
            if p.is_bot:
                p.last_seen = now
                p.brain.think(self, now, 1.0 / TICK_RATE)
            if now - p.last_seen > CLIENT_TIMEOUT:
                self.remove(addr, f"{p.name} stracił połączenie")
                self.sync_bots()
            elif not p.alive and now >= p.respawn_at:
                self.respawn(p)
        if self.ctf:
            if self.winner >= 0 and now >= self.round_restart_at:
                self.restart_round()
            self.update_flags(now)
        self.shots = [(t, s) for t, s in self.shots if now - t < 0.3]
        self.events = [(t, e) for t, e in self.events if now - t < 6]

    def state_message(self):
        msg = {
            "t": "state", "tick": self.tick, "m": self.mode,
            "p": [p.to_dict() for p in self.players.values()],
            "ev": [e for _, e in self.events],
            "sh": [s for _, s in self.shots],
        }
        if self.ctf:
            msg.update({
                "fl": [f.to_dict() for f in self.flags.values()],
                "ts": self.team_score, "lim": self.capture_limit, "win": self.winner,
            })
        return encode(msg)

    def broadcast_state(self):
        state = self.state_message()
        for addr, p in list(self.players.items()):
            if p.is_bot:
                continue
            try:
                self.sock.sendto(state, addr)
            except OSError:
                pass

    def send_beacon(self):
        try:
            self.beacon.sendto(encode({"t": "miski-ll", "port": self.port, "n": len(self.players),
                                       "m": self.mode, "v": GAME_VERSION, "map": MAP.name}),
                               ("255.255.255.255", DISCOVERY_PORT))
        except OSError:
            pass  # brak sieci z rozgłaszaniem – klient poda adres ręcznie

    def start(self, console=True):
        """Wypisuje powitanie i wpuszcza boty; potem wołaj step() w pętli (robi to run())."""
        mode = "CTF (brunatne kontra polarne)" if self.ctf else "każdy na każdego"
        end = " Ctrl+C kończy." if console else ""
        self.log(f"Serwer Miśki LL {GAME_VERSION}, tryb: {mode}, UDP {self.port}.{end}")
        self.log(f"Mapa: {MAP.name} ({MAP.width}x{MAP.height})")
        self.log(f"Miejsca dla botów: {self.bot_slots} (każdy człowiek zajmuje miejsce jednego bota), "
                 f"poziom botów: {self.bot_level} (trafiają średnio {self.bot_level} na 100 strzałów)")
        ip = local_ip()
        if ip:
            self.log(f"Adres tego komputera w sieci: {ip}  (gdyby gra nie znalazła serwera sama, "
                     f"uruchom ją z opcją --host {ip})")
        self.sync_bots()
        self.next_tick = time.time()
        self.next_beacon = 0.0

    def step(self):
        """Jeden obrót pętli serwera: odbiór wiadomości, a gdy przyszła pora – tick gry i beacon."""
        while True:
            try:
                data, addr = self.sock.recvfrom(4096)
            except BlockingIOError:
                break
            except ConnectionResetError:
                continue  # Windows zgłasza tak "port nieosiągalny" od rozłączonego klienta
            msg = decode(data)
            if msg:
                self.handle(msg, addr)
        now = time.time()
        if now >= self.next_tick:
            self.tick += 1
            self.update()
            self.broadcast_state()
            self.next_tick += 1.0 / TICK_RATE
            if self.next_tick < now - 0.5:
                self.next_tick = now
        if now >= self.next_beacon:
            self.send_beacon()
            self.next_beacon = now + 1.0

    def run(self, stop=None, lock=None):
        """Pętla serwera. stop – threading.Event kończący pętlę; lock – blokada, którą okno
        serwera bierze na chwilę, gdy czyta listę graczy albo sprawdza nową mapę."""
        self.start(console=stop is None)
        while stop is None or not stop.is_set():
            if lock is None:
                self.step()
            else:
                with lock:
                    self.step()
            time.sleep(0.002)

    def close(self):
        """Zamyka serwer przed restartem: gracze dostają „restart” i po chwili łączą się z nowym."""
        for p in self.humans():
            for _ in range(3):                    # UDP może zgubić pakiet
                try:
                    self.sock.sendto(encode({"t": "restart"}), p.addr)
                except OSError:
                    pass
        self.sock.close()
        self.beacon.close()


def local_ip():
    """Adres IP tego komputera w sieci lokalnej (nic nie jest wysyłane)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.168.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return ""


# --- konfiguracja serwera (pytania przy starcie i ich zapis) -------------
def config_path():
    return os.path.join(settings.settings_dir(), "serwer.json")


def load_config():
    """Ostatnie ustawienia serwera ({} gdy brak albo plik jest uszkodzony)."""
    try:
        with open(config_path(), encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_config(cfg):
    try:
        os.makedirs(settings.settings_dir(), exist_ok=True)
        tmp = config_path() + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
        os.replace(tmp, config_path())
    except OSError as exc:
        print("Nie udało się zapisać ustawień serwera:", exc)


def interactive():
    return bool(sys.stdin) and sys.stdin.isatty()


def ask(prompt, default):
    """input() z wartością domyślną pod Enterem; Ctrl+C / koniec wejścia = domyślna."""
    try:
        text = input(f"{prompt} (Enter = {default}): ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return ""
    return text


def map_choices():
    maps = mapa.list_maps()
    if not maps:                                  # brak plików map – zostaje mapa wbudowana w grę
        maps = [("", f"{mapa.BUILTIN_NAME} (wbudowana)")]
    return maps


def map_label(file_name):
    for path, name in map_choices():
        if os.path.basename(path) == file_name:
            return name
    return mapa.BUILTIN_NAME if not file_name else file_name


def ask_map(default_file):
    maps = map_choices()
    files = [os.path.basename(path) for path, _ in maps]
    default = files.index(default_file) + 1 if default_file in files else 1
    if len(maps) == 1:
        return files[0]
    print("Mapy (z folderów: " + " oraz ".join(mapa.maps_dirs()) + "):")
    for i, (path, map_name) in enumerate(maps, 1):
        print(f"  {i}. {map_name}" + (f"  [{os.path.basename(path)}]" if path else ""))
    while True:
        text = ask("Którą mapę wybrać?", default) or str(default)
        if text.isdigit() and 1 <= int(text) <= len(maps):
            return files[int(text) - 1]
        print(f"Podaj numer od 1 do {len(maps)}.")


def ask_number(prompt, default, low, high):
    while True:
        text = ask(prompt, default)
        if not text:
            return default
        if text.isdigit() and low <= int(text) <= high:
            return int(text)
        print(f"Podaj liczbę od {low} do {high}.")


FIRST_RUN = {"boty": 6, "poziom": 30}     # pierwsze uruchomienie: mapa nr 1, 6 botów, poziom 30


def read_map(file_name, ctf):
    """Wczytuje mapę (nazwa pliku, nazwa mapy albo ścieżka; "" = mapa wbudowana) i ją sprawdza.

    Zwraca (mapa, None) albo (None, opis problemu)."""
    if not file_name:
        return mapa.builtin_map(), None
    path = mapa.find_map(file_name)
    if path is None:
        return None, f"Nie znaleziono mapy '{file_name}' (szukam w: {', '.join(mapa.maps_dirs())})."
    try:
        game_map = mapa.load_file(path)
    except (OSError, ValueError) as exc:
        return None, f"Nie da się wczytać mapy {path}: {exc}"
    errors = mapa.problems(game_map, ctf)
    if errors:
        mode = "CTF" if ctf else "każdy na każdego"
        return None, f"Na mapie '{game_map.name}' nie da się grać w trybie {mode}: " + "; ".join(errors)
    return game_map, None


def load_map(file_name, ctf):
    game_map, error = read_map(file_name, ctf)
    if error:
        print(error)
    return game_map


def initial_config(args):
    """Ustawienia na start: zapisane (albo pierwsze uruchomienie), a opcje z wiersza poleceń wygrywają."""
    saved = load_config()
    files = [os.path.basename(path) for path, _ in map_choices()]
    boty, poziom = saved.get("boty"), saved.get("poziom")
    cfg = {
        "mapa": saved.get("mapa") if saved.get("mapa") in files else files[0],   # mapa nr 1 z listy
        "boty": boty if isinstance(boty, int) and 0 <= boty <= 16 else FIRST_RUN["boty"],
        "poziom": clamp_level(poziom) if isinstance(poziom, int) else FIRST_RUN["poziom"],
        "tryb": saved.get("tryb") if saved.get("tryb") in (MODE_CTF, MODE_DM) else MODE_CTF,
        "limit": saved.get("limit") if isinstance(saved.get("limit"), int) and 1 <= saved["limit"] <= 20
        else CAPTURE_LIMIT,
    }
    if args.mapa is not None:
        cfg["mapa"] = args.mapa
    if args.boty is not None:
        cfg["boty"] = max(0, min(16, args.boty))
    if args.poziom is not None:
        cfg["poziom"] = clamp_level(args.poziom)
    if args.mode is not None:
        cfg["tryb"] = args.mode
    if args.limit is not None:
        cfg["limit"] = max(1, min(20, args.limit))
    return cfg, bool(saved)


def configure(args):
    """Tryb konsolowy: ustala mapę, liczbę botów i ich poziom z zapisanych ustawień albo z pytań.

    Opcje z wiersza poleceń zawsze wygrywają i nie są zadawane jako pytania.
    """
    cfg, had_saved = initial_config(args)
    all_given = args.mapa is not None and args.boty is not None and args.poziom is not None
    if interactive() and not all_given:
        change = True
        if had_saved:
            print("Ostatnie ustawienia serwera:")
            print(f"  mapa:   {map_label(cfg['mapa'])}")
            print(f"  boty:   {cfg['boty']}")
            print(f"  poziom botów: {cfg['poziom']} (celność w procentach)")
            try:
                text = input("Enter = graj z tymi ustawieniami, Z + Enter = zmień je: ").strip()
            except (EOFError, KeyboardInterrupt):
                print()
                text = ""
            change = text.lower().startswith("z")
        if change:
            if args.mapa is None:
                cfg["mapa"] = ask_map(cfg["mapa"])
            if args.boty is None:
                cfg["boty"] = ask_number("Ile botów ma grać na serwerze? Ludzie zajmują ich miejsca",
                                         cfg["boty"], 0, 16)
            if args.poziom is None and cfg["boty"] > 0:
                cfg["poziom"] = ask_number(
                    f"Poziom botów, czyli ich celność w procentach ({LEVEL_MIN} = prawie nie trafiają, "
                    f"{LEVEL_MAX} = zawsze trafiają)", cfg["poziom"], LEVEL_MIN, LEVEL_MAX)
        save_config(cfg)
    return cfg


def main():
    ap = argparse.ArgumentParser(description="Serwer Miśki LL")
    ap.add_argument("--port", type=int, default=GAME_PORT)
    ap.add_argument("--mode", choices=[MODE_CTF, MODE_DM], default=None,
                    help="ctf = przechwytywanie flagi (domyślnie), dm = każdy na każdego")
    ap.add_argument("--limit", type=int, default=None, help="przechwycenia potrzebne do wygranej")
    ap.add_argument("--boty", type=int, default=None,
                    help="ile botów gra na serwerze; każdy dołączający człowiek zastępuje jednego")
    ap.add_argument("--poziom", type=int, default=None,
                    help=f"celność botów w procentach ({LEVEL_MIN}-{LEVEL_MAX})")
    ap.add_argument("--mapa", default=None, help="mapa z folderu mapy (nazwa pliku bez .json albo ścieżka)")
    ap.add_argument("--konsola", action="store_true",
                    help="bez okna: serwer w konsoli (pyta o ustawienia jak w starszych wersjach)")
    args = ap.parse_args()
    if not args.konsola:
        try:
            import serwer_okno
        except ImportError as exc:                 # brak tkintera/customtkintera – zostaje konsola
            print(f"Okno serwera niedostępne ({exc}); uruchamiam serwer w konsoli.")
        else:
            serwer_okno.run(args)
            return
    cfg = configure(args)
    game_map = load_map(cfg["mapa"], cfg["tryb"] == MODE_CTF)
    if game_map is None:
        if interactive():
            input("Naciśnij Enter, aby zamknąć okno.")
        sys.exit(1)
    set_map(game_map)
    try:
        GameServer(args.port, cfg["tryb"], cfg["limit"], cfg["boty"], cfg["poziom"]).run()
    except KeyboardInterrupt:
        print("\nSerwer zatrzymany.")


if __name__ == "__main__":
    main()
