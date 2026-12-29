import * as THREE from "three";
import type { Controls } from "./controls";
import type { Body, Ground } from "./ground";
import { Noises, type Pace } from "./noises";

const SPEED = { walk: 2.0, run: 4.6, crouch: 1.1 };
/** What is left of it with one scratch, and with two. */
const HURT = { run: 4.0, limp: 1.6 };
/** Going up or down, a step takes longer. */
const ON_STAIRS = 0.78;
/** The steepest floor that is no kerb: stairs are an even slope for him. */
const SLOPE = 0.72;
const EYE = { stand: 1.65, crouch: 1.02, fallen: 0.3 };
const STEP = 0.06; // longest move between two collision checks, in metres
/** Metres per second at which he gives way: quicker than any door. */
const YIELD = 3;
const LOOK = 0.0021;
/** Metres per second upwards, which lifts him 0.75 m, and what brings him down. */
export const JUMP = 4.6;
const GRAVITY = 14;
/** With less room than this over his head he does not try. */
const HOP = 0.2;
/** Lower than this, he steps down instead of falling. */
const DOWN = 0.12;
/** By how much less than his radius he may stand from a wall, in metres. */
const TIGHT = 0.03;
/** Seconds without a step, though the keys ask for one, until he looks whether any way is open.
 *  In metres: how far he has to get for it to count, and how far apart the places are that
 *  he remembers. */
const WEDGED = 0.5, STIR = 0.12, APART = 0.25;
/** How quickly his knees take a landing and stretch again, per second. */
const KNEES = 12.5;
/** Landings faster than this bend him no further. */
const HARD = 6;
/** Metres from one foot to the next. */
const STRIDE: Record<Pace, number> = { walk: 0.74, run: 1.38, crouch: 0.55 };

/** Where the body is and what it is doing; the camera is derived from it. */
export class Player {
  readonly position = new THREE.Vector3();
  readonly velocity = new THREE.Vector3();
  /** Where the keys ask to go, as a unit vector, or zero. */
  readonly intent = new THREE.Vector3();
  yaw = 0;
  pitch = 0;
  running = false;
  /** Too short of breath to run, or both arms round something. */
  winded = false;
  laden = false;
  body: Body = "stand";
  /** Eye height above the floor, eased between standing and crouching. */
  eye = EYE.stand;
  /** Metres walked, which drives the head movement. */
  travelled = 0;
  /** False while he is in the air. */
  grounded = true;
  /** Somebody has hold of him: he looks around, and that is all. */
  held = false;
  /** He is on one knee meanwhile. */
  kneels = false;
  /** He goes by on something too quickly for anybody to get hold of him. */
  swift = false;
  /** He lies on the floor. */
  fallen = false;
  /** Scratches: with one he runs a little less, with two he limps. */
  hurt = 0;
  /** Share of his pace that is left while his arms are busy. */
  drag = 1;
  /** From 0 to 1, how much he pants, and where he is in it. */
  tired = 0;
  beat = 0;
  /** How far a landing bends him, in metres. */
  dip = 0;
  /** From 0, open sky, to 1, a roof all around. */
  shelter = 0;
  readonly noises = new Noises();
  private bending = 0;
  /** Whether he is off the floor: in the air, or on something low. */
  private up = false;
  private stride = 0;
  private wantsCrouch = false;
  /** Height of the floor he was last on, and how far he is from it because of a kerb. */
  private floor = 0;
  private kerb = 0;
  /** The last places where he had room on the floor itself. */
  private trail: { x: number; z: number; walk: Ground }[] = [];
  /** Where he is held up, though he wants to go, and for how long. */
  private readonly snag = new THREE.Vector3();
  private wedged = 0;

  /** The storey or flight he is on. */
  walk!: Ground;

  constructor(private readonly controls: Pick<Controls, "held">) {}

  toggleCrouch(): void {
    this.wantsCrouch = !this.wantsCrouch;
  }

  /** Stands up, as soon as there is room. */
  rise(): void {
    this.wantsCrouch = false;
  }

  /** Somebody or something moves him, as far as walls let it. */
  push(dx: number, dz: number): void {
    this.move(dx, dz, 0);
  }

  /** Whether he does. He needs both feet, straight knees and room overhead. */
  jump(): boolean {
    const { position, velocity, walk } = this;
    if (!this.grounded || this.held || this.wantsCrouch || this.body === "crouch") return false;
    if (walk.ceiling(position.x, position.z) - position.y < HOP) return false;
    velocity.y = JUMP;
    this.grounded = false;
    this.up = true;
    this.noises.jump();
    return true;
  }

  look(dx: number, dy: number): void {
    this.yaw -= dx * LOOK;
    this.pitch = THREE.MathUtils.clamp(this.pitch - dy * LOOK, -1.35, 1.35);
  }

