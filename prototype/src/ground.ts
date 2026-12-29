import { MathUtils } from "three";
import type { Gate } from "./hinge";
import type { MoodName } from "./mood";

/** One storey or one flight, as the builders write it. */
export interface GridInfo {
  name: string;
  cell: number;
  x: number;
  z: number;
  width: number;
  height: number;
  radius: number;
  /** Height of a zero in the floor layer, and what each byte adds. */
  base: number;
  unit: number;
  /** The part it answers for. Beyond it the grid goes on for a little, so that
   *  nobody notices when the next one takes over. */
  own: [x0: number, z0: number, x1: number, z1: number];
  /** Heights of feet that it answers for, before any grid without them: the
   *  storeys of a house, whose stairs belong half to each. */
  tall?: [from: number, to: number];
  stairs?: boolean;
  /** Bytes that say what is different in it on Day 0. They follow all the grids. */
  changes?: number;
  /** Where one more byte per cell starts in the file, which says what the ground is. */
  kinds?: number;
}

export type Body = "stand" | "crouch";

/** The last layer says what a jump makes of a cell: five bits for the height of
 *  whatever lies low there, and three for how far feet get up before the head
 *  touches something, both over the floor. All zeros stop him at any height. */
const LOW = 0.022, TOPS = 31;
const LIFTS = [0, 0.2, 0.3, 0.45, 0.6, 0.7, 0.9, 1.4];
/** Room that a body needs under a shutter. */
const TALL: Record<Body, number> = { stand: 1.71, crouch: 1.16 };
/** Feet get onto what is this little higher than they are. */
const LIP = 0.06;
/** Half the width of a sole: this far past an edge it still carries him. */
const SOLE = 0.12;
export const LAYERS = 4;

/** What a body needs to know of the place it stands on. */
export interface Ground {
  /** Of a body. */
  readonly radius: number;
  /** Steps under an even slope. */
  readonly stairs: boolean;
  /** Metres from a point to what stops a body. With `y` its feet are up there,
   *  off the floor, and what is lower than them does not count. */
  clearance(x: number, z: number, body: Body, y?: number): number;
  /** Height of the floor. */
  floor(x: number, z: number): number;
  /** Height of what carries feet that are at `y`: something low, or the floor. */
  support(x: number, z: number, y: number): number;
  /** The highest that feet get here before the head touches something. */
  ceiling(x: number, z: number): number;
}

/** The layers of a grid on Day 23, and on Day 0. */
export type Days = Record<MoodName, Uint8Array> & { kinds?: Uint8Array };

/** What the ground is, for wheels. The kerb is a strip along its high side. */
export const KIND = { none: 0, road: 1, kerb: 2, hard: 3, grass: 4 } as const;

/** The grids of a file, one after the other. What is different on Day 0 comes in
 *  runs: where it starts, how long it is, and the bytes. */
export function readGrids(infos: GridInfo[], walks: Uint8Array): Days[] {
  let from = 0;
  const take = (size: number) => walks.subarray(from, (from += size));
  const plain = infos.map(({ width, height }) => take(width * height * LAYERS));
  return infos.map(({ changes, kinds: at, width, height }, i) => {
    const dia23 = plain[i]!, kinds = at === undefined ? undefined : walks.subarray(at, at + width * height);
    if (!changes) return { dia23, dia0: dia23, kinds };
    const dia0 = dia23.slice(), runs = take(changes), view = new DataView(runs.buffer, runs.byteOffset, runs.byteLength);
    for (let at = 0; at < runs.length; ) {
      const start = view.getUint32(at, true), length = view.getUint32(at + 4, true);
      dia0.set(runs.subarray((at += 8), (at += length)), start);
    }
    return { dia23, dia0, kinds };
  });
}

/** Distances to the nearest obstacle and floor heights on a regular grid. */
export class WalkGrid implements Ground {
  readonly radius: number;
  readonly stairs: boolean;
  private readonly size: number;
  private bytes: Uint8Array;

  /** @param gates doors, which stand wherever they were left */
  constructor(
    readonly info: GridInfo,
    private readonly days: Days,
    readonly gates: Gate[] = [],
  ) {
    this.radius = info.radius;
    this.stairs = info.stairs ?? false;
    this.size = info.width * info.height;
    this.bytes = days.dia23;
  }

  /** From now on it is as on that day. */
  dawn(day: MoodName): void {
    this.bytes = this.days[day];
  }

  /** The same place on some day, whichever it is now.
   *  @param gates others than its own */
  on(day: MoodName, gates = this.gates): WalkGrid {
    const twin = new WalkGrid(this.info, this.days, gates);
    twin.dawn(day);
    return twin;
  }

  /** Whether it answers for a spot, or for one within a margin of it. */
  owns(x: number, z: number, margin = 0): boolean {
    const [x0, z0, x1, z1] = this.info.own;
    return x >= x0 - margin && x <= x1 + margin && z >= z0 - margin && z <= z1 + margin;
  }

