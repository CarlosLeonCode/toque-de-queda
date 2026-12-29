"""How the father holds, aims, fires and loads the guns of armas.glb: more clips for padre.py, at 60 fps.

Only the spine and what is above it moves here, so that every clip can go over the legs of another.
The gun is placed first, by the grip of the right hand, and the arms find it. The left hand is sent
to places of the gun or of his belt. MOVES says how far each part of the gun is open at every moment;
the hands go with it.
"""
import math

from mathutils import Matrix, Vector

import golpes
import padre
from gestos import IDLE
from golpes import Fighter
from lucha import SKIN, track
from padre import SIDES, Y, joint, rot, smooth, swell, wave

V = Vector
UP = V((0, 0, 1))
# Of each gun, as armas.py models it (+X barrel, +Y left, +Z up): the right hand's place, how steep the handle
# is for it, and how far the hand lies turned about the handle, from below towards his left.
REVOLVER, PISTOLA = ((-.036, 0, -.074), 70, 0), ((-.060, 0, -.072), 74, 0)
BOMBA, DOBLE = ((-.152, 0, -.038), 35, 30), ((-.158, 0, -.036), 35, 30)
FORE = .350                                 # the left hand on both shotguns, ahead of the right one
BELT = V((.140, -.185, .950)), V((-.45, .88, -.10)), V((-.10, -.15, -1)), V((.80, .45, -.40))
PINCH = (.122, .036, .036), 25              # what the left fingers hold: along the hand, towards the thumb, out of the palm; and how far it leans


def gun(kind, spot, barrel, up=UP):
    """From the space of the gun, as it is held, to the world."""
    x = V(barrel).normalized()
    z = (V(up) - x * V(up).dot(x)).normalized()
    return Matrix.Translation(V(spot)) @ Matrix((x, z.cross(x), z)).transposed().to_4x4() @ Matrix.Translation(-V(kind[0]))


def fist_of(kind):
    """In the space of a gun, what comes to agarre_r: <name>_fist_r of armas.glb."""
    at, steep, rolled = kind
    return Matrix.Translation(V(at)) @ Matrix.Rotation(math.radians(-steep), 4, "Y") @ Matrix.Rotation(math.radians(rolled), 4, "X")


def held_by(pose, kind, g, pole, shrug):
    """The right arm to the grip of a gun that is already in its place."""
    m = g @ fist_of(kind)
    pose.wield("r", m.translation, m.to_3x3().col[0], pole, shrug, knuckles=-m.to_3x3().col[2])


def fingers_socket():
    """What the left fingers hold, as a place on the resting figure: +X where it looks, its end at the origin."""
    (ahead, thumb, out), lean = PINCH
    d, n, up = golpes.rest_of("l")
    a = math.radians(lean)
    x, y = d * math.cos(a) - n * math.sin(a), d * math.sin(a) + n * math.cos(a)
    return Matrix.Translation(joint("hand.l") + d * ahead + n * out + up * thumb) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()


def left_to(pose, spot, palm, fingers, pole, depth=SKIN, line=.85, shrug=2):
    pose.lay("l", spot, pole, palm, fingers, line, depth, shrug)


def pinched(tip, along, palm):
    """Where the left hand has to be for what its fingers hold to have its end at `tip`, looking `along`."""
    (ahead, thumb, out), lean = PINCH
    along, a = V(along).normalized(), math.radians(lean)
    side = (V(palm) - along * V(palm).dot(along)).normalized()
    h, n = along * math.cos(a) + side * math.sin(a), side * math.cos(a) - along * math.sin(a)
    middle = V(tip) - h * (ahead - .0672) - n * (out - SKIN) + h.cross(n) * thumb
    return middle, n, h


def fore(g, at=FORE, kind=BOMBA, under=.030, drop=0.0):
    """The left hand under the fore-end, `at` metres ahead of the right one."""
    m = g.to_3x3()
    x, y, z = m.col[0], m.col[1], m.col[2]
    spot = g @ (V(kind[0]) + V((at, 0, .006 - drop)))
    return spot, z - y * .25, x * .67 - y * .74, V((.55, .10, -.95)), SKIN + under


