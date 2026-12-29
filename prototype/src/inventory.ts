import { Clothes } from "./clothes";
import { type Bag, bagOf, BAGS, isKept, ITEM_IDS, type ItemId, kind, type StoreId, STORE_IDS, STORES } from "./items";

/** The rules of carrying and storing. Nothing here knows about the screen or
 *  the street, and every move returns how many things really changed place. */

export interface Pile {
  id: ItemId;
  count: number;
}

/** Piles in the order they came. What counts is how many slots they take
 *  together: nothing has to fit in a particular place. */
export class Backpack {
  piles: Pile[] = [];
  /** Slots that his clothes add. */
  extra = 0;

  /** @param size of the bag, in slots */
  constructor(public size = BAGS[0]!.slots) {}

  /** All there are. */
  get slots(): number {
    return this.size + this.extra;
  }

  get bag(): Bag {
    return bagOf(this.size);
  }

  get used(): number {
    return this.piles.reduce((sum, { id }) => sum + kind(id).size, 0);
  }

  grow(size: number): void {
    this.size = Math.max(this.size, size);
  }

  /** How many more of a kind fit. */
  room(id: ItemId): number {
    if (!isKept(id)) return 0;
    const { size, stack } = kind(id);
    const fresh = Math.floor((this.slots - this.used) / size) * stack;
    return this.piles.reduce((sum, pile) => sum + (pile.id === id ? stack - pile.count : 0), fresh);
  }

  /** First on top of equal things, then as a new pile. */
  add(id: ItemId, count = 1): number {
    const { stack } = kind(id);
    const put = Math.min(count, this.room(id));
    let left = put;
    for (const pile of this.piles) {
      if (pile.id !== id) continue;
      const more = Math.min(left, stack - pile.count);
      pile.count += more;
      left -= more;
    }
    for (; left > 0; left -= stack) this.piles.push({ id, count: Math.min(left, stack) });
    return put;
  }

  take(at: number, count = 1): number {
    const pile = this.piles[at];
    if (!pile) return 0;
    const taken = Math.min(count, pile.count);
    pile.count -= taken;
    if (!pile.count) this.piles.splice(at, 1);
    return taken;
  }

  /** One of a kind, out of the pile with the fewest. */
  remove(id: ItemId): number {
    const pile = this.piles.filter((one) => one.id === id).sort((a, b) => a.count - b.count)[0];
    return pile ? this.take(this.piles.indexOf(pile)) : 0;
  }

  count(id: ItemId): number {
    return this.piles.reduce((sum, pile) => sum + (pile.id === id ? pile.count : 0), 0);
  }
}

/** A pantry or a trunk: only what belongs there, and as much as there is. */
export class Store {
  readonly held = new Map<ItemId, number>();

  constructor(readonly id: StoreId) {}

  takes(id: ItemId): boolean {
    return isKept(id) && STORES[this.id].takes(id);
  }

  add(id: ItemId, count = 1): number {
    if (!this.takes(id) || count < 1) return 0;
    this.held.set(id, this.count(id) + count);
    return count;
  }

  take(id: ItemId, count = 1): number {
    const have = this.count(id);
    const taken = Math.min(have, count);
    if (taken === have) this.held.delete(id);
    else this.held.set(id, have - taken);
    return taken;
  }

  count(id: ItemId): number {
    return this.held.get(id) ?? 0;
  }

  /** One pile per kind, always in the order of the item table. */
  get piles(): Pile[] {
    return ITEM_IDS.filter((id) => this.held.has(id)).map((id) => ({ id, count: this.count(id) }));
  }
}

export class Belongings {
  readonly pack = new Backpack();
  readonly clothes = new Clothes();
  readonly stores = Object.fromEntries(STORE_IDS.map((id) => [id, new Store(id)])) as Record<StoreId, Store>;

  /** Puts a garment on, or takes it off. Returns what goes to the trunk, or false
   *  when what he carries would no longer fit. */
  change(id: ItemId): ItemId | null | false {
    const { clothes, pack } = this;
    const { part } = kind(id), now = clothes.worn.get(part!), next = clothes.instead(id);
    const extra = clothes.room - ((now && kind(now).room) ?? 0) + ((next && kind(next).room) ?? 0);
    if (pack.used > pack.size + extra) return false;
    const off = clothes.change(id);
    pack.extra = clothes.room;
    return off;
  }

  /** Out of the backpack and into a store: one, or the whole pile. */
  put(at: number, store: Store, all = false): number {
    const pile = this.pack.piles[at];
    if (!pile || !store.takes(pile.id)) return 0;
    const { id } = pile;
    return store.add(id, this.pack.take(at, all ? pile.count : 1));
  }

  /** Out of a store: one, or as many as make a pile, if they fit. */
  fetch(id: ItemId, store: Store, all = false): number {
    const wanted = Math.min(all ? kind(id).stack : 1, store.count(id), this.pack.room(id));
    return this.pack.add(id, store.take(id, wanted));
  }

  /** Everything in the backpack that belongs in a store. */
  putAll(store: Store): number {
    let sum = 0;
    // From the end, because a pile that leaves moves the ones behind it.
    for (let at = this.pack.piles.length - 1; at >= 0; at--) sum += this.put(at, store, true);
    return sum;
  }
}
