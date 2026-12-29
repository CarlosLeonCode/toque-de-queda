"""Where everything stands around the institute, in metres of the plan: x to the right, z
down. South is up: Calle 26 runs along the south-west of the real institute, so the hills
and the university lie to the left. What the builder calls north, south, east and west are
the sides of the drawing, not those of the city.

It follows the real Instituto Nacional de Salud (notes kept by the author):
a comb of two storeys, 112 by 110 m, here 100 by 100, and behind it the second building.
Between front and avenue everything keeps its order at two thirds of its depth: `spot` tells
where something real lies here. One comes in at the right, under the roof like a wave.
Only numbers: build_instituto.py makes the place out of them, and `python3 plano.py
instituto file.png` draws them to scale.
"""


def spot(x, z):
    """From metres along the real front, and away from it, to the plan."""
    return round(23.2 + .909 * x, 1), round(84 + (.67 * z if z < 0 else z), 1)


SIZE = (0, 11, 150, 190)
EXTENT = (-72, -48, 200, 228)    # as far as there is ground to see; whole fours
ROAD = (23.5, 34)                # the carriageway beside the institute, from z to z
FENCE = 48                       # z of the fence towards Calle 26
EAST = 22                        # x of the fence towards the junction
GATE = (130, 137)                # from x to x, the way in for cars
FALLEN = (61.6, 66.9)            # where the fence lies on the ground
PAD = (47, 56.2, 7)              # the circle for helicopters: x, z, radius
CLOCK = (81.4, 54.4)
FLAG = (104.4, 54.6)
NAME = (98.6, 50.0)
TUNNEL = (139.7, 56.2)           # the middle of the one that everybody had to go through
DRIVE = (64.5, 70.5)             # the way that turns off along the front, from z to z

BAY = 4                          # from one inner wall to the next, everywhere
FRONT = (37, 84, 117, 91.6)      # the low front; its middle is the reception, open to the roof
NECK = (71, 91.6, 83, 95)
BAR = (27, 95, 127, 112)
PAVILIONS = [(39, 120, 55, 176), (69, 120, 85, 176), (99, 120, 115, 176)]
LINKS = [(45.4, 112, 48.6, 120), (75.4, 112, 78.6, 120), (105.4, 112, 108.6, 120)]         # covered below, a glass passage above
CROSS = [(55, 148.4, 69, 151.6), (85, 148.4, 99, 151.6)]
TOWERS = [(47, 181), (77, 181), (107, 181), (62, 154.6), (92, 154.6)]
WING = (27, 190.4, 127, 226.4)
LOW = [(5, 122, 21, 140), (16, 148, 32, 172), (3, 158, 12, 170)]     # the sheds beside it: white, of ribbed sheet, with a blue roof
BOOTH = (125.0, 49.4, 128.6, 53)
GLASS = (113.4, 49.0, 124.0, 53.2)                                   # where visitors showed their papers
STATION = (283, -3)              # far, behind the bridge
BRIDGE = (188, 40)
HALL = (69.3, 84.3, 84.7, 91.3)
UP, TOP = 4.6, 3.5               # how high the lower storey is, and the upper one
OPEN_0 = (47, 95.3, 107, 111.7)  # what one enters of the bar, below
OPEN_1 = (59, 95.3, 95, 111.7)   # and above
COLD = (69.3, 120.3, 84.7, 144)  # and of the middle pavilion
STAIRS = (72.75, 100.8, 3.2, 5.4)            # the middle of its front, wide, deep: one goes up towards the avenue
LOOP = [(15.6, 30), (15.6, 58), (8, 82), (-9, 97), (-29, 94), (-41, 77), (-30, 57), (-12, 45), (-6, 30)]      # the way round of the junction

