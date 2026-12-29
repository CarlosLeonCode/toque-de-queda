import * as THREE from "three";
import type { Views } from "../cameras";
import type { Controls } from "../controls";
import type { Father } from "../father";
import type { Fight } from "../fight";
import type { Game } from "../game";
import { freeSpot } from "../ground";
import type { Hands } from "../hands";
import type { Horde } from "../horde";
import type { Hud } from "../hud";
import type { Level } from "../level";
import { LEVELS } from "../levels";
import type { Position } from "../save";
import type { Materials } from "../materials";
import type { People } from "../people";
import type { Player } from "../player";
import type { Shapes } from "../props";
import type { Sound } from "../sound";
import type { Stage } from "../stage";
import { Burden } from "./burden";
import { Crockery } from "./crockery";
import { BUNDLE, BURIED, Dog, DOG_DAY, GRAVE, SHOVEL, YARD } from "./dog";
import type { Heir } from "./ending";
import { Errands, locate, type Spot } from "./errands";
import { Larder } from "./food";
import { type Home, HOMES } from "./homes";
import { DOSE, Institute } from "./institute";
import { Lucia, type Unrest } from "./lucia";
import { Family } from "./family";
import { Flight } from "./flight";
import { type Line, Note } from "./note";
import { Pieces } from "./pieces";
import { Plates, type Sharing } from "./plates";
import { Prologue } from "./prologue";
import { DOCK, Refuge, type Witness } from "./refuge";
import { BURY, DOSE_DAY, FLIGHT, GOES, LAST, LEFT, type Need, NOTE, planOf, TASKS, TEXT, WAITS } from "./script";
import { AWAY, FIRST_DAY, fresh, LEAVING, MOUTHS, type StoryState, WORST } from "./state";
import { Strain } from "./strain";
import type { Task } from "./task";
import type { Mouth, Place, StoryView } from "./types";
import "./story.css";

/** Metres from the table at which nobody sees who empties the plates. */
const GONE = 9;

/** Seconds of a night: it is dark, the day has passed, something is heard, one can
 *  read the day, and it gets light. */
const NIGHT = { passes: 0.9, heard: 1.5, card: 3.1, light: 5.5, up: 6 };
/** Seconds more when the mother says something in the dark. */
const SAYS = 3;
/** Metres from her door and seconds beside it until she is calm. */
const STAY = { near: 1.7, seconds: 5.5 };
/** Seconds that he has to go to bed all the same. */
const SURE = 7;
/** Seconds of the door of the refuge: it opens, the plate is through, it shuts, and
 *  he may go; and the same for the suitcase, in the dark. */
const PASS = { through: 0.7, shut: 1.3, up: 1.6 }, HIDE = { inside: 1, light: 2, up: 2.5 };
/** Frames between two looks at what is still missing. */
const GLANCE = 12;
/** Milliseconds that a line of his can be read. */
const READ = 3200;
/** Nights that she sleeps from a sedative besides the first, by how many she had. */
const LASTS = [1, 0] as const;
/** Strokes with the shovel and seconds of each; then it is dark, he lies in the
 *  ground, it gets light, and he may go. */
const DIG = { strokes: 3, stroke: 1.55, cuts: 0.28, dark: 0.2, buried: 1.3, light: 2.9, up: 3.4 };
/** The camera behind him comes round to his side while he digs, in radians. */
const BESIDE = 1.2;
/** Metres from the grave at which the dog lies while he digs, and within which he
 *  counts as brought there. */
const LAID = { beyond: 1.02, yaw: Math.PI / 2 - 0.12, near: 3 };

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  hud: Hud;
  horde: Horde;
  sound: Sound;
  controls: Controls;
  materials: Materials;
  shapes: Shapes;
  camera: THREE.Camera;
}

/** The days: what each one asks for, the food, Lucía's plate, the night, and what
 *  people ask of him. It only goes on under the sky of Day 23. */
export class Story implements StoryView {
  readonly state: StoryState;
  private readonly larder: Larder;
  private readonly note = new Note();
  private readonly plates: Plates;
  private readonly errands: Errands;
  private readonly pieces: Pieces;
  private readonly crockery: Crockery;
  private readonly dog: Dog;
  private readonly burden: Burden;
  private strain: Strain | null = null;
  private fight: Fight | null = null;
  /** The gardener's shovel is in his hands; that is not kept. */
  private shovel = false;
  /** Seconds that he has been digging, or null; and what E finds for all that. */
  private digging: number | null = null;
  private readonly spots: Partial<Record<"pick" | "grave" | "tool", Spot>> = {};
  private readonly offered = new Set<Spot>();
  private readonly refuge: Refuge;
  private readonly institute: Institute;
  private readonly flight: Flight;
  /** Everything before Day 23. */
  private readonly before: Prologue;
  /** She behind the door of each home. */
  private readonly behind = new Map<string, Lucia>();
  /** A scene that goes on by itself, and seconds into it. */
  private scene: { steps: (readonly [at: number, act: () => void])[]; time: number } | null = null;
  /** What he has been told not to do, and seconds left to do it all the same. */
  private readonly warned = { words: "", left: 0 };
  /** This night ends in another home, they were thrown out of the last one, the dark
   *  waits until the other place is there, what is said in it, and what he is told
   *  besides when he gets up. */
  private moving: "ayuelos" | "instituto" | "aeropuerto" | null = null;
  private thrown = false;
  private waits = false;
  /** He stands in another part of the city, and the rest of it may still have to come. */
  onArrive: () => void = () => {};
  /** Somebody has got the dose. */
  onChoice: (heir: Heir) => void = () => {};
  /** Food has been served: how many of them have eaten today, and whether with water. */
  onShare: (plates: number, water: boolean) => void = () => {};
  onErrand: (id: string) => void = () => {};
  /** A night has ended in another home. */
  onMove: (home: StoryState["home"], thrown: boolean) => void = () => {};
  private dream: string | null = null;
  private tells: string | null = null;
  /** What E finds in the homes after the first one, by level. */
  private readonly places = new Map<string, Spot[]>();
  private readonly listeners: (() => void)[] = [];
  /** Seconds into the night, or null by day. */
  private night: number | null = null;
  /** Seconds beside her door since the plate is there. */
  private beside = 0;
  /** His and her plates still have something on them. */
  private helped = false;
  private frame = 0;
  private written = "";
  private asked = "";
  /** A game that has just begun is told about the key. */
  private new = false;

