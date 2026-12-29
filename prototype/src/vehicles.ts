import type { ItemId } from "./items";

/** Every kind of vehicle that he can take, and where each one stands at the start.
 *  Lengths in metres, in the space of the models: the front is +z, their left is +x,
 *  and y is 0 on the road. The numbers that make up how a vehicle feels, how far a
 *  tank gets and who has a key are proposals. */

export const MODELS = ["moto_ns", "moto", "moto_negra", "sedan", "compacto", "taxi", "camioneta", "buseta_azul", "bus_azul", "bus_articulado"] as const;
export type ModelName = (typeof MODELS)[number];
type Spot = readonly [x: number, y: number, z: number];

/** How something moves (motion.ts). */
export interface Build {
  /** Of the axles, from the middle: the front one and the rear one. */
  axles: readonly [front: number, rear: number];
  /** Metres from the middle to a wheel at its side; 0 on two wheels. */
  track: number;
  /** What it bumps into things with, as discs: ahead, to the left, and how big. */
  discs: readonly (readonly [ahead: number, aside: number, radius: number])[];
  /** Metres per second: the most, and backwards. */
  top: number;
  back: number;
  /** Metres per second, per second: the throttle, the brake, the hand brake, and
   *  what slows it down by itself. */
  power: number;
  brake: number;
  hand: number;
  drag: number;
  /** Radians that the front wheel turns, and what the tyres hold sideways. */
  turn: number;
  grip: number;
  /** How quickly the wheel follows the keys, per second. */
  quick: number;
  /** How stiff its springs are, and how much of a bounce they take away. */
  spring: readonly [stiff: number, damped: number];
  /** It leans into bends, or away from them a little. */
  leans: boolean;
  /** Share of its speed that is left after hitting somebody. */
  weight: number;
  /** Metres per second from which it throws a light barrier down; without it the
   *  barrier stops it. */
  breaks?: number;
  /** A second body that hangs from its middle and follows it: where its axle is, its
   *  discs from the hinge, and how far it bends, in radians. */
  trailer?: { axle: number; discs: Build["discs"]; most: number };
}

export interface Kind {
  model: ModelName;
  /** Name of its root node, and before all others. */
  root: string;
  /** Four wheels or more: he sits inside. */
  car: boolean;
  /** From how far behind one looks at it (chase.ts). */
  view: "moto" | "car" | "bus" | "long";
  /** "No es tuya", "No es tuyo". */
  yours: string;
  build: Build;
  /** Box around it: half its width, and how far it reaches ahead, back and up; and
   *  how far back its second body does, from the hinge. */
  body: { wide: number; front: number; back: number; tall: number; tail?: number };
  /** Where his hips rest, and where his eyes are. */
  seat: Spot;
  eyes: Spot;
  /** Where he stands to get on. */
  beside: readonly [x: number, z: number];
  /** The door that he gets in by, and radians that each leaf of it opens. */
  doors?: readonly (readonly [name: string, open: number])[];
  /** In a bus, where he stands inside that door before he goes to his seat. */
  step?: Spot;
  /** Without steps behind that door one does not see him go up: seconds of his clips
   *  from which, getting on, and until which, getting off, the picture is elsewhere. */
  hides?: readonly [on: number, off: number];
  /** Doors that its model has as part of the body: the hinge, and the box in which
   *  everything turns with it. */
  cut?: readonly { name: string; hinge: Spot; from: Spot; to: Spot }[];
  grips?: readonly [left: Spot, right: Spot];
  pegs?: readonly [left: Spot, right: Spot];
  /** Of the steering wheel. */
  wheel?: { at: Spot; radius: number; upright?: true; missing?: true };
  lamps: readonly Spot[];
  /** Metres that a full tank lasts, and seconds standing still. */
  tank: { metres: number; seconds: number };
  /** Share of the tank that one can fills. */
  can: number;
  /** Before the names of his clips on it. */
  clips: string;
  /** From how far the infected hear it, times the 200, where its size says more than
   *  the loudness of its engine in motor.ts. */
  loud?: number;
  /** The key that fits, if there is one to find. */
  key?: ItemId;
}

/** Quick and narrow. */
const BIKE: Build = {
  axles: [0.68, -0.68],
  track: 0,
  discs: [[0.7, 0, 0.27], [0.25, 0, 0.4], [-0.28, 0, 0.3], [-0.78, 0, 0.27]],
  top: 18,
  back: 1.2,
  power: 7.5,
  brake: 10,
  hand: 6.5,
  drag: 1,
  turn: 0.72,
  grip: 9,
  quick: 4.4,
  spring: [620, 34],
  leans: true,
  weight: 0.55,
};