box = lambda kind, r: (kind, "rect", *r)
wide = lambda kind, z0, z1: (kind, "rect", EXTENT[0], z0, EXTENT[2], z1)
GROUND = [
    # The avenue, from the far side to this one.
    wide("W", -42, -38), wide("R", -38, -29), wide("R", -17, -8), wide("W", -8, -7), wide("R", -7, 1), wide("W", 1, 2), wide("R", 2, 11),
    wide("R", *ROAD), wide("W", ROAD[1], 43.5), ("A", "rect", EXTENT[0], 35.0, 11.6, 37.5), ("A", "rect", 19.6, 35.0, EXTENT[2], 37.5),
    ("R", "way", LOOP, 7), ("R", "rect", -64, 44, -46, 228),
    # The neighbour's square and car park, and the gate.
    ("W", "rect", 150, 43.5, 200, 50), ("A", "rect", 153, 52, 200, 108), ("W", "rect", 122, 43.5, 144, FENCE + 1.4),
    ("A", "rect", GATE[0], 47, GATE[1], 190), ("A", "rect", 137, 64, 143, 150), ("A", "rect", 37, DRIVE[0], 131, DRIVE[1]), ("A", "rect", 84, 70, 112, 75.8), ("A", "rect", 20, 185, 137, 190),
    ("W", "rect", 112.4, FENCE, 130, 54.2), ("W", "rect", 137.4, FENCE + 1, 142.4, 64),
    ("W", "rect", 37, 80, 117, 85.4), ("W", "rect", 69.6, 70.4, 84, 80), ("W", "rect", 127.0, 84, 130, 185),
    *(box("W", (x0 - .5, z0, x1 + .5, z1)) for x0, z0, x1, z1 in LINKS), *(box("W", (x0, z0 - .5, x1, z1 + .5)) for x0, z0, x1, z1 in CROSS),
    *(("W", "circle", x, z, 3.9) for x, z in TOWERS),
    ("P", "circle", 32.6, 58, 6.4), ("P", "way", [(64.2, 46), (64.4, 53), (60, 60), (56, 65)], 1.4), ("P", "way", [(24.6, 72), (24.5, 96), (24.5, 118), (30, 130), (36, 150), (35.6, 172), (30, 186)], 1.3), ("P", "way", [(85, 142), (90, 138), (92, 128), (98, 116), (118, 116), (127, 112)], 1.2),
    ("P", "way", [(62, 114), (60.6, 130), (62.6, 148)], 1.1), ("W", "rect", 102.6, 112, 105.0, 114.6),
    *(box("X", r) for r in ((69, FRONT[1], 85, FRONT[3]), (37, 85.3, 69, FRONT[3]), (85, 85.3, 117, FRONT[3]), NECK, BAR, *PAVILIONS, *LOW, BOOTH, WING)),
]
TENTS = [(29.2, 57.6, 0), (36.4, 57.6, 0), (31.6, 75.4, 90)]       # x, z of the middle, and the turn
# Trees after the photos: broad ones between the carriageways, thin ones and dark ones on the
# lawn, palms by the clock.
BROAD = [(7, 17.6), (21, 15.4), (35, 18.4), (47, 15.0), (62, 18.0), (76, 14.8), (92, 18.2), (106, 15.4), (120, 18.0), (134, 14.8), (145, 18.4),
         (117.4, 59.4), (108.6, 61.2), (95.2, 61.6), (24.6, 51.4), (58.0, 51.2), (146.6, 54), (147, 70), (146.4, 86), (147, 102), (146.6, 119), (147, 136), (8, 54), (5, 66)]
THIN = [(90.6, 59.4), (87.4, 62.4), (71.6, 60.8), (55.8, 62.6), (112.0, 57.0), (100.4, 62.6), (25.0, 81.0), (121.4, 77.6)]
PALMS = [(72.4, 51.2, 2.6), (68.8, 53.4, 3.2), (92.4, 51.6, 2.4), (76.0, 45.8, .3), (109.8, 45.6, .3), (118.6, 78.6, 2.6)]
YOUNG = [(88.4, 45.7), (105.0, 45.8), (56.4, 45.6), (38.2, 45.8), (29.0, 45.4), (14, 21.6), (41.6, 21.2), (69, 21.8), (99.4, 21.4), (127.4, 21.6), (54.6, 13.4), (113, 12.9), (117.6, 72.6), (43.4, 76.6)]
TREES = [                                                 # behind and beside the building, never seen in a photo: eucalyptus come first
    (24.6, 116), (3, 118), (24, 144), (34.6, 142), (34, 178), (6, 178), (18, 180), (13, 146), (36.6, 118),
    (62, 126), (59, 138), (65.6, 140), (92, 120), (95, 134), (89, 144.4), (60, 164), (65, 172), (91, 165), (95.6, 173), (121, 122), (124, 136), (120, 150), (125, 163), (121, 176), (146.5, 158), (145.4, 172), (146, 184),
]
BLOCKED = [("TRANCÓN", 2, 28.3), ("TRANCÓN", 148, 28.3)]
WANDER = [(20, 38), (60, 28.5), (110, 39), (66, 58), (50, 67), (25, 88), (77, 79), (110, 67), (133, 90), (133, 120), (36, 150), (62, 132), (92, 140), (62, 170), (80, 187),
          (61.6, 103.4), (81.0, 103.4), (93.4, 103.4), (77.6, 125.6)]                 # the last four inside: the corridor and the lock