  constructor(private readonly parts: Parts, saved: StoryState | null) {
    const { game, controls, hud } = parts;
    this.state = saved ? structuredClone(saved) : fresh();
    this.larder = new Larder(game.belongings, () => this.home.stores);
    this.pieces = new Pieces(parts.stage, parts.materials);
    this.crockery = new Crockery(this.pieces, () => this.home.level, parts.shapes);
    this.dog = new Dog(this.pieces);
    this.refuge = new Refuge({ ...parts, pieces: this.pieces }, this.state, {
      has: (flag) => this.has(flag),
      mark: (...flags) => this.mark(...flags),
      changed: () => this.changed(),
      say: (words) => this.say(words),
      dark: (words) => hud.dark(words),
      play: (steps) => this.play(steps),
      soothe: () => this.soothe(),
      insists: (words) => this.insists(words),
      today: () => this.day,
      noisy: () => this.unrest > 1,
      depart: (thrown) => {
        Object.assign(this, { moving: "instituto", thrown });
        this.retire();
      },
    });
    this.institute = new Institute({ ...parts, pieces: this.pieces }, this.state, {
      has: (flag) => this.has(flag),
      mark: (...flags) => this.mark(...flags),
      say: (words) => this.say(words),
      dark: (words) => hud.dark(words),
      play: (steps) => this.play(steps),
      today: () => this.day,
      leave: () => {
        this.moving = "aeropuerto";
        this.retire();
      },
    });
    this.burden = new Burden(parts.player);
    this.before = new Prologue(parts, this.state, { changed: () => this.changed(), begins: () => this.begin() });
    this.flight = new Flight({ ...parts, pieces: this.pieces, family: new Family({ ...parts, burden: this.burden }) }, this.state, {
      has: (flag) => this.has(flag),
      mark: (...flags) => this.mark(...flags),
      say: (words, ms = READ) => hud.say(words, ms),
      dark: (words) => (this.note.toggle(false), hud.dark(words)),
      play: (steps) => this.play(steps),
      changed: () => this.changed(),
    });
    this.flight.onChoice = (heir) => this.onChoice(heir);
    this.burden.dress((cargo, material) => (cargo === "plate" ? this.crockery.carried(this.state.served.lucia ?? "arepas", material) : new THREE.Mesh(cargo === "arms" ? NOTHING : cargo === "bag" ? this.refuge.shapes.bag : cargo === "dose" ? this.institute.vial : this.dog.shapes[cargo], material)));
    this.plates = new Plates(this.larder, {
      onOpen: () => (controls.suspend(this.plates.key, true), hud.raise(true)),
      onClose: () => (hud.raise(false), controls.resume()),
      onServe: (sharing) => this.serve(sharing),
    });
    game.sheets.push(this.plates);
    game.story = () => structuredClone(this.state);
    game.onBack = (kept) => {
      Object.assign(this.state, kept);
      this.shovel = false;
      this.digging = null;
      this.scene = null;
      this.dog.dig(null);
      if (this.state.home === "instituto") this.institute.reset();
      // On the last days nobody goes on with two wounds, or he would not get any further.
      if (this.day >= DOSE_DAY) game.wounds.set(Math.min(1, game.wounds.count));
      this.lay();
      const from = this.flight.back();
      this.changed();
      return from;
    };
    this.errands = new Errands({
      day: () => this.day,
      done: (id) => this.has(id),
      has: (id) => game.belongings.pack.count(id),
      take: (id) => void game.belongings.pack.remove(id),
      give: (id) => game.give(id),
      say: (words) => hud.say(words, READ),
      meet: (spots) => game.meet(spots),
      part: (spots) => game.part(spots),
      finish: ({ id, flag, level }) => {
        game.changed();
        if (level === HOMES.ayuelos.level && this.state.home === "ayuelos") this.refuge.gave();
        if (id === "instituto_luz") this.institute.start();
        if (id === "medicinas_rincon") this.play([...TEXT.doctor.map((words, i) => [(i + 1) * 3.4, () => this.say(words)] as const), [14, () => this.mark("sabe_dosis")]]);
        this.mark(id, ...(flag ? [flag] : []));
        this.onErrand(id);
      },
    });
  }

  // What folk and life may ask.

  get day(): number {
    return this.state.day - this.state.late;
  }
  get date(): number {
    return this.prologue ? 0 : this.state.day;
  }

  // Day 0.

  /** It is still played, or told. */
  get prologue(): boolean {
    return this.before.on;
  }
  /** On to what happened between that day and the first one. */
  skipPrologue(): void {
    this.before.skip();
  }
  /** Where a new game begins, and where the compass leads until Day 23. */
  get starts(): Position | null {
    return this.before.starts;
  }
  get leads(): Prologue["goal"] {
    return this.before.goal;
  }
  /** The neighbours, who are part of it. */
  set people(people: People) {
    this.before.people = people;
  }

  /** What there is to do now, or nothing while something is told. */
  get task(): Task | null {
    if (this.prologue) return this.before.task;
    const { state: { home, dog, awake }, parts: { stage } } = this;
    if (!this.active || !awake || this.night !== null || this.telling) return null;
    const task = TASKS.needs[WAITS.get(this.asked) ?? this.asked];
    if (typeof task !== "function") return task ?? null;
    return task({ home, some: this.larder.total > 0, dog: typeof dog === "string" ? dog : this.brought ? "brought" : "elsewhere", yard: stage.level.name === YARD, shovel: this.shovel });
  }

