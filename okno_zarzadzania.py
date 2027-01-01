"""Okno „Serwer w internecie” (0.3.0.21): ustawienia, restart, gracze, blokady i mapy serwera, który działa na innym komputerze (VPS).

Otwiera je przycisk w oknie serwera. Polecenia wysyła zarzadzanie.call w osobnym wątku, żeby okno nie stało, gdy serwer nie
odpowiada; naraz trwa jedno.

Ustawienia można pisać ręcznie w edytorze albo wyklikać w konfiguratorze pod nim (konfigurator.py, 0.3.0.22). Jedynym źródłem prawdy jest
tekst: każda jego zmiana odświeża konfigurator (sync_form), a kliknięcie zmienia w tekście tylko swoją linię (form_changed).
 Adres, port i login okno pamięta (serwer_w_internecie.json),
a hasło administratora wtedy, gdy zaznaczone jest „Zapamiętaj hasło” (sejf.py).
"""
import os
import queue
import threading
import time
import tkinter
from tkinter import filedialog, messagebox

import customtkinter as ctk

import aktualizacja
import mapa
import sejf
import settings
from common import GAME_PORT, GAME_VERSION, MODE_NAMES, read_json, write_file
from konfigurator import CfgForm
from serwer_cfg import BY_NAME, DEFAULTS, ServerConfig
from zarzadzanie import BAN_TIMES, CFG_LIMIT, MAP_LIMIT, AdminError, LoginError, ban_about, call, ip_group, parse_ip

MEMORY_FILE = "serwer_w_internecie.json"
RESTART_WAIT = 40                                 # tyle sekund czekamy, aż serwer wstanie po restarcie
GRAY = {"fg_color": "gray35", "hover_color": "gray25"}
RED = {"fg_color": "#a02c2c", "hover_color": "#7a1f1f"}
SYNC_DELAY = 150                                  # ms od ostatniej litery do odświeżenia konfiguratora
PLAYERS_EVERY = 10_000                            # ms między odświeżeniami listy graczy (gdy ją widać)
TABS = PLAYERS, BANS, MAPS = "Gracze", "Blokady", "Mapy"
HONEY = {"fg_color": "#e0a020", "hover_color": "#c08410", "text_color": "#2a1a05", "text_color_disabled": "#6b4a10"}
CFG_TYPES = [("Ustawienia serwera", "*.cfg"), ("Wszystkie pliki", "*.*")]


def memory_path():
    return os.path.join(settings.settings_dir(), MEMORY_FILE)


def read_text(path, limit):
    """Tekst z pliku wybranego przez administratora. Za duży albo nie do przeczytania = AdminError."""
    try:
        if os.path.getsize(path) > 4 * limit:
            raise AdminError(f"{os.path.basename(path)}: plik jest za duży.")
        return "\n".join(ServerConfig(path)._read()[0])      # rozpoznaje też kodowania z Notatnika
    except (OSError, ValueError) as exc:
        raise AdminError(f"Nie da się przeczytać pliku {os.path.basename(path)}: {exc}") from None


def ask_player(parent, name, ip, warning, act, no_ip=False, kick=None, no_group=False, mute=None):
    """Pytanie, co zrobić z graczem, wspólne z oknem serwera. act(nick, ip, czas): czy zablokować nick, jaki adres albo grupę
    zablokować ("" = żaden) i na jak długo (jak w komendzie banip, „0” = na stałe); kick() – dodatkowy przycisk „Wyrzuć”; mute: (napis, praca) – przycisk wyciszenia."""
    win = ctk.CTkToplevel(parent)
    win.title("Co zrobić z graczem?" if kick else "Zablokować gracza?")
    win.resizable(False, False)
    win.transient(parent)
    text = (f"Gracz „{name}”, adres IP {ip}\n\n" + ("• Wyrzuć: gracz wyleci z gry, ale może od razu wrócić.\n" if kick else "") +
            ("• Wycisz: gra dalej, ale nikt nie widzi jego wiadomości.\n" if mute and mute[0] == "Wycisz" else "") +
            "• Nick: gracz wyleci z gry i wróci dopiero pod inną nazwą.\n"
            "• IP: wyleci i nie wejdzie z tego adresu pod żadną nazwą.\n"
            "   To blokada dla graczy, którzy notorycznie łamią zasady. Obejmuje\n"
            "   wszystkich, którzy grają z tego samego domu.\n\n"
            "Każdą blokadę można potem zdjąć. Nick blokuje się zawsze na stałe." + (f"\n\n{warning}" if warning else ""))
    ctk.CTkLabel(win, text=text, justify="left", anchor="w").grid(row=0, column=0, columnspan=6, sticky="ew", padx=16, pady=(16, 10))

    group = "" if no_group else ip_group(ip)
    row = ctk.CTkFrame(win, fg_color="transparent")
    row.grid(row=1, column=0, columnspan=6, sticky="w", padx=16, pady=(0, 12))
    state = "disabled" if no_ip else "normal"
    ctk.CTkLabel(row, text="Blokada IP na jak długo:").grid(row=0, column=0, padx=(0, 8))
    win.time = ctk.CTkOptionMenu(row, values=list(BAN_TIMES), width=120, state=state)
    win.time.grid(row=0, column=1)
    win.group = ctk.CTkCheckBox(row, text=f"cała grupa 256 adresów ({group[:-4]}*)" if group else "cała grupa 256 adresów",
                                state=state if group else "disabled")
    win.group.grid(row=0, column=2, padx=(16, 0))
    if group and not no_ip:
        ctk.CTkLabel(row, text="Grupa pomaga, gdy ktoś wraca z podobnym adresem, ale może zablokować też innych graczy.", text_color="gray60",
                     font=ctk.CTkFont(size=11)).grid(row=1, column=0, columnspan=3, sticky="w")

    def choose(nick, addr):
        target, how_long = (group if win.group.get() else ip) if addr else "", BAN_TIMES[win.time.get()]
        win.destroy()
        act(nick, target, how_long)
    win.buttons = []
    for col, (label, nick, addr) in enumerate((("Zablokuj nick", True, False), ("Zablokuj IP", False, True), ("Nick i IP", True, True))):
        button = ctk.CTkButton(win, text=label, width=120, state="disabled" if addr and no_ip else "normal",
                               command=lambda n=nick, a=addr: choose(n, a), **RED)
        button.grid(row=2, column=col, padx=(16 if col == 0 else 4, 4), pady=(0, 16))
        win.buttons.append(button)
    if kick:
        win.kick = ctk.CTkButton(win, text="Wyrzuć", width=90, command=lambda: (win.destroy(), kick()), **HONEY)
        win.kick.grid(row=2, column=3, padx=4, pady=(0, 16))
    if mute:
        win.mute = ctk.CTkButton(win, text=mute[0], width=90, command=lambda: (win.destroy(), mute[1]()), **GRAY)
        win.mute.grid(row=2, column=4, padx=4, pady=(0, 16))
    ctk.CTkButton(win, text="Anuluj", width=90, command=win.destroy, **GRAY).grid(row=2, column=5, padx=(4, 16), pady=(0, 16))
    win.bind("<Escape>", lambda _e: win.destroy())
    win.after(100, lambda: win.winfo_exists() and (win.lift(), win.focus_force(), win.grab_set()))
    return win


