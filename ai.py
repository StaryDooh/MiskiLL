"""Mózg botów-misiów działających wewnątrz serwera.

Bot to zwykły gracz serwera (Player), tylko bez połączenia sieciowego:
co klatkę serwer wywołuje BotBrain.think(), a bot sam przesuwa swojego
misia i oddaje strzały przez GameServer.fire().

W trybie CTF bot biegnie po flagę przeciwników, odnosi ją do swojej bazy
i goni misia, który porwał flagę jego drużyny. W trybie każdy na każdego
łazi po mapie. Do widocznych przeciwników strzela po krótkim czasie reakcji.

Poziom bota (1–100, ustawiany przy starcie serwera) to jego celność w procentach:
przy każdym strzale bot losuje, czy trafi. Gdy ma trafić, celuje dokładnie w środek
misia; gdy ma spudłować, celuje obok, poza misiem. Poziom 30 = średnio 3 trafienia na 10 strzałów.
"""
import math
import random

from common import (
    BEAR_HEIGHT, EYE_HEIGHT, FIRE_COOLDOWN, FLAG_BASES, HIT_RADIUS, MOVE_SPEED, find_path, ground_height,
    keep_apart, move_with_collision, trace_shot,
)

BOT_NAMES = ["Gumiś", "Kudłacz", "Pluszak", "Mruczek", "Łapa", "Futrzak", "Miodek", "Pazur",
             "Gawron", "Bury", "Śnieżek", "Kłapouch"]

VIEW_RANGE = 14.0          # z jakiej odległości bot zauważa przeciwnika
REACTION_TIME = 0.35       # ile sekund bot musi widzieć cel, zanim strzeli
AIM_WOBBLE = 0.06          # bujanie się celownika bota (tylko wygląd, o trafieniu decyduje poziom)
DEFAULT_LEVEL = 30         # domyślna celność botów w procentach
LEVEL_MIN, LEVEL_MAX = 1, 100
FIRE_DELAY = (0.45, 0.85)  # przerwa między strzałami bota (wolniej niż człowiek)
REPLAN_EVERY = 0.5         # co ile sekund bot przelicza drogę


def aim(ang, pitch, dist, hit):
    """Kierunek strzału bota: dokładnie w cel (hit=True) albo wyraźnie obok misia."""
    if hit:
        return ang, pitch
    # kąt, pod jakim widać połowę szerokości misia, plus zapas – pocisk na pewno przeleci obok
    miss = math.atan2(HIT_RADIUS, max(dist, 0.3)) * random.uniform(1.6, 3.0) + random.uniform(0.02, 0.06)
    return ang + random.choice((-1, 1)) * miss, pitch + random.uniform(-0.03, 0.03)


def clamp_level(value):
    return max(LEVEL_MIN, min(LEVEL_MAX, int(value)))


class BotBrain:
    def __init__(self, player):
        self.p = player
        self.path = []
        self.next_plan = 0.0
        self.next_shot = 0.0
        self.wander_until = 0.0
        self.target_id = None
        self.seen_since = 0.0

    def reset(self):
        """Po odrodzeniu: zapomnij drogę i cel."""
        self.path = []
        self.target_id = None

    # --- wybór celu -------------------------------------------------------
    def visible_enemy(self, server):
        me = self.p
        best = None
        for other in server.players.values():
            if not other.alive or not server.enemies(me, other):
                continue
            d = math.hypot(other.x - me.x, other.y - me.y)
            if d > VIEW_RANGE:
                continue
            ang = math.atan2(other.y - me.y, other.x - me.x)
            eye = me.z + EYE_HEIGHT
            pitch = math.atan2(other.z + BEAR_HEIGHT * 0.55 - eye, max(d, 0.01))   # celuj w brzuszek
            if trace_shot(me.x, me.y, eye, ang, pitch, d + 1) > d - 0.35 and (best is None or d < best[0]):
                best = (d, ang, other, pitch)
        return best

    def ctf_goal(self, server):
        me = self.p
        own, enemy = server.flags[me.team], server.flags[1 - me.team]
        if enemy.carrier is me:
            home = FLAG_BASES[me.team]
            if own.state != "base" and math.hypot(home[0] - me.x, home[1] - me.y) < 3.0:
                return own.x, own.y              # w domu, ale naszej flagi nie ma – idź ją odbić
            return home                          # niosę flagę – do domu
        if own.state != "base":
            return own.x, own.y                  # ratuj własną flagę
        return enemy.x, enemy.y                  # leć po flagę wroga

    # --- jedna klatka -----------------------------------------------------
    def think(self, server, now, dt):
        me = self.p
        if not me.alive or server.winner >= 0:
            return
        seen = self.visible_enemy(server)
        goal = self.ctf_goal(server) if server.ctf else None

        # ruch
        if goal:
            if now >= self.next_plan or not self.path:
                self.path = find_path(me.x, me.y, *goal)
                self.next_plan = now + REPLAN_EVERY
            while self.path and math.hypot(self.path[0][0] - me.x, self.path[0][1] - me.y) < 0.15:
                self.path.pop(0)
            move_ang = math.atan2(self.path[0][1] - me.y, self.path[0][0] - me.x) if self.path else None
        else:
            if now >= self.wander_until:
                me.a += random.uniform(-1.5, 1.5)
                self.wander_until = now + random.uniform(0.8, 2.0)
            move_ang = None if seen else me.a     # w DM bot staje, gdy kogoś widzi
        if move_ang is not None:
            step = MOVE_SPEED * (0.8 if goal else 0.6) * dt
            nx, ny = move_with_collision(me.x, me.y, math.cos(move_ang) * step, math.sin(move_ang) * step, me.z)
            if not goal and abs(nx - me.x) + abs(ny - me.y) < step * 0.3:
                me.a += random.uniform(1.0, 2.5)  # ściana – skręć
            # nie wchodź na ludzi (ich kamera byłaby w środku bota); boty mogą się mijać ciasno
            humans = [(o.x, o.y, o.z) for o in server.players.values() if o is not me and o.alive and not o.is_bot]
            px, py = keep_apart(nx, ny, me.z, humans)
            if (px, py) != (nx, ny):
                nx, ny = move_with_collision(nx, ny, px - nx, py - ny, me.z)
            me.x, me.y = nx, ny
        me.z = ground_height(me.x, me.y)          # boty nie skaczą; ze stopni schodzą od razu

        # celowanie i strzał
        if seen:
            _, ang, target, pitch = seen
            if target.id != self.target_id:
                self.target_id, self.seen_since = target.id, now
            me.a = ang + random.uniform(-AIM_WOBBLE, AIM_WOBBLE)
            me.p = pitch + random.uniform(-AIM_WOBBLE, AIM_WOBBLE) * 0.5
            if now - self.seen_since >= REACTION_TIME and now >= self.next_shot \
                    and now - me.last_shot >= FIRE_COOLDOWN:
                me.last_shot = now
                self.next_shot = now + random.uniform(*FIRE_DELAY)
                level = getattr(server, "bot_level", DEFAULT_LEVEL)
                me.a, me.p = aim(ang, pitch, seen[0], random.random() * 100 < level)
                server.fire(me)
        else:
            self.target_id = None
            if goal and move_ang is not None:
                me.a = move_ang
