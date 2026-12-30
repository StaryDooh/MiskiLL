"""Generator dźwięków Miśki LL (czysty Python, bez dodatkowych bibliotek).

Uruchom:  python dzwieki.py   – zapisuje pliki .wav do folderu "dzwieki".
Dźwięki są syntetyzowane od zera (fale i szum), więc są w całości częścią gry
i mają tę samą licencję co gra. Gotowe pliki .wav leżą w repozytorium, więc
budowanie gry nie wymaga uruchamiania tego skryptu – tylko po zmianie brzmienia.

  strzal.wav     – wesołe „pyk” przy wystrzale kulki z Miodomiotu
  plask.wav      – „plask”, gdy kulka trafia i rozpada się na kawałki
  trafienie.wav  – mokre „chlap” w futro, gdy TWOJA kulka trafi przeciwnika
  krok1..5.wav   – miękkie tupnięcie łapy misia (kroki innych misiów i własne)
  strzelba.wav   – mocne „pfump” strzelby na kulki (0.0.6.0)
  przeladowanie.wav – „szczęk-szczęk” pompki przy przeładowaniu strzelby
  podniesienie.wav  – wesołe „dzyń-dzyń”, gdy miś podniesie broń z podłogi
  karabin.wav    – krótkie, suche „tak” karabinu szturmowego (seria, 0.0.6.4)
  polewaczka.wav – bardzo krótkie, wysokie „pyk” polewaczki (20 na sekundę, 0.0.6.7)
  bazia.wav      – głębokie „fuuum” wystrzału z bazi (0.0.6.7)
  wybuch.wav     – „plaś-bum” pękającej kuli bazi (0.0.6.7)
  bomba.wav      – wybuch bomby przy ulu: „BUM”, chlust i kapiący miód (0.5.0.0)
  roj.wav        – rozzłoszczony rój pszczół po wybuchu ula (0.5.0.0)
  bak1..3.wav    – śmieszny „prrrt”, gdy miś puszcza bąka i znika w zielonej mgiełce (0.5.2.0)
  sniperka.wav   – ostry, głośny „trzask” sniperki z krótkim pogłosem (0.0.6.10)

Uruchom:  python dzwieki.py nowe   – zapisuje tylko dźwięki nowych broni (stare pliki zostają bit w bit).
"""
import sys
import math
import os
import random
import struct
import wave

RATE = 44100
FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dzwieki")


def write_wav(name, samples):
    """Zapisuje próbki (-1..1) jako 16-bitowy plik mono, z normalizacją i miękkim końcem."""
    peak = max(1e-9, max(abs(s) for s in samples))
    fade = int(RATE * 0.004)
    out = bytearray()
    for i, s in enumerate(samples):
        s = s / peak * 0.85
        if i >= len(samples) - fade:
            s *= (len(samples) - i) / fade
        out += struct.pack("<h", int(max(-1.0, min(1.0, s)) * 32767))
    os.makedirs(FOLDER, exist_ok=True)
    path = os.path.join(FOLDER, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(bytes(out))
    return path


def sweep(duration, f_start, f_end, decay, shape=lambda ph: math.sin(ph)):
    """Ton opadający od f_start do f_end z wykładniczym wygasaniem."""
    n = int(RATE * duration)
    phase, out = 0.0, []
    for i in range(n):
        t = i / RATE
        f = f_end + (f_start - f_end) * math.exp(-t * 30)
        phase += 2 * math.pi * f / RATE
        attack = min(1.0, i / (RATE * 0.002))
        out.append(shape(phase) * math.exp(-t * decay) * attack)
    return out


def noise(duration, decay, smooth=0.0, seed=1):
    """Szum z wygasaniem; smooth > 0 przyciemnia go (prosty filtr dolnoprzepustowy)."""
    rnd = random.Random(seed)
    n = int(RATE * duration)
    last, out = 0.0, []
    for i in range(n):
        x = rnd.uniform(-1, 1)
        last = last * smooth + x * (1 - smooth)
        out.append(last * math.exp(-i / RATE * decay))
    return out


def mix(*tracks):
    n = max(len(t) for t, _ in tracks)
    out = [0.0] * n
    for track, gain in tracks:
        for i, s in enumerate(track):
            out[i] += s * gain
    return out


def shot():
    # „pyk”: szybko opadający ton (jak korek z butelki) + krótki klik na początku
    body = sweep(0.16, 1100, 260, 28)
    click = noise(0.012, 400, smooth=0.3, seed=7)
    return mix((body, 1.0), (click, 0.35))


def splat():
    # „plask”: miękki, przyciemniony szum + niski „bum” pod spodem
    # (pasmo podniesione do ok. 0,4–2 kHz – sam niski „bum” jest niesłyszalny w małych głośnikach)
    wet = bandpass_sweep(noise(0.22, 20, smooth=0.0, seed=3), 1800, 450, 1.2, 15)
    thump = sweep(0.2, 260, 110, 22)
    wet_peak = max(abs(x) for x in wet) or 1.0
    mixed = mix(([x / wet_peak for x in wet], 1.0), (thump, 0.3))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(1.8 * x / peak) for x in mixed]