  clearance(x: number, z: number, body: Body, y?: number): number {
    let room = y === undefined ? this.read(x, z, body === "stand" ? 0 : 1) * 0.01 : this.aloft(x, z, y);
    for (const gate of this.gates) {
      if (gate.bottom && gate.bottom() - (y ?? this.floor(x, z)) > TALL[body]) continue;
      room = Math.min(room, gate.distance(x, z));
    }
    return room;
  }

  /** Metres to what will still be there in a moment: walls and doors, nobody. */
  lasting(x: number, z: number): number {
    let room = this.read(x, z, 0) * 0.01;
    for (const gate of this.gates) if (!gate.alive) room = Math.min(room, gate.distance(x, z));
    return room;
  }

  /** What the ground is there, as in KIND: none where the level says nothing. */
  kind(x: number, z: number): number {
    const { days: { kinds }, info: { cell, width, height } } = this;
    const i = Math.floor((x - this.info.x) / cell), j = Math.floor((this.info.z - z) / cell);
    return (i >= 0 && j >= 0 && i < width && j < height && kinds?.[j * width + i]) || KIND.none;
  }

  floor(x: number, z: number): number {
    return this.info.base + this.read(x, z, 2) * this.info.unit;
  }

  support(x: number, z: number, y: number): number {
    let best = this.floor(x, z);
    this.around(x, z, SOLE, (floor, top, lift) => {
      if (lift && top && floor + top <= y + LIP) best = Math.max(best, floor + top);
    });
    return best;
  }

  ceiling(x: number, z: number): number {
    let least = Infinity;
    // A wall beside him is no roof: what stops him at any height has to be over his head.
    this.around(x, z, this.radius - 0.03, (floor, _top, lift, far) => {
      if (lift || far < SOLE) least = Math.min(least, floor + lift);
    });
    for (const gate of this.gates) if (gate.bottom && gate.distance(x, z) < this.radius - 0.03) least = Math.min(least, gate.bottom() - TALL.stand);
    return least;
  }

  /** Room off the floor. His lower end is round there: the less something
   *  rises above his feet, the closer he gets to it, and he slides off edges. */
  private aloft(x: number, z: number, y: number): number {
    const { radius } = this;
    let room = radius + 0.06;
    this.around(x, z, room, (floor, top, lift, far) => {
      let need = radius;
      if (lift && y <= floor + lift + 0.01) {
        const sunk = floor + top - y - LIP;
        if (!top || sunk <= 0) return;
        if (sunk < radius) need = Math.sqrt(sunk * (2 * radius - sunk));
      }
      room = Math.min(room, far - need + radius);
    });
    return room;
  }

  /** Calls back for every cell whose middle is within reach of a point. */
  private around(x: number, z: number, reach: number, each: (floor: number, top: number, lift: number, far: number) => void): void {
    const { info, bytes, size } = this;
    const { cell, width, height, base, unit } = info;
    const u = (x - info.x) / cell - 0.5, v = (info.z - z) / cell - 0.5, r = reach / cell;
    for (let j = Math.max(0, Math.ceil(v - r)); j <= Math.min(height - 1, v + r); j++) {
      for (let i = Math.max(0, Math.ceil(u - r)); i <= Math.min(width - 1, u + r); i++) {
        const far = Math.hypot(i - u, j - v) * cell;
        if (far > reach) continue;
        const at = j * width + i, low = bytes[3 * size + at]!, top = low & TOPS;
        each(base + bytes[2 * size + at]! * unit, top && (top - 0.5) * LOW, LIFTS[low >> 5]!, far);
      }
    }
  }

  private read(x: number, z: number, layer: number): number {
    const { cell, width, height } = this.info;
    const u = MathUtils.clamp((x - this.info.x) / cell - 0.5, 0, width - 1.001);
    const v = MathUtils.clamp((this.info.z - z) / cell - 0.5, 0, height - 1.001);
    const i = Math.floor(u);
    const j = Math.floor(v);
    const first = layer * this.size + j * width + i;
    const { bytes } = this;
    const near = bytes[first]! + (bytes[first + 1]! - bytes[first]!) * (u - i);
    const far = bytes[first + width]! + (bytes[first + width + 1]! - bytes[first + width]!) * (u - i);
    return near + (far - near) * (v - j);
  }
}

/** Metres between two floors that count as one storey: there the first grid goes
 *  first, however high he jumps. */
const SAME = 0.2;

/** Among those that answer for a spot, the house that says so, or the one whose
 *  floor is nearest to some feet: storeys and flights lie on top of each other. */
export function under<T extends WalkGrid>(grids: Iterable<T>, x: number, y: number, z: number): T | null {
  let found: T | null = null, least = Infinity;
  for (const grid of grids) {
    if (!grid.owns(x, z)) continue;
    const { tall } = grid.info;
    if (tall && y >= tall[0] && y < tall[1]) return grid;
    if (tall) continue;
    const gap = Math.abs(grid.floor(x, z) - y);
    if (gap < least - SAME) [found, least] = [grid, gap];
  }
  return found;
}

