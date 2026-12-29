import * as THREE from "three";
import type { Climate } from "./climate";
import { Husk, MOMENTS, type Mould } from "./husk";
import { type Kind, KINDS } from "./haunts";
import type { Look } from "./looks";
import type { Materials } from "./materials";
import type { Errands } from "./paths";
import type { Disc, Point } from "./routes";

/** Who they were, and where they go round now. */
export interface Lost {
  /** As the game remembers it: no two of a zone have the same. */
  id: string;
  file: Kind;
  look: Look;
  /** Of the voice: below 1 deeper, above 1 higher. */
  pitch: number;
  /** Places of its zone, the first one being where it is found. */
  zone: readonly Point[];
  /** Whether it still calls as it did every morning. */
  calls?: boolean;
}

/** What one of them knows of the street in a frame. */
export interface World {
  /** The player as he is, only for what touches him. */
  player: { x: number; y: number; z: number };
  /** His eyes, for whoever has him. */
  eyes: THREE.Vector3;
  all: readonly Infected[];
  floor(x: number, z: number): number;
  /** Metres to the nearest wall or door. */
  room(x: number, z: number): number;
  /** Whether they go there at all. */
  within(x: number, z: number): boolean;
  /** Whether one walks straight from one place to the other. */
  open(ax: number, az: number, bx: number, bz: number): boolean;
  sees(who: Infected): boolean;
  errands: Errands;
  /** Whether nobody may get hold of him now: he has just got free, or somebody has him. */
  mercy: boolean;
  /** They let him through, and keep off whomever he leads. */
  shy: boolean;
  /** The hands of somebody have closed. */
  seize(who: Infected): void;
  cry(cry: Call, who: Infected): void;
}

/** What is heard of them. There is no recording of the last one yet. */
export type Call = "vaga" | "sospecha" | "persigue" | "agarra" | "empujado" | "cae" | "pregon";
export type Mood = "wander" | "suspect" | "chase" | "lose" | "lunge" | "hold" | "stunned" | "down" | "rising" | "dead";

