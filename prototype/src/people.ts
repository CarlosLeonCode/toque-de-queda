import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Loader } from "./files";
import { CAST, type Role } from "./cast";
import { freeSpot, type WalkGrid } from "./ground";
import type { Gate } from "./hinge";
import type { Level } from "./level";
import type { Materials } from "./materials";
import { type Around, type Person, Pet, Skipper, slim, Stander, Walker } from "./person";
import type { Player } from "./player";
import { type Disc, footing, plan, type Point, type Route } from "./routes";
import { Shades } from "./shades";
import type { Stage } from "./stage";
import type { Target } from "./targets";

/** Somebody whom E greets. */
export interface Greeted extends Target {
  words: string;
  act(): void;
}

/** Metres from the camera past which people move every second or third frame. */
const RARELY = [18, 32] as const;
/** The camera hides whoever it would be inside of. */
const INSIDE = 0.42;
/** Metres past the house fronts below which a grid belongs to the street. */
const GROUND_FLOOR = 1;
/** Where nobody sees who has not come yet. */
const NOWHERE = 4000;
/** Neighbours keep this far from who stands, when their way is planned. */
const BERTH = 0.32;
/** Room that somebody who stands needs around the feet. */
const ELBOWS = 0.24;

const frames = async (count: number) => {
  for (let i = 0; i < count; i++) await new Promise(requestAnimationFrame);
};

/** The people of the street on Day 0. On Day 23 they are neither drawn nor
 *  asked anything. */
