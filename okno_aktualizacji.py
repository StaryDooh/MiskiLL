"""Okno „Jest nowa wersja gry” na karcie wyboru serwera (0.4.0.0). Pobieranie i instalator: aktualizacja.py.

Zanim gracz się zgodzi, gra sprawdza, czy nowa wersja dogada się z jego serwerami (ServersCheck), i ostrzega, gdy nie.
Importuje Ursinę, więc client.py wczytuje ten plik dopiero w run_game.
"""
import textwrap

from ursina import Entity, Text, camera, color
from ursina.shaders import unlit_shader

import settings
from aktualizacja import can_install, changes_since
from common import GAME_VERSION, PROTOCOL_VERSION, clock
from siec import ServerProbe, rejected_version, server_label, split_key

LINES, LINE_LENGTH = 11, 108         # tyle wierszy opisu zmian mieści się w oknie
NAMES = 4                           # tyle serwerów wymieniamy w ostrzeżeniu z nazwy
CLICK_AFTER = 0.8                   # okno samo wyskakuje, więc przez chwilę nie przyjmuje kliknięć trafionych przypadkiem


class ServersCheck:
    """Które z serwerów gracza nie wpuszczą gry z protokołami nowej wersji? Pyta każdy tak, jakby już nią był.

    servers: [(adres, port, nazwa do pokazania)], lan: [(nazwa, protokół)] serwerów z sieci lokalnej (te mówią to same)."""

    def __init__(self, protocols, servers, lan):
        self.old = [name for name, protocol in lan if protocol not in protocols]
        self.silent = []                         # nie odpowiadają, więc nie wiadomo
        self.waiting = []
        if PROTOCOL_VERSION not in protocols:    # ten sam protokół = nic się nie zmienia, nie ma o co pytać
            self.waiting = [(name, [ServerProbe(host, port, protocol=p) for p in protocols]) for host, port, name in servers]

    @property
    def done(self):
        return not self.waiting

    def poll(self):
        left = []
        for name, probes in self.waiting:
            for probe in probes:
                probe.poll()
            states = [p.state for p in probes]
            fits = any(p.available or p.state == "refused" and not rejected_version(p.text) for p in probes)
            if not fits and "wait" in states:
                left.append((name, probes))
                continue
            if not fits:
                (self.old if "refused" in states else self.silent).append(name)
            for probe in probes:
                probe.close()
        self.waiting = left

    def close(self):
        for _name, probes in self.waiting:
            for probe in probes:
                probe.close()
        self.waiting = []


def name_list(names):
    return ", ".join(names[:NAMES]) + (f" i jeszcze {len(names) - NAMES}" if len(names) > NAMES else "")


def change_lines(changes):
    """Wiersze opisu zmian; gdy wszystkie się nie mieszczą, ostatni odsyła na stronę."""
    out = []
    for text in changes:
        rows = textwrap.wrap("• " + text, LINE_LENGTH, subsequent_indent="   ")
        if len(out) + len(rows) > LINES - 1:
            return out + ["…i więcej. Kliknij „Wszystkie zmiany”."]
        out += rows
    return out


