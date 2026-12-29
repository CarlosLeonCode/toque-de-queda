import { MathUtils } from "three";
import type { Terrain } from "./terrain";
import type { Build } from "./vehicles";

/** Seconds of one step. Every frame takes as many as fit in it, so that a vehicle
 *  goes the same way on any screen. */
export const STEP = 1 / 120;

/** What whoever drives it wants. */
export interface Wants {
  /** From 0 to 1. */
  gas: number;
  brake: number;
  /** From -1, right, to 1, left. */
  turn: number;
  hand: boolean;
}
export const NOTHING: Wants = { gas: 0, brake: 0, turn: 0, hand: false };

/** Where it is, for the picture. */
export interface Pose {
  x: number;
  y: number;
  z: number;
  yaw: number;
  /** Radians: the nose up, and the whole of it to its left. */
  pitch: number;
  roll: number;
  /** Of the front wheel, to the left. */
  steer: number;
  /** Metres that its wheels have rolled. */
  rolled: number;
  /** Radians of its second body, against the first: to the left, and nose up. */
  bend: number;
  dip: number;
}
/** Somewhere to stand. Without `tail`, both bodies look the same way. */
interface Stand {
  x: number;
  z: number;
  yaw: number;
  tail?: number;
}

const GRAVITY = 9.8;
/** Seconds that it stands before S takes it backwards. */
const REVERSE = 0.18;
/** Metres that a disc may be inside something without anybody noticing. */
const SKIN = 0.004, SLOP = 0.02;
/** It is wedged when somebody has tried for `after` seconds both ahead and back and
 *  it has not got `moves` metres away, counting only while it is slower than
 *  `still`: then it squeezes by, so many metres more per
 *  second up to `most`, and turns on the spot, in radians per second. Nobody has to
 *  be left standing across a narrow street. */
const WEDGED = { after: 0.3, moves: 1.4, still: 0.3, more: 0.1, most: 0.1, turn: 0.55 };
/** How far aside it asks which way is out, in metres. */
const PROBE = 0.07;
/** Metres per second into something: from here on it is felt, and here it is a
 *  crash that stops it. */
export const KNOCK = { felt: 1.6, hard: 7.5 };
/** What scraping along something costs, per second: straight on, and just touching. */
const SCRAPE = { along: 0.7, into: 13 };
/** What the hand brake lets the rear wheels slide, and how it comes back, per second. */
const SLIDE = { share: 0.9, spin: 0.55, loose: 1.9, back: 7 };
/** The most that two wheels lean, and how much a car is thrown out of a bend. */
const LEAN = { most: 0.72, quick: 7.5, body: 0.0075 };
/** Metres of a kerb that shake it, and the speed that it keeps. */
const KERB = { high: 0.07, keeps: 0.95, pause: 0.25 };

const { clamp, damp, lerp } = MathUtils;
/** What it remembers of the way that it has come: a place every so many metres or
 *  radians. Wedged for `after` seconds, it goes back along it for `long` metres. */
const TRAIL = { step: 0.15, turn: 0.1, most: 120, after: 1.1, long: 2.2, pace: 1.2 };
/** Metres to its front from which on it goes further back, and turns more slowly
 *  where it is wedged. */
const SHORT = 2.6;
/** How a second body is kept in line when it is pushed, per metre. */
const LINE = 0.45;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** One end of it on its springs. */
class Axle {
  y = 0;
  fall = 0;
  settle(floor: number): void {
    this.y = floor;
    this.fall = 0;
  }
  step(floor: number, [stiff, damped]: Build["spring"]): void {
    this.fall += (stiff * (floor - this.y) - damped * this.fall) * STEP;
    this.y += this.fall * STEP;
  }
}

/** How a vehicle goes over a terrain. No physics library: a front wheel that turns
 *  it, tyres that hold it up to a point, and discs that slide along whatever is there. */
