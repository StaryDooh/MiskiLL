"""Wiadomości w czasie gry (0.3.0.27): klawisz T otwiera na dole pasek, Enter wysyła wiadomość do wszystkich graczy.

Wiadomość idzie do serwera, a on rozsyła ją wszystkim, także nadawcy: własny wpis na ekranie znaczy, że dotarła.
Importuje Ursinę, więc client.py wczytuje ten plik dopiero w run_game.
"""
import secrets
from collections import deque

from ursina import Entity, Text, camera, color

from common import CHAT_LIMIT, chat_text, clock
from efekty import KOLOR_SHADER

KEY = "t"
SHOWN_FOR = 8.0                  # tyle sekund wiadomość jest na ekranie
ROWS = 4                         # najwyżej tyle linii naraz
SEND_EVERY, GIVE_UP = 0.3, 3.0   # UDP gubi pakiety: powtarzamy co tyle sekund, aż serwer potwierdzi, ale nie dłużej
WAITING = 3                      # tyle wiadomości może czekać na potwierdzenie
WIDTH, LEFT, BAR_Y, ROW_HEIGHT, SCALE = 1.06, -0.53, -0.393, 0.03, 1.1
MARGIN = 0.012
NAME_COLOR, NOTE_COLOR = color.rgb32(255, 215, 90), color.rgb32(255, 150, 130)
PROMPT = "Do wszystkich: "


def width(text):
    return Text.get_width(text) * SCALE if text else 0.0


def split(text, first, room):
    """Tekst w liniach, które mieszczą się na ekranie: pierwsza ma szerokość first, dalsze room. Długie słowo jest łamane."""
    lines, line, left = [], "", first
    for word in text.split(" "):
        joined = f"{line} {word}" if line else word
        if width(joined) <= left:
            line = joined
            continue
        if line:
            lines.append(line)
            line, left = "", room
        for ch in word:
            if line and width(line + ch) > left:
                lines.append(line)
                line, left = "", room
            line += ch
    return lines + [line]


