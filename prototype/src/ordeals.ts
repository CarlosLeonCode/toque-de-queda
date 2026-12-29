import * as THREE from "three";

export const ORDEALS = ["forcejeo", "empuja", "cae", "venda"] as const;
export type Ordeal = (typeof ORDEALS)[number];

/** Moments of the clips, in seconds, as lucha.py made them. */
export const ORDEAL = {
  forcejeo: { seconds: 1 },
  /** The shove lands, and he staggers back by some metres between two moments. */
  empuja: { seconds: 0.667, lands: 0.15, back: 0.3, from: 0.233, until: 0.533 },
  /** He lies still. His head ends that many metres to his right. */
  cae: { seconds: 1.6, still: 1.467, side: 0.8 },
  venda: { seconds: 3, tight: 2.3 },
} as const;
/** Seconds that each takes to come, and that the last one takes to go. */
const COMES: Record<Ordeal, number> = { forcejeo: 0.12, empuja: 0.08, cae: 0.12, venda: 0.25 };
const GOES = 0.2;

const { clamp, damp } = THREE.MathUtils;

/** What happens to his body: he is held, breaks free, falls, bandages himself,
 *  and carries what is left of it. Like the gestures it only keeps the time, also
 *  while nobody sees him; whoever has the bones plays the clips. */
export class Ordeals {
  /** Where he turns meanwhile, or null. */
  aim: THREE.Vector3 | null = null;
  /** How much of each clip shows, and where it is. */
  readonly share: Record<Ordeal, number> = { forcejeo: 0, empuja: 0, cae: 0, venda: 0 };
  readonly time: Record<Ordeal, number> = { forcejeo: 0, empuja: 0, cae: 0, venda: 0 };
  /** Scratches: one shows in his arms, two in his legs. */
  wounds = 0;
  /** What the roll in his hand is of. */
  stuff: "vendas" | "cinta" = "vendas";
  hurt = 0;
  lame = 0;
  /** How far he has got, from 0 to 1, and how much his last effort still shakes him. */
  effort = 0;
  jolt = 0;
  private act: Ordeal | null = null;

  /** @param aim where he turns, which may move while it lasts */
  begin(act: Ordeal, aim: THREE.Vector3 | null = null): void {
    this.act = act;
    this.aim = aim;
    this.time[act] = 0;
  }

  end(): void {
    this.act = this.aim = null;
  }

  /** How much of him none of the other clips has. */
  get whole(): number {
    return Math.min(1, ORDEALS.reduce((sum, name) => sum + this.share[name], 0));
  }

  /** How closed his right hand is: on the roll, or on his arm. */
  get fist(): number {
    return Math.max(this.time.venda < ORDEAL.venda.tight ? this.share.venda : 0, 0.55 * this.hurt * (1 - this.whole));
  }

  /** How much of the roll there is in it. */
  get roll(): number {
    return this.time.venda < ORDEAL.venda.tight ? this.share.venda : 0;
  }

  update(dt: number): void {
    const { act, time, share } = this;
    if (act) {
      time[act] += dt;
      if (act === "forcejeo") time[act] %= ORDEAL.forcejeo.seconds;
    }
    for (const name of ORDEALS) share[name] = clamp(share[name] + (name === act ? dt / COMES[name] : -dt / (act ? COMES[act] : GOES)), 0, 1);
    this.jolt = damp(this.jolt, 0, 9, dt);
    this.hurt = damp(this.hurt, this.wounds === 1 ? 1 : 0, 10, dt);
    this.lame = damp(this.lame, this.wounds > 1 ? 1 : 0, 10, dt);
  }
}
