"""Efekty strzałów: kolorowe kulki lecące z lufy i ich rozpad na kawałki po trafieniu.

To wyłącznie oprawa graficzna po stronie gracza. O trafieniu dalej decyduje serwer
(strzał natychmiastowy), a kulka tylko pokazuje, dokąd poleciał strzał.

KOLOR_SHADER: kolory efektów (i broni) rysujemy własnym prostym shaderem.
Bez shadera (shader=None) Panda3D używa starego "stałego potoku" OpenGL, który mnoży
kolor przez kolory wierzchołków modelu i bywa różnie obsługiwany przez sterowniki –
na Windowsie kulki wychodziły przez to czarne (0.0.0.9). Ten shader bierze tylko kolor
encji (p3d_ColorScale) i lekko przyciemnia boki, żeby kulka wyglądała na okrągłą.
"""
import colorsys
import math
import os
import random
from time import perf_counter as _perf_counter

from ursina import Entity, Vec2, Vec3, color, destroy
from ursina.shader import Shader


# --- Wydajność (0.0.6.25) ------------------------------------------------------------------
def destroy_tree(entity):
    """Usuwa encję RAZEM z jej częściami. destroy() Ursiny usuwa tylko samą encję: części (np. połysk kulki,
    łapy misia, obracająca się broń na podłodze) znikały z ekranu, ale zostawały na liście Ursiny na zawsze.
    W czasie meczu przybywało ich ok. 30 na sekundę, a Ursina przegląda całą listę w każdej klatce –
    gra zwalniała tym bardziej, im dłużej trwał mecz."""
    if entity is None:
        return
    for child in list(getattr(entity, "_children", ())):
        if child:
            destroy_tree(child)
    destroy(entity)


_SHARED_MODELS = {}         # klucz -> gotowa, złączona bryła (wzór do kopiowania)


_LIGHT_BALLS = {}


def light_ball(slices, rings):
    """Kula o średnicy 1 z kilkudziesięciu wierzchołków (0.5.0.1). Kula Ursiny ma ich 2880 (960 trójkątów), więc jedna
    broń z kilkunastoma małymi kulkami była cięższa niż cały miś, choć w grze ma kilkadziesiąt pikseli."""
    ball = _LIGHT_BALLS.get((slices, rings))
    if ball is None:
        from panda3d.core import NodePath
        from ursina import Mesh
        dirs = [Vec3(math.sin(math.pi * r / rings) * math.cos(math.tau * i / slices), math.cos(math.pi * r / rings),
                     math.sin(math.pi * r / rings) * math.sin(math.tau * i / slices))
                for r in range(rings + 1) for i in range(slices)]
        tris = []
        for r in range(rings):
            for i in range(slices):
                a, b = r * slices + i, r * slices + (i + 1) % slices
                if r:
                    tris += [a, b, a + slices]
                if r < rings - 1:
                    tris += [b, b + slices, a + slices]
        ball = NodePath("kula")
        Mesh(vertices=[d * 0.5 for d in dirs], triangles=tris, normals=dirs).copyTo(ball)
        _LIGHT_BALLS[slices, rings] = ball
    return ball


