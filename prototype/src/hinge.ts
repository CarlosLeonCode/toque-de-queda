import * as THREE from "three";
import type { Cubes } from "./obstacles";

/** A leaf as the walk grid sees it: a line on the floor. */
export interface Gate {
  /** Metres from a point to the leaf. */
  distance(x: number, z: number): number;
  /** Somebody who will be elsewhere in a moment, and no leaf at all. */
  alive?: boolean;
  /** Height of its lower edge, when one gets under it. */
  bottom?(): number;
}

/** Metres from a point to a stretch that begins at `a` and goes on by `e`. */
function gap(x: number, z: number, ax: number, az: number, ex: number, ez: number): number {
  const px = x - ax, pz = z - az;
  const t = THREE.MathUtils.clamp((px * ex + pz * ez) / (ex * ex + ez * ez), 0, 1);
  return Math.hypot(px - ex * t, pz - ez * t);
}

/** A line that nobody crosses, from end to end. */
export const line = ([x0, z0, x1, z1]: [number, number, number, number]): Gate => ({ distance: (x, z) => gap(x, z, x0, z0, x1 - x0, z1 - z0) });

/** How a part moves: about a pin or along a rail, and how far when it opens. */
export type Move = [way: "turn-y" | "turn-z" | "slide-x" | "slide-y", by: number];

const HALF_LEAF = 0.03;
/** The cubes that stand for a leaf reach this far out of it, in metres. */
const SKIN = 0.08;
/** Seconds from shut to open: a door has its weight, a lid is a flick. */
const TIME = { door: 1.05, slide: 1.3, lid: 0.55 };

/** Something of the level that moves: a door, a lid, a lift. */
export class Part {
  /** What is opaque in it and what is glass, which is drawn later. */
  readonly group = new THREE.Object3D();
  readonly pane = new THREE.Object3D();
  /** Where on its way somebody left it before the game began, until it is used. */
  left: number | null = null;
  /** Whether anybody did. */
  ajar = false;
  private opens = false;
  /** On its way back from somebody it could not push aside. It turns only once:
   *  he is as close to it while it goes away. */
  yielding = false;
  /** Whether people walk around it. */
  hung = false;
  /** Whether it is half of a leaf that folds. */
  folds = false;
  /** Whether a camera stops at it. */
  solid = false;
  /** The grids in whose way it stands, when it is not up to the grids. */
  reach: readonly unknown[] | null = null;
  /** Told where it is, by whoever draws it in some other way. */
  onPlace: ((matrix: THREE.Matrix4) => void) | null = null;
  private share = 0;
  private time = TIME.lid;
  /** Around the part and in its middle, measured from the pin. */
  private readonly box = new THREE.Box3();
  private readonly middle = new THREE.Vector3();
  /** Its middle where it stands now. */
  private readonly at = new THREE.Vector3();
  /** Back from the level's axes to its own. */
  private readonly back = new THREE.Matrix4();
  private readonly points: Float32Array[] = [];
  private readonly corner = new THREE.Vector3();
  /** Both ends of the leaf, from the pin, and where they are now. */
  private readonly from = new THREE.Vector3();
  private readonly to = new THREE.Vector3();
  private readonly a = new THREE.Vector3();
  private readonly b = new THREE.Vector3();
  /** Leaves that hang on this one. */
  private readonly next: Part[] = [];

  /** @param on the leaf that carries it, when it does not hang on the wall */
  constructor(
    readonly pin: THREE.Vector3,
    private readonly move: Move,
    readonly zone: string,
    readonly on: Part | null = null,
  ) {
    if (on) {
      on.next.push(this);
      on.folds = this.folds = true;
      on.group.add(this.group);
      on.pane.add(this.pane);
    }
    this.set(0);
  }

  add(mesh: THREE.Mesh, glass: boolean): void {
    this.points.push(mesh.geometry.getAttribute("position").array as Float32Array);
    (glass ? this.pane : this.group).add(mesh);
    this.measure(mesh.geometry);
  }

  /** Some of its shape, from the pin. */
  measure(geometry: THREE.BufferGeometry): void {
    geometry.computeBoundingBox();
    this.box.union(geometry.boundingBox!);
    const { min, max } = this.box;
    this.box.getCenter(this.middle);
    const far = (low: number, high: number) => (Math.abs(low) > Math.abs(high) ? low : high);
    const x = far(min.x, max.x), z = far(min.z, max.z);
    if (this.slides) {
      this.from.set(min.x, 0, 0);
      this.to.set(max.x, 0, 0);
    } else if (Math.abs(x) > Math.abs(z)) this.to.set(x, 0, 0);
    else this.to.set(0, 0, z);
    this.place();
  }

