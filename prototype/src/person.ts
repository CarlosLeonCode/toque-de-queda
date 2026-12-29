import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { Role } from "./cast";
import type { Climate } from "./climate";
import { paint } from "./father";
import { airMaterial, type Materials } from "./materials";
import { type Point, type Route, STRIDE as POINTS } from "./routes";

/** What somebody in the street knows of it. */
export interface Around {
  /** The player: where he is, and how high his eyes are. */
  player: { x: number; y: number; z: number; eyes: number };
  people: readonly Person[];
  floor(x: number, z: number): number;
  /** Metres to the nearest wall or door. */
  room(x: number, z: number): number;
  time: number;
}

const { damp, clamp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const UP = new THREE.Vector3(0, 1, 0);

/** Seconds from one clip to the next. */
const FADE = 0.28;
/** How far a head turns aside, and up or down, in radians. */
const LOOK = 1.1, TIP = 0.4;
/** Metres within which somebody looks at the player, and turns to him. */
const NEAR = { look: 3.8, turn: 2.6 };
/** Radians past which looking takes more than the head. */
const ASIDE = 1;
/** Seconds that somebody stays with whoever greeted. */
const GREETED = 4.5;
/** Radians that a dog on his side is turned over, and how high his middle is then. */
const LYING = { roll: 1.42, up: 0.12 };
/** Radius of a body: the player stops this far plus his own from its middle. */
export const GIRTH = 0.2;
/** Between the middles of the player and of somebody who walks: he never comes closer by himself. */
const APART = 0.56;
/** What a walker keeps free around him: from walls, the player and others. */
const ROOM = 0.26, KEEP = 0.72;
/** Ways he tries to get past something, in radians: his right first, as anywhere in Bogotá. */
const FAN = [0, -0.35, 0.35, -0.7, 0.7, -1.05, 1.05, -1.4, 1.4];

/** Every solid of a model as one skinned shape, so that one draw is enough:
 *  what hangs on a bone moves with that bone alone. */
export function join(model: THREE.Object3D, wanted: (node: THREE.Mesh) => boolean): { geometry: THREE.BufferGeometry; skeleton: THREE.Skeleton } {
  model.updateMatrixWorld(true);
  const pieces: { mesh: THREE.Mesh; bone: number; matrix: THREE.Matrix4 }[] = [];
  let skeleton!: THREE.Skeleton;
  model.traverse((node) => node instanceof THREE.SkinnedMesh && (skeleton = node.skeleton));
  model.traverse((node) => {
    if (!(node instanceof THREE.Mesh) || !wanted(node)) return;
    if (node instanceof THREE.SkinnedMesh) return void pieces.push({ mesh: node, bone: -1, matrix: node.bindMatrix });
    let holder = node.parent;
    while (holder && !(holder instanceof THREE.Bone && skeleton.bones.includes(holder))) holder = holder.parent;
    if (!holder) return;
    const bone = skeleton.bones.indexOf(holder as THREE.Bone);
    const local = new THREE.Matrix4().copy(holder.matrixWorld).invert().multiply(node.matrixWorld);
    pieces.push({ mesh: node, bone, matrix: local.premultiply(new THREE.Matrix4().copy(skeleton.boneInverses[bone]!).invert()) });
  });
  const vertices = pieces.reduce((sum, { mesh }) => sum + mesh.geometry.getAttribute("position").count, 0);
  const position = new Float32Array(vertices * 3), normal = new Int8Array(vertices * 4), uv = new Float32Array(vertices * 2);
  const joints = new Uint8Array(vertices * 4), weights = new Float32Array(vertices * 4), corners: number[] = [];
  const point = new THREE.Vector3(), turn = new THREE.Matrix3();
  let at = 0;
  for (const { mesh, bone, matrix } of pieces) {
    const from = mesh.geometry.attributes, count = from.position!.count;
    turn.getNormalMatrix(matrix);
    for (let i = 0; i < count; i++) {
      const to = at + i;
      point.fromBufferAttribute(from.position!, i).applyMatrix4(matrix).toArray(position, to * 3);
      point.fromBufferAttribute(from.normal!, i).applyMatrix3(turn).normalize().multiplyScalar(127).toArray(normal, to * 4);
      uv.set([from.uv!.getX(i), from.uv!.getY(i)], to * 2);
      if (bone >= 0) [joints[to * 4], weights[to * 4]] = [bone, 1];
      else for (let k = 0; k < 4; k++) [joints[to * 4 + k], weights[to * 4 + k]] = [from.skinIndex!.getComponent(i, k), from.skinWeight!.getComponent(i, k)];
    }
    const index = mesh.geometry.index;
    for (let i = 0; i < (index?.count ?? count); i++) corners.push(at + (index ? index.getX(i) : i));
    at += count;
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(position, 3));
  geometry.setAttribute("normal", new THREE.BufferAttribute(normal, 4, true));
  geometry.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  geometry.setAttribute("skinIndex", new THREE.BufferAttribute(joints, 4));
  geometry.setAttribute("skinWeight", new THREE.BufferAttribute(weights, 4));
  geometry.setIndex(corners);
  return { geometry, skeleton };
}

/** Only the hips travel in these clips. Without the other tracks everybody
 *  keeps their own proportions, and there is a third of the work left.
 *  @param travel the bones that do, where there are more of them */
export function slim(clips: THREE.AnimationClip[], travel = /^hips\./): THREE.AnimationClip[] {
  for (const clip of clips) clip.tracks = clip.tracks.filter(({ name }) => name.endsWith(".quaternion") || (name.endsWith(".position") && travel.test(name)));
  return clips;
}

/** Somebody in the street: their body, what it plays, and where their eyes go. */
export abstract class Person {
  readonly group = new THREE.Group();
  readonly position = new THREE.Vector3();
  /** All that is drawn of them, for whoever draws their shadow too. */
  readonly parts: THREE.SkinnedMesh[] = [];
  readonly light = { value: new THREE.Color(1, 1, 1) };
  private readonly shade = new THREE.Color(1, 1, 1);
  readonly beast: boolean;
  /** Metres from the floor to the top of the head, and around the middle. */
  readonly tall: number;
  radius = GIRTH;
  heading = 0;
  /** Metres per second right now. */
  speed = 0;
  /** On his side, on the ground. */
  lies = false;
  /** Seconds since the last update, for those far away. */
  due = 0;
  /** Seconds that the player still has their attention. */
  protected attention = 0;
  protected clip = "idle";
  protected readonly pace: number;
  private gesture: { clip: string; left: number } | null = null;
  private readonly stride: number;
  private readonly acts = new Map<string, { action: THREE.AnimationAction; share: number }>();
  private readonly mixer: THREE.AnimationMixer;
  private readonly bones: Record<string, THREE.Bone> = {};
  private readonly rest = [new THREE.Quaternion(), new THREE.Quaternion()];
  private phase = Math.random();
  private moving = 0;
  /** How much they step on the spot, to turn round. */
  private stepping = 0;
  private look = 0;
  private tip = 0;
  private said = 0;
  private fresh = true;

  constructor(
    readonly role: Role,
    gltf: GLTF,
    clips: THREE.AnimationClip[],
    materials: Materials,
    /** 1 in a building, 0 under the sky. */
    inside: 0 | 1 = 0,
  ) {
    const model = gltf.scene;
    this.beast = role.beast ?? false;
    let old!: THREE.MeshStandardMaterial;
    let told = 0;
    model.traverse((node) => {
      if (node instanceof THREE.Mesh) old = node.material as THREE.MeshStandardMaterial;
      if (node instanceof THREE.Bone) this.bones[node.name] = node;
      told ||= (node.userData.walk_speed as number | undefined) ?? 0;
    });
    this.pace = told || 1.2;
    const material = airMaterial(materials.air, { value: 0 }, { body: this.light, inside: { value: inside } });
    material.side = THREE.DoubleSide;
    for (const wanted of this.dressed()) {
      const { geometry, skeleton } = join(model, wanted);
      paint(geometry, old.map!);
      const mesh = new THREE.SkinnedMesh(geometry, material);
      mesh.bind(skeleton, new THREE.Matrix4());
      mesh.receiveShadow = true;
      mesh.frustumCulled = false; // the crowd knows who is in view
      this.parts.push(mesh);
    }
    const drawn: THREE.Object3D[] = [];
    model.traverse((node) => node instanceof THREE.Mesh && drawn.push(node));
    for (const mesh of drawn) mesh.removeFromParent();
    old.map!.dispose();
    old.dispose();
    this.parts[0]!.geometry.computeBoundingBox();
    this.tall = this.parts[0]!.geometry.boundingBox!.max.y * (model.children[0]?.scale.y ?? 1);

    this.mixer = new THREE.AnimationMixer(model);
    for (const clip of clips) {
      const action = this.mixer.clipAction(clip);
      if (clip.name === "walk") action.timeScale = 0; // the ground sets it instead
      else action.time = this.phase * clip.duration; // nobody breathes in step
      this.acts.set(clip.name, { action: action.play(), share: 0 });
    }
    this.stride = this.pace * this.acts.get("walk")!.action.getClip().duration;
    this.group.add(model, ...this.parts);
    this.group.name = role.file;
  }

  /** The meshes that go into each shape that is drawn. */
  protected dressed(): ((node: THREE.Mesh) => boolean)[] {
    return [(node) => !node.userData.hidden];
  }

  /** Where one looks for them to greet them: the chest. */
  get x(): number {
    return this.position.x;
  }
  get y(): number {
    return this.position.y + this.tall * 0.72;
  }
  get z(): number {
    return this.position.z;
  }
  get words(): string {
    return this.role.words;
  }

  /** Answers a greeting. Returns what is said. */
  greet(): string {
    const { lines, name } = this.role;
    this.attention = GREETED;
    this.answer(this.said);
    const line = lines[this.said++ % lines.length]!;
    return name ? `${name}: ${line}` : line;
  }

  protected answer(before: number): void {
    this.play(before ? "talk" : "wave", 2);
  }

  /** Plays a clip once, over whatever else they do. */
  protected play(clip: string, seconds: number): void {
    const act = this.acts.get(clip);
    if (!act) return;
    if (this.gesture?.clip !== clip) act.action.time = 0;
    this.gesture = { clip, left: seconds };
  }

  /** Does something once that the story asks for. */
  act(clip: string, seconds: number): void {
    this.play(clip, seconds);
  }

  protected get busy(): boolean {
    return this.gesture !== null;
  }

  /** Moment of a clip, from 0 to 1. */
  protected moment(clip: string): number {
    const { action } = this.acts.get(clip)!;
    return action.time / action.getClip().duration;
  }

  /** What they do next. Sets the speed and the heading, never the place. */
  protected abstract decide(dt: number, around: Around): void;

  /** @param seen whether anybody can see them move */
  update(dt: number, around: Around, climate: Climate, seen: boolean): void {
    this.attention = Math.max(0, this.attention - dt);
    this.stepping = 0;
    this.decide(dt, around);
    this.travel(dt, around);
    const { position } = this;
    if (this.fresh || this.speed > 0.05 || climate.inside) climate.at(position.x, position.y, position.z, this.shade);
    this.light.value.lerp(this.shade, this.fresh ? 1 : 1 - Math.exp(-6 * dt));
    if (seen) this.pose(dt, around);
    this.fresh = false;
  }

  /** Puts them somewhere at once. */
  place(x: number, z: number, heading: number, floor: number): void {
    this.position.set(x, floor, z);
    this.heading = heading;
    this.speed = 0;
    this.fresh = true;
  }

  /** The way to the player, as a heading, and the metres to him. */
  protected toward({ player }: Around): { way: number; away: number } {
    const dx = player.x - this.position.x, dz = player.z - this.position.z;
    const level = Math.abs(player.y - this.position.y) < 1.2;
    return { way: Math.atan2(-dx, -dz), away: level ? Math.hypot(dx, dz) : Infinity };
  }

  /** Turns to a heading. On the spot that takes a few small steps. */
  protected turn(way: number, dt: number, rate = 2.6): void {
    const gap = wrap(way - this.heading);
    const step = clamp(gap * (1 - Math.exp(-6 * dt)), -rate * dt, rate * dt);
    this.heading += step;
    if (dt > 0) this.stepping = smoothstep(Math.abs(step) / dt, 0.3, 1.6);
  }

  /** Forward, unless that is into a wall or the player. */
  private travel(dt: number, { player, room, floor }: Around): void {
    const { position, heading } = this;
    if (this.speed > 0.01) {
      const x = position.x - Math.sin(heading) * this.speed * dt, z = position.z - Math.cos(heading) * this.speed * dt;
      const away = Math.hypot(x - player.x, z - player.z), before = Math.hypot(position.x - player.x, position.z - player.z);
      const meets = away < APART && away < before && Math.abs(player.y - position.y) < 1.6;
      if (meets || (room(x, z) < ROOM - 0.06 && room(x, z) < room(position.x, position.z))) this.speed = 0;
      else {
        position.x = x;
        position.z = z;
      }
    }
    position.y = damp(position.y, floor(position.x, position.z), 14, dt);
  }

  private pose(dt: number, { player }: Around): void {
    const { group, position, acts, bones, rest } = this;
    group.position.copy(position);
    group.rotation.set(0, this.heading + Math.PI, this.lies ? LYING.roll : 0, "YXZ");
    if (this.lies) group.position.y += LYING.up;

    if (this.gesture && (this.gesture.left -= dt) <= 0) this.gesture = null;
    const clip = this.gesture?.clip ?? this.clip;
    let sum = 0;
    for (const [name, act] of acts) {
      if (name === "walk") continue;
      act.share = clamp(act.share + (name === clip ? dt : -dt) / FADE, 0, 1);
      sum += act.share;
    }
    // Whole strides even when slow, as the father does: half a stride drags its feet.
    this.moving = damp(this.moving, Math.max(smoothstep(this.speed / this.pace, 0.05, 0.4), this.speed > 0.05 ? 0 : this.stepping * 0.5), 12, dt);
    const { moving, stride } = this;
    this.phase = (this.phase + (this.speed * dt) / Math.max(stride * moving, stride * 0.5) + (this.speed > 0.05 ? 0 : this.stepping * dt)) % 1;
    for (const [name, { action, share }] of acts) {
      if (name === "walk") {
        action.setEffectiveWeight(moving);
        action.time = this.phase * action.getClip().duration;
      } else action.setEffectiveWeight(sum ? (share / sum) * (1 - moving) : 0);
    }
    // The mixer skips bones whose clip has not changed, so undo the gaze first.
    const neck = bones.neck!, head = bones.head!;
    if (!this.fresh) [neck, head].forEach((bone, i) => bone.quaternion.copy(rest[i]!));
    this.mixer.update(dt);
    [neck, head].forEach((bone, i) => rest[i]!.copy(bone.quaternion));

    const dx = player.x - position.x, dz = player.z - position.z, away = Math.hypot(dx, dz);
    const aside = wrap(Math.atan2(-dx, -dz) - this.heading);
    const cares = Math.abs(player.y - position.y) < 1.2 && away < (this.attention ? 6 : NEAR.look) && Math.abs(aside) < 2;
    this.look = damp(this.look, cares ? clamp(aside, -LOOK, LOOK) : 0, 5, dt);
    this.tip = damp(this.tip, cares ? clamp(Math.atan2(player.eyes - position.y - this.tall * 0.92, Math.max(away, 0.4)), -TIP, TIP) : 0, 5, dt);
    if (Math.abs(this.look) + Math.abs(this.tip) > 0.01) {
      this.gaze(neck, 0.4);
      this.gaze(head, 0.6);
    }
    group.updateMatrixWorld(true);
  }

  /** Turns a bone by a share of the gaze, about axes of the world: the neck of a
   *  dog does not stand upright. */
  private gaze(bone: THREE.Bone, share: number): void {
    const { heading } = this;
    AXIS.set(Math.cos(heading), 0, -Math.sin(heading));
    TURN.setFromAxisAngle(AXIS, this.tip * share).premultiply(SIDE.setFromAxisAngle(UP, this.look * share));
    bone.parent!.getWorldQuaternion(PARENT);
    bone.quaternion.premultiply(PARENT).premultiply(TURN).premultiply(PARENT.invert());
  }
}

const AXIS = new THREE.Vector3();
const TURN = new THREE.Quaternion(), SIDE = new THREE.Quaternion(), PARENT = new THREE.Quaternion();

/** Somebody with a place of their own, alone or in a talk. */
export class Stander extends Person {
  private home = 0;
  /** The heading they are turning to, until they get there. */
  private goal: number | null = null;
  private aside = 0;
  private alone = 0;
  private hailed = false;

  override place(x: number, z: number, heading: number, floor: number): void {
    super.place(x, z, heading, floor);
    this.home = heading;
  }

  protected decide(dt: number, around: Around): void {
    const { chat, hail } = this.role;
    const { way, away } = this.toward(around);
    if (chat !== undefined) this.clip = Math.floor(around.time / 5.2) % 2 === chat ? "talk" : "idle";
    // Turns round for whoever stays behind them, and back once he has gone.
    // A talk is not left for somebody who only walks past.
    const off = Math.abs(wrap(way - this.heading));
    const near = away < NEAR.turn && chat === undefined;
    this.aside = near && off > ASIDE ? this.aside + dt : 0;
    this.alone = away < NEAR.look ? 0 : this.alone + dt;
    if ((this.attention && off > 0.25) || this.aside > 0.5) this.goal = way;
    else if (this.alone > 2.5 || (chat !== undefined && !this.attention)) this.goal = this.home;
    if (this.goal !== null) {
      this.turn(this.goal, dt);
      if (Math.abs(wrap(this.goal - this.heading)) < 0.05) this.goal = null;
    }
    if (away > (hail ?? 0) + 4) this.hailed = false;
    if (hail && away < hail && !this.hailed && off < 1.2) {
      this.hailed = true;
      this.play("wave", 2);
    }
  }
}

/** A dog who stays where he is put. */
export class Pet extends Person {
  rests: "sit" | "wag" = "wag";

  protected decide(): void {
    this.clip = this.lies ? "idle" : this.rests;
  }
}

/** Metres per second of a girl who runs to hide, and seconds that she may be stuck. */
const RUNS = 2.7, STUCK = 1.2;

/** A girl with a skipping rope. */
export class Skipper extends Person {
  private readonly rope: THREE.SkinnedMesh;
  /** The rope on the floor, where she let go of it. */
  private readonly dropped: THREE.SkinnedMesh;
  private skipping = true;
  /** Seconds since she stopped. */
  private idle = 0;
  private home = 0;
  private hailed = false;
  /** Where she looked when she let go of the rope. */
  private laid = 0;
  /** Where the story has sent her: the rest of her way, and how she stays there. */
  private sent: { way: Point[]; end: Point; heading: number; crouches: boolean; was: Point; stuck: number } | null = null;

  constructor(...given: ConstructorParameters<typeof Person>) {
    super(...given);
    this.rope = this.parts[1]!;
    // Laid flat, as a copy with one bone of its own, so that it needs no other shader.
    const flat = this.rope.geometry.clone().rotateX(-Math.PI / 2);
    flat.computeBoundingBox();
    const { min, max } = flat.boundingBox!;
    flat.translate(0, -min.y, -(min.z + max.z) / 2);
    flat.setAttribute("skinIndex", new THREE.BufferAttribute(new Uint8Array(flat.getAttribute("position").count * 4), 4));
    flat.setAttribute("skinWeight", new THREE.BufferAttribute(new Uint8Array(flat.getAttribute("position").count * 4).map((_, i) => (i % 4 ? 0 : 1)), 4));
    this.dropped = new THREE.SkinnedMesh(flat, this.rope.material);
    const bone = new THREE.Bone();
    this.dropped.add(bone);
    this.dropped.bind(new THREE.Skeleton([bone], [new THREE.Matrix4()]), new THREE.Matrix4());
    this.dropped.receiveShadow = true;
    this.dropped.frustumCulled = false;
    this.group.add(this.dropped);
    this.hold(true);
  }

  protected override dressed(): ((node: THREE.Mesh) => boolean)[] {
    // Both hands are for the rope, so the pinwheel stays at home.
    return [(node) => /^(lucia_mesh|ojos_abiertos|cara_sonrisa)$/.test(node.name), (node) => node.name === "cuerda"];
  }

  override place(x: number, z: number, heading: number, floor: number): void {
    super.place(x, z, heading, floor);
    this.home = heading;
  }

  protected override answer(before: number): void {
    this.idle = 0;
    super.answer(before);
  }

  /** Runs somewhere, without her rope, and stays there. */
  send(way: readonly Point[], heading: number, crouches: boolean): void {
    if (!way.length) return;
    this.sent = { way: [...way], end: way[way.length - 1]!, heading, crouches, was: [this.position.x, this.position.z], stuck: 0 };
    this.skipping = this.rope.visible = this.dropped.visible = false;
    this.radius = GIRTH;
  }

  /** She is where she has been sent. */
  get settled(): boolean {
    return this.sent !== null && !this.sent.way.length;
  }

  private run(dt: number, { floor }: Around): void {
    const { position, sent } = this, { way, end, heading, crouches } = sent!;
    while (way.length && Math.hypot(way[0]![0] - position.x, way[0]![1] - position.z) < 0.3) way.shift();
    this.clip = way.length || !crouches ? "idle" : "crouch_idle";
    if (!way.length) {
      this.speed = 0;
      return this.turn(heading, dt, 5);
    }
    const course = Math.atan2(position.x - way[0]![0], position.z - way[0]![1]);
    this.turn(course, dt, 9);
    this.speed = damp(this.speed, RUNS * smoothstep(1.5 - Math.abs(wrap(course - this.heading)), 0, 0.8), 8, dt);
    const { x, z } = position, gone = Math.hypot(x - sent!.was[0], z - sent!.was[1]);
    sent!.was = [x, z];
    sent!.stuck = gone < 0.3 * dt ? sent!.stuck + dt : 0;
    if (sent!.stuck < STUCK) return;
    way.length = 0;
    super.place(end[0], end[1], heading, floor(...end));
  }

  protected decide(dt: number, around: Around): void {
    if (this.sent) return this.run(dt, around);
    const { way, away } = this.toward(around);
    const hail = this.role.hail!;
    if (away > hail + 3.5) this.hailed = false;
    const wants = (away < hail && !this.hailed) || this.attention > 0;
    if (this.skipping) {
      this.turn(this.home, dt);
      const moment = this.moment("jump_rope");
      // Only just after a jump, with the rope before her feet and both on the floor.
      if (wants && moment > 0.22 && moment < 0.4) this.hold(false);
      return;
    }
    this.idle += dt;
    if (away < hail + 2) this.turn(way, dt, 4);
    if (!this.hailed && !this.busy && Math.abs(wrap(way - this.heading)) < 0.5) {
      this.hailed = true;
      if (away < hail + 1) this.play("wave", 2.4);
    }
    // Back to it once he has seen her, if he leaves her the room.
    if (this.idle > (away > hail + 2 ? 3 : 9) && away > 1.4 && !this.attention) {
      this.home = away < hail + 2 ? way : this.home;
      this.hold(true);
    }
  }

  private hold(rope: boolean): void {
    this.skipping = rope;
    this.idle = 0;
    this.clip = rope ? "jump_rope" : "idle";
    this.rope.visible = rope;
    this.dropped.visible = !rope;
    this.radius = rope ? 0.42 : GIRTH;
    this.laid = this.heading;
  }

  override update(dt: number, around: Around, climate: Climate, seen: boolean): void {
    super.update(dt, around, climate, seen);
    if (!this.dropped.visible) return;
    // It lies in the street, not under her: her group turns, so this turns back.
    const off = this.laid - this.heading;
    this.dropped.rotation.y = off;
    this.dropped.position.set(Math.sin(off) * 0.42, 0.012, Math.cos(off) * 0.42);
    this.dropped.updateMatrixWorld(true);
  }
}

/** Somebody on their way, or a dog on its round. */
export class Walker extends Person {
  private at = 0;
  private sense = 1;
  private waiting = 0;
  private stuck = 0;
  /** The stop that was made last, not to be made again at once. */
  private left = -1;

  constructor(role: Role, gltf: GLTF, clips: THREE.AnimationClip[], materials: Materials, private readonly route: Route, start: number) {
    super(role, gltf, clips, materials);
    this.at = Math.floor(start * (route.x.length - 1));
    if (this.beast) this.radius = 0.27;
  }

  /** Begins at its point of the route, or at the next one that is far from the player. */
  begin(floor: (x: number, z: number) => number, player: { x: number; z: number }): void {
    const { route } = this, count = route.x.length;
    for (let i = 0; i < count && Math.hypot(route.x[this.at]! - player.x, route.z[this.at]! - player.z) < 3; i += 5) this.at = (this.at + 5) % count;
    const next = Math.min(count - 1, this.at + 2), x = route.x[this.at]!, z = route.z[this.at]!;
    this.place(x, z, Math.atan2(x - route.x[next]!, z - route.z[next]!), floor(x, z));
  }

  protected decide(dt: number, around: Around): void {
    const { way, away } = this.toward(around);
    let goal = 0;
    if (this.waiting > 0 || this.attention > 0) {
      this.waiting -= dt;
      const off = Math.abs(wrap(way - this.heading));
      if (this.attention && off > 0.3 && away > 0.4) this.turn(way, dt);
      if (this.beast) this.lounge(dt, way, away, off);
    } else {
      this.clip = "idle";
      const course = this.steer(around);
      if (course === null) this.block(dt);
      else {
        this.stuck = 0;
        const gap = Math.abs(wrap(course - this.heading));
        goal = this.pace * smoothstep(1.3 - gap, 0, 0.9);
        this.turn(course, dt, 3.4);
      }
    }
    // Two steps to get going, one to stop.
    this.speed = goal > this.speed ? Math.min(goal, this.speed + this.pace * 1.7 * dt) : Math.max(goal, this.speed - this.pace * 3 * dt);
  }

  /** What a dog does where it stays: sits, and gets up for a friend. */
  private lounge(dt: number, way: number, away: number, off: number): void {
    if (away > 2.4) this.clip = this.waiting > 4 ? "sit" : "idle";
    else {
      this.clip = "wag";
      if (off > 0.7) this.turn(way, dt, 2.2);
      this.waiting = Math.max(this.waiting, 2);
    }
  }

  protected override answer(): void {
    if (this.beast) this.clip = "wag";
    else this.play(Math.random() < 0.5 ? "wave" : "talk", 2);
  }

  /** The heading of the next bit of the way, around whoever is on it; null where nobody gets past. */
  private steer(around: Around): number | null {
    const { route, position } = this, last = route.x.length - 1;
    const gap = () => Math.hypot(route.x[this.at]! - position.x, route.z[this.at]! - position.z);
    if (Math.abs(this.at - this.left) > 10) this.left = -1;
    for (let i = 0; i < 12 && gap() < 0.7; i++) {
      const wait = route.stops.get(this.at);
      if (wait && this.left !== this.at) {
        if (gap() > 0.35) break;
        this.left = this.at;
        this.waiting = wait * (0.8 + Math.random() * 0.6);
        break;
      }
      const next = this.at + this.sense;
      if (next >= 0 && next <= last) this.at = next;
      else if (route.round) this.at = 0;
      else {
        this.sense = -this.sense;
        break;
      }
    }
    if (gap() > 6 * POINTS + 4) this.join();
    // Never aims at a point somebody stands on, or he would walk in circles around them.
    for (let i = 0; i < 10 && this.taken(this.at, around); i++) {
      const next = this.at + this.sense;
      if (next < 0 || next > last) break;
      this.at = next;
    }
    const wish = Math.atan2(position.x - route.x[this.at]!, position.z - route.z[this.at]!);
    for (const off of FAN) if (this.free(wish + off, around)) return wish + off;
    return null;
  }

  private taken(at: number, { player, people }: Around): boolean {
    const x = this.route.x[at]!, z = this.route.z[at]!;
    const on = (other: { x: number; z: number }) => Math.hypot(other.x - x, other.z - z) < KEEP + 0.1;
    return on(player) || people.some((other) => other !== this && other.speed < 0.05 && on(other.position));
  }

  /** Back to the nearest point of the way, after somebody has kept them off it. */
  private join(): void {
    const { route, position } = this;
    let least = Infinity;
    route.x.forEach((x, i) => {
      const gap = Math.hypot(x - position.x, route.z[i]! - position.z);
      if (gap < least) [least, this.at] = [gap, i];
    });
  }

  /** Whether the next steps that way are clear. */
  private free(way: number, { room, player, people }: Around): boolean {
    const { x, z, y } = this.position;
    const sin = -Math.sin(way), cos = -Math.cos(way);
    const now = room(x, z);
    for (let t = 0.2; t < 0.8; t += 0.2) {
      const here = room(x + sin * t, z + cos * t);
      if (here < ROOM && here < now + 0.02) return false;
    }
    const clear = (ox: number, oz: number, keep: number) => {
      const before = Math.hypot(ox - x, oz - z);
      if (before > 1.6 + keep) return true;
      for (let t = 0.25; t < 1.3; t += 0.25) {
        const gap = Math.hypot(x + sin * t - ox, z + cos * t - oz);
        if (gap < keep && gap < before + t * 0.3) return false;
      }
      return true;
    };
    if (Math.abs(player.y - y) < 1.6 && !clear(player.x, player.z, KEEP)) return false;
    for (const other of people) if (other !== this && !clear(other.position.x, other.position.z, KEEP - GIRTH + other.radius)) return false;
    return true;
  }

  /** Nobody pushes: they wait a little, and then turn back. */
  private block(dt: number): void {
    this.stuck += dt;
    if (this.stuck < 3.5) return;
    this.stuck = 0;
    this.sense = -this.sense;
    const { route } = this, count = route.x.length;
    const back = this.at + this.sense * 6;
    this.at = route.round ? (back + count) % count : clamp(back, 0, count - 1);
  }
}
