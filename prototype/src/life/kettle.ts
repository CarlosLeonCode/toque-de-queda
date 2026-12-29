import * as THREE from "three";
import { Blots } from "./blots";
import type { Moment, Piece, Stuff } from "./piece";
import { Birds, LEAN, type Pose, pose } from "./plumage";

/** Black vultures: some sit on high things and others turn in the sky without beating
 *  their wings. Who comes too close makes one fly off, heavily, and join the others. */
export interface KettlePlan {
  kind: "kettle";
  /** How many there are, and where they circle: metres from the middle and up. */
  count: number;
  over: { x: number; z: number; wide: readonly [number, number]; high: readonly [number, number] };
  /** Where they sit: the top of something. */
  perches: readonly (readonly [x: number, y: number, z: number])[];
  /** How many of them sit at first. */
  seated: number;
}

/** Metres at which one flies off, by how he comes. */
const FRIGHT = { crouch: 2.2, walk: 4.2, run: 9 };
/** Metres at which its heavy wings are heard. */
const HEARD = 9;
const LOUD = 14;
/** Metres per second. */
const GLIDES = 7.5;
/** Seconds up there before one comes down, and at most how many do in a minute. */
const STAY = [35, 90] as const, CALM = 14;
/** Larger than a real one, so that it is still a vulture up there. */
const SIZE = 1.3;

const { clamp, damp, smoothstep } = THREE.MathUtils;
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
  pitch: number;
  roll: number;
  does: "sit" | "rise" | "soar" | "come";
  since: number;
  left: number;
  perch: number;
  /** What it does while it sits, and for how long yet. */
  sits: "look" | "hunch" | "preen" | "dry";
  mind: number;
  gaze: number;
  /** Its own circle. */
  wide: number;
  high: number;
  angle: number;
  beat: number;
  size: number;
  how: Pose;
}

export class Kettle implements Piece {
  readonly group = new THREE.Group();
  readonly day = "dia23";
  private readonly birds: Bird[];
  private readonly drawn: Birds;
  private readonly blots: Blots;
  private readonly sense = 1;
  private calm = 0;

  constructor(
    private readonly plan: KettlePlan,
    private readonly stuff: Stuff,
  ) {
    const { count, over, perches, seated } = plan;
    this.drawn = new Birds(stuff.creatures.gallinazo, stuff.materials, count);
    this.blots = new Blots(Math.max(1, perches.length));
    this.birds = Array.from({ length: count }, (_, i): Bird => {
      const perch = i < Math.min(seated, perches.length) ? i : -1, angle = Math.random() * 6.283, wide = between(over.wide), high = between(over.high);
      const [x, y, z] = perch < 0 ? [over.x + Math.cos(angle) * wide, high, over.z + Math.sin(angle) * wide] : perches[perch]!;
      return {
        x, y, z, vx: 0, vy: 0, vz: 0, heading: Math.random() * 6.283, pitch: perch < 0 ? LEAN.gallinazo : 0, roll: 0, does: perch < 0 ? "soar" : "sit", since: 0, left: between(STAY), perch,
        sits: "look", mind: Math.random() * 6, gaze: 0, wide, high, angle, beat: 0, size: SIZE * (0.94 + Math.random() * 0.12), how: { ...pose(), open: perch < 0 ? 1 : 0, light: 1 },
      };
    });
    this.group.add(this.drawn.mesh, this.blots.mesh);
    this.group.name = "kettle";
  }

  hear(reach: number, x: number, z: number): void {
    if (reach < LOUD) return;
    for (const bird of this.birds) if (bird.does === "sit" && Math.hypot(bird.x - x, bird.z - z) < reach * 0.8) this.flee(bird, x, z, Math.random() * 0.9);
  }

  private flee(bird: Bird, x: number, z: number, after: number): void {
    const away = Math.atan2(bird.z - z, bird.x - x);
    Object.assign(bird, { does: "rise", since: -after, perch: -1, vx: Math.cos(away) * 2, vz: Math.sin(away) * 2, vy: 1.2 });
    this.calm = CALM;
    this.stuff.noise(HEARD, bird.x, bird.z);
  }

