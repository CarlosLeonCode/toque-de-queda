import type { Kind } from "./haunts";

/** What makes one of them differ from another of the same model. */
export interface Look {
  /** Colours of the model, and what they are on this one. */
  dyes: readonly (readonly [from: string, to: string])[];
  /** Shares of the height and of the pace of the model, and of the voice. */
  tall: number;
  haste: number;
  pitch: number;
}

/** As the model is. */
export const PLAIN: Look = { dyes: [], tall: 1, haste: 1, pitch: 1 };

/** The colours of a garment in the model, and others that it may have, tone by tone. */
interface Garment {
  own: readonly string[];
  others: readonly (readonly string[])[];
}

const SKIN: Garment = { own: ["a9b08c", "858e68", "bec4a4"], others: [["9da69c", "7a8479", "b4bcb2"], ["b8ab88", "938561", "ccc0a0"]] };

/** The first garment is what one sees from afar: no two neighbours have the same.
 *  Blood stays as it is. */
const WARDROBE: Record<Kind, readonly Garment[]> = {
  infectado_ruana: [
    { own: ["8a5a36", "5f3b24", "a8352a"], others: [["8f8b85", "5d5b59", "33405c"], ["3f6b8f", "2a4560", "d9a13a"], ["5f8a4e", "33573a", "c98a2b"]] },
    { own: ["3a3029", "544538"], others: [["b9a27a", "d0bb93"], ["23262e", "353a45"]] },
    { own: ["46505e", "353d49", "5b6675"], others: [["6b5a45", "524433", "7f6c55"], ["3a3a40", "2b2b30", "4b4b52"]] },
    { own: ["efe7d6"], others: [["7f97a8"], ["c7a25c"]] },
    { own: ["d8d3c4", "b9b2a0"], others: [["7fa0bf", "6485a3"], ["c98f5a", "a87242"]] },
    SKIN,
  ],
  infectado_hincha: [
    { own: ["ffc933", "f7b011"], others: [["2f8f57", "237044"], ["2f6fbf", "24589a"], ["e8732c", "c85c1c"], ["e6e2d6", "cbc6b8"], ["7a4fa0", "613c82"]] },
    { own: ["234a74", "2e5e92", "2f4a66"], others: [["2b2d33", "43464e", "36383f"], ["6e6552", "857b66", "7a705b"], ["5b7896", "7391b0", "4d6782"]] },
    { own: ["2c2623"], others: [["5a3a22"], ["8a6a3c"]] },
    { own: ["e9e4d6", "d83a2b"], others: [["2a2c31", "e9e4d6"], ["b8463a", "e9e4d6"]] },
    SKIN,
  ],
  infectado_senora: [
    { own: ["8a4a6b", "6d3853"], others: [["3e7c7a", "2f605f"], ["c2873a", "9e6b2a"], ["5a7fa8", "456587"], ["a9552f", "86421f"]] },
    { own: ["3d4a3e", "2e3930"], others: [["5a4636", "453527"], ["38405e", "2a3048"], ["6e6a66", "56524f"]] },
    { own: ["a5a29b"], others: [["3a302a"], ["7a5236"], ["d5d1c8"]] },
    { own: ["8f3c24", "a33b2c"], others: [["2f5c4a", "3b7560"], ["3b3b40", "55555c"]] },
    SKIN,
  ],
};

/** From the least to the most of each share. */
const TALL = [0.95, 1.06], HASTE = [0.88, 1.12], PITCH = [0.93, 1.08];

/** Always the same numbers between 0 and 1 for the same name. */
function chance(name: string): () => number {
  let seed = 2166136261;
  for (const letter of name) seed = Math.imul(seed ^ letter.charCodeAt(0), 16777619);
  return () => {
    seed = (seed + 0x6d2b79f5) | 0;
    let mixed = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    mixed = (mixed + Math.imul(mixed ^ (mixed >>> 7), 61 | mixed)) ^ mixed;
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

/** How somebody looks, whenever he comes back.
 *  @param turn how many of the same model there are before this one */
export function look(level: string, id: string, kind: Kind, turn: number): Look {
  const next = chance(id), first = Math.floor(chance(level + kind)() * 97);
  const between = ([least, most]: readonly number[]) => least! + next() * (most! - least!);
  const dyes = WARDROBE[kind].flatMap(({ own, others }, i) => {
    const pick = (i ? Math.floor(next() * 97) : first + turn) % (others.length + 1);
    return pick ? own.map((from, tone) => [from, others[pick - 1]![tone]!] as const) : [];
  });
  return { dyes, tall: between(TALL), haste: between(HASTE), pitch: between(PITCH) };
}