export class Motion {
  x = 0;
  z = 0;
  yaw = 0;
  /** Where its second body looks. */
  tail = 0;
  /** Metres per second: ahead, and to the left besides what its rear wheels allow. */
  speed = 0;
  drift = 0;
  /** From -1 to 1, how far the bar or the wheel is turned. */
  wheel = 0;
  steer = 0;
  lean = 0;
  rolled = 0;
  /** What it bumps into: metres per second straight into it, and where that is. */
  onKnock: (speed: number, x: number, z: number) => void = () => {};
  /** It goes up or down a kerb, so many metres. */
  onKerb: (high: number) => void = () => {};
  private rate = 0;
  private squat = 0;
  private tilt = 0;
  private readonly front = new Axle();
  private readonly rear = new Axle();
  private readonly left = new Axle();
  private readonly right = new Axle();
  private readonly end = new Axle();
  private stood = 0;
  /** Seconds since it last touched something, and since the last kerb. */
  private apart = 1;
  private kerb = 1;
  /** Seconds that somebody has tried to move it either way, and since where. */
  private readonly tried = { ahead: 0, back: 0 };
  private since = { x: 0, z: 0 };
  private readonly trail: Required<Stand>[] = [];
  /** Metres that it still has to go back. */
  private retreat = 0;
  private rest = 0;
  private last: Pose;
  /** Whoever walks beside it takes room as well. */
  beside: Build["discs"][number] | null = null;

  constructor(
    readonly build: Build,
    /** Radians that it leans by itself, on its stand. */
    public stand = 0,
  ) {
    this.last = this.pose();
  }

  /** Puts it down somewhere, at rest. */
  place(x: number, z: number, yaw: number, terrain: Terrain, bend = 0): void {
    Object.assign(this, { x, z, yaw, tail: yaw + bend, speed: 0, drift: 0, rate: 0, squat: 0, tilt: 0, rest: 0, apart: 1, lean: this.stand });
    const [front, rear, left, right] = this.floors(terrain);
    this.front.settle(front);
    this.rear.settle(rear);
    this.left.settle(left);
    this.right.settle(right);
    this.end.settle(this.under(terrain));
    this.last = this.pose();
    this.trail.length = this.tried.ahead = this.tried.back = this.retreat = 0;
  }

  /** Somebody tips it by hand, standing. */
  tip(lean: number, steer: number): void {
    this.lean = lean;
    this.steer = steer;
    this.rest = 0;
    this.last = this.pose();
  }

  /** Seconds that it has been so, whatever he did. */
  private get wedged(): number {
    return Math.min(this.tried.ahead, this.tried.back);
  }

  private get discs(): Build["discs"] {
    return this.beside ? [...this.build.discs, this.beside] : this.build.discs;
  }

  /** Radians between its two bodies. */
  get bend(): number {
    return this.build.trailer ? wrap(this.tail - this.yaw) : 0;
  }

  /** The road under the axle of the second one. */
  private under(terrain: Terrain): number {
    const { x, z, tail, build } = this, along = build.trailer?.axle ?? 0;
    return terrain.floor(x - Math.sin(tail) * along, z - Math.cos(tail) * along);
  }

  /** Metres per second that it covers, whichever way. */
  get pace(): number {
    return Math.hypot(this.speed, this.drift);
  }

