import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { ItemId } from "../items";
import { type Around, Person, slim } from "../person";
import type { Route } from "../routes";
import type { Target } from "../targets";
import { Blots } from "./blots";
import type { Moment, Piece, Stuff, Walker } from "./piece";

/** The dog of the block, brown and white, whom one could pet on Day 0. He keeps his
 *  distance; whoever feeds him has company for a while, and is warned of the infected.
 *  The family had a dog of its own. Once that one is buried, this one waits by the door
 *  of the tower and lets himself be petted, and nobody says a word about it. */
export interface StrayPlan {
  kind: "stray";
  /** Where he spends his time, and where he waits later on. */
  haunts: readonly (readonly [x: number, z: number])[];
  door: readonly [x: number, z: number];
}

/** What he eats, the plainest first, and how the prompt calls it. */
const FOOD: readonly (readonly [ItemId, string])[] = [["arepas", "una arepa"], ["huevos", "un huevo"], ["papa", "una papa"], ["queso", "queso"], ["chicharron", "chicharrón"], ["gallina", "gallina"], ["atun", "atún"]];
/** [P] Everything that is said about him. */
const TEXT = {
  met: "El perro de la cuadra… todavía sigue vivo.",
  give: (food: string) => `Darle ${food} al perro`,
  call: "Llamar al perro",
  hungry: "Anda con hambre. Y ahora no traes nada para darle.",
  eats: "Come rápido, sin quitarte el ojo de encima.",
  growls: "El perro gruñe. Alguien anda cerca.",
  gone: "El perro se espantó y salió corriendo.",
  pet: "Acariciar al perro",
};
const BURIED = "perro_enterrado";

/** Metres at which he makes room, by how one comes; past `more` of it he stops again. */
const SHY = { still: 1.3, crouch: 1.3, walk: 2.1, run: 6 }, MORE = 1.5;
/** Metres per second, and seconds that a meal keeps him with somebody. */
const SPEED = { roam: 0.95, trot: 2.5, run: 4.4 }, FRIEND = 210;
/** Metres: he follows within these, smells the infected, and runs from them. */
const HEEL = [1.7, 2.6] as const, SMELLS = 13, FLEES = 3.6;
/** Seconds of a meal, and between two warnings. */
const MEAL = 3.2, AGAIN = 35;
/** Metres between two points of the way that he follows, and how many he remembers. */
const STEP = 0.5, TRAIL = 160;

const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const { clamp, smoothstep } = THREE.MathUtils;

/** His body. Where he goes is decided by the piece below. */
class Hound extends Person {
  goal: { x: number; z: number; pace: number } | null = null;
  /** Whom or what he looks at while he stays. */
  watch: { x: number; z: number } | null = null;
  does = "idle";

  protected decide(dt: number, { room }: Around): void {
    const { goal, watch, position: { x, z } } = this;
    let wish = 0;
    this.clip = this.does;
    if (goal) {
      this.clip = "idle";
      const way = Math.atan2(x - goal.x, z - goal.z), here = room(x, z);
      // Straight there, or a little aside of what stands in the way.
      const course = [0, 0.5, -0.5, 1, -1, 1.6, -1.6].map((off) => way + off).find((to) => [0.3, 0.6].every((t) => { const next = room(x - Math.sin(to) * t, z - Math.cos(to) * t); return next > 0.24 || next > here; }));
      if (course !== undefined) {
        this.turn(course, dt, 6);
        wish = goal.pace * smoothstep(1.4 - Math.abs(wrap(course - this.heading)), 0, 0.9);
      }
    } else if (watch) {
      const way = Math.atan2(x - watch.x, z - watch.z);
      if (Math.abs(wrap(way - this.heading)) > 0.35) this.turn(way, dt, 3);
    }
    this.speed += clamp(wish - this.speed, -9 * dt, 5 * dt);
  }
}

export class Stray implements Piece {
  readonly group = new THREE.Group();
  readonly day = "dia23";
  private readonly dog: Hound;
  private readonly blot = new Blots(1);
  private readonly around: Around;
  private readonly spot: Target & { words: string; act(): void };
  private readonly trail: { x: number; z: number }[] = [];
  private friend = 0;
  private meal = 0;
  private petted = 0;
  private warned = 0;
  private fled = 0;
  private scare = { x: 0, z: 0 };
  private met = false;
  /** Which point of his way he is on. */
  private at = 0;
  private stay = 0;

