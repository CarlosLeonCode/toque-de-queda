import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { Game } from "../game";
import { type Gate, line } from "../hinge";
import { type ItemId, kind } from "../items";
import type { Level } from "../level";
import type { Player } from "../player";
import type { Sound } from "../sound";
import type { Stage } from "../stage";
import type { Spot } from "./errands";
import { COLD } from "./food";
import { coloured, type Pieces } from "./pieces";
import { GOES, TEXT } from "./script";
import type { StoryState } from "./state";

/** Where they arrive: he, the suitcase and, in folk/cast.ts, the mother. */
export const DOCK = { him: { x: 1125.4, y: -0.89, z: 105.3, yaw: 0 }, bag: { level: "ayuelos", x: 1126.35, y: -0.93, z: 104.2, yaw: 0.5 } };
/** Before the guard, who stands at (1126.5, 90.6). */
const CHECK = { x: 1126.4, y: 0.3, z: 91.05, radius: 0.42 };
/** Nobody with a suitcase goes up the ramp before that. */
const RAMP: [number, number, number, number] = [1120.6, 89.25, 1127.4, 89.25];
/** Between the two there he is inside, and she comes in behind him. */
const INSIDE = 96.8;
/** By the pot, where everybody leaves something. */
const POT = { x: 1112.35, y: 1.12, z: 40.9, radius: 0.34 };
/** Nobody with a suitcase leaves without a word. */
const EXIT: [number, number, number, number] = [1116, 93.4, 1132, 93.4];
/** The radio, before the man who listens to it; and outside, the door of the refuge. */
const RADIO = { x: 1135.4, y: 1.35, z: 24.1, radius: 0.45 }, KNOCKS = { x: 1124, y: 0.3, z: 99.7, radius: 0.5 };
/** Who speaks up for them at the end, by what he has done for each, and what they
 *  put in the suitcase for the way. */
const FRIENDS: readonly { flag: string; words: string; gift: ItemId }[] = [
  { flag: "leche_bebe", words: "La mamá del niño: Él nos consiguió la leche. Déjenlos pasar.", gift: "agua" },
  { flag: "aporte_ayuelos", words: "El de la libreta: Aquí está apuntado, él sí cumplió. Abran.", gift: "panela" },
  { flag: "cinta_costurera", words: "La costurera: Llévense esto, allá arriba hace un frío tremendo.", gift: "vendas" },
  { flag: "razon_iglesia", words: "El muchacho: Él se pegó la vuelta hasta la iglesia a llevar la razón.", gift: "atun" },
  { flag: "paso_cerrado", words: "El de la ronda: Desde que aseguró ese portón, al menos puedo dormir.", gift: "pilas" },
];
/** No more of them speak. */
const VOICES = 2;
/** The door of the store, and what is behind it. */
const STORE = { door: "door_bodega", x: 1129, z: 73, from: 1129.4, near: 1.5 };
/** The gate of the flats at the end of the barrio: the fence, the opening, where he
 *  pulls it from, and seconds until it is shut. */
const FENCE = { x: 1173.4, y: 0.15, from: 118, to: 121.8, seconds: 2.6, open: 3.75, spot: { x: 1172.9, y: 1.1, z: 118.3, radius: 0.45 } };

/** Metres at which somebody sees what he does, upright and crouched, and how far
 *  aside, in radians. */
const EYES = { stand: 11, crouch: 4.5, aside: 1.1 };
/** They know, or are his own. */
const FAMILY = ["madre", "doctor_rincon"];
const ROUND = "vecino_camiseta";
/** What it costs to be seen at her door, a night on which she is heard, a day without
 *  bringing anything; from how much on people show that they suspect, say
 *  that they will look, and have found her. */
export const DOUBT = { seen: 2, heard: 1, empty: 1, shows: 2, warns: 4, found: 5 };
/** Seconds that somebody still counts as looking who has just passed a shelf. */
const MEMORY = 1.5;
/** Frames between two looks. */
const GLANCE = 6;

