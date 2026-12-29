import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Loader } from "../files";
import type { WalkGrid } from "../ground";
import type { Gate } from "../hinge";
import type { Level } from "../level";
import { LEVELS } from "../levels";
import type { Materials } from "../materials";
import type { Greeted } from "../people";
import { type Around, slim } from "../person";
import type { Player } from "../player";
import type { Stage } from "../stage";
import type { StoryView } from "../story/types";
import { type Household, RESIDENTS } from "./cast";
import { Dweller, NEEDED } from "./dweller";
import { Soles } from "./soles";

/** Metres from the camera past which people move every second or third frame. */
const RARELY = [12, 24] as const;
/** The camera hides whoever it would be inside of. */
const INSIDE = 0.42;
/** Metres up or down past which nobody sees them, nor he them: another storey. */
const STOREY = 3.4;
/** Seconds that he has to be away for their life to have gone on. */
const AWAY = 25;
/** Metres past which he has left their home. */
const HOME = 11;

/** Until the story is there. */
const QUIET: StoryView = { day: 23, date: 23, has: () => false, hunger: () => 0, onChange: () => {} };

const frames = async (count: number) => {
  for (let i = 0; i < count; i++) await new Promise(requestAnimationFrame);
};

/** Those of one level, from when they arrive until he leaves that part of the city. */
interface Home {
  level: Level;
  house: Household;
  people: Dweller[];
  greeted: Greeted[];
  gate: Gate;
  group: THREE.Group;
  soles: Soles;
  around: Around;
  /** Seconds since he was last near. */
  away: number;
}

/** The living, after Day 23: his wife at home, and the few who are left in the
 *  zones. They come with a level and go with it. Infected neither see them nor
 *  reach them: all of them stay behind a door or upstairs. */
