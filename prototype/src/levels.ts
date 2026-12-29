import type { StoreId } from "./items";
import { AEROPUERTO } from "./aeropuerto";
import { INSTITUTO } from "./instituto";
import { PEAK } from "./peak/level";

/** Every level and the ways between them. Loot, backpack, stores and saves only
 *  know levels by their name here, so a new one needs its files and an entry. */

/** A place to stand: metres in Three.js space and where one looks, in radians. */
export type Mark = [x: number, y: number, z: number, yaw: number];

/** Water in a hollow of the floor, an ellipse: its middle, its half sizes and
 *  the degrees that it is turned about the vertical. */
export type Puddle = [x: number, z: number, wide: number, deep: number, turn: number];

/** Something to look at, measured from a mark: metres ahead of whoever stands
 *  there (behind, when negative), and up from the floor. */
export interface Spot {
  mark: string;
  ahead: number;
  up: number;
  radius: number;
}

/** What opens and closes by hand; the leaves of one door go together. One
 *  between two levels waits until both are there. Those that hang high up are in
 *  nobody's way. */
export interface DoorPlan {
  parts: string[];
  open: string;
  close: string;
  between?: boolean;
  high?: boolean;
}

/** A way to another part of the city. That one is loaded when he goes there. */
export interface Way {
  spot: Spot;
  words: string;
  level: string;
  /** Where he comes out. If it does not say: where one leaves for the rest of the city, or where the level starts. */
  mark?: string;
  /** Through a door of the same part of the city, on foot: he goes at once, without its map. */
  passage?: true;
}

export interface LevelPlan {
  /** Part of the city: levels of one are loaded and drawn together, and the others
   *  not at all. */
  district: District;
  /** In public/level/: the description, the meshes and the walk grids. */
  files: [about: string, meshes: string, walks: string];
  /** Open sky with its weather, or rooms with lamps. */
  light: "sky" | "rooms";
  /** From the lowest to the highest point that a camera can reach. */
  height: [number, number];
  /** How far above his chest a roof still keeps the wind out, where the halls are high. */
  roof?: number;
  /** Under the open sky: what the sun's shadows have to reach, the lamps that still
   *  have power by the spots they are nearest to, and the size of what is drawn at
   *  once, in metres. With a stride the shadows only reach what is around him, and go
   *  along every time that he is this far from their middle. */
  sky?: { centre: [x: number, z: number]; half: number; powered: [x: number, z: number][]; chunk: number; stride?: number; /** Which of the powered ones, by their place in the list, are candles. */ candles?: number[]; /** Which of them are cold tubes. */ cold?: number[]; /** A city goes on around it: metres from where to where that turns into a dark mass on Day 23. */ hills?: [from: number, to: number]; /** Water that lies on it. */ puddles?: Puddle[] };
  /** It has no Day 0. */
  late?: true;
  /** Nobody gets there on something that he rides. */
  afoot?: true;
  ways?: Way[];
  /** Where one starts when nothing else is known. */
  start: string;
  /** Marks that do not come with the files. */
  marks: Record<string, Mark>;
  /** Zones that can be seen from the others; without it, all of them. */
  shows?: string[];
  doors: DoorPlan[];
  /** Furniture that keeps things. Shelves show some of them: how far ahead of
   *  the mark, how wide, and the height of each board. */
  stores: { store: StoreId; spot: Spot; words: string; parts: string[]; shelves?: { ahead: number; width: number; heights: number[] } }[];
  /** Things the father only has a word for. */
  remarks: { spot: Spot; words: string; line: string }[];
}

const named = (what: string, ...parts: string[]) => ({ parts, open: `Abrir ${what}`, close: `Cerrar ${what}` });
const door = (...parts: string[]) => named("la puerta", ...parts);

/** Names of the parts of the city, for whoever arrives. */
export const DISTRICTS = {
  candelaria: "La Candelaria",
  ayuelos: "Hayuelos",
  cementerio: "El Cementerio",
  instituto: "Instituto de Salud Pública",
  aeropuerto: "Aeropuerto El Dorado",
  centro: "El Centro",
  centro_oeste: "San Victorino",
  monserrate: "Monserrate",
};
export type District = keyof typeof DISTRICTS;

