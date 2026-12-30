"""Ruch misia: bieg, skok, lądowanie, upadek i oddech (0.5.0.1: wyjęte z client.py i zrobione od nowa).

Tylko wygląd – pozycje, trafienia i zasady liczy serwer. Moduł nie potrzebuje Ursiny: miś to obiekt z modele.make_bear,
a stawy ustawiane są od razu na wszystkich osiach (setHpr/setPos Pandy) – pojedyncze rotation_x, rotation_z
Ursiny są kilka razy wolniejsze.

Kąty: pochylenie dodatnie = w dół (noga do tyłu), tak jak rotation_x w Ursinie."""
import math

from common import MOVE_SPEED

STRIDE = 2.0        # tyle kratek miś przechodzi na jeden pełny cykl kroków (0.0.4.7: było 1.25 –
                    # nogi przebierały za szybko; teraz w biegu 4,5 kroku na sekundę)
THIGH, SHIN = 0.21, 0.25          # długość uda i łydki z łapą (jak w model_misia.py)
FALL_TIME = 0.38                  # tyle sekund trwa przewrócenie się misia
SIDE_TURN = 75.0                  # najwyżej o tyle stopni nogi skręcają w stronę biegu
TAU = 2 * math.pi


def turn(joint, x, y=0.0, z=0.0):
    joint.setHpr(-y, -x, z)       # to samo co joint.rotation = (x, y, z) w Ursinie


def leg_pose(phase, amount):
    """(udo do przodu, zgięcie kolana) w stopniach. phase 0 = łapa staje na ziemi z przodu, 0–π = odpycha się,
    π–2π = zgięta wraca do przodu."""
    back = max(0.0, -math.sin(phase + 0.35))
    return (34 * math.cos(phase - 0.12) + 9) * amount, (10 + 78 * back * back) * amount


def leg_reach(thigh, knee):
    """Jak nisko pod biodrem jest łapa (0,46 = noga prosta)."""
    a = math.radians(thigh)
    return THIGH * math.cos(a) + SHIN * math.cos(a - math.radians(knee))


