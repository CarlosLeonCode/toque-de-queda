import * as THREE from "three";
import { Capsule } from "three/examples/jsm/math/Capsule.js";
import { Octree } from "three/examples/jsm/math/Octree.js";

/** Walking, jumping and doors for the test map. It works on the models as they
 *  come, without baking them first; the game itself uses its own walk grids. */

const RADIUS = 0.24;
/** What one steps onto without jumping. The body floats this high above the
 *  floor, so that steps and kerbs never stop it. */
const STEP = 0.34;
const HEIGHT = { stand: 1.75, crouch: 1.05 };
const SPEED = { walk: 2.4, run: 5.2, crouch: 1.2 };
const JUMP = 4.6; // metres per second: about 0.75 m high
const GRAVITY = 14;
const SLICE = 1 / 120;

const CELL = 0.5;
const cell = (x: number, z: number) => Math.floor(x / CELL) * 65536 + Math.floor(z / CELL);
const sieve = new Octree(); // only for its test of a capsule against a triangle
const triangle = new THREE.Triangle();
const spot = new THREE.Vector3();
const push = new THREE.Vector3();

/** Triangles sorted into columns, half a metre wide, by where they stand. */
class Solid {
  /** Nine numbers for the corners and two for the lowest and highest point. */
  private readonly data: number[] = [];
  private readonly columns = new Map<number, number[]>();

  /** Adds everything under `root`, except what `skip` refuses. */
  add(root: THREE.Object3D, skip?: (node: THREE.Object3D) => boolean): void {
    root.updateWorldMatrix(true, true);
    const visit = (node: THREE.Object3D): void => {
      if (skip?.(node)) return;
      if (node instanceof THREE.Mesh && !(node instanceof THREE.SkinnedMesh)) this.mesh(node);
      node.children.forEach(visit);
    };
    visit(root);
  }

  private mesh(node: THREE.Mesh): void {
    const points = node.geometry.getAttribute("position") as THREE.BufferAttribute;
    const index = node.geometry.getIndex();
    const world = new Float32Array(points.count * 3);
    for (let i = 0; i < points.count; i++) spot.fromBufferAttribute(points, i).applyMatrix4(node.matrixWorld).toArray(world, i * 3);
    const total = index ? index.count : points.count;
    for (let i = 0; i < total; i += 3) {
      const [a, b, c] = [0, 1, 2].map((k) => (index ? index.getX(i + k) : i + k) * 3) as [number, number, number];
      const at = this.data.length;
      for (const k of [a, b, c]) this.data.push(world[k]!, world[k + 1]!, world[k + 2]!);
      this.data.push(Math.min(world[a + 1]!, world[b + 1]!, world[c + 1]!), Math.max(world[a + 1]!, world[b + 1]!, world[c + 1]!));
      const west = Math.floor(Math.min(world[a]!, world[b]!, world[c]!) / CELL), east = Math.floor(Math.max(world[a]!, world[b]!, world[c]!) / CELL);
      const north = Math.floor(Math.min(world[a + 2]!, world[b + 2]!, world[c + 2]!) / CELL), south = Math.floor(Math.max(world[a + 2]!, world[b + 2]!, world[c + 2]!) / CELL);
      for (let x = west; x <= east; x++) {
        for (let z = north; z <= south; z++) {
          const key = x * 65536 + z;
          const column = this.columns.get(key);
          if (column) column.push(at);
          else this.columns.set(key, [at]);
        }
      }
    }
  }

  private take(at: number): void {
    const { data } = this;
    triangle.a.set(data[at]!, data[at + 1]!, data[at + 2]!);
    triangle.b.set(data[at + 3]!, data[at + 4]!, data[at + 5]!);
    triangle.c.set(data[at + 6]!, data[at + 7]!, data[at + 8]!);
  }

  /** The highest floor under the start of a ray that points down. */
  floor(ray: THREE.Ray): number {
    let best = -Infinity;
    for (const at of this.columns.get(cell(ray.origin.x, ray.origin.z)) ?? []) {
      if (this.data[at + 9]! > ray.origin.y || this.data[at + 10]! <= best) continue;
      this.take(at);
      if (ray.intersectTriangle(triangle.a, triangle.b, triangle.c, true, spot)) best = Math.max(best, spot.y);
    }
    return best;
  }

