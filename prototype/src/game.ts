import * as THREE from "three";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import type { Father } from "./father";
import { Flights, type Taker } from "./flights";
import type { Hands } from "./hands";
import { freeSpot, wayOut } from "./ground";
import type { Part } from "./hinge";
import type { Hud } from "./hud";
import { Belongings, type Pile, type Store } from "./inventory";
import { type ItemId, kind, refusal, type StoreId, TIGHT, within } from "./items";
import type { Level } from "./level";
import { type DoorPlan, FIRST_LEVEL, LEVELS, type LevelPlan, type Mark, type Spot, type Way } from "./levels";
import { AT_HOME } from "./loot";
import type { Materials } from "./materials";
import { Panel } from "./panel";
import type { Player } from "./player";
import { type Catalog, Props, type Shapes } from "./props";
import { fill, type Finished, pour, type Position, type Saved, storage } from "./save";
import type { Stage } from "./stage";
import { fresh, type StoryState } from "./story/state";
import { choose, type Looker, type Target } from "./targets";
import { type Thing, Things } from "./things";
import { Wardrobe } from "./wardrobe";
import { Wounds } from "./wounds";

/** Something E acts on, and what it says. */
export interface Hit extends Target {
  words: string;
  act(): void;
  thing?: Thing;
  /** Among the props of its level. */
  props?: Props;
  at?: number;
}

type Furniture = LevelPlan["stores"][number];

/** Metres a moving door may press into someone before it turns back. Folding ones
 *  bulge halfway and then leave him more room than before. */
const JAMMED = { door: 0.05, folding: 0.13 };
/** Metres from the middle of a door at which it may shut somebody in. */
const BESIDE = 1.2;
/** Room that a thing on the floor needs at least. */
const BARE = 0.05;
/** Frames between two looks at the roof over him. */
const GLANCE = 8;
const DROPS = [0.7, 0.55, 0.85, 0.42].flatMap((ahead) => [0, 0.5, -0.5, 1, -1].map((aside) => [ahead, aside] as const));

const point = new THREE.Vector3(), color = new THREE.Color(), pose = new THREE.Matrix4();
const place = (x: number, y: number, z: number, yaw: number) => pose.makeRotationY(yaw).setPosition(x, y, z);

/** The loop of the game: what lies around, what E does to it, and what is kept
 *  between visits. It knows levels only through their plans. */
export class Game {
  readonly belongings = new Belongings();
  readonly wounds = new Wounds();
  readonly things: Things;
  /** Null until his model has arrived. */
  father: Father | null = null;
  hands: Hands | null = null;
  /** Something is his, and later it is out of sight as well. */
  onPick: (id: ItemId) => void = () => {};
  onStowed: (id: ItemId) => void = () => {};
  /** He wants to go to another part of the city. */
  onWay: (way: Way) => void = () => {};
  /** A level is there, and nobody has been put into it yet. */
  onJoin: (level: Level) => void = () => {};
  /** What the game keeps of the vehicles. */
  fleet: () => Saved["vehicles"] = () => this.saved?.vehicles ?? [];
  /** What the game keeps of the story. */
  story: () => StoryState = () => this.saved?.story ?? fresh();
  /** After he died: the story goes back as well. */
  onBack: (story: StoryState) => Position | null = () => null;
  /** Nothing is kept while the end is told: whoever comes back is where he was before. */
  still = false;
  /** When this is there, E is only for these, and what lies around is out of sight: on
   *  Day 0 nothing of the city is his to take. */
  only: { has(hit: Target): boolean } | null = null;
  /** Other panels that cover the same strip of the screen as the backpack. */
  readonly sheets: { readonly shown: boolean; readonly height: number; close(): void }[] = [];
  /** What he rides or pushes, which moves him instead of his feet, and what E does
   *  on it. Until he is off it there is nothing else for him. */
  mount: { move(dt: number): void; words: string | null } | null = null;
  /** He uses something out of the backpack. Says why not, or nothing. */
  onUse: (id: ItemId) => string | null = () => null;
  /** What he can do with something out of the backpack, and in what state it is. */
  offers: (id: ItemId) => { verb: string; state: string } | null = () => null;
  /** Blows that his weapons have taken, in states and parts of one. */
  readonly wear = new Map<ItemId, number>();
  /** Rounds in his guns, and loose ones of each kind of ammunition. */
  readonly rounds = new Map<ItemId, number>();
  /** He aims, so the middle of the picture matters behind him as well. */
  sight = false;
  /** Whom he has finished or knocked down, for the streets and for the story. */
  readonly finished: Finished[] = [];
  target: Hit | null = null;
  /** What he has to do while somebody holds him; E is for nothing else then. */
  private plight: string | null = null;
  private hits: Hit[] = [];
  private readonly props = new Map<string, Props>();
  /** Doors that stand as he had left them. */
  private readonly unlocked = new Set<DoorPlan>();
  private readonly shapes: Shapes;
  private readonly flights: Flights;
  private readonly panel: Panel;
  private wardrobe: Wardrobe | null = null;
  /** The furniture that stands open. */
  private opened: { plan: Furniture; level: Level; middle: THREE.Vector3 } | null = null;
  private shown: number[] = [];
  private erased = false;
  /** The game as it was kept last. */
  private kept: Saved | null = null;
  /** How far the picture has moved up to make room for the panel, in pixels. */
  private lift = 0;
  private frame = 0;
  private readonly looker: Looker;

