import type { WalkGrid } from "./ground";

/** What stands somewhere and takes room, seen from above. */
export interface Disc {
  x: number;
  z: number;
  radius: number;
}

/** A way in even steps, and the places on it where somebody stays for a while. */
export interface Route {
  x: Float32Array;
  z: Float32Array;
  stops: Map<number, number>;
  /** Whether its end is its beginning. Otherwise one comes back the same way. */
  round: boolean;
}

/** Metres between two places that are tried, and between two points of a route. */
const STEP = 0.25;
export const STRIDE = 0.2;
/** Metres to the nearest wall: the least, and what one likes to have. */
const TIGHT = 0.33, EASY = 0.6;
/** How much longer a metre feels on the road than on the pavement. */
const ROAD = 1.5;
const PAVED = 0.08;

/** Pavements that the walk grid has at the height of the road, because
 *  build_street.py does not know the names of these copies: x and z of both
 *  corners. Feet would sink into them. Not needed any more once the grid has them. */
const SUNK = [[-3.8, 4, -2.52, 16], [2.52, 4, 3.8, 16], [-20, -37.4, 20, -36.02], [-20, -19.98, -8, -18.6], [8, -19.98, 20, -18.6]] as const;
const KERB = 0.148;

/** Height of what one sees under some feet in the street. */
export function footing(grid: WalkGrid, x: number, z: number): number {
  const floor = grid.floor(x, z);
  return floor < KERB && SUNK.some(([x0, z0, x1, z1]) => x > x0 && x < x1 && z > z0 && z < z1) ? KERB : floor;
}

export type Point = [x: number, z: number];
/** Places looked at between two chances to stop for this frame, and at most. */
const SLICE = 40, MOST = 14000;

interface Terms {
  /** What stands in the way besides the walls. */
  discs?: Disc[];
  /** How much longer a metre feels on the road. */
  road?: number;
  /** Where one goes at all. */
  within?: (x: number, z: number) => boolean;
}

/** The walk grid as places a step apart, to search ways in. It remembers what it
 *  has asked the grid, so the second search is much quicker. One at a time. */
export class Lattice {
  private readonly wide: number;
  private readonly deep: number;
  /** What a metre costs at each place, once known. */
  private readonly rough: Float32Array;
  private readonly cost: Float64Array;
  private readonly before: Int32Array;

  constructor(
    private readonly grid: WalkGrid,
    private readonly terms: Terms = {},
  ) {
    const [x0, z0, x1, z1] = grid.info.own;
    this.wide = Math.floor((x1 - x0) / STEP) + 1;
    this.deep = Math.floor((z1 - z0) / STEP) + 1;
    this.rough = new Float32Array(this.wide * this.deep);
    this.cost = new Float64Array(this.rough.length);
    this.before = new Int32Array(this.rough.length);
  }

  /** Something else stands there now: it asks the grid again. */
  forget(): void {
    this.rough.fill(0);
  }

  /** The easiest way between two spots. It yields now and then, for whoever has
   *  other things to do in this frame.
   *  @param near whether as near as one gets will do; otherwise null
   *  @param avoid a place to stay away from this time */
  *search(from: Point, to: Point, near = false, avoid: Disc | null = null): Generator<void, Point[] | null> {
    const { wide, deep, cost, before } = this;
    cost.fill(Infinity);
    before.fill(-1);
    const start = this.fit(from), end = this.fit(to);
    const endX = end % wide, endZ = Math.floor(end / wide);
    const heap: [guess: number, at: number][] = [[0, start]];
    cost[start] = 0;
    let nearest = start, least = Infinity, looked = 0;
    while (heap.length && looked < MOST) {
      const [guess, at] = pop(heap);
      if (at === end) break;
      const i = at % wide, j = Math.floor(at / wide);
      const left = Math.hypot(i - endX, j - endZ);
      // An easier way to it has been found since.
      if (guess > cost[at]! + left * STEP + 1e-6) continue;
      if (++looked % SLICE === 0) yield;
      if (left < least) [nearest, least] = [at, left];
      for (let v = -1; v <= 1; v++) {
        for (let u = -1; u <= 1; u++) {
          if ((!u && !v) || i + u < 0 || j + v < 0 || i + u >= wide || j + v >= deep) continue;
          const next = at + v * wide + u;
          let price = this.price(next);
          if (avoid && Math.hypot(this.x(next) - avoid.x, this.z(next) - avoid.z) < avoid.radius) price *= 12;
          const total = cost[at]! + Math.hypot(u, v) * STEP * price;
          if (total >= cost[next]!) continue;
          cost[next] = total;
          before[next] = at;
          push(heap, [total + Math.hypot(i + u - endX, j + v - endZ) * STEP, next]);
        }
      }
    }
    const last = cost[end]! < Infinity ? end : nearest;
    if (last !== end && !near) return null;
    const path: Point[] = [];
    for (let at = last; at >= 0; at = before[at]!) path.unshift([this.x(at), this.z(at)]);
    return path;
  }

  /** The nearest place where one fits, or null. */
  free(spot: Point): Point | null {
    const at = this.fit(spot);
    return this.price(at) < Infinity ? [this.x(at), this.z(at)] : null;
  }

