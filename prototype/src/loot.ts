import type { ItemId, StoreId } from "./items";
import type { Thing } from "./things";
import { AEROPUERTO_LOOT } from "./aeropuerto";
import { INSTITUTO_LOOT } from "./instituto";

/** What lies in each level at the start, as key, item, x, y, z and yaw: metres
 *  in the street's space, already settled on whatever is under it. Saves know every
 *  thing by its key, so a key never changes and is never used again. */
type Placed = [key: string, id: ItemId, x: number, y: number, z: number, yaw: number];

const STREET: Placed[] = [
  // The shop with the striped awning, on the way to the square. What lies in the
  // houses is on the `spot_*` of their models.
  ["tienda-1", "frijoles", -6.46, 0.612, -15.67, 1.44],
  ["tienda-2", "arroz", -6.89, 1.842, -15.05, 1.38],
  ["tienda-3", "panela", -5.15, 1.074, -14.97, 1.52],
  ["tienda-4", "cafe", -8.35, 0.982, -16.17, 1.40],
  ["tienda-5", "fosforos", -8.45, 0.705, -12.55, 1.36],
  ["tienda-6", "casete_cumbia", -5.40, 0.866, -17.63, 0.02],
  ["tienda-7", "leche_polvo", -6.48, 1.002, -12.47, 1.59],
  // Víveres, behind the start.
  ["viveres-1", "atun", -6.46, 0.612, 3.93, 1.52],
  ["viveres-2", "atun", -6.48, 1.002, 7.13, 1.78],
  ["viveres-3", "agua", -5.15, 1.074, 4.63, 1.72],
  ["viveres-4", "chocolate", -8.35, 0.982, 3.43, 1.70],
  ["viveres-5", "velas", -5.40, 0.866, 1.97, 1.43],
  ["viveres-6", "cerveza_lotter", -6.89, 1.842, 4.55, -1.66],
  ["viveres-7", "platano", -5.29, 0.556, 5.06, -1.66],
  // The ochre shop, across from Víveres (shifted north with ocre: dz = -2.30).
  ["norte2-2", "linterna", 5.15, 1.074, 10.12, -1.55],
  ["ocre-2", "cinta", 5.29, 0.556, 9.69, -1.68],
  ["ocre-3", "pilas", 6.48, 1.002, 7.62, -1.73],
  ["ocre-4", "arroz", 8.35, 0.982, 11.32, -1.76],
  ["ocre-5", "cerveza_lotter", 6.89, 1.842, 10.20, 1.69],
  ["ocre-6", "ponque", 6.46, 0.612, 10.82, -1.45],
  // The bakery with the half-closed shutter: only crouching.
  ["panaderia-1", "arepas", -5.17, 1.074, -20.35, 1.43],
  ["panaderia-2", "chocolate", -7.71, 0.982, -18.85, 1.78],
  ["panaderia-3", "cafe", -10.34, 0.982, -22.13, 1.73],
  ["panaderia-4", "agua", -4.27, 0.864, -21.86, 1.72],
  ["panaderia-5", "huevos", -5.21, 0.556, -19.94, 3.02],
  // Two shops on the far side of the square.
  ["norte-1", "vendas", -6.80, 0.705, -41.95, 0.15],
  ["norte-2", "alcohol", -3.68, 0.612, -39.96, -0.15],
  ["norte-3", "velas", -4.81, 0.556, -38.79, -0.09],
  ["norte-4", "velas", -4.38, 1.074, -38.65, 0.06],
  ["norte-5", "aceite", -4.30, 1.842, -40.39, -0.12],
  ["norte2-1", "frijoles", 0.32, 1.002, -39.98, 0.11],
  ["ocre-1", "agua", 0.40, 0.705, -41.95, 0.17],
  ["norte2-3", "atun", 2.90, 1.842, -40.39, 0.19],
  ["norte2-4", "vendas", 2.82, 1.074, -38.65, -0.20],
  ["norte2-5", "chicharron", 4.02, 0.982, -41.85, -0.13],
  // Another shutter to crouch under, at the corner of the square.
  ["panaderia2-1", "arepas", 8.27, 1.345, -44.72, 0.05],
  ["panaderia2-2", "panela", 6.70, 0.982, -41.21, 0.08],
  ["panaderia2-3", "agua", 6.64, 3.385, -40.63, 0.00],
  // The shop at the east end of the square (shifted with EAST_X: dx = +1.20).
  ["oriente-1", "cuchillo", 23.30, 0.982, -27.23, -1.73],
  ["oriente-2", "vendas", 21.41, 0.612, -27.73, -1.58],
  ["oriente-3", "pilas", 20.10, 1.074, -28.43, -1.77],
  ["oriente-4", "arroz", 20.35, 0.866, -25.77, -1.36],
  ["oriente-5", "papa", 20.24, 0.556, -28.86, 1.48],
  ["oriente-6", "malta", 21.43, 1.002, -30.93, -1.66],
  // Behind the last shutter, in the corner nobody sees from the street: the big backpack.
  ["panaderia3-1", "morral_grande", 15.16, 0.124, -12.63, 3.32],
  ["panaderia3-2", "fosforos", 15.41, 3.385, -15.37, 3.16],
  // The bakery west of the square.
  ["panaderia5-1", "harina_maiz", -16.71, 0.124, -43.37, 2.60],
  ["panaderia5-2", "ponque", -15.40, 1.074, -38.67, 1.47],
  ["panaderia5-3", "pilas", -16.96, 3.385, -40.63, 1.47],
  // What fell from the arepa cart.
  ["carrito-1", "arepas", 0.95, -0.014, -3.90, 0.35],
  ["carrito-2", "fosforos", 0.10, -0.043, -5.25, 1.05],
  ["carrito-3", "botella", 2.67, 0.149, -5.75, 0.00],
  ["carrito-4", "mazorca", 0.75, -0.022, -4.54, 0.55],
  // On and beside the crates.
  ["cajones-1", "panela", 3.35, 0.147, -5.92, -1.22],
  ["cajones-2", "papa", 2.68, 0.153, -6.26, 0.40],
  // Beside the taxi.
  ["taxi-1", "alcohol", 0.02, -0.043, -12.95, -1.75],
  ["taxi-2", "cinta", 2.20, -0.008, -11.65, 0.52],
  // Corners that reward a look.
  ["basura-1", "botella", 2.62, 0.148, -0.55, 0.00],
  ["basura-2", "lata_vacia", 1.25, 0.000, 0.15, 1.18],
  ["rincon-1", "machete", -14.50, 0.153, -36.55, 0.26],
  ["muro-1", "velas", -10.4, 0.148, -19, 2.6],
  ["plaza-2", "frijoles", 15.75, 0.003, -21.90, -2.09],
  // The houses, both storeys: a few things in each, not much of it food, and
  // something to wear in five of them.
  ["casa-1-1", "harina_maiz", -6.05, 0.982, -10.51, -0.12],
  ["casa-1-2", "velas", -4.27, 0.874, -5.97, -1.69],
  ["casa-1-3", "casete_cumbia", -6.87, 3.958, -5.55, -3.26],
  ["casa-2-1", "casete_salsa", -4.47, 0.682, -2.16, -0.96],
  ["casa-2-2", "papa", -4.25, 0.982, -4.49, -0.13],
  ["casa-2-3", "pilas", -5.29, 3.592, -2.27, 1.44],
  ["casa-3-1", "papa_criolla", -7.23, 0.842, 9.98, -3.29],
  ["casa-3-2", "fosforos", -6.53, 1.234, 12.26, -1.71],
  ["casa-3-3", "malta", -8.13, 3.742, 13.05, -3.28],
  ["casa-3-4", "alpargatas_par", -5.37, 3.002, 11.58, 0.79],
  ["casa-4-1", "leche_polvo", 8.07, 1.562, -4.92, 1.41],
  ["casa-4-2", "vendas", 4.43, 0.862, -3.40, 2.99],
  ["casa-4-3", "lata_vacia", 7.13, 0.982, -6.74, -0.16],
  ["casa-4-4", "velas", 8.11, 4.482, -7.00, -0.16],
  ["casa-5-1", "radio_portatil", 5.21, 0.740, -7.92, 2.97],
  ["casa-5-2", "aceite", 7.83, 0.955, -11.80, -1.74],
  ["casa-5-3", "palo_escoba", 7.37, 0.121, -9.98, 1.57],
  ["casa-5-4", "velas", 8.47, 3.675, -9.98, -3.31],
  ["casa-6-1", "queso", 4.29, 0.862, -15.94, 1.75],
  ["casa-6-2", "botella", 7.65, 1.322, -17.52, 1.75],
  ["casa-6-3", "fosforos", 5.19, 3.435, -14.24, 3.32],
  ["casa-6-4", "ruana_doblada", 6.65, 3.308, -19.52, 0.18],
  ["casa-7-1", "cinta", 6.57, 1.004, 0.08, 0.16],
  ["casa-7-2", "huevos", 6.05, 0.982, 3.06, -2.98],
  ["casa-7-3", "chancla", 6.79, 3.100, -1.66, 0.39],
  ["casa-7-4", "velas", 4.85, 3.502, -0.70, 0.17],
  ["casa-8-1", "platano", 22.08, 0.982, -6.39, 0.15],
  ["casa-8-2", "pilas", 20.88, 0.483, -5.52, 0.15],
  ["casa-8-3", "cerveza_lotter", 20.28, 3.001, -4.33, 1.72],
  ["casa-8-4", "camiseta_doblada", 20.30, 3.320, -6.05, 0.15],
  ["casa-9-1", "tamal_cerrado", -9.73, 0.842, -40.73, 1.71],
  ["casa-9-2", "cinta", -9.30, 0.862, -37.93, -1.43],
  ["casa-9-3", "alcohol", -10.93, 3.742, -38.87, -1.43],
  ["casa-10-1", "guascas", 15.86, 0.982, -39.55, -1.69],
  ["casa-10-2", "alcohol", 16.10, 1.622, -39.95, -1.69],
  ["casa-10-3", "ponque", 10.90, 3.958, -40.37, 1.45],
  ["casa-10-4", "carriel_suelto", 12.88, 1.004, -40.07, 1.45],
  ["casa-11-1", "gallina", -15.22, 0.121, -14.55, 2.36],
  ["casa-11-2", "mazorca", -15.42, 0.866, -15.45, -0.13],
  ["casa-11-3", "vendas", -17.60, 3.435, -15.19, 3.01],
  ["casa-11-4", "fosforos", -15.42, 3.675, -14.03, 1.44],
  ["casa-12-1", "cilantro", 22.78, 1.355, -23.19, -1.72],
  ["casa-12-2", "botella", 20.62, 0.650, -19.17, 3.00],
  ["casa-12-3", "pilas", 22.12, 3.716, -20.81, -0.15],
  ["casa-12-4", "sombrero_suelto", 19.58, 3.311, -24.67, -0.15],
  ["casa-13-1", "lata_vacia", 22.18, 0.842, -33.78, -0.16],
  ["casa-13-2", "velas", 21.48, 1.234, -36.06, 1.41],
  ["casa-13-3", "pilas", 23.08, 3.742, -36.85, -0.16],
  // Newly opened west-arm drugstore and house.
  ["oeste-drog-1", "vendas", -27.18, 1.074, -38.65, 0.12],
  ["oeste-drog-2", "vendas", -26.48, 0.612, -39.96, -0.08],
  ["oeste-drog-3", "alcohol", -29.68, 1.002, -39.98, 0.22],
  ["oeste-drog-4", "agua", -24.52, 0.866, -38.90, -0.15],
  ["oeste-drog-5", "pilas", -27.61, 0.556, -38.79, 0.05],
  ["oeste-drog-6", "cinta", -29.60, 0.705, -41.95, 0.30],
  ["oeste-casa-1", "arroz", -23.56, 0.982, -16.45, -0.12],
  ["oeste-casa-2", "cafe", -20.58, 1.004, -15.93, 0.25],
  ["oeste-casa-3", "velas", -22.22, 3.936, -17.67, 0.10],
  ["oeste-casa-4", "fosforos", -19.80, 3.502, -17.65, -0.20],
  ["oeste-casa-5", "frijoles", -23.80, 1.622, -16.05, 0.05],
  // Rewards along the east stealth alley.
  ["callejon-1", "botella", 16.65, 0.000, -10.80, 0.40],
  ["callejon-2", "cinta", 13.75, 0.000, 5.45, 1.15],
  ["casa-13-4", "agua", 23.06, 4.482, -36.95, -0.16],
];

