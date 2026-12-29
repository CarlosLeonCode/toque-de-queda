import * as THREE from "three";
import { Blots } from "./blots";
import type { Moment, Piece, Stuff } from "./piece";
import { Birds, LEAN, type Pose, pose } from "./plumage";

/** Pigeons of a square. They peck and walk; whoever runs or comes close sends all of
 *  them up at once, and that is heard and seen by whoever else is near. */
export interface FlockPlan {
  kind: "flock";
  count: number;
  /** Where they settle: metres around a spot, and how high and how wide they circle
   *  over it. They begin at the first one. */
  homes: readonly { x: number; z: number; around: number; high: number; wide: number }[];
}

/** Metres at which they go up, by how he comes: city birds are used to people on Day 0,
 *  and on Day 23 nobody has come near for weeks. */
const FRIGHT = {
  dia0: { still: 0.8, crouch: 0.6, walk: 1.5, run: 4.5 },
  dia23: { still: 1.7, crouch: 0.6, walk: 3.6, run: 9 },
} as const;
/** Metres per second from which he runs. */
const RUNS = 3;
/** So much farther away they lift their heads, and walk away from him. */
const WARY = { times: 1.5, more: 1.6 };
/** Seconds that they bear with him too close. */
const NERVES = 0.35;
/** Metres at which an infected walks among them, and at which one in a hurry scares them. */
const PASSER = 0.9, CHASER = 3;
/** Metres at which so many wings are heard. */
const HEARD = 16;
/** Metres from which a noise has to be heard to scare them. */
const LOUD = 9;
/** Seconds in the air, and metres from him where they come down again. If he is near
 *  all of their places they wait a little and take the farthest one, but not at his feet. */
const ALOFT = [11, 19] as const, FAR = 9, NEAR = 5.5, WAITS = 6;
/** Metres per second in the air and on foot. */
const FLIES = 6.4, WALKS = 0.32, HURRIES = 0.95;
/** Radians per second of a wing beat: as they go up, and once they are there. */
const BEAT = { up: 47, on: 34 };
/** Larger than a real one, so that they still read as pigeons across the square. */
const SIZE = 1.16;
/** Metres from the camera past which they move every second or third frame. */
const RARELY = [24, 45] as const;

/** The grey one with bars, the dark one, the brown one and the white one, by how many of
 *  twelve there are. */
const COATS = ["#868fa3", "#868fa3", "#949db0", "#5f6778", "#868fa3", "#7d5d49", "#515868", "#e9e5da", "#868fa3", "#a4a9b5", "#6d7587", "#868fa3"].map((hex) => new THREE.Color(hex));