  constructor(
    private readonly stage: Stage,
    private readonly catalog: Catalog,
    private readonly materials: Materials,
    private readonly player: Player,
    private readonly controls: Controls,
    private readonly views: Views,
    private readonly hud: Hud,
    private readonly camera: THREE.PerspectiveCamera,
    private readonly saved: Saved | null,
  ) {
    this.shapes = catalog.shapes;
    this.things = new Things(saved ?? undefined);
    this.kept = saved;
    this.wounds.set(saved?.wounds ?? 0);
    this.recall(saved);
    if (saved) fill(this.belongings, saved);
    else for (const [store, id, count] of AT_HOME) this.belongings.stores[store].add(id, count);
    this.flights = new Flights((props) => stage.redraw(props.level));
    this.panel = new Panel(this.belongings, {
      onChange: () => this.changed(),
      onDrop: (at) => this.drop(at),
      onUse: (id) => this.onUse(id),
      offers: (id) => this.offers(id),
      onClose: () => this.closed(),
    });
    this.looker = { camera, eyes: new THREE.Vector3(), facing: null };
    addEventListener("pagehide", () => this.save());
    document.addEventListener("visibilitychange", () => document.hidden && this.save());
  }

  /** A level is there: what lies in it and what works in it. */
  join(level: Level): void {
    if (this.props.has(level.name)) return;
    const plan = LEVELS[level.name]!;
    const props = new Props(this.catalog, this.materials, level.name, this.stage.climateOf(level.name).inside);
    props.resize(innerWidth, innerHeight);
    this.props.set(level.name, props);
    level.casters.push(props.caster);
    level.solid.add(props.group);

    for (const door of level.doors) {
      const leaves = door.parts.flatMap((name) => level.parts.get(name) ?? []);
      const ready = () => !door.between || this.stage.whole || (this.hud.say("Un momento…"), false);
      for (const leaf of leaves) this.hits.push(new Door(leaf, leaves, door, ready, () => this.sounded(door.parts[0]!, leaf)));
    }
    this.unlock();
    for (const furniture of plan.stores) this.offer(level, furniture.spot, furniture.words, () => this.open(furniture, level));
    for (const way of plan.ways ?? []) this.offer(level, way.spot, way.words, () => this.onWay(way));
    for (const { spot, words, line } of plan.remarks) this.offer(level, spot, words, () => this.hud.say(line, 2600));
    for (const thing of this.things.of(level)) {
      if (!thing.key) this.right(thing);
      this.put(thing);
    }
    this.settle(props);
    this.stock();
    this.onJoin(level);
  }

  /** Those who come and go by themselves, like the people of Day 0. */
  meet(who: readonly Hit[]): void {
    this.hits.push(...who);
  }

  /** Somebody has got hold of him, or nobody any more. */
  seize(words: string | null): void {
    if (words) this.leave();
    this.plight = words;
  }

  /** Shuts what he had open. */
  leave(): void {
    this.sheet?.close();
  }

  /** What he has is not what it was: it shows, and it is kept. */
  changed(): void {
    this.stock();
    this.dress();
    this.save();
  }

