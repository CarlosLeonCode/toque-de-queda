import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Loader } from "../files";
import type { Materials } from "../materials";
import { type Around, Person, slim } from "../person";
import type { Player } from "../player";
import type { Stage } from "../stage";
import type { Burden } from "./burden";

/** Metres within which she takes his hand again, and past which she stays behind. */
const HAND = { takes: 2.3, lets: 4.2, reach: 1.15 };
/** Where she walks: to his left, and a little behind. */
const BESIDE = { left: 0.62, back: 0.12, near: 1.7 };
/** Metres per second, and how soon they stop before a place. */
const PACE = { lucia: 2.9, madre: 1.25 }, SOON = 2.6;
/** Metres between two points of his way that they follow, and how near counts. */
const CRUMB = 0.35, THERE = 0.3;
/** Metres that the mother stays behind him; past the second she is nearer again as
 *  soon as nobody looks, and this near. */
const BEHIND = { stays: 1.5, lost: 15, back: 9 };

const { damp, clamp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** Somebody who goes where he went. */
class Follower extends Person {
  /** Where to go right now, and the way to look there; or stay. */
  goal: { x: number; z: number } | null = null;
  looks: number | null = null;
  /** The points of his way that are still before them. */
  readonly trail: THREE.Vector3[] = [];
  /** What they do while they stand. */
  rests = "idle";
  most = 1;
  limps = false;
  private walked = 0;
  private readonly joints: { bone: THREE.Bone; child: THREE.Object3D; rest: THREE.Quaternion }[] = [];
  /** Where her right hand goes, and how far it is there. */
  readonly hand = { at: new THREE.Vector3(), share: 0 };

  protected override dressed(): ((node: THREE.Mesh) => boolean)[] {
    return [(node) => /^(lucia_mesh|ojos_abiertos|cara_neutral|madre_mesh)$/.test(node.name)];
  }

  /** Finds the bones of the right arm. */
  jointed(): this {
    for (const [name, next] of [["upper_armr", "forearmr"], ["forearmr", "handr"]] as const) {
      const bone = this.group.getObjectByName(name) as THREE.Bone, child = this.group.getObjectByName(next)!;
      this.joints.push({ bone, child, rest: bone.quaternion.clone() });
    }
    return this;
  }

  protected decide(dt: number): void {
    this.clip = this.rests;
    const { goal, position } = this;
    let speed = 0;
    if (goal) {
      const dx = goal.x - position.x, dz = goal.z - position.z, away = Math.hypot(dx, dz);
      if (away > 0.12) {
        const way = Math.atan2(-dx, -dz);
        this.turn(way, dt, 7);
        speed = Math.min(this.most, (away + this.trail.length * CRUMB) * SOON) * smoothstep(1.5 - Math.abs(wrap(way - this.heading)), 0, 0.8);
      } else if (this.looks !== null) this.turn(this.looks, dt, 4);
    } else if (this.looks !== null) this.turn(this.looks, dt, 4);
    // One leg does not carry her: every second step is a short one.
    this.walked += this.speed * dt;
    if (this.limps) speed *= 1 + 0.42 * Math.sin((this.walked / 0.62) * Math.PI);
    this.speed = damp(this.speed, speed, 9, dt);
  }

  override update(...given: Parameters<Person["update"]>): void {
    // The mixer only writes what has changed: first the arm goes back to its clip.
    for (const { bone, rest } of this.joints) bone.quaternion.copy(rest);
    super.update(...given);
    for (const { bone, rest } of this.joints) rest.copy(bone.quaternion);
    if (this.hand.share <= 0.01) return;
    for (const { bone, child } of this.joints) {
      bone.getWorldPosition(FROM);
      child.getWorldPosition(TO).sub(FROM).normalize();
      TURN.setFromUnitVectors(TO, FROM.subVectors(this.hand.at, FROM).normalize());
      TURN.slerp(STILL, 1 - this.hand.share);
      bone.parent!.getWorldQuaternion(PARENT);
      bone.quaternion.premultiply(PARENT).premultiply(TURN).premultiply(PARENT.invert());
      bone.updateWorldMatrix(false, true);
    }
  }
}

interface Parts {
  player: Player;
  stage: Stage;
  materials: Materials;
  camera: THREE.Camera;
  burden: Burden;
}

/** Lucía, out of her suitcase, and the mother, who cannot walk fast any more. */
export class Family {
  lucia: Follower | null = null;
  private madre: Follower | null = null;
  private loading = false;
  private readonly crumb = new THREE.Vector3(Infinity);
  private readonly around: Around;
  /** They are there; and she has his hand. */
  shown = false;
  led = false;
  /** They stay where they have been put. */
  settled = false;

  constructor(private readonly parts: Parts) {
    this.around = { player: { x: 0, y: 0, z: 0, eyes: 0 }, people: [], floor: () => 0, room: () => 1, time: 0 };
  }

  get ready(): boolean {
    return this.madre !== null;
  }

  async load(name: string): Promise<void> {
    if (this.loading || this.ready) return;
    this.loading = true;
    const { stage, materials } = this.parts, loader = new Loader();
    const bring = (file: string): Promise<GLTF> => loader.bring(file);
    try {
      const girl = await bring("lucia"), mother = await bring("madre"), moves = await bring("vecinos_clips"), more = await bring("gente_clips");
      const { inside } = stage.climateOf(name), only = (clips: THREE.AnimationClip[], names: RegExp) => slim(clips.filter((clip) => names.test(clip.name)));
      const lucia = new Follower({ file: "lucia", words: "", lines: [] }, girl, only(girl.animations, /^(idle|walk|crouch_idle)$/), materials, inside).jointed();
      const madre = new Follower({ file: "madre", words: "", lines: [] }, mother, only([...moves.animations, ...more.animations], /^(idle|walk|cold)$/), materials, inside);
      pale(lucia.parts[0]!.geometry);
      Object.assign(lucia, { most: PACE.lucia });
      Object.assign(madre, { most: PACE.madre, limps: true });
      Object.assign(this, { lucia, madre });
    } catch (error) {
      console.warn("They are not there yet", error);
      setTimeout(() => void this.load(name), 3000);
    }
    this.loading = false;
  }

  /** Both beside him, or each where they are told, with the way they look. */
  gather(level: string, places?: { lucia: readonly [x: number, z: number, looks: number]; madre: readonly [x: number, z: number, looks: number] }): void {
    const { lucia, madre, parts: { player, stage } } = this;
    if (!lucia || !madre) return;
    const { x, y, z } = player.position, home = stage.get(level)!.solid, way = this.way;
    const at = places ?? { lucia: [x - Math.cos(way) * BESIDE.left, z + Math.sin(way) * BESIDE.left, way] as const, madre: [x + Math.sin(way) * 1.6, z + Math.cos(way) * 1.6, way] as const };
    for (const [one, [px, pz, looks]] of [[lucia, at.lucia], [madre, at.madre]] as const) {
      if (one.group.parent !== home) home.add(one.group);
      const free = this.free(px, pz, y);
      one.place(free ? px : x, free ? pz : z, looks, free ?? y);
      Object.assign(one, { goal: null, looks, rests: "idle" });
      one.trail.length = 0;
      one.group.visible = true;
    }
    this.crumb.copy(player.position);
    this.settled = places !== undefined;
    this.shown = true;
    this.led = !this.settled;
  }

  hide(): void {
    for (const one of [this.lucia, this.madre]) if (one) one.group.visible = false;
    this.shown = this.led = false;
  }

  /** Where he looks with his body, or his eyes. */
  private get way(): number {
    return this.parts.burden.facing ?? this.parts.player.yaw;
  }

  /** The floor there, if somebody fits on it. */
  private free(x: number, z: number, y: number): number | null {
    const ground = this.parts.stage.ground(x, y, z), floor = ground.floor(x, z);
    return Math.abs(floor - y) < 0.6 && ground.clearance(x, z, "crouch", floor + 0.01) >= 0.2 ? floor : null;
  }

  /** Metres from her to him. */
  get away(): number {
    const { lucia, parts: { player: { position } } } = this;
    return !lucia || Math.abs(position.y - lucia.position.y) > 2.4 ? Infinity : Math.hypot(position.x - lucia.position.x, position.z - lucia.position.z);
  }

  /** She walks at his hand. */
  get holds(): boolean {
    return this.shown && this.led && !this.settled && this.away < HAND.lets;
  }

  update(dt: number, level: string): void {
    const { lucia, madre, parts: { player, stage, camera, burden }, around } = this, { led } = burden;
    if (!this.shown || !lucia || !madre) return void (led.share = 0);
    const { position } = player, { x, y, z } = position, { away } = this;
    if (dt > 0) {
      this.led = !this.settled && away < (this.led ? HAND.lets : HAND.takes);
      if (this.crumb.distanceTo(position) > CRUMB) {
        this.crumb.copy(position);
        for (const one of [lucia, madre]) one.trail.push(position.clone());
      }
      if (!this.settled) {
        this.beside(lucia, away);
        this.after(madre, camera);
      }
    }
    const climate = stage.climateOf(level);
    for (const one of [lucia, madre]) {
      around.player = { x, y, z, eyes: y + player.eye };
      around.floor = (px, pz) => stage.ground(px, one.position.y, pz).floor(px, pz);
      one.update(dt, around, climate, true);
    }
    // Their hands meet between them.
    const joined = this.holds && away < HAND.reach && !player.held;
    led.share = clamp(led.share + (joined ? dt : -dt) / 0.35, 0, 1);
    led.hand.set((x + lucia.position.x) / 2, lucia.position.y + lucia.tall * 0.6, (z + lucia.position.z) / 2);
    lucia.hand.at.copy(led.hand);
    lucia.hand.share = burden.seen ? led.share : led.share * 0.9;
  }

  private beside(one: Follower, away: number): void {
    const { player: { position: { x, y, z } } } = this.parts, { trail } = one, way = this.way;
    if (!this.led) {
      one.goal = null;
      return;
    }
    const px = x - Math.cos(way) * BESIDE.left + Math.sin(way) * BESIDE.back, pz = z + Math.sin(way) * BESIDE.left + Math.cos(way) * BESIDE.back;
    if (away < BESIDE.near && this.free(px, pz, y) !== null) {
      trail.length = 0;
      one.goal = { x: px, z: pz };
      one.looks = way;
      return;
    }
    follow(one, 0.75);
    one.looks = null;
  }

  private after(one: Follower, camera: THREE.Camera): void {
    const { trail } = one;
    if (trail.length * CRUMB > BEHIND.lost) {
      const at = trail.length - Math.round(BEHIND.back / CRUMB), to = trail[at]!;
      const hidden = (spot: THREE.Vector3) => camera.getWorldDirection(TO).dot(FROM.subVectors(spot, camera.position).setY(0).normalize()) < 0.2;
      if (hidden(to) && hidden(one.position)) {
        one.place(to.x, to.z, one.heading, to.y);
        trail.splice(0, at + 1);
      }
    }
    follow(one, BEHIND.stays);
  }
}

/** Along his way, until so many metres of it are left. */
function follow(one: Follower, stays: number): void {
  const { trail, position } = one;
  while (trail.length > 1 && Math.hypot(trail[0]!.x - position.x, trail[0]!.z - position.z) < THERE) trail.shift();
  one.goal = trail.length * CRUMB > stays ? { x: trail[0]!.x, z: trail[0]!.z } : null;
}

/** She is tired and has been without sun: the colours of Day 0, but washed out, and
 *  her skin more than the rest. */
function pale(geometry: THREE.BufferGeometry): void {
  const tint = geometry.getAttribute("tint") as THREE.BufferAttribute, one = new THREE.Color(), hue = { h: 0, s: 0, l: 0 };
  for (let i = 0; i < tint.count; i++) {
    one.setRGB(tint.getX(i), tint.getY(i), tint.getZ(i)).getHSL(hue);
    const skin = hue.h > 0.02 && hue.h < 0.11 && hue.s > 0.25 && hue.l > 0.42;
    one.setHSL(skin ? 0.1 : hue.h, hue.s * (skin ? 0.42 : 0.62), skin ? Math.min(0.86, hue.l * 1.08) : hue.l * 0.9);
    tint.setXYZ(i, one.r, one.g, one.b);
  }
  tint.needsUpdate = true;
}

const FROM = new THREE.Vector3(), TO = new THREE.Vector3();
const TURN = new THREE.Quaternion(), PARENT = new THREE.Quaternion(), STILL = new THREE.Quaternion();