class RemoteWindow(ctk.CTkToplevel):
    def __init__(self, parent, config_path):
        super().__init__(parent)
        self.config_path = config_path            # serwer.cfg tego komputera: podpowiedź przy wyborze pliku
        self.results = queue.Queue()              # wyniki poleceń z wątku roboczego
        self.busy = False
        self.target = None                        # (adres, port, login, hasło) po udanym połączeniu
        self.sent_text = ""                       # serwer.cfg taki, jaki jest na serwerze
        self.people = 0
        self.last_status = None                   # ostatni znany stan serwera
        self.newest = ""                          # 0.4.0.0: najnowsza wersja na GitHubie, "" = nie wiadomo
        self.title("Serwer w internecie")
        self.geometry(f"1000x{max(560, min(940, round(self.winfo_screenheight() / self._get_window_scaling()) - 90))}")
        self.minsize(900, 560)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(2, weight=1)
        self.build_login()
        self.build_cfg()
        self.build_side()
        self.note = ctk.CTkTextbox(self, height=92, wrap="word")
        self.note.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 6))
        self.build_console()
        self.say("Wpisz dane serwera i kliknij „Połącz”. Login i hasło administratora ustawia się raz, na serwerze: admin_login "
                 "i admin_haslo w pliku serwer.cfg.")
        self.enable()
        self.after(100, self.lift)                # CTkToplevel na Windows potrafi schować się pod oknem
        self.after(100, self.poll)
        threading.Thread(target=self.find_newest, daemon=True).start()
        self.after(PLAYERS_EVERY, self.refresh_players)

    # --- wygląd ------------------------------------------------------------
    def build_login(self):
        box = ctk.CTkFrame(self)
        box.grid(row=0, column=0, columnspan=2, sticky="ew", padx=12, pady=(12, 6))
        box.grid_columnconfigure((0, 2, 3), weight=1)
        try:
            saved = read_json(memory_path())
        except (OSError, ValueError):
            saved = {}
        saved = saved if isinstance(saved, dict) else {}
        self.entries = {}
        for col, (name, label, width) in enumerate((("adres", "Adres IP albo nazwa", 200), ("port", "Port", 80),
                                                    ("login", "Login administratora", 160), ("haslo", "Hasło administratora", 180))):
            ctk.CTkLabel(box, text=label).grid(row=0, column=col, sticky="w", padx=(12, 0), pady=(8, 0))
            entry = ctk.CTkEntry(box, width=width, show="•" if name == "haslo" else "")
            entry.grid(row=1, column=col, sticky="ew", padx=(12, 0), pady=(0, 6))
            entry.insert(0, str(saved.get(name, GAME_PORT if name == "port" else "")) if name != "haslo" else "")
            entry.bind("<Return>", lambda _e: self.connect())
            self.entries[name] = entry
        self.entries["haslo"].insert(0, sejf.unlock(saved.get("haslo")))
        self.remember = ctk.CTkCheckBox(box, text="Zapamiętaj hasło", checkbox_width=18, checkbox_height=18, command=self.remember_clicked)
        self.remember.grid(row=2, column=3, sticky="w", padx=(12, 0), pady=(0, 10))
        if saved.get("pamietaj", True):
            self.remember.select()
        self.connect_btn = ctk.CTkButton(box, text="Połącz", width=110, command=self.connect)
        self.connect_btn.grid(row=1, column=4, padx=12, pady=(0, 6))
        self.status = ctk.CTkLabel(self, text="Brak połączenia", anchor="w", font=ctk.CTkFont(size=15, weight="bold"))
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew", padx=24)

    def build_cfg(self):
        box = ctk.CTkFrame(self)
        box.grid(row=2, column=0, sticky="nsew", padx=(12, 6), pady=(4, 12))
        box.grid_columnconfigure((0, 1, 2, 3), weight=1)
        box.grid_rowconfigure(1, weight=1)
        # edytor i konfigurator jeden pod drugim; pasek między nimi można przeciągnąć myszą
        color = box._apply_appearance_mode(box.cget("fg_color"))
        panes = tkinter.PanedWindow(box, orient="vertical", sashwidth=5, sashrelief="flat", bd=0, bg="gray50",
                                    sashcursor="sb_v_double_arrow")
        panes.grid(row=1, column=0, columnspan=4, sticky="nsew", padx=12, pady=(8, 0))
        top, bottom = (ctk.CTkFrame(panes, fg_color=color, bg_color=color, corner_radius=0) for _ in range(2))
        for pane in (top, bottom):
            pane.grid_columnconfigure(0, weight=1)
            pane.grid_rowconfigure(1, weight=1)
            panes.add(pane, minsize=90, height=200, stretch="always")
        ctk.CTkLabel(top, text="Plik serwer.cfg – edycja ręczna", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, sticky="w")
        self.cfg = ctk.CTkTextbox(top, height=60, wrap="none", undo=True, font=ctk.CTkFont(family="Consolas", size=12))
        self.cfg.grid(row=1, column=0, sticky="nsew")
        self.cfg.tag_config("changed", background="#c08410", foreground="#ffffff")      # linia zmieniona konfiguratorem
        self.cfg.bind("<<Modified>>", lambda _e: self.text_modified())
        self.cfg_error = ctk.CTkLabel(top, text="", text_color="#ff7b6b", anchor="w", justify="left", height=16, wraplength=520,
                                      font=ctk.CTkFont(size=11))
        self.cfg_error.grid(row=2, column=0, sticky="ew")
        self.cfg_error.grid_remove()
        ctk.CTkLabel(bottom, text="Konfigurator – te same ustawienia do wyklikania", font=ctk.CTkFont(weight="bold")).grid(
            row=0, column=0, sticky="w")
        self.form = CfgForm(bottom, self.form_changed)
        self.form.grid(row=1, column=0, sticky="nsew")
        self.sync_job = None
        self.local_maps()
        self.sync_form()
        self.cfg_buttons = []
        for col, (text, work) in enumerate((("Pobierz z serwera", self.fetch_cfg), ("Nowy plik", self.new_cfg), ("Wczytaj z pliku…", self.open_cfg),
                                            ("Zapisz do pliku…", self.save_cfg))):
            button = ctk.CTkButton(box, text=text, width=100, command=work, **GRAY)
            button.grid(row=2, column=col, sticky="ew", padx=(12 if col == 0 else 4, 12 if col == 3 else 4), pady=(8, 4))
            self.cfg_buttons.append(button)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=3, column=0, columnspan=4, sticky="ew", padx=12, pady=(4, 12))
        row.grid_columnconfigure((0, 1), weight=1)
        self.upload_btn = ctk.CTkButton(row, text="Wgraj ustawienia na serwer", height=36, command=self.upload_cfg)
        self.upload_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.restart_btn = ctk.CTkButton(row, text="Restart serwera", height=36, command=self.restart, **HONEY)
        self.restart_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def build_side(self):
        """Prawa strona okna: gracze, blokady i mapy na zakładkach."""
        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=2, column=1, sticky="nsew", padx=(6, 12), pady=(0, 12))
        for name in TABS:
            self.tabs.add(name)
            self.tabs.tab(name).grid_columnconfigure(0, weight=1)
            self.tabs.tab(name).grid_rowconfigure(1, weight=1)
        self.players, self.player_buttons, self.ban_buttons = None, [], []      # players: ostatnia odpowiedź „gracze”
        self.players_problem = ""
        self.build_players(self.tabs.tab(PLAYERS))
        self.build_bans(self.tabs.tab(BANS))
        self.build_maps(self.tabs.tab(MAPS))
        self.show_players(None)

    def build_players(self, box):
        self.players_title = ctk.CTkLabel(box, text="Gracze na serwerze", font=ctk.CTkFont(weight="bold"))
        self.players_title.grid(row=0, column=0, sticky="w", padx=12, pady=(4, 2))
        self.player_list = ctk.CTkScrollableFrame(box)
        self.player_list.grid(row=1, column=0, sticky="nsew", padx=12)
        self.player_list.grid_columnconfigure(0, weight=1)
        self.players_btn = ctk.CTkButton(box, text="Odśwież", command=self.fetch_players, **GRAY)
        self.players_btn.grid(row=2, column=0, sticky="ew", padx=12, pady=(8, 12))

    def build_bans(self, box):
        self.bans_title = ctk.CTkLabel(box, text="Zablokowane nicki i adresy IP", font=ctk.CTkFont(weight="bold"))
        self.bans_title.grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 2))
        self.ban_list = ctk.CTkScrollableFrame(box)
        self.ban_list.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=12)
        self.ban_list.grid_columnconfigure(0, weight=1)
        self.ban_entry = ctk.CTkEntry(box, placeholder_text="nick, adres IP albo grupa (203.0.113.*)")
        self.ban_entry.grid(row=2, column=0, columnspan=2, sticky="ew", padx=12, pady=(8, 6))
        self.ban_entry.bind("<Return>", lambda _e: self.ban_typed())
        self.ban_btn = ctk.CTkButton(box, text="Zablokuj", width=90, command=self.ban_typed, **RED)
        self.ban_btn.grid(row=3, column=1, padx=(0, 12), pady=(0, 12))
        self.ban_time = ctk.CTkOptionMenu(box, values=list(BAN_TIMES), width=120)
        self.ban_time.grid(row=3, column=0, sticky="e", padx=6, pady=(0, 12))

    def build_console(self):
        """Komendy znane z innych strzelanek (kick, ban, map…), te same co w konsoli serwera."""
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=4, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))
        row.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(row, text="Komenda:").grid(row=0, column=0, padx=(4, 8))
        self.line = ctk.CTkEntry(row, placeholder_text="np. status, kick 3, map domki tdm; listę komend pokazuje help")
        self.line.grid(row=0, column=1, sticky="ew")
        self.line.bind("<Return>", lambda _e: self.send_line())
        self.line.bind("<Up>", lambda _e: self.recall(-1))
        self.line.bind("<Down>", lambda _e: self.recall(1))
        self.send_btn = ctk.CTkButton(row, text="Wyślij", width=90, command=self.send_line)
        self.send_btn.grid(row=0, column=2, padx=(8, 0))
        self.past, self.past_at = [], 0           # wysłane komendy: strzałki w górę i w dół

    def build_maps(self, box):
        self.maps_title = ctk.CTkLabel(box, text="Mapy na serwerze", font=ctk.CTkFont(weight="bold"))
        self.maps_title.grid(row=0, column=0, sticky="w", padx=12, pady=(4, 2))
        self.map_list = ctk.CTkScrollableFrame(box)
        self.map_list.grid(row=1, column=0, sticky="nsew", padx=12)
        self.map_list.grid_columnconfigure(0, weight=1)
        self.map_buttons = []
        self.add_btn = ctk.CTkButton(box, text="Wgraj mapy…", height=36, command=self.upload_maps)
        self.add_btn.grid(row=2, column=0, sticky="ew", padx=12, pady=(8, 4))
        self.back_btn = ctk.CTkButton(box, text="Przywróć usunięte mapy z gry", command=self.restore_maps, **GRAY)
        self.back_btn.grid(row=3, column=0, sticky="ew", padx=12, pady=(4, 12))
        self.hidden = []

    def say(self, text, error=False):
        self.note.configure(state="normal", text_color="#ff7b6b" if error else ("gray10", "gray90"))
        self.note.delete("1.0", "end")
        self.note.insert("1.0", text)
        self.note.configure(state="disabled")

    def enable(self):
        """Przyciski: w czasie polecenia i bez połączenia nieczynne."""
        ready = "normal" if self.target and not self.busy else "disabled"
        self.connect_btn.configure(state="disabled" if self.busy else "normal")
        for button in (self.cfg_buttons[0], self.upload_btn, self.restart_btn, self.add_btn, *self.map_buttons):
            button.configure(state=ready)
        self.back_btn.configure(state=ready if self.hidden else "disabled")
        known = ready if self.players else "disabled"        # serwer sprzed 0.3.0.25 nie zna graczy ani komend
        for button in (self.players_btn, self.ban_btn, self.send_btn, *self.player_buttons, *self.ban_buttons):
            button.configure(state=known)

    # --- polecenia w tle ------------------------------------------------------
    def work(self, text, job, done):
        """job() w osobnym wątku, potem done(wynik) w oknie. AdminError = opis błędu na dole okna."""
        if self.busy:
            return
        self.busy = True
        self.enable()
        self.say(text)

        def run():
            try:
                self.results.put((done, job(), None))
            except AdminError as exc:
                self.results.put((done, None, str(exc)))
            except Exception as exc:                # noqa: BLE001 – okno nie może zostać z wyłączonymi przyciskami
                self.results.put((done, None, f"Nieoczekiwany błąd: {exc!r}"))
        threading.Thread(target=run, daemon=True).start()

    def poll(self):
        try:
            done, result, error = self.results.get_nowait()
        except queue.Empty:
            pass
        else:
            if done in (self.players_came, self.newest_came):      # odświeżenie w tle, nie polecenie administratora
                done(result)
                self.after(100, self.poll)
                return
            self.busy = False
            if error:
                self.say(error, error=True)
            else:
                done(result)
            self.enable()
        self.after(100, self.poll)

    def ask(self, command, **data):
        return call(*self.target, command, **data)

    # --- połączenie --------------------------------------------------------------
    def connect(self):
        host, port, login, password = (self.entries[n].get().strip() for n in ("adres", "port", "login", "haslo"))
        number, error = BY_NAME["port"].parse(port or str(GAME_PORT))
        if not host or not login or not password or error:
            self.say("Port to liczba od 1 do 65535." if error else "Wpisz adres serwera, login i hasło administratora.", error=True)
            return
        if self.busy:
            return
        # ustawienia można przygotować przed połączeniem, więc połączenie nie może ich po cichu zastąpić
        keep = self.unsent() and messagebox.askyesno(
            "Niewgrane zmiany", "W oknie są ustawienia, których nie wgrano na serwer.\nZostawić je w oknie? „Nie” pokaże ustawienia z serwera.", parent=self)
        target = host, number, login, password
        self.target, self.players_problem = None, ""
        self.show_players(None)
        self.status.configure(text="Brak połączenia")

        def job():
            answers = target, call(*target, "stan"), call(*target, "ustawienia"), call(*target, "mapy")
            try:
                return *answers, call(*target, "gracze"), ""
            except AdminError as exc:               # serwer sprzed 0.3.0.25: reszta okna działa jak dotąd
                return *answers, None, str(exc)

        def done(result):
            self.target, status, cfg, maps, players, self.players_problem = result
            problem = self.save_memory()
            self.show_status(status)
            if keep:
                self.sent_text = cfg["tekst"]
            else:
                self.show_cfg(cfg["tekst"])
            self.show_maps(maps)
            self.show_players(players)
            self.sync_form()
            self.say("Połączono." + (" W oknie zostały Twoje niewgrane ustawienia." if keep else "") + ("" if status["wersja"] == GAME_VERSION else
                                     f" Uwaga: serwer ma wersję {status['wersja']}, a ten program {GAME_VERSION}.") + problem)
        self.work(f"Łączę się z {host}…", job, done)

    def save_memory(self):
        """Zapamiętuje dane ostatniego udanego połączenia. Zwraca uwagę dla administratora ("" = zapisane)."""
        host, port, login, password = self.target
        data, problem = {"adres": host, "port": port, "login": login, "pamietaj": bool(self.remember.get())}, ""
        try:
            if data["pamietaj"]:
                try:
                    data["haslo"] = sejf.lock(password)
                except OSError as exc:
                    problem = f" Hasła nie udało się zapamiętać: {exc}"
            sejf.write_private(memory_path(), data)
        except OSError as exc:
            problem = f" Danych logowania nie udało się zapamiętać: {exc}"
        return problem

    def remember_clicked(self):
        """Odznaczenie od razu kasuje zapisane hasło; zaznaczenie zapisze je przy najbliższym połączeniu (albo teraz, gdy już jest)."""
        if self.target:
            self.say("Hasło administratora jest zapamiętane na tym komputerze." if self.remember.get() else "Zapisane hasło administratora jest skasowane.")
            problem = self.save_memory()
            if problem:
                self.say(problem.strip(), error=True)
            return
        try:
            saved = read_json(memory_path())
            if isinstance(saved, dict) and not self.remember.get():
                saved.pop("haslo", None)
                sejf.write_private(memory_path(), {**saved, "pamietaj": False})
                self.say("Zapisane hasło administratora jest skasowane.")
        except FileNotFoundError:
            pass
        except (OSError, ValueError) as exc:
            self.say(f"Nie udało się zmienić zapisanych danych: {exc}", error=True)

    def find_newest(self):
        """W osobnym wątku: numer najnowszego wydania. Serwera w internecie nic nie aktualizuje samo, bo przerwałoby to grę."""
        try:
            version = aktualizacja.fetch_news()["version"]
        except aktualizacja.UpdateError:
            return
        self.results.put((self.newest_came, version, None))

    def newest_came(self, version):
        self.newest = version
        if self.target and self.last_status:
            self.show_status(self.last_status)

    def show_status(self, status):
        self.last_status = status
        self.people = status["ludzie"]
        self.status.configure(text=f"Działa: {status['mapa']} · {status['tryb'].lower()} · ludzi {status['ludzie']}, botów {status['boty']}"
                                   f" · wersja {status['wersja']}"
                                   + (f" (jest już nowsza: {self.newest})" if aktualizacja.newer(self.newest, status["wersja"]) else ""))

    # --- serwer.cfg ----------------------------------------------------------------
    def cfg_text(self):
        return self.cfg.get("1.0", "end-1c")

    def show_cfg(self, text, on_server=True):
        self.cfg.delete("1.0", "end")
        self.cfg.insert("1.0", text)
        if on_server:
            self.sent_text = self.cfg_text()
        self.sync_form()

    # --- edytor <-> konfigurator ---
    def text_modified(self):
        """Każda zmiana tekstu, także wklejenie i cofnięcie (Ctrl+Z)."""
        if not self.cfg.edit_modified():
            return
        self.cfg.edit_modified(False)
        if self.sync_job is not None:
            self.after_cancel(self.sync_job)
        self.sync_job = self.after(SYNC_DELAY, self.sync_form)

    def sync_form(self):
        """Tekst -> konfigurator."""
        if self.sync_job is not None:
            self.after_cancel(self.sync_job)
            self.sync_job = None
        values, present, warnings = ServerConfig.parse_text(self.cfg_text())
        # czego nie ma we wgranym pliku, to na serwerze zostaje bez zmian
        base = ServerConfig.parse_text(self.sent_text)[0] if self.sent_text else DEFAULTS
        self.form.show({name: value if name in present else base[name] for name, value in values.items()}, present)
        self.cfg_error.configure(text=(warnings or [""])[0] + (f"  (i {len(warnings) - 1} więcej)" if len(warnings) > 1 else ""))
        (self.cfg_error.grid if warnings else self.cfg_error.grid_remove)()

    def form_changed(self, name, value):
        """Konfigurator -> tekst. Zmieniają się tylko linie, które muszą, więc kursor i przewinięcie zostają."""
        before = self.cfg_text()
        old, new = before.split("\n"), ServerConfig.change_text(before, {name: value}).split("\n")
        first = next((i for i, pair in enumerate(zip(old, new)) if pair[0] != pair[1]), min(len(old), len(new)))
        if old == new:
            return
        self.cfg.tag_remove("changed", "1.0", "end")
        if len(old) == len(new):                    # jedna linia
            self.cfg.delete(f"{first + 1}.0", f"{first + 1}.end")
            self.cfg.insert(f"{first + 1}.0", new[first])
        else:                                       # nowe ustawienie na końcu albo cały nowy plik
            self.cfg.delete("1.0", "end")
            self.cfg.insert("1.0", "\n".join(new))
        line = next((i for i in range(len(new) - 1, -1, -1) if new[i].split(None, 1)[:1] == [name]), first) + 1
        self.cfg.tag_add("changed", f"{line}.0", f"{line}.end")
        self.cfg.see(f"{line}.0")

    def local_maps(self):
        """Bez połączenia konfigurator zna tylko mapy z tego komputera."""
        self.form.set_maps([(mapa.map_key(path), name, [MODE_NAMES[m] for m in modes]) for path, name, _sha, modes in mapa.map_entries()],
                           "na tym komputerze")

    def new_cfg(self):
        if self.may_lose_changes():
            self.show_cfg(ServerConfig.change_text("", {}), on_server=False)
            self.say("Nowy plik z ustawieniami początkowymi. Ustaw go w konfiguratorze albo ręcznie.")

    def unsent(self):
        return self.cfg_text() not in ("", self.sent_text)

    def may_lose_changes(self):
        return not self.unsent() or messagebox.askyesno(
            "Niewgrane zmiany", "W oknie są ustawienia, których nie wgrano na serwer. Porzucić je?", parent=self)

    def fetch_cfg(self):
        if self.may_lose_changes():
            self.work("Pobieram ustawienia…", lambda: self.ask("ustawienia"),
                      lambda cfg: (self.show_cfg(cfg["tekst"]), self.say("To są ustawienia z serwera.")))

    def open_cfg(self):
        path = filedialog.askopenfilename(parent=self, title="Plik ustawień serwera", filetypes=CFG_TYPES,
                                          initialdir=os.path.dirname(self.config_path), initialfile=os.path.basename(self.config_path))
        if not path or not self.may_lose_changes():
            return
        try:
            self.show_cfg(read_text(path, CFG_LIMIT), on_server=False)
        except AdminError as exc:
            self.say(str(exc), error=True)
            return
        self.say("Plik jest wczytany do okna. Możesz go jeszcze poprawić, a potem kliknij „Wgraj ustawienia na serwer”.")

    def save_cfg(self):
        path = filedialog.asksaveasfilename(parent=self, title="Zapisz ustawienia", filetypes=CFG_TYPES, defaultextension=".cfg",
                                            initialfile="serwer-internet.cfg")
        if not path:
            return
        try:
            write_file(path, self.cfg_text().encode("utf-8"))
        except OSError as exc:
            self.say(f"Nie udało się zapisać pliku: {exc}", error=True)
            return
        self.say(f"Zapisano: {path}")

    def upload_cfg(self, then=None):
        text = self.cfg_text()

        def job():
            return self.ask("wgraj_ustawienia", tekst=text), self.ask("ustawienia")

        def done(result):
            answer, cfg = result
            self.show_cfg(cfg["tekst"])
            changes = answer["zmiany"]
            lines = ["Ustawienia są na serwerze. Zaczną działać po kliknięciu „Restart serwera”." if changes else
                     "Plik jest na serwerze, ale żadne ustawienie się nie zmieniło."]
            lines += ["Zmiany: " + "; ".join(changes)] if changes else []
            lines += ["UWAGA – " + text for text in answer["uwagi"]]
            lines.append("Port, adres, login i hasło administratora zostają takie, jakie były na serwerze.")
            self.say("\n".join(lines))
            if then:
                then()
        self.work("Wgrywam ustawienia…", job, done)

    # --- restart ------------------------------------------------------------------
    def restart(self):
        if self.cfg_text() != self.sent_text:
            answer = messagebox.askyesnocancel("Niewgrane zmiany", "W oknie są ustawienia, których nie wgrano na serwer.\n"
                                               "Wgrać je przed restartem?", parent=self)
            if answer is None:
                return
            if answer:
                self.upload_cfg(then=self.restart_now)
                return
        self.restart_now()

    def restart_now(self):
        def job():
            before = self.ask("stan")
            seconds = self.ask("restart")["za"]
            end = time.monotonic() + seconds + RESTART_WAIT
            time.sleep(seconds)
            while time.monotonic() < end:
                try:
                    status = self.ask("stan")
                    if status["start"] != before["start"]:
                        return status, self.ask("mapy")
                except LoginError:
                    raise                           # dalsze próby tylko wydłużyłyby przerwę
                except AdminError:
                    pass                            # serwer właśnie wstaje
                time.sleep(1)
            raise AdminError("Serwer nie odezwał się po restarcie. Sprawdź jego dziennik na VPS: sudo journalctl -u miski-ll -n 50")

        def done(result):
            self.show_status(result[0])
            self.show_maps(result[1])
            self.say(notes + "Serwer działa po restarcie, z ustawieniami ze swojego pliku serwer.cfg. Gracze połączą się sami.")
        warnings = [line for line in self.note.get("1.0", "end-1c").split("\n") if line.startswith("UWAGA")]
        notes = "".join(line + "\n" for line in warnings)      # uwagi do wgranych przed chwilą ustawień zostają na ekranie
        self.work(notes + "Restart serwera. To potrwa kilka sekund…", job, done)

    # --- gracze, blokady i komendy (0.3.0.25) ------------------------------------------
    def show_players(self, answer):
        """answer – odpowiedź na polecenie „gracze” albo None (brak połączenia, za stary serwer)."""
        before, self.players = self.players, answer
        if answer:
            self.show_status(answer["stan"])
        # lista rysuje się od nowa tylko wtedy, gdy coś się zmieniło: nie miga i nie wraca na początek
        same = {k: bool(answer and before) and answer.get(k) == before.get(k) for k in ("gracze", "wyszli", "nicki", "ip", "wyciszeni")}
        if all(same.values()):
            return
        if not (same["gracze"] and same["wyszli"]):
            self.fill_players(answer["gracze"] if answer else [], answer.get("wyszli", []) if answer else [], "Nikt teraz nie gra." if answer else self.players_problem or "Najpierw połącz się z serwerem.")
        if not (same["nicki"] and same["ip"] and same["wyciszeni"]):
            self.fill_bans(answer["nicki"] if answer else [], answer["ip"] if answer else [], answer.get("wyciszeni", []) if answer else [], "Nie ma blokad." if answer else
                           self.players_problem or "Najpierw połącz się z serwerem.")
        self.enable_later()

    def enable_later(self):
        if hasattr(self, "line"):                 # okno jest już całe
            self.enable()

    @staticmethod
    def clear(box, empty):
        for child in box.winfo_children():
            child.destroy()
        if empty:
            ctk.CTkLabel(box, text=empty, text_color="gray60", wraplength=280).grid(row=0, column=0, pady=8)

    def row(self, box, i, title, about, buttons, below=False):
        """Wiersz listy: tytuł, pod nim drobny opis, a po prawej (below: pod opisem) przyciski (napis, wygląd, praca)."""
        ctk.CTkLabel(box, text=title, anchor="w").grid(row=3 * i, column=0, sticky="ew", padx=4, pady=(4, 0))
        ctk.CTkLabel(box, text=about, anchor="w", justify="left", text_color="gray60", font=ctk.CTkFont(size=11)).grid(row=3 * i + 1, column=0, sticky="ew", padx=4, pady=(0, 2 if below else 6))
        out = []
        if below:
            box = ctk.CTkFrame(box, fg_color="transparent")
            box.grid(row=3 * i + 2, column=0, sticky="w", padx=2, pady=(0, 8))
        for col, (text, look, work) in enumerate(buttons, 1):
            out.append(ctk.CTkButton(box, text=text, width=80, height=26, command=work, **look))
            out[-1].grid(row=3 * i, column=col, rowspan=2, padx=3)
        return out

    def fill_players(self, players, left, empty):
        """left: gracze, którzy niedawno wyszli (0.5.5.0) – ich też da się zablokować."""
        self.players_title.configure(text=f"Gracze na serwerze: {len(players)}")
        self.clear(self.player_list, "" if players else empty)
        self.player_buttons = []
        for i, p in enumerate(players):
            about = f"{p['ip']}{' (Twój adres)' if p['ja'] else ''}\nfragi {p['fragi']}, zgony {p['zgony']}{', wyciszony' if p.get('cisza') else ''}"
            # serwer sprzed 0.5.5.0 nie umie wyciszać i nie podaje „cisza”
            mute = [("Odcisz" if p["cisza"] else "Wycisz", GRAY, lambda p=p: self.command(f"{'unmute' if p['cisza'] else 'mute'} {p['nr']}"))] if "cisza" in p else []
            self.player_buttons += self.row(self.player_list, i, f"{p['nr']}. {p['nick']}{'[VIP]' if p.get('vip') else ''}", about, mute + [
                ("Wyrzuć", HONEY, lambda p=p: self.command(f"kick {p['nr']}")), ("Zablokuj…", RED, lambda p=p: self.ask_block(p))], below=True)
        if not left:
            return
        at = len(players) or 1                      # bez graczy pierwszy wiersz zajmuje napis „Nikt teraz nie gra.”
        ctk.CTkLabel(self.player_list, text="Niedawno wyszli", font=ctk.CTkFont(weight="bold")).grid(row=3 * at, column=0, columnspan=4, sticky="w", padx=4, pady=(10, 0))
        today = time.strftime("%d.%m")
        for i, p in enumerate(left, at + 1):
            when = time.strftime("%d.%m, %H:%M", time.localtime(p["kiedy"])).removeprefix(today + ", ")
            self.player_buttons += self.row(self.player_list, i, p["nick"], f"{p['ip']}{' (Twój adres)' if p['ja'] else ''}\nkoniec gry: {when}", [
                ("Zablokuj…", RED, lambda p=p: self.ask_block(p))])

    def fill_bans(self, nicks, ips, muted, empty):
        self.bans_title.configure(text=f"Zablokowane nicki: {len(nicks)}, adresy IP: {len(ips)}" + (f", wyciszeni: {len(muted)}" if muted else ""))
        self.clear(self.ban_list, "" if nicks or ips or muted else empty)
        rows = [(nick, "nick", f'unban "{nick}"') for nick in sorted(nicks, key=str.casefold)]
        rows += [(e["ip"], ban_about(e), f"unbanip {e['ip']}") for e in ips]
        rows += [(m["nick"], f"wyciszony gracz, {m['ip']}", f'unmute "{m["nick"]}"') for m in muted]
        self.ban_buttons = []
        for i, (title, about, line) in enumerate(rows):
            self.ban_buttons += self.row(self.ban_list, i, title, about, [("Odcisz" if line.startswith("unmute") else "Odblokuj", GRAY, lambda line=line: self.command(line))])

    def fetch_players(self):
        self.work("Pobieram listę graczy…", lambda: self.ask("gracze"), lambda answer: (self.show_players(answer), self.say("Lista graczy jest aktualna.")))

    def refresh_players(self):
        """Co kilka sekund, po cichu: tylko gdy widać listę graczy i nie trwa żadne polecenie."""
        self.after(PLAYERS_EVERY, self.refresh_players)
        target = self.target
        if not target or self.busy or not self.players or self.tabs.get() != PLAYERS or not self.winfo_viewable():
            return

        def run():
            try:
                answer = call(*target, "gracze")
            except LoginError as exc:              # hasło zmieniło się na serwerze: okno nie może w kółko wysyłać złego
                answer = str(exc)
            except Exception:                      # noqa: BLE001 – następna próba za chwilę, a błąd pokaże pierwsze kliknięcie
                return
            self.results.put((self.players_came, (target, answer), None))
        threading.Thread(target=run, daemon=True).start()

    def players_came(self, result):
        target, answer = result
        if isinstance(answer, str):
            if target == self.target:
                self.target = None
                self.show_players(None)
                self.status.configure(text="Brak połączenia")
                self.say(answer + " Wpisz aktualny login i hasło, a potem kliknij „Połącz”.", error=True)
            return
        if target == self.target and not self.busy:         # w czasie polecenia przyjdzie nowsza lista
            self.show_players(answer)

    def command(self, *lines, done=None):
        """Wysyła komendy konsoli jedną po drugiej i pokazuje odpowiedzi oraz nową listę graczy."""
        def job():
            answers = [self.ask("komenda", linia=line)["odpowiedz"] for line in lines]
            return "\n".join(answers), self.ask("gracze")

        def show(result):
            text, answer = result
            self.show_players(answer)
            self.say(text)
            if done:
                done()
        self.work("Wysyłam komendę…", job, show)

    def ask_block(self, player):
        name, ip = player["nick"], player["ip"]

        def act(nick, addr, how_long):
            if addr and not self.can_ban_for(how_long):
                return
            self.command(*([f'ban "{name}"'] if nick else []), *([self.ban_ip_line(addr, how_long, name)] if addr else []))
        warning = "UWAGA: to Twój adres IP. Po jego zablokowaniu nikt z Twojego domu nie wejdzie do gry." if player["ja"] else ""
        self.dialog = ask_player(self, name, ip, warning, act)

    def can_ban_for(self, how_long):
        """Serwer sprzed 0.4.0.8 zablokowałby na stałe, więc blokady na czas mu nie wysyłamy."""
        if how_long == "0" or self.players.get("czas"):
            return True
        self.say("Ten serwer nie umie jeszcze blokować na czas. Zainstaluj na nim wersję 0.4.0.8 albo nowszą.", error=True)
        return False

    def ban_ip_line(self, ip, how_long, nick=""):
        return f"banip {ip} {how_long + ' ' if self.players.get('czas') else ''}{nick}".strip()

    def ban_typed(self):
        text, how_long = self.ban_entry.get().strip(), BAN_TIMES[self.ban_time.get()]
        if text and self.players and not self.busy:
            net = parse_ip(text)
            if net is not None:
                if self.can_ban_for(how_long):
                    self.command(self.ban_ip_line(net, how_long), done=lambda: self.ban_entry.delete(0, "end"))
                return
            if how_long != "0":
                self.say("Na czas można zablokować tylko adres IP. Żeby zablokować nick, wybierz „Na stałe”.", error=True)
                return
            text = f'"{text}"' if text.isdecimal() else text      # same cyfry to tutaj nick, nie numer gracza
            self.command(f"ban {text}", done=lambda: self.ban_entry.delete(0, "end"))

    def send_line(self):
        text = self.line.get().strip()
        if not text or not self.target or self.busy:
            return
        if not self.players:
            self.say(self.players_problem, error=True)
            return
        self.past = [line for line in self.past if line != text] + [text]
        self.past_at = len(self.past)
        self.line.delete(0, "end")
        if text.casefold() == "restart":           # przycisk dopilnuje, żeby okno poczekało na serwer
            self.restart()
            return
        self.command(text)

    def recall(self, step):
        self.past_at = max(0, min(len(self.past), self.past_at + step))
        self.line.delete(0, "end")
        self.line.insert(0, self.past[self.past_at] if self.past_at < len(self.past) else "")
        return "break"

    # --- mapy ------------------------------------------------------------------------
    def show_maps(self, answer):
        for child in self.map_list.winfo_children():
            child.destroy()
        self.map_buttons, self.hidden = [], answer["ukryte"]
        self.form.set_maps([(entry["klucz"], entry["nazwa"], entry["tryby"]) for entry in answer["mapy"]], "na serwerze")
        self.maps_title.configure(text=f"Mapy na serwerze: {len(answer['mapy'])}")
        for i, entry in enumerate(answer["mapy"]):
            text = entry["nazwa"] + ("" if entry["z_gry"] else "  (wgrana)")
            ctk.CTkLabel(self.map_list, text=text, anchor="w").grid(row=2 * i, column=0, sticky="ew", padx=4, pady=(4, 0))
            about = entry["klucz"] + "\n" + (", ".join(entry["tryby"]).lower() or "nie da się na niej grać")
            ctk.CTkLabel(self.map_list, text=about, anchor="w", justify="left", text_color="gray60", wraplength=230,
                         font=ctk.CTkFont(size=11)).grid(row=2 * i + 1, column=0, sticky="ew", padx=4, pady=(0, 6))
            button = ctk.CTkButton(self.map_list, text="Usuń", width=60, command=lambda e=entry: self.delete_map(e), **RED)
            button.grid(row=2 * i, column=1, rowspan=2, padx=4)
            self.map_buttons.append(button)
        self.back_btn.configure(text=f"Przywróć usunięte mapy z gry ({len(self.hidden)})" if self.hidden else "Przywróć usunięte mapy z gry")

    def after_maps(self, result):
        text, maps, failed = result
        self.show_maps(maps)
        self.say(text, error=failed)

    def upload_maps(self):
        paths = filedialog.askopenfilenames(parent=self, title="Mapy do wgrania", filetypes=[("Mapy Miśki LL", "*.json")],
                                            initialdir=mapa.user_maps_dir())
        if not paths:
            return

        def job():
            lines, failed = [], False
            for path in paths:
                name = os.path.basename(path)
                try:
                    got = self.ask("wgraj_mape", nazwa=name, tekst=read_text(path, MAP_LIMIT))
                    lines.append(f"{'Podmieniona' if got['podmieniona'] else 'Wgrana'}: {got['nazwa']} ({got['klucz']}). {got['uwaga']}".strip())
                except AdminError as exc:           # jedna zła mapa nie zatrzymuje pozostałych
                    lines.append(f"NIE wgrano {name}: {exc}")
                    failed = True
            return "\n".join(lines), self.ask("mapy"), failed
        self.work("Wgrywam mapy…", job, self.after_maps)

    def delete_map(self, entry):
        about = ("Będzie można ją przywrócić przyciskiem „Przywróć usunięte mapy z gry”." if entry["z_gry"] else
                 "Pliku na serwerze nie da się odzyskać. Twoja kopia na tym komputerze zostaje.")
        if messagebox.askyesno("Usunąć mapę?", f"Usunąć z serwera mapę „{entry['nazwa']}”?\n\n{about}", parent=self):
            self.work("Usuwam mapę…", lambda: (self.ask("usun_mape", klucz=entry["klucz"]),
                                               (f"Usunięto: {entry['nazwa']}.", self.ask("mapy"), False))[1], self.after_maps)

    def restore_maps(self):
        self.work("Przywracam mapy…", lambda: (self.ask("przywroc_mapy"), ("Mapy z gry są znowu na serwerze.", self.ask("mapy"), False))[1],
                  self.after_maps)
