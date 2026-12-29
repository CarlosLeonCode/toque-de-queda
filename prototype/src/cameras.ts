import * as THREE from "three";
import { type Chase, Ease } from "./chase";
import type { Obstacles } from "./obstacles";
import type { Player } from "./player";

export interface View {
  update(camera: THREE.PerspectiveCamera, player: Player, dt: number): void;
}

/** Eyes of the player, with a head movement small enough not to be noticed. */
export class FirstPerson implements View {
  private sway = 0;

  update(camera: THREE.PerspectiveCamera, player: Player, dt: number): void {
    const effort = Math.min(1, player.speed / 2.4);
    this.sway += (effort - this.sway) * Math.min(1, dt * 7);
    const stride = (player.travelled / (player.running ? 1.05 : 0.74)) * Math.PI;
    const pants = Math.sin(player.beat) * player.tired;
    const lift = Math.sin(stride * 2) * 0.016 * this.sway * (player.running ? 1.7 : 1) + pants * 0.012;
    const side = Math.cos(stride) * 0.011 * this.sway;
    const { x, y, z } = player.position;
    camera.position.set(x + Math.cos(player.yaw) * side, y + player.eye - player.dip + lift, z - Math.sin(player.yaw) * side);
    const lying = THREE.MathUtils.smoothstep(0.95 - player.eye, 0, 0.6);
    camera.rotation.set(player.pitch + pants * 0.009, player.yaw, -side * 0.12 - lying * 0.6, "YXZ");
  }
}

/** Something before him that one should see as well: the camera goes round him
 *  until it has both side by side. */
export interface Focus {
  at: THREE.Vector3;
  /** Radians between what the camera looks along and the line from him to it. */
  angle: number;
  /** Share of the boom that is left. */
  close: number;
}

/** Clears the corners of the near plane, up to very wide windows. */
const BALL = 0.13;
const UP = new THREE.Vector3(0, 1, 0);
const STRIDE = 0.05; // between two places tried for the camera
const LOW = 0.75; // a height at which a body always has room around it
/** Metres to his right, the preferred one first. In a stairwell the wall beside
 *  one shoulder often leaves no room behind it, and there is plenty past the other. */
const SHOULDERS = [0.46, 0.2, -0.06, -0.32];
/** On stairs a long one would be cut short at every turn. */
const BOOM = { still: 2.9, running: 3.2, stairs: 1.6, rise: 0.11 };
/** How much of a slope it follows: up behind him on the way down, or the steps
 *  he comes from would be in its way. */
const TILT = 0.6;
/** Per second: in quickly, out slowly. */
const PACE = { in: 7, out: 2.6 };
/** Metres per second at which it comes in when an edge slides in between: over
 *  a few frames, in which he is still seen past that edge, and not in one. */
const RUSH = 10;
/** Metres of room beyond the camera before it goes out again. With the same
 *  limit for both ways it would go back and forth between two distances. */
const SPARE = 0.3;
/** Metres of room that the side of his left hand is worth. */
const LEFT = 0.5;
/** Rays beside the boom, in radians, and how much longer than it they may be:
 *  the camera starts to come in before a corner reaches it, not when it does. */
const WHISKERS: [angle: number, slack: number][] = [[-0.3, 0.9], [-0.14, 0.35], [0.14, 0.35], [0.3, 0.9]];

/** Over the right shoulder, or where there is room. Every stretch from the body to the camera is swept
 *  with a ball, so whatever the street does, the camera stays on his side of it. */
export class ThirdPerson implements View {
  /** 0 puts the camera in his eyes and 1 at its full distance. */
  share = 1;
  private height = 0;
  /** Follows his feet, softly while he jumps, so that one sees him go up. */
  private feet = 0;
  private side = 0;
  private shoulder = SHOULDERS[0]!;
  private length = 0;
  private leaving = false;
  /** Radians that the boom is raised because of a slope. */
  private tilt = 0;
  focus: Focus | null = null;
  /** Share of the boom that is left while he aims. */
  near = 1;
  /** For which one the way round was chosen, how far that is, how far it has got,
   *  and the shoulder that has both in the picture. */
  private framed: Focus | null = null;
  private round = 0;
  private swing = 0;
  private beside = 0;
  private close = 1;
  /** Where it looks: where he does, and round him. */
  private yaw = 0;
  private readonly last = new THREE.Vector3(Infinity, 0, 0);
  private readonly from = new THREE.Vector3();
  private readonly right = new THREE.Vector3();
  private readonly left = new THREE.Vector3();
  private readonly start = new THREE.Vector3();
  private readonly back = new THREE.Vector3();

  constructor(private readonly obstacles: Obstacles) {}

