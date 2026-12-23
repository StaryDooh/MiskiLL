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

Boty nie biegną gęsiego (od 0.1.3.9): każdy ma własny „gust” (skręca gdzie indziej, gdy drogi są równie
długie), własny tor (nie środkiem kratki), trochę inną szybkość, a do dalekiej flagi i z flagą do domu wybiera
drogę, którą nie biegnie kolega.

Poziom bota (1–100, ustawiany przy starcie serwera) to jego celność w procentach:
przy każdym strzale bot losuje, czy trafi. Gdy ma trafić, celuje dokładnie w środek
misia; gdy ma spudłować, celuje obok, poza misiem. Poziom 30 = średnio 3 trafienia na 10 strzałów.
Poziom zmienia też ruch w walce (od 0.0.6.16): im niższy, tym bot wolniej biega na boki, rzadziej
zmienia kierunek i słabiej odskakuje z bliska – na poziomie 1 człapie powoli i łatwo go trafić,
ale nigdy nie stoi w miejscu. Poziom 100 rusza się tak jak wszystkie boty przed 0.0.6.16.
"""
import math
import random

from common import (BEAR_HEIGHT, EYE_HEIGHT, HIT_RADIUS, LEVEL_HEIGHT, MOVE_SPEED, PLAYER_RADIUS, WEAPON_PISTOL,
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
# rozpraszanie botów, żeby nie biegły jeden za drugim (0.1.3.9)
LANE = 0.5 - PLAYER_RADIUS - 0.02   # najdalej tyle od środka kratki biegnie bot (jeszcze nie ociera się o ściany)
RUN_SPEED = (0.76, 0.84)   # szybkość biegu (część MOVE_SPEED), losowana na każdą drogę; średnio 0.8 jak dawniej
DETOUR = 1.35              # okrężna droga po flagę może być najwyżej tyle razy dłuższa od najkrótszej...
DETOUR_HOME = 1.2          # ...a z flagą do domu tyle
DETOUR_MIN = 12            # do celu bliższego niż tyle kroków bot biegnie prosto
TAIL_RANGE = 8.0           # kolega najwyżej tyle kratek przed botem, biegnący w tę samą stronę...
TAIL_WIDTH = 0.6           # ...i tak mało w bok od jego toru = bot biegnie za nim gęsiego i zbacza na bok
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
        self.via = None            # (miejsce, mapa odległości) z GameMap.route_points na okrężnej drodze
        self.heading = None        # kierunek biegu (inny niż p.a, gdy bot w biegu celuje); None = stoi
        self.server = None         # serwer z ostatniego think()
        self.errand = None         # po co bot teraz biegnie (atak, dom...) – nowe zadanie = nowy wybór drogi
        self.new_habits()

    def reset(self):
        """Po odrodzeniu: zapomnij drogę i cel."""
        self.path = []
        self.plan_goal = None
        self.target_id = None
        self.roam_goal = None
        self.hunt = None
        self.via = self.errand = None
        self.new_habits()

    def new_habits(self, mates=()):
        """Losuje, jak bot biega: gdzie skręca, którym torem i jak szybko."""
        self.taste = random.getrandbits(30)
        # z kilku wylosowanych torów bierzemy ten najdalszy od torów kolegów
        lanes = [(random.uniform(-LANE, LANE), random.uniform(-LANE, LANE)) for _ in range(8 if mates else 1)]
        self.lane = max(lanes, key=lambda a: min((math.hypot(a[0] - b.lane[0], a[1] - b.lane[1]) for b in mates), default=0))
        self.run_speed = random.uniform(*RUN_SPEED)

    def find_path(self, goal):
        """Droga do celu według gustu bota i jego torem (ostatni punkt to dokładnie cel)."""
        me = self.p
        path = self.map.find_path(me.x, me.y, goal[0], goal[1], me.z, goal[2], self.taste)
        lx, ly = self.lane
        return [(x + lx, y + ly) for x, y in path[:-1]] + path[-1:]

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
        return enemy.x, enemy.y, enemy.z         # leć po flagę wroga (albo osłaniaj kolegę, który ją niesie)

    def choose_route(self, server, goal, detour):
        """Wybiera drogę do dalekiego celu: prosto albo przez jedno z miejsc GameMap.route_points – tę, którą
        biegnie najmniej kolegów. Bez szukania drogi: odległości są już policzone."""
        me, m = self.p, self.map
        self.via = None
        start, end = m.node_at(me.x, me.y, me.z), m.node_at(*goal)
        if start is None or end is None:
            return
        to_goal = m.distance_field((end,))
        if to_goal[start] < DETOUR_MIN:
            return
        limit = to_goal[start] * detour
        options = [None]
        for point in m.route_points():
            node, field = point
            if field[start] > 3 and to_goal[node] > 3 and field[start] + to_goal[node] <= limit:
                options.append(point)
        used = [b.brain.via for b in server.players.values()
                if b.is_bot and b is not me and b.alive and b.team == me.team and b.brain.errand == self.errand]
        random.shuffle(options)
        options.sort(key=lambda o: sum(1 for u in used if u is o))
        for option in options:
            if option is None or not self.dead_end(option[0], goal):
                self.via = option
                return

    def dead_end(self, node, goal):
        """Czy z tego miejsca trzeba by wracać tą samą drogą (zaułek)."""
        me, m = self.p, self.map
        x, y, z = m.nav_graph()[1][node]
        there = m.find_path(me.x, me.y, x + 0.5, y + 0.5, me.z, z, self.taste)
        back = m.find_path(x + 0.5, y + 0.5, goal[0], goal[1], z, goal[2], self.taste)
        return len(set(there[-6:-1]) & set(back[:5])) > 1

    def ctf_move(self, server, goal, now):
        """Bieg w trybie flag: nowe zadanie (atak, powrót z flagą) = nowe zwyczaje i nowa droga."""
        me = self.p
        own, enemy = server.flags[me.team], server.flags[1 - me.team]
        if enemy.carrier is me and goal == self.map.flag_bases[me.team]:
            errand = "home"
        elif own.state != "base":
            errand = "rescue"
        else:
            errand = "escort" if enemy.carrier else "attack"
        if errand != self.errand:
            self.errand = errand
            self.via = None
            self.new_habits([b.brain for b in server.players.values()
                             if b.is_bot and b is not me and b.alive and b.team == me.team])
            self.next_plan = now
            if errand in ("attack", "home"):
                self.choose_route(server, goal, DETOUR if errand == "attack" else DETOUR_HOME)
        if self.via:
            node, field = self.via
            here = self.map.node_at(me.x, me.y, me.z)
            if here is not None and not 0 <= field[here] <= 2:
                x, y, z = self.map.nav_graph()[1][node]
                move = self.follow_path((x + 0.5, y + 0.5, z), now)
                if move is not None:
                    return move
            if here is not None:
                self.via = None                  # dobiegł (albo nie da się dojść) – dalej prosto do celu
        return self.follow_path(goal, now)

    def pick_roam_goal(self, now):
        """Losowe wolne miejsce na mapie, do którego da się dojść."""
        me = self.p
        m = self.map
        places, story_places, story_weights = m.roam_places()
        # na mapie z piętrami: najpierw losujemy piętro (małe piętra też są odwiedzane), potem kratkę
        for _ in range(6):
            if m.has_upper:
                cells = random.choices(story_places, story_weights)[0]
                gx, gy, gz = random.choice(cells)
            else:
                gx, gy, gz = random.choice(places)
            if math.hypot(gx - me.x, gy - me.y) < 5 and (not m.has_upper or abs(gz - me.z) < 1.0):
                continue
            path = self.find_path((gx, gy, gz))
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
            self.path = self.sidestep(goal, self.find_path(goal))
            self.plan_goal = key
            self.next_plan = now + REPLAN_EVERY * random.uniform(0.8, 1.2)
        while self.path and math.hypot(self.path[0][0] - me.x, self.path[0][1] - me.y) < 0.15:
            self.path.pop(0)
        return math.atan2(self.path[0][1] - me.y, self.path[0][0] - me.x) if self.path else None

    def tailing(self, x, y, dx, dy):
        """Ilu kolegów biegnie tuż przed miejscem (x, y) tym samym torem w kierunku (dx, dy)."""
        count = 0
        for mate in self.server.players.values():
            if mate is self.p or not mate.alive or mate.team != self.p.team or abs(mate.z - self.p.z) > 1.0:
                continue
            ang = mate.brain.heading if mate.is_bot else mate.a
            if ang is None or math.cos(ang) * dx + math.sin(ang) * dy < 0.7:
                continue
            ahead = (mate.x - x) * dx + (mate.y - y) * dy
            if 0.0 < ahead < TAIL_RANGE and abs((mate.y - y) * dx - (mate.x - x) * dy) < TAIL_WIDTH:
                count += 1
        return count

    def sidestep(self, goal, path):
        """Bot biegnący gęsiego za kolegą przechodzi na ukos na sąsiednie kratki i biegnie obok niego
        (jeśli jest tam miejsce, a droga się nie wydłuża); w wąskim przejściu zostaje na swojej drodze."""
        if len(path) < 3 or self.server is None or not self.server.teamplay:
            return path
        me, m = self.p, self.map
        cx, cy = int(me.x), int(me.y)
        dx, dy = int(path[0][0]) - cx, int(path[0][1]) - cy
        here = m.node_at(me.x, me.y, me.z)
        end = m.node_at(*goal)
        if here is None or end is None or abs(dx) + abs(dy) != 1:
            return path
        tail = self.tailing(me.x, me.y, dx, dy)
        if not tail:
            return path
        ids, nodes, _, _ = m.nav_graph()
        floor = nodes[here][2]
        field = m.distance_field((end,))
        best = None
        for side in random.sample((-1, 1), 2):
            sx, sy = -dy * side, dx * side
            beside, corner = ids.get((cx + sx, cy + sy, floor)), ids.get((cx + sx + dx, cy + sy + dy, floor))
            if beside is None or corner is None or (cx + dx, cy + dy, floor) not in ids:
                continue                                  # ściana albo inny poziom
            if not 0 <= field[corner] <= field[here]:
                continue
            n = self.tailing(me.x + sx, me.y + sy, dx, dy)
            if n < tail:
                best, tail = (cx + sx + dx + 0.5, cy + sy + dy + 0.5), n
        if best is None:
            return path
        lx, ly = self.lane
        rest = m.find_path(best[0], best[1], goal[0], goal[1], floor, goal[2], self.taste)
        return [(best[0] + lx, best[1] + ly)] + [(x + lx, y + ly) for x, y in rest[:-1]] + rest[-1:]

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
            if not self.server.take_plan():       # 0.2.1.4: na początku rundy wszystkie boty chcą drogę naraz
                return None                       # – ten poczeka chwilę na swoją kolej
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
        self.server = server
        self.level = getattr(server, "bot_level", DEFAULT_LEVEL)
        seen = self.visible_enemy(server)
        goal = self.ctf_goal(server) if server.ctf else None

        # ruch
        if goal:
            move_ang = self.ctf_move(server, goal, now)
        else:
            move_ang = self.dm_move(seen, now)
        self.heading = move_ang
        if move_ang is not None:
            # w walce (każdy na każdego) szybkość zależy od poziomu; w drodze i w CTF jak dawniej
            step = MOVE_SPEED * (self.run_speed if goal or not seen else by_level(self.level, *COMBAT_SPEED)) * dt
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
