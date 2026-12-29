"""What stands in the refuge inside the mall of Hayuelos, for build_ayuelos.py. Its rooms and
its own furniture are in art/src/refugio.py; the rest is what the houses have.

    build()                 everything, with its doors and the lights that are baked
    height(xs, zs, below)   its floor, over the ground of the zone
    WALLS                   what is solid around it, for the walk grid
    PLACES, MARKS           spots one has to be able to reach, and marks of the level
"""
import math
import random

import bpy
import numpy as np

import ayuelos
import casas_abiertas as home
import kit
import refugio as here
from kit import GLOW, Part
from refugio import A, B, CHECK, COURT, EAST, END, FOOT, FRONT, HIDE, HIGH, LOW, RAMP, WEST
from zone import again, centred, door, stand

LAMPS = [(124.0, 62.0), (124.0, 40.0), (124.0, 24.0)]          # those that flicker, over the hall
WALLS = [
    (5, 69.7, 110.8, 99), (69.3, -33, 110.8, 76.5), (69.3, -33, 144.8, END - .1), (EAST + .1, -33, 144.8, 27), (EAST + .1, 26, 137.7, 99), (137, 64, 145, 71.4),
    (61.5, 98, CHECK[0] - .1, FRONT), (CHECK[0] - 1, CHECK[3] + .08, 122.5, FRONT), (125.5, CHECK[3] + .08, 137.5, FRONT), (CHECK[2] + .1, 98, 137.5, FRONT), (110, FOOT + .1, CHECK[0] - .1, 99.5), (CHECK[0] - 1, FOOT + .1, RAMP[0] - .1, CHECK[1] - .1), (RAMP[2] + .1, FOOT + .1, 138, CHECK[1] - .1), (CHECK[2] + .1, CHECK[1] - 1, 138, 99.5),
]
PLACES = {
    "inspection": (124, 95.5), "cell": (128.8, 91.6), "ramp": (124, 83), "hall south": (124, 74), "guard": (116, 73), "stock": (130.4, 73), "closet": (135.2, 70.2), "beds west": (116.6, 63), "beds east": (131.4, 63),
    "school": (116.4, 53.5), "water": (131.6, 53.5), "court": (124, 40), "court west": (115.2, 40), "kitchen": (133, 40), "infirmary": (116, 24), "radio": (133.4, 24), "barricade": (124, 20.6),
}
MARKS = dict(
    inspeccion=(124, LOW, 96.6, 0), escondite=(135.4, HIGH, 70.8, math.pi / 2), radio=(135.2, HIGH, 24.0, -math.pi / 2), enfermeria=(113.4, HIGH, 28.3, math.pi),
    raciones=(112.6, HIGH, 41.6, math.pi / 2), reglas=(118.6, LOW, 95.6, math.pi / 2), cuarentena=(129.0, LOW, 90.6, 0), aportes=(112.6, HIGH, 36.6, math.pi / 2),
)


def height(xs, zs, below):
    """The floor of the refuge where there is one, and `below` everywhere else."""
    ramp = np.interp(-zs, (-RAMP[3], -RAMP[1]), (LOW, HIGH))
    inside = lambda x0, z0, x1, z1: (xs > x0) & (xs < x1) & (zs >= z0) & (zs <= z1)      # a row of cells may lie on an edge
    out = np.where(inside(WEST, END, EAST, FOOT), HIGH, below)
    out = np.where(inside(RAMP[0], RAMP[1], RAMP[2], RAMP[3]), ramp, out)
    return np.where(inside(CHECK[0], CHECK[1], CHECK[2], FRONT + .02), LOW, out)


BRIGHT = 2.4                                 # the game shows these rooms darker than Blender does


def light(x, z, y, power):
    """A lantern as the bake sees it."""
    data = bpy.data.lights.new("lantern", "POINT")
    data.energy, data.shadow_soft_size = power * BRIGHT, .12
    one = bpy.data.objects.new("lantern", data)
    bpy.context.scene.collection.objects.link(one)
    one.location = (x, -z, y)


class Shop:
    """Puts pieces down: the first time a piece is made, later it is the same one again."""

    def __init__(self):
        self.made, self.count = {}, {}

    def put(self, name, make, x, z, turn=0, y=HIGH, solid=True):
        n = self.count[name] = self.count.get(name, -1) + 1
        label = f"{'solid' if solid else 'marks'}_in_{name}_{n}"
        if name in self.made:
            return again(self.made[name], label, x, z, turn, y)
        part = make()
        self.made[name] = stand(part[0] if isinstance(part, tuple) else part, label, x, z, turn, y)
        return self.made[name]

    def lay(self, name, make, x, z, turn=0, y=HIGH):
        """What is on a table or a wall, or too low to stumble over."""
        return self.put(name, make, x, z, turn, y, False)


