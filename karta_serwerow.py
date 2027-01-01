"""Karta wyboru serwera (0.3.0.18): zakładki „Sieć lokalna” i „Internet”.

Widać ją po włączeniu gry, a potem z menu Esc („Zmień serwer”) i zawsze, gdy z serwerem nie da się połączyć.
Listę serwerów z sieci lokalnej daje siec.ServerFinder, wspólną listę z internetu spis.PublicList, a serwery z internetu odpytuje siec.ServerProbe.
Importuje Ursinę, więc client.py wczytuje ten plik dopiero w run_game.
"""
import functools
import math
import os
import threading
import webbrowser

from panda3d.core import Filename, FontPool, getModelPath
from ursina import Button, Entity, InputField, Text, camera, color
from ursina.shaders import unlit_shader

import settings
from common import GAME_PAGE, GAME_PORT, clean_text, clock
from okno_aktualizacji import UpdatePanel
from siec import LOCKED, NEEDS_PASSWORD, PLAYER_IS_OLD, ServerProbe, parse_address, rejected_version, server_label, split_key, version_note
from spis import PublicList

LOCAL, INTERNET = 0, 1
LOCAL_ROWS, SAVED_ROWS = 8, 6       # tyle serwerów mieści się na jednej stronie listy
NAME_SHOWN, NAME_SHORT, ROW_SHOWN = 32, 22, 64       # tyle liter adresu (drugie: gdy obok jest nazwa serwera) i całego wiersza mieści się na liście
CHECK_EVERY = 5.0                   # co tyle sekund sprawdzamy zapamiętane serwery (gdy widać zakładkę „Internet”)...
CHECK_PUBLIC = 15.0                 # ...i serwery ze wspólnej listy
NEW_PROBES = 4                      # tyle nowych serwerów z listy zaczynamy sprawdzać w jednej klatce
BOLD_FONT = "OpenSans-Bold.ttf"
CHECK_AGAIN = 60.0                  # serwer ma nowszą wersję, a gra o niej nie wie: pytamy GitHuba najwyżej co tyle sekund
FULL_LIST = f"Pamiętam już {settings.SAVED_SERVERS} serwerów. Usuń któryś z listy."
SURE_TIME = 3.0                     # „Usuń” trzeba kliknąć drugi raz w tym czasie

GREEN, RED, GREY = color.rgb32(60, 130, 60), color.rgb32(170, 45, 40), color.rgb32(75, 75, 75)
BLUE = color.rgb32(70, 80, 130)
LIGHT_GREEN, LIGHT_RED, LIGHT_GREY = color.rgb32(175, 230, 165), color.rgb32(245, 180, 170), color.rgb32(205, 205, 205)
LOCKED_GREEN = color.rgb32(204, 210, 138)       # 0.5.3.0: serwer z hasłem – zieleń z odcieniem czerwieni


def paint(button, back, text=color.white):
    """Kolor przycisku razem z kolorem pod kursorem myszy; tylko gdy się zmienia."""
    if getattr(button, "painted", None) == (back, text):
        return
    button.painted = (back, text)
    button.color, button.highlight_color, button.pressed_color = back, back.tint(0.08), back.tint(-0.1)
    button.text_color = button.highlight_text_color = text


def write(entity, text):
    """Nowy napis tylko wtedy, gdy jest inny (Ursina buduje go od nowa)."""
    if getattr(entity, "written", None) != text:
        entity.written = text
        entity.text = text


def make_bold(texts, here):
    """Pogrubia napisy. Ursina ma tylko zwykłą odmianę czcionki Open Sans, pogrubiona leży w folderze tekstury gry."""
    folder = os.path.join(here, "tekstury")
    font = None
    if os.path.isfile(os.path.join(folder, BOLD_FONT)):
        # sama nazwa pliku i folder na ścieżce: tak samo Ursina wczytuje czcionki, żeby działało na Windowsie
        getModelPath().appendDirectory(Filename.fromOsSpecific(folder))
        font = FontPool.loadFont(BOLD_FONT)
    if not font:
        print("Brak pogrubionej czcionki:", os.path.join(folder, BOLD_FONT))
        return
    font.clear()
    font.setPixelsPerUnit(Text.default_resolution)
    font.setLineHeight(1)
    for t in texts:
        t._font = font


def show(value, *entities):
    for e in entities:
        if e.enabled != bool(value):
            e.enabled = bool(value)


