import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Loader } from "./files";
import { Camp } from "./camp";
import { HAUNTS } from "./haunts";
import { Mould } from "./husk";
import type { Call, Infected } from "./infected";
import { LEVELS } from "./levels";
import type { Materials } from "./materials";
import { ORDEAL } from "./ordeals";
import { slim } from "./person";
import type { Player } from "./player";
import type { Point } from "./routes";
import type { Finished } from "./save";
import { overhear, type Showing } from "./senses";
import type { Stage } from "./stage";

/** What travels in their clips besides the hips: wool, apron and handbag. */
const HANGS = /^(hips|drape|flap|bag)/;
/** The level under the open sky of each part of the city, where somebody is there. */
const ZONES = new Map(Object.entries(LEVELS).flatMap(([name, { light, district }]) => (light === "sky" && HAUNTS[name] ? [[district, name] as const] : [])));

/** What frees him: every press gives some, and a second takes some back. About a
 *  second and a half of quick presses, and never less than `least` seconds. */
const STRUGGLE = { press: 0.17, fades: 0.35, least: 0.9, most: 4 };
/** Seconds in which nobody gets hold of him again. */
const MERCY = 4.5;
/** Nobody stands this near when the day begins, in metres. */
const CLEAR = 9;
/** Seconds inside the building until they have all gone back to their places. */
const FORGOTTEN = 15;
/** Metres from which those whom nobody sees only move in one frame of so many. */
const REMOTE = 28, SELDOM = 4;
/** Metres from him at least at which somebody is who is called in from elsewhere. */
const SUMMONED = 13;
/** Milliseconds per frame for finding ways. */
const BUDGET = 0.7;

const { smoothstep } = THREE.MathUtils;
const frames = async (count: number) => {
  for (let i = 0; i < count; i++) await new Promise(requestAnimationFrame);
};
const NOBODY: readonly Infected[] = [];
const VIEW = new THREE.Matrix4(), BALL = new THREE.Sphere();

/** The infected of Day 23, in whichever part of the city he is. On Day 0 there are
 *  none. */
