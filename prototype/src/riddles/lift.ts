import type { PerspectiveCamera } from "three";
import type { Views } from "../cameras";
import type { Rooms } from "../climate";
import type { Game } from "../game";
import type { Horde } from "../horde";
import type { Hud } from "../hud";
import type { Part } from "../hinge";
import type { Level } from "../level";
import type { Player } from "../player";
import type { Held, Sound } from "../sound";
import type { Stage } from "../stage";
import { TEXT } from "./script";

export interface LiftParts {
  game: Game;
  player: Player;
  stage: Stage;
  hud: Hud;
  horde: Horde;
  sound: Sound;
  views: Views;
}

export type Storey = 1 | 5;
/** Seconds: to come from the other end, to go there with him, and for the leaves. */
const TIME = { come: 6.5, ride: 9, leaves: 1.4, wait: 1.2 };
/** Half the inside of the cabin, and how far from it he is when it shuts behind him. */
const HALF = 0.74, FAR = 3.4;
/** Metres from which its bell is heard. */
const BELL = 30;

/** The lift between the fifth storey and the lobby. Whoever takes it is spared the
 *  stairs, and everybody around hears it. */
export class Lift {
  private at: Storey = 5;
  /** What it does by itself, and how far it has got. */
  private trip: { from: number; to: number; time: number; takes: number; with: boolean } | null = null;
  private due: { in: number; act: () => void } | null = null;
  private away = 0;
  private hum: Held | null = null;
  private lamp: Held | null = null;
  private readonly cabin: Part;
  private readonly leaves: Record<Storey, Part[]>;
  /** Metres between both ends. */
  private readonly deep: number;

  constructor(private readonly parts: LiftParts, private readonly level: Level) {
    this.cabin = level.parts.get("lift_cabin")!;
    const pair = (n: number) => ["l", "r"].map((side) => level.parts.get(`lift_door_${n}_${side}`)!);
    this.leaves = { 5: pair(5), 1: pair(0) };
    this.deep = level.marks.use_lift_5![1] - level.marks.use_lift_0![1];
    // He was in it when he left the game.
    if (this.around(1)) this.stand(1);
  }

  get busy(): boolean {
    return this.trip !== null || this.due !== null;
  }

  /** Where it stands, or nothing on its way. */
  get storey(): Storey | null {
    return this.trip ? null : this.at;
  }

  /** Height of its floor now. */
  get floor(): number {
    return this.cabin.pin.y - this.share * this.deep;
  }

  get inside(): boolean {
    return this.around(this.at);
  }

  /** Somebody wants it there. */
  call(storey: Storey): void {
    const { hud } = this.parts;
    if (this.busy) return hud.say(TEXT.lift.coming);
    if (this.at === storey) return this.open(true);
    hud.say(TEXT.lift.coming, 2600);
    this.go(storey, TIME.come, false);
  }

  /** He has pressed the button inside. */
  ride(): void {
    if (this.busy) return;
    this.open(false);
    this.due = { in: TIME.leaves, act: () => this.go(this.at === 5 ? 1 : 5, TIME.ride, true) };
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    this.lamp ??= this.parts.sound.hold("neon");
    this.lamp?.level(dt && (this.trip?.with || this.inside) ? 0.1 : 0);
    const { player } = this.parts, { due, trip } = this;
    if (due && (due.in -= dt) <= 0) {
      this.due = null;
      due.act();
    }
    if (trip && !trip.with) this.move(dt);
    this.light();
    if (this.busy) return;
    const ajar = this.leaves[this.at][0]!.open;
    // Nobody stays shut in.
    if (!ajar && this.inside) return this.open(true);
    const { x, z } = this.cabin.pin;
    const near = Math.hypot(player.position.x - x, player.position.z - z) < FAR && Math.abs(player.position.y - this.floor) < 2;
    this.away = ajar && !near ? this.away + dt : 0;
    if (this.away > TIME.wait) this.open(false);
  }

  private around(storey: Storey): boolean {
    const { x, y, z } = this.parts.player.position, { pin } = this.cabin;
    return Math.abs(x - pin.x) < HALF && Math.abs(z - pin.z) < HALF && Math.abs(y - (pin.y - (storey === 5 ? 0 : this.deep))) < 0.6;
  }

  private share = 0;

  private set(share: number): void {
    this.share = share;
    this.cabin.left = share;
    this.cabin.set(share);
    const storey = Math.round(5 - 4 * share);
    for (const digits of Object.values(this.level.digits)) digits.forEach((digit, i) => (digit.visible = i + 1 === storey));
  }

  private stand(storey: Storey): void {
    this.at = storey;
    this.set(storey === 5 ? 0 : 1);
    this.level.settle();
  }

  /** It works: from now on it says where it is. */
  wake(): void {
    this.set(this.share);
  }

  private open(open: boolean): void {
    const { sound } = this.parts, { leaves, at } = this;
    if (leaves[at][0]!.open === open) return;
    for (const leaf of leaves[at]) leaf.open = open;
    sound.play(open ? "bus_abre" : "bus_cierra", 0.42, leaves[at][0]!.center, { reference: 2, pitch: 0.82 });
  }

  private go(storey: Storey, takes: number, together: boolean): void {
    const { game, player, views } = this.parts;
    for (const leaf of this.leaves[this.at]) leaf.open = false;
    this.trip = { from: this.share, to: storey === 5 ? 0 : 1, time: 0, takes, with: together && this.inside };
    this.at = storey;
    this.hum ??= this.parts.sound.hold("ascensor");
    this.hum?.level(this.trip.with ? 0.75 : 0.22, 1.2);
    if (!this.trip.with) return;
    player.velocity.set(0, 0, 0);
    game.mount = { move: (dt) => this.move(dt), words: null };
    if (views.name === "third") views.film = (camera) => this.watch(camera);
  }

  private move(dt: number): void {
    const { trip, parts: { player } } = this;
    if (!trip) return;
    trip.time += dt;
    const t = Math.min(1, trip.time / trip.takes), eased = t * t * (3 - 2 * t);
    this.set(trip.from + (trip.to - trip.from) * eased);
    if (trip.with) player.position.y = this.floor;
    if (t === 1) this.arrive(trip.with);
  }

  private arrive(together: boolean): void {
    const { game, player, stage, horde, sound, views } = this.parts, { at, level, cabin } = this;
    this.trip = null;
    this.stand(at);
    stage.redraw(level.name);
    if (together) {
      const { position: { x, y, z }, yaw, pitch } = player;
      game.mount = null;
      views.film = null;
      // His feet remember the storey that he comes from.
      player.walk = stage.ground(x, y, z);
      player.teleport(x, z, yaw);
      player.pitch = pitch;
      game.save();
    }
    sound.play("timbre", 0.55, cabin.center, { reference: 3 });
    this.hum?.level(0);
    this.due = { in: 0.35, act: () => this.open(true) };
    horde.alarm(BELL, { x: cabin.pin.x, z: cabin.pin.z });
  }

  /** From a corner of the ceiling, like the camera of a building. */
  private watch(camera: PerspectiveCamera): void {
    const { x, z } = this.cabin.pin, { position } = this.parts.player;
    camera.position.set(x - 0.6, this.floor + 2.1, z + 0.6);
    camera.up.set(0, 1, 0);
    camera.lookAt(position.x + 0.1, this.floor + 0.95, position.z - 0.12);
  }

  /** Its lamp gets out as far as its leaves are open. */
  private light(): void {
    const climate = this.parts.stage.climateOf(this.level.name) as Rooms;
    climate.lift = Math.max(this.leaves[5][0]!.opened, this.leaves[1][0]!.opened);
  }
}