const { clamp, damp, lerp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const between = ([least, most]: readonly [number, number]) => least + Math.random() * (most - least);

interface Bird {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  heading: number;
  /** On the floor it pecks, looks around or walks; then it goes up, circles, and comes down. */
  does: "peck" | "look" | "walk" | "rise" | "circle" | "land";
  /** Seconds until it does something else. */
  left: number;
  /** Seconds in what it does. */
  since: number;
  goal: { x: number; y: number; z: number };
  hurry: boolean;
  /** Its place in the circle: behind the first one, and off the middle of the way. */
  behind: number;
  aside: number;
  above: number;
  beat: number;
  steps: number;
  pitch: number;
  roll: number;
  /** Where it looks, aside from straight ahead, and when it looks elsewhere. */
  gaze: number;
  wants: number;
  size: number;
  how: Pose;
}

export class Flock implements Piece {
  readonly group = new THREE.Group();
  private readonly birds: Bird[];
  private readonly drawn: Birds;
  private readonly blots: Blots;
  private home: FlockPlan["homes"][number];
  /** Seconds that he has been too close for. */
  private fright = 0;
  private wary = 0;
  private aloft = 0;
  private stay = 0;
  /** Where the first one of the circle is, and which way round they go. */
  private angle = 0;
  private sense: 1 | -1 = 1;
  private frame = 0;
  private due = 0;

  constructor(
    private readonly plan: FlockPlan,
    private readonly stuff: Stuff,
  ) {
    const { count, homes } = plan;
    this.home = homes[0]!;
    this.drawn = new Birds(stuff.creatures.paloma, stuff.materials, count);
    this.blots = new Blots(count);
    this.birds = Array.from({ length: count }, (): Bird => ({
      x: 0, y: 0, z: 0, vx: 0, vy: 0, vz: 0, heading: Math.random() * 6.28, does: "look", left: Math.random() * 2, since: 0, goal: { x: 0, y: 0, z: 0 }, hurry: false,
      behind: Math.random() * 1.1, aside: (Math.random() - 0.5) * 3.4, above: (Math.random() - 0.5) * 2.4, beat: Math.random() * 6, steps: 0, pitch: 0, roll: 0, gaze: 0, wants: 0,
      size: SIZE * (0.93 + Math.random() * 0.14), how: pose(),
    }));
    for (let i = 0; i < count; i++) this.drawn.dye(i, COATS[i % COATS.length]!);
    this.group.add(this.drawn.mesh, this.blots.mesh);
    this.group.name = "flock";
    this.settle();
  }

  /** Whether they are in the air. */
  get up(): boolean {
    return this.aloft > 0;
  }

  begin(): void {
    this.settle();
  }

  /** All of them on the floor of their place, as if they had always been there. */
  private settle(): void {
    this.aloft = this.fright = this.wary = 0;
    for (const bird of this.birds) {
      const [x, z] = this.spot(this.home) ?? [this.home.x, this.home.z];
      Object.assign(bird, { x, z, y: this.stuff.floor(x, z), does: "look", left: Math.random() * 2, since: 0, pitch: 0, roll: 0 });
      Object.assign(bird.how, pose(), { light: this.stuff.light(x, bird.y, z) });
    }
  }

  /** Free floor somewhere around a place, or null. More of them stay near its middle. */
  private spot({ x, z, around }: { x: number; z: number; around: number }, tries = 10): [x: number, z: number] | null {
    for (let i = 0; i < tries; i++) {
      const angle = Math.random() * 6.283, away = around * Math.random() ** 0.7;
      const u = x + Math.cos(angle) * away, v = z + Math.sin(angle) * away;
      if (this.stuff.room(u, v) > 0.3) return [u, v];
    }
    return null;
  }

  hear(reach: number, x: number, z: number): void {
    if (reach < LOUD || this.up) return;
    const { home } = this;
    if (Math.hypot(home.x - x, home.z - z) < reach + home.around * 0.5) this.rise(x, z);
  }

  /** Everybody up, the nearest ones first. */
  private rise(x: number, z: number): void {
    const { birds, home, stuff } = this;
    this.fright = 0;
    this.aloft = 1e-3;
    this.stay = between(ALOFT);
    this.sense = Math.random() < 0.5 ? 1 : -1;
    this.angle = Math.atan2(home.z - z, home.x - x);
    const nearest = Math.min(...birds.map((bird) => Math.hypot(bird.x - x, bird.z - z)));
    for (const bird of birds) {
      const dx = bird.x - x, dz = bird.z - z, away = Math.hypot(dx, dz) || 1;
      bird.does = "rise";
      bird.since = -(away - nearest) * 0.045 - Math.random() * 0.16;
      // Away from him, unless there is a wall that way.
      let [u, v] = [dx / away + (Math.random() - 0.5) * 0.9, dz / away + (Math.random() - 0.5) * 0.9];
      if (stuff.room(bird.x + u * 2.6, bird.z + v * 2.6) < 0.6) [u, v] = [(home.x - bird.x) / home.wide, (home.z - bird.z) / home.wide];
      bird.vx = u * 2.3;
      bird.vz = v * 2.3;
      bird.vy = 0;
    }
    stuff.wings?.(home.x, stuff.floor(home.x, home.z) + 0.8, home.z);
    stuff.noise(HEARD, home.x, home.z);
  }

  update(now: Moment): void {
    const { home } = this, { eye } = now;
    // Over the roofs they are seen from far; on the floor hardly.
    const away = Math.hypot(home.x - eye.x, home.z - eye.z);
    const every = this.up || away < RARELY[0] ? 1 : away < RARELY[1] ? 2 : 3;
    this.due += now.dt;
    if (this.frame++ % every) return;
    const dt = Math.min(this.due, 0.1);
    this.due = 0;
    const seen = now.sees(home.x, 3, home.z, home.wide + home.high);
    this.group.visible = seen && away < 120;
    if (dt <= 0) return this.show();
    if (this.up) this.circle(dt, now);
    else this.watch(dt, now);
    for (const bird of this.birds) {
      if (bird.does === "rise" || bird.does === "circle" || bird.does === "land") this.fly(bird, dt);
      else this.stroll(bird, dt, now);
    }
    this.show();
  }

  /** How close he is, and whether that is too close. */
  private watch(dt: number, { him, others, day }: Moment): void {
    const { birds, home } = this, fears = FRIGHT[day];
    let least = Infinity;
    if (Math.abs(him.y - this.stuff.floor(home.x, home.z)) < 3) for (const { x, z } of birds) least = Math.min(least, Math.hypot(x - him.x, z - him.z));
    const reach = him.speed > RUNS ? fears.run : him.low ? (him.speed > 0.1 ? fears.crouch : fears.crouch * 0.7) : him.speed > 0.3 ? fears.walk : fears.still;
    this.wary = damp(this.wary, least < reach * WARY.times + WARY.more ? 1 : 0, 6, dt);
    this.fright = least < reach ? this.fright + dt * (him.speed > RUNS ? 4 : 1) : Math.max(0, this.fright - dt);
    if (this.fright > NERVES) return this.rise(him.x, him.z);
    for (const other of others) if (other.keen && birds.some(({ x, z }) => Math.hypot(x - other.x, z - other.z) < CHASER)) return this.rise(other.x, other.z);
  }

  private circle(dt: number, { him }: Moment): void {
    this.aloft += dt;
    this.angle += (this.sense * FLIES * dt) / this.home.wide;
    if (this.birds.every(({ does }) => does === "peck" || does === "look" || does === "walk")) return void (this.aloft = 0);
    if (this.aloft < this.stay || this.birds.some(({ does }) => does === "land" || does === "look" || does === "peck" || does === "walk")) return;
    // Somewhere near, where he is not.
    const off = ({ x, z }: { x: number; z: number }) => Math.hypot(x - him.x, z - him.z);
    let free = this.plan.homes.filter((home) => off(home) > FAR);
    if (!free.length) {
      const [farthest] = [...this.plan.homes].sort((a, b) => off(b) - off(a));
      if (this.aloft < this.stay + WAITS || off(farthest!) < NEAR) return;
      free = [farthest!];
    }
    this.home = free[Math.floor(Math.random() * free.length)]!;
    for (const bird of this.birds) {
      const [x, z] = this.spot(this.home) ?? [this.home.x, this.home.z];
      Object.assign(bird.goal, { x, z, y: this.stuff.floor(x, z) });
      Object.assign(bird, { does: "land", since: -bird.behind * 1.6 - Math.random() * 0.8 });
    }
  }

  private fly(bird: Bird, dt: number): void {
    const { home, angle, sense } = this, { how, goal } = bird;
    bird.since += dt;
    let wx = bird.vx, wy = 0, wz = bird.vz, quick = 3, power = 1;
    if (bird.does === "rise") {
      if (bird.since < 0) return this.fold(bird, dt);
      // Nearly straight up until the roofs are below.
      wy = 4.6;
      wx = bird.vx * 1.01;
      wz = bird.vz * 1.01;
      quick = 5;
      if (bird.y > home.high * 0.72 || bird.since > 2.6) bird.does = "circle";
    } else {
      const lands = bird.does === "land" && bird.since > 0;
      const at = angle - sense * bird.behind, wide = home.wide + bird.aside;
      let tx = home.x + Math.cos(at) * wide, tz = home.z + Math.sin(at) * wide, ty = home.high + bird.above + Math.sin(bird.since * 0.9 + bird.behind * 5) * 0.5;
      let fast = FLIES * 1.12;
      if (lands) {
        const far = Math.hypot(goal.x - bird.x, goal.z - bird.z);
        [tx, tz] = [goal.x, goal.z];
        // Down a slope steep enough to come in over the roofs.
        ty = goal.y + Math.min(home.high, far * 1.05);
        fast = Math.min(FLIES, 0.7 + far * 1.1);
        quick = 4;
        power = far < 3 ? 1 : 0.25;
        if (far < 0.35 && bird.y - goal.y < 0.12) return this.alight(bird);
      }
      const dx = tx - bird.x, dy = ty - bird.y, dz = tz - bird.z, off = Math.hypot(dx, dz) || 1;
      if (!lands) fast = Math.min(FLIES * 1.5, off * 1.6);
      wx = (dx / off) * fast;
      wz = (dz / off) * fast;
      wy = clamp(dy * 1.8, lands ? -3.4 : -2, 3.4);
      if (!lands) power = 0.55 + 0.45 * smoothstep(wy, -0.5, 1.5);
    }
    bird.vx = damp(bird.vx, wx, quick, dt);
    bird.vy = damp(bird.vy, wy, quick * 1.6, dt);
    bird.vz = damp(bird.vz, wz, quick, dt);
    bird.x += bird.vx * dt;
    bird.y = Math.max(bird.does === "land" ? goal.y : -Infinity, bird.y + bird.vy * dt);
    bird.z += bird.vz * dt;
    const flat = Math.hypot(bird.vx, bird.vz);
    const off = flat > 0.4 ? wrap(Math.atan2(-bird.vx, -bird.vz) - bird.heading) : 0;
    bird.heading += off * (1 - Math.exp(-7 * dt));
    bird.roll = damp(bird.roll, clamp(-off * 1.4, -0.9, 0.9), 5, dt);
    // Level in the air; tipped up to go up, and to brake.
    const brakes = bird.does === "land" && flat < 2.2 ? 0.55 : 0;
    bird.pitch = damp(bird.pitch, LEAN.paloma - clamp(Math.atan2(bird.vy, flat + 1.4) * 0.7, -0.35, 0.9) - brakes, 9, dt);
    how.open = damp(how.open, 1, 22, dt);
    how.bow = damp(how.bow, 0, 10, dt);
    how.nod = damp(how.nod, -0.1, 8, dt);
    how.turn = damp(how.turn, 0, 8, dt);
    how.stride = damp(how.stride, 0, 8, dt);
    how.light = damp(how.light, 1, 2, dt);
    // Now and then a few of them only glide.
    const glides = bird.does === "circle" && Math.sin(bird.since * 0.8 + bird.behind * 9) > 0.72 ? 0.12 : 1;
    const wide = (bird.does === "rise" ? 1.15 : 0.35 + 0.55 * power) * glides;
    bird.beat += (bird.does === "rise" || brakes ? BEAT.up : BEAT.on) * dt;
    how.arm = damp(how.arm, 0.18 + wide * Math.sin(bird.beat), 60, dt);
    how.hand = damp(how.hand, 0.5 * wide * Math.sin(bird.beat - 1.1), 60, dt);
  }

  private alight(bird: Bird): void {
    const { goal } = bird;
    Object.assign(bird, { x: bird.x, y: goal.y, z: bird.z, vx: 0, vy: 0, vz: 0, does: "look", left: 0.5 + Math.random() * 2, since: 0, hurry: false });
    bird.how.light = this.stuff.light(bird.x, bird.y, bird.z);
  }

  /** Wings back to the body. */
  private fold(bird: Bird, dt: number): void {
    const { how } = bird;
    how.open = damp(how.open, 0, 13, dt);
    if (how.open < 0.01) how.open = 0;
    how.arm = damp(how.arm, 0.5, 10, dt);
    how.hand = damp(how.hand, 0, 10, dt);
    bird.pitch = damp(bird.pitch, 0, 10, dt);
    bird.roll = damp(bird.roll, 0, 10, dt);
  }

  private stroll(bird: Bird, dt: number, { him, others }: Moment): void {
    const { how } = bird, { stuff, wary } = this;
    bird.since += dt;
    bird.left -= dt;
    this.fold(bird, dt);
    // Out of the way of whoever comes past.
    const near = Math.hypot(bird.x - him.x, bird.z - him.z);
    let from: { x: number; z: number } | null = near < (him.low ? 1.5 : 2.6) ? him : null;
    for (const other of others) if (Math.abs(other.x - bird.x) < PASSER && Math.abs(other.z - bird.z) < PASSER) from = other;
    if (from && !(bird.does === "walk" && bird.hurry)) this.dodge(bird, from);
    if (bird.left <= 0 && bird.does !== "walk") this.next(bird);
    let nod = 0, bow = 0;
    if (bird.does === "walk") {
      const dx = bird.goal.x - bird.x, dz = bird.goal.z - bird.z, far = Math.hypot(dx, dz);
      const speed = bird.hurry ? HURRIES : WALKS;
      const gap = wrap(Math.atan2(-dx, -dz) - bird.heading);
      bird.heading += clamp(gap, -7 * dt, 7 * dt);
      const goes = speed * smoothstep(1.4 - Math.abs(gap), 0, 1);
      const x = bird.x - Math.sin(bird.heading) * goes * dt, z = bird.z - Math.cos(bird.heading) * goes * dt;
      if (far < 0.08 || bird.since > 9 || stuff.room(x, z) < 0.1) this.next(bird, true);
      else {
        bird.x = x;
        bird.z = z;
        bird.y = damp(bird.y, stuff.floor(x, z), 16, dt);
      }
      bird.steps += (goes * dt) / 0.052;
      how.stride = Math.sin(bird.steps * Math.PI) * 0.55;
      // The head stays behind and then jerks ahead, once for each step.
      const beat = (bird.steps % 1 + 1) % 1;
      nod = lerp(0.2, -0.22, beat < 0.7 ? beat / 0.7 : (1 - beat) / 0.3);
    } else {
      how.stride = damp(how.stride, 0, 12, dt);
      if (bird.does === "peck" && wary < 0.5) {
        // Down, up a little, down again, and now and then a look around.
        const beat = (bird.since * 1.55 + bird.behind) % 1, stab = smoothstep(beat, 0, 0.13) * (1 - smoothstep(beat, 0.22, 0.4));
        bow = 0.42 + 0.34 * stab;
        nod = 0.55 + 0.75 * stab;
      } else if (bird.since > bird.wants) {
        bird.wants = bird.since + 0.25 + Math.random() * 1.1;
        bird.gaze = (Math.random() - 0.5) * 2.2;
      }
    }
    const looks = bird.does === "look" || wary > 0.5 && bird.does === "peck";
    how.turn = damp(how.turn, looks ? bird.gaze : 0, 22, dt);
    how.nod = damp(how.nod, nod - 0.12 * wary, 30, dt);
    how.bow = damp(how.bow, bow * (1 - wary) - 0.1 * wary, 14, dt);
  }

  private next(bird: Bird, arrived = false): void {
    bird.since = bird.wants = 0;
    bird.hurry = false;
    const chance = Math.random();
    if (chance < 0.34 && !arrived) {
      const spot = this.spot({ x: bird.x, z: bird.z, around: 1.6 }, 3);
      const { home } = this;
      if (spot && Math.hypot(spot[0] - home.x, spot[1] - home.z) < home.around + 0.5) {
        [bird.goal.x, bird.goal.z] = spot;
        bird.does = "walk";
        return;
      }
    }
    bird.does = chance < 0.8 ? "peck" : "look";
    bird.left = bird.does === "peck" ? 1.5 + Math.random() * 4 : 0.6 + Math.random() * 2;
  }

  /** A few quick steps away from somebody. */
  private dodge(bird: Bird, from: { x: number; z: number }): void {
    const way = Math.atan2(bird.z - from.z, bird.x - from.x);
    for (const off of [0, 0.7, -0.7, 1.3, -1.3]) {
      const x = bird.x + Math.cos(way + off) * 1.3, z = bird.z + Math.sin(way + off) * 1.3;
      if (this.stuff.room(x, z) < 0.25) continue;
      Object.assign(bird, { does: "walk", hurry: true, since: 0 });
      [bird.goal.x, bird.goal.z] = [x, z];
      return;
    }
  }

  private show(): void {
    if (!this.group.visible) return;
    this.birds.forEach((bird, i) => {
      this.drawn.set(i, bird, bird.heading, bird.pitch, bird.roll, bird.size, bird.how);
      const flies = bird.how.open > 0.5;
      if (flies) this.blots.set(i, bird.x, -50, bird.z, 0, 0, 0);
      else this.blots.set(i, bird.x, bird.y, bird.z, bird.heading, 0.2 * bird.size, 0.34 * bird.size);
    });
    this.drawn.send();
    this.blots.send();
  }

  leave(): void {
    this.group.removeFromParent();
    this.drawn.leave();
    this.blots.leave();
  }
}