/** Somebody of the refuge, as folk knows them. */
export interface Witness {
  readonly who: { file: string };
  readonly here: boolean;
  readonly lying: boolean;
  readonly walking: boolean;
  readonly waits: boolean;
  readonly tall: number;
  readonly position: THREE.Vector3;
  readonly heading: number;
  stare(seconds: number): void;
  follow(): void;
}

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  sound: Sound;
  pieces: Pieces;
}

/** What it takes from the story. */
interface Hooks {
  has(flag: string): boolean;
  mark(...flags: string[]): void;
  changed(): void;
  say(words: string): void;
  dark(words: string | null): void;
  /** Steps of a scene, by seconds; he stands still until the last one. */
  play(steps: readonly (readonly [at: number, act: () => void])[]): void;
  soothe(): void;
  /** The day of the table. */
  today(): number;
  /** He insists on something that he had better not do. */
  insists(words: string): boolean;
  /** They leave the refuge, or are thrown out. */
  depart(thrown: boolean): void;
  /** She can be heard. */
  noisy(): boolean;
}

/** The refuge of the mall while they live in it: how Lucía got in, who looks when
 *  he goes to her, and what he does for the others. */
export class Refuge {
  /** Those who are there. */
  folk: { people: readonly Witness[] } | null = null;
  readonly shapes = { bag: suitcase() };
  private readonly bag: THREE.Group;
  private readonly gate: THREE.Group;
  private level: Level | null = null;
  private readonly spots: Record<"bag" | "check" | "pot" | "gate" | "leaf" | "radio" | "door", Spot> & Partial<Record<"trunk", Spot>>;
  private readonly offered = new Set<Spot>();
  private readonly ramp: Gate;
  private readonly shut: Gate;
  private readonly exit: Gate;
  /** When each of them has last looked at him, and the seconds until now. */
  private readonly looked = new Map<Witness, number>();
  private time = 0;
  /** Seconds that the gate has been moving, and how far it is shut. */
  private pulls: number | null = null;
  private frame = 0;
  private told = 0;
  private outside = true;
  /** The guard is looking at his arms. */
  searched = false;

  constructor(private readonly parts: Parts, private readonly state: StoryState, private readonly hooks: Hooks) {
    const { pieces } = parts, { has } = hooks, refuge = this;
    this.bag = pieces.add(this.shapes.bag);
    this.gate = pieces.add(bars());
    const ramp = line(RAMP), exit = line(EXIT), shut = line([FENCE.x, FENCE.from, FENCE.x, FENCE.to]);
    this.ramp = { distance: (x, z) => (state.bag === "hand" && !has("entraron") ? ramp.distance(x, z) : Infinity) };
    this.exit = { distance: (x, z) => (this.goes ? exit.distance(x, z) : Infinity) };
    this.shut = { distance: (x, z) => (this.pulls !== null || has("paso_cerrado") ? shut.distance(x, z) - 0.05 : Infinity) };
    this.spots = {
      bag: { x: 0, y: 0, z: 0, radius: 0.42, get words() { return refuge.sleeps || !refuge.dose ? TEXT.bag.take : TEXT.door.soothe; }, act: () => this.lift() },
      check: { ...CHECK, get words() { return refuge.goes ? TEXT.leave.words : TEXT.check.words; }, act: () => (this.goes ? this.leave() : this.search()) },
      pot: { ...POT, words: TEXT.pot.words, act: () => this.give() },
      radio: { ...RADIO, words: TEXT.radio.words, act: () => this.listen() },
      door: { ...KNOCKS, words: TEXT.found.door, act: () => hooks.say(TEXT.found.back) },
      gate: { ...FENCE.spot, words: TEXT.gate.words, act: () => this.pull() },
      leaf: { x: FENCE.x + 0.1, y: 1.2, z: 120, radius: 0.5, words: TEXT.gate.through, act: () => this.slip() },
    };
  }

  join(level: Level): void {
    if (level.name !== "ayuelos") return;
    this.level = level;
    this.offered.clear();
    this.tend();
  }

