import * as THREE from "three";
import { Loader } from "./files";
import { Fences } from "./fences";
import type { Gate } from "./hinge";
import type { Level } from "./level";
import { LEVELS } from "./levels";
import { Machine, type Mold, mold } from "./machine";
import type { Materials } from "./materials";
import { Motion } from "./motion";
import type { Space } from "./obstacles";
import type { Stage } from "./stage";
import type { Target } from "./targets";
import { Outdoors, type Terrain } from "./terrain";
import { type Kept, type Kind, KINDS, type ModelName, type Place, PLACES } from "./vehicles";

/** Metres inside something from which on it cannot have been left there. */
const MOVED = 0.2;
/** Radians that a parked motorbike leans on its stand, and that the stand folds. */
export const PARKED = 0.166, FOLDED = 1.4;
/** Height up to which a car is as wide as it is, and how narrow its cabin is. */
const CABIN = { from: 0.98, wide: 0.72 };
/** Seconds that a door takes. */
export const DOOR = 0.4;

const LIGHT = new THREE.Color();

/** One vehicle in the city, drawn or not: where it is, what is in its tank, and
 *  whether it can be taken. */
export class Vehicle implements Target {
  readonly kind: Kind;
  readonly motion: Motion;
  machine: Machine | null = null;
  level: string;
  petrol: number;
  key: boolean;
  lights = false;
  /** Its door stays open until he has walked away from it. */
  ajar = false;
  /** Somebody is on it, or walks beside it with his hands on the bar. */
  ridden = false;
  /** Radians that its stand is up. */
  stand = 0;
  /** Its doors and its lid, as they stand and as they should. */
  readonly doors = new Map<string, { now: number; goal: number }>();
  /** What E says and does. */
  onAct: (vehicle: Vehicle) => void = () => {};
  wording: (vehicle: Vehicle) => string = () => "";
  /** He has been on it, or has filled its tank. */
  used = false;
  /** Of the road under it. */
  height = 0;
  /** How much of its steering the bar shows: his hands reach only so far. */
  bar = 1;

  /** Metres from its middle to its furthest end. */
  readonly size: number;

  constructor(readonly place: Place) {
    this.kind = KINDS[place.model];
    const { front, back, tail = 0 } = this.kind.body;
    this.size = Math.max(front, back, tail) + 0.4;
    this.motion = new Motion(this.kind.build, this.kind.car ? 0 : PARKED);
    this.level = place.level;
    this.petrol = place.petrol;
    this.key = place.key;
  }

  /** Metres from a point to its sides. */
  distance(x: number, z: number): number {
    const { front, back, tail } = this.kind.body, { yaw } = this.motion;
    const room = this.beyond(x, z, yaw, front, back);
    return tail ? Math.min(room, this.beyond(x, z, this.motion.tail, 0, tail)) : room;
  }

  /** The same from one of its bodies, which looks that way. */
  private beyond(x: number, z: number, yaw: number, front: number, back: number): number {
    const { wide } = this.kind.body, [along, aside] = this.local(x, z, yaw);
    const past = Math.max(along - front, -back - along), beside = Math.abs(aside) - wide;
    // Its corners are round.
    const round = this.kind.car ? 0.3 : 0.24;
    return Math.min(Math.max(past, beside) + round, 0) + Math.hypot(Math.max(past + round, 0), Math.max(beside + round, 0)) - round;
  }

  /** Metres ahead of its middle, and to its left. */
  local(x: number, z: number, yaw = this.motion.yaw): [along: number, aside: number] {
    const { motion } = this, dx = x - motion.x, dz = z - motion.z, sin = Math.sin(yaw), cos = Math.cos(yaw);
    return [-sin * dx - cos * dz, -cos * dx + sin * dz];
  }

  /** The other way round. */
  world(along: number, aside: number): [x: number, z: number] {
    const { x, z, yaw } = this.motion, sin = Math.sin(yaw), cos = Math.cos(yaw);
    return [x - sin * along - cos * aside, z - cos * along + sin * aside];
  }

  /** Whether a ball reaches into it. */
  touches(x: number, y: number, z: number, radius: number): boolean {
    const { wide, front, back, tall, tail } = this.kind.body, { view } = this.kind, up = y - this.height;
    if (up - radius > tall || up + radius < 0.1) return false;
    // The bonnet is lower than the roof.
    const cabin = view === "car" && up > CABIN.from, half = cabin ? CABIN.wide : wide;
    const into = (yaw: number, ahead: number, behind: number) => {
      const [along, aside] = this.local(x, z, yaw);
      return Math.hypot(Math.max(0, along - ahead, -behind - along), Math.max(0, Math.abs(aside) - half), Math.max(0, up - tall)) < radius;
    };
    return into(this.motion.yaw, cabin ? front * 0.42 : front, back) || (tail !== undefined && into(this.motion.tail, 0, tail));
  }

