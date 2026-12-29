import type { StoreId } from "../items";
import type { Laid, StoryState } from "./state";
import type { Place } from "./types";

type Dish = readonly [x: number, y: number, z: number, yaw: number];

/** Where E does the things of the day, in one of the places where they have lived. */
export interface Home {
  level: string;
  table: { x: number; y: number; z: number; radius: number };
  door: Place;
  bed: Place;
  /** Where the plates stand; hers goes in at once where others would see it. */
  dishes: { madre: Dish; padre: Dish; lucia: Dish | null };
  /** Where he leaves her plate and stays with her. */
  before: readonly [x: number, y: number, z: number];
  /** Where the suitcase stands that she is in, if she stays in it. */
  bag?: Omit<Laid, "level">;
  /** What keeps what they have brought, where that is no furniture of the level. */
  trunk?: { x: number; y: number; z: number; radius: number };
  /** Where he gets up; in the flat the level knows it. */
  wake: Omit<Laid, "level"> | null;
  /** Nobody stays there: it has no table, no bed and no door. */
  bare?: true;
  /** What keeps their food. */
  stores: readonly StoreId[];
  /** Where her knocks are heard out of doors, and how far. */
  outside: { reach: number; x: number; z: number } | null;
}

export const HOMES: Record<StoryState["home"], Home> = {
  tower: {
    level: "tower",
    table: { x: 5.75, y: 12.75, z: 21.95, radius: 0.4 }, // its near side: the radio stands behind it
    door: { mark: "use_lucia_door", ahead: 0.9, up: 1.25, radius: 0.45 },
    bed: { mark: "use_bed", ahead: 0.75, up: 0.45, radius: 0.5 },
    dishes: { madre: [5.42, 12.594, 21.88, 0.4], padre: [5.9, 12.594, 21.72, -0.3], lucia: [4.14, 11.846, 23.52, 0.9] },
    before: [4.14, 11.846, 23.52],
    wake: null,
    stores: ["alacena"],
    outside: { reach: 34, x: 0, z: 14.4 },
  },
  // The refuge of the mall: a mattress by the wall of the closet, and a table of the food court.
  ayuelos: {
    level: "ayuelos",
    table: { x: 1127.1, y: 0.98, z: 40.95, radius: 0.5 },
    door: { x: 1134.1, y: 1.3, z: 69.95, radius: 0.42 },
    bed: { x: 1135.7, y: 0.5, z: 66.6, radius: 0.5 },
    dishes: { madre: [1126.72, 0.914, 41.0, 0.4], padre: [1127.52, 0.914, 41.06, -0.3], lucia: null },
    before: [1133.8, 0.15, 69.95],
    trunk: { x: 1133.7, y: 0.72, z: 66.98, radius: 0.42 }, // the two blue suitcases by the mattress
    wake: { x: 1134.2, y: 0.15, z: 66.2, yaw: Math.PI / 2 },
    stores: ["maleta"],
    outside: null,
  },
  // The booth of the guard at the gate of the institute: a desk, a chair and a door.
  instituto: {
    level: "instituto",
    table: { x: 1050.95, y: 1, z: 947.3, radius: 0.36 },
    door: { x: 1053.25, y: 0.75, z: 948.2, radius: 0.42 },
    bed: { x: 1052.05, y: 0.6, z: 946.6, radius: 0.4 },
    dishes: { madre: [1050.72, 0.905, 947.3, 0.4], padre: [1050.98, 0.905, 947.02, -0.3], lucia: [1052.75, 0.156, 948.4, 0.9] },
    before: [1052.6, 0.15, 948.1],
    bag: { x: 1053.25, y: 0.156, z: 948.2, yaw: Math.PI / 2 },
    trunk: { x: 1050.95, y: 0.45, z: 946.75, radius: 0.32 },
    wake: { x: 1051.7, y: 0.15, z: 947.9, yaw: -Math.PI / 2 },
    stores: ["maleta"],
    outside: null,
  },
  // The ramp of the airport, where the last day begins.
  aeropuerto: {
    level: "aeropuerto",
    bare: true,
    table: { x: -899, y: -0.6, z: 999, radius: 0 },
    door: { x: -899, y: -0.6, z: 999, radius: 0 },
    bed: { x: -899, y: -0.6, z: 999, radius: 0 },
    dishes: { madre: [-899, -1.3, 999, 0], padre: [-899, -1.3, 999, 0], lucia: null },
    before: [-899, -1.3, 999],
    bag: { x: -902.2, y: -1.21, z: 1000.3, yaw: Math.PI / 2 },
    wake: { x: -899, y: -1.32, z: 999, yaw: 1.57 },
    stores: ["maleta"],
    outside: null,
  },
};