  /** Makes it a door: people walk around it, wherever it stands. */
  hang(): Gate {
    this.hung = this.solid = true;
    this.time = this.slides ? TIME.slide : TIME.door;
    const { a, b } = this;
    const gate: Gate = { distance: (x, z) => gap(x, z, a.x, a.z, b.x - a.x, b.z - a.z) - HALF_LEAF };
    if (this.move[0] === "slide-y") gate.bottom = () => this.bottom;
    return gate;
  }

  /** Marks it for the camera. Doors stop it; lids and small leaves do not. */
  block(cubes: Cubes): void {
    const { corner } = this;
    const triangle = new Float32Array(9);
    for (const points of this.points) {
      for (let i = 0; i < points.length; i += 9) {
        for (let k = 0; k < 9; k += 3) corner.fromArray(points, i + k).applyMatrix4(this.group.matrixWorld).toArray(triangle, k);
        cubes.add(triangle, !this.solid);
      }
    }
  }

  /** Where it is, or where it is going. */
  get open(): boolean {
    return this.opens;
  }

  set open(open: boolean) {
    this.opens = open;
    this.left = null;
  }

  /** Leaves it ajar: it stands there until somebody uses it. */
  leave(share: number): void {
    this.opens = share > 0.9;
    this.left = share;
    this.ajar = true;
    this.set(share);
  }

  private get goal(): number {
    return this.left ?? (this.opens ? 1 : 0);
  }

  /** Whether it moved. */
  update(dt: number): boolean {
    const { goal } = this;
    if (this.share === goal) return false;
    this.set(THREE.MathUtils.clamp(this.share + (Math.sign(goal - this.share) * dt) / this.time, 0, 1));
    return true;
  }

  /** Opens or shuts it at once. */
  jump(open: boolean): void {
    this.open = open;
    this.set(open ? 1 : 0);
  }

  /** Puts it anywhere on its way, for whoever moves it by himself. */
  set(share: number): void {
    this.share = share;
    const [way, by] = this.move;
    const { group, pane, pin, on } = this;
    const at = by * (this.time === TIME.lid ? THREE.MathUtils.smootherstep(share, 0, 1) : THREE.MathUtils.smoothstep(share, 0, 1));
    group.position.copy(pin);
    if (on) group.position.sub(on.pin);
    if (way === "slide-x") group.position.x += at;
    else if (way === "slide-y") group.position.y += by * share;
    else group.rotation[way === "turn-y" ? "y" : "z"] = at;
    pane.position.copy(group.position);
    pane.rotation.copy(group.rotation);
    this.place();
  }

  /** Notes where all of it is, and what hangs on it. */
  private place(): void {
    const { group, a, b, from, to, at, middle, back } = this;
    group.updateWorldMatrix(true, true);
    const { matrixWorld } = group;
    a.copy(from).applyMatrix4(matrixWorld);
    b.copy(to).applyMatrix4(matrixWorld);
    at.copy(middle).applyMatrix4(matrixWorld);
    back.copy(matrixWorld).invert();
    this.onPlace?.(matrixWorld);
    for (const leaf of this.next) leaf.place();
  }

  /** Its middle as it stands now. */
  get center(): Readonly<THREE.Vector3> {
    return this.at;
  }

  /** Whether a point is in it, or in the cubes that stand for it. */
  holds(x: number, y: number, z: number): boolean {
    return this.box.distanceToPoint(this.corner.set(x, y, z).applyMatrix4(this.back)) < SKIN;
  }

  /** Whether a ball reaches into it. */
  touches(x: number, y: number, z: number, radius: number): boolean {
    return this.solid && this.box.distanceToPoint(this.corner.set(x, y, z).applyMatrix4(this.back)) < radius;
  }

  /** Height of its lower edge. */
  get bottom(): number {
    return this.at.y + this.box.min.y - this.middle.y;
  }

  /** Half its height. */
  get tall(): number {
    return (this.box.max.y - this.box.min.y) / 2;
  }

  /** From 0, shut, to 1. */
  get opened(): number {
    return this.share;
  }

  get resting(): boolean {
    return this.share === this.goal;
  }

  private get slides(): boolean {
    return this.move[0].startsWith("slide");
  }
}