class ServerCard(Entity):
    """game: Game z client.py; finder: ServerFinder; cfg: ustawienia (servers, passwords); here: folder gry;
    updater: aktualizacja.Updater; my_addresses: adresy tego komputera."""

    def __init__(self, game, finder, cfg, is_current, here, updater, my_addresses):
        super().__init__(parent=camera.ui, z=-5, enabled=False)
        self.game, self.finder, self.cfg, self.is_current = game, finder, cfg, is_current
        self.here, self.updater, self.my_addresses = here, updater, my_addresses
        self.update_panel, self.update_shown = None, False      # okno nowej wersji samo otwiera się raz na uruchomienie gry
        self.next_update_check = 0.0
        self.tab, self.page = LOCAL, 0
        self.shown = []                 # serwery w widocznych wierszach obecnej zakładki
        self.probes = {}                # "adres:port" -> (ServerProbe, hasło) zapamiętanych serwerów
        self.next_check = self.next_public_check = 0.0
        self.public = PublicList()      # wspólna lista serwerów (0.5.3.0)
        self.found = []                 # te z niej, które odpowiadają
        self.probe = None               # sprawdzanie serwera wpisanego w pola
        self.probe_typed = None         # co było w polach, gdy zaczęło się sprawdzanie
        self.editing = ""               # "adres:port" serwera, który właśnie zmieniamy
        self.sure = ("", 0.0)           # serwer, przy którym „Usuń” kliknięto pierwszy raz, i do kiedy to ważne

        # bez świata gry za kartą byłoby widać samo niebo i pusty licznik HP
        self.backdrop = Entity(parent=self, model="quad", color=color.rgb32(58, 84, 62), scale=(10, 2), z=2, shader=unlit_shader)
        Entity(parent=self, model="quad", color=color.rgba(0.05, 0.04, 0.03, 0.93), scale=(1.31, 0.97), z=1)
        Text("Miśki LL – wybierz serwer", parent=self, y=0.44, origin=(0, 0), scale=1.9)
        self.note = Text("", parent=self, y=0.385, origin=(0, 0), scale=1.05, color=color.rgb32(255, 170, 120))
        self.page_btn = self.button("Otwórz stronę", 0.52, 0.44, 0.22, 0.045, self.page_clicked, back=BLUE, size=0.85)
        self.update_btn = self.button("", -0.5, 0.44, 0.26, 0.045, self.open_update, back=GREEN, size=0.8)
        self.tabs = [self.button(text, x, 0.325, 0.61, 0.06, functools.partial(self.open_tab, i), size=1.15)
                     for i, (text, x) in enumerate((("Sieć lokalna", -0.312), ("Internet", 0.312)))]

        self.local = Entity(parent=self)
        self.local_head = Text("", parent=self.local, x=-0.62, y=0.25, origin=(-0.5, 0), scale=1.0)
        self.local_rows = [self.button("", 0, 0.19 - i * 0.062, 1.24, 0.054, functools.partial(self.pick_local, i), self.local)
                           for i in range(LOCAL_ROWS)]

        self.internet = Entity(parent=self)
        self.form_head = Text("", parent=self.internet, x=-0.62, y=0.26, origin=(-0.5, 0), scale=1.1)
        self.cancel = self.button("Nie zmieniaj", 0.5, 0.26, 0.24, 0.042, self.stop_editing, self.internet, size=0.8)
        self.address = self.field("IP:", -0.62, -0.395, 0.36, settings.ADDRESS_LIMIT)
        self.port = self.field("Port:", -0.2, -0.085, 0.11, 5)
        self.port.limit_content_to = "0123456789"
        self.password = self.field("Hasło:", -0.015, 0.195, 0.27, settings.PASSWORD_LIMIT)
        self.address.next_field, self.port.next_field, self.password.next_field = self.port, self.password, self.address
        self.action = self.button("Sprawdź", 0.485, 0.2, 0.27, 0.052, self.act, self.internet, size=1.05)
        self.result = Text("", parent=self.internet, x=-0.62, y=0.145, origin=(-0.5, 0), scale=0.95)
        self.saved_head = Text("", parent=self.internet, x=-0.62, y=0.085, origin=(-0.5, 0), scale=1.1)
        make_bold((self.form_head, self.saved_head), here)
        self.saved_rows = []
        for i in range(SAVED_ROWS):
            y = 0.03 - i * 0.062
            self.saved_rows.append((
                self.button("", -0.2, y, 0.84, 0.054, functools.partial(self.pick_saved, i), self.internet),
                self.button("Połącz", 0.295, y, 0.13, 0.054, functools.partial(self.pick_saved, i), self.internet, GREEN, 0.8),
                self.button("Modyfikuj", 0.437, y, 0.144, 0.054, functools.partial(self.edit, i), self.internet, BLUE, 0.8),
                self.button("Usuń", 0.567, y, 0.106, 0.054, functools.partial(self.remove, i), self.internet, RED, 0.8),
                self.button("Zapamiętaj", 0.4925, y, 0.255, 0.054, functools.partial(self.remember, i), self.internet, BLUE, 0.8)))

        self.page_text = Text("", parent=self, y=-0.35, origin=(0, 0), scale=0.95)
        self.previous = self.button("Poprzednie", -0.22, -0.35, 0.2, 0.045, functools.partial(self.turn, -1), size=0.8)
        self.following = self.button("Następne", 0.22, -0.35, 0.2, 0.045, functools.partial(self.turn, 1), size=0.8)
        self.button("Ustawienia", -0.42, -0.43, 0.4, 0.06, game.open_menu, back=BLUE)
        self.back_btn = self.button("Wróć do gry (Esc)", 0, -0.43, 0.4, 0.06, game.close_card, back=GREEN)
        self.button("Wyjdź z gry", 0.42, -0.43, 0.4, 0.06, game.quit, back=RED)
        self.clear_form()

    def button(self, text, x, y, width, height, on_click, parent=None, back=GREY, size=0.9):
        b = Button(parent=parent or self, text=text or " ", x=x, y=y, scale=(width, height), text_size=size, on_click=on_click)
        b.shader = unlit_shader
        paint(b, back)
        return b

    def field(self, label, label_x, x, width, limit):
        Text(label, parent=self.internet, x=label_x, y=0.2, origin=(-0.5, 0), scale=1.0)
        f = InputField(parent=self.internet, character_limit=limit, x=x, y=0.2, scale=(width, 0.048))
        f.submit_on = ["enter"]
        f.on_submit = self.act
        return f

    # --- pokazywanie ---
    def open(self, note=""):
        write(self.note, note)
        self.sure = ("", 0.0)
        self.enabled = True
        self.refresh()

    def open_tab(self, tab):
        self.tab, self.page, self.sure = tab, 0, ("", 0.0)
        for f in (self.address, self.port, self.password):
            f.active = False
        write(self.note, "")
        self.refresh()

    @staticmethod
    def open_page():
        """Strona z nową wersją gry w przeglądarce; w tle, bo jej uruchomienie potrafi potrwać."""
        threading.Thread(target=webbrowser.open, args=("https://" + GAME_PAGE,), daemon=True).start()

    # --- nowa wersja gry (0.4.0.0) ---
    def player_is_old(self):
        return PLAYER_IS_OLD in getattr(self.note, "written", "")

    def page_clicked(self):
        """Przycisk obok komunikatu o innej wersji: gdy to gra jest za stara i gra umie się zaktualizować, robi to od razu."""
        if self.player_is_old() and self.updater.news is not None:
            self.open_update()
        else:
            self.open_page()

    def open_update(self):
        if self.updater.news is None:
            return
        if self.update_panel is None:
            self.update_panel = UpdatePanel(self, self.updater)
        for f in (self.address, self.port, self.password):
            f.active = False
        self.update_shown = True
        self.update_panel.open()

    def refresh_update(self):
        """Czy okno nowej wersji jest otwarte? Samo otwiera się tylko raz, przed grą i nie w trakcie wpisywania adresu."""
        news, now = self.updater.news, clock()
        show(news is not None, self.update_btn)
        if news is None:
            if self.player_is_old() and now >= self.next_update_check:
                self.next_update_check = now + CHECK_AGAIN
                self.updater.check()
            return False
        write(self.update_btn, f"Nowa wersja {news['version']}")
        busy = self.game.world is not None or self.probe is not None or self.address.text or self.address.active
        if not self.update_shown and not busy and news["version"] != self.cfg["skip_version"]:
            self.open_update()
        if self.update_panel is None or not self.update_panel.enabled:
            return False
        self.update_panel.refresh()
        return True

    def close_update(self):
        """Esc: zamyka okno nowej wersji. Zwraca, czy było otwarte (pobierania Esc nie przerywa, od tego jest przycisk)."""
        if self.update_panel is None or not self.update_panel.enabled:
            return False
        if self.updater.state != "download":
            self.update_panel.close()
        return True

    def saved_servers(self):
        """[(adres, port, nazwa)] zapamiętanych serwerów, na których można dziś grać (o ile już wiadomo)."""
        out = []
        for key in self.cfg["servers"]:
            probe = self.probes[key][0] if key in self.probes else None
            if self.is_own({"ip": split_key(key)[0]}):
                continue                               # serwer na tym komputerze aktualizuje się razem z grą
            if probe is None or not rejected_version(probe.text):
                out.append((*split_key(key), (probe.name if probe else "") or key))
        return out

    def is_own(self, info):
        return info["ip"].startswith("127.") or info["ip"] in self.my_addresses

    def own_server(self):
        return any(self.is_own(info) for info in self.finder.list())

    def other_lan_servers(self):
        """[(nazwa, protokół)] serwerów z sieci lokalnej, na których można dziś grać. Serwer na tym komputerze
        aktualizuje się razem z grą, więc go tu nie ma."""
        return [(info["name"] or info["host"] or info["ip"], info["pv"]) for info in self.finder.list()
                if info["ok"] and not self.is_own(info)]

    def turn(self, step):
        self.page += step
        self.sure = ("", 0.0)
        self.refresh()

    def refresh(self):
        """Wołane w każdej klatce, gdy kartę widać: napisy i kolory zmieniają się tylko, gdy trzeba."""
        if self.refresh_update():
            return
        for i, tab in enumerate(self.tabs):
            paint(tab, GREEN if i == self.tab else GREY)
        show(self.tab == LOCAL, self.local)
        show(self.tab == INTERNET, self.internet)
        show(self.game.world is not None, self.back_btn)
        show(self.game.world is None, self.backdrop)
        show(GAME_PAGE in getattr(self.note, "written", ""), self.page_btn)
        write(self.page_btn, "Aktualizuj grę" if self.player_is_old() and self.updater.news is not None else "Otwórz stronę")
        if self.tab == LOCAL:
            self.refresh_local()
        else:
            self.refresh_form()
            self.refresh_saved()

    def take_page(self, servers, size):
        pages = max(1, math.ceil(len(servers) / size))
        self.page = min(max(0, self.page), pages - 1)
        show(pages > 1, self.page_text)
        show(self.page > 0, self.previous)
        show(self.page < pages - 1, self.following)
        write(self.page_text, f"{self.page + 1} z {pages}")
        self.shown = servers[self.page * size:(self.page + 1) * size]

    # --- zakładka „Sieć lokalna” ---
    def refresh_local(self):
        servers = self.finder.list()
        self.take_page(servers, LOCAL_ROWS)
        write(self.local_head, "Kliknij serwer, na którym chcesz grać:" if servers else
              "Szukam serwerów w sieci lokalnej... Pojawią się tu same, gdy ktoś uruchomi serwer." if self.finder.sock else
              "Nie mogę szukać serwerów: port wyszukiwania zajmuje inny program.")
        for i, row in enumerate(self.local_rows):
            show(i < len(self.shown), row)
            if i < len(self.shown):
                info = self.shown[i]
                current = self.is_current(info)
                write(row, ("Teraz: " if current else "") + server_label(info))
                paint(row, LIGHT_RED if not info["ok"] else LOCKED_GREEN if info["password"] else LIGHT_GREEN, color.black)      # 0.5.2.1: kolory jak w zakładce „Internet”

    def pick_local(self, i):
        if i >= len(self.shown):
            return
        info = self.shown[i]
        if not info["ok"]:
            write(self.note, version_note(info["version"]))
            return
        self.game.connect_to(info)

    # --- zakładka „Internet”: pola u góry ---
    def typed(self):
        return self.address.text.strip(), self.port.text.strip(), settings.clean_password(self.password.text)

    def fill_form(self, address, port, password):
        self.address.text, self.port.text, self.password.text = address, str(port), password
        self.drop_probe()
        write(self.result, "")

    def clear_form(self):
        self.editing = ""
        self.fill_form("", GAME_PORT, "")

    def drop_probe(self):
        if self.probe is not None:
            self.probe.close()
        self.probe = self.probe_typed = None

    def refresh_form(self):
        write(self.form_head, f"Zmień serwer {self.editing}" if self.editing else "Dodaj nowy serwer")
        show(self.editing, self.cancel)
        if self.probe is not None and self.probe_typed != self.typed():
            self.drop_probe()                          # zmiana w polach po sprawdzeniu: trzeba sprawdzić jeszcze raz
            write(self.result, "")
        if self.probe is None:
            write(self.action, "Sprawdź")
            paint(self.action, RED)
            return
        self.probe.poll()
        if self.probe.state == "wait":
            write(self.action, "Sprawdzam...")
            paint(self.action, GREY)
        elif self.probe.state == "ok":
            write(self.action, "Zapisz" if self.editing else "Dodaj")
            paint(self.action, GREEN)
            self.say(f"Serwer działa ({self.probe.name + ' – ' if self.probe.name else ''}{self.probe.text}). Kliknij „{self.action.text}”.", LIGHT_GREEN)
        else:
            key, text = self.probe.key_name, self.probe.text
            write(self.note, rejected_version(text))
            self.say(f"Serwer {key} nie odpowiada. Sprawdź adres IP i port." if text == "nie odpowiada" else
                     "Ten serwer wymaga hasła. Wpisz je i sprawdź jeszcze raz." if text == NEEDS_PASSWORD else
                     f"{key}: {text}", LIGHT_RED)
            self.drop_probe()

    def say(self, text, colour):
        write(self.result, text)
        self.result.color = colour

    def act(self):
        """Przycisk na końcu linii: Sprawdź, a po udanym sprawdzeniu Dodaj (albo Zapisz)."""
        typed = self.typed()
        if self.probe is not None and self.probe_typed == typed:
            if self.probe.state == "ok":
                self.save_typed()
            return
        self.drop_probe()
        host, port, error = parse_address(typed[0], typed[1], "")
        if error or not host:
            self.say(error or "Wpisz adres IP serwera.", LIGHT_RED)
            return
        write(self.note, "")
        self.say(f"Sprawdzam {host}:{port}...", color.white)
        self.probe, self.probe_typed = ServerProbe(host.lower(), port, typed[2]), typed

    def save_typed(self):
        key, password = self.probe.key_name, self.probe_typed[2]
        servers, passwords = self.cfg["servers"], self.cfg["passwords"]
        if self.editing and self.editing in servers:
            passwords.pop(self.editing, None)
            vip = self.cfg["vip_passwords"].pop(self.editing, "")
            if vip:
                self.cfg["vip_passwords"].setdefault(key, vip)      # hasło VIP idzie za serwerem
            if key != self.editing and key in servers:
                servers.remove(self.editing)           # po zmianie to samo co inny serwer z listy
            else:
                servers[servers.index(self.editing)] = key
            message = f"Zapisano zmiany: {key}"
        elif key in servers:
            message = f"{key} już jest na liście. Zapisałem hasło."
        elif len(servers) >= settings.SAVED_SERVERS:
            self.say(FULL_LIST, LIGHT_RED)
            return
        else:
            servers.append(key)
            message = f"Dodano serwer {key}"
        passwords.pop(key, None)
        if password:
            passwords[key] = password
        settings.save(self.cfg)
        self.clear_form()
        self.say(message, LIGHT_GREEN)
        self.page = servers.index(key) // SAVED_ROWS   # strona, na której widać ten serwer
        self.next_check = 0.0

    def stop_editing(self):
        self.clear_form()

    # --- zakładka „Internet”: zapamiętane serwery i wspólna lista ---
    def check_public(self):
        """Odpytuje serwery ze wspólnej listy. Pokazujemy tylko te, które odpowiadają: na końcu te z inną wersją gry."""
        self.public.refresh()
        saved, passwords, now = self.cfg["servers"], self.cfg["passwords"], clock()
        again = now >= self.next_public_check
        if again:
            self.next_public_check = now + CHECK_PUBLIC
        known = {self.probes[k][0].addr for k in saved if k in self.probes}       # ten sam serwer zapamiętany pod nazwą
        fresh, found = NEW_PROBES, []
        for key in self.public.servers:
            if key in saved:
                continue
            if key not in self.probes:
                if fresh:
                    fresh -= 1
                    self.probes[key] = (ServerProbe(*split_key(key), passwords.get(key, "")), passwords.get(key, ""))
                continue
            probe = self.probes[key][0]
            if again:
                probe.again()
            probe.poll()
            if probe.state in ("ok", "password", "refused") and probe.addr not in known:
                found.append(key)
        self.found = sorted(found, key=lambda k: (not self.probes[k][0].available, self.probes[k][0].name.casefold(), k))

    def list_note(self):
        """Nagłówek listy: ile jest serwerów i co słychać ze wspólną listą."""
        state, count = self.public.state, len(self.cfg["servers"]) + len(self.found)
        text = f"Serwery ({count})" if count else "Serwery"
        if state in ("", "wait"):
            return text + " – pobieram listę z internetu..."
        if state == "old":
            return text + " – nie udało się pobrać nowej listy z internetu"
        if state == "none":
            return text + " – wspólna lista jeszcze nie działa, możesz dodać serwer sam"
        return text if count else text + " – teraz żaden nie jest włączony"

    def check_saved(self):
        """Odpytuje zapamiętane serwery co CHECK_EVERY; poprzedni wynik widać, dopóki nie ma nowego."""
        servers, passwords, now = self.cfg["servers"], self.cfg["passwords"], clock()
        for key, (probe, password) in list(self.probes.items()):
            if (key not in servers and key not in self.public.servers) or passwords.get(key, "") != password:
                probe.close()
                del self.probes[key]
        again = now >= self.next_check
        if again:
            self.next_check = now + CHECK_EVERY
        for key in servers:
            if key not in self.probes:
                self.probes[key] = (ServerProbe(*split_key(key), passwords.get(key, "")), passwords.get(key, ""))
            elif again:
                self.probes[key][0].again()
            self.probes[key][0].poll()

    def refresh_saved(self):
        self.check_saved()
        self.check_public()
        saved = self.cfg["servers"]
        self.take_page(saved + self.found, SAVED_ROWS)
        write(self.saved_head, self.list_note())
        for i, row in enumerate(self.saved_rows):
            mine = i < len(self.shown) and self.shown[i] in saved
            show(i < len(self.shown), *row[:2])
            show(mine, *row[2:4])
            show(i < len(self.shown) and not mine, row[4])
            if i >= len(self.shown):
                continue
            key = self.shown[i]
            probe = self.probes[key][0]
            current = self.is_current({"ip": probe.host, "port": probe.port, "addr": probe.addr})
            text = {"wait": "sprawdzam..."}.get(probe.state, probe.text)
            limit = NAME_SHORT if probe.name else NAME_SHOWN
            name = key if len(key) <= limit else key[:limit - 1] + "…"
            locked = LOCKED if probe.locked and probe.available else ""
            # nazwy mogą się powtórzyć, więc adres zostaje widoczny
            name = f"{probe.name}{locked} – {name}" if probe.name else name + locked
            if not (locked and text == NEEDS_PASSWORD):       # to samo mówi już dopisek „(hasło)”
                name += f" – {text}"
            write(row[0], clean_text(("Teraz: " if current else "") + name, ROW_SHOWN))
            paint(row[0], LIGHT_GREY if probe.state == "wait" else LIGHT_RED if not probe.available else LOCKED_GREEN if locked else LIGHT_GREEN,
                  color.black)
            write(row[3], "Usunąć?" if self.sure[0] == key and clock() < self.sure[1] else "Usuń")

    def pick_saved(self, i):
        if i < len(self.shown):
            probe = self.probes[self.shown[i]][0]
            self.game.connect_to({"ip": probe.host, "port": probe.port, "name": probe.name, "addr": probe.addr})

    def remember(self, i):
        """Serwer ze wspólnej listy trafia do zapamiętanych: zostaje w grze także wtedy, gdy zniknie z tamtej listy."""
        servers = self.cfg["servers"]
        if i >= len(self.shown) or self.shown[i] in servers:
            return
        if len(servers) >= settings.SAVED_SERVERS:
            self.say(FULL_LIST, LIGHT_RED)
            return
        servers.append(self.shown[i])
        settings.save(self.cfg)
        self.say(f"Zapamiętano serwer {self.shown[i]}", LIGHT_GREEN)

    def edit(self, i):
        if i < len(self.shown):
            key = self.shown[i]
            self.fill_form(*split_key(key), self.cfg["passwords"].get(key, ""))
            self.editing = key

    def remove(self, i):
        if i >= len(self.shown):
            return
        key = self.shown[i]
        if self.sure[0] != key or clock() >= self.sure[1]:
            self.sure = (key, clock() + SURE_TIME)     # pierwsze kliknięcie tylko pyta
            return
        self.sure = ("", 0.0)
        self.cfg["servers"].remove(key)
        self.cfg["passwords"].pop(key, None)
        self.cfg["vip_passwords"].pop(key, None)
        settings.save(self.cfg)
        if self.editing == key:
            self.clear_form()