  update(now: Moment): void {
    const { dt, him } = now, { over } = this.plan;
    if (dt <= 0) return;
    this.group.visible = now.sees(over.x, over.high[1] / 2, over.z, over.wide[1] + over.high[1] / 2 + 12);
    this.calm -= dt;
    const step = Math.min(dt, 0.1), fright = him.speed > 3 ? FRIGHT.run : him.low ? FRIGHT.crouch : FRIGHT.walk;
    this.birds.forEach((bird, i) => {
      bird.since += step;
      if (bird.does === "sit") {
        if (Math.hypot(bird.x - him.x, bird.z - him.z) < fright && Math.abs(bird.y - him.y) < 7) this.flee(bird, him.x, him.z, 0);
        else this.sit(bird, step, now);
      } else this.fly(bird, step, him);
      this.drawn.set(i, bird, bird.heading, bird.pitch, bird.roll, bird.size, bird.how);
    });
    this.plan.perches.forEach(([x, y, z], i) => {
      const taken = this.birds.find((bird) => bird.does === "sit" && bird.perch === i);
      this.blots.set(i, x, y, z, taken?.heading ?? 0, taken ? 0.34 : 0, taken ? 0.62 : 0);
    });
    this.drawn.send();
    this.blots.send();
  }

  private sit(bird: Bird, dt: number, { him, time }: Moment): void {
    const { how } = bird;
    if ((bird.mind -= dt) < 0) {
      const chance = Math.random();
      bird.sits = chance < 0.42 ? "look" : chance < 0.68 ? "hunch" : chance < 0.86 ? "preen" : "dry";
      bird.mind = bird.sits === "dry" ? 9 + Math.random() * 9 : 2 + Math.random() * 6;
      // It never takes its eyes off him for long.
      const near = Math.hypot(bird.x - him.x, bird.z - him.z) < 16;
      const toHim = wrap(Math.atan2(-(him.x - bird.x), -(him.z - bird.z)) - bird.heading);
      bird.gaze = near && Math.abs(toHim) < 1.7 ? clamp(toHim, -1.3, 1.3) : (Math.random() - 0.5) * 2;
      if (Math.random() < 0.15) bird.heading += (Math.random() - 0.5) * 1.2;
    }
    const { sits } = bird;
    const breath = Math.sin(time * 1.6 + bird.wide) * 0.015;
    how.open = damp(how.open, sits === "dry" ? 1 : 0, sits === "dry" ? 2.2 : 3.5, dt);
    how.arm = damp(how.arm, 0.1 + breath * 2, 4, dt);
    how.hand = damp(how.hand, sits === "dry" ? -0.12 + breath : 0, 4, dt);
    how.bow = damp(how.bow, (sits === "hunch" ? 0.16 : sits === "dry" ? -0.12 : 0) + breath, 3, dt);
    how.nod = damp(how.nod, sits === "hunch" ? 0.62 : sits === "preen" ? 1 + 0.18 * Math.sin(time * 7) : 0, 5, dt);
    how.turn = damp(how.turn, sits === "preen" ? (bird.gaze > 0 ? 1.5 : -1.5) : sits === "hunch" ? 0.2 * bird.gaze : bird.gaze, 4, dt);
    // Open wings must not pull in the legs.
    how.stride = 0;
    how.light = this.stuff.light(bird.x, bird.y + 0.3, bird.z);
    bird.pitch = damp(bird.pitch, 0, 6, dt);
    bird.roll = damp(bird.roll, 0, 6, dt);
  }