const { clamp, damp, lerp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const between = ([least, most]: readonly [number, number]) => least + Math.random() * (most - least);

/** Seconds between two looks. */
const GLANCE = 0.1;
/** Seconds of doubt before it runs: from `near` metres to `far` ones. */
const DOUBT = { least: 0.1, near: 0.2, most: 0.5, at: [1.5, 4, 12] } as const;
/** Seconds without seeing him until it only goes where he was. */
const GONE = 0.5;
/** Seconds that it looks around for him, and that a mere suspicion lasts. */
const SEARCH = { lose: 5.5, suspect: 4 };
/** Seconds that nothing is of interest to one who has given up. */
const BORED = 6;
/** Seconds that it stands before him where it cannot get to him. */
const EDGE = 4;
/** It goes to have a look somewhat quicker than it wanders. */
const CURIOUS = 1.6;
/** Metres from middle to middle at which it lunges, at which its hands reach
 *  him, and at which it holds him; and what that gives before he gets free. */
const GRASP = { lunge: 1.25, reach: 1.1, hold: 0.75, loose: 0.06 };
/** Metres that the others keep from him meanwhile. */
const ALOOF = 1.5;
/** Metres within which it makes way for somebody it does not dare to touch, and how quickly. */
const YIELDS = { within: 1.2, pace: 2.2 };
/** Seconds that it stands there after the shove. */
export const STUNNED = 3;
/** What a blow does that does not knock it down, and a thing thrown at it: metres
 *  back, and seconds until it goes on. */
const REEL = { back: 0.6, seconds: 1.5 }, DAZE = { back: 0, seconds: 2.4 };
/** Seconds on the floor. It falls on its back: its head, its hips and its feet are
 *  so many metres behind where it stood, and need some room; meanwhile it turns
 *  so quickly to where there is any. */
const LAID = { seconds: [60, 120], along: [1, 0.33, -0.4], chest: 0.6, room: 0.22, carried: 0.3, turns: 0.4, rate: 10 } as const;
/** Radians from straight away from him, the preferred ones first. */
const AROUND = [0, 0.5, -0.5, 1, -1, 1.6, -1.6, 2.3, -2.3, Math.PI];
/** What it keeps free around itself: from walls, and from the others. */
const ROOM = 0.25, APART = 0.62;
/** Without this share of the way it should have made, it is stuck. */
const STUCK = { seconds: 2, share: 0.2 };
/** Between two calls or groans, in seconds. */
const PAUSE = { vaga: [6, 14], persigue: [2.5, 5], pregon: [35, 70] } as const;
/** Metres that it looks ahead for a straight way. Farther than that it follows the
 *  one it has asked for. */
const AHEAD = 18;
/** Metres up or down past which his arms do not get. */
const LEVEL = 1;

/** One of them, and what it is after. */
export class Infected extends Husk {
  mood: Mood = "wander";
  /** Whether it has him in sight. */
  seen = false;
  /** Where he was seen or heard last: it never knows more than that. */
  readonly clue = new THREE.Vector3();
  /** Metres that a shove carries it back. */
  shove = 0.9;
  private since = 0;
  private unseen = 0;
  private doubt = 0;
  private looked = 0;
  private edge = 0;
  private bored = 0;
  private glance = Math.random() * GLANCE;
  private resting = 1 + Math.random() * 4;
  private goal: Point;
  private going = 0;
  // The way that it follows, and what it knows about it.
  private way: Point[] = [];
  private at = 0;
  private straight = false;
  private asked = false;
  private check = 0;
  private detour: { disc: Disc; left: number } | null = null;
  private readonly mark = new THREE.Vector3();
  private tried = 0;
  private fails = 0;
  // Its voice.
  private groan = between([2, PAUSE.vaga[1]]);
  private calling = between([8, 30]);
  private pushed = 0;
  // What blows have done to it: at 1 it falls.
  private harm = 0;
  private blow: { back: number; seconds: number } = { back: 0, seconds: STUNNED };
  /** Where it turns while that carries it away. */
  private faces: number | null = null;
  private lasts = 0;

  constructor(
    readonly who: Lost,
    mould: Mould,
    clips: THREE.AnimationClip[],
    materials: Materials,
  ) {
    super(mould, who.look, clips, materials);
    this.shove = KINDS[who.file].shove ?? this.shove;
    this.goal = who.zone[0]!;
  }

  /** Whether it is after him with all it has. One that looks around is not. */
  get keen(): boolean {
    return this.mood === "chase" || this.mood === "lunge" || (this.mood === "lose" && !this.looked);
  }

  /** At a place of its zone, as if nothing had happened. */
  begin([x, z]: Point, floor: number): void {
    this.place(x, floor, z, Math.random() * Math.PI * 2);
    this.become("wander");
    this.fails = this.bored = this.doubt = this.going = this.harm = 0;
    this.seen = false;
    this.resting = 1 + Math.random() * 5;
  }

  /** On the floor where it was left.
   *  @param left seconds until it gets up, or none when it has been finished */
  lie(x: number, z: number, heading: number, floor: number, left?: number): void {
    this.place(x, floor, z, heading);
    this.finish();
    this.lay(false);
    if (left === undefined) return;
    this.mood = "down";
    this.since = MOMENTS.fall.end;
    this.lasts = this.since + left;
    this.pushed = 1;
    this.faces = null;
  }

  /** Seconds that it still lies there. */
  get left(): number {
    return this.mood === "down" ? Math.max(0, this.lasts - this.since) : 0;
  }

  finish(): void {
    this.become("dead");
    this.seen = false;
    this.lay(true);
  }

  /** Whether it is on the floor, where nobody bumps into it and no blow lands. */
  get lying(): boolean {
    return this.mood === "down" || this.mood === "dead" || (this.mood === "rising" && this.since < MOMENTS.get_up.up);
  }

  /** Whether it lies still and will get up again. */
  get down(): boolean {
    return this.mood === "down" && this.since > MOMENTS.fall.still;
  }

  /** Whether it knows nothing of him. */
  get unaware(): boolean {
    return !this.seen && (this.mood === "wander" || this.mood === "suspect" || this.mood === "lose");
  }

  /** The middle of its chest while it lies. */
  get chest(): THREE.Vector3 {
    const { position, heading } = this;
    return new THREE.Vector3(position.x + Math.sin(heading) * LAID.chest, position.y + 0.16, position.z + Math.cos(heading) * LAID.chest);
  }

  /** Time goes by where nobody sees it lie. */
  pass(dt: number): void {
    this.since += dt;
  }

  /** @param share of what it takes to knock it down
   *  @param from where the blow comes from
   *  @returns whether it falls */
  struck(share: number, from: { x: number; z: number }, world: World): boolean {
    this.harm += share;
    this.clue.set(from.x, 0, from.z);
    this.seen = false;
    this.pushed = 0;
    if (this.harm < 0.999) {
      this.reel(REEL, "pushed");
      world.cry("empujado", this);
      return false;
    }
    const way = this.toward(from);
    this.become("down");
    this.play("fall");
    this.blow = { back: LAID.carried, seconds: 0 };
    this.lasts = between(LAID.seconds);
    const { x, z } = this.position;
    const room = (one: number) => Math.min(...LAID.along.map((off) => world.room(x + Math.sin(one) * off, z + Math.cos(one) * off)));
    const ways = AROUND.map((turn) => way + turn);
    this.faces = ways.find((one) => room(one) > LAID.room) ?? ways.reduce((best, one) => (room(one) > room(best) ? one : best));
    return true;
  }

  /** Something small hits it, and for a moment it only stands there. */
  daze(from: { x: number; z: number }, world: World): void {
    this.clue.set(from.x, 0, from.z);
    this.seen = false;
    this.reel(DAZE, "notice");
    world.cry("sospecha", this);
  }

  private reel(blow: { back: number; seconds: number }, clip: "pushed" | "notice"): void {
    this.become("stunned");
    this.play(clip);
    this.pushed = 0;
    this.blow = blow;
    this.faces = this.toward(this.clue);
  }

  /** Too loud to wonder: it runs there. */
  rush(x: number, z: number, reach: number): void {
    const { mood, position, looked } = this;
    if (Math.hypot(x - position.x, z - position.z) > reach || !(mood === "wander" || mood === "suspect" || (mood === "lose" && looked))) return;
    this.clue.set(x, 0, z);
    this.become("lose");
  }

  /** A noise, if it is near enough. */
  hear(x: number, z: number, reach: number): void {
    if (Math.hypot(x - this.position.x, z - this.position.z) > reach) return;
    const { mood } = this;
    if (mood === "hold" || mood === "lunge" || mood === "down" || mood === "rising" || mood === "dead" || (mood === "chase" && this.seen)) return;
    this.clue.set(x, 0, z);
    if (mood === "wander") this.become("suspect");
    else if (mood === "stunned") return;
    else if (this.looked) {
      // It was looking around already: off it goes again.
      this.looked = 0;
      this.since = Math.max(this.since, MOMENTS.notice.end);
      this.reset();
    }
  }

  /** Let go of, one way or the other. */
  shoved(world: World): void {
    this.reel({ back: this.shove, seconds: STUNNED }, "pushed");
    this.faces = null;
    world.cry("empujado", this);
  }

  update(dt: number, world: World, climate: Climate, visible: boolean): void {
    if (this.mood === "dead" && this.since > 1) return this.still(climate, visible);
    if (dt > 0) {
      this.since += dt;
      this.bored = Math.max(0, this.bored - dt);
      if ((this.glance -= dt) <= 0) {
        this.glance = GLANCE;
        this.seen = !this.bored && this.mood !== "stunned" && this.mood !== "down" && this.mood !== "rising" && this.mood !== "dead" && world.sees(this);
      }
      if (this.seen) {
        this.clue.set(world.player.x, 0, world.player.z);
        this.unseen = 0;
      } else this.unseen += dt;
      if (this.mood === "down") this.fallen(dt, world);
      else this[this.mood](dt, world);
      this.voice(dt, world);
      this.clock(dt);
      this.keepApart(world);
      this.position.y = damp(this.position.y, world.floor(this.position.x, this.position.z), 14, dt);
    }
    this.gaze = this.mood === "lunge" || this.mood === "hold" ? world.eyes : null;
    this.pose(dt, climate, visible);
  }

  private become(mood: Mood): void {
    this.mood = mood;
    this.since = this.looked = this.edge = 0;
    this.rest = "idle";
    this.reset();
    if (mood === "wander") this.doubt = 0;
  }

  /** Forgets the way, not that it has got stuck. */
  private reset(): void {
    this.way = [];
    this.straight = false;
    this.check = this.tried = 0;
    this.mark.copy(this.position);
  }

  private get away(): number {
    return Math.hypot(this.clue.x - this.position.x, this.clue.z - this.position.z);
  }

  protected wander(dt: number, world: World): void {
    if (this.seen) return this.become("suspect");
    if (this.playing) return this.halt();
    if (this.resting > 0) {
      this.halt();
      this.resting -= dt;
      this.calling -= dt;
      if (this.who.calls && this.calling <= 0 && this.resting > 1.5) {
        this.calling = between(PAUSE.pregon);
        this.play("pregon");
      }
      return;
    }
    if (!this.go(this.goal[0], this.goal[1], this.pace.walk, 0.3, dt, world)) return;
    this.resting = Math.random() < 0.25 ? 0.4 : between([3, 9]);
    const { zone } = this.who;
    this.goal = zone[Math.floor(Math.random() * zone.length)]!;
    this.reset();
  }

  protected suspect(dt: number, world: World): void {
    if (this.since <= dt) {
      this.play("notice");
      world.cry("sospecha", this);
    }
    const { near, most, least, at } = DOUBT, { away } = this;
    this.doubt = Math.max(0, this.doubt + (this.seen ? dt : -dt / 2));
    const patience = away < at[1] ? lerp(least, near, smoothstep(away, at[0], at[1])) : lerp(near, most, smoothstep(away, at[1], at[2]));
    if (this.seen && this.doubt >= patience) return this.hunt(world);
    // First it freezes, then the head comes up, and the rest of it follows.
    if (this.since < MOMENTS.notice.end || this.seen) {
      this.halt();
      if (this.since > 0.25) this.turn(this.toward(this.clue), dt, 2.6);
      return;
    }
    this.scan(dt, world, this.pace.walk * CURIOUS, SEARCH.suspect);
  }

  protected chase(dt: number, world: World): void {
    const { player } = world, { position } = this;
    const away = Math.hypot(player.x - position.x, player.z - position.z);
    if (this.seen && away < (world.mercy ? ALOOF : GRASP.lunge) && Math.abs(player.y - position.y) < LEVEL) {
      if (world.mercy) {
        this.halt();
        this.turn(this.toward(this.clue), dt, 5);
        this.reset();
        if (world.shy && away < YIELDS.within) this.shift(((position.x - player.x) / away) * YIELDS.pace * dt, ((position.z - player.z) / away) * YIELDS.pace * dt, world);
        return;
      }
      if (world.room((player.x + position.x) / 2, (player.z + position.z) / 2) > 0.05) {
        this.become("lunge");
        this.play("grab");
        return;
      }
    }
    if (this.unseen > GONE) return this.become("lose");
    if (!this.go(this.clue.x, this.clue.z, this.pace.chase, 0.5, dt, world)) return;
    if (!this.seen) return this.become("lose");
    // He is where it does not get to: it stands there for a while.
    this.rest = "search";
    this.turn(this.toward(this.clue), dt, 4);
    if ((this.edge += dt) > EDGE) this.giveUp();
  }

  protected lose(dt: number, world: World): void {
    if (this.seen) {
      this.doubt += dt;
      if (this.doubt > DOUBT.near) this.hunt(world);
      else this.turn(this.toward(this.clue), dt, 4);
      return;
    }
    this.doubt = 0;
    this.scan(dt, world, this.pace.chase, SEARCH.lose);
  }

  /** Towards him while the arms come up, until they close or miss. */
  protected lunge(dt: number, world: World): void {
    const { player } = world, { position } = this;
    const dx = player.x - position.x, dz = player.z - position.z, away = Math.hypot(dx, dz);
    this.turn(Math.atan2(-dx, -dz), dt, 9);
    this.going = 0;
    const left = away - GRASP.hold;
    if (left > 0) this.shift((dx / away) * Math.min(left, 3.6 * dt), (dz / away) * Math.min(left, 3.6 * dt), world);
    if (this.since < MOMENTS.grab.contact) return;
    if (!world.mercy && away < GRASP.reach && Math.abs(player.y - position.y) < LEVEL) {
      this.become("hold");
      this.holding = true;
      world.cry("agarra", this);
      return world.seize(this);
    }
    this.stop();
    this.become("chase");
  }

  /** The horde says when it ends. */
  protected hold(dt: number, world: World): void {
    const { player } = world, { position } = this;
    const dx = player.x - position.x, dz = player.z - position.z, away = Math.hypot(dx, dz) || 1;
    this.turn(Math.atan2(-dx, -dz), dt, 9);
    const left = away - GRASP.hold - GRASP.loose * this.loose, step = clamp(left, -1.5 * dt, 1.5 * dt);
    this.shift((dx / away) * step, (dz / away) * step, world);
  }

  protected stunned(dt: number, world: World): void {
    this.carry(dt, MOMENTS.pushed.from, MOMENTS.pushed.until, world);
    if (this.since < this.blow.seconds) return;
    this.become("lose");
  }

  /** What hit it carries it back between two moments. */
  private carry(dt: number, from: number, until: number, world: World): void {
    if (this.faces !== null && this.since < LAID.turns) this.turn(this.faces, dt, LAID.rate, 14);
    const share = 1 - (1 - clamp((this.since - from) / (until - from), 0, 1)) ** 2.2;
    const back = (share - this.pushed) * this.blow.back;
    this.pushed = share;
    if (back > 0) this.shift(Math.sin(this.heading) * back, Math.cos(this.heading) * back, world, 0.2);
    // The clip has its own feet for this.
    this.moved = 0;
  }

  protected fallen(dt: number, world: World): void {
    this.carry(dt, 0, MOMENTS.fall.lands, world);
    if (this.since - dt < MOMENTS.fall.lands && this.since >= MOMENTS.fall.lands) world.cry("cae", this);
    if (this.since < this.lasts) return;
    this.become("rising");
    this.play("get_up");
  }

  /** It is as before, and has not forgotten where he was. */
  protected rising(): void {
    if (this.since < MOMENTS.get_up.end) return;
    this.harm = 0;
    this.become("lose");
  }

  protected dead(): void {}

  /** Goes to the last place that it knows of and looks around there. */
  private scan(dt: number, world: World, pace: number, seconds: number): void {
    if (!this.looked && !this.go(this.clue.x, this.clue.z, pace, 0.6, dt, world)) return;
    this.halt();
    this.rest = "search";
    if ((this.looked += dt) > seconds) this.become("wander");
  }

  private hunt(world: World): void {
    const again = this.mood === "lose";
    this.stop();
    this.become("chase");
    if (!again || this.groan < 1) this.call(world);
  }

  private giveUp(): void {
    this.become("wander");
    this.bored = BORED;
    this.fails = 0;
    this.seen = false;
    this.resting = 0;
  }

  private call(world: World): void {
    world.cry("persigue", this);
    this.groan = between(PAUSE.persigue);
  }

  private voice(dt: number, world: World): void {
    const { playing } = this;
    if (playing?.clip === "pregon") for (const call of MOMENTS.pregon.calls) if (playing.at <= call && playing.at + dt > call) world.cry("pregon", this);
    if ((this.groan -= dt) > 0) return;
    if (this.mood === "chase") this.call(world);
    else if (this.mood === "wander" && !playing) {
      world.cry("vaga", this);
      this.groan = between(PAUSE.vaga);
    } else this.groan = 1;
  }

  /** The heading towards a place. */
  private toward({ x, z }: { x: number; z: number }): number {
    return Math.atan2(this.position.x - x, this.position.z - z);
  }

  private turn(way: number, dt: number, rate: number, eager = 7): void {
    const gap = wrap(way - this.heading);
    const step = clamp(gap * (1 - Math.exp(-eager * dt)), -rate * dt, rate * dt);
    this.heading += step;
    this.turned += Math.abs(step);
  }

  private halt(): void {
    this.going = this.tried = 0;
    this.mark.copy(this.position);
  }

  /** A step on the way somewhere. Returns whether it is there, or as near as one gets. */
  private go(x: number, z: number, pace: number, near: number, dt: number, world: World): boolean {
    const { position } = this;
    if (Math.hypot(x - position.x, z - position.z) < near) {
      this.halt();
      return true;
    }
    const next = this.guide(x, z, dt, world);
    if (!next) {
      this.halt();
      return this.at > 0 && !this.asked;
    }
    // It leans away from the others, and goes where it faces: feet do not slide aside.
    let dx = next[0] - position.x, dz = next[1] - position.z;
    const length = Math.hypot(dx, dz) || 1;
    dx /= length;
    dz /= length;
    for (const other of world.all) {
      const ox = position.x - other.position.x, oz = position.z - other.position.z, off = Math.hypot(ox, oz);
      if (other === this || off > 1.5 || off < 1e-3) continue;
      const lean = (1.5 - off) * 0.9, side = Math.sign(dx * oz - dz * ox) || 1;
      dx += (ox / off) * lean * 0.5 - dz * side * lean * 0.5;
      dz += (oz / off) * lean * 0.5 + dx * side * lean * 0.5;
    }
    const way = Math.atan2(-dx, -dz);
    this.turn(way, dt, pace > 1 ? 6 : 2.4);
    const ahead = Math.max(0, Math.cos(wrap(way - this.heading)));
    const wanted = pace * (ahead > 0.5 ? ahead : 0);
    this.going += clamp(wanted - this.going, -9 * dt, 4.5 * dt);
    const step = this.going * dt;
    if (step > 0) this.shift(-Math.sin(this.heading) * step, -Math.cos(this.heading) * step, world);

    if ((this.tried += dt) < STUCK.seconds) return false;
    const made = Math.hypot(position.x - this.mark.x, position.z - this.mark.z);
    this.mark.copy(position);
    this.tried = 0;
    if (made > pace * STUCK.seconds * STUCK.share) this.fails = 0;
    else if (++this.fails > 1) this.giveUp();
    else {
      const disc = { x: position.x + dx * 0.5, z: position.z + dz * 0.5, radius: 0.7 };
      this.detour = { disc, left: 4 };
      this.way = [];
      this.check = 0;
    }
    return false;
  }

  /** Where to head for now: the place itself, or the next corner before it. */
  private guide(x: number, z: number, dt: number, world: World): Point | null {
    const { position, way } = this;
    if (this.detour && (this.detour.left -= dt) <= 0) this.detour = null;
    if ((this.check -= dt) <= 0) {
      this.check = 0.15 + Math.random() * 0.06; // not all of them in the same frame
      const left = Math.hypot(x - position.x, z - position.z);
      this.straight = !this.detour && left < AHEAD && world.open(position.x, position.z, x, z);
      if (this.straight) this.way = [];
      else {
        const end = way.at(-1);
        if (!this.asked && (!end || Math.hypot(end[0] - x, end[1] - z) > Math.max(1.2, left * 0.25))) this.ask(x, z, world);
        for (let k = Math.min(way.length - 1, this.at + 9); k > this.at; k--) {
          if (!world.open(position.x, position.z, ...way[k]!)) continue;
          this.at = k;
          break;
        }
      }
    }
    if (this.straight) return [x, z];
    const next = way[this.at];
    if (!next) return null;
    if (Math.hypot(next[0] - position.x, next[1] - position.z) > 0.25) return next;
    return way[++this.at] ?? null;
  }

  private ask(x: number, z: number, world: World): void {
    const { position } = this;
    this.asked = true;
    world.errands.ask({
      who: this,
      from: [position.x, position.z],
      to: [x, z],
      avoid: this.detour?.disc ?? null,
      done: (path) => {
        this.asked = false;
        this.way = path;
        this.at = 0;
      },
    });
  }

  /** One short move, pushed out of whatever it touches so that it slides along. */
  private shift(dx: number, dz: number, { room, within }: World, keep = ROOM): void {
    const { position } = this;
    let x = position.x + dx, z = position.z + dz;
    for (let i = 0; i < 3; i++) {
      const gap = room(x, z);
      if (gap >= keep) break;
      const h = 0.05;
      const gx = room(x + h, z) - room(x - h, z), gz = room(x, z + h) - room(x, z - h);
      const slope = Math.hypot(gx, gz);
      if (slope < 1e-4) break;
      x += (gx / slope) * (keep - gap);
      z += (gz / slope) * (keep - gap);
    }
    const length = Math.hypot(dx, dz), far = Math.hypot(x - position.x, z - position.z);
    // Being pushed out never carries it farther than it wanted to go.
    const share = Math.min(1, (length * 1.05 + 1e-4) / (far || 1));
    x = position.x + (x - position.x) * share;
    z = position.z + (z - position.z) * share;
    if (room(x, z) < Math.min(keep - 0.03, room(position.x, position.z)) || (!within(x, z) && within(position.x, position.z))) return;
    this.moved += Math.hypot(x - position.x, z - position.z);
    position.x = x;
    position.z = z;
  }

  /** Nobody stands in anybody else. */
  private keepApart(world: World): void {
    const { position } = this;
    for (const other of world.all) {
      if (other === this || other.lying || this.lying || this.mood === "hold" || this.mood === "lunge") continue;
      const dx = position.x - other.position.x, dz = position.z - other.position.z, off = Math.hypot(dx, dz);
      if (off >= APART || off < 1e-3) continue;
      const step = Math.min(0.02, (APART - off) / 2);
      const moved = this.moved;
      this.shift((dx / off) * step, (dz / off) * step, world);
      this.moved = moved;
    }
  }
}