const TOWER: Placed[] = [
  // His own kitchen: on the stove, beside the pot.
  ["502-1", "sarten", 9.085, 12.730, 23.841, -2.94],
  // The night nurse's flat: what heals.
  ["501-1", "vendas", -1.30, 13.376, 24.70, 1.54],
  ["501-2", "vendas", 1.32, 12.417, 22.23, 0.10],
  ["501-3", "sedante", 2.11, 12.426, 22.84, -1.71],
  ["501-4", "agua", -4.31, 12.610, 25.55, 1.57],
  ["501-5", "cafe", -4.42, 13.304, 24.81, 1.71],
  ["501-6", "pilas", -2.02, 12.585, 24.47, 3.04],
  ["501-7", "alcohol", 1.02, 12.639, 26.02, -3.11],
  ["501-8", "fosforos", -4.17, 12.825, 23.50, 0.17],
  ["501-9", "velas", -0.64, 12.584, 21.40, -1.64],
  ["501-10", "ponque", -3.32, 12.245, 21.24, -1.67],
  // The family's flat: they took the clothes and left the food.
  ["503-1", "arroz", 2.12, 13.082, 29.23, 1.54],
  ["503-2", "frijoles", 2.12, 12.702, 28.73, 1.68],
  ["503-3", "agua", 2.24, 12.570, 29.61, 1.43],
  ["503-4", "panela", 2.02, 13.460, 30.73, 1.57],
  ["503-5", "atun", 2.76, 12.826, 31.23, 0.14],
  ["503-6", "arepas", 3.82, 12.583, 33.50, -1.68],
  ["503-7", "velas", 8.96, 12.663, 31.55, -3.11],
  ["503-8", "fosforos", 7.34, 12.678, 33.70, 1.75],
  ["503-9", "botella", 5.38, 12.750, 29.55, -1.64],
  ["503-10", "agua", 6.38, 11.852, 28.64, 0.07],
  ["503-11", "pilas", 2.13, 12.373, 33.41, 1.46],
  ["503-12", "cinta", 5.05, 12.585, 30.33, -0.04],
  ["503-13", "chocolate", 6.30, 13.262, 33.30, -1.47],
  ["503-14", "morral_chico", 6.41, 12.461, 32.03, 0.12], // the boy's, for school
  ["503-15", "casete_cumbia", 8.18, 12.146, 28.97, 0.18],
  // Behind the padlock of don Efraín, on the fourth storey.
  ["401-1", "frijoles", -4.32, 9.821, 25.84, -1.57],
  ["401-2", "agua", -4.41, 9.679, 23.70, -1.57],
  ["401-3", "alcohol", -1.98, 9.372, 22.62, 1.57],
  ["401-4", "vendas", -4.47, 9.700, 22.46, -1.57],
  ["401-5", "pilas", -4.47, 10.381, 23.67, -1.57],
];

