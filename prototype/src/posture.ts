import * as THREE from "three";
import { type Kind, KINDS } from "./vehicles";

/** What he does on a vehicle or beside it: the last part of the names of his clips. */
export const RIDES = ["sube", "baja", "quieta", "maneja", "giro", "empuja"] as const;
export type RideClip = (typeof RIDES)[number];

type Pairs = [second: number, value: number][];
/** What a clip says about the vehicle while it plays: degrees to its left. */
interface About {
  space?: "suelo" | "moto" | "carro" | "bus";
  stand?: [x: number, z: number, turn: number];
  lean?: Pairs;
  kickstand?: Pairs;
  steer?: Pairs;
  /** From 0, shut, to 1, open as far as `opens` degrees. */
  door?: Pairs;
  opens?: number;
  /** How much of the way to where another car has its wheel. */
  shift?: Pairs;
  /** In a bus: the second at which he is no longer at its door but on his seat, or
   *  the other way round, and the door that the clip was made for. */
  cut?: number;
  door_at?: [x: number, y: number, z: number];
  morphs?: Record<string, Pairs>;
  speed?: number;
  metres?: number;
}

/** The value of some pairs at a moment, straight from one to the next. */
export function along(pairs: Pairs | undefined, time: number): number | null {
  if (!pairs?.length) return null;
  let before = pairs[0]!;
  for (const pair of pairs) {
    if (pair[0] >= time) return pair[0] === before[0] ? pair[1] : before[1] + ((pair[1] - before[1]) * (time - before[0])) / (pair[0] - before[0]);
    before = pair;
  }
  return before[1];
}

/** His clips for cars were made for the wheel of the taxi, and those for buses for the
 *  one of the blue bus. In the others he, and what he sees of his hands, go along with
 *  the wheel. */
export function shifted({ wheel, step }: Kind, out: THREE.Vector3): THREE.Vector3 {
  const MADE = KINDS[step ? "bus_azul" : "taxi"].wheel!.at;
  return wheel ? out.set(wheel.at[0] - MADE[0], wheel.at[1] - MADE[1], wheel.at[2] - MADE[2]) : out.set(0, 0, 0);
}

/** Bones that the still pose turns and that nobody else puts back. */
const LEGS = ["thighl", "thighr", "shinl", "shinr", "footl", "footr", "handr"] as const;
/** From his hips, as he stands, to where they rest; and radians that he bends ahead. */
const STILL = { moto: { hips: 0.1, spine: 0.24, neck: -0.2, knee: 0.55 }, car: { hips: -0.2, spine: -0.24, neck: 0.2, knee: 0.12 }, bus: { hips: 0, spine: 0.02, neck: 0, knee: 0.2 } };
const still = (kind: Kind) => STILL[kind.step ? "bus" : kind.car ? "car" : "moto"];

const { smoothstep } = THREE.MathUtils;
const TO = new THREE.Vector3(), WAY = new THREE.Vector3(), BEND = new THREE.Vector3(), A = new THREE.Vector3(), B = new THREE.Vector3(), C = new THREE.Vector3(), GOAL = new THREE.Vector3();
const FULL = new THREE.Quaternion(), PARENT = new THREE.Quaternion(), BACK = new THREE.Quaternion();
const PLACE = new THREE.Matrix4(), SEAT = new THREE.Matrix4(), SPOT = new THREE.Vector3(), TURN = new THREE.Quaternion(), SIZE = new THREE.Vector3();

/** Whatever his body does because of a vehicle. ride.ts says what; father.ts asks. */
export class Posture {
  /** From 0, on his feet, to 1, on it. */
  share = 0;
  /** Inside the door of a bus, where he goes first; null when he does not use it. */
  step: Kind["step"] | null = null;
  /** Where he faces meanwhile. */
  yaw = 0;
  /** The frame of the vehicle, on the road and leaning with it. */
  frame: THREE.Object3D | null = null;
  kind: Kind | null = null;
  /** Of the bar, in radians to the left. */
  steer = 0;
  /** The clips that show now: how much of each, and where they are. */
  readonly shown = new Map<RideClip, { time: number; weight: number }>();
  private readonly actions = new Map<string, THREE.AnimationAction>();
  private readonly rest = LEGS.map(() => new THREE.Quaternion());

  constructor(
    private readonly mixer: THREE.AnimationMixer,
    animations: readonly THREE.AnimationClip[],
    private readonly bones: Record<string, THREE.Bone>,
  ) {
    for (const clip of animations) {
      if (!/^(moto|moto_ns|carro|bus)_[a-z]+$/.test(clip.name) || !RIDES.some((name) => clip.name.endsWith(`_${name}`))) continue;
      const action = this.mixer.clipAction(clip);
      action.timeScale = 0;
      this.actions.set(clip.name, action.play().setEffectiveWeight(0));
    }
  }

