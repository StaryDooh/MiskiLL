"""Mózg botów-misiów działających wewnątrz serwera.

Bot to zwykły gracz serwera (Player), tylko bez połączenia sieciowego:
co klatkę serwer wywołuje BotBrain.think(), a bot sam przesuwa swojego
misia i oddaje strzały przez GameServer.fire().

W trybie CTF bot biegnie po flagę przeciwników, odnosi ją do swojej bazy
i goni misia, który porwał flagę jego drużyny. W trybach bez flag (każdy na każdego, walka drużynowa)
wędruje po mapie do losowo wybranych miejsc, a w walce nie stoi: biega na boki
(zmieniając co chwilę kierunek), podchodzi do dalekiego przeciwnika i odskakuje
od bliskiego, a gdy cel zniknie mu z oczu, idzie tam, gdzie go ostatnio widział.
Do widocznych przeciwników strzela po krótkim czasie reakcji.

Poziom bota (1–100, ustawiany przy starcie serwera) to jego celność w procentach:
przy każdym strzale bot losuje, czy trafi. Gdy ma trafić, celuje dokładnie w środek
misia; gdy ma spudłować, celuje obok, poza misiem. Poziom 30 = średnio 3 trafienia na 10 strzałów.
Poziom zmienia też ruch w walce (od 0.0.6.16): im niższy, tym bot wolniej biega na boki, rzadziej
zmienia kierunek i słabiej odskakuje z bliska – na poziomie 1 człapie powoli i łatwo go trafić,
ale nigdy nie stoi w miejscu. Poziom 100 rusza się tak jak wszystkie boty przed 0.0.6.16.
"""
import math
import random

from common import (BEAR_HEIGHT, EYE_HEIGHT, HIT_RADIUS, LEVEL_HEIGHT, MOVE_SPEED, STORY_HEIGHT, WEAPON_PISTOL,
                    WEAPON_RIFLE, WEAPON_SHOTGUN, WEAPON_STATS, keep_apart, WEAPON_BAZOOKA, WEAPON_SMG, WEAPON_SNIPER)

BOT_NAMES = ["Gumiś", "Kudłacz", "Pluszak", "Mruczek", "Łapa", "Futrzak", "Miodek", "Pazur",
             "Gawron", "Bury", "Śnieżek", "Kłapouch", "Mariola", "Kolanija",   # 0.0.6.37: + Mariola, Kolanija (od autora)
             "Paczaj", "Mruk"]   # 0.1.2.1: + Paczaj, Mruk (od autora) – 16 imion, po jednym na każde miejsce

VIEW_RANGE = 14.0          # z jakiej odległości bot zauważa przeciwnika
REACTION_TIME = 0.35       # ile sekund bot musi widzieć cel, zanim strzeli
AIM_WOBBLE = 0.06          # bujanie się celownika bota (tylko wygląd, o trafieniu decyduje poziom)
DEFAULT_LEVEL = 30         # domyślna celność botów w procentach
LEVEL_MIN, LEVEL_MAX = 1, 100
RIFLE_PAUSE = (0.35, 0.8)  # przerwa bota między seriami ze szturmaka
FIRE_DELAY = (0.45, 0.85)  # przerwa między strzałami bota (wolniej niż człowiek)
SMG_PAUSE = (0.3, 0.7)     # przerwa bota między seriami z polewaczki
# broń z serią (fire == "auto" w common.WEAPON_STATS): (najkrótsza seria bota, przerwa między seriami);
# najdłuższa seria i tempo kulek – z WEAPON_STATS
BOT_BURSTS = {WEAPON_SMG: (8, SMG_PAUSE), WEAPON_RIFLE: (4, RIFLE_PAUSE)}
BAZOOKA_BOT_RANGE = (2.5, 14.0)   # z bazi bot strzela tylko z takiej odległości (z bliska – odłamki, z daleka – pudło)
SNIPER_BOT_RANGE = 6.0     # ze sniperki bot strzela do celów dalszych niż tyle kratek
SNIPER_AIM_TIME = 0.9      # ...i dopiero gdy celuje w ten sam cel tyle sekund (jak człowiek z lunetą)
SHOTGUN_BOT_RANGE = 7.0    # do tej odległości bot ze strzelbą strzela z niej (dalej – z pistoleciku)
REPLAN_EVERY = 0.5         # co ile sekund bot przelicza drogę (też gdy wyszło, że do celu nie dojdzie)
# tryby bez flag: walka w ruchu
FIGHT_RANGE = (3.5, 7.5)   # bot trzyma się w tej odległości od celu (bliżej odskakuje, dalej podchodzi)
STRAFE_TIME = (0.45, 1.3)  # co ile sekund zmienia kierunek biegu na boki (poziom 100)
STRAFE_TIME_SLOW = (1.6, 2.6)   # ...a tak na poziomie 1 (pomiędzy – liniowo)
COMBAT_SPEED = (0.35, 0.75)     # szybkość w walce (część MOVE_SPEED) na poziomie 1 i 100
BACK_OFF = (0.15, 0.8)          # jak mocno bot odskakuje od bliskiego celu na poziomie 1 i 100
HUNT_TIME = 4.0            # tyle sekund szuka celu tam, gdzie go ostatnio widział


