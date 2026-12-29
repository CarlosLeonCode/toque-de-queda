/** What every weapon is good for (design/03-objetos.md). A new one needs its line
 *  in items.ts, one here, and its grip in armas.glb or in the hand of the father. */

export type Swing = "golpe_corto" | "golpe_largo" | "golpe_largo_dos" | "lanza";

export interface Weapon {
  swing: Swing;
  /** How high it sounds, and whether it rings like a pan. */
  pitch: number;
  rings?: boolean;
  /** Whether it needs both hands. */
  both?: boolean;
  /** How quick it is, compared with the clip. */
  quick: number;
  /** Metres from his middle to that of whom he hits. */
  reach: number;
  /** Blows from ahead that knock somebody down, as long as it is good. */
  blows: number;
  /** Share of his breath that each one takes. */
  breath: number;
  /** Metres at which a blow is heard. */
  loud: number;
  /** Nobody hears it when it comes from behind. */
  quiet?: boolean;
  /** Thrown to be heard: where it lands they go. A bottle is no more after that. */
  breaks?: boolean;
  /** Blows until it is one state worse. Without it nothing wears it down. */
  lasts?: number;
}

const WEAPONS: Readonly<Record<string, Weapon>> = {
  sarten: { swing: "golpe_corto", pitch: 1, rings: true, quick: 0.95, reach: 1.5, blows: 1, breath: 0.22, loud: 16 },
  cuchillo: { swing: "golpe_corto", pitch: 1.2, quick: 1.2, reach: 1.25, blows: 3, breath: 0.12, loud: 3, quiet: true, lasts: 10 },
  bolillo: { swing: "golpe_corto", pitch: 1.05, quick: 1.25, reach: 1.5, blows: 2, breath: 0.14, loud: 5 },
  martillo: { swing: "golpe_corto", pitch: 0.95, quick: 1, reach: 1.4, blows: 2, breath: 0.18, loud: 6, lasts: 16 },
  machete: { swing: "golpe_largo", pitch: 1.1, quick: 1, reach: 1.7, blows: 1, breath: 0.32, loud: 5, lasts: 8 },
  palo_escoba: { swing: "golpe_largo_dos", pitch: 1.15, both: true, quick: 1.1, reach: 1.9, blows: 2, breath: 0.2, loud: 5 },
  tubo: { swing: "golpe_largo_dos", pitch: 0.9, both: true, quick: 1, reach: 1.75, blows: 2, breath: 0.24, loud: 8, lasts: 16 },
  pata_de_cabra: { swing: "golpe_largo_dos", pitch: 0.85, both: true, quick: 0.8, reach: 1.8, blows: 1, breath: 0.4, loud: 9 },
  chancla: { swing: "lanza", pitch: 1.3, quick: 1, reach: 9, blows: 0, breath: 0.08, loud: 2 },
  botella: { swing: "lanza", pitch: 1.9, rings: true, breaks: true, quick: 1, reach: 9, blows: 0, breath: 0.08, loud: 20 },
  lata_vacia: { swing: "lanza", pitch: 1.55, rings: true, quick: 1, reach: 9, blows: 0, breath: 0.08, loud: 16 },
};

export const weaponOf = (id: string): Weapon | null => WEAPONS[id] ?? null;

/** The butt of a gun, for whoever lies on the floor and for nobody else. */
const BUTT: Weapon = { swing: "golpe_corto", pitch: 0.95, quick: 1, reach: 1.4, blows: 3, breath: 0.2, loud: 6 };
const STOCK: Weapon = { ...BUTT, pitch: 0.8, both: true };
export const buttOf = ({ both }: { both?: boolean }): Weapon => (both ? STOCK : BUTT);

/** How it is, from good to the worst: it never breaks for good. */
export const STATES = ["en buen estado", "con desgaste", "en mal estado"] as const;
export const WORST = STATES.length - 1;
/** Finishing somebody wears it like so many blows. */
export const FINISH = { wear: 3, breath: 0.45, loud: 12 };

/** Blows that it takes in the state it is in. */
export const needed = ({ blows }: Weapon, state: number): number => (state === 0 ? blows : state === 1 ? blows + 1 : Math.max(blows * 2, blows + 1));