  // What E looks for: the nearest side of it.

  private readonly near = new THREE.Vector3();
  /** Towards whoever looks for it. */
  face({ x, z }: { x: number; z: number }): void {
    const { front, back, wide } = this.kind.body, { step } = this.kind, reach = this.kind.car ? 0.9 : 0.35;
    const [along, aside] = this.local(x, z);
    // A bus is wide, and it is only its front that matters.
    if (step) {
      const [u, v] = this.world(THREE.MathUtils.clamp(along, step[2] - 2.2, front - 0.6), Math.sign(aside) * (wide - 0.75));
      return void this.near.set(u, this.height + 1.1, v);
    }
    const [u, v] = this.world(THREE.MathUtils.clamp(along, -back + reach, front - reach), 0);
    this.near.set(u, this.height + (this.kind.car ? 0.95 : 0.8), v);
  }
  get x(): number {
    return this.near.x;
  }
  get y(): number {
    return this.near.y;
  }
  get z(): number {
    return this.near.z;
  }
  get radius(): number {
    return this.kind.car ? 0.95 : 0.5;
  }
  get words(): string {
    return this.wording(this);
  }
  act(): void {
    this.onAct(this);
  }
  holds(x: number, y: number, z: number): boolean {
    return this.touches(x, y, z, 0.12);
  }

  get kept(): Kept {
    const { x, z, yaw, bend } = this.motion, { place, level, petrol, key, lights } = this;
    const round = (value: number) => Math.round(value * 1000) / 1000;
    return { id: place.id, level, x: round(x), z: round(z), yaw: round(yaw), petrol: Math.round(petrol * 1e5) / 1e5, key, lights, ...(bend ? { bend: round(bend) } : {}) };
  }
}

/** Every vehicle of the city. It puts them where they belong, keeps people, cameras
 *  and other vehicles out of them, and remembers what he does with them. */
export class Garage {
  readonly all: Vehicle[] = PLACES.map((place) => new Vehicle(place));
  /** Those that somebody may walk up to have come or gone. */
  onMeet: (vehicles: readonly Vehicle[]) => void = () => {};
  onPart: (vehicles: readonly Vehicle[]) => void = () => {};
  /** The ground of each level under the open sky, in one piece or in several. */
  private readonly terrains = new Map<string, readonly Outdoors[]>();
  /** In the level where he is, and there on this day. */
  private here: readonly Vehicle[] = [];
  private day: string;
  private readonly molds = new Map<ModelName, Promise<Mold>>();
  /** Another day is about to have others, or the same ones elsewhere. */
  onDay: () => void = () => {};
  /** He has walked away from a door that he left open. */
  onShut: (vehicle: Vehicle) => void = () => {};
  private readonly loader = new Loader();
  /** Light barriers, which stop people and go down before what is heavy. */
  readonly fences: Fences;

  /** All of them, in the way of whoever walks. */
  private readonly gate: Gate = {
    distance: (x, z) => {
      let room = Infinity;
      for (const one of this.here) if (!one.ridden || one.kind.car) room = Math.min(room, one.distance(x, z));
      return room;
    },
  };
  /** And of what sees: a camera may look past a motorbike, but not through a car. */
  private readonly space: Space = {
    near: (x, z, radius) => this.here.some((one) => !one.ridden && Math.hypot(one.motion.x - x, one.motion.z - z) < radius + one.size),
    touches: (x, y, z, radius) => {
      let found: 0 | 1 | 2 = 0;
      for (const one of this.here) {
        if (one.ridden || Math.hypot(one.motion.x - x, one.motion.z - z) > radius + one.size || !one.touches(x, y, z, radius)) continue;
        if (one.kind.car) return 2;
        found = 1;
      }
      return found;
    },
  };