  /** Whoever has the camera for the end. */
  set views(views: Views) {
    this.flight.views = this.before.views = views;
  }
  /** The beginning or the end is being told: nobody else says anything. */
  get telling(): boolean {
    return this.before.telling || this.flight.telling;
  }
  /** Crucial story moments where the main theme plays underneath. */
  get crucial(): boolean {
    return this.telling || this.night !== null;
  }
  /** What he says to himself instead. */
  get stays(): string {
    return this.prologue ? this.before.reason : TEXT.flight.stays;
  }
  /** On Day 0 and on the last day nobody goes into the city. */
  get bound(): boolean {
    return this.prologue || this.home.bare === true;
  }

  /** The living, some of whom keep an eye on him in the refuge. */
  set folk(folk: { people: readonly Witness[] }) {
    this.refuge.folk = folk;
  }

  /** Where they live now. */
  private get home(): Home {
    return HOMES[this.state.home];
  }
  private get lucia(): Lucia | null {
    return this.behind.get(this.home.level) ?? null;
  }

  /** Three of them say how things are today: "repartido_hoy", somebody has got a
   *  plate, "lucia_duerme", she sleeps from a sedative, and "sospecha", people in the
   *  refuge have noticed something. The others stay: what has happened, and the
   *  errands that are done. */
  /** What he has found out that is not of the day; the note has it at its foot. */
  clues: () => readonly string[] = () => [];
  /** What he has for her that calms her for one night, and is no sedative. */
  keepsake: () => { words: string; said: string; flag: string } | null = () => null;

  has(flag: string): boolean {
    const { served, asleep, day, flags } = this.state;
    if (flag === "repartido_hoy") return Object.keys(served).length > 0;
    if (flag === "lucia_duerme") return asleep >= day;
    if (flag === "sospecha") return this.refuge.suspected;
    if (flag === "sospecha_fuerte") return this.refuge.warned;
    return flags.includes(flag);
  }

  /** The line of the note that comes next, and his breath from 0 to 1. */
  get wanted(): string {
    return this.asked;
  }
  get breath(): number {
    return this.strain?.left ?? 1;
  }

  /** He has eaten or drunk something out there. */
  refresh(): void {
    this.strain?.renew();
  }

  hunger(who: Mouth): number {
    return this.state.hunger[who];
  }

  onChange(listener: () => void): void {
    this.listeners.push(listener);
  }

  /** The father has arrived, or the hands that he sees. */
  embody(body: Father | Hands): void {
    this.burden.embody(body);
  }

  /** What hunger does goes through his breath and his hands. */
  brace(fight: Fight): void {
    this.fight = fight;
    this.strain = new Strain(this.parts.player, fight);
  }

  /** A level is there. */
  join(level: Level): void {
    this.errands.join(level);
    if (level.name === YARD) this.yard(level);
    this.refuge.join(level);
    this.institute.join(level);
    this.flight.join(level);
    const home = Object.values(HOMES).find((one) => one.level === level.name && !one.bare);
    if (!home) return void this.tend();
    const door = locate(home.door, level.marks)!;
    this.behind.set(level.name, new Lucia(new THREE.Vector3(door.x, door.y, door.z), this.parts.sound, this.parts.horde, () => home.outside));
    this.lay();
    const story = this;
    const spot = (place: Place, words: () => string, act: () => void): Spot => ({ ...locate(place, level.marks)!, get words() { return words(); }, act });
    if (home !== HOMES.tower) {
      this.places.set(level.name, [
        spot(home.door, () => this.offers, () => this.door()),
        spot(home.table, () => (story.active && !story.shared ? TEXT.table.words : TEXT.table.later), () => this.table()),
        spot(home.bed, () => (story.warned.left > 0 ? TEXT.bed.anyway : story.unfinished ? TEXT.bed.words : TEXT.bed.sleep), () => this.bed()),
        spot(home.trunk!, () => TEXT.trunk[home === HOMES.ayuelos ? "ayuelos" : "instituto"], () => this.parts.game.keep("maleta")),
      ]);
      return void this.tend();
    }
    // Once they have left it, nothing is done there any more.
    const lives = () => story.active && story.state.home === "tower", unless = (words: string, act: () => void) => () => (story.active && story.state.home !== "tower" ? this.say(words) : act());
    this.parts.game.meet([
      spot(home.table, () => (lives() && !story.shared ? TEXT.table.words : TEXT.table.later), unless(TEXT.gone.table, () => this.table())),
      spot(home.door, () => (lives() && story.state.plate === "carried" ? TEXT.door.leave : (lives() && story.soothes) || TEXT.door.words), unless(TEXT.gone.door, () => this.door())),
      spot(home.bed, () => (!lives() ? TEXT.bed.look : story.warned.left > 0 ? TEXT.bed.anyway : story.unfinished ? TEXT.bed.words : TEXT.bed.sleep), unless(TEXT.gone.bed, () => this.bed())),
    ]);
    this.spots.pick = { ...BUNDLE, y: BUNDLE.y + 0.25, radius: 0.42, words: TEXT.dog.take, act: () => this.lift() };
    this.tend();
  }

  /** He plays, for the first time or again. */
  begin(): void {
    if (this.prologue) return this.before.begin();
    if (this.state.awake || this.night !== null) return;
    this.new = this.state.day === FIRST_DAY;
    this.parts.player.held = true;
    this.parts.hud.dark(TEXT.card(this.state.day), true);
    this.night = NIGHT.card;
  }

  /** Whether a key was for this. */
  press(code: string): boolean {
    if (this.prologue) return this.before.press(code);
    if (this.night !== null || this.digging !== null || this.scene) return true;
    if (["Digit1", "Strike", "KeyX", "KeyR"].includes(code) && this.parts.player.laden) {
      this.free(code);
      return true;
    }
    if (code !== "KeyJ") return false;
    this.write();
    this.note.toggle();
    return true;
  }

