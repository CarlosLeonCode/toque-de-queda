"""Plan of the fifth storey, in the axes of art/src/apartamento.py (metres, street towards -Y).

The layout follows the floor plan the user gave as reference. Drawn turned round, with the
street on top, so that flat 502 reads the same way as that reference. Run: python3 piso5.py
"""
import os
import subprocess

X0, X1, Y0, Y1 = -2.70, 4.37, -2.80, 3.10          # flat 502, clear inside
PARTY = .16                                        # wall between flats
HALLWAY = (-2.10, 11.60, 3.26, 5.14)
CORE = {"Ascensor": (5.25, 7.00, 5.30, 7.10), "Escalera": (7.18, 9.90, 5.30, 10.36), "Basuras": (10.06, 11.60, 5.30, 7.10)}

# Solid walls of a flat: x, x, y, y. Openings are simply left out.
WALLS = [
    (1.82, 1.94, Y0, .05),                                   # living room | Lucía's room
    (1.94, 2.25, -.07, .05), (3.15, X1, -.07, .05),          # Lucía's room | father's corner, with her door
    (-.52, 1.00, -.07, .05),                                 # free-standing wall between living room and passage
    (1.82, 1.94, 1.04, Y1),                                  # bathroom | father's corner
    (.59, .95, 1.04, 1.16), (1.75, 1.82, 1.04, 1.16),        # bathroom front, with its door
    (.59, .71, 1.04, Y1),                                    # bathroom | laundry and study nook
    (-.62, .59, 1.60, 1.72), (-.62, -.50, 1.72, 1.80), (-.62, -.50, 2.86, Y1),   # laundry, with folding doors
]
# The same flat with one bedroom: nothing divides it, and its door stands where the passage ends.
ONE_BEDROOM = [w for w in WALLS if w not in ((1.94, 2.25, -.07, .05), (3.15, X1, -.07, .05))]
FRONT = (-1.60, -.65)                                        # door to the hallway
WINDOWS = [(-2.28, -.48), (.55, 1.55), (2.08, 3.38)]
ROOMS = [("SALA COMEDOR", -.44, -1.25), ("COCINA", -2.08, 2.10), ("ROPAS", .05, 2.42), ("BAÑO", 1.27, 2.42)]
FURNITURE = [                                                # x, x, y, y, colour
    (-2.70, -2.15, .50, 3.02, "#c9c3b8"), (-2.70, -1.48, .05, .50, "#e9e4d8"),                 # counter, bar
    (-2.66, -2.20, .62, 1.02, "#8b8f94"), (-2.62, -2.24, 1.36, 1.82, "#b9c0c6"), (-2.70, -2.10, 2.28, 3.00, "#9aa0a6"),
    (-.45, .54, 1.12, 1.58, "#8a5a3c"), (-.42, .30, 2.45, 3.04, "#b9c0c6"), (-.42, .18, 1.80, 2.30, "#e9e4d8"),
    (1.36, 1.78, 1.24, 1.62, "#f4f4f0"), (1.18, 1.78, 1.74, 2.14, "#f4f4f0"), (.74, 1.79, 2.30, 3.07, "#cfe0e4"),
    (.30, 1.24, -2.20, -.90, "#8a5a3c"), (-1.04, -.32, -2.35, -.75, "#a7abb3"), (-2.00, -1.55, -1.95, -1.15, "#d9cfc0"), (-2.70, -2.55, -2.10, -.95, "#3a3d42"),
]

