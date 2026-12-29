import * as THREE from "three";
import type { Views } from "../cameras";
import type { Game } from "../game";
import type { Horde } from "../horde";
import type { Level } from "../level";
import type { Player } from "../player";
import type { Position } from "../save";
import type { Sound } from "../sound";
import type { Stage } from "../stage";
import { Ending, type Heir } from "./ending";
import type { Spot } from "./errands";
import type { Family } from "./family";
import { coloured, type Pieces } from "./pieces";
import { TEXT } from "./script";
import type { StoryState } from "./state";

/** What is set on the last day: she is out of the suitcase, they are in the terminal,
 *  past the control, and before the plane. */
export const ABROAD = "lucia_afuera", INSIDE = "en_terminal", CHECKED = "paso_control", CHOOSES = "elige";
const PLACE = "aeropuerto";

/** Past the door of the terminal, past the arches, and near the stairs of the plane. */
const inside = (x: number, z: number) => z < 981.2 && x < -930;
const checked = (x: number, z: number) => (z < 931.5 && x < -1008) || z < 918.5;
const PLANE = { x: -1009, z: 861.4, near: 9, below: -3 };
/** Where he goes on after he has died. */
const AGAIN: { flag: string; at: Position }[] = [
  { flag: CHECKED, at: { level: PLACE, x: -1019.4, y: 0.15, z: 929.6, yaw: 0 } },
  { flag: INSIDE, at: { level: PLACE, x: -985.4, y: 0.15, z: 979, yaw: 0 } },
];
const BEGINS: Position = { level: PLACE, x: -899, y: -1.32, z: 999, yaw: 1.57 };

type Door = readonly [x: number, z: number];
const DOORS: Record<1 | 2 | 3 | 4 | 5, Door> = { 1: [-1030.6, 971], 2: [-1017.6, 975], 3: [-981.8, 980.6], 4: [-1032.4, 907], 5: [-979.4, 918.6] };
/** When they come in, in seconds since he is in that part, by which door; and later
 *  one after the other again and again, so that nobody stays. */
const WAVE: Record<"hall" | "gates", { first: readonly (readonly [at: number, door: keyof typeof DOORS])[]; again: number }> = {
  hall: { first: [[6, 3], [17, 2], [30, 1]], again: 26 },
  gates: { first: [[4, 4], [16, 5]], again: 26 },
};
/** How many come at once, and how much later when the runway is lit: the plane waits
 *  then, and nobody has to hurry so. */
const MANY = { dark: 2, lit: 1, later: 1.7 };
/** Nobody else comes in while so many are after him, this near. */
const ENOUGH = { count: 5, near: 22 };
/** With her at his hand they hesitate: so many seconds while he stands among them, and
 *  much longer while he walks; how near they count, how soon that comes back, and how
 *  much of it there has to be again. */
const SHY = { seconds: 8, near: 2.8, stands: 1, walks: 0.1, slow: 0.9, back: 1.2, again: 3.5 };
/** Seconds between two times that she knocks where he left her, how far that is
 *  heard, and how many blows. */
const KNOCKS = { first: 1.6, every: [3.2, 5], reach: 24, blows: 3, gap: 0.34 } as const;
/** Seconds of the suitcase that is opened, and of the shots before the plane. */
const OPENS = { out: 1.3, light: 2.1, says: 3, hand: 6.4, over: 9.4 }, SHOTS = { first: 0.7, second: 1.3, light: 2.4 };
/** Before the plane: where the two wait, where Rincón stands, and he. */
const WAITS = { lucia: [-1011.7, 864.7, -1.9], madre: [-1012.7, 865.4, -1.7] } as const;
export const DOCTOR = { x: -1006.2, y: -4.8, z: 862.6 }, HIM = { x: -1008.9, y: -4.8, z: 866.9 };
/** Seconds that he has to do it after he has been asked once more. */
const SURE = 9;

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  horde: Horde;
  sound: Sound;
  pieces: Pieces;
  family: Family;
}

interface Hooks {
  has(flag: string): boolean;
  mark(...flags: string[]): void;
  say(words: string, ms?: number): void;
  dark(words: string | null): void;
  play(steps: readonly (readonly [at: number, act: () => void])[]): void;
  changed(): void;
}

/** The last day: across the airport with her by the hand, and who gets the dose. */
export class Flight {
  views: Views | null = null;
  private level: Level | null = null;
  private readonly spots: Record<"bag" | Heir, Spot>;
  private readonly offered = new Set<Spot>();
  private readonly ending: Ending;
  /** He has given the dose, and there is no way back. */
  onChoice: (heir: Heir) => void = () => {};
  /** Seconds in this part of the terminal, and what of the wave has come. */
  private part: "hall" | "gates" | null = null;
  private time = 0;
  private came = 0;
  private patience = SHY.seconds;
  private spent = false;
  private told = false;
  /** Seconds that she has been left alone, until she knocks. */
  private alone = 0;
  private due = 0;
  private readonly blows: number[] = [];
  /** What the mother of the baby sits on in the queue. */
  private readonly seat: THREE.Group;
  /** They have to be put beside him again. */
  private regroups = true;
  /** Seconds until the mother says something. */
  private answers = 0;
  /** The scene before the plane has begun. */
  private arrives = false;
  private readonly asked: { heir: Heir | null; left: number } = { heir: null, left: 0 };