class UpdatePanel(Entity):
    """card: ServerCard (daje przyciski i listy serwerów), updater: aktualizacja.Updater."""

    def __init__(self, card, updater):
        super().__init__(parent=camera.ui, z=-8, enabled=False)      # przed kartą (z=-5), razem z tłem
        from karta_serwerow import BLUE, GREEN, GREY, RED
        self.colours = GREEN, GREY
        self.card, self.updater = card, updater
        self.installable = can_install(card.here)
        self.check = None
        self.version = ""                        # wersja, którą okno teraz opisuje
        self.click_from = 0.0
        # zasłania kartę i zatrzymuje kliknięcia w to, co jest pod spodem
        Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.8), scale=(10, 2), z=2, shader=unlit_shader, collider="box")
        Entity(parent=self, model="quad", color=color.rgb32(38, 34, 30), scale=(1.31, 0.97), z=1, shader=unlit_shader)
        self.head = Text("", parent=self, y=0.43, origin=(0, 0), scale=1.8)
        self.about = Text("", parent=self, y=0.365, origin=(0, 0), scale=1.0, color=color.light_gray)
        self.changes_head = Text("Co nowego:", parent=self, x=-0.62, y=0.31, origin=(-0.5, 0), scale=1.1)
        self.changes = Text("", parent=self, x=-0.62, y=0.28, origin=(-0.5, 0.5), scale=0.95)
        self.warning = Text("", parent=self, y=-0.17, origin=(0, 0), scale=1.0, color=color.rgb32(255, 170, 120))
        self.status = Text("", parent=self, y=-0.28, origin=(0, 0), scale=1.0)
        self.bar_back = Entity(parent=self, model="quad", color=color.rgb32(80, 74, 66), scale=(1.0, 0.03), y=-0.33, shader=unlit_shader)
        self.bar = Entity(parent=self, model="quad", color=color.rgb32(240, 175, 40), scale=(0.001, 0.03), origin=(-0.5, 0), x=-0.5, y=-0.33,
                          z=-0.1, shader=unlit_shader)
        self.page = card.button("Wszystkie zmiany", 0.5, 0.31, 0.24, 0.042, card.open_page, self, BLUE, 0.8)
        self.yes = card.button("", -0.42, -0.42, 0.4, 0.065, self.agree, self)
        self.later = card.button("Później", 0, -0.42, 0.4, 0.065, self.put_off, self)
        self.skip = card.button("Pomiń tę wersję", 0.42, -0.42, 0.4, 0.065, self.skip_version, self, GREY)
        self.stop = card.button("Przerwij", 0, -0.42, 0.4, 0.065, self.cancel, self, RED)

    # --- otwieranie i przyciski ---
    def open(self):
        if self.updater.news is None:
            return
        self.version = ""
        self.click_from = clock() + CLICK_AFTER
        self.enabled = True
        self.refresh()

    def describe(self, news):
        """Nowa wersja do pokazania: opis i pytanie serwerów, czy z nią zagramy."""
        from karta_serwerow import write
        self.version = news["version"]
        write(self.head, f"Jest nowa wersja gry: {news['version']}")
        write(self.about, f"Masz wersję {GAME_VERSION}. " + (
            f"Do pobrania: {max(1, round(news['size'] / 1024 ** 2))} MB. Twoje ustawienia i mapy zostaną." if self.installable else
            "Tej kopii gry nie założył instalator, więc nową trzeba pobrać ze strony."))
        lines = change_lines(changes_since(news))
        write(self.changes, "\n".join(lines) or "Opis zmian jest na stronie gry.")
        if self.check is not None:
            self.check.close()
        self.check = ServersCheck(news["protocols"], self.card.saved_servers(), self.card.other_lan_servers())

    def clicked(self):
        return clock() >= self.click_from

    def agree(self):
        if not self.clicked() or self.updater.news is None:
            return
        if not self.installable:
            self.card.open_page()
        elif self.check.done:
            self.updater.download()

    def close(self):
        if self.check is not None:
            self.check.close()
        self.enabled = False

    def put_off(self):
        if self.clicked():
            self.close()

    def skip_version(self):
        if self.clicked():
            self.card.cfg["skip_version"] = self.version
            settings.save(self.card.cfg)
            self.close()

    def cancel(self):
        self.updater.cancel()
        self.click_from = clock() + CLICK_AFTER      # w tym samym miejscu pojawi się „Później”

    # --- co klatkę ---
    def refresh(self):
        from karta_serwerow import paint, show, write
        up, news = self.updater, self.updater.news
        if up.state == "ready":
            if up.install():
                write(self.status, "Uruchamiam instalator...")
                self.card.game.quit()
            return
        loading = up.state == "download"
        if news["version"] != self.version:
            self.describe(news)
        self.check.poll()
        show(loading, self.bar_back, self.bar, self.stop)
        show(not loading, self.yes, self.later, self.skip)
        old, silent = self.check.old, self.check.silent
        green, grey = self.colours
        write(self.yes, "Otwórz stronę" if not self.installable else "Sprawdzam serwery..." if not self.check.done else
              "Aktualizuj mimo to" if old else "Spróbuj jeszcze raz" if up.state == "failed" else "Aktualizuj")
        paint(self.yes, green if self.check.done and not old else grey)
        paint(self.later, green if old else grey)
        notes = []
        if old:
            notes.append(f"Uwaga! Jeszcze niezaktualizowane serwery: {name_list(old)}.\nPo aktualizacji gry na nie nie wejdziesz. "
                         "Lepiej poczekaj na ich nową wersję.")
        if silent:
            notes.append(f"Nie odpowiadają, więc nie wiadomo, czy nowa gra na nie wejdzie: {name_list(silent)}.")
        if self.installable and self.card.own_server():
            notes.append("Na tym komputerze działa serwer gry. Aktualizacja go zamknie.")
        write(self.warning, "\n".join("\n".join(textwrap.wrap(part, 100)) for n in notes for part in n.split("\n")))
        if loading:
            self.bar.scale_x = max(0.001, min(1.0, up.got / news["size"]))
            write(self.status, f"Pobieram nową wersję: {up.got // 1024 ** 2} z {max(1, round(news['size'] / 1024 ** 2))} MB. Potem gra zamknie się "
                               "i uruchomi instalator.")
        else:
            write(self.status, up.error if up.state == "failed" else
                  "Windows zapyta o zgodę na instalację. Może być potrzebna pomoc kogoś dorosłego." if self.installable else "")
