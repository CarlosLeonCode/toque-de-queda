import * as THREE from "three";
import type { Gate } from "../hinge";
import { Glows } from "./glows";
import { Batch, litMaterial, Swarm } from "./lit";
import type { Moment, Piece, Stuff } from "./piece";

/** Small things that stand somewhere, some of them only before or after an errand.
 *  All of a zone go in one draw, and their flames in another two. */
export interface Thing {
  shape: string;
  at: readonly [x: number, y: number, z: number];
  /** As everywhere: 0 looks towards -z, where the front of a shape is +z. */
  yaw?: number;
  /** Turned over sideways, in radians. */
  roll?: number;
  size?: number;
  dye?: string;
  after?: string;
  until?: string;
  /** The same, but only seen when he comes back: that had happened before he came. */
  back?: string;
  left?: string;
  /** Nobody walks through it: metres around its middle. */
  solid?: number;
  /** Flames on it: metres from its place. */
  lit?: readonly (readonly [x: number, y: number, z: number])[];
}
export interface ThingsPlan {
  kind: "things";
  things: readonly Thing[];
  /** [P] What he says on seeing that something is not as he left it. */
  notice?: { back: string; near: readonly [x: number, z: number]; words: string };
}

const FLAME = new THREE.Color("#ff9a3c"), POSE = new THREE.Object3D(), SHARE = new THREE.Color();
/** Metres from the camera within which their light follows the lamps, and how often. */
const NEAR = 28, LOOKS = 0.3;

export class Things implements Piece {
  readonly group = new THREE.Group();
  private readonly mesh: THREE.Mesh;
  private shown = "";
  /** Where the vertices of each one start and end. */
  private parts: { from: number; to: number; at: Thing["at"] }[] = [];
  private flames: { swarm: Swarm; glows: Glows; at: [number, number, number][] } | null = null;
  private due = 0;
  /** What had happened when he came. */
  private readonly old: ReadonlySet<string | undefined>;
  private readonly gates: Gate[];
  private noticed = false;

  constructor(
    private readonly plan: ThingsPlan,
    private readonly stuff: Stuff,
  ) {
    this.old = new Set([...plan.things.flatMap(({ back, left }) => [back, left]), plan.notice?.back].filter((flag) => flag && stuff.has(flag)));
    this.gates = plan.things.flatMap(({ at: [x, , z], solid }) => (solid ? [{ distance: (u: number, v: number) => Math.hypot(u - x, v - z) - solid }] : []));
    for (const { gates } of stuff.level.grids) gates.push(...this.gates);
    this.mesh = new THREE.Mesh(new THREE.BufferGeometry(), litMaterial(stuff.materials, "things"));
    this.mesh.receiveShadow = true;
    this.group.add(this.mesh);
    this.group.name = "things";
    this.build();
  }

  /** Those that are there now. */
  private build(): void {
    const { stuff, plan } = this;
    const there = plan.things.filter(({ after, until, back, left }) => (!after || stuff.has(after)) && !(until && stuff.has(until)) && (!back || this.old.has(back)) && !(left && this.old.has(left)));
    const shown = there.map((thing) => plan.things.indexOf(thing)).join();
    if (shown === this.shown) return;
    this.shown = shown;
    const batch = new Batch(), at: [number, number, number][] = [];
    this.parts = there.map(({ shape, at: place, yaw = 0, roll = 0, size = 1, dye, lit = [] }) => {
      POSE.position.set(...place);
      POSE.rotation.set(0, yaw + Math.PI, roll, "YXZ");
      POSE.scale.setScalar(size);
      POSE.updateMatrix();
      const from = batch.size;
      batch.add(stuff.shapes.get(shape)!, POSE.matrix, dye ? new THREE.Color(dye) : undefined);
      for (const flame of lit) at.push(new THREE.Vector3(...flame).applyMatrix4(POSE.matrix).toArray());
      return { from, to: batch.size, at: place };
    });
    this.mesh.geometry.dispose();
    this.mesh.geometry = batch.finish();
    this.mesh.visible = !!batch.size;
    this.flames?.swarm.leave();
    this.flames?.glows.leave();
    this.flames = at.length ? { swarm: new Swarm(stuff.shapes.get("llama")!, stuff.materials, at.length), glows: new Glows(at.length), at } : null;
    if (this.flames) {
      const { swarm, glows } = this.flames;
      at.forEach(([x, y, z], i) => {
        swarm.light(i, SHARE.setScalar(1), 2.4);
        glows.place(i, x, y + 0.03, z, 0.9);
      });
      this.group.add(swarm.mesh, glows.points);
    }
    this.due = 0;
  }

  update({ dt, time, eye, him }: Moment): void {
    const { notice } = this.plan;
    if (notice && !this.noticed && this.old.has(notice.back) && Math.hypot(him.x - notice.near[0], him.z - notice.near[1]) < 2.2) {
      this.noticed = true;
      this.stuff.say(notice.words);
    }
    if ((this.due -= dt) < 0) {
      this.due = LOOKS;
      this.build();
      const own = this.mesh.geometry.getAttribute("own") as THREE.BufferAttribute;
      for (const { from, to, at: [x, y, z] } of this.parts) {
        if (Math.hypot(x - eye.x, z - eye.z) > NEAR && this.lighted) continue;
        const { r, g, b } = this.stuff.shade(x, y + 0.25, z, SHARE);
        for (let i = from; i < to; i++) own.setXYZW(i, r, g, b, 0);
        own.needsUpdate = true;
      }
      this.lighted = true;
    }
    if (!this.flames) return;
    const { swarm, glows, at } = this.flames;
    at.forEach(([x, y, z], i) => {
      // It leans and stretches in the draught, slowly.
      const lean = Math.sin(time * 2.1 + i * 1.7) * 0.14 + Math.sin(time * 3.7 + i) * 0.07, tall = 1 + 0.16 * Math.sin(time * 4.3 + i * 2.3);
      POSE.position.set(x, y, z);
      POSE.rotation.set(lean * 0.6, 0, lean);
      POSE.scale.set(1, tall, 1);
      POSE.updateMatrix();
      swarm.set(i, POSE.matrix);
      glows.shine(i, FLAME, 0.26 + 0.05 * Math.sin(time * 2.7 + i * 1.9));
    });
    swarm.send();
  }
  private lighted = false;

  leave(): void {
    this.group.removeFromParent();
    for (const { gates } of this.stuff.level.grids) for (const gate of this.gates) if (gates.includes(gate)) gates.splice(gates.indexOf(gate), 1);
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.flames?.swarm.leave();
    this.flames?.glows.leave();
  }
}