  private x(at: number): number {
    return this.grid.info.own[0] + (at % this.wide) * STEP;
  }

  private z(at: number): number {
    return this.grid.info.own[1] + Math.floor(at / this.wide) * STEP;
  }

  private price(at: number): number {
    const known = this.rough[at];
    if (known) return known;
    const { grid } = this, { discs = [], road = ROAD, within } = this.terms;
    const x = this.x(at), z = this.z(at);
    let room = within && !within(x, z) ? 0 : grid.lasting(x, z);
    for (const disc of discs) room = Math.min(room, Math.hypot(x - disc.x, z - disc.z) - disc.radius);
    return (this.rough[at] = room < TIGHT ? Infinity : (footing(grid, x, z) > PAVED ? 1 : road) + Math.max(0, EASY - room) * 3);
  }

  /** The nearest place where one fits: things move a little from one street to the next. */
  private fit([x, z]: Point): number {
    const { wide, deep } = this, [x0, z0] = this.grid.info.own;
    const i = Math.min(wide - 1, Math.max(0, Math.round((x - x0) / STEP))), j = Math.min(deep - 1, Math.max(0, Math.round((z - z0) / STEP)));
    for (let ring = 0; ring < 6; ring++) {
      let best = -1, least = Infinity;
      for (let v = Math.max(-ring, -j); v <= Math.min(ring, deep - 1 - j); v++) {
        for (let u = Math.max(-ring, -i); u <= Math.min(ring, wide - 1 - i); u++) {
          const at = (j + v) * wide + i + u, price = this.price(at);
          if (price < least) [best, least] = [at, price];
        }
      }
      if (best >= 0) return best;
    }
    return j * wide + i;
  }
}

/** Joins some stops with ways that stay clear of walls, and rounds the corners.
 *  @param breathe called between two pieces of work */
export async function plan(grid: WalkGrid, discs: Disc[], stops: readonly (readonly [x: number, z: number, wait: number])[], round: boolean, breathe: () => Promise<void>): Promise<Route | null> {
  const path: [number, number][] = [], waits: [x: number, z: number, wait: number][] = [];
  const legs = round ? [...stops, stops[0]!] : stops;
  const lattice = new Lattice(grid, { discs });
  for (let i = 1; i < legs.length; i++) {
    const [ax, az] = legs[i - 1]!, [bx, bz] = legs[i]!;
    const search = lattice.search([ax, az], [bx, bz]);
    let step = search.next();
    while (!step.done) step = search.next();
    const leg = step.value;
    if (!leg) return null;
    path.push(...(path.length ? leg.slice(1) : leg));
    await breathe();
  }
  for (const [x, z, wait] of stops) if (wait) waits.push([x, z, wait]);

  const free = (x: number, z: number) => grid.clearance(x, z, "stand") >= TIGHT - 0.02 && discs.every((disc) => Math.hypot(x - disc.x, z - disc.z) - disc.radius >= TIGHT - 0.02);
  // Relaxed like a rope: a lattice only knows eight directions, and nobody walks like that.
  for (let pass = 0; pass < 14; pass++) {
    for (let i = 0; i < path.length; i++) {
      if (!round && (i === 0 || i === path.length - 1)) continue;
      const a = path.at(i - 1)!, b = path[(i + 1) % path.length]!, p = path[i]!;
      const x = (a[0] + b[0] + p[0]) / 3, z = (a[1] + b[1] + p[1]) / 3;
      if (free(x, z)) path[i] = [x, z];
    }
  }
  const xs: number[] = [], zs: number[] = [];
  let left = 0;
  for (let i = 1; i < path.length; i++) {
    const [ax, az] = path[i - 1]!, [bx, bz] = path[i]!;
    const length = Math.hypot(bx - ax, bz - az);
    for (; left < length; left += STRIDE) {
      xs.push(ax + ((bx - ax) * left) / length);
      zs.push(az + ((bz - az) * left) / length);
    }
    left -= length;
  }
  const route: Route = { x: Float32Array.from(xs), z: Float32Array.from(zs), stops: new Map(), round };
  for (const [x, z, wait] of waits) {
    let best = 0;
    xs.forEach((_, i) => Math.hypot(xs[i]! - x, zs[i]! - z) < Math.hypot(xs[best]! - x, zs[best]! - z) && (best = i));
    route.stops.set(best, wait);
  }
  return route;
}

function push(heap: [number, number][], item: [number, number]): void {
  let i = heap.push(item) - 1;
  for (let up = (i - 1) >> 1; i && heap[up]![0] > item[0]; i = up, up = (i - 1) >> 1) heap[i] = heap[up]!;
  heap[i] = item;
}

function pop(heap: [number, number][]): [number, number] {
  const top = heap[0]!, last = heap.pop()!;
  if (!heap.length) return top;
  let i = 0;
  for (let next = 1; next < heap.length; i = next, next = 2 * i + 1) {
    if (next + 1 < heap.length && heap[next + 1]![0] < heap[next]![0]) next++;
    if (heap[next]![0] >= last[0]) break;
    heap[i] = heap[next]!;
  }
  heap[i] = last;
  return top;
}