  /** @param dt nothing while the game waits
   *  @param real seconds that have passed all the same: a night does not wait */
  update(dt: number, real: number): void {
    this.before.update(dt);
    if (this.night !== null) this.sleep(real);
    if (this.scene) this.go(dt);
    this.warned.left = Math.max(0, this.warned.left - dt);
    this.pieces.update();
    if (this.frame++ % GLANCE === 0) this.glance();
    this.carry(dt);
    this.strain?.update(dt, this.active ? this.state.hunger.padre : 0);
    if (!this.active) return;
    if (this.digging !== null) this.dig(dt);
    this.refuge.update(dt);
    this.institute.update(dt, this.parts.stage.level.name);
    this.flight.update(dt, this.parts.stage.level.name);
    this.stay(dt);
    const { position } = this.parts.player, { bag, home } = this.state, inside = home !== "tower" && bag !== "hidden";
    if (inside) this.lucia?.door.copy(typeof bag === "object" ? bag : position);
    // In a suitcase nobody walks up and down.
    this.lucia?.update(dt, this.night !== null || (inside && this.unrest < 2) ? 0 : this.unrest);
    if (this.helped && Math.hypot(position.x - this.home.table.x, position.z - this.home.table.z) > GONE) {
      this.helped = false;
      this.lay();
    }
  }

  /** Day 0 is only there to try things: nothing of the story happens on it. */
  private get active(): boolean {
    return this.parts.stage.sky.weather.name === "dia23";
  }

  private get unrest(): Unrest {
    const { day, asleep, doses, calm, hunger, plate } = this.state;
    // From the third on she does not really sleep.
    if (asleep >= day) return doses > LASTS.length ? 1 : 0;
    const knocks = planOf(this.day).knocks;
    if (calm) return knocks ? 1 : 0;
    if (knocks || hunger.lucia > 1) return 2;
    return hunger.lucia || plate === "carried" || plate === "left" ? 1 : 0;
  }

  /** Something has happened that the others may want to know. */
  private changed(): void {
    this.errands.refresh();
    this.tend();
    this.write();
    this.parts.game.save();
    for (const listener of this.listeners) listener();
  }

  mark(...flags: string[]): void {
    this.state.flags.push(...flags.filter((flag, i) => !this.has(flag) && flags.indexOf(flag) === i));
    this.changed();
  }

  private say(words: string): void {
    this.parts.hud.say(words, READ);
  }

  /** Whether he does it all the same: the first time he is only told. */
  private insists(words: string): boolean {
    const { warned } = this, again = warned.left > 0 && warned.words === words;
    Object.assign(warned, { words, left: again ? 0 : SURE });
    if (!again) this.say(words);
    return again;
  }

  // Scenes that go on by themselves.

  private play(steps: readonly (readonly [at: number, act: () => void])[]): void {
    this.scene = { steps: [...steps], time: 0 };
    this.note.toggle(false);
    this.parts.player.held = true;
  }

  private go(dt: number): void {
    const scene = this.scene!;
    scene.time += dt;
    while (scene.steps.length && scene.steps[0]![0] <= scene.time) {
      const [, act] = scene.steps.shift()!;
      // Before the last one: it may start another.
      if (!scene.steps.length) {
        this.scene = null;
        this.parts.player.held = false;
      }
      act();
    }
  }

  // The note.

  private met({ met }: Need): boolean {
    if ("flag" in met) return this.has(met.flag) || (met.or !== undefined && this.has(met.or));
    // What he once had for that day stays crossed out, also after he has used it.
    const { state, parts: { game: { belongings: { pack, stores }, fleet } } } = this, had = `${state.day}:${met.item}`;
    if (this.has(had)) return true;
    const count = pack.count(met.item) + stores.alacena.count(met.item) + stores.baul.count(met.item) + stores.maleta.count(met.item);
    // A motorbike of the street that he has unlocked already, or filled.
    const rides = fleet().filter(({ id, key }) => key && LOCKED.includes(id));
    if (count < met.count && !(met.item === "llave_moto" && rides.length) && !(met.item === "gasolina" && rides.some(({ petrol }) => petrol >= ENOUGH))) return false;
    state.flags.push(had);
    return true;
  }

  /** What the day asks for so far, and the dog while he is not buried. */
  private get needs(): Line[] {
    const { day } = this, all = day > DOG_DAY && day <= LEAVING && !this.has(BURIED) ? [BURY, ...planOf(day).needs] : planOf(day).needs;
    const lines: Line[] = [];
    let done = true;
    for (const need of all) {
      if (need.then && !done) continue;
      const met = this.met(need);
      if (need !== BURY) done &&= met;
      lines.push({ words: need.line, done: met });
    }
    return lines;
  }

  /** At most three lines: what is done goes first when there are more. */
  private get lines(): Line[] {
    const lines = this.all;
    while (lines.length > 3) lines.splice(Math.max(0, lines.findIndex(({ done }) => done)), 1);
    return lines;
  }

  /** What the day asks for, and what the house does. */
  private get all(): Line[] {
    const { larder, state, needs } = this, { served, water, plate } = state;
    const hungry = MOUTHS.filter((who) => !served[who]);
    if (this.home.bare || (state.home === "ayuelos" && state.bag !== "hidden") || this.has(DOSE)) return needs;
    if (plate === "carried") return [...needs, { words: NOTE.plate, done: false }];
    if (hungry.length === MOUTHS.length) {
      const food = Math.min(larder.total, MOUTHS.length), wet = water || larder.count("agua") > 0;
      if (food === MOUTHS.length && wet) return [...needs, { words: NOTE.share, done: false }];
      if (needs.length) return [...needs, { words: NOTE.both, done: false }];
      return [{ words: NOTE.food[food]!, done: food === MOUTHS.length }, { words: NOTE.water, done: wet }];
    }
    const open = needs.filter(({ done }) => !done);
    const more = hungry.length && larder.total ? [{ words: NOTE.left(hungry), done: false }] : [];
    return [...open, ...more, { words: NOTE.sleep, done: false }];
  }

