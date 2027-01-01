"""Konsola administratora w grze (0.3.0.26): klawisz ~ (pod Esc) otwiera ją i zamyka, jak w innych strzelankach.

Komendy (kick, ban, map…) wykonuje serwer. Idą tym samym szyfrowanym połączeniem co okno „Serwer w internecie”
(zarzadzanie.call), więc działają z serwerem bez okna, który ma w serwer.cfg admin_login i admin_haslo.
Login i hasło są tylko w pamięci gry: znikają po jej zamknięciu, po komendzie logout i po zmianie serwera.
Na zaufanym komputerze komenda remember zapisuje je w pliku (sejf.py) i konsola loguje się sama; logout kasuje zapis (0.5.0.5).
Importuje Ursinę, więc client.py wczytuje ten plik dopiero w run_game.
"""
import queue
import threading

from ursina import Entity, Text, camera, color, held_keys

import sejf
import settings
from common import clock
from zarzadzanie import COMMAND_LIMIT, AdminError, call

KEY = "`"                        # klawisz ~ bez Shift
ROWS = 21                        # tyle linii widać naraz
KEPT = 500                       # tyle ostatnich linii można przewinąć
ROW_HEIGHT, TEXT_SCALE, MARGIN = 0.026, 0.8, 0.02
WHITE, GREY, YELLOW, RED = color.rgb32(235, 235, 235), color.rgb32(165, 165, 165), color.rgb32(255, 205, 90), color.rgb32(255, 130, 115)
LOGIN, PASSWORD, COMMAND = "Login administratora: ", "Hasło administratora: ", "> "
ASK_LOGIN = "Podaj login i hasło administratora (admin_login i admin_haslo z serwer.cfg)."
REMEMBER_HINT = "To zaufany komputer? Wpisz remember, a konsola będzie logować się sama."
HELLO = "Konsola administratora. Zamyka ją klawisz ~ albo Esc."
LOCAL_HELP = ("Tylko w tej konsoli:\n  clear                     czyści konsolę\n"
              "  remember                  zapamiętuje login i hasło na tym komputerze (tylko na zaufanym!)\n"
              "  logout                    zapomina login i hasło, także zapamiętane na tym komputerze\n"
              "Komenda quit działa tylko na komputerze z serwerem.")


