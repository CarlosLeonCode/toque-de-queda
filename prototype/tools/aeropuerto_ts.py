"""Writes src/aeropuerto.ts: how the airport is entered in the game, what its doors, its notes
and its things are. In metres of the plan of build_aeropuerto.py, which calls this at the end;
alone it needs no Blender: python3 tools/aeropuerto_ts.py"""
import os

SHIFT = (-1000, 1000)
K, APRON, SILL = .15, -4.8, -1.4
HERE = os.path.dirname(os.path.abspath(__file__))

# Lamps that still have power: the nearest one to each spot is taken.
POWERED = [("sala_a", 11, -47, "cold steady"), ("control", -19.6, -68, "cold"), ("drogueria", 50.5, -44, "cold"), ("sala_b", 22.4, -31.6, "cold steady"), ("espera", 28.5, -98, "cold steady"), ("puente", 20, -6, "warm"), ("pista_a", -20.5, -134.5, "cold steady"), ("cabina", -9, -150, "warm steady")]
DOORS = [
    (("door_sal_l", "door_sal_r"), "la puerta 5"), (("door_gate_l", "door_gate_r"), "la puerta 34"), (("door_stairs",), "la puerta a la pista"),
    (("door_passage_l", "door_passage_r"), "la puerta"), (("door_staff",), "la puerta"), (("door_radio",), "la puerta"), (("door_belts",), "la puerta"), (("door_wait_l", "door_wait_r"), "la puerta"),
]
# name: spot (x, z, height of the floor), what to do, what he says. The spots are marks of the level.
REMARKS = {
    "mira_tablero": (5, -34.6, K, 2.6, 1.6, "Mirar el tablero", "Todo cancelado en Bogotá. Menos uno: puerta 34."),
    "mira_lista": (-10.6, -67.6, K, 1.5, .8, "Leer la lista", "Los nombres tachados no volvieron a la fila de embarque."),
    "mira_dibujos": (-29.4, -74.8, K, 1.3, .8, "Mirar los dibujos", "Un avión, una casa, un perro. Alguien esperó aquí días con sus hijos."),
    "mira_radio": (33, -78.6, K, 1.0, .6, "Oír la radio", "«… pista libre hasta que amanezca. Repito: este es el último vuelo.»"),
    "mira_registro": (28.75, -77.2, K, 1.6, .9, "Leer el registro", "Siete vuelos en la semana. Los dos últimos ya no contestan."),
    "mira_cama": (29.4, -72.0, K, .4, .7, "Mirar la cama", "Bien tendida. Quien dormía aquí todavía pensaba volver."),
    "mira_turnos": (34.9, -62.5, K, 1.6, .9, "Leer los turnos", "Diez nombres en la hoja. Ocho están tachados."),
    "mira_comida": (31.85, -66.9, K, .85, .35, "Leer el papel", "Comida para dos. Alcanza para un día más."),
    "mira_ambulancia": (2.6, -3.0, 0, .8, .7, "Mirar la camilla", "La bajaron de afán. Nadie se quedó a volverla a subir."),
    "mira_mostrador": (29.0, -102.6, K, 1.2, .7, "Leer la planilla", "«Sobran sillas. Faltan los que no pasaron el control de síntomas.»"),
    "mira_puestos": (-12.8, -138.6, APRON, .8, .7, "Leer la hoja", "«Un puesto por persona sana. Sin excepciones.»"),
}
TOP, DESK = K + 1.065, K + 1.12
LOOT = [
    ("drogueria-sedante", "sedante", 52.4, TOP, -46.4, .4), ("drogueria-vendas", "vendas", 48.4, 1.53, -40.9, 1.2), ("drogueria-alcohol", "alcohol", 48.4, 1.53, -47.9, .2), ("drogueria-agua", "agua", 52.4, TOP, -45.6, .1), ("drogueria-vendas-2", "vendas", 52.4, TOP, -47.2, .7),
    ("cafe-ponque", "ponque", 52.1, K + 1.06, -31.4, .3), ("cafe-cafe", "cafe", 47.8, K + 1.07, -28.4, .9), ("cafe-agua", "agua", 47.5, K + 1.07, -33.6, 0), ("cafe-arepas", "arepas", 52.1, K + 1.06, -32.2, .5), ("cafe-botella", "botella", 47.8, K + 1.07, -29.2, .2),
    ("sala-pilas", "pilas", 8.9, DESK, -60.0, .5), ("sala-cinta", "cinta", 21.2, DESK, -60.0, 1.1), ("sala-chaqueta", "chaqueta", 2, K + .46, -23.0, .3), ("sala-revolver", "revolver", 9.6, DESK, -60.0, 1.5), ("sala-balas-rev", "balas_revolver", 10.2, DESK, -60.0, .3), ("sala-botella", "botella", 20.5, DESK, -60.0, .6),
    ("control-vendas", "vendas", -15.6, K + .77, -65.3, .2), ("control-alcohol", "alcohol", -15.6, K + .77, -69.9, .8), ("control-pistola", "pistola", -15.6, K + .77, -66.1, 1.2), ("control-balas-1", "balas_pistola", -15.6, K + .77, -66.8, .4), ("control-balas-2", "balas_pistola", -15.6, K + .77, -69.1, .9),
    ("ambulancia-sedante", "sedante", -.35, .98, -4.15, .4), ("ambulancia-vendas", "vendas", -1.0, .98, -4.05, 1.2),
    ("bandas-morral", "morral_chico", 11.6, K + .64, -64.4, .6), ("bandas-tenis", "tenis", 20.6, K + .64, -64.3, .3), ("bandas-tubo", "tubo", 25.2, K + .03, -75.4, .7), ("bandas-machete", "machete", 12.6, K + .64, -64.4, 1.4), ("bandas-botella", "botella", 19.6, K + .64, -64.3, .2), ("bandas-lata", "lata_vacia", 24.5, K + .03, -75.4, .4),
    ("personal-chocolate", "chocolate", 32.62, K + .75, -66.95, .2), ("personal-malta", "malta", 32.72, K + .75, -67.25, .1), ("personal-linterna", "linterna", 33.02, K + .75, -67.1, 1.4), ("personal-bolillo", "bolillo", 33.4, K + .75, -67.0, .9), ("personal-cinta", "cinta", 32.1, K + .75, -67.1, .3),
    ("radio-pilas", "pilas", 36.6, K + .75, -73.6, .3), ("radio-portatil", "radio_portatil", 36.6, K + .75, -74.4, 1.57), ("radio-escopeta", "escopeta_celador", 36.6, K + .75, -73.0, 1.57), ("radio-cartuchos", "cartuchos", 36.6, K + .75, -75.0, .4),
    ("espera-agua", "agua", -28.9, K + .08, -98.6, .4), ("espera-atun", "atun", 9.9, K + .03, -97.4, .9), ("espera-escopeta", "escopeta_doble", -28.0, K + .08, -98.6, 1.2), ("espera-cartuchos", "cartuchos", -27.2, K + .08, -98.6, .5), ("espera-atun-2", "atun", 10.7, K + .03, -97.4, .2),
    ("pista-vendas", "vendas", -12.8, APRON + .77, -138.2, .5), ("pista-fosforos", "fosforos", -12.8, APRON + .77, -139.1, 1.0), ("pista-balas", "balas_pistola", -12.8, APRON + .77, -137.4, .3), ("pista-cartuchos", "cartuchos", -12.8, APRON + .77, -139.8, .7), ("pista-botella", "botella", -12.0, APRON + .03, -138.6, .4),
]