  update(camera: THREE.PerspectiveCamera, player: Player, dt: number): void {
    const { obstacles, from, right, last, share } = this;
    // After a jump there is nothing to ease from.
    const time = last.distanceTo(player.position) > 1 ? Infinity : dt;
    this.lean(player, time);
    last.copy(player.position);
    this.frame(player, time);
    right.set(Math.cos(this.yaw), 0, -Math.sin(this.yaw));

    // Up along the body, below the lintels he fits under; then to the shoulder.
    const tall = Math.max(0, (player.eye - 1.02) / (1.65 - 1.02)); // 0 crouching and 1 standing
    const height = 0.9 + 0.66 * tall - LOW;
    const { y } = player.position;
    this.feet = THREE.MathUtils.clamp(THREE.MathUtils.damp(this.feet, y, player.grounded ? 14 : 6, time), y - 0.3, y + 0.3);
    const late = this.feet - y - player.dip * 0.5;
    from.copy(player.position).y += LOW + late;
    this.height = settle(this.height, height, obstacles.reach(from, UP, height, BALL), time);
    from.y += this.height;
    const full = this.close * this.near * (player.walk.stairs ? BOOM.stairs : THREE.MathUtils.lerp(BOOM.still, BOOM.running, THREE.MathUtils.smoothstep(player.speed, 2.2, 4.4)));
    this.choose(player, full);
    this.side = this.aside(from, THREE.MathUtils.damp(this.side, this.framed ? this.beside : this.shoulder, 7, time));
    from.addScaledVector(right, this.side);

    const free = obstacles.reach(from, this.aim(player), full, BALL);
    let goal = free;
    for (const [angle, slack] of WHISKERS) {
      if (goal > slack) goal = Math.min(goal, slack + obstacles.reach(from, this.aim(player, angle), goal, BALL));
    }
    this.extend(goal, free, time);
    if (share < 1) this.approach(player, late);
    // Once more to where easing left it, which may be inside something small.
    const back = this.aim(player);
    const beyond = share === 1 && this.length > free;
    camera.position.copy(from).addScaledVector(back, beyond ? this.clear(from, back, free) : obstacles.reach(from, back, this.length * share, BALL));
    camera.rotation.set(player.pitch, this.yaw, 0, "YXZ");
  }

  /** Goes round him as far as it takes to see both, on the side with room, and
   *  back once that is over. */
  private frame(player: Player, time: number): void {
    const { focus, obstacles, start, back } = this;
    if (focus !== this.framed && focus) {
      const dx = focus.at.x - player.position.x, dz = focus.at.z - player.position.z;
      const line = Math.atan2(-dx, -dz), now = wrap(player.yaw - line);
      const ways = [focus.angle, Math.PI - focus.angle].flatMap((angle) => [angle, -angle]);
      if (Math.abs(now) > focus.angle && Math.abs(now) < Math.PI - focus.angle) ways.unshift(now);
      let best = -Infinity;
      start.copy(player.position).y += 1.4;
      for (const way of ways) {
        const turn = wrap(way - now), yaw = player.yaw + turn;
        const room = obstacles.reach(start, back.set(Math.sin(yaw), BOOM.rise, Math.cos(yaw)).normalize(), BOOM.still * focus.close, BALL);
        // From his left one sees what his right hand does.
        const worth = room - 0.45 * Math.abs(turn) - (way > 0 ? LEFT : 0);
        if (worth <= best) continue;
        best = worth;
        this.round = turn;
        this.beside = (Math.cos(yaw) * dx - Math.sin(yaw) * dz) / 2;
      }
    }
    this.framed = focus;
    this.swing = THREE.MathUtils.damp(this.swing, focus ? this.round : 0, focus ? 5 : 3.5, time);
    this.close = THREE.MathUtils.damp(this.close, focus ? focus.close : 1, 4, time);
    this.yaw = player.yaw + this.swing * this.share;
  }

  /** Raises or lowers the boom with the slope he walks on. */
  private lean({ position, walk }: Player, time: number): void {
    const { last } = this;
    if (time === Infinity) this.tilt = 0;
    if (time === Infinity || time <= 0) return;
    const flat = Math.hypot(position.x - last.x, position.z - last.z);
    const slope = walk.stairs && flat / time > 0.3 ? THREE.MathUtils.clamp((last.y - position.y) / flat, -0.7, 0.7) : 0;
    this.tilt = THREE.MathUtils.damp(this.tilt, slope * TILT, 5, time);
  }

  /** In as soon as there is less room, out only once there is clearly more. */
  private extend(goal: number, free: number, time: number): void {
    const now = this.length;
    if (time === Infinity) {
      this.length = Math.min(goal, free);
      return;
    }
    if (goal < now) this.leaving = false;
    else if (goal > now + SPARE) this.leaving = true;
    if (goal < now) this.length = THREE.MathUtils.damp(now, goal, PACE.in, time);
    else if (this.leaving) this.length = THREE.MathUtils.damp(now, goal, PACE.out, time);
    if (this.length > free) this.length = Math.max(free, Math.min(this.length, now - RUSH * time));
  }

