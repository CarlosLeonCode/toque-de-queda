import { Belongings, type Pile } from "./inventory";
import { type Clothes, OWN } from "./clothes";
import { BAGS, homeOf, isItem, isKept, type ItemId, kind, type StoreId, STORE_IDS } from "./items";
import { FIRST_LEVEL, isLevel, LAYOUT } from "./levels";
import { recall, type StoryState } from "./story/state";
import { isKept as isVehicle, type Kept as Vehicle } from "./vehicles";

/** What a game is made of, apart from the level tables. Anything in the browser
 *  that does not read as exactly this is ignored, and the game starts clean. */

/** Whoever tests, with `?dev` in the address, has a game of his own. */
export const TESTING = import.meta.env.DEV && new URLSearchParams(globalThis.location?.search).has("dev");
const KEY = TESTING ? "zompol-prueba" : "zompol";
/** Where all the infected were when a game did not say where. */
const ONCE = "street";
/** 3: the days of the story. Older games start again. */
const VERSION = 3;

export interface Position {
  level: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
}

export interface Dropped extends Position {
  id: ItemId;
}

/** One that lies somewhere. */
export interface Finished {
  /** The level, and its name there. */
  level: string;
  who: string;
  x: number;
  z: number;
  heading: number;
  /** Seconds until it gets up; without them it never will. */
  left?: number;
}

export interface Saved {
  /** Where he was, or null to begin at the start. */
  at: Position | null;
  /** Names of the doors that stand open, and of those that were left ajar and are
   *  shut now. */
  open: string[];
  shut: string[];
  /** Keys of the placed things that are no longer in their place. */
  taken: string[];
  dropped: Dropped[];
  pack: { size: number; piles: Pile[] };
  stores: Record<StoreId, [ItemId, number][]>;
  /** Null in a game from before there were any to find. */
  clothes: { worn: ItemId[]; trunk: ItemId[] } | null;
  /** Blows that his weapons have taken, in states and parts of one. */
  wear: [ItemId, number][];
  /** Rounds in his guns, and loose ones by the kind of their box. */
  rounds: [ItemId, number][];
  /** The infected that he has finished or knocked down, and where they lie. */
  finished: Finished[];
  /** The vehicles that he has used: where they are and what is in their tanks. */
  vehicles: Vehicle[];
  /** Scratches that he has: none in a game from before anybody could hurt him. */
  wounds: number;
  /** The day, who has eaten and what has happened. */
  story: StoryState;
}

type Loose = Record<string, unknown>;
const isObject = (value: unknown): value is Loose => typeof value === "object" && value !== null && !Array.isArray(value);
const isCount = (value: unknown): value is number => Number.isInteger(value) && (value as number) > 0;
const PACK_SIZES = BAGS.map(({ slots }) => slots);

function isPosition(value: unknown): value is Position {
  return isObject(value) && isLevel(value.level) && [value.x, value.y, value.z, value.yaw].every(Number.isFinite);
}

/** Garments only, none twice, one for each part of the body, and his own among them. */
function isClothes(value: unknown): value is NonNullable<Saved["clothes"]> {
  if (!isObject(value) || !Array.isArray(value.worn) || !Array.isArray(value.trunk)) return false;
  const all = [...value.worn, ...value.trunk] as unknown[];
  if (!all.every((id) => isItem(id) && kind(id).part) || new Set(all).size < all.length) return false;
  const parts = new Set((value.worn as ItemId[]).map((id) => kind(id).part));
  return parts.size === value.worn.length && OWN.every((id) => all.includes(id) && parts.has(kind(id).part));
}

/** The building is not laid out as it was: whoever was in it wakes up in bed again,
 *  every door is shut, and what he had left on its floors has been put away. */
function rearranged(game: Saved): Saved {
  const stores = Object.fromEntries(STORE_IDS.map((id) => [id, new Map(game.stores[id])])) as Record<StoreId, Map<ItemId, number>>;
  const dropped = game.dropped.filter(({ id, level }) => {
    if (level !== FIRST_LEVEL) return true;
    const store = stores[homeOf(id)];
    store.set(id, (store.get(id) ?? 0) + 1);
    return false;
  });
  return { ...game, at: game.at?.level === FIRST_LEVEL ? null : game.at, open: [], shut: [], dropped, stores: Object.fromEntries(STORE_IDS.map((id) => [id, [...stores[id]]])) as Saved["stores"] };
}

