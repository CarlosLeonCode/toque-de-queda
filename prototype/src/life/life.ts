import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Loader } from "../files";
import { paint } from "../father";
import type { Horde } from "../horde";
import type { Level } from "../level";
import { LEVELS } from "../levels";
import type { Materials } from "../materials";
import type { People } from "../people";
import type { Player } from "../player";
import { footing } from "../routes";
import type { Stage } from "../stage";
import { plan as strolls, type Route } from "../routes";
import type { StoryView } from "../story/types";
import { Cloth } from "./cloth";
import { Copter } from "./copter";
import { Drips } from "./drips";
import { Flock } from "./flock";
import { Kettle } from "./kettle";
import { Lamps } from "./lamps";
import { Litter } from "./litter";
import type { Moment, Piece, Stuff, Walker } from "./piece";
import { type Plan, PLACES } from "./places";
import { assemble, type Creature, type Kind } from "./plumage";
import { Steam } from "./steam";
import { Stray } from "./stray";
import { Things } from "./things";

interface Setting {
  stage: Stage;
  materials: Materials;
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.PerspectiveCamera;
  player: Player;
  horde: Horde;
  people: People;
  say(words: string): void;
}

/** The level under the open sky of each part of the city that has something of its own. */
const ZONES = new Map(Object.entries(LEVELS).flatMap(([name, { light, district }]) => (light === "sky" && PLACES[name] ? [[district, name] as const] : [])));

/** How readily lamps go out, as in mood.ts. */
const FAILS = 0.36, HOLDS = -0.4;

const VIEW = new THREE.Matrix4(), BALL = new THREE.Sphere(), SHARE = new THREE.Color(), AT = new THREE.Vector3();

interface Models {
  creatures: Record<Kind, Creature>;
  shapes: Map<string, THREE.BufferGeometry>;
}

function make(plan: Exclude<Plan, { kind: "stray" }>, stuff: Stuff): Piece {
  switch (plan.kind) {
    case "flock":
      return new Flock(plan, stuff);
    case "kettle":
      return new Kettle(plan, stuff);
    case "litter":
      return new Litter(plan, stuff);
    case "copter":
      return new Copter(plan, stuff);
    case "lamps":
      return new Lamps(plan, stuff);
    case "things":
      return new Things(plan, stuff);
    case "cloth":
      return new Cloth(plan, stuff);
    case "steam":
      return new Steam(plan, stuff);
    case "drips":
      return new Drips(plan);
  }
}

/** What moves in each zone besides people and infected. It comes when he does, a little
 *  after the level, and goes when he leaves that part of the city. */
export class Life {
  /** What has happened, once there is a story: errands change what stands there. */
  story: StoryView | null = null;
  /** Optional sound hook for wing-flaps when flocks scatter. */
  wings: ((x: number, y: number, z: number) => void) | null = null;
  /** For whoever can be given something. */
  game: ReturnType<Stuff["hands"]> = null;
  /** Those of the zone where he is. */
  readonly pieces: Piece[] = [];
  private zone: string | undefined;
  private group: THREE.Group | null = null;
  private models: Promise<Models> | null = null;
  private readonly here = new Set<Piece>();
  private readonly walkers: Walker[] = [];
  private readonly frustum = new THREE.Frustum();
  private readonly before = new THREE.Vector3(NaN);
  private readonly now: Moment;

  constructor(private readonly set: Setting) {
    this.now = {
      dt: 0,
      time: 0,
      day: "dia23",
      him: { x: 0, y: 0, z: 0, speed: 0, low: false, inside: false },
      others: this.walkers,
      eye: set.camera.position,
      sees: (x, y, z, radius) => this.frustum.intersectsSphere(BALL.set(AT.set(x, y, z), radius)),
    };
    set.horde.onAlarm = (reach, { x, z }) => this.hear(reach, x, z);
  }

