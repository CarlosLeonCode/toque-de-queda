import * as THREE from "three";
import type { Father } from "../father";
import type { Hands } from "../hands";
import type { Player } from "../player";

type Triple = readonly [x: number, y: number, z: number];
/** Metres and radians: up is Y and away from him is Z, his left is X. */
interface Pose {
  at: Triple;
  turn: Triple;
}

/** The last one is nothing at all: he shows his arms. */
export type Cargo = "plate" | "dog" | "shovel" | "bag" | "arms" | "dose";

/** How he holds each thing: where his wrists are, in the space of the thing, how
 *  far his fingers close, and where the thing is before his body and his eyes. The
 *  plate rests on one hand beside him, or his back would hide it. */
const HOLDS: Record<Cargo, { alone?: true; single?: true; left: Triple; right: Triple; fist: number; body: Pose; eyes: Pose }> = {
  bag: { alone: true, single: true, left: [0, 1.01, 0.1], right: [0.02, 1.05, 0.06], fist: 0.9, body: { at: [-0.5, 0, 0.12], turn: [0, 0, 0] }, eyes: { at: [-0.4, -1.42, 0.8], turn: [0, 0, 0] } },
  dose: { alone: true, single: true, left: [0, 0, 0], right: [-0.01, 0.05, -0.02], fist: 0.7, body: { at: [-0.24, 1.1, 0.44], turn: [0, 0, 0] }, eyes: { at: [-0.17, -0.2, 0.46], turn: [0, 0, 0] } },
  arms: { left: [0.2, 0, 0], right: [-0.2, 0, 0], fist: 0, body: { at: [0, 1.14, 0.44], turn: [0, 0, 0] }, eyes: { at: [0, -0.24, 0.5], turn: [0, 0, 0] } },
  plate: { alone: true, left: [0.155, -0.005, -0.075], right: [-0.155, -0.005, -0.075], fist: 0.25, body: { at: [-0.4, 1.1, 0.27], turn: [0, 0, 0] }, eyes: { at: [0, -0.25, 0.46], turn: [-0.28, 0, 0] } },
  dog: { left: [0.02, -0.02, 0.17], right: [0.02, -0.02, -0.19], fist: 0, body: { at: [0, 0.98, 0.31], turn: [0, Math.PI / 2, 0.06] }, eyes: { at: [0, -0.45, 0.52], turn: [0, Math.PI / 2, 0] } },
  shovel: { left: [0, 0.66, 0], right: [0, 1.14, 0], fist: 1, body: { at: [0.62, 0.52, 0.33], turn: [0, -0.12, 1.1] }, eyes: { at: [0.42, -1.02, 0.62], turn: [-0.1, 0, 0.5] } },
};

/** One stroke with the shovel, by its share: over the ground, in it, down on the
 *  handle, thrown aside, and back; and how far he bends for each. */
const DIG: readonly (Pose & { share: number; lean: number })[] = [
  { share: 0, at: [0.02, 0.3, 0.62], turn: [-0.42, 0, 0.08], lean: 0.12 },
  { share: 0.26, at: [0.02, -0.12, 0.66], turn: [-0.34, 0, 0.06], lean: 0.36 },
  { share: 0.4, at: [0.02, -0.19, 0.66], turn: [-0.36, 0, 0.06], lean: 0.42 },
  { share: 0.58, at: [0.02, -0.06, 0.74], turn: [-0.82, 0, 0.06], lean: 0.4 },
  { share: 0.78, at: [0.46, 0.34, 0.62], turn: [-0.95, 0.5, 0.1], lean: 0.16 },
  { share: 1, at: [0.02, 0.3, 0.62], turn: [-0.42, 0, 0.08], lean: 0.12 },
];
/** His own eyes see the same stroke from above, so much farther away from him. */
const FARTHER = 0.2;
/** Seconds until it is up, and until it is gone. */
const COMES = 0.42, GOES = 0.25;
/** Metres lower from where it comes, and how it follows his steps. */
const LOW = 0.34, STEP = { up: 0.012, aside: 0.007 };
/** From his eyes to his right shoulder. */
const SHOULDER: Triple = [0.24, -0.3, 0.12];
/** His palms before his eyes: how they are turned beside the thing. */
const PALM: Record<Cargo, Triple> = { plate: [0.75, 0.35, 0.95], dog: [0.9, 0.2, 1.2], shovel: [0.5, 0.25, 0.7], bag: [0, 0, 0], dose: [0.2, 0.3, 0.6], arms: [0.9, 0.2, 1.2] };

/** His wrist when the plate rests on one hand. */
const UNDER: Triple = [0.02, -0.035, -0.1];