  /** What a clip says, or null when his model does not have it yet. */
  about(kind: Kind, name: RideClip): (About & { seconds: number }) | null {
    const clip = this.actions.get(`${kind.clips}_${name}`)?.getClip();
    if (!clip) return null;
    const about = { ...(clip.userData as About), seconds: clip.duration }, { stand, door_at } = about;
    // He stands before the door that this one has.
    if (stand && door_at) about.stand = [stand[0] - kind.body.wide - door_at[0], stand[1] + kind.beside[1] - door_at[2], stand[2]];
    return about;
  }

  /** Whether he is on the seat of a bus at a moment of a clip, and not at its door. */
  seated(kind: Kind, name: RideClip, time: number): boolean {
    const { cut } = this.about(kind, name) ?? {};
    return cut === undefined || time >= cut === (name === "sube");
  }

  /** Back on his feet, at once. */
  free(): void {
    this.share = 0;
    this.shown.clear();
    this.frame = this.kind = null;
  }

  /** How much of him clips have that were made for this. */
  get whole(): number {
    let whole = 0;
    if (this.kind) for (const [name, { weight }] of this.shown) if (this.actions.has(`${this.kind.clips}_${name}`)) whole += weight;
    return Math.min(1, whole);
  }

  /** The part of the way in which he sits down. */
  private get sits(): number {
    return this.step ? Math.max(0, this.share * 2 - 1) : this.share;
  }

  /** Whether he sits deep in a car by now. */
  get sunk(): boolean {
    const { kind } = this;
    if (kind?.step && this.whole) return [...this.shown].every(([name, { time }]) => this.seated(kind, name, time));
    return kind?.car === true && this.sits > 0.42;
  }

  /** Before the mixer: its clips, and the bones as it left them. */
  play(): void {
    for (const action of this.actions.values()) action.setEffectiveWeight(0);
    if (this.kind) for (const [name, { time, weight }] of this.shown) {
      const action = this.actions.get(`${this.kind.clips}_${name}`);
      if (!action) continue;
      const { duration } = action.getClip();
      action.time = name === "quieta" || name === "maneja" || name === "empuja" ? ((time % duration) + duration) % duration : THREE.MathUtils.clamp(time, 0, duration - 1e-3);
      action.setEffectiveWeight(weight);
    }
    LEGS.forEach((name, i) => this.bones[name]?.quaternion.copy(this.rest[i]!));
  }

  /** After the mixer. */
  keep(): void {
    LEGS.forEach((name, i) => this.bones[name] && this.rest[i]!.copy(this.bones[name]!.quaternion));
  }

  /** Puts him on it, or on the way there. */
  place(group: THREE.Group): void {
    const { frame, kind, share } = this;
    if (!frame || !kind) return;
    const clips = this.whole > 0;
    if (!clips && !share) return;
    PLACE.copy(frame.matrixWorld);
    const ground = [...this.shown.keys()].some((name) => this.about(kind, name)?.space === "suelo");
    if (clips && ground) PLACE.compose(SPOT.copy(frame.position), TURN.setFromAxisAngle(UP, this.yaw + Math.PI), SIZE.set(1, 1, 1));
    if (clips && kind.step) {
      // At the door he goes along with the door, and at the wheel with the wheel.
      const [name, { time }] = [...this.shown][0]!, { door_at } = this.about(kind, name)!;
      if (door_at && !this.seated(kind, name, time)) SPOT.set(-kind.body.wide - door_at[0], 0, kind.beside[1] - door_at[2]);
      else shifted(kind, SPOT);
      PLACE.multiply(SEAT.makeTranslation(SPOT.x, SPOT.y, SPOT.z));
    } else if (clips && kind.wheel) {
      let part = 0;
      for (const [name, { time, weight }] of this.shown) part += (weight / this.whole) * (along(this.about(kind, name)?.shift, time) ?? 1);
      const { x, y, z } = shifted(kind, SPOT).multiplyScalar(part);
      PLACE.multiply(SEAT.makeTranslation(x, y, z));
    }
    if (!clips) {
      // Without clips he is sat down as he stands: his hips go to the seat.
      const { hips } = still(kind), [x, y, z] = kind.seat, stands = this.bones.hips!.position;
      PLACE.multiply(SEAT.makeTranslation(x, y + hips - stands.y, z - stands.z));
      if (this.step) group.position.lerp(SPOT.set(...this.step).applyMatrix4(frame.matrixWorld), smoothstep(share, 0, 0.5));
    }
    PLACE.decompose(SPOT, TURN, SIZE);
    const part = clips ? this.whole : smoothstep(this.sits, 0, 1);
    group.position.lerp(SPOT, part);
    group.quaternion.slerp(TURN, part);
  }

