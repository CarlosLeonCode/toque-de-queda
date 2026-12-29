import type { StoryView } from "../story/types";
import { CALLS, CHURCH, MOTHER, MOTHER_AWAY, MOTHER_CAMP, MOTHER_HURT, QUEUE, REFUGE, type Say } from "./lines";

/** Where somebody stays, and what they do there. Metres of the level. */
export interface Habit {
  /** Name of the gesture, in gente_clips.glb or vecinos_clips.glb. */
  clip: string;
  at: readonly [x: number, z: number];
  /** The way they look, as x and z. */
  looks: readonly [x: number, z: number];
  /** Height over the floor of what they lie on. Seats need none: their feet are on the floor. */
  up?: number;
  /** Not reached on foot: they are there, or not, when he comes. */
  still?: boolean;
  /** Only then; the first one that fits is taken. */
  when?: (story: StoryView) => boolean;
  /** Height of the floor there, where it is another one. */
  floor?: number;
}

/** One of those who are still alive. */
export interface Resident {
  /** Is there at all only then. */
  when?: (story: StoryView) => boolean;
  /** In public/models/. */
  file: string;
  /** Shown before what they say, for those one knows. */
  name?: string;
  /** What E offers. */
  words: string;
  lines: readonly Say[];
  habits: readonly Habit[];
  /** Between two habits that are reached on foot, from the first to the second. */
  way?: readonly (readonly [x: number, z: number])[];
  /** Seconds at one of them, more or less. */
  stay?: number;
  /** Metres from which they notice that he has come in. */
  notices?: number;
  /** Has work to do: turns round only when spoken to, and goes back to it. */
  works?: boolean;
  /** Coughs now and then. */
  coughs?: boolean;
  /** E does something else before them now than talk. */
  mute?: (story: StoryView) => boolean;
  /** The errand that they hand something over for. */
  errand?: string;
  /** Height of their floor, where it is not the one of the others. */
  floor?: number;
  /** What they call out by themselves, one at each visit, and from how many metres. */
  calls?: { words: readonly string[]; within: number };
}

/** Those of one level. */
export interface Household {
  /** Height of their floor. */
  floor: number;
  /** Metres from the camera within which they are drawn and move. */
  reach: number;
  /** Metres up or down past which nobody sees them, where that is not one storey. */
  storey?: number;
  people: readonly Resident[];
}

/** What he has done for each of those who stand in the last queue. */
const HELPED = { mama_bebe: "leche_bebe", libreta: "aporte_ayuelos", costurera: "cinta_costurera", aguatero: "razon_iglesia", vecino_camiseta: "paso_cerrado" } as const;

/** They have left the tower. */
export const MOVED = "mudanza";
/** And the refuge too. */
const LEFT = "salida_instituto";

/** After Day 23, by level. Nobody lives where silence is what the place is about:
 *  the cemetery, the institute and the airport. */
