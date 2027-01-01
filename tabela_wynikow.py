"""Nazwa mapy i typ rozgrywki na starcie mapy (MapIntro) oraz tabela wyników pod Tab (ScoreBoard), od 0.4.0.5.

Importować dopiero po utworzeniu okna Ursiny (jak karta_serwerow i efekty).
"""
from panda3d.core import TextNode
from ursina import Entity, Text, camera, color, window

from common import MODE_BOMB, MODE_CTF, MODE_NAMES, TEAM_NAMES
from efekty import KOLOR_SHADER
from karta_serwerow import make_bold, show, write

INTRO_TIME = 5.0            # tyle sekund gry widać nazwę mapy (czas nie płynie, gdy zasłania ją menu)
ROWS_IN_COLUMN = 16         # „każdy na każdego”: więcej graczy niż tyle = dwie kolumny obok siebie


def text_width(t):
    """Szerokość napisu razem z jego skalą (Text.width jej nie liczy), w jednostkach rodzica."""
    node = TextNode("miara")
    node.setFont(t._font)
    return max((node.calcWidth(line) for line in t.text.split("\n")), default=0.0) * t.size * t.scale_x


class MapIntro(Entity):
    """Duża pogrubiona nazwa mapy, a pod nią typ rozgrywki."""
    NAME_SCALE, MODE_SCALE, WIDEST = 3.2, 1.9, 1.1

    def __init__(self, here):
        super().__init__(parent=camera.ui, y=0.3, z=-1, enabled=False)
        self.panel = Entity(parent=self, model="quad", color=color.rgba(0, 0, 0, 0.7), shader=KOLOR_SHADER, z=0.01)
        self.name_text = Text("", parent=self, y=0.022, origin=(0, 0), scale=self.NAME_SCALE, color=color.white)
        self.mode_text = Text("", parent=self, y=-0.042, origin=(0, 0), scale=self.MODE_SCALE,
                              color=color.rgb32(255, 215, 70))
        make_bold((self.name_text, self.mode_text), here)
        self.time_left = 0.0

    def start(self):
        self.time_left = INTRO_TIME

    def update_intro(self, dt, allowed, map_name, mode):
        """Co klatkę; allowed = nic nie zasłania gry (menu, wybór drużyny, tabela wyników)."""
        on = allowed and self.time_left > 0 and mode in MODE_NAMES
        if on:
            self.time_left -= dt
            if (map_name, mode) != getattr(self, "shown", None):
                self.shown = map_name, mode
                self.name_text.scale = self.NAME_SCALE
                write(self.name_text, map_name)
                write(self.mode_text, MODE_NAMES[mode])
                wide = text_width(self.name_text)
                if wide > self.WIDEST:                 # długa nazwa: mniejsze litery, ale cała na ekranie
                    self.name_text.scale = self.NAME_SCALE * self.WIDEST / wide
                self.panel.scale = (max(text_width(self.name_text), text_width(self.mode_text)) + 0.08, 0.15)
        show(on, self)


class Block(Entity):
    """Jedna lista misiów: nagłówek i kolumny. Każda kolumna to jeden napis, więc liczby stoją równo pod sobą."""
    WIDTH = 0.72
    SCALE = 1.25
    LINE = Text.size * SCALE * 1.0
    COLUMNS = (0.45, 0.555, 0.66)       # prawe krawędzie liczb
    THIRD = 0.06                        # trzy kolumny liczb: miejsce, żeby najdłuższy nick nie wszedł na pierwszą
    OUT_NOTE = 0.17                     # tryby rundowe: miejsce na „(odpadł)” za najdłuższym nickiem

    def __init__(self, parent):
        super().__init__(parent=parent)
        self.title = Text("", parent=self, origin=(-0.5, 0.5), scale=1.45)
        self.names = Text("", parent=self, origin=(-0.5, 0.5), scale=self.SCALE)
        self.numbers = [Text("", parent=self, x=x, origin=(0.5, 0.5), scale=self.SCALE) for x in self.COLUMNS]

    @staticmethod
    def names_text(rows):
        return "\n".join(["Miś"] + [r[0] for r in rows])

    def fill(self, title, title_color, rows, what, shift):
        write(self.title, title)
        self.title.color = title_color
        top = -0.05 if title else 0.0
        write(self.names, self.names_text(rows))
        self.names.y = top
        for i, t in enumerate(self.numbers):
            t.position = (self.COLUMNS[i] + shift, top)
            head = (what, "Fragi", "Zgony")[i]
            write(t, "\n".join([head] + [str(r[i + 1]) for r in rows]) if head else "")
        return -top + (len(rows) + 1) * self.LINE       # wysokość


