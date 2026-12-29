import type { Lost } from "./infected";
import { look, PLAIN } from "./looks";
import type { Point } from "./routes";

/** Who is where on Day 23. A zone under the open sky needs a line in HAUNTS, and
 *  places to wander: marks of its level called `ronda_1`, `ronda_2`… */

/** The models that there are: how deep the voice is, below 1 deeper, and how far a
 *  shove carries them, where it is less than usual. */
export type Kind = "infectado_ruana" | "infectado_hincha" | "infectado_senora";
export const KINDS: Record<Kind, { pitch: number; shove?: number }> = {
  infectado_ruana: { pitch: 0.88 },
  infectado_hincha: { pitch: 1 },
  /** She is smaller. */
  infectado_senora: { pitch: 1.24, shove: 0.85 },
};

export interface Haunt {
  /** Those who have a place and ways of their own. */
  known?: readonly Omit<Lost, "pitch" | "look">[];
  /** Whether they look just like the models. */
  plain?: true;
  /** How many of each kind there are besides, who share the marks of the level. */
  crowd?: Partial<Record<Kind, number>>;
  /** Marks where none of the crowd goes: a way that can be crouched along. */
  spared?: readonly string[];
  /** Where they go at all; without it, wherever there is room. */
  within?: (x: number, z: number) => boolean;
  /** Where the living hold out: from x to x and from z to z. None of these lives there,
   *  and whoever chases him stays at the door. */
  shelters?: readonly (readonly [fromX: number, toX: number, fromZ: number, toZ: number])[];
}

export const sheltered = ({ shelters = [] }: Haunt, x: number, z: number): boolean => shelters.some(([a, b, c, d]) => x > a && x < b && z > c && z < d);

export const HAUNTS: Record<string, Haunt> = {
  // The arepa seller stays by the cart where his neighbour used to stand; the other
  // two are beyond the taxi and in the cross street, so that one meets them one
  // after the other. No shops and no houses.
  street: {
    plain: true,
    known: [
      { id: "infectado_ruana", file: "infectado_ruana", calls: true, zone: [[-2.6, -4.3], [0.4, -6.4], [-0.6, -2.6], [0.3, -4.2], [-2.7, -7.4]] },
      { id: "infectado_hincha", file: "infectado_hincha", zone: [[-2.9, -18.4], [-0.9, -19.4], [2.9, -17.4], [-3.6, -22.4], [-0.6, -16.6]] },
      { id: "infectado_senora", file: "infectado_senora", zone: [[6.5, -27.5], [9.5, -23], [5.4, -33.5], [11.5, -31], [4.6, -22.6]] },
    ],
    within: (x, z) => (Math.abs(x) < 3.74 && z > -20.5 && z < 15.4) || (z > -37.3 && z < -18.7 && x > -34.0 && x < 18.6 && (z < -19.9 || Math.abs(x) > 8)) || (x > 3.7 && x < 18.6 && z > 3.6 && z < 6.2) || (x > 16.0 && x < 18.6 && z > -18.8 && z < 6.2),
  },
  // The avenue, the square with the sails, the pavement and the houses of Carrera 82, the
  // open car park and Calle 20 under its slab. The level has no marks for them.
  ayuelos: {
    known: [
      { id: "ayuelos-1", file: "infectado_ruana", zone: [[980, 28], [979.5, 12], [992, 14], [980.5, 50], [992, 39]] },
      { id: "ayuelos-2", file: "infectado_hincha", zone: [[1030, 46], [1022, 58], [1036, 36], [1028, 61], [1040, 26]] },
      { id: "ayuelos-3", file: "infectado_senora", zone: [[1150, 60], [1148, 44], [1151, 20], [1155.5, 78], [1148, 74]] },
      { id: "ayuelos-4", file: "infectado_hincha", zone: [[1162.5, 50], [1162, 72], [1171.8, 86], [1163, 104], [1171.8, 60]] },
      { id: "ayuelos-5", file: "infectado_senora", zone: [[1023, 146], [1026, 158], [1038.4, 168], [1021, 178], [1030, 186]] },
      { id: "ayuelos-6", file: "infectado_ruana", zone: [[1080, 115.5], [1100, 115], [1092, 104.5], [1070, 110], [1110, 122]] },
      // In the passage of the flats, behind the gate that can be shut.
      { id: "ayuelos-7", file: "infectado_ruana", zone: [[1175.6, 108], [1175.8, 112], [1175.6, 116], [1175.9, 119.6]] },
    ],
    // The refuge in the mall: its hall with the shops, and the ramp with the inspection.
    shelters: [[1110.8, 1137.4, 17, 78.1], [1116.8, 1131.2, 77, 99.6]],
  },
  // The church of the Jiménez is a refuge, and one of the marks lies in its nave.
  centro: { crowd: { infectado_hincha: 4, infectado_senora: 3, infectado_ruana: 3 }, shelters: [[-919, -899, -75, -32.2]] },
  centro_oeste: { crowd: { infectado_hincha: 5, infectado_senora: 4, infectado_ruana: 3 } },
  cementerio: { crowd: { infectado_senora: 2, infectado_ruana: 2 } },
  // The booth at the gate, where the family stays.
  instituto: {
    known: [
      // Whoever waits for these two to go gets from the door to the fridge unseen.
      { id: "instituto-sala", file: "infectado_senora", zone: [[1008.4, 988.4], [1007.6, 990], [1008, 987.6]] },
      { id: "instituto-corredor", file: "infectado_hincha", zone: [[1003, 999.5], [984, 999.4], [990, 999.5], [979, 999.4]] },
      { id: "instituto-fondo", file: "infectado_ruana", zone: [[986, 1008], [990, 1012], [982, 1012]] },
      { id: "instituto-patio", file: "infectado_hincha", zone: [[1012, 1015], [1020, 1014], [1004, 1016]] },
      { id: "instituto-planta", file: "infectado_senora", zone: [[1006, 1028], [1014, 1029], [1000, 1026]] },
    ],
    crowd: { infectado_hincha: 4, infectado_senora: 3, infectado_ruana: 1 },
    spared: ["ronda_7", "ronda_8", "ronda_16", "ronda_17", "ronda_18"],
    shelters: [[1050.4, 1054.1, 945.2, 949.2]],
  },
  aeropuerto: { crowd: { infectado_hincha: 4, infectado_senora: 4, infectado_ruana: 2 } },
  // The only silent place: whoever stayed in the church, and two more.
  monserrate: { crowd: { infectado_senora: 1, infectado_ruana: 1, infectado_hincha: 1 } },
};