export const RESIDENTS: Record<string, Household> = {
  tower: {
    floor: 11.84,
    reach: 13,
    people: [
      {
        file: "madre",
        when: (story) => !story.has(MOVED),
        words: "Hablar con ella",
        lines: MOTHER,
        habits: [
          { clip: "watch", at: [8.62, 21.03], looks: [0.12, -1] },
          { clip: "counter", at: [8.74, 24.03], looks: [1, 0.1] },
          { clip: "sofa", at: [7.66, 21.8], looks: [1, 0], still: true },
        ],
        way: [[8.92, 21.35], [8.92, 22.35], [8.3, 22.6], [8.1, 23.4], [8.2, 23.85]],
        stay: 55,
        notices: 6,
      },
    ],
  },

  // The church, which was a refuge until the bus to Tunja left.
  centro: {
    floor: 0.15,
    reach: 26,
    people: [
      {
        file: "senora_velas",
        words: "Hablar con la señora",
        lines: CHURCH.lady,
        // Behind the table of the soup, her face to the door.
        habits: [{ clip: "cold", at: [-910.05, -39.98], looks: [0, 1] }],
        notices: 7,
        coughs: true,
        errand: "velas_por_sedante",
      },
      {
        file: "abuelo_banca",
        words: "Hablar con el señor",
        lines: CHURCH.old,
        habits: [{ clip: "warm", at: [-915.95, -44.68], looks: [-0.35, -1] }],
        errand: "fosforos_banca",
      },
      { file: "durmiente", words: "Mirar", lines: CHURCH.asleep, habits: [{ clip: "sleep", at: [-916.93, -52.9], looks: [0, -1], up: 0.15 }] },
    ],
  },

  // San Victorino: a balcony over the corner, with the whole square in view.
  centro_oeste: {
    floor: 6.77,
    reach: 48,
    storey: 14,
    people: [
      {
        file: "vecino_balcon",
        name: "Desde el balcón",
        words: "Hablar con el vecino",
        lines: [],
        habits: [{ clip: "lean", at: [-1427.88, 55.33], looks: [-0.6, -0.8] }],
        calls: { words: CALLS.balcony, within: 21 },
      },
    ],
  },

  // The refuge in the mall, from the inspection to the infirmary.
  instituto: {
    floor: 0.15,
    reach: 14,
    people: [
      {
        file: "madre",
        when: (story) => story.has(LEFT) && !story.has("madre_herida"),
        words: "Hablar con ella",
        lines: MOTHER_CAMP,
        habits: [
          { clip: "cold", at: [1053.2, 946.5], looks: [-0.8, 0.6], when: (story) => !story.has("dosis") },
          // Outside the last laboratory, with her back to its wall.
          { clip: "listen", at: [1027.35, 1008.75], looks: [1, -0.25] },
        ],
        way: [[1027.2, 1009.6], [1027.3, 1009.1]],
      },
    ],
  },
  aeropuerto: {
    floor: -1.3,
    reach: 40,
    storey: 9,
    people: [
      { file: "madre", when: (story) => story.has("madre_herida") && !story.has("lucia_afuera"), words: "Hablar con ella", lines: MOTHER_HURT, habits: [{ clip: "wounded", at: [-902.4, 998.2], looks: [1, 0.1] }] },
      // The last queue: the doctor is always there, and of the others whoever he has helped.
      { file: "doctor_rincon", name: "Doctor Rincón", floor: -4.8, when: (story) => story.has("madre_herida") && !story.has("subieron"), mute: (story) => story.has("elige"), words: "Hablar con el doctor", lines: QUEUE.doctor, habits: [{ clip: "idle", at: [-1006.2, 862.6], looks: [-0.5, 0.85] }] },
      ...(["mama_bebe", "libreta", "costurera", "aguatero", "vecino_camiseta"] as const).map((file, i): Resident => ({
        file,
        floor: -4.8,
        when: (story) => story.has("madre_herida") && story.has(HELPED[file]),
        words: "Hablar",
        lines: QUEUE[file],
        works: true,
        // Those who threw them out turn their backs.
        habits: ([[-1, -0.3], [0.5, -0.85]] as const).map((looks, turned) => ({ clip: file === "mama_bebe" ? "cradle" : "cold", at: [-1004.7 + i * 1.25, 861.9 + (i % 2) * 0.7] as const, looks, when: (story: StoryView) => story.has("echados") === !!turned })),
        way: [[-1004.7 + i * 1.25, 862.6], [-1004.7 + i * 1.25, 862.3]],
      })),
    ],
  },
  ayuelos: {
    floor: 0.15,
    reach: 24,
    people: [
      {
        file: "centinela",
        mute: (story) => (story.has("entrando") && !story.has("entraron")) || (story.has("sale_maleta") && !story.has(LEFT)),
        words: "Hablar con la centinela",
        lines: REFUGE.guard,
        // Beside the foot of the ramp, looking at whoever comes from the street.
        habits: [{ clip: "guard", at: [1126.5, 90.6], looks: [-0.1, 1] }],
        floor: -0.99,
        notices: 7,
        calls: { words: CALLS.guard, within: 6.5 },
      },
      {
        file: "madre",
        when: (story) => story.has(MOVED) && !story.has(LEFT),
        words: "Hablar con ella",
        lines: MOTHER_AWAY,
        habits: [
          // Outside with the suitcase, beside the guard while he is searched, and by their mattress.
          { clip: "cold", at: [1127.3, 104.1], looks: [-0.7, 0.6], floor: -0.93, when: (story) => !story.has("entrando") },
          { clip: "idle", at: [1124.7, 91.7], looks: [0.85, -0.5], floor: -0.99, when: (story) => !story.has("lucia_escondida") || story.has("sale_maleta") },
          { clip: "cold", at: [1132.9, 64.6], looks: [0.9, 0.5], when: (story) => !story.has("sale_maleta") },
        ],
        // She comes in behind him.
        way: [[1124.5, 98.3], [1124.6, 95.2]],
        stay: Infinity,
        notices: 5,
      },
      {
        // Goes round between the hall and the store, day and night.
        file: "vecino_camiseta",
        words: "Hablar con el de la ronda",
        lines: REFUGE.round,
        habits: [{ clip: "guard", at: [1122.4, 75.4], looks: [0, 1] }, { clip: "guard", at: [1132.0, 73.7], looks: [0.55, -0.85] }],
        way: [[1126.4, 74.3], [1128.0, 73.0], [1130.4, 73.0]],
        stay: 14,
        works: true,
      },
      { file: "costurera", words: "Hablar con la costurera", lines: REFUGE.mender, habits: [{ clip: "mend", at: [1116.0, 66.9], looks: [0.34, -0.94] }], errand: "cinta_costurera" },
      { file: "durmiente_b", words: "Mirar", lines: REFUGE.asleep, habits: [{ clip: "sleep", at: [1111.7, 63.0], looks: [0, -1], up: 0.16 }] },
      { file: "mama_bebe", words: "Hablar con la mamá del niño", lines: REFUGE.mother, habits: [{ clip: "cradle", at: [1127.9, 60.15], looks: [-1, 0] }], errand: "leche_bebe" },
      { file: "aguatero", words: "Hablar con el muchacho", lines: REFUGE.water, habits: [{ clip: "cold", at: [1135.3, 52.4], looks: [1, -0.25] }], coughs: true, errand: "razon_iglesia" },
      { file: "cocinero", words: "Hablar con el cocinero", lines: REFUGE.cook, habits: [{ clip: "stir", at: [1112.62, 39.52], looks: [-1, 0] }], works: true },
      { file: "libreta", words: "Hablar con el de la libreta", lines: REFUGE.notebook, habits: [{ clip: "tally", at: [1113.2, 37.2], looks: [0.4, -0.9] }], works: true, errand: "aporte_ayuelos" },
      { file: "doctor_rincon", name: "Doctor Rincón", words: "Hablar con el doctor", lines: REFUGE.doctor, mute: (story) => story.day === 29 && !story.has("medicinas_rincon"), errand: "medicinas_rincon", habits: [{ clip: "wounded", at: [1112.3, 24.88], looks: [0, 1] }] },
      { file: "radista", words: "Hablar con el del radio", lines: REFUGE.radio, mute: (story) => story.day === 30 && !story.has("oyo_vuelo") && !story.has(LEFT), habits: [{ clip: "listen", at: [1135.4, 24.1], looks: [1, 0] }] },
    ],
  },
};
