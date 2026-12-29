import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { clone } from "three/examples/jsm/utils/SkeletonUtils.js";
import type { Climate } from "./climate";
import { paint } from "./father";
import type { Look } from "./looks";
import { airMaterial, type Materials } from "./materials";
import { join } from "./person";
import type { Caster } from "./shades";

const { clamp, damp, lerp, smoothstep } = THREE.MathUtils;

/** Moments of the clips, in seconds, as infectados.py made them. */
export const MOMENTS = {
  /** The head is up at `up`; then it stays there. */
  notice: { up: 0.63, end: 1.2 },
  /** The hands close at `contact` and hang on between both ends of `hold`. */
  grab: { contact: 0.333, hold: [0.5, 1.5], end: 2.1 },
  /** The shove carries the body back, which the clip leaves to the game. */
  pushed: { from: 0.033, until: 0.9, end: 1.4 },
  /** Its back hits the floor after `lands`, and then it stays like that. */
  fall: { lands: 0.45, settles: 0.7, still: 1.1, end: 1.4 },
  /** Up to `up` it is still on the floor, more or less. */
  get_up: { up: 2.2, end: 3.8 },
  /** Both calls of the arepa seller. */
  pregon: { calls: [1.4, 2.13], end: 4.4 },
} as const;
export type Once = keyof typeof MOMENTS;
export type Rest = "idle" | "search";

/** Eyes that catch what light there is, like the pale ones of the models. */
const SHINE = 1.45;
/** How quickly one clip gives way to the next, per second. */
const BLEND = { calm: 8, sudden: 20 };

/** Radians that the head turns at most to look at somebody, and the share of it
 *  that the neck takes; and how far back a hat goes, out of the way of the face. */
const STARE = { most: 1.3, neck: 0.5, hat: 0.3 };
/** What gives as the grip loosens: the arms, and the whole body backwards. */
const SLACK = { arms: 0.3, lean: 0.11 };

/** What everybody of one model has in common. It is never drawn itself. */
export class Mould {
  readonly tall: number;
  readonly pace: { walk: number; chase: number };
  /** The bones, and the skin in one piece. */
  private readonly model = new THREE.Group();
  private readonly geometry: THREE.BufferGeometry;
  /** The same skin in other colours, by what they are. */
  private readonly dyed = new Map<string, THREE.BufferGeometry>();

  constructor(
    readonly name: string,
    gltf: GLTF,
    materials: Materials,
  ) {
    const rig = gltf.scene.getObjectByName(name)!;
    this.pace = { walk: rig.userData.walk_speed as number, chase: rig.userData.chase_speed as number };
    const drawn: THREE.Mesh[] = [];
    gltf.scene.traverse((node) => node instanceof THREE.Mesh && drawn.push(node));
    const { geometry, skeleton } = join(gltf.scene, () => true);
    const old = drawn[0]!.material as THREE.MeshStandardMaterial;
    paint(geometry, old.map!);
    // The eyes are a material of their own, and would be a draw of their own.
    const tint = geometry.getAttribute("tint").array as Uint8Array;
    let at = 0;
    for (const { geometry: piece, material } of drawn) {
      const count = piece.getAttribute("position").count * 4;
      if ((material as THREE.Material).name.includes("glow")) for (let i = at; i < at + count; i++) tint[i] = Math.min(255, tint[i]! * SHINE);
      at += count;
    }
    for (const node of drawn) {
      node.removeFromParent();
      (node.material as THREE.MeshStandardMaterial).map?.dispose();
      (node.material as THREE.Material).dispose();
    }
    this.geometry = geometry;
    geometry.computeBoundingBox();
    this.tall = geometry.boundingBox!.max.y * rig.scale.y;
    const mesh = new THREE.SkinnedMesh(geometry, coat(materials, { value: new THREE.Color() }));
    mesh.bind(skeleton, new THREE.Matrix4());
    this.model.add(gltf.scene, mesh);
  }