def world(x, z):
    return round(x + SHIFT[0], 3), round(z + SHIFT[1], 3)


def write():
    cold, steady = ([i for i, lamp in enumerate(POWERED) if word in lamp[3]] for word in ("cold", "steady"))   # steady ones do not fail: a generator
    out = ["// Written by tools/aeropuerto_ts.py: change it there.", 'import type { ItemId } from "./items";', 'import type { LevelPlan } from "./levels";', "",
           "/** The airport after the real El Dorado, Terminal 1: the bridge of departures, a part of its hall, the control of symptoms, a waiting room and the apron with the last aircraft. */",
           "export const AEROPUERTO: LevelPlan = {", '  district: "aeropuerto",', '  files: ["aeropuerto.json", "aeropuerto.bin", "aeropuerto.walk.bin"],', '  light: "sky",', "  height: [-5.3, 17.4],"]
    spots = ", ".join("[%s, %s]" % world(x, z) for _, x, z, _ in POWERED)
    out += [f"  sky: {{ centre: [-992, 935], half: 126, chunk: 34, powered: [{spots}], cold: {cold}, candles: {steady} }},", "  late: true,", '  start: "start",', "  marks: {},",
            '  ways: [{ spot: { mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" }],', "  doors: ["]
    for parts, what in DOORS:
        out.append(f'    {{ parts: [{", ".join(chr(34) + p + chr(34) for p in parts)}], open: "Abrir {what}", close: "Cerrar {what}" }},')
    out += ["  ],", "  stores: [],", "  remarks: ["]
    for name, (_, _, floor, up, radius, words, line) in REMARKS.items():
        out.append(f'    {{ spot: {{ mark: "{name}", ahead: 0, up: {up}, radius: {radius} }}, words: "{words}", line: "{line}" }},')
    out += ["  ],", "};", "", "/** What one finds there: key, thing, metres, and how it is turned. */", "export const AEROPUERTO_LOOT: [key: string, id: ItemId, x: number, y: number, z: number, yaw: number][] = ["]
    for key, item, x, y, z, yaw in LOOT:
        wx, wz = world(x, z)
        out.append(f'  ["ae-{key}", "{item}", {wx:g}, {round(y, 3):g}, {wz:g}, {yaw:g}],')
    out += ["];", ""]
    path = os.path.join(HERE, "..", "src", "aeropuerto.ts")
    if not os.path.exists(path) or open(path).read() != "\n".join(out):   # an open page begins again when it changes
        with open(path, "w") as file:
            file.write("\n".join(out))


if __name__ == "__main__":
    write()
