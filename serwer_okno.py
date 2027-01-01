"""Okno serwera Miśki LL (CustomTkinter).

Serwer startuje od razu z ostatnimi ustawieniami (pierwsze uruchomienie: Leśna Polana, 6 botów,
poziom 30). W oknie najpierw wybiera się tryb gry, a potem mapę – na liście są tylko mapy, na których da się
w ten tryb grać (0.3.0.0). Można też zmienić limit flag, fragów albo rund, liczbę botów i ich poziom,
a przycisk [Restart] uruchamia serwer z nowymi ustawieniami po 5 sekundach. Gracze
dostają ostrzeżenie w grze, a po restarcie same łączą się ponownie i wczytują nową mapę.

Kliknięcie nicka gracza na liście pyta, co zablokować: nick (zablokowane.json – gracz wejdzie
dopiero pod inną nazwą), adres IP jego komputera (zablokowane_ip.json – nie wejdzie pod żadną
nazwą) albo jedno i drugie. Przyciski „Zablokowane nicki” i „Zablokowane IP” pozwalają je
przejrzeć, odblokować albo dopisać ręcznie.

Sam serwer (GameServer z server.py) działa w osobnym wątku; okno co chwilę odczytuje
listę graczy i dziennik. Blokada (lock) wstrzymuje serwer na ułamek sekundy, gdy okno
czyta jego stan albo blokuje nick. Nowa mapa jest sprawdzana bez blokady – serwer gra na
własnym obiekcie mapy (GameMap), więc sprawdzanie innej mapy mu nie przeszkadza.

Ustawienia się przewijają (0.3.0.9), a [Restart] jest zawsze widoczny. Na ich końcu jest lista map, z których losuje
głosowanie (mapy_losowane); zaznaczone wszystkie = także te, które ktoś doda później.

Po każdej rundzie gracze głosują na mapę i tryb (0.0.4.4) – górny napis pokazuje, na czym serwer
gra teraz. Ustawienia po lewej to dalej to, z czym serwer wystartuje po [Restart].

Ustawienia są w pliku serwer.cfg (0.1.2.0). [Restart] czyta go od nowa, więc działają też zmiany wpisane
ręcznie, a do pliku zapisuje tylko to, co zmieniono w oknie.
"""
import os
import queue
import subprocess
import sys
import threading
import time
from tkinter import TclError, messagebox

import customtkinter as ctk

from ai import LEVEL_MAX, LEVEL_MIN
from common import GAME_VERSION, MODE_BOMB, MODE_CTF, MODE_DM, MODE_NAMES, MODE_TDM, ROUND_MODES, TEAM_NAMES, TEST_BUILD
import dziennik
import mapa
import okno_zarzadzania
import server
import settings
from zarzadzanie import BAN_TIMES, ban_about, ban_seconds, ip_group
from serwer_cfg import BOMB_FUSE_MAX, BOMB_FUSE_MIN, BOTS_ALONE_MAX, BOTS_ALONE_MIN, BY_NAME, FRAG_LIMIT_MAX, ROUNDS_LIMIT_MAX, TEAM_FRAG_LIMIT_MAX, random_name

# „Żadna mapa wybrana do losowania nie ma trybu …” (0.3.0.9)
MODE_OF = {MODE_CTF: "flag", MODE_TDM: "walki drużynowej", MODE_DM: "„każdy na każdego”", MODE_BOMB: "podkładania bomby"}
WINDOW_TITLE = "Miśki LL – serwer"   # początek tytułu okna (po nim szuka go druga kopia)
RESTART_DELAY = 5            # sekundy od kliknięcia [Restart] do startu z nowymi ustawieniami
AUTO_RESTARTS, AUTO_RESTART_WINDOW = 3, 300   # 0.1.0.0: tyle samoczynnych restartów po awarii w tylu sekundach
HONEY, HONEY_HOVER = "#e0a020", "#c08410"
MODES = {"Flagi (CTF)" if mode == MODE_CTF else name: mode for mode, name in MODE_NAMES.items()}   # lista „Tryb gry”
NO_MAPS = "(brak map do tego trybu)"
YES, NO = "Tak", "Nie"
SKILL_LOW, SKILL_HIGH = BY_NAME["wyrownywanie"].low, BY_NAME["wyrownywanie"].high   # autobalans: co ile meczów
SKILL_START = 10             # tyle meczów pokazuje suwak, zanim ktoś włączy autobalans


