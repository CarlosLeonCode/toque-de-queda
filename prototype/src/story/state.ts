import { isItem, type ItemId } from "../items";
import type { Mouth } from "./types";

export const FIRST_DAY = 23;
/** What comes before that day, in this order: how it is told, what he does on Day 0,
 *  and what happened since, on cards. */
export const OPENING = ["intro", "lunch", "arepa", "hide", "dog", "home", "cut"] as const;
export type Step = (typeof OPENING)[number];
/** In the order in which plates are filled when nobody says otherwise. */
export const MOUTHS = ["lucia", "madre", "padre"] as const satisfies readonly Mouth[];
/** The last day in the tower, and what is set on reaching Hayuelos with all it takes. */
export const LEAVING = 26, AWAY = "llegada_hayuelos";
/** From here on hunger does not get any worse. */
export const WORST = 3;

/** Where something was laid down. */
export interface Laid {
  level: string;
  x: number;
  y: number;
  z: number;
  yaw: number;
}

/** What a game keeps of the story. */
export interface StoryState {
  day: number;
  /** He has got up: the card of the day has been shown. */
  awake: boolean;
  /** Days without food until last night. */
  hunger: Record<Mouth, number>;
  /** What each has got today. */
  served: Partial<Record<Mouth, ItemId>>;
  /** The bottle of today is on the table. */
  water: boolean;
  /** Where Lucía's plate is; "back" is the one of last night, empty at her door. */
  plate: "none" | "carried" | "left" | "back";
  /** He stayed at her door today until she was calm. */
  calm: boolean;
  /** Sedatives that she has had, and the last day on which she sleeps from them. */
  doses: number;
  asleep: number;
  /** The wrapped dog, until he is buried. */
  dog: "home" | "arms" | Laid;
  /** Where they live, and how many days later than in the table they are: whoever
   *  is not ready for a stage stays one more day in the one before, and whoever is
   *  thrown out gets to the next one earlier. */
  home: "tower" | "ayuelos" | "instituto" | "aeropuerto";
  late: number;
  /** The suitcase that she is in: none yet, in his hand, hidden, or where it stands. */
  bag: "none" | "hand" | "hidden" | Laid;
  /** What the people of the refuge suspect; nothing shows it but they. And whether he
   *  has brought something today. */
  doubt: number;
  gave: boolean;
  /** What has happened, and which errands are done. */
  flags: string[];
  /** How far he is before the first day, or null once that has begun. */
  opening: Step | null;
}

export const fresh = (): StoryState => ({ day: FIRST_DAY, awake: false, hunger: { lucia: 0, madre: 0, padre: 0 }, served: {}, water: false, plate: "none", calm: false, doses: 0, asleep: 0, dog: "home", home: "tower", late: 0, bag: "none", doubt: 0, gave: false, flags: [], opening: "intro" });

const isObject = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);
const isCount = (value: unknown): value is number => Number.isInteger(value) && (value as number) >= 0;

const isPlace = (value: unknown): value is Laid => isObject(value) && typeof value.level === "string" && [value.x, value.y, value.z, value.yaw].every(Number.isFinite);

/** What a save says of the story; what an earlier version did not know yet is new. */
export function recall(value: unknown): StoryState | null {
  // Whoever had begun before there was an opening is past it.
  const story = isObject(value) ? { ...fresh(), opening: null, ...value } : null;
  if (!isStory(story)) return null;
  // Before there was a second home the days in the first one went on, and he may have
  // been in Hayuelos already: he gets there again.
  if (!("home" in (value as object))) Object.assign(story, { late: Math.max(0, story.day - LEAVING), flags: story.flags.filter((flag) => flag !== AWAY) });
  return story;
}

function isStory(value: unknown): value is StoryState {
  if (!isObject(value) || !isObject(value.hunger) || !isObject(value.served)) return false;
  const { day, awake, hunger, served, water, plate, calm, doses, asleep, dog, home, late, bag, doubt, gave, flags, opening } = value;
  return isCount(day) && day >= FIRST_DAY && [awake, water, calm].every((one) => typeof one === "boolean") && isCount(doses) && isCount(asleep) && (dog === "home" || dog === "arms" || isPlace(dog))
    && (home === "tower" || home === "ayuelos" || home === "instituto" || home === "aeropuerto") && Number.isInteger(late) && isCount(doubt) && typeof gave === "boolean" && (["none", "hand", "hidden"].includes(bag as string) || isPlace(bag))
    && MOUTHS.every((who) => isCount(hunger[who]) && (served[who] === undefined || isItem(served[who])))
    && ["none", "carried", "left", "back"].includes(plate as string) && Array.isArray(flags) && flags.every((flag) => typeof flag === "string") && (opening === null || (day === FIRST_DAY && OPENING.includes(opening as Step)));
}