def bandpass_sweep(signal, f_start, f_end, q, speed):
    """Rezonansowy filtr pasmowy (biquad), którego częstotliwość opada od f_start do f_end."""
    out, x1, x2, y1, y2 = [], 0.0, 0.0, 0.0, 0.0
    for i, x in enumerate(signal):
        t = i / RATE
        f = f_end + (f_start - f_end) * math.exp(-t * speed)
        w = 2 * math.pi * f / RATE
        alpha = math.sin(w) / (2 * q)
        a0 = 1 + alpha
        b0, b2 = alpha / a0, -alpha / a0
        a1, a2 = -2 * math.cos(w) / a0, (1 - alpha) / a0
        y = b0 * x + b2 * x2 - a1 * y1 - a2 * y2
        x2, x1, y2, y1 = x1, x, y1, y
        out.append(y)
    return out


def hit():
    # „chlap” w mokre futro: wyraźne, średnio wysokie plaśnięcie (szum przez filtr opadający
    # 2600 -> 700 Hz), mokre „mlaśnięcie” tuż po nim i krótkie kapnięcia. Pasmo 0,5–3 kHz
    # jest dobrze słychać także w małych głośnikach laptopa (sam bas ginął – 0.0.1.2 v1).
    slap = bandpass_sweep(noise(0.16, 26, smooth=0.0, seed=11), 2600, 700, 1.6, 22)
    squelch = bandpass_sweep(noise(0.22, 14, smooth=0.0, seed=5), 1500, 500, 3.0, 9)
    squelch = [0.0] * int(RATE * 0.03) + squelch          # mlaśnięcie chwilę po uderzeniu
    drip1 = [0.0] * int(RATE * 0.11) + sweep(0.05, 1900, 1200, 55)
    drip2 = [0.0] * int(RATE * 0.17) + sweep(0.05, 1600, 1000, 60)
    mixed = mix((slap, 1.0), (squelch, 0.9), (drip1, 0.18), (drip2, 0.14))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(2.2 * x / peak) for x in mixed]    # łagodne nasycenie = głośniej, bez trzasków


def lowpass(signal, fc):
    """Prosty filtr dolnoprzepustowy (jednobiegunowy, bez rezonansu – nie „piszczy”)."""
    a = math.exp(-2 * math.pi * fc / RATE)
    out, y = [], 0.0
    for x in signal:
        y = a * y + (1 - a) * x
        out.append(y)
    return out


