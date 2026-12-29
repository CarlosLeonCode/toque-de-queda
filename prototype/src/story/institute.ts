import * as THREE from "three";
import type { Game } from "../game";
import type { Horde } from "../horde";
import type { Level } from "../level";
import type { Player } from "../player";
import type { Sound } from "../sound";
import type { Spot } from "./errands";
import { coloured, type Pieces } from "./pieces";
import { DOSE_DAY, TEXT } from "./script";
import type { StoryState } from "./state";

/** What is set when he has the dose, and when they are out of there with it. */
export const DOSE = "dosis", OUT = "salieron";
/** The rack in the cold cabinet of the last laboratory. */
const RACK = { x: 1026.2, y: 1.185, z: 1007.34, radius: 0.34 };
/** The emergency door: where he pushes it, and past which line he is out. */
const EXIT = { door: "door_huida", x: 1028.7, y: 1.2, z: 1007.75, radius: 0.5, line: 1009.05, wide: 2.6 };
/** The booth at the gate, for whoever goes back the way he came. */
const BOOTH = { x: 1051.9, z: 949.2, near: 5.5 };
/** Where the plant stands, metres at which it is heard while it starts and while it
 *  runs, seconds that starting takes, and between two times that they notice it. */
const PLANT = { x: 1009.5, y: 1.4, z: 1036.5, starts: 60, runs: 26, seconds: 24, every: 5, later: 14, hum: 7.2 };
/** The same for the alarm, and seconds of its sound. */
const ALARM = { x: 1024, y: 2.6, z: 1000.2, reach: 95, runs: 42, every: 3, sound: 9.4 };
/** Seconds that the mother needs to get the door open, and when she is heard. */
const HELP = { calls: 2, pushes: [4.2, 5.2, 6.2], opens: 7.4 };
/** Seconds of the scene at the door: she shuts it, what hits it from the other
 *  side, what she says, and when it is dark. */
const HOLDS = { shuts: 0.9, blows: [1.9, 2.5, 3.2, 3.7, 4.4, 4.8, 5.3], goes: 3, dark: 5.6, says: 7.2, more: 10, over: 12.4 };

interface Parts {
  game: Game;
  player: Player;
  horde: Horde;
  sound: Sound;
  pieces: Pieces;
}

interface Hooks {
  has(flag: string): boolean;
  mark(...flags: string[]): void;
  say(words: string): void;
  dark(words: string | null): void;
  play(steps: readonly (readonly [at: number, act: () => void])[]): void;
  /** The day of the table. */
  today(): number;
  /** The night begins, and the next day in the airport. */
  leave(): void;
}

/** The institute on Day 31: one dose, what wakes them, and the way out. */
export class Institute {
  readonly vial: THREE.BufferGeometry = vial();
  private readonly stands: THREE.Group;
  private readonly spots: Record<"rack" | "exit", Spot>;
  private readonly offered = new Set<Spot>();
  private level: Level | null = null;
  /** Seconds since the alarm went off, or since he is back with it, and since the
   *  plant was started; and until each of them is heard again. */
  private rings = 0;
  private runs = PLANT.seconds;
  private next = { alarm: 0, sound: 0, plant: 0, hum: 0 };
  private open = false;

  constructor(private readonly parts: Parts, private readonly state: StoryState, private readonly hooks: Hooks) {
    this.stands = parts.pieces.add(this.vial);
    const { has } = hooks, institute = this;
    this.spots = {
      rack: { ...RACK, get words() { return institute.now ? TEXT.dose.take : TEXT.dose.look; }, act: () => this.take() },
      exit: { ...EXIT, words: TEXT.dose.exit, act: () => hooks.say(has(DOSE) ? TEXT.dose.stuck : TEXT.dose.shut) },
    };
  }

  /** It is the day, and they live in the booth. */
  private get now(): boolean {
    return this.state.home === "instituto" && this.hooks.today() === DOSE_DAY;
  }

  join(level: Level): void {
    if (level.name !== "instituto") return;
    this.level = level;
    this.offered.clear();
    if (this.now) this.reset();
    this.tend();
  }

  /** The game goes on from another moment. */
  reset(): void {
    Object.assign(this, { rings: 0, open: false, next: { alarm: 0, sound: 0, plant: 0, hum: 0 } });
    this.parts.game.leaf(EXIT.door, false);
  }

  /** The plant runs: that is heard far around. */
  start(): void {
    this.runs = this.next.plant = 0;
    this.next.hum = 1.6;
    this.parts.sound.play("diesel_arranca", 0.9, POINT.set(PLANT.x, PLANT.y, PLANT.z), { reference: 7 });
  }

