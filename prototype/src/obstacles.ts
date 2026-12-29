import type * as THREE from "three";
import type { MoodName } from "./mood";

/** Edge of a cube where nothing else is said. */
const CELL = 1 / 16;
const STEP = 0.05;
/** Cubes between the points that stand for a triangle: short enough to leave no
 *  gap that a ball the size of the camera's could find. */
const GRAIN = 0.75;
/** Metres before a point that a sight line does not ask for. */
export const SLACK = 0.16;

/** Things a camera may look past: too narrow or too low to hide the player. */
const SMALL = /crate|carton|bag|bottle|arepa|^gas|griddle|lamp|pole|boards|paper|cables|wheel/;
export const isSmall = (name: string): boolean => SMALL.test(name);

type Point = { x: number; y: number; z: number };

/** Something with a shape of its own, which knows what belongs to it. */
export interface Solid {
  holds?(x: number, y: number, z: number): boolean;
}

/** Where a level's cubes are: same corner as its walk grid, rows towards -z. */
export interface Frame {
  /** Edge of a cube, in metres. */
  cell?: number;
  x: number;
  z: number;
  width: number;
  height: number;
  /** Of the lowest cube. */
  bottom: number;
  /** Whether there is only sky above the last layer; otherwise it is solid. */
  open?: boolean;
  /** Cubes per column, one bit each: a multiple of 32. */
  layers: number;
  /** The part it answers for: x and z of both corners. */
  own: [number, number, number, number];
}

/** A level as small cubes, to know how much room there is around a point. The
 *  walk grid cannot tell: it only knows the height of a body. */
export class Cubes {
  /** Metres that a lift has carried everybody away from where its walls are marked. */
  shift = 0;
  private readonly cell: number;
  private readonly words: number;
  private readonly solid: Uint32Array;
  private readonly small: Uint32Array;
  /** The level without its moving parts, once there are any. */
  private fixed: [Uint32Array, Uint32Array] | null = null;
  /** Words that are not the same every day: where, and what they are on each. */
  private varied: { at: Uint32Array; days: Record<MoodName, [solid: Uint32Array, small: Uint32Array]> } | null = null;

  constructor(private readonly frame: Frame) {
    this.cell = frame.cell ?? CELL;
    this.words = frame.layers / 32;
    this.solid = new Uint32Array(frame.width * frame.height * this.words);
    this.small = new Uint32Array(this.solid.length);
  }

  /** Whether a ball at a point reaches into its part. */
  near(x: number, z: number, radius: number): boolean {
    const [x0, z0, x1, z1] = this.frame.own;
    return x > x0 - radius && x < x1 + radius && z > z0 - radius && z < z1 + radius;
  }

  /** Everything added so far stays; what comes later can be taken back. */
  keep(): void {
    this.fixed = [this.solid.slice(), this.small.slice()];
  }

  restore(): void {
    this.solid.set(this.fixed![0]);
    this.small.set(this.fixed![1]);
  }

  /** Pieces that are there on one day only, on top of what has been added. */
  vary(pieces: Record<MoodName, { points: Float32Array; small: boolean }[]>): void {
    const { solid, small } = this;
    const plain = [solid.slice(), small.slice()] as const;
    const back = () => (solid.set(plain[0]), small.set(plain[1]));
    const other = new Set<number>();
    const mark = (day: MoodName) => pieces[day].forEach((piece) => this.add(piece.points, piece.small));
    for (const day of ["dia23", "dia0"] as const) {
      mark(day);
      for (let i = 0; i < solid.length; i++) if (solid[i] !== plain[0][i] || small[i] !== plain[1][i]) other.add(i);
      back();
    }
    const at = Uint32Array.from(other);
    const words = (day: MoodName): [Uint32Array, Uint32Array] => {
      mark(day);
      const found: [Uint32Array, Uint32Array] = [at.map((i) => solid[i]!), at.map((i) => small[i]!)];
      back();
      return found;
    };
    this.varied = { at, days: { dia23: words("dia23"), dia0: words("dia0") } };
    this.dawn("dia23");
  }

  /** From now on they are as on that day. */
  dawn(day: MoodName): void {
    if (!this.varied) return;
    const { at, days } = this.varied, [solid, small] = days[day];
    at.forEach((word, i) => {
      this.solid[word] = solid[i]!;
      this.small[word] = small[i]!;
    });
  }

  /** The same cubes in other columns: which of these each of them was. */
  rearranged(frame: Pick<Frame, "x" | "z" | "width" | "height">, from: Uint32Array): Cubes {
    const { words } = this;
    const out = new Cubes({ ...this.frame, ...frame });
    for (let i = 0; i < from.length; i++) {
      for (let word = 0; word < words; word++) {
        out.solid[i * words + word] = this.solid[from[i]! * words + word]!;
        out.small[i * words + word] = this.small[from[i]! * words + word]!;
      }
    }
    return out;
  }