def reach(f, keys):
    """The left hand through places that may be moving: (frame, place) pairs, place = (spot, palm, fingers, pole, depth)."""
    for (f0, a), (f1, b) in zip(keys, keys[1:]):
        if f <= f1:
            u = smooth(f0, f1, f)
            mixed = [p.lerp(q, u) if isinstance(p, Vector) else p + (q - p) * u for p, q in zip(a, b)]
            # Between two places the hand goes round and not straight through whatever is there.
            mixed[0] = mixed[0] + V((.25, -.55, -.10)) * (.22 * (a[0] - b[0]).length * math.sin(math.pi * u))
            return mixed
    return keys[-1][1]


def place(spot, palm, fingers, pole, depth=SKIN):
    return V(spot), V(palm).normalized(), V(fingers).normalized(), V(pole).normalized(), depth


GUARD = place((.200, -.300, 1.020), (-.75, .15, -.60), (-.35, -.90, .10), (.75, .45, -.60))        # the left arm when the torch is not in it
AT_BELT = place(*BELT)


def stand(c):
    pose = Fighter()
    pose.body({k: c[k] for k in ("spine", "chest", "neck", "head")})
    return pose


def moved(clip, part, f):
    """How far a part is open at a frame: straight lines between the pairs of MOVES."""
    rows = MOVES[clip][part]
    for (f0, a), (f1, b) in zip(rows, rows[1:]):
        if f <= f1:
            return a + (b - a) * min(1, max(0, (f - f0) / (f1 - f0)))
    return rows[-1][1]


# -- one hand: revolver and pistol -------------------------------------------------------------
ARMA = {
    "lista": dict(spine=(2, -2, 0), chest=(4, -4, 0), neck=(4, -1, 0), head=(3, 0, 0), g=(-.175, -.330, 1.085), b=(.10, -.86, -.48), u=(0, 0, 1), er=(-.62, .62, -.48), sr=(3,)),
    "apunta": dict(spine=(4, -8, 0), chest=(6, -16, 0), neck=(5, -6, -2), head=(3, 0, -5), g=(-.052, -.565, 1.520), b=(.0, -1, .0), u=(0, 0, 1), er=(-.72, .10, -.68), sr=(7,)),
}


def one_hand(c, breath=0.0):
    pose = stand(c)
    pose.hips = pose.hips.copy()
    g = gun(PISTOLA, c["g"] + V((0, 0, breath)), c["b"], c["u"])
    held_by(pose, PISTOLA, g, c["er"], c["sr"])
    return pose, g


def steady(name, make, extra):
    """A pose that breathes, as a loop."""
    def clip(t):
        breath, slow = swell(t * 2), wave(t)
        c = {k: V(v) if len(v) > 1 else v[0] for k, v in name.items()}
        c["chest"] = c["chest"] + V((-1.0 * breath, .5 * slow, 0))
        c["g"] = c["g"] + V((.0022 * slow, 0, extra * breath))
        return make(c)
    return clip


def arma(c):
    pose, _ = one_hand(c)
    left_to(pose, *GUARD, line=.6)
    return pose


def keys_of(state, **more):
    return dict({k: tuple(v) for k, v in state.items()}, **more)


DISPARA = {"frames": 18}


def arma_dispara(t):
    """Two frames up and back, the rest of the clip down again."""
    f = t * DISPARA["frames"]
    a = ARMA["apunta"]
    c = track(f, {0: keys_of(a), 2: keys_of(a, chest=(4, -13, 0), spine=(3, -7, 0), head=(1, 0, -5), g=(-.055, -.528, 1.552), b=(.015, -1, .30), sr=(9,)), 5: keys_of(a, chest=(4.4, -14, 0), g=(-.055, -.538, 1.545), b=(.010, -1, .20), sr=(9,)), DISPARA["frames"]: keys_of(a)})
    return arma(c)


# The gun before his chest: breech down to eject, up to load.
ABIERTO = dict(spine=(5, 0, 0), chest=(9, 0, 0), neck=(16, -1, 0), head=(23, -3, 0), g=(-.075, -.340, 1.170), b=(-.06, -.76, -.62), u=(0, -.62, .78), er=(-.75, .35, -.56), sr=(3,))


