"""Konfigurator serwer.cfg do wyklikania (0.3.0.22), pod edytorem tekstu w oknie „Serwer w internecie”.

Pola powstają z listy SETTINGS (serwer_cfg.py), więc nowe ustawienie pojawia się tu samo; w SECTIONS i LABELS można dać mu miejsce i krótszy
podpis. Konfigurator nie zna pliku: show() pokazuje wartości przeczytane z tekstu, a kliknięcie woła on_change(nazwa, wartość) i to okno
wpisuje zmianę do tekstu. Pole, które ma już dobrą wartość, zostaje nietknięte, więc nie przeszkadza w pisaniu.
"""
import sys

import customtkinter as ctk

from common import MODE_NAMES
from mapa import listed_maps
from serwer_cfg import ADMIN_PASSWORD_MIN, BY_NAME, DEFAULTS, SETTINGS, TEAMS_AUTO, TEAMS_CHOICE, VIP_PASSWORD_MIN
from tryby import count_word

SECTIONS = [
    ("Serwer", ("nazwa", "lista_internet", "rozglaszaj")),
    ("Gra", ("tryb", "mapa", "mapy_losowane")),
    ("Kiedy koniec rundy", ("limit", "fragi", "fragi_druzyn", "rundy")),
    ("Podkładanie bomby", ("wybuch", "boty_same")),
    ("Boty", ("boty", "poziom", "przedrostek")),
    ("Drużyny", ("druzyny", "wyrownywanie")),
    ("Gracze", ("haslo", "haslo_vip", "limit_graczy", "limit_z_adresu", "limit_wejsc", "czat", "limit_wiadomosci", "bezczynnosc")),
    ("Dostęp do serwera", ("port", "adres", "admin_login", "admin_haslo")),
]
SECTION_NOTES = {"Dostęp do serwera": "Tych czterech ustawień nie da się zmienić z domu: „Wgraj ustawienia na serwer” je pomija. Przydają się, "
                                      "gdy zapisujesz plik i sam kopiujesz go na VPS."}
# nazwa: (podpis, objaśnienie); objaśnienie None = opis z serwer.cfg
LABELS = {
    "nazwa": ("Nazwa serwera", "Widzą ją gracze na liście serwerów. Puste = losowa nazwa z 8 liter."),
    "rozglaszaj": ("Ogłaszanie w sieci lokalnej", "Gry w domu same znajdują serwer. Na VPS niepotrzebne."),
    "lista_internet": ("Na liście serwerów w internecie", "Adres IP i port serwera trafiają do Cloudflare i widzi je każdy gracz."),
    "tryb": ("Tryb gry", ""),
    "mapa": ("Mapa na start", "Na liście są mapy z wybranym trybem gry."),
    "mapy_losowane": ("Mapy do losowania po rundzie", "Zaznaczone wszystkie = także te, które dodasz później."),
    "limit": ("Flagi", "Ile przechwyceń wygrywa rundę."),
    "fragi": ("Każdy na każdego", "Ile fragów wygrywa rundę."),
    "fragi_druzyn": ("Walka drużynowa", "Ile fragów całej drużyny wygrywa rundę."),
    "rundy": ("Podkładanie bomby", "Ile wygranych rund daje wygrany mecz."),
    "wybuch": ("Wybuch bomby (sekundy)", "Po ilu sekundach od podłożenia wybucha bomba."),
    "boty_same": ("Boty bez ludzi (sekundy)", "Ile sekund boty grają jeszcze, gdy z rundy odpadną wszyscy ludzie."),
    "boty": ("Miejsca dla botów", "Każdy człowiek zajmuje miejsce jednego bota; 0 = bez botów."),
    "poziom": ("Poziom botów", "Ile strzałów na 100 trafiają."),
    "przedrostek": ("Przedrostek „Bot-” przed imionami botów", ""),
    "druzyny": ("Drużyny wybierają użytkownicy", "Drużyny (ludzie i boty) są zawsze równe, różnica najwyżej 1."),
    "wyrownywanie": ("Autobalans", "Co kilka meczów wyrównuje skuteczność drużyn."),
    "haslo": ("Hasło do gry", "Puste = serwer bez hasła."),
    "haslo_vip": ("Hasło VIP", f"Od {VIP_PASSWORD_MIN} znaków. Kto je zna, wejdzie także na pełny serwer, na miejsce losowego gracza bez VIP. Puste = bez VIP-ów."),
    "limit_graczy": ("Ilu ludzi może grać naraz", "Boty się nie liczą."),
    "limit_z_adresu": ("...w tym z jednego adresu IP", "W internecie cały dom ma zwykle jeden adres."),
    "limit_wejsc": ("Limit wejść do gry na minutę", "Na każde miejsce z jednego adresu IP. Przy 1 i czterech miejscach: 8 wejść od razu, potem 4 na minutę. 0 = bez limitu."),
    "czat": ("Wiadomości graczy (klawisz T)", "Odznaczone = nikt nie może pisać. Jednego gracza wyciszysz w zakładce „Gracze”."),
    "limit_wiadomosci": ("Limit wiadomości gracza", "Ile wiadomości jeden gracz może wysłać w 8 sekund."),
    "bezczynnosc": ("Wyrzucanie za bezczynność (sekundy)", "0 = nigdy."),
    "port": ("Port", "Zwykle 27960; nie może być 27961."),
    "adres": ("Adres", "Puste = serwer otwarty, 127.0.0.1 = zamknięty dla sieci i internetu."),
    "admin_login": ("Login administratora", "Puste = bez zarządzania z domu."),
    "admin_haslo": ("Hasło administratora", f"Od {ADMIN_PASSWORD_MIN} znaków, inne niż hasło do gry."),
}
CHOICES = {"tryb": MODE_NAMES, "druzyny": {TEAMS_CHOICE: "Tak", TEAMS_AUTO: "Nie"}}
SLIDER_MAX = 200               # dla większych zakresów suwak byłby za mało dokładny – zostaje samo pole
RED, GRAY = "#ff7b6b", "gray60"
WIDTH = 230