class Names(list):
    """The palette by name. The street has given away the places of a few colours that the
    furniture of the houses asks for: it gets the nearest there is."""
    NEAR = {"hair": "felt", "hair_lt": "wool_dk", "wool_lt": "canvas", "skin": "cover", "skin_dk": "cover_dk", "skin_lt": "canvas", "flesh": "wool_red", "flesh_dk": "zocalo_red", "bone": "canvas", "felt_lt": "wool_dk",
            "knit_dk": "zocalo_green", "skirt_dk": "seat_dk", "eye": "yellow_lt", "gum": "zocalo_red", "bruise": "seat_dk", "aguamarina": "glass_lt", "rosado": "flower_pink", "lila": "flower_pink"}

    def index(self, name, *where):
        return super().index(name if name in self else self.NEAR.get(name, name), *where)


def borrowed(make):
    """Runs make() with the palette by its nearest names."""
    kit.NAMES, whole = Names(kit.NAMES), kit.NAMES
    try:
        make()
    finally:
        kit.NAMES = whole


def build():
    borrowed(everything)


def everything():
    centred(stand(here.way_in(), "mall_in_way", 0, 0))
    rooms, _ = here.shops()
    centred(stand(rooms, "mall_in_shops", 0, 0))
    centred(stand(here.hall(), "mall_in_hall", 0, 0))
    centred(stand(here.closet(), "mall_in_closet", 0, 0))
    doors()
    s, rng = Shop(), random.Random(12)
    table = lambda s, x, z, turn=0, y=HIGH, long=2.4: s.put(f"table_{long}", lambda: here.long_table(long), x, z, turn, y)
    lantern_ = lambda: (lambda p: (here.lantern(p, 0, 0, 0), p)[1])(Part())

    def lamp(x, z, y, power=34):
        s.lay("lantern", lantern_, x, z, 0, y)
        light(x, z, y + .22, power)

    inspection(s, table, lamp)
    store(s, table, lamp)
    guard(s, table, lamp)
    beds(s, lamp, rng)
    school(s, table, lamp)
    water(s, lamp)
    court(s, table, lamp, rng)
    infirmary(s, lamp)
    radio(s, table, lamp)
    hall(s, lamp, rng)


def doors():
    jambs = Part()
    for x in (122.62, 125.38):
        jambs.box((.16, .16, 2.42), (x, -(FRONT - .10), LOW + 1.21), "iron")
    centred(stand(jambs, "mall_refuge_jambs", 0, 0))
    for side, x, by in ((1, 122.72, 88), (-1, 125.28, -88)):
        door(stand(here.steel_leaf(side), f"door_refugio_{'l' if side > 0 else 'r'}", x, FRONT - .05, 0, LOW + .01), by)
    door(stand(here.mesh_leaf(), "door_cuarentena", here.CELL[0] - .05, 91.1, -90, LOW), -88)
    door(stand(here.plain_leaf(1.06, 2.08, "green_wood", "green_wood_dk", "BODEGA"), "door_bodega", B, 72.47, -90, HIGH), 88)
    door(stand(here.plain_leaf(.88), "door_escondite", HIDE[0] - .04, 69.52, -90, HIGH), -88)


def inspection(s, table, lamp):
    y = LOW
    table(s, 121.2, 93.4, 90, y)
    s.put("chair", home.chair, 120.3, 93.5, 90, y)
    s.lay("notebook", home.notebook, 121.2, 93.6, 80, y + .755)
    s.lay("gloves", lambda: box((.24, .13, .09), "plate"), 121.25, 92.7, 20, y + .755)
    s.lay("gloves", None, 121.1, 94.35, -30, y + .755)
    lamp(121.1, 92.4, y + .755)
    for n, (x, z, turn) in enumerate(((118.2, 92.3, 0), (118.9, 92.35, 4), (118.5, 91.7, 30))):          # what people had to leave here
        s.put("crate", lambda: home.empty_crate("wall_blue"), x, z, turn, y)
    s.put("suitcase", lambda: ayuelos.suitcase("blue_wood"), 117.7, 91.6, 100, y)
    s.put("suitcase", None, 119.5, 91.5, 70, y)
    s.put("sink", home.laundry_sink, 118.7, 89.14, 0, y)
    s.lay("soap_note", lambda: here.sheet_note(("LAVESE", "LAS MANOS")), 119.85, 89.12, 0, y + 1.55)
    # The booth: two blankets on a line, a stool, a scale of a chemist's.
    s.put("curtain_2.3", lambda: here.curtain(2.3, 1.95, "wall_blue", "wall_blue_dk", 1), 119.9, 98.1, 90, y)
    s.put("curtain_1.6", lambda: here.curtain(1.6, 1.95, "canvas", "cover", 2), 117.95, 96.75, 0, y)
    s.put("stool", home.stool, 118.1, 98.4, 20, y)
    s.put("bench", ayuelos.bench, 130.35, 96.4, -90, y)
    s.put("suitcase", None, 130.4, 98.4, 200, y)
    lamp(130.5, 94.0, y + .02, 26)
    # The cell. A child has been in it, for the three days.
    s.put("mattress_a", here.sleeping, 130.45, 89.2, 0, y)
    s.put("bucket", home.bucket, 128.1, 89.6, 0, y)
    s.lay("drawing_a", lambda: home.drawing(0), 129.5, 89.13, 0, y + 1.05).rotation_euler.x = math.pi / 2
    s.lay("child_note", lambda: here.sheet_note(("SOLO TIENE GRIPA", "POR FAVOR"), .56, .30, "canvas", "blue_wood"), 129.0, 89.12, 0, y + 1.35)
    light(124, 98, 1.9, 30)


