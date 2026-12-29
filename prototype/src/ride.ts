import * as THREE from "three";
import { Chase } from "./chase";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import type { Father } from "./father";
import type { Game } from "./game";
import type { Garage, Vehicle } from "./garage";
import { DOOR, FOLDED, PARKED } from "./garage";
import { freeSpot } from "./ground";
import type { Grasp } from "./grasp";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import type { Infected } from "./infected";
import { LEVELS, type Way } from "./levels";
import { ENGINES, MOTORS, type EngineName, type Motor } from "./motor";
import { KNOCK, NOTHING, type Wants } from "./motion";
import { Needle } from "./needle";
import type { Player } from "./player";
import { along, type RideClip } from "./posture";
import type { Road, Sound } from "./sound";
import type { Stage } from "./stage";
import type { Terrain } from "./terrain";
import type { Lens, Torch } from "./torch";

/** Metres from which an engine, a horn, a crash and a knock are heard. An engine
 *  that is louder or quieter than the 200's is heard from so much further or nearer.
 *  Proposals. */
const HEARD = { engine: 60, horn: 60, crash: 45, knock: 18 };
/** Seconds between two times that everybody is told of the engine. */
const TELLS = 0.6;
/** Metres per second: he gets off below the first, and nobody gets hold of him
 *  above the second. */
const SLOW = { off: 2.4, seized: 1.5 };
/** Metres per second that knock an infected down, and that only push it. */
const HITS = { down: 3.3, push: 0.8, reach: 0.24, pause: 0.7 };
/** Metres per second of walking round it, and of pushing it. */
const WALK = 2.5, PUSH = 0.9;
/** Seconds of getting on and off while there are no clips for it. Those that there
 *  are go faster, by this much: a proposal, because one may have somebody behind. */
const STILL = { moto: 0.85, car: 1.1, bus: 2 }, HASTE = 1.3;
/** Radians that his clips turn the bar to either side, and seconds in which a clip
 *  takes over from what he was doing. */
const BAR = Math.PI / 6, TAKES = 0.3;
/** Seconds from the starter to the engine. */
const STARTS = { moto: 0.5, carro: 1.6 };
/** Share of the tank under which gasoline is offered first. */
const LOW = 0.25;
/** Up to which share of its top speed each gear goes, and what is left of the
 *  turns after a change. */
const GEARS = [0.2, 0.38, 0.58, 0.79, 1.02], FALLS = 0.45, CHANGE = 0.15;
/** Metres of room around him where he gets off, and to a way out of the zone. */
const ROOM = 0.27, EXIT = 2.9;

const { damp, clamp, smoothstep, lerp } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const AT = new THREE.Vector3(), HEAD = new THREE.Vector3();
type Point = [x: number, z: number];

type State = "walk" | "up" | "on" | "stop" | "down" | "push";

interface Parts {
  game: Game;
  garage: Garage;
  horde: Horde;
  hud: Hud;
  controls: Controls;
  player: Player;
  stage: Stage;
  torch: Torch;
  views: Views;
  camera: THREE.PerspectiveCamera;
  sound: Pick<Sound, "motor" | "road" | "door" | "clash">;
}

/** He gets on, drives and gets off: where a vehicle, the player, his body, the
 *  infected, what is heard and what is on the screen meet. */
export class Ride {
  /** The one that he is on, or walks to, or pushes. */
  vehicle: Vehicle | null = null;
  private state: State = "walk";
  /** Seconds that it has lasted. */
  private time = 0;
  /** What comes after he has got off. */
  private then: "push" | null = null;
  /** The way round it, and what he does once he is there. */
  private path: Point[] = [];
  /** Seconds after which he gets on from wherever he is. */
  private patience = 4;
  private after: "up" | "push" = "up";
  private terrain: Terrain | null = null;
  private chase: Chase | null = null;
  private readonly needle = new Needle();
  private father: Father | null = null;
  /** What he sees of his own hands on it. */
  grasp: Grasp | null = null;
  private readonly wants: Wants = { ...NOTHING };
  private readonly lens: Lens = { position: new THREE.Vector3(), way: new THREE.Vector3() };
  /** The engine: whether it is on, seconds until it catches, its gear, and what
   *  one hears of it. */
  private engine = false;
  private starting = 0;
  private motor: Motor | null = null;
  private gear = 0;
  private shift = 0;
  private turns = 0;
  private told = 0;
  private skidded = 0;
  private knocked = 0;
  private met = new Map<Infected, number>();
  private dry = false;
  private taught = false;
  onMount: (vehicle: "moto" | "carro" | "bus") => void = () => {};
  /** Where he stood when he took it. */
  private readonly from = new THREE.Vector3();

  constructor(private readonly parts: Parts) {
    const { garage, game, horde } = parts;
    garage.onMeet = (vehicles) => game.meet(vehicles);
    garage.onPart = (vehicles) => game.part(vehicles);
    garage.onDay = () => this.quit();
    garage.onShut = (vehicle) => this.swing(false, vehicle);
    for (const vehicle of garage.all) {
      vehicle.wording = (one) => this.offer(one);
      vehicle.onAct = (one) => this.take(one);
    }
    // Whoever gets hold of him pulls him off it first.
    const { onSeize } = horde;
    horde.onSeize = (who) => {
      this.quit();
      onSeize(who);
    };
  }

  embody(father: Father): void {
    this.father = father;
  }