// ---- HAYUELOS, always on Day 23 -------------------------------------------------
// The zone still grows. What lies in a house counts from its house (its place in
// ayuelos.json) and goes with it. What has a * will move when these shops get their own counters.
const IN_HOUSES: Record<string, Placed[]> = {
  // The grill.
  "ay-asadero": [
    ["ay-asadero-1", "gallina", 1.15, 0.150, -3.85, 0.30], // the ground of its yard
    ["ay-asadero-2", "mazorca", 0.37, 1.072, 1.29, 0.10], // * counter
    ["ay-asadero-3", "cerveza_lotter", -2.10, 0.704, -2.10, 0.40], // * by the bed
    ["ay-asadero-4", "papa_criolla", 1.43, 0.980, -1.95, 0.20], // * kitchen
  ],
  // The drugstore: what heals.
  "ay-drogueria": [
    ["ay-drogueria-1", "vendas", 0.32, 1.072, 1.20, -0.20], // * counter
    ["ay-drogueria-2", "vendas", -2.15, 1.000, -0.17, 0.15], // * shelf
    ["ay-drogueria-3", "sedante", -2.10, 0.704, -2.10, 0.50], // * by the bed
    ["ay-drogueria-4", "alcohol", 1.47, 0.980, -2.00, -0.30], // * kitchen
  ],
  // The dry cleaner's.
  "ay-lavaseco": [
    ["ay-lavaseco-1", "velas", -2.10, 0.704, -2.10, 0.20], // * by the bed
    ["ay-lavaseco-2", "pilas", 1.47, 0.980, -2.00, -0.20], // * kitchen
    ["ay-lavaseco-3", "botella", 0.65, 0.150, -4.00, 0.00], // yard
  ],
  // The bakery, both storeys.
  "ay-panaderia": [
    ["ay-panaderia-1", "arepas", 0.02, 1.329, -4.87, 0.05], // the tray by the oven
    ["ay-panaderia-2", "harina_maiz", -1.36, 0.150, -3.52, 0.40], // the floor of the workshop
    ["ay-panaderia-3", "ponque", -0.08, 1.072, 1.22, 1.50], // counter
    ["ay-panaderia-4", "chocolate", 1.87, 0.980, -4.07, 0.20], // worktable
    ["ay-panaderia-5", "cafe", -1.61, 3.384, -0.78, -0.30], // upstairs, by the bed
  ],
  "ay-casa-1": [
    ["ay-casa-1-1", "queso", 2.52, 1.620, 1.33, 0.20], // on the fridge
    ["ay-casa-1-2", "velas", 1.12, 3.934, 1.52, 0.10], // upstairs, chest of drawers
    ["ay-casa-1-3", "casete_salsa", -1.30, 3.500, 1.50, 0.30], // upstairs, table
  ],
  "ay-casa-2": [
    ["ay-casa-2-1", "frijoles", -1.26, 0.951, -1.45, 0.10], // larder
    ["ay-casa-2-2", "agua", 0.52, 0.864, -0.70, 0.00], // kitchen table
    ["ay-casa-2-3", "fosforos", 0.52, 3.673, -2.12, 0.20], // upstairs, altar
    ["ay-municion-revolver", "balas_revolver", 1.14, 3.709, -0.82, 0.10], // upstairs, chest of drawers
  ],
  "ay-casa-3": [
    ["ay-casa-3-1", "leche_polvo", -1.26, 1.230, -0.18, 0.10], // shelf
    ["ay-casa-3-2", "panela", -1.89, 0.980, -0.78, 0.30], // kitchen
    ["ay-casa-3-3", "pilas", -2.05, 3.740, -1.78, 0.10], // upstairs, by the computer
  ],
  "ay-casa-4": [
    ["ay-casa-4-1", "tamal_cerrado", 0.96, 0.860, 2.06, 0.40], // kitchen table
    ["ay-casa-4-2", "casete_salsa", 0.31, 0.680, 1.88, 0.20], // by the records
    ["ay-casa-4-3", "vendas", 2.66, 3.434, 1.15, -0.20], // upstairs, by the bed
  ],
  "ay-casa-5": [
    ["ay-casa-5-1", "cinta", -0.52, 1.001, -0.22, 0.40], // cutting table
    ["ay-casa-5-2", "malta", 2.52, 1.620, 1.33, 0.10], // on the fridge
    ["ay-municion-cartuchos-1", "cartuchos", 1.12, 3.934, 1.52, 0.10], // upstairs, chest of drawers
  ],
  // The shop at the corner: most of the food.
  "ay-tienda": [
    ["ay-tienda-1", "arroz", 0.40, 1.835, -0.54, 0.10], // larder
    ["ay-tienda-2", "atun", 1.05, 0.610, -0.15, 0.20], // shelf
    ["ay-tienda-3", "frijoles", -2.18, 1.000, -0.13, -0.10], // shelf
    ["ay-tienda-4", "agua", 0.32, 1.072, 1.20, 0.00], // counter
    ["ay-tienda-5", "papa", -0.11, 0.552, 1.06, 0.30], // crate
    ["ay-tienda-6", "aceite", 1.57, 0.980, -1.91, 0.20], // kitchen
  ],
};