  /** Marks one triangle, given as nine numbers. */
  add(p: Float32Array, small: boolean): void {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = p as unknown as [number, number, number, number, number, number, number, number, number];
    const { x: left, z: near, width, height, bottom, layers } = this.frame;
    const { cell } = this, grain = cell * GRAIN;
    const top = bottom + layers * cell;
    if ((ay > top && by > top && cy > top) || (ay < bottom && by < bottom && cy < bottom)) return;
    const { words } = this;
    const bits = small ? this.small : this.solid;
    const ux = bx - ax, uy = by - ay, uz = bz - az;
    const vx = cx - ax, vy = cy - ay, vz = cz - az;
    const across = Math.ceil(Math.hypot(ux, uy, uz) / grain) || 1;
    const along = Math.ceil(Math.hypot(vx, vy, vz) / grain) || 1;
    for (let i = 0; i <= across; i++) {
      const a = i / across, rest = 1 - a;
      const last = Math.ceil(rest * along);
      for (let j = 0; j <= last; j++) {
        const b = Math.min(rest, j / along);
        const column = Math.floor((ax + ux * a + vx * b - left) / cell);
        const row = Math.floor((near - az - uz * a - vz * b) / cell);
        const layer = Math.floor((ay + uy * a + vy * b - bottom) / cell);
        if (column < 0 || row < 0 || layer < 0 || column >= width || row >= height || layer >= layers) continue;
        bits[(row * width + column) * words + (layer >> 5)]! |= 1 << (layer & 31);
      }
    }
  }

  /** What a ball touches: 0 nothing, 1 something small, 2 something solid. */
  touches(x: number, y: number, z: number, radius: number): 0 | 1 | 2 {
    const { x: left, z: near, width, height, bottom, layers, open } = this.frame;
    const { words, cell } = this;
    const u = (x - left) / cell, v = (near - z) / cell, w = (y - this.shift - bottom) / cell, r = radius / cell;
    const i0 = Math.floor(u - r), i1 = Math.floor(u + r), j0 = Math.floor(v - r), j1 = Math.floor(v + r);
    if (i0 < 0 || j0 < 0 || i1 >= width || j1 >= height || w - r < 0 || (w + r >= layers && !open)) return 2;
    let found: 0 | 1 = 0;
    for (let j = j0; j <= j1; j++) {
      const dv = Math.max(0, j - v, v - j - 1);
      for (let i = i0; i <= i1; i++) {
        const du = Math.max(0, i - u, u - i - 1);
        const half = r * r - du * du - dv * dv;
        if (half <= 0) continue;
        const h = Math.sqrt(half);
        const from = Math.floor(w - h), to = Math.min(layers - 1, Math.floor(w + h));
        const at = (j * width + i) * words;
        for (let word = from >> 5; word <= to >> 5; word++) {
          const low = Math.max(0, from - word * 32), high = Math.min(31, to - word * 32);
          const mask = (0xffffffff << low) & (0xffffffff >>> (31 - high));
          if (this.solid[at + word]! & mask) return 2;
          if (this.small[at + word]! & mask) found = 1;
        }
      }
    }
    return found;
  }
}

/** Anything that can say how much room there is in its part of the world. */
export type Space = Pick<Cubes, "near" | "touches">;

/** Every level that is loaded, as one space. */
export class Obstacles {
  readonly levels: Space[] = [];

  /** What a ball touches. Where no level is, everything is solid. */
  touches(x: number, y: number, z: number, radius: number): 0 | 1 | 2 {
    let found: 0 | 1 | 2 = 0, known = false;
    for (const cubes of this.levels) {
      if (!cubes.near(x, z, radius)) continue;
      known = true;
      const hit = cubes.touches(x, y, z, radius);
      if (hit > found) found = hit;
    }
    return known ? found : 2;
  }

  /** Whether an eye sees a point. The last stretch is not asked for, because
   *  the cubes of whatever the thing lies on reach a little above it. What it
   *  belongs to does not hide it: an open door, nearly from its edge, begins
   *  long before its middle. */
  sees(from: Point, x: number, y: number, z: number, whole?: Solid, slack = SLACK): boolean {
    const dx = x - from.x, dy = y - from.y, dz = z - from.z;
    const length = Math.hypot(dx, dy, dz);
    const steps = Math.ceil((length - slack) / (CELL * 0.5));
    for (let i = 1; i < steps; i++) {
      const t = (i * CELL * 0.5) / length;
      const px = from.x + dx * t, py = from.y + dy * t, pz = from.z + dz * t;
      if (this.touches(px, py, pz, 0.004)) return whole?.holds?.(px, py, pz) ?? false;
    }
    return true;
  }

  /** How far a ball gets along a unit direction before something solid stops
   *  it. It may pass small things but never comes to rest inside one. */
  reach(from: Point, toward: THREE.Vector3, length: number, radius: number): number {
    const at = (t: number) => this.touches(from.x + toward.x * t, from.y + toward.y * t, from.z + toward.z * t, radius);
    let free = 0;
    const steps = Math.max(1, Math.ceil(length / STEP));
    for (let i = 1; i <= steps; i++) {
      const t = (length * i) / steps;
      const hit = at(t);
      if (!hit) free = t;
      if (hit < 2) continue;
      // Settle the last step, or the camera would creep along walls in jerks.
      if (free > t - STEP * 1.01) for (let k = 0, step = STEP / 2; k < 4; k++, step /= 2) if (!at(free + step)) free += step;
      break;
    }
    return free;
  }
}