  /** Whether he sits on something, or is about to. */
  get on(): boolean {
    return this.vehicle !== null;
  }

  /** What E does beside it. */
  private offer(one: Vehicle): string {
    const { game } = this.parts;
    if (this.today && one.petrol < LOW && game.has("gasolina")) return "Echar gasolina";
    if (one.kind.car) return "Subir";
    return this.today && one.key && one.petrol <= 0 ? "Empujar" : "Montar";
  }

  /** On Day 0 they are other people's. */
  private get today(): boolean {
    return this.parts.stage.sky.weather.name === "dia23";
  }

  private take(one: Vehicle): void {
    const { game, hud, player, garage } = this.parts, { kind } = one, { pack } = game.belongings;
    if (this.vehicle || !player.grounded || player.held) return;
    if (!one.machine) return hud.say("Un momento…");
    if (!this.today) return hud.say(kind.yours, 2200);
    if (one.petrol < LOW && game.has("gasolina")) {
      pack.remove("gasolina");
      one.petrol = Math.min(1, one.petrol + kind.can);
      one.used = true;
      game.save();
      return hud.say(one.petrol > 0.9 ? "Tanque lleno" : "Le echaste gasolina", 2400);
    }
    if (!one.key) {
      if (!kind.key || !game.has(kind.key)) return hud.say(kind.car ? "No tiene la llave puesta" : "Le falta la llave", 2600);
      pack.remove(kind.key);
      one.key = true;
    }
    if (one.petrol <= 0) {
      hud.say("No tiene gasolina", 2600);
      if (kind.car) return;
    }
    player.rise();
    player.running = false;
    this.vehicle = one;
    this.terrain = garage.terrain(one);
    this.from.copy(player.position);
    this.then = null;
    this.after = one.petrol > 0 ? "up" : "push";
    const path = this.round(one);
    this.beside = path !== null;
    this.path = path ?? [];
    this.patience = kind.step ? 9 : 4;
    game.mount = { move: (dt) => this.move(dt), words: null };
    this.become("walk");
  }

  private become(state: State): void {
    this.state = state;
    this.time = 0;
  }

  /** Whether a key is for what he rides. Seeing and hearing go on as ever. */
  press(code: string): boolean {
    const { vehicle, state } = this, { hud, player } = this.parts;
    if (!vehicle) return false;
    if (code === "KeyV" || code === "KeyM" || code === "KeyN") return false;
    if (player.held) return true; // on his way to another part of the city
    if (code === "KeyF" && state !== "walk") {
      vehicle.lights = !vehicle.lights;
      this.parts.garage.show(vehicle);
    }
    if (code === "KeyH" && (state === "on" || state === "stop")) this.horn();
    if (code === "KeyE") this.leave();
    if (code === "KeyR") {
      if (state === "push") this.remount();
      else if (state === "on") this.engine || this.starting > 0 ? this.cut() : this.start();
    }
    if (code === "Tab") hud.say(state === "push" ? "Suéltala primero" : "Bájate primero");
    return true;
  }

  /** E: off it, or away with it to another part of the city. */
  private leave(): void {
    const { state, vehicle } = this, { game, hud } = this.parts;
    if (state === "push") return this.park();
    if (state !== "on") return;
    if (vehicle!.motion.pace > SLOW.off) return hud.say("Frena primero");
    const way = this.exit();
    if (way && !this.asked) {
      this.asked = true;
      return game.onWay(way);
    }
    this.then = null;
    this.become("stop");
  }

  /** At the exit where he is he has been asked already: now E is for getting off. */
  private asked = false;

  /** The way to another part of the city that is beside him. */
  private exit(): Way | null {
    const { vehicle } = this, { stage } = this.parts, level = stage.get(vehicle!.level)!;
    return LEVELS[level.name]!.ways?.find(({ spot, passage }) => {
      if (passage) return false; // that is for his feet
      const [u, , v, yaw] = level.marks[spot.mark]!;
      return vehicle!.distance(u - Math.sin(yaw) * spot.ahead, v - Math.cos(yaw) * spot.ahead) < EXIT;
    }) ?? null;
  }

  // ------------------------------------------------------------- every frame

  /** Instead of his feet. */
  private move(dt: number): void {
    const { vehicle } = this;
    if (!vehicle || !this.parts.controls.playing) dt = 0;
    if (!vehicle) return;
    this.time += dt;
    this.wants.gas = this.wants.brake = this.wants.turn = 0;
    this.wants.hand = false;
    if (this.state === "walk") this.approach(dt);
    else if (this.state === "up") this.rise();
    else if (this.state === "down") this.lower();
    else if (this.state === "push") this.shove();
    else this.drive();
    if (this.vehicle) this.roll(dt);
    const { mount } = this.parts.game;
    if (mount) mount.words = this.words;
  }

  /** What E does now, if anything. */
  private get words(): string | null {
    const { state, vehicle } = this;
    if (state === "push") return "Soltarla";
    if (state !== "on" || vehicle!.motion.pace > SLOW.off) return null;
    const way = this.exit();
    if (!way) this.asked = false;
    return way && !this.asked ? way.words : "Bajarte";
  }