class Field:
    """Pole jednego ustawienia. value – co teraz pokazuje; show(wartość) zmienia je bez wołania change."""

    def __init__(self, setting, change):
        self.setting, self.change, self.value = setting, change, None

    def show(self, value):
        if value != self.value:
            self.value = value
            self.draw(value)

    def picked(self, value):
        """Użytkownik coś wybrał."""
        if value != self.value:
            self.value = value
            self.change(self.setting.name, value)


class CheckField(Field):
    def __init__(self, box, setting, change, text):
        super().__init__(setting, change)
        self.widget = ctk.CTkCheckBox(box, text=text, command=lambda: self.picked(bool(self.widget.get())))

    def draw(self, value):
        (self.widget.select if value else self.widget.deselect)()


class ChoiceField(Field):
    """Lista rozwijana; labels: wartość -> napis. Wartość spoza listy też da się pokazać (label_of)."""

    def __init__(self, box, setting, change, labels):
        super().__init__(setting, change)
        self.widget = ctk.CTkOptionMenu(box, width=WIDTH, dynamic_resizing=False, command=self.chosen)
        self.set_labels(labels)

    def set_labels(self, labels):
        self.labels = labels
        self.widget.configure(values=list(labels.values()) or [""])

    def chosen(self, text):
        value = next((v for v, label in self.labels.items() if label == text), None)
        if value is not None:
            self.picked(value)

    def draw(self, value):
        self.widget.set(self.labels.get(value, str(value)))


class EntryField(Field):
    """Pole do wpisywania; liczba z małym zakresem ma też suwak. Zła liczba robi się czerwona i nie trafia do pliku."""

    def __init__(self, box, setting, change):
        super().__init__(setting, change)
        self.widget = ctk.CTkFrame(box, width=WIDTH, fg_color="transparent")
        self.widget.grid_columnconfigure(0, weight=1)
        self.slider = None
        number = setting.low is not None
        if number and setting.high <= SLIDER_MAX:
            self.slider = ctk.CTkSlider(self.widget, from_=setting.low, to=setting.high, number_of_steps=setting.high - setting.low,
                                        width=WIDTH - 60, command=self.slid)
            self.slider.grid(row=0, column=0, sticky="ew", padx=(0, 6))
        self.entry = ctk.CTkEntry(self.widget, width=54 if self.slider else 80 if number else WIDTH)
        self.entry.grid(row=0, column=1, sticky="e")
        self.border = self.entry.cget("border_color")
        self.entry.bind("<KeyRelease>", lambda _e: self.typed())
        self.entry.bind("<FocusOut>", lambda _e: self.draw(self.value))

    def slid(self, position):
        value = round(position)
        if value != self.value:
            self.write(value)
            self.picked(value)

    def typed(self):
        value, error = self.setting.parse(self.entry.get().strip())
        self.entry.configure(border_color=RED if error else self.border)
        if not error:
            if self.slider:
                self.slider.set(value)
            self.picked(value)

    def write(self, value):
        self.entry.delete(0, "end")
        self.entry.insert(0, self.setting.to_text(value))
        self.entry.configure(border_color=self.border)

    def draw(self, value):
        if value is None:
            return
        if self.slider:
            self.slider.set(value)
        if self.entry.get() != self.setting.to_text(value):
            self.write(value)