  /** @param kept as the game was kept last */
  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
    kept: readonly Kept[],
  ) {
    this.remembered = new Map(kept.map((one) => [one.id, one]));

    this.day = stage.sky.weather.name;
    this.fences = new Fences(stage, materials, this.loader);
    for (const one of this.all) one.level = this.last(one.place)?.level ?? one.place.level;
    stage.obstacles.levels.push(this.space);
  }

  /** A level is there: its vehicles stand in it before anybody walks. Their models
   *  come later. */
  join(level: Level): void {
    if (LEVELS[level.name]!.light !== "sky" || this.terrains.has(level.name)) return;
    // What lies over the road, like a footbridge, is in nobody's way below.
    const inside = level.grids.filter(({ info }) => info.tall && info.tall[0] < 2);
    this.terrains.set(level.name, level.grids.filter(({ info }) => !info.tall).map((grid) => new Outdoors(grid, inside, this.gate)));
    for (const vehicle of this.all) if (vehicle.level === level.name) this.put(vehicle);
    this.gather();
    // What he has left on top of a barrier has thrown it down before.
    this.fences.join(level, this.all.filter((one) => one.level === level.name));
    this.stand();
    void this.bring(level).catch((error: unknown) => console.warn("Some vehicles are missing", error));
  }

  /** Every frame, before anybody moves: they are in the way, whatever has been
   *  loaded since, and another day has others.
   *  @param who may walk up to one of them */
  update(who: { x: number; z: number }): void {
    const { name } = this.stage.sky.weather;
    if (name !== this.day) {
      this.onDay();
      if (this.day === "dia23") this.note();
      this.day = name;
      for (const vehicle of this.all) this.put(vehicle);
      this.gather();
    }
    this.stand();
    for (const vehicle of this.here) {
      vehicle.face(who);
      if (!vehicle.ajar) continue;
      const [side, along] = vehicle.kind.beside, [x, z] = vehicle.world(along, side);
      if (!vehicle.ridden && Math.hypot(who.x - x, who.z - z) < 1.2) continue;
      vehicle.ajar = false;
      if (!vehicle.ridden) this.onShut(vehicle);
    }
  }

  private stand(): void {
    for (const { name, grids } of this.stage.all) if (this.terrains.has(name)) for (const { gates, info } of grids) if (!info.tall && !gates.includes(this.gate)) gates.push(this.gate, this.fences.gate(name));
  }

  /** Doors and lids on their way, and the light on what moves. */
  swing(dt: number): void {
    this.fences.update(dt, (level, x, z) => this.terrains.get(level)!.find((one) => one.owns(x, z))?.room(x, z) ?? 0);
    for (const vehicle of this.here) {
      const { machine, doors, motion, ridden } = vehicle;
      if (!machine) continue;
      for (const [name, door] of doors) {
        if (door.now === door.goal) continue;
        const step = (Math.max(0.7, Math.abs(door.goal - door.now)) * dt) / DOOR;
        door.now = Math.abs(door.goal - door.now) <= step ? door.goal : door.now + Math.sign(door.goal - door.now) * step;
        machine.open(name, door.now);
        if (door.now === door.goal && !ridden) this.stage.redraw(vehicle.level);
      }
      if (ridden) machine.lit(this.stage.climateOf(vehicle.level).at(motion.x, motion.now.y, motion.z, LIGHT), 1 - Math.exp(-7 * dt));
    }
  }

  /** Where one of them drives, and what the others are to it. */
  terrain(vehicle: Vehicle, level = vehicle.level): Terrain {
    const pieces = this.terrains.get(level)!;
    let piece = pieces[0]!;
    // It crosses from one piece of the ground to the next as it goes.
    const at = (x: number, z: number) => (piece.owns(x, z) ? piece : (piece = pieces.find((one) => one.owns(x, z)) ?? piece));
    return {
      floor: (x, z) => at(x, z).floor(x, z),
      room: (x, z) => {
        let room = at(x, z).room(x, z);
        for (const one of this.here) if (one !== vehicle) room = Math.min(room, one.distance(x, z));
        return room;
      },
    };
  }

  /** Opens or shuts one of its doors. */
  door(vehicle: Vehicle, name: string, goal: number): void {
    const door = vehicle.doors.get(name);
    if (door) door.goal = goal;
    else vehicle.doors.set(name, { now: 0, goal });
  }

  /** One of its doors is where somebody's hand has it. */
  hold(vehicle: Vehicle, name: string, angle: number): void {
    vehicle.doors.set(name, { now: angle, goal: angle });
    vehicle.machine?.open(name, angle);
  }

  /** Somebody takes one: it moves, so its shadow does not stay behind. */
  take(vehicle: Vehicle): void {
    vehicle.ridden = vehicle.used = true;
    for (const door of vehicle.doors.values()) door.goal = 0;
    this.shade(vehicle, false);
  }

  /** It stays where it is now. */
  leave(vehicle: Vehicle): void {
    vehicle.ridden = false;
    this.show(vehicle);
    this.shade(vehicle, true);
  }

  /** What the game keeps of them. */
  get state(): Kept[] {
    if (this.day === "dia23") this.note();
    return [...this.remembered.values()];
  }

  private note(): void {
    for (const one of this.all) if (one.used) this.remembered.set(one.place.id, one.kept);
  }

  /** The picture of it, where it is now. */
  show(vehicle: Vehicle): void {
    vehicle.height = vehicle.motion.now.y;
    const now = vehicle.motion.now;
    vehicle.machine?.pose({ ...now, steer: now.steer * vehicle.bar }, vehicle.stand);
    vehicle.machine?.shine(vehicle.lights, 0);
  }

  /** Where he has left those that he has used, on Day 23. */
  private readonly remembered: Map<string, Kept>;

  /** What is remembered of one of them, if this is the day for it. */
  private last({ id }: Place): Kept | undefined {
    const known = this.day === "dia23" ? this.remembered.get(id) : undefined;
    return known && LEVELS[known.level]?.light === "sky" ? known : undefined;
  }

  /** The nearest place for a vehicle to a spot of a level: ahead of it, beside it or
   *  turned, but always in sight of it. Null where it does not fit. */
  room(vehicle: Vehicle, level: string, x: number, z: number, yaw: number): [x: number, z: number, yaw: number] | null {
    if (!this.terrains.has(level)) return null;
    const terrain = this.terrain(vehicle, level), sin = Math.sin(yaw), cos = Math.cos(yaw);
    // A bus that stands across a street never gets away from there.
    const turns = vehicle.kind.step ? [0, 0.3, -0.3] : [0, 0.3, -0.3, 0.8, -0.8, Math.PI / 2, -Math.PI / 2];
    const tries: [cost: number, ahead: number, aside: number, turn: number][] = [];
    for (let ahead = -2; ahead <= 14; ahead += 0.5) for (let aside = -6; aside <= 6; aside += 0.5) for (const turn of turns) tries.push([Math.abs(ahead) + Math.abs(aside) * 1.5 + Math.abs(turn) * 3, ahead, aside, turn]);
    tries.sort(([a], [b]) => a - b);
    for (const [, ahead, aside, turn] of tries) {
      const u = x - sin * ahead - cos * aside, v = z - cos * ahead + sin * aside;
      if (vehicle.motion.deep(terrain, { x: u, z: v, yaw: yaw + turn }) > -0.08) continue;
      const far = Math.hypot(u - x, v - z), steps = Math.ceil(far / 0.25);
      let seen = true;
      for (let i = 1; i < steps && seen; i++) seen = terrain.room(x + ((u - x) * i) / steps, z + ((v - z) * i) / steps) > 0.25;
      if (seen) return [u, v, yaw + turn];
    }
    return null;
  }

  /** It goes along to another level, which is there already. */
  move(vehicle: Vehicle, level: string, x: number, z: number, yaw: number): void {
    vehicle.level = level;
    this.attach(vehicle);
    vehicle.motion.place(x, z, yaw, this.terrain(vehicle));
    this.gather();
    this.show(vehicle);
  }

  /** It is drawn with its level. */
  private attach({ level, machine }: Vehicle): void {
    const there = this.stage.get(level);
    if (!machine || !there || machine.solid.parent === there.solid) return;
    there.solid.add(machine.solid);
    there.glass.add(machine.glass);
  }

  /** Back to where it was left, or to its own place, where everything is as it was
   *  on Day 0. Nothing happens until its level is there. */
  private put(vehicle: Vehicle): void {
    const { place, motion, doors, machine } = vehicle, later = this.day === "dia23";
    let kept = this.last(place), at: Omit<Kept, "id" | "lights"> = kept ?? this.own(place);
    if (vehicle.ridden) return;
    vehicle.level = at.level;
    if (!this.terrains.has(at.level)) return;
    // Levels are built again: where it was left there may be a wall now.
    if (kept && motion.deep(this.terrain(vehicle), { ...kept, tail: kept.yaw + (kept.bend ?? 0) }) > MOVED) {
      at = { ...this.own(place), petrol: kept.petrol, key: kept.key };
      kept = undefined;
      vehicle.level = at.level;
      if (!this.terrains.has(at.level)) return;
    }
    if (!kept && motion.deep(this.terrain(vehicle), { ...at, tail: at.yaw }) > MOVED) {
      const free = this.room(vehicle, at.level, at.x, at.z, at.yaw);
      if (free) at = { ...at, x: free[0], z: free[1], yaw: free[2] };
    }
    this.attach(vehicle);
    vehicle.used = kept !== undefined;
    vehicle.petrol = THREE.MathUtils.clamp(at.petrol, 0, 1);
    vehicle.key = at.key;
    vehicle.lights = kept?.lights ?? false;
    vehicle.stand = 0;
    motion.steer = kept ? 0 : (place.steer ?? 0);
    motion.wheel = 0;
    motion.place(at.x, at.z, at.yaw, this.terrain(vehicle), kept?.bend);
    doors.clear();
    for (const [name, angle] of Object.entries(place.open ?? {})) doors.set(name, { now: later && !kept ? angle : 0, goal: later && !kept ? angle : 0 });
    if (machine) for (const [name, { now }] of doors) machine.open(name, now);
    this.show(vehicle);
    this.shade(vehicle, this.here.includes(vehicle));
  }

  /** Its own place: a mark of its level with its id, the mark that it stands by, or
   *  else what is written for it. */
  private own(place: Place): Place {
    const { near, level, id } = place, marks = this.stage.get(level)?.marks ?? {}, its = marks[id], mark = near && marks[near.mark];
    if (its) return { ...place, x: its[0], z: its[2], yaw: its[3] };
    if (!mark) return place;
    const [x, , z, yaw] = mark, sin = Math.sin(yaw), cos = Math.cos(yaw);
    return { ...place, x: x - sin * near.ahead - cos * near.aside, z: z - cos * near.ahead + sin * near.aside, yaw: yaw + near.turn };
  }

  /** Whether its level has a place for it already. */
  private placed({ level, place }: Vehicle): boolean {
    if (!place.waits || level !== place.level || this.last(place)) return true;
    const { marks } = this.stage.get(level)!;
    return place.id in marks || place.near!.mark in marks;
  }

  /** Those whose level is there, on the day that it is. */
  private gather(): void {
    const there = (one: Vehicle) => this.terrains.has(one.level) && (this.day === "dia23" || !one.place.late) && this.placed(one);
    const now = this.all.filter(there), gone = this.here.filter((one) => !now.includes(one)), come = now.filter((one) => !this.here.includes(one));
    if (!gone.length && !come.length) return;
    this.here = now;
    for (const one of gone) this.seen(one, false);
    for (const one of come) this.seen(one, true);
    this.onPart(gone);
    this.onMeet(come);
  }

  private seen(vehicle: Vehicle, seen: boolean): void {
    const { machine } = vehicle;
    if (!machine) return;
    machine.solid.visible = machine.glass.visible = seen;
    this.shade(vehicle, seen);
  }

  /** Whether the sun's shadow map, which is drawn only when something has changed,
   *  has it. */
  private shade({ machine, level }: Vehicle, casts: boolean): void {
    const casters = this.stage.get(level)?.casters;
    if (!machine || !casters) return;
    const at = casters.indexOf(machine.caster);
    if (casts && at < 0) casters.push(machine.caster);
    if (!casts && at >= 0) {
      casters.splice(at, 1);
      machine.caster.castShadow = false;
    }
    this.stage.redraw(level);
  }

  /** Their models, one after the other: somebody may be playing already. */
  private async bring(level: Level): Promise<void> {
    for (const vehicle of this.all) {
      if (vehicle.level !== level.name || vehicle.machine || !this.placed(vehicle)) continue;
      const { model } = vehicle.place, { loader } = this;
      let cast = this.molds.get(model);
      if (!cast) this.molds.set(model, (cast = loader.bring(model).then((gltf) => mold(vehicle.kind, gltf))));
      const machine = new Machine(await cast, this.materials);
      const both = new THREE.Group().add(machine.solid, machine.glass);
      await this.renderer.compileAsync(both, this.camera, this.scene);
      vehicle.machine = machine;
      for (const [name, { now }] of vehicle.doors) machine.open(name, now);
      const { x, z } = vehicle.motion;
      machine.lit(this.stage.climateOf(level.name).at(x, vehicle.motion.now.y, z, LIGHT), 1);
      this.show(vehicle);
      machine.solid.visible = machine.glass.visible = this.here.includes(vehicle);
      this.attach(vehicle);
      if (this.here.includes(vehicle)) this.shade(vehicle, !vehicle.ridden);
    }
  }
}