  /** What the keys want. */
  private drive(): void {
    const { controls, hud, player } = this.parts, { wants, vehicle, state } = this, { motion, kind } = vehicle!;
    if (player.held) return void (wants.hand = true);
    if (state === "stop") {
      wants.hand = true;
      if (motion.pace < 0.08) this.dismount();
      return;
    }
    const gas = controls.held("KeyW", "ArrowUp"), back = controls.held("KeyS", "ArrowDown");
    wants.turn = controls.held("KeyA", "ArrowLeft") - controls.held("KeyD", "ArrowRight");
    wants.hand = controls.held("Space") === 1;
    // Without the engine the brakes still work.
    wants.gas = this.engine ? gas : 0;
    wants.brake = this.engine || motion.speed > 0.05 ? back : 0;
    if (this.engine || this.starting > 0 || !(gas || back) || motion.pace > 0.4) return;
    if (!kind.car) {
      this.then = "push";
      this.dismount();
    } else if (vehicle!.petrol > 0) this.start();
    else if (!this.dry) {
      this.dry = true;
      hud.say("No tiene gasolina", 2600);
    }
  }

  /** The vehicle goes on, and he with it. */
  private roll(dt: number): void {
    const { state, vehicle, terrain, wants, chase } = this, { garage, player, torch, sound, views } = this.parts;
    const { motion, machine, kind } = vehicle!;
    const rides = state === "on" || state === "stop";
    if (rides) this.crush(dt);
    if (rides || state === "push") motion.update(dt, wants, terrain!, state === "push" ? PUSH : undefined);
    const { build, car } = kind;
    vehicle!.bar = damp(vehicle!.bar, state === "push" ? 0 : car ? 1 : BAR / build.turn, 10, dt);
    if (state !== "walk") garage.show(vehicle!);
    machine?.shine(vehicle!.lights, rides && (wants.brake || wants.hand) && motion.speed > 0.1 ? 1 : 0);
    const now = motion.now;
    if (rides) {
      // In a bus he is at the wheel, far from its middle.
      const [x, z] = kind.step ? vehicle!.world(kind.seat[2], kind.seat[0]) : [now.x, now.z];
      player.position.set(x, now.y, z);
      motion.velocity(player.velocity);
      player.intent.set(0, 0, 0);
      this.meet(dt);
    }
    this.run(dt);
    player.swift = rides && motion.pace > SLOW.seized;
    this.pose();
    this.grasp?.hold(rides && !views.outside ? (machine?.root ?? null) : null, kind, (motion.steer * vehicle!.bar) / (car ? build.turn : BAR));
    if (chase) {
      chase.middle.set(now.x, now.y, now.z);
      chase.yaw = now.yaw;
      chase.roll = now.roll;
      chase.fast = clamp(motion.pace / kind.build.top, 0, 1);
      this.look(chase.eyes);
      chase.turn(player, dt, motion.speed, views.outside ? 1 : 0);
    }
    // Until he is through the door of a bus one sees him from where he stood.
    if (chase && kind.step) views.ride = rides || !views.outside || this.within ? chase : null;
    if (rides) this.needle.show(vehicle!.petrol);
    // Its light is the one of the flashlight, which is put away meanwhile.
    torch.stowed = state !== "walk";
    torch.lent = state !== "walk" && vehicle!.lights ? this.lens : null;
    if (torch.lent) this.aim();
    if (this.skidded > 0) this.skidded -= dt;
    if (this.knocked > 0) this.knocked -= dt;
    const slides = Math.abs(motion.drift) > 1.6 || ((wants.hand || wants.brake) && motion.pace > 7);
    if (rides && slides && this.skidded <= 0) {
      this.skidded = 1.3;
      sound.road("frena", player.position, { strength: clamp(motion.pace / 12, 0.4, 1) });
    }
  }

  /** Where his eyes are on it. */
  private look(out: THREE.Vector3): void {
    const { machine, kind, motion } = this.vehicle!, { player } = this.parts;
    if (machine) out.set(...kind.eyes).applyMatrix4(machine.root.matrixWorld);
    else out.set(motion.x, motion.now.y + kind.eyes[1], motion.z);
    const { state } = this;
    if (state === "on" || state === "stop") return;
    // On the way up or down they come from where he stands.
    const { share } = this.seat(), { step } = kind;
    HEAD.copy(player.position).y += player.eye;
    if (step && machine && this.beside) {
      AT.set(...step).applyMatrix4(machine.root.matrixWorld).y += player.eye;
      HEAD.lerp(AT, smoothstep(share, 0, 0.5));
      out.lerpVectors(HEAD, out, smoothstep(share, 0.5, 1));
    } else out.lerpVectors(HEAD, out, smoothstep(share, 0, 1));
  }

  /** The beam starts at its lamp and falls on the road ahead. */
  private aim(): void {
    const { machine, kind, motion } = this.vehicle!, [, y, z] = kind.lamps[0]!, { lens } = this, { yaw } = motion.now;
    if (machine) lens.position.set(0, y, z + 0.1).applyMatrix4(machine.root.matrixWorld);
    const turn = yaw + (kind.car ? 0 : motion.steer * 0.6);
    lens.way.set(-Math.sin(turn), -0.055, -Math.cos(turn)).normalize();
  }

  // ----------------------------------------------------------- on and off it