// Out of doors everything counts from the x and z of its place: when a place moves,
// only those two numbers change.
const OUTSIDE: [x: number, z: number, Placed[]][] = [
  // The avenue: the taxi with its door open.
  [987.60, -4.50, [
    ["ay-taxi-1", "alcohol", 1.75, 0.000, 0.30, 0.50], // on the ground beside it
  ]],
  // The plastic table before the grill.
  [1171.60, 41.20, [
    ["ay-mesa-1", "cerveza_lotter", -0.05, 0.870, 0.05, 0.30], // on it
  ]],
  // The square: the bench by the palms, and the camp.
  [1039.40, 30.80, [
    ["ay-plazoleta-1", "agua", 0.00, 0.620, 0.30, 0.00], // on the bench
    ["ay-plazoleta-2", "papa", 0.60, 0.150, 6.60, 0.50], // by the crates
  ]],
  // The footbridge: its deck, over the median.
  [990.00, 106.50, [
    ["ay-puente-1", "botella", -5.00, 5.700, 0.60, 0.00],
    ["ay-puente-2", "vendas", 4.00, 5.700, -0.60, 0.70],
  ]],
  // Calle 20 under the slab: the pavement on the side of the supermarket.
  [1066.00, 126.00, [
    ["ay-terraza-1", "atun", 3.00, -1.250, 5.00, 0.40], // by a trolley
    ["ay-terraza-2", "lata_vacia", 44.00, -1.250, 5.40, 1.20], // at its far end
  ]],
  // The open car park: its north-west corner.
  [1012.00, 141.00, [
    ["ay-parqueadero-1", "pilas", 8.40, 0.162, 19.40, 0.40], // in a box
    ["ay-parqueadero-2", "cinta", 5.90, 0.150, 14.40, 0.50], // by the taxi
    ["ay-parqueadero-3", "frijoles", 9.30, 0.150, 30.30, 0.20], // by a trolley
    ["ay-municion-pistola", "balas_pistola", 6.90, 0.150, 22.40, 0.40], // behind the pickup
  ]],
  // The garage under the mall: the north-west corner of its floor.
  [1062.00, 99.60, [
    ["ay-oscuro-1", "velas", 31.40, -1.400, 1.40, 0.30], // by a box at the back
    ["ay-oscuro-2", "cinta", 29.00, -1.400, 1.80, 0.40], // by the crates at the back
    ["ay-oscuro-3", "cinta", 27.60, -1.400, 6.60, 1.10], // by a trolley
    ["ay-arma-escopeta-celador", "escopeta_celador", 50.60, -1.400, 0.55, 1.57], // behind the last car, by the wall
  ]],
  // The park beside Carrera 82: its north-west corner.
  [1139.00, 139.00, [
    ["ay-parque-1", "malta", 4.40, 0.570, 8.30, 0.10], // the bench by the path
    ["ay-parque-2", "lata_vacia", 16.80, 0.100, 23.40, 0.90], // behind the climbing frame
    ["ay-arma-pistola", "pistola", 12.72, 0.955, 6.05, 0.20], // inside the police post, on its table
    ["ay-cai-1", "pilas", 12.40, 0.955, 5.86, 0.30], // on its table
    ["ay-cai-2", "bolillo", 13.60, 0.203, 8.30, 0.40], // on its floor, by the locker
  ]],
  // The supermarket: its tills, its aisles and the corner where somebody has stayed.
  [1041.00, 163.00, [
    ["ay-yumbo-1", "panela", 4.30, 1.075, 3.40, 0.20], // the belt of the first till
    ["ay-yumbo-2", "harina_maiz", 13.40, 0.150, 8.30, 0.70], // on the floor of an aisle
    ["ay-yumbo-3", "leche_polvo", 21.00, 0.150, 13.60, 0.30], // by a trolley
    ["ay-yumbo-4", "fosforos", 22.00, 0.150, 27.80, 0.50], // beside the mattress
    ["ay-yumbo-5", "agua", 17.00, 0.150, 28.10, 0.00], // beside the lantern
  ]],
  // The shop of the petrol station.
  [1024.50, 202.50, [
    ["ay-bomba-1", "ponque", 6.85, 1.100, 3.45, 1.20], // on the counter
    ["ay-bomba-2", "pilas", 6.90, 1.100, 2.35, 0.20], // on the counter
    ["ay-bomba-3", "gasolina", 5.80, 0.172, 4.10, 0.00], // on the floor by the coolers
  ]],
  // The hardware shop.
  [1173.00, -3.40, [
    ["ay-ferreteria-1", "cinta", 4.65, 1.100, 3.60, 0.40], // on the counter
    ["ay-ferreteria-2", "martillo", 4.60, 1.100, 4.10, 1.10], // on the counter
    ["ay-ferreteria-3", "pilas", 3.00, 0.153, 5.90, 0.20], // on the floor before a shelf
  ]],
  // The first block of flats: its flat 101.
  [1177.30, 106.70, [
    ["ay-torre-1", "sedante", 8.62, 0.153, 1.15, 0.20], // fallen beside the grandmother's bed
    ["ay-torre-2", "velas", 3.90, 0.890, 0.80, 0.40], // the table, still laid
    ["ay-torre-3", "arroz", 4.92, 1.010, 0.32, 0.20], // the counter of the kitchen
  ]],
  // Before the fence of the flats.
  [1171.80, 116.80, [
    ["ay-conjunto-1", "cinta", -0.80, 0.150, 1.10, 0.30], // by the motorbike
  ]],
  // The entrance on Carrera 82: the bench beside the palms.
  [1145.20, 102.00, [
    ["ay-canal-1", "fosforos", 0.00, 0.620, 0.30, 0.50], // on it
  ]],
  // The refuge: its inspection, the guard's room, the store and the closet behind it.
  [1111.00, 68.00, [
    ["ay-refugio-1", "vendas", 10.20, -0.235, 25.15, 0.30], // the table where they look at who comes in
    ["ay-refugio-2", "linterna", 2.75, 0.905, 4.35, 0.80], // the guard's table
    ["ay-refugio-3", "pilas", 4.60, 0.905, 4.40, 0.20], // beside it
    ["ay-refugio-4", "arroz", 19.15, 0.905, 7.75, 0.10], // store, beside the notebook
    ["ay-refugio-5", "leche_polvo", 2.20, 0.680, -13.05, 0.20], // a table of the school
    ["ay-refugio-6", "panela", 19.00, 0.905, 6.70, 0.40], // store, the table where they weigh
    ["ay-refugio-7", "velas", 24.50, 0.150, 1.50, 0.20], // the closet, by the bed
  ]],
  // The refuge: where they sleep, learn and eat.
  [1111.00, 30.00, [
    ["ay-refugio-8", "casete_cumbia", 7.40, 0.150, 30.30, 0.50], // by a mattress
    ["ay-refugio-9", "chocolate", 3.05, 0.680, 22.50, 0.30], // a table of the school
    ["ay-refugio-10", "aceite", 22.95, 1.060, 7.60, 0.20], // the counter of the kitchen
    ["ay-refugio-11", "sarten", 22.90, 1.060, 11.50, 1.10], // beside it
  ]],
  // The infirmary and the room of the radio.
  [1111.00, 18.00, [
    ["ay-refugio-12", "sedante", 2.15, 0.915, 11.26, 0.20], // the doctor's desk
    ["ay-refugio-13", "alcohol", 1.30, 0.150, 9.90, 0.60], // on the floor beside it
    ["ay-refugio-14", "pilas", 25.50, 0.905, 6.72, 0.30], // by the radio
  ]],
  // The lawn between the avenue and the car park: its first bench.
  [1005.00, 141.00, [
    ["ay-bosque-1", "botella", 0.00, 0.570, 0.30, 0.00], // on it
    ["ay-municion-cartuchos-2", "cartuchos", 0.00, 0.570, 30.30, 0.20], // on the last bench
  ]],
];
// ---- end of Hayuelos ------------------------------------------------------------

