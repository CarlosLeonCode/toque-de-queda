import * as THREE from "three";
import { faltering } from "../power";
import { Glows } from "./glows";
import type { Moment, Piece, Stuff } from "./piece";

/** Small lights of a zone: warning lights that swell slowly, tubes that fail, and rows
 *  that come on when something of the story is done. Nothing here blinks fast. */
export interface Lamp {
  at: readonly [x: number, y: number, z: number];
  color: string;
  wide: number;
  /** Slow: it swells and fades every four seconds. Weak: it fails now and then. */
  how: "steady" | "slow" | "weak" | "wave";
  /** Its turn: seconds for the slow ones, and the place in the row for the others. */
  turn?: number;
  /** What has to have happened. Until then only one in nine gives some light. */
  after?: string;
  power?: number;
}
export interface LampsPlan {
  kind: "lamps";
  lamps: readonly Lamp[];
}

export class Lamps implements Piece {
  readonly group = new THREE.Group();
  readonly day = "dia23";
  private readonly glows: Glows;
  private readonly colors: THREE.Color[];
  private readonly power: Float32Array;
  private readonly middle = new THREE.Sphere();

  constructor(
    private readonly plan: LampsPlan,
    private readonly stuff: Stuff,
  ) {
    const { lamps } = plan;
    this.glows = new Glows(lamps.length);
    this.colors = lamps.map(({ color }) => new THREE.Color(color));
    this.power = new Float32Array(lamps.length);
    lamps.forEach(({ at: [x, y, z], wide }, i) => this.glows.place(i, x, y, z, wide));
    this.middle.setFromPoints(lamps.map(({ at }) => new THREE.Vector3(...at)));
    this.group.add(this.glows.points);
    this.group.name = "lamps";
  }

  update({ dt, time, sees }: Moment): void {
    const { center: { x, y, z }, radius } = this.middle;
    this.group.visible = sees(x, y, z, radius + 2);
    if (!this.group.visible) return;
    this.plan.lamps.forEach(({ how, turn = 0, after, power = 1 }, i) => {
      const on = !after || this.stuff.has(after);
      let goal = 1;
      if (how === "slow") goal = Math.max(0, Math.sin((time + turn) * 1.57)) ** 2;
      else if (how === "weak") goal = 0.08 + 0.92 * faltering(time, 40 + turn, 0.4);
      // Along a row a light runs towards the end, once every six seconds.
      else if (how === "wave") goal = 0.55 + 0.75 * Math.max(0, 1 - Math.abs((((time * 0.166 - turn) % 1) + 1.5) % 1 - 0.5) * 7);
      if (!on) goal = i % 9 === 4 ? 0.3 * faltering(time, 20 + i, 0.5) : 0;
      this.power[i]! += (goal * power - this.power[i]!) * (1 - Math.exp(-(on && after ? 1.4 : 6) * dt));
      this.glows.shine(i, this.colors[i]!, this.power[i]!);
    });
  }

  leave(): void {
    this.group.removeFromParent();
    this.glows.leave();
  }
}