class ServerWindow(ctk.CTk):
    def __init__(self, args, cfg, in_file, warnings=()):
        super().__init__()
        self.args = args
        self.cfg = dict(cfg)                   # z czym serwer gra (plik serwer.cfg + opcje z wiersza poleceń)
        self.file_cfg = dict(in_file)          # co było w serwer.cfg, gdy ostatnio go czytaliśmy
        self.start_warnings = list(warnings)
        self.lines = queue.Queue()             # dziennik z wątku serwera
        self.lock = threading.Lock()
        self.game = None                       # działający GameServer
        self.stop = None
        self.auto_restarts = []                 # 0.1.0.0: chwile samoczynnych restartów po awarii wątku serwera
        self.thread = None
        self.errors = dziennik.ErrorSeries()    # 0.3.0.12: błędy przy odświeżaniu okna
        self.countdown = 0
        self.pending = None                    # (cfg, mapa, zapis) czekające na restart (patrz on_restart)
        self.banned = server.BanList()         # zablokowane nicki (wspólne dla kolejnych restartów)
        self.banned_ips = server.IpBanList()   # zablokowane adresy IP (też wspólne dla restartów)
        self.mutes = server.MuteList()         # wyciszeni gracze (też wspólni)
        self.start_warnings += [bans.warning for bans in (self.banned, self.banned_ips) if bans.warning]
        self.stats = server.open_stats(args.config)   # wyniki graczy (też wspólne)
        self.row_players = {}                  # numer wiersza listy graczy -> (nick, adres IP) człowieka
        self.hover_line = None
        self.ban_window = None
        self.ip_window = None
        self.remote_window = None

        self.title(f"{WINDOW_TITLE} {GAME_VERSION}" + (" – WERSJA TESTOWA" if TEST_BUILD else ""))
        # 0.3.0.7: na środku i u góry ekranu; położenie jest w pikselach ekranu, a rozmiar rośnie ze skalowaniem Windows
        left = max(0, round((self.winfo_screenwidth() - 1000 * self._get_window_scaling()) / 2))
        # 0.3.0.9: na niskim ekranie okno jest niższe (zostaje miejsce na pasek tytułu i pasek zadań), a ustawienia się przewijają
        height = max(480, min(730, round(self.winfo_screenheight() / self._get_window_scaling()) - 90))
        self.geometry(f"1000x{height}+{left}+0")
        self.minsize(860, 480)
        icon = os.path.join(base_dir(), "miski.ico")
        if sys.platform == "win32" and os.path.isfile(icon):
            try:
                self.iconbitmap(icon)
            except Exception:  # noqa: BLE001 – brak ikony nie przeszkadza
                pass
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.build_settings()
        self.build_status()
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(50, self.first_start)
        self.after(200, self.refresh)

    # --- wygląd ------------------------------------------------------------
    def build_settings(self):
        box = ctk.CTkFrame(self, width=350)
        box.grid(row=0, column=0, sticky="nsw", padx=(12, 6), pady=12)
        box.grid_propagate(False)
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(box, text="Ustawienia serwera", font=ctk.CTkFont(size=18, weight="bold")).grid(
            row=0, column=0, sticky="w", padx=14, pady=(14, 6))
        # 0.1.2.0: plik ustawień do ręcznej edycji (leży w ukrytym folderze, więc trudno go znaleźć samemu)
        ctk.CTkButton(box, text=os.path.basename(self.args.config.path)[:14], width=90, fg_color="gray35",
                      hover_color="gray25", command=self.open_config).grid(row=0, column=0, columnspan=2, sticky="e",
                                                                          padx=14, pady=(14, 6))

        # 0.3.0.9: ustawienia się przewijają, więc nowe można dokładać bez ścieśniania; nagłówek i [Restart] są zawsze widoczne
        self.form = form = ctk.CTkScrollableFrame(box, fg_color="transparent")
        form.grid(row=1, column=0, columnspan=2, sticky="nsew")
        form.grid_columnconfigure(0, weight=1)
        canvas = form._parent_canvas
        if sys.platform == "win32":                # CustomTkinter przewija 20 pikseli na ząbek kółka – za wolno
            canvas.configure(yscrollincrement=3)
        elif sys.platform.startswith("linux") and int(ctk.__version__.split(".")[0]) < 6:   # a na Linuksie do wersji 5 nie obsługuje kółka wcale
            canvas.configure(yscrollincrement=30)
            for button, step in (("<Button-4>", -2), ("<Button-5>", 2)):
                self.bind_all(button, lambda event, step=step: self.scroll_form(event, step), add=True)

        # 0.3.0.0: najpierw tryb, potem mapa – lista map pokazuje tylko te, które pasują do trybu
        ctk.CTkLabel(form, text="Tryb gry").grid(row=1, column=0, sticky="w", padx=8)
        self.mode_menu = ctk.CTkOptionMenu(form, values=list(MODES), dynamic_resizing=False, command=lambda _v: self.mode_changed())
        self.mode_menu.grid(row=2, column=0, columnspan=2, sticky="ew", padx=8)

        self.map_title = ctk.CTkLabel(form, text="Mapa")
        self.map_title.grid(row=3, column=0, sticky="w", padx=8, pady=(12, 0))
        self.map_menu = ctk.CTkOptionMenu(form, values=["…"], dynamic_resizing=False, width=250, command=self.map_chosen)
        self.map_menu.grid(row=4, column=0, sticky="ew", padx=(8, 4))
        ctk.CTkButton(form, text="↻", width=34, command=self.load_map_list).grid(row=4, column=1, padx=(0, 8))

        self.limit_label = ctk.CTkLabel(form, text="")
        self.limit_label.grid(row=5, column=0, columnspan=2, sticky="w", padx=8, pady=(12, 0))
        # jeden suwak: w trybie flag – ile przechwyceń, w dwóch następnych – ile fragów (misia albo całej drużyny),
        # w podkładaniu bomby – ile wygranych rund
        self.limit = ctk.CTkSlider(form, from_=1, to=10, number_of_steps=9, command=lambda _v: self.update_labels())
        self.limit.grid(row=6, column=0, columnspan=2, sticky="ew", padx=8)

        self.bots_label = ctk.CTkLabel(form, text="")
        self.bots_label.grid(row=7, column=0, columnspan=2, sticky="w", padx=8, pady=(12, 0))
        self.bots = ctk.CTkSlider(form, from_=0, to=16, number_of_steps=16, command=lambda _v: self.update_labels())
        self.bots.grid(row=8, column=0, columnspan=2, sticky="ew", padx=8)

        self.level_label = ctk.CTkLabel(form, text="")
        self.level_label.grid(row=9, column=0, columnspan=2, sticky="w", padx=8, pady=(12, 0))
        self.level = ctk.CTkSlider(form, from_=LEVEL_MIN, to=LEVEL_MAX, number_of_steps=LEVEL_MAX - LEVEL_MIN,
                                   command=lambda _v: self.update_labels())
        self.level.grid(row=10, column=0, columnspan=2, sticky="ew", padx=8)

        # tylko w podkładaniu bomby: czas do wybuchu (0.3.0.8) i jak długo boty grają bez ludzi (0.3.0.5)
        self.bomb_box = ctk.CTkFrame(form, fg_color="transparent")
        self.bomb_box.grid(row=11, column=0, columnspan=2, sticky="ew", padx=8)
        self.bomb_box.grid_columnconfigure(0, weight=1)
        self.fuse_label, self.fuse = self.labelled_slider(self.bomb_box, 0, BOMB_FUSE_MIN, BOMB_FUSE_MAX)
        self.alone_label, self.alone = self.labelled_slider(self.bomb_box, 2, BOTS_ALONE_MIN, BOTS_ALONE_MAX)

        # 0.3.0.24: nazwa serwera; 0.3.0.17: hasło serwera i port (hasło widoczne, bo trzeba je podać graczom)
        password_box = ctk.CTkFrame(form, fg_color="transparent")
        password_box.grid(row=12, column=0, columnspan=2, sticky="ew", padx=8, pady=(14, 0))
        password_box.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(password_box, text="Nazwa:").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.name = ctk.CTkEntry(password_box, placeholder_text="puste = losowa")
        self.name.grid(row=0, column=1, columnspan=2, sticky="ew")
        ctk.CTkLabel(password_box, text="Hasło:").grid(row=1, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.password = ctk.CTkEntry(password_box, placeholder_text="puste = bez hasła")
        self.password.grid(row=1, column=1, columnspan=2, sticky="ew", pady=(8, 0))
        # port serwera i powrót do domyślnego
        ctk.CTkLabel(password_box, text="Port:").grid(row=2, column=0, sticky="w", padx=(0, 8), pady=(8, 0))
        self.port = ctk.CTkEntry(password_box, width=80)
        self.port.grid(row=2, column=1, sticky="ew", pady=(8, 0))
        ctk.CTkButton(password_box, text=f"Domyślny ({server.GAME_PORT})", width=130, fg_color="gray35", hover_color="gray25",
                      command=lambda: self.set_port(server.GAME_PORT)).grid(row=2, column=2, padx=(8, 0), pady=(8, 0))

        # 0.0.6.37: przedrostek „Bot-” przed imionami botów (włączony – „Bot-Gumiś”, wyłączony – „Gumiś”)
        self.prefix = ctk.CTkCheckBox(form, text="Przedrostek „Bot-” przed imionami botów")
        self.prefix.grid(row=13, column=0, columnspan=2, sticky="w", padx=8, pady=(14, 0))

        # 0.5.2.5: drużyny (każdy tryb poza „każdy na każdego”) – dwa niezależne przełączniki Tak/Nie
        teams = ctk.CTkFrame(form, fg_color="transparent")
        teams.grid(row=14, column=0, columnspan=2, sticky="ew", padx=8, pady=(12, 0))
        teams.grid_columnconfigure(0, weight=1)
        self.choice_btn, self.balance_btn = (ctk.CTkSegmentedButton(teams, values=[YES, NO], width=120, dynamic_resizing=False,
                                                                    command=lambda _v: self.update_labels()) for _ in range(2))
        for row, text, button in ((0, "Drużyny wybierają użytkownicy:", self.choice_btn), (1, "Autobalans:", self.balance_btn)):
            ctk.CTkLabel(teams, text=text).grid(row=row, column=0, sticky="w", pady=(6 if row else 0, 0))
            button.grid(row=row, column=1, sticky="e", pady=(6 if row else 0, 0))
        self.skill_box = ctk.CTkFrame(form, fg_color="transparent")          # co ile meczów; widać go tylko z autobalansem
        self.skill_box.grid(row=15, column=0, columnspan=2, sticky="ew", padx=8)
        self.skill_box.grid_columnconfigure(0, weight=1)
        self.skill_label = ctk.CTkLabel(self.skill_box, text="")
        self.skill_label.grid(row=0, column=0, sticky="w")
        self.skill = ctk.CTkSlider(self.skill_box, from_=SKILL_LOW, to=SKILL_HIGH, number_of_steps=SKILL_HIGH - SKILL_LOW,
                                   command=lambda _v: self.update_labels())
        self.skill.grid(row=1, column=0, sticky="ew")

        # 0.5.0.4: limity dla ludzi; suwak -> (napis, suwak)
        limits = ctk.CTkFrame(form, fg_color="transparent")
        limits.grid(row=18, column=0, columnspan=2, sticky="ew", padx=8)
        limits.grid_columnconfigure(0, weight=1)
        self.people = {}
        for i, name in enumerate([n for n in server.LIVE_SETTINGS if BY_NAME[n].low is not None]):
            setting = BY_NAME[name]
            low = 0 if setting.off_zero else setting.low
            self.people[name] = self.labelled_slider(limits, 2 * i, low, setting.high)

        # 0.3.0.9: z których map losuje głosowanie po rundzie (na końcu, bo lista bywa długa)
        self.vote_title = ctk.CTkLabel(form, text="")
        self.vote_title.grid(row=19, column=0, columnspan=2, sticky="w", padx=8, pady=(16, 0))
        buttons = ctk.CTkFrame(form, fg_color="transparent")
        buttons.grid(row=20, column=0, columnspan=2, sticky="ew", padx=8, pady=(4, 6))
        for text, on in (("Zaznacz wszystkie", True), ("Odznacz wszystkie", False)):
            ctk.CTkButton(buttons, text=text, width=135, height=26, fg_color="gray35", hover_color="gray25",
                          command=lambda on=on: self.check_all_maps(on)).pack(side="left", padx=(0, 8))
        self.vote_box = ctk.CTkFrame(form, fg_color="transparent")
        self.vote_box.grid(row=21, column=0, columnspan=2, sticky="ew", padx=8, pady=(0, 10))

        # ostrzeżenie o mapach do losowania stoi pod przewijaną listą, żeby było widać je od razu po odznaczeniu mapy
        self.vote_warning = ctk.CTkLabel(box, text="", justify="left", anchor="w", wraplength=310)
        self.vote_warning.grid(row=2, column=0, columnspan=2, sticky="ew", padx=14, pady=(8, 0))
        ctk.CTkLabel(box, text="Ludzie zajmują miejsca botów. Zmiany zaczną\ndziałać po kliknięciu [Restart].",
                     justify="left", text_color="gray70").grid(row=3, column=0, columnspan=2, sticky="w",
                                                               padx=14, pady=(10, 4))
        self.restart_btn = ctk.CTkButton(box, text="Restart", height=40, fg_color=HONEY, hover_color=HONEY_HOVER,
                                         text_color="#2a1a05", text_color_disabled="#6b4a10",
                                         font=ctk.CTkFont(size=16, weight="bold"),
                                         command=self.on_restart)
        self.restart_btn.grid(row=4, column=0, columnspan=2, sticky="ew", padx=14, pady=(4, 6))
        self.note = ctk.CTkLabel(box, text="", wraplength=290, justify="left")
        self.note.grid(row=5, column=0, columnspan=2, sticky="w", padx=14, pady=(0, 8))
        self.show_cfg(self.cfg)

    def labelled_slider(self, box, row, low, high):
        """Napis i pod nim suwak."""
        label = ctk.CTkLabel(box, text="", justify="left")
        label.grid(row=row, column=0, sticky="w", pady=(12, 0))
        slider = ctk.CTkSlider(box, from_=low, to=high, number_of_steps=high - low,
                               command=lambda _v: self.update_labels())
        slider.grid(row=row + 1, column=0, sticky="ew")
        return label, slider

    def scroll_form(self, event, step):
        """Kółko myszy nad ustawieniami (Linux)."""
        canvas = self.form._parent_canvas
        if str(event.widget).startswith(str(canvas)) and canvas.yview() != (0.0, 1.0):
            canvas.yview_scroll(step, "units")

    def build_status(self):
        box = ctk.CTkFrame(self)
        box.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(3, weight=1)
        box.grid_rowconfigure(5, weight=1)
        self.status = ctk.CTkLabel(box, text="Uruchamiam serwer…", font=ctk.CTkFont(size=16, weight="bold"),
                                   justify="left", anchor="w")
        self.status.grid(row=0, column=0, sticky="ew", padx=14, pady=(14, 0))
        self.address = ctk.CTkLabel(box, text="", text_color="gray70", anchor="w")
        self.address.grid(row=1, column=0, sticky="ew", padx=14)
        self.show_address()
        head = ctk.CTkFrame(box, fg_color="transparent")
        head.grid(row=2, column=0, sticky="ew", padx=14, pady=(10, 2))
        head.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(head, text="Gracze", font=ctk.CTkFont(weight="bold"), anchor="w").grid(row=0, column=0)
        ctk.CTkLabel(head, text="   kliknij gracza, aby go zablokować", text_color="gray60",
                     anchor="w").grid(row=0, column=1, sticky="w")
        self.ban_btn = ctk.CTkButton(head, text="Zablokowane nicki", width=170, command=self.open_ban_window)
        self.ban_btn.grid(row=0, column=2)
        self.ip_btn = ctk.CTkButton(head, text="Zablokowane IP", width=150, command=self.open_ip_window)
        self.ip_btn.grid(row=0, column=3, padx=(6, 0))
        self.players = ctk.CTkTextbox(box, font=ctk.CTkFont(family="Consolas", size=13), wrap="none")
        self.players.grid(row=3, column=0, sticky="nsew", padx=14)
        inner = self.players._textbox            # zwykły tk.Text pod spodem: kliknięcia i podświetlenie
        inner.tag_configure("hover", background="#5a3d0c", foreground="#ffd27a")
        inner.bind("<Button-1>", self.on_player_click)
        inner.bind("<Motion>", self.on_player_motion)
        inner.bind("<Leave>", lambda _e: self.set_hover(None))
        ctk.CTkLabel(box, text="Dziennik", font=ctk.CTkFont(weight="bold"), anchor="w").grid(
            row=4, column=0, sticky="ew", padx=14, pady=(10, 0))
        self.log = ctk.CTkTextbox(box, font=ctk.CTkFont(family="Consolas", size=12), wrap="word")
        self.log.grid(row=5, column=0, sticky="nsew", padx=14, pady=(0, 14))
        # 0.3.0.21: ustawienia, restart i mapy serwera na VPS
        ctk.CTkButton(box, text="Serwer w internecie…", width=180, command=self.open_remote_window).grid(
            row=6, column=0, sticky="e", padx=14, pady=(0, 14))
        for tb in (self.players, self.log):
            tb.configure(state="disabled")

    def load_map_list(self):
        """Czyta foldery map od nowa: jakie są mapy i w które tryby da się na nich grać."""
        self.maps = [(mapa.map_key(path), name, mapa.modes_of(path)) for path, name in server.map_choices()]
        self.show_vote_maps([entry for entry in self.maps if entry[0] and entry[2]])
        current = mapa.canonical_key(self.cfg.get("mapa") or "")
        if current and current not in [key for key, _, _ in self.maps]:    # mapa spoza folderów map (pełna ścieżka)
            path = mapa.find_map(current)
            self.maps.append((current, os.path.basename(current), mapa.modes_of(path) if path else []))
        self.show_maps()

    def show_maps(self):
        """Lista „Mapa”: tylko mapy do wybranego trybu. Zostaje mapa, którą ostatnio wybrano, a gdy do trybu nie
        pasuje – pierwsza z listy (po powrocie do poprzedniego trybu wraca tamta)."""
        mode = MODES[self.mode_menu.get()]
        self.map_files = {}
        for key, name, modes in self.maps:
            if mode in modes:
                self.map_files[f"{len(self.map_files) + 1}. {name}"] = key
        labels = list(self.map_files) or [NO_MAPS]
        self.map_menu.configure(values=labels, state="normal" if self.map_files else "disabled")
        self.map_menu.set(next((lb for lb, key in self.map_files.items() if key == self.wanted_map), labels[0]))
        self.map_title.configure(text=f"Mapa  (do tego trybu: {len(self.map_files)} z {len(self.maps)})")
        self.update_vote_labels()

    def map_chosen(self, label):
        self.wanted_map = self.map_files.get(label, self.wanted_map)
        self.update_vote_labels()

    # --- mapy do losowania (0.3.0.9) -----------------------------------------
    def show_vote_maps(self, maps):
        """Lista map z polami do zaznaczania; pod nazwą – trybów, których na mapie nie ma."""
        for child in self.vote_box.winfo_children():
            child.destroy()
        self.vote_checks = []                       # [(klucz mapy, tryby, pole)]
        for key, name, modes in maps:
            check = ctk.CTkCheckBox(self.vote_box, text=name, command=self.vote_map_clicked)
            if self.vote_keys is None or key in self.vote_keys:
                check.select()
            lacks = [MODE_OF[mode] for mode in MODES.values() if mode not in modes]
            check.pack(anchor="w", pady=(4, 0 if lacks else 4))
            if lacks:
                ctk.CTkLabel(self.vote_box, text="bez " + ", ".join(lacks), text_color="gray60", height=18, justify="left",
                             wraplength=255, font=ctk.CTkFont(size=11)).pack(anchor="w", padx=(32, 0), pady=(0, 4))
            self.vote_checks.append((key, modes, check))

    def checked_maps(self):
        """[(klucz, tryby)] zaznaczonych map."""
        return [(key, modes) for key, modes, check in self.vote_checks if check.get()]

    def vote_map_clicked(self):
        checked = {key for key, _ in self.checked_maps()}
        # zaznaczone wszystkie = None: mapy dodane później też będą losowane
        self.vote_keys = None if len(checked) == len(self.vote_checks) else checked
        self.update_vote_labels()

    def check_all_maps(self, on):
        for _, _, check in self.vote_checks:
            (check.select if on else check.deselect)()
        self.vote_map_clicked()

    def update_vote_labels(self):
        """Ile map jest zaznaczonych i ostrzeżenie o trybach, których przez ten wybór nie będzie w głosowaniu."""
        checked = self.checked_maps()
        self.vote_title.configure(text=f"Mapy do losowania po rundzie: {len(checked)} z {len(self.vote_checks)}")
        lost = [MODE_OF[mode] for mode in MODES.values()
                if any(mode in modes for _, modes, _ in self.vote_checks) and not any(mode in modes for _, modes in checked)]
        text, color = "", "#ffcc55"
        if not checked and self.vote_checks:
            text, color = "Zaznacz przynajmniej jedną mapę do losowania.", "#ff7b6b"
        elif lost:
            text = f"Żadna mapa wybrana do losowania nie ma trybu {' ani '.join(lost)}, więc nie będzie go w głosowaniu."
        elif checked and self.map_files.get(self.map_menu.get()) not in [key for key, _ in checked]:
            text, color = "Mapa na start nie jest zaznaczona do losowania, więc po pierwszej rundzie gra przejdzie na inną.", "gray70"
        self.vote_warning.configure(text=text, text_color=color)
        (self.vote_warning.grid if text else self.vote_warning.grid_remove)()

    def show_address(self):
        ip = server.local_ip()
        addr = f"Adres tego komputera: {ip}, port {self.args.port}" if ip else f"Port {self.args.port}"
        self.address.configure(text=addr + "   (gra zwykle znajduje serwer sama)")

    def set_port(self, port):
        self.port.delete(0, "end")
        self.port.insert(0, str(port))

    def show_name(self, name):
        self.name.delete(0, "end")
        if name:                                    # pusty wpis zasłoniłby podpowiedź
            self.name.insert(0, name)

    def show_cfg(self, cfg):
        every = cfg.get("wyrownywanie", 0)
        self.choice_btn.set(YES if cfg.get("druzyny") == server.TEAMS_CHOICE else NO)
        self.balance_btn.set(YES if every else NO)
        self.skill.set(every or SKILL_START)
        self.wanted_map = mapa.canonical_key(cfg["mapa"] or "")
        self.vote_keys = server.chosen_maps(cfg["mapy_losowane"])[0]      # None = wszystkie
        self.mode_menu.set(next(k for k, v in MODES.items() if v == cfg["tryb"]))
        self.limits = {MODE_CTF: cfg["limit"], MODE_DM: cfg.get("fragi", server.FRAG_LIMIT),
                       MODE_TDM: cfg.get("fragi_druzyn", server.TEAM_FRAG_LIMIT),
                       **dict.fromkeys(ROUND_MODES, cfg["rundy"])}
        self.load_map_list()
        self.limit_mode = None
        self.mode_changed()
        self.bots.set(cfg["boty"])
        self.level.set(cfg["poziom"])
        self.fuse.set(cfg["wybuch"])
        self.alone.set(cfg["boty_same"])
        for name, (_, slider) in self.people.items():
            slider.set(cfg[name])
        self.show_name(cfg["nazwa"])
        self.password.delete(0, "end")
        if cfg["haslo"]:                            # pusty wpis zasłoniłby podpowiedź
            self.password.insert(0, cfg["haslo"])
        self.set_port(cfg["port"])
        (self.prefix.select if cfg.get("przedrostek", True) else self.prefix.deselect)()
        self.update_labels()

    def mode_changed(self):
        """Inny tryb: inna lista map, a suwak limitu przełącza się między flagami (1–10), fragami misia (1–50),
        fragami drużyny (1–100) i wygranymi rundami (1–20, wspólne dla obu trybów rundowych)."""
        mode = MODES[self.mode_menu.get()]
        self.keep_limit()
        self.show_maps()
        self.limit_mode = mode
        # suwak flag kończy się na 10, ale w serwer.cfg można wpisać do 20 – wtedy sięga do tej wartości
        top = {MODE_CTF: max(10, self.limits[MODE_CTF]), MODE_DM: FRAG_LIMIT_MAX,
               MODE_TDM: TEAM_FRAG_LIMIT_MAX, **dict.fromkeys(ROUND_MODES, ROUNDS_LIMIT_MAX)}[mode]
        self.limit.configure(from_=1, to=top, number_of_steps=top - 1)
        self.limit.set(self.limits[mode])
        (self.bomb_box.grid if mode in ROUND_MODES else self.bomb_box.grid_remove)()
        self.update_labels()

    def keep_limit(self):
        """Zapamiętuje suwak limitu dla trybu, który był wybrany."""
        if self.limit_mode is not None:
            same = ROUND_MODES if self.limit_mode in ROUND_MODES else (self.limit_mode,)
            self.limits.update(dict.fromkeys(same, int(self.limit.get())))

    def update_labels(self):
        what = {MODE_CTF: "Wygrana po przechwyceniu flag", MODE_DM: "Wygrana po fragach",
                MODE_TDM: "Wygrana po fragach całej drużyny",
                **dict.fromkeys(ROUND_MODES, "Wygrana po wygranych rundach")}[MODES[self.mode_menu.get()]]
        value = int(self.limit.get())
        self.limit_label.configure(text=f"{what}: {value}")
        bots = int(self.bots.get())
        self.bots_label.configure(text=f"Miejsca dla botów: {bots}")
        level = int(self.level.get())
        self.level_label.configure(text=f"Poziom botów: {level}  (trafiają {level} na 100 strzałów)")
        self.alone_label.configure(text=f"Bez ludzi w rundzie boty odpadają po: {round(self.alone.get())} s")
        self.fuse_label.configure(text=f"Wybuch bomby po podłożeniu: {round(self.fuse.get())} s")
        limits = self.people_limits()
        for name, text in (("limit_graczy", f"Ilu ludzi może grać naraz: {limits['limit_graczy']}"),
                           ("limit_z_adresu", f"...w tym z jednego adresu IP: {limits['limit_z_adresu']}"),
                           ("limit_wejsc", f"Limit wejść do gry na minutę: {limits['limit_wejsc'] or 'wyłączony'}\n"
                                           f"(z jednego adresu IP: {server.joins_text(limits['limit_wejsc'], limits['limit_z_adresu'])})"),
                           ("limit_wiadomosci", f"Wiadomości jednego gracza w {server.CHAT_WINDOW:.0f} s: {limits['limit_wiadomosci']}")):
            self.people[name][0].configure(text=text)
        every = self.skill_every()
        if every:
            self.skill_label.configure(text=f"Wyrównanie skuteczności drużyn co {server.count_word(every, 'mecz', 'mecze', 'meczów')}")
        (self.skill_box.grid if every else self.skill_box.grid_remove)()

    def people_limits(self):
        return {name: round(slider.get()) for name, (_, slider) in self.people.items()}

    def skill_every(self):
        """Co ile meczów autobalans wyrównuje drużyny; 0 = bez autobalansu."""
        return round(self.skill.get()) if self.balance_btn.get() == YES else 0

    def chosen_cfg(self):
        self.keep_limit()
        return {"mapa": self.map_files.get(self.map_menu.get(), self.cfg["mapa"]),
                "mapy_losowane": "" if self.vote_keys is None else ", ".join(key for key, _ in self.checked_maps()),
                "tryb": MODES[self.mode_menu.get()], "limit": self.limits[MODE_CTF], "fragi": self.limits[MODE_DM],
                "fragi_druzyn": self.limits[MODE_TDM], "rundy": self.limits[MODE_BOMB],
                "wybuch": round(self.fuse.get()), "boty_same": round(self.alone.get()),
                "boty": int(self.bots.get()), "poziom": int(self.level.get()), "przedrostek": bool(self.prefix.get()),
                "druzyny": server.TEAMS_CHOICE if self.choice_btn.get() == YES else server.TEAMS_AUTO, "wyrownywanie": self.skill_every(),
                **self.people_limits(),
                "nazwa": settings.clean_server_name(self.name.get()), "haslo": settings.clean_password(self.password.get()),
                "port": BY_NAME["port"].parse(self.port.get().strip() or str(server.GAME_PORT))[0]}

    def say(self, text, error=False):
        self.note.configure(text=text, text_color="#ff7b6b" if error else ("gray10", "gray90"))

    def open_config(self):
        """Otwiera serwer.cfg w Notatniku (pliki .cfg nie mają w Windows swojego programu)."""
        path = self.args.config.path
        try:
            if sys.platform == "win32":
                subprocess.Popen(["notepad.exe", path])
                ok = True
            else:
                ok = mapa.open_in_system(path)
        except OSError:
            ok = False
        self.say("Po zapisaniu pliku kliknij [Restart]." if ok else f"Plik ustawień: {path}", error=not ok)

    def open_remote_window(self):
        """Zarządzanie serwerem na innym komputerze; z serwerem w tym oknie nie ma nic wspólnego."""
        if self.remote_window is not None and self.remote_window.winfo_exists():
            self.remote_window.focus()
            return
        self.remote_window = okno_zarzadzania.RemoteWindow(self, self.args.config.path)

    # --- serwer ------------------------------------------------------------
    def first_start(self):
        self.write_log(f"Plik ustawień serwera: {self.args.config.path}")
        for text in self.start_warnings:
            self.write_log("UWAGA – " + text)
        if self.cfg["admin_login"] or self.cfg["admin_haslo"]:
            self.write_log("admin_login i admin_haslo działają tylko w serwerze bez okna (np. na VPS); tym serwerem steruje to okno.")
        self.start_first_game()
        self.baseline = self.chosen_cfg()          # co okno pokazuje przed zmianami administratora

    def start_first_game(self):
        game_map, error = server.read_map(self.cfg["mapa"], self.cfg["tryb"])
        if game_map is None:                       # zapisana mapa zniknęła albo nie pasuje: pierwsza grywalna z listy
            self.write_log(error)
            wanted = [self.cfg["tryb"]] + [mode for mode in MODE_NAMES if mode != self.cfg["tryb"]]      # tryb w miarę możliwości zostaje
            for first, mode in ((key, m) for m in wanted for key, _, modes in self.maps if m in modes):
                game_map, error = server.read_map(first, mode)
                if game_map is not None:
                    self.cfg.update(mapa=first, tryb=mode)
                    self.show_cfg(self.cfg)
                    break
        if game_map is None:
            self.write_log(error)
            self.say("Nie da się uruchomić serwera: " + error, error=True)
            return
        self.launch(self.cfg, game_map)

    def launch(self, cfg, game_map):
        vote_maps, problems = server.chosen_maps(cfg["mapy_losowane"])
        for text in problems:
            self.write_log("UWAGA – " + text)
        try:
            game = server.GameServer(cfg["port"], game_map, cfg["tryb"], cfg["limit"], cfg["boty"], cfg["poziom"],
                                     log_fn=self.lines.put, banned=self.banned, banned_ips=self.banned_ips,
                                     idle_timeout=cfg["bezczynnosc"],
                                     frag_limit=cfg.get("fragi", server.FRAG_LIMIT),
                                     team_frag_limit=cfg.get("fragi_druzyn", server.TEAM_FRAG_LIMIT), rounds_limit=cfg["rundy"],
                                     bots_alone=cfg["boty_same"], bomb_fuse=cfg["wybuch"],
                                     bot_prefix=cfg.get("przedrostek", True),
                                     team_choice=cfg.get("druzyny") == server.TEAMS_CHOICE,
                                     skill_every=cfg["wyrownywanie"], stats=self.stats, vote_maps=vote_maps,
                                     address=cfg["adres"], password=cfg["haslo"], vip_password=cfg["haslo_vip"], max_players=cfg["limit_graczy"],
                                     max_per_address=cfg["limit_z_adresu"],
                                     join_limit=cfg["limit_wejsc"], chat_limit=cfg["limit_wiadomosci"], chat_on=cfg["czat"], mutes=self.mutes,
                                     name=cfg["nazwa"], announce=cfg["rozglaszaj"])
        except OSError as exc:
            self.game = None
            self.status.configure(text="Serwer nie działa")
            self.say(f"Port {cfg['port']} jest zajęty ({exc}). Używa go inny program – może serwer "
                     f"uruchomiony z wiersza poleceń? Zamknij go i kliknij [Restart].", error=True)
            return False
        self.cfg = dict(cfg)
        self.game = game
        self.args.port = cfg["port"]
        self.show_address()
        self.stop = threading.Event()
        self.thread = threading.Thread(target=game.run, args=(self.stop, self.lock), daemon=True)
        self.thread.start()
        self.show_status()
        return True

    def show_status(self):
        """Górny napis: na jakiej mapie i w jakim trybie serwer gra teraz (po głosowaniu może być inaczej
        niż w ustawieniach po lewej)."""
        if self.game is None:
            return
        with self.lock:
            name, mode = self.game.map.name, self.game.mode
        cfg = self.cfg
        label = "flagi (CTF)" if mode == MODE_CTF else MODE_NAMES[mode].lower()
        text = f"Działa: {name} · {label} · botów {cfg['boty']} · poziom {cfg['poziom']}" + (" · na hasło" if cfg["haslo"] else "")
        if text != self.status.cget("text"):
            self.status.configure(text=text)

    def shutdown(self, notify, new_port=None):
        if self.game is None:
            return
        self.stop.set()
        self.thread.join(timeout=2)
        if notify:
            self.game.close(new_port)
        else:
            self.game.sock.close()
            self.game.beacon.close()
        self.game = None

    def on_restart(self):
        if self.countdown:
            return
        # Ustawienia mogły się zmienić w dwóch miejscach: w oknie i w pliku serwer.cfg (ręcznie). Bierzemy
        # jedne i drugie; gdy to samo zmieniono i tu, i tam – wygrywa okno, bo tu właśnie kliknięto.
        if not self.map_files:
            self.say(f"Nie ma mapy do trybu „{self.mode_menu.get()}”. Zaznacz ten tryb na mapie w edytorze map albo wybierz inny tryb.", error=True)
            return
        if self.vote_checks and not self.checked_maps():
            self.say("Zaznacz przynajmniej jedną mapę do losowania (na dole ustawień).", error=True)
            return
        typed = self.port.get().strip()
        if typed and BY_NAME["port"].parse(typed)[1]:
            self.say(f"Port to liczba od 1 do 65535, ale nie {server.DISCOVERY_PORT} (tam gra szuka serwerów w sieci).", error=True)
            return
        chosen = self.chosen_cfg()
        changed = {k: v for k, v in chosen.items() if v != self.baseline[k]}
        fresh = self.read_config_file()
        edited = {k: v for k, v in fresh.items() if v != self.file_cfg[k]}
        cfg = {**self.cfg, **edited, **changed}
        cfg["mapa"] = mapa.canonical_key(cfg["mapa"]) or cfg["mapa"]
        game_map, error = server.read_map(cfg["mapa"], cfg["tryb"])   # serwer gra dalej
        if game_map is not None and cfg["port"] != self.args.port:
            problem = server.port_problem(cfg["port"], cfg["adres"])    # serwer gra dalej na starym porcie
            if problem:
                self.say(problem, error=True)
                self.write_log(problem)
                return
        if game_map is not None and self.game is not None:
            with self.lock:                         # dziennik zdarzeń serwera – krótko, pod blokadą
                self.game.add_event(f"Serwer uruchomi się ponownie za {RESTART_DELAY} s (mapa: {game_map.name})")
        if game_map is None:
            self.say(error, error=True)
            self.write_log(error)
            return
        if not cfg["nazwa"]:                        # puste pole albo pusta nazwa w pliku = nowa losowa
            cfg["nazwa"] = changed["nazwa"] = random_name()
        if edited:                                  # pokaż w oknie to, co wpisano w pliku
            self.cfg, running = cfg, self.cfg
            self.show_cfg(cfg)
            self.cfg = running
        self.show_name(cfg["nazwa"])
        self.pending = (cfg, game_map, (changed, fresh, self.chosen_cfg()))
        self.countdown = RESTART_DELAY if self.game is not None else 1
        self.restart_btn.configure(state="disabled")
        self.tick_countdown()

    def read_config_file(self):
        """Aktualna zawartość serwer.cfg; gdy pliku nie ma albo nie da się go przeczytać – ostatnia znana."""
        try:
            fresh = self.args.config.read()
        except OSError:
            return dict(self.file_cfg)
        for text in self.args.config.warnings:
            self.write_log("UWAGA – " + text)
        return fresh

    def tick_countdown(self):
        if self.countdown > 0:
            self.say(f"Restart za {self.countdown} s…")
            self.restart_btn.configure(text=f"Restart za {self.countdown}…")
            self.countdown -= 1
            self.after(1000, self.tick_countdown)
            return
        cfg, game_map, (changed, fresh, baseline) = self.pending
        self.pending = None
        self.shutdown(notify=True, new_port=cfg["port"])
        time.sleep(0.2)                              # stary port zwalnia się w mgnieniu oka
        self.write_log("— restart serwera —")
        if self.launch(cfg, game_map):
            self.args.config.save(changed)          # tylko to, co zmieniono w oknie; reszta pliku zostaje
            self.file_cfg = {**fresh, **changed}
            self.baseline = baseline
        self.restart_btn.configure(state="normal", text="Restart")
        if self.game is not None:
            self.say("Serwer działa z nowymi ustawieniami. Gracze połączą się sami.")

    def on_close(self):
        self.shutdown(notify=False)
        self.destroy()

    # --- odświeżanie okna ----------------------------------------------------
    def write_log(self, line):
        self.log.configure(state="normal")
        self.log.insert("end", line + "\n")
        if float(self.log.index("end")) > 600:      # trzymamy ostatnie ~500 wierszy
            self.log.delete("1.0", "100.0")
        self.log.see("end")
        self.log.configure(state="disabled")

    def refresh(self):
        """Co pół sekundy. 0.3.0.12: następne odświeżenie jest zamawiane zawsze, a błąd w jednej części okna nie
        zatrzymuje pozostałych – zwłaszcza pilnowania, czy serwer działa (watch_server)."""
        try:
            for part in (self.show_log, self.show_players, self.update_ban_button, self.watch_bans, self.watch_server, self.show_status):
                try:
                    part()
                except Exception:                   # noqa: BLE001
                    if self.errors.add() <= self.errors.LOGGED:
                        self.lines.put("Błąd w oknie serwera (szczegóły w pliku serwer.log) – okno działa dalej.")
        finally:
            self.after(500, self.refresh)

    def show_log(self):
        """Nowe wpisy dziennika z wątku serwera."""
        while True:
            try:
                self.write_log(self.lines.get_nowait())
            except queue.Empty:
                break

    def show_players(self):
        """Lista graczy i wynik drużyn."""
        rows = []
        row_players = {}
        if self.game is not None:
            with self.lock:
                game = self.game
                players = sorted(game.players.values(), key=lambda p: (p.team, -p.score, p.name))
                table = [(p.name, p.team, p.score, p.deaths, p.captures, p.is_bot, p.alive,
                          "" if p.is_bot else str(p.addr[0]), p.choosing, self.mutes.holds(p)) for p in players]
                teamplay, score, mode = game.teamplay, list(game.team_score), game.mode
            if teamplay:
                rows.append(f"Wynik:  {TEAM_NAMES[0]} {score[0]} : {score[1]} {TEAM_NAMES[1]}")
                rows.append("")
            rows.append(f"{'Miś':<18}{'drużyna':<11}{'fragi':>6}{'śmierci':>9}{'bomby' if mode == MODE_BOMB else 'flagi':>7}   {'kto':<17}")
            for name, team, frags, deaths, caps, bot, alive, ip, choosing, muted in table:
                who = "bot" if bot else ip
                state = "" if alive else "  (wybiera drużynę)" if choosing else \
                    "  (odpadł do końca rundy)" if mode in ROUND_MODES else "  (czeka na odrodzenie)"
                state = ("  (wyciszony)" if muted else "") + state
                tname = TEAM_NAMES[team] if teamplay and not choosing else "–"
                rows.append(f"{name[:16]:<18}{tname:<11}{frags:>6}{deaths:>9}{caps:>7}   {who:<17}{state}")
                if not bot:
                    row_players[len(rows)] = (name, ip)    # wiersze tk.Text liczone od 1
            humans = sum(1 for row in table if not row[5])
            rows.append("")
            rows.append(f"Ludzi: {humans}, botów: {len(table) - humans}")
        text = "\n".join(rows)
        if text != getattr(self, "_last_players", None):
            self._last_players = text
            self.players.configure(state="normal")
            self.players.delete("1.0", "end")
            self.players.insert("1.0", text)
            self.players.configure(state="disabled")
            self.row_players = row_players
            self.set_hover(self.hover_line, force=True)

    def watch_server(self):
        """0.1.0.0 (problem 27): wątek serwera zakończył się sam (nie przez [Restart] ani zamknięcie okna)?
        Dawniej okno dalej pisało „Działa”, a gracze tracili połączenie. Teraz okno to mówi i uruchamia
        serwer od nowa na tej samej mapie (najwyżej AUTO_RESTARTS razy w AUTO_RESTART_WINDOW s)."""
        if self.game is None or self.countdown or self.stop is None or self.stop.is_set() or self.thread.is_alive():
            return
        game = self.game
        now = time.monotonic()
        self.auto_restarts = [t for t in self.auto_restarts if now - t < AUTO_RESTART_WINDOW] + [now]
        self.write_log("Serwer zatrzymał się z błędem (szczegóły w pliku serwer.log).")
        if len(self.auto_restarts) > AUTO_RESTARTS:
            self.shutdown(notify=False)
            self.status.configure(text="Serwer nie działa")
            self.say("Serwer kilka razy zatrzymał się z błędem. Szczegóły są w pliku serwer.log "
                     "(%APPDATA%\\MiskiLL). Kliknij [Restart], aby spróbować jeszcze raz.", error=True)
            return
        chosen = self.cfg
        cfg = dict(chosen, tryb=game.mode)          # tryb mógł się zmienić w głosowaniu; ustawienia zostają
        game_map = game.map
        self.shutdown(notify=True)                  # gracze dostają „restart” i łączą się sami
        time.sleep(0.2)
        self.write_log("— serwer uruchamia się ponownie —")
        self.launch(cfg, game_map)
        self.cfg = chosen
        if self.game is not None:
            self.say("Serwer zatrzymał się z błędem i uruchomił się ponownie sam. Gracze połączą się sami.",
                     error=True)

    # --- blokowanie nicków -------------------------------------------------
    def line_at(self, event):
        return int(self.players._textbox.index(f"@{event.x},{event.y}").split(".")[0])

    def set_hover(self, line, force=False):
        if line == self.hover_line and not force:
            return
        inner = self.players._textbox
        inner.tag_remove("hover", "1.0", "end")
        self.hover_line = line if line in self.row_players else None
        if self.hover_line is not None:
            inner.tag_add("hover", f"{line}.0", f"{line}.end")
        inner.configure(cursor="hand2" if self.hover_line is not None else "xterm")

    def on_player_motion(self, event):
        self.set_hover(self.line_at(event))

    def on_player_click(self, event):
        row = self.row_players.get(self.line_at(event))
        if row is None:
            return "break"
        self.after(10, lambda: self.ask_block(*row))   # okno pytania po obsłudze kliknięcia
        return "break"                              # bez zaznaczania tekstu

    def ask_block(self, name, ip):
        """Pyta, czy gracza wyrzucić, czy zablokować mu nick, adres IP albo jedno i drugie."""
        own = server.blocks_own_ip(server.parse_ip(ip)) if server.parse_ip(ip) else True
        group = ip_group(ip)
        near = bool(group) and server.blocks_own_ip(server.parse_ip(group))      # sieć domowa: grupa objęłaby też ten komputer

        def act(nick, addr, how_long):
            if nick:
                self.ban(name)
            if addr:
                self.ban_ip(addr, name, how_long)
        okno_zarzadzania.ask_player(self, name, ip, "Ten gracz gra na tym komputerze, więc jego IP nie da się zablokować." if own else "", act, no_ip=own, no_group=near,
                                    kick=lambda: self.kick(name, ip), mute=("Odcisz" if self.muted(name, ip) else "Wycisz", lambda: self.switch_mute(name, ip)))

    def player(self, name, ip):
        return next((p for p in (self.game.humans() if self.game is not None else []) if (p.name, p.addr[0]) == (name, ip)), None)

    def muted(self, name, ip):
        with self.lock:
            p = self.player(name, ip)
            return p is not None and self.mutes.holds(p)

    def switch_mute(self, name, ip):
        """Wycisza gracza albo pozwala mu znowu pisać (0.5.5.0)."""
        with self.lock:
            p = self.player(name, ip)
            if p is not None:
                (server.unmute_command if self.mutes.holds(p) else server.mute_command)(self.game, str(p.id))

    def kick(self, name, ip):
        """Wyrzuca gracza bez blokady (0.3.0.25). Mógł już wyjść, więc szukamy go od nowa."""
        with self.lock:
            for p in [p for p in (self.game.humans() if self.game is not None else []) if (p.name, p.addr[0]) == (name, ip)]:
                self.game.kick_by_admin(p)

    def ban(self, name):
        with self.lock:
            if self.game is not None:
                self.game.ban(name)
            else:
                self.banned.add(name)
        self.refresh_ban_window()

    def unban(self, name):
        with self.lock:
            self.banned.remove(name)
        self.write_log(f"Nick „{name}” odblokowany")
        self.refresh_ban_window()

    def update_ban_button(self):
        count = len(self.banned.names)
        self.ban_btn.configure(text=f"Zablokowane nicki ({count})" if count else "Zablokowane nicki")
        count = len(self.banned_ips)
        self.ip_btn.configure(text=f"Zablokowane IP ({count})" if count else "Zablokowane IP")

    def open_ban_window(self):
        if self.ban_window is not None and self.ban_window.winfo_exists():
            self.ban_window.focus()
            return
        win = ctk.CTkToplevel(self)
        win.title("Zablokowane nicki")
        win.geometry("420x460")
        win.transient(self)
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(win, text="Tych nicków nie wpuszczamy do gry (wielkość liter i spacje\nnie mają "
                               "znaczenia). Gracz z takim nickiem zobaczy:\n" + server.BAN_MESSAGE,
                     justify="left", anchor="w").grid(row=0, column=0, columnspan=2, sticky="ew", padx=14,
                                                      pady=(14, 8))
        win.list = ctk.CTkScrollableFrame(win)
        win.list.grid(row=1, column=0, columnspan=2, sticky="nsew", padx=14)
        win.list.grid_columnconfigure(0, weight=1)
        win.entry = ctk.CTkEntry(win, placeholder_text="dopisz nick ręcznie")
        win.entry.grid(row=2, column=0, sticky="ew", padx=(14, 6), pady=14)
        win.entry.bind("<Return>", lambda _e: self.ban_typed())
        ctk.CTkButton(win, text="Zablokuj", width=100, command=self.ban_typed).grid(row=2, column=1,
                                                                                    padx=(0, 14), pady=14)
        self.ban_window = win
        self.refresh_ban_window()
        win.after(100, win.lift)                    # CTkToplevel na Windows potrafi schować się pod oknem

    def ban_typed(self):
        win = self.ban_window
        name = "".join(ch for ch in win.entry.get() if ch.isprintable()).strip()[:16]
        if name:
            self.ban(name)
        win.entry.delete(0, "end")

    def refresh_ban_window(self):
        self.update_ban_button()
        win = self.ban_window
        if win is None or not win.winfo_exists():
            return
        for child in win.list.winfo_children():
            child.destroy()
        if not self.banned.names:
            ctk.CTkLabel(win.list, text="Lista jest pusta.", text_color="gray60").grid(row=0, column=0, pady=8)
        for i, name in enumerate(sorted(self.banned.names, key=str.casefold)):
            ctk.CTkLabel(win.list, text=name, anchor="w").grid(row=i, column=0, sticky="ew", padx=6, pady=3)
            ctk.CTkButton(win.list, text="Odblokuj", width=90, fg_color="gray35", hover_color="gray25",
                          command=lambda n=name: self.unban(n)).grid(row=i, column=1, padx=6, pady=3)

    # --- blokowanie adresów IP ---------------------------------------------
    def ban_ip(self, ip, nick="", how_long="0"):
        """Blokuje adres IP albo grupę adresów na czas z BAN_TIMES („0” = na stałe). Zwraca tekst błędu albo None, gdy się udało."""
        net = server.parse_ip(ip)
        if net is None:
            return f"„{ip}” to nie jest adres IP (np. 192.168.1.23)."
        if server.blocks_own_ip(net):
            return f"{server.ip_label(net)} to {'adres' if net.num_addresses == 1 else 'grupa z adresem'} tego komputera – gra tutaj też by nie weszła."
        seconds = ban_seconds(how_long)
        with self.lock:
            if self.game is not None:
                self.game.ban_ip(ip, nick, seconds)
            else:
                label = self.banned_ips.add(ip, nick, seconds)
                self.write_log(time.strftime("[%H:%M:%S] ") + f"Adres IP {label} zablokowany")
        self.refresh_ip_window()
        return None

    def unban_ip(self, ip):
        with self.lock:
            if self.game is not None:
                self.game.unban_ip(ip)
            else:
                self.banned_ips.remove(ip)
                self.write_log(time.strftime("[%H:%M:%S] ") + f"Adres IP {ip} odblokowany")
        self.refresh_ip_window()

    def open_ip_window(self):
        if self.ip_window is not None and self.ip_window.winfo_exists():
            self.ip_window.focus()
            return
        win = ctk.CTkToplevel(self)
        win.title("Zablokowane adresy IP")
        win.geometry("540x520")
        win.transient(self)
        win.grid_columnconfigure(0, weight=1)
        win.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(win, text="Z tych komputerów nie wpuszczamy do gry – pod żadną nazwą.\n"
                               "Gracz zobaczy: " + server.IP_BAN_MESSAGE + "\n"
                               "Uwaga: router może kiedyś dać komputerowi inny adres.",
                     justify="left", anchor="w").grid(row=0, column=0, columnspan=3, sticky="ew", padx=14,
                                                      pady=(14, 8))
        win.list = ctk.CTkScrollableFrame(win)
        win.list.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=14)
        win.list.grid_columnconfigure(0, weight=1)
        win.entry = ctk.CTkEntry(win, placeholder_text="adres 203.0.113.7 albo grupa 203.0.113.*")
        win.entry.grid(row=2, column=0, sticky="ew", padx=(14, 6), pady=(14, 4))
        win.time = ctk.CTkOptionMenu(win, values=list(BAN_TIMES), width=120)
        win.time.grid(row=2, column=1, padx=(0, 6), pady=(14, 4))
        win.entry.bind("<Return>", lambda _e: self.ip_typed())
        ctk.CTkButton(win, text="Zablokuj", width=100, command=self.ip_typed).grid(row=2, column=2,
                                                                                   padx=(0, 14), pady=(14, 4))
        win.error = ctk.CTkLabel(win, text="", text_color="#ff7a7a", anchor="w")
        win.error.grid(row=3, column=0, columnspan=3, sticky="ew", padx=14, pady=(0, 10))
        self.ip_window = win
        self.refresh_ip_window()
        win.after(100, win.lift)                    # CTkToplevel na Windows potrafi schować się pod oknem

    def ip_typed(self):
        win = self.ip_window
        text = win.entry.get().strip()
        if not text:
            return
        error = self.ban_ip(text, how_long=BAN_TIMES[win.time.get()])
        win.error.configure(text=error or "")
        if error is None:
            win.entry.delete(0, "end")

    def watch_bans(self):
        """0.4.0.8: skończyła się blokada na czas, więc otwarta lista adresów też się zmienia."""
        if self.game is None:                       # gdy serwer działa, pilnuje tego sam
            self.banned_ips.expire()
        win = self.ip_window
        if win is not None and win.winfo_exists() and win.shown != self.banned_ips.entries:
            self.refresh_ip_window()

    def refresh_ip_window(self):
        self.update_ban_button()
        win = self.ip_window
        if win is None or not win.winfo_exists():
            return
        for child in win.list.winfo_children():
            child.destroy()
        win.shown = list(self.banned_ips.entries)
        if not self.banned_ips.entries:
            ctk.CTkLabel(win.list, text="Lista jest pusta.", text_color="gray60").grid(row=0, column=0, pady=8)
        for i, entry in enumerate(list(self.banned_ips.entries)):
            ctk.CTkLabel(win.list, text=entry["ip"], anchor="w",
                         font=ctk.CTkFont(family="Consolas", size=13)).grid(row=i, column=0, sticky="w", padx=6, pady=3)
            ctk.CTkLabel(win.list, text=ban_about(entry), anchor="w", justify="left", text_color="gray70").grid(row=i, column=1, sticky="w",
                                                                                    padx=6, pady=3)
            ctk.CTkButton(win.list, text="Odblokuj", width=90, fg_color="gray35", hover_color="gray25",
                          command=lambda ip=entry["ip"]: self.unban_ip(ip)).grid(row=i, column=2, padx=6, pady=3)