def wrap(line, width):
    """Linia podzielona na kawałki, które mieszczą się na ekranie; dalsze są wcięte tak jak pierwszy i jeszcze trochę."""
    indent = " " * min(len(line) - len(line.lstrip()) + 4, width // 2)
    out = []
    while len(line) > width:
        cut = line.rfind(" ", len(indent) + 1, width + 1)
        cut = cut if cut > 0 else width
        out.append(line[:cut])
        line = indent + line[cut:].lstrip()
    return out + [line]


class GameConsole(Entity):
    """target() -> (adres, port) obecnego serwera albo None."""

    def __init__(self, target):
        super().__init__(parent=camera.ui, z=-8, enabled=False)
        self.target = target
        self.login = None                         # (serwer, login, hasło) po udanym logowaniu
        self.saved = None                         # logowanie z pliku, które właśnie sprawdza serwer
        self.refused = None                       # serwer, który odrzucił logowanie z pliku: nie próbujemy znowu (każda zła próba wydłuża przerwę)
        self.typed_login = ""                            # login wpisany przed chwilą, czekamy na hasło
        self.prompt = COMMAND
        self.text, self.at = "", 0                # wpisywana linia i miejsce kursora
        self.past, self.past_at = [], 0
        self.lines, self.scroll = [], 0           # [(tekst, kolor)]; scroll: o ile linii w górę
        self.results, self.busy = queue.Queue(), 0      # busy: numer trwającego polecenia, 0 = żadne
        self.number, self.opened = 0, 0.0
        self.panel = Entity(parent=self, model="quad", color=color.rgba(0.04, 0.04, 0.05, 0.93), z=1)
        font = Text.default_monospace_font
        self.letter = Text.get_width("a", font=font) * TEXT_SCALE
        self.rows = [Text("", parent=self, font=font, scale=TEXT_SCALE, origin=(-0.5, 0.5), start_tag="☾", end_tag="☽") for _ in range(ROWS + 1)]
        self.shown = [None] * (ROWS + 1)
        self.width = 0

    # --- otwieranie ---
    def open(self):
        self.enabled, self.opened = True, clock()
        height = ROW_HEIGHT * (ROWS + 1) + 3 * MARGIN
        self.width = max(30, int((camera.aspect_ratio - 2 * MARGIN) / self.letter) - 1)
        self.panel.scale, self.panel.y = (camera.aspect_ratio + 0.02, height), 0.5 - height / 2
        for i, row in enumerate(self.rows):
            row.x, row.y = -camera.aspect_ratio / 2 + MARGIN, 0.5 - MARGIN * (2 if i == ROWS else 1) - i * ROW_HEIGHT
        if not self.lines:
            self.say(HELLO, GREY)
        if not self.logged_in():
            self.start_login()
        self.draw()

    def close(self):
        """Wpisana do połowy linia (zwłaszcza hasło) nie czeka na następne otwarcie."""
        self.enabled = False
        self.ask(COMMAND)
        self.past_at = len(self.past)

    # --- logowanie ---
    def logged_in(self):
        """Hasło podane jednemu serwerowi nigdy nie idzie do innego."""
        if self.login is not None and self.login[0] != self.target():
            self.login = None
            self.say("To inny serwer niż poprzednio, więc zaloguj się od nowa.", GREY)
        return self.login is not None

    def ask(self, prompt):
        self.prompt, self.text, self.at = prompt, "", 0

    def ask_login(self):
        if self.busy:
            return
        if self.lines[-1:] != [(ASK_LOGIN, GREY)]:
            self.say(ASK_LOGIN, GREY)
        self.ask(LOGIN)

    def start_login(self):
        """Zapamiętanym loginem i hasłem, a gdy ich nie ma albo są nieaktualne, pytaniem."""
        if self.busy:
            return
        target = self.target()
        saved = sejf.console_login(target) if target and target != self.refused else None
        if saved is None:
            self.ask_login()
            return
        self.say(f"Loguję się jako „{saved[0]}” (zapamiętane na tym komputerze)…", GREY)
        self.saved = (target, *saved)
        self.send(self.saved, "stan")

    def remember(self):
        """Zapisuje obecne logowanie na tym komputerze."""
        try:
            sejf.remember_console(*self.login)
        except OSError as exc:
            self.say(f"Nie udało się zapamiętać loginu i hasła: {exc}", RED)
            return
        self.refused = None
        self.say("Login i hasło są zapamiętane na tym komputerze. Każdy, kto włączy tu grę na tym samym koncie, będzie administratorem. "
                 "Cofa to komenda logout.")

    def logout(self, target):
        self.login = self.refused = None
        try:
            saved = sejf.forget_console(target)
        except OSError as exc:
            self.say(f"Nie udało się skasować zapisanego loginu i hasła: {exc}. Skasuj sam plik {sejf.console_path()}", RED)
        else:
            self.say("Login i hasło są zapomniane" + (", także te zapisane na tym komputerze." if saved else "."))
        self.ask_login()

    def logged(self, login, answer):
        """Serwer przyjął login i hasło."""
        self.login = login
        self.say(f"Zalogowano. Serwer {answer.get('wersja')}: {answer.get('mapa')}, {str(answer.get('tryb')).lower()}. Listę komend pokazuje help.")
        if login is self.saved:
            return
        if self.refused == login[0]:              # ten komputer pamiętał stare dane, więc zapamiętuje nowe
            self.remember()
        else:
            self.say(REMEMBER_HINT, GREY)

    # --- wpisywanie ---
    def text_input(self, char):
        # ten sam klawisz, który otworzył konsolę, przychodzi też jako znak
        if self.enabled and not (char in "`~" and clock() - self.opened < 0.3):
            self.insert(char)

    def insert(self, text):
        text = "".join(ch for ch in text.replace("\n", " ") if ch.isprintable())
        text = text[:max(0, COMMAND_LIMIT - len(self.text))]
        self.text = self.text[:self.at] + text + self.text[self.at:]
        self.at += len(text)
        self.draw()

    def key(self, key):
        """Klawisze poza literami. Zamykaniem (~ i Esc) zajmuje się gra."""
        key = key.removesuffix(" hold")
        if key == "enter":
            self.enter()
        elif key == "backspace" and self.at:
            self.text, self.at = self.text[:self.at - 1] + self.text[self.at:], self.at - 1
        elif key == "delete":
            self.text = self.text[:self.at] + self.text[self.at + 1:]
        elif key in ("left arrow", "right arrow"):
            self.at = max(0, min(len(self.text), self.at + (1 if key == "right arrow" else -1)))
        elif key in ("home", "end"):
            self.at = 0 if key == "home" else len(self.text)
        elif key in ("up arrow", "down arrow") and self.prompt == COMMAND:
            self.past_at = max(0, min(len(self.past), self.past_at + (1 if key == "down arrow" else -1)))
            self.text = self.past[self.past_at] if self.past_at < len(self.past) else ""
            self.at = len(self.text)
        elif key in ("page up", "page down", "scroll up", "scroll down"):
            step = (ROWS - 2 if key.startswith("page") else 3) * (1 if key.endswith("up") else -1)
            self.scroll = max(0, min(len(self.lines) - ROWS, self.scroll + step))
        elif key == "v" and held_keys["control"] and not held_keys["alt"]:
            self.paste()
        else:
            return
        self.draw()

    def paste(self):
        try:
            import pyperclip
            self.insert(pyperclip.paste() or "")
        except Exception as exc:                  # noqa: BLE001 – np. Linux bez programu do schowka
            self.say(f"Nie da się wkleić ze schowka: {exc}".split("\n")[0], RED)

    def enter(self):
        text, prompt = self.text.strip(), self.prompt
        if self.busy or not text:
            return
        self.scroll = 0
        self.say(prompt + ("*" * 8 if prompt == PASSWORD else text), YELLOW)
        self.ask(COMMAND)
        if prompt == LOGIN:
            self.typed_login = settings.clean_password(text)
            self.ask(PASSWORD)
            return
        target = self.target()
        if target is None:
            self.say("Nie ma połączenia z serwerem.", RED)
            return
        if prompt == PASSWORD:
            self.say("Loguję się…", GREY)
            self.send((target, self.typed_login, text), "stan")
            return
        self.past = [line for line in self.past if line != text] + [text]
        self.past_at = len(self.past)
        word = text.casefold()
        if word in ("clear", "cls"):
            self.lines = []
        elif word == "logout":
            self.logout(target)
        elif not self.logged_in():
            self.start_login()
        elif word == "remember":
            self.remember()
        else:
            self.send(self.login, "komenda", linia=text)

    # --- serwer ---
    def send(self, login, command, **data):
        """Polecenie w osobnym wątku, żeby gra nie stała, gdy serwer nie odpowiada."""
        self.number += 1
        number = self.busy = self.number
        target, name, password = login

        def run():
            try:
                answer, error = call(*target, name, password, command, **data), ""
            except AdminError as exc:
                answer, error = None, str(exc)
            except Exception as exc:              # noqa: BLE001 – konsola nie może czekać bez końca
                answer, error = None, f"Nieoczekiwany błąd: {exc!r}"
            self.results.put((number, login, command, data, answer, error))
        threading.Thread(target=run, daemon=True).start()

    def forget(self):
        """Wychodzimy z tego serwera: odpowiedź na trwające polecenie już nas nie obchodzi."""
        self.busy, self.login = 0, None
        self.ask(COMMAND)

    def refresh(self):
        """Co klatkę: odpowiedzi serwera i mruganie kursora."""
        while not self.results.empty():
            number, login, command, data, answer, error = self.results.get_nowait()
            if number != self.busy:
                continue
            self.busy = 0
            if error:
                self.say(error, RED)
                if command == "stan":
                    if login is self.saved and error.startswith("Zły login"):
                        self.refused = login[0]
                        self.say("Zapamiętany login albo hasło już nie pasuje. Podaj nowe, a ten komputer je zapamięta.", GREY)
                    if error.startswith("Nie da się połączyć"):
                        self.say("Konsola działa tylko z serwerem bez okna (np. na VPS), który ma ustawione admin_login i admin_haslo.", GREY)
                    self.ask_login()
            elif command == "stan":
                self.logged(login, answer)
            else:
                self.say(str(answer.get("odpowiedz")))
                if data["linia"].casefold() in ("help", "?", "pomoc"):
                    self.say(LOCAL_HELP)
        if self.enabled:
            self.draw()

    # --- rysowanie ---
    def say(self, text, colour=WHITE):
        for line in text.split("\n"):
            line = "".join(ch for ch in line if ch.isprintable() and ch not in "☾☽")
            self.lines += [(part, colour) for part in wrap(line, self.width or 100)]
        self.lines = self.lines[-KEPT:]
        self.scroll = 0

    def draw(self):
        end = len(self.lines) - self.scroll
        view = self.lines[max(0, end - ROWS):end]
        view += [("", WHITE)] * (ROWS - len(view))
        text = "*" * len(self.text) if self.prompt == PASSWORD else self.text
        if self.busy:
            line = "Czekam na odpowiedź serwera…"
        else:
            mark = "|" if int(clock() * 2) % 2 == 0 else " "
            room = self.width - len(self.prompt) - 1
            start = max(0, self.at - room)        # długa linia przesuwa się razem z kursorem
            line = self.prompt + (text[:self.at] + mark + text[self.at:])[start:start + room + 1]
        more = f"  (niżej jeszcze {self.scroll}, Page Down)" if self.scroll else ""
        view.append(((line + more)[:self.width] if more else line, YELLOW))
        for i, now in enumerate(view):
            if now != self.shown[i]:              # budowa napisu kosztuje, więc tylko po zmianie
                self.shown[i] = now
                self.rows[i].text, self.rows[i].color = now