  /** Round it to where he gets on. */
  private approach(dt: number): void {
    const { player, stage } = this.parts, { path } = this, { motion } = this.vehicle!;
    const { position, velocity } = player;
    let left = WALK * dt;
    const { x, z } = position;
    while (path.length && left > 0) {
      const [u, v] = path[0]!, away = Math.hypot(u - position.x, v - position.z);
      const step = Math.min(left, away);
      if (away > 1e-4) {
        position.x += ((u - position.x) / away) * step;
        position.z += ((v - position.z) / away) * step;
      }
      left -= step;
      if (step >= away - 1e-4) path.shift();
      else break;
    }
    if (dt > 0) velocity.set((position.x - x) / dt, 0, (position.z - z) / dt);
    player.walk = stage.ground(position.x, position.y, position.z);
    position.y = damp(position.y, player.walk.floor(position.x, position.z), 14, dt);
    if (path.length && this.time < this.patience) return;
    // There he turns to where it looks.
    velocity.set(0, 0, 0);
    const { father } = this;
    if (father && this.parts.views.outside) {
      father.posture.frame = this.vehicle!.machine?.root ?? null;
      father.posture.kind = this.vehicle!.kind;
      // To the door of a bus he turns his face.
      const yaw = (father.posture.yaw = motion.yaw + (this.vehicle!.kind.step && this.beside ? Math.PI / 2 : 0));
      if (Math.abs(wrap(father.facing - yaw)) > 0.12 && this.time < this.patience + 1) return;
    }
    this.after === "push" ? this.push() : this.mount();
  }

  private mount(): void {
    const { garage, player, views, stage, camera } = this.parts, vehicle = this.vehicle!, { kind, motion } = vehicle;
    garage.take(vehicle);
    this.note();
    this.met.clear();
    this.dry = false;
    motion.beside = null;
    motion.onKnock = (speed, x, z) => this.knock(speed, x, z);
    motion.onKerb = (high) => this.chase?.shake(0.18 + Math.min(0.3, motion.pace * high * 0.12));
    this.chase ??= new Chase(stage.obstacles, kind, camera, player, motion.yaw);
    views.ride = this.chase;
    const about = this.moves("sube");
    if (!about?.door || kind.step) this.swing(true);
    this.become("up");
    // The door of a bus opens by itself, and he goes in once it is open.
    if (about && kind.step) this.time = -DOOR;
    this.onMount(kind.step ? "bus" : kind.car ? "carro" : "moto");
  }

  /** The door that he uses opens or shuts by itself, while no clip has his hand on it. */
  private swing(open: boolean, vehicle = this.vehicle!): void {
    const { garage, sound, player } = this.parts, { doors } = vehicle.kind;
    if (!doors) return;
    for (const [name, angle] of doors) garage.door(vehicle, name, open ? angle : 0);
    sound.door(doors[0]![0], open, player.position);
  }

  /** The door as his hand has it in a clip. One that stood open waits for him.
   *  @returns whether the clip has a door */
  private hinge(name: RideClip): boolean {
    const { garage, sound, player } = this.parts, vehicle = this.vehicle!, about = this.moves(name), driver = vehicle.kind.doors?.[0]?.[0];
    if (!about?.door || !driver) return false;
    if (vehicle.kind.step) return this.leaves(name, along(about.door, this.time * HASTE)!);
    const time = this.time * HASTE, now = vehicle.doors.get(driver)?.now ?? 0, angle = -THREE.MathUtils.degToRad((about.opens ?? 55) * (along(about.door, time) ?? 0));
    const next = time < about.door.find(([, share]) => share === 1)![0] ? Math.min(now, angle) : angle;
    if ((now < -0.02) !== (next < -0.02)) sound.door(driver, next < -0.02, player.position);
    garage.hold(vehicle, driver, next);
    return true;
  }

  /** The two leaves of a bus while a clip plays, by how far it has them open. */
  private leaves(name: RideClip, share: number): true {
    const { garage, sound, player } = this.parts, vehicle = this.vehicle!, doors = vehicle.kind.doors!, [first, most] = doors[0]!;
    const was = (vehicle.doors.get(first)?.now ?? 0) / most;
    if (share === 1 && name === "sube") return true; // they are opening by themselves
    if (share < 1 && was === 1) sound.door(first, false, player.position);
    if (share > 0 && was === 0) sound.door(first, true, player.position);
    for (const [leaf, open] of doors) garage.hold(vehicle, leaf, open * share);
    return true;
  }

  /** Whether one sees him in a bus already, or still, and not at its door. */
  private get within(): boolean {
    const { state } = this, { kind } = this.vehicle!, name = state === "up" ? "sube" : "baja", about = this.moves(name);
    if (!about) return this.seat().share > 0.5;
    const time = this.time * HASTE, { hides } = kind;
    return state === "up" ? time >= (hides?.[0] ?? about.cut!) : time < (hides?.[1] ?? about.cut!);
  }

  /** Seconds of a movement, and how far on the seat he is in it. */
  private lasts(name: RideClip): number {
    const about = this.moves(name);
    const { car, step } = this.vehicle!.kind;
    return about ? about.seconds / HASTE : STILL[step ? "bus" : car ? "car" : "moto"];
  }

  /** The clip for getting on or off, where there is room for it. */
  private moves(name: RideClip): ReturnType<Father["posture"]["about"]> {
    return this.beside ? (this.father?.posture.about(this.vehicle!.kind, name) ?? null) : null;
  }

  private seat(): { share: number } {
    const { state, time } = this;
    if (state === "up") return { share: clamp(time / this.lasts("sube"), 0, 1) };
    if (state === "down") return { share: 1 - clamp(time / this.lasts("baja"), 0, 1) };
    return { share: state === "on" || state === "stop" ? 1 : 0 };
  }