  /** Whether something hangs over a point, up to `reach` metres above it. */
  covered(ray: THREE.Ray, reach: number): boolean {
    const { y } = ray.origin;
    for (const at of this.columns.get(cell(ray.origin.x, ray.origin.z)) ?? []) {
      if (this.data[at + 10]! < y || this.data[at + 9]! > y + reach) continue;
      this.take(at);
      if (ray.intersectTriangle(triangle.a, triangle.b, triangle.c, false, spot) && spot.y < y + reach) return true;
    }
    return false;
  }

  /** Moves the capsule out of what it is in and adds how far to `moved`. */
  free(capsule: Capsule, moved: THREE.Vector3): void {
    const { x, z } = capsule.start;
    const low = capsule.start.y - RADIUS, high = capsule.end.y + RADIUS;
    const seen = new Set<number>();
    for (let cx = Math.floor((x - RADIUS) / CELL); cx <= Math.floor((x + RADIUS) / CELL); cx++) {
      for (let cz = Math.floor((z - RADIUS) / CELL); cz <= Math.floor((z + RADIUS) / CELL); cz++) {
        for (const at of this.columns.get(cx * 65536 + cz) ?? []) {
          if (this.data[at + 9]! > high || this.data[at + 10]! < low || seen.has(at)) continue;
          seen.add(at);
          this.take(at);
          const hit = sieve.triangleCapsuleIntersect(capsule, triangle) as { normal: THREE.Vector3; depth: number } | false;
          if (!hit || !(hit.depth > 1e-6)) continue;
          push.copy(hit.normal).multiplyScalar(hit.depth);
          capsule.translate(push);
          moved.add(push);
        }
      }
    }
  }
}

/** Degrees about its upright edge, degrees about its top edge, or metres aside or up. */
export type Swing = { turn: number } | { tip: number } | { slide: number } | { lift: number };

/** A leaf with its hinge at its origin. It is solid only while it is shut. */
export class Door {
  open = false;
  readonly middle = new THREE.Vector3();
  private share = 0;
  private readonly angle: number;
  private readonly at: THREE.Vector3;
  readonly shut = new Solid();

  constructor(
    readonly node: THREE.Object3D,
    private readonly swing: Swing,
  ) {
    this.shut.add(node);
    new THREE.Box3().setFromObject(node).getCenter(this.middle);
    this.angle = "tip" in swing ? node.rotation.x : node.rotation.y;
    this.at = node.position.clone();
  }

  update(dt: number): void {
    const goal = this.open ? 1 : 0;
    if (this.share === goal) return;
    this.share = THREE.MathUtils.clamp(this.share + Math.sign(goal - this.share) * (dt / 0.8), 0, 1);
    const eased = THREE.MathUtils.smootherstep(this.share, 0, 1);
    if ("turn" in this.swing) this.node.rotation.y = this.angle + THREE.MathUtils.degToRad(this.swing.turn) * eased;
    else if ("tip" in this.swing) this.node.rotation.x = this.angle + THREE.MathUtils.degToRad(this.swing.tip) * eased;
    else if ("lift" in this.swing) this.node.position.y = this.at.y + this.swing.lift * eased;
    else this.node.position.x = this.at.x + this.swing.slide * eased;
  }
}

