import type { ClothPlan } from "./cloth";
import type { CopterPlan } from "./copter";
import type { DripsPlan } from "./drips";
import type { FlockPlan } from "./flock";
import type { KettlePlan } from "./kettle";
import type { Lamp, LampsPlan } from "./lamps";
import type { LitterPlan } from "./litter";
import type { SteamPlan } from "./steam";
import type { StrayPlan } from "./stray";
import type { Thing, ThingsPlan } from "./things";

/** What lives in each zone and where: metres in the space of the levels, looked up in
 *  their walk grids, in what is drawn there and in pictures. A level that is not here
 *  has nothing. Flags are those of errands.ts. */
export type Plan = FlockPlan | KettlePlan | LitterPlan | CopterPlan | LampsPlan | ThingsPlan | ClothPlan | SteamPlan | DripsPlan | StrayPlan;

const COPTER: CopterPlan = { kind: "copter", high: 62 };

/** The runway beyond the apron: white along both edges, blue along the taxiway, red and
 *  green at its ends, and before it a line of lights that starts by the fence. A light
 *  runs along them once they have power. */
const RUNWAY: Lamp[] = (() => {
  const lamps: Lamp[] = [], after = "aeropuerto_pista", y = -4.4;
  for (let i = 0; i < 27; i++) for (const z of [643, 697]) lamps.push({ at: [-1240 + i * 20, y, z], color: "#fff2cf", wide: 5, power: 1.6, how: "wave", turn: i / 27, after });
  for (let i = 0; i < 18; i++) for (const z of [739.4, 758.6]) lamps.push({ at: [-1210 + i * 28, y, z], color: "#4f86ff", wide: 3.6, power: 1.5, how: "steady", after });
  for (let i = 0; i < 6; i++) for (const [x, color] of [[-1252, "#ff4a36"], [-708, "#48e07a"]] as const) lamps.push({ at: [x, y, 648 + i * 8.8], color, wide: 5, power: 1.5, how: "steady", after });
  for (let i = 0; i < 9; i++) for (const side of [-1, 0, 1]) lamps.push({ at: [-1002 + side * 3.2, y, 822 - i * 13], color: "#fff2cf", wide: 2.6, power: 1.2, how: "wave", turn: i / 9, after });
  for (let i = 0; i < 7; i++) lamps.push({ at: [-1044 + i * 14, y, 829], color: "#4f86ff", wide: 1.7, power: 1.2, how: "steady", after });
  return lamps;
})();

/** One game of chess: d2 to d4, and what somebody answered while he was away. */
const PAWN = { shape: "peon", size: 1.05 } as const, IVORY = "#f1f0e8", WINE = "#6e2a2c";
const CHESS: Thing[] = [
  { ...PAWN, at: [-903.609, 0.737, 36.348], dye: IVORY, until: "centro_ajedrez" },
  { ...PAWN, at: [-903.625, 0.737, 36.233], dye: IVORY, after: "centro_ajedrez" },
  { ...PAWN, at: [-903.649, 0.737, 36.06], dye: WINE, left: "centro_ajedrez" },
  { ...PAWN, at: [-903.633, 0.737, 36.175], dye: WINE, back: "centro_ajedrez" },
];