// ---- WEAPONS AND AMMUNITION: all in one place, to be moved ----------------------
// Never two weapons in the same house or flat. design/03-objetos.md says in which zone
// each one belongs; until all zones exist there is one of each in La Candelaria and the
// tower. To move one, change its level and its place, and keep its key. Those of
// Hayuelos are above, with their houses and places.
const WEAPONS: Record<string, Placed[]> = {
  street: [
    ["arma-martillo", "martillo", -4.83, 3.934, -9.17, 0.00], // casa-1, upstairs, on the chest of drawers
    ["arma-pata-de-cabra", "pata_de_cabra", 10.40, 0.049, 0.98, 1.57], // casa-7, on the ground of its yard
    ["arma-revolver", "revolver", 21.94, 3.709, -20.83, 1.57], // casa-12, upstairs, on the chest of drawers
    ["municion-revolver", "balas_revolver", 22.28, 3.434, -19.27, 0.00], // its three bullets, by the bed of the same room
    ["arma-pistola", "pistola", 14.54, 3.934, -38.31, 0.00], // casa-10, upstairs, on the chest of drawers
    ["municion-pistola", "balas_pistola", -12.62, 0.980, -40.61, 0.00], // casa-9, on the kitchen counter
    ["arma-escopeta-celador", "escopeta_celador", 4.84, 3.395, -15.26, 1.57], // casa-6, upstairs, on the bed
    ["municion-cartuchos-1", "cartuchos", -6.12, 1.520, -4.57, 0.00], // casa-2, on the fridge
    ["arma-escopeta-doble", "escopeta_doble", -16.40, 3.395, -14.50, 1.57], // casa-11, upstairs, on the bed
    ["municion-cartuchos-2", "cartuchos", 22.10, 0.980, -36.67, 0.00], // casa-13, on the kitchen counter
  ],
  tower: [
    ["arma-bolillo", "bolillo", 1.74, 1.400, 19.83, 1.57], // the lobby, on the guard's desk; his gun rack is empty and stays so
    ["arma-tubo", "tubo", -1.06, 11.840, 24.93, 0.00], // 501, on the bathroom floor
    ["arma-cauchera", "cauchera", 6.77, 12.460, 32.03, 1.57], // 503, with the boys' toys
  ],
};
// ---- end of weapons and ammunition ----------------------------------------------

