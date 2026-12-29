import { Vector3 } from "three";
import type { Views } from "../cameras";
import type { Controls } from "../controls";
import type { Game } from "../game";
import type { Hud } from "../hud";
import type { People } from "../people";
import { Pet, Skipper } from "../person";
import type { Player } from "../player";
import type { Point } from "../routes";
import type { Position } from "../save";
import type { Sound } from "../sound";
import type { Stage } from "../stage";
import type { Spot } from "./errands";
import { Film, type Shot } from "./film";
import { TASKS, TEXT } from "./script";
import type { Step, StoryState } from "./state";
import type { Task } from "./task";
import type { Place } from "./types";

/** Before Day 23: how it is told, Day 0 in the street, and what happened since. The
 *  tower, the map and his backpack have to wait until then, and nothing of that day
 *  gets into it. */

const STREET = "street", TOWER = "tower";
type Stand = readonly [x: number, z: number, heading: number];

/** Before the door of the tower: he, and who is there with him. */
const START: Position = { level: STREET, x: 0.35, y: 0, z: 13.4, yaw: 0.35 };
/** Where he is when he may go: nobody stands before the camera there. */
const SETS_OUT: Position = { ...START, x: 0.1, z: 11, yaw: 0 };
const DOOR = { x: 0, y: 1.15, z: 16.55, radius: 0.55 };
const BESIDE_DOOR = { lucia: [-0.75, 15.1, 0.15], madre: [0.55, 15.3, 0.1] } as const satisfies Record<string, Stand>;
/** How the family stands while it is told how it began. */
const TOGETHER = { perro: [-0.15, 12.35, 2.6], madre: [1.0, 14.5, 0.5] } as const satisfies Record<string, Stand>;
/** Where the dog lies, at the end of the street. */
const HURT: Stand = [0.9, -20.6, 1.9];
/** Behind what she hides, the way she looks there, and what the compass says of it. */
const HIDES: readonly { at: Stand; near: Point }[] = [
  { at: [2.7, 13.95, 0.8], near: [1, 11.5] }, // behind the blue motorbike, by the tower
  { at: [2.7, -5.3, 1.6], near: [0.6, -6.5] }, // behind the cart of the arepas
  { at: [2.95, -1.9, 1.6], near: [0.8, -0.5] }, // behind the red motorbike
];
/** Metres from which she hears him: running, walking, and standing beside her. */
const HEARS = { run: 8, walk: 3.6, still: 1.7 }, RUNS = 2.6, WALKS = 0.4;
/** Metres from the door at which they speak to him. */
const MEETS = 4.6;

/** What is seen while it is told, and seconds of each. */
const SHOTS = {
  hills: { from: [0.4, 17, 17], to: [0.2, 3.4, 13.2], look: [6, 34, -120], after: [-0.4, 1.4, -14], fov: 55, seconds: 11 },
  street: { from: [-0.3, 1.75, 1.4], to: [0.5, 1.7, -10.6], look: [-2.9, 1.25, -5], after: [-3.2, 1.3, -15], fov: 48, seconds: 10 },
  family: { from: [1.7, 1.15, 8.6], to: [0.9, 1.3, 9.6], look: [-0.1, 1.05, 13], fov: 46, seconds: 9 },
} satisfies Record<string, Shot>;
/** Seconds: when each picture begins, how much later its line is there, and the end. */
const TELLS = { hills: 0, street: 10.5, family: 20, line: 0.9, over: 28.5 };
/** Seconds of the card of Day 0: he stands there, it gets light, and he may go. */
const CARD = { ready: 0.9, light: 2.6, up: 3.4 };
/** Seconds of each card in the dark, and before the first one. */
const CARDS = { first: 1.1, each: 3.8 };

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  hud: Hud;
  controls: Controls;
  sound: Sound;
}

interface Hooks {
  changed(): void;
  /** Day 23 begins. */
  begins(): void;
}