  /** Somebody gives him something. Returns whether it fits; otherwise it lies on the
   *  floor beside him. */
  give(id: ItemId): boolean {
    if (this.belongings.pack.add(id)) return true;
    this.lay(id, this.player.position);
    return false;
  }

  /** Whether a panel is over the lower part of the screen. */
  get covered(): boolean {
    return this.sheet !== undefined;
  }

  /** The panel that covers the lower part of the screen, if any does. */
  private get sheet() {
    return [this.panel, ...this.sheets].find(({ shown }) => shown);
  }

  /** Back to how and where the game was kept last. What lay around has not
   *  changed since: every change of that is kept at once. */
  back(): void {
    const { kept } = this;
    this.wounds.set(kept?.wounds ?? 0);
    this.recall(kept);
    if (kept) fill(this.belongings, kept);
    const from = this.onBack(structuredClone(kept?.story ?? fresh()));
    this.dress();
    this.stock();
    this.arrive(from ?? kept?.at ?? null);
  }

  private recall(saved: Saved | null): void {
    this.wear.clear();
    for (const [id, worn] of saved?.wear ?? []) this.wear.set(id, worn);
    this.rounds.clear();
    for (const [id, count] of saved?.rounds ?? []) this.rounds.set(id, count);
    this.finished.splice(0, Infinity, ...(saved?.finished ?? []));
  }

  /** Whether the panel is before him. */
  get reading(): boolean {
    return this.sheet !== undefined;
  }

  /** What he threw has come down: it lies there, or as near as there is room. */
  toss(id: ItemId, at: THREE.Vector3): void {
    this.belongings.pack.remove(id);
    this.lay(id, at);
    this.save();
  }

  /** Exactly there, for things that somebody else has laid down. */
  leaveAt(id: ItemId, x: number, y: number, z: number, yaw: number): void {
    const level = this.stage.at(x, z);
    this.put(this.things.drop({ id, level, x: round(x), y: round(y), z: round(z), yaw: round(yaw) }));
    this.settle(this.props.get(level)!);
    this.save();
  }

  /** On the floor there, or as near as there is room. */
  private lay(id: ItemId, { x, y, z }: THREE.Vector3): void {
    const { player, stage } = this, ground = stage.ground(x, y, z);
    const spot = freeSpot(ground, x, z, 0.12) ?? [player.position.x, player.position.z];
    const level = stage.at(...spot);
    this.put(this.things.drop({ id, level, x: round(spot[0]), y: round(ground.floor(...spot)), z: round(spot[1]), yaw: round(player.yaw + 0.7) }));
    this.settle(this.props.get(level)!);
  }

  part(who: readonly Hit[]): void {
    this.hits = this.hits.filter((hit) => !who.includes(hit));
  }

  /** Leaves the doors as they were. Those between two levels wait for both. */
  private unlock(): void {
    const { stage, saved } = this;
    for (const level of stage.all) {
      for (const door of level.doors) {
        const { parts, between } = door;
        if (this.unlocked.has(door) || (between && stage.missing(level.name).length)) continue;
        this.unlocked.add(door);
        for (const name of parts) {
          const open = saved?.open.includes(name);
          if (open || saved?.shut.includes(name)) level.parts.get(name)?.jump(open!);
        }
      }
      level.settle();
      stage.redraw(level.name);
    }
  }

  /** Puts the player where he was, or at the start. */
  arrive(at: Position | null = this.saved?.at ?? null): void {
    const level = this.stage.get(at?.level ?? FIRST_LEVEL)!;
    const [x, y, z, yaw] = at ? [at.x, at.y, at.z, at.yaw] : level.marks[LEVELS[level.name]!.start]!;
    const ground = this.stage.ground(x, y, z);
    // On top of something low, or halfway through a jump.
    if (at && y - ground.floor(x, z) > 0.05 && ground.clearance(x, z, "stand", y) >= ground.radius - 0.03) {
      this.player.walk = ground;
      this.player.teleport(x, z, yaw, y);
      return this.father?.face(this.player);
    }
    // Older games may have left him where there is a wall now.
    const spot = freeSpot(ground, x, z, ground.radius - 0.03);
    if (at && (!spot || Math.abs(ground.floor(...spot) - y) > 1)) {
      return this.arrive({ level: level.name, ...this.start(level) });
    }
    this.player.walk = ground;
    this.player.teleport(...(spot ?? [x, z]), yaw);
    this.father?.face(this.player);
  }

