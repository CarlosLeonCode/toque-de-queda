"""What tells the story in the rooms of the institute: where every piece of
art/src/instituto_dentro.py stands. Nothing here is a scene: a few rules on the walls, what
was emptied, what the soldiers left and what those who waited to get well had with them.

`furnish(b)` gets the builder (build_instituto) after its own rooms are set. Names that begin
with `paper_` stand in nobody's way; those with `solid_` do.
"""
import math
import random
import sys

sys.dont_write_bytecode = True

import ayuelos
import instituto as i
import instituto_dentro as d
import universidad as u
from ayuelos import bar
from kit import Part

NORTH, SOUTH, WEST, EAST = 0, 180, 90, -90        # the wall something hangs on, seen from inside its room


def furnish(b):
    d.letters()
    corridor(b)
    fittings(b)
    floor_marks(b)
    lobby(b)
    queue(b)
    north_rooms(b)
    south_rooms(b)
    cold(b)
    above(b)
    garden(b)
    redoubt(b)


def _hang(b, name, make, x, z, wall, y):
    b.put(f"paper_{name}", make, x, z, wall, y)


def stripe(b, name, points, y, color, wide=.09):
    """A line on the floor that leads somewhere, in pieces short enough to take the light."""
    part = Part()
    for (x0, z0), (x1, z1) in zip(points, points[1:]):
        long = math.dist((x0, z0), (x1, z1))
        count = max(1, round(long / .9))
        ux, uz = (x1 - x0) / long, (z1 - z0) / long
        for k in range(count):
            a, c = -wide / 2 if k == 0 else 0, wide / 2 if k == count - 1 else 0
            p0, p1 = long * k / count + a, long * (k + 1) / count + c
            corners = [(x0 + ux * p + uz * s * wide / 2, z0 + uz * p - ux * s * wide / 2) for p, s in ((p0, -1), (p1, -1), (p1, 1), (p0, 1))]
            face = [(x, -z, y) for x, z in corners]
            turn = sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(face, [*face[1:], face[0]]))
            part.face(face if turn > 0 else face[::-1], color)
    b.centred(part.finish(f"paper_line_{name}"))


# -- the corridor below ------------------------------------------------------------------------------
def corridor(b):
    y, north, south = b.Y0, 102.23, 104.77
    hang = lambda name, make, x, wall, up=1.15: _hang(b, name, make, x, north if wall == NORTH else south, wall, y + up)
    # Lines that lead from the reception: green to the laboratories, blue to the pharmacy, red to the cold.
    stripe(b, "green", [(77.6, 92.2), (77.6, 103.34), (105.8, 103.34)], y + .007, "zocalo_green")
    stripe(b, "blue", [(77.4, 92.2), (77.4, 103.34), (65.0, 103.34), (65.0, 102.5)], y + .008, "zocalo_blue")
    stripe(b, "red", [(77.2, 92.2), (77.2, 111.4)], y + .009, "zocalo_red")
    b.put("solid_directory_0", lambda: d.directory(("MUESTRAS", "FARMACIA", "ARCHIVO"), ("LABORATORIOS", "GUARDIA")), 77.0, 102.0, SOUTH, y + b.TALL)
    # The rules about the ninth wave.
    hang("stages", lambda: d.poster("LA NOVENA", ("FIEBRE", "PIERDE EL CONTROL", "NO CONOCE A LOS SUYOS"), 1.05, 1.15, "zocalo_red", numbers=True), 85.6, NORTH)
    hang("bite", lambda: d.poster("AVISE", ("SI LO MORDIERON, DÍGALO.", "CALLAR ENFERMA A TODOS."), 1.05, .85, "amber"), 97.0, NORTH, 1.25)
    hang("pets", lambda: d.poster("ANIMALES", ("TAMBIÉN SE CONTAGIAN.", "NO ENTRE UNO HERIDO", "A LA CASA."), 1.0, .95, "zocalo_blue"), 68.4, NORTH, 1.2)
    hang("pairs", lambda: d.poster("PROTOCOLO N-9", ("DOBLE GUANTE", "SIEMPRE DE A DOS", "NADIE ENTRA SOLO"), .95, 1.1, "zocalo_green", numbers=True), 49.6, NORTH)
    hang("stages", None, 72.4, SOUTH)
    hang("pairs", None, 103.0, SOUTH)
    hang("bite", None, 65.8, SOUTH, 1.25)
    hang("pets", None, 88.6, SOUTH, 1.2)
    b.look("lee_novena", 85.6, 102.4, y + 1.7, "Leer el cartel", "Síntomas de la novena ola: fiebre, pérdida de control y ya no reconoce a los suyos.", .5)
    b.look("lee_animales", 68.4, 102.4, y + 1.7, "Leer el cartel", "«No ingrese a su vivienda ningún animal herido.»", .5)
    for x, wall in ((56.2, NORTH), (98.4, NORTH), (60.6, SOUTH), (91.8, SOUTH)):
        hang("extinguisher", d.extinguisher, x, wall, .35)
    _hang(b, "clock", d.clock, 82.85, 96.8, EAST, y + 2.1)
    # Carried as far as here.
    b.put("solid_trolley", lambda: d.trolley(0), 50.4, 104.4, 176, y)
    b.put("solid_trolley", None, 90.6, 104.42, 184, y)
    b.put("solid_water", d.water_cooler, 104.6, 102.5, 0, y)
    b.put("solid_plant_0", lambda: d.dead_plant(0), 74.5, 104.42, 0, y)
    b.put("solid_plant_1", lambda: d.dead_plant(1), 82.6, 104.42, 40, y)
    b.put("solid_cooler_0", lambda: d.cooler(True, 0), 62.6, 102.7, 8, y)
    b.put("solid_cooler_1", lambda: d.cooler(False, 1), 63.5, 102.62, -4, y)
    for x, z, turn, seed in ((54.8, 103.9, 20, 0), (87.6, 102.9, 60, 1), (100.8, 104.2, 140, 2)):
        b.put(f"paper_spill_{seed}", lambda: sheets(seed), x, z, turn, y + .012)
    # The plan of the way out, before whoever comes from the reception.
    hang("way_out_plan", d.way_out_plan, 80.6, SOUTH, 1.2)
    b.look("mira_evacuacion", 80.6, 104.6, y + 1.7, "Mirar el plano", "Hay otra salida, por el último laboratorio.", .55)
    _hang(b, "families", lambda: d.family_wall(2.4, 1.25, 1), 82.86, 99.4, EAST, y + 1.0)
    _hang(b, "goodbye", lambda: d.goodbye(1), 82.84, 99.4, EAST, y)
    b.look("mira_familias", 82.6, 99.4, y + 1.6, "Mirar las hojas", "Fotos pegadas una encima de otra. Toda la ciudad busca a alguien.", .8)
    b.put("solid_cooler_0", None, 81.4, 101.4, 30, y)
    b.put("solid_pallet_left", lambda: i.pallet(3, 6), 76.6, 96.3, 4, y)
    b.put("paper_tag", lambda: d.label("LLEVAR", .42, .20, "yellow"), 76.6, 96.94, 0, y + .55)