  cast({ dyes, tall }: Look, materials: Materials, light: { value: THREE.Color }): { model: THREE.Object3D; mesh: THREE.SkinnedMesh } {
    const model = clone(this.model), mesh = model.children.find((node) => node instanceof THREE.SkinnedMesh)!;
    model.scale.setScalar(tall);
    if (dyes.length) mesh.geometry = this.dye(dyes);
    mesh.material = coat(materials, light);
    mesh.receiveShadow = true;
    mesh.frustumCulled = false; // the horde knows who is in view
    return { model, mesh };
  }

  private dye(dyes: Look["dyes"]): THREE.BufferGeometry {
    const key = dyes.join(), known = this.dyed.get(key);
    if (known) return known;
    const geometry = new THREE.BufferGeometry(), own = this.geometry.getAttribute("tint"), tint = own.array.slice() as Uint8Array;
    const change = new Map(dyes.map(([from, to]) => [parseInt(from, 16), bytes(to)]));
    for (let i = 0; i < tint.length; i += 4) {
      const to = change.get((tint[i]! << 16) | (tint[i + 1]! << 8) | tint[i + 2]!);
      if (to) tint.set(to, i);
    }
    for (const [name, attribute] of Object.entries(this.geometry.attributes)) geometry.setAttribute(name, attribute);
    geometry.setIndex(this.geometry.index);
    geometry.setAttribute("tint", new THREE.BufferAttribute(tint, 4, true));
    this.dyed.set(key, geometry);
    return geometry;
  }
}

const bytes = (color: string) => [0, 2, 4].map((at) => parseInt(color.slice(at, at + 2), 16)) as [number, number, number];

function coat(materials: Materials, light: { value: THREE.Color }): THREE.Material {
  const material = airMaterial(materials.air, { value: 0 }, { body: light, inside: { value: 0 } });
  material.side = THREE.DoubleSide;
  return material;
}

/** The body of an infected: how it looks and what it plays. What it does is
 *  decided elsewhere; its feet only follow the metres that it really moves. */
export class Husk implements Caster {
  readonly beast = false;
  readonly group = new THREE.Group();
  readonly position = new THREE.Vector3();
  readonly parts: THREE.SkinnedMesh[] = [];
  readonly light = { value: new THREE.Color(1, 1, 1) };
  heading = 0;
  readonly tall: number;
  /** Metres per second at which it goes, and those of the clips at their own speed. */
  readonly pace: { walk: number; chase: number };
  private readonly gait: { walk: number; chase: number };
  /** What it does while it stands. */
  rest: Rest = "idle";
  /** Whether it hangs on to somebody, so that the clip goes round. */
  holding = false;
  /** How much that has loosened, from 0 to 1. */
  loose = 0;
  /** Where it looks, in the world, or null for wherever the clip does. */
  gaze: THREE.Vector3 | null = null;
  private stare = 0;
  /** Metres moved and radians turned since the last pose. */
  protected moved = 0;
  protected turned = 0;
  private once: { clip: Once; at: number } | null = null;
  private readonly acts = new Map<string, { action: THREE.AnimationAction; share: number; seconds: number }>();
  private readonly mixer: THREE.AnimationMixer;
  private readonly head: THREE.Object3D;
  private readonly neck: THREE.Object3D;
  private readonly hips: THREE.Object3D;
  private readonly hat: THREE.Object3D;
  private readonly watched = new THREE.Vector3();
  /** From ear to ear, as the bone of the hat has it. */
  private readonly brim = new THREE.Vector3(1, 0, 0);
  /** The way the face looks, as the bone of the head has it. */
  private readonly front = new THREE.Vector3(0, 0, 1);
  /** What the clips gave the bones that have been turned since. */
  private readonly given: [THREE.Object3D, THREE.Quaternion][] = [];
  private readonly shade = new THREE.Color();
  private phase = Math.random();
  private speed = 0;
  private fresh = true;