  /** On the last day, once it is known that the rooms will be searched: she has to
   *  come out; and he has the suitcase and wants to leave. */
  get leaving(): boolean {
    const { state, hooks: { has } } = this;
    return state.home === "ayuelos" && state.bag === "hidden" && has("oyo_vuelo");
  }
  private get goes(): boolean {
    const { state, hooks: { has } } = this;
    return state.home === "ayuelos" && state.bag === "hand" && has("sale_maleta");
  }

  /** Shows what is there, and offers what can be done. */
  tend(): void {
    const { state, hooks: { has }, level, parts: { game, pieces, stage }, spots, offered } = this, { bag } = state;
    const lies = typeof bag === "object";
    if (lies) {
      this.bag.visible = true;
      pieces.put(this.bag, bag.level, bag.x, bag.y, bag.z, bag.yaw);
      Object.assign(spots.bag, { x: bag.x, y: bag.y + 0.75, z: bag.z });
    } else if (!this.searched) this.bag.visible = false;
    if (!level || stage.get("ayuelos") !== level) return;
    this.slide(has("paso_cerrado") ? 1 : 0);
    const lives = state.home === "ayuelos", settled = lives && bag === "hidden";
    const wants: [Spot, boolean][] = [
      [spots.bag, lies && lives], [spots.check, lives && ((has("entrando") && !has("entraron")) || this.goes)], [spots.pot, settled && !state.gave],
      [spots.radio, settled && this.hooks.today() === GOES && !has("oyo_vuelo")], [spots.door, has("echados")], [spots.gate, lives && !has("paso_cerrado") && this.pulls === null], [spots.leaf, has("paso_cerrado")],
    ];
    for (const [spot, wanted] of wants) {
      if (wanted === offered.has(spot)) continue;
      if (wanted) offered.add(spot), game.meet([spot]);
      else offered.delete(spot), game.part([spot]);
    }
    // Behind the brooms.
    if (bag === "hidden") pieces.put(this.bag, "ayuelos", 1136.5, 0.15, 71.2, 0.9);
    game.lock("door_escondite", lives);
    for (const leaf of FRONT) game.lock(leaf, has("echados"));
  }

  update(dt: number): void {
    if (this.pulls !== null) this.haul(dt);
    this.time += dt;
    if (!dt || this.frame++ % GLANCE) return;
    const { state, hooks, level, parts: { player, stage } } = this;
    if (!level || stage.level !== level) return;
    // The grids forget them whenever a level arrives.
    for (const grid of level.grids) for (const [gate, x, z] of [[this.ramp, 1124, 90], [this.exit, 1124, 93], [this.shut, FENCE.x + 1, 120]] as const) if (grid.owns(x, z) && !grid.gates.includes(gate)) grid.gates.push(gate);
    const { x, y, z } = player.position;
    if (state.bag === "hand" && !hooks.has("entraron") && y < 0) {
      if (z < INSIDE && z > RAMP[1] && x > 1117 && x < 1131 && !hooks.has("entrando")) hooks.mark("entrando");
      const now = performance.now();
      if (this.ramp.distance(x, z) < 0.6 && now - this.told > 4000) {
        this.told = now;
        hooks.say(TEXT.check.first);
      }
    }
    if (this.goes && this.exit.distance(x, z) < 0.6 && performance.now() - this.told > 4000) {
      this.told = performance.now();
      hooks.say(TEXT.leave.first);
    }
    for (const one of this.folk?.people ?? []) if (one.here && !one.lying && !FAMILY.includes(one.who.file) && this.eyes(one)) this.looked.set(one, this.time);
    this.round(x, z);
  }

  /** The man on his rounds opens the store for himself, and comes after whoever he
   *  sees going in there with a plate. */
  private round(x: number, z: number): void {
    const { state, parts: { game } } = this, man = this.folk?.people.find(({ who }) => who.file === ROUND);
    if (!man?.here) return;
    const away = Math.hypot(man.position.x - STORE.x, man.position.z - STORE.z);
    if (man.walking && away < STORE.near) game.leaf(STORE.door, true);
    const outside = !(x > STORE.from && z > 68 && z < 78);
    if (this.outside && !outside && state.plate === "carried" && this.eyes(man)) man.follow();
    this.outside = outside;
  }

