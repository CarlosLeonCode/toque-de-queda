import * as THREE from "three";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import { Drill } from "./drill";
import type { Game } from "./game";
import { type Gun, gunOf } from "./guns";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import type { Infected } from "./infected";
import { type ItemId, kind, within } from "./items";
import type { Player } from "./player";
import type { Clash } from "./sound";
import type { Stage } from "./stage";

/** Seconds that he keeps it up after a shot, and that its fire is seen. */
const STAY = 0.7, FLASH = 0.05;
/** Radii of a head, a trunk and a pair of legs, in metres. */
const SIZE = { head: 0.15, trunk: 0.2, legs: 0.16 };
/** Pellets of a shotgun that knock somebody down, and that finish them. */
const PELLETS = { body: 3, head: 3 };
/** How much wider a shot goes for each thing that spoils it, and crouching. */
const SPOILS = { moving: 4, tired: 5, low: 0.7 };
/** Share of the view that is left in the picture, in his eyes and behind him, and
 *  how near the camera behind him comes. */
const ZOOM = { first: 1.28, third: 1.12, near: 0.58 };
/** Share of his pace while he aims and while he loads. */
const PACE = { aims: 0.5, loads: 0.7 };
/** Metres nearer than which the middle of the picture means nothing: past his
 *  shoulder there may be a wall. */
const LEAST = 1.6;
/** How quickly the kick throws the view up, and how much of it stays. */
const KICK = { up: 28, down: 7, stays: 0.3 };

const { clamp, smoothstep } = THREE.MathUtils;
const vary = () => 0.97 + Math.random() * 0.06;

interface Parts {
  player: Player;
  game: Game;
  horde: Horde;
  hud: Hud;
  controls: Controls;
  stage: Stage;
  camera: THREE.PerspectiveCamera;
  views: Views;
}

/** Aiming, firing and loading. */
export class Gunplay {
  readonly drill = new Drill();
  onClash: (clash: Clash, at: THREE.Vector3 | undefined, pitch: number) => void = () => {};
  onEmpty: () => void = () => {};
  /** Somebody will not get up again. */
  onFinish: (who: Infected) => void = () => {};
  private id: ItemId | null = null;
  private wish: "fire" | "load" | null = null;
  /** He stops loading after this round. */
  private enough = false;
  private rest = 0;
  private stay = 0;
  /** Radians of the kick still to come, and to go back. */
  private kick = 0;
  private sink = 0;
  /** Those who are falling and will not get up. */
  private readonly doomed: Infected[] = [];
  private readonly aim = new THREE.Vector3();
  /** How far the camera has come after it. */
  private near = 0;

  constructor(private readonly parts: Parts) {}

  /** Rounds in a gun, or loose ones of a kind of ammunition. */
  private count(id: ItemId): number {
    return this.parts.game.rounds.get(id) ?? 0;
  }

  /** Rounds that he carries besides those in the gun. */
  private spare({ ammo }: Gun): number {
    return this.count(ammo) + this.parts.game.belongings.pack.count(ammo) * (kind(ammo).shots ?? 1);
  }

  /** What the panel says of a gun or of its ammunition. */
  state(id: ItemId): string {
    const gun = gunOf(id);
    if (!gun) return this.count(id) ? `${this.count(id)} más fuera de la caja` : "";
    return this.count(id) ? `${this.count(id)} de ${gun.holds} ${gun.round}s` : `sin ${gun.round}s`;
  }

  /** What is left of his pace. */
  get drag(): number {
    return this.drill.busy ? PACE.loads : this.drill.aiming ? PACE.aims : 1;
  }

  /** Whether the middle of the picture is where a shot goes. */
  get sighted(): boolean {
    return this.drill.aimed > 0.5;
  }

  trigger(): void {
    const { drill, id } = this, { gun } = drill;
    if (!gun || !id) return;
    if (drill.busy) this.enough = true;
    else if (this.count(id)) this.wish = "fire";
    else {
      this.onEmpty();
      this.parts.hud.say(this.spare(gun) ? `Sin ${gun.round}s. R para recargar` : `Sin ${gun.round}s, y no llevas más`);
    }
  }