  private rise(): void {
    const { hud } = this.parts, vehicle = this.vehicle!, { doors } = vehicle.kind;
    const seconds = this.lasts("sube"), share = clamp(this.time / seconds, 0, 1);
    this.tip(share, "sube");
    if (doors && !this.hinge("sube") && this.time > seconds - DOOR && vehicle.doors.get(doors[0]![0])?.goal !== 0) this.swing(false);
    if (share < 1) return;
    vehicle.stand = FOLDED;
    // Standing still he has a foot on the road.
    vehicle.motion.stand = this.leans("quieta", 0);
    this.become("on");
    this.start();
    if (this.taught) return;
    this.taught = true;
    hud.say("W acelera · S frena · A y D giran · Espacio freno de mano · F luces · H pito · R apagar", 7000);
  }

  /** How it leans, and its stand, on the way from parked to ridden.
   *  @param share of that way */
  private tip(share: number, name: RideClip): void {
    const vehicle = this.vehicle!, { kind, motion } = vehicle;
    if (kind.car) return;
    const about = this.moves(name), { was } = this, part = smoothstep(this.time, 0, TAKES);
    const read = (pairs: Parameters<typeof along>[0], from: number, still: number) => {
      const value = along(pairs, this.time * HASTE);
      return value === null ? still : lerp(from, THREE.MathUtils.degToRad(value), part);
    };
    motion.tip(read(about?.lean, was.lean, PARKED * (1 - smoothstep(share, 0.2, 0.9))), read(about?.steer, was.steer, motion.steer * (1 - share * 0.2)));
    vehicle.stand = read(about?.kickstand, was.stand, FOLDED * smoothstep(share, 0.6, 0.95));
  }

  /** How the vehicle was when he began to get on or off. */
  private readonly was = { lean: 0, steer: 0, stand: 0 };
  private note(): void {
    const { motion, stand } = this.vehicle!;
    Object.assign(this.was, { lean: motion.lean, steer: motion.steer, stand });
  }

  /** Radians that it leans while one of his clips plays. */
  private leans(name: RideClip, still: number): number {
    const { kind } = this.vehicle!, value = along(this.father?.posture.about(kind, name)?.lean, 0);
    return value === null ? still : THREE.MathUtils.degToRad(value);
  }

  /** Off it, to the side where there is room. */
  private dismount(): void {
    const { player, stage } = this.parts, vehicle = this.vehicle!, { motion } = vehicle;
    this.cut();
    motion.speed = motion.drift = 0;
    const [x, z] = this.spot();
    player.walk = stage.ground(x, motion.now.y, z);
    player.position.set(x, player.walk.floor(x, z), z);
    player.velocity.set(0, 0, 0);
    const [along, aside] = vehicle.local(x, z), [u, v] = this.stand;
    this.beside = Math.hypot(aside - u, along - v) < 0.05;
    this.note();
    if (!this.beside) this.then = null;
    if (this.beside && !this.moves("baja")?.door) this.swing(true);
    this.become("down");
  }

  /** Whether he gets on or off where the clips have him stand. */
  private beside = true;

  /** Where he stands to get on, to its left and ahead of its middle. */
  private get stand(): readonly [aside: number, ahead: number] {
    const { kind } = this.vehicle!, stand = this.father?.posture.about(kind, "sube")?.stand;
    return stand ? [stand[0], stand[1]] : kind.beside;
  }

  private lower(): void {
    const share = clamp(this.time / this.lasts("baja"), 0, 1);
    this.tip(1 - share, "baja");
    const held = this.hinge("baja");
    if (share < 1) return;
    if (this.then === "push") return this.push();
    if (this.beside && !held) this.swing(false);
    this.park();
  }

  /** He lets go of it, and it stays where it is. */
  private park(): void {
    const { garage, game, player, views, torch, camera, horde } = this.parts, vehicle = this.vehicle!, { motion, kind } = vehicle;
    this.cut();
    motion.speed = motion.drift = 0;
    motion.beside = null;
    motion.stand = kind.car ? 0 : PARKED;
    if (!kind.car) motion.tip(PARKED, motion.steer);
    vehicle.stand = 0;
    vehicle.ajar = !!kind.doors?.some(([name]) => vehicle.doors.get(name)?.goal);
    garage.leave(vehicle);
    this.vehicle = this.terrain = null;
    if (this.chase) kind.step ? this.chase.end(camera) : views.ease(camera);
    this.chase = views.ride = null;
    this.father?.posture.free();
    this.grasp?.hold(null, kind, 0);
    game.mount = null;
    player.swift = torch.stowed = false;
    torch.lent = null;
    this.needle.show(null);
    horde.camp?.world.errands.renew();
    game.save();
  }

  /** Off it at once, whatever he was doing: somebody pulls him, or he goes away. */
  quit(): void {
    const { vehicle, state } = this, { player, stage } = this.parts;
    if (!vehicle) return;
    if (state !== "walk" && state !== "push" && state !== "down") {
      const [x, z] = this.spot();
      player.walk = stage.ground(x, vehicle.motion.now.y, z);
      const { pitch, yaw } = player;
      player.teleport(x, z, yaw);
      player.pitch = pitch;
    }
    this.park();
  }