/** All levels share the street's space: the tower stands behind its front, so
 *  that one walks from one into the other without noticing. Another part of the
 *  city lies a kilometre away. */
export const LEVELS: Record<string, LevelPlan> = {
  street: {
    district: "candelaria",
    files: ["street.json", "street.bin", "walk.bin"],
    light: "sky",
    height: [-0.1, 5.9],
    sky: { centre: [-5, -10], half: 46, chunk: 14, powered: [[-3.4, -8.4], [2.74, -17.6], [-2.74, -1.2], [-2.74, 14.05], [-9.6, -36.2], [12.2, -19.8], [16.3, -12.2], [10.8, 3.95]], hills: [60, 200], puddles: [[-20.4, -29.9, 0.5, 1.05, 8], [-16.9, -29.4, 0.55, 1.3, -6], [-9.2, -25.2, 0.6, 1.15, 20]] },
    start: "start",
    marks: { start: [0, 0, 1.2, 0], use_shutter_corner: [17.2, 0.12, -36.5, 0], to_26: [-32.4, 0, -25.3, Math.PI / 2], from_26: [-31.2, 0, -25.3, -Math.PI / 2] },
    ways: [{ spot: { mark: "to_26", ahead: 0.9, up: 1.1, radius: 0.6 }, words: "Ir a otra zona", level: "ayuelos" }],
    doors: [],
    stores: [],
    remarks: [{ spot: { mark: "use_shutter_corner", ahead: 0.75, up: 1.1, radius: 0.5 }, words: "Subir la persiana", line: "Está trancada por dentro." }],
  },
  // The three flats of the fifth storey, their hallway, the stairs and the lobby.
  tower: {
    district: "candelaria",
    files: ["tower.json", "tower.bin", "tower.walk.bin"],
    light: "rooms",
    height: [-0.2, 15.8],
    start: "spawn_bed",
    marks: {},
    shows: ["lobby", "stairs", "leaf"],
    doors: [
      door("door_front"),
      named("el baño", "door_bathroom"),
      named("la zona de ropas", "door_ropas_l", "door_ropas_l_fold", "door_ropas_r", "door_ropas_r_fold"),
      // 501, the night nurse's.
      door("door_501"),
      door("door_501_alcoba"),
      named("el baño", "door_501_bano"),
      named("la zona de ropas", "door_501_ropas_l", "door_501_ropas_l_fold", "door_501_ropas_r", "door_501_ropas_r_fold"),
      named("la nevera", "door_501_nevera"),
      { ...named("la alacena", "door_501_alacena_l", "door_501_alacena_r"), high: true },
      { ...named("el botiquín", "door_501_botiquin"), high: true },
      named("el armario", "door_501_armario_1", "door_501_armario_2"),
      named("el armario", "door_501_armario_3", "door_501_armario_4"),
      // 503, the family's that left in a hurry.
      door("door_503"),
      named("el baño", "door_bathroom_503"),
      door("door_bedroom_1_503"),
      door("door_bedroom_2_503"),
      door("door_bedroom_3_503"),
      named("la zona de ropas", "door_ropas_l_503", "door_ropas_l_503_fold", "door_ropas_r_503", "door_ropas_r_503_fold"),
      named("la nevera", "fridge_door_503"),
      named("la alacena", "alacena_door_l_503", "alacena_door_r_503"),
      named("el armario", "armario_door_l_503", "armario_door_r_503"),
      // Both of these are shut until src/riddles opens them.
      door("door_aseo"),
      door("door_401"),
      door("stair_door_5"),
      door("stair_door_0"),
      { ...door("entrance_door_l", "entrance_door_r"), between: true },
    ],
    stores: [
      {
        store: "alacena",
        spot: { mark: "use_alacena", ahead: 0.72, up: 1.0, radius: 0.42 },
        words: "Abrir la alacena",
        parts: ["alacena_door_l", "alacena_door_r"],
        shelves: { ahead: 0.84, width: 0.68, heights: [1.242, 0.862, 0.482, 0.105] },
      },
      { store: "baul", spot: { mark: "use_baul", ahead: 0.74, up: 0.35, radius: 0.36 }, words: "Abrir el baúl", parts: ["baul_lid"] },
    ],
    // He never lies: he only avoids saying it. Keep these lines short. Lucía's door,
    // the bed and the table belong to the story: src/story.
    remarks: [
      { spot: { mark: "use_drawing", ahead: 0.7, up: 0.92, radius: 0.18 }, words: "Mirar el dibujo", line: "Lo dibujó Lucía, antes del toque de queda." },
      { spot: { mark: "use_radio", ahead: 0.79, up: 0.88, radius: 0.14 }, words: "Oír la radio", line: "Solo estática. Hace días no entra señal." },
      { spot: { mark: "use_door_basuras", ahead: 0.62, up: 1.2, radius: 0.45 }, words: "Shut de basuras", line: "Está tapado hace semanas." },
    ],
  },
  // The mall on the way to the airport and what is around it, out of doors.
  ayuelos: {
    district: "ayuelos",
    files: ["ayuelos.json", "ayuelos.bin", "ayuelos.walk.bin"],
    light: "sky",
    height: [-1.6, 26.6],
    roof: 11.4,
    sky: { centre: [1075, 80], half: 136, chunk: 34, powered: [[1029.6, 64.4], [1042.6, 45], [1152, 71], [1172.2, 55], [1124, 99.6], [1124, 62], [1124, 40], [1124, 24]] },
    late: true,
    start: "start",
    marks: {},
    ways: [{ spot: { mark: "to_centro", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" }],
    doors: [
      { parts: ["door_refugio_l", "door_refugio_r"], open: "Entrar al refugio", close: "Cerrar la puerta" },
      door("door_cuarentena"),
      door("door_bodega"),
      door("door_escondite"),
      door("door_cai"),
      door("door_bomba"),
      door("door_torre_l", "door_torre_r"),
      door("door_101"),
      door("door_101_alcoba"),
    ],
    stores: [],
    remarks: [
      { spot: { mark: "reglas", ahead: 1.6, up: 1.95, radius: 0.9 }, words: "Leer las reglas", line: "Cero infectados. Sin excepciones ni segundas oportunidades." },
      { spot: { mark: "cuarentena", ahead: 1.45, up: 1.35, radius: 0.5 }, words: "Leer la nota", line: "«Mi hijo solo tiene gripa. Por favor, no nos cierren.»" },
      { spot: { mark: "raciones", ahead: 1.45, up: 1.85, radius: 0.9 }, words: "Mirar las raciones", line: "Comida para 43. Cada taza y cada pan, anotados." },
      { spot: { mark: "aportes", ahead: 1.45, up: 1.75, radius: 0.8 }, words: "Leer el tablero", line: "Quien come, aporta. Nadie vive de fiado." },
      { spot: { mark: "enfermeria", ahead: 1.2, up: 0.95, radius: 0.5 }, words: "Leer los apuntes", line: "«Instituto, cuarto frío. Queda una sola dosis.»" },
      { spot: { mark: "cai", ahead: 2.2, up: 1.7, radius: 0.9 }, words: "Leer el tablero", line: "Salieron cuatro patrullas. Solo volvió una." },
      { spot: { mark: "martha", ahead: 2.4, up: 1.45, radius: 0.5 }, words: "Leer la nota", line: "«Sigo aquí adentro. Martha, caja 4.»" },
      { spot: { mark: "radio", ahead: 1.5, up: 1.0, radius: 0.5 }, words: "Oír la radio", line: "«Último vuelo desde el aeropuerto. Esperen confirmación.»" },
    ],
  },
  // The old cemetery: the gate on Calle 26, the oval gallery, the chapel, and the florists of Carrera 19.
  cementerio: {
    district: "cementerio",
    files: ["cementerio.json", "cementerio.bin", "cementerio.walk.bin"],
    light: "sky",
    height: [-0.2, 9],
    sky: { centre: [2, 994.5], half: 104, chunk: 30, powered: [[22, 1056], [25.6, 1039.5], [-46.4, 1015.3], [52.3, 1034.9], [53, 959.5], [25, 979.4]], candles: [0, 1, 2, 3, 4, 5] },
    late: true,
    start: "start",
    marks: {},
    ways: [{ spot: { mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" }],
    doors: [
      named("la reja", "door_reja_l", "door_reja_r"), door("door_capilla_l", "door_capilla_r"), door("door_caseta"), door("door_porteria"), door("door_marmol_0"), door("door_marmol_1"),
      ...[0, 1, 2, 3].map((n) => named("el mausoleo", `door_mausoleo_${n}_l`, `door_mausoleo_${n}_r`)),
    ],
    stores: [],
    remarks: [],
  },
  instituto: INSTITUTO,
  aeropuerto: { ...AEROPUERTO, roof: 10.7 },
  monserrate: PEAK,
  // The old centre: the Séptima, closed to cars, and the Jiménez up to the seam in the west.
  centro: {
    district: "centro",
    files: ["centro.json", "centro.bin", "centro.walk.bin"],
    light: "sky",
    height: [-0.2, 10],
    roof: 8.55,
    sky: { centre: [-952, -15.5], half: 90, chunk: 28, powered: [[-908.8, -36], [-916.6, -45.1], [-909.2, -69.4], [-916.4, -69.4], [-904.6, -43.2], [-914.5, 25.2], [-1024.7, 10.8], [-937.4, 20.4]], candles: [0, 1, 2, 3, 4] },
    late: true,
    start: "start",
    marks: {},
    ways: [
      { spot: { mark: "al_oeste", ahead: 1.2, up: 1.3, radius: 0.8 }, words: "Cruzar por el bus", level: "centro_oeste", mark: "del_este", passage: true },
      { spot: { mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" },
    ],
    doors: [
      ...["libreria", "drogueria", "bolsos", "cafe", "cafe_lado", "compraventa", "piso"].map((name) => door(`door_tienda_${name}`)),
      named("la iglesia", "door_iglesia_l", "door_iglesia_r"),
      door("door_iglesia_lado_l", "door_iglesia_lado_r"),
      ...["piso", "piso_alcoba", "piso_bano"].map((name) => door(`door_${name}`)),
    ],
    stores: [],
    remarks: [],
  },
  // Its west: San Victorino, the Carrera Décima and Carrera 9. One comes through the bus across the Jiménez.
  centro_oeste: {
    district: "centro_oeste",
    files: ["centro_oeste.json", "centro_oeste.bin", "centro_oeste.walk.bin"],
    light: "sky",
    height: [-0.2, 9.4],
    sky: { centre: [-1484, 42], half: 92, chunk: 28, powered: [[-1506.1, 67.6], [-1536.6, 91.2], [-1460.1, 59], [-1442.6, 60.5], [-1502, 82.2], [-1492.4, 83.8], [-1454.2, 69.5], [-1443.4, 78.5]], candles: [0, 1, 2] },
    late: true,
    start: "start",
    marks: {},
    ways: [
      { spot: { mark: "al_este", ahead: 1.2, up: 1.3, radius: 0.8 }, words: "Cruzar por el bus", level: "centro", mark: "del_oeste", passage: true },
      { spot: { mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" },
    ],
    doors: [
      ...["corrientazo", "cocina", "cocina_calle", "morrales", "taller", "taller_calle", "ferreteria", "bodega", "bodega_calle", "farmacia", "trastienda", "trastienda_calle", "piso_calle", "piso", "piso_bathroom", "piso_bedroom_1", "piso_bedroom_2", "piso_bedroom_3"].map((name) => door(`door_${name}`)),
    ],
    stores: [],
    remarks: [],
  },
};

export const FIRST_LEVEL = "tower";
/** Goes up when rooms or furniture of the building move: from then on, places in
 *  older games mean nothing. */
export const LAYOUT = 2;
export const isLevel = (name: unknown): name is string => typeof name === "string" && Object.hasOwn(LEVELS, name);