  load(): void {
    const { drill, id } = this, { gun } = drill;
    if (!gun || !id || drill.busy) return;
    if (this.count(id) >= gun.holds) this.parts.hud.say(gun.round === "bala" ? "Ya tiene todas las balas" : "Ya tiene todos los cartuchos");
    else if (!this.spare(gun)) this.parts.hud.say(`No llevas ${within(kind(gun.ammo).name)}`);
    else this.wish = "load";
  }

  /** @param thing what is in his hand
   *  @param able whether that hand is free to use it
   *  @param dt nothing while the game waits */
  update(dt: number, thing: ItemId | null, able: boolean): void {
    const { drill, parts } = this, { hud, controls } = parts;
    this.settle();
    const gun = gunOf(thing);
    if (gun !== drill.gun) {
      drill.take(gun);
      this.wish = null;
    }
    this.id = gun ? thing : null;
    if (!able) this.cease();
    this.rest -= dt;
    this.stay -= dt;
    if (gun && able && !drill.busy) this.begin(gun);
    drill.aiming = able && gun !== null && !drill.busy && (this.wish === "fire" || this.stay > 0 || controls.held("Aim", "KeyQ") === 1);
    drill.update(dt);
    if (gun && dt > 0) this.go(gun, dt);
    this.point(dt);
    this.recoil(dt);
    parts.game.sight = this.sighted;
    hud.rounds(gun ? String(this.count(thing!)) : null, gun ? this.spare(gun) : 0);
  }

  /** He needs his hands for something else. */
  private cease(): void {
    this.wish = null;
    this.stay = 0;
    if (this.drill.busy) this.drill.begin("lista");
  }

  /** What he wanted, as soon as the gun is ready for it. */
  private begin(gun: Gun): void {
    const { drill, wish } = this, { step } = drill;
    if (wish === "load" && step === "lista") {
      this.wish = null;
      this.enough = false;
      drill.second = Math.min(gun.holds - this.count(this.id!), this.spare(gun)) > 1;
      drill.begin(gun.view === "revolver" ? "abre" : gun.view === "celador" ? "cartucho" : "recarga");
    } else if (wish === "fire" && step !== "corre" && this.rest <= 0 && drill.aimed >= 1) {
      this.wish = null;
      this.fire(gun);
    }
  }

  /** The moments of a step, and what comes after it. */
  private go(gun: Gun, dt: number): void {
    const { drill } = this, { step } = drill, when = gun.steps[step]?.when, magazine = gun.view === "pistola";
    if (step === "lista") return;
    if (magazine && drill.passes(when?.drop, dt)) this.onClash("recarga", undefined, 1);
    if (drill.passes(when?.in, dt)) this.insert(gun, magazine ? gun.holds : 1);
    if (drill.second && drill.passes(when?.in2, dt)) this.insert(gun, 1);
    if (!drill.over) return;
    const more = !this.enough && this.count(this.id!) < gun.holds && this.spare(gun) > 0;
    if (step === "dispara" && gun.steps.corre) {
      drill.begin("corre");
      this.onClash("bombeo", undefined, vary());
    } else if (step === "bala") {
      drill.turns++;
      drill.begin(more ? "bala" : "cierra");
    } else drill.begin(step === "abre" ? "bala" : step === "cartucho" && more ? "cartucho" : "lista");
  }

  private insert(gun: Gun, most: number): void {
    const { rounds, belongings } = this.parts.game, id = this.id!;
    const wanted = Math.min(most, gun.holds - this.count(id));
    let got = 0;
    while (got < wanted) {
      let loose = this.count(gun.ammo);
      // The rest of a box that he opens stays in his pocket.
      if (!loose && belongings.pack.remove(gun.ammo)) loose = kind(gun.ammo).shots ?? 1;
      if (!loose) break;
      const some = Math.min(loose, wanted - got);
      got += some;
      if (loose > some) rounds.set(gun.ammo, loose - some);
      else rounds.delete(gun.ammo);
    }
    rounds.set(id, this.count(id) + got);
    if (gun.view !== "pistola") this.onClash("cartucho", undefined, gun.round === "bala" ? 1.25 * vary() : vary());
  }