export class Prologue {
  views: Views | null = null;
  private crowd: People | null = null;
  private readonly film = new Film();
  /** What goes on by itself, seconds into it, and what comes after it when he is in
   *  a hurry. */
  private show: { steps: (readonly [at: number, act: () => void])[]; time: number; next: () => void } | null = null;
  /** What is still to be said, and seconds until then. */
  private readonly talk: string[] = [];
  private quiet = 0;
  /** For which step everybody stands where they belong. */
  private set: Step | null = null;
  /** Her hiding places so far, and whether she looks for a way to the next one. */
  private hid = 0;
  private leaves = false;
  /** Seconds until the dog is heard again. */
  private whine = 2;
  /** They have spoken to him at the door. */
  private met = false;
  private readonly door: Spot;

  constructor(private readonly parts: Parts, private readonly state: StoryState, private readonly hooks: Hooks) {
    const prologue = this, { game, stage } = parts;
    this.door = { ...DOOR, get words() { return prologue.met ? TEXT.opening.lets : TEXT.opening.enter; }, act: () => this.enter() };
    if (!this.on) return;
    stage.sky.weather.set("dia0", true);
    game.only = { has: (hit) => hit === this.door || (this.crowd?.greeted.includes(hit as never) ?? false) };
    game.meet([this.door]);
  }

  get on(): boolean {
    return this.state.opening !== null;
  }
  private get step(): Step {
    return this.state.opening!;
  }
  /** Where he stands when nothing is kept yet. */
  get starts(): Position | null {
    return this.on ? START : null;
  }
  /** Something is told, and he only looks. */
  get telling(): boolean {
    return this.show !== null;
  }
  /** The dog is in his arms. */
  get carries(): boolean {
    return this.state.opening === "home" && !this.show;
  }
  /** Why he does not do anything else yet. */
  get reason(): string {
    return TEXT.opening.first[this.step === "hide" ? "hide" : this.step === "dog" || this.step === "home" ? "dog" : "lunch"];
  }
  get task(): Task | null {
    return this.show ? null : (TASKS.opening[this.step] ?? null);
  }

  /** Where the compass leads. */
  get goal(): { name: string; level: string; at: Place } | null {
    const { crowd, step } = this, spot = (name: string, x: number, z: number) => ({ name, level: STREET, at: { x, y: 0, z, radius: 0 } });
    const one = (name: string, id: string) => {
      const person = crowd?.of(id);
      return person ? spot(name, person.position.x, person.position.z) : null;
    };
    if (this.show) return null;
    if (step === "lunch") return one("Doña Rosa", "dona_rosa");
    if (step === "arepa") return one("Don Hernando", "don_hernando");
    // Where she can be, and not where she is.
    if (step === "hide") return spot("Lucía", ...HIDES[this.hid]!.near);
    if (step === "dog") return spot("El perro", HURT[0], HURT[1]);
    return step === "home" ? spot("Torre", DOOR.x, DOOR.z) : null;
  }

  set people(crowd: People) {
    this.crowd = crowd;
    crowd.asks = (id) => (this.on && !this.show ? this.asks(id) : null);
  }

  /** He plays, for the first time or again. */
  begin(): void {
    if (this.show) return;
    if (this.step === "intro") this.tell();
    if (this.step === "cut") this.cut();
  }

  /** On to the cards before Day 23. */
  skip(): void {
    if (!this.on || this.step === "cut") return;
    this.show = null;
    // The introduction may have the camera still.
    if (this.views) this.views.film = null;
    this.film.end();
    this.go("cut");
  }

  /** Whether a key was for this, or for nothing yet. */
  press(code: string): boolean {
    const { parts: { hud } } = this;
    if (this.show) return true;
    if (["KeyE", "KeyC", "KeyV", "KeyN", "Space"].includes(code)) return false;
    if (code === "KeyJ" && this.task) this.say(this.task.how);
    if (code === "KeyM") this.say(this.reason);
    if (code === "Tab") hud.say(TEXT.opening.pack, 2600);
    return true;
  }

  update(dt: number): void {
    if (!dt || !this.on) return;
    const { show, crowd } = this;
    if (!show && (this.step === "intro" || this.step === "cut")) return this.begin();
    if (crowd?.of("madre") && this.set !== this.step) this.arrange();
    if (show) {
      show.time += dt;
      this.parts.player.held = true;
      while (this.show === show && show.steps.length && show.steps[0]![0] <= show.time) show.steps.shift()![1]();
      return;
    }
    this.speak(dt);
    if (this.step === "hide") this.seek();
    if (this.step === "home") this.meet();
    // He is found by ear as well as by the compass.
    if (this.step !== "dog" || (this.whine -= dt) > 0) return;
    this.whine = 5 + Math.random() * 4;
    this.parts.sound.play("quejido", 0.8, MOUTH.set(HURT[0], 0.4, HURT[1]), { reference: 5 });
  }