def store(s, table, lamp):
    shelf = lambda x, z, turn: s.put(f"rations_{(int(x * 3) + int(z)) % 2}", lambda: here.rationing(int(x)), x, z, turn)
    for x in (131.2, 133.3, 135.4):
        shelf(x, 77.86, 180)
    for z in (73.6, 75.7):
        shelf(EAST - .04, z, -90)
    shelf(132.4, 69.5, 90)
    shelf(132.4, 69.5, -90)
    for x, z, turn in ((129.6, 68.6, 10), (130.1, 68.5, 50), (129.55, 69.1, 100), (130.05, 69.05, 160), (129.8, 68.8, 30)):
        s.put("sack", lambda: home.sack("canvas", "cover"), x, z, turn, HIGH if turn != 30 else HIGH + .42)
    table(s, 130.0, 75.5, 90)
    s.put("chair", None, 130.95, 75.5, -90)
    s.lay("notebook", None, 130.05, 75.2, 100, HIGH + .755)
    s.lay("store_note", lambda: here.sheet_note(("NADA SALE", "SIN FIRMA"), .5, .32, "card"), B + .13, 75.4, 90, HIGH + 1.6)
    lamp(130.0, 76.3, HIGH + .755)
    lamp(135.0, 72.6, HIGH + .02, 20)
    # The closet: brooms and buckets before, and behind them room for somebody.
    s.put("mattress_b", lambda: here.sleeping("wool_red", "zocalo_red", "canvas"), 136.6, 68.25, 0)
    s.put("bucket", None, 134.75, 71.5, 40)
    s.put("bucket", None, 135.1, 71.6, 90)
    s.lay("broom", home.broom, 134.62, 71.1, 90)
    s.put("crate", None, 135.6, 68.6, 0)
    s.lay("candle", home.candle, 135.55, 68.62, 0, HIGH + .30)
    s.lay("closet_note", lambda: here.sheet_note(("DE NOCHE", "NI UN RUIDO"), .36, .24), 137.08, 70.6, -90, HIGH + 1.35)
    light(135.6, 69.2, HIGH + .8, 9)


def guard(s, table, lamp):
    table(s, 114.6, 72.2, 0)
    for x, z, turn in ((114.0, 71.4, 180), (115.4, 73.1, 10), (113.0, 72.3, 90)):
        s.put("chair", None, x, z, turn)
    lamp(114.2, 72.1, HIGH + .755, 40)
    s.lay("cup", home.cup, 114.9, 72.4, 0, HIGH + .755)
    s.lay("cup", None, 115.3, 72.0, 70, HIGH + .755)
    s.lay("notebook", None, 114.65, 72.35, 10, HIGH + .755)
    s.lay("shifts", lambda: here.chalkboard(("TURNOS DE NOCHE", "PUERTA   DOS", "PASILLO   UNO", "TECHO   UNO"), 2.0, 1.3), 114.4, 68.14, 0, HIGH + 1.85)
    s.put("wardrobe", lambda: home.wardrobe(colors=("steel_dk", "steel", "iron_lt"), glass=False), 112.2, 68.12, 0)
    s.put("wardrobe", None, 117.6, 68.12, 0)
    s.put("pallet", home.pallet_bed, 111.12, 76.8, 90)
    s.put("pallet", None, 111.12, 75.2, 90)
    s.put("drum_iron", ayuelos.drum, 117.9, 76.9, 0)
    s.lay("broom", None, 111.3, 73.6, 90)
    s.lay("guard_note", lambda: here.sheet_note(("SI ALGUIEN TOSE", "AVISE"), .52, .30, "card"), 111.13, 71.6, 90, HIGH + 1.55)