const placed = (level: string, list: Placed[], from: { x?: number; z?: number; house?: string } = {}): Thing[] =>
  list.map(([key, id, x, y, z, yaw]) => ({ key, id, level, x: x + (from.x ?? 0), y, z: z + (from.z ?? 0), yaw, ...(from.house && { house: from.house }) }));

// The cemetery and its street of the flowers.
const CEMENTERIO: Placed[] = [
  ["ce-capilla-1", "velas", 21.38, 1.540, 1056.05, 0.30],
  ["ce-capilla-2", "fosforos", 25.15, 1.350, 1039.45, 0.50],
  ["ce-capilla-3", "agua", 24.30, 0.930, 1046.05, 1.20],
  ["ce-capilla-4", "sombrero_suelto", 19.50, 0.930, 1044.15, 0.40],
  ["ce-caseta-1", "cinta", -43.25, 1.045, 1071.75, 0.70],
  ["ce-caseta-2", "fosforos", -41.85, 1.045, 1071.80, 1.90],
  ["ce-caseta-3", "pilas", -40.60, 1.170, 1074.80, 1.60],
  ["ce-caseta-4", "gasolina", -47.10, 0.660, 1074.90, 1.57],
  ["ce-caseta-5", "pata_de_cabra", -42.58, 1.045, 1071.68, 1.50],
  ["ce-porteria-1", "linterna", 14.54, 0.940, 943.80, 0.80],
  ["ce-porteria-2", "cafe", 15.64, 0.940, 943.81, 0.30],
  ["ce-porteria-3", "agua", 18.05, 0.170, 946.72, 0.20],
  ["ce-mausoleo-1", "velas", -33.22, 1.050, 988.22, 1.40],
  ["ce-mausoleo-2", "botella", -46.42, 1.050, 1015.72, 0.40],
  ["ce-mausoleo-3", "sedante", 77.22, 1.050, 992.78, 0.20],
  ["ce-mausoleo-4", "atun", 59.10, 0.270, 1065.10, 1.10],
  ["ce-mausoleo-5", "agua", 57.72, 1.050, 1065.82, 0.50],
  ["ce-marmol-1", "agua", -85.80, 0.870, 985.03, 0.60],
  ["ce-marmol-2", "cinta", -88.32, 1.225, 974.47, 1.50],
  ["ce-marmol-3", "velas", -85.80, 0.870, 1022.53, 2.00],
  ["ce-marmol-4", "panela", -88.32, 1.225, 1012.97, 1.60],
  ["ce-flores-1", "cuchillo", -58.35, 1.100, 985.60, 0.40],
  ["ce-flores-2", "cinta", -58.33, 1.100, 1014.62, 1.30],
  ["ce-flores-3", "botella", -58.30, 1.100, 1047.30, 0.10],
  ["ce-galeria-1", "velas", 52.24, 0.450, 1034.88, 0.90],
  ["ce-galeria-2", "fosforos", -20.48, 1.450, 980.31, 0.50],
  ["ce-banca-1", "chocolate", 29.00, 0.620, 1004.00, 1.50],
];

