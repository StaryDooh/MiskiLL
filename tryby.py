"""Zasady trybów gry Miśki LL (0.3.0.0: wyjęte z server.py).

Każdy tryb to jedna klasa. Serwer (GameServer) zajmuje się tym, co wspólne – graczami, ruchem, strzałami, bronią, głosowaniem –
a o zasady pyta obiekt GameServer.rules:

  begin()              początek meczu (wyniki są już wyzerowane): misie na start
  enter(p)             miś wchodzi do gry (nowy gracz, bot, zmiana drużyny, pobrana mapa)
  can_respawn(p)       czy zabity miś może się teraz odrodzić
  open                 czy można teraz dokładać misie do gry i przesuwać boty między drużynami
  frozen, fighting     czy misie stoją (odliczanie) i czy strzały ranią
  killed(kto, kogo)    fragi: punkty i ewentualny koniec meczu
  lost(p)              miś zginął, wyszedł albo zmienił drużynę: upuszcza to, co niósł
  carriers()           kto coś niesie (takich misiów nie przenosimy bez potrzeby)
  tick(now)            raz na tick
  state(msg, now)      dopisuje do stanu gry to, co gry mają narysować

Nowy tryb = nowa klasa w tym pliku, wpis w RULES oraz stała, nazwa i miejsce w TEAMPLAY_MODES / ROUND_MODES / MAP_MODES w common.py.
Czego tryb wymaga od mapy, sprawdza mapa.problems, a zadania botów są w ai.py.
"""
import math
import random

from common import (BOMB_DEFUSE_TIME, BOMB_PLANT_TIME, BOMB_REACH, FLAG_RETURN_TIME, FLAG_TOUCH, HIVES, MODE_BOMB,
                    MODE_CTF, MODE_DM, MODE_TDM, ROUND_COUNTDOWN, ROUND_MODES, ROUND_PAUSE, ROUND_TIME, TEAMPLAY_MODES,
                    TEAM_BROWN, TEAM_NAMES, TEAM_POLAR, WORK_MOVE)

FLAG_REACH_Z = 1.2         # flagę albo bombę podnosi miś stojący na tym samym piętrze (nie przez strop)
JOIN_WAIT = 20.0           # pierwsza runda czeka najwyżej tyle s na graczy, którzy pobierają mapę albo wybierają drużynę
JOIN_COUNTDOWN = 3.0       # ...a gdy już są, odliczanie trwa jeszcze co najmniej tyle


def count_word(n, one, few, many):
    """Liczba ze słowem w dobrej formie: 1 frag, 2 fragi, 5 fragów."""
    word = one if n == 1 else few if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14 else many
    return f"{n} {word}"


class Mode:
    """Wspólne zachowanie trybów z odradzaniem."""
    id = MODE_DM
    frozen = False
    open = True
    flags = {}                 # drużyna -> Flag (tylko tryb flag)

    def __init__(self, game):
        self.game = game

    @property
    def fighting(self):
        return not self.game.round_over

    @property
    def limit(self):
        """Ile punktów (flag, fragów, rund) wygrywa mecz."""
        return self.game.limits[self.id]

    def begin(self):
        for p in self.game.players.values():
            if not p.away:
                self.game.respawn(p)
        self.game.add_event("Nowa runda!")

    def enter(self, p):
        self.game.respawn(p)

    def can_respawn(self, p):
        return True

    def killed(self, shooter, victim):
        pass

    def lost(self, p):
        pass

    def carriers(self):
        return set()

    def working(self, p):
        """Czy miś ma zajęte łapy (podkłada albo rozbraja bombę) i nie może strzelać."""
        return False

    def tick(self, now):
        pass

    def state(self, msg, now):
        if self.id in TEAMPLAY_MODES:
            msg.update({"ts": self.game.team_score, "lim": self.limit, "win": self.game.winner})
        else:
            msg["flim"] = self.limit


class DmMode(Mode):
    """Każdy na każdego: wygrywa miś, który pierwszy zdobędzie limit fragów."""

    def killed(self, shooter, victim):
        if shooter.score >= self.limit:
            self.game.end_round(f"{shooter.shown} wygrywa rundę! ({count_word(shooter.score, 'frag', 'fragi', 'fragów')})")


class TdmMode(Mode):
    """Walka drużynowa: frag to punkt całej drużyny."""
    id = MODE_TDM

    def killed(self, shooter, victim):
        score = self.game.team_score
        score[shooter.team] += 1
        if score[shooter.team] >= self.limit:
            self.game.end_round(f"Misie {TEAM_NAMES[shooter.team].lower()} wygrywają rundę! ({score[0]}:{score[1]})", shooter.team)


