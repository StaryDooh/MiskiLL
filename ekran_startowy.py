"""Ekran startowy z logo autora (0.3.0.10): widać go od otwarcia okna, przez szukanie serwera i wczytywanie, aż do gry.

Zasłania całe okno (także napisy gry i menu). Znika, gdy świat jest gotowy, ale nie wcześniej niż po MIN_TIME od
pokazania – żeby dało się przeczytać napis. Gdy serwera nie ma, znika po WAIT_FOR_WORLD od końca wczytywania
(wtedy gracz musi zobaczyć, co gra o tym pisze).
"""
import os
import time
from pathlib import Path

TITLE = "StaryDooh"
ADDRESS = "https://starydooh.github.io"
MIN_TIME = 3.0              # tyle sekund logo widać na pewno
WAIT_FOR_WORLD = 1.5        # tyle najwyżej czekamy na mapę z serwera, gdy gra jest już wczytana
FRONT = -90                 # przed wszystkim, co gra rysuje na ekranie (z w camera.ui, mniejsze = bliżej)


class SplashScreen:
    """Tworzyć zaraz po oknie Ursiny."""

    def __init__(self, app, here):
        from ursina import Entity, Text, Texture, camera, color
        from ursina.shaders import unlit_shader
        self.app = app
        self.root = Entity(parent=camera.ui, z=FRONT)
        Entity(parent=self.root, model="quad", scale=(10, 2), color=color.black, shader=unlit_shader)
        path = os.path.join(here, "tekstury", "logo.png")
        if os.path.isfile(path):
            Entity(parent=self.root, model="quad", texture=Texture(Path(path), filtering="mipmap"), color=color.white,
                   scale=0.6, position=(0, 0.12, -1), shader=unlit_shader)
        else:
            print("Brak logo:", path)
        Text(TITLE, parent=self.root, position=(0, -0.27, -1), origin=(0, 0), scale=2.6, color=color.white)
        Text(ADDRESS, parent=self.root, position=(0, -0.35, -1), origin=(0, 0), scale=1.3, color=color.rgb32(237, 28, 36))
        self.draw()
        self.draw()                          # druga klatka: pierwsza bywa narysowana, zanim system pokaże okno
        self.shown_at = time.monotonic()

    def draw(self):
        """Rysuje klatkę w czasie wczytywania (gra jeszcze nie rysuje sama), żeby okno odpowiadało systemowi."""
        from ursina import camera
        # Ursina ustawia proporcje napisów i obrazków dopiero po ruszeniu pętli gry – bez tego logo byłoby
        # powiększone na całe okno (widać by było tylko jego czerwony środek)
        w, h = self.app.win.getXSize(), self.app.win.getYSize()
        if w > 0 and h > 0:
            size = camera._ui_size * 0.5
            camera.ui_lens.set_film_size(size * w / h, size)
        self.app.graphicsEngine.renderFrame()

    def finish_when(self, ready, done):
        """Wczytane: logo znika, gdy ready() albo gdy minie czas czekania; potem woła done()."""
        loaded_at = time.monotonic()

        def check(task):
            now = time.monotonic()
            if now - self.shown_at < MIN_TIME or not (ready() or now - loaded_at > WAIT_FOR_WORLD):
                return task.cont
            from ursina import destroy
            destroy(self.root)
            done()
            return task.done
        self.app.taskMgr.add(check, "miski-ekran-startowy")