export class People {
  readonly people: Person[] = [];
  /** They come or go: what E can greet from now on, or no longer. */
  onCome: (who: readonly Greeted[]) => void = () => {};
  onGo: (who: readonly Greeted[]) => void = () => {};
  onSay: (words: string) => void = () => {};
  /** What the story has for E with one of them, instead of a greeting. */
  asks: (id: string) => { words: string; act(): void } | null = () => null;
  private readonly group = new THREE.Group();
  readonly greeted: Greeted[] = [];
  private begun = false;
  private readonly seen: boolean[] = [];
  private shades: Shades | null = null;
  private here: Level | null = null;
  private grid!: WalkGrid;
  /** While they ask for room themselves, they are not in their own way. */
  private asking = false;
  private frame = 0;
  private readonly around: Around;
  private readonly gate: Gate;
  private readonly frustum = new THREE.Frustum();

  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
  ) {
    const { people } = this;
    this.around = {
      player: { x: 0, y: 0, z: 0, eyes: 0 },
      people,
      time: 0,
      floor: (x, z) => footing(this.grid, x, z),
      room: (x, z) => {
        this.asking = true;
        const room = this.grid.clearance(x, z, "stand");
        this.asking = false;
        return room;
      },
    };
    this.gate = {
      alive: true,
      distance: (x, z) => {
        let least = Infinity;
        if (!this.asking) for (const { position, radius } of people) least = Math.min(least, Math.hypot(position.x - x, position.z - z) - radius);
        return least;
      },
    };
  }

  /** Brings everybody, one after the other and a little per frame: somebody is
   *  playing already. */
  async load(): Promise<void> {
    if (this.begun) return;
    this.begun = true;
    const street = this.stage.get("street")!;
    this.grid = street.grids[0]!;
    const grid = this.grid.on("dia0"); // he may be on Day 23 while they come
    const loader = new Loader();
    const bring = async (name: string): Promise<GLTF> => {
      const gltf = await loader.bring(name);
      await frames(2);
      return gltf;
    };
    const shared = slim((await bring("vecinos_clips")).animations);
    let more: THREE.AnimationClip[] | null = null;
    const discs: Disc[] = [];
    const spots = new Map<Role, [number, number]>();
    for (const role of CAST) {
      if (!role.at || role.waits) continue;
      const [x, z] = role.at;
      const spot = grid.clearance(x, z, "stand") >= ELBOWS ? [x, z] as [number, number] : freeSpot(grid, x, z, ELBOWS);
      if (!spot) continue;
      spots.set(role, spot);
      discs.push({ x: spot[0], z: spot[1], radius: role.skips ? 0.6 : BERTH });
    }
    let walkers = 0;
    for (const role of CAST) {
      let route: Route | null = null;
      if (role.route) route = await plan(grid, discs, role.route, role.round ?? false, () => frames(1));
      if (role.route ? !route : !spots.has(role) && !role.waits) {
        console.warn("No room in the street for", role.file);
        continue;
      }
      const gltf = await bring(role.file);
      if (role.also) more ??= slim((await bring("gente_clips")).animations);
      const clips = gltf.animations.length ? slim(gltf.animations) : [...shared, ...(more ?? []).filter(({ name }) => role.also?.includes(name))];
      let person: Person;
      if (route) person = new Walker(role, gltf, clips, this.materials, route, (0.15 + 0.31 * walkers++) % 1);
      else {
        person = new (role.skips ? Skipper : role.beast ? Pet : Stander)(role, gltf, clips, this.materials);
        const [x, z] = spots.get(role) ?? [NOWHERE, NOWHERE];
        person.place(x, z, role.at![2], role.waits ? 0 : footing(grid, x, z));
        if (role.dye) dye(person.parts[0]!.geometry, role.dye);
      }
      this.people.push(person);
      this.group.add(person.group);
      this.greeted.push(this.greets(person));
      await frames(2);
    }
    const shades = new Shades(this.people, this.materials.air, this.around.floor);
    this.group.add(shades.mesh);
    await this.renderer.compileAsync(this.group, this.camera, this.scene);
    await shades.prepare(this.renderer);
    this.shades = shades;
  }

  /** One of them, by what the story calls them, once they are there. */
  of(id: string): Person | undefined {
    return this.people.find(({ role }) => (role.id ?? role.file) === id);
  }

  /** Puts one of them somewhere at once; without a place, away. */
  put(id: string, at: readonly [x: number, z: number, heading: number] | null): void {
    const [x, z, heading] = at ?? [NOWHERE, NOWHERE, 0];
    this.of(id)?.place(x, z, heading, at ? footing(this.grid, x, z) : 0);
  }

  /** A way through the street on foot, or nothing where there is none. */
  async way(from: Point, to: Point): Promise<Point[]> {
    const route = await plan(this.grid.on("dia0"), [], [[...from, 0], [...to, 0]], false, () => frames(1));
    return route ? Array.from(route.x, (x, i): Point => [x, route.z[i]!]) : [];
  }

  /** Before what E does is chosen, and after the camera has moved. */
  update(dt: number, player: Player): void {
    const { stage, around, people, camera, frustum, seen } = this;
    const { sky } = stage;
    if ((sky.weather.name === "dia0" && this.shades !== null) !== (this.here !== null)) this.here ? this.go() : this.come(player);
    // From deep inside the building nobody sees the street.
    if (!this.here?.solid.visible) return;
    this.frame++;
    around.time += dt;
    Object.assign(around.player, { x: player.position.x, y: player.position.y, z: player.position.z, eyes: player.position.y + player.eye });
    const eye = camera.position;
    frustum.setFromProjectionMatrix(VIEW.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    people.forEach((person, i) => {
      const { position, group, tall } = person;
      const away = Math.hypot(position.x - eye.x, position.z - eye.z);
      BALL.center.copy(position).y += tall / 2;
      BALL.radius = tall * 0.62 + 0.2;
      const shown = frustum.intersectsSphere(BALL);
      // A shadow comes into view before whoever casts it.
      BALL.radius += 4;
      seen[i] = shown || frustum.intersectsSphere(BALL);
      group.visible = shown && (away > INSIDE || eye.y > position.y + tall + 0.15);
      person.due += dt;
      const every = away < RARELY[0] ? 1 : away < RARELY[1] ? 2 : 3;
      if ((this.frame + i) % every) return;
      person.update(person.due, around, sky, seen[i]!);
      person.due = 0;
    });
    this.shades!.update(this.renderer, sky.sun, sky.toSun, people, seen, eye);
  }

  private greets(person: Person): Greeted {
    const { role } = person, asked = () => this.asks(role.id ?? role.file);
    return {
      radius: 0.32,
      tall: person.beast ? 0.2 : 0.45,
      get words() {
        return asked()?.words ?? person.words;
      },
      get x() {
        return person.x;
      },
      get y() {
        return person.y;
      },
      get z() {
        return person.z;
      },
      act: () => {
        const now = asked(), words = person.greet();
        now ? now.act() : this.onSay(words);
      },
    };
  }

  private come(player: Player): void {
    const street = (this.here = this.stage.get("street")!);
    for (const person of this.people) if (person instanceof Walker) person.begin(this.around.floor, player.position);
    street.solid.add(this.group);
    for (const grid of street.grids) if ((grid.info.tall?.[0] ?? 0) < GROUND_FLOOR) grid.gates.push(this.gate);
    this.onCome(this.greeted);
  }

  private go(): void {
    for (const { gates } of this.here!.grids) if (gates.includes(this.gate)) gates.splice(gates.indexOf(this.gate), 1);
    this.group.removeFromParent();
    this.here = null;
    this.onGo(this.greeted);
  }
}

/** Another coat: what was light and what was dark on it, in two other colours. */
function dye(geometry: THREE.BufferGeometry, [light, dark]: readonly [string, string]): void {
  const tint = geometry.getAttribute("tint") as THREE.BufferAttribute, one = new THREE.Color(), from = new THREE.Color(dark), to = new THREE.Color(light), hue = { h: 0, s: 0, l: 0 };
  for (let i = 0; i < tint.count; i++) {
    one.setRGB(tint.getX(i), tint.getY(i), tint.getZ(i)).getHSL(hue);
    // His eyes and his nose stay as they are.
    if (hue.l < 0.03) continue;
    one.lerpColors(from, to, Math.min(1, hue.l / 0.6));
    tint.setXYZ(i, one.r, one.g, one.b);
  }
  tint.needsUpdate = true;
}

const VIEW = new THREE.Matrix4(), BALL = new THREE.Sphere();