export class Body {
  readonly position = new THREE.Vector3();
  readonly velocity = new THREE.Vector3();
  readonly doors: Door[] = [];
  grounded = true;
  /** How fast it last hit the floor, until someone reads it and sets it to 0. */
  landed = 0;
  crouched = false;
  wantsCrouch = false;
  /** Height of the eyes above the floor; it eases steps, crouching and landing. */
  eye = HEIGHT.stand - 0.12;
  private lift = 0;
  private dip = 0;
  private readonly world = new Solid();
  private readonly capsule = new Capsule(new THREE.Vector3(), new THREE.Vector3(), RADIUS);
  private readonly moved = new THREE.Vector3();
  private readonly ray = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, -1, 0));
  private readonly upward = new THREE.Ray(new THREE.Vector3(), new THREE.Vector3(0, 1, 0));

  add(object: THREE.Object3D, skip?: (node: THREE.Object3D) => boolean): void {
    this.world.add(object, skip);
  }

  place(x: number, y: number, z: number): void {
    this.position.set(x, y, z);
    this.velocity.set(0, 0, 0);
    this.lift = 0;
  }

  /** Where the eyes are. */
  look(target: THREE.Vector3): THREE.Vector3 {
    return target.copy(this.position).setY(this.position.y + this.eye + this.lift - this.dip);
  }

  jump(): boolean {
    if (!this.grounded || this.crouched) return false;
    this.velocity.y = JUMP;
    this.grounded = false;
    return true;
  }

  /** From 0, open sky, to 1, a ceiling all around. */
  shelter(): number {
    const { x, y, z } = this.position;
    let roofs = 0;
    for (const [dx, dz] of [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]] as const) {
      this.upward.origin.set(x + dx, y + 1.2, z + dz);
      if (this.world.covered(this.upward, 5)) roofs++;
    }
    return roofs / 5;
  }

  /** Opens or shuts a door; it stays open while someone stands in its way. */
  use(door: Door): void {
    if (door.open) {
      this.shape(this.crouched);
      door.shut.free(this.capsule, this.moved.set(0, 0, 0));
      if (this.moved.lengthSq() > 0) return;
    }
    door.open = !door.open;
  }

  /** `wish` is where to go, a unit vector on the floor or zero. */
  update(dt: number, wish: THREE.Vector3, run: boolean): void {
    for (const door of this.doors) door.update(dt);
    if (this.wantsCrouch) this.crouched = true;
    else if (this.crouched && !this.touches(false)) this.crouched = false;
    const pace = this.crouched ? SPEED.crouch : run ? SPEED.run : SPEED.walk;
    const grip = 1 - Math.exp(-dt * (this.grounded ? 12 : 3));
    this.velocity.x += (wish.x * pace - this.velocity.x) * grip;
    this.velocity.z += (wish.z * pace - this.velocity.z) * grip;
    const slices = Math.max(1, Math.ceil(dt / SLICE));
    for (let i = 0; i < slices; i++) this.slice(dt / slices);
    this.lift *= Math.exp(-dt * 16);
    this.dip *= Math.exp(-dt * 9);
    const eye = HEIGHT[this.crouched ? "crouch" : "stand"] - 0.12;
    this.eye += (eye - this.eye) * (1 - Math.exp(-dt * 11));
  }

  private slice(dt: number): void {
    const { position, velocity } = this;
    if (!this.grounded) velocity.y -= GRAVITY * dt;
    position.addScaledVector(velocity, dt);
    if (this.touches(this.crouched)) {
      position.add(this.moved);
      const away = this.moved.normalize();
      const into = velocity.dot(away);
      if (into < 0) velocity.addScaledVector(away, -into);
      if (this.grounded) velocity.y = 0;
    }
    if (velocity.y > 0) return;
    const floor = this.floor();
    if (floor >= position.y - (this.grounded ? STEP : 0)) {
      if (!this.grounded) {
        this.landed = Math.max(this.landed, -velocity.y);
        this.dip = Math.min(0.16, -velocity.y * 0.03);
      }
      else this.lift += position.y - floor;
      position.y = floor;
      velocity.y = 0;
      this.grounded = true;
    } else this.grounded = false;
  }

  /** The highest floor under the feet, up to one step above them. */
  private floor(): number {
    const { position, ray } = this;
    let best = 0;
    for (const [dx, dz] of [[0, 0], [0.13, 0], [-0.13, 0], [0, 0.13], [0, -0.13]] as const) {
      ray.origin.set(position.x + dx, position.y + STEP + 0.02, position.z + dz);
      best = Math.max(best, this.world.floor(ray));
    }
    return best;
  }

  private shape(crouched: boolean): void {
    const { x, y, z } = this.position;
    this.capsule.start.set(x, y + STEP + RADIUS, z);
    this.capsule.end.set(x, y + Math.max(HEIGHT[crouched ? "crouch" : "stand"] - RADIUS, STEP + RADIUS + 0.01), z);
  }

  /** Whether the body is in something; `moved` then says the way out. */
  private touches(crouched: boolean): boolean {
    const { moved, capsule, position } = this;
    this.shape(crouched);
    moved.set(0, 0, 0);
    this.world.free(capsule, moved);
    for (const { open, middle, shut } of this.doors) if (!open && Math.hypot(middle.x - position.x, middle.z - position.z) < 2.5) shut.free(capsule, moved);
    return moved.lengthSq() > 1e-10;
  }
}