  // Aiming.

  /** Where his body turns, and what the camera does. */
  private point(dt: number): void {
    const { drill, parts, aim } = this, { camera, views } = parts;
    // Also when the gun is gone at once.
    this.near = Math.max(drill.aimed, this.near - dt / 0.3);
    const share = smoothstep(this.near, 0, 1);
    drill.aim = drill.aimed > 0 ? camera.getWorldDirection(aim).multiplyScalar(12).add(camera.position) : null;
    views.near = 1 + (ZOOM.near - 1) * share;
    const zoom = 1 + ((views.outside ? ZOOM.third : ZOOM.first) - 1) * share;
    if (Math.abs(zoom - camera.zoom) < 1e-4) return;
    camera.zoom = zoom;
    camera.updateProjectionMatrix();
  }

  private recoil(dt: number): void {
    const { player } = this.parts;
    const up = this.kick * (1 - Math.exp(-KICK.up * dt)), down = this.sink * (1 - Math.exp(-KICK.down * dt));
    this.kick -= up;
    this.sink += up * (1 - KICK.stays) - down;
    if (up || down) player.pitch = clamp(player.pitch + up - down, -1.35, 1.35);
  }

  // Firing.

  private fire(gun: Gun): void {
    const { drill, parts } = this, { player, horde, game } = parts, id = this.id!;
    game.rounds.set(id, this.count(id) - 1);
    drill.begin("dispara");
    drill.flash = FLASH;
    this.rest = gun.rest;
    this.stay = STAY;
    this.kick += gun.kick;
    this.onClash(gun.clash, undefined, vary());

    this.line(gun.reach);
    const wide = gun.spread * (1 + SPOILS.moving * Math.min(1, player.speed / 2) + SPOILS.tired * player.tired) * (player.body === "crouch" ? SPOILS.low : 1);
    const hits = new Map<Infected, { head: number; body: number }>();
    for (let i = 0; i < gun.pellets; i++) {
      // The first one goes where he aims, as far as it goes straight at all.
      const angle = Math.random() * Math.PI * 2, off = wide * Math.sqrt(Math.random()) * (gun.pellets > 1 && !i ? 0.2 : 1);
      SIDE.set(-WAY.z, 0, WAY.x).normalize();
      OVER.crossVectors(SIDE, WAY);
      SHOT.copy(WAY).addScaledVector(SIDE, Math.cos(angle) * off).addScaledVector(OVER, Math.sin(angle) * off).normalize();
      const hit = this.trace(FROM, SHOT, gun.reach);
      if (!hit) continue;
      const count = hits.get(hit.who) ?? { head: 0, body: 0 };
      count[hit.head ? "head" : "body"]++;
      hits.set(hit.who, count);
    }
    if (gun.blast) this.blast(gun.blast, hits);
    const scatters = gun.pellets > 1;
    for (const [who, { head, body }] of hits) {
      const at = who.mouth.clone();
      if (head >= (scatters ? PELLETS.head : 1)) this.doom(who);
      else if (who.lying) continue;
      else horde.strike(who, scatters ? Math.min(1, (head + body) / PELLETS.body) : 1, player.position);
      this.onClash("golpe", at, 0.85 * vary());
    }
    horde.alarm(gun.loud, player.position);
  }

  /** From his eyes, or from his head when the camera is behind him, to what is in
   *  the middle of the picture. */
  private line(reach: number): void {
    const { camera, views, player, stage } = this.parts, { position, eye } = player;
    camera.getWorldDirection(WAY);
    FROM.copy(camera.position);
    if (!views.outside) return;
    HEAD.copy(position).setY(position.y + eye - 0.1);
    FROM.addScaledVector(WAY, Math.max(0, HEAD.clone().sub(FROM).dot(WAY)));
    const free = stage.obstacles.reach(FROM, WAY, reach, 0.01);
    const far = this.trace(FROM, WAY, reach)?.far ?? Math.max(LEAST, free);
    WAY.multiplyScalar(far).add(FROM).sub(HEAD).normalize();
    FROM.copy(HEAD);
  }

