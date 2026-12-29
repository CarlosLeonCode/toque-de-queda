import * as THREE from "three";
import { Swarm } from "./lit";
import type { Moment, Piece, Stuff } from "./piece";

/** What the wind carries over the floor: dry leaves, and on Day 23 plastic bags. They
 *  stay around whoever looks, only under the open sky. Newspapers come with the sky. */
export interface LitterPlan {
  kind: "litter";
  leaves?: number;
  bags?: number;
}

const WIND = { x: 0.75, z: -0.66 };
/** Metres around him where they are. */
const REACH = { leaf: 15, bag: 22 };
/** Share of the sky's light from which a spot counts as outside. */
const OUTSIDE = 0.42;
const LEAVES = ["#8a6a2c", "#a5522b", "#6f7a34", "#b98a35", "#7a4a2a"].map((hex) => new THREE.Color(hex));
const BAGS = ["#e9ebee", "#e9ebee", "#8fc3d6", "#f0d36a", "#e9ebee", "#a9d1a0"].map((hex) => new THREE.Color(hex));

const POSE = new THREE.Object3D(), SHARE = new THREE.Color();
const { damp, clamp } = THREE.MathUtils;

interface Bit {
  x: number;
  y: number;
  z: number;
  vx: number;
  vy: number;
  vz: number;
  tilt: number;
  yaw: number;
  roll: number;
  /** How easily it is lifted, and its own time. */
  loose: number;
  seed: number;
  /** Seconds until its light is looked up again. */
  stale: number;
}

class Kind {
  readonly swarm: Swarm;
  private readonly bits: Bit[];
  private turn = 0;

  constructor(
    private readonly kind: "leaf" | "bag",
    private readonly stuff: Stuff,
    count: number,
  ) {
    this.swarm = new Swarm(stuff.shapes.get(kind === "leaf" ? "hoja" : "bolsa")!, stuff.materials, count);
    this.swarm.mesh.name = kind;
    const colors = kind === "leaf" ? LEAVES : BAGS;
    this.bits = Array.from({ length: count }, (_, i) => {
      this.swarm.dye(i, colors[i % colors.length]!);
      return { x: 1e4, y: 0, z: 0, vx: 0, vy: 0, vz: 0, tilt: 0, yaw: Math.random() * 6.28, roll: 0, loose: Math.random(), seed: Math.random() * 20, stale: 0 };
    });
  }