# -- what runs along the walls of a corridor ------------------------------------------------------------
RAILS = {                          # stretches between doors, by storey: on its north wall, and on its south wall
    0: (((47.4, 52.2), (53.8, 64.2), (65.8, 71.0), (83.0, 88.2), (89.8, 100.2), (101.8, 106.6)), ((47.4, 56.2), (57.8, 68.2), (69.8, 75.0), (79.0, 84.2), (85.8, 98.2), (99.8, 106.6))),
    1: (((59.3, 64.2), (65.8, 71.0), (83.0, 88.0), (90.0, 94.7)), ((59.3, 66.2), (67.8, 75.0), (79.0, 86.0), (88.0, 94.7))),
}


def fittings(b):
    """A rail for those who can hardly walk, pipes and cables under the ceiling, words on the
    plaster, and what was pushed aside or left standing."""
    y, north, south = b.Y0, 102.23, 104.77
    hang = lambda name, make, x, wall, up: _hang(b, name, make, x, north if wall == NORTH else south, wall, y + up)
    for level, base in ((0, b.Y0), (1, b.Y1)):
        a, c = (47.0, 106.9) if level == 0 else (59.1, 94.8)
        rail, pipes = Part(), Part()
        for (wall, s), stretches in zip(((north, 1), (south, -1)), RAILS[level]):
            for x0, x1 in stretches:
                z = wall + s * .062
                n = max(1, round((x1 - x0) / 1.5))
                for k in range(n):
                    p, q = x0 + (x1 - x0) * k / n, x0 + (x1 - x0) * (k + 1) / n
                    bar(rail, (p, -z, base + .90), (q, -z, base + .90), .026, "bus_grey")
                    m = (p + q) / 2
                    bar(rail, (m, -(wall - s * .01), base + .86), (m, -z, base + .88), .012, "steel_dk")
        n = round((c - a) / 2)
        for k in range(n):
            p, q = a + (c - a) * k / n, a + (c - a) * (k + 1) / n
            for z, h, r, color in ((north + .07, 3.20, .040, "zocalo_blue"), (north + .18, 3.24, .028, "steel"), (south - .06, 3.27, .030, "zocalo_red")):
                bar(pipes, (p, -z, base + h), (q, -z, base + h), r, color)
            for z, h, w in ((south - .22, 3.12, .16),):                                       # a tray with cables in it
                pipes.box((q - p, w, .012), ((p + q) / 2, -z, base + h), "steel_dk")
                for e in (-1, 1):
                    pipes.box((q - p, .012, .06), ((p + q) / 2, -(z + e * w / 2), base + h + .03), "steel")
                for j, tone in enumerate(("ink", "iron_lt", "ink")):
                    bar(pipes, (p, -(z - .05 + .05 * j), base + h + .025), (q, -(z - .05 + .05 * j), base + h + .025), .014, tone)
            if k % 2 == 0:
                bar(pipes, (p + .1, -(south - .22), base + 3.12), (p + .1, -(south - .22), base + b.TALL), .010, "iron")
                pipes.box((.05, .12, .10), (p + .1, -(north + .10), base + 3.21), "iron_lt")
        b.centred(rail.finish(f"paper_rail_{level}"))
        b.centred(pipes.finish(f"paper_pipes_{level}"))
    drops = ((51.2, NORTH), (61.1, NORTH), (70.4, NORTH), (83.8, NORTH), (95.0, NORTH), (105.4, NORTH), (52.6, SOUTH), (67.4, SOUTH), (74.4, SOUTH), (83.4, SOUTH), (96.6, SOUTH), (106.0, SOUTH))
    for x, wall in drops:
        hang("drop", d.drop, x, wall, 1.32)
    for x, wall in ((63.0, NORTH), (87.2, NORTH), (74.2, SOUTH), (90.4, SOUTH)):
        _hang(b, "drop", None, x, north if wall == NORTH else south, wall, b.Y1 + 1.32)
    # Words on the plaster, as big as they are painted in every hospital here.
    hang("words_labs", lambda: d.painted("LABORATORIOS", .17, 1), 62.5, NORTH, 1.95)
    hang("words_archive", lambda: d.painted("ARCHIVO", .24, 1), 90.2, SOUTH, 1.95)
    hang("words_exit", lambda: d.painted("SALIDA", .24, -1, "zocalo_blue"), 103.9, NORTH, 1.95)
    hang("words_exit_w", lambda: d.painted("SALIDA", .24, -1, "zocalo_blue"), 54.2, SOUTH, 1.95)
    hang("shifts", d.shifts, 48.6, SOUTH, 1.15)
    b.look("lee_turnos", 48.6, 104.6, y + 1.65, "Leer los turnos", "Cada noche llegó menos gente a recibir el turno.", .6)
    hang("washing", d.washing, 51.0, SOUTH, .95)
    b.put("solid_lockers", lambda: d.lockers(5, 0), 105.0, south, SOUTH, y)
    b.look("mira_casilleros", 105.0, 104.4, y + 1.3, "Mirar los casilleros", "Una lonchera, un abrigo, unos zapatos.", .8)
    b.put("solid_lockers_b", lambda: d.lockers(3, 1), 70.6, south, SOUTH, y)
    _hang(b, "coats_hall", lambda: d.coats(2, 6), 96.0, north, NORTH, y)
    # Pushed against the doors that nobody was to open again.
    b.put("solid_chairs_0", lambda: d.chair_pile(0), 47.55, 103.7, WEST, y)
    b.put("solid_chairs_1", lambda: d.chair_pile(3), 106.45, 103.3, EAST, y)
    b.put("solid_chairs_0", None, 77.0, 111.25, SOUTH, b.Y1)
    b.look("mira_barricada", 47.7, 103.6, y + .9, "Mirar las sillas", "Las apilaron de afán para impedir que algo entrara.", .7)
    b.put("solid_chair_down_0", lambda: d.chair_down(0), 58.7, 104.3, 60, y)
    b.put("solid_chair_down_1", lambda: d.chair_down(1), 91.6, 102.7, 200, y)
    b.put("solid_chair_down_0", None, 70.0, 104.2, 100, b.Y1)
    # Stretchers with their drips; a lamp that came down on one side.
    b.put("solid_stretcher", None, 67.4, 102.78, 92, y)
    b.put("solid_drip", None, 68.6, 102.5, 20, y)
    b.put("solid_drip", None, 96.3, 102.5, 80, y)
    b.put("solid_drip", None, 72.0, 104.5, 50, y)
    b.put("solid_drip_down", d.drip_down, 87.0, 104.3, 172, y)
    b.put("solid_wheelchair", None, 55.4, 104.25, 70, y)
    b.put("paper_tube_dead", d.dead_tube, 82.4, 103.5, 8, y + b.TALL)
    b.put("solid_drip", None, 66.2, 102.6, 0, b.Y1)