  private fly(bird: Bird, dt: number, him: Moment["him"]): void {
    const { how } = bird, { over, perches } = this.plan;
    if (bird.since < 0) return;
    let tx: number, ty: number, tz: number, fast = GLIDES, flaps = 0, quick = 1.1;
    if (bird.does === "come") {
      const [x, y, z] = perches[bird.perch]!, far = Math.hypot(x - bird.x, z - bird.z);
      [tx, ty, tz] = [x, y + Math.min(14, far * 0.42), z];
      fast = Math.min(GLIDES, 0.9 + far * 0.8);
      quick = 2.4;
      flaps = smoothstep(far, 9, 2);
      if (far < 0.4 && bird.y - y < 0.2) {
        Object.assign(bird, { x, y, z, vx: 0, vy: 0, vz: 0, does: "sit", since: 0, sits: "look", mind: 2 });
        return;
      }
    } else {
      bird.angle += (this.sense * GLIDES * dt) / bird.wide;
      const breathes = bird.wide * (1 + 0.12 * Math.sin(bird.since * 0.07 + bird.high));
      [tx, ty, tz] = [over.x + Math.cos(bird.angle) * breathes, bird.high + 2.5 * Math.sin(bird.since * 0.11 + bird.wide), over.z + Math.sin(bird.angle) * breathes];
      if (bird.does === "rise") {
        flaps = 1;
        fast = 5;
        quick = 1.6;
        // Wherever it is on the way, the place in its circle is the nearest one.
        bird.angle = Math.atan2(bird.z - over.z, bird.x - over.x) + 0.5 * this.sense;
        if (bird.y > bird.high * 0.75) Object.assign(bird, { does: "soar", since: 0, left: between(STAY) });
      } else {
        // A few beats now and then.
        flaps = Math.sin(bird.since * 0.33 + bird.wide * 3) > 0.94 ? 0.6 : 0;
        if ((bird.left -= dt) < 0) this.settle(bird, him);
      }
    }
    const dx = tx - bird.x, dz = tz - bird.z, off = Math.hypot(dx, dz) || 1, pace = Math.min(fast, off * 1.2);
    bird.vx = damp(bird.vx, (dx / off) * pace, quick, dt);
    bird.vz = damp(bird.vz, (dz / off) * pace, quick, dt);
    bird.vy = damp(bird.vy, clamp((ty - bird.y) * 0.9, bird.does === "come" ? -2.6 : -1, bird.does === "rise" ? 2.7 : 1), 2.2, dt);
    bird.x += bird.vx * dt;
    bird.y += bird.vy * dt;
    bird.z += bird.vz * dt;
    const flat = Math.hypot(bird.vx, bird.vz), veers = flat > 0.4 ? wrap(Math.atan2(-bird.vx, -bird.vz) - bird.heading) : 0;
    bird.heading += veers * (1 - Math.exp(-3.5 * dt));
    const turns = bird.does === "soar" ? (GLIDES / bird.wide) * -this.sense : veers;
    bird.roll = damp(bird.roll, clamp(-turns * 1.1, -0.6, 0.6), 2, dt);
    const brakes = bird.does === "come" && flat < 3 ? 0.5 : 0;
    bird.pitch = damp(bird.pitch, LEAN.gallinazo - clamp(bird.vy * 0.09, -0.2, 0.4) - brakes, 4, dt);
    how.open = damp(how.open, 1, 9, dt);
    how.bow = damp(how.bow, 0, 6, dt);
    how.nod = damp(how.nod, -0.55, 4, dt);
    how.turn = damp(how.turn, 0.35 * Math.sin(bird.since * 0.4 + bird.wide), 3, dt);
    how.light = damp(how.light, 1, 2, dt);
    // Held in a shallow V, and rocking a little.
    bird.beat += 13 * dt * Math.max(flaps, 0.25);
    const rock = 0.05 * Math.sin(bird.since * 1.9 + bird.high);
    how.arm = damp(how.arm, 0.2 + rock + 0.62 * flaps * Math.sin(bird.beat), 14, dt);
    how.hand = damp(how.hand, 0.1 + 0.42 * flaps * Math.sin(bird.beat - 1), 14, dt);
  }

  /** Down to a free place far enough from him, if nothing has scared them lately. */
  private settle(bird: Bird, him: Moment["him"]): void {
    bird.left = between(STAY) * 0.4;
    if (this.calm > 0) return;
    const taken = new Set(this.birds.map(({ perch }) => perch));
    const free = this.plan.perches.map((_, i) => i).filter((i) => !taken.has(i) && Math.hypot(this.plan.perches[i]![0] - him.x, this.plan.perches[i]![2] - him.z) > 13);
    if (!free.length || taken.size > this.plan.seated + 1) return;
    this.calm = 6;
    Object.assign(bird, { does: "come", since: 0, perch: free[Math.floor(Math.random() * free.length)] });
  }

  leave(): void {
    this.group.removeFromParent();
    this.drawn.leave();
    this.blots.leave();
  }
}
