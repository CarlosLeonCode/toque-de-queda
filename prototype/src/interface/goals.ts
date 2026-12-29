import { LEVELS, type Mark } from "../levels";
import { BUNDLE, BURIED, GRAVE, YARD } from "../story/dog";
import { locate } from "../story/errands";
import { HOMES } from "../story/homes";
import { DOSE } from "../story/institute";
import { DOCK } from "../story/refuge";
import { BURY, DAYS, LEFT, NOTE } from "../story/script";
import { AWAY } from "../story/state";
import type { Story } from "../story/story";
import type { Place } from "../story/types";

/** Where the compass leads: to what the note asks for next, when that has a place that
 *  he knows. Food, sedatives, keys and petrol have to be looked for: they never get a
 *  mark of their own, and it leads home, or out of here when that is elsewhere. */

export interface Goal {
  name: string;
  level: string;
  at: Place;
  /** Nobody has to be led to where he is already. */
  home?: true;
}

const spot = (x: number, y: number, z: number): Place => ({ x, y, z, radius: 0 });
const mark = (name: string): Place => ({ mark: name, ahead: 0, up: 0, radius: 0 });
const refuge = (name: string, x: number, y: number, z: number): Goal => ({ name, level: "ayuelos", at: spot(x, y, z) });

/** Lucía, wherever she is behind a door. */
const lucia = ({ state: { home } }: Story): Goal => ({ name: "Lucía", level: HOMES[home].level, at: HOMES[home].door });
const check = refuge("Inspección", 1126.4, 0.3, 91.05);

/** By what the need waits for in `DAYS`, or by its line in `NOTE`. */
const GOALS: Record<string, (story: Story) => Goal | null> = {
  [NOTE.share]: ({ state: { home } }) => ({ name: "La mesa", level: HOMES[home].level, at: HOMES[home].table }),
  [NOTE.plate]: lucia,
  [NOTE.sleep]: ({ state: { home } }) => ({ name: "Dormir", level: HOMES[home].level, at: HOMES[home].bed }),
  [BURIED]: ({ state: { dog } }) =>
    dog === "home" ? { name: "El perro", level: BUNDLE.level, at: spot(BUNDLE.x, BUNDLE.y, BUNDLE.z) } : dog === "arms" ? { name: "La tumba", level: YARD, at: mark(GRAVE) } : { name: "El perro", level: dog.level, at: spot(dog.x, dog.y, dog.z) },
  lucia_duerme: (story) => (story.state.home === "tower" ? lucia(story) : null),
  [AWAY]: () => refuge("Refugio", DOCK.him.x, DOCK.him.y, DOCK.him.z),
  entraron: () => check,
  lucia_escondida: () => ({ name: "La bodega", level: "ayuelos", at: HOMES.ayuelos.door }),
  aporte_ayuelos: () => refuge("El comedor", 1112.2, 1.25, 38.75),
  paso_cerrado: () => refuge("El portón", 1172.9, 1.1, 118.3),
  medicinas_rincon: () => refuge("El doctor", 1112.3, 1, 25.15),
  se_quedo: lucia,
  oyo_vuelo: () => refuge("La radio", 1135.4, 1.35, 24.1),
  sale_maleta: lucia,
  [LEFT]: () => check,
  [DOSE]: () => ({ name: "Laboratorio 3", level: "instituto", at: spot(1026.2, 1.185, 1007.34) }),
  salieron: () => ({ name: "Salida de atrás", level: "instituto", at: spot(1028.7, 1.2, 1007.75) }),
  lucia_afuera: ({ state: { bag } }) => (typeof bag === "object" ? { name: "La maleta", level: bag.level, at: spot(bag.x, bag.y, bag.z) } : null),
  elige: () => ({ name: "Puerta 34", level: "aeropuerto", at: mark("puerta_34") }),
};
/** Of the last day, once he is down on the apron. */
const PLANE: Goal = { name: "El avión", level: "aeropuerto", at: spot(-1009, -4.8, 861.4) }, APRON = -3;

const FLAGS = new Map([BURY, ...Object.values(DAYS).flatMap(({ needs }) => needs)].map(({ line, met }) => [line, "flag" in met ? met.flag : ""]));

const TOWER: Goal = { name: "Torre", level: "street", at: spot(0, 0, 16.6) };

function homeOf(story: Story, level: string): Goal | null {
  const { home } = story.state;
  if (home === "tower" && level === "street") return TOWER;
  if (HOMES[home].bare || HOMES[home].level !== level) return null;
  if (home === "ayuelos") return { name: "Refugio", level, at: story.has("entraron") ? HOMES.ayuelos.bed : mark("refugio"), home: true };
  return { name: home === "tower" ? "Casa" : "Caseta", level, at: home === "tower" ? HOMES.tower.table : HOMES[home].bed, home: true };
}

function wayOut(level: string): Goal | null {
  if (level === "tower") return { name: "Salida", level, at: mark("exit_street") };
  const way = LEVELS[level]!.ways?.find(({ passage }) => !passage);
  return way ? { name: "Salida", level, at: way.spot } : null;
}

/** Where to go now from a level, and where that is in it. */
export function goalOf(story: Story, level: string, y: number, marks: Record<string, Mark>): (Goal & { x: number; y: number; z: number }) | null {
  const { wanted, prologue } = story, known = prologue ? story.leads : (GOALS[FLAGS.get(wanted) || wanted]?.(story) ?? null);
  const near = prologue ? null : homeOf(story, level);
  const elsewhere = known !== null && LEVELS[known.level]!.district !== LEVELS[level]!.district;
  let goal = known?.level === level ? known : elsewhere ? null : near;
  if (goal && goal.name === "Puerta 34" && y < APRON) goal = PLANE;
  // Whoever has nowhere to go back to does not leave either.
  goal ??= story.bound ? null : wayOut(level);
  const at = goal && locate(goal.at, marks);
  return at ? { ...goal!, ...at } : null;
}