  constructor(
    private readonly plan: StrayPlan,
    private readonly stuff: Stuff,
    gltf: GLTF,
    private readonly route: Route,
  ) {
    // Longer strides than on Day 0: he is seldom at a walk.
    gltf.scene.traverse(({ userData }) => userData.walk_speed && (userData.walk_speed = 1.3));
    this.dog = new Hound({ file: "perro", words: "", lines: [], beast: true }, gltf, slim(gltf.animations), stuff.materials);
    this.around = { player: { x: 0, y: 0, z: 0, eyes: 0 }, people: [], time: 0, floor: stuff.floor, room: stuff.room };
    const { dog, buried } = this, [x, z] = buried ? plan.door : plan.haunts[0]!;
    dog.place(x, z, 0, stuff.floor(x, z));
    const stray = this;
    this.spot = {
      radius: 0.75,
      get x() { return dog.position.x; },
      get y() { return stray.group.visible ? dog.position.y + 0.45 : -999; }, // not on Day 0
      get z() { return dog.position.z; },
      get words() { return stray.words; },
      act: () => this.act(),
    };
    this.group.add(dog.group, this.blot.mesh);
    this.group.name = "stray";
    stuff.hands()?.meet([this.spot]);
  }

  private get buried(): boolean {
    return this.stuff.has(BURIED);
  }

  /** What he would be given now. */
  private get food() {
    const pack = this.stuff.hands()?.belongings.pack;
    return pack && FOOD.find(([id]) => pack.count(id) > 0);
  }

  private get words(): string {
    if (this.buried || this.friend > 0) return TEXT.pet;
    return this.food ? TEXT.give(this.food[1]) : TEXT.call;
  }

  private act(): void {
    if (this.buried || this.friend > 0) return void (this.petted = 4);
    const { food, stuff } = this;
    if (!food) return stuff.say(TEXT.hungry);
    const hands = stuff.hands()!;
    hands.belongings.pack.remove(food[0]);
    hands.changed();
    this.meal = MEAL;
    this.friend = FRIEND;
    this.trail.length = 0;
    stuff.say(TEXT.eats);
  }

  update(now: Moment): void {
    const { dt, him, sees } = now, { dog, around, stuff, trail } = this, { x, z } = dog.position;
    const away = Math.hypot(him.x - x, him.z - z), level = Math.abs(him.y - dog.position.y) < 1.2;
    Object.assign(around.player, { x: him.x, y: him.y, z: him.z, eyes: him.y + (him.low ? 1 : 1.6) });
    around.time = now.time;
    this.friend = Math.max(0, this.friend - dt);
    this.petted = Math.max(0, this.petted - dt);
    this.warned -= dt;
    this.fled -= dt;
    if (!this.met && !this.buried && away < 7 && level && sees(x, dog.position.y, z, 0.5)) {
      this.met = true;
      stuff.say(TEXT.met);
    }
    // The way that he goes, but not into houses: there the dog waits at the door.
    const last = trail.at(-1);
    if (this.friend && !him.inside && (!last || Math.hypot(last.x - him.x, last.z - him.z) > STEP)) trail.push({ x: him.x, z: him.z });
    if (trail.length > TRAIL) trail.shift();

    dog.goal = null;
    dog.watch = level && away < 8 ? him : null;
    dog.does = "idle";
    const foe = this.nearest(now.others, x, z);
    if (foe && Math.hypot(foe.x - x, foe.z - z) < FLEES) this.flee(foe);
    else if (this.fled > 0) this.escape(this.scare, SPEED.run);
    else if (this.meal > 0) {
      this.meal -= dt;
      dog.does = "wag";
    } else if (this.petted) dog.does = "wag";
    else if (this.friend) this.follow(foe, away);
    else if (this.buried) this.wait(away, level);
    else this.roam(now, away, level);

    dog.update(dt, around, stuff.sky, sees(x, dog.position.y + 0.3, z, 0.8));
    this.blot.set(0, dog.position.x, dog.position.y, dog.position.z, dog.heading, 0.42, 0.95);
    this.blot.send();
  }

  private flee(foe: Walker): void {
    if (this.friend) this.stuff.say(TEXT.gone);
    this.friend = 0;
    this.fled = 5;
    this.scare = { x: foe.x, z: foe.z };
    this.escape(this.scare, SPEED.run);
  }