def aim(ang, pitch, dist, hit):
    """Kierunek strzału bota: dokładnie w cel (hit=True) albo wyraźnie obok misia."""
    if hit:
        return ang, pitch
    # kąt, pod jakim widać połowę szerokości misia, plus zapas – pocisk na pewno przeleci obok
    miss = math.atan2(HIT_RADIUS, max(dist, 0.3)) * random.uniform(1.6, 3.0) + random.uniform(0.02, 0.06)
    return ang + random.choice((-1, 1)) * miss, pitch + random.uniform(-0.03, 0.03)


def clamp_level(value):
    return max(LEVEL_MIN, min(LEVEL_MAX, int(value)))


def by_level(level, low, high):
    """Wartość rosnąca liniowo z poziomem: low na poziomie 1, high na poziomie 100."""
    f = (clamp_level(level) - LEVEL_MIN) / (LEVEL_MAX - LEVEL_MIN)
    return low + (high - low) * f


def strafe_time(level):
    """Ile sekund bot biegnie w jedną stronę, zanim (może) zmieni kierunek – słaby bot dłużej."""
    return random.uniform(by_level(level, STRAFE_TIME_SLOW[0], STRAFE_TIME[0]),
                          by_level(level, STRAFE_TIME_SLOW[1], STRAFE_TIME[1]))