  /** @param y where he falls from, when it is not the floor */
  teleport(x: number, z: number, yaw: number, y?: number): void {
    this.floor = this.walk.floor(x, z);
    this.kerb = this.dip = this.bending = 0;
    this.up = y !== undefined;
    this.grounded = !this.up;
    this.trail = [];
    this.wedged = 0;
    this.position.set(x, y ?? this.floor, z);
    this.velocity.set(0, 0, 0);
    this.yaw = yaw;
    this.pitch = 0;
  }

  /** Turns towards a point, a share of the way each time. */
  watch(point: THREE.Vector3, share: number): void {
    const dx = point.x - this.position.x, dy = point.y - this.position.y - this.eye, dz = point.z - this.position.z;
    const gap = Math.atan2(-dx, -dz) - this.yaw;
    this.yaw += Math.atan2(Math.sin(gap), Math.cos(gap)) * share;
    this.pitch += (Math.atan2(dy, Math.hypot(dx, dz)) - this.pitch) * share;
  }

  get speed(): number {
    return Math.hypot(this.velocity.x, this.velocity.z);
  }

  /** Metres from his middle to what stops him, just as he stands or flies. */
  get room(): number {
    return this.clearance(this.position.x, this.position.z);
  }

  update(dt: number): void {
    const { controls, position, velocity, walk } = this;
    if (this.held) this.wantsCrouch = this.kneels;
    const free = this.held ? 0 : 1;
    const ahead = free * (controls.held("KeyW", "ArrowUp") - controls.held("KeyS", "ArrowDown"));
    const aside = free * (controls.held("KeyD", "ArrowRight") - controls.held("KeyA", "ArrowLeft"));

    if (this.wantsCrouch && this.grounded) this.body = "crouch";
    // Whatever he jumped onto has it, or he would not have got there.
    else if (!this.wantsCrouch && (this.up || this.headroom())) this.body = "stand";
    this.running = controls.held("ShiftLeft", "ShiftRight") === 1 && this.body === "stand" && ahead > 0 && this.hurt < 2 && !this.winded && !this.laden;

    const walks = this.hurt > 1 ? HURT.limp : SPEED.walk;
    const pace = (this.body === "crouch" ? SPEED.crouch : this.running ? (this.hurt ? HURT.run : SPEED.run) : walks * (ahead < 0 ? 0.75 : 1)) * (walk.stairs ? ON_STAIRS : 1) * this.drag;
    const length = Math.hypot(ahead, aside) || 1;
    const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw);
    this.intent.set((aside * cos - ahead * sin) / length, 0, (-aside * sin - ahead * cos) / length);
    const wantX = this.intent.x * pace;
    const wantZ = this.intent.z * pace;
    const grip = 1 - Math.exp(-dt * (!this.grounded ? 3 : ahead || aside ? 9 : 13));
    velocity.x += (wantX - velocity.x) * grip;
    velocity.z += (wantZ - velocity.z) * grip;

    const fromX = position.x, fromZ = position.z;
    const steps = Math.max(1, Math.ceil((this.speed * dt) / STEP));
    for (let i = 0; i < steps; i++) this.move((velocity.x * dt) / steps, (velocity.z * dt) / steps, (YIELD * dt) / steps);
    const moved = Math.hypot(position.x - fromX, position.z - fromZ);
    // What a wall absorbs does not come back when the player turns away.
    if (dt > 0) velocity.set((position.x - fromX) / dt, velocity.y, (position.z - fromZ) / dt);
    if (this.grounded) this.tread(moved);