  /** Another day: something may stand now where he is. */
  shift(): void {
    const { player, stage } = this;
    const { x, y, z } = player.position;
    player.walk = stage.ground(x, y, z);
    if (player.walk.clearance(x, z, player.body, y) < player.walk.radius - 0.03) this.arrive({ level: stage.at(x, z), x, y, z, yaw: player.yaw });
  }

  resize(width: number, height: number): void {
    for (const props of this.props.values()) props.resize(width, height);
  }

  press(code: string): void {
    if (code === "KeyE") this.target?.act();
    if (code === "Tab") this.open(null);
    if (code === "Space") this.player.jump();
  }

  /** Whatever moves, him included. The camera follows after this. */
  move(dt: number): void {
    const { stage, player } = this;
    const { x, y, z } = player.position;
    player.walk = stage.ground(x, y, z);
    this.swing(dt);
    if (this.mount) this.mount.move(dt);
    else player.update(dt);
  }

  /** What he could act on, as seen by the camera. */
  update(dt: number): void {
    const { stage, player, hud, views, looker, camera } = this;
    this.flights.update(dt, camera, this.taker);
    const free = this.controls.playing && !this.reading && !player.held && !this.mount;
    looker.eyes.copy(player.position).y += player.eye;
    looker.facing = views.name === "third" ? (this.father?.facing ?? player.yaw) : null;
    const { only } = this;
    const target = free ? choose(only ? this.hits.filter((hit) => only.has(hit)) : this.hits, looker, stage.obstacles) : null;
    this.target = target;
    hud.offer(this.plight ?? (this.mount ? this.mount.words : target && target.words));
    hud.aim(free && (views.name === "first" || this.sight));
    for (const props of this.props.values()) props.group.visible = !only;
    for (const props of this.props.values()) props.look(target?.props === props ? target.at! : null, target?.thing?.id);

    if (this.opened) player.watch(this.opened.middle, 1 - Math.exp(-dt * 7));
    this.raise(dt);
    if (this.frame++ % GLANCE === 0) player.shelter = stage.shelter(player.position);
  }

  save(): void {
    if (this.erased || this.still || this.wounds.count > 2) return;
    const { x, y, z } = this.player.position;
    const open: string[] = [], shut: string[] = [], there = new Set<string>();
    for (const [name, part] of this.doors()) {
      there.add(name);
      if (part.left !== null) continue;
      if (part.open) open.push(name);
      else if (part.ajar) shut.push(name);
    }
    // Where nobody has been in this visit, everything is as it was.
    open.push(...(this.saved?.open.filter((name) => !there.has(name)) ?? []));
    shut.push(...(this.saved?.shut.filter((name) => !there.has(name)) ?? []));
    this.kept = { at: { level: this.stage.at(x, z), x, y, z, yaw: this.player.yaw }, open, shut, ...this.things.state, ...pour(this.belongings), wounds: this.wounds.count, wear: [...this.wear], rounds: [...this.rounds], finished: this.finished.map((one) => ({ ...one })), vehicles: this.fleet(), story: this.story() };
    storage.save(this.kept);
  }

  /** Forgets everything and starts from the cover. */
  restart(): void {
    this.erased = true;
    storage.clear();
    location.reload();
  }

  private get walk() {
    return this.player.walk;
  }

  /** The start of a level, as a place where somebody was. */
  private start(level: Level): Omit<Position, "level"> {
    const [x, y, z, yaw] = level.marks[LEVELS[level.name]!.start]!;
    return { x, y, z, yaw };
  }

  /** Every door that is there, by name. */
  private *doors(): Generator<[string, Part]> {
    for (const level of this.stage.all) for (const { parts } of level.doors) for (const name of parts) if (level.parts.has(name)) yield [name, level.parts.get(name)!];
  }

  private offer(level: Level, spot: Spot, words: string, act: () => void): void {
    if (!level.marks[spot.mark]) return;
    const at = middle(level.marks[spot.mark]!, spot);
    this.hits.push({ x: at.x, y: at.y, z: at.z, radius: spot.radius, words, act });
  }

  /** What was dropped lies on the floor, also where the level has changed since. */
  private right(thing: Thing): void {
    const ground = this.stage.ground(thing.x, thing.y, thing.z);
    if (ground.clearance(thing.x, thing.z, "crouch") >= BARE) return;
    const spot = freeSpot(ground, thing.x, thing.z, 0.2);
    if (spot) [thing.x, thing.z, thing.y] = [...spot, ground.floor(...spot)];
  }