  constructor(private readonly parts: Parts, private readonly state: StoryState, private readonly hooks: Hooks) {
    this.seat = parts.pieces.add(coloured(new THREE.BoxGeometry(0.62, 0.34, 0.44), "#8a4b2d"));
    const { asked } = this, offer = (heir: Heir, x: number, y: number, z: number): Spot => ({ x, y, z, radius: 0.6, get words() { return asked.heir === heir ? TEXT.flight.sure[heir] : TEXT.flight.gives[heir]; }, act: () => this.choose(heir) });
    this.ending = new Ending(parts, state, hooks);
    this.spots = {
      bag: { x: 0, y: 0, z: 0, radius: 0.5, words: TEXT.flight.open, act: () => this.unpack() },
      lucia: offer("lucia", WAITS.lucia[0], -3.9, WAITS.lucia[1]),
      rincon: offer("rincon", DOCTOR.x, -3.6, DOCTOR.z),
    };
  }

  /** The end is being told: nobody else says anything. */
  get telling(): boolean {
    return this.ending.told;
  }

  /** He holds the dose in his hand. */
  get shows(): boolean {
    return this.now && this.hooks.has(CHOOSES) && this.ending.holds;
  }

  /** It is the day. */
  get now(): boolean {
    return this.state.home === PLACE;
  }

  join(level: Level): void {
    if (level.name !== PLACE) return;
    this.level = level;
    this.offered.clear();
    this.regroups = true;
    this.arrives = false;
    this.tend();
  }

  /** After he has died. @returns where he goes on */
  back(): Position | null {
    if (!this.now) return null;
    this.regroups = true;
    this.arrives = false;
    this.part = null;
    this.parts.horde.shy = false;
    if (this.hooks.has(CHOOSES)) return { level: PLACE, ...HIM, yaw: 0 };
    return AGAIN.find(({ flag }) => this.hooks.has(flag))?.at ?? BEGINS;
  }

  tend(): void {
    const { level, now, hooks: { has }, parts: { game, family }, spots, offered, state: { bag } } = this;
    if (!level) return;
    if (now && !family.ready) void family.load(PLACE);
    this.seat.visible = false;
    if (has("madre_herida") && has("leche_bebe")) this.parts.pieces.put(this.seat, PLACE, -1004.66, -4.63, 861.92, 0.3);
    if (typeof bag === "object") Object.assign(spots.bag, { x: bag.x, y: bag.y + 0.6, z: bag.z });
    const chooses = now && has(CHOOSES) && !this.ending.told;
    for (const [spot, wanted] of [[spots.bag, now && !has(ABROAD)], [spots.lucia, chooses], [spots.rincon, chooses]] as const) {
      if (wanted === offered.has(spot)) continue;
      if (wanted) offered.add(spot), game.meet([spot]);
      else offered.delete(spot), game.part([spot]);
    }
  }

  private unpack(): void {
    const { hooks: { say, dark, play, mark }, parts: { family } } = this;
    if (!family.ready) return say(TEXT.loading);
    dark("");
    play([
      [OPENS.out, () => {
        this.regroups = false;
        mark(ABROAD);
        family.gather(PLACE);
      }],
      [OPENS.light, () => dark(null)],
      [OPENS.says, () => say(TEXT.flight.out)],
      [OPENS.hand, () => say(TEXT.flight.hand, 5200)],
    ]);
  }

  update(dt: number, here: string): void {
    const { hooks: { has }, parts: { family, horde, player: { position: { x, y, z } } } } = this;
    this.asked.left = Math.max(0, this.asked.left - dt);
    if (!this.asked.left) this.asked.heir = null;
    if (!this.now || here !== PLACE || !this.level) {
      if (family.shown) family.hide();
      return;
    }
    if (this.ending.told) return this.ending.update(dt);
    if (has(ABROAD) && this.regroups && family.ready) {
      this.regroups = false;
      family.gather(PLACE, has(CHOOSES) ? WAITS : undefined);
      this.alone = 0;
    }
    family.update(dt, PLACE);
    if (!dt || !has(ABROAD) || !family.shown) return;
    if (has(CHOOSES) || this.arrives) return void (horde.shy = true);
    if (!has(INSIDE) && inside(x, z)) this.enter();
    else if (has(INSIDE) && !has(CHECKED) && checked(x, z)) this.pass();
    if (y < PLANE.below && has(INSIDE) && Math.hypot(x - PLANE.x, z - PLANE.z) < PLANE.near) return this.arrive();
    this.answer(dt);
    this.waves(dt);
    this.protect(dt);
    this.wait(dt);
  }

  private enter(): void {
    const { hooks: { mark, say }, parts: { sound } } = this;
    mark(INSIDE);
    sound.play("alarma", 0.8, POINT.set(-1000, 7, 955), { reference: 16, outside: true });
    say(TEXT.flight.call, 4800);
  }