  update(dt: number, time: number, eye: THREE.Vector3): void {
    const { bits, swarm, stuff, kind } = this, reach = REACH[kind], bag = kind === "bag";
    // Half of the leaves in each frame: nobody sees it, and it costs half.
    const share = bag ? 1 : 2;
    this.turn = (this.turn + 1) % share;
    const step = Math.min(0.05, dt * share);
    for (let i = this.turn; i < bits.length; i += share) {
      const bit = bits[i]!;
      if (Math.hypot(bit.x - eye.x, bit.z - eye.z) > reach + 2) {
        if (!this.drop(bit, eye, reach)) {
          swarm.set(i, POSE.matrix.makeScale(0, 0, 0));
          continue;
        }
      }
      const floor = stuff.floor(bit.x, bit.z) + (bag ? 0.02 : 0.008), air = bit.y - floor;
      const gust = Math.max(0, Math.sin(time * 0.42 + bit.x * 0.1 + bit.z * 0.08) * 0.8 + Math.sin(time * 0.95 + bit.seed) * 0.35 - 0.3 - bit.loose * 0.3);
      const fast = bag ? 4.2 : 3.1;
      // On the floor it only slides when the gust is strong enough.
      const grip = air < 0.03 ? clamp((gust - 0.18) * 3, 0, 1) : 1;
      const swirl = Math.sin(time * 1.3 + bit.seed) * gust * 1.6;
      bit.vx = damp(bit.vx, (WIND.x * gust * fast + WIND.z * swirl) * grip, 1.8, step);
      bit.vz = damp(bit.vz, (WIND.z * gust * fast - WIND.x * swirl) * grip, 1.8, step);
      const lift = gust * (bag ? 2.9 : 2) * (0.75 + Math.sin(time * 1.7 + bit.seed * 3) * 0.55) * Math.max(0, 1 - air / (bag ? 4.5 : 1.6));
      bit.vy = damp(bit.vy, lift - (bag ? 0.55 : 0.6), 2.4, step);
      const x = bit.x + bit.vx * step, z = bit.z + bit.vz * step;
      if (stuff.room(x, z) > (bag ? 0.2 : 0.06)) [bit.x, bit.z] = [x, z];
      else [bit.vx, bit.vz] = [bit.vx * 0.3, bit.vz * 0.3]; // held by a wall until the wind lifts it
      bit.y = Math.max(floor, bit.y + bit.vy * step);
      const flies = Math.min(1, air * 5), pace = Math.hypot(bit.vx, bit.vz);
      bit.yaw += step * (flies * 1.4 + pace * 0.35);
      if (bag) {
        // It rolls over the floor, and up there it only sways.
        bit.tilt = air < 0.3 ? bit.tilt + step * pace * 3.2 : damp(bit.tilt, Math.sin(time * 1.1 + bit.seed) * 0.6, 1.5, step);
        bit.roll = damp(bit.roll, Math.sin(time * 0.9 + bit.seed * 2) * (0.35 + 0.5 * flies), 2, step);
      } else {
        bit.tilt = flies > 0.1 ? bit.tilt + step * flies * 5 * (0.6 + bit.loose) : damp(bit.tilt, Math.round(bit.tilt / Math.PI) * Math.PI, 9, step);
        bit.roll = flies > 0.1 ? bit.roll + step * flies * 3 : damp(bit.roll, Math.round(bit.roll / Math.PI) * Math.PI, 9, step);
      }
      const flap = bag ? 0.06 * Math.sin(time * 9 + bit.seed) * Math.min(1, gust * 2 + 0.15) : 0;
      POSE.position.set(bit.x, bit.y + (bag ? 0.1 : 0), bit.z);
      POSE.rotation.set(bit.tilt, bit.yaw, bit.roll, "YXZ");
      if (bag) POSE.scale.set(1 + flap, 1 - flap, 1 - flap * 0.7);
      else POSE.scale.setScalar(1.15);
      POSE.updateMatrix();
      swarm.set(i, POSE.matrix);
      if ((bit.stale -= step) < 0) {
        bit.stale = 0.5 + Math.random() * 0.5;
        swarm.light(i, stuff.shade(bit.x, bit.y + 0.2, bit.z, SHARE));
      }
    }
    swarm.send();
  }

  /** Somewhere on the floor around him, more upwind than not. */
  private drop(bit: Bit, eye: THREE.Vector3, reach: number): boolean {
    for (let tries = 0; tries < 3; tries++) {
      const angle = Math.random() * 6.283, away = reach * (0.35 + 0.65 * Math.random());
      const x = eye.x + Math.cos(angle) * away - WIND.x * 2, z = eye.z + Math.sin(angle) * away - WIND.z * 2;
      if (this.stuff.room(x, z) < 0.35) continue;
      const y = this.stuff.floor(x, z);
      if (Math.abs(y - eye.y) > 6 || this.stuff.shade(x, y + 0.3, z, SHARE).r < OUTSIDE) continue;
      Object.assign(bit, { x, y: y + 0.02, z, vx: 0, vy: 0, vz: 0, tilt: 0, roll: 0, stale: 0 });
      return true;
    }
    return false;
  }
}

export class Litter implements Piece {
  readonly group = new THREE.Group();
  private readonly leaves: Kind | null;
  private readonly bags: Kind | null;

  constructor({ leaves, bags }: LitterPlan, stuff: Stuff) {
    this.leaves = leaves ? new Kind("leaf", stuff, leaves) : null;
    this.bags = bags ? new Kind("bag", stuff, bags) : null;
    for (const kind of [this.leaves, this.bags]) if (kind) this.group.add(kind.swarm.mesh);
    this.group.name = "litter";
  }

  update({ dt, time, eye, day }: Moment): void {
    if (dt <= 0) return;
    this.leaves?.update(dt, time, eye);
    if (!this.bags) return;
    this.bags.swarm.mesh.visible = day === "dia23";
    if (day === "dia23") this.bags.update(dt, time, eye);
  }

  leave(): void {
    this.group.removeFromParent();
    this.leaves?.swarm.leave();
    this.bags?.swarm.leave();
  }
}