const HAYUELOS = [
  ...Object.entries(IN_HOUSES).flatMap(([house, list]) => placed("ayuelos", list, { house })),
  ...OUTSIDE.flatMap(([x, z, list]) => placed("ayuelos", list, { x, z })),
];

/** The Séptima and the Jiménez: what the shops, the church and a flat have left. */
const CENTRO: Placed[] = [
  ["centro-drogueria-1", "sedante", -1020.84, 1.650, -3.18, 0.13],
  ["centro-drogueria-2", "vendas", -1017.56, 1.130, -2.79, 0.09],
  ["centro-drogueria-3", "alcohol", -1018.74, 1.130, -2.72, -0.04],
  ["centro-drogueria-4", "sedante", -1016.20, 1.130, -2.11, 0.19],
  ["centro-cafe-1", "cafe", -921.38, 1.230, 22.71, -0.24],
  ["centro-cafe-2", "ponque", -921.00, 1.230, 24.28, 0.02],
  ["centro-cafe-3", "agua", -922.65, 1.100, 21.85, 0.18],
  ["centro-cafe-4", "cerveza_lotter", -922.66, 1.500, 23.86, 0.19],
  ["centro-libreria-1", "cinta", -1021.96, 0.930, 9.70, -0.15],
  ["centro-libreria-2", "chocolate", -1025.46, 0.915, 10.29, 0.15],
  ["centro-libreria-3", "velas", -1025.10, 0.915, 10.69, 0.02],
  ["centro-compraventa-1", "linterna", -938.69, 1.130, 22.12, 0.22],
  ["centro-compraventa-2", "radio_portatil", -940.55, 1.070, 21.01, -0.09],
  ["centro-compraventa-3", "pilas", -936.81, 1.130, 22.21, 0.08],
  ["centro-compraventa-4", "casete_salsa", -934.81, 1.130, 22.17, 0.07],
  ["centro-bolsos-1", "morral_chico", -1000.77, 1.130, 26.35, 0.25],
  ["centro-bolsos-2", "chaqueta", -1000.51, 1.130, 25.93, -0.08],
  ["centro-iglesia-1", "velas", -915.06, 0.645, -41.64, -0.06],
  ["centro-iglesia-2", "agua", -909.24, 0.645, -44.55, -0.19],
  ["centro-iglesia-3", "panela", -912.85, 1.160, -70.83, 0.09],
  ["centro-puesto-1", "vendas", -919.70, 0.915, -17.41, -0.21],
  ["centro-puesto-2", "alcohol", -920.12, 0.915, -17.54, 0.17],
  ["centro-septima-1", "pilas", -892.87, 0.975, 36.25, -0.18],
  ["centro-septima-2", "botella", -895.11, 0.910, 68.00, -0.15],
  ["centro-piso-1", "sedante", -913.36, 4.493, 67.27, 0.22],
  ["centro-piso-2", "fosforos", -916.61, 4.495, 65.75, -0.00],
  ["centro-piso-3", "arroz", -915.61, 4.735, 63.76, 0.13],
  ["centro-compraventa-5", "revolver", -939.50, 1.130, 22.15, 0.18],
  ["centro-compraventa-6", "balas_revolver", -937.70, 1.130, 22.18, 0.05],
  ["centro-puesto-3", "martillo", -920.55, 0.915, -17.45, 0.12],
  ["centro-libreria-4", "cuchillo", -1023.40, 0.930, 9.85, -0.10],
  ["centro-septima-3", "balas_pistola", -893.60, 0.975, 36.35, 0.22],
  ["centro-piso-4", "escopeta_doble", -914.30, 4.493, 66.85, 0.35],
  ["centro-piso-5", "cartuchos", -915.10, 4.495, 66.20, -0.12],
];