# Flat 503, three bedrooms, at the back of the tower: the same distribution, wider and deeper.
BX0, BX1, BY0, BY1 = -2.70, 5.09, 5.30, 11.90
THREE = [
    (-.27, -.15, BY0, 7.34),                                 # bedroom 3 | bathroom
    (-1.37, -1.20, 7.34, 7.46), (-.30, 0, 7.34, 7.46), (.85, 1.16, 7.34, 7.46),  # bedroom 3 and bathroom doors to the passage; closet and nook stay open
    (1.04, 1.16, BY0, 7.34), (1.16, 2.47, 6.68, 6.80),       # bathroom | laundry, laundry | study nook
    (2.35, 2.47, BY0, 5.42), (2.35, 2.47, 6.60, 6.80),       # laundry, with folding doors to the entrance
    (-1.37, -1.25, 7.46, 8.56),                              # end of the passage
    (-2.70, -1.20, 8.56, 8.68), (-.30, .95, 8.56, 8.68), (1.85, 2.47, 8.56, 8.68),  # doors of bedrooms 1 and 2
    (-.15, -.03, 8.68, BY1), (2.35, 2.47, 8.56, BY1),        # bedroom 1 | bedroom 2 | living room
]
THREE_FRONT = (2.60, 3.55)
THREE_WINDOWS = [(-2.10, -.80), (.50, 1.80), (2.88, 4.68)]   # on the back wall
SIDE_WINDOW = (5.80, 7.00)                                   # bedroom 3, on the west wall, along y
THREE_FURNITURE = [
    (4.54, 5.09, 5.38, 7.80, "#c9c3b8"), (3.87, 5.09, 7.80, 8.25, "#e9e4d8"), (4.49, 5.09, 5.40, 6.12, "#9aa0a6"),
    (4.58, 5.01, 6.50, 6.96, "#b9c0c6"), (4.59, 5.05, 7.28, 7.68, "#8b8f94"),
    (1.60, 2.30, 5.36, 5.95, "#b9c0c6"), (1.22, 1.55, 5.36, 5.95, "#e9e4d8"), (1.22, 2.30, 6.86, 7.28, "#8a5a3c"),
    (-.12, 1.01, 5.33, 6.10, "#cfe0e4"), (-.12, .48, 6.25, 6.65, "#f4f4f0"), (-.12, .30, 6.80, 7.18, "#f4f4f0"),
    (2.60, 3.45, 8.85, 9.75, "#8a5a3c"), (2.55, 3.25, 10.15, 11.65, "#a7abb3"), (4.94, 5.09, 10.20, 11.40, "#3a3d42"), (3.75, 4.20, 10.50, 11.20, "#d9cfc0"),
    (-2.67, -.90, 9.95, 11.45, "#c49a6c"), (.02, .95, 9.85, 11.75, "#7fa08a"), (-2.67, -.75, 5.36, 6.26, "#7d8fb0"), (-2.68, -1.45, 7.52, 8.05, "#8a5a3c"),
]
BED, KID = (2.42, 4.34, 2.05, 3.02), (3.42, 4.34, -2.40, -.50)
S, M = 96, 70