  constructor(mould: Mould, look: Look, clips: THREE.AnimationClip[], materials: Materials) {
    const { model, mesh } = mould.cast(look, materials, this.light);
    this.tall = mould.tall * look.tall;
    // Longer legs make longer steps; whoever is in a hurry makes more of them.
    this.gait = { walk: mould.pace.walk * look.tall, chase: mould.pace.chase * look.tall };
    this.pace = { walk: this.gait.walk * look.haste, chase: this.gait.chase * look.haste };
    this.head = model.getObjectByName("head")!;
    this.neck = model.getObjectByName("neck")!;
    this.hips = model.getObjectByName("hips")!;
    this.hat = model.getObjectByName("hat")!;
    model.updateMatrixWorld(true);
    this.front.applyQuaternion(this.head.getWorldQuaternion(TURN).invert());
    this.brim.applyQuaternion(this.hat.getWorldQuaternion(TURN).invert());
    this.given.push(...[this.neck, this.head, this.hat].map((bone): [THREE.Object3D, THREE.Quaternion] => [bone, bone.quaternion.clone()]));
    this.group.rotation.order = "YXZ";
    this.parts.push(mesh);

    this.mixer = new THREE.AnimationMixer(model);
    for (const clip of clips) {
      const action = this.mixer.clipAction(clip);
      action.timeScale = 0; // every moment is set by hand
      action.time = Math.random() * clip.duration;
      this.acts.set(clip.name, { action: action.play(), share: clip.name === "idle" ? 1 : 0, seconds: clip.duration });
    }
    this.group.add(model);
    this.group.name = mould.name;
  }

  /** Nothing of it is needed any more, but for what it shares. */
  dispose(): void {
    this.mixer.stopAllAction();
    for (const { material, skeleton } of this.parts) {
      (material as THREE.Material).dispose();
      skeleton.dispose();
    }
  }

  /** The middle of the head, where voices come from and eyes are. */
  get mouth(): THREE.Vector3 {
    const { position, heading } = this;
    return MOUTH.set(position.x - Math.sin(heading) * 0.12, position.y + this.tall * 0.88, position.z - Math.cos(heading) * 0.12);
  }

  /** Plays something once, over whatever else. */
  play(clip: Once): void {
    this.once = { clip, at: 0 };
    this.holding = false;
  }

  stop(): void {
    this.once = null;
    this.holding = false;
  }

  /** What is played once, and its moment. */
  get playing(): { clip: Once; at: number } | null {
    return this.once;
  }

  /** Lies there, as after a fall; with `jolt` the floor shakes it once more. */
  protected lay(jolt: boolean): void {
    this.once = { clip: "fall", at: jolt ? MOMENTS.fall.settles : MOMENTS.fall.end };
  }

  /** Puts it somewhere at once. */
  place(x: number, y: number, z: number, heading: number): void {
    this.position.set(x, y, z);
    this.heading = heading;
    this.stop();
    this.speed = this.moved = this.turned = 0;
    this.fresh = true;
  }

  /** The clock of what is played once goes on also where nobody sees it. */
  protected clock(dt: number): void {
    const { once } = this;
    if (!once) return;
    once.at += dt;
    const { hold, end } = { hold: null, ...MOMENTS[once.clip] } as { hold: readonly [number, number] | null; end: number };
    if (hold && this.holding && once.at > hold[1]) once.at -= hold[1] - hold[0];
    if (once.at < end) return;
    if (once.clip === "fall") once.at = end;
    else this.once = null;
  }