  /** The mother answers the loudspeaker. */
  private answer(dt: number): void {
    if (this.answers > 0 && (this.answers -= dt) <= 0) this.hooks.say(TEXT.flight.control[1], 3200);
  }

  private pass(): void {
    this.hooks.mark(CHECKED);
    this.patience = SHY.seconds;
    this.hooks.say(TEXT.flight.control[0], 3000);
    this.answers = 3.2;
  }

  /** The five doors of the terminal, one after the other. */
  private waves(dt: number): void {
    const { hooks: { has, say }, parts: { horde, player: { position: { x, z } } } } = this, part = has(CHECKED) ? "gates" : has(INSIDE) ? "hall" : null;
    if (part !== this.part) Object.assign(this, { part, time: 0, came: 0 });
    if (!part) return;
    const lit = has("aeropuerto_pista"), { first, again } = WAVE[part], slow = lit ? MANY.later : 1, before = this.came;
    this.time += dt;
    const next = first[before] ?? ([first[first.length - 1]![0] + again * (before - first.length + 1), first[before % first.length]![1]] as const);
    if (this.time < next[0] * slow) return;
    this.came++;
    const after = horde.present.filter((one) => !one.lying && !one.unaware && Math.hypot(one.position.x - x, one.position.z - z) < ENOUGH.near).length;
    if (after >= ENOUGH.count) return;
    horde.summon(lit ? MANY.lit : MANY.dark, [...DOORS[next[1]]]);
    if (part === "hall" && before === 0) say(TEXT.flight.wave, 4200);
  }

  /** They do not touch her; and him not at once, while he has her by the hand. */
  private protect(dt: number): void {
    const { parts: { family, horde, player: { speed, position: { x, z } } } } = this;
    const near = horde.present.some((one) => !one.lying && !one.unaware && Math.hypot(one.position.x - x, one.position.z - z) < SHY.near);
    this.patience = THREE.MathUtils.clamp(this.patience + (near && !this.spent ? -dt * (speed < SHY.slow ? SHY.stands : SHY.walks) : dt * SHY.back), 0, SHY.seconds);
    if (!this.patience) this.spent = true;
    else if (this.patience > SHY.again) this.spent = false;
    horde.shy = family.holds && !this.spent;
    if (near && horde.shy && !this.told) {
      this.told = true;
      this.hooks.say(TEXT.flight.shy, 4600);
    }
  }

  /** Alone she stands still and knocks. */
  private wait(dt: number): void {
    const { parts: { family, horde, sound }, blows } = this, { lucia } = family;
    for (let i = blows.length - 1; i >= 0; i--) {
      if ((blows[i]! -= dt) > 0) continue;
      blows.splice(i, 1);
      sound.play(`arma_golpe_${Math.floor(Math.random() * 6)}`, 0.7, POINT.copy(lucia!.position).setY(lucia!.position.y + 0.8), { reference: 3, pitch: 0.8 });
    }
    if (family.led) return void Object.assign(this, { alone: 0, due: KNOCKS.first });
    if (!this.alone) this.hooks.say(TEXT.flight.alone, 3600);
    this.alone += dt;
    if ((this.due -= dt) > 0) return;
    const [least, most] = KNOCKS.every;
    this.due = least + Math.random() * (most - least);
    for (let i = 0; i < KNOCKS.blows; i++) blows.push(i * KNOCKS.gap);
    horde.alarm(KNOCKS.reach, lucia!.position);
  }

  /** Before the plane: two shots, those behind them scatter, and he is told. */
  private arrive(): void {
    const { hooks: { mark, dark, play, say, has }, parts: { family, horde, sound, player } } = this;
    dark("");
    this.arrives = horde.shy = true;
    const shot = () => sound.play("arma_pistola_0", 0.9, POINT.set(-1009.5, -1, 853), { reference: 10 });
    play([
      [SHOTS.first, shot],
      [SHOTS.second, () => {
        shot();
        horde.calm();
        player.teleport(HIM.x, HIM.z, 0, HIM.y);
        family.gather(PLACE, WAITS);
        mark(CHOOSES);
      }],
      [SHOTS.light, () => dark(null)],
      ...TEXT.flight.plane.map((words, i) => [SHOTS.light + 0.8 + i * 4.4, () => say(words, 4200)] as const),
      [SHOTS.light + 0.8 + TEXT.flight.plane.length * 4.4, () => say(has("echados") ? TEXT.flight.away : TEXT.flight.one, 4200)],
    ]);
  }

  /** The first E asks once more, the second one is for good. */
  private choose(heir: Heir): void {
    const { asked, hooks: { say }, parts: { family } } = this;
    if (!family.shown || !this.views) return;
    if (asked.heir !== heir) {
      Object.assign(asked, { heir, left: SURE });
      return say(TEXT.flight.waits[heir], 3600);
    }
    this.ending.begin(heir, this.views);
    this.onChoice(heir);
    this.tend();
  }
}

const POINT = new THREE.Vector3();