def chamber(g):
    """Behind the open cylinder, at its upper chamber."""
    m = g.to_3x3()
    return g @ V((-.010, .035, -.024)), m.col[0], -m.col[1] * .75 - m.col[2] * .45


def bullet_at(g, back):
    tip, x, palm = chamber(g)
    spot, n, h = pinched(tip - x * back, x, palm)
    return spot, n, h, V((.80, .30, -.52)), SKIN


def drum_side(g, opened):
    """The left palm against the cylinder, which it pushes out from the other side and shuts from this one."""
    m = g.to_3x3()
    x, y, z = m.col[0], m.col[1], m.col[2]
    return g @ V((.020, .024 + .045 * opened, -.020 - .018 * opened)), -y, x * .55 + z * .55 - y * .15, V((.85, .30, -.45)), SKIN


ABRE = {"frames": 36}
BALA = {"frames": 36}
CIERRA = {"frames": 30}


def one_revolver(c):
    pose = stand(c)
    g = gun(REVOLVER, c["g"], c["b"], c["u"])
    held_by(pose, REVOLVER, g, c["er"], c["sr"])
    return pose, g


def as_revolver(state):
    return keys_of(state)


def revolver_abre(t):
    """The cylinder out, the muzzle up so that the empties fall, and the muzzle down to load."""
    f = t * ABRE["frames"]
    high = keys_of(ABIERTO, g=(-.080, -.330, 1.200), b=(.10, -.55, .83), u=(.10, .80, .55), head=(16, -3, 0))
    c = track(f, {0: keys_of(ARMA["lista"]), 11: keys_of(ABIERTO, b=(.12, -.95, .28), u=(0, 0, 1), g=(-.085, -.340, 1.185), head=(18, -3, 0)), 21: high, 25: dict(high, g=(-.080, -.330, 1.180)), ABRE["frames"]: keys_of(ABIERTO)})
    pose, g = one_revolver(c)
    out = moved("revolver_abre", "revolver_crane", f) / 105
    m = g.to_3x3()
    rod = (g @ V((.085, .040, -.040)), -m.col[0], V((-.80, -.10, .60)), V((.85, .10, -.50)), SKIN)
    left_to(pose, *reach(f, [(0, GUARD), (9, drum_side(g, out)), (15, drum_side(g, out)), (21, rod), (25, (rod[0] - m.col[0] * .012, *rod[1:])), (ABRE["frames"], bullet_at(g, 0))]))
    return pose


def revolver_bala(t):
    """One round: from the chamber to the belt and back. It begins and ends with the fingers on the round that went in."""
    f = t * BALA["frames"]
    nod = math.sin(math.pi * t) ** 2
    c = track(f, {0: keys_of(ABIERTO), 16: keys_of(ABIERTO, head=(27, -9, 2), chest=(9, -2, 1)), BALA["frames"]: keys_of(ABIERTO)})
    pose, g = one_revolver(c)
    left_to(pose, *reach(f, [(0, bullet_at(g, 0)), (3, bullet_at(g, .012)), (14, AT_BELT), (18, AT_BELT), (30, bullet_at(g, .036)), (BALA["frames"], bullet_at(g, 0))]))
    return pose


def revolver_cierra(t):
    f = t * CIERRA["frames"]
    c = track(f, {0: keys_of(ABIERTO), 9: keys_of(ABIERTO, b=(.12, -.96, -.18), u=(-.10, 0, 1), g=(-.085, -.345, 1.165), head=(16, -3, 0)), CIERRA["frames"]: keys_of(ARMA["lista"])})
    pose, g = one_revolver(c)
    out = moved("revolver_cierra", "revolver_crane", f) / 105
    left_to(pose, *reach(f, [(0, bullet_at(g, 0)), (6, drum_side(g, out)), (12, drum_side(g, out)), (CIERRA["frames"], GUARD)]))
    return pose


RECARGA = {"frames": 96}