def beds(s, lamp, rng):
    """Two shops where people sleep. Between the mattresses hang blankets."""
    covers = [("wall_blue", "wall_blue_dk"), ("wool_red", "zocalo_red"), ("cart_green", "zocalo_green"), ("yellow", "yellow_dk"), ("flower_pink", "wool_red")]
    for side, wall, turn, way in (("w", WEST + .12, 90, 1), ("e", EAST - .12, -90, -1)):
        for k, z in enumerate((59.0, 60.9, 62.8, 64.7, 66.6)):
            c = covers[(k + (side == "e") * 2) % 5]
            s.put(f"mattress_{c[0]}", lambda: here.sleeping(*c), wall, z + .05, turn)
            if k < 4:
                d = covers[(k * 2 + 1 + (side == "e")) % 5]
                s.put(f"curtain_{d[0]}", lambda: here.curtain(2.0, 1.75, d[0], d[1], k), wall + way * 1.15, z + 1.0, 0)
        for k, z in enumerate((59.9, 63.8, 65.6)):
            s.put("crate", None, wall + way * 2.55, z - .35, 90 * k)
        for x, z, t in ((3.4, 58.7, 20), (3.9, 58.6, 160), (3.3, 67.5, 80), (4.0, 67.5, 10)):
            s.put("suitcase", None, wall + way * x, z, t)
        lamp(wall + way * 2.55, 63.45, HIGH + .30, 30)
        for k, z in enumerate((59.15, 66.85)):                    # and on the other side of the way, heads to the front
            c = covers[(k * 2 + (side == "w")) % 5]
            s.put(f"mattress_{c[0]}", None, wall + way * 7.72, z, -turn)
            s.put("crate", None, wall + way * 6.6, z + (.9 if k == 0 else -.9), 90)
        s.lay(f"rug_{side}", lambda: rug(2.6, 1.7, *(("zocalo_red", "canvas") if side == "w" else ("blue_wood", "yellow_lt"))), wall + way * 4.6, 62.9, 90, HIGH + .008)
    s.lay("candle", None, 113.75, 59.55, 0, HIGH + .30)
    s.lay("candle", None, 134.5, 59.6, 0, HIGH + .30)
    s.lay("candle", None, 134.6, 65.2, 0, HIGH + .30)
    s.put("backed", lambda: home.chair("plank_lt", "wood_lt"), 116.0, 66.9, 160)
    s.lay("football", home.football, 116.8, 60.4)
    s.lay("doll", home.rag_doll, 112.7, 61.3, 60, HIGH + .22)
    s.lay("beds_w", lambda: here.sheet_note(("FAMILIAS", "CON NIÑOS"), .60, .36, "card"), 115.6, 58.13, 0, HIGH + 1.7)
    s.lay("beds_e", lambda: here.sheet_note(("SILENCIO", "DESPUES DE LAS 8"), .62, .36, "card"), 132.5, 58.13, 0, HIGH + 1.7)
    s.lay("lost", lambda: here.sheet_note(("BUSCO A MI ESPOSA", "BUS DE LAS 6"), .50, .28, "paper", "blue_wood"), 114.2, 58.13, 0, HIGH + 1.45)
    s.lay("lost_b", lambda: here.sheet_note(("SI VIENEN", "ESPERENME AQUI"), .44, .28, "canvas", "ink"), 134.0, 58.13, 0, HIGH + 1.4)
    hammock = home.hammock((133.2, -67.7, HIGH + 1.75), (136.9, -67.0, HIGH + 1.75), ("canvas_red", "yellow", "canvas_red", "canvas"))
    centred(stand(hammock, "marks_in_hammock", 0, 0))


def school(s, table, lamp):
    s.lay("class", lambda: here.chalkboard(("CLASE DE HOY", "LOS ANIMALES", "DEL PARAMO"), 2.4, 1.3, .20), 115.4, 49.14, 0, HIGH + 1.75)
    for x, z in ((113.6, 52.4), (113.6, 54.8), (116.4, 55.6)):
        s.put("low_table", lambda: home.table(1.3, .7, .52, "yellow", "plate"), x, z, 0)
        for dx, dz in ((-.4, -.62), (.4, -.62), (-.4, .62), (.4, .62)):
            s.put("stool_low", lambda: home.stool("orange", "yellow_dk"), x + dx, z + dz, 30 * dx)
    s.lay("drawing_1", lambda: home.drawing(1), 113.4, 52.4, 20, HIGH + .53)
    s.lay("drawing_a", None, 113.9, 54.7, 110, HIGH + .53)
    s.put("cardboard", home.cardboard_house, 116.4, 55.6, 15, HIGH + .53, False)
    for k, (z, y, kind) in enumerate(((51.0, 1.5, "drawing_a"), (51.7, 1.62, "drawing_1"), (53.1, 1.45, "drawing_a"), (54.0, 1.6, "drawing_1"), (55.2, 1.5, "drawing_a"))):
        piece = s.lay(kind, None, 111.14, z, 90, HIGH + y)
        piece.matrix_world = upright(111.14, z, 90, HIGH + y)
    s.put("shelf_books", lambda: home.brick_shelf(random.Random(5)), 111.14, 56.6, 90)
    lamp(116.9, 55.4, HIGH + .53, 34)
    s.lay("rug_school", lambda: rug(3.4, 2.2, "cart_green", "yellow"), 115.6, 50.9, 0, HIGH + .008)
    s.lay("doll", None, 115.0, 50.8, 30, HIGH + .01)
    s.lay("football", None, 116.6, 51.5, 0)
    s.lay("school_note", lambda: here.sheet_note(("LUCAS", "SARA", "TOMAS", "MARIANA"), .42, .5, "plate", "blue_wood"), 117.6, 49.13, 0, HIGH + 1.5)


def upright(x, z, turn, y):
    """For what lies flat when it is made: hung on a wall."""
    from mathutils import Matrix
    from zone import at
    return at(x, z, turn, y) @ Matrix.Rotation(math.pi / 2, 4, "X")


