import * as THREE from "three";
import type { Grab } from "./flights";

/** Frames of the clips, which run at 60 a second, as seconds. */
const at = (frame: number): number => frame / 60;
/** From standing still to the thing in his hand, held before his belly. */
const TAKE = {
  agarra_medio: { touch: at(22), closed: at(27), end: at(56) },
  agarra_piso: { touch: at(36), closed: at(41), end: at(88) },
} as const;
/** From there into the bag, and back to standing still. */
const POUCH = { put: at(21), end: at(52) };
const PACK = { front: at(50), put: at(64), rest: at(68), worn: at(102), end: at(112) };
/** With the backpack already before him only the arm goes for the next thing. */
const AGAIN = { out: 0.3, hold: 0.08, back: 0.34 };
/** Seconds that he waits for one more thing before he puts the backpack on. */
const LINGER = 0.45;
/** A bit quicker than they were made: he is in a hurry. */
const BRISK = 1.3;
/** Metres above his feet below which he goes down for a thing. */
const FLOOR = 0.6;

export const GESTURES = ["agarra_medio", "agarra_piso", "guarda_canguro", "guarda_morral"] as const;
export type Gesture = (typeof GESTURES)[number];

const { clamp, smoothstep, damp } = THREE.MathUtils;

/** What his body does to take things and put them away. It only keeps the time:
 *  the clips are played, and the arm corrected, by whoever has the bones. */
export class Gestures {
  readonly aim = new THREE.Vector3();
  /** How much of each clip shows, and where it is. */
  readonly share: Record<Gesture, number> = { agarra_medio: 0, agarra_piso: 0, guarda_canguro: 0, guarda_morral: 0 };
  readonly time: Record<Gesture, number> = { agarra_medio: 0, agarra_piso: 0, guarda_canguro: 0, guarda_morral: 0 };
  /** How closed his right hand is. */
  fist = 0;
  /** How much the arm has to be led to the thing itself, and how much of him
   *  goes down for it, when the clip alone would not get there. */
  lead = 0;
  dip = 0;
  private act: "none" | "take" | "store" | "again" = "none";
  private clip: keyof typeof TAKE = "agarra_medio";
  private clock = 0;
  private linger = 0;
  private grab: Grab | null = null;
  /** What is worn goes on his back by itself: he only takes it. */
  private keep = true;
  private backpack = false;

  /** @param height of the thing above his feet
   *  @param backpack whether he wears one, and not the pouch
   *  @param keep whether it goes into the bag */
  reach(point: THREE.Vector3, height: number, backpack: boolean, keep: boolean): Grab {
    // He is quicker than his hands: what he was busy with is in the bag now.
    if (this.grab) this.grab.taken = this.grab.stowed = true;
    this.aim.copy(point);
    const open = this.act === "again" || (this.act === "store" && this.backpack && this.time.guarda_morral < PACK.worn);
    this.act = open && keep ? "again" : "take";
    this.clock = 0;
    this.keep = keep;
    this.backpack = backpack;
    this.clip = height < FLOOR ? "agarra_piso" : "agarra_medio";
    this.dip = 0;
    return (this.grab = { taken: false, stowed: false, share: 0 });
  }

  /** Drops whatever he was doing: he is somewhere else, or nobody was looking. */
  stop(): void {
    this.done();
    this.act = "none";
    this.fist = this.lead = this.dip = 0;
    for (const name of GESTURES) this.share[name] = 0;
  }

  /** Whether he turns towards the thing. */
  get facing(): boolean {
    return (this.act === "take" && this.clock < TAKE[this.clip].closed) || (this.act === "again" && this.clock < AGAIN.out);
  }

  /** Whether the backpack is off his shoulder. */
  get loose(): boolean {
    return this.act === "again" || (this.act === "store" && this.backpack);
  }

  /** How much of the walking body gives way to a gesture. */
  get whole(): number {
    return Math.min(1, GESTURES.reduce((sum, name) => sum + this.share[name], 0));
  }

  update(dt: number): void {
    const { time, grab } = this;
    const step = dt * BRISK;
    this.clock += step;
    let shown: Gesture | null = null;
    this.lead = 0;
    if (this.act === "take") {
      const { touch, closed, end } = TAKE[this.clip];
      shown = this.clip;
      time[shown] = Math.min(this.clock, end);
      this.fist = smoothstep(this.clock, touch - at(8), closed - at(1));
      this.lead = smoothstep(this.clock, touch - at(14), touch) * (1 - smoothstep(this.clock, closed, closed + at(16)));
      if (grab && this.clock >= closed) grab.taken = true;
      if (this.clock >= end) this.store(this.clock - end);
    } else if (this.act === "again") {
      const { out, hold, back } = AGAIN;
      shown = "guarda_morral";
      time[shown] += clamp(PACK.front - time[shown], -5 * step, 5 * step);
      this.lead = smoothstep(this.clock, 0, out) * (1 - smoothstep(this.clock, out + hold, out + hold + back));
      this.dip = this.lead;
      this.fist = smoothstep(this.clock, out * 0.6, out + hold);
      if (grab && this.clock >= out + hold / 2) grab.taken = true;
      if (this.clock >= out + hold + back) this.act = "store";
      this.linger = LINGER;
    } else if (this.act === "store") {
      const { put, end } = this.backpack ? PACK : POUCH;
      shown = this.backpack ? "guarda_morral" : "guarda_canguro";
      const now = time[shown];
      if (this.backpack && now >= PACK.rest && this.linger > 0) this.linger -= dt;
      else time[shown] = Math.min(end, this.backpack && this.linger > 0 ? Math.min(now + step, PACK.rest) : now + step);
      this.fist = 1 - smoothstep(time[shown], put, put + at(6));
      if (grab) grab.share = clamp(time[shown] / put, 0, 1);
      if (grab && time[shown] >= put) this.done();
      if (time[shown] >= end) this.act = "none";
    } else this.fist = damp(this.fist, 0, 12, dt);
    for (const name of GESTURES) {
      this.share[name] = damp(this.share[name], name === shown ? 1 : 0, 17, dt);
      if (this.share[name] < 0.002) this.share[name] = 0;
    }
  }

  private store(late: number): void {
    if (!this.keep) {
      this.act = "none";
      return this.done();
    }
    this.act = "store";
    this.linger = this.backpack ? LINGER : 0;
    this.time[this.backpack ? "guarda_morral" : "guarda_canguro"] = late;
  }

  private done(): void {
    if (this.grab) this.grab.taken = this.grab.stowed = true;
    this.grab = null;
  }
}
