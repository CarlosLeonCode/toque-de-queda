import type { ItemId } from "../items";

/** What the story, the people (`src/folk`) and the life of the zones (`src/life`)
 *  agree on. Whoever changes it tells the other two. */

/** Where E does something: near a mark of the level, or at a point of it. */
export type Place = { mark: string; ahead: number; up: number; radius: number } | { x: number; y: number; z: number; radius: number };

/** Something that somebody or some place asks for. Texts in neutral Spanish, two
 *  short lines at most. */
export interface Errand {
  /** Never changes: saves know it by this. */
  id: string;
  /** Key in LEVELS. */
  level: string;
  at: Place;
  /** What E offers. */
  words: string;
  /** Said when he lacks something. */
  ask: string;
  /** Taken from the backpack. */
  needs?: [ItemId, number][];
  /** Put in the backpack, or on the floor beside him when it is full. */
  gives?: [ItemId, number][];
  /** Said on completion. */
  done: string;
  /** What E offers from then on, and what is said to it. Without `wordsAfter` E
   *  offers nothing any more; without `after` the same is said as on completion. */
  wordsAfter?: string;
  after?: string;
  /** First and last day on which it is there. */
  days?: [from: number, to: number];
  /** Set on completion; also readable by folk and life. */
  flag?: string;
}

/** Those who eat at home. */
export type Mouth = "lucia" | "madre" | "padre";

/** What folk and life may ask the story. */
export interface StoryView {
  /** 23, 24… as in the table of the days: who takes longer for a stage has the same
   *  one twice. On Day 0 it still says the day of the game that waits. */
  readonly day: number;
  /** The day as he counts it. */
  readonly date: number;
  /** Whether something has happened. Errands that are done count under their
   *  `flag` and also under their `id`. */
  has(flag: string): boolean;
  /** Days that somebody at home has gone without food: 0 is fed, 1 is hungry, from
   *  2 on it shows. Before sleeping, today does not count yet. */
  hunger(who: Mouth): number;
  /** Called after any change of the day, of a flag or of the hunger. */
  onChange(listener: () => void): void;
}