  private put(thing: Thing): void {
    const { id, x, y, z, yaw } = thing;
    const { size, radius } = this.shapes[id];
    const props = this.props.get(thing.level);
    if (!props) return;
    const at = props.add(id, place(x, y, z, yaw), this.stage.climateOf(thing.level).at(x, y, z, color));
    const hit: Hit = { x, y: y + size.y / 2, z, radius: Math.min(0.3, radius), words: `${kind(id).part ? `Ponerte ${kind(id).the}` : "Recoger"} ${within(kind(id).name)}`, thing, props, at, act: () => this.pick(hit) };
    this.hits.push(hit);
  }

  private settle(props: Props): void {
    props.settle(this.hits.flatMap((hit) => (hit.props === props ? hit.thing! : [])));
    this.stage.redraw(props.level);
  }

  private pick(hit: Hit): void {
    const { pack } = this.belongings;
    const thing = hit.thing!;
    const { slots, part } = kind(thing.id);
    if (slots) {
      if (pack.size >= slots) return this.hud.say(pack.size > slots ? "Ya llevas uno más grande" : "Ya llevas uno igual");
      pack.grow(slots);
      this.hud.say(`${pack.bag.name}: ahora tienes ${slots} espacios`, 2600);
    } else if (part) {
      const off = this.belongings.change(thing.id);
      if (off === false) return this.hud.say(TIGHT);
      this.hud.say(changed(thing.id, off), 3200);
    } else if (!pack.add(thing.id)) return this.hud.say(refusal(thing.id, pack.bag), 2600);
    this.things.take(thing);
    this.hits.splice(this.hits.indexOf(hit), 1);
    const props = hit.props!;
    props.look(null);
    // A bag and clothes go on him, and the flashlight into his other hand.
    const keep = !slots && !part && thing.id !== "linterna";
    this.flights.start(props, hit.at!, point.set(thing.x, thing.y, thing.z), thing.yaw, this.taker, keep, () => {
      if (slots || part) this.dress();
      this.onStowed(thing.id);
    });
    this.settle(props);
    this.save();
    this.onPick(thing.id);
  }

  /** Who is seen taking things. */
  get taker(): Taker | null {
    return this.views.name === "third" ? this.father : this.hands;
  }

  /** Whether he carries something. */
  has(id: ItemId): boolean {
    return this.belongings.pack.count(id) > 0;
  }

  /** Shows on the father the bag and the clothes that he wears. */
  dress(): void {
    const { pack, clothes } = this.belongings, { id } = pack.bag;
    this.hands?.carry(id);
    if (!this.father) return;
    this.wardrobe ??= new Wardrobe(this.father);
    this.wardrobe.dress(clothes.worn.values(), `carga_${id}`);
  }

  /** Puts one of these down before him. Returns what lies there, or null without room. */
  leaveAhead(id: ItemId): Thing | null {
    const at = this.belongings.pack.piles.findIndex((pile) => pile.id === id);
    return at >= 0 && this.drop(at) ? [...this.things.lying].at(-1)! : null;
  }

  /** One thing out of the backpack onto free ground in front of him. */
  private drop(at: number): boolean {
    const { player, walk, stage } = this;
    const pile = this.belongings.pack.piles[at];
    if (!pile) return false;
    const { id } = pile;
    const { size } = this.shapes[id];
    const room = Math.min(0.24, Math.max(size.x, size.z) / 2 + 0.03);
    this.looker.eyes.copy(player.position).y += player.eye;
    for (const [ahead, aside] of DROPS) {
      const way = player.yaw + aside;
      const x = player.position.x - Math.sin(way) * ahead, z = player.position.z - Math.cos(way) * ahead;
      if (walk.clearance(x, z, "crouch") < room) continue;
      if (this.hits.some(({ thing }) => thing && Math.hypot(thing.x - x, thing.z - z) < room + this.shapes[thing.id].size.x / 2)) continue;
      const y = walk.floor(x, z);
      if (Math.abs(y - player.position.y) > 0.8 || !stage.obstacles.sees(this.looker.eyes, x, y + size.y / 2, z)) continue;
      this.belongings.pack.take(at);
      const level = stage.at(x, z);
      this.put(this.things.drop({ id, level, x: round(x), y: round(y), z: round(z), yaw: round(player.yaw + Math.PI) }));
      this.settle(this.props.get(level)!);
      return true;
    }
    return false;
  }

