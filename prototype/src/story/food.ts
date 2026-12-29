import type { Belongings, Pile } from "../inventory";
import type { ItemId, StoreId } from "../items";

/** What can be eaten as it is, one ration each. What spoils first is eaten first,
 *  and tins are kept. Rice, raw potatoes, eggs, flour, oil or coffee need a fire,
 *  and nobody cooks yet. */
export const COLD: readonly ItemId[] = ["arepas", "tamal_cerrado", "platano", "queso", "chicharron", "ponque", "panela", "chocolate", "malta", "frijoles", "atun"];

/** What there is to eat, where they live and in his backpack together. */
export class Larder {
  constructor(
    private readonly belongings: Belongings,
    private readonly stores: () => readonly StoreId[],
  ) {}

  count(id: ItemId): number {
    return this.stores().reduce((sum, store) => sum + this.belongings.stores[store].count(id), this.belongings.pack.count(id));
  }

  get rations(): Pile[] {
    return COLD.map((id) => ({ id, count: this.count(id) })).filter(({ count }) => count > 0);
  }

  get total(): number {
    return COLD.reduce((sum, id) => sum + this.count(id), 0);
  }

  /** One of them, out of what stays at home while there is any in it. */
  take(id: ItemId): boolean {
    return this.stores().some((store) => this.belongings.stores[store].take(id) > 0) || this.belongings.pack.remove(id) > 0;
  }
}