# --- Przechwytywanie flagi --------------------------------------------------
class Flag:
    """Flaga drużyny: w bazie, niesiona przez misia przeciwników albo porzucona."""
    AT_BASE, CARRIED, DROPPED = "base", "carried", "dropped"

    def __init__(self, team, base):
        self.team = team
        self.base = base           # (x, y, z) bazy na mapie
        self.reset()

    def reset(self):
        self.state = Flag.AT_BASE
        self.x, self.y, self.z = self.base
        self.carrier = None
        self.dropped_at = 0.0

    def to_dict(self):
        return {"t": self.team, "st": self.state, "x": round(self.x, 2), "y": round(self.y, 2),
                "z": round(self.z, 2), "c": self.carrier.id if self.carrier else 0}


class CtfMode(Mode):
    """Przechwytywanie flagi."""
    id = MODE_CTF

    def __init__(self, game):
        super().__init__(game)
        self.flags = {team: Flag(team, game.map.flag_bases.get(team, (0.5, 0.5, 0.0))) for team in (TEAM_BROWN, TEAM_POLAR)}

    def begin(self):
        for flag in self.flags.values():
            flag.reset()
        super().begin()

    def lost(self, p):
        """Niesiona flaga zostaje na ziemi."""
        for flag in self.flags.values():
            if flag.carrier is p:
                flag.state = Flag.DROPPED
                flag.carrier = None
                flag.x, flag.y = p.x, p.y
                flag.z = self.game.map.ground_height(p.x, p.y, p.z)     # spada na podłogę pod misiem
                flag.dropped_at = self.game.clock()
                self.game.add_event(f"{p.shown} gubi flagę drużyny {TEAM_NAMES[flag.team]}")

    def carriers(self):
        return {f.carrier for f in self.flags.values() if f.carrier}

    def tick(self, now):
        game = self.game
        if game.round_over:
            return
        for flag in self.flags.values():
            if flag.state == Flag.CARRIED:
                flag.x, flag.y, flag.z = flag.carrier.x, flag.carrier.y, flag.carrier.z
            elif flag.state == Flag.DROPPED and now - flag.dropped_at > FLAG_RETURN_TIME:
                flag.reset()
                game.add_event(f"Flaga drużyny {TEAM_NAMES[flag.team]} wraca do bazy")
        for p in game.players.values():
            if not p.alive:
                continue
            for flag in self.flags.values():
                near = math.hypot(p.x - flag.x, p.y - flag.y) < FLAG_TOUCH and abs(p.z - flag.z) < FLAG_REACH_Z
                if flag.team != p.team:
                    if near and flag.state in (Flag.AT_BASE, Flag.DROPPED):
                        flag.state, flag.carrier = Flag.CARRIED, p
                        game.add_event(f"{p.shown} porywa flagę drużyny {TEAM_NAMES[flag.team]}!")
                elif near and flag.state == Flag.DROPPED:
                    flag.reset()
                    game.add_event(f"{p.shown} odzyskuje flagę drużyny {TEAM_NAMES[flag.team]}")
            # przechwycenie: niesie flagę wroga, stoi przy swojej bazie, a jego flaga jest w bazie
            own = self.flags[p.team]
            enemy = self.flags[1 - p.team]
            if enemy.carrier is p and own.state == Flag.AT_BASE and \
                    math.hypot(p.x - own.x, p.y - own.y) < FLAG_TOUCH and abs(p.z - own.z) < FLAG_REACH_Z:
                enemy.reset()
                p.captures += 1
                score = game.team_score
                score[p.team] += 1
                game.add_event(f"{p.shown} zdobywa punkt dla drużyny {TEAM_NAMES[p.team]}! ({score[0]}:{score[1]})")
                if score[p.team] >= self.limit:
                    game.end_round(f"Misie {TEAM_NAMES[p.team].lower()} wygrywają rundę!", p.team)
                    return

    def state(self, msg, now):
        super().state(msg, now)
        msg["fl"] = [f.to_dict() for f in self.flags.values()]