class Chat(Entity):
    """send(msg) wysyła pakiet do serwera."""

    def __init__(self, send):
        super().__init__(parent=camera.ui, z=-2)
        self.send = send
        self.opened, self.swallow = False, 0.0
        self.text, self.at = "", 0                # wpisywana wiadomość i miejsce kursora
        self.number = secrets.randbelow(10 ** 8)  # numery wiadomości: po nich serwer poznaje powtórki
        self.waiting = deque()                    # [numer, tekst, kiedy pierwszy raz wysłana, kiedy wysłać znowu]
        self.known = False                        # czy ten serwer umie przekazywać wiadomości
        self.seen = deque(maxlen=50)              # numery pokazanych wiadomości (serwer wysyła każdą kilka razy)
        self.lines = []                           # (kiedy zniknie, nick, kolor nicku, tekst)
        self.bar = Entity(parent=self, enabled=False)
        Entity(parent=self.bar, model="quad", color=color.rgba(0, 0, 0, 0.75), shader=KOLOR_SHADER,
               origin=(-0.5, 0), scale=(WIDTH, 0.042), position=(LEFT, BAR_Y, 0.02))
        Text(PROMPT, parent=self.bar, position=(LEFT + MARGIN, BAR_Y), origin=(-0.5, 0), scale=SCALE, color=NAME_COLOR)
        self.typed_x = LEFT + MARGIN + width(PROMPT + ".")
        self.typed = Text("", parent=self.bar, position=(self.typed_x, BAR_Y), origin=(-0.5, 0), scale=SCALE)
        self.typed_shown = ""
        self.backs = [Entity(parent=self, model="quad", color=color.rgba(0, 0, 0, 0.5), shader=KOLOR_SHADER,
                             origin=(-0.5, 0), z=0.01, enabled=False) for _ in range(ROWS)]
        self.names = [Text("", parent=self, origin=(-0.5, 0), scale=SCALE) for _ in range(ROWS)]
        self.texts = [Text("", parent=self, origin=(-0.5, 0), scale=SCALE) for _ in range(ROWS)]
        self.rows_shown = None

    # --- pasek wpisywania ---
    def open(self):
        self.opened, self.swallow = True, clock() + 0.3
        self.text, self.at = "", 0

    def close(self):
        self.opened = False

    def reset(self):
        """Inny serwer albo ten sam uruchomiony od nowa."""
        self.close()
        self.waiting.clear()
        self.seen.clear()
        self.lines, self.known = [], False

    def text_input(self, char):
        if not self.opened:
            return
        swallow, self.swallow = clock() < self.swallow and char in "tT", 0.0
        if swallow:                               # klawisz T, który otworzył pasek, przychodzi też jako litera
            return
        if char.isprintable() and char not in "<>" and len(self.text) < CHAT_LIMIT:
            self.text = self.text[:self.at] + char + self.text[self.at:]
            self.at += 1

    def key(self, key):
        """Klawisze poza literami."""
        key = key.removesuffix(" hold")
        if key == "escape":
            self.close()
        elif key == "enter":
            self.submit()
        elif key == "backspace" and self.at:
            self.text, self.at = self.text[:self.at - 1] + self.text[self.at:], self.at - 1
        elif key == "delete":
            self.text = self.text[:self.at] + self.text[self.at + 1:]
        elif key in ("left arrow", "right arrow"):
            self.at = max(0, min(len(self.text), self.at + (1 if key == "right arrow" else -1)))
        elif key in ("home", "end"):
            self.at = 0 if key == "home" else len(self.text)

    def submit(self):
        text = chat_text(self.text)
        if text and len(self.waiting) >= WAITING:
            self.note("Poprzednie wiadomości jeszcze się wysyłają. Poczekaj chwilę.")
            return                                # wpisany tekst zostaje w pasku
        self.close()
        if text:
            self.number += 1
            self.waiting.append([self.number, text, None, 0.0])

    # --- serwer ---
    def answered(self, number, accepted):
        """Serwer potwierdził wiadomość albo jej nie przyjął, bo było ich za dużo."""
        self.known = True
        if self.waiting and self.waiting[0][0] == number:
            self.waiting.popleft()
            if not accepted:
                self.note("Za dużo wiadomości naraz. Poczekaj chwilę i napisz jeszcze raz.")

    def receive(self, number, name, colour, text):
        self.known = True
        if number in self.seen or not text:
            return
        self.seen.append(number)
        self.add(name + ":", colour or NAME_COLOR, text)

    def note(self, text):
        self.lines = [line for line in self.lines if line[2] != NOTE_COLOR]      # jeden komunikat wystarczy
        self.add("", NOTE_COLOR, text)

    def add(self, name, colour, text):
        until, room = clock() + SHOWN_FOR, WIDTH - 2 * MARGIN
        first = room - (width(name + ".") if name else 0.0)
        for i, line in enumerate(split(text, first, room)):
            self.lines.append((until, name if i == 0 else "", colour, line))
        self.lines = self.lines[-ROWS:]

    def update_chat(self, now, visible):
        """Co klatkę: wysyłanie, znikanie starych wiadomości i rysowanie."""
        if self.waiting:
            first = self.waiting[0]
            if first[2] is None:
                first[2] = now
            if now - first[2] > GIVE_UP:
                self.waiting.popleft()
                self.note("Wiadomość nie dotarła do serwera." if self.known else
                          "Ten serwer nie przekazuje wiadomości. Potrzebna jest wersja co najmniej 0.3.0.27.")
            elif now >= first[3]:
                first[3] = now + SEND_EVERY
                self.send({"t": "chat", "n": first[0], "x": first[1]})
        self.lines = [line for line in self.lines if now < line[0]]
        self.enabled = visible
        if not visible:
            return
        self.draw_rows()
        self.bar.enabled = self.opened
        if self.opened:
            self.draw_typed(now)

    # --- rysowanie (budowa napisu kosztuje, więc tylko po zmianie) ---
    def draw_rows(self):
        if self.rows_shown == self.lines:
            return
        self.rows_shown = list(self.lines)
        for i in range(ROWS):
            back, name, text = self.backs[i], self.names[i], self.texts[i]
            back.enabled = i < len(self.lines)
            if not back.enabled:
                name.text = text.text = ""
                continue
            _, who, colour, words = self.lines[i]
            y = BAR_Y + 0.038 + (len(self.lines) - 1 - i) * ROW_HEIGHT
            start = LEFT + MARGIN + (width(who + ".") if who else 0.0)
            name.text, name.color, name.position = who, colour, (LEFT + MARGIN, y)
            text.text, text.color, text.position = words, colour if colour == NOTE_COLOR else color.white, (start, y)
            back.position, back.scale = (LEFT, y, 0.01), (start - LEFT + width(words) + MARGIN, ROW_HEIGHT)

    def draw_typed(self, now):
        mark = "|" if int(now * 2) % 2 == 0 else " "
        room = LEFT + WIDTH - MARGIN - self.typed_x
        start = 0
        while width(self.text[start:self.at] + "|") > room:      # długa wiadomość przesuwa się razem z kursorem
            start += 1
        end = len(self.text)
        while end > self.at and width(self.text[start:self.at] + "|" + self.text[self.at:end]) > room:
            end -= 1
        shown = self.text[start:self.at] + mark + self.text[self.at:end]
        if shown != self.typed_shown:
            self.typed_shown = self.typed.text = shown