/** Heavy: slower to set off, to turn and to stop. */
const CAR: Build = {
  axles: [1.36, -1.29],
  track: 0.725,
  discs: [[1.4, 0, 0.8], [0.47, 0, 0.8], [-0.47, 0, 0.8], [-1.4, 0, 0.8], [1.9, 0.56, 0.25], [1.9, -0.56, 0.25], [-1.9, 0.56, 0.25], [-1.9, -0.56, 0.25]],
  top: 19,
  back: 4.5,
  power: 4.4,
  brake: 8.5,
  hand: 6,
  drag: 0.8,
  turn: 0.66,
  grip: 7.5,
  quick: 3,
  spring: [240, 17],
  leans: false,
  weight: 0.74,
};

/** Discs for something long: in a row, and small ones in its corners. */
function hull(half: number, front: number, back: number, ends: readonly (1 | -1)[] = [1, -1]): Build["discs"] {
  const discs: [number, number, number][] = [], first = front - half, last = half - back, count = Math.ceil((first - last) / 0.95);
  for (let i = 0; i <= count; i++) discs.push([first + ((last - first) * i) / count, 0, half]);
  for (const end of ends) for (const side of [1, -1]) discs.push([end > 0 ? front - 0.28 : 0.28 - back, side * (half - 0.28), 0.28]);
  return discs;
}

/** Slow to start, to turn and to stop, and hardly anything stops it. */
const BUS: Build = {
  axles: [2.42, -2.92],
  track: 1.075,
  discs: hull(1.25, 5, 5),
  top: 15,
  back: 3,
  power: 2.1,
  brake: 5.5,
  hand: 4.5,
  drag: 0.5,
  turn: 0.78,
  grip: 5.5,
  quick: 1.7,
  spring: [150, 15],
  leans: false,
  weight: 0.95,
  breaks: 0.5,
};

const MOTO: Omit<Kind, "model"> = {
  root: "moto",
  car: false,
  view: "moto",
  yours: "No es tuya",
  build: BIKE,
  body: { wide: 0.3, front: 0.94, back: 0.98, tall: 1.05 },
  seat: [0, 0.8, -0.2],
  // Lower and further back than they are, or the bar would be out of sight.
  eyes: [0, 1.42, -0.3],
  beside: [0.52, -0.12],
  lamps: [[0, 0.86, 0.6]],
  tank: { metres: 6000, seconds: 5400 },
  can: 1,
  clips: "moto",
  key: "llave_moto",
};

/** Two that differ in little more than their size. */
const car = (model: ModelName, seat: Spot, wheel: Spot, axles: Build["axles"], [front, back, tall]: [number, number, number], lamp: Spot): Kind => ({
  model,
  root: model,
  car: true,
  view: "car",
  yours: "No es tuyo",
  build: { ...CAR, breaks: 4, axles, discs: CAR.discs.map(([ahead, aside, radius]) => [ahead * (ahead > 0 ? front / 2.2 : back / 2.2), aside, radius] as const) },
  body: { wide: 0.82, front, back, tall },
  seat,
  eyes: [wheel[0], wheel[1] + 0.355, wheel[2] - 0.405],
  beside: [1.18, seat[2] + 0.25],
  doors: [[`${model}_door_left`, -1.05]],
  wheel: { at: wheel, radius: 0.17 },
  lamps: [lamp, [-lamp[0], lamp[1], lamp[2]]],
  tank: { metres: 4000, seconds: 3600 },
  can: 0.5,
  clips: "carro",
});

/** The blue ones, big and small, have the driver's place built in the same way.
 *  @param ahead of the middle to the seat, and to the door on the right */
const bus = (model: ModelName, half: number, front: number, floor: number, x: number, seat: number, door: number): Omit<Kind, "build"> => ({
  model,
  root: model,
  car: true,
  view: "bus",
  yours: "No es tuyo",
  body: { wide: half, front, back: front, tall: 3.15 },
  seat: [x, floor + 0.62, seat],
  // A little to the middle: the front pillar is wide.
  eyes: [x - 0.14, 1.86, seat],
  beside: [-half - 0.45, door],
  doors: [[`${model}_door_front_a`, 1.4], [`${model}_door_front_b`, -1.4]],
  step: [0.55 - half, floor, door],
  wheel: { at: [x, 1.36, seat + 0.4], radius: 0.21, upright: true },
  lamps: [[half - 0.25, 0.78, front - 0.05], [0.25 - half, 0.78, front - 0.05]],
  tank: { metres: 5000, seconds: 3600 },
  can: 0.25,
  clips: "bus",
});