    if (!this.grounded) this.fly(dt);
    else if (this.up) this.balance(dt);
    else this.follow(moved, dt);
    this.free(ahead || aside ? dt : 0);
    this.eye += (EYE[this.fallen ? "fallen" : this.body] - this.eye) * (1 - Math.exp(-dt * (this.fallen ? 3.5 : 10)));
    // A spring that does not swing back, solved exactly for any frame time.
    const push = this.bending + KNEES * this.dip, fade = Math.exp(-KNEES * dt);
    this.dip = (this.dip + push * dt) * fade;
    this.bending = (this.bending - KNEES * push * dt) * fade;
  }

  /** A jump can end on a spot hardly wider than a point, from which every step is
   *  refused. Then he goes back to where he last had room. */
  private free(wanted: number): void {
    const { position, walk, trail } = this, { x, z } = position;
    const last = trail.at(-1);
    if (this.grounded && !this.up && (last?.walk !== walk || Math.hypot(x - last.x, z - last.z) > APART)) {
      trail.push({ x, z, walk });
      if (trail.length > 4) trail.shift();
    }
    if (!wanted || position.distanceTo(this.snag) > STIR) {
      this.snag.copy(position);
      this.wedged = 0;
    } else this.wedged += wanted;
    if (this.wedged < WEDGED) return;
    this.wedged = 0;
    if (this.leaves()) return;
    for (const place of [...trail].reverse()) {
      this.walk = place.walk;
      this.floor = place.walk.floor(place.x, place.z);
      this.kerb = 0;
      this.up = false;
      this.grounded = true;
      position.set(place.x, this.floor, place.z);
      this.velocity.set(0, 0, 0);
      if (this.leaves()) return;
    }
  }

  /** Whether some way is open to him from here: he tries them at a walk, as in
   *  frames of a sixtieth of a second, and stays where he is. */
  private leaves(): boolean {
    const { position } = this, from = position.clone();
    const open = Array.from({ length: 16 }, (_, way) => (way / 8) * Math.PI).some((turn) => {
      position.copy(from);
      for (let i = 0; i < 12; i++) this.move((SPEED.walk / 60) * Math.cos(turn), (SPEED.walk / 60) * Math.sin(turn), YIELD / 60);
      return position.distanceTo(from) > STIR;
    });
    position.copy(from);
    return open;
  }

  /** He follows a slope as it is, and takes a kerb little by little. */
  private follow(moved: number, dt: number): void {
    const { position } = this;
    const floor = this.walk.floor(position.x, position.z);
    const rise = floor - this.floor, even = SLOPE * moved;
    this.floor = floor;
    this.kerb = (this.kerb + THREE.MathUtils.clamp(rise, -even, even) - rise) * Math.exp(-dt * 14);
    position.y += (floor + this.kerb - position.y) * (1 - Math.exp(-dt * 40));
  }

  /** Up, down, and onto whatever is there. */
  private fly(dt: number): void {
    const { position, velocity, walk } = this;
    const held = this.support();
    const y = position.y + (velocity.y - (GRAVITY * dt) / 2) * dt;
    velocity.y -= GRAVITY * dt;
    const top = walk.ceiling(position.x, position.z);
    if (y > top) velocity.y = Math.min(0, velocity.y);
    if (velocity.y > 0 || y > held) {
      position.y = Math.min(y, Math.max(top, position.y));
      return;
    }
    const speed = -velocity.y;
    position.y = held;
    velocity.y = 0;
    this.grounded = true;
    this.bending += Math.min(speed, HARD);
    this.noises.land(speed);
    this.settle();
  }

  /** On something low, with nothing but air past its edge. */
  private balance(dt: number): void {
    const { position } = this;
    const held = this.support();
    if (held < position.y - DOWN) this.grounded = false;
    else position.y += (held - position.y) * (1 - Math.exp(-dt * 20));
    this.settle();
  }

  /** Once the floor itself carries him, he walks as ever. */
  private settle(): void {
    const { position } = this;
    const floor = this.walk.floor(position.x, position.z);
    if (!this.grounded || this.support() > floor + 1e-3) return;
    this.up = false;
    this.floor = floor;
    this.kerb = position.y - floor;
  }

  /** What carries him: under his soles, or on both sides where he does not fit. */
  private support(): number {
    const { x, y, z } = this.position;
    const wedged = this.velocity.y <= 0 && this.walk.clearance(x, z, "stand", y) < this.walk.radius - 0.06;
    return wedged ? y : this.walk.support(x, z, y);
  }

  /** Under a half-closed shutter there is no room to stand up. In a corner that
   *  is as tight for his legs there is. */
  private headroom(): boolean {
    const { walk } = this, { x, z } = this.position;
    return walk.clearance(x, z, "stand") > Math.min(walk.radius, walk.clearance(x, z, "crouch")) - 0.02;
  }

  private clearance(x: number, z: number): number {
    return this.walk.clearance(x, z, this.body, this.up ? this.position.y : undefined);
  }

  /** A foot comes down after every stride. */
  private tread(moved: number): void {
    this.travelled += moved;
    this.stride += moved;
    const pace = this.body === "crouch" ? "crouch" : this.running ? "run" : "walk";
    if (this.stride < STRIDE[pace]) return;
    this.stride = 0;
    this.noises.step(this.shelter > 0.5 ? "inside" : "street", pace);
  }

  /** One short move, pushed out of whatever it touches so that it slides. Where
   *  he does not fit, as beside what he has just jumped off, he gets out of it at
   *  `yields` metres per move. */
  private move(dx: number, dz: number, yields: number): void {
    const { position } = this;
    const { radius } = this.walk;
    let x = position.x + dx, z = position.z + dz;
    for (let i = 0; i < 4; i++) {
      const gap = this.clearance(x, z);
      if (gap >= radius) break;
      const h = 0.05;
      const gx = this.clearance(x + h, z) - this.clearance(x - h, z);
      const gz = this.clearance(x, z + h) - this.clearance(x, z - h);
      const slope = Math.hypot(gx, gz);
      if (slope < 1e-4) break;
      x += (gx / slope) * (radius - gap);
      z += (gz / slope) * (radius - gap);
    }
    const px = x - position.x - dx, pz = z - position.z - dz;
    const share = Math.min(1, (Math.hypot(dx, dz) + yields) / (Math.hypot(px, pz) || 1));
    x += px * (share - 1);
    z += pz * (share - 1);
    const before = this.clearance(position.x, position.z);
    if (this.clearance(x, z) >= Math.min(radius - TIGHT, before)) {
      position.x = x;
      position.z = z;
    }
  }
}