# --- Tryby rundowe ------------------------------------------------------------
class RoundMode(Mode):
    """Mecz z krótkich rund bez odradzania. Stany rundy (stage):

      "wait"   w jednej z drużyn nie ma nikogo: misie chodzą po mapie i czekają na przeciwników,
      "start"  odliczanie: wszyscy stoją na startach, można jeszcze dołączyć,
      "play"   walka; kto zginie albo dołączy teraz, ogląda kolegów do następnej rundy,
      "pause"  napis, kto wygrał rundę; strzały już nie ranią.

    Drużyny i boty są wyrównywane tylko przed rundą. Mecz wygrywa drużyna, która pierwsza wygra limit rund."""

    def __init__(self, game):
        super().__init__(game)
        self.stage = "wait"
        self.until = 0.0           # koniec obecnego stanu
        self.started = 0.0         # początek odliczania
        self.number = 0            # numer rundy w meczu
        self.winner = -1           # kto wygrał ostatnią rundę (-1 = runda trwa)
        self.text = ""             # napis po rundzie
        self.bots_until = None     # kiedy odpadną boty, bo w rundzie nie ma już ludzi (None = ktoś jeszcze gra)
        self.frags = [0, 0]        # fragi drużyn w tej rundzie

    @property
    def frozen(self):
        return self.stage == "start" and not self.game.round_over

    @property
    def open(self):
        return self.stage in ("wait", "start") or self.game.round_over

    @property
    def fighting(self):
        return self.stage == "play" and not self.game.round_over

    def begin(self):
        self.number, self.stage = 0, "wait"
        for p in self.game.players.values():
            if not p.away:
                self.game.respawn(p)

    def enter(self, p):
        game = self.game
        if self.open:
            game.respawn(p)
            return
        game.bench(p)
        if self.stage == "play" and not p.is_bot and not any(o is not p and not o.away for o in game.humans()):
            self.number -= 1                       # grały same boty: człowiek nie musi czekać na koniec ich rundy
            self.start_round(game.clock())

    def can_respawn(self, p):
        return self.stage in ("wait", "start") and not self.game.round_over

    def team_sizes(self, alive=False):
        counts = [0, 0]
        for p in self.game.players.values():
            if not p.away and (p.alive or not alive):
                counts[p.team] += 1
        return counts

    def start_round(self, now):
        game = self.game
        self.stage, self.started, self.until = "start", now, now + ROUND_COUNTDOWN
        self.number += 1
        self.winner, self.text, self.bots_until, self.frags = -1, "", None, [0, 0]
        game.clear_floor()
        game.balance_now()
        for p in game.players.values():
            if not p.away:
                game.respawn(p)
        self.prepare()
        game.add_event(f"Runda {self.number}")

    def prepare(self):
        """Początek odliczania: to, co tryb rozstawia przed rundą."""

    def finish(self, team, text):
        """Koniec rundy: team – kto wygrał."""
        game = self.game
        self.stage, self.until = "pause", game.clock() + ROUND_PAUSE
        self.winner, self.text = team, text
        game.add_event(text)
        score = game.team_score
        score[team] += 1
        if score[team] >= self.limit:
            game.end_round(f"Misie {TEAM_NAMES[team].lower()} wygrywają mecz! ({score[0]}:{score[1]})", team)

    def tick(self, now):
        game = self.game
        if game.round_over:
            return
        if 0 in self.team_sizes():
            if self.stage != "wait":
                self.stage = "wait"
                game.clear_floor()
                self.prepare()
            game.balance_now()                     # ktoś wyszedł: drugą drużynę uzupełniają boty albo ludzie
            if 0 in self.team_sizes():
                return
        if self.stage == "wait":
            self.start_round(now)
        elif self.stage == "start":
            if self.number == 1 and now < self.started + JOIN_WAIT and any(p.away for p in game.humans()):
                self.until = max(self.until, now + JOIN_COUNTDOWN)
            if now >= self.until:
                self.stage, self.until = "play", now + ROUND_TIME
        elif self.stage == "play":
            self.play(now)
        elif now >= self.until:
            self.start_round(now)

    def killed(self, shooter, victim):
        self.frags[shooter.team] += 1

    def bots_time_up(self, now):
        """0.3.0.5: czy minęło game.bots_alone sekund, odkąd odpadł ostatni człowiek w rundzie (wtedy odpadają i boty).
        Na serwerze bez ludzi nie liczy (tam i tak gra jest wstrzymana)."""
        game = self.game
        people = [p for p in game.humans() if not p.away]
        if not people or any(p.alive for p in people):
            self.bots_until = None
            return False
        if self.bots_until is None:
            self.bots_until = now + game.bots_alone
            game.add_event(f"Zostały same boty – grają jeszcze {game.bots_alone} s")
        return now >= self.bots_until

    def end_bots(self, defenders):
        """Czas botów minął: wszystkie odpadają, a rundę wygrywa drużyna z większą liczbą fragów w tej rundzie (remis = obrona)."""
        for p in self.game.players.values():
            if p.alive and not p.away:
                self.game.knock_out(p)
        brown, polar = self.frags
        team = defenders if brown == polar else TEAM_BROWN if brown > polar else TEAM_POLAR
        why = "Remis we fragach, więc wygrywa obrona" if brown == polar else "Więcej fragów w rundzie"
        whose = "brunatnych" if team == TEAM_BROWN else "polarnych"
        self.finish(team, f"Boty odpadły. {why} ({brown}:{polar}) – punkt dla misiów {whose}!")

    def play(self, now):
        raise NotImplementedError

    def state(self, msg, now):
        super().state(msg, now)
        msg["r"] = {"s": self.stage, "n": self.number, "t": 0 if self.stage == "wait" else round(max(0.0, self.until - now), 1),
                    "al": self.team_sizes(alive=True), "w": self.winner, "x": self.text}