  private open(furniture: Furniture | null, level = this.stage.level): void {
    let store: Store | null = null;
    if (furniture) {
      store = this.belongings.stores[furniture.store];
      this.opened = { plan: furniture, level, middle: middle(level.marks[furniture.spot.mark]!, furniture.spot) };
      this.turn(true);
    }
    this.controls.suspend(this.panel.key, true);
    this.hud.raise(true);
    this.panel.open(store);
  }

  /** Opens what keeps things without being furniture of the level. */
  keep(id: StoreId): void {
    this.controls.suspend(this.panel.key, true);
    this.hud.raise(true);
    this.panel.open(this.belongings.stores[id]);
  }

  /** Doors that the story keeps shut: what E found there, to give it back. */
  private readonly locked = new Map<string, Hit[]>();

  /** Keeps a door shut, or gives it back. */
  lock(name: string, locked: boolean): void {
    if (!locked) {
      this.meet(this.locked.get(name) ?? []);
      return void this.locked.delete(name);
    }
    const leaves = this.hits.filter((hit): hit is Door => hit instanceof Door && hit.named(name));
    if (!leaves.length) return;
    this.locked.set(name, leaves);
    this.part(leaves);
    this.leaf(name, false);
  }

  /** Somebody else opens a door, or shuts it. */
  leaf(name: string, open: boolean): void {
    for (const [one, part] of this.doors()) {
      if (one !== name || part.open === open) continue;
      Object.assign(part, { open, yielding: false });
      this.sounded(name, part);
    }
  }

  private closed(): void {
    this.turn(false);
    this.opened = null;
    this.hud.raise(false);
    this.controls.resume();
  }

  /** Doors or lid of the furniture in use. */
  private turn(open: boolean): void {
    if (!this.opened) return;
    const { plan, level } = this.opened;
    for (const name of plan.parts) {
      const part = level.parts.get(name);
      if (part) part.open = open;
    }
    this.sounded(plan.parts[0]!, level.parts.get(plan.parts[0]!)!);
  }

  private sounded(name: string, part: Part): void {
    this.player.noises.door(name, part.open, part.center);
  }

  /** Doors and lids on their way. */
  private swing(dt: number): void {
    const { stage, player } = this;
    for (const level of stage.all) {
      let moved = false, still = true;
      for (const [name, part] of level.parts) {
        // A door pushes whoever is in its way. When that did not get him out of
        // it since the last frame, there is nowhere to go, and it gives in.
        if (part.hung && !part.resting && !part.yielding && player.room < player.walk.radius - (part.folds ? JAMMED.folding : JAMMED.door)) this.giveWay(level, name, part);
        if (!part.update(dt)) continue;
        moved = true;
        // Nor does it stay open where he is shut in behind it. In a room with its
        // door shut he has that door.
        if (part.hung && part.resting) {
          if (part.yielding) part.yielding = false;
          else if (part.open && this.shutIn(part)) this.giveWay(level, name, part);
        }
        still &&= part.resting;
      }
      if (!moved) continue;
      // The street is large: its shadows wait until the door has come to rest.
      if (still || !level.houses) stage.redraw(level.name);
      if (still) level.settle();
    }
  }

  /** Whether a door that has just opened leaves him no way out. */
  private shutIn({ center }: Part): boolean {
    const { position, walk, body } = this.player;
    if (Math.hypot(center.x - position.x, center.z - position.z) > BESIDE || Math.abs(center.y - position.y) > 2) return false;
    const up = position.y - walk.floor(position.x, position.z) > 0.05;
    return !wayOut(walk, position.x, position.z, body, up ? position.y : undefined);
  }

  /** Sends a door back to where it came from, with all its leaves. */
  private giveWay(level: Level, name: string, part: Part): void {
    const leaves = level.doors.find(({ parts }) => parts.includes(name))?.parts ?? [name];
    const open = !part.open;
    for (const leaf of leaves) Object.assign(level.parts.get(leaf)!, { open, yielding: true });
    this.sounded(leaves[0]!, part);
    this.hud.say("Estás en el paso de la puerta");
  }