export const PLACES: Record<string, readonly Plan[]> = {
  street: [
    // The mouth of the street, the pavement of the square, and its west; later the tower's door.
    { kind: "stray", haunts: [[-1.6, -12.4], [-7.5, -26.6], [-21, -24.4], [1.6, -10.4]], door: [1.7, 12.6] },
    // The square: by the water, by the tree in the west, and between the tables and the bus.
    { kind: "flock", count: 26, homes: [{ x: -19, z: -28.2, around: 3.4, high: 9.5, wide: 7 }, { x: -26.6, z: -29.2, around: 2.6, high: 9.5, wide: 6.5 }, { x: -13.6, z: -30.6, around: 2.4, high: 9.5, wide: 7 }] },
    { kind: "litter", leaves: 34, bags: 3 },
    COPTER,
  ],
  centro_oeste: [
    // San Victorino: north and west of the butterfly, and the open south of the square.
    { kind: "flock", count: 36, homes: [{ x: -1531, z: 56.5, around: 4.6, high: 13, wide: 10 }, { x: -1526.5, z: 84, around: 4.8, high: 13, wide: 10 }, { x: -1536, z: 73.5, around: 3, high: 13, wide: 9 }] },
    { kind: "litter", leaves: 24, bags: 8 },
    COPTER,
  ],
  centro: [
    // The crossing of the Séptima with Jiménez, before the church.
    { kind: "flock", count: 24, homes: [{ x: -904.5, z: 7.6, around: 3, high: 13, wide: 9 }, { x: -927.5, z: -4, around: 3.4, high: 13, wide: 9 }] },
    { kind: "litter", leaves: 26, bags: 6 },
    { kind: "things", things: CHESS, notice: { back: "centro_ajedrez", near: [-903.6, 36.2], words: "Alguien movió una ficha." } },
    COPTER,
  ],
  cementerio: [
    {
      kind: "kettle",
      count: 14,
      seated: 6,
      over: { x: 20, z: 1000, wide: [13, 27], high: [18, 27] },
      // Fronts of the mausoleums along the avenue first, and then others farther off.
      perches: [[27.22, 4.96, 980.83], [16.92, 3.87, 1019.1], [27.2, 3.87, 1008.6], [14.98, 2.5, 957], [16.92, 3.87, 986.5], [27.08, 2.5, 1031], [29.33, 4.27, 941.23], [15.52, 4.11, 1048.62], [-37.12, 3.51, 988.62], [-30.38, 3.51, 1013.38], [74.92, 3.51, 992.83]],
    },
    {
      kind: "things",
      things: [
        { shape: "ramo", at: [26.6, 0.25, 1008.35], yaw: 0.4 },
        // Whoever has a candle can leave it by the door of the Lumbreras, where others burnt down.
        { shape: "velas", at: [26.6, 0.25, 1007.8], yaw: Math.PI / 2, size: 0.62, until: "cementerio_vela" },
        { shape: "velas", at: [26.6, 0.25, 1007.8], yaw: Math.PI / 2, after: "cementerio_vela", lit: [[-0.035, 0.163, -0.02], [0.03, 0.113, -0.035], [0.005, 0.073, 0.04]] },
      ],
    },
    { kind: "litter", leaves: 44, bags: 2 },
    COPTER,
  ],
  ayuelos: [
    // Where one arrives, on the avenue, and on the pavement along the mall.
    { kind: "flock", count: 20, homes: [{ x: 987.6, z: -22, around: 2.8, high: 11, wide: 8 }, { x: 988.5, z: 6, around: 3, high: 11, wide: 8 }] },
    { kind: "flock", count: 14, homes: [{ x: 1147, z: 61.4, around: 2.6, high: 13, wide: 7 }, { x: 1155.6, z: 91, around: 1.7, high: 13, wide: 7 }] },
    { kind: "things", things: [{ shape: "olla", at: [1111.98, 0.9, 39.52], yaw: Math.PI }] },
    { kind: "steam", at: [1111.98, 1.24, 39.52], high: 1.7, wide: 0.34 },
    {
      kind: "lamps",
      lamps: [
        // The burner under the pot; and in the police post the radio and the light on its mast.
        { at: [1112.24, 0.96, 39.52], color: "#ff8a3c", wide: 0.42, how: "weak" },
        { at: [1151.72, 1.12, 144.42], color: "#48e07a", wide: 0.2, how: "steady", after: "hayuelos_radio" },
        { at: [1150.4, 7.38, 143.4], color: "#ff4a36", wide: 2.2, power: 1.3, how: "slow", after: "hayuelos_radio" },
      ],
    },
    { kind: "litter", leaves: 24, bags: 7 },
    COPTER,
  ],
  instituto: [
    { kind: "kettle", count: 7, seated: 0, over: { x: 1003, z: 985, wide: [18, 36], high: [28, 42] }, perches: [] },
    { kind: "flock", count: 16, homes: [{ x: 985, z: 971.2, around: 2.6, high: 17, wide: 8 }, { x: 1003, z: 970.4, around: 2.8, high: 17, wide: 8 }] },
    {
      kind: "things",
      things: [
        // The switchboard on the pier by the garden door, and its lever: down, then up.
        { shape: "tablero", at: [1009.7, 1.42, 1036.55], yaw: Math.PI / 2 },
        { shape: "palanca", at: [1009.5, 1.32, 1036.74], yaw: Math.PI / 2, roll: Math.PI, until: "instituto_luz" },
        { shape: "palanca", at: [1009.5, 1.32, 1036.74], yaw: Math.PI / 2, after: "instituto_luz" },
      ],
    },
    {
      kind: "lamps",
      lamps: [
        { at: [1009.5, 1.75, 1036.4], color: "#ff4a36", wide: 0.22, how: "slow" },
        { at: [1009.5, 1.75, 1036.52], color: "#48e07a", wide: 0.22, how: "steady", after: "instituto_luz" },
      ],
    },
    { kind: "drips", drops: [{ x: 1005.4, z: 1033, from: 3, floor: 0.15, every: 2.7 }, { x: 984.6, z: 999.2, from: 3, floor: 0.15, every: 3.9 }, { x: 1017.8, z: 999.8, from: 3, floor: 0.15, every: 3.3 }] },
    { kind: "litter", leaves: 34, bags: 3 },
    COPTER,
  ],
  aeropuerto: [
    { kind: "kettle", count: 8, seated: 3, over: { x: -992, z: 800, wide: [22, 48], high: [22, 40] }, perches: [[-972.88, 2.5, 857.88], [-1005.12, 9.32, 894.62], [-982.88, 9.32, 894.62], [-1025.38, 9.32, 894.62], [-962.62, 9.32, 894.62]] },
    {
      kind: "lamps",
      lamps: [
        ...RUNWAY,
        // The last aircraft: a green and a red wing tip, its tail, and the two beacons that swell slowly.
        { at: [-1018.02, -3.96, 867.55], color: "#ff4a36", wide: 0.4, how: "slow" },
        { at: [-992.4, -0.78, 833.3], color: "#48e07a", wide: 1.3, how: "steady" },
        { at: [-992.4, -0.78, 866.7], color: "#ff4a36", wide: 1.3, how: "steady" },
        { at: [-978.6, 6.9, 849.9], color: "#fff2cf", wide: 1.4, how: "steady" },
        { at: [-996, 1.12, 850], color: "#ff3d2c", wide: 2.4, how: "slow" },
        { at: [-978.6, 7.2, 849.9], color: "#ff3d2c", wide: 1.6, how: "slow", turn: 2 },
      ],
    },
    { kind: "things", things: [{ shape: "consola", at: [-1018.1, -4.8, 867.7], yaw: 2.6, solid: 0.34 }] },
    { kind: "cloth", sleeves: [[-1012, -4.86, 824]] },
    { kind: "litter", leaves: 6, bags: 10 },
    COPTER,
  ],
};