  /** People show that they have noticed something. */
  get suspected(): boolean {
    return this.state.home === "ayuelos" && this.state.doubt >= DOUBT.shows;
  }
  /** They say that they will look into it. */
  get warned(): boolean {
    return this.suspected && this.state.doubt >= DOUBT.warns;
  }
  /** Nobody doubts any more. */
  get found(): boolean {
    return this.suspected && this.state.doubt >= DOUBT.found;
  }

  // Who looks.

  /** Somebody who sees him now or has just done so, or nobody. */
  get watched(): Witness | null {
    for (const [one, when] of this.looked) if (one.here && this.time - when < MEMORY) return one;
    return null;
  }

  private eyes({ position, heading, tall }: Witness): boolean {
    const { player, stage } = this.parts, { x, y, z } = player.position, dx = x - position.x, dz = z - position.z;
    if (Math.abs(y - position.y) > 1.6 || Math.hypot(dx, dz) > (player.body === "crouch" ? EYES.crouch : EYES.stand)) return false;
    const off = Math.atan2(-dx, -dz) - heading;
    if (Math.abs(Math.atan2(Math.sin(off), Math.cos(off))) > EYES.aside) return false;
    return stage.obstacles.sees(FROM.set(position.x, position.y + tall * 0.92, position.z), x, y + player.eye * 0.85, z);
  }

  /** He wants to go to her door. Whoever looks turns to him first, and if he does it
   *  all the same they will remember it.
   *  @returns whether he does */
  dares(): boolean {
    const { state, hooks } = this, { watched } = this;
    if (!watched) return true;
    watched.stare(6);
    if (!hooks.insists(TEXT.secret.watched)) return false;
    state.doubt += DOUBT.seen;
    if (!this.found) return true;
    hooks.play([
      [0, () => hooks.say(TEXT.found.who)],
      [3, () => hooks.say(TEXT.found.mother)],
      [6, () => hooks.depart(true)],
    ]);
    return false;
  }

  // The suitcase.

  private get sleeps(): boolean {
    return this.hooks.has("lucia_duerme");
  }
  private get dose(): boolean {
    return this.parts.game.belongings.pack.count("sedante") > 0;
  }

  private lift(): void {
    const { state, hooks } = this;
    if (!this.sleeps) {
      if (this.dose) return hooks.soothe();
      if (!hooks.insists(TEXT.bag.awake)) return;
    }
    state.bag = "hand";
    hooks.say(TEXT.bag.taken);
    hooks.changed();
  }

  /** The guard looks at his arms, and the mother keeps her busy. */
  private search(): void {
    const { state, hooks, sleeps } = this, id = this.spare;
    if (state.bag !== "hand") return hooks.say(TEXT.bag.first);
    if (!id) return hooks.say(TEXT.check.empty);
    this.searched = true;
    this.stand();
    const { guard, mother } = TEXT.check, [first, last] = sleeps ? guard.calm : guard.noise;
    hooks.play([
      [0, () => hooks.say(guard.arms)],
      [2.7, () => hooks.say(mother.water)],
      [5.4, () => hooks.say(first)],
      [8.1, () => hooks.say(sleeps ? mother.children : mother.noise)],
      [10.8, () => {
        this.hand(id);
        this.searched = false;
        this.tend();
        hooks.say(last);
      }],
      [13.2, () => {
        state.gave = true;
        if (!sleeps) state.doubt += DOUBT.seen;
        hooks.mark("entraron");
      }],
    ]);
  }

  // The last day.

  private listen(): void {
    const { hooks } = this, [first, second, third] = TEXT.radio.lines;
    hooks.play([[0, () => hooks.say(first!)], [3.4, () => hooks.say(second!)], [6.2, () => hooks.say(third!)], [9.6, () => hooks.mark("oyo_vuelo")]]);
  }

