"""Wyniki graczy i skuteczność (0.2.3.0) – do wyrównywania drużyn co kilka meczów.

Plik statystyki.json leży obok serwer.cfg. Dla każdego nicku są w nim ostatnie KEEP_MATCHES dokończonych meczów:
kiedy, jaki tryb, ile sekund gracz grał, fragi, zgony i przechwycone flagi. Boty mają wspólny wynik dla każdego poziomu.

Skuteczność 1.0 to średnia serwera, 2.0 – dwa razy lepiej. Kto zagrał mało (mniej niż MIN_MATCHES meczów albo MIN_TIME s),
dostaje średnią.
"""
import itertools
import json
import os
import random
import time

from common import MODE_CTF

FILE_NAME = "statystyki.json"
KEEP_MATCHES = 20            # tyle ostatnich meczów pamiętamy dla każdego nicku
KEEP_PLAYERS = 500           # tyle nicków; najdawniej widziane wypadają z pliku
MIN_MATCHES, MIN_TIME = 3, 300.0   # mniej meczów albo sekund gry = za mało, żeby ocenić gracza
MATCH_TIME = 30.0            # kto grał krócej w danym meczu, temu się on nie liczy
BEST = 3.0                   # najwyżej tyle razy lepiej od średniej (jeden rekord nie przeważy wszystkiego)
# waga: fragi na minutę, fragi do zgonów, flagi na minutę
WEIGHTS_CTF, WEIGHTS_FRAGS = (0.4, 0.3, 0.3), (0.6, 0.4, 0.0)
EVEN = 0.1                   # drużyny różniące się siłą najwyżej o tyle (część siły drużyny) są wystarczająco równe
ALL_SPLITS = 14              # do tylu ludzi sprawdzamy każdy podział, przy większej liczbie – do FEW_MOVES przeniesień
FEW_MOVES = 4


def _match(row):
    """Mecz z pliku: [data, tryb, sekundy, fragi, zgony, flagi]; None, gdy ktoś zepsuł wpis."""
    if not isinstance(row, list) or len(row) != 6 or not isinstance(row[0], str) or not isinstance(row[1], str):
        return None
    if not all(type(v) in (int, float) and 0 <= v < 1e6 for v in row[2:]):     # odrzuca też NaN
        return None
    return row


class PlayerStats:
    """Wyniki graczy. path=None – tylko w pamięci."""

    def __init__(self, path=None):
        self.path = path
        self.players = {}        # klucz nicku -> {"nick": …, "mecze": […]}, ostatnio grający na końcu
        self.bots = {}           # poziom botów (napis) -> to samo
        self.since = 0           # ile meczów minęło od ostatniego wyrównania drużyn
        if path is not None and os.path.exists(path):
            self._load()

    def _load(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
            groups = [data[name] for name in ("gracze", "boty")]
            for target, group in zip((self.players, self.bots), groups):
                for key, entry in group.items():
                    matches = [m for m in map(_match, entry["mecze"]) if m is not None][-KEEP_MATCHES:]
                    if matches:
                        target[key] = {"nick": str(entry["nick"]), "mecze": matches}
            since = data.get("od_wyrownania", 0)
            self.since = since if type(since) is int and since >= 0 else 0
        except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError) as exc:
            self.players, self.bots, self.since = {}, {}, 0
            print(f"Nie da się przeczytać {self.path} ({exc}) – wyniki graczy liczę od nowa.", flush=True)
            try:
                os.replace(self.path, self.path + ".zepsute")     # do obejrzenia; nowy zapis go nie nadpisze
            except OSError:
                pass

    def save(self):
        if self.path is None:
            return

        def lines(group):                                    # każdy nick w osobnej linii: krótko, a da się przeczytać
            return "{\n" + ",\n".join(json.dumps(key, ensure_ascii=False) + ": " + json.dumps(entry, ensure_ascii=False)
                                      for key, entry in group.items()) + "\n}"
        tmp = self.path + ".tmp"
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(f'{{"od_wyrownania": {self.since},\n"gracze": {lines(self.players)},\n"boty": {lines(self.bots)}}}\n')
            os.replace(tmp, self.path)
        except OSError as exc:
            print("Nie udało się zapisać wyników graczy:", exc)

    def add_match(self, mode, humans, bots, bot_level):
        """Dokończony mecz. humans: [(klucz, nick, sekundy, fragi, zgony, flagi)], bots: [(sekundy, fragi, zgony, flagi)]."""
        today = time.strftime("%Y-%m-%d")
        humans = [h for h in humans if h[2] >= MATCH_TIME]
        if not humans:
            return
        for key, nick, seconds, *result in humans:
            entry = self.players.pop(key, None) or {"nick": nick, "mecze": []}
            entry["nick"] = nick
            entry["mecze"] = (entry["mecze"] + [[today, mode, round(seconds), *result]])[-KEEP_MATCHES:]
            self.players[key] = entry                       # na koniec: grał ostatnio
        while len(self.players) > KEEP_PLAYERS:
            del self.players[next(iter(self.players))]
        if bots:
            entry = self.bots.setdefault(str(bot_level), {"nick": f"boty, poziom {bot_level}", "mecze": []})
            total = [sum(values) for values in zip(*bots)]
            entry["mecze"] = (entry["mecze"] + [[today, mode, round(total[0]), *total[1:]]])[-KEEP_MATCHES:]
        self.since += 1
        self.save()

    def balanced(self):
        """Drużyny właśnie zostały wyrównane – liczymy mecze od nowa."""
        self.since = 0
        self.save()

    @staticmethod
    def _rates(entry, last):
        """(fragi na minutę, fragi do zgonów, flagi na minutę trybu flag albo None) z ostatnich meczów;
        None = zagrał za mało."""
        matches = entry["mecze"][-last:]
        seconds = sum(m[2] for m in matches)
        if len(matches) < MIN_MATCHES or seconds < MIN_TIME:
            return None
        frags, deaths = sum(m[3] for m in matches), sum(m[4] for m in matches)
        ctf = [m for m in matches if m[1] == MODE_CTF]
        ctf_seconds = sum(m[2] for m in ctf)
        flags = sum(m[5] for m in ctf) * 60 / ctf_seconds if ctf_seconds else None
        return frags * 60 / seconds, (frags + 1) / (deaths + 1), flags

    def skills(self, keys, bot_level, mode, last):
        """({klucz: skuteczność}, skuteczność bota) z ostatnich last meczów, do gry w trybie mode."""
        rated = [r for r in (self._rates(e, last) for e in self.players.values()) if r is not None]
        average = []
        for values in zip(*rated):
            known = [v for v in values if v is not None]
            average.append(sum(known) / len(known) if known else 0.0)
        weights = WEIGHTS_CTF if mode == MODE_CTF else WEIGHTS_FRAGS

        def skill(entry):
            rates = self._rates(entry, last) if entry else None
            if rates is None or not average:
                return 1.0
            return sum(w * (min(BEST, r / a) if r is not None and a > 0 else 1.0)
                       for w, r, a in zip(weights, rates, average))
        return {key: skill(self.players.get(key)) for key in keys}, skill(self.bots.get(str(bot_level)))