class BotBrain:
    def __init__(self, player, game_map):
        self.p = player
        self.map = game_map        # mapa serwera, na którym gra bot
        self.path = []
        # boty planują drogę w różnych tickach (nie wszystkie naraz) – pierwszy plan w losowej chwili
        self.next_plan = random.uniform(0.0, REPLAN_EVERY)
        self.plan_goal = None      # kratka celu, do której liczona była self.path
        self.next_shot = 0.0
        self.burst = 0             # ile kulek bot wystrzelił w obecnej serii (szturmak, polewaczka; zerowany przy zmianie broni)
        self.wander_until = 0.0
        self.target_id = None
        self.seen_since = 0.0
        self.roam_goal = None      # dokąd bot wędruje (każdy na każdego)
        self.strafe_dir = random.choice((-1, 1))
        self.strafe_until = 0.0
        self.radial = 0.0          # w walce: + podchodzi, - cofa się
        self.level = DEFAULT_LEVEL  # poziom botów serwera (odświeżany co klatkę w think)
        self.hunt = None           # (x, y, z, do_kiedy) – ostatnie miejsce, gdzie widział cel
        self.cells = None          # podłogi, po których bot może wędrować (x, y, z)

    def reset(self):
        """Po odrodzeniu: zapomnij drogę i cel."""
        self.path = []
        self.plan_goal = None
        self.target_id = None
        self.roam_goal = None
        self.hunt = None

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
            if self.map.trace_shot(me.x, me.y, eye, ang, pitch, d + 1) > d - 0.35 and (best is None or d < best[0]):
                best = (d, ang, other, pitch)
        return best

    def ctf_goal(self, server):
        me = self.p
        own, enemy = server.flags[me.team], server.flags[1 - me.team]
        if enemy.carrier is me:
            home = self.map.flag_bases[me.team]
            if own.state != "base" and math.hypot(home[0] - me.x, home[1] - me.y) < 3.0:
                return own.x, own.y, own.z       # w domu, ale naszej flagi nie ma – idź ją odbić
            return home                          # niosę flagę – do domu
        if own.state != "base":
            return own.x, own.y, own.z           # ratuj własną flagę
        return enemy.x, enemy.y, enemy.z         # leć po flagę wroga

    def pick_roam_goal(self, now):
        """Losowe wolne miejsce na mapie, do którego da się dojść."""
        me = self.p
        m = self.map
        if self.cells is None:               # wszystkie podłogi (parter i piętra) – liczone raz
            self.cells = [(x + 0.5, y + 0.5, s) for y in range(m.height) for x in range(m.width)
                          for s in m.cell_surfaces(x, y)]
            # na mapie z piętrami: najpierw losujemy piętro (małe piętra też są odwiedzane), potem kratkę
            by_story = {}
            for c in self.cells:
                by_story.setdefault(min(len(m.stories) - 1, int((c[2] + 0.01) // STORY_HEIGHT)), []).append(c)
            self.story_cells = list(by_story.values())
            self.story_weights = [math.sqrt(len(c)) for c in self.story_cells]
        for _ in range(6):
            if m.has_upper:
                cells = random.choices(self.story_cells, self.story_weights)[0]
                gx, gy, gz = random.choice(cells)
            else:
                gx, gy, gz = random.choice(self.cells)
            if math.hypot(gx - me.x, gy - me.y) < 5 and (not m.has_upper or abs(gz - me.z) < 1.0):
                continue
            path = m.find_path(me.x, me.y, gx, gy, me.z, gz)
            if path:
                self.roam_goal, self.path = (gx, gy, gz), path
                self.plan_goal = self.goal_key(self.roam_goal)
                self.next_plan = now + REPLAN_EVERY * random.uniform(0.8, 1.2)
                return
        self.roam_goal, self.path = None, []

    @staticmethod
    def goal_key(goal):
        """Kratka i poziom celu – droga liczona jest od nowa od razu, gdy cel przejdzie do innej kratki."""
        return int(goal[0]), int(goal[1]), int((goal[2] + 0.01) // LEVEL_HEIGHT)

    def follow_path(self, goal, now):
        """Kierunek ruchu po drodze do celu albo None (stoi u celu albo nie da się do niego dojść).

        Droga jest przeliczana co REPLAN_EVERY (z losowym rozrzutem, żeby boty nie liczyły w tym samym
        ticku) albo od razu, gdy cel przeszedł do innej kratki. Gdy do celu nie da się dojść (pusta droga),
        bot NIE próbuje w każdym ticku – czeka do następnego planowania (wcześniej serwer stawał)."""
        me = self.p
        key = self.goal_key(goal)
        if now >= self.next_plan or key != self.plan_goal:
            self.path = self.map.find_path(me.x, me.y, goal[0], goal[1], me.z, goal[2])
            self.plan_goal = key
            self.next_plan = now + REPLAN_EVERY * random.uniform(0.8, 1.2)
        while self.path and math.hypot(self.path[0][0] - me.x, self.path[0][1] - me.y) < 0.15:
            self.path.pop(0)
        return math.atan2(self.path[0][1] - me.y, self.path[0][0] - me.x) if self.path else None

    def combat_move(self, dist, ang, now):
        """Ruch w walce: bieg na boki ze zmianami kierunku, trzymanie dystansu (słaby bot zmienia kierunek
        rzadziej i słabo odskakuje)."""
        if now >= self.strafe_until:
            if random.random() < 0.7:
                self.strafe_dir = -self.strafe_dir
            self.strafe_until = now + strafe_time(self.level)
            self.radial = random.uniform(-0.35, 0.35)
        if dist > FIGHT_RANGE[1]:
            radial = 0.8
        elif dist < FIGHT_RANGE[0]:
            radial = -by_level(self.level, *BACK_OFF)
        else:
            radial = self.radial
        side = ang + self.strafe_dir * math.pi / 2
        vx = math.cos(ang) * radial + math.cos(side)
        vy = math.sin(ang) * radial + math.sin(side)
        return math.atan2(vy, vx)

    def dm_move(self, seen, now):
        """Każdy na każdego i walka drużynowa: walka w ruchu, pościg za znikniętym celem albo wędrówka po mapie."""
        me = self.p
        if seen:
            dist, ang, target, _ = seen
            self.hunt = (target.x, target.y, target.z, now + HUNT_TIME)
            self.roam_goal = None
            return self.combat_move(dist, ang, now)
        if self.hunt and now < self.hunt[3]:
            hx, hy, hz = self.hunt[:3]
            if math.hypot(hx - me.x, hy - me.y) > 0.6 or self.map.has_upper and abs(hz - me.z) > 1.0:
                move = self.follow_path((hx, hy, hz), now)
                if move is not None:
                    return move
            self.hunt = None
        if self.roam_goal is None or (math.hypot(self.roam_goal[0] - me.x, self.roam_goal[1] - me.y) < 0.6
                                      and (not self.map.has_upper or abs(self.roam_goal[2] - me.z) < 1.0)):
            self.pick_roam_goal(now)
        if self.roam_goal is None:
            if now >= self.wander_until:
                me.a += random.uniform(-1.5, 1.5)
                self.wander_until = now + random.uniform(0.8, 2.0)
            return me.a
        return self.follow_path(self.roam_goal, now)

    # --- jedna klatka -----------------------------------------------------
    def think(self, server, now, dt):
        me = self.p
        if not me.alive or server.round_over:
            return
        self.level = getattr(server, "bot_level", DEFAULT_LEVEL)
        seen = self.visible_enemy(server)
        goal = self.ctf_goal(server) if server.ctf else None

        # ruch
        if goal:
            move_ang = self.follow_path(goal, now)
        else:
            move_ang = self.dm_move(seen, now)
        if move_ang is not None:
            # w walce (każdy na każdego) szybkość zależy od poziomu; w drodze i w CTF jak dawniej
            step = MOVE_SPEED * (0.8 if goal or not seen else by_level(self.level, *COMBAT_SPEED)) * dt
            nx, ny = self.map.move_with_collision(me.x, me.y, math.cos(move_ang) * step, math.sin(move_ang) * step, me.z)
            if not goal and abs(nx - me.x) + abs(ny - me.y) < step * 0.3:
                if seen:                          # w walce ściana z boku – biegnij w drugą stronę
                    self.strafe_dir = -self.strafe_dir
                    self.strafe_until = now + strafe_time(self.level)
                elif self.roam_goal is not None:  # utknął w drodze – inny cel
                    self.roam_goal, self.path = None, []
                else:
                    me.a += random.uniform(1.0, 2.5)  # ściana – skręć
            # nie wchodź na ludzi (ich kamera byłaby w środku bota); boty mogą się mijać ciasno
            humans = [(o.x, o.y, o.z) for o in server.players.values() if o is not me and o.alive and not o.is_bot]
            px, py = keep_apart(nx, ny, me.z, humans)
            if (px, py) != (nx, ny):
                nx, ny = self.map.move_with_collision(nx, ny, px - nx, py - ny, me.z)
            me.x, me.y = nx, ny
        me.z = self.map.ground_height(me.x, me.y, me.z)    # boty nie skaczą; ze stopni i z piętra schodzą od razu

        # celowanie i strzał
        if seen:
            _, ang, target, pitch = seen
            if target.id != self.target_id:
                self.target_id, self.seen_since = target.id, now
            me.a = ang + random.uniform(-AIM_WOBBLE, AIM_WOBBLE)
            me.p = pitch + random.uniform(-AIM_WOBBLE, AIM_WOBBLE) * 0.5
            # strzelba (jeśli bot ją podniósł) z bliska, z daleka pistolecik – śrut daleko prawie nie boli
            weapon = pick_weapon(me, seen[0], now)
            if weapon != me.weapon:
                self.burst = 0         # 0.0.6.31: nowa broń = nowa seria (licznik był wspólny dla szturmaka i polewaczki)
            me.weapon = weapon
            me.zoom = me.weapon == WEAPON_SNIPER
            ready = REACTION_TIME if me.weapon != WEAPON_SNIPER else max(REACTION_TIME, SNIPER_AIM_TIME)
            if now - self.seen_since >= ready and now >= self.next_shot and server.can_fire(me, now):
                st = WEAPON_STATS[me.weapon]
                if me.weapon in BOT_BURSTS:
                    # seria: najwyżej st.burst kulek, potem krótka przerwa (jak człowiek – nowe kliknięcie)
                    shortest, pause = BOT_BURSTS[me.weapon]
                    self.burst += 1
                    if self.burst >= random.randint(shortest, st.burst):
                        self.burst = 0
                        self.next_shot = now + random.uniform(*pause)
                    else:
                        self.next_shot = now + st.cooldown
                else:
                    self.next_shot = now + random.uniform(*FIRE_DELAY)
                me.a, me.p = aim(ang, pitch, seen[0], random.random() * 100 < self.level)
                server.fire(me)
        else:
            self.target_id = None
            if move_ang is not None:
                me.a = move_ang


def ready(me, weapon, now):
    """Czy broń z przeładowaniem jest już naładowana (pełny czas z WEAPON_STATS, bez zapasu serwera)."""
    return now - me.last_fire.get(weapon, -10.0) >= WEAPON_STATS[weapon].cooldown


def pick_weapon(me, dist, now):
    """Broń bota na cel w odległości dist: bazia ze średniej odległości (gdy naładowana), pompka z bliska,
    potem polewaczka, szturmak, a gdy nic nie podniósł – psikacz."""
    lo, hi = BAZOOKA_BOT_RANGE
    if me.owns(WEAPON_BAZOOKA) and lo <= dist <= hi and ready(me, WEAPON_BAZOOKA, now):
        return WEAPON_BAZOOKA
    if me.owns(WEAPON_SNIPER) and dist >= SNIPER_BOT_RANGE and ready(me, WEAPON_SNIPER, now):
        return WEAPON_SNIPER
    if me.owns(WEAPON_SHOTGUN) and dist <= SHOTGUN_BOT_RANGE:
        return WEAPON_SHOTGUN
    for weapon in (WEAPON_SMG, WEAPON_RIFLE):
        if me.owns(weapon):
            return weapon
    return WEAPON_PISTOL
