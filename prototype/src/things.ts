import type { ItemId } from "./items";
import type { Level } from "./level";
import { LOOT } from "./loot";
import type { Dropped, Saved } from "./save";

/** A thing lying somewhere, waiting to be picked up. */
export interface Thing {
  /** Of the loot table; null when the player left it there. */
  key: string | null;
  id: ItemId;
  level: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
  /** The house it lies in: x, z and yaw count from that one until its level is there. */
  house?: string;
}

/** What lies in every level. What is taken from its place never comes back. */
export class Things {
  readonly lying = new Set<Thing>();
  private readonly taken: Set<string>;

  constructor(saved?: Pick<Saved, "taken" | "dropped">) {
    this.taken = new Set(saved?.taken);
    for (const thing of LOOT) if (!this.taken.has(thing.key!)) this.lying.add(thing);
    for (const thing of saved?.dropped ?? []) this.lying.add({ ...thing, key: null });
  }

  /** What lies in a level that is there now. What belongs to a house is found where that stands. */
  of(level: Level): Thing[] {
    const here = [...this.lying].filter((thing) => thing.level === level.name);
    return here.flatMap((thing) => {
      if (!thing.house) return [thing];
      const { house, ...rest } = thing;
      const address = level.houses?.all.find(({ address }) => address.key === house)?.address;
      if (!address) return console.warn(`${thing.key}: there is no house ${house}`), [];
      const turn = (address.turns * Math.PI) / 2, cos = Math.cos(turn), sin = Math.sin(turn);
      const found = { ...rest, x: address.x + thing.x * cos + thing.z * sin, z: address.z + thing.z * cos - thing.x * sin, yaw: thing.yaw + turn };
      this.lying.delete(thing);
      this.lying.add(found);
      return [found];
    });
  }

  take(thing: Thing): void {
    if (this.lying.delete(thing) && thing.key) this.taken.add(thing.key);
  }

  drop(thing: Omit<Thing, "key">): Thing {
    const left = { ...thing, key: null };
    this.lying.add(left);
    return left;
  }

  get state(): Pick<Saved, "taken" | "dropped"> {
    const dropped: Dropped[] = [];
    for (const { key, ...rest } of this.lying) if (!key) dropped.push(rest);
    return { taken: [...this.taken], dropped };
  }
}