  /** Past the guard, with her in the suitcase: whom he has helped speaks up for them. */
  private leave(): void {
    const { hooks, parts: { game } } = this, { guard, mother, end, dose } = TEXT.leave, noise = hooks.noisy();
    const friends = FRIENDS.filter(({ flag }) => hooks.has(flag)).slice(0, VOICES), how = noise ? "noise" : "quiet", steps: [number, () => void][] = [];
    let at = 0;
    const next = (seconds: number, act: () => void) => (steps.push([at, act]), (at += seconds));
    this.searched = true;
    this.stand();
    next(2.8, () => hooks.say(guard[how]));
    next(2.6, () => hooks.say(mother[how]));
    for (const { words, gift } of friends) next(3, () => (hooks.say(words), game.belongings.stores.maleta.add(gift)));
    if (!hooks.has("sabe_dosis")) next(3, () => (hooks.say(dose), hooks.mark("sabe_dosis")));
    next(3, () => hooks.say(friends.length ? end.helped : end[how]));
    next(0, () => {
      this.searched = false;
      hooks.depart(noise && !friends.length);
    });
    hooks.play(steps);
  }

  /** The suitcase stands beside him while they look at his arms. */
  private stand(): void {
    const { x, y, z } = this.parts.player.position, { yaw } = this.parts.player;
    this.parts.pieces.put(this.bag, "ayuelos", x + Math.cos(yaw) * 0.62, y, z - Math.sin(yaw) * 0.62, yaw);
  }

  // What he brings.

  /** Something to eat that he can do without: what needs a fire first, then what spoils. */
  private get spare(): ItemId | null {
    const { pack, stores } = this.parts.game.belongings;
    for (const all of [pack.piles.map(({ id }) => id), [...stores.maleta.held.keys()]]) {
      const food = all.filter((id) => kind(id).group === "comida"), one = food.find((id) => !COLD.includes(id)) ?? COLD.find((id) => food.includes(id));
      if (one) return one;
    }
    return null;
  }

  /** One of them goes to the others. */
  private hand(id: ItemId): void {
    const { game } = this.parts, { pack, stores } = game.belongings;
    if (!pack.remove(id)) stores.maleta.take(id);
    game.changed();
  }

  private give(): void {
    const { hooks, parts: { game }, spare } = this;
    if (!spare) return hooks.say(TEXT.pot.empty);
    this.hand(spare);
    game.taker?.reach(FROM.set(POT.x, POT.y, POT.z), false);
    game.changed();
    this.gave();
    hooks.say(TEXT.pot.done);
    hooks.changed();
  }

  /** He has brought something today: that counts for them. */
  gave(): void {
    const { state } = this;
    state.gave = true;
    this.favour();
  }

  favour(): void {
    this.state.doubt = Math.max(0, this.state.doubt - 1);
  }

  /** The night has passed: what they have heard, and who has brought nothing. */
  dawn(slept: boolean): void {
    const { state } = this;
    if (state.home !== "ayuelos" || state.bag !== "hidden") return;
    if (!slept) state.doubt += DOUBT.heard;
    if (!state.gave) state.doubt += DOUBT.empty;
    state.gave = false;
  }

  // The gate of the flats.

  private pull(): void {
    const { parts: { player, sound }, hooks } = this;
    if (player.position.x > FENCE.x - 0.3) return hooks.say(TEXT.gate.outside);
    this.pulls = 0;
    this.tend();
    sound.play("porton_cierra", 0.9, FROM.set(FENCE.x, 1, 120), { reference: 4 });
    hooks.play([[FENCE.seconds + 0.3, () => {
      this.pulls = null;
      hooks.say(TEXT.gate.done);
      player.noises.startle(FROM.set(FENCE.x, 1, 120), 22);
      this.favour();
      hooks.mark("paso_cerrado");
    }]]);
  }

  /** Shut it may be, but the flats behind it are still his: he opens it as far as he
   *  needs, and nobody else gets through. */
  private slip(): void {
    const { parts: { player, sound }, hooks } = this, inwards = player.position.x < FENCE.x;
    hooks.dark("");
    hooks.play([
      [0.5, () => {
        player.teleport(FENCE.x + (inwards ? 1.25 : -1.1), 120, inwards ? -Math.PI / 2 : Math.PI / 2, FENCE.y);
        sound.play("porton_cierra", 0.6, FROM.set(FENCE.x, 1, 120), { reference: 3 });
      }],
      [0.9, () => hooks.dark(null)],
    ]);
  }