def magazine_at(g, out):
    """The left hand under the magazine, `out` metres from its place."""
    m = g.to_3x3()
    down = (m.col[0] * -.279 + m.col[2] * -.960).normalized()
    spot, n, h = pinched(g @ V((-.0745, 0, -.121)) + down * (out + .004), -down, -m.col[1])
    return spot, n, h, V((.75, .30, -.60)), SKIN


def magazine_place():
    """In the space of the pistol, what comes to the left fingers when they hold the magazine by its foot."""
    x = V((.279, 0, .960)).normalized()
    y = V((0, -1, 0))
    return Matrix.Translation((-.0745, 0, -.121)) @ Matrix((x, y, x.cross(y))).transposed().to_4x4()


def slide_at(g, back):
    """The left hand over the rear of the slide."""
    m = g.to_3x3()
    x, y, z = m.col[0], m.col[1], m.col[2]
    return g @ V((-.052 - back, 0, .010)), -z * .75 - y * .55, -y * .85 + x * .35 + z * .05, V((.80, -.10, -.35)), SKIN + .014


def pistola_recarga(t):
    f, end = t * RECARGA["frames"], RECARGA["frames"]
    up = keys_of(ABIERTO, g=(-.095, -.345, 1.215), b=(.22, -.92, .30), u=(-.30, .10, .95), chest=(6, -2, 0), neck=(11, -2, 0), head=(16, -4, 0))
    look = dict(up, head=(24, -12, 3), neck=(15, -6, 0))
    rack = dict(up, g=(-.090, -.355, 1.225), b=(.30, -.95, .05), u=(-.12, 0, 1), head=(13, -3, 0))
    c = track(f, {0: keys_of(ARMA["lista"]), 12: up, 28: look, 44: up, 50: dict(up, g=(-.095, -.345, 1.228)), 62: rack, 70: dict(rack, g=(-.095, -.368, 1.225)), 76: rack, end: keys_of(ARMA["lista"])})
    pose, g = one_hand(c)
    out, back = moved("pistola_recarga", "pistola_magazine", f), moved("pistola_recarga", "pistola_slide", f)
    left_to(pose, *reach(f, [(0, GUARD), (22, AT_BELT), (28, AT_BELT), (43, magazine_at(g, out)), (52, magazine_at(g, out)), (62, slide_at(g, 0)), (71, slide_at(g, back)), (76, slide_at(g, .030)), (end, GUARD)]))
    return pose


# -- two hands: the shotguns -----------------------------------------------------------------------
LARGA = {
    "lista": dict(spine=(3, 11, 0), chest=(5, 23, 0), neck=(4, 10, 0), head=(3, 2, 0), g=(-.140, -.225, 1.110), b=(.36, -.86, -.32), u=(-.10, 0, 1), er=(-.80, .55, -.22), sr=(4,), l=(FORE,)),
    "apunta": dict(spine=(6, 25, -1), chest=(9, 47, -2), neck=(10, 24, -5), head=(8, 4, -13), g=(-.098, -.288, 1.452), b=(.0, -1, .0), u=(0, 0, 1), er=(-.75, -.05, -.62), sr=(8,), l=(FORE,)),
}


def two_hands(c):
    pose = stand(c)
    g = gun(BOMBA, c["g"], c["b"], c["u"])
    held_by(pose, BOMBA, g, c["er"], c["sr"])
    return pose, g


def larga(c):
    pose, g = two_hands(c)
    left_to(pose, *fore(g, c["l"]), shrug=4)
    return pose


ESTALLA, CORRE, CARTUCHO, DOBLE_RECARGA = ({"frames": n} for n in (24, 30, 42, 132))


def larga_dispara(t):
    """The shoulder takes it and the muzzle climbs."""
    f, a = t * ESTALLA["frames"], LARGA["apunta"]
    c = track(f, {0: keys_of(a), 3: keys_of(a, spine=(1, 27, -1), chest=(1, 52, -2), neck=(5, 26, -5), head=(4, 5, -12), g=(-.102, -.252, 1.462), b=(.01, -1, .15), sr=(10,)), 8: keys_of(a, spine=(3, 26, -1), chest=(4, 50, -2), neck=(7, 25, -5), head=(5, 5, -13), g=(-.100, -.266, 1.458), b=(.01, -1, .08), sr=(9,)), ESTALLA["frames"]: keys_of(a)})
    return larga(c)


