import type { ItemId } from "./items";
import type { Clash } from "./sound";

/** The parts of handling a gun, by the names of the clips that he sees. */
export const STEPS = ["lista", "apunta", "dispara", "corre", "abre", "bala", "cierra", "recarga", "cartucho"] as const;
export type Step = (typeof STEPS)[number];
/** What his left fingers bring to it. */
export type Loose = "bala_suelta" | "cartucho_suelto" | "pistola_magazine";

type Line = readonly (readonly [second: number, value: number])[];
interface Note {
  seconds: number;
  /** How far each part of the gun is open, in degrees or metres. */
  parts?: Readonly<Record<string, Line>>;
  when?: Partial<Record<"take" | "in" | "in2" | "drop" | "meets", number>>;
  /** How far his left hand is closed, where it is not as ever. */
  shuts?: Line;
}

export interface Gun {
  /** Of the clips that he sees. */
  view: "revolver" | "pistola" | "celador" | "doble";
  /** Whether it needs both hands. */
  both?: boolean;
  holds: number;
  ammo: ItemId;
  brings: Loose;
  /** Of one round: "bala" or "cartucho". */
  round: "bala" | "cartucho";
  clash: Clash;
  /** Metres at which it is heard. */
  loud: number;
  pellets: number;
  /** Radians that a shot may miss by when he stands and aims. */
  spread: number;
  reach: number;
  /** Seconds from one shot to the next, and to bring it up. */
  rest: number;
  raise: number;
  /** Up to where, and how far aside, it knocks down everybody at once. */
  blast?: { reach: number; arc: number };
  /** Radians that it throws the view up. */
  kick: number;
  /** Radians that it has to point lower in his fist: he holds it with the clips of another. */
  droops?: number;
  steps: Partial<Record<Step, Note>>;
}

const SHOT = 0.3, LONG = 0.4;
/** Moments of the clips, in seconds, as armado.py and vista.py have them. */
const GUNS: Readonly<Record<string, Gun>> = {
  revolver: {
    view: "revolver", holds: 6, ammo: "balas_revolver", brings: "bala_suelta", round: "bala", clash: "revolver", loud: 40, pellets: 1, spread: 0.004, reach: 45, rest: 0.5, raise: 0.2, kick: 0.03, droops: 0.075,
    steps: {
      dispara: { seconds: SHOT, parts: { revolver_hammer: [[0, 42], [0.0167, 0]] } },
      abre: { seconds: 0.6, parts: { revolver_crane: [[0.15, 0], [0.25, 105]] } },
      bala: { seconds: 0.6, parts: { revolver_crane: [[0, 105]], revolver_cylinder: [[0.0667, 0], [0.2, 60]] }, when: { take: 0.2667, in: 0.5833 } },
      cierra: { seconds: 0.5, parts: { revolver_crane: [[0.0833, 105], [0.1833, 0]] } },
    },
  },
  pistola: {
    view: "pistola", holds: 12, ammo: "balas_pistola", brings: "pistola_magazine", round: "bala", clash: "pistola", loud: 40, pellets: 1, spread: 0.009, reach: 40, rest: 0.24, raise: 0.17, kick: 0.018,
    steps: {
      dispara: { seconds: SHOT, parts: { pistola_slide: [[0, 0], [0.0167, 0.036], [0.05, 0.036], [0.0833, 0]] } },
      recarga: {
        seconds: 1.6,
        parts: { pistola_magazine: [[0.2, 0], [0.3167, 0.1], [0.7, 0.1], [0.8167, 0]], pistola_slide: [[1.05, 0], [1.1667, 0.036], [1.2, 0.036], [1.2333, 0]] },
        when: { drop: 0.3167, take: 0.4167, meets: 0.7167, in: 0.8167 },
        shuts: [[0, 0.3], [0.6667, 0.4], [0.9333, 0.4], [1.0333, 0.7], [1.2667, 0.7], [1.6, 0.3]],
      },
    },
  },
  escopeta_celador: {
    view: "celador", both: true, holds: 5, ammo: "cartuchos", brings: "cartucho_suelto", round: "cartucho", clash: "escopeta", loud: 60, pellets: 9, blast: { reach: 5, arc: 0.24 }, spread: 0.05, reach: 22, rest: 0.4, raise: 0.25, kick: 0.05,
    steps: {
      dispara: { seconds: LONG },
      corre: { seconds: 0.5, parts: { escopeta_celador_pump: [[0.05, 0], [0.1833, 0.095], [0.2333, 0.095], [0.3667, 0]] } },
      cartucho: { seconds: 0.7, when: { take: 0.3167, in: 0.6833 }, shuts: [[0, 0.35]] },
    },
  },
  escopeta_doble: {
    view: "doble", both: true, holds: 2, ammo: "cartuchos", brings: "cartucho_suelto", round: "cartucho", clash: "escopeta_doble", loud: 60, pellets: 14, blast: { reach: 6.5, arc: 0.3 }, spread: 0.06, reach: 24, rest: 0.45, raise: 0.28, kick: 0.07,
    steps: {
      dispara: { seconds: LONG },
      recarga: {
        seconds: 2.2,
        parts: { escopeta_doble_barrels: [[0.25, 0], [0.4333, 38], [1.5667, 38], [1.7167, 0]] },
        when: { take: 0.7833, in: 1.1, in2: 1.3167 },
        shuts: [[0.4667, 0.8], [0.6667, 0.35], [1.4, 0.35], [1.5333, 0.8]],
      },
    },
  },
};

export const gunOf = (id: string | null): Gun | null => (id && GUNS[id]) || null;

/** The clip of his body for a step. The guns of one hand share some, and so do
 *  both shotguns. */
export function clipOf({ view, both }: Gun, step: Step): string {
  if (step === "lista" || step === "apunta" || step === "dispara") return `${both ? "larga" : "arma"}_${step}`;
  return view === "celador" ? `bomba_${step}` : `${view}_${step}`;
}
export const BODY_CLIPS = [...new Set(Object.values(GUNS).flatMap((gun) => STEPS.filter((step) => step === "lista" || step === "apunta" || gun.steps[step]).map((step) => clipOf(gun, step))))];

/** Straight lines between the points, and level before and after them. */
export function along(line: Line, time: number): number {
  let [before, value] = line[0]!;
  for (const [second, next] of line) {
    if (time <= second) return second > before ? value + ((next - value) * Math.max(0, time - before)) / (second - before) : next;
    [before, value] = [second, next];
  }
  return value;
}