export const KINDS: Record<ModelName, Kind> = {
  // The Pulsera 200: the quickest and the loudest.
  moto_ns: { ...MOTO, model: "moto_ns", root: "moto_ns", clips: "moto_ns", build: { ...BIKE, top: 22, power: 9 }, seat: [0, 0.812, -0.215], eyes: [0, 1.4, -0.2], lamps: [[0, 0.9, 0.62]] },
  moto: { ...MOTO, model: "moto" },
  moto_negra: { ...MOTO, model: "moto_negra" },
  sedan: car("sedan", [0.3625, 0.78, 0.16], [0.3625, 1.01, 0.62], [1.36, -1.29], [2.2, 2.22, 1.47], [0.66, 0.72, 2.08]),
  compacto: car("compacto", [0.3375, 0.742, 0.13], [0.3375, 0.972, 0.56], [1.2, -1.18], [1.87, 1.8, 1.45], [0.66, 0.68, 1.74]),
  // The pickup is the heaviest of the cars.
  camioneta: {
    ...car("camioneta", [0.355, 0.925, 0.24], [0.355, 1.155, 0.7], [1.55, -1.62], [2.5, 2.65, 1.74], [0.66, 0.86, 2.38]),
    yours: "No es tuya",
    body: { wide: 0.88, front: 2.5, back: 2.65, tall: 1.74 },
    build: { ...CAR, breaks: 3, axles: [1.55, -1.62], track: 0.69, discs: hull(0.88, 2.5, 2.65), top: 18, power: 3.7, brake: 7.5, quick: 2.7, weight: 0.82 },
  },
  buseta_azul: {
    ...bus("buseta_azul", 1.08, 3.5, 0.8, 0.59, 1.96, 1.07),
    yours: "No es tuya",
    build: { ...BUS, axles: [2.22, -1.42], track: 0.905, discs: hull(1.08, 3.5, 3.5), top: 16, power: 2.7, brake: 6, turn: 0.74, quick: 2, spring: [180, 16], weight: 0.92 },
    loud: 1.25,
  },
  bus_azul: { ...bus("bus_azul", 1.25, 5, 0.84, 0.69, 3.54, 3.69), build: BUS, loud: 1.5 },
  // The red one: its middle is the hinge between its two bodies.
  bus_articulado: {
    ...bus("bus_articulado", 1.27, 10.1, 0.93, 0.62, 8.62, 8.62),
    view: "long",
    body: { wide: 1.27, front: 10.1, back: 0.4, tall: 3.2, tail: 7.65 },
    seat: [0.62, 1.5, 8.62],
    // A little to the middle: its front pillar is wide.
    eyes: [0.49, 1.93, 8.6],
    hides: [0.55, 2],
    wheel: { at: [0.62, 1.43, 9.02], radius: 0.21, upright: true, missing: true },
    doors: [["bus_door_front_a", 1.4], ["bus_door_front_b", -1.4]],
    cut: [
      { name: "bus_door_front_a", hinge: [-1.2, 0, 9.11], from: [-1.29, 0.41, 8.62], to: [-1.165, 2.51, 9.13] },
      { name: "bus_door_front_b", hinge: [-1.2, 0, 8.13], from: [-1.29, 0.41, 8.11], to: [-1.165, 2.51, 8.62] },
    ],
    build: {
      ...BUS,
      axles: [7.22, 1.62],
      track: 1.09,
      discs: hull(1.27, 10.1, 0.5, [1]),
      top: 14,
      power: 1.7,
      brake: 5,
      turn: 0.62,
      quick: 1.5,
      weight: 0.97,
      trailer: { axle: -5.1, discs: hull(1.27, 0.5, 7.65, [-1]), most: 0.72 },
    },
    loud: 1.7,
  },
  taxi: car("taxi", [0.345, 0.735, 0.1], [0.345, 0.965, 0.505], [1.15, -1.19], [1.79, 1.86, 1.5], [0.63, 0.69, 1.66]),
};