def water(s, lamp):
    for z in (50.4, 51.8):
        s.put("sink", None, EAST - .12, z, -90)
    for x, z in ((136.7, 54.2), (136.7, 54.9), (136.7, 55.6), (136.05, 54.5), (136.05, 55.2), (136.7, 56.3)):
        s.put("barrel_blue", here.drum_water, x, z, -90)
    for x, z in ((135.5, 53.2), (135.2, 53.6), (134.9, 53.1), (132.2, 49.6), (132.6, 49.7)):
        s.put("bucket", None, x, z, 50)
    s.lay("water_board", lambda: here.chalkboard(("AGUA", "DOS BALDES", "POR FAMILIA"), 1.7, 1.1, .20), 133.4, 49.14, 0, HIGH + 1.75)
    for n, z in enumerate((52.0, 54.6, 56.4)):
        line = clothes(3.4, 30 + n)
        s.lay(f"clothes_{n}", lambda: line, 132.3, z, 6 * (n - 1), HIGH)
    s.put("chair", None, 130.2, 57.2, 200)
    lamp(133.6, 57.3, HIGH + .02, 34)


def court(s, table, lamp, rng):
    z0, z1 = COURT
    for n, (x, z, turn) in enumerate(((113.6, 33.0, 0), (116.6, 32.6, 90), (113.5, 46.4, 90), (116.7, 46.2, 0), (121.0, 33.4, 90), (120.9, 37.8, 0), (121.1, 42.4, 90), (127.0, 46.0, 0), (127.1, 35.4, 90), (127.0, 40.6, 0), (121.0, 47.0, 0))):
        tone = ("orange", "cart_green")[n % 2]
        s.put(f"court_{tone}", lambda: here.court_table(tone), x, z, turn)
    for x, z in ((113.4, 33.0), (121.0, 33.2), (127.0, 40.5), (116.7, 46.1), (121.2, 42.5)):
        s.lay("dish", home.dish, x + .2, z + .1, 0, HIGH + .76)
        s.lay("cup", None, x - .2, z - .12, 40, HIGH + .76)
    # The kitchens: three stands of the food court along the outer wall. Only one has gas.
    for n, (z, words, tone) in enumerate(((33.6, "PATACON", "zocalo_red"), (39.5, "LA 20 AREPAS", "yellow_dk"), (45.4, "JUGOS", "cart_green"))):
        s.lay(f"stand_{n}", lambda: fascia(words, tone), EAST - .10, z, -90, HIGH)
        for d in (-1.25, 1.25):
            s.put("counter", lambda: counter_steel(), 133.9, z + d, -90)
    s.put("stove", home.stove, EAST - .12, 39.0, -90)
    s.put("stove", None, EAST - .12, 40.0, -90)
    s.put("gas", home.gas_cylinder, 136.7, 38.2, 0)
    s.put("gas", None, 136.7, 37.7, 30)
    big = lambda: home.pot(.21, .24, "iron_lt", "steel_dk", 10)
    s.lay("pot_big", big, 136.75, 39.0, 0, HIGH + .89)
    s.lay("pot_big", None, 136.75, 40.0, 40, HIGH + .89)
    s.lay("pot_big", None, 133.7, 40.4, 10, HIGH + .92)
    for k in range(6):
        s.lay("dish", None, 133.75, 38.4 + .02 * (k % 2), 0, HIGH + .92 + k * .022)
    s.put("fridge", home.fridge, EAST - .12, 33.2, -90)
    s.put("fridge", None, EAST - .12, 45.0, -90)
    for x, z in ((136.6, 41.6), (136.6, 42.2), (136.0, 41.9), (136.5, 47.4), (136.4, 48.2), (136.6, 31.0)):
        s.put("sack" if x < 136.6 else "crate", None, x, z, 60 * z)
    lamp(133.8, 41.0, HIGH + .92, 46)
    lamp(127.0, 35.5, HIGH + .76, 30)
    lamp(113.6, 46.6, HIGH + .76, 30)
    # What there is to eat today, and what everybody has brought.
    s.lay("rations", lambda: here.chalkboard(("RACIONES DE HOY", "ARROZ   UNA TAZA", "FRIJOL   MEDIA TAZA", "PANELA   UN PEDAZO", "AGUA   DOS LITROS", "SOMOS 43"), 3.0, 1.9, .23), WEST + .12, 41.6, 90, HIGH + 1.85)
    s.lay("shares", lambda: here.chalkboard(("QUIEN COME APORTA", "LEÑA   AGUA   COMIDA", "GUARDIA   COCINA"), 2.6, 1.2, .19), WEST + .12, 36.6, 90, HIGH + 1.75)
    table(s, 112.0, 39.0, 90)
    s.lay("notebook", None, 112.0, 39.2, 90, HIGH + .755)
    s.lay("scale", home.scale, 112.0, 38.3, 90, HIGH + .755)
    lamp(112.0, 39.9, HIGH + .755, 34)
    s.put("chair", None, 111.55, 38.5, 90)


