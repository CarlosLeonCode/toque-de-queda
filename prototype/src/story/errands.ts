import type { Level } from "../level";
import type { Mark } from "../levels";
import { TEXT } from "./script";
import type { Errand, Place } from "./types";

/** Every table of errands that the people and the zones bring. Each of those files
 *  exports a list, whatever its name; without the file there is nothing to run. */
const TABLES = import.meta.glob<Record<string, unknown>>(["../folk/errands.ts", "../life/errands.ts"], { eager: true });
const ALL: readonly Errand[] = Object.values(TABLES).flatMap((module) => Object.values(module).filter(Array.isArray).flat() as Errand[]);

/** What E finds: the same shape as everything else that it acts on. */
export interface Spot {
  x: number;
  y: number;
  z: number;
  radius: number;
  readonly words: string;
  act(): void;
}

/** Where a place is in the world. */
export function locate(place: Place, marks: Record<string, Mark>): { x: number; y: number; z: number; radius: number } | null {
  if (!("mark" in place)) return place;
  const mark = marks[place.mark];
  if (!mark) return null;
  const [x, y, z, yaw] = mark, { ahead, up, radius } = place;
  return { x: x - Math.sin(yaw) * ahead, y: y + up, z: z - Math.cos(yaw) * ahead, radius };
}

interface Hooks {
  day(): number;
  done(id: string): boolean;
  /** How many of something he carries. */
  has: (id: NonNullable<Errand["needs"]>[number][0]) => number;
  take: (id: NonNullable<Errand["needs"]>[number][0]) => void;
  /** Whether it went into the backpack. */
  give: (id: NonNullable<Errand["needs"]>[number][0]) => boolean;
  finish(errand: Errand): void;
  say(words: string): void;
  meet(spots: Spot[]): void;
  part(spots: Spot[]): void;
}

/** Runs what people and places ask for: it is offered on its days, takes what it
 *  needs, gives what it promises, and is done once. */
export class Errands {
  /** By level: the errands there and what E finds for each. */
  private readonly spots = new Map<Errand, { spot: Spot; offered: boolean }>();

  constructor(
    private readonly hooks: Hooks,
    private readonly table: readonly Errand[] = ALL,
  ) {
    const ids = table.map(({ id }) => id);
    for (const id of new Set(ids.filter((one, i) => ids.indexOf(one) !== i))) console.warn(`Two errands are called ${id}`);
  }

  /** A level is there. */
  join(level: Level): void {
    for (const errand of this.table) {
      if (errand.level !== level.name || this.spots.has(errand)) continue;
      const at = locate(errand.at, level.marks);
      if (!at) {
        console.warn(`${errand.id}: there is no such mark in ${level.name}`);
        continue;
      }
      const { hooks } = this;
      this.spots.set(errand, { spot: { ...at, get words() { return hooks.done(errand.id) ? errand.wordsAfter! : errand.words; }, act: () => (hooks.done(errand.id) ? hooks.say(errand.after ?? errand.done) : this.run(errand)) }, offered: false });
    }
    this.refresh();
  }

  /** Another day, or something has been done. */
  refresh(): void {
    const { hooks } = this, day = hooks.day();
    for (const [errand, entry] of this.spots) {
      const [from, to] = errand.days ?? [0, Infinity];
      const offered = day >= from && day <= to && (!hooks.done(errand.id) || errand.wordsAfter !== undefined);
      if (offered === entry.offered) continue;
      entry.offered = offered;
      if (offered) hooks.meet([entry.spot]);
      else hooks.part([entry.spot]);
    }
  }

  private run(errand: Errand): void {
    const { hooks } = this, { needs = [], gives = [], ask, done } = errand;
    if (needs.some(([id, count]) => hooks.has(id) < count)) return hooks.say(ask);
    for (const [id, count] of needs) for (let i = 0; i < count; i++) hooks.take(id);
    let fits = true;
    for (const [id, count] of gives) for (let i = 0; i < count; i++) fits = hooks.give(id) && fits;
    hooks.finish(errand);
    hooks.say(fits ? done : `${done} ${TEXT.errands.floor}`);
  }
}