  tend(): void {
    const { level, hooks: { has }, parts: { game, pieces }, spots, offered, stands, now } = this;
    if (!level) return;
    stands.visible = !has(DOSE);
    if (stands.visible) pieces.put(stands, level.name, RACK.x, RACK.y, RACK.z, 0.3);
    game.lock(EXIT.door, now);
    for (const [spot, wanted] of [[spots.rack, !has(DOSE)], [spots.exit, now && !this.open]] as const) {
      if (wanted === offered.has(spot)) continue;
      if (wanted) offered.add(spot), game.meet([spot]);
      else offered.delete(spot), game.part([spot]);
    }
  }

  private take(): void {
    const { hooks: { has, mark, say }, parts: { game } } = this;
    if (!this.now) return say(has("sabe_dosis") ? TEXT.dose.later : TEXT.dose.label);
    game.taker?.reach(POINT.set(RACK.x, RACK.y, RACK.z), false);
    this.rings = 0;
    this.next.alarm = this.next.sound = 0.35;
    mark(DOSE);
    say(TEXT.dose.taken);
  }

  update(dt: number, here: string): void {
    if (!this.level || !this.now || here !== "instituto" || !dt) return;
    const { hooks: { has }, parts: { horde, sound, player: { position: { x, z } } }, next } = this;
    if (has("instituto_luz")) {
      this.runs += dt;
      const starts = this.runs < PLANT.seconds;
      if ((next.hum -= dt) <= 0) {
        next.hum = PLANT.hum;
        sound.play("bus_quieto", 0.7, POINT.set(PLANT.x, PLANT.y, PLANT.z), { reference: 6, outside: true });
      }
      if ((next.plant -= dt) <= 0) {
        next.plant = starts ? PLANT.every : PLANT.later;
        horde.alarm(starts ? PLANT.starts : PLANT.runs, PLANT);
      }
    }
    if (!has(DOSE) || has(OUT)) return;
    const before = this.rings, now = (this.rings += dt), passes = (moment: number) => before < moment && now >= moment;
    if ((next.alarm -= dt) <= 0) {
      next.alarm = ALARM.every;
      horde.rouse(ALARM.runs, ALARM);
      horde.alarm(ALARM.reach, ALARM);
    }
    if ((next.sound -= dt) <= 0) {
      next.sound = ALARM.sound;
      sound.play("alarma", 1, POINT.set(ALARM.x, ALARM.y, ALARM.z), { reference: 14, outside: true });
    }
    if (passes(HELP.calls)) this.hooks.say(TEXT.dose.calls);
    for (const push of HELP.pushes) if (passes(push)) this.hit(0.9);
    if (passes(HELP.opens)) this.unblock();
    if (this.open && z > EXIT.line && Math.abs(x - EXIT.x) < EXIT.wide) this.holds(true);
    else if (Math.hypot(x - BOOTH.x, z - BOOTH.z) < BOOTH.near) this.holds(false);
  }

  /** Something hits the door. */
  private hit(level: number): void {
    this.parts.sound.play(`arma_golpe_${Math.floor(Math.random() * 6)}`, level, POINT.set(EXIT.x, EXIT.y, EXIT.z), { reference: 3, pitch: 0.75 });
  }

  private unblock(): void {
    this.open = true;
    this.parts.game.leaf(EXIT.door, true);
    this.hooks.say(TEXT.dose.opens);
    this.tend();
  }

  /** The mother shuts the door behind him and stays at it.
   *  @param behind whether he came out there, or else at the gate */
  private holds(behind: boolean): void {
    const { hooks: { say, dark, mark, play, leave }, parts: { game, horde } } = this;
    horde.spare();
    mark(OUT);
    say(TEXT.dose.holds[behind ? "door" : "gate"]);
    play([
      [HOLDS.shuts, () => behind && game.leaf(EXIT.door, false)],
      ...HOLDS.blows.map((at, i) => [at, () => this.hit(0.6 + i * 0.07)] as const),
      [HOLDS.goes, () => say(TEXT.dose.goes)],
      [HOLDS.dark, () => dark("")],
      [HOLDS.says, () => dark(TEXT.dose.hurt[0])],
      [HOLDS.more, () => dark(TEXT.dose.hurt[1])],
      [HOLDS.over, () => leave()],
    ].sort(([a], [b]) => (a as number) - (b as number)) as [number, () => void][]);
  }
}

const POINT = new THREE.Vector3();

/** A small glass with a white lid: standing, its foot at the origin. */
function vial(): THREE.BufferGeometry {
  const shape = new THREE.LatheGeometry([[0, 0], [0.017, 0], [0.019, 0.004], [0.019, 0.066], [0.012, 0.076], [0.012, 0.08], [0.017, 0.08], [0.017, 0.1], [0, 0.1]].map(([r, y]) => new THREE.Vector2(r, y)), 8);
  return coloured(shape, (_x, y) => (y > 0.078 ? "#f4f1e8" : y > 0.056 ? "#cfe7ea" : y > 0.03 && y < 0.05 ? "#f6d24a" : "#39c6c0"));
}