class ScoreBoard(Entity):
    """Tabela pod Tab. Drużyny stoją obok siebie, a całość zmniejsza się, gdy nie mieści się na ekranie."""
    TOP, BOTTOM, MARGIN, GAP = 0.36, -0.37, 0.035, 0.05

    def __init__(self):
        super().__init__(parent=camera.ui, y=self.TOP, z=-2, enabled=False)
        self.panel = Entity(parent=self, model="quad", origin=(0, 0.5), color=color.rgba(0, 0, 0, 0.8),
                           shader=KOLOR_SHADER, z=0.01)
        self.head = Text("", parent=self, y=-self.MARGIN, origin=(0, 0.5), scale=1.4)
        self.blocks = [Block(self), Block(self)]

    def fill(self, map_name, mode, players, team_scores=None, team_colors=(), rounds=False):
        """team_scores: wynik obu drużyn albo None („każdy na każdego”); rounds: kto odpadł, czeka na następną rundę."""
        what = {MODE_CTF: "Flagi", MODE_BOMB: "Bomby"}.get(mode, "")
        key = (map_name, mode, team_scores and tuple(team_scores), rounds, window.aspect_ratio,
               tuple((p["n"], p.get("tm"), p.get("c", 0), p["s"], p["d"], p["al"] or not rounds) for p in players))
        if key == getattr(self, "shown", None):
            return
        self.shown = key
        write(self.head, f"Mapa: {map_name}   –   {MODE_NAMES.get(mode, '')}")

        def row(p):
            return p["n"] + ("  (odpadł)" if rounds and not p["al"] else ""), p.get("c", 0), p["s"], p["d"]
        order = sorted(players, key=lambda p: (-p.get("c", 0), -p["s"], p["d"]))
        if team_scores:
            lists = [(f"Misie {TEAM_NAMES[t].lower()}: {team_scores[t]}", team_colors[t],
                      [row(p) for p in order if p.get("tm") == t]) for t in (0, 1)]
        else:
            rows = [row(p) for p in order]
            half = len(rows) if len(rows) <= ROWS_IN_COLUMN else (len(rows) + 1) // 2
            lists = [("", color.white, part) for part in (rows[:half], rows[half:]) if part]
        shift = Block.OUT_NOTE if rounds else Block.THIRD if what else 0.0
        # 0.5.4.1: nick z dopiskiem „[VIP]” bywa dłuższy niż miejsce na niego
        for block, (_, _, rows) in zip(self.blocks, lists):
            write(block.names, block.names_text(rows))
            shift = max(shift, text_width(block.names) + 0.07 - Block.COLUMNS[0 if what else 1])
        step = Block.WIDTH + shift
        width = len(lists) * step + (len(lists) - 1) * self.GAP - (Block.WIDTH - Block.COLUMNS[-1])
        top = self.MARGIN + 0.075
        height = 0.0
        for i, block in enumerate(self.blocks):
            show(i < len(lists), block)
            if i < len(lists):
                block.position = (-width / 2 + i * (step + self.GAP), -top)
                height = max(height, block.fill(*lists[i], what, shift))
        width = max(width, text_width(self.head)) + 2 * self.MARGIN
        height += top + self.MARGIN
        self.panel.scale = (width, height)
        self.scale = min(1.0, (window.aspect_ratio - 0.04) / width, (self.TOP - self.BOTTOM) / height)
