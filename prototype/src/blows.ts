import * as THREE from "three";
import type { ItemId } from "./items";

export const BLOWS = ["golpe_corto", "golpe_largo", "golpe_largo_dos", "lanza", "remata", "remata_dos"] as const;
export type Blow = (typeof BLOWS)[number];

/** Seconds of the clips, and when they land or let go, as padre.glb has them. */
export const BLOW: Record<Blow, { seconds: number; contact: number }> = {
  golpe_corto: { seconds: 0.6, contact: 0.2667 },
  golpe_largo: { seconds: 0.9, contact: 0.3833 },
  golpe_largo_dos: { seconds: 0.9, contact: 0.3833 },
  lanza: { seconds: 0.7, contact: 0.35 },
  remata: { seconds: 1.2, contact: 0.5333 },
  remata_dos: { seconds: 1.2, contact: 0.5333 },
};
/** Seconds of taking a weapon out and of putting it away. */
const HAND = { out: 0.22, away: 0.18 };
/** Seconds that a blow takes to come and to go. */
const COMES = 0.06, GOES = 0.16;

const { clamp } = THREE.MathUtils;
const each = (): Record<Blow, number> => ({ golpe_corto: 0, golpe_largo: 0, golpe_largo_dos: 0, lanza: 0, remata: 0, remata_dos: 0 });

/** What he does with a weapon. Like the gestures it only keeps the time: his body
 *  and the hand that he sees play it. */
export class Blows {
  readonly share = each();
  readonly time = each();
  /** Where he turns meanwhile, or null. */
  aim: THREE.Vector3 | null = null;
  /** What he wants in his hand, what is there, and how far out it is. */
  wanted: ItemId | null = null;
  thing: ItemId | null = null;
  drawn = 0;
  /** From 0 to 1, how much he pants, and where he is in it. */
  tired = 0;
  beat = 0;
  /** From -1 to 1, how his hands tremble with hunger. */
  shake = 0;
  act: Blow | null = null;
  /** His hands are needed for something else. */
  away = false;
  /** Another thing is in his hand, or none. */
  onThing: (thing: ItemId | null) => void = () => {};
  private rate = 1;

  /** @param rate how quick, or 0 when somebody else moves it on */
  begin(act: Blow, rate: number, aim: THREE.Vector3 | null): void {
    this.act = act;
    this.rate = rate;
    this.aim = aim;
    this.time[act] = 0;
  }

  /** From here on it goes by itself. */
  release(): void {
    this.rate = 1;
  }

  end(): void {
    this.act = this.aim = null;
  }

  /** It has left his hand. */
  lose(): void {
    this.wanted = this.thing = null;
    this.drawn = 0;
    this.onThing(null);
  }

  get whole(): number {
    return Math.min(1, BLOWS.reduce((sum, name) => sum + this.share[name], 0));
  }

  update(dt: number): void {
    const { act, share, time } = this;
    if (act) {
      time[act] += dt * this.rate;
      if (time[act] >= BLOW[act].seconds) this.end();
    }
    for (const name of BLOWS) share[name] = clamp(share[name] + (name === this.act ? dt / COMES : -dt / GOES), 0, 1);
    this.beat += dt * (3.2 + 4.5 * this.tired);
    const wanted = this.away ? null : this.wanted;
    if (this.thing === wanted) this.drawn = this.thing ? Math.min(1, this.drawn + dt / HAND.out) : 0;
    else if ((this.drawn -= dt / HAND.away) <= 0) {
      this.drawn = 0;
      this.thing = wanted;
      this.onThing(this.thing);
    }
  }
}