def bomba_corre(t):
    """Back and forward again without taking it from the shoulder."""
    f, a = t * CORRE["frames"], LARGA["apunta"]
    c = track(f, {0: keys_of(a), 11: keys_of(a, g=(-.100, -.284, 1.438), b=(.02, -1, .07), chest=(7, 45, -2)), 21: keys_of(a, g=(-.098, -.294, 1.450), b=(0, -1, -.01)), CORRE["frames"]: keys_of(a)})
    c["l"] = FORE - moved("bomba_corre", "escopeta_celador_pump", f)
    return larga(c)


CARGA = dict(spine=(5, 9, 0), chest=(9, 18, 0), neck=(15, 6, 0), head=(22, -4, 0), g=(-.150, -.225, 1.135), b=(.34, -.93, .10), u=(-.62, -.10, .78), er=(-.80, .55, -.25), sr=(4,))


def port(g, back):
    """Under the receiver, where the shells go in."""
    m = g.to_3x3()
    x, y, z = m.col[0], m.col[1], m.col[2]
    way = (x * .92 + z * .39).normalized()
    spot, n, h = pinched(g @ V((.030, 0, -.048)) - way * back, way, z - y * .5)
    return spot, n, h, V((.80, .10, -.60)), SKIN


def bomba_cartucho(t):
    """One shell: from the port to the belt and back. It begins and ends with the thumb in the port."""
    f = t * CARTUCHO["frames"]
    c = track(f, {0: keys_of(CARGA), 18: keys_of(CARGA, head=(26, -10, 2), chest=(9, 10, 1)), CARTUCHO["frames"]: keys_of(CARGA)})
    pose, g = two_hands(c)
    left_to(pose, *reach(f, [(0, port(g, 0)), (4, port(g, .020)), (17, AT_BELT), (21, AT_BELT), (35, port(g, .062)), (CARTUCHO["frames"], port(g, 0))]))
    return pose


def tipped(g, angle):
    """The space of the barrels of the double one, tipped so many degrees."""
    pivot = V((.038, 0, -.026))
    return g @ Matrix.Translation(pivot) @ Matrix.Rotation(math.radians(angle), 4, "Y") @ Matrix.Translation(-pivot)


def breech(g, angle, side, back):
    m = tipped(g, angle)
    x, y, z = (m.to_3x3().col[n] for n in range(3))
    spot, n, h = pinched(m @ V((-.004, .015 * side, .002)) - x * back, x, -y * .45 - z * .85)
    return spot, n, h, V((.88, .10, -.30)), SKIN


def doble_recarga(t):
    """It breaks open over the left hand; two shells, one after the other; and it shuts with a swing."""
    f, end = t * DOBLE_RECARGA["frames"], DOBLE_RECARGA["frames"]
    ready = keys_of({k: v for k, v in LARGA["lista"].items() if k != "l"})
    level = keys_of(CARGA, spine=(5, 11, 0), chest=(9, 23, 0), neck=(15, 9, 0), b=(.06, -1, -.05), u=(-.12, 0, 1), g=(-.120, -.250, 1.115))
    down = dict(level, b=(.02, -1, .06), g=(-.115, -.255, 1.100))
    c = track(f, {0: ready, 14: level, 26: down, 44: dict(down, head=(26, -10, 2)), 62: down, 92: down, 98: dict(down, b=(.04, -1, -.04), g=(-.118, -.245, 1.098)), 106: dict(level, g=(-.122, -.250, 1.135), head=(12, -3, 0)), end: ready})
    pose = stand(c)
    g = gun(DOBLE, c["g"], c["b"], c["u"])
    held_by(pose, DOBLE, g, c["er"], c["sr"])
    angle = moved("doble_recarga", "escopeta_doble_barrels", f)
    on = fore(tipped(g, angle), FORE - .010, DOBLE)
    left_to(pose, *reach(f, [(0, on), (28, on), (44, AT_BELT), (49, AT_BELT), (62, breech(g, angle, 1, .062)), (66, breech(g, angle, 1, 0)), (70, breech(g, angle, 1, .040)), (75, breech(g, angle, -1, .062)), (79, breech(g, angle, -1, 0)), (92, on), (end, on)]), shrug=4)
    return pose