def base_dir():
    return os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(
        os.path.abspath(__file__))


def show_existing_window():
    """Windows: przywraca i wysuwa na wierzch okno serwera, który już działa (True, gdy się udało)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.WinDLL("user32")
        found = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def check(hwnd, _lparam):
            buf = ctypes.create_unicode_buffer(256)
            user32.GetWindowTextW(hwnd, buf, 256)
            if buf.value.startswith(WINDOW_TITLE) and user32.IsWindowVisible(hwnd):
                found.append(hwnd)
                return False
            return True

        user32.EnumWindows(check, 0)
        if not found:
            return False
        if user32.IsIconic(found[0]):
            user32.ShowWindow(found[0], 9)       # SW_RESTORE
        user32.SetForegroundWindow(found[0])
        return True
    except Exception:  # noqa: BLE001 – to tylko wygoda, komunikat i tak się pokazał
        return False


def tell_already_running(port):
    """Komunikat „Serwer już działa” dla drugiej kopii programu."""
    text = server.already_running_text(port)
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, text + "\n\nPokażę jego okno.", "Serwer już działa",
                                         0x40 | 0x10000)   # MB_ICONINFORMATION | MB_SETFOREGROUND
        show_existing_window()
        return
    try:
        import tkinter
        root = tkinter.Tk()
        root.withdraw()
        messagebox.showinfo("Serwer już działa", text, parent=root)
        root.destroy()
    except Exception:  # noqa: BLE001 – bez ekranu zostaje napis w konsoli
        print(text)


def run(args, cfg, in_file, warnings=()):
    """Okno serwera, aż ktoś je zamknie. Zwraca None albo opis błędu, gdy okna nie da się otworzyć (0.2.1.3) – wtedy
    server.main() uruchamia serwer w konsoli."""
    if not server.acquire_single_instance(args.port):
        tell_already_running(args.port)
        return None
    try:
        ctk.set_appearance_mode("dark")
        window = ServerWindow(args, cfg, in_file, warnings)
    except TclError as exc:
        if getattr(sys, "frozen", False):          # MiskiLL-Serwer.exe nie ma konsoli: serwer działałby niewidoczny
            raise
        return str(exc)
    window.mainloop()
    return None
