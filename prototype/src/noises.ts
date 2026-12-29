import type { Vector3 } from "three";

export type FloorKind = "street" | "inside";
export type Pace = "walk" | "run" | "crouch";

/** What there is to hear of the player. Sound takes these over in main.ts, each
 *  with a function of its own. */
export class Noises {
  /** A foot comes down. */
  step: (floor: FloorKind, pace: Pace) => void = () => {};
  jump: () => void = () => {};
  /** Metres per second at which he meets the ground. */
  land: (speed: number) => void = () => {};
  /** A door or lid sets off, both leaves together, with its middle. */
  door: (name: string, open: boolean, at: Vector3) => void = () => {};
  /** A flock takes fright and goes up: its middle, and the metres at which that is heard. */
  startle: (at: Vector3, reach: number) => void = () => {};
}