  /** After the camera has moved. */
  update(dt: number, time: number): void {
    const { now, before, set: { stage, player, camera } } = this;
    const zone = ZONES.get(LEVELS[stage.level.name]!.district);
    if (zone !== this.zone) {
      this.leave();
      const level = zone && stage.get(zone);
      if (!level || !stage.whole) return;
      this.zone = zone;
      void this.come(level).catch((error: unknown) => console.warn("Nothing lives in", zone, error));
    }
    // With its plant running, the tubes of the institute hold.
    stage.sky.weather.mains = zone === "instituto" && this.story?.has("instituto_luz") ? HOLDS : FAILS;
    if (!this.group) return;
    const { x, y, z } = player.position, moved = Math.hypot(x - before.x, z - before.z);
    before.copy(player.position);
    // Whoever is put somewhere else has not run there.
    const speed = dt > 0 && moved < 2 ? moved / dt : 0;
    Object.assign(now.him, { x, y, z, low: player.body === "crouch", inside: player.shelter > 0.5 });
    now.him.speed += (speed - now.him.speed) * (1 - Math.exp(-10 * dt));
    now.dt = dt;
    now.time = time;
    now.day = stage.sky.weather.name;
    this.frustum.setFromProjectionMatrix(VIEW.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    this.meet();
    for (const piece of this.pieces) {
      const there = !piece.day || piece.day === now.day;
      piece.group.visible = there;
      if (!there) this.here.delete(piece);
      else {
        if (!this.here.has(piece)) piece.begin?.(now);
        this.here.add(piece);
        piece.update(now);
      }
    }
  }

  /** Something loud, up to so many metres away. */
  hear(reach: number, x: number, z: number): void {
    for (const piece of this.here) piece.hear?.(reach, x, z);
  }

  /** Everybody else on foot. */
  private meet(): void {
    const { walkers, now, set: { horde, people } } = this;
    walkers.length = 0;
    if (now.day === "dia0") for (const { position: { x, y, z } } of people.people) walkers.push({ x, y, z, keen: false });
    else for (const { position: { x, y, z }, keen, lying } of horde.present) if (!lying) walkers.push({ x, y, z, keen });
  }

  private async load(): Promise<Models> {
    const gltf = await new Loader().bring("vida");
    const palettes = new Set<THREE.Texture>(), shapes = new Map<string, THREE.BufferGeometry>();
    gltf.scene.traverse((node) => {
      if (!(node instanceof THREE.Mesh)) return;
      const { map } = node.material as THREE.MeshStandardMaterial;
      paint(node.geometry, map!);
      palettes.add(map!);
      shapes.set(node.name, node.geometry);
    });
    for (const palette of palettes) palette.dispose();
    const creature = (kind: Kind) => assemble(kind, gltf.scene.getObjectByName(kind)!);
    return { shapes, creatures: { paloma: creature("paloma"), gallinazo: creature("gallinazo") } };
  }

  private async come(level: Level): Promise<void> {
    const { materials, renderer, scene, camera, stage, player, say } = this.set;
    this.models ??= this.load();
    this.models.catch(() => (this.models = null)); // so that it can be tried again
    const models = await this.models;
    if (this.zone !== level.name) return;
    const [grid] = level.grids;
    const stuff: Stuff = {
      ...models,
      level,
      materials,
      say,
      floor: (x, z) => footing(grid!, x, z),
      room: (x, z) => grid!.clearance(x, z, "crouch"),
      light: (x, y, z) => Math.min(1, stage.sky.at(x, y, z, SHARE).r),
      shade: (x, y, z, out) => stage.sky.at(x, y, z, out),
      sky: stage.sky,
      hands: () => this.game,
      has: (flag) => this.story?.has(flag) ?? false,
      noise: (reach, x, z) => player.noises.startle(AT.set(x, grid!.floor(x, z), z), reach),
      wings: (x, y, z) => this.wings?.(x, y, z),
    };
    const plans = PLACES[level.name]!;
    let dog: { gltf: GLTF; route: Route } | null = null;
    for (const plan of plans) {
      if (plan.kind !== "stray") continue;
      const gltf = await new Loader().bring("perro");
      const route = await strolls(grid!.on("dia23"), [], plan.haunts.map(([x, z]) => [x, z, 1] as const), true, () => new Promise((done) => requestAnimationFrame(() => done())));
      if (route) dog = { gltf, route };
      else console.warn("No way for the dog");
    }
    if (this.zone !== level.name) return;
    const pieces = plans.flatMap((plan) => (plan.kind !== "stray" ? [make(plan, stuff)] : dog ? [new Stray(plan, stuff, dog.gltf, dog.route)] : []));
    const group = new THREE.Group();
    group.name = "life";
    group.add(...pieces.map((piece) => piece.group));
    await renderer.compileAsync(group, camera, scene);
    if (this.zone !== level.name) return pieces.forEach((piece) => piece.leave()); // he has gone on in the meantime
    this.pieces.push(...pieces);
    this.group = group;
    level.solid.add(group);
  }

  private leave(): void {
    for (const piece of this.pieces) piece.leave();
    this.pieces.length = 0;
    this.here.clear();
    this.group?.removeFromParent();
    this.group = null;
    this.zone = undefined;
  }
}