def floor_marks(b):
    """Tape on the floor: where to wait, which way, and where nobody goes without a suit."""
    y = b.Y0 + .012
    for n, x in enumerate((50.2, 52.2, 56.2, 58.2, 60.2)):
        b.put("paper_cross", lambda: d.tape_cross(), x, 102.75, 6 * (n % 3) - 5, y)
    for n, x in enumerate((84.8, 86.8, 93.2, 95.2, 97.2)):
        b.put("paper_cross", None, x, 104.2 if n % 2 else 103.0, 7 * (n % 3), y)
    for x, z, turn in ((86.0, 103.75, EAST), (94.4, 103.75, EAST), (59.4, 103.75, WEST), (77.0, 107.4, SOUTH)):
        b.put("paper_arrow", lambda: d.tape_arrow(), x, z, turn, y)
    b.put("paper_box_suit", lambda: d.tape_box(1.5, 1.0), 99.0, 103.92, SOUTH, y)                # before the last laboratory
    b.put("paper_box_two", lambda: d.tape_box(1.4, .9, ("SIEMPRE", "DE A DOS")), 101.0, 103.05, NORTH, y)
    b.put("paper_box_two", None, 53.0, 103.05, NORTH, y)
    for n, x in enumerate((62.4, 84.0, 92.4)):
        b.put("paper_cross", None, x, 103.0 + .5 * (n % 2), 9 * n, b.Y1 + .012)
    b.put("paper_box_quiet", lambda: d.tape_box(1.8, 1.0, ("AISLADO",)), 87.0, 103.92, SOUTH, b.Y1 + .012)