  /** Shows on the shelves some of what the store holds, one of each kind first. */
  private stock(): void {
    for (const [name, props] of this.props) {
      const level = this.stage.get(name)!;
      for (const { store, spot, shelves } of LEVELS[name]!.stores) if (shelves) this.fill(props, level.marks[spot.mark]!, shelves, this.belongings.stores[store].piles);
    }
  }

  private fill(props: Props, [x, y, z, yaw]: Mark, shelves: NonNullable<Furniture["shelves"]>, left: readonly Pile[]): void {
    for (const at of this.shown) props.remove(at);
    this.shown = [];
    const light = this.stage.climateOf(props.level).at(x, y, z, color);
    const row: Pile[] = [];
    const wide = (id: ItemId) => this.shapes[id].size.x + 0.035;
    let room = shelves.width * shelves.heights.length * 0.86;
    for (let round = 0, more = true; more; round++) {
      more = false;
      left.forEach(({ id, count }, i) => {
        if (count <= round || room < wide(id)) return;
        room -= wide(id);
        more = true;
        (row[i] ??= { id, count: 0 }).count++;
      });
    }
    let board = 0, used = 0;
    for (const { id, count } of row.filter(Boolean)) {
      for (let i = 0; i < count; i++) {
        if (used + wide(id) > shelves.width) [board, used] = [board + 1, 0];
        if (board >= shelves.heights.length) break;
        const aside = used + wide(id) / 2 - shelves.width / 2;
        used += wide(id);
        const sin = Math.sin(yaw), cos = Math.cos(yaw);
        const back = shelves.ahead + 0.02 * Math.sin(aside * 90); // nobody lines them up
        this.shown.push(props.add(id, place(x - sin * back + cos * aside, y + shelves.heights[board]!, z - cos * back - sin * aside, yaw + Math.sin(aside * 57) * 0.12), light));
      }
    }
    this.stage.redraw(props.level);
  }
  /** Moves the picture up while the panel covers the lower part of it. */
  private raise(dt: number): void {
    const goal = (this.sheet?.height ?? 0) / 2;
    if (this.lift === goal) return;
    this.lift = Math.abs(goal - this.lift) < 0.5 ? goal : THREE.MathUtils.damp(this.lift, goal, 11, dt);
    if (this.lift) this.camera.setViewOffset(innerWidth, innerHeight, 0, this.lift, innerWidth, innerHeight);
    else this.camera.clearViewOffset();
  }
}

/** One leaf of a door, wherever it stands. All of them go together. */
class Door implements Hit {
  readonly radius = 0.5;

  constructor(
    private readonly part: Part,
    private readonly leaves: Part[],
    private readonly plan: LevelPlan["doors"][number],
    private readonly ready: () => boolean,
    private readonly onMove: () => void,
  ) {}

  get x(): number {
    return this.part.center.x;
  }
  get y(): number {
    return this.part.center.y;
  }
  get z(): number {
    return this.part.center.z;
  }
  get tall(): number {
    return Math.max(0, this.part.tall - this.radius);
  }
  get words(): string {
    return this.part.open ? this.plan.close : this.plan.open;
  }

  holds(x: number, y: number, z: number): boolean {
    return this.part.holds(x, y, z);
  }

  named(name: string): boolean {
    return this.plan.parts.includes(name);
  }

  act(): void {
    if (!this.ready()) return;
    const open = !this.part.open;
    for (const leaf of this.leaves) Object.assign(leaf, { open, yielding: false });
    this.onMove();
  }
}

/** What he has put on, what it is good for, and where the rest has gone. */
function changed(id: ItemId, off: ItemId | null): string {
  const { name, the, note } = kind(id);
  const words = `Te pusiste ${the} ${within(name)}${note ? `: ${note}` : ""}`;
  if (!off) return words;
  const left = kind(off), many = left.the!.endsWith("s");
  return `${words}. ${left.the!.replace("l", "L")} ${within(left.name)} ${many ? "quedan" : "queda"} en el baúl`;
}

const round = (value: number) => Math.round(value * 1000) / 1000;

function middle([x, y, z, yaw]: Mark, { ahead, up }: Spot): THREE.Vector3 {
  return new THREE.Vector3(x - Math.sin(yaw) * ahead, y + up, z - Math.cos(yaw) * ahead);
}