const { clamp, lerp, smoothstep } = THREE.MathUtils;

/** What he carries before him with both arms: for the father, whose arms reach
 *  round it, and for his own eyes, with two hands beside it. */
export class Burden {
  /** What he is about to hold, or nothing. */
  wanted: Cargo | null = null;
  /** The part of a stroke that he has done with the shovel, or null. */
  stroke: number | null = null;
  /** Shapes for one of the two bodies. */
  private make: ((cargo: Cargo, material: THREE.Material) => THREE.Object3D) | null = null;
  private father: Father | null = null;
  private hands: Hands | null = null;
  private readonly body = new THREE.Group();
  private readonly eyes = new THREE.Group();
  private readonly palms: { left: THREE.Mesh; right: THREE.Mesh } | null = null;
  /** Where the arm of the right hand goes, in the space of its mesh. */
  private readonly sleeve = new THREE.Vector3(0, 0, 1);
  private held: Cargo | null = null;
  private share = 0;
  /** Whom he has by his left hand: where the two hands meet, or nobody. */
  readonly led = { hand: new THREE.Vector3(), share: 0 };

  constructor(private readonly player: Player) {}

  /** @param make the thing, drawn with the material of whoever holds it */
  dress(make: (cargo: Cargo, material: THREE.Material) => THREE.Object3D): void {
    this.make = make;
  }

  embody(body: Father | Hands): void {
    if ("facing" in body) {
      this.father = body;
      body.group.add(this.body);
      body.carries = () => this.hug(body);
      return;
    }
    this.hands = body;
    body.group.add(this.eyes);
    const { geometry } = body.right, hand = (side: 1 | -1) => {
      const mesh = new THREE.Mesh(geometry, body.material);
      mesh.scale.x = side;
      mesh.frustumCulled = false;
      this.eyes.add(mesh);
      return mesh;
    };
    const at = geometry.getAttribute("position"), ends = Array.from({ length: at.count }, (_, i) => new THREE.Vector3().fromBufferAttribute(at, i)).sort((a, b) => b.lengthSq() - a.lengthSq()).slice(0, Math.ceil(at.count / 30));
    this.sleeve.set(0, 0, 0);
    for (const end of ends) this.sleeve.add(end);
    this.sleeve.normalize();
    Object.assign(this, { palms: { left: hand(-1), right: hand(1) } });
    if (this.held) this.fill(this.held);
  }

  /** The way his body looks, while one sees it. */
  get facing(): number | null {
    return this.seen ? this.father!.facing : null;
  }

  /** Whether one sees him from outside. */
  get seen(): boolean {
    return this.father?.group.visible === true;
  }

  /** @param free he sits on nothing */
  update(dt: number, free: boolean): void {
    // Nor does he hold it while somebody holds him.
    const wanted = free && ((this.father ?? this.hands)?.ordeals.whole ?? 0) < 0.1 ? this.wanted : null;
    if (this.held !== wanted && this.share <= 0) this.fill(wanted);
    this.share = clamp(this.share + (this.held && this.held === wanted ? dt / COMES : -dt / GOES), 0, 1);
    this.body.visible = this.eyes.visible = this.share > 0.02;
    if (!this.held || !this.eyes.visible) return;
    const { player } = this, stride = (player.travelled / 0.74) * Math.PI, strength = Math.min(1, player.speed / 2.4);
    this.place(this.eyes.children[this.eyes.children.length - 1]!, "eyes", Math.cos(stride) * STEP.aside * strength, -Math.abs(Math.sin(stride)) * STEP.up * strength);
    this.offer();
  }

  /** Another thing, for both bodies. */
  private fill(cargo: Cargo | null): void {
    this.held = cargo;
    for (const [group, material] of [[this.body, this.father?.body.material], [this.eyes, this.hands?.material]] as const) {
      group.getObjectByName(THING)?.removeFromParent();
      if (!cargo || !this.make || !material) continue;
      const thing = this.make(cargo, material);
      thing.name = THING;
      thing.rotation.order = "YXZ";
      thing.traverse((part) => {
        part.frustumCulled = false;
        part.receiveShadow = true;
      });
      group.add(thing);
    }
  }