  /** Until there are clips for it: legs and arms go to the pegs and to the bar. */
  still(): void {
    const { frame, kind, sits: share, bones } = this;
    if (!frame || !kind || !share || this.whole > 0) return;
    const { spine, neck, knee } = still(kind), part = smoothstep(share, 0, 1);
    bones.spine!.rotateX(spine * part);
    bones.chest!.rotateX(spine * 0.5 * part);
    bones.neck!.rotateX(neck * 1.5 * part);
    bones.hips!.updateWorldMatrix(true, true);
    for (const side of ["l", "r"] as const) {
      const sign = side === "l" ? 1 : -1;
      if (kind.step) TO.set(kind.seat[0] + sign * 0.14, kind.step[1] + 0.1, kind.seat[2] + 0.42);
      else if (kind.car) TO.set(kind.seat[0] + sign * 0.13, 0.5, kind.seat[2] + 0.62);
      else TO.set(sign * 0.23, 0.42, -0.1);
      TO.applyMatrix4(frame.matrixWorld);
      BEND.set(sign * knee, 1, 0.9).transformDirection(frame.matrixWorld);
      limb(bones[`thigh${side}`]!, bones[`shin${side}`]!, bones[`foot${side}`]!, TO, BEND, part);
      if (kind.wheel) {
        // On the ring, a little above the middle; he does not cross his arms.
        const { at, radius, upright } = kind.wheel, [up, on] = upright ? [0.559, 0.829] : [0.883, 0.469], turn = THREE.MathUtils.clamp(this.steer * 2.6, -0.9, 0.9), angle = (side === "l" ? 0.35 : Math.PI - 0.35) - turn;
        TO.set(at[0] + Math.cos(angle) * radius, at[1] + Math.sin(angle) * radius * up, at[2] + Math.sin(angle) * radius * on - 0.05);
      } else {
        // The bar turns about the head of the fork, a little ahead of his hands.
        const sin = Math.sin(this.steer), cos = Math.cos(this.steer), gx = sign * 0.32, gz = -0.12;
        TO.set(gx * cos + gz * sin, 1.06, 0.383 - gx * sin + gz * cos - 0.05);
      }
      TO.applyMatrix4(frame.matrixWorld);
      BEND.set(sign * 0.7, -0.8, -0.35).transformDirection(frame.matrixWorld);
      limb(bones[`upper_arm${side}`]!, bones[`forearm${side}`]!, bones[`hand${side}`]!, TO, BEND, part);
    }
  }

  /** How closed his hands are, by the names of the model's shapes. */
  get fists(): [name: string, share: number][] {
    if (!this.kind || !(this.share || this.whole)) return [];
    const found = new Map<string, number>();
    for (const [name, { time, weight }] of this.shown) {
      for (const [morph, pairs] of Object.entries(this.about(this.kind, name)?.morphs ?? {})) found.set(morph, (found.get(morph) ?? 0) + weight * (along(pairs, time) ?? 0));
    }
    if (!this.whole) for (const name of ["mango_r", "puno_l"]) found.set(name, smoothstep(this.sits, 0.3, 1));
    return [...found];
  }
}

const UP = new THREE.Vector3(0, 1, 0);

/** Bends a limb of two bones so that its end gets to a spot, or as near as it can. */
function limb(upper: THREE.Bone, lower: THREE.Bone, end: THREE.Bone, target: THREE.Vector3, bend: THREE.Vector3, share: number): void {
  upper.updateWorldMatrix(true, true);
  A.setFromMatrixPosition(upper.matrixWorld);
  B.setFromMatrixPosition(lower.matrixWorld);
  C.setFromMatrixPosition(end.matrixWorld);
  const a = A.distanceTo(B), b = B.distanceTo(C);
  WAY.subVectors(target, A);
  const length = THREE.MathUtils.clamp(WAY.length(), 0.12, (a + b) * 0.985);
  WAY.normalize();
  bend.addScaledVector(WAY, -bend.dot(WAY)).normalize();
  const far = (a * a - b * b + length * length) / (2 * length);
  GOAL.copy(A).addScaledVector(WAY, far).addScaledVector(bend, Math.sqrt(Math.max(0, a * a - far * far)));
  aim(upper, B.sub(A), GOAL.sub(A), share);
  upper.updateWorldMatrix(false, true);
  B.setFromMatrixPosition(lower.matrixWorld);
  C.setFromMatrixPosition(end.matrixWorld);
  GOAL.copy(A).addScaledVector(WAY, length);
  aim(lower, C.sub(B), GOAL.sub(B), share);
  lower.updateWorldMatrix(false, true);
}

/** Turns a bone so that what pointed along `from` points along `to`, in the world. */
function aim(bone: THREE.Bone, from: THREE.Vector3, to: THREE.Vector3, share: number): void {
  bone.parent!.getWorldQuaternion(PARENT);
  FULL.setFromUnitVectors(from.normalize(), to.normalize());
  FULL.premultiply(BACK.copy(PARENT).invert()).multiply(PARENT);
  bone.quaternion.slerp(FULL.multiply(bone.quaternion), share);
}