export class Folk {
  onCome: (who: readonly Greeted[]) => void = () => {};
  onGo: (who: readonly Greeted[]) => void = () => {};
  onSay: (words: string) => void = () => {};
  private readonly homes = new Map<string, Home>();
  private readonly loading = new Set<string>();
  private readonly frustum = new THREE.Frustum();
  private frame = 0;
  private view: StoryView = QUIET;
  private day = QUIET.day;
  private done = new Set<string>();

  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
  ) {}

  /** What day it is, and what has happened. */
  set story(view: StoryView) {
    this.view = view;
    this.day = view.date;
    view.onChange(() => this.heed());
  }

  /** Everybody who is there now, for checks. */
  get people(): Dweller[] {
    return [...this.homes.values()].flatMap(({ people }) => people);
  }

  /** After the camera has moved, and before what E does is chosen. */
  update(dt: number, player: Player): void {
    const { stage, homes, loading } = this;
    const here = LEVELS[stage.level.name]!.district;
    for (const name of homes.keys()) if (LEVELS[name]!.district !== here) this.release(name);
    // One after the other, and only once nothing else is on its way.
    if (!loading.size && stage.whole) {
      const next = Object.keys(RESIDENTS).find((name) => LEVELS[name]!.district === here && !homes.has(name) && !this.failed.has(name));
      if (next) void this.bring(next);
    }
    this.frame++;
    for (const home of homes.values()) this.live(home, dt, player);
  }

  private readonly failed = new Set<string>();

  private live(home: Home, dt: number, player: Player): void {
    const { house, people, gate, group, soles, around, level } = home, { camera, frustum, stage } = this;
    const eye = camera.position, { position } = player;
    const { storey = STOREY } = house;
    const near = people.some((person) => person.here && Math.abs(position.y - person.base) < STOREY && Math.hypot(person.position.x - position.x, person.position.z - position.z) < HOME);
    if (near) {
      if (home.away > AWAY && !people.some((person) => person.group.visible)) for (const person of people) person.live();
      home.away = 0;
    } else home.away += dt;
    // The grids forget everybody whenever a level arrives.
    for (const grid of level.grids) if (!grid.gates.includes(gate) && people.some((person) => Math.abs(this.footing(grid, person) - person.base) < 1)) grid.gates.push(gate);
    const seen = level.solid.visible && people.some((person) => person.here && Math.abs(eye.y - person.base - 1.4) < storey && Math.hypot(person.position.x - eye.x, person.position.z - eye.z) < house.reach);
    group.visible = seen;
    if (!seen) return;
    around.time += dt;
    Object.assign(around.player, { x: position.x, y: position.y, z: position.z, eyes: position.y + player.eye });
    frustum.setFromProjectionMatrix(VIEW.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    const climate = stage.climateOf(level.name);
    people.forEach((person, i) => {
      const { tall } = person, away = Math.hypot(person.position.x - eye.x, person.position.z - eye.z);
      BALL.center.copy(person.position).y += tall / 2;
      BALL.radius = tall * 0.62 + 0.2;
      if (!person.here) {
        person.group.visible = false;
        return soles.set(i, person.position, person.heading, away, false);
      }
      const shown = away < house.reach && frustum.intersectsSphere(BALL);
      person.group.visible = shown && (away > INSIDE || eye.y > person.position.y + tall + 0.15);
      person.due += dt;
      const every = away < RARELY[0] ? 1 : away < RARELY[1] ? 2 : 3;
      if (!((this.frame + i) % every)) {
        person.update(person.due, around, climate, shown);
        person.due = 0;
      }
      soles.set(i, person.position, person.heading, away, shown && !person.seated);
      const call = person.hail(Math.hypot(person.position.x - position.x, person.position.z - position.z));
      if (call) this.onSay(call);
    });
    soles.flush();
  }

  private footing(grid: WalkGrid, { position: { x, z } }: Dweller): number {
    return grid.owns(x, z) ? grid.floor(x, z) : Infinity;
  }

  private async bring(name: string): Promise<void> {
    this.loading.add(name);
    try {
      await this.open(name);
    } catch (error) {
      this.failed.add(name);
      console.warn("Nobody lives in", name, error);
    }
    this.loading.delete(name);
  }

  private async open(name: string): Promise<void> {
    const { stage, materials } = this, level = stage.get(name)!, house = RESIDENTS[name]!;
    const loader = new Loader();
    const load = async (file: string): Promise<GLTF> => {
      const gltf = await loader.bring(file);
      await frames(2);
      return gltf;
    };
    const clips = slim([...(await load("vecinos_clips")).animations, ...(await load("gente_clips")).animations]);
    const { inside } = stage.climateOf(name);
    const people: Dweller[] = [];
    for (const who of house.people) {
      const wanted = new Set([...NEEDED, ...who.habits.map(({ clip }) => clip)]);
      people.push(new Dweller(who, await load(who.file), clips.filter((clip) => wanted.has(clip.name)), materials, inside, house.floor, () => this.view));
      await frames(1);
    }
    const group = new THREE.Group();
    const soles = new Soles(people.length);
    group.add(...people.map((person) => person.group), soles.mesh);
    await this.renderer.compileAsync(group, this.camera, this.scene);
    group.visible = false;
    level.solid.add(group);
    const { walls } = this;
    const around: Around = { player: { x: 0, y: 0, z: 0, eyes: 0 }, people, time: 0, floor: () => house.floor, room: (x, z) => walls(level, x, house.floor, z) };
    const greeted = people.map((person) => this.greets(person));
    this.homes.set(name, { level, house, people, greeted, group, soles, around, away: 0, gate: { alive: true, distance: (x, z) => people.reduce((least, person) => (person.here ? Math.min(least, person.gap(x, z)) : least), Infinity) } });
    this.onCome(greeted);
  }

  /** Metres to what does not move by itself. */
  private readonly walls = (level: Level, x: number, y: number, z: number): number => {
    for (const grid of level.grids) if (grid.owns(x, z) && Math.abs(grid.floor(x, z) - y) < 1) return grid.lasting(x, z);
    return 0;
  };

  private release(name: string): void {
    const { people, greeted, level, gate, group, soles } = this.homes.get(name)!;
    this.homes.delete(name);
    for (const { gates } of level.grids) if (gates.includes(gate)) gates.splice(gates.indexOf(gate), 1);
    this.onGo(greeted);
    for (const person of people) person.dispose();
    soles.dispose();
    group.removeFromParent();
  }

  private greets(person: Dweller): Greeted {
    const folk = this;
    return {
      radius: 0.32,
      get tall() {
        return person.lying ? 0.12 : person.seated ? 0.3 : 0.45;
      },
      words: person.words,
      get x() {
        return person.x;
      },
      get y() {
        return person.here && !person.who.mute?.(folk.view) ? person.y : -1e6;
      },
      get z() {
        return person.z;
      },
      act: () => {
        const words = person.greet();
        if (words) this.onSay(words);
      },
    };
  }

  /** Another day, or something has been done. */
  private heed(): void {
    const { view } = this;
    for (const person of this.people) person.heed();
    if (view.date !== this.day) {
      this.day = view.date;
      for (const person of this.people) {
        person.forget();
        person.live();
      }
    }
    for (const person of this.people) {
      const { errand } = person.who;
      if (!errand || this.done.has(errand) || !view.has(errand)) continue;
      this.done.add(errand);
      person.hand();
    }
  }
}

const VIEW = new THREE.Matrix4(), BALL = new THREE.Sphere();