def draw():
    out = []
    w, h = (11.80 - -2.92) * S + 2 * M, (12.10 + 3.00) * S + 2 * M + 30
    px, py = lambda x: M + (11.80 - x) * S, lambda y: M + 40 + (y + 3.00) * S      # turned round: street on top

    def rect(a, b, c, d, fill, extra=""):
        out.append(f'<rect x="{px(max(a, b)):.1f}" y="{py(min(c, d)):.1f}" width="{abs(b - a) * S:.1f}" height="{abs(d - c) * S:.1f}" fill="{fill}" {extra}/>')

    def label(t, x, y, size=17, fill="#22252a", weight=700):
        for i, row in enumerate(t.split("|")):
            out.append(f'<text x="{px(x):.1f}" y="{py(y) + i * size * 1.15:.1f}" font-family="Helvetica" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="middle" stroke="#ffffff" stroke-width="4" stroke-linejoin="round" paint-order="stroke">{row}</text>')

    def flat(fx, fy, walls, name, tone, special, stuff):
        def r(a, b, c, d, fill, extra=""):
            rect(fx(a), fx(b), fy(c), fy(d), fill, extra)
        r(X0, X1, Y0, Y1, tone)
        r(X0, -1.48, .05, Y1, "#e6d3ae"); r(.71, 1.82, 1.16, Y1, "#dfe7ea"); r(-.50, .59, 1.72, Y1, "#dfe7ea")
        for a, b, c, d, colour in FURNITURE + stuff:
            r(a, b, c, d, colour, 'rx="5" stroke="#5a5148" stroke-width="1"')
        for wall in walls:
            r(*wall, "#2f3236")
        r(*FRONT, Y1, Y1 + .16, "#f6e7b0")
        for a, b in WINDOWS:
            r(a, b, Y0 - .20, Y0, "#9fd3ea", 'stroke="#2f3236" stroke-width="2"')
        for t, x, y in ROOMS + special:
            label(t, fx(x), fy(y))
        label(name, fx(-.98), fy(-.10), 30, "#b3261e")

    rect(-2.92, 11.80, -3.00, 12.10, "#2f3236")
    rect(*HALLWAY, "#e3c58a")
    flat(lambda x: x, lambda y: y, WALLS, "502", "#d9cdbd", [("CUARTO DE LUCÍA", 3.02, -1.55), ("RINCÓN DEL PAPÁ", 3.15, 1.55)],
         [(*BED, "#7d8fb0"), (*KID, "#e3a7b4"), (2.25, 3.15, -.07, .05, "#f2c230")])
    flat(lambda x: 8.90 - x, lambda y: y, ONE_BEDROOM, "501", "#cfd8c8", [("ALCOBA", 3.10, -1.55), ("VESTIER", 3.15, 2.30)],
         [(2.42, 4.34, -2.30, -.75, "#b48a9a"), (3.75, 4.34, .60, 3.00, "#8a5a3c"), (2.42, 3.70, 2.55, 3.06, "#8a5a3c"), (1.82, 1.94, .05, 1.04, "#f6e7b0")])
    rect(BX0, BX1, BY0, BY1, "#d3cbdc")
    rect(3.87, BX1, BY0, 8.25, "#e6d3ae"); rect(-.15, 1.04, BY0, 7.34, "#dfe7ea"); rect(1.16, 2.35, BY0, 6.68, "#dfe7ea")
    for a, b, c, d, colour in THREE_FURNITURE:
        rect(a, b, c, d, colour, 'rx="5" stroke="#5a5148" stroke-width="1"')
    for wall in THREE:
        rect(*wall, "#2f3236")
    rect(*THREE_FRONT, BY0 - .16, BY0, "#f6e7b0")
    for a, b in THREE_WINDOWS:
        rect(a, b, BY1, BY1 + .20, "#9fd3ea", 'stroke="#2f3236" stroke-width="2"')
    rect(-2.92, BX0, *SIDE_WINDOW, "#9fd3ea", 'stroke="#2f3236" stroke-width="2"')
    for t, x, y in (("SALA COMEDOR", 3.75, 9.95), ("COCINA", 4.45, 7.05), ("ROPAS", 1.75, 6.25), ("BAÑO", .62, 6.35), ("ALCOBA 1", -1.55, 9.45), ("ALCOBA 2", 1.35, 9.45), ("ALCOBA 3", -1.55, 6.75)):
        label(t, x, y)
    label("503", 3.20, 7.95, 30, "#b3261e")
    for name, (a, b, c, d) in CORE.items():
        rect(a, b, c, d, "#c4c8cc")
        label(name.upper(), (a + b) / 2, (c + d) / 2)
    label("PASILLO DEL PISO 5", 4.75, 4.27, 20)
    out.append(f'<text x="{w / 2}" y="44" font-family="Helvetica" font-size="22" font-weight="700" fill="#22252a" text-anchor="middle">CALLE DE LA CANDELARIA</text>')
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}" height="{h:.0f}"><rect width="100%" height="100%" fill="#ffffff"/>{"".join(out)}</svg>'


here = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(here, "piso5.svg"), "w") as f:
    f.write(draw())
subprocess.run(["rsvg-convert", "-o", os.path.join(here, "piso5.png"), os.path.join(here, "piso5.svg")], check=True)
