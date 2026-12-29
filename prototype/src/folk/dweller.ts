import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import type { Climate } from "../climate";
import type { Materials } from "../materials";
import { type Around, Person } from "../person";
import type { StoryView } from "../story/types";
import type { Habit, Resident } from "./cast";
import type { Say } from "./lines";

const { smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const facing = ([x, z]: Habit["looks"]) => Math.atan2(-x, -z);

/** How far the head comes down for a gesture, in metres of somebody of full size.
 *  Whoever does one of these keeps the place and only turns the head. */
const LOW: Record<string, number> = { rest: 0.36, warm: 0.38, mend: 0.36, listen: 0.36, cradle: 0.36, sofa: 0.46, wounded: 0.22, sleep: 1.4 };
/** Radius of a body: nobody likes a face right before theirs. */
const GIRTH = 0.27;
/** How far ahead of a seat the knees are, and the room that they need. */
const KNEES = { ahead: 0.4, radius: 0.17 };
/** Metres within which somebody turns to him, and past which they forget him. */
const NEAR = { turn: 2.6, forget: 3.8, gone: 9 };
/** Seconds that he has their attention when he comes in, and that they wait for
 *  whoever stands in their way before they go back. */
const NOTICES = 3.2, PATIENCE = 2.5;
/** At home nobody hurries. */
const STROLL = 0.72;
/** Seconds that somebody waves who calls from afar, and how far they turn for it. */
const WAVES = 2.6, LEANS = 0.9;
/** Seconds between two coughs. */
const COUGHS = [16, 40] as const;

/** What has been said, and how often; and how often each has called. They remember it
 *  when he comes back to the zone, though they have been loaded again. */
const TOLD = new Map<Say, number>(), CALLED = new Map<Resident, number>();

export const NEEDED = ["idle", "walk", "talk", "give", "cough", "wave"];

/** Somebody who has lasted: stays at a place of their own, does there what there
 *  is to do, and sometimes goes to another one. */
export class Dweller extends Person {
  /** Whether they lie: nobody wakes them by looking at them. */
  lying = false;
  /** Where they are, or where they are going. */
  private habit!: Habit;
  private at = 0;
  /** From one place to the other: which point of the way is next, and the sense.
   *  Null while they are at one of their places. */
  private walks: { next: number; sense: 1 | -1 } | null = null;
  private stayed = 0;
  private held = 0;
  private aside = 0;
  private alone = Infinity;
  private turning = false;
  private noticed = false;
  /** Seconds that they still turn to whoever they have called. */
  private hailing = 0;
  private called = false;
  private cough = COUGHS[0] + Math.random() * (COUGHS[1] - COUGHS[0]);
  private readonly mine: Around;
  private readonly size: number;
  /** Height of the floor of their home. */
  private readonly ground: number;

  /** @param inside 1 in a building, 0 under the sky */
  constructor(readonly who: Resident, gltf: GLTF, clips: THREE.AnimationClip[], materials: Materials, inside: 0 | 1, floor: number, private readonly story: () => StoryView) {
    super({ file: who.file, name: who.name, words: who.words, lines: [] }, gltf, clips, materials, inside);
    this.size = this.tall / 1.733;
    this.ground = who.floor ?? floor;
    this.mine = { player: { x: 0, y: 0, z: 0, eyes: 0 }, people: [], floor: () => this.base + (this.habit.up ?? 0), room: () => Infinity, time: 0 };
    this.settle(this.fitting);
  }

  /** Height of the floor under them. */
  get base(): number {
    return this.habit?.floor ?? this.ground;
  }

  /** Whether they are here at all. */
  get here(): boolean {
    return this.who.when?.(this.story()) ?? true;
  }

  /** The first of their places that goes with what has happened. */
  private get fitting(): number {
    return Math.max(0, this.who.habits.findIndex(({ when }) => !when || when(this.story())));
  }

  /** Something has happened: they may belong somewhere else now. The first time on
   *  foot, where there is a way; otherwise nobody sees it. */
  heed(): void {
    const { habit, who, walks, fitting } = this;
    if (!habit.when || habit.when(this.story()) || (walks && fitting === 1)) return;
    if (!who.way || this.at !== 0 || fitting !== 1) return this.settle(fitting);
    const [x, z] = who.way[0]!, next = who.habits[1]!;
    this.habit = next;
    this.place(x, z, facing([who.way[1]![0] - x, who.way[1]![1] - z]), next.floor ?? this.ground);
    this.walks = { next: 1, sense: 1 };
    this.held = 0;
    this.turning = false;
  }

  /** At the first of their two places, and not on the way. */
  get waits(): boolean {
    return !this.walks && this.at === 0;
  }

  get walking(): boolean {
    return this.walks !== null;
  }

  /** Goes after him at once. */
  follow(): void {
    if (this.waits) this.leave();
  }

  /** Looks at him. */
  stare(seconds: number): void {
    this.attention = Math.max(this.attention, seconds);
  }

  get seated(): boolean {
    return !this.walks && this.habit.clip in LOW;
  }
  private get low(): number {
    return this.walks ? 0 : (LOW[this.habit.clip] ?? 0) * this.size;
  }

  override get y(): number {
    // The chest; the head of whoever sits, which shows over the back of a pew.
    return this.lying ? this.position.y + 0.18 : this.position.y + this.tall * (this.seated ? 0.84 : 0.72) - this.low;
  }

  /** Metres from a point to the body, or to the knees of whoever sits. */
  gap(x: number, z: number): number {
    const { position, heading } = this;
    const body = Math.hypot(position.x - x, position.z - z) - this.radius;
    if (!this.seated || this.lying) return body;
    return Math.min(body, Math.hypot(position.x - Math.sin(heading) * KNEES.ahead - x, position.z - Math.cos(heading) * KNEES.ahead - z) - KNEES.radius);
  }

  /** Is at one of their places at once. Only while nobody looks. */
  settle(index: number): void {
    const habit = (this.habit = this.who.habits[(this.at = index)]!);
    this.walks = null;
    this.stayed = 0;
    this.turning = false;
    this.lying = habit.clip === "sleep";
    this.radius = GIRTH;
    this.clip = habit.clip;
    this.place(...habit.at, facing(habit.looks), this.base + (habit.up ?? 0));
  }

  /** He has been away: life has gone on. */
  live(): void {
    const { habits } = this.who;
    if (habits.length < 2) return;
    if (habits.some(({ when }) => when)) return this.settle(this.fitting);
    const weak = this.who.file === "madre" && this.story().hunger("madre") > 1 ? habits.findIndex(({ still }) => still) : -1;
    this.settle(weak >= 0 ? weak : (this.at + 1 + Math.floor(Math.random() * (habits.length - 1))) % habits.length);
  }

  /** What has been said counts for that day only, news apart. */
  forget(): void {
    for (const say of this.who.lines) if (!say.once) TOLD.delete(say);
    this.called = false;
  }

  /** What they call out now that he is so near, if they do. */
  hail(away: number): string {
    const { calls, name } = this.who;
    if (!calls) return "";
    if (away > calls.within * 1.8) this.called = false;
    if (this.called || away > calls.within) return "";
    this.called = true;
    const before = CALLED.get(this.who) ?? 0;
    CALLED.set(this.who, before + 1);
    const words = calls.words[before % calls.words.length]!;
    this.hailing = WAVES;
    this.play(this.habit.clip === "guard" ? "talk" : "wave", WAVES - 0.6);
    return name ? `${name}: ${words}` : words;
  }

  /** The first line that fits and that he has heard least. */
  override greet(): string {
    const now = { story: this.story(), doing: this.walks ? "walk" : this.habit.clip };
    let best: Say | null = null, least = Infinity;
    for (const say of this.who.lines) {
      const times = TOLD.get(say) ?? 0;
      if (times < (say.once ? 1 : least) && times < least && (say.when?.(now) ?? true)) [best, least] = [say, times];
    }
    if (!best) return "";
    TOLD.set(best, least + 1);
    this.attention = 4.5;
    if (!this.seated) this.play("talk", 2.2);
    return this.who.name ? `${this.who.name}: ${best.words}` : best.words;
  }

  /** Hands over what was agreed. */
  hand(): void {
    this.attention = 6;
    if (!this.seated) this.play("give", 5.6);
  }

  override update(dt: number, around: Around, climate: Climate, seen: boolean): void {
    // Seated eyes are lower than the body knows, and the ones of a sleeper are shut.
    const { mine } = this, { player } = around;
    Object.assign(mine.player, player);
    mine.player.eyes += this.low;
    if (this.lying) mine.player.y = -1e6;
    // Whoever suspects him does not take the eyes off him.
    if (this.who.file === "centinela" && this.story().has("sospecha") && this.toward(around).away < 9) this.attention = Math.max(this.attention, 0.5);
    mine.time = around.time;
    mine.room = around.room;
    super.update(dt, mine, climate, seen);
  }

  protected decide(dt: number, around: Around): void {
    const { way, away } = this.toward(around);
    if (away > NEAR.gone) this.noticed = false;
    const { notices = 0 } = this.who;
    if (away < notices && !this.noticed) {
      this.noticed = true;
      this.attention = Math.max(this.attention, NOTICES);
    }
    if (this.who.coughs && !this.lying && (this.cough -= dt) < 0 && !this.busy && !this.attention) {
      this.cough = COUGHS[0] + Math.random() * (COUGHS[1] - COUGHS[0]);
      if (!this.seated) this.play("cough", 4.3);
    }
    this.speed = 0;
    if (this.walks) return this.walk(dt, this.walks, way, away, around);
    this.stayed += dt;
    if (this.seated) return;
    if (this.hailing > 0) {
      // Also down into the street, as far as a rail lets them turn.
      this.hailing -= dt;
      const straight = facing(this.habit.looks);
      return this.turn(straight + THREE.MathUtils.clamp(wrap(way - straight), -LEANS, LEANS), dt);
    }

    // Turns round for whoever stays behind them, and back once he has gone.
    const home = facing(this.habit.looks), off = Math.abs(wrap(way - this.heading));
    const { works } = this.who;
    this.aside = !works && away < NEAR.turn && off > 0.9 ? this.aside + dt : 0;
    this.alone = away < NEAR.forget && !(works && !this.attention) ? 0 : this.alone + dt;
    if ((this.attention && off > 0.3) || this.aside > 0.5) this.turning = true;
    else if (this.alone > 2 && !this.attention) this.turning = false;
    this.turn(this.turning ? way : home, dt);
    this.clip = !this.turning && Math.abs(wrap(home - this.heading)) < 0.12 ? this.habit.clip : "idle";
    if (this.who.way && this.stayed > (this.who.stay ?? 60) && this.alone > 6) this.leave();
  }

  /** Off to the other place. */
  private leave(): void {
    if (this.habit.still) return;
    this.walks = this.at === 0 ? { next: 0, sense: 1 } : { next: this.who.way!.length - 1, sense: -1 };
    this.held = 0;
    this.turning = false;
  }

  private walk(dt: number, walks: { next: number; sense: 1 | -1 }, way: number, away: number, { room }: Around): void {
    this.clip = "idle";
    // Whoever is spoken to stands still.
    if (this.attention) return this.turn(way, dt);
    const { position, who } = this, points = who.way!, end = walks.sense > 0 ? 1 : 0;
    const last = walks.next < 0 || walks.next >= points.length;
    const [x, z] = last ? who.habits[end]!.at : points[walks.next]!;
    const gap = Math.hypot(x - position.x, z - position.z);
    if (gap < (last ? 0.05 : 0.22)) {
      if (!last) return void (walks.next += walks.sense);
      this.walks = null;
      this.habit = who.habits[(this.at = end)]!;
      this.stayed = 0;
      return;
    }
    const course = Math.atan2(position.x - x, position.z - z), off = Math.abs(wrap(course - this.heading));
    this.turn(course, dt, 3.2);
    const blocked = away < 0.8 && Math.abs(wrap(way - course)) < 1;
    this.held = blocked ? this.held + dt : 0;
    if (this.held > PATIENCE) {
      // Somebody stays in the way: back to where they came from.
      this.held = 0;
      this.walks = { next: Math.min(points.length - 1, Math.max(0, walks.next - walks.sense)), sense: walks.sense > 0 ? -1 : 1 };
      return;
    }
    if (blocked) return;
    const speed = this.pace * STROLL * smoothstep(1.2 - off, 0, 0.9) * Math.min(1, 0.3 + gap * 1.6);
    // The last steps end against a wall or a counter, where nobody walks by himself.
    if (last && gap < 0.4 && room(position.x, position.z) < 0.32) {
      position.x += ((x - position.x) / gap) * speed * dt;
      position.z += ((z - position.z) / gap) * speed * dt;
    } else this.speed = speed;
  }

  dispose(): void {
    for (const part of this.parts) {
      part.geometry.dispose();
      part.skeleton.dispose();
      (part.material as THREE.Material).dispose();
    }
    this.group.removeFromParent();
  }
}