/** The nearest spot where somebody fits, going round in growing circles. */
export function freeSpot(ground: Ground, x: number, z: number, room = ground.radius, reach = 3): [x: number, z: number] | null {
  for (let away = 0; away <= reach; away += 0.1) {
    const turns = Math.max(1, Math.ceil((away * 2 * Math.PI) / 0.15));
    for (let i = 0; i < turns; i++) {
      const angle = (i / turns) * 2 * Math.PI;
      const u = x + Math.cos(angle) * away, v = z + Math.sin(angle) * away;
      if (ground.clearance(u, v, "crouch") >= room) return [u, v];
    }
  }
  return null;
}

/** Whether somebody can get `need` metres away from where he is.
 *  @param y where his feet are, when that is not the floor */
export function wayOut(ground: Ground, x: number, z: number, body: Body, y?: number, need = 1): boolean {
  const cell = 0.05, reach = Math.ceil(need / cell), wide = 2 * reach + 1;
  const seen = new Uint8Array(wide * wide);
  const next = [reach * wide + reach];
  seen[next[0]!] = 1;
  for (const at of next) {
    const i = (at % wide) - reach, j = Math.floor(at / wide) - reach;
    if (Math.max(Math.abs(i), Math.abs(j)) === reach) return true;
    for (const [u, v] of [[i + 1, j], [i - 1, j], [i, j + 1], [i, j - 1]] as const) {
      const to = (v + reach) * wide + u + reach;
      if (seen[to]) continue;
      seen[to] = 1;
      // Beside him it may be tight still: he is being pushed.
      if (Math.hypot(u, v) * cell < 0.12 || ground.clearance(x + u * cell, z + v * cell, body, y) >= ground.radius - 0.03) next.push(to);
    }
  }
  return false;
}

/** Baked light over the floor of one grid, so that whoever walks there is lit
 *  like the level. */
export class GroundLight {
  private static readonly CELL = 0.5;
  private readonly width: number;
  private readonly height: number;
  private readonly sum: Float32Array;
  private readonly weight: Float32Array;

  /** @param lights how many were baked apart */
  constructor(
    private readonly grid: WalkGrid,
    private readonly lights: number,
  ) {
    const { width, height, cell } = grid.info;
    this.width = Math.ceil((width * cell) / GroundLight.CELL);
    this.height = Math.ceil((height * cell) / GroundLight.CELL);
    this.weight = new Float32Array(this.width * this.height);
    this.sum = new Float32Array(this.weight.length * lights);
  }

  /** One triangle of the level and its bytes: every light of the first corner,
   *  then the next. Counts only when it is part of this floor. */
  add(points: ArrayLike<number>, bytes: Uint8Array, first: number): void {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = points as unknown as [number, number, number, number, number, number, number, number, number];
    const x = (ax + bx + cx) / 3, z = (az + bz + cz) / 3;
    const at = this.index(x, z);
    if (at < 0) return;
    const area = (bz - az) * (cx - ax) - (bx - ax) * (cz - az); // twice the footprint, positive when it faces up
    if (area < 1e-3) return;
    const floor = this.grid.floor(x, z);
    if (Math.max(ay, by, cy) > floor + 0.24 || Math.min(ay, by, cy) < floor - 0.24) return;
    const { lights } = this;
    for (let i = 0; i < lights * 3; i++) this.sum[at * lights + (i % lights)]! += (bytes[first + i]! / 765) * area;
    this.weight[at]! += area;
  }

  /** Same scale as the baked corners: a square root between 0 and 1. */
  sample(x: number, z: number, light = 0): number {
    let sum = 0, weight = 0;
    const { CELL } = GroundLight;
    const { info } = this.grid;
    const u = (x - info.x) / CELL, v = (info.z - z) / CELL;
    for (let i = -1; i <= 1; i++) {
      for (let j = -1; j <= 1; j++) {
        const at = this.index(x + i * CELL, z - j * CELL);
        if (at < 0 || !this.weight[at]) continue;
        const share = Math.max(0, 1.5 - Math.abs(u - Math.floor(u) - 0.5 - i)) * Math.max(0, 1.5 - Math.abs(v - Math.floor(v) - 0.5 - j));
        sum += (this.sum[at * this.lights + light]! / this.weight[at]!) * share;
        weight += share;
      }
    }
    return weight ? sum / weight : 0.6;
  }

  private index(x: number, z: number): number {
    const { info } = this.grid;
    const i = Math.floor((x - info.x) / GroundLight.CELL), j = Math.floor((info.z - z) / GroundLight.CELL);
    return i < 0 || j < 0 || i >= this.width || j >= this.height ? -1 : j * this.width + i;
  }
}