  // What is told.

  /** It goes on by itself; Space or Esc ends it. */
  private run(steps: readonly (readonly [at: number, act: () => void])[], next: () => void): void {
    const { controls, player, hud } = this.parts;
    if (!this.show) {
      this.talk.length = 0;
      hud.scene(true);
      controls.suspend((event) => {
        event.preventDefault();
        if (!event.repeat && (event.code === "Space" || event.code === "Escape")) this.show?.next();
      }, true);
    }
    player.held = true;
    this.show = { steps: [...steps], time: 0, next };
  }

  /** He may go. */
  private free(): void {
    const { controls, player, hud } = this.parts;
    this.show = null;
    player.held = false;
    hud.scene(false);
    controls.resume();
  }

  private tell(): void {
    const { hud } = this.parts, line = (at: number, words: string) => [at + TELLS.line, () => hud.tell(words)] as const;
    const picture = (name: keyof typeof SHOTS) => [TELLS[name], () => (hud.tell(null), this.film.show(SHOTS[name]))] as const;
    const { intro } = TEXT.opening, next = () => this.dayZero();
    this.film.show(SHOTS.hills);
    if (this.views) this.views.film = this.film.look;
    this.run([picture("hills"), line(TELLS.hills, intro[0]), picture("street"), line(TELLS.street, intro[1]), picture("family"), line(TELLS.family, intro[2]), [TELLS.over, next]], next);
  }

  private dayZero(): void {
    const { hud, game, player } = this.parts;
    hud.tell(null);
    hud.dark(TEXT.card(0));
    const ready = () => {
      if (this.step !== "intro") return;
      if (this.views) this.views.film = null;
      this.film.end();
      game.arrive(SETS_OUT);
      this.go("lunch");
    };
    const next = () => (ready(), hud.dark(null), this.free());
    this.run([[CARD.ready, ready], [CARD.light, () => hud.dark(null)], [CARD.up, () => this.free()]], next);
    player.held = true;
  }

  /** What happened between that day and the first one, on cards. */
  private cut(): void {
    const { hud } = this.parts, { cards } = TEXT.opening, next = () => this.over();
    hud.dark("");
    this.run([...cards.map((words, i) => [CARDS.first + i * CARDS.each, () => hud.dark(words)] as const), [CARDS.first + cards.length * CARDS.each, next]], next);
  }

  /** Day 23, at home, as soon as the building is there. */
  private over(): void {
    const { hud, game, stage } = this.parts;
    if (!stage.get(TOWER) || stage.missing(TOWER).length) {
      hud.dark(TEXT.loading);
      return void (this.show = { steps: [[0.4, () => this.over()]], time: 0, next: () => {} });
    }
    this.state.opening = null;
    game.only = null;
    game.part([this.door]);
    stage.sky.weather.set("dia23", true);
    game.arrive(null);
    this.free();
    this.hooks.begins();
  }

  // Day 0.

  private go(step: Step): void {
    this.state.opening = step;
    this.hooks.changed();
  }

  /** Everybody where they belong in this step. */
  private arrange(): void {
    const crowd = this.crowd!, { step } = this, before = this.set, lucia = crowd.of("lucia");
    this.set = step;
    const dog = crowd.of("perro_casa"), told = step === "intro";
    if (dog instanceof Pet) Object.assign(dog, { lies: step === "dog", rests: "wag" });
    crowd.put("perro_casa", told ? TOGETHER.perro : step === "dog" ? HURT : null);
    crowd.put("madre", told ? TOGETHER.madre : step === "home" ? BESIDE_DOOR.madre : null);
    if (!(lucia instanceof Skipper)) return;
    if (step === "hide") this.hide(0);
    if (step === "dog") this.send(lucia, BESIDE_DOOR.lucia, false);
    // Whoever comes back finds her at the door already.
    if (step === "home" && before !== "dog") lucia.send([[BESIDE_DOOR.lucia[0], BESIDE_DOOR.lucia[1]]], BESIDE_DOOR.lucia[2], false);
  }