  /** Which way it goes over the ground, in metres per second. */
  velocity(out: { x: number; z: number }): void {
    const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw), aside = this.drift - this.rate * this.build.axles[1];
    out.x = -sin * this.speed - cos * aside;
    out.z = -cos * this.speed + sin * aside;
  }

  /** @param pace the most that it does right now, when somebody only pushes it */
  update(dt: number, wants: Wants, terrain: Terrain, pace?: number): void {
    this.rest += dt;
    while (this.rest >= STEP) {
      this.rest -= STEP;
      this.last = this.pose();
      this.step(wants, terrain, pace);
    }
  }

  /** Between the last two steps, just as far as the clock has got. */
  get now(): Pose {
    const { last } = this, next = this.pose(), t = this.rest / STEP;
    return {
      x: lerp(last.x, next.x, t),
      y: lerp(last.y, next.y, t),
      z: lerp(last.z, next.z, t),
      yaw: last.yaw + wrap(next.yaw - last.yaw) * t,
      pitch: lerp(last.pitch, next.pitch, t),
      roll: lerp(last.roll, next.roll, t),
      steer: lerp(last.steer, next.steer, t),
      rolled: lerp(last.rolled, next.rolled, t),
      bend: lerp(last.bend, next.bend, t),
      dip: lerp(last.dip, next.dip, t),
    };
  }

  private pose(): Pose {
    const { front, rear, left, right, build, x, z, yaw, steer, rolled } = this, [ahead, behind] = build.axles;
    const slope = (front.y - rear.y) / (ahead - behind), y = rear.y - slope * behind + (build.track ? (left.y + right.y) / 2 : 0);
    return {
      x, z, yaw, steer, rolled, y,
      bend: this.bend,
      dip: build.trailer ? Math.atan((this.end.y - y) / build.trailer.axle) : 0,
      pitch: Math.atan(slope) + this.squat,
      roll: this.lean + this.tilt + (build.track ? Math.atan((right.y - left.y) / (2 * build.track)) : 0),
    };
  }

  /** Under the front, the rear, and what each side is higher than the middle. */
  private floors(terrain: Terrain): [front: number, rear: number, left: number, right: number] {
    const { x, z, yaw, build } = this, { axles: [ahead, behind], track } = build;
    const sin = Math.sin(yaw), cos = Math.cos(yaw);
    const at = (along: number, aside: number) => terrain.floor(x - sin * along - cos * aside, z - cos * along + sin * aside);
    if (!track) return [at(ahead, 0), at(behind, 0), 0, 0];
    const [a, b, c, d] = [at(ahead, track), at(ahead, -track), at(behind, track), at(behind, -track)];
    const front = (a + b) / 2, rear = (c + d) / 2, middle = (front + rear) / 2;
    return [front, rear, (a + c) / 2 - middle, (b + d) / 2 - middle];
  }

  private step(wants: Wants, terrain: Terrain, pace?: number): void {
    const { build } = this;
    if (this.retreat > 0) return this.goBack(terrain);
    const before = this.speed;
    this.speed = this.thrust(wants, pace);
    const { speed } = this, fast = Math.abs(speed);

    // The faster it goes, the less the front wheel turns: never more than the tyres hold.
    const long = build.axles[0] - build.axles[1];
    const most = Math.min(build.turn, Math.atan((build.grip * long) / Math.max(1, speed * speed)));
    const quick = build.quick * (wants.turn * this.wheel < 0 || !wants.turn ? 1.7 : 1);
    this.wheel += clamp(wants.turn - this.wheel, -quick * STEP, quick * STEP);
    this.steer = damp(this.steer, this.wheel * most, 22, STEP);
    let rate = (speed * Math.tan(this.steer)) / long;
    const slides = wants.hand && fast > 3;
    if (slides) {
      rate *= 1 + SLIDE.spin;
      this.drift -= speed * rate * SLIDE.share * STEP;
    }
    this.drift = damp(this.drift, 0, slides ? SLIDE.loose : SLIDE.back, STEP);
    this.rate = damp(this.rate, rate, 26, STEP);

    const from = { x: this.x, z: this.z, yaw: this.yaw, tail: this.tail }, way = { x: 0, z: 0 };
    this.velocity(way);
    this.x += way.x * STEP;
    this.z += way.z * STEP;
    this.yaw += this.rate * STEP;
    if (this.wedged > WEDGED.after) this.yaw += wants.turn * (wants.gas ? 1 : -1) * WEDGED.turn * Math.min(1, SHORT / this.long) * STEP;
    this.tow(way);
    this.rolled += speed * STEP;
    this.apart += STEP;
    this.collide(terrain, from, way, clamp((this.wedged - WEDGED.after) * WEDGED.more, 0, WEDGED.most));
    const { tried } = this;
    if (Math.hypot(this.x - this.since.x, this.z - this.since.z) > WEDGED.moves) {
      this.since = { x: this.x, z: this.z };
      tried.ahead = tried.back = 0;
    } else if (!wants.hand && Math.hypot(this.x - from.x, this.z - from.z) < WEDGED.still * STEP) {
      if (wants.gas) tried.ahead += STEP;
      else if (wants.brake) tried.back += STEP;
    }
    this.ride(terrain, before);
    const { trail } = this, end = trail.at(-1);
    if (!end || Math.hypot(this.x - end.x, this.z - end.z) > TRAIL.step || Math.abs(wrap(this.yaw - end.yaw)) > TRAIL.turn) {
      // Whatever it has done since it was here before leads nowhere.
      const again = trail.findIndex(({ x, z, yaw, tail }) => Math.abs(wrap(this.tail - tail)) < TRAIL.turn * 3 && Math.hypot(this.x - x, this.z - z) < TRAIL.step * 1.6 && Math.abs(wrap(this.yaw - yaw)) < TRAIL.turn * 3);
      if (again >= 0 && again < trail.length - 4) trail.length = again + 1;
      trail.push({ x: this.x, z: this.z, yaw: this.yaw, tail: this.tail });
      if (trail.length > TRAIL.most) trail.shift();
    }
    if (this.wedged > TRAIL.after) this.retreat = TRAIL.long * Math.max(1, this.long / SHORT / 1.6);
  }

  /** Metres from its middle to its front. */
  private get long(): number {
    const [ahead, , radius] = this.build.discs[0]!;
    return ahead + radius;
  }

  /** The second body goes where the hinge takes it, and its wheels where they look.
   *  Pushed back it would fold up: somebody who only presses S wants it in line. */
  private tow(way: { x: number; z: number }): void {
    const { trailer } = this.build;
    if (!trailer) return void (this.tail = this.yaw);
    this.tail += ((way.z * Math.sin(this.tail) - way.x * Math.cos(this.tail)) / -trailer.axle) * STEP;
    const bend = this.speed < 0 ? damp(this.bend, 0, -this.speed * LINE, STEP) : this.bend;
    this.tail = this.yaw + clamp(bend, -trailer.most, trailer.most);
  }

  /** There was room where it came from, so that is a way out of anything. */
  private goBack(terrain: Terrain): void {
    const { trail } = this, to = trail.at(-1);
    this.speed = this.drift = this.rate = this.tried.ahead = this.tried.back = 0;
    if (!to) this.retreat = 0;
    else {
      const dx = to.x - this.x, dz = to.z - this.z, turn = wrap(to.yaw - this.yaw), swing = wrap(to.tail - this.tail);
      const left = Math.max(Math.hypot(dx, dz), Math.max(Math.abs(turn), Math.abs(swing)) * Math.max(1, this.long / SHORT));
      const share = left > TRAIL.pace * STEP ? (TRAIL.pace * STEP) / left : 1;
      this.x += dx * share;
      this.z += dz * share;
      this.yaw += turn * share;
      this.tail += swing * share;
      this.retreat -= Math.hypot(dx, dz) * share;
      if (share === 1) trail.pop();
      this.since = { x: this.x, z: this.z };
    }
    this.ride(terrain, 0);
  }

  /** What the engine, the brakes and the road make of its speed. */
  private thrust({ gas, brake, hand }: Wants, pace?: number): number {
    const { build, speed } = this, top = Math.min(build.top, pace ?? Infinity), back = Math.min(build.back, pace ?? Infinity);
    const toward = (goal: number, by: number) => (speed < goal ? Math.min(goal, speed + by * STEP) : Math.max(goal, speed - by * STEP));
    this.stood = Math.abs(speed) < 0.05 ? this.stood + STEP : 0;
    if (hand) return toward(0, build.hand);
    if (gas > brake) {
      if (speed < 0) return toward(0, build.brake);
      if (speed > top) return toward(top, build.drag * 3);
      return Math.min(top, speed + build.power * gas * (1 - (speed / top) ** 2 * 0.985) * STEP);
    }
    if (brake) {
      if (speed > 0) return toward(0, build.brake * brake);
      return this.stood && this.stood < REVERSE ? 0 : Math.max(-back, speed - build.power * 0.55 * (1 - (speed / back) ** 2 * 0.985) * STEP);
    }
    // Rolling out, it stops for good instead of creeping.
    return toward(0, build.drag + Math.abs(speed) * 0.09);
  }

  /** Out of whatever it touches, turning along it. Where there is no way out it
   *  stays where it was: that place was free.
   *  @param slim metres that it may squeeze by */
  private collide(terrain: Terrain, from: Required<Stand>, way: { x: number; z: number }, slim: number): void {
    const { build, discs } = this, { trailer } = build, slop = SLOP + slim, all = trailer ? [...discs, ...trailer.discs] : discs;
    // How readily a push at one end turns it instead of moving it.
    const reach = (build.axles[0] - build.axles[1]) / 2, swing = 1 / (reach * reach * 0.85);
    let nx = 0, nz = 0, atX = 0, atZ = 0;
    for (let round = 0; round < 6; round++) {
      let clear = true;
      for (let i = 0; i < all.length; i++) {
        const [ahead, aside, radius] = all[i]!, first = i < discs.length, angle = first ? this.yaw : this.tail, sin = Math.sin(angle), cos = Math.cos(angle);
        const ox = -sin * ahead - cos * aside, oz = -cos * ahead + sin * aside, x = this.x + ox, z = this.z + oz;
        const gap = terrain.room(x, z) - radius + slim;
        if (gap >= -SKIN) continue;
        clear = false;
        const gx = terrain.room(x + PROBE, z) - terrain.room(x - PROBE, z), gz = terrain.room(x, z + PROBE) - terrain.room(x, z - PROBE);
        const slope = Math.hypot(gx, gz);
        if (slope < 1e-4) continue;
        const ux = gx / slope, uz = gz / slope, arm = oz * ux - ox * uz;
        const push = -gap / (1 + swing * arm * arm);
        this.x += ux * push;
        this.z += uz * push;
        if (!trailer) this.tail = this.yaw += swing * arm * push;
        else {
          if (first) this.yaw += swing * arm * push;
          else this.tail += swing * arm * push;
          // At the end of its hinge one body takes the other along.
          const past = this.bend - clamp(this.bend, -trailer.most, trailer.most);
          if (first) this.tail -= past;
          else this.yaw += past;
        }
        nx += ux * push;
        nz += uz * push;
        atX = x - ux * radius;
        atZ = z - uz * radius;
      }
      if (clear) break;
      if (round === 5 && this.deep(terrain, this) > Math.max(slop, this.deep(terrain, from))) {
        const { yaw, tail } = this;
        // Perhaps only the turn did not fit, or only the way.
        this.yaw = from.yaw;
        this.tail = from.tail;
        if (this.deep(terrain, this) > Math.max(slop, this.deep(terrain, from))) {
          const there = { ...from, yaw, tail };
          Object.assign(this, this.deep(terrain, there) > Math.max(slop, this.deep(terrain, from)) ? from : there);
          this.speed *= 0.9;
          this.drift = 0;
        }
      }
    }
    const size = Math.hypot(nx, nz), fast = Math.hypot(way.x, way.z);
    if (!size || !fast) return;
    const into = Math.max(0, -(nx * way.x + nz * way.z) / (size * fast));
    if (this.apart > 0.15) {
      const hit = fast * into;
      if (hit > KNOCK.felt) this.onKnock(hit, atX, atZ);
      this.speed *= hit > KNOCK.hard ? 0 : 1 - 0.85 * into * into;
      if (hit > KNOCK.hard) this.drift = 0;
    }
    this.apart = 0;
    const scrape = Math.exp(-(SCRAPE.along + SCRAPE.into * into * into) * STEP);
    this.speed *= scrape;
    this.drift *= scrape;
  }

  /** Metres that the worst of its discs is inside something, or, below zero, how much
   *  room is left. */
  deep(terrain: Terrain, { x, z, yaw, tail = yaw }: Stand): number {
    let deep = -Infinity;
    for (const [angle, discs] of [[yaw, this.discs], [tail, this.build.trailer?.discs ?? []]] as const) {
      const sin = Math.sin(angle), cos = Math.cos(angle);
      for (const [ahead, aside, radius] of discs) deep = Math.max(deep, radius - terrain.room(x - sin * ahead - cos * aside, z - cos * ahead + sin * aside));
    }
    return deep;
  }

  /** Up and down with the road, and over to one side in a bend. */
  private ride(terrain: Terrain, before: number): void {
    const { build, front, rear, left, right } = this, [ahead, behind, one, other] = this.floors(terrain);
    this.kerb += STEP;
    const high = Math.max(Math.abs(ahead - front.y), Math.abs(behind - rear.y));
    if (high > KERB.high && this.kerb > KERB.pause) {
      this.kerb = 0;
      this.speed *= KERB.keeps;
      this.onKerb(high);
    }
    front.step(ahead, build.spring);
    rear.step(behind, build.spring);
    left.step(one, build.spring);
    right.step(other, build.spring);
    if (build.trailer) this.end.step(this.under(terrain), build.spring);
    const pull = (this.speed - before) / STEP, aside = this.speed * this.rate;
    this.squat = damp(this.squat, clamp(pull * (build.leans ? 0.004 : 0.0045), -0.06, 0.05), 7, STEP);
    if (build.leans) {
      const goal = clamp(Math.atan(aside / GRAVITY), -LEAN.most, LEAN.most);
      // Standing, his foot or its stand holds it.
      const held = this.stand * (1 - MathUtils.smoothstep(Math.abs(this.speed), 0.2, 1.6));
      this.lean = damp(this.lean, goal + held, LEAN.quick, STEP);
    } else this.tilt = damp(this.tilt, -aside * LEAN.body, 6, STEP);
  }
}