  /** The nearest distance to the wanted one at which the camera is in nothing,
   *  while it is still past an edge. */
  private clear(from: THREE.Vector3, back: THREE.Vector3, free: number): number {
    const { obstacles, length } = this;
    const fits = (t: number) => !obstacles.touches(from.x + back.x * t, from.y + back.y * t, from.z + back.z * t, BALL);
    if (fits(length)) return length;
    for (let off = STRIDE; length - off > free; off += STRIDE) {
      if (off <= 0.2 && fits(length + off)) return length + off;
      if (fits(length - off)) return length - off;
    }
    return free;
  }

  /** Looks for the side with room for the camera, and stays with it unless
   *  another one is clearly better. */
  private choose(player: Player, full: number): void {
    const { obstacles, from, right, start } = this;
    let best = -Infinity, found = this.shoulder;
    for (const shoulder of SHOULDERS) {
      const side = this.aside(from, shoulder);
      start.copy(from).addScaledVector(right, side);
      const room = obstacles.reach(start, this.aim(player), full, BALL);
      const worth = room - 1.4 * (SHOULDERS[0]! - side) + (shoulder === this.shoulder ? 0.3 : 0);
      if (worth > best) [best, found] = [worth, shoulder];
    }
    this.shoulder = found;
  }

  /** How far to his right the camera can go, or to his left when it is negative. */
  private aside(from: THREE.Vector3, side: number): number {
    const { obstacles, right, left } = this;
    return side < 0 ? -obstacles.reach(from, left.copy(right).negate(), -side, BALL) : obstacles.reach(from, right, side, BALL);
  }

  /** On the way from his eyes: a straight line back, swept like the rest. */
  private approach(player: Player, late: number): void {
    const { obstacles, from, right, share } = this;
    from.copy(player.position).y += LOW;
    from.y += obstacles.reach(from, UP, THREE.MathUtils.lerp(Math.max(0, player.eye - player.dip - LOW), this.height + late, share), BALL);
    from.addScaledVector(right, this.aside(from, this.side * share));
  }

  /** Away from what he looks at and a little up, turned aside by an angle. */
  private aim({ pitch }: Player, aside = 0): THREE.Vector3 {
    const flat = Math.cos(pitch), { yaw } = this;
    return this.back.set(Math.sin(yaw + aside) * flat, BOOM.rise + this.tilt - Math.sin(pitch), Math.cos(yaw + aside) * flat).normalize();
  }
}

const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** In quickly, out slowly, and never past what is free right now. */
function settle(now: number, goal: number, free: number, dt: number): number {
  return Math.min(free, THREE.MathUtils.damp(now, goal, goal < now ? 16 : 3.2, dt));
}

export type ViewName = "first" | "third";

/** Both views and the way between them: the camera backs out of his eyes along
 *  the path the third person already keeps free, so it cannot cut a corner. */
export class Views implements View {
  name: ViewName = "first";
  private share = 0;
  private readonly first = new FirstPerson();
  private readonly third: ThirdPerson;
  /** The camera of what he rides, or null. */
  ride: Chase | null = null;
  private easing: Ease | null = null;
  /** Holds the camera while a scene is told: he is seen from outside then. */
  film: ((camera: THREE.PerspectiveCamera, dt: number) => void) | null = null;

  constructor(obstacles: Obstacles) {
    this.third = new ThirdPerson(obstacles);
  }

  /** Whether the camera has left his head, and he can be seen. */
  get outside(): boolean {
    return this.share > 0 || this.film !== null;
  }

  /** What the camera behind him shows besides him, or null. */
  set focus(focus: Focus | null) {
    this.third.focus = focus;
  }

  /** How near the camera behind him is, compared with ever. */
  set near(near: number) {
    this.third.near = near;
  }

  /** From where the camera is now it goes back behind him little by little. */
  ease(camera: THREE.PerspectiveCamera): void {
    this.ride?.end(camera);
    this.easing = new Ease(camera, 0.5);
  }

  /** Changes at once, without travelling there. */
  cut(name: ViewName): void {
    this.easing = null;
    this.name = name;
    this.share = name === "third" ? 1 : 0;
  }

  update(camera: THREE.PerspectiveCamera, player: Player, dt: number): void {
    if (this.film) return this.film(camera, dt);
    this.share = THREE.MathUtils.clamp(this.share + (this.name === "third" ? dt : -dt) / 0.45, 0, 1);
    if (this.ride) return this.ride.update(camera, player, dt, this.share);
    this.third.share = THREE.MathUtils.smoothstep(this.share, 0, 1);
    (this.outside ? this.third : this.first).update(camera, player, dt);
    if (this.easing && !this.easing.update(camera, dt)) this.easing = null;
  }
}