class VoteField(Field):
    """mapy_losowane: pole wyboru dla każdej mapy. Wartość to tekst z serwer.cfg, "" = wszystkie."""

    def __init__(self, box, setting, change, form):
        super().__init__(setting, change)
        self.form, self.checks, self.unknown = form, {}, []
        self.widget = ctk.CTkFrame(box, fg_color="transparent")
        row = ctk.CTkFrame(self.widget, fg_color="transparent")
        row.pack(anchor="w", pady=(0, 4))
        for text, work in (("Zaznacz wszystkie", lambda: self.pick("")), ("Tylko mapa na start", self.only_first)):
            ctk.CTkButton(row, text=text, width=140, height=26, fg_color="gray35", hover_color="gray25",
                          command=work).pack(side="left", padx=(0, 8))
        self.box = ctk.CTkFrame(self.widget, fg_color="transparent")
        self.box.pack(anchor="w", fill="x")
        self.lost = ctk.CTkLabel(self.widget, text="", text_color=RED, justify="left", wraplength=440, font=ctk.CTkFont(size=11))

    def rebuild(self):
        for child in self.box.winfo_children():
            child.destroy()
        self.checks = {}
        for i, (key, (name, _modes)) in enumerate(self.form.maps.items()):
            check = ctk.CTkCheckBox(self.box, text=name, command=self.clicked, width=220)
            check.grid(row=i // 2, column=i % 2, sticky="w", pady=3, padx=(0, 8))
            self.checks[key] = check
        if self.value is not None:
            self.draw(self.value)

    def draw(self, value):
        keys, self.unknown = listed_maps(value, lambda name: name if name in self.form.maps else None, self.form.find_map)
        for key, check in self.checks.items():
            (check.select if key in keys or not (keys or self.unknown) else check.deselect)()
        self.lost.configure(text="Nie ma na serwerze: " + ", ".join(self.unknown))
        (self.lost.pack if self.unknown else self.lost.pack_forget)(**({"anchor": "w"} if self.unknown else {}))

    def pick(self, value):
        self.picked(value)
        self.draw(value)

    def only_first(self):
        key = self.form.find_map(self.form.fields["mapa"].value or "")
        if key:
            self.pick(key)

    def clicked(self):
        keys = [key for key, check in self.checks.items() if check.get()]
        if not keys and not self.unknown:            # pusta lista znaczyłaby „wszystkie”, więc ostatnia mapa zostaje
            self.draw(self.value)
            return
        self.pick("" if len(keys) == len(self.checks) else ", ".join(keys + self.unknown))


class CfgForm(ctk.CTkScrollableFrame):
    def __init__(self, master, on_change):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.on_change = on_change
        self.fields, self.titles, self.maps, self.where = {}, {}, {}, "na serwerze"
        canvas = self._parent_canvas
        if sys.platform == "win32":                 # jak w oknie serwera: CustomTkinter przewija za wolno
            canvas.configure(yscrollincrement=3)
        placed = {name for _, names in SECTIONS for name in names}
        others = tuple(s.name for s in SETTINGS if s.name not in placed)
        row = 0
        for title, names in [*SECTIONS, *([("Inne", others)] if others else [])]:
            ctk.CTkLabel(self, text=title, font=ctk.CTkFont(size=14, weight="bold")).grid(row=row, column=0, columnspan=2, sticky="w",
                                                                                          padx=8, pady=(12 if row else 2, 0))
            row += 1
            if title in SECTION_NOTES:
                self.small(SECTION_NOTES[title], 500).grid(row=row, column=0, columnspan=2, sticky="w", padx=8)
                row += 1
            for name in names:
                row = self.add_field(name, row)
        self.map_warning = self.small("", 480)
        self.map_warning.configure(text_color=RED)
        self.map_warning_row = self.titles["mapa"][0].grid_info()["row"] + 1

    def small(self, text, width):
        return ctk.CTkLabel(self, text=text, text_color=GRAY, justify="left", anchor="w", wraplength=width, height=16, font=ctk.CTkFont(size=11))

    def add_field(self, name, row):
        """Podpis po lewej, pole po prawej, pod podpisem objaśnienie. Każde pole ma trzy wiersze (środkowy na ostrzeżenie o mapie)."""
        setting = BY_NAME[name]
        label, about = LABELS.get(name, (name, None))
        about = " ".join(setting.about) if about is None else about
        change = self.changed
        wide = name == "mapy_losowane"
        if isinstance(setting.default, bool):
            field = CheckField(self, setting, change, "")
        elif name == "wyrownywanie":
            field = ChoiceField(self, setting, change, {0: "Nie", **{n: "Tak, co " + count_word(n, "mecz", "mecze", "meczów")
                                                                            for n in range(setting.low, setting.high + 1)}})
        elif setting.choices:
            names = CHOICES.get(name, {})
            field = ChoiceField(self, setting, change, {c: names.get(c, c) for c in setting.choices})
        elif name == "mapa":
            field = ChoiceField(self, setting, change, {})
        elif wide:
            field = VoteField(self, setting, change, self)
        else:
            field = EntryField(self, setting, change)
        title = ctk.CTkLabel(self, text=label, anchor="w", justify="left", wraplength=270)
        title.grid(row=row, column=0, sticky="w", padx=(8, 6), pady=(8, 0))
        if about:
            self.small(about, 480 if wide else 270).grid(row=row + 2, column=0, columnspan=2 if wide else 1, sticky="w", padx=(8, 6))
        if wide:
            field.widget.grid(row=row + 3, column=0, columnspan=2, sticky="ew", padx=8, pady=(4, 0))
        else:
            field.widget.grid(row=row, column=1, rowspan=3 if about and name != "mapa" else 1, sticky="w" if isinstance(field, CheckField) else "e",
                              padx=(0, 8), pady=(8, 0))
            if isinstance(field, CheckField):
                field.widget.configure(width=WIDTH)
        self.fields[name], self.titles[name] = field, (title, label)
        return row + 4

    # --- mapy --------------------------------------------------------------
    def set_maps(self, entries, where):
        """entries: [(klucz, nazwa, nazwy trybów)]; where: gdzie są te mapy (do ostrzeżenia)."""
        self.maps, self.where = {key: (name, modes) for key, name, modes in entries if modes}, where
        self.fields["mapy_losowane"].rebuild()
        self.show_map_list()

    def find_map(self, text):
        """Klucz mapy zapisanej w pliku trochę inaczej (bez .json, inna wielkość liter, nazwa mapy) albo None."""
        word = text.replace("\\", "/").casefold()
        return next((key for key, (name, _) in self.maps.items() if word in (key.casefold(), key.casefold().removesuffix(".json"), name.casefold())), None)

    def show_map_list(self):
        """Lista „Mapa na start”: mapy z wybranym trybem. Mapa, która nie pasuje, zostaje widoczna z ostrzeżeniem."""
        field, mode = self.fields["mapa"], self.fields["tryb"].value or DEFAULTS["tryb"]
        names = [name for name, _ in self.maps.values()]
        # dwie mapy mogą mieć tę samą nazwę – wtedy na liście jest też nazwa pliku
        labels = {key: name if names.count(name) == 1 else f"{name} [{key}]" for key, (name, modes) in self.maps.items()
                  if MODE_NAMES[mode] in modes}
        field.set_labels(labels)
        value = field.value
        if value is None:
            return
        key = self.find_map(value)
        text = ""
        if key is None and value:
            text = f"Mapy „{value}” nie ma {self.where}."
        elif key is not None and key not in labels:
            text = f"Na tej mapie nie da się grać w trybie „{MODE_NAMES[mode].lower()}”. Wybierz inną."
        field.widget.set(labels.get(key) or (self.maps[key][0] if key else value or "(wbudowana)"))
        self.map_warning.configure(text=text)
        if text:
            self.map_warning.grid(row=self.map_warning_row, column=0, columnspan=2, sticky="w", padx=8)
        else:
            self.map_warning.grid_remove()

    # --- wartości --------------------------------------------------------------
    def show(self, values, present):
        """Pokazuje wartości przeczytane z tekstu; present – nazwy ustawień, które w nim są."""
        for name, field in self.fields.items():
            field.show(values[name])
            title, label = self.titles[name]
            text = label if name in present or not present else f"{label}  (brak w pliku)"
            if title.cget("text") != text:
                title.configure(text=text)
        self.show_map_list()

    def changed(self, name, value):
        if name in ("tryb", "mapa"):
            self.show_map_list()
        self.on_change(name, value)