/** How a level names the places where they wander. */
const ROUNDS = /^(ronda|roam|errante)_/;
/** Metres around the place where he arrives in which none of these lives. */
const WELCOME = 25;
/** Places that somebody without one of their own goes round, home included. */
const ROUND = 4;

const gap = (a: Point, b: Point) => Math.hypot(a[0] - b[0], a[1] - b[1]);

/** Everybody of a zone, always the same ones in the same order: the game remembers
 *  them by name.
 *  @param marks of the level
 *  @param from where he arrives: they live far from there, and from each other
 *  @param free the nearest place where one fits, or null */
export function crowd(level: string, marks: Record<string, readonly number[]>, from: Point, free: (spot: Point) => Point | null): Lost[] {
  const haunt = HAUNTS[level]!;
  const fit = (spots: readonly Point[]) => spots.flatMap((spot) => {
    const place = free(spot);
    return place ? [place] : [];
  });
  const same = new Map<Kind, number>();
  const dressed = (one: Omit<Lost, "pitch" | "look">): Lost => {
    const turn = same.get(one.file) ?? 0, own = haunt.plain ? PLAIN : look(level, one.id, one.file, turn);
    same.set(one.file, turn + 1);
    return { ...one, look: own, pitch: KINDS[one.file].pitch * own.pitch };
  };
  const known = (haunt.known ?? []).map((one) => dressed({ ...one, zone: fit(one.zone) }));
  const spots = fit(Object.entries(marks).flatMap(([name, [x, , z]]): Point[] => (ROUNDS.test(name) && !haunt.spared?.includes(name) ? [[x!, z!]] : []))).filter((spot) => gap(spot, from) > WELCOME);
  const kinds = Object.entries(haunt.crowd ?? {}) as [Kind, number][];
  // One of each kind in turn, so that twins do not live next to each other.
  const files = Array.from({ length: Math.max(0, ...kinds.map(([, count]) => count)) }, (_, turn) => kinds.flatMap(([kind, count]) => (turn < count ? [kind] : []))).flat();
  const homes: Point[] = [from];
  const others = files.flatMap((file, i): Lost[] => {
    if (!spots.length) return [];
    const lonely = (spot: Point) => Math.min(...homes.map((home) => gap(home, spot)));
    const home = spots.reduce((best, spot) => (lonely(spot) > lonely(best) ? spot : best));
    homes.push(home);
    const zone = [...spots].sort((a, b) => gap(a, home) - gap(b, home)).slice(0, ROUND);
    return [dressed({ id: `${level}-${i + 1}`, file, zone })];
  });
  const all = [...known, ...others].filter(({ zone }) => zone.length);
  if (all.length < known.length + files.length) console.warn("No room for everybody in", level);
  return all;
}