  /** He comes to another level with it. Where there is no room for it, or while he
   *  only pushes it, it stays behind.
   *  @returns whether both are there */
  bring({ level, x, z, yaw }: { level: string; x: number; z: number; yaw: number }): boolean {
    const { garage, player, stage, hud, views, camera } = this.parts, { vehicle, state } = this;
    if (!vehicle) return false;
    const spot = (state === "on" || state === "stop") && !LEVELS[level]!.afoot ? garage.room(vehicle, level, x, z, yaw) : null;
    if (!spot) {
      this.quit();
      if (state === "on" || state === "stop") hud.say(`Aquí no cabe: ${vehicle.kind.yours.endsWith("a") ? "la" : "lo"} dejaste en la salida`, 4200);
      return false;
    }
    garage.move(vehicle, level, ...spot);
    this.become("on");
    this.asked = true; // he has just come from there
    this.met.clear();
    this.terrain = garage.terrain(vehicle);
    const { now } = vehicle.motion;
    player.walk = stage.ground(now.x, now.y, now.z);
    player.teleport(now.x, now.z, now.yaw);
    this.from.copy(player.position);
    views.ride = this.chase = new Chase(stage.obstacles, vehicle.kind, camera, player, now.yaw);
    return true;
  }

  // ------------------------------------------------------------- pushing it

  private push(): void {
    const { garage, hud, views, camera } = this.parts, vehicle = this.vehicle!, { motion } = vehicle, [aside, ahead] = this.stand;
    if (!vehicle.ridden) garage.take(vehicle);
    if (this.chase) views.ease(camera);
    this.chase = views.ride = null;
    this.needle.show(null);
    vehicle.stand = FOLDED;
    motion.stand = this.leans("empuja", 0.05);
    motion.wheel = 0;
    motion.beside = [ahead, aside, 0.22];
    motion.onKnock = () => {};
    motion.onKerb = () => {};
    this.become("push");
    hud.say("W y S la empujan · A y D giran · R montarte · E soltarla", 5000);
  }

  private shove(): void {
    const { controls, player, stage } = this.parts, vehicle = this.vehicle!, { motion } = vehicle, { wants } = this;
    wants.gas = controls.held("KeyW", "ArrowUp");
    wants.brake = controls.held("KeyS", "ArrowDown");
    wants.turn = controls.held("KeyA", "ArrowLeft") - controls.held("KeyD", "ArrowRight");
    wants.hand = !wants.gas && !wants.brake;
    const [aside, ahead] = this.stand, [x, z] = vehicle.world(ahead, aside), { position } = player;
    player.walk = stage.ground(x, position.y, z);
    position.set(x, damp(position.y, player.walk.floor(x, z), 14, 1 / 60), z);
    motion.velocity(player.velocity);
    player.intent.set(0, 0, 0);
  }

  private remount(): void {
    const { hud } = this.parts;
    if (this.vehicle!.petrol <= 0) return hud.say("No tiene gasolina", 2400);
    this.mount();
  }

  // ---------------------------------------------------------- his own body

  /** What his body does now. */
  private pose(): void {
    const { father, state, vehicle, time } = this;
    if (!father) return;
    const { posture } = father, { motion, kind, machine } = vehicle!;
    posture.frame = state === "walk" ? posture.frame : (machine?.root ?? null);
    posture.kind = kind;
    const { share } = this.seat();
    posture.step = this.beside ? kind.step : null;
    // Into a bus, and out of it, he goes with his face ahead.
    posture.yaw = motion.yaw + (posture.step ? (Math.PI / 2) * Math.sign(-kind.beside[0]) * (state === "down" ? -1 : 1) * (1 - smoothstep(share, 0.45, 0.7)) : 0);
    posture.steer = motion.steer * vehicle!.bar;
    posture.shown.clear();
    posture.share = share;
    const show = (name: RideClip, at: number, weight: number) => weight > 0.001 && posture.about(kind, name) && posture.shown.set(name, { time: at, weight });
    if (state === "up" && this.beside) show("sube", time * HASTE, smoothstep(time, 0, TAKES / 2));
    else if (state === "down" && this.beside) show("baja", time * HASTE, 1);
    else if (state === "push") {
      const about = posture.about(kind, "empuja"), metres = about?.metres ?? 1.2;
      show("empuja", about ? (motion.rolled / metres) * about.seconds : 0, smoothstep(time, 0, TAKES));
    } else if (state === "on" || state === "stop") {
      const moves = kind.car ? 1 : smoothstep(motion.pace, 0.3, 1.8);
      const giro = posture.about(kind, "giro"), bends = giro ? smoothstep(Math.abs(posture.steer), 0.01, 0.06) * moves : 0;
      show("quieta", time, 1 - moves);
      show("maneja", time, moves - bends);
      const most = kind.car ? kind.build.turn : BAR;
      if (giro) show("giro", clamp(0.5 + posture.steer / (2 * most), 0, 1) * giro.seconds, bends);
    }
  }

  // ------------------------------------------------------------- the engine

  /** What its engine is like, or null while nobody has recorded one for it: then
   *  it makes no sound, and all the rest goes on. */
  private get heard(): ((typeof ENGINES)[EngineName] & { name: EngineName }) | null {
    const name = this.vehicle!.kind.model as string as EngineName;
    return name in ENGINES ? { ...ENGINES[name], name } : null;
  }

