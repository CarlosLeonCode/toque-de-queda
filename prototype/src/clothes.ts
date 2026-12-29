import { type BodyPart, type ItemId, kind } from "./items";

/** What he has on when the game starts. Some of it always covers that part of him. */
export const OWN = ["chaqueta", "tenis"] as const satisfies ItemId[];

/** What he wears, one garment for each part of the body, and what waits for him
 *  in the trunk. Nothing here knows how it looks on him. */
export class Clothes {
  readonly worn = new Map<BodyPart, ItemId>();
  readonly trunk = new Set<ItemId>();

  constructor() {
    for (const id of OWN) this.worn.set(kind(id).part!, id);
  }

  /** Whether he has found anything to change into. */
  get any(): boolean {
    return this.trunk.size > 0 || this.worn.size > OWN.length;
  }

  /** Slots that he carries besides those of the bag. */
  get room(): number {
    let sum = 0;
    for (const id of this.worn.values()) sum += kind(id).room ?? 0;
    return sum;
  }

  /** How much of his steps is heard, from 0 to 1. */
  get tread(): number {
    const shoes = this.worn.get("pies");
    return (shoes && kind(shoes).tread) ?? 1;
  }

  /** Whether he has it on and it is all he has for that part. */
  keeps(id: ItemId): boolean {
    return (OWN as readonly ItemId[]).includes(id) && this.worn.get(kind(id).part!) === id;
  }

  /** What he would have on that part after changing, or null for nothing. */
  instead(id: ItemId): ItemId | null {
    if (this.worn.get(kind(id).part!) !== id) return id;
    return OWN.find((own) => own !== id && kind(own).part === kind(id).part) ?? null;
  }

  /** Puts something on, or takes it off if he has it on. What comes off goes to
   *  the trunk. Returns that, or null when nothing did. */
  change(id: ItemId): ItemId | null {
    if (this.keeps(id)) return null;
    const part = kind(id).part!, off = this.worn.get(part) ?? null, on = this.instead(id);
    if (on) this.worn.set(part, on);
    else this.worn.delete(part);
    if (on) this.trunk.delete(on);
    if (off) this.trunk.add(off);
    return off;
  }
}