def step(seed):
    # Miękkie tupnięcie łapy (0.0.4.8). Wcześniejsze wersje (filtry z rezonansem i ton „bum”)
    # brzmiały sztucznie, więc teraz to sam szum – jak prawdziwe uderzenie: głuchy, przytłumiony
    # „tup” (różowawy szum przez dwa łagodne filtry dolnoprzepustowe), krótkie „osiadanie” łapy
    # tuż po nim i ledwie słyszalny szelest futra. Każda odmiana ma trochę inne parametry.
    rnd = random.Random(seed)
    n = int(RATE * 0.16)
    white = [rnd.uniform(-1, 1) for _ in range(n)]
    pink, acc = [], 0.0
    for x in white:                         # „różowawy” szum: więcej dołu, mniej syczenia
        acc = acc * 0.93 + x * 0.3
        pink.append(acc + x * 0.35)
    fc = rnd.uniform(800, 1100)
    body = lowpass(lowpass(pink, fc), fc * 1.4)
    rumble = lowpass(body, 160)             # bez dudnienia poniżej ok. 150 Hz – w małych głośnikach i tak
    body = [x - y for x, y in zip(body, rumble)]   # go nie słychać, a w dużych brzmi jak bęben
    rustle = [x - y for x, y in zip(white, lowpass(white, 2500))]   # górą: szelest futra
    attack, decay = rnd.uniform(0.004, 0.007), rnd.uniform(0.028, 0.04)
    settle_at, settle_gain = rnd.uniform(0.022, 0.034), rnd.uniform(0.3, 0.45)
    out = []
    for i in range(n):
        t = i / RATE
        env = min(1.0, t / attack) * math.exp(-t / decay)
        ts = t - settle_at                  # „osiadanie” poduszki łapy chwilę po uderzeniu
        if ts > 0:
            env += settle_gain * min(1.0, ts / 0.006) * math.exp(-ts / 0.03)
        fur = min(1.0, t / 0.015) * math.exp(-t / 0.05)
        out.append(body[i] * env + rustle[i] * fur * 0.035)
    peak = max(abs(x) for x in out) or 1.0
    return [math.tanh(1.2 * x / peak) for x in out]


def shotgun():
    # „pfump”: głośny podmuch sprężonego powietrza (szum przez filtr opadający 2800 -> 600 Hz),
    # pod nim krótki opadający ton (cięższy niż „pyk” pistoleciku) i mechaniczny klik na początku.
    blast = bandpass_sweep(noise(0.32, 11, smooth=0.0, seed=21), 2800, 600, 0.9, 9)
    blast_peak = max(abs(x) for x in blast) or 1.0
    body = sweep(0.26, 820, 190, 13)
    click = noise(0.01, 500, smooth=0.2, seed=22)
    mixed = mix(([x / blast_peak for x in blast], 1.0), (body, 0.55), (click, 0.4))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(2.0 * x / peak) for x in mixed]


def reload_pump():
    # „szczęk-szczęk”: pompka do tyłu i do przodu – dwa krótkie metaliczno-plastikowe kliki (1,5–3 kHz)
    # połączone cichym szuraniem.
    def clack(seed, f):
        return mix((bandpass_sweep(noise(0.05, 80, seed=seed), f, f * 0.7, 4.0, 40), 1.0),
                   (sweep(0.03, f * 0.9, f * 0.6, 120), 0.25))
    slide = lowpass(noise(0.16, 6, seed=23), 1800)
    first, second = clack(24, 2600), clack(25, 2100)
    out = mix((first, 1.0), ([0.0] * int(RATE * 0.03) + slide, 0.25),
              ([0.0] * int(RATE * 0.2) + second, 1.0))
    peak = max(abs(x) for x in out) or 1.0
    return [math.tanh(1.6 * x / peak) for x in out]


def pickup():
    # „dzyń-dzyń”: dwa krótkie, wesołe tony w górę (jak w grach przy podniesieniu czegoś)
    one = sweep(0.12, 900, 880, 18)
    two = [0.0] * int(RATE * 0.09) + sweep(0.18, 1350, 1320, 14)
    return mix((one, 0.8), (two, 1.0))


def rifle():
    # „tak”: krótki, suchy strzał serii – szybki ton 1500 -> 500 Hz i trzask szumu w paśmie 1–3 kHz.
    # Krótki (0,09 s), żeby 10 strzałów na sekundę nie zlewało się w jeden szum.
    body = sweep(0.09, 1500, 500, 45)
    crack = bandpass_sweep(noise(0.06, 70, seed=41), 3000, 1200, 1.5, 30)
    crack_peak = max(abs(x) for x in crack) or 1.0
    mixed = mix((body, 0.8), ([x / crack_peak for x in crack], 0.7))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(1.8 * x / peak) for x in mixed]