  /** Writes it again if it says something else, and tells about a new need. */
  private write(): void {
    const { lines } = this, { day } = this.state, clues = this.clues(), all = JSON.stringify([day, lines, clues]);
    if (all === this.written) return;
    this.written = all;
    this.note.write(day, lines, clues);
    // How far he has got with the food is no other need.
    const now = lines.find(({ done }) => !done)?.words ?? "";
    const need = (NOTE.food as readonly string[]).includes(now) ? NOTE.food[0] : now;
    if (need === this.asked) return;
    const before = this.asked;
    this.asked = need;
    if (before && this.active && this.night === null && this.parts.controls.playing) this.note.peek(need);
  }

  // The table.

  /** Everybody has eaten, and there is no bottle left to put there. */
  private get shared(): boolean {
    const { larder, state } = this;
    return MOUTHS.every((who) => state.served[who]) && (state.water || !larder.count("agua"));
  }

  private table(): void {
    const { larder, state } = this;
    if (!this.active) return this.say(TEXT.bed.notYet);
    if (state.dog === "arms") return this.say(TEXT.dog.arms);
    if (this.shared) return this.say(TEXT.table.done);
    if (!larder.total && (state.water || !larder.count("agua"))) return this.say(TEXT.table.empty);
    this.plates.open(state);
  }

  private serve({ plates, water }: Sharing): void {
    const { state, larder, parts } = this;
    for (const who of MOUTHS) {
      const id = plates[who];
      if (!id || state.served[who] || !larder.take(id)) continue;
      state.served[who] = id;
      if (who === "lucia") state.plate = "carried";
      else this.helped = true;
    }
    if (water && !state.water && larder.take("agua")) state.water = true;
    const [x, y, z] = this.home.dishes.padre;
    parts.game.taker?.reach(POINT.set(x, y, z), false);
    parts.game.changed();
    this.lay();
    const count = MOUTHS.filter((who) => state.served[who]).length;
    this.say([TEXT.table.served[count], state.water ? "" : TEXT.table.dry].filter(Boolean).join(" "));
    this.changed();
    this.onShare(count, state.water);
  }

  /** Shows the plates where they are. */
  private lay(): void {
    const { crockery, helped, home: { dishes }, state: { served, plate } } = this;
    for (const who of ["madre", "padre"] as const) crockery.set(who, served[who] ? dishes[who] : null, helped ? served[who] : null);
    crockery.set("lucia", plate === "left" || plate === "back" ? dishes.lucia : null, plate === "left" ? served.lucia : null);
  }

  // Her door.

  private door(): void {
    const { state, parts } = this;
    if (!this.active) return this.say(TEXT.door.hears[0]);
    if (state.home === "ayuelos") {
      if (state.bag === "hand") return this.has("sale_maleta") ? this.say(TEXT.leave.go) : this.hide();
      if (state.bag !== "hidden") return this.say(TEXT.bag.first);
      if (state.plate === "carried") return this.pass();
      if (this.refuge.leaving) return this.out();
      if (this.soothes) return this.refuge.dares() ? this.soothe(this.keepsake()) : undefined;
      if (this.day >= GOES && this.unrest && parts.game.belongings.pack.count("sedante")) return this.say(TEXT.door.useless);
      return this.say(TEXT.door.hears[this.unrest]);
    }
    if (state.plate === "carried") {
      const [x, y, z] = this.home.before;
      parts.game.taker?.reach(POINT.set(x, y, z), false);
      state.plate = "left";
      this.beside = 0;
      this.lay();
      this.say(state.calm || !this.unrest ? TEXT.door.left : `${TEXT.door.left} ${TEXT.door.hears[this.unrest]}`);
      return this.changed();
    }
    if (this.soothes) return this.soothe(this.keepsake());
    if (state.plate === "back" && !this.unrest) return this.say(TEXT.door.back);
    this.say(state.asleep >= state.day ? TEXT.door.asleep : state.calm ? TEXT.door.hadIt : TEXT.door.hears[this.unrest]);
  }

  /** What E offers at the closet, or at the suitcase in the booth; while somebody
   *  looks it says so. */
  private get offers(): string {
    const { state: { home, bag, plate }, refuge } = this;
    if (home === "instituto") return plate === "carried" ? TEXT.door.leave : TEXT.door.bag;
    const words = bag === "hand" ? (this.has("sale_maleta") ? null : TEXT.bag.hide) : bag !== "hidden" ? null : plate === "carried" ? TEXT.door.leave : refuge.leaving ? TEXT.leave.out : this.soothes;
    return !words ? TEXT.door.closet : refuge.watched ? TEXT.secret.despite(words) : words;
  }

  /** She comes out of the closet again, on the last day. */
  private out(): void {
    const { state, refuge, parts: { hud, game } } = this;
    if (!refuge.dares()) return;
    hud.dark("");
    this.play([
      [HIDE.inside, () => {
        game.leaf(CLOSET, true);
        state.bag = "hand";
        this.mark("sale_maleta");
      }],
      [HIDE.light, () => (game.leaf(CLOSET, false), hud.dark(null))],
      [HIDE.up, () => this.say(this.unrest > 1 ? TEXT.leave.outside : TEXT.leave.quiet)],
    ]);
  }

  /** The suitcase goes into the closet of the store. */
  private hide(): void {
    const { state, refuge, parts: { hud, game } } = this;
    if (!refuge.dares()) return;
    hud.dark("");
    this.play([
      [HIDE.inside, () => {
        game.leaf(CLOSET, true);
        state.bag = "hidden";
        this.lucia?.door.set(...LISTENS);
        this.mark("lucia_escondida");
      }],
      [HIDE.light, () => (game.leaf(CLOSET, false), hud.dark(null))],
      [HIDE.up, () => this.say(TEXT.bag.hidden)],
    ]);
  }

  /** In the refuge the door opens for a moment, and the plate is through. */
  private pass(): void {
    const { state, refuge, parts: { game } } = this;
    if (!refuge.dares()) return;
    game.leaf(CLOSET, true);
    this.play([
      [PASS.through, () => {
        game.taker?.reach(POINT.set(...this.home.before).setY(1), false);
        state.plate = "left";
        this.beside = 0;
        this.changed();
      }],
      [PASS.shut, () => game.leaf(CLOSET, false)],
      [PASS.up, () => this.say(TEXT.door.passed)],
    ]);
  }