/** San Victorino, the Décima and Carrera 9: a chemist, backpacks, tools, a kitchen, a passage, a flat. */
const OESTE: Placed[] = [
  ["oeste-farmacia-1", "sedante", -1499.99, 1.130, 86.13, 0.05],
  ["oeste-farmacia-2", "alcohol", -1498.58, 1.130, 82.99, -0.20],
  ["oeste-farmacia-3", "vendas", -1493.15, 1.050, 82.98, 0.12],
  ["oeste-farmacia-4", "sedante", -1492.03, 1.050, 83.24, -0.05],
  ["oeste-farmacia-5", "agua", -1491.90, 1.000, 79.67, -0.09],
  ["oeste-morrales-1", "morral_grande", -1452.89, 1.130, 70.42, 0.18],
  ["oeste-morrales-2", "linterna", -1454.33, 1.130, 70.23, 0.14],
  ["oeste-taller-1", "ruana_doblada", -1439.78, 1.060, 71.31, -0.10],
  ["oeste-taller-2", "cinta", -1440.08, 1.060, 70.99, 0.09],
  ["oeste-ferreteria-1", "pata_de_cabra", -1451.69, 1.130, 85.00, -0.19],
  ["oeste-ferreteria-2", "pilas", -1451.56, 1.130, 90.41, 0.01],
  ["oeste-ferreteria-3", "cinta", -1451.30, 1.130, 85.98, -0.21],
  ["oeste-bodega-1", "gasolina", -1446.53, 0.600, 91.17, 0.07],
  ["oeste-cocina-1", "arroz", -1449.75, 1.070, 64.04, 0.21],
  ["oeste-cocina-2", "panela", -1450.63, 1.070, 64.22, 0.07],
  ["oeste-cocina-3", "sarten", -1450.51, 1.030, 61.40, -0.23],
  ["oeste-corrientazo-1", "llave_moto", -1445.48, 0.900, 64.34, 0.01],
  ["oeste-corrientazo-2", "arepas", -1444.21, 0.900, 61.61, -0.02],
  ["oeste-pasaje-1", "pilas", -1447.04, 1.130, 76.12, -0.03],
  ["oeste-pasaje-2", "radio_portatil", -1447.30, 1.130, 75.79, -0.17],
  ["oeste-pasaje-3", "morral_chico", -1458.48, 1.130, 81.16, -0.11],
  ["oeste-plaza-1", "arroz", -1511.38, 0.645, 75.92, -0.03],
  ["oeste-plaza-2", "agua", -1542.57, 0.975, 73.08, -0.21],
  ["oeste-decima-1", "fosforos", -1461.01, 0.975, 29.61, 0.09],
  ["oeste-decima-2", "chocolate", -1487.56, 0.975, 27.58, -0.13],
  ["oeste-piso-1", "sedante", -1428.56, 4.588, 64.73, -0.10],
  ["oeste-piso-2", "velas", -1426.27, 4.573, 66.34, -0.20],
  ["oeste-piso-3", "panela", -1426.05, 4.735, 60.03, -0.10],
];

export const LOOT: readonly Thing[] = [...placed("street", STREET), ...placed("tower", TOWER), ...placed("centro_oeste", OESTE), ...placed("centro", CENTRO), ...HAYUELOS, ...placed("cementerio", CEMENTERIO), ...Object.entries(WEAPONS).flatMap(([level, list]) => placed(level, list)), ...placed("instituto", INSTITUTO_LOOT), ...placed("aeropuerto", AEROPUERTO_LOOT)];

/** What there is at home on the first day. */
export const AT_HOME: [StoreId, ItemId, number][] = [
  ["alacena", "arroz", 1],
  ["alacena", "agua", 1],
];