def smg():
    # polewaczka: bardzo krótkie, wysokie „pyk” (0,05 s) – 20 na sekundę nie może się zlewać w jeden szum
    body = sweep(0.05, 2100, 900, 70)
    crack = bandpass_sweep(noise(0.04, 110, seed=51), 3200, 1600, 1.8, 40)
    crack_peak = max(abs(x) for x in crack) or 1.0
    mixed = mix((body, 0.8), ([x / crack_peak for x in crack], 0.6))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(1.8 * x / peak) for x in mixed]


def bazooka():
    # bazia: głębokie „fuuum” – długi podmuch powietrza (szum 1800 -> 450 Hz) i opadający ton,
    # na początku stuknięcie (kula wylatuje z rury)
    blast = bandpass_sweep(noise(0.5, 6, seed=61), 1800, 450, 0.8, 5)
    blast_peak = max(abs(x) for x in blast) or 1.0
    body = sweep(0.4, 650, 170, 8)
    click = noise(0.012, 400, smooth=0.2, seed=62)
    mixed = mix(([x / blast_peak for x in blast], 1.0), (body, 0.6), (click, 0.5))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(2.2 * x / peak) for x in mixed]


def explosion():
    # wybuch kuli bazi: mokre, głośne „PLAŚ-bum” – szeroki szum opadający 2500 -> 400 Hz, dudnienie
    # i kilka mniejszych chlapnięć odłamków po chwili
    blast = bandpass_sweep(noise(0.7, 5, seed=71), 2500, 400, 0.7, 4)
    blast_peak = max(abs(x) for x in blast) or 1.0
    boom = sweep(0.5, 300, 90, 7)
    tracks = [([x / blast_peak for x in blast], 1.0), (boom, 0.5)]
    for i, delay in enumerate((0.08, 0.15, 0.23)):
        drop = bandpass_sweep(noise(0.08, 50, seed=72 + i), 1800 - i * 300, 900, 2.0, 25)
        drop_peak = max(abs(x) for x in drop) or 1.0
        tracks.append(([0.0] * int(RATE * delay) + [x / drop_peak for x in drop], 0.35))
    mixed = mix(*tracks)
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(2.4 * x / peak) for x in mixed]


def sniper():
    # sniperka: ostry trzask (szum 3000 -> 1200 Hz, bardzo szybki atak) i opadający ton, potem krótki pogłos
    crack = bandpass_sweep(noise(0.12, 30, seed=81), 3000, 1200, 1.2, 20)
    crack_peak = max(abs(x) for x in crack) or 1.0
    body = sweep(0.16, 1400, 380, 22)
    tail = lowpass(noise(0.45, 7, seed=82), 1500)
    tail_peak = max(abs(x) for x in tail) or 1.0
    mixed = mix(([x / crack_peak for x in crack], 1.0), (body, 0.6),
                ([0.0] * int(RATE * 0.05) + [x / tail_peak for x in tail], 0.25))
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(2.2 * x / peak) for x in mixed]


def bomb_tick():
    # tykanie bomby: krótkie, czyste „pik” (też odliczanie przed rundą)
    return mix((sweep(0.09, 1500, 1320, 30), 1.0), (noise(0.006, 500, smooth=0.2, seed=91), 0.25))


def bomb_defused():
    # bomba rozbrojona: trzy wesołe, coraz wyższe tony
    out = []
    for i, f in enumerate((660, 880, 1320)):
        out.append(([0.0] * int(RATE * 0.11 * i) + sweep(0.32, f, f, 9), 0.8))
    return mix(*out)


def honey_bomb():
    # bomba przy ulu (0.5.0.0): głębokie BUM, mokry chlust i przez chwilę kapiący miód
    boom = sweep(1.1, 190, 48, 3.6)
    blast = bandpass_sweep(noise(0.9, 4, seed=81), 2200, 260, 0.7, 5)
    gush = bandpass_sweep(noise(1.3, 2.2, seed=82), 700, 1500, 1.2, 2)
    rnd = random.Random(83)
    tracks = [(boom, 1.0)]
    for x, gain, at in ((blast, 0.9, 0.0), (gush, 0.3, 0.12)):
        peak = max(abs(v) for v in x) or 1.0
        tracks.append(([0.0] * int(RATE * at) + [v / peak for v in x], gain))
    for _ in range(16):                                  # krople: krótkie, niskie „plup”
        f = rnd.uniform(240, 620)
        tracks.append(([0.0] * int(RATE * rnd.uniform(0.5, 1.9)) + sweep(0.09, f * 1.8, f, 38), rnd.uniform(0.08, 0.22)))
    mixed = mix(*tracks)
    peak = max(abs(x) for x in mixed) or 1.0
    return [math.tanh(1.9 * x / peak) for x in mixed]