/** One vehicle in the city. */
export interface Place {
  /** What saves know it by: it never changes and is never used again. */
  id: string;
  model: ModelName;
  level: string;
  x: number;
  z: number;
  /** Where its front looks, like the player's yaw. */
  yaw: number;
  /** A mark of the level named like the id goes before all of this.
   *  Instead of all three where the level has this mark: metres ahead of it and to
   *  its left, and radians from where it looks. So it moves when the level does. */
  near?: { mark: string; ahead: number; aside: number; turn: number };
  /** The key is in it. */
  key: boolean;
  /** Share of the tank. */
  petrol: number;
  /** How the bar was left, in radians to the left. */
  steer?: number;
  /** What stands open until somebody takes it, in radians: doors about y, a lid about x. */
  open?: Record<string, number>;
  /** It is only there on Day 23. */
  late?: true;
  /** It is nowhere until its level has the mark. */
  waits?: true;
}

const rad = (degrees: number) => (degrees * Math.PI) / 180;
/** From a placement of tools/calle_dia23.json, which looks from above with y to the north. */
const blender = (x: number, y: number, turn: number) => ({ x, z: -y, yaw: rad(turn) + Math.PI });

export const PLACES: readonly Place[] = [
  // At the door of the tower, with its key in and its front down the street: the
  // first one that he can ride.
  { id: "moto_ns", model: "moto_ns", level: "street", ...blender(1.95, -14.35, 172), key: true, petrol: 0.5, steer: rad(16) },
  { id: "moto_crema", model: "moto", level: "street", ...blender(2.08, 1.45, -7), key: false, petrol: 0.3, steer: rad(-18) },
  { id: "moto_negra", model: "moto_negra", level: "street", ...blender(-7.55, 35.4, 97), key: false, petrol: 0, steer: rad(-16) },
  { id: "taxi", model: "taxi", level: "street", ...blender(1.1, 12.4, 8), key: false, petrol: 0.2, open: { taxi_door_left: rad(-52), taxi_door_right: rad(52) }, late: true },
  // Left in a hurry, with its door open: around the bus there is room to drive.
  { id: "sedan", model: "sedan", level: "street", ...blender(11, 30.6, 66), key: true, petrol: 0.5, open: { sedan_door_left: rad(-50), sedan_boot: rad(55) } },
  { id: "compacto", model: "compacto", level: "street", ...blender(-12.7, 27.4, 82), key: false, petrol: 0 },
  // On the avenue, a few steps from where he arrives.
  { id: "ayuelos_moto", model: "moto", level: "ayuelos", x: 987.6, z: -41.5, yaw: rad(188), near: { mark: "start", ahead: 4.3, aside: -2.9, turn: rad(8) }, key: true, petrol: 0.5, steer: rad(14) },
  // The big ones, with the key in, at the start of the avenue.
  { id: "ayuelos_bus_rojo", model: "bus_articulado", level: "ayuelos", x: 981, z: -30, yaw: Math.PI, key: true, petrol: 0.5 },
  { id: "ayuelos_bus_azul", model: "bus_azul", level: "ayuelos", x: 975, z: -30, yaw: Math.PI, key: true, petrol: 0.5 },
  { id: "ayuelos_camioneta", model: "camioneta", level: "ayuelos", x: 995, z: -6, yaw: Math.PI, key: true, petrol: 0.5 },
  { id: "ayuelos_buseta", model: "buseta_azul", level: "ayuelos", x: 0, z: 0, yaw: 0, near: { mark: "buseta", ahead: 0, aside: 0, turn: 0 }, waits: true, key: true, petrol: 0.5 },
  // In its lane of the Décima, on the mark of its name.
  { id: "centro_bus_rojo", model: "bus_articulado", level: "centro_oeste", x: -1480, z: 74, yaw: 0, key: true, petrol: 0.5 },
];

/** What a game keeps of one that he has moved or filled. */
export interface Kept {
  id: string;
  level: string;
  x: number;
  z: number;
  yaw: number;
  petrol: number;
  key: boolean;
  lights: boolean;
  /** Radians between its two bodies. */
  bend?: number;
}

export function isKept(value: unknown): value is Kept {
  if (typeof value !== "object" || value === null) return false;
  const { id, level, x, z, yaw, petrol, key, lights, bend = 0 } = value as Record<string, unknown>;
  return [id, level].every((name) => typeof name === "string") && [x, z, yaw, petrol, bend].every(Number.isFinite) && [key, lights].every((flag) => typeof flag === "boolean");
}