  /** Whom a line meets first, unless something solid is before them. */
  private trace(from: THREE.Vector3, way: THREE.Vector3, reach: number): { who: Infected; head: boolean; far: number } | null {
    const { horde, stage } = this.parts;
    let best: { who: Infected; head: boolean; far: number } | null = null;
    for (const who of horde.present) {
      if (who.mood === "dead" || Math.hypot(who.position.x - from.x, who.position.z - from.z) > reach) continue;
      const { head, neck, hips } = who.marks;
      let far = passes(from, way, head, head, SIZE.head);
      const inHead = far !== null;
      far ??= passes(from, way, neck, hips, SIZE.trunk) ?? (who.lying ? null : passes(from, way, hips, who.position, SIZE.legs));
      if (far !== null && far < reach && far < (best?.far ?? Infinity)) best = { who, head: inHead, far };
    }
    if (!best) return null;
    const { x, y, z } = SPOT.copy(way).multiplyScalar(best.far).add(from);
    return stage.obstacles.sees(from, x, y, z, undefined, 0.3) ? best : null;
  }

  /** Near by, a shotgun takes whoever stands before it. */
  private blast({ reach, arc }: NonNullable<Gun["blast"]>, hits: Map<Infected, { head: number; body: number }>): void {
    const { horde, stage } = this.parts;
    for (const who of horde.present) {
      if (who.lying) continue;
      const { x, z } = who.position, y = who.position.y + who.tall * 0.62;
      const away = Math.hypot(x - FROM.x, y - FROM.y, z - FROM.z);
      if (away > reach || SPOT.set(x, y, z).sub(FROM).angleTo(WAY) > arc || !stage.obstacles.sees(FROM, x, y, z)) continue;
      const count = hits.get(who) ?? { head: 0, body: 0 };
      count.body = Math.max(count.body, PELLETS.body);
      hits.set(who, count);
    }
  }

  // Finishing.

  private doom(who: Infected): void {
    if (this.doomed.includes(who)) return;
    if (who.mood !== "down") this.parts.horde.strike(who, 1, this.parts.player.position);
    this.doomed.push(who);
  }

  /** It is over once they lie still. */
  private settle(): void {
    for (const who of [...this.doomed]) {
      if (who.mood === "down" && !who.down) continue;
      this.doomed.splice(this.doomed.indexOf(who), 1);
      if (who.down) this.onFinish(who);
    }
  }
}

/** How far along a line it passes a rod with round ends, or null when it does not. */
export function passes(from: THREE.Vector3, way: THREE.Vector3, a: THREE.Vector3, b: THREE.Vector3, radius: number): number | null {
  const ux = b.x - a.x, uy = b.y - a.y, uz = b.z - a.z, wx = a.x - from.x, wy = a.y - from.y, wz = a.z - from.z;
  const long = ux * ux + uy * uy + uz * uz, slant = ux * way.x + uy * way.y + uz * way.z;
  const start = wx * way.x + wy * way.y + wz * way.z, across = wx * ux + wy * uy + wz * uz;
  const flat = long - slant * slant;
  const share = flat > 1e-9 ? clamp((slant * start - across) / flat, 0, 1) : 0;
  const far = start + slant * share;
  if (far <= 0) return null;
  const x = wx + ux * share - way.x * far, y = wy + uy * share - way.y * far, z = wz + uz * share - way.z * far;
  return x * x + y * y + z * z < radius * radius ? far : null;
}

const FROM = new THREE.Vector3(), WAY = new THREE.Vector3(), SHOT = new THREE.Vector3(), SIDE = new THREE.Vector3(), OVER = new THREE.Vector3();
const HEAD = new THREE.Vector3(), SPOT = new THREE.Vector3();