export class Horde {
  /** Somebody has him. */
  onSeize: (who: Infected) => void = () => {};
  /** He throws his arms up, and a moment later the shove lands. */
  onShove: () => void = () => {};
  /** He is free again, and hurt. */
  onFree: () => void = () => {};
  /** The day changed, or the game goes on from another moment: free, not hurt. */
  onCalm: () => void = () => {};
  onCry: (cry: Call, at: THREE.Vector3, pitch: number) => void = () => {};
  /** Something loud, whether or not it is their day: animals hear it too. */
  onAlarm: (reach: number, at: { x: number; z: number }) => void = () => {};
  /** Those who lie somewhere, in every zone, as the game keeps them: finished, or
   *  for a while yet. */
  finished: Finished[] = [];
  /** Whether one of them has gone somewhere else today. Whoever is finished lies where he was. */
  astray: (level: string, who: string) => boolean = () => false;
  /** Those of the zone where he is, once they are there. */
  camp: Camp | null = null;
  /** Whether it is their day. */
  private awake = false;
  private coming: Promise<void> = Promise.resolve();
  /** Who has him, how far he has got, and for how long. */
  private grip: { who: Infected; effort: number; time: number } | null = null;
  /** The shove that ends it, and how long ago it began. */
  private shove: { who: Infected; time: number } | null = null;
  private mercy = 0;
  /** They only stand around him: he has somebody by the hand. */
  shy = false;
  /** Seconds that nobody can have seen them. */
  private away = 0;
  private player: Player | null = null;
  private readonly seen: boolean[] = [];
  /** Seconds that each has not moved for yet. */
  private readonly due: number[] = [];
  private frame = 0;
  /** Who lay there a frame ago, and was to get up again. */
  private readonly laid = new Set<Infected>();
  private readonly frustum = new THREE.Frustum();
  private readonly showing: Showing;
  private readonly loader = new Loader();
  private clips: THREE.AnimationClip[] | null = null;
  private readonly moulds = new Map<string, Mould>();

  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
  ) {
    this.showing = { player: null!, lamp: 0, obstacles: stage.obstacles, light: (x, y, z, out) => stage.sky.at(x, y, z, out) };
  }

  /** The zone that he is in, or whose houses he is in. */
  private get zone(): string | undefined {
    return ZONES.get(LEVELS[this.stage.level.name]!.district);
  }

  /** Brings those of the part of the city where he is, unless they are there. */
  load(): Promise<void> {
    return (this.coming = this.coming.catch(() => {}).then(() => this.settle()));
  }

  /** Others are there than a moment ago. */
  renew(): void {
    if (this.camp) this.leave();
    this.load().catch((error: unknown) => console.warn("No infected out there", error));
  }

  private async settle(): Promise<void> {
    await frames(2); // he may have been put there just now, and the stage not have noticed
    const { zone, stage, renderer, scene, camera, materials, showing } = this;
    const level = zone && stage.get(zone);
    if (!level || this.camp?.level === level) return;
    this.clips ??= slim((await this.bring("infectados_clips")).animations, HANGS);
    const camp = await Camp.pitch(level, {
      renderer, scene, camera, materials, showing,
      clips: this.clips,
      mould: (file) => this.mould(file),
      stays: (who) => !this.astray(level.name, who) || this.finished.some((one) => one.who === who && one.level === level.name && one.left === undefined),
      breathe: () => frames(2),
      seize: (who) => this.seize(who),
      cry: (cry, who) => this.onCry(cry, who.mouth, who.who.pitch),
    });
    if (this.zone !== zone) return camp.leave(); // he has gone on in the meantime
    this.camp = camp;
  }

  private async bring(name: string): Promise<GLTF> {
    const gltf = await this.loader.bring(name);
    await frames(2);
    return gltf;
  }

  private async mould(file: string): Promise<Mould> {
    let mould = this.moulds.get(file);
    if (!mould) this.moulds.set(file, (mould = new Mould(file, await this.bring(file), this.materials)));
    return mould;
  }

  get all(): readonly Infected[] {
    return this.camp?.all ?? NOBODY;
  }

  /** Hears whatever the player does.
   *  @param tread how much of a step his shoes let through */
  listen({ noises, position }: Player, tread: () => number): void {
    overhear(noises, tread, (reach, at) => {
      if (this.awake && this.stage.level === this.camp!.level) for (const infected of this.all) infected.hear((at ?? position).x, (at ?? position).z, reach);
    });
  }

  /** Those that he may meet right now. */
  get present(): readonly Infected[] {
    return this.awake && this.camp!.level.solid.visible ? this.all : NOBODY;
  }

  /** Everybody near enough hears it, wherever it comes from. */
  alarm(reach: number, { x, z }: { x: number; z: number }): void {
    for (const infected of this.present) infected.hear(x, z, reach);
    this.onAlarm(reach, { x, z });
  }

  /** So many of those who are far from him come in there, and run to him. */
  summon(count: number, spot: Point): void {
    const { camp, player } = this;
    if (!camp || !player || !this.present.length) return;
    const { x, z } = player.position, far = ({ position }: Infected) => Math.hypot(position.x - x, position.z - z);
    const free = this.all.filter((one) => !one.lying && one.unaware && far(one) > SUMMONED).sort((a, b) => far(b) - far(a));
    free.slice(0, count).forEach((one, i) => {
      one.begin([spot[0] + i * 0.8, spot[1]], camp.world.floor(...spot));
      one.rush(x, z, Infinity);
    });
  }

  /** Those near enough run there. */
  rouse(reach: number, { x, z }: { x: number; z: number }): void {
    for (const infected of this.present) infected.rush(x, z, reach);
  }

  /** @param share of what knocks one down. Returns whether it does. */
  strike(who: Infected, share: number, from: THREE.Vector3): boolean {
    return who.struck(share, from, this.camp!.world);
  }

  daze(who: Infected, from: THREE.Vector3): void {
    who.daze(from, this.camp!.world);
  }

  /** It will not get up again. */
  bury(who: Infected): void {
    who.finish();
    this.note(who);
  }

  /** How far he has got with that, from 0 to 1. */
  get effort(): number {
    return Math.min(1, this.grip?.effort ?? 0);
  }

  /** Whether a key is for getting free, or of no use until then. */
  press(code: string): boolean {
    const { grip, shove } = this;
    if (!grip && !shove) return false;
    if (code === "KeyE" && grip) grip.effort += STRUGGLE.press;
    return ["KeyE", "KeyC", "Tab", "Space"].includes(code);
  }

  /** Before what E does is chosen, and after the camera has moved.
   *  @param dt nothing while the game waits
   *  @param lamp from 0 to 1, how strongly the flashlight shines */
  update(dt: number, player: Player, lamp: number): void {
    const { camera, frustum, seen, due, showing, laid } = this, { sky } = this.stage;
    this.player = player;
    if (this.camp && this.camp.level.name !== this.zone) this.leave();
    this.wait(dt);
    const { camp } = this;
    if ((camp !== null && sky.weather.name === "dia23") !== this.awake) this.awake ? this.go() : this.come(player);
    if (!this.awake || !camp) return;
    camp.stand();
    const { all, world, level, shades } = camp;
    // From deep inside the building nobody sees the street, and nobody in it him.
    if (!level.solid.visible) {
      for (const infected of all) {
        if (!infected.lying || infected.mood === "dead") continue;
        infected.pass(dt);
        this.note(infected);
      }
      if ((this.away += dt) > FORGOTTEN) this.scatter(player, true);
      return;
    }
    this.away = 0;
    const { x, y, z } = player.position;
    Object.assign(world.player, { x, y, z });
    world.eyes.set(x, y + player.eye, z);
    showing.player = player;
    showing.lamp = lamp;
    this.mercy = Math.max(0, this.mercy - dt);
    world.mercy = this.mercy > 0 || this.grip !== null || this.shove !== null || player.swift || this.shy;
    world.shy = this.shy;
    this.struggle(dt);
    this.part(dt, player);
    if (dt > 0) world.errands.work(BUDGET);

    this.frame++;
    frustum.setFromProjectionMatrix(VIEW.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse));
    all.forEach((infected, i) => {
      const { position, group, tall } = infected;
      BALL.center.copy(position).y += tall / 2;
      BALL.radius = tall * 0.62 + 0.3;
      group.visible = frustum.intersectsSphere(BALL);
      // A shadow comes into view before whoever casts it.
      BALL.radius += 4;
      seen[i] = group.visible || frustum.intersectsSphere(BALL);
      due[i] = (due[i] ?? 0) + dt;
      if (!seen[i] && (this.frame + i) % SELDOM && Math.hypot(position.x - x, position.z - z) > REMOTE) return;
      infected.update(due[i]!, world, sky, seen[i]!);
      due[i] = 0;
      const down = infected.lying && infected.mood !== "dead";
      if (down || laid.has(infected)) this.note(infected);
      if (down) laid.add(infected);
      else laid.delete(infected);
    });
    shades.update(this.renderer, sky.sun, sky.toSun, all, seen, camera.position);
  }

  /** Everybody back to their places, and him free: the game goes on elsewhere. */
  calm(): void {
    this.letGo();
    if (this.awake && this.player) this.scatter(this.player);
  }

  /** Nobody touches him any more, until everybody is back in their places. */
  spare(): void {
    this.mercy = Infinity;
  }

  private seize(who: Infected): void {
    this.grip = { who, effort: 0, time: 0 };
    who.loose = 0;
    this.camp!.world.mercy = true;
    this.onSeize(who);
  }

  private struggle(dt: number): void {
    const { grip } = this;
    if (!grip) return;
    grip.time += dt;
    grip.effort = Math.max(0, grip.effort - STRUGGLE.fades * dt);
    grip.who.loose = this.effort;
    if (grip.time < STRUGGLE.most && (grip.effort < 1 || grip.time < STRUGGLE.least)) return;
    this.grip = null;
    this.shove = { who: grip.who, time: 0 };
    this.onShove();
  }

  /** The shove sends one back and him too, a little. */
  private part(dt: number, player: Player): void {
    const { shove } = this;
    if (!shove) return;
    const { lands, back, from, until } = ORDEAL.empuja, { who } = shove, before = shove.time;
    shove.time += dt;
    if (before < lands && shove.time >= lands) who.shoved(this.camp!.world);
    const step = back * (smoothstep(shove.time, from, until) - smoothstep(before, from, until));
    const dx = player.position.x - who.position.x, dz = player.position.z - who.position.z, away = Math.hypot(dx, dz);
    if (step && away) player.push((dx / away) * step, (dz / away) * step);
    if (shove.time < until) return;
    this.shove = null;
    this.mercy = MERCY;
    this.onFree();
  }

  private letGo(): void {
    if (!this.grip && !this.shove) return;
    this.grip = this.shove = null;
    this.onCalm();
  }

  /** Writes down where it lies and for how much longer, or that it does not. */
  private note(infected: Infected): void {
    const { finished, camp } = this, level = camp!.level.name, { id } = infected.who;
    const at = finished.findIndex((one) => one.who === id && one.level === level);
    if (!infected.lying) return void (at >= 0 && finished.splice(at, 1));
    const { position: { x, z }, heading } = infected;
    const one: Finished = { level, who: id, x, z, heading };
    if (infected.mood !== "dead") one.left = infected.left;
    if (at >= 0) finished[at] = one;
    else finished.push(one);
  }

  /** Time goes by for those who lie in other parts of the city, too. */
  private wait(dt: number): void {
    const { finished } = this, here = this.camp?.level.name;
    for (let i = finished.length - 1; i >= 0; i--) {
      const one = finished[i]!;
      if (one.left !== undefined && one.level !== here && (one.left -= dt) <= 0) finished.splice(i, 1);
    }
  }

  /** To their places, or to others of their zones where he is not beside them.
   *  @param later whether those on the floor stay there until their time is over */
  private scatter({ position }: Player, later = false): void {
    const { all, world, level } = this.camp!;
    world.errands.clear();
    this.mercy = this.away = 0;
    const far = ([x, z]: Point) => Math.hypot(x - position.x, z - position.z);
    for (const infected of all) {
      const { zone, id } = infected.who;
      if (later && infected.lying) continue;
      const lies = this.finished.find((one) => one.who === id && one.level === level.name);
      if (lies) {
        infected.lie(lies.x, lies.z, lies.heading, world.floor(lies.x, lies.z), lies.left);
        continue;
      }
      const spot = zone.find((point) => far(point) > CLEAR) ?? zone.reduce((best, point) => (far(point) > far(best) ? point : best));
      infected.begin(spot, world.floor(...spot));
    }
  }

  private come(player: Player): void {
    this.awake = true;
    this.camp!.stand();
    this.scatter(player);
  }

  private go(): void {
    this.letGo();
    this.awake = false;
    this.camp!.hide();
  }

  /** He is in another part of the city. */
  private leave(): void {
    if (this.awake) this.go();
    this.camp!.leave();
    this.camp = null;
    this.laid.clear();
    this.due.length = 0;
  }
}