  private start(): void {
    const { sound, player } = this.parts, { heard } = this;
    if (this.engine || this.starting > 0 || this.vehicle!.petrol <= 0) return;
    this.starting = STARTS[this.vehicle!.kind.car ? "carro" : "moto"];
    if (heard) sound.road(MOTORS[heard.motor].start, player.position, { pitch: heard.tune, strength: heard.loud });
  }

  /** It is switched off, or dies. */
  private cut(): void {
    const { sound, player } = this.parts, { heard } = this;
    const recorded = heard && MOTORS[heard.motor];
    if (this.engine && recorded && "stop" in recorded) sound.road(recorded.stop, player.position, { pitch: heard.tune, strength: heard.loud });
    this.engine = false;
    this.starting = this.turns = this.gear = 0;
    const { motor } = this;
    this.motor = null;
    if (!motor) return;
    motor.stop();
    setTimeout(() => motor.dispose(), 800);
  }

  /** What it burns, what one hears, and who. */
  private run(dt: number): void {
    const { wants, vehicle } = this, { sound, player, horde, hud } = this.parts, { motion, kind } = vehicle!;
    if (this.starting > 0 && (this.starting -= dt) <= 0) this.engine = true;
    if (!this.engine) return;
    const fast = Math.abs(motion.speed), { top, back } = kind.build, { metres, seconds } = kind.tank;
    vehicle!.petrol = Math.max(0, vehicle!.petrol - (fast * dt) / metres - dt / seconds);
    if (!vehicle!.petrol) {
      hud.say("Se acabó la gasolina", 3200);
      return this.cut();
    }
    const share = motion.speed < 0 ? (fast / back) * GEARS[0]! : fast / top;
    const { gear } = this;
    if (share > GEARS[gear]! && gear < GEARS.length - 1) this.gear++;
    else if (gear && share < GEARS[gear - 1]! * 0.82) this.gear--;
    if (this.gear !== gear) this.shift = CHANGE;
    this.shift -= dt;
    const low = this.gear ? GEARS[this.gear - 1]! : 0, revs = this.gear ? FALLS + ((1 - FALLS) * (share - low)) / (GEARS[this.gear]! - low) : share / GEARS[0]!;
    // Held by its brake it only roars.
    this.turns = damp(this.turns, clamp(wants.hand && wants.gas ? Math.max(0.55, revs) : revs, 0, 1), 11, dt);
    const { heard } = this;
    if (heard) this.motor ??= sound.motor(heard.name);
    const pulls = motion.speed < 0 || fast < 0.3 ? Math.max(wants.gas, fast < 4 ? wants.brake : 0) : wants.gas;
    // It idles while he looks at the map.
    if (dt > 0) this.motor?.run(this.turns, this.shift > 0 ? 0 : pulls, player.position);
    else this.motor?.run(0, 0, player.position);
    if ((this.told -= dt) > 0) return;
    this.told = TELLS;
    horde.alarm(HEARD.engine * (kind.loud ?? heard?.loud ?? 1), player.position);
  }

  private horn(): void {
    const { sound, player, horde } = this.parts, { heard } = this;
    if (heard) sound.road("bocina", player.position, { pitch: MOTORS[heard.motor].horn * heard.tune ** 0.5 });
    horde.alarm(HEARD.horn, player.position);
  }

  // ------------------------------------------------------- what is in the way

  private knock(speed: number, x: number, z: number): void {
    const { sound, horde } = this.parts, hard = speed > KNOCK.hard;
    if (this.knocked > 0 && !hard) return;
    this.knocked = 0.3;
    AT.set(x, this.vehicle!.motion.now.y + 0.6, z);
    this.road("choca", AT, clamp(speed / 11, 0.15, 1));
    this.chase?.shake(clamp(speed / 9, 0.2, 1));
    horde.alarm(hard ? HEARD.crash : HEARD.knock, AT);
    if (hard) sound.clash("golpe", AT, 0.8);
  }

  private road(noise: Road, at: THREE.Vector3, strength: number): void {
    this.parts.sound.road(noise, at, { strength });
  }

  /** Light barriers go down before what is heavy enough. */
  private crush(dt: number): void {
    const { garage, horde } = this.parts, vehicle = this.vehicle!, { motion, kind } = vehicle;
    motion.velocity(AT.set(0, 0, 0));
    const at = garage.fences.strike(vehicle, AT, dt);
    if (!at) return;
    AT.set(at.x, at.y + 0.5, at.z);
    motion.speed *= 1 - (1 - kind.build.weight) * 0.7;
    this.chase?.shake(clamp(motion.pace / 20, 0.15, 0.5));
    this.road("choca", AT, clamp(motion.pace / 16, 0.2, 0.6));
    horde.alarm(HEARD.knock, AT);
  }