  /** What E offers when he has something with him that would let her sleep, and she needs it. */
  private get soothes(): string | null {
    const { state: { day, asleep, hunger }, parts: { game } } = this;
    if (!this.active || this.day >= GOES || asleep >= day || !(planOf(this.day).knocks || hunger.lucia > 1)) return null;
    return this.keepsake()?.words ?? (game.belongings.pack.count("sedante") > 0 ? TEXT.door.soothe : null);
  }

  /** @param kept instead of a sedative */
  private soothe(kept: ReturnType<Story["keepsake"]> = null): void {
    const { state, parts: { game } } = this, [x, y, z] = typeof state.bag === "object" ? [state.bag.x, state.bag.y + 0.6, state.bag.z] : this.home.before;
    game.taker?.reach(POINT.set(x, y, z), false);
    if (kept) {
      state.asleep = state.day;
      this.say(kept.said);
      this.lucia?.hush();
      // Nor does the day ask for a sedative any more.
      return this.mark(kept.flag, `${state.day}:sedante`);
    }
    game.belongings.pack.remove("sedante");
    state.asleep = state.day + (LASTS[state.doses] ?? 0);
    this.say(TEXT.door.soothed[Math.min(state.doses, TEXT.door.soothed.length - 1)]!);
    state.doses++;
    this.lucia?.hush();
    game.changed();
    this.changed();
  }

  /** With somebody beside the door she grows calm. */
  private stay(dt: number): void {
    const { state, parts, unrest } = this;
    // Once he has been told, he knows that it is not the plate that does it.
    const knows = this.has("sabe_dosis") && state.home !== "tower" && (state.home !== "ayuelos" || state.bag === "hidden");
    if (this.home.bare || (state.plate !== "left" && !knows) || state.calm || this.night !== null || !dt) return;
    const { x, y, z } = parts.player.position, [px, py, pz] = this.home.before;
    if (Math.hypot(x - px, z - pz) > STAY.near || Math.abs(y - py) > 1) return void (this.beside = 0);
    if (state.home === "ayuelos" && this.refuge.watched) return;
    if ((this.beside += dt) < STAY.seconds) return;
    state.calm = true;
    this.lucia?.hush();
    if (state.home === "ayuelos" && knows && !this.has("se_quedo")) {
      this.say(TEXT.door.stays);
      return this.mark("se_quedo");
    }
    this.say(TEXT.door.calm[unrest > 1 ? 1 : 0]);
    this.changed();
  }

  // What he carries in both arms: her plate, the dog, the shovel.

  private carry(dt: number): void {
    const { state, parts: { player, game, stage }, burden, active } = this;
    // The shovel does not leave the cemetery.
    if (this.shovel && stage.level.name !== YARD) {
      this.shovel = false;
      this.tend();
    }
    // Nor does the suitcase go back into the city: the mother keeps it.
    if (state.bag === "hand" && this.night === null && stage.level.name !== HOMES.ayuelos.level) {
      state.bag = { ...DOCK.bag };
      this.tend();
    }
    const cargo = this.before.carries ? "dog" : !active || this.night !== null ? null : this.flight.shows ? "dose" : this.refuge.searched ? "arms" : state.bag === "hand" ? "bag" : this.shovel ? "shovel" : state.dog === "arms" ? "dog" : state.plate === "carried" ? "plate" : null;
    player.laden = cargo !== null;
    burden.wanted = cargo;
    burden.update(dt, !game.mount);
  }

  /** He wants his hands for something else: 1 lays the thing down, but not her plate. */
  private free(code: string): void {
    const { state, parts: { player, stage } } = this;
    if (code !== "Digit1" || (!this.shovel && state.dog !== "arms" && state.bag !== "hand")) return this.say(TEXT.shovel.busy);
    if (this.shovel) this.shovel = false;
    else {
      const { x, y, z } = player.position, ground = stage.ground(x, y, z), before = 0.55;
      const [px, pz] = freeSpot(ground, x - Math.sin(player.yaw) * before, z - Math.cos(player.yaw) * before, 0.2, 1) ?? [x, z];
      const laid = { level: stage.at(px, pz), x: px, y: ground.floor(px, pz) + 0.006, z: pz, yaw: player.yaw };
      if (state.bag === "hand") state.bag = laid;
      else state.dog = laid;
    }
    player.laden = false;
    this.changed();
  }

  // The dog.

  /** The corner of the cemetery, and the hut of the gardener. */
  private yard(level: Level): void {
    const { x, y, z } = this.dog.settle(level.marks[GRAVE]!), story = this;
    this.spots.grave = {
      x, y, z, radius: 0.55,
      get words() { return story.state.dog === "arms" ? TEXT.dog.leave : story.brought && story.shovel ? TEXT.dog.dig : TEXT.dog.look; },
      act: () => this.corner(),
    };
    this.spots.tool = {
      x: SHOVEL.x, y: SHOVEL.y + 0.95, z: SHOVEL.z, radius: 0.35,
      get words() { return story.shovel ? TEXT.shovel.back : TEXT.shovel.take; },
      act: () => {
        if (this.state.dog === "arms") return this.say(TEXT.dog.arms);
        this.shovel = !this.shovel;
        this.tend();
      },
    };
  }

  /** He lies beside the place where he will be buried. */
  private get brought(): boolean {
    const { state: { dog }, spots: { grave } } = this;
    return typeof dog === "object" && dog.level === YARD && !!grave && Math.hypot(dog.x - grave.x, dog.z - grave.z) < LAID.near;
  }