/** The game in a text, or null when it is not one. */
export function read(text: string | null): Saved | null {
  if (!text) return null;
  let data: unknown;
  try {
    data = JSON.parse(text);
  } catch {
    return null;
  }
  if (!isObject(data) || data.version !== VERSION) return null;
  // Games from before the first change do not say how the building was.
  const { at, open, shut = [], taken, dropped, pack, stores, clothes = null, wounds = 0, wear = [], rounds = [], finished = [], vehicles = [], layout = 1 } = data;
  const story = recall(data.story);
  const isNames = (value: unknown): value is string[] => Array.isArray(value) && value.every((name) => typeof name === "string");
  if (!story) return null;
  if (wounds !== 0 && wounds !== 1 && wounds !== 2) return null;
  if (!Array.isArray(wear) || !wear.every((one) => Array.isArray(one) && isItem(one[0]) && Number.isFinite(one[1]) && one[1] >= 0)) return null;
  if (!Array.isArray(rounds) || !rounds.every((one) => Array.isArray(one) && isItem(one[0]) && (one[1] === 0 || isCount(one[1])))) return null;
  if (!Array.isArray(finished) || !finished.every((one) => isObject(one) && typeof one.who === "string" && [one.x, one.z, one.heading, one.left ?? 0].every(Number.isFinite) && isLevel(one.level ?? ONCE))) return null;
  if (!isNames(taken) || !isNames(open) || !isNames(shut)) return null;
  if (!Array.isArray(dropped) || !dropped.every((one) => isPosition(one) && isItem((one as Loose & Position).id))) return null;
  if (!isObject(pack) || !PACK_SIZES.includes(pack.size as number) || !Array.isArray(pack.piles)) return null;
  if (!pack.piles.every((pile) => isObject(pile) && isItem(pile.id) && isKept(pile.id) && isCount(pile.count) && pile.count <= kind(pile.id).stack)) return null;
  if (clothes !== null && !isClothes(clothes)) return null;
  const extra = (clothes?.worn ?? []).reduce((sum, id) => sum + (kind(id).room ?? 0), 0);
  if ((pack.piles as Pile[]).reduce((sum, { id }) => sum + kind(id).size, 0) > (pack.size as number) + extra) return null;
  if (!isObject(stores)) return null;
  // One that was not there yet is empty.
  for (const id of STORE_IDS) {
    const held = (stores[id] ??= []);
    if (!Array.isArray(held) || !held.every((pile) => Array.isArray(pile) && isItem(pile[0]) && isCount(pile[1]))) return null;
  }
  const game = { at: isPosition(at) ? at : null, open, shut, taken, dropped, pack, stores, clothes, wounds, wear, rounds, finished: finished.map((one) => ({ level: ONCE, ...one })), vehicles: Array.isArray(vehicles) ? vehicles.filter(isVehicle) : [], story } as Saved;
  return layout === LAYOUT ? game : rearranged(game);
}

export const write = (game: Saved): string => JSON.stringify({ version: VERSION, layout: LAYOUT, ...game });

/** Private windows and full disks refuse storage: then a game lasts one visit. */
export const storage = {
  load(): Saved | null {
    try {
      return read(localStorage.getItem(KEY));
    } catch {
      return null;
    }
  },
  save(game: Saved): void {
    try {
      localStorage.setItem(KEY, write(game));
    } catch {
      // Nothing to do about it, and nothing he would want to read about.
    }
  },
  clear(): void {
    try {
      localStorage.removeItem(KEY);
    } catch {
      // As above.
    }
  },
};

type Kept = Pick<Saved, "pack" | "stores" | "clothes">;

export function fill(belongings: Belongings, saved: Kept): void {
  belongings.pack.size = saved.pack.size;
  belongings.pack.piles = saved.pack.piles.map((pile) => ({ ...pile }));
  for (const id of STORE_IDS) {
    const store = belongings.stores[id];
    store.held.clear();
    for (const [item, count] of saved.stores[id]) store.add(item, count);
  }
  if (saved.clothes) dress(belongings, belongings.clothes, saved.clothes);
}

function dress(belongings: Belongings, clothes: Clothes, { worn, trunk }: NonNullable<Saved["clothes"]>): void {
  clothes.worn.clear();
  clothes.trunk.clear();
  for (const id of worn) clothes.worn.set(kind(id).part!, id);
  for (const id of trunk) clothes.trunk.add(id);
  belongings.pack.extra = clothes.room;
}

export function pour(belongings: Belongings): Kept {
  const { clothes } = belongings;
  const { size, piles } = belongings.pack;
  return {
    pack: { size, piles: piles.map((pile) => ({ ...pile })) },
    stores: Object.fromEntries(STORE_IDS.map((id) => [id, [...belongings.stores[id].held]])) as Saved["stores"],
    clothes: { worn: [...clothes.worn.values()], trunk: [...clothes.trunk] },
  };
}