def sheets(seed=0, count=9):
    """Loose sheets that somebody dropped, flat on the floor."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        a, x, z = rng.uniform(0, math.tau), rng.gauss(0, .38), rng.gauss(0, .30)
        c, s, h = math.cos(a), math.sin(a), .0012 * k
        at = lambda px, py: (x + px * c - py * s, z + px * s + py * c, h)
        part.face([at(-.105, -.148), at(.105, -.148), at(.105, .148), at(-.105, .148)], rng.choice(("plate", "plate", "paper")))
        for j in range(5):
            w = rng.uniform(.06, .15)
            part.face([(p[0], p[1], h + .0009) for p in (at(-.08, .10 - .045 * j), at(-.08 + w, .10 - .045 * j), at(-.08 + w, .108 - .045 * j), at(-.08, .108 - .045 * j))], "seat")
    return part


# -- the reception --------------------------------------------------------------------------------------
def lobby(b):
    y = b.Y0
    b.put("solid_posts_0", lambda: d.posts(3.2, 3), 78.9, 88.0, 90, y)
    b.put("solid_posts_1", lambda: d.posts(3.2, 3, (1,)), 81.0, 88.4, 84, y)
    _hang(b, "families", None, 84.66, 86.9, EAST, y + 1.0)
    _hang(b, "queue", lambda: d.poster("FILA", ("UN FAMILIAR POR ENFERMO", "TENGA LISTO SU PAPEL"), 1.2, .8, "zocalo_blue"), 69.34, 87.4, WEST, y + 1.3)
    b.put("solid_plant_2", lambda: d.dead_plant(2), 84.1, 91.0, 10, y)
    b.put("paper_logbook_0", lambda: d.logbook(0), 72.6, 88.42, 176, y + 1.08)
    b.look("lee_registro", 72.6, 88.4, y + 1.2, "Hojear el registro", "La última firma es de hace dos semanas.", .4)
    b.put("paper_spill_1", None, 80.0, 90.8, 30, y + .012)


def queue(b):
    """Those who waited for news gave up: their numbers, their forms and their bags are there."""
    y, line = b.Y0, 79.95
    b.put("solid_turns", d.turns, 75.05, 89.1, 14, y)
    b.look("mira_turnero", 75.05, 88.95, y + 1.5, "Mirar los turnos", "Se quedó en el 47. En el piso hay un 212.", .5)
    for n, z in enumerate((86.9, 87.95, 89.0, 90.05)):
        b.put("paper_wait", d.wait_here, line + (0, .05, -.04, .02)[n], z, SOUTH, y + .011)
    b.put("paper_tickets_0", lambda: d.tickets(0, 26, .7), 76.0, 88.3, 0, y + .013)
    b.put("paper_tickets_1", lambda: d.tickets(1, 22, .7), 80.2, 87.6, 40, y + .013)
    b.put("paper_tickets_0", None, 77.8, 92.6, 120, y + .013)
    # What held a place in the queue.
    b.put("solid_bag_0", lambda: d.market_bag(0), 79.72, 87.35, 12, y)
    b.put("solid_suitcase_queue", lambda: b.suitcase(0), 80.25, 87.95, 80, y)
    b.put("solid_rucksack_0", lambda: d.rucksack(0), 79.6, 88.75, -30, y)
    b.put("solid_bag_1", lambda: d.market_bag(1), 80.2, 89.45, 100, y)
    b.put("solid_rucksack_1", lambda: d.rucksack(1), 83.25, 88.35, -70, y)
    b.put("solid_bag_2", lambda: d.market_bag(2), 83.2, 90.75, -80, y)
    b.put("paper_blanket", lambda: d.blanket(0), 70.2, 87.5, 178, y)
    b.look("mira_fila", 79.95, 88.6, y + .5, "Mirar la fila", "Dejaron las bolsas para guardar el puesto.", .6)
    b.put("paper_toy", d.toy, 83.95, 89.05, -70, y + .46)
    # Forms: on the desk, on the seats and on the floor.
    for n, (x, z, turn, up) in enumerate(((71.0, 88.36, 172, 1.08), (73.9, 88.40, 200, 1.08), (83.88, 90.15, 80, .46))):
        b.put(f"paper_forms_{n}", lambda: d.forms(n), x, z, turn, y + up)
    b.put("paper_forms_0", None, 77.6, 88.9, 40, y + .012)
    b.put("paper_forms_2", None, 81.9, 90.4, 130, y + .012)
    b.look("lee_formulario", 71.0, 88.36, y + 1.2, "Leer el formulario", "«¿Lo mordieron? Sí / No.» No marcaron nada.", .35)
    _hang(b, "washing", None, 69.34, 89.7, WEST, y + .95)


# -- samples, pharmacy, the first two laboratories ---------------------------------------------------------
def north_rooms(b):
    y, back = b.Y0, 101.98
    bench = y + .92
    # Samples: emptied in a hurry.
    b.put("solid_freezer_0", lambda: d.freezer(0), 58.45, 97.3, EAST, y)
    b.put("solid_freezer_1", lambda: d.freezer(1), 47.6, 98.0, WEST, y)
    for x, z, turn in ((51.6, 98.2, 24), (54.0, 99.0, -30)):
        b.put("solid_cooler_0", None, x, z, turn, y)
    b.put("solid_cooler_1", None, 52.2, 96.75, 80, y)
    for x, z, turn, full in ((48.6, 95.75, 4, 0), (50.9, 95.85, -8, 0), (57.2, 95.8, 0, 0)):
        b.put("paper_vials_0", lambda: d.vials(0), x, z, turn, bench)
    b.put("paper_coats_0", lambda: d.coats(2, 0), 50.4, back, SOUTH, y)
    _hang(b, "cold_rule", lambda: d.poster("MUESTRAS", ("EL CALOR LAS DAÑA.", "CIERRE SIEMPRE BIEN."), 1.05, .8, "wall_blue_dk"), 55.6, back, SOUTH, y + 1.25)
    b.look("mira_neveras", 57.9, 97.3, y + 1.2, "Mirar la nevera", "Abierta y apagada. No quedó ni un frasco.", .55)
    b.zone.thing("in-muestras-alcohol", "alcohol", 56.4, 95.9, y + 1.3)
    # The pharmacy: the sedatives went first.
    _hang(b, "signature", lambda: d.poster("SEDANTES", ("SOLO CON DOS FIRMAS",), .95, .55, "zocalo_red"), 70.86, 97.6, EAST, y + 1.4)
    b.put("paper_logbook_1", lambda: d.logbook(1), 67.15, 99.42, 184, y + 1.05)
    b.look("lee_farmacia", 67.15, 99.42, y + 1.2, "Leer el libro", "«Sedante: se entregó todo. Dura cada vez menos.»", .4)
    for x, z, turn, seed in ((64.6, 97.4, 0, 0), (67.4, 97.6, 80, 1)):
        b.put(f"paper_boxes_{seed}", lambda: boxes(seed), x, z, turn, y)
    # Laboratory 1: how long the sedative lasts.
    _hang(b, "white_sedative", lambda: d.whiteboard(("SEDANTE, HORAS DE CALMA", "SEMANA 1: 12", "SEMANA 2: 7", "SEMANA 3: 2"), 2.3, 1.15, ("ink", "zocalo_green", "zocalo_blue", "red_light"), 1, .13), 92.4, back, SOUTH, y + 1.2)
    b.look("lee_sedante", 92.4, 101.8, y + 1.7, "Leer el tablero", "El sedante dura cada semana menos.", .7)
    b.put("paper_coats_0", None, 86.4, back, SOUTH, y)
    for x, z, turn in ((86.5, 98.9, 4), (89.7, 98.45, -90), (92.8, 95.85, 6)):
        b.put("paper_vials_3", lambda: d.vials((1, 4, 9), 1), x, z, turn, bench)
    b.put("paper_logbook_2", lambda: d.logbook(2), 87.7, 98.95, 0, bench)
    b.put("solid_trolley", None, 93.9, 98.6, 86, y)
    b.put("paper_spill_0", None, 90.4, 100.3, 70, y + .012)
    # Laboratory 2: where the ill cells were handled.
    b.put("solid_shower", d.shower, 95.5, 99.9, WEST, y)
    b.put("solid_bench_island", None, 103.4, 98.9, 90, y)
    for x, z, turn in ((103.3, 97.6, 90), (103.5, 100.2, 80)):
        b.put("paper_vials_3", None, x, z, turn, bench)
    _hang(b, "white_cold", lambda: d.whiteboard(("NO ES LA OCTAVA", "EL CALOR LA MUEVE", "EL FRÍO LA DUERME"), 2.2, 1.1, ("red_light", "ink", "zocalo_blue"), 2, .14), 104.6, back, SOUTH, y + 1.2)
    b.look("lee_frio", 104.6, 101.8, y + 1.7, "Leer el tablero", "«A baja temperatura la infección se duerme.»", .7)
    _hang(b, "pairs", None, 98.4, back, SOUTH, y + 1.15)
    b.put("paper_coats_suit", lambda: d.coats(2, 3, 1.4, "suit"), 106.88, 97.2, EAST, y)
    b.zone.thing("in-lab-2-vendas", "vendas", 104.4, 95.9, y + 1.3)


def boxes(seed=0, count=11):
    """Small boxes of medicines that fell from a shelf, all of them open."""
    part, rng = Part(), random.Random(seed)
    for k in range(count):
        w, l = rng.uniform(.05, .08), rng.uniform(.09, .14)
        part.box((w, l, .035), (rng.gauss(0, .34), rng.gauss(0, .30), .018), rng.choice(("plate", "wall_blue", "zocalo_red", "wall_green", "plate")), turn=d.Z(rng.uniform(0, 180)))
    return part


# -- archive, registry, passage, guards, the last laboratory --------------------------------------------------
def south_rooms(b):
    y, front, table = b.Y0, 105.03, b.Y0 + .76
    bench = y + .92
    b.look("mira_carpeta", 53.2, 106.4, y + .3, "Hojear una carpeta", "«La octava ola tardaba semanas. La novena, apenas tres días.»", .5)
    _hang(b, "spines", lambda: d.label("OCTAVA OLA", .80, .22, "wall_ochre"), 47.14, 108.4, WEST, y + 1.7)
    b.put("paper_spill_2", None, 58.6, 110.2, 10, y + .012)
    # The registry: how many came, and what they had with them.
    _hang(b, "cases", d.cases, 65.8, front, NORTH, y + 1.05)
    b.look("mira_casos", 65.8, 105.2, y + 1.6, "Mirar la gráfica", "En la última semana se les acabó el papel.", .7)
    b.put("solid_shelf_clothes", clothes_shelf, 63.5, 108.2, WEST, y)
    b.look("mira_ropa", 63.6, 108.2, y + 1.2, "Mirar la ropa", "«Devolver a la familia.»", .7)
    b.put("solid_plant_2", None, 74.3, 105.6, 0, y)
    b.put("solid_waiting", None, 70.9, 107.9, EAST, y)
    _hang(b, "queue", None, 72.4, front, NORTH, y + 1.25)
    # The passage to the next pavilion.
    _hang(b, "suit_rule", lambda: d.poster("ZONA FRÍA", ("TRAJE", "GUANTES", "SELLE LA PUERTA"), .95, 1.05, "zocalo_red", numbers=True), 78.86, 107.4, EAST, y + 1.15)
    b.put("solid_pallet_left", None, 75.95, 109.6, 90, y)
    b.put("paper_tag", None, 76.62, 109.6, WEST, y + .55)
    b.put("solid_cooler_0", None, 78.3, 110.2, -70, y)
    # The guards: a radio, their boots, a game on a crate.
    b.put("solid_table", None, 82.4, 105.75, 0, y)
    b.put("paper_radio", d.radio_set, 82.2, 105.72, SOUTH, table)
    b.look("oye_radio", 82.2, 105.8, y + 1.0, "Escuchar la radio", "Solo estática. Nadie contesta desde el otro lado.", .5)
    _hang(b, "relief", lambda: d.whiteboard(("RELEVO", "LUNES: SÍ", "MARTES: SÍ", "MIÉRCOLES: NO LLEGÓ"), 1.7, 1.1, ("ink", "zocalo_green", "zocalo_green", "red_light"), 4, .12), 88.4, front, NORTH, y + 1.15)
    b.look("lee_relevo", 88.4, 105.2, y + 1.6, "Leer el tablero", "El relevo del miércoles no llegó.", .6)
    b.put("paper_helmets", lambda: d.coats(3, 2, 1.4, "army"), 90.86, 107.3, EAST, y)
    b.put("solid_boots", lambda: d.boots(4), 90.6, 107.3, EAST, y)
    b.put("solid_chest", None, 85.6, 108.2, 0, y)
    b.put("paper_dominoes", d.dominoes, 85.6, 108.2, 0, y + .50)
    b.put("solid_stool", None, 84.7, 108.5, 0, y)
    b.put("solid_stool", None, 86.5, 107.9, 0, y)
    _hang(b, "bite", None, 82.4, front, NORTH, y + 1.3)
    b.put("paper_rations", d.rations, 82.9, 105.8, 0, table)
    b.zone.thing("in-guardia-atun", "atun", 82.95, 105.6, y + 1.1)
    b.zone.thing("in-guardia-revolver", "revolver", 82.4, 105.6, y + 1.1, .9)
    b.zone.thing("in-guardia-balas", "balas_revolver", 81.9, 105.6, y + 1.1, .1)
    for up, turn in ((0, 90), (.5, 84)):
        b.put("solid_chest", None, 79.8, 107.6, turn, y + up)
    b.put("solid_chest", None, 80.0, 108.9, 60, y)
    # The last laboratory: twelve tries, one dose.
    _hang(b, "white_trials", lambda: d.whiteboard(("PRUEBAS 1 A 10: NADA", "PRUEBA 11: CAMA 4 DESPERTÓ", "PRUEBA 12: QUEDA UNA DOSIS"), 2.7, 1.15, ("seat", "zocalo_green", "red_light"), 5, .15), 102.8, front, NORTH, y + 1.2)
    b.look("lee_pruebas", 102.8, 105.2, y + 1.7, "Leer el tablero", "«Prueba 12: estable. Queda una sola dosis.»", .8)
    b.put("paper_coats_0", None, 95.4, front, NORTH, y)
    _hang(b, "bite", None, 91.14, 108.2, WEST, y + 1.25)
    for x, z, turn in ((93.0, 111.2, 176), (97.6, 108.4, 10), (99.0, 111.25, 184)):
        b.put("paper_vials_0", None, x, z, turn, bench)
    b.put("solid_cooler_0", None, 104.8, 109.4, 160, y)
    b.put("paper_spill_2", None, 99.0, 106.7, 100, y + .012)


def clothes_shelf():
    """What those who came had on, tied up and numbered."""
    part = Part()
    for x in (-1.15, 0, 1.15):
        for z in (-.2, .2):
            part.box((.04, .04, 1.95), (x, z, .975), "steel_dk")
    for n, h in enumerate((.18, .72, 1.26, 1.80)):
        part.box((2.36, .46, .03), (0, 0, h), "steel")
        if n == 3:
            continue
        for k in range(5):
            number = 5 * n + k + 1
            if number in (4, 9, 13):
                continue
            one = d.bundle(f"CAMA {number}", number)
            part.add(one, d.Matrix.Translation((-.92 + .46 * k, 0, h + .015)))
    return part


# -- the end of the middle pavilion --------------------------------------------------------------------------
def cold(b):
    y = b.Y0
    x0, z0, x1, z1 = b.COLD
    # The lock: suits on their hooks, the last days of the cold.
    b.put("paper_coats_suit", None, 69.34, 121.7, WEST, y)
    b.put("paper_coats_suits", lambda: d.coats(3, 5, 1.4, "suit"), 84.66, 124.6, EAST, y)
    _hang(b, "degrees", lambda: d.poster("GRADOS", ("LUNES: -70", "MARTES: -68", "JUEVES: -21", "VIERNES: +9"), .85, 1.15, "wall_blue_dk"), 78.2, 127.98, SOUTH, y + 1.1)
    b.look("lee_grados", 78.2, 127.8, y + 1.6, "Leer la hoja", "Se cortó la luz y se perdió casi todo el lote en frío.", .5)
    _hang(b, "suit_rule", None, 74.0, 127.98, SOUTH, y + 1.15)
    for x, z, turn in ((72.2, 121.0, 12), (73.0, 121.3, -40)):
        b.put("solid_cooler_0", None, x, z, turn, y)
    b.put("solid_cooler_1", None, 71.4, 120.9, 6, y)
    b.put("solid_posts_0", None, 79.1, 124.6, 90, y)
    b.put("solid_boots", None, 69.65, 121.7, WEST, y)
    b.put("solid_trolley", None, 74.4, 123.2, 40, y)
    # The cold room itself: emptied down to one line on a sheet.
    b.put("solid_freezer_0", None, 69.8, 134.9, WEST, y)
    b.put("solid_freezer_1", None, 76.9, 135.4, SOUTH, y)
    for x, z, turn in ((71.6, 131.2, 50), (77.3, 132.0, -20), (73.0, 132.8, 100)):
        b.put("solid_cooler_0", None, x, z, turn, y)
    _hang(b, "went", lambda: d.poster("SALIDA", ("40 CAJAS AL AVIÓN", "QUEDA 1 DOSIS:", "LABORATORIO 3"), 1.0, .95, "zocalo_red"), 73.6, 128.42, NORTH, y + 1.2)
    b.look("lee_salida", 73.6, 128.6, y + 1.7, "Leer la hoja", "«Queda una dosis: laboratorio 3.»", .5)
    # Beside it, and the machines.
    _hang(b, "pairs", None, 84.66, 131.8, EAST, y + 1.15)
    b.put("solid_pallet_left", None, 80.1, 131.6, 90, y)
    _hang(b, "tools", d.tools_board, 78.0, 143.87, SOUTH, y + 1.25)
    b.put("paper_spill_1", None, 81.4, 134.0, 0, y + .012)


# -- the storey above ---------------------------------------------------------------------------------------
def above(b):
    y, north, south = b.Y1, 102.23, 104.77
    table = y + .76
    hang = lambda name, make, x, wall, up=1.15: _hang(b, name, make, x, north if wall == NORTH else south, wall, y + up)
    b.put("solid_directory_1", lambda: d.directory(("DIRECCIÓN", "JUNTAS"), ("OBSERVACIÓN", "AISLAMIENTO")), 77.0, 102.0, SOUTH, y + b.TALL)
    hang("silence", lambda: d.poster("SILENCIO", ("AQUÍ SE DESCANSA",), 1.0, .6, "zocalo_blue"), 86.4, NORTH, 1.4)
    hang("stages", None, 91.6, NORTH)
    hang("bite", None, 73.2, SOUTH, 1.25)
    hang("pairs", None, 84.2, SOUTH)
    hang("pets", None, 62.4, SOUTH, 1.2)
    hang("extinguisher", None, 67.6, NORTH, .35)
    hang("extinguisher", None, 81.2, SOUTH, .35)
    b.put("solid_water", None, 82.6, 101.6, EAST, y)
    b.put("solid_trolley", None, 91.0, 102.7, 4, y)
    b.put("solid_plant_0", None, 60.0, 102.7, 0, y)
    b.put("solid_plant_1", None, 82.5, 95.8, 0, y)
    b.put("paper_spill_0", None, 66.0, 104.0, 0, y + .012)
    # The landing: children thanked those who worked here.
    _hang(b, "thanks", lambda: d.drawings(8, 2, "GRACIAS", 2.2), 82.86, 98.6, EAST, y + 1.05)
    b.look("mira_gracias", 82.7, 98.6, y + 1.6, "Mirar los dibujos", "Los mandaron los niños de una escuela.", .8)
    # The director's room.
    b.put("paper_letter", letter, 62.35, 98.9, 80, y + .76)
    b.look("lee_carta", 62.35, 98.9, y + .95, "Leer la carta", "«Pido cupo para los enfermos. Nadie contesta.»", .4)
    b.put("solid_plant_2", None, 59.7, 95.95, 0, y)
    for z in (97.2, 98.6):
        _hang(b, "frame", frame, 59.14, z, WEST, y + 1.45)
    b.put("solid_suitcase_director", lambda: b.suitcase(1), 65.6, 101.2, 30, y)
    # The meeting room: how it spread, from quarter to quarter.
    _hang(b, "city", d.city, 74.86, 107.9, EAST, y + 1.05)
    b.look("mira_ciudad", 74.7, 107.9, y + 1.7, "Mirar el mapa", "Un mapa de Bogotá. Cada punto rojo es un barrio cerrado.", .8)
    _hang(b, "cases", None, 71.6, 105.03, NORTH, y + 1.05)
    for n, (x, z) in enumerate(((64.9, 108.75), (66.6, 109.3), (68.4, 108.8), (69.4, 109.25))):
        b.put("paper_cup", cup, x, z, 60 * n, y + .75)
    ward(b, y)
    isolation(b, y)


def letter():
    part = Part()
    part.box((.21, .297, .004), (0, 0, .002), "plate")
    for k in range(7):
        part.box((.15 - .05 * (k == 6), .006, .002), (-.01 - .025 * (k == 6), .10 - .028 * k, .005), "zocalo_blue")
    part.box((.14, .010, .010), (.09, -.10, .009), "ink", turn=d.Z(35))
    return part


def frame():
    """A picture of the hills, as in every office."""
    part = Part()
    part.box((.80, .03, .55), (0, -.015, .275), "wood_dk", .006)
    d.patch(part, -.36, .04, .36, .51, "glass_lt", -.0315)
    d.flat(part, [(-.36, .04), (.36, .04), (.36, .24), (.18, .36), (.02, .25), (-.14, .40), (-.36, .22)], "hill_b", -.0325)
    d.flat(part, [(-.36, .04), (.36, .04), (.36, .13), (.05, .19), (-.36, .11)], "hill_c", -.0335)
    return part


def cup():
    part = Part()
    part.lathe([(.030, 0), (.038, .085)], 8, color="wall_white")
    part.lathe([(.033, .070), (.033, .071)], 8, color="wood_dk")
    return part


def ward(b, y):
    """Four who were watched day and night. Bed 4 is the one that woke up."""
    beds = (84.6, 87.4, 90.4, 93.2)
    for n, x in enumerate(beds):
        if n != 2:
            b.put(f"solid_bedside_{n}", lambda: d.bedside(n), x + .74, 95.62, 0, y)
        b.put(f"paper_card_{n}", lambda: d.label(f"CAMA {n + 1}", .34, .16, "plate" if n < 3 else "yellow_lt"), x, 97.82 if n != 2 else 97.9, 0 if n != 2 else 28, y + .62)
    for x, z, turn, k in ((84.2, 98.3, 15, 0), (87.9, 98.2, 160, 1), (93.0, 98.4, 5, 2)):
        b.put(f"paper_slippers_{k}", lambda: d.slippers(k), x, z, turn, y)
    b.put("solid_chair", None, 85.6, 98.0, 30, y)
    b.put("solid_chair", None, 92.2, 98.1, -10, y)
    b.put("solid_trolley", None, 91.4, 100.0, 30, y)
    b.look("mira_silla", 92.2, 98.1, y + .7, "Mirar la silla", "Alguien pasó aquí muchas noches.", .45)
    _hang(b, "wall_drawings", lambda: d.drawings(3, 1, None, 1.2), 94.86, 97.6, EAST, y + 1.1)
    _hang(b, "white_ward", lambda: d.whiteboard(("CAMA 1: FIEBRE", "CAMA 2: PREGUNTA POR SUS HIJOS", "CAMA 3: TRASLADO", "CAMA 4: PIDIÓ SOPA"), 2.2, 1.1, ("ink", "ink", "ink", "zocalo_green"), 6, .11), 92.4, 101.98, SOUTH, y + 1.2)
    b.look("lee_camas", 92.4, 101.8, y + 1.7, "Leer el tablero", "«Cama 4: pidió sopa.»", .7)


def isolation(b, y):
    """Those who were locked in: they counted the days and wrote on the wall."""
    west, east = 79.14, 94.86
    for n, x in enumerate((81.0, 84.0, 90.0, 93.0)):
        b.put(f"solid_bedside_{(n + 1) % 4}", lambda: d.bedside((n + 1) % 4), x + (.76 if n != 1 else -.80), 111.38, SOUTH, y)
    _hang(b, "tally", lambda: d.tally(23), west, 109.9, WEST, y + 1.75)
    _hang(b, "said", lambda: d.by_hand(("MAMÁ:", "YA NO TENGO FIEBRE"), .12, "zocalo_blue"), west, 107.6, WEST, y + 1.45)
    b.look("lee_pared", west + .15, 108.2, y + 1.6, "Leer la pared", "«Mamá: ya no tengo fiebre.»", .8)
    _hang(b, "wall_drawings", None, east, 109.2, EAST, y + 1.1)
    _hang(b, "said_east", lambda: d.by_hand(("VUELVO PRONTO",), .13, "red_light"), east, 107.6, EAST, y + 1.75)
    b.put("paper_toy", d.toy, 93.1, 110.0, 150, y + .66)
    b.look("mira_conejo", 93.1, 110.0, y + .85, "Mirar el conejo", "Lo remendaron muchas veces.", .5)
    for x, z, turn, k in ((80.6, 108.7, 190, 1), (84.5, 108.6, 170, 0), (90.6, 108.7, 30, 2)):
        b.put(f"paper_slippers_{k}", None, x, z, turn, y)
    b.put("solid_chair", None, 91.9, 108.9, 170, y)
    b.put("solid_wheelchair", None, 92.6, 106.2, -140, y)
    b.put("paper_bundle", lambda: d.bundle("CAMA 7", 7), 91.9, 108.88, 170, y + .46)
    _hang(b, "tape_0", lambda: d.tape(1.0, 0, 1.5), 86.32, 104.72, 0, y + 2.1)
    _hang(b, "tape_1", lambda: d.tape(1.0, 2, .8), 87.68, 104.72, 0, y + 2.1)
    b.put("solid_trolley", None, 84.0, 105.5, 180, y)
    _hang(b, "white_quiet", lambda: d.poster("AISLAMIENTO", ("HABLE DESDE LA PUERTA", "NO TOQUE. NO GRITE."), 1.1, .8, "amber"), 90.2, 105.03, NORTH, y + 1.25)
    b.zone.thing("in-aislamiento-chocolate", "chocolate", 90.7, 111.3, y + 1.2)


# -- the garden behind the emergency door --------------------------------------------------------------------
def garden(b):
    """The short way out: whoever went before left by it too."""
    low = b.low
    sign = lambda x, z, turn: b.put("solid_pole_meeting", d.meeting_point, x, z, turn, low(x, z))
    sign(108.2, 116.6, SOUTH)
    sign(123.2, 114.6, SOUTH)
    for x, z, turn in ((109.8, 114.2, 40), (118.6, 117.4, 110)):
        b.put("solid_cooler_0", None, x, z, turn, low(x, z))
    b.put("solid_stretcher", None, 113.4, 117.6, 68, low(113.4, 117.6))
    b.put("paper_spill_1", None, 103.6, 113.3, 0, low(103.6, 113.3) + .012)
    b.put("paper_spill_2", None, 116.0, 115.0, 50, low(116.0, 115.0) + .012)
    # Sheets that the nurses hung out behind the pavilions, and where they sat down.
    b.put("solid_pole_line", lambda: d.clothesline(), 90.4, 158.6, 10, low(90.4, 158.6))
    b.put("solid_pole_line", None, 60.2, 143.2, 84, low(60.2, 143.2))
    for x, z, turn in ((94.2, 156.6, 200), (121.6, 146.4, EAST), (26.4, 133.0, WEST), (57.0, 187.6, NORTH)):
        b.put("solid_bench", None, x, z, turn, low(x, z))
    for x, z, turn in ((121.0, 128.6, 30), (26.8, 108.6, 100), (100.6, 187.4, 80)):
        b.put("solid_stretcher", None, x, z, turn, low(x, z))
    b.put("solid_drip", None, 122.2, 128.2, 0, low(122.2, 128.2))
    b.put("solid_wheelchair", None, 88.0, 162.4, 130, low(88.0, 162.4))
    for n, (x, z) in enumerate(((122.8, 155.6), (28.4, 121.6), (68.0, 187.8), (118.4, 187.7))):
        b.put("solid_white_bin", None, x, z, 40 * n, low(x, z))


REDOUBT = (98.55, 112.0, 102.2, 114.35)      # planks that go up from the door, along the wall: x0, z0, x1, z1
RISE, RUN = .60, 2.2                         # no higher: whoever flies more than 1.4 m over the garden is stopped in the air


def redoubt(b):
    """The guards' post around the emergency door: metal sheets, and a floor of planks behind
    sandbags from which they watched the garden. Whoever comes out jumps down from it; from
    the garden it is 1 m high, and nobody gets up: a jump lifts him 0.75."""
    x0, z0, x1, z1 = REDOUBT
    y, low = b.KERB, b.low
    up = lambda xs, zs: y + RISE * b.p.np.clip((x1 - xs) / RUN, 0, 1)
    b.zone.raised.append((REDOUBT, up))
    b.put("paper_redoubt", lambda: d.ramp(RUN, RISE, x1 - x0 - RUN, z1 - z0 - .06, .08), x1, (z0 + z1) / 2 + .02, 0, y)
    # Where no bag touches the next cell of the ground by a hair: in the air he would be thrown back from it.
    b.put("solid_parapet", lambda: i.sandbags(2.36, 2, 3), x0 + .235, (z0 + z1) / 2, WEST, y + RISE)
    for n, x in enumerate((99.55, 101.70, 103.85)):
        b.put(f"solid_tin_{n % 2}", lambda: d.tin(2.15, n), x, z1 + .06, 0, y - .06)
    b.put("solid_tin_side", lambda: d.tin(2.35, 4), 104.93, (z0 + z1) / 2 + .04, 90, y - .06)
    # Its foot, from outside, and what is written on it.
    b.put("paper_warning", lambda: d.poster("NO PASE", ("SALIDA CERRADA", "ENTRE POR LA PORTADA"), 1.45, .85, "zocalo_red"), 101.4, z1 + .11, 0, y + .95)
    b.look("mira_parapeto", x0 + .235, 113.2, y + RISE + .5, "Mirar el parapeto", "Se baja de un salto. Desde afuera está muy alto.", .5)
    b.put("solid_stool", None, 100.0, 112.5, 0, y + RISE)
    b.put("paper_rations", None, 99.4, 112.35, 60, y + RISE + .014)
    b.put("paper_line_way", lambda: d.tape_arrow("yellow"), 102.7, 113.3, WEST, y + .012)
