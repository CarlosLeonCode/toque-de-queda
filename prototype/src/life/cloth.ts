import * as THREE from "three";
import { Batch, litMaterial } from "./lit";
import type { Moment, Piece, Stuff } from "./piece";

/** What hangs and moves with the air: washing on its rope, and the wind sleeve of the
 *  airfield. One draw for a zone; the graphics card moves it. */
export interface ClothPlan {
  kind: "cloth";
  /** From one end of a rope to the other, and what hangs from it, in that order. */
  ropes?: readonly { from: readonly [number, number, number]; to: readonly [number, number, number]; hang: readonly string[]; sag?: number; /** How much air moves there: 1 in a street. */ air?: number }[];
  /** The foot of each mast. */
  sleeves?: readonly (readonly [number, number, number])[];
}

const WIND = Math.atan2(0.66, 0.75);
const SWAY = /* glsl */ `
  attribute vec4 sway;
  uniform float uTime;
`;
/** x and y: which way it swings on the floor plan. z: how far down it hangs. w: its turn. */
const MOVE = /* glsl */ `
  float gust = 0.55 + 0.45 * sin( uTime * 0.42 + sway.w * 0.3 );
  float swing = sway.z * sway.z * ( 0.10 + 0.34 * gust + ( 0.05 + 0.10 * gust ) * sin( uTime * 2.3 + sway.w * 2.0 ) ) + sway.z * 0.035 * gust * sin( uTime * 5.1 + position.y * 7.0 + sway.w * 3.0 );
  transformed.xz += sway.xy * swing;
  transformed.y += 0.35 * swing * swing;
`;

export class Cloth implements Piece {
  readonly group = new THREE.Group();
  private readonly clock = { value: 0 };
  private readonly mesh: THREE.Mesh;
  private readonly spots: { from: number; to: number; at: THREE.Vector3 }[] = [];
  private lit = false;

  constructor(
    { ropes = [], sleeves = [] }: ClothPlan,
    private readonly stuff: Stuff,
  ) {
    const batch = new Batch(4), pose = new THREE.Object3D(), { shapes } = stuff;
    const note = (from: number, x: number, y: number, z: number) => this.spots.push({ from, to: batch.size, at: new THREE.Vector3(x, y, z) });
    for (const { from, to, hang, sag = 0.18, air = 1 } of ropes) {
      const a = new THREE.Vector3(...from), b = new THREE.Vector3(...to), along = b.clone().sub(a), long = Math.hypot(along.x, along.z);
      const yaw = Math.atan2(-along.z, along.x);
      const [nx, nz] = [(-along.z / long) * air, (along.x / long) * air];
      const at = (t: number) => a.clone().addScaledVector(along, t).setY(a.y + along.y * t - sag * 4 * t * (1 - t));
      // The rope, in short straight pieces.
      const cord = new THREE.BoxGeometry(1, 0.012, 0.012), count = Math.max(4, Math.round(long / 0.9));
      cord.setAttribute("tint", new THREE.BufferAttribute(new Uint8Array(cord.getAttribute("position").count * 4).fill(255), 4, true));
      for (let i = 0; i < count; i++) {
        const u = at(i / count), v = at((i + 1) / count), start = batch.size;
        pose.position.copy(u).add(v).multiplyScalar(0.5);
        pose.rotation.set(0, yaw, Math.asin((v.y - u.y) / u.distanceTo(v)), "YXZ");
        pose.scale.set(u.distanceTo(v), 1, 1);
        pose.updateMatrix();
        batch.add(cord, pose.matrix, new THREE.Color("#3a352f"), () => [0, 0, 0, 0]);
        note(start, u.x, u.y, u.z);
      }
      cord.dispose();
      const widths = hang.map((name) => {
        const shape = shapes.get(name)!;
        if (!shape.boundingBox) shape.computeBoundingBox();
        return shape.boundingBox!.max.x - shape.boundingBox!.min.x;
      });
      const gap = (long - widths.reduce((sum, wide) => sum + wide, 0)) / (hang.length + 1);
      let far = gap;
      hang.forEach((name, i) => {
        const start = batch.size, middle = at((far + widths[i]! / 2) / long);
        far += widths[i]! + gap;
        pose.position.copy(middle);
        pose.rotation.set(0, yaw, 0);
        pose.scale.setScalar(1);
        pose.updateMatrix();
        batch.add(shapes.get(name)!, pose.matrix, undefined, ({ y }) => [nx, nz, -y, i * 1.3 + middle.x]);
        note(start, middle.x, middle.y - 0.4, middle.z);
      });
    }
    for (const [x, y, z] of sleeves) {
      const start = batch.size;
      pose.position.set(x, y, z);
      pose.rotation.set(0, 0, 0);
      pose.scale.setScalar(1);
      pose.updateMatrix();
      batch.add(shapes.get("mastil")!, pose.matrix, undefined, () => [0, 0, 0, 0]);
      pose.position.set(x, y + 5.03, z);
      // Towards where the wind goes, and a little down.
      pose.rotation.set(0, WIND, -0.32, "YXZ");
      pose.updateMatrix();
      batch.add(shapes.get("manga")!, pose.matrix, undefined, ({ x: out }) => [Math.sin(WIND), Math.cos(WIND), out * 0.55, out * 0.9]);
      note(start, x, y + 3, z);
    }
    this.mesh = new THREE.Mesh(batch.finish("sway"), litMaterial(stuff.materials, "cloth", SWAY, MOVE, { uTime: this.clock }));
    this.mesh.receiveShadow = true;
    this.mesh.name = "cloth";
    this.group.add(this.mesh);
    this.group.name = "cloth";
  }

  update({ time }: Moment): void {
    this.clock.value = time;
    if (this.lit) return;
    this.lit = true;
    const own = this.mesh.geometry.getAttribute("own") as THREE.BufferAttribute, share = new THREE.Color();
    for (const { from, to, at } of this.spots) {
      const { r, g, b } = this.stuff.shade(at.x, at.y, at.z, share);
      for (let i = from; i < to; i++) own.setXYZW(i, r, g, b, 0);
    }
    own.needsUpdate = true;
  }

  begin(): void {
    this.lit = false; // another day, another light
  }

  leave(): void {
    this.group.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
  }
}