def infirmary(s, lamp):
    x = WEST + .12
    for k, z in enumerate((19.4, 22.0, 24.6)):
        s.put("cot", here.cot, x, z, 90)
        if k < 2:
            s.put("curtain_plate", lambda: here.curtain(2.1, 1.95, "plate", "bus_grey", 3), x + 1.15, z + 1.35, 0)
    s.put("cabinet", here.cabinet_medicine, 116.4, END + .14, 0)
    s.put("cabinet", None, 117.6, END + .14, 0)
    # The corner of the doctor: he sleeps where he works, because he cannot walk far.
    s.put("desk", here.desk_doctor, 113.4, 29.86, 180)
    s.put("chair", None, 113.4, 28.7, 0)
    s.put("pallet", None, 118.6, 29.0, -90)
    s.lay("crutch", crutch, 115.4, 29.75, 180)
    lamp(114.0, 29.5, HIGH + .77, 44)
    lamp(117.0, 18.4, HIGH + 1.82, 34)
    s.lay("symptoms", lambda: here.chalkboard(("LA NOVENA", "1 FIEBRE", "2 LE DUELE LA LUZ", "3 NO CONOCE A NADIE"), 1.9, 1.15, .16), 112.6, 29.86, 180, HIGH + 1.85)
    s.lay("sedatives", lambda: here.sheet_note(("SEDANTES", "QUEDAN 4"), .44, .30, "card", "blood"), 115.3, 18.13, 0, HIGH + 1.55)
    s.lay("cold", lambda: here.sheet_note(("INSTITUTO", "CUARTO FRIO", "QUEDA UNA"), .46, .40, "paper", "blue_wood"), 114.3, 29.87, 180, HIGH + 1.55)
    s.put("bucket", None, 112.0, 26.4, 0)
    s.put("stool", None, 114.0, 22.4, 0)


def radio(s, table, lamp):
    s.put("table_1.8", lambda: here.long_table(1.8, .75, "wood_lt"), EAST - .55, 24.0, -90)
    s.lay("transmitter", here.transmitter, EAST - .22, 24.0, -90)
    s.put("chair", None, 135.4, 24.1, 90)
    s.lay("map", here.city_map, EAST - .12, 20.6, -90, HIGH + 1.75)
    s.lay("flight", lambda: here.sheet_note(("ULTIMO VUELO", "AEROPUERTO", "ESPERAR AVISO"), .66, .46, "plate", "blood"), EAST - .13, 22.4, -90, HIGH + 1.75)
    s.lay("hours", lambda: here.sheet_note(("OIR A LAS 6", "MAÑANA Y TARDE"), .46, .28, "card"), EAST - .13, 25.6, -90, HIGH + 1.5)
    table(s, 132.2, 21.8, 0)
    for x, z, turn in ((131.5, 20.95, 180), (132.9, 20.95, 180), (131.5, 22.65, 0), (132.9, 22.65, 0), (130.6, 21.8, 90)):
        s.put("chair", None, x, z, turn)
    s.lay("papers", lambda: home.papers(random.Random(3)), 132.2, 21.8, 0, HIGH + .756)
    s.put("speaker", home.speaker, 130.0, 18.6, 0)
    s.put("speaker", None, 134.6, 18.6, 0)
    s.put("piano", home.upright_piano, 133.0, 29.86, 180)
    s.put("stool", None, 133.0, 28.9, 0)
    lamp(136.7, 23.25, HIGH + .755, 34)
    lamp(132.4, 21.9, HIGH + .756, 30)
    s.put("shelf_records", lambda: here.rationing(77), 130.4, 29.86, 180)


def skylight():
    """What its panes keep of the daylight in the bake, given back right under them."""
    a, b, c, d = here.LIGHT
    data = bpy.data.lights.new("daylight", "AREA")
    data.shape, data.size, data.size_y = "RECTANGLE", c - a - .1, d - b - .1
    data.energy = .42 * math.pi * (c - a) * (d - b)
    one = bpy.data.objects.new("daylight", data)
    bpy.context.scene.collection.objects.link(one)
    one.location = ((a + c) / 2, -(b + d) / 2, here.ROOF - .24)