def split_teams(players, bots, bot_skill):
    """Podział ludzi na dwie drużyny o podobnej sile, przy którym jak najmniej osób zmienia drużynę.
    players: [(kto, drużyna teraz, skuteczność)]; bots – ile botów dopełni drużyny do równych.
    Ludzi jest po równo (różnica najwyżej 1). Zwraca (kto zmienia drużynę, ile botów w pierwszej drużynie, siła obu drużyn)."""
    before = {p[0]: p[1] for p in players}
    if len(players) > ALL_SPLITS:                            # dużo ludzi: najpierw równa liczebność, po jednej osobie
        while True:
            sides = [[p for p in players if p[1] == team] for team in (0, 1)]
            big = 0 if len(sides[0]) > len(sides[1]) else 1
            if len(sides[big]) - len(sides[1 - big]) <= 1:
                break
            gap = sum(p[2] for p in sides[big]) - sum(p[2] for p in sides[1 - big])
            pick = min(sides[big], key=lambda p: abs(gap - 2 * p[2]))
            players = [(p[0], 1 - big, p[2]) if p is pick else p for p in players]
    sides = [[p for p in players if p[1] == team] for team in (0, 1)]
    now = [sum(p[2] for p in side) for side in sides]
    count, total = len(players), len(players) + bots
    even = EVEN * (sum(now) + bots * bot_skill) / 2

    def strengths(size, first):
        """(siła pierwszej drużyny, siła drugiej, boty w pierwszej), gdy w pierwszej jest size ludzi o łącznej skuteczności
        first; z botami w lepszym z możliwych układów."""
        options = []
        for half in {total // 2, total - total // 2}:
            mine = max(0, min(bots, half - size))
            options.append((first + mine * bot_skill, sum(now) - first + (bots - mine) * bot_skill, mine))
        return min(options, key=lambda s: abs(s[0] - s[1]))

    found = []                                               # najlepszy podział dla każdej liczby przenosin
    for moves in range((count if count <= ALL_SPLITS else FEW_MOVES) + 1):
        best = None
        for out in range(moves + 1):                         # out osób z pierwszej drużyny, reszta z drugiej
            size = len(sides[0]) - out + (moves - out)
            if abs(2 * size - count) > 1 or out > len(sides[0]) or moves - out > len(sides[1]):
                continue
            for a in itertools.combinations(sides[0], out):
                left = now[0] - sum(p[2] for p in a)
                for b in itertools.combinations(sides[1], moves - out):
                    power = strengths(size, left + sum(p[2] for p in b))
                    rank = (abs(power[0] - power[1]), random.random())
                    if best is None or rank < best[0]:
                        best = (rank, a + b, power)
        if best is not None:
            found.append(best)
            if best[0][0] <= even:
                break
    limit = min(best[0][0] for best in found)
    limit = even if limit <= even else limit + even          # niezauważalnie lepszy podział nie jest wart przenosin
    _, moved, power = next(best for best in found if best[0][0] <= limit)
    after = {p[0]: p[1] for p in players} | {p[0]: 1 - p[1] for p in moved}
    return [who for who, team in after.items() if team != before[who]], power[2], power[:2]