class Bomb:
    """Bomba: niesiona przez misia, porzucona, podłożona przy ulu albo już wybuchła / rozbrojona."""
    CARRIED, DROPPED, PLANTED, BOOM, DEFUSED = "carried", "dropped", "planted", "boom", "defused"

    def __init__(self, carrier):
        self.state, self.carrier = Bomb.CARRIED, carrier
        self.x, self.y, self.z = carrier.x, carrier.y, carrier.z
        self.hive = -1             # numer ula (GameMap.hives), przy którym leży podłożona bomba

    def near(self, p, reach):
        return math.hypot(p.x - self.x, p.y - self.y) <= reach and abs(p.z - self.z) < FLAG_REACH_Z


class BombMode(RoundMode):
    """Podkładanie bomby: jedna drużyna ma bombę i podkłada ją przy ulu A albo B, druga broni uli. Co rundę zamiana ról.

    Atak wygrywa, gdy bomba wybuchnie albo zabraknie obrońców; obrona – gdy rozbroi bombę, gdy skończy się czas na jej
    podłożenie albo gdy przed podłożeniem zabraknie atakujących. Gdy boty zostaną bez ludzi, po bots_alone sekundach też
    odpadają i liczą się fragi – chyba że bomba jest podłożona albo ktoś ją właśnie podkłada. Podkładanie i rozbrajanie: trzymać E i nie odchodzić."""
    id = MODE_BOMB

    def __init__(self, game):
        super().__init__(game)
        self.bomb = None
        self.attackers = TEAM_BROWN
        self.works = {}            # id misia -> (od kiedy, x, y): kto podkłada albo rozbraja
        self.target = 0            # numer ula, na który w tej rundzie idą boty

    def begin(self):
        self.attackers = random.choice((TEAM_BROWN, TEAM_POLAR))   # kto zaczyna mecz atakiem (start_round zamieni)
        super().begin()

    def start_round(self, now):
        if self.stage != "play":                   # runda przerwana dla nowego gracza zostaje z tymi samymi rolami
            self.attackers = 1 - self.attackers
        super().start_round(now)

    def prepare(self):
        self.works = {}
        self.target = random.randrange(len(HIVES))
        team = [p for p in self.game.players.values() if p.team == self.attackers and p.alive]
        self.bomb = Bomb(random.choice(team)) if self.stage == "start" and team else None

    def lost(self, p):
        self.works.pop(p.id, None)
        bomb = self.bomb
        if bomb is not None and bomb.carrier is p:
            bomb.state, bomb.carrier = Bomb.DROPPED, None
            bomb.x, bomb.y, bomb.z = p.x, p.y, self.game.map.ground_height(p.x, p.y, p.z)
            if self.stage in ("start", "play"):
                self.game.add_event(f"{p.shown} gubi bombę!")

    def carriers(self):
        return {self.bomb.carrier} if self.bomb is not None and self.bomb.carrier else set()

    def working(self, p):
        return p.id in self.works

    def hive_near(self, p):
        """Numer ula, przy którym stoi miś, albo None."""
        for i, (x, y, z, _) in enumerate(self.game.map.hives):
            if math.hypot(p.x - x, p.y - y) <= BOMB_REACH and abs(p.z - z) < FLAG_REACH_Z:
                return i
        return None

    def can_work(self, p):
        """Czy miś może teraz podkładać (niesie bombę i stoi przy ulu) albo rozbrajać (obrońca przy podłożonej bombie)."""
        bomb = self.bomb
        if bomb is None or not p.alive:
            return False
        if bomb.state == Bomb.CARRIED:
            return bomb.carrier is p and self.hive_near(p) is not None
        return bomb.state == Bomb.PLANTED and p.team != self.attackers and bomb.near(p, BOMB_REACH)

    def update_works(self, now):
        """Kto trzyma E i jak długo. Odejście, puszczenie klawisza albo śmierć = praca od nowa."""
        for p in self.game.players.values():
            work = self.works.get(p.id)
            if not p.using or not self.can_work(p) or work and math.hypot(p.x - work[1], p.y - work[2]) > WORK_MOVE:
                self.works.pop(p.id, None)
            elif work is None:
                self.works[p.id] = (now, p.x, p.y)

    def play(self, now):
        game, bomb, defenders = self.game, self.bomb, 1 - self.attackers
        if bomb.state == Bomb.CARRIED:
            bomb.x, bomb.y, bomb.z = bomb.carrier.x, bomb.carrier.y, bomb.carrier.z
        elif bomb.state == Bomb.DROPPED:
            near = [p for p in game.players.values() if p.alive and p.team == self.attackers and bomb.near(p, FLAG_TOUCH)]
            if near:
                bomb.state, bomb.carrier = Bomb.CARRIED, near[0]
                game.add_event(f"{near[0].shown} podnosi bombę")
        self.update_works(now)
        done = [p for p in game.players.values() if p.id in self.works and now - self.works[p.id][0] >= self.work_time]
        if done:
            p = done[0]
            p.captures += 1
            self.works = {}
            if bomb.state == Bomb.PLANTED:
                bomb.state = Bomb.DEFUSED
                self.finish(defenders, f"{p.shown} rozbraja bombę! Ule uratowane")
                return
            bomb.state, bomb.carrier, bomb.hive = Bomb.PLANTED, None, self.hive_near(p)
            bomb.x, bomb.y, bomb.z = p.x, p.y, game.map.ground_height(p.x, p.y, p.z)
            self.until = now + game.bomb_fuse
            game.add_event(f"{p.shown} podkłada bombę przy ulu {self.hive_name(bomb.hive)}!")
        alive = self.team_sizes(alive=True)
        planted = bomb.state == Bomb.PLANTED
        if not alive[self.attackers] and not planted:
            self.finish(defenders, f"Nie ma już komu podłożyć bomby – rundę wygrywają misie {TEAM_NAMES[defenders].lower()}!")
        elif not alive[defenders]:
            self.finish(self.attackers, f"Ule bez obrońców – rundę wygrywają misie {TEAM_NAMES[self.attackers].lower()}!")
        elif now >= self.until and planted:
            bomb.state = Bomb.BOOM
            self.finish(self.attackers, f"Bomba wybuchła przy ulu {self.hive_name(bomb.hive)} – "
                                        f"rundę wygrywają misie {TEAM_NAMES[self.attackers].lower()}!")
        elif now >= self.until:
            self.finish(defenders, f"Koniec czasu – ule obronione! Rundę wygrywają misie {TEAM_NAMES[defenders].lower()}!")
        elif not planted and self.bots_time_up(now) and not self.works:   # podkładana albo podłożona bomba: czekamy, co z nią będzie
            self.end_bots(defenders)

    @property
    def work_time(self):
        return BOMB_DEFUSE_TIME if self.bomb is not None and self.bomb.state == Bomb.PLANTED else BOMB_PLANT_TIME

    def hive_name(self, i):
        return HIVES[self.game.map.hives[i][3]]

    def state(self, msg, now):
        super().state(msg, now)
        bomb = self.bomb
        msg["r"]["at"] = self.attackers
        if bomb is not None:
            msg["b"] = {"st": bomb.state, "x": round(bomb.x, 2), "y": round(bomb.y, 2), "z": round(bomb.z, 2),
                        "c": bomb.carrier.id if bomb.carrier else 0, "h": bomb.hive,
                        "w": [[pid, round(min(1.0, (now - work[0]) / self.work_time), 2)] for pid, work in self.works.items()]}


RULES = {mode.id: mode for mode in (DmMode, TdmMode, CtfMode, BombMode)}
assert all(issubclass(RULES[mode], RoundMode) for mode in ROUND_MODES)