def animate_bear(bear, dt, now, alive, airborne, pitch):
    """Ustawia stawy misia na tę klatkę. now – zegar gry w sekundach, pitch – dokąd celuje (radiany, w górę dodatnie).

    Zwraca True, gdy w tej klatce łapa misia stanęła na ziemi (krok albo lądowanie po skoku)."""
    pos = bear.getPos()
    x, z = pos[0], pos[2]
    first = bear.last is None
    dx, dz = (0.0, 0.0) if first else (x - bear.last[0], z - bear.last[1])
    bear.last = (x, z)
    moved = math.hypot(dx, dz)
    if moved > 1.5:                         # odrodzenie / teleport – to nie był krok
        moved = dx = dz = 0.0
    ease = min(1.0, dt * 10)
    bear.speed += (moved / max(dt, 1e-3) - bear.speed) * ease
    landed = bear.was_airborne and not airborne
    bear.was_airborne = airborne
    body, neck, legs, knees, (free_arm, gun_arm) = bear.body, bear.neck, bear.legs, bear.knees, bear.arms

    if not alive:
        # przewraca się coraz szybciej, zamiast zniknąć z nóg w jednej klatce; potem leży i nic już nie liczymy
        if bear.fall < 1.0:
            bear.fall = 1.0 if first else min(1.0, bear.fall + dt / FALL_TIME)
            k = bear.fall * bear.fall
            body.setPos(0, 0.27 * k, 0)
            turn(body, 0, 0, 85 * k)
            for leg, knee, bend in ((legs[0], knees[0], 14), (legs[1], knees[1], 30)):
                turn(leg, -bend * k)
                turn(knee, bend * 1.4 * k)
            turn(free_arm, -50 * k, 0, -35 * k)
            turn(neck, 0, 0, 10 * k)
            bear.air = bear.squash = 0.0
        return False
    bear.fall = 0.0

    # kierunek biegu względem tego, dokąd patrzy miś: nogi skręcają w bok, a do tyłu kroki idą wstecz
    if moved > 1e-4:
        facing = math.radians(-bear.getH())
        sin, cos = math.sin(facing), math.cos(facing)
        ahead, side = (dx * sin + dz * cos) / moved, (dx * cos - dz * sin) / moved
        if ahead < -0.35:
            bear.backward = True
        elif ahead > -0.15:
            bear.backward = False
        if bear.backward:
            ahead, side = -ahead, -side
        want = max(-SIDE_TURN, min(SIDE_TURN, math.degrees(math.atan2(side, ahead))))
        bear.heading += (want - bear.heading) * ease
    amount = min(1.0, bear.speed / MOVE_SPEED)          # 0 = stoi, 1 = pełny bieg
    old_foot = math.floor(bear.walk / math.pi)
    bear.walk += (-moved if bear.backward else moved) * TAU / STRIDE
    # „człap” przy każdym postawieniu łapy (raz lewa, raz prawa) – dźwięk w rytm ruchu nóg
    stepped = not airborne and amount > 0.25 and math.floor(bear.walk / math.pi) != old_foot
    walk, heading = bear.walk, math.radians(bear.heading)
    # płynne przejścia: bieg -> skok -> lądowanie (ugięcie kolan)
    bear.air += ((1.0 if airborne else 0.0) - bear.air) * min(1.0, dt * 14)
    if landed:
        bear.squash = 1.0
    bear.squash = max(0.0, bear.squash - dt * 4.5)
    air, ground = bear.air, 1.0 - bear.air
    crouch = 34 * math.sin(math.pi * bear.squash) * ground
    run = amount * ground

    stride = run * (1 - 0.4 * abs(math.sin(heading)))   # bokiem kroki są krótsze
    left, left_knee = leg_pose(walk, stride)
    right, right_knee = leg_pose(walk + math.pi, stride)
    left += crouch + 52 * air                           # w skoku nogi podkulone, każda inaczej
    left_knee += 2 * crouch + 78 * air
    right += crouch + 8 * air
    right_knee += 2 * crouch + 48 * air
    leg_turn = bear.heading * run
    turn(legs[0], -left, leg_turn)
    turn(legs[1], -right, leg_turn)
    turn(knees[0], left_knee)
    turn(knees[1], right_knee)

    # ciało opada tak, żeby niższa łapa dotykała ziemi; tuż przed postawieniem łapy miś na chwilę leci
    low = THIGH + SHIN - max(leg_reach(left, left_knee), leg_reach(right, right_knee))
    hop = 0.035 * run * (1 + math.cos(2 * walk + 1.0))
    swing = math.cos(walk)                              # 1 = lewa łapa z przodu
    breath = math.sin(now * 2.2 + bear.seed)
    rest = 1.0 - amount
    way = -1.0 if bear.backward else 1.0
    lean = 9 * run * way
    body.setPos(0.018 * math.sin(walk) * run, hop - low * ground, 0)
    turn(body, lean * math.cos(heading) + crouch * 0.25, 6 * swing * run, -lean * math.sin(heading) - 2.5 * math.sin(walk) * run)
    aim = -math.degrees(pitch)
    # głowa patrzy tam, gdzie celuje miś, i nie kołysze się razem z ciałem
    turn(neck, aim * 0.45 - lean * 0.7 + breath * 2.5 * rest, -6 * swing * run, breath * 2 * rest + 1.5 * math.sin(walk) * run)
    # ręka z bronią prawie nie drży, wolna macha przeciwnie do lewej nogi
    turn(gun_arm, aim * 0.8 - lean * 0.6 + 2.5 * math.sin(2 * walk) * run, -5 * swing * run)
    turn(free_arm, (38 * swing - 12) * run - 105 * air + breath * 2 * rest, 0, -(5 + 4 * run + 22 * air + breath * rest))
    return stepped or landed