def merge_parts(holder):
    """Skleja wszystkie części (encje z modelem) pod holder w JEDNĄ bryłę (Geom). Zwraca NodePath z GeomNode albo None,
    gdy któraś część nie jest z trójkątów (wtedy shared_model użyje combine() Ursiny).

    0.0.6.27: zamiast combine() Ursiny (Python liczy każdy wierzchołek – ok. 0,2–0,6 s na broń albo misia, czyli
    zacięcie gry, gdy wchodzi nowy gracz) robi to Panda3D w C++: każda część jest przenoszona do wspólnego układu
    (transformVertices), dostaje swój kolor w wierzchołkach (setColor), a potem bajty wierzchołków i trójkątów są
    po prostu doklejane. (flattenStrong() Pandy nie wystarcza: nie skleja brył większych niż pozwala sterownik
    karty – np. 3000 wierzchołków – a kula Ursiny ma 2880.)"""
    from panda3d.core import (Geom, GeomEnums, GeomNode, GeomTriangles, GeomVertexArrayFormat, GeomVertexData,
                              GeomVertexFormat, LMatrix3, LMatrix4, NodePath)
    fmt = GeomVertexFormat()                 # każda kolumna w osobnej tablicy (normalne liczone osobno, niżej)
    fmt.addArray(GeomVertexArrayFormat("vertex", 3, GeomEnums.NT_float32, GeomEnums.C_point))
    fmt.addArray(GeomVertexArrayFormat("normal", 3, GeomEnums.NT_float32, GeomEnums.C_normal))
    fmt.addArray(GeomVertexArrayFormat("color", 4, GeomEnums.NT_uint8, GeomEnums.C_color))
    fmt.addArray(GeomVertexArrayFormat("texcoord", 2, GeomEnums.NT_float32, GeomEnums.C_texcoord))
    fmt = GeomVertexFormat.registerFormat(fmt)
    arrays, tris, total = [[], [], [], []], [], 0
    stack = list(holder.children)
    while stack:
        e = stack.pop()
        stack.extend(e.children)
        model = getattr(e, "model", None)
        if model is None or not e.enabled:
            continue
        col = e.color
        nodes = model.findAllMatches("**/+GeomNode")
        if model.node().isGeomNode():
            nodes = [model] + list(nodes)
        if model.name == "sphere":               # kule z mniejszej liczby trójkątów: drobne mogą mieć ich najmniej
            size = max(model.getNetTransform().getMat().xformVec((0, 1, 0)).length(),
                       model.getNetTransform().getMat().xformVec((0, 0, 1)).length())
            whole = model.getMat(holder)
            nodes = [(np, whole) for np in light_ball(*((12, 8) if size < 0.12 else (20, 12))).findAllMatches("**/+GeomNode")]
        else:
            nodes = [(np, np.getMat(holder)) for np in nodes]
        for np, mat in nodes:
            gnode = np.node()
            for k in range(gnode.getNumGeoms()):
                geom = gnode.getGeom(k)
                if geom.getPrimitiveType() != GeomEnums.PT_polygons:
                    return None
                vdata = geom.getVertexData().convertTo(fmt)
                vdata = GeomVertexData(vdata.setColor(col))
                vdata.transformVertices(mat)
                # Normalne jak w osobnej części: KOLOR_SHADER mnożył je przez macierz części (ze skalą), a Panda
                # przelicza je „poprawnie” (odwrotność transpozycji) – tu odwracamy to, żeby cieniowanie było
                # identyczne jak przed złączeniem.
                m3 = LMatrix3(mat.getUpper3())
                m3.invertInPlace()
                m3.transposeInPlace()
                normals = GeomVertexData(geom.getVertexData().convertTo(fmt))
                normals.transformVertices(LMatrix4(m3))
                for a in (0, 2, 3):
                    arrays[a].append(vdata.getArray(a).getHandle().getData())
                arrays[1].append(normals.getArray(1).getHandle().getData())
                for n in range(geom.getNumPrimitives()):
                    prim = geom.getPrimitive(n).decompose().makeCopy()
                    prim.makeIndexed()
                    prim.setIndexType(GeomEnums.NT_uint32)
                    prim.offsetVertices(total)
                    tris.append(prim.getVertices().getHandle().getData())
                    if getattr(e, "double_sided", False):     # 0.0.6.31: np. krążek w wylocie bazii – widać z obu stron
                        back = prim.reverse().makeCopy()
                        back.setIndexType(GeomEnums.NT_uint32)
                        tris.append(back.getVertices().getHandle().getData())
                total += vdata.getNumRows()
    vdata = GeomVertexData("miski-model", fmt, Geom.UHStatic)
    vdata.setNumRows(total)
    for a, parts in enumerate(arrays):
        vdata.modifyArray(a).modifyHandle().setData(b"".join(parts))
    prim = GeomTriangles(Geom.UHStatic)
    prim.setIndexType(GeomEnums.NT_uint32)
    index = b"".join(tris)
    array = prim.modifyVertices()
    array.setNumRows(len(index) // 4)
    array.modifyHandle().setData(index)
    geom = Geom(vdata)
    geom.addPrimitive(prim)
    node = GeomNode("miski-model")
    node.addGeom(geom)
    return NodePath(node)


def shared_model(key, build, parent, shader, **kw):
    """Model z wielu części (np. broń: ok. 40 brył, część misia) jako JEDNA bryła (0.0.6.26): karta rysuje ją jednym
    poleceniem, a nie każdą część osobno. Przy pierwszym użyciu klucza build(holder) buduje model z części, a merge_parts
    skleja je w jedną siatkę (kolory części trafiają do kolorów wierzchołków – KOLOR_SHADER je uwzględnia).
    Kolejne kopie tylko dzielą tę siatkę, więc są tanie (ważne przy broni po zabitym misiu i nowych misiach).
    Zwraca nową encję (dziecko parent, z kw: położenie, skala...) – model można przesuwać, obracać i chować tylko w całości."""
    from panda3d.core import NodePath
    proto = _SHARED_MODELS.get(key)
    if proto is None:
        holder = Entity(add_to_scene_entities=False)
        build(holder)
        proto = merge_parts(holder)
        if proto is None:                      # część nie z trójkątów: wolniejsze, ale pewne combine() Ursiny
            holder.combine(include_normals=True)
            proto = NodePath("miski-model")
            holder.model.copyTo(proto)
        destroy_tree(holder)
        _SHARED_MODELS[key] = proto
    entity = Entity(parent=parent, shader=shader, **kw)
    proto.copyTo(entity)
    return entity


# Nazwy, których używa pętla klatki Ursiny 8.3 (Ursina._update). Inna wersja Ursiny = inna pętla:
# wtedy zostawiamy oryginał (gra działa jak dawniej, tylko wolniej).
_URSINA_83_UPDATE_NAMES = frozenset((
    "Task", "__main__", "_audio_manager", "_entities_marked_for_removal", "application", "calculate_dt", "callable",
    "clear", "cont", "continuous_input", "dt", "dt_unscaled", "enabled", "entities", "getDt", "globalClock",
    "has_disabled_ancestor", "hasattr", "ignore", "ignore_paused", "items", "mouse", "paused", "scene", "scripts",
    "sequences", "set_shader_input", "shader", "time", "time_scale", "update"))
FULL_RECHECK = 1.0          # co tyle sekund pętla sprawdza od nowa wszystkie encje (gdyby któraś dostała update później)


def _needs_frame(e):
    """Czy Ursina musi co klatkę coś zrobić z tą encją (update, skrypty, zmienne shadera)?"""
    if callable(getattr(e, "update", None)) or getattr(e, "scripts", None):
        return True
    sh = getattr(e, "shader", None)
    return bool(sh is not None and getattr(sh, "continuous_input", None))


def install_fast_update(app):
    """Szybsza pętla klatki Ursiny (to samo co Ursina._update w wersji 8.3, ale bez przeglądania wszystkich encji).

    Ursina w każdej klatce przechodzi po WSZYSTKICH encjach (ok. 2800: kawałki ścian, misie z łapami, bronie,
    kulki) i dla każdej sprawdza wszystkich jej rodziców – a coś do zrobienia ma tylko kilkanaście z nich
    (gra, menu, napisy). Tu pamiętamy tylko te kilkanaście. Zwraca True, gdy pętla została podmieniona."""
    orig = getattr(type(app), "_update", None)
    task = getattr(app, "_update_task", None)
    code = getattr(orig, "__code__", None)
    if code is None or task is None or set(code.co_names) != _URSINA_83_UPDATE_NAMES:
        return False
    g = orig.__globals__
    try:
        utime, mouse, application, scene = g["time"], g["mouse"], g["application"], g["scene"]
        audio, main_module = g["_audio_manager"], g["__main__"]
        Task = g["Task"]
        import builtins
        clock = g.get("globalClock") or builtins.globalClock
    except (KeyError, AttributeError):
        return False
    state = {"list": None, "n": 0, "active": [], "recheck": 0.0}

    def rebuild(ents):
        for e in ents:
            if _needs_frame(e):
                yield e

    def fast_update(task=None):
        if application.calculate_dt:
            utime.dt_unscaled = clock.getDt()
            utime.dt = utime.dt_unscaled * application.time_scale
        mouse.update()
        if hasattr(main_module, "update") and main_module.update and not application.paused:
            main_module.update()
        for seq in application.sequences:
            seq.update()
        marked = scene._entities_marked_for_removal
        if marked:
            gone = {id(e) for e in marked}       # Ursina szuka tu każdej encji w liście (powoli) – my po numerze
            scene.entities = [e for e in scene.entities if id(e) not in gone]
            marked.clear()
            if state["list"] is not None:
                state["active"] = [e for e in state["active"] if id(e) not in gone]
                state["list"], state["n"] = scene.entities, len(scene.entities)
        ents = scene.entities
        now = _perf_counter()
        if ents is not state["list"] or len(ents) < state["n"] or now >= state["recheck"]:
            state["active"] = list(rebuild(ents))  # lista podmieniona albo co FULL_RECHECK s – od nowa
            state["recheck"] = now + FULL_RECHECK
        elif len(ents) > state["n"]:
            state["active"].extend(rebuild(ents[state["n"]:]))   # nowe encje są na końcu listy
        state["list"], state["n"] = ents, len(ents)

        for e in list(state["active"]):
            if marked and e in marked:
                continue
            if not e.enabled or e.ignore:
                continue
            if application.paused and e.ignore_paused is False:
                continue
            if e.has_disabled_ancestor():
                continue
            if hasattr(e, "update") and callable(e.update):
                e.update()
            if not e:
                continue
            if hasattr(e, "scripts"):
                for script in e.scripts:
                    if script.enabled and hasattr(script, "update") and callable(script.update):
                        script.update()
            if not e:
                continue
            if e.shader and hasattr(e.shader, "continuous_input"):
                for key, value in e.shader.continuous_input.items():
                    e.set_shader_input(key, value())
        audio.update()
        return Task.cont

    app.taskMgr.remove(task)
    app._update_task = app.taskMgr.add(fast_update, "update")
    return True

KOLOR_SHADER = Shader(name="miski_kolor_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
in vec3 p3d_Normal;
in vec4 p3d_Color;
out vec2 texcoord;
out vec3 world_normal;
out vec4 vertex_color;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    texcoord = p3d_MultiTexCoord0;
    vertex_color = p3d_Color;
    world_normal = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
in vec2 texcoord;
in vec3 world_normal;
in vec4 vertex_color;
out vec4 fragColor;

void main() {
    float shade = clamp(0.82 + 0.28 * world_normal.y, 0.6, 1.0);
    // kolor wierzchołka: zwykle biały; w złączonych modelach (shared_model) to kolor dawnej części
    vec4 c = texture(p3d_Texture0, texcoord) * p3d_ColorScale * vertex_color;
    fragColor = vec4(c.rgb * shade, c.a);
}
""", geometry="")

# Shader misiów (0.5.0.1): światło liczone na wierzchołkach (siatka misia jest gęsta i gładka), więc karta ma mniej
# pracy niż przy KOLOR_SHADER, a miś ma stronę jaśniejszą, cieplejszą i delikatną, puszystą obwódkę.
MIS_SHADER = Shader(name="miski_mis_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform mat4 p3d_ModelMatrix;
uniform vec4 p3d_ColorScale;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
out vec4 fur;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    vec3 n = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
    vec3 eye_n = normalize(mat3(p3d_ModelViewMatrix) * p3d_Normal);
    vec3 to_eye = normalize(-(p3d_ModelViewMatrix * p3d_Vertex).xyz);
    float sun = 0.5 + 0.5 * dot(n, vec3(0.36, 0.85, -0.39));       // miękkie światło, bez czarnych cieni
    float rim = 1.0 - max(dot(eye_n, to_eye), 0.0);
    vec3 light = mix(vec3(0.60, 0.61, 0.68), vec3(1.06, 1.04, 1.0), sun);
    vec3 c = p3d_Color.rgb * p3d_ColorScale.rgb;
    fur = vec4(c * light + (c * 0.35 + 0.05) * rim * rim * rim * (0.4 + 0.6 * sun), p3d_Color.a * p3d_ColorScale.a);
}
""", fragment="""
#version 140
in vec4 fur;
out vec4 fragColor;

void main() {
    fragColor = fur;
}
""", geometry="")

# Shader łąki: tekstura trawy powtarzana texture_scale razy (shader basic_lighting z Ursiny
# nie obsługuje powtarzania). Duże, rozmyte plamy jaśniejszej i ciemniejszej zieleni rozbijają
# widoczny wzór kafelków, a delikatna mgiełka w oddali dodaje głębi.
TRAWA_SHADER = Shader(name="miski_trawa_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelViewMatrix;
uniform vec2 texture_scale;
in vec4 p3d_Vertex;
in vec2 p3d_MultiTexCoord0;
out vec2 uv;
out float view_dist;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    uv = p3d_MultiTexCoord0 * texture_scale;
    view_dist = length((p3d_ModelViewMatrix * p3d_Vertex).xyz);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
in vec2 uv;
in float view_dist;
out vec4 fragColor;

void main() {
    vec3 c = texture(p3d_Texture0, uv).rgb;
    // duże plamy jaśniejszej/ciemniejszej łąki: ta sama tekstura, mocno rozmyta (wysoki poziom mipmapy)
    vec2 uv2 = mat2(0.8, -0.6, 0.6, 0.8) * uv * 0.21 + vec2(0.37, 0.71);
    float patch = texture(p3d_Texture0, uv2, 6.0).g;
    c *= mix(0.8, 1.2, smoothstep(0.6, 0.68, patch)) * p3d_ColorScale.rgb;
    float haze = clamp((view_dist - 18.0) / 60.0, 0.0, 0.35);
    c = mix(c, vec3(0.62, 0.78, 0.6), haze);
    fragColor = vec4(c, 1.0);
}
""", geometry="", default_input={"texture_scale": Vec2(1, 1)})

# Shader starych ścian i betonu (ceglany mur, deski, plaster miodu, beton): współrzędne tekstury liczone ze współrzędnych świata (każda ściana
# dostaje cegły w tej samej skali, niezależnie od wysokości bloku – bez rozciągania),
# cieniowanie jak w basic_lighting oraz zawilgocenie i mech przy samej ziemi.
MUR_SHADER = Shader(name="miski_mur_shader", language=Shader.GLSL, vertex="""
#version 140
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
out vec3 world_pos;
out vec3 world_normal;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    world_pos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    world_normal = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
}
""", fragment="""
#version 140
uniform sampler2D p3d_Texture0;
uniform vec4 p3d_ColorScale;
uniform float tile_size;
uniform float aging;          // 1 = stara ściana (wilgoć i mech przy ziemi), 0 = bez
uniform float moss_at;        // próg mchu (zależy od jasności zieleni w teksturze)
in vec3 world_pos;
in vec3 world_normal;
out vec4 fragColor;

void main() {
    vec3 n = abs(world_normal);
    vec2 uv;
    if (n.y > 0.5) uv = world_pos.xz;                 // wierzch muru
    else if (n.x > n.z) uv = vec2(world_pos.z, world_pos.y);
    else uv = vec2(world_pos.x, world_pos.y);
    uv /= tile_size;
    vec3 c = texture(p3d_Texture0, uv).rgb * p3d_ColorScale.rgb;

    // cieniowanie ścian według kierunku (jak basic_lighting_shader)
    vec3 l = world_normal * 0.5 + 0.5;
    c *= 0.21 * l.r + 0.71 * l.g + 0.07 * l.b + 0.1;

    // stara ściana: ciemniejsza i wilgotna przy ziemi, a tam gdzieniegdzie mech
    float side = n.y > 0.5 ? 0.0 : 1.0;
    float low = aging * side * (1.0 - smoothstep(0.0, 0.9, world_pos.y));
    c *= 1.0 - 0.3 * low;
    float spots = texture(p3d_Texture0, uv * 0.37 + vec2(0.13, 0.57), 5.0).g;
    float moss = low * smoothstep(moss_at - 0.02, moss_at + 0.02, spots);
    c = mix(c, vec3(0.26, 0.36, 0.13) * (0.7 + 0.6 * texture(p3d_Texture0, uv * 3.0).g), moss * 0.75);
    fragColor = vec4(c, 1.0);
}
""", geometry="", default_input={"tile_size": 1.0, "aging": 1.0, "moss_at": 0.29})

BALL_SPEED = 38.0          # jednostki mapy na sekundę
BALL_SIZE = 0.08           # 0.0.5.0: kulki o połowę mniejsze (było 0.16)
RIFLE_BALL_SIZE = 0.06     # 0.0.6.4: kulki karabinu szturmowego (serie – trochę mniejsze)
PELLET_SIZE = RIFLE_BALL_SIZE   # 0.0.6.14: kulki śrutu jak w szturmaku (było 0.045)
SMG_BALL_SIZE = RIFLE_BALL_SIZE # 0.0.6.14: kulki polewaczki jak w szturmaku (było 0.045)
BAZOOKA_BALL_SIZE = 0.22   # wielka kula bazi (0.0.6.14: +10%, było 0.2)
FRAGMENT_SIZE = RIFLE_BALL_SIZE # odłamki kuli bazi (0.0.6.14: jak kulki szturmaka, było 0.07)
PIECES = 9                 # na ile kawałków rozpada się kulka
PIECE_LIFE = 0.75          # sekundy życia kawałka
PIECE_GRAVITY = 14.0
MAX_PIECES = 260           # bezpiecznik na wypadek bardzo gęstej strzelaniny

GOLDEN = 0.618033988749895   # krok odcienia: kolejne kulki mają wyraźnie różne kolory


def vivid_color(state=[random.random()]):
    """Pełny, nasycony kolor kulki (bez szarości, bieli, czerni, pasteli i bardzo ciemnych/jasnych).

    Odcień przesuwa się przy każdym strzale o „złoty” krok, więc dwie kolejne kulki
    nigdy nie mają podobnego koloru. Nasycenie 85–100%, jasność 90–100% (HSV).
    """
    state[0] = (state[0] + GOLDEN + random.uniform(-0.04, 0.04)) % 1.0
    sat, val = random.uniform(0.85, 1.0), random.uniform(0.9, 1.0)
    r, g, b = colorsys.hsv_to_rgb(state[0], sat, val)
    # Czysty niebieski i fiolet są dla oka bardzo ciemne: rozjaśniamy je odrobinę (wciąż pełny kolor).
    while 0.2126 * r + 0.7152 * g + 0.0722 * b < 0.33 and sat > 0.7:
        sat -= 0.03
        r, g, b = colorsys.hsv_to_rgb(state[0], sat, val)
    return (int(r * 255), int(g * 255), int(b * 255))


def _shade(rgb, k):
    """Jaśniejszy (k > 1) albo ciemniejszy (k < 1) odcień koloru."""
    return color.rgb32(*(max(0, min(255, int(c * k))) for c in rgb))


POOL_BALLS = 200            # 0.0.6.28: ile gotowych kulek / kawałków trzymamy w zapasie (reszta jest kasowana)
POOL_PIECES = MAX_PIECES


class _Pool:
    """Zapas gotowych encji (0.0.6.28). Zamiast tworzyć encję dla każdej kulki i kawałka i kasować ją po chwili
    (polewaczka: 30 kulek/s na misia, każda rozpada się na kawałki), bierzemy schowaną encję z zapasu, a po użyciu
    chowamy ją z powrotem (stash – Panda w ogóle jej wtedy nie przegląda). Tak samo działają pszczółki."""

    def __init__(self, make, limit):
        self.make = make            # make() -> nowa encja (schowana)
        self.limit = limit
        self.free = []

    def take(self):
        if self.free:
            e = self.free.pop()
            e.unstash()
            return e
        return self.make()

    def give(self, e):
        if len(self.free) < self.limit:
            e.stash()
            self.free.append(e)
        else:
            destroy_tree(e)

    def destroy(self):
        for e in self.free:
            destroy_tree(e)
        self.free.clear()


def _make_ball():
    e = Entity(model="sphere", shader=KOLOR_SHADER, add_to_scene_entities=False)
    # jasny "połysk", żeby kulka wyglądała na okrągłą także bez cieniowania
    e.shine = Entity(parent=e, model="sphere", scale=0.45, position=(-0.2, 0.22, -0.2), shader=KOLOR_SHADER,
                     add_to_scene_entities=False)
    return e


def _make_piece(shape):
    return lambda: Entity(model=shape, shader=KOLOR_SHADER, add_to_scene_entities=False)


class _Ball:
    __slots__ = ("entity", "start", "direction", "length", "travelled", "rgb", "burst", "tag", "size", "pieces", "speed")

    def __init__(self, entity, start, end, rgb, burst, tag=None, size=BALL_SIZE, pieces=PIECES, speed=BALL_SPEED):
        self.size, self.pieces, self.speed = size, pieces, speed
        self.tag = tag
        self.start = start
        delta = end - start
        self.length = delta.length()
        self.direction = delta / self.length if self.length > 1e-6 else Vec3(0, 0, 1)
        self.travelled = 0.0
        self.rgb = rgb
        self.burst = burst
        self.entity = entity
        entity.color = color.rgb32(*rgb)
        entity.shine.color = _shade(rgb, 1.3)
        entity.setScale(size)
        entity.setPos(start)


class _Piece:
    __slots__ = ("entity", "velocity", "age", "spin", "size", "pool")

    def __init__(self, pool, position, velocity, rgb, size):
        self.pool = pool
        self.entity = e = pool.take()
        e.color = _shade(rgb, random.uniform(0.85, 1.12))
        e.setScale(size)
        e.setPos(position)
        e.setHpr(random.uniform(0, 360), random.uniform(0, 360), 0)
        self.velocity = velocity
        self.age = 0.0
        self.spin = Vec3(random.uniform(-720, 720), random.uniform(-720, 720), random.uniform(-720, 720))
        self.size = size


class ShotEffects:
    """Kulki i kawałki. Wywołuj update(dt) w każdej klatce."""

    def __init__(self, floor_height=None, on_burst=None):
        self.balls = []
        self.pieces = []
        # on_burst(pozycja, tag) – wołane, gdy kulka doleci i się rozpada (np. dźwięk „plask”)
        self.on_burst = on_burst
        # floor_height(x_mapy, y_mapy, wysokość) -> podłoga pod tym punktem; kawałki odbijają się od niej
        self.floor_height = floor_height
        # 0.0.6.28: zapasy encji (kawałki: dwa sześciany na jedną kulkę, jak dawniej random.choice)
        self.ball_pool = _Pool(_make_ball, POOL_BALLS)
        self.piece_pools = [_Pool(_make_piece("cube"), POOL_PIECES), _Pool(_make_piece("sphere"), POOL_PIECES // 2)]

    def _piece_pool(self):
        return self.piece_pools[1] if random.random() < 1 / 3 else self.piece_pools[0]

    def shoot(self, start, end, burst=True, rgb=None, tag=None, size=BALL_SIZE, pieces=PIECES, speed=BALL_SPEED):
        """Nowa kulka od start do end (Vec3 w świecie Ursiny). burst – czy na końcu się rozpada,
        tag – dowolna informacja przekazywana do on_burst; size – średnica kulki, pieces – na ile kawałków się rozpada,
        speed – prędkość (kula bazi leci wolno). Zwraca kulkę (do remove)."""
        ball = _Ball(self.ball_pool.take(), Vec3(start), Vec3(end), rgb or vivid_color(), burst, tag, size, pieces, speed)
        self.balls.append(ball)
        return ball

    def remove(self, ball):
        """Kulka znika w locie (np. kula bazi pękła na misiu wcześniej, niż doleciała do ściany).
        Zwraca jej obecną pozycję albo None, gdy już jej nie ma."""
        if ball not in self.balls:
            return None
        pos = Vec3(ball.entity.getPos())
        self.ball_pool.give(ball.entity)
        self.balls.remove(ball)
        return pos

    def blast(self, position, rgb, count=44, size=BAZOOKA_BALL_SIZE):
        """Wybuch kuli bazi: dużo kolorowych kawałków na wszystkie strony (głównie w górę)."""
        room = MAX_PIECES - len(self.pieces)
        for _ in range(min(count, room)):
            direction = Vec3(random.uniform(-1, 1), random.uniform(-0.2, 1.3), random.uniform(-1, 1))
            velocity = direction * random.uniform(2.5, 6.0)
            k = random.uniform(0.75, 1.25)
            piece_rgb = tuple(max(0, min(255, int(c * k))) for c in rgb)   # 0.0.6.14: kawałki w kolorze kuli bazi
            self.pieces.append(_Piece(self._piece_pool(), Vec3(position), velocity, piece_rgb,
                                      size * random.uniform(0.35, 0.7)))

    def explode(self, position, rgb, back, count=PIECES, ball_size=BALL_SIZE):
        """Rozpad kulki: kawałki lecą głównie w stronę, z której przyleciała (odbicie)."""
        room = MAX_PIECES - len(self.pieces)
        for _ in range(min(count, room)):
            spread = Vec3(random.uniform(-1, 1), random.uniform(-0.3, 1.2), random.uniform(-1, 1))
            velocity = (back * random.uniform(1.0, 3.0) + spread * random.uniform(1.5, 3.5))
            size = ball_size * random.uniform(0.35, 0.6)
            self.pieces.append(_Piece(self._piece_pool(), position + back * 0.05, velocity, rgb, size))

    def update(self, dt):
        if self.balls:
            alive = []
            for ball in self.balls:
                ball.travelled += ball.speed * dt
                if ball.travelled >= ball.length:
                    end = ball.start + ball.direction * ball.length
                    if ball.burst:
                        self.explode(end, ball.rgb, -ball.direction, ball.pieces, ball.size)
                        if self.on_burst:
                            self.on_burst(end, ball.tag)
                    self.ball_pool.give(ball.entity)
                else:
                    ball.entity.setPos(ball.start + ball.direction * ball.travelled)
                    alive.append(ball)
            self.balls[:] = alive           # ta sama lista (remove() i clear() działają na niej)
        if self.pieces:
            alive = []
            floor_height = self.floor_height
            for piece in self.pieces:
                piece.age += dt
                e = piece.entity
                if piece.age >= PIECE_LIFE:
                    piece.pool.give(e)
                    continue
                alive.append(piece)
                piece.velocity.y -= PIECE_GRAVITY * dt
                pos = e.getPos() + piece.velocity * dt
                if floor_height is not None:
                    floor = floor_height(pos.x, pos.z, pos.y) + piece.size * 0.5
                    if pos.y < floor and piece.velocity.y < 0:
                        pos.y = floor
                        piece.velocity = Vec3(piece.velocity.x * 0.6, -piece.velocity.y * 0.35, piece.velocity.z * 0.6)
                e.setPos(pos)
                e.setHpr(e.getHpr() + piece.spin * dt)
                left = 1.0 - piece.age / PIECE_LIFE
                e.setScale(piece.size * (0.3 + 0.7 * math.sqrt(left)))
            self.pieces[:] = alive

    def clear(self):
        for ball in self.balls:
            self.ball_pool.give(ball.entity)
        for piece in self.pieces:
            piece.pool.give(piece.entity)
        self.balls.clear()
        self.pieces.clear()


class Sounds:
    """Dźwięki gry (pliki .wav z folderu "dzwieki"). Brak karty dźwiękowej albo plików nie psuje gry.

    Każdy dźwięk ma kilka kopii, żeby szybkie strzały mogły się na siebie nakładać.
    Dźwięki innych misiów są cichsze, im dalej od kamery.
    """
    COPIES = 6
    HEAR_RANGE = 28.0        # dalej niż tyle kratek dźwięk jest już bardzo cichy

    def __init__(self, loader, folder, names=("strzal", "plask", "trafienie", "krok1", "krok2", "krok3", "krok4", "krok5")):
        from panda3d.core import Filename
        self.sounds = {}
        self.turn = {}
        for name in names:
            path = os.path.join(folder, name + ".wav")
            if not os.path.isfile(path):
                print("Brak dźwięku:", path)
                continue
            copies = []
            for _ in range(self.COPIES):
                try:
                    snd = loader.loadSfx(Filename.fromOsSpecific(path))
                except Exception as exc:  # brak audio w systemie – gramy bez dźwięku
                    print("Nie da się wczytać dźwięku", path, exc)
                    break
                if snd is not None:
                    copies.append(snd)
            if copies:
                self.sounds[name] = copies
                self.turn[name] = 0
        self.volume = 1.0

    def play(self, name, volume=1.0, where=None, listener=None, hear_range=None, quietest=0.12):
        """hear_range – zasięg tego dźwięku (dom. HEAR_RANGE); quietest – ile zostaje daleko (0 = cisza)."""
        copies = self.sounds.get(name)
        if not copies:
            return
        if where is not None and listener is not None:
            dist = (Vec3(where) - Vec3(listener)).length()
            volume *= max(quietest, 1.0 - dist / (hear_range or self.HEAR_RANGE)) ** 1.5
            if volume <= 0.005:
                return
        i = self.turn[name]
        self.turn[name] = (i + 1) % len(copies)
        snd = copies[i]
        snd.stop()
        snd.setVolume(max(0.0, min(1.0, volume * self.volume)))
        snd.setPlayRate(random.uniform(0.94, 1.06))   # lekka zmiana wysokości – mniej monotonnie
        snd.play()


# --- Pszczółki przy ścianach z plastrami miodu -------------------------------------------
BEE_MAX = 10               # najwięcej pszczółek naraz przy plastrach i tyle samo przy ulach (na całej mapie)...
BEE_ALL = 14               # ...ale razem nie więcej niż tyle (0.5.0.3)
BEE_RANGE = 24.0           # pszczółki pojawiają się tylko w pobliżu gracza
BEE_SPEED = 1.6            # jednostki mapy na sekundę


_bee_model = None


def _bee_body():
    """Tułów pszczółki (przód od strony +z): pasiasty odwłok, futrzany kark, główka i czułki; wspólny dla wszystkich."""
    global _bee_model
    if _bee_model is None:
        from panda3d.core import NodePath
        from beczulka import Siatka, wezel
        s, sides = Siatka(), 8
        gold, black, fur = (255, 190, 26), (38, 26, 14), (214, 142, 40)
        # (z, promień, kolor) od żądła do główki; dwa pierścienie w tym samym miejscu dają ostrą granicę kolorów
        rings = [(-0.095, 0.004, black), (-0.075, 0.024, black), (-0.075, 0.024, gold), (-0.05, 0.038, gold), (-0.05, 0.038, black),
                 (-0.03, 0.043, black), (-0.03, 0.043, gold), (-0.01, 0.043, gold), (-0.01, 0.043, black), (0.008, 0.038, black),
                 (0.008, 0.034, fur), (0.03, 0.038, fur), (0.052, 0.026, fur), (0.052, 0.024, black), (0.068, 0.033, black),
                 (0.088, 0.026, black), (0.099, 0.003, black)]
        rows = []
        for i, (z, r, rgb) in enumerate(rings):
            z0, r0, _ = rings[max(0, i - 2)]
            z1, r1, _ = rings[min(len(rings) - 1, i + 2)]
            size = math.hypot(z1 - z0, r1 - r0)
            nr, nz = (z1 - z0) / size, (r0 - r1) / size
            rows.append([s.v((math.cos(a) * r, math.sin(a) * r, z), (math.cos(a) * nr, math.sin(a) * nr, nz), rgb)
                         for a in (-math.tau * k / sides for k in range(sides + 1))])
        s.grid(rows)
        for side in (-1, 1):                                # czułki: cienkie trójkąty widoczne z obu stron
            a, b, c = (s.v(p, (0, 1, 0), black) for p in ((0.008 * side, 0.024, 0.08), (0.018 * side, 0.02, 0.08), (0.034 * side, 0.062, 0.115)))
            s.tri += (a, b, c, a, c, b)
        _bee_model = NodePath(wezel(s))
    return _bee_model


class _Bee:
    __slots__ = ("entity", "wings", "home", "pos", "target", "age", "life", "retarget", "phase")


class Bees:
    """Małe pszczółki, które od czasu do czasu wylatują z plastra miodu, krążą chwilę przed nim
    i wracają. Tylko grafika (nie wpływają na grę). Wywołuj update(dt, pozycja_gracza) w każdej klatce.

    homes – lista (x, y, nx, ny, z, sufit): środek ściany z plastrem miodu, kierunek na zewnątrz
    (współrzędne mapy), wysokość podłogi przed plastrem i najwyższa wysokość lotu (strop piętra albo niebo).
    hives – ule na mapie (0.5.0.3): lista list (x, y, nx, ny, z, sufit, wysokość otworu), po jednej na ul. Pszczółki wylatują
    z otworów i wracają do nich, częściej niż z plastrów; off – numer ula, którego teraz nie ma (wybuchł), albo -1.
    is_open(x, y, z) – czy w tym punkcie jest wolne miejsce (nie ściana, nie strop).
    floor_height(x, y, z) – podłoga pod punktem; top – najwyższa wysokość lotu w ogóle.
    """

    def __init__(self, homes, is_open, floor_height, top, hives=()):
        self.homes = [dict(x=h[0], y=h[1], nx=h[2], ny=h[3], z=h[4], top=min(h[5], top),
                           hole=None, hive=-1, next=random.uniform(1.0, 12.0)) for h in homes]
        self.homes += [dict(x=h[0], y=h[1], nx=h[2], ny=h[3], z=h[4], top=min(h[5], top), hole=h[4] + h[6], hive=i,
                            next=random.uniform(0.5, 5.0)) for i, holes in enumerate(hives) for h in holes]
        self.off = -1
        self.is_open = is_open
        self.floor_height = floor_height
        self.top = top
        self.active = []
        self.pool = []

    def _make(self):
        bee = _Bee()
        # 0.5.0.3: tułów, paski i główka to jedna mała siatka (wcześniej 4 kule Ursiny, prawie 4 tysiące trójkątów na pszczółkę)
        root = Entity(shader=MIS_SHADER, scale=1.7)         # trochę większe niż prawdziwe – żeby było je widać
        _bee_body().copyTo(root)
        bee.wings = []
        for side in (-1, 1):
            pivot = Entity(parent=root, y=0.035, x=0.015 * side)
            Entity(parent=pivot, model="quad", color=color.rgba32(235, 245, 255, 170), scale=(0.1, 0.06),
                   x=0.05 * side, rotation_x=90, double_sided=True, shader=KOLOR_SHADER)
            bee.wings.append((pivot, side))
        bee.entity = root
        return bee

    def _pick_target(self, bee):
        h = bee.home
        tx, ty = -h["ny"], h["nx"]                                   # wzdłuż ściany
        for _ in range(6):
            out, side = random.uniform(0.3, 1.6), random.uniform(-1.0, 1.0)
            x, y = h["x"] + h["nx"] * out + tx * side, h["y"] + h["ny"] * out + ty * side
            if self.is_open(x, y, h["z"] + 1.0):
                break
        else:
            x, y = h["x"] + h["nx"] * 0.4, h["y"] + h["ny"] * 0.4
        floor = self.floor_height(x, y, h["z"] + 0.5)
        z = min(h["top"] - 0.3, floor + random.uniform(0.5, 2.4))
        bee.target = Vec3(x, z, y)
        bee.retarget = random.uniform(0.6, 1.4)

    def _spawn(self, home):
        bee = self.pool.pop() if self.pool else self._make()
        bee.home = home
        floor = self.floor_height(home["x"] + home["nx"] * 0.3, home["y"] + home["ny"] * 0.3, home["z"] + 0.5)
        height = home["hole"] or min(home["top"] - 0.3, floor + random.uniform(0.6, 2.2))
        bee.pos = Vec3(home["x"], height, home["y"])
        bee.age, bee.life, bee.phase = 0.0, random.uniform(5.0, 10.0), random.uniform(0, 6.3)
        bee.entity.position = bee.pos
        bee.entity.enabled = True
        self._pick_target(bee)
        self.active.append(bee)

    def destroy(self):
        """Usuwa wszystkie pszczółki (np. gdy serwer zmienia mapę)."""
        for bee in self.active + self.pool:
            destroy_tree(bee.entity)
        self.active, self.pool, self.homes = [], [], []

    def update(self, dt, listener):
        lx, lz = listener.x, listener.z
        for home in self.homes:
            home["next"] -= dt
            if home["next"] <= 0:
                home["next"] = random.uniform(4.0, 14.0) if home["hive"] < 0 else random.uniform(4.0, 9.0)   # „od czasu do czasu”
                if home["hive"] >= 0 and home["hive"] == self.off:
                    continue
                same = sum((b.home["hive"] < 0) == (home["hive"] < 0) for b in self.active)
                if same < BEE_MAX and len(self.active) < BEE_ALL and (home["x"] - lx) ** 2 + (home["y"] - lz) ** 2 < BEE_RANGE ** 2:
                    self._spawn(home)
        for bee in list(self.active):
            bee.age += dt
            bee.retarget -= dt
            if bee.age > bee.life:                                   # wraca do plastra albo do otworu w ulu
                h = bee.home
                bee.target = Vec3(h["x"], h["hole"] or bee.target.y, h["y"])
                if (bee.pos - bee.target).length() < 0.15:
                    bee.entity.enabled = False
                    self.active.remove(bee)
                    self.pool.append(bee)
                    continue
            elif bee.retarget <= 0 or (bee.pos - bee.target).length() < 0.1:
                self._pick_target(bee)
            step = bee.target - bee.pos
            dist = step.length()
            if dist > 1e-4:
                bee.pos += step / dist * min(dist, BEE_SPEED * dt)
            bee.phase += dt * 9.0
            wobble = Vec3(0, math.sin(bee.phase) * 0.04, 0)          # lekkie bujanie w locie
            bee.entity.position = bee.pos + wobble
            if dist > 0.05:
                bee.entity.look_at(bee.target)
            flap = math.sin(bee.age * 160.0) * 55.0                  # szybkie machanie skrzydełkami
            for pivot, side in bee.wings:
                pivot.rotation_z = flap * side