  /** The infected before it: at speed it throws them down, and slowly it only
   *  pushes them out of its way. */
  private meet(dt: number): void {
    const { horde, sound } = this.parts, vehicle = this.vehicle!, { motion, kind } = vehicle;
    for (const [who, left] of this.met) left > dt ? this.met.set(who, left - dt) : this.met.delete(who);
    const { world } = horde.camp ?? {};
    if (!world) return;
    for (const who of horde.present) {
      if (who.lying || who.mood === "hold") continue;
      const { position } = who;
      if (Math.hypot(position.x - motion.x, position.z - motion.z) > vehicle.size + 0.8 || Math.abs(position.y - motion.now.y) > 1) continue;
      const over = HITS.reach - vehicle.distance(position.x, position.z);
      if (over <= 0) continue;
      // Only what it runs into: those beside it are not hit by its flank.
      motion.velocity(AT.set(0, 0, 0));
      const { wide, front, back } = kind.body, [along] = vehicle.local(position.x, position.z);
      const [mx, mz] = vehicle.world(clamp(along, wide - back, front - wide), 0), dx = position.x - mx, dz = position.z - mz, into = (AT.x * dx + AT.z * dz) / (Math.hypot(dx, dz) || 1);
      if (into > HITS.push && !this.met.has(who)) {
        this.met.set(who, HITS.pause);
        const down = horde.strike(who, into > HITS.down ? 1 : 0.34, HEAD.set(mx, motion.now.y, mz));
        sound.clash("golpe", position, 0.9);
        if (into > HITS.down) {
          motion.speed *= kind.build.weight;
          this.chase?.shake(clamp(into / 14, 0.25, 0.7));
          this.road("choca", position, clamp(into / 30, 0.12, 0.4));
        }
        if (down) continue;
      }
      // Out of its way, as far as there is room.
      const h = 0.05, gx = vehicle.distance(position.x + h, position.z) - vehicle.distance(position.x - h, position.z), gz = vehicle.distance(position.x, position.z + h) - vehicle.distance(position.x, position.z - h);
      const slope = Math.hypot(gx, gz) || 1, x = position.x + (gx / slope) * over, z = position.z + (gz / slope) * over;
      if (this.terrain!.room(x, z) > 0.12) [position.x, position.z] = [x, z];
    }
  }

  // ------------------------------------------------------------------ places

  /** Where he gets off: beside it, or wherever there is room near it. */
  private spot(): Point {
    const vehicle = this.vehicle!, { kind, motion } = vehicle, { stage } = this.parts, { wide, front, back } = kind.body;
    const { y } = motion.now, [aside, ahead] = this.stand, out = wide + 0.36;
    const fits = ([x, z]: Point): boolean => {
      const ground = stage.ground(x, y, z);
      if (ground.clearance(x, z, "stand") < ROOM || Math.abs(ground.floor(x, z) - y) > 0.5) return false;
      // Straight from its middle line: a bus is long.
      const [u, v] = vehicle.world(clamp(vehicle.local(x, z)[0], wide - back, front - wide), 0);
      return vehicle.distance(x, z) > 0.12 && stage.obstacles.sees(HEAD.set(u, y + 1.1, v), x, y + 1.1, z);
    };
    const near: Point[] = [vehicle.world(ahead, aside), vehicle.world(ahead, -aside), vehicle.world(ahead - 0.6, out), vehicle.world(ahead - 0.6, -out), vehicle.world(-back * 0.6, out), vehicle.world(-back * 0.6, -out), vehicle.world(front * 0.6, out), vehicle.world(front * 0.6, -out), vehicle.world(-back - 0.4, 0), vehicle.world(front + 0.4, 0)];
    const found = near.find(fits);
    if (found) return found;
    for (let away = 0.6; away < Math.max(5, vehicle.size + 2); away += 0.2) {
      for (let i = 0; i < 20; i++) {
        const angle = motion.yaw + (i * Math.PI) / 10, spot: Point = [motion.x + Math.sin(angle) * away, motion.z + Math.cos(angle) * away];
        if (fits(spot)) return spot;
      }
    }
    return freeSpot(stage.ground(motion.x, y, motion.z), motion.x, motion.z, ROOM, vehicle.size + 6) ?? [this.from.x, this.from.z];
  }

  /** Round the vehicle to where he gets on, along the shortest side with room, or
   *  null. */
  private round(vehicle: Vehicle): Point[] | null {
    const { player, stage } = this.parts, { front, wide, tail } = vehicle.kind.body, back = tail ?? vehicle.kind.body.back;
    const [aside, ahead] = this.stand, [along, beside] = vehicle.local(player.position.x, player.position.z);
    // Out to the side where he gets on, and perhaps from the other one.
    const side = Math.sign(aside), out = side * (wide + 0.42);
    const corners = (end: number): [along: number, aside: number][] => (beside * side < -wide * 0.5 ? [[end, -out], [end, out]] : [[end, out]]);
    const ways = [[], corners(front + 0.4), corners(-back - 0.4)].map((stops) => [...stops, [ahead, aside] as const]);
    let best: Point[] | null = null, least = Infinity;
    for (const way of ways) {
      let [u, v] = [along, beside] as [number, number], length = 0, free = true;
      for (const [a, b] of way) {
        const far = Math.hypot(a - u, b - v), steps = Math.ceil(far / 0.1);
        for (let i = 1; i <= steps && free; i++) {
          const [x, z] = vehicle.world(lerp(u, a, i / steps), lerp(v, b, i / steps)), ground = stage.ground(x, player.position.y, z);
          // At the end he may touch it.
          const near = Math.hypot(lerp(u, a, i / steps) - ahead, lerp(v, b, i / steps) - aside) < 0.35 || length + (far * i) / steps < 0.3;
          free = ground.clearance(x, z, "stand") > (near ? 0.02 : 0.16) && Math.abs(ground.floor(x, z) - player.position.y) < 0.5;
        }
        length += far;
        [u, v] = [a, b];
      }
      if (free && length < least) [best, least] = [way.map(([a, b]) => vehicle.world(a, b)), length];
    }
    return best;
  }
}