  /** @param seen whether anybody can see it move */
  protected pose(dt: number, climate: Climate, seen: boolean): void {
    const { position, group, acts, once, pace, gait, moved, turned } = this;
    this.moved = this.turned = 0;
    if (dt > 0) this.speed = damp(this.speed, moved / dt, 14, dt);
    if (moved || this.fresh) climate.at(position.x, position.y, position.z, this.shade);
    this.light.value.lerp(this.shade, this.fresh ? 1 : 1 - Math.exp(-6 * dt));
    if (!seen && !this.fresh) return;
    group.position.copy(position);
    const loose = this.holding ? this.loose : 0;
    group.rotation.y = this.heading + Math.PI;
    group.rotation.x = damp(group.rotation.x, -SLACK.lean * loose, 14, dt);

    const { speed } = this;
    const fast = smoothstep(speed, pace.walk * 1.7, pace.chase * 0.75);
    // To turn on the spot it takes a few small steps.
    const steps = dt > 0 && speed < 0.05 ? smoothstep(turned / dt, 0.25, 1.4) : 0;
    const going = once ? 0 : Math.max(smoothstep(speed, 0.03, pace.walk * 0.5), steps * 0.6);
    const stride = lerp(gait.walk * acts.get("walk")!.seconds, gait.chase * acts.get("chase")!.seconds, fast);
    this.phase = (this.phase + moved / stride + steps * dt * 0.7) % 1;
    const blend = this.fresh ? 1 : 1 - Math.exp(-dt * (once && once.clip !== "pregon" ? BLEND.sudden : BLEND.calm));
    let sum = 0;
    for (const [name, act] of acts) {
      const goal = once ? (name === once.clip ? 1 - SLACK.arms * loose : name === "idle" ? SLACK.arms * loose : 0) : name === "walk" ? going * (1 - fast) : name === "chase" ? going * fast : name === this.rest ? 1 - going : 0;
      act.share += (goal - act.share) * blend;
      if (act.share < 0.004) act.share = 0;
      sum += act.share;
    }
    for (const [name, { action, share, seconds }] of acts) {
      action.setEffectiveWeight(share / sum);
      if (name === "walk" || name === "chase") action.time = this.phase * seconds;
      else if (name === once?.clip) action.time = clamp(once.at, 0, seconds - 1e-3);
      else if (name === "idle" || name === "search") action.time = (action.time + dt) % seconds;
    }
    // The mixer leaves alone whatever its clips do not change.
    for (const [bone, was] of this.given) bone.quaternion.copy(was);
    this.mixer.update(0);
    group.updateMatrixWorld(true);
    this.look(dt);
    this.fresh = false;
  }

  /** What will never move again is posed only once. */
  protected still(climate: Climate, seen: boolean): void {
    if (this.fresh) this.pose(0, climate, seen);
  }

  /** Turns the face towards whom it looks at: the clips let it hang. */
  private look(dt: number): void {
    const { gaze, given, head, neck, hat, front } = this;
    for (const [bone, was] of given) was.copy(bone.quaternion);
    this.stare = damp(this.stare, gaze ? 1 : 0, gaze ? 8 : 5, dt);
    if (gaze) this.watched.copy(gaze);
    else if (this.stare < 0.01) return;
    for (const [bone, share] of [[neck, STARE.neck], [head, 1]] as const) {
      WAY.copy(this.watched).sub(head.getWorldPosition(FACE)).normalize();
      FACING.copy(front).applyQuaternion(head.getWorldQuaternion(TURN));
      const angle = FACING.angleTo(WAY);
      TURN.setFromUnitVectors(FACING, WAY);
      TURN.slerp(NONE, 1 - this.stare * share * Math.min(1, STARE.most / (angle || 1)));
      // The same turn, as the parent of the bone sees it.
      const parent = bone.parent!.getWorldQuaternion(PARENT);
      bone.quaternion.premultiply(parent).premultiply(TURN).premultiply(parent.invert());
      bone.updateMatrixWorld(true);
    }
    hat.rotateOnAxis(this.brim, -STARE.hat * this.stare);
    hat.updateMatrixWorld(true);
  }

  /** Where the head is drawn, for whoever holds on to it. */
  get face(): THREE.Vector3 {
    return this.head.getWorldPosition(FACE);
  }

  /** What a shot may meet, as it is drawn: the middle of the head, neck and hips. */
  get marks(): { head: THREE.Vector3; neck: THREE.Vector3; hips: THREE.Vector3 } {
    const { head, neck, hips } = MARKS;
    this.neck.getWorldPosition(neck);
    this.hips.getWorldPosition(hips);
    this.head.getWorldPosition(head).sub(neck).setLength(SKULL).add(this.head.getWorldPosition(FACE));
    return MARKS;
  }
}

/** Metres from where the head turns to its middle. */
const SKULL = 0.1;
const MARKS = { head: new THREE.Vector3(), neck: new THREE.Vector3(), hips: new THREE.Vector3() };
const MOUTH = new THREE.Vector3(), FACE = new THREE.Vector3(), WAY = new THREE.Vector3(), FACING = new THREE.Vector3();
const TURN = new THREE.Quaternion(), PARENT = new THREE.Quaternion(), NONE = new THREE.Quaternion();
