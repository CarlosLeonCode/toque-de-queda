import * as THREE from "three";
import type { Noises, Pace } from "./noises";
import type { Obstacles } from "./obstacles";
import type { Player } from "./player";

/** Metres at which he is seen from ahead: on his feet, crouched, and by the
 *  light of a lamp in his hand. */
const FAR = { stand: 14, crouch: 7, lamp: 20 };
/** In the dark he is seen from this share of it. */
const GLOOM = 0.6;
/** How much farther they still see whom they are after: with one distance alone
 *  they would change their mind at every step. */
const KEEN = 1.35;
/** Radians aside up to which they see well, and past which they see nothing. */
const ASIDE = { calm: [0.6, 1.15], keen: [1.2, 2] } as const;

/** Metres at which a step is heard, in shoes that let all of it through. */
const STEP: Record<Pace, number> = { walk: 4, run: 12, crouch: 1 };
const JUMP = 3, DOOR = 6;
/** Landing: at rest, and per metre per second. */
const LAND = [2, 1.2, 12] as const;
/** What walls leave of a noise from inside a building. */
const MUFFLED = 0.5;

const { smoothstep, lerp } = THREE.MathUtils;
const there = new THREE.Color(), open = new THREE.Color();
const from = new THREE.Vector3();
const bright = ({ r, g, b }: THREE.Color) => 0.3 * r + 0.6 * g + 0.1 * b;

/** What gives the player away to their eyes. */
export interface Showing {
  player: Player;
  /** From 0 to 1: how strongly his lamp shines. */
  lamp: number;
  /** The soft light at a place in the street. */
  light(x: number, y: number, z: number, out: THREE.Color): THREE.Color;
  obstacles: Obstacles;
}

/** From 1 in the open to what the dark leaves of it. */
function lit({ player: { position }, light }: Showing): number {
  const { x, y, z } = position;
  const share = bright(light(x, y, z, there)) / Math.max(1e-4, bright(light(0, 0, z, open)));
  return lerp(GLOOM, 1, smoothstep(share, 0.25, 0.7));
}

/** Whether somebody with their eyes there sees him. They look at his head and at
 *  his chest, never at his feet: a low wall hides whoever crouches behind it.
 *  @param heading where they face
 *  @param keen whether they are after him already */
export function sees(eyes: THREE.Vector3, heading: number, keen: boolean, showing: Showing): boolean {
  const { player, lamp, obstacles } = showing, { position } = player;
  const dx = position.x - eyes.x, dz = position.z - eyes.z, away = Math.hypot(dx, dz);
  const most = keen ? KEEN : 1;
  if (away > Math.max(FAR.stand, FAR.lamp) * most) return false;
  const turned = Math.abs(Math.atan2(Math.sin(Math.atan2(-dx, -dz) - heading), Math.cos(Math.atan2(-dx, -dz) - heading)));
  const [well, never] = ASIDE[keen ? "keen" : "calm"];
  const share = 1 - smoothstep(turned, well, never);
  if (share <= 0) return false;
  const far = Math.max(FAR[player.body] * lit(showing), lamp > 0.3 ? FAR.lamp : 0) * most * share;
  if (away > far) return false;
  from.copy(eyes);
  const { x, y, z } = position;
  return obstacles.sees(from, x, y + player.eye, z) || obstacles.sees(from, x, y + player.eye * 0.74, z);
}

/** Tells about every noise that he makes, after whoever listened before.
 *  @param tread how much of a step his shoes let through, from 0 to 1
 *  @param onNoise with the metres at which it is heard */
export function overhear(noises: Noises, tread: () => number, onNoise: (reach: number, at: THREE.Vector3 | null) => void): void {
  const { step, jump, land, door, startle } = noises;
  noises.step = (floor, pace) => {
    step(floor, pace);
    onNoise(STEP[pace] * tread() * (floor === "inside" ? MUFFLED : 1), null);
  };
  noises.jump = () => {
    jump();
    onNoise(JUMP, null);
  };
  noises.land = (speed) => {
    land(speed);
    onNoise(Math.min(LAND[2], LAND[0] + LAND[1] * speed), null);
  };
  noises.door = (name, opens, at) => {
    door(name, opens, at);
    onNoise(DOOR, at);
  };
  noises.startle = (at, reach) => {
    startle(at, reach);
    onNoise(reach, at);
  };
}