  private haul(dt: number): void {
    this.pulls = Math.min(FENCE.seconds, this.pulls! + dt);
    this.slide(THREE.MathUtils.smoothstep(this.pulls / FENCE.seconds, 0, 1));
  }

  /** @param share how far it is shut */
  private slide(share: number): void {
    this.parts.pieces.put(this.gate, "ayuelos", FENCE.x + 0.24, FENCE.y, FENCE.from - FENCE.open * (1 - share), 0);
  }
}

const FROM = new THREE.Vector3();
const FRONT = ["door_refugio_l", "door_refugio_r"];

const box = (w: number, h: number, d: number, x: number, y: number, z: number, colour: string) => coloured(new THREE.BoxGeometry(w, h, d).translate(x, y, z), colour);

/** The large suitcase of the family, on its wheels: wine red with two straps, a
 *  heart like those of her door, and the edge of a blanket in the zip. Its handle is
 *  1 m over the floor. */
function suitcase(): THREE.BufferGeometry {
  const shell = new THREE.CylinderGeometry(0.29 * Math.SQRT2, 0.29 * Math.SQRT2, 0.7, 8, 1).rotateY(Math.PI / 8), at = shell.getAttribute("position");
  // An octagon pressed to a box with bevelled corners.
  for (let i = 0; i < at.count; i++) at.setXYZ(i, THREE.MathUtils.clamp(at.getX(i) * 1.02, -0.29, 0.29), at.getY(i) + 0.43, THREE.MathUtils.clamp(at.getZ(i) * 0.7, -0.17, 0.17));
  const parts = [
    coloured(shell, (_x, y) => (y > 0.77 || y < 0.09 ? "#5a1c26" : "#7c2733")),
    box(0.6, 0.72, 0.016, 0, 0.43, 0, "#3a1218"),
    ...[-0.15, 0.15].map((x) => box(0.05, 0.725, 0.36, x, 0.43, 0, "#c79a4b")),
    ...[-0.13, 0.13].map((x) => box(0.018, 0.24, 0.018, x, 0.89, 0.1, "#aeb4b8")),
    box(0.3, 0.035, 0.035, 0, 1.01, 0.1, "#23262a"),
    ...[-0.22, 0.22].flatMap((x) => [-0.11, 0.11].map((z) => coloured(new THREE.CylinderGeometry(0.04, 0.04, 0.03, 8).rotateZ(Math.PI / 2).translate(x, 0.04, z), "#23262a"))),
    // Two squares and a point are a heart.
    ...[[-0.022, 0.6], [0.022, 0.6], [0, 0.578]].map(([x, y]) => coloured(new THREE.BoxGeometry(0.045, 0.045, 0.012).rotateZ(Math.PI / 4).translate(x!, y!, -0.176), "#e58aa6")),
    ...[0.24, 0.3, 0.36].map((x, i) => box(0.014, 0.05, 0.05, 0.298, x, 0.012, i % 2 ? "#f0e6cf" : "#2f6fa3")),
  ];
  return mergeGeometries(parts);
}

/** The gate that slides behind the fence of the flats, along Z from its first post. */
function bars(): THREE.BufferGeometry {
  const long = FENCE.to - FENCE.from, iron = "#3c4146", parts = [0.14, 1.15, 2.1].map((y) => box(0.05, 0.07, long, 0, y, long / 2, iron));
  for (let z = 0.06; z < long; z += 0.17) parts.push(box(0.022, 2, 0.022, 0, 1.13, z, iron));
  parts.push(box(0.012, 0.42, 0.9, -0.03, 1.35, long / 2, "#d8c9a0"), box(0.014, 0.08, 0.66, -0.036, 1.42, long / 2, "#8c2f2a"), box(0.014, 0.05, 0.5, -0.036, 1.28, long / 2, "#3c4146"));
  return mergeGeometries(parts);
}