START = (95, 40.4)

# Only for the drawing.
ROOMS = {
    "below": [("Recepción", *HALL), ("Muestras", 47, 95.3, 59, 102), ("Farmacia", 59, 95.3, 71, 102), ("Escalera", 71, 95.3, 83, 102), ("Laboratorio 1", 83, 95.3, 95, 102), ("Laboratorio 2", 95, 95.3, 107, 102),
              ("Archivo", 47, 105, 63, 111.7), ("Registro", 63, 105, 75, 111.7), ("Guardia", 79, 105, 91, 111.7), ("Laboratorio 3", 91, 105, 107, 111.7),
              ("Esclusa", 69.3, 120.3, 84.7, 128), ("Cuarto frío", 69.3, 128, 79, 136), ("Máquinas", 69.3, 136, 84.7, 144)],
}
DRAW_ROOMS = [("below", 0, 0)]
TITLE = "El instituto, al tamaño nuevo: edificio principal de 100 x 100 m y 2 pisos. Sur arriba. Blanco: se entra. Gris: cerrado. Cruces: por donde vagarán infectados."
SHUT = "#cbb9a6"
DRAWN = [
    *(("box", SHUT, *r, "#7a4a3a") for r in (FRONT, BAR, *PAVILIONS, WING, *LOW)), ("box", "#fff7ea", *NECK, "#e7604f"), ("box", "#fff7ea", *BOOTH, "#e7604f"), ("box", "#fff7ea", 47, 95.3, 107, 111.7, "#e7604f"),
    *(("box", "#e9dfcb", *r, "#7a4a3a") for r in (*LINKS, *CROSS)), *(("box", SHUT, x - 2.6, z - 2.6, x + 2.6, z + 2.6, "#7a4a3a") for x, z in TOWERS), ("box", SHUT, *GLASS, "#7a4a3a"),
    *(("box", "#7d8a5a", x - (2.5 if not t else 4), z - (4 if not t else 2.5), x + (2.5 if not t else 4), z + (4 if not t else 2.5), "#4c5636") for x, z, t in TENTS),
    ("line", "#40414a", [(FALLEN[0], 48), (EAST, 48), (EAST, 112), (0, 112), (0, 190), (27, 190)]), ("line", "#40414a", [(FALLEN[1], 48), (GATE[0], 48)]), ("line", "#40414a", [(GATE[1], 48), (150, 48), (150, 190), (127, 190)]),
]
LABELS = [
    ("CALLE 26", 40, 29, 20), ("CALLE 26", 60, 6.5, 20), ("H", PAD[0], PAD[1], 46), ("RELOJ DE FLORES", CLOCK[0], CLOCK[1], 13), ("PORTÓN", 133.5, 45.6, 14), ("Reja caída", 64.2, 46, 13), ("CAMPAMENTO", 32.6, 63.4, 14), ("Carrera 50", 10, 74, 14), ("Entrada", 77, 81.6, 14),
    ("BLOQUE CENTRAL, 100 m", 40, 97.4, 15), ("Segundo piso abierto: x 59 a 95", 77, 93.4, 13), ("PABELLÓN A", 47, 140, 15), ("PABELLÓN B", 77, 160, 15), ("PABELLÓN C", 107, 140, 15), ("SEGUNDO EDIFICIO, 100 x 36 m, cerrado", 77, 192.6, 16),
]