CLIPS = {
    "arma_lista": (180, steady(ARMA["lista"], arma, .003)), "arma_apunta": (180, steady(ARMA["apunta"], arma, .0025)), "arma_dispara": (DISPARA["frames"], arma_dispara),
    "revolver_abre": (ABRE["frames"], revolver_abre), "revolver_bala": (BALA["frames"], revolver_bala), "revolver_cierra": (CIERRA["frames"], revolver_cierra), "pistola_recarga": (RECARGA["frames"], pistola_recarga),
    "larga_lista": (180, steady(LARGA["lista"], larga, .003)), "larga_apunta": (180, steady(LARGA["apunta"], larga, .0025)), "larga_dispara": (ESTALLA["frames"], larga_dispara),
    "bomba_corre": (CORRE["frames"], bomba_corre), "bomba_cartucho": (CARTUCHO["frames"], bomba_cartucho), "doble_recarga": (DOBLE_RECARGA["frames"], doble_recarga),
}
LOOPS = ("arma_lista", "arma_apunta", "larga_lista", "larga_apunta", "revolver_bala", "bomba_cartucho")
# How far each part of a gun is open: (frame, degrees or metres as in armas.py), straight lines between them.
MOVES = {
    "arma_dispara": {"pistola_slide": [(0, 0), (1, .036), (3, .036), (5, 0)], "revolver_hammer": [(0, 42), (1, 0)]},
    "revolver_abre": {"revolver_crane": [(0, 0), (9, 0), (15, 105)]},
    "revolver_bala": {"revolver_crane": [(0, 105), (36, 105)], "revolver_cylinder": [(0, 0), (4, 0), (12, 60)]},
    "revolver_cierra": {"revolver_crane": [(0, 105), (5, 105), (11, 0)]},
    "pistola_recarga": {"pistola_magazine": [(0, 0), (12, 0), (19, .10), (42, .10), (49, 0)], "pistola_slide": [(0, 0), (63, 0), (70, .036), (72, .036), (74, 0)]},
    "bomba_corre": {"escopeta_celador_pump": [(0, 0), (3, 0), (11, .095), (14, .095), (22, 0)]},
    "doble_recarga": {"escopeta_doble_barrels": [(0, 0), (15, 0), (26, 38), (94, 38), (103, 0)]},
}
# When something appears in the left fingers, when it goes in, and what falls.
WHEN = {
    "revolver_abre": {"empties": 22}, "revolver_bala": {"take": 16, "in": 35}, "pistola_recarga": {"drop": 19, "take": 25, "meets": 43, "in": 49},
    "bomba_cartucho": {"take": 19, "in": 41}, "doble_recarga": {"empties": 25, "take": 47, "in": 66, "in2": 79},
}


def in_fingers():
    """For each loose thing, in its own space of armas.glb (Z up): what comes to dedos_l when the left hand has it."""
    nose = {"bala_suelta": (.0160, .0070), "cartucho_suelto": (.0330, .0120)}        # half its length and how high its middle lies
    out = {name: Matrix.Translation((half, 0, high)) for name, (half, high) in nose.items()}
    out["pistola_magazine"] = Matrix.Rotation(math.radians(-90), 4, "X") @ magazine_place().to_3x3().to_4x4()
    return out


def notes():
    """What the game reads in clip.userData: seconds, and how far each part of the gun is open at every moment."""
    t = lambda frame: round(frame / padre.FPS, 4)
    out = {}
    for name, (frames, _) in CLIPS.items():
        out[name] = {"seconds": t(frames), "loop": name in LOOPS, "layer": "upper"}
        if name in MOVES:
            out[name]["parts"] = {part: [[t(f), v] for f, v in rows] for part, rows in MOVES[name].items()}
        if name in WHEN:
            out[name]["when"] = {key: t(f) for key, f in WHEN[name].items()}
    return out