  /** Along his own way, whichever end of it leads off. */
  private escape(from: { x: number; z: number }, pace: number): void {
    const { route, dog } = this, gap = (i: number) => Math.hypot(route.x[this.on(i)]! - from.x, route.z[this.on(i)]! - from.z);
    this.join();
    this.at = this.on(this.at + (gap(this.at + 8) > gap(this.at - 8) ? 4 : -4));
    dog.goal = { x: route.x[this.at]!, z: route.z[this.at]!, pace };
  }

  private nearest(others: readonly Walker[], x: number, z: number): Walker | null {
    let found: Walker | null = null, least = SMELLS;
    for (const one of others) {
      const gap = Math.hypot(one.x - x, one.z - z);
      if (gap < least) [found, least] = [one, gap];
    }
    return found;
  }

  /** Behind him on his own steps. With an infected near he stands still and stares at it. */
  private follow(foe: Walker | null, away: number): void {
    const { dog, trail } = this, { x, z } = dog.position;
    if (foe && away < 9) {
      dog.watch = foe;
      if (this.warned <= 0) {
        this.warned = AGAIN;
        this.stuff.say(TEXT.growls);
      }
      if (away < 5) return;
    }
    // On from wherever those steps pass him by: he never goes back to where they began.
    let passed = -1;
    trail.forEach((step, i) => Math.hypot(step.x - x, step.z - z) < 0.9 && (passed = i));
    trail.splice(0, Math.min(passed + 1, trail.length - 1));
    if (away > (dog.speed > 0.3 ? HEEL[0] : HEEL[1]) && trail[0] && Math.hypot(trail[0].x - x, trail[0].z - z) > 0.5) dog.goal = { ...trail[0], pace: away > 6 ? SPEED.run : away > 3 ? SPEED.trot : SPEED.roam * 1.6 };
    else if (dog.speed < 0.1) dog.does = away < 1.6 ? "wag" : "sit";
  }

  /** By the door of the tower, and he does not get up to leave. */
  private wait(away: number, level: boolean): void {
    const { dog, plan: { door: [u, v] } } = this;
    if (Math.hypot(dog.position.x - u, dog.position.z - v) > 0.5 && away > 1.5) dog.goal = { x: u, z: v, pace: SPEED.roam };
    else dog.does = level && away < 1.4 ? "wag" : "sit";
  }

  /** From one of his places to the next, out of everybody's way. Food in the hand of
   *  somebody who stands still is another matter. */
  private roam({ dt, him }: Moment, away: number, level: boolean): void {
    const { dog, route } = this, { x, z } = dog.position, still = him.speed < 0.3, tempted = level && !!this.food;
    const shy = him.speed > 3 ? SHY.run : him.low || still ? SHY.still : tempted ? SHY.crouch : SHY.walk;
    if (level && away < shy * (dog.speed > 0.3 ? MORE : 1)) {
      this.escape(him, him.speed > 3 ? SPEED.run : SPEED.trot * 0.7);
      this.stay = 3;
    } else if (tempted && still && away < 8) {
      if (away > SHY.still + 0.25) dog.goal = { x: him.x, z: him.z, pace: SPEED.roam };
      this.stay = 3;
    } else if ((this.stay -= dt) > 0 || (level && away < 4)) dog.does = this.stay > 5 ? "sit" : "idle";
    else {
      if (Math.hypot(route.x[this.at]! - x, route.z[this.at]! - z) > 2) this.join();
      for (let i = 0; i < 6 && Math.hypot(route.x[this.at]! - x, route.z[this.at]! - z) < 0.6; i++) {
        this.at = this.on(this.at + 1);
        if (route.stops.has(this.at)) this.stay = 9 + Math.random() * 9;
      }
      dog.goal = { x: route.x[this.at]!, z: route.z[this.at]!, pace: SPEED.roam };
    }
  }

  private on(i: number): number {
    const { length } = this.route.x;
    return (i + length) % length;
  }

  /** To the nearest point of his way. */
  private join(): void {
    const { route, dog: { position: { x, z } } } = this;
    let least = Infinity;
    for (let i = 0; i < route.x.length; i++) {
      const gap = Math.hypot(route.x[i]! - x, route.z[i]! - z);
      if (gap < least) [least, this.at] = [gap, i];
    }
  }

  leave(): void {
    this.stuff.hands()?.part([this.spot]);
    this.group.removeFromParent();
    this.blot.leave();
    for (const mesh of this.dog.parts) {
      mesh.geometry.dispose();
      mesh.skeleton.dispose();
    }
    (this.dog.parts[0]!.material as THREE.Material).dispose();
  }
}