def hall(s, lamp, rng):
    skylight()
    for n, (x, z) in enumerate(LAMPS):                            # work lamps on a wire from rail to rail
        part = Part()
        ayuelos.bar(part, (A - 124, 0, 4.9), (0, 0, 4.45), .012, "ink")
        ayuelos.bar(part, (0, 0, 4.45), (B - 124, 0, 4.9), .012, "ink")
        part.lathe([(.03, 4.45), (.05, 4.30), (.20, 4.16), (.20, 4.13)], 8, color="orange")
        part.lathe([(.07, 4.16), (.09, 4.08), (.05, 4.00)], 8, color="lamp", slot=GLOW)
        stand(part, f"lamp_in_{n}", x, z, 0, 0)
        light(x, z, 3.9, 46)
    s.put("kiosk", lambda: island(), 124, 66.0, 0)
    for x, z, turn in ((120.2, 71.5, 90), (127.9, 60.0, -90), (120.1, 55.5, 90), (127.9, 26.8, -90)):
        s.put("bench", None, x, z, turn)
    for x, z in ((127.6, 75.8), (120.5, 58.4), (127.6, 51.6), (120.4, 27.4)):
        s.put("planter", lambda: ayuelos.planter(1, 1.5), x, z, 0)
    for x, z, turn in ((121.0, 76.6, 20), (126.9, 57.2, 200), (120.5, 21.4, 80)):
        s.put("trolley", ayuelos.trolley, x, z, turn)
    for x, z, t in ((127.6, 72.2, 0), (128.2, 72.5, 40), (119.9, 60.6, 100)):
        s.put("suitcase", None, x, z, t)
    s.put("heap", lambda: here.heap(4), 124, END + .75, 0)
    s.lay("signs", lambda: hanging(), 124, 70.6, 0, 0)
    s.lay("hopscotch", hopscotch, 122.0, 53.2, 0, HIGH + .012)
    for n, (z, long) in enumerate(((56.8, 10), (31.2, 10))):      # washing over the hall, from gallery to gallery
        line = clothes(long, 50 + n, 5.35)
        s.lay(f"line_{n}", lambda: line, 124, z, 0, 0)
    for n, (x, z) in enumerate(((123.0, 77.0), (125.6, 69.5), (122.4, 60.6), (125.8, 54.0), (122.8, 44.6), (125.4, 31.0), (122.2, 24.4))):
        s.lay("papers", None, x, z, n * 50, HIGH + .008)
    lamp(124.4, 66.2, HIGH + 1.12, 40)
    # On the plain walls between the shops: what everybody here has to know, and what some still hope.
    for n, (side, z, lines, tone, ink) in enumerate((
        ("w", 68.0, ("RONDA A LAS 9", "APAGUE LA LUZ"), "card", "ink"), ("e", 58.0, ("CAMBIO COBIJA", "POR LECHE"), "canvas", "blue_wood"), ("w", 58.0, ("EL QUE SALE", "NO VUELVE A ENTRAR"), "yellow", "blood"),
        ("e", 49.0, ("MISA", "DOMINGO A LAS 7"), "plate", "blue_wood"), ("w", 30.0, ("ENFERMERIA", "UNO POR UNO"), "plate", "blood"), ("e", 30.0, ("NO TOQUE EL RADIO", "PREGUNTE"), "card", "ink"),
    )):
        note = here.sheet_note(lines, .92, .52, tone, ink)
        s.lay(f"wall_{n}", lambda: note, A + .15 if side == "w" else B - .15, z, 90 if side == "w" else -90, HIGH + 1.72)


# -- pieces that need no place in a file of their own ----------------------------------------------
def rug(long, deep, color, edge):
    part = Part()
    flat = lambda u, v, y, tone: part.face([(-u, -v, y), (u, -v, y), (u, v, y), (-u, v, y)], tone)
    flat(long / 2, deep / 2, 0, edge)
    flat(long / 2 - .12, deep / 2 - .12, .003, color)
    for k in range(3):
        x = (k - 1) * long * .28
        part.face([(x - .22, 0, .006), (x, -.30, .006), (x + .22, 0, .006), (x, .30, .006)], edge)
    return part


def box(size, color):
    part = Part()
    part.box(size, (0, 0, size[2] / 2), color, .008)
    return part


def counter_steel():
    """A stretch of the counter of a food stand, its front towards -y."""
    part = Part()
    part.box((2.4, .62, .84), (0, 0, .42), "bus_grey", .008)
    part.box((2.44, .72, .05), (0, -.02, .885), "steel", .012)
    for k in range(6):
        part.box((.36, .02, .62), (-1.0 + k * .4, -.32, .44), ("orange", "canvas")[k % 2])
    return part


def fascia(words, tone):
    """The name of a food stand over its counter, and tiles behind it. On a wall, looking to -y."""
    part = Part()
    part.box((5.2, .22, .62), (0, -.11, 2.95), tone, .02)
    kit.text(part, words, min(.36, 4.4 / ayuelos.kit_wide(words, 1)), kit.frame((0, -.23, 2.95), (1, 0, 0), (0, 0, 1)), "plate", weight=1.5)
    for i in range(13):
        for j in range(3):
            if (i + j) % 2:
                part.box((.4, .01, .4), (-2.4 + i * .4, -.008, 1.25 + j * .4), tone)
    part.box((2.0, .24, .04), (-1.4, -.12, 2.25), "plank_lt")
    for k in range(5):
        part.box((.12, .14, .16 + .03 * (k % 3)), (-2.2 + k * .36, -.12, 2.36), ("yellow", "canvas_red", "card", "plate", "cart_green")[k])
    return part


def crutch():
    part = Part()
    for s in (-1, 1):
        ayuelos.bar(part, (s * .02, -.30, 0), (s * .07, -.04, 1.15), .014, "plank_lt")
    part.box((.20, .05, .05), (0, -.04, 1.17), "plank", .012)
    part.box((.12, .035, .035), (0, -.14, .72), "plank")
    return part