  /** Where the thing is now, in the space of his body or of his eyes. */
  private place(thing: THREE.Object3D, whose: "body" | "eyes", aside: number, up: number): void {
    const { stroke } = this, { at, turn } = HOLDS[this.held!][whose], share = smoothstep(this.share, 0, 1);
    if (stroke !== null && this.held === "shovel") {
      const { a, b, part } = during(stroke), mix = (key: "at" | "turn", i: 0 | 1 | 2) => lerp(a[key][i], b[key][i], part);
      thing.position.set(mix("at", 0), mix("at", 1), mix("at", 2));
      thing.rotation.set(mix("turn", 0), mix("turn", 1), mix("turn", 2));
      if (whose === "body") return;
      // From the ground under his feet to where his eyes are and look.
      const { eye, pitch } = this.player;
      thing.position.z += FARTHER;
      thing.updateMatrix();
      SEEN.makeRotationX(-pitch).multiply(STEPS.makeTranslation(0, -eye, 0)).multiply(STEPS.makeRotationY(Math.PI)).multiply(thing.matrix);
      SEEN.decompose(thing.position, thing.quaternion, thing.scale);
      return;
    }
    const [x, height, z] = at, [rx, ry, rz] = turn, y = height + up - LOW * (1 - share);
    // Before his eyes away is -Z and his left is -X: half a turn.
    if (whose === "eyes") {
      thing.position.set(-x + aside, y, -z);
      thing.rotation.set(rx, ry + Math.PI, rz);
    } else {
      thing.position.set(x, y, z);
      thing.rotation.set(rx, ry, rz);
    }
  }

  /** The hands that he sees, beside the thing. */
  private offer(): void {
    const { palms, eyes } = this, thing = eyes.getObjectByName(THING);
    if (!palms || !thing || !this.held) return;
    const hold = HOLDS[this.held], [pitch, yaw, roll] = PALM[this.held];
    thing.updateMatrix();
    for (const side of ["left", "right"] as const) {
      const palm = palms[side], way = side === "left" ? -1 : 1;
      palm.visible = !hold.single || way > 0;
      palm.position.set(...hold[side]);
      // Seen from above, the lower hand is farther up and its arm longer.
      const long = this.held === "shovel" && this.stroke !== null ? 1.22 : 1;
      if (long > 1 && way < 0) palm.position.y = 0.88;
      palm.position.applyMatrix4(thing.matrix);
      palm.scale.set(way * long, long, long);
      // Round a shaft each arm comes from its own shoulder, below his eyes.
      if (this.held === "shovel" || this.held === "bag") palm.quaternion.setFromUnitVectors(ARM.set(this.sleeve.x * way, this.sleeve.y, this.sleeve.z), SPOT.set(SHOULDER[0] * way, SHOULDER[1], SHOULDER[2]).sub(palm.position).normalize());
      else palm.rotation.set(pitch, yaw * way, roll * way);
      palm.morphTargetInfluences![0] = Math.max(0.25, hold.fist);
    }
  }

  /** The father's arms, once his body has been posed. */
  private hug(father: Father): void {
    const { body, held, player, led } = this, share = smoothstep(this.share, 0, 1), thing = body.getObjectByName(THING);
    if (led.share > 0) {
      father.arm("l", led.hand, led.share);
      father.fist("puno_l", 0.5 * led.share);
    }
    if (!held || !thing || !share) return;
    const { bones } = father, { stroke } = this;
    if (stroke !== null && held === "shovel") {
      const { a, b, part } = during(stroke), lean = lerp(a.lean, b.lean, part);
      bones.spine!.rotateX(lean);
      bones.chest!.rotateX(lean * 0.6);
      bones.spine!.updateWorldMatrix(false, true);
    }
    this.place(thing, "body", 0, 0);
    // Crouched, everything is lower by as much as he is.
    if (stroke === null && held !== "bag") thing.position.y *= player.body === "crouch" ? 0.72 : 1;
    thing.updateWorldMatrix(false, true);
    const { alone, left, right, fist } = HOLDS[held];
    father.arm("r", (held === "plate" ? SPOT.set(...UNDER) : SPOT.set(...right)).applyMatrix4(thing.matrixWorld), share);
    if (held === "bag" || held === "dose") father.fist("puno_r", fist * share);
    if (alone) return;
    father.arm("l", SPOT.set(...left).applyMatrix4(thing.matrixWorld), share);
    father.fist("puno_l", fist * share);
    father.fist("puno_r", fist * share);
  }
}

/** Between which two moments of a stroke he is, and how far. */
function during(stroke: number) {
  const next = Math.max(1, DIG.findIndex(({ share }) => share >= stroke)), a = DIG[next - 1]!, b = DIG[next]!;
  return { a, b, part: smoothstep((stroke - a.share) / (b.share - a.share), 0, 1) };
}

const THING = "carried";
const SEEN = new THREE.Matrix4(), STEPS = new THREE.Matrix4();
const SPOT = new THREE.Vector3(), ARM = new THREE.Vector3();
