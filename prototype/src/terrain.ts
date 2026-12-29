import { MathUtils } from "three";
import type { Gate } from "./hinge";
import type { WalkGrid } from "./ground";
import { footing } from "./routes";

/** What something with wheels needs to know of the place where it is. */
export interface Terrain {
  /** Metres from a point to whatever stops it. */
  room(x: number, z: number): number;
  /** Height of the road. */
  floor(x: number, z: number): number;
}

const CELL = 0.125;
/** Metres over which it looks for a step, and how high one may be: a kerb is
 *  nothing, and two steps of a stair are too much. */
const SPAN = 4, HIGH = 0.27;
/** Metres of room without which it does not matter: something stands there. */
const TAKEN = 0.08;
const MOST = 255;

/** A level out of doors, for wheels: what stops feet stops them as well, and so do
 *  stairs, drops, and the front doors of the houses, open or not. */
export class Outdoors implements Terrain {
  /** Centimetres to the nearest place where only feet go. */
  private readonly edges: Uint8Array;
  private readonly wide: number;
  private readonly deep: number;
  private readonly x: number;
  private readonly z: number;
  private readonly plain: WalkGrid;

  /** @param grid under the open sky
   *  @param inside other grids of the level, which only feet get into
   *  @param mine what stands for the vehicles themselves among the gates */
  constructor(
    private readonly grid: WalkGrid,
    inside: readonly WalkGrid[],
    private readonly mine: Gate,
  ) {
    const plain = (this.plain = grid.on("dia23", []));
    const [x0, z0, x1, z1] = grid.info.own;
    // One cell more all around, so that the border is an edge like any other.
    this.x = x0 - CELL;
    this.z = z0 - CELL;
    const wide = (this.wide = Math.ceil((x1 - x0) / CELL) + 3), deep = (this.deep = Math.ceil((z1 - z0) / CELL) + 3);
    const floors = new Float32Array(wide * deep), edges = (this.edges = new Uint8Array(wide * deep).fill(MOST));
    for (let j = 0; j < deep; j++) for (let i = 0; i < wide; i++) floors[j * wide + i] = footing(plain, this.x + i * CELL, this.z + j * CELL);
    const free = (at: number) => plain.lasting(this.x + (at % wide) * CELL, this.z + Math.floor(at / wide) * CELL) > TAKEN;
    for (let j = 0; j < deep; j++) {
      for (let i = 0; i < wide; i++) {
        const at = j * wide + i;
        if (i < 1 || j < 1 || i > wide - 3 || j > deep - 3) edges[at] = 0;
        for (const next of [i + SPAN < wide ? 1 : 0, j + SPAN < deep ? wide : 0]) {
          const to = at + next * SPAN;
          if (next && Math.abs(floors[to]! - floors[at]!) > HIGH && free(at) && free(to)) edges[at + (next * SPAN) / 2] = 0;
        }
      }
    }
    for (const { info } of inside) {
      const [a, b, c, d] = info.own;
      for (let j = Math.max(0, Math.ceil((b - this.z) / CELL)); j <= Math.min(deep - 1, (d - this.z) / CELL); j++) {
        for (let i = Math.max(0, Math.ceil((a - this.x) / CELL)); i <= Math.min(wide - 1, (c - this.x) / CELL); i++) edges[j * wide + i] = 0;
      }
    }
    this.spread();
  }

  /** From every edge outwards, there and back again. */
  private spread(): void {
    const { edges, wide, deep } = this, near = CELL * 100, across = near * Math.SQRT2;
    for (const way of [1, -1]) {
      for (let n = 0; n < edges.length; n++) {
        const at = way > 0 ? n : edges.length - 1 - n, i = at % wide, j = Math.floor(at / wide);
        let least = edges[at]!;
        const look = (u: number, v: number, cost: number) => {
          if (i + u >= 0 && i + u < wide && j + v >= 0 && j + v < deep) least = Math.min(least, edges[at + v * wide + u]! + cost);
        };
        look(-way, 0, near);
        look(0, -way, near);
        look(-way, -way, across);
        look(way, -way, across);
        edges[at] = least;
      }
    }
  }

  /** Whether it answers for a spot. */
  owns(x: number, z: number): boolean {
    return this.grid.owns(x, z);
  }

  room(x: number, z: number): number {
    let room = Math.min(this.plain.lasting(x, z), this.edge(x, z));
    for (const gate of this.grid.gates) if (gate !== this.mine && !gate.alive) room = Math.min(room, gate.distance(x, z));
    return room;
  }

  floor(x: number, z: number): number {
    return footing(this.plain, x, z);
  }

  private edge(x: number, z: number): number {
    const { edges, wide } = this;
    const u = MathUtils.clamp((x - this.x) / CELL, 0, wide - 1.001), v = MathUtils.clamp((z - this.z) / CELL, 0, this.deep - 1.001);
    const i = Math.floor(u), j = Math.floor(v), at = j * wide + i;
    const near = edges[at]! + (edges[at + 1]! - edges[at]!) * (u - i);
    const far = edges[at + wide]! + (edges[at + wide + 1]! - edges[at + wide]!) * (u - i);
    return (near + (far - near) * (v - j)) * 0.01;
  }
}
