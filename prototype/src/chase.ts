import * as THREE from "three";
import type { Obstacles } from "./obstacles";
import type { Player } from "./player";
import type { Kind } from "./vehicles";

/** Metres behind him and above the road, how far ahead it looks at speed, and what
 *  speed adds to the distance. */
const BOOM = {
  moto: { long: 3.7, high: 1.45, fast: 1.1 },
  car: { long: 5.6, high: 1.75, fast: 1.5 },
  bus: { long: 9.8, high: 4.1, fast: 1.5 },
  long: { long: 14.5, high: 4.7, fast: 1.5 },
};
/** How much the boom rises, and radians that the picture opens at full speed. */
const RISE = 0.13, WIDER = 9;
const BALL = 0.16;
/** Seconds without the mouse until the view comes back behind him, and how quickly. */
const BACK = { after: 1.2, rate: 2.4, pitch: { moto: -0.28, car: -0.18, bus: -0.32, long: -0.32, behind: -0.08 } };
/** How much of the lean his eyes follow. */
const TILT = 0.45;
/** Seconds that a knock shakes the picture. */
const SHAKE = 0.35;

const { damp, clamp, lerp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const FROM = new THREE.Vector3(), WAY = new THREE.Vector3(), AT = new THREE.Vector3();

/** From where the camera is now to where it should be, not from one frame to the
 *  next. */
export class Ease {
  private readonly at = new THREE.Vector3();
  private readonly turn = new THREE.Quaternion();
  private left = 1;

  constructor(camera: THREE.Camera, private readonly seconds: number) {
    this.at.copy(camera.position);
    this.turn.copy(camera.quaternion);
  }

  /** After the camera has been placed. Returns whether it goes on. */
  update(camera: THREE.Camera, dt: number): boolean {
    this.left = Math.max(0, this.left - dt / this.seconds);
    const gone = smoothstep(1 - this.left, 0, 1);
    camera.position.lerpVectors(this.at, AT.copy(camera.position), gone);
    camera.quaternion.slerp(this.turn, 1 - gone);
    return this.left > 0;
  }
}

/** The camera on a vehicle: behind it, or in his eyes. It swings after it in a bend,
 *  goes where the mouse wants, and comes back by itself. */
export class Chase {
  /** Where his eyes are, and what of the vehicle's lean reaches them. */
  readonly eyes = new THREE.Vector3();
  /** The middle of the vehicle on the road: he himself may sit metres from it. */
  readonly middle = new THREE.Vector3();
  roll = 0;
  /** From 0 to 1, how near it is to its full speed. */
  fast = 0;
  /** The vehicle's heading, and how far he looks to one side of it. */
  yaw = 0;
  private aside = 0;
  private quiet = 0;
  private seen = 0;
  private tilted = 0;
  private long = 0;
  private lag = 0;
  private last = 0;
  private shaken = 0;
  private strong = 0;
  private base = 0;
  /** When he gets on. */
  private start: Ease | null;

  constructor(
    private readonly obstacles: Obstacles,
    private readonly kind: Kind,
    camera: THREE.PerspectiveCamera,
    player: Player,
    yaw: number,
  ) {
    // To behind a bus the way would go through it: there the picture changes at once.
    this.start = kind.step ? null : new Ease(camera, 0.6);
    this.base = camera.fov;
    this.middle.copy(player.position);
    this.yaw = this.last = yaw;
    this.aside = wrap(player.yaw - yaw);
    this.long = kind.step ? BOOM[kind.view].long : 2.9;
    this.seen = player.yaw;
    this.tilted = player.pitch;
  }

  /** @param strong from 0 to 1 */
  shake(strong: number): void {
    this.shaken = SHAKE;
    this.strong = clamp(strong, 0, 1);
  }

  /** Before the camera is placed: his view turns with the vehicle.
   *  @param moves metres per second ahead
   *  @param share 0 in his eyes and 1 behind him */
  turn(player: Player, dt: number, moves: number, share: number): void {
    // What the mouse has done since the last frame.
    const looked = wrap(player.yaw - this.seen), up = player.pitch - this.tilted;
    this.quiet = looked || up ? 0 : this.quiet + dt;
    this.aside = wrap(this.aside + looked);
    if (this.quiet > BACK.after && moves > 1.2) {
      this.aside = damp(this.aside, 0, BACK.rate, dt);
      player.pitch = damp(player.pitch, lerp(BACK.pitch[this.kind.view], BACK.pitch.behind, share), BACK.rate * 0.6, dt);
    }
    this.seen = player.yaw = this.yaw + this.aside;
    this.tilted = player.pitch;
    // It follows a bend a moment later, so that one sees the vehicle turn.
    const rate = dt > 0 ? wrap(this.yaw - this.last) / dt : 0;
    this.last = this.yaw;
    this.lag = damp(this.lag, clamp(-rate * 0.13, -0.3, 0.3), 4, dt);
  }

  /** @param share 0 in his eyes and 1 behind him */
  update(camera: THREE.PerspectiveCamera, player: Player, dt: number, share: number): void {
    const { kind, obstacles, eyes, middle } = this, boom = BOOM[kind.view];
    const out = smoothstep(share, 0, 1), yaw = player.yaw + this.lag * out;
    FROM.copy(middle).y += boom.high;
    if (out < 1) FROM.lerpVectors(eyes, FROM, out);
    if (out > 0) {
      const flat = Math.cos(player.pitch), full = (boom.long + boom.fast * this.fast) * out;
      WAY.set(Math.sin(yaw) * flat, RISE - Math.sin(player.pitch), Math.cos(yaw) * flat).normalize();
      const free = obstacles.reach(FROM, WAY, full, BALL);
      this.long = Math.min(free, damp(this.long, free, free < this.long ? 14 : 3, dt));
      FROM.addScaledVector(WAY, Math.min(this.long, full));
    }
    this.shaken = Math.max(0, this.shaken - dt);
    const shakes = this.strong * (this.shaken / SHAKE) ** 2, now = performance.now() / 1000;
    camera.position.copy(FROM);
    camera.position.y += Math.sin(now * 71) * 0.07 * shakes;
    camera.rotation.set(player.pitch + Math.sin(now * 53) * 0.03 * shakes, yaw, this.roll * TILT * (1 - out) + Math.sin(now * 61) * 0.02 * shakes, "YXZ");
    if (this.start && !this.start.update(camera, dt)) this.start = null;
    this.open(camera, this.base + WIDER * this.fast * this.fast);
  }

  /** He gets off: the picture is as wide as ever again. */
  end(camera: THREE.PerspectiveCamera): void {
    this.open(camera, this.base);
  }

  private open(camera: THREE.PerspectiveCamera, fov: number): void {
    if (Math.abs(camera.fov - fov) < 0.02) return;
    camera.fov = fov;
    camera.updateProjectionMatrix();
  }
}

