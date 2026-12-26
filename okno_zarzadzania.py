"""Okno „Serwer w internecie” (0.3.0.21): ustawienia, restart i mapy serwera, który działa na innym komputerze (VPS).

Otwiera je przycisk w oknie serwera. Polecenia wysyła zarzadzanie.call w osobnym wątku, żeby okno nie stało, gdy serwer nie
odpowiada; naraz trwa jedno. Adres, port i login okno pamięta (serwer_w_internecie.json), a hasła administratora nigdzie nie zapisuje.
"""
import os
import queue
import threading
import time
from tkinter import filedialog, messagebox

import customtkinter as ctk

import mapa
import settings
from common import GAME_PORT, GAME_VERSION, read_json, write_file, write_json
from serwer_cfg import BY_NAME, ServerConfig
from zarzadzanie import CFG_LIMIT, MAP_LIMIT, AdminError, call

MEMORY_FILE = "serwer_w_internecie.json"
RESTART_WAIT = 40                                 # tyle sekund czekamy, aż serwer wstanie po restarcie
GRAY = {"fg_color": "gray35", "hover_color": "gray25"}
RED = {"fg_color": "#a02c2c", "hover_color": "#7a1f1f"}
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


class RemoteWindow(ctk.CTkToplevel):
    def __init__(self, parent, config_path):
        super().__init__(parent)
        self.config_path = config_path            # serwer.cfg tego komputera: podpowiedź przy wyborze pliku
        self.results = queue.Queue()              # wyniki poleceń z wątku roboczego
        self.busy = False
        self.target = None                        # (adres, port, login, hasło) po udanym połączeniu
        self.sent_text = ""                       # serwer.cfg taki, jaki jest na serwerze
        self.people = 0
        self.title("Serwer w internecie")
        self.geometry(f"980x{max(520, min(700, round(self.winfo_screenheight() / self._get_window_scaling()) - 100))}")
        self.minsize(860, 520)
        self.grid_columnconfigure(0, weight=3)
        self.grid_columnconfigure(1, weight=2)
        self.grid_rowconfigure(2, weight=1)
        self.build_login()
        self.build_cfg()
        self.build_maps()
        self.note = ctk.CTkTextbox(self, height=96, wrap="word")
        self.note.grid(row=3, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12))
        self.say("Wpisz dane serwera i kliknij „Połącz”. Login i hasło administratora ustawia się raz, na serwerze: admin_login "
                 "i admin_haslo w pliku serwer.cfg.")
        self.enable()
        self.after(100, self.lift)                # CTkToplevel na Windows potrafi schować się pod oknem
        self.after(100, self.poll)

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
            entry.grid(row=1, column=col, sticky="ew", padx=(12, 0), pady=(0, 12))
            entry.insert(0, str(saved.get(name, GAME_PORT if name == "port" else "")) if name != "haslo" else "")
            entry.bind("<Return>", lambda _e: self.connect())
            self.entries[name] = entry
        self.connect_btn = ctk.CTkButton(box, text="Połącz", width=110, command=self.connect)
        self.connect_btn.grid(row=1, column=4, padx=12, pady=(0, 12))
        self.status = ctk.CTkLabel(self, text="Brak połączenia", anchor="w", font=ctk.CTkFont(size=15, weight="bold"))
        self.status.grid(row=1, column=0, columnspan=2, sticky="ew", padx=24)

    def build_cfg(self):
        box = ctk.CTkFrame(self)
        box.grid(row=2, column=0, sticky="nsew", padx=(12, 6), pady=(4, 12))
        box.grid_columnconfigure((0, 1, 2), weight=1)
        box.grid_rowconfigure(1, weight=1)
        ctk.CTkLabel(box, text="Ustawienia (serwer.cfg)", font=ctk.CTkFont(weight="bold")).grid(row=0, column=0, columnspan=3,
                                                                                               sticky="w", padx=12, pady=(8, 2))
        self.cfg = ctk.CTkTextbox(box, wrap="none", undo=True, font=ctk.CTkFont(family="Consolas", size=12))
        self.cfg.grid(row=1, column=0, columnspan=3, sticky="nsew", padx=12)
        self.cfg_buttons = []
        for col, (text, work) in enumerate((("Pobierz z serwera", self.fetch_cfg), ("Wczytaj z pliku…", self.open_cfg),
                                            ("Zapisz do pliku…", self.save_cfg))):
            button = ctk.CTkButton(box, text=text, width=120, command=work, **GRAY)
            button.grid(row=2, column=col, sticky="ew", padx=(12 if col == 0 else 4, 12 if col == 2 else 4), pady=(8, 4))
            self.cfg_buttons.append(button)
        row = ctk.CTkFrame(box, fg_color="transparent")
        row.grid(row=3, column=0, columnspan=3, sticky="ew", padx=12, pady=(4, 12))
        row.grid_columnconfigure((0, 1), weight=1)
        self.upload_btn = ctk.CTkButton(row, text="Wgraj ustawienia na serwer", height=36, command=self.upload_cfg)
        self.upload_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))
        self.restart_btn = ctk.CTkButton(row, text="Restart serwera", height=36, command=self.restart, **HONEY)
        self.restart_btn.grid(row=0, column=1, sticky="ew", padx=(4, 0))

    def build_maps(self):
        box = ctk.CTkFrame(self)
        box.grid(row=2, column=1, sticky="nsew", padx=(6, 12), pady=(4, 12))
        box.grid_columnconfigure(0, weight=1)
        box.grid_rowconfigure(1, weight=1)
        self.maps_title = ctk.CTkLabel(box, text="Mapy na serwerze", font=ctk.CTkFont(weight="bold"))
        self.maps_title.grid(row=0, column=0, sticky="w", padx=12, pady=(8, 2))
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
        if self.busy or not self.may_lose_changes():
            return
        target = host, number, login, password
        self.target = None
        self.status.configure(text="Brak połączenia")

        def job():
            return target, call(*target, "stan"), call(*target, "ustawienia"), call(*target, "mapy")

        def done(result):
            self.target, status, cfg, maps = result
            try:
                write_json(memory_path(), {"adres": host, "port": number, "login": login})
            except OSError:
                pass                                # nie zapamięta się i tyle
            self.show_status(status)
            self.show_cfg(cfg["tekst"])
            self.show_maps(maps)
            self.say("Połączono." + ("" if status["wersja"] == GAME_VERSION else
                                     f" Uwaga: serwer ma wersję {status['wersja']}, a ten program {GAME_VERSION}."))
        self.work(f"Łączę się z {host}…", job, done)

    def show_status(self, status):
        self.people = status["ludzie"]
        self.status.configure(text=f"Działa: {status['mapa']} · {status['tryb'].lower()} · ludzi {status['ludzie']}, botów {status['boty']}"
                                   f" · wersja {status['wersja']}")

    # --- serwer.cfg ----------------------------------------------------------------
    def cfg_text(self):
        return self.cfg.get("1.0", "end-1c")

    def show_cfg(self, text, on_server=True):
        self.cfg.delete("1.0", "end")
        self.cfg.insert("1.0", text)
        if on_server:
            self.sent_text = self.cfg_text()

    def may_lose_changes(self):
        return self.cfg_text() in ("", self.sent_text) or messagebox.askyesno(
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

    # --- mapy ------------------------------------------------------------------------
    def show_maps(self, answer):
        for child in self.map_list.winfo_children():
            child.destroy()
        self.map_buttons, self.hidden = [], answer["ukryte"]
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