  /** Shows him and the shovel where they are, and offers what can be done. */
  private tend(): void {
    const { state, spots, active, offered, parts: { game } } = this, { dog } = state;
    this.dog.show(state, this.shovel);
    this.refuge.tend();
    this.institute.tend();
    this.flight.tend();
    const open = active && this.day >= DOG_DAY && !this.has(BURIED) && this.digging === null;
    const wants: [Spot | undefined, boolean][] = [[spots.pick, open && dog !== "arms" && !this.shovel], [spots.tool, open], [spots.grave, open && dog !== "home"]];
    for (const [level, places] of this.places) places.forEach((spot, i) => wants.push([spot, level === this.home.level && (!i || state.home !== "ayuelos" || state.bag === "hidden")]));
    if (spots.pick && dog !== "arms") {
      const { x, y, z } = dog === "home" ? BUNDLE : dog;
      Object.assign(spots.pick, { x, y: y + 0.25, z });
    }
    for (const [spot, wanted] of wants) {
      if (!spot || wanted === offered.has(spot)) continue;
      if (wanted) offered.add(spot), game.meet([spot]);
      else offered.delete(spot), game.part([spot]);
    }
  }

  private lift(): void {
    const { state } = this;
    if (state.plate === "carried") return this.say(TEXT.dog.first);
    state.dog = "arms";
    this.parts.hud.say(TEXT.dog.taken, 4200);
    this.changed();
  }

  /** E at the place of his grave. */
  private corner(): void {
    const { state, spots, parts } = this, { x, z } = spots.grave!;
    if (state.dog === "arms") {
      state.dog = { level: YARD, x, y: SHOVEL.y + 0.006, z: z + LAID.beyond, yaw: LAID.yaw };
      this.changed();
      return this.say(TEXT.dog.needs);
    }
    if (!this.brought) return this.say(TEXT.dog.here);
    if (!this.shovel) return this.say(TEXT.dog.needs);
    this.digging = 0;
    this.note.toggle(false);
    parts.player.held = true;
    if (this.fight) this.fight.blows.aim = POINT.set(x, 0, z).clone();
    this.tend();
  }

  private dig(dt: number): void {
    const { state, burden, spots, parts: { player, hud, sound } } = this, before = this.digging!, now = (this.digging = before + dt);
    const passes = (moment: number) => before < moment && now >= moment;
    const { x, y, z } = spots.grave!, dug = DIG.strokes * DIG.stroke;
    burden.stroke = now < dug ? (now % DIG.stroke) / DIG.stroke : null;
    for (let i = 0; i < DIG.strokes; i++) if (passes((i + DIG.cuts) * DIG.stroke)) sound.play(`paso_street_${i * 2}`, 0.9, POINT.set(x, y, z), { reference: 3, bright: 900, pitch: 0.52 });
    // Every stroke that is thrown aside makes the hole larger.
    this.dog.dig(now < dug + DIG.buried ? Math.floor(now / DIG.stroke + 0.25) / DIG.strokes : null);
    // His eyes go down to it, and the camera behind him comes round to his side.
    if (now < dug) {
      const outside = burden.seen, way = Math.atan2(-(x - player.position.x), -(z - player.position.z)) + (outside ? BESIDE : 0), pitch = outside ? -0.3 : -0.98;
      const share = 1 - Math.exp(-4 * dt);
      player.yaw += Math.atan2(Math.sin(way - player.yaw), Math.cos(way - player.yaw)) * share;
      player.pitch += (pitch - player.pitch) * share;
    }
    if (passes(dug + DIG.dark)) hud.dark("");
    if (passes(dug + DIG.buried)) {
      this.shovel = false;
      this.mark(BURIED);
    }
    if (passes(dug + DIG.light)) hud.dark(null);
    if (now < dug + DIG.up) return;
    this.digging = null;
    if (this.fight) this.fight.blows.aim = null;
    player.held = false;
    state.dog = "home";
    this.tend();
    this.say(TEXT.dog.buried);
  }

  /** Now and then: whether something is missing no longer, or he has got away. */
  private glance(): void {
    const { state, parts: { stage } } = this;
    this.write();
    if (!this.active || stage.level.name !== HOMES.ayuelos.level || state.home !== "tower" || this.night !== null || this.scene) return;
    const { needs } = planOf(this.day);
    if (!needs.some(({ met }) => "flag" in met && met.flag === AWAY) || !needs.every((need) => ("flag" in need.met && need.met.flag === AWAY) || this.met(need))) return;
    if (this.parts.game.mount) return void (this.warned.words !== TEXT.arrives && this.insists(TEXT.arrives));
    this.moving = "ayuelos";
    this.retire();
  }

  // The night.

  /** Why he would not go to bed yet, or nothing. */
  private get unfinished(): string | null {
    const { served, plate, home, gave } = this.state, hides = home === "ayuelos";
    if (plate === "carried") return TEXT.bed.plate;
    if (hides && this.day === GOES) return TEXT.bed.searched;
    if (MOUTHS.every((who) => !served[who])) return this.larder.total ? TEXT.bed.unshared : TEXT.bed.nothing;
    // What people will notice.
    if (hides && this.unrest > 1) return TEXT.bed.awake;
    return hides && !gave ? TEXT.bed.empty : null;
  }

  private bed(): void {
    if (!this.active) return this.say(TEXT.bed.notYet);
    if (this.state.dog === "arms") return this.say(TEXT.dog.arms);
    const { unfinished } = this;
    if (unfinished && !this.insists(unfinished)) return;
    this.warned.left = 0;
    this.retire();
  }

  /** It gets dark, and the day passes. */
  private retire(): void {
    const { parts } = this;
    this.dream = null;
    this.note.toggle(false);
    parts.player.held = true;
    parts.hud.dark("");
    this.night = 0;
    if (this.moving) this.bring(HOMES[this.moving].level);
  }

  /** Loads where they go; without a connection it tries again. */
  private bring(name: string): void {
    const { stage, game, hud } = this.parts;
    this.waits = true;
    stage.open(name).then((level) => {
      game.join(level);
      this.waits = false;
    }, (error: unknown) => {
      console.warn("No way to", name, error);
      hud.dark(TEXT.loading);
      setTimeout(() => this.bring(name), 3000);
    });
  }