  private send(who: Skipper, [x, z, heading]: Stand, crouches: boolean): void {
    this.leaves = true;
    void this.crowd!.way([who.position.x, who.position.z], [x, z]).then((way) => {
      who.send([...way, [x, z]], heading, crouches);
      this.leaves = false;
    });
  }

  private hide(place: number): void {
    const lucia = this.crowd!.of("lucia") as Skipper;
    this.hid = place;
    this.send(lucia, HIDES[place]!.at, true);
  }

  /** She hears whoever comes on his feet, laughs and runs to another place. */
  private seek(): void {
    const lucia = this.crowd?.of("lucia"), { player } = this.parts;
    if (!(lucia instanceof Skipper) || this.leaves || !lucia.settled || this.hid >= HIDES.length - 1) return;
    const reach = player.speed > RUNS ? HEARS.run : player.body === "crouch" ? 0 : player.speed > WALKS ? HEARS.walk : HEARS.still;
    if (Math.hypot(player.position.x - lucia.position.x, player.position.z - lucia.position.z) > reach) return;
    this.say(TEXT.opening.heard[this.hid]!);
    this.parts.sound.play(`risa_${(this.hid % 2) as 0 | 1}`, 0.9, MOUTH.copy(lucia.position).setY(lucia.position.y + 1), { reference: 4 });
    this.hide(this.hid + 1);
  }

  /** At the door: she would leave him downstairs, and Lucía would not. */
  private meet(): void {
    const { x, z } = this.parts.player.position;
    if (this.met || Math.hypot(x - DOOR.x, z - DOOR.z) > MEETS) return;
    this.met = true;
    this.say(...TEXT.opening.door);
  }

  private enter(): void {
    if (this.step !== "home") return this.say(this.reason);
    if (this.met) this.go("cut");
  }

  /** What E does with somebody in this step, besides a greeting. */
  private asks(id: string): { words: string; act(): void } | null {
    const { step } = this, t = TEXT.opening;
    if (step === "lunch" && id === "dona_rosa") return { words: t.shop.words, act: () => this.done("arepa", t.shop.says) };
    if (step === "arepa" && id === "don_hernando") {
      return { words: t.arepa.words, act: () => {
        this.done("hide", t.arepa.says);
        const who = this.crowd!.of(id)!;
        who.act("cough", 3);
        this.parts.sound.play("tos", 0.7, MOUTH.copy(who.position).setY(who.position.y + 1.5), { reference: 2.5 });
      } };
    }
    if (step === "hide" && id === "lucia") {
      const lucia = this.crowd!.of(id) as Skipper;
      return lucia.settled && !this.leaves ? { words: t.found.words, act: () => this.done("dog", t.found.says) } : { words: t.early.words, act: () => this.say(t.early.says) };
    }
    if (step === "dog" && id === "perro_casa") return { words: t.dog.words, act: () => this.done("home", t.dog.says) };
    if (step === "home" && (id === "madre" || id === "lucia") && this.met) return { words: t.lets, act: () => this.enter() };
    return null;
  }

  private done(next: Step, words: readonly string[]): void {
    const { game: { taker }, player: { position: { x, y, z }, yaw } } = this.parts;
    taker?.reach(REACH.set(x - Math.sin(yaw) * 0.6, y + 1.05, z - Math.cos(yaw) * 0.6), false);
    this.say(...words);
    this.go(next);
  }

  /** One line after the other, each as long as it takes to read. */
  private say(...words: readonly string[]): void {
    this.talk.splice(0, Infinity, ...words);
    this.quiet = 0;
    this.speak(0);
  }

  private speak(dt: number): void {
    if ((this.quiet -= dt) > 0 || !this.talk.length) return;
    const words = this.talk.shift()!, seconds = 1.7 + words.length * 0.052;
    this.quiet = seconds;
    this.parts.hud.say(words, seconds * 1000 + 250);
  }
}

const REACH = new Vector3(), MOUTH = new Vector3();
