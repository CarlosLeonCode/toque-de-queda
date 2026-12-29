import * as THREE from "three";
import type { Props } from "./props";

/** One thing on its way from where it lay into the bag, as the hand tells it. */
export interface Grab {
  /** The hand has closed on it. */
  taken: boolean;
  /** It is in the bag, out of sight. */
  stowed: boolean;
  /** From 0 to 1, how far it is from the one to the other. */
  share: number;
}

/** Whoever takes a thing: all of him from outside, or his hands from his eyes. */
export interface Taker {
  /** How large things are drawn in this hand. */
  readonly scale: number;
  /** Stretches the right arm towards a thing, and puts it in the bag if it is kept. */
  reach(point: THREE.Vector3, keep: boolean): Grab;
  /** Where the right hand holds a thing, and how the hand is turned. */
  hand(out: THREE.Vector3, turn: THREE.Quaternion): void;
}

const TIME = 0.28; // seconds from the shelf to the backpack without any hand
const JUMP = 0.12; // seconds the thing takes to come into the hand

interface Flight {
  /** The thing among the props of its level. */
  props: Props;
  at: number;
  /** Without one it comes to the eyes by itself. */
  taker: Taker | null;
  grab: Grab | null;
  from: THREE.Vector3;
  turn: THREE.Quaternion;
  /** How it lies in the hand, once it is there. */
  held: THREE.Quaternion | null;
  /** Seconds since it left its place. */
  time: number;
  done?: () => void;
}

const spot = new THREE.Vector3(), hand = new THREE.Vector3(), size = new THREE.Vector3(), pose = new THREE.Matrix4();
const grip = new THREE.Quaternion(), turned = new THREE.Quaternion();
const { smoothstep } = THREE.MathUtils;

/** Things on their way into the backpack. They already belong to the player:
 *  this is only what one sees. */
export class Flights {
  private readonly list: Flight[] = [];

  /** @param onGone a shadow is gone from where a thing lay */
  constructor(private readonly onGone: (props: Props) => void) {}

  /** @param keep whether it goes into the bag; what is worn does not
   *  @param done once it is out of sight */
  start(props: Props, at: number, from: THREE.Vector3, yaw: number, taker: Taker | null, keep: boolean, done?: () => void): void {
    const grab = taker?.reach(from, keep) ?? null;
    this.list.push({ props, at, taker, grab, from: from.clone(), turn: new THREE.Quaternion().setFromAxisAngle(UP, yaw), held: null, time: 0, done });
  }

  /** @param now whoever is seen taking things at the moment */
  update(dt: number, camera: THREE.Camera, now: Taker | null): void {
    for (let i = this.list.length - 1; i >= 0; i--) {
      const flight = this.list[i]!;
      const { props, at, taker, grab, from, turn } = flight;
      // With the other camera nobody would see how it ends.
      const over = grab ? grab.stowed || taker !== now : (flight.time += dt) >= TIME;
      if (grab && !over && !grab.taken) continue;
      if (over) {
        props.remove(at);
        this.list.splice(i, 1);
        this.onGone(props);
        flight.done?.();
        continue;
      }
      if (taker && grab) {
        flight.time += dt;
        const there = smoothstep(flight.time, 0, JUMP);
        taker.hand(hand, grip);
        // It turns with the hand from the moment it is held.
        flight.held ??= grip.clone().invert().multiply(turn);
        spot.lerpVectors(from, hand, there);
        // What is larger than the bag would stick out of it.
        props.move(at, pose.compose(spot, turned.copy(grip).multiply(flight.held), size.setScalar(THREE.MathUtils.lerp(1, taker.scale, there) * (1 - 0.6 * smoothstep(grab.share, 0.6, 1)))));
      } else {
        const share = flight.time / TIME;
        spot.lerpVectors(from, hand.set(0.12, -0.34, -0.45).applyMatrix4(camera.matrixWorld), smoothstep(share, 0, 1));
        props.move(at, pose.compose(spot, turn, size.setScalar(1 - 0.75 * smoothstep(share, 0.3, 1))));
      }
    }
  }
}

const UP = new THREE.Vector3(0, 1, 0);
