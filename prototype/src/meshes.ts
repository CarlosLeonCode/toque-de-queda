import * as THREE from "three";
import { ask, inflate, where } from "./files";
import type { MoodName } from "./mood";

/** What the builders write about the meshes of a file. */
export interface MeshList {
  palette: string[];
  meshes: [vertices: number, triangles: number][];
}

/** Files of public/level/, all at once. */
export async function download(files: string[], onProgress: (share: number) => void): Promise<Uint8Array<ArrayBuffer>[]> {
  const responses = await Promise.all(
    files.map((name) => ask(where(`level/${name}`))),
  );
  const total = responses.reduce((sum, r) => sum + Number(r.headers.get("content-length") ?? 0), 0);
  let seen = 0;
  return Promise.all(
    responses.map(async (response) => {
      const parts: Uint8Array[] = [];
      const reader = response.body!.getReader();
      for (let step = await reader.read(); !step.done; step = await reader.read()) {
        parts.push(step.value);
        seen += step.value.length;
        // Without a length, or when compressed, the bar approaches the end instead.
        onProgress(total > seen ? seen / total : 1 - 1 / (1 + seen / 2e6));
      }
      const all = new Uint8Array(parts.reduce((sum, p) => sum + p.length, 0));
      let at = 0;
      for (const part of parts) {
        all.set(part, at);
        at += part.length;
      }
      return inflate(all);
    }),
  );
}

export interface Source {
  positions: Float32Array;
  corners: Uint16Array;
  swatch: Uint8Array;
  slot: Uint8Array;
}

/** Red, green and blue of every swatch, as bytes. */
export const colors = ({ palette }: MeshList): number[][] => palette.map((hex) => [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16)));

/** Slices of the binary: every mesh's positions, then corners, colours and slots. */
export function unpack(info: MeshList, buffer: ArrayBuffer): { sources: Source[]; end: number } {
  let at = 0;
  const take = <T>(make: (offset: number, count: number) => T, bytes: number, count: (v: number, t: number) => number) =>
    info.meshes.map(([vertices, triangles]) => {
      const length = count(vertices, triangles);
      const view = make(at, length);
      at += length * bytes;
      return view;
    });
  const positions = take((o, n) => new Float32Array(buffer, o, n), 4, (v) => v * 3);
  const corners = take((o, n) => new Uint16Array(buffer, o, n), 2, (_, t) => t * 3);
  const swatch = take((o, n) => new Uint8Array(buffer, o, n), 1, (_, t) => t);
  const slot = take((o, n) => new Uint8Array(buffer, o, n), 1, (_, t) => t);
  return { sources: positions.map((p, i) => ({ positions: p, corners: corners[i]!, swatch: swatch[i]!, slot: slot[i]! })), end: at };
}

/** One triangle of a piece where its matrix puts it, as nine numbers measured from a pin. */
export function place({ positions, corners }: Source, triangle: number, m: number[], pin: { x: number; y: number; z: number }, out: Float32Array): void {
  for (let k = 0; k < 3; k++) {
    const v = corners[triangle * 3 + k]! * 3;
    const x = positions[v]!, y = positions[v + 1]!, z = positions[v + 2]!;
    out[k * 3] = m[0]! * x + m[1]! * y + m[2]! * z + m[3]! - pin.x;
    out[k * 3 + 1] = m[4]! * x + m[5]! * y + m[6]! * z + m[7]! - pin.y;
    out[k * 3 + 2] = m[8]! * x + m[9]! * y + m[10]! * z + m[11]! - pin.z;
  }
}

/** On which day a piece is there; without one, always. */
export type Day = 23 | 0 | undefined;

/** Pieces are merged in this order: what only Day 23 has, what is always there,
 *  what only Day 0 has. So both days are one stretch of the same mesh. */
export const turnOf = (day: Day): 0 | 1 | 2 => (day === 23 ? 0 : day === 0 ? 2 : 1);

/** First corner and number of corners that a day shows, from how many triangles
 *  of each turn there are. */
export const stretches = ([first, always, last]: readonly [number, number, number]): Record<MoodName, [start: number, count: number]> => ({
  dia23: [0, (first + always) * 3],
  dia0: [first * 3, (always + last) * 3],
});

/** Growing buffers for one merged, flat-shaded mesh. */
export class Batch {
  private count = 0;
  private position = new Float32Array(9 * 4096);
  private normal = new Int8Array(12 * 4096);
  private tint = new Uint8Array(12 * 4096);
  private light: Uint8Array;

  /** @param lights four travel together, and the last one in the colour's fourth byte */
  constructor(private readonly lights: number) {
    this.light = new Uint8Array(lights > 1 ? 12 * 4096 : 0);
  }

  reserve(triangles: number): void {
    const wanted = this.count / 3 + triangles;
    let size = this.position.length / 9;
    if (wanted <= size) return;
    while (size < wanted) size *= 2;
    const grow = <T extends Float32Array | Int8Array | Uint8Array>(old: T, fresh: T) => (fresh.set(old), fresh);
    this.position = grow(this.position, new Float32Array(9 * size));
    this.normal = grow(this.normal, new Int8Array(12 * size));
    this.tint = grow(this.tint, new Uint8Array(12 * size));
    if (this.lights > 1) this.light = grow(this.light, new Uint8Array(12 * size));
  }

  /** @param noon the only light, as it is on Day 0 */
  triangle(points: Float32Array, rgb: number[], light: Uint8Array | null, first: number, noon = light): void {
    const [ax, ay, az, bx, by, bz, cx, cy, cz] = points as unknown as [number, number, number, number, number, number, number, number, number];
    const ux = bx - ax, uy = by - ay, uz = bz - az;
    const vx = cx - ax, vy = cy - ay, vz = cz - az;
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    const scale = 127 / (Math.hypot(nx, ny, nz) || 1);
    const { lights } = this;
    this.position.set(points, this.count * 3);
    for (let k = 0; k < 3; k++) {
      const o = (this.count + k) * 4;
      this.normal[o] = nx * scale;
      this.normal[o + 1] = ny * scale;
      this.normal[o + 2] = nz * scale;
      // The fourth byte of a normal is free. It is signed, so it counts from the middle.
      if (lights === 1) this.normal[o + 3] = (noon ? noon[first + k]! : 255) - 128;
      this.tint[o] = rgb[0]!;
      this.tint[o + 1] = rgb[1]!;
      this.tint[o + 2] = rgb[2]!;
      this.tint[o + 3] = light ? light[first + (k + 1) * lights - 1]! : 255;
      for (let i = 0; i < lights - 1; i++) this.light[o + i] = light![first + k * lights + i]!;
    }
    this.count += 3;
  }

  geometry(): THREE.BufferGeometry {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(this.position.slice(0, this.count * 3), 3));
    const normal = new THREE.BufferAttribute(this.normal.slice(0, this.count * 4), 4, true);
    geometry.setAttribute("normal", normal);
    if (this.lights === 1) geometry.setAttribute("noon", normal);
    geometry.setAttribute("tint", new THREE.BufferAttribute(this.tint.slice(0, this.count * 4), 4, true));
    if (this.lights > 1) geometry.setAttribute("lights", new THREE.BufferAttribute(this.light.slice(0, this.count * 4), 4, true));
    geometry.computeBoundingSphere();
    return geometry;
  }
}

/** All zero in the file: no open space ever sees that triangle. */
export function unseen(light: Uint8Array, first: number, count: number): boolean {
  for (let i = first; i < first + count; i++) if (light[i]) return false;
  return true;
}