  private sleep(dt: number): void {
    const { state, parts: { hud, player } } = this, before = this.night!, now = (this.night = this.waits ? Math.min(before + dt, NIGHT.passes - 0.01) : before + dt);
    const passes = (moment: number) => before < moment && now >= moment;
    if (passes(NIGHT.passes)) {
      if (this.rests()) return;
      this.dawn();
      this.parts.stage.sky.weather.resetDay(LEVELS[this.home.level]!.late ? 0.55 : 0.16);
    }
    const longer = this.dream ? SAYS : 0;
    // The first blow on her door is heard in the first night.
    if (passes(NIGHT.heard) && (state.day === FIRST_DAY + 1 || this.unrest > 1)) this.lucia?.knock(state.day === FIRST_DAY + 1 ? 1 : 3);
    if (this.dream && passes(NIGHT.heard)) hud.dark(this.dream);
    if (now < NIGHT.card + longer) this.lucia?.update(dt, 0);
    if (passes(NIGHT.card + longer)) hud.dark(TEXT.card(state.day));
    if (passes(NIGHT.light + longer)) hud.dark(null);
    if (now < NIGHT.up + longer) return;
    this.night = null;
    player.held = false;
    state.awake = true;
    this.changed();
    const wakes = this.new ? TEXT.first : (this.tells ?? planOf(this.day).wakes);
    this.tells = null;
    if (wakes) hud.say(wakes, 5200);
    this.new = false;
  }

  /** In the refuge the night itself may give them away; then the dark lasts until
   *  the other place is there.
   *  @returns whether it does */
  private rests(): boolean {
    const { state, moving, refuge } = this;
    if (moving || state.home !== "ayuelos") return false;
    refuge.dawn(this.has("lucia_duerme") || (state.calm && this.has("sabe_dosis")));
    if (!refuge.found && this.day !== GOES) return false;
    Object.assign(this, { moving: "instituto", thrown: true, night: 0 });
    this.bring(HOMES.instituto.level);
    return true;
  }

  /** The day has passed: what was eaten counts, and the knocked down get up. */
  private dawn(): void {
    const { state, parts: { game, horde } } = this;
    // A plate that never got to her goes back to the cupboard.
    if (state.plate === "carried" && state.served.lucia) {
      game.belongings.stores[this.home.stores[0]!].add(state.served.lucia);
      delete state.served.lucia;
    }
    for (const who of MOUTHS) {
      const had = state.hunger[who];
      if (!state.served[who]) state.hunger[who] = Math.min(WORST, had + 1);
      else if (state.water) state.hunger[who] = Math.max(0, had - 1);
    }
    if (this.moving === "ayuelos") this.move();
    else if (this.moving === "aeropuerto") this.fly();
    else if (this.moving) this.flee();
    // Whoever is not ready to leave, or has reached the end, has the same day again.
    else if (this.day === DOSE_DAY || this.day === LAST || (state.home === "tower" && this.day === LEAVING)) state.late++;
    Object.assign(state, { day: state.day + 1, awake: false, served: {}, water: false, plate: state.plate === "left" && this.home.dishes.lucia ? "back" : "none", calm: false } satisfies Partial<StoryState>);
    // From Day 30 on she does not sleep any more.
    if (this.day >= GOES) state.asleep = Math.min(state.asleep, state.day - 1);
    this.dream = this.moving ? (this.thrown ? TEXT.found.night : null) : (planOf(this.day).night ?? null);
    this.helped = false;
    this.lay();
    for (let i = game.finished.length - 1; i >= 0; i--) if (game.finished[i]!.left !== undefined) game.finished.splice(i, 1);
    horde.calm();
    this.strain?.renew();
    game.changed();
    const { wake, level } = this.home;
    game.arrive(this.moving === "ayuelos" ? { level, ...DOCK.him } : wake && { level, ...wake });
    if (this.moving) {
      this.onArrive();
      this.onMove(state.home, this.thrown);
    }
    this.moving = null;
    this.thrown = false;
    this.changed();
  }

  /** They leave the tower with what was in the cupboard, and Lucía in a suitcase. */
  private move(): void {
    const { state, parts: { game: { belongings: { stores } } } } = this;
    for (const [id, count] of [...stores.alacena.held]) {
      stores.maleta.add(id, count);
      stores.alacena.take(id, count);
    }
    Object.assign(state, { home: "ayuelos", bag: { ...DOCK.bag }, dog: "home" } satisfies Partial<StoryState>);
    state.flags.push(AWAY, "mudanza");
    this.shovel = false;
  }

  /** With the dose to the airport, and nobody comes back from there. */
  private fly(): void {
    const { state } = this, { level, bag } = HOMES.aeropuerto;
    Object.assign(state, { home: "aeropuerto", bag: { level, ...bag! }, late: state.day + 1 - FLIGHT } satisfies Partial<StoryState>);
    state.flags.push("madre_herida");
  }

  /** From the refuge to the institute: with what they have, or with no more than he
   *  has in his backpack. */
  private flee(): void {
    const { state, thrown, parts: { game: { belongings: { stores } } } } = this, { level, bag } = HOMES.instituto;
    if (thrown) stores.maleta.held.clear();
    this.tells = this.has("sabe_dosis") ? null : TEXT.found.dose;
    Object.assign(state, { home: "instituto", bag: { level, ...bag! }, late: state.day + 1 - (GOES + 1) } satisfies Partial<StoryState>);
    state.flags.push(LEFT, ...(this.tells ? ["sabe_dosis"] : []), ...(thrown ? ["echados"] : []));
  }
}

const NOTHING = new THREE.BufferGeometry();
/** The door of the closet, and where she is heard behind it. */
const CLOSET = "door_escondite", LISTENS = [1134.26, 1.2, 69.95] as const;

const POINT = new THREE.Vector3();
/** Those in the street that need the key of Day 26, and a tank that gets them far. */
const LOCKED = ["moto_crema", "moto_negra"], ENOUGH = 0.45;