def clothes(long, seed, high=1.95):
    """A line with what has been washed, along x. High up it hangs between the galleries."""
    part, rng = Part(), random.Random(seed)
    sag = lambda x: high - .012 * long * (1 - (2 * x / long) ** 2)
    points = [-long / 2 + long * k / 8 for k in range(9)]
    for a, b in zip(points, points[1:]):
        ayuelos.bar(part, (a, 0, sag(a)), (b, 0, sag(b)), .008, "canvas")
    x = -long / 2 + .4
    while x < long / 2 - .5:
        wide, tall = rng.choice(((.50, .62), (.34, .80), (.80, .95), (.30, .30), (.46, .55)))
        tone = rng.choice(("plate", "wall_blue", "canvas", "wool_red", "yellow", "cart_green", "flower_pink", "seat"))
        for s in (-1, 1):
            ring = [(x, s * .012, sag(x) - tall), (x + wide, s * .012, sag(x + wide) - tall), (x + wide, s * .004, sag(x + wide)), (x, s * .004, sag(x))]
            part.face(ring if s < 0 else ring[::-1], tone)
        if (wide, tall) == (.50, .62):                          # a shirt: its sleeves
            for d in (-.13, wide - .01):
                for s in (-1, 1):
                    ring = [(x + d, s * .012, sag(x) - .26), (x + d + .14, s * .012, sag(x) - .26), (x + d + .14, s * .006, sag(x) - .02), (x + d, s * .006, sag(x) - .02)]
                    part.face(ring if s < 0 else ring[::-1], tone)
        x += wide + rng.uniform(.12, .5)
    return part


def island():
    """The stand in the middle of a mall's hall. It sold covers for telephones; now it lists who lives here."""
    part = Part()
    for x0, y0, x1, y1 in ((-1.3, -.9, 1.3, -.5), (-1.3, .5, 1.3, .9), (-1.3, -.5, -.9, .5)):
        part.box((x1 - x0, y1 - y0, .95), ((x0 + x1) / 2, (y0 + y1) / 2, .475), "plate", .015)
        part.box((x1 - x0 + .04, y1 - y0 + .04, .06), ((x0 + x1) / 2, (y0 + y1) / 2, .98), "wall_blue", .015)
    for x, y in ((-1.25, -.85), (1.25, -.85), (-1.25, .85), (1.25, .85)):
        ayuelos.bar(part, (x, y, .95), (x, y, 2.5), .03, "bus_grey")
    part.box((2.7, 1.9, .30), (0, 0, 2.6), "wall_blue", .03)
    for s in (-1, 1):
        frame = kit.frame((0, s * .96, 2.6), (-s, 0, 0), (0, 0, 1))
        kit.text(part, "QUIENES VIVEN AQUI", .17, frame, "plate", weight=1.4)
        part.box((1.9, .03, .80), (0, s * .93, 1.65), "plank_lt", .006)
        rng = random.Random(3 + s)
        for i in range(8):
            for j in range(3):
                if rng.random() < .85:
                    part.box((.17, .008, .20), (-.80 + i * .23, s * .95, 1.39 + j * .26), rng.choice(("paper", "canvas", "plate", "yellow_lt")), turn=kit.Matrix.Rotation(rng.uniform(-.12, .12), 3, "Y"))
    return part


def hanging():
    """The board that hangs over the hall and says where everything is."""
    part = Part()
    part.box((5.0, .07, 1.05), (0, 0, 3.62), "blue_wood", .015)
    for s in (-1, 1):
        for k, words in enumerate(("COMIDA   ENFERMERIA   RADIO", "DORMITORIOS   AGUA   ESCUELA") if s < 0 else ("SALIDA   REVISION", "BODEGA   GUARDIA")):
            kit.text(part, words, .185, kit.frame((0, s * .042, 3.86 - k * .46), (-s, 0, 0), (0, 0, 1)), "plate", weight=1.4)
        ayuelos.bar(part, (s * 2.0, 0, 4.1), (s * 2.6, 0, 9.2), .012, "iron_lt")
    return part


def hopscotch():
    """Painted by the children: eight squares and the sky."""
    part, w = Part(), .46
    spots = [(0, 0), (0, 1), (-.5, 2), (.5, 2), (0, 3), (-.5, 4), (.5, 4), (0, 5)]
    line = lambda x0, y0, x1, y1: part.face([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], "wall_blue")
    for n, (i, j) in enumerate(spots, 1):
        x, y = i * w, j * w
        for a in (x - w / 2, x + w / 2):
            line(a - .015, y - w / 2, a + .015, y + w / 2)
        for b in (y - w / 2, y + w / 2):
            line(x - w / 2, b - .015, x + w / 2, b + .015)
        kit.text(part, str(n), .20, kit.frame((x, y, .001), (1, 0, 0), (0, 1, 0)), "flower_red", weight=1.5)
    kit.text(part, "CIELO", .20, kit.frame((0, 6 * w, .001), (1, 0, 0), (0, 1, 0)), "wall_blue", weight=1.4)
    return part