def angry_bees():
    # rozzłoszczony rój: kilka brzęczących głosów o trochę innej, falującej wysokości; narasta i cichnie
    rnd = random.Random(91)
    n = int(RATE * 4.2)
    out = [0.0] * n
    for _ in range(7):
        f, wob, ph, wph = rnd.uniform(175, 260), rnd.uniform(2, 6), rnd.random(), rnd.uniform(0, 6.3)
        for i in range(n):
            t = i / RATE
            ph += f * (1 + 0.06 * math.sin(wob * t * 2.2 + wph)) / RATE
            out[i] += (2 * (ph % 1.0) - 1) * (0.6 + 0.4 * math.sin(wob * t + wph))
    out = lowpass(out, 1500)
    return [x * min(1.0, i / RATE / 0.8) * min(1.0, (n - i) / RATE / 1.6) for i, x in enumerate(out)]


def fart(seed, seconds, high, low, flutter):
    """„Prrrt”: seria nierównych pyknięć (high -> low na sekundę), każde z dwoma pogłosami jak w brzuszku; flutter – jak bardzo nierówno."""
    rnd = random.Random(seed)
    n = int(RATE * seconds)
    out = [0.0] * (n + int(RATE * 0.06))
    t = 0.0
    while t < seconds:
        k = t / seconds
        f = (high + (low - high) * k + 0.12 * high * math.sin(k * 9 + seed)) * rnd.uniform(1 - flutter, 1 + flutter)
        loud = min(1.0, t / 0.02) * min(1.0, (seconds - t) / 0.09) * rnd.uniform(0.75, 1.0)
        start, body = int(t * RATE), rnd.uniform(310, 360) * (1.15 - 0.3 * k)
        for i in range(min(int(RATE * 0.03), len(out) - start)):
            s = i / RATE
            out[start + i] += loud * (math.exp(-s * 190) * math.sin(math.tau * body * s)
                                      + 0.5 * math.exp(-s * 260) * math.sin(math.tau * body * 2.7 * s))
        t += 1.0 / f
    air = lowpass(noise(seconds, 1.5, seed=seed + 1), 1400)
    out = mix((out, 1.0), (air, 0.12))
    peak = max(abs(x) for x in out) or 1.0
    return [math.tanh(1.9 * x / peak) for x in out]


FARTS = (("bak1.wav", lambda: fart(101, 0.75, 105, 62, 0.10)), ("bak2.wav", lambda: fart(111, 0.5, 78, 130, 0.07)),
         ("bak3.wav", lambda: fart(121, 1.0, 92, 40, 0.2)))

NEW_SOUNDS = FARTS + (("bomba.wav", honey_bomb), ("roj.wav", angry_bees), ("pik.wav", bomb_tick), ("rozbrojona.wav", bomb_defused), ("strzelba.wav", shotgun), ("przeladowanie.wav", reload_pump), ("podniesienie.wav", pickup),
              ("karabin.wav", rifle), ("polewaczka.wav", smg), ("bazia.wav", bazooka), ("wybuch.wav", explosion),
              ("sniperka.wav", sniper))

STEPS = [("krok%d.wav" % i, 30 + i) for i in range(1, 6)]

if __name__ == "__main__":
    if sys.argv[1:] == ["nowe"]:
        for name, make in NEW_SOUNDS:
            print(write_wav(name, make()))
        sys.exit()
    for name, make in (("strzal.wav", shot), ("plask.wav", splat), ("trafienie.wav", hit)) + NEW_SOUNDS:
        print(write_wav(name, make()))
    for name, seed in STEPS:
        print(write_wav(name, step(seed)))
