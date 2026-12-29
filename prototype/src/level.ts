import * as THREE from "three";
import { GroundLight, type GridInfo, readGrids, under, WalkGrid } from "./ground";
import { type Gate, line, type Move, Part } from "./hinge";
import { type Address, type Houses, loadHouses } from "./houses";
import { type DoorPlan, LEVELS, type Mark } from "./levels";
import type { Materials, Surface, Surfaces, Zone } from "./materials";
import { Batch, colors, type Day, download, type MeshList, place, stretches, turnOf, unpack, unseen } from "./meshes";
import type { MoodName } from "./mood";
import { Cubes, isSmall } from "./obstacles";

/** Written by tools/build_street.py and build_tower.py. */
interface LevelInfo extends MeshList {
  /** Houses that one can go into. Their rooms come in files of their own. */
  houses?: Address[];
  instances: {
    mesh: number;
    name: string;
    matrix: number[];
    day?: Exclude<Day, undefined>;
    /** Whether it is lit differently on Day 0. That light follows all the others. */
    noon?: true;
    /** Part of a building that is drawn and coloured on its own. */
    zone?: Zone;
    far?: boolean;
    lamp?: number;
    /** False for what must not stand between the sun and the level. */
    shade?: false;
    move?: Move;
    /** The leaf it hangs on, when that one moves too. */
    on?: string;
    /** How far open somebody left it, from 0 to 1. */
    left?: number;
  }[];
  lamps: [number, number, number][];
  /** Strength of every baked light at full byte; without it there is only the sky. */
  lights?: number[];
  marks?: Record<string, Mark>;
  /** The line on the floor where another level goes on, from end to end. */
  border?: [x0: number, z0: number, x1: number, z1: number];
  /** Boxes from which the other levels can be seen, some of them only while a door
   *  is open; without it, from everywhere. */
  outlook?: [box: [x0: number, y0: number, z0: number, x1: number, y1: number, z1: number], door: string | null][];
  /** Zones that are only seen from inside, or while their door is open. */
  rooms?: Record<string, [box: [x0: number, y0: number, z0: number, x1: number, y1: number, z1: number], door: string]>;
  /** One grid, or one per storey and flight. */
  walk: GridInfo | GridInfo[];
}

export class Level {
  /** What is opaque and what is glass, which is drawn at the end. */
  readonly solid = new THREE.Group();
  readonly glass = new THREE.Group();
  /** Everything that casts a shadow in it. */
  readonly casters: THREE.Object3D[] = [];
  readonly parts = new Map<string, Part>();
  readonly gates = new Map<Part, Gate>();
  /** Everything that opens by hand. */
  readonly doors: DoorPlan[];
  /** What it has of houses, once they are there. */
  houses: Houses | null = null;
  /** Loose digits of every display, from 1 up. */
  readonly digits: Record<string, THREE.Object3D[]> = {};
  /** Zones behind a door, by name. */
  readonly rooms = new Map<string, { box: THREE.Box3; door: Part }>();
  private readonly zones = new Map<string, THREE.Object3D[]>();
  private readonly unseen = new Set<string>();
  private shown?: readonly string[];
  /** The day that it looks like. */
  day: MoodName = "dia23";
  /** Meshes that show another stretch on another day. */
  readonly phases: { mesh: THREE.Mesh; days: ReturnType<typeof stretches> }[] = [];
  private readonly lights: Record<MoodName, Map<WalkGrid, GroundLight>>;

  constructor(
    readonly name: string,
    readonly grids: WalkGrid[],
    /** Strength of every baked light at full byte. */
    readonly scales: number[],
    readonly cubes: Cubes,
    readonly lamps: THREE.Vector3[],
    readonly marks: Record<string, Mark>,
    /** Where another level goes on. */
    readonly border: Gate | null,
    /** From where the other levels can be seen, or null for everywhere. */
    private readonly outlook: [box: THREE.Box3, door: string | null][] | null,
    /** Whether Day 0 looks different here. */
    varies: boolean,
  ) {
    this.doors = [...LEVELS[name]!.doors];
    const lights = () => new Map(grids.map((grid) => [grid, new GroundLight(grid, scales.length)]));
    const dia23 = lights();
    this.lights = { dia23, dia0: varies ? lights() : dia23 };
  }

  /** What stands there on some days only comes or goes, for the eye, for the
   *  camera and for whoever walks. */
  dawn(day: MoodName): void {
    this.day = day;
    for (const { mesh, days } of this.phases) {
      const [start, count] = days[day];
      mesh.geometry.setDrawRange(start, count);
      if (count) mesh.layers.enable(0);
      else mesh.layers.disable(0);
    }
    for (const grid of this.grids) grid.dawn(day);
    this.cubes.dawn(day);
    this.houses?.dawn(day);
  }

  /** Whether all of it is being drawn. */
  get whole(): boolean {
    return this.solid.visible && !this.shown;
  }

  /** Whether the other levels can be seen from a point. */
  looksOut(eye: THREE.Vector3): boolean {
    return this.outlook?.some(([box, door]) => box.containsPoint(eye) && (!door || this.parts.get(door)!.opened > 0)) ?? true;
  }

  /** Draws some of its zones, or all that can be seen from a point. */
  show(eye: THREE.Vector3, only?: readonly string[]): void {
    this.shown = only;
    for (const [zone, objects] of this.zones) {
      const room = this.rooms.get(zone);
      const seen = (!only || only.includes(zone)) && (!room || room.door.opened > 0 || room.box.containsPoint(eye));
      if (seen !== this.unseen.has(zone)) continue;
      if (seen) this.unseen.delete(zone);
      else this.unseen.add(zone);
      for (const object of objects) object.visible = seen;
    }
  }

  /** A baked triangle: whoever stands on it is lit by it.
   *  @param noon its light on Day 0 */
  shine(points: Float32Array, bytes: Uint8Array, first: number, noon: Uint8Array, day: Day): void {
    const { dia23, dia0 } = this.lights;
    if (day !== 0) for (const light of dia23.values()) light.add(points, bytes, first);
    if (day !== 23 && dia0 !== dia23) for (const light of dia0.values()) light.add(points, noon, first);
  }

  /** One of the baked lights at some feet, as a square root between 0 and 1. */
  light(x: number, y: number, z: number, which = 0): number {
    const grid = under(this.grids, x, y, z) ?? this.grids[0]!;
    return this.lights[this.day].get(grid)?.sample(x, z, which) ?? this.houses?.light(grid, x, z, false) ?? 0;
  }

  /** The same for the lamps of a house, and 0 in the street. */
  bulbs(x: number, y: number, z: number): number {
    const grid = this.houses && under(this.grids, x, y, z);
    return (grid && this.houses!.light(grid, x, z, true)) ?? 0;
  }

  /** Its parts but for those of the houses in it. */
  readonly own: Part[] = [];

  /** Rooms behind the fronts: from now on their doors and floors are the level's. */
  settleIn(houses: Houses): void {
    this.houses = houses;
    this.put(houses.solid, "houses");
    this.put(houses.glass, "houses", true);
    this.casters.push(houses.caster);
    this.grids.push(...houses.grids);
    this.doors.push(...houses.doors);
    Object.assign(this.marks, houses.marks);
    for (const [name, part] of houses.parts) this.parts.set(name, part);
    for (const name of houses.fixed) this.hang(name);
  }

  /** Around everything in a zone. */
  bounds(zone: string): THREE.Box3 {
    const box = new THREE.Box3();
    for (const object of this.zones.get(zone) ?? []) {
      object.updateMatrixWorld(true); // what was never drawn does not know its place yet
      box.expandByObject(object);
    }
    return box;
  }

  put(object: THREE.Object3D, zone: string, glass = false): void {
    (glass ? this.glass : this.solid).add(object);
    const list = this.zones.get(zone);
    if (list) list.push(object);
    else this.zones.set(zone, [object]);
  }

  /** After a part has moved: what stops the camera and the eye follows it. */
  settle(): void {
    if (!this.own.length) return; // the doors of houses answer for themselves
    this.cubes.restore();
    for (const part of this.own) part.block(this.cubes);
  }

  /** Makes a part a door. Whose way it stands in is up to the grids around it. */
  hang(name: string): void {
    const part = this.parts.get(name);
    if (part && !part.hung) this.gates.set(part, part.hang());
  }
}

const SLICE = 4; // milliseconds of work between two frames, while somebody is playing

/** Lamps that still have power on Day 23, by distance to some spots (x, z). */
function poweredLamps(info: LevelInfo, spots: [number, number][]): Set<number> {
  return new Set(
    spots.map(([x, z]) => {
      const gaps = info.lamps.map((lamp) => Math.hypot(lamp[0] - x, lamp[2] - z));
      return gaps.indexOf(Math.min(...gaps));
    }),
  );
}

/** Marks of what burns, or shines on a battery, and of the panes that daylight
 *  comes through. All others are on the mains. */
const OWN_LIGHT = /candle|lantern|shrine|bathroom|exit_sign/;
const DAYLIGHT = /window|stairs|niche|living|bedroom|lobby_door/;
/** The slots of what shines in a building; 2 is what the models have. */
const SHINES = ["", "", "sign", "lampOn", "pane"];
/** Metres from a mark within which something that shines belongs to it. */
const NEAR = 0.9;

/** The builder names the digits of the lift by the display they belong to. */
const DIGIT = /^digit_(.+)_(\d)$/;

/** @param patient works in short slices, for whoever plays in the meantime */
export async function loadLevel(name: string, materials: Materials, patient: boolean, onProgress: (share: number) => void = () => {}): Promise<Level> {
  const plan = LEVELS[name]!;
  const [json, binary, walks] = (await download(plan.files, onProgress)) as [Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>];
  const info = JSON.parse(new TextDecoder().decode(json)) as LevelInfo;
  const { sources, end } = unpack(info, binary.buffer);
  const palette = colors(info);
  const powered = info.lamps.length && plan.sky ? poweredLamps(info, plan.sky.powered) : new Set<number>();
  const lights = info.lights?.length ?? 1;
  const wide = plan.sky?.chunk ?? 14; // metres; small enough to cull what is behind the player
  const lamps = [...powered].map((i) => new THREE.Vector3(...info.lamps[i]!));
  const shining = plan.light === "rooms" ? Object.entries(info.marks ?? {}).filter(([mark]) => mark.startsWith("light_")) : [];
  /** What makes a spot shine. */
  const shines = (x: number, y: number, z: number): "lampOn" | "pane" | "sign" => {
    let nearest = "", gap = NEAR;
    for (const [mark, at] of shining) {
      const away = Math.hypot(at[0] - x, at[1] - y, at[2] - z);
      if (away < gap) [nearest, gap] = [mark, away];
    }
    return !nearest || OWN_LIGHT.test(nearest) ? "sign" : DAYLIGHT.test(nearest) ? "pane" : "lampOn";
  };

  const abouts = [info.walk].flat();
  const days = readGrids(abouts, walks);
  const grids = abouts.map((about, i) => new WalkGrid(about, days[i]!));
  const cubes = new Cubes({ ...frameOf(grids, plan.height), open: plan.light === "sky" });
  const level = new Level(name, grids, info.lights ?? [1], cubes, lamps, { ...info.marks, ...plan.marks }, info.border ? line(info.border) : null, info.outlook?.map(([box, door]) => [boxOf(box), door]) ?? null, info.instances.some(({ day }) => day !== undefined));
  const hang = ({ move, matrix: m, name: piece, zone, on }: LevelInfo["instances"][number]): Part => {
    let part = level.parts.get(piece);
    if (part) return part;
    const carrier = on ? hang(info.instances.find((one) => one.name === on)!) : null;
    part = new Part(new THREE.Vector3(m[3], m[7], m[11]), move!, zone ?? name, carrier);
    level.parts.set(piece, part);
    return part;
  };
  for (const piece of info.instances) if (piece.move) hang(piece);

  let since = performance.now();
  const breathe = async () => {
    if (!patient || performance.now() - since < SLICE) return;
    await new Promise(requestAnimationFrame);
    since = performance.now();
  };
  const batches = new Map<string, { batch: Batch; surface: Surface; head: number; zone: string; part: string; digit: RegExpExecArray | null; casts: boolean; far: boolean; counts: [number, number, number] }>();
  const points = new Float32Array(9);
  const step = lights * 3;
  let lit = end; // baked light follows, one byte per light and corner of every placed piece
  const take = (mesh: number) => binary.subarray(lit, (lit += sources[mesh]!.swatch.length * step));
  const isOpen = ({ far, name: piece }: LevelInfo["instances"][number]) => far || piece === "earth";
  const lightOf = new Map(info.instances.map((one) => [one, isOpen(one) ? null : take(one.mesh)]));
  const noonOf = new Map(info.instances.filter(({ noon }) => noon).map((one) => [one, take(one.mesh)]));
  const ordered = [...info.instances].sort((a, b) => turnOf(a.day) - turnOf(b.day));
  const passing: Parameters<Cubes["vary"]>[0] = { dia23: [], dia0: [] };
  for (const one of ordered) {
    const { mesh, matrix: m, far = false, lamp, move, shade = true, zone = name, name: piece, day } = one;
    await breathe();
    const source = sources[mesh]!;
    const small = isSmall(piece);
    const light = lightOf.get(one)!;
    const noon = noonOf.get(one) ?? light;
    const open = !light;
    const turn = turnOf(day);
    const { positions, corners } = source;
    // The common parts of the building are full of thin joints, where one would
    // look through whatever is left out. It borrows the light of its neighbours.
    const gaps = plan.light === "rooms" && zone !== "flat";
    const seen: number[] = [];
    const digit = DIGIT.exec(piece);
    const part = move ? piece : digit && level.parts.has(`lift_${digit[1]}`) ? `lift_${digit[1]}` : "";
    // What moves keeps its own axes, with the pin at its origin.
    const pin = part ? level.parts.get(part)!.pin : ORIGIN;
    const chunk = part || digit ? piece : far ? "far" : zone === name ? `${Math.round(m[3]! / wide)},${Math.round(m[11]! / wide)}` : "";
    const glow = lamp === undefined ? "sign" : powered.has(lamp) ? "lampOn" : "lampOff";
    const head = lamp === undefined ? -1 : [...powered].indexOf(lamp);
    const found: (Batch | undefined)[] = [], tallies: [number, number, number][] = [];
    for (let t = 0; t < source.swatch.length; t++) {
      const swatch = source.swatch[t]!;
      let shine = t * step;
      if (light && unseen(light, shine, step)) {
        if (!gaps) continue;
        shine = seen[swatch] ?? shine;
      } else seen[swatch] = shine;
      let slot = source.slot[t]!;
      if (slot === 2 && shining.length && !digit) {
        const v = corners[t * 3]! * 3;
        const x = positions[v]!, y = positions[v + 1]!, z = positions[v + 2]!;
        slot = SHINES.indexOf(shines(m[0]! * x + m[1]! * y + m[2]! * z + m[3]!, m[4]! * x + m[5]! * y + m[6]! * z + m[7]!, m[8]! * x + m[9]! * y + m[10]! * z + m[11]!));
      }
      let batch = found[slot];
      if (!batch) {
        // Mountains belong to no side of the city.
        const surface = [far ? (zone === name ? "hill" : "city") : "solid", "glass", glow, ...SHINES.slice(3)][slot] as Surface;
        const casts = shade && !far && surface !== "glass";
        const key = `${surface}|${head}|${zone}|${chunk}|${casts}`;
        if (!batches.has(key)) batches.set(key, { batch: new Batch(lights), surface, head, zone, part, digit, casts, far, counts: [0, 0, 0] });
        const { batch: own, counts } = batches.get(key)!;
        batch = found[slot] = own;
        tallies[slot] = counts;
        batch.reserve(source.swatch.length);
      }
      place(source, t, m, pin, points);
      if (!part && !open) {
        level.shine(points, light!, t * step, noon!, day);
        if (day === undefined) cubes.add(points, small);
        else passing[day ? "dia23" : "dia0"].push({ points: points.slice(), small });
      }
      batch.triangle(points, palette[swatch]!, light, shine, noon);
      tallies[slot]![turn]++;
    }
  }
  if (passing.dia23.length + passing.dia0.length) cubes.vary(passing);
  if (level.parts.size) cubes.keep();

  for (const { batch, surface, head, zone, part, digit, casts, far, counts } of batches.values()) {
    await breathe();
    const surfaces: Surfaces = plan.light === "sky" ? materials.street : materials.zones[zone as Zone].surfaces;
    const mesh = new THREE.Mesh(batch.geometry(), surface === "lampOn" && head >= 0 ? materials.heads[head]!.surface : surfaces[surface]);
    mesh.receiveShadow = !far;
    mesh.matrixAutoUpdate = false;
    if (casts) level.casters.push(mesh);
    if (counts[0] + counts[2]) level.phases.push({ mesh, days: stretches(counts) });
    if (part && !digit) level.parts.get(part)!.add(mesh, surface === "glass");
    else if (part) level.parts.get(part)!.group.add(mesh);
    else if (digit) level.solid.add(mesh); // shown one at a time, whatever its zone
    else level.put(mesh, zone, surface === "glass");
    if (digit) (level.digits[digit[1]!] ??= [])[Number(digit[2]) - 1] = mesh;
  }
  for (const part of level.parts.values()) {
    if (part.on) continue;
    level.put(part.group, part.zone);
    if (part.pane.children.length) level.put(part.pane, part.zone, true);
  }
  level.own.push(...level.parts.values());
  if (info.houses) level.settleIn(await loadHouses(info.houses, grids[0]!, materials, breathe));
  for (const { parts, high } of level.doors) if (!high) for (const part of parts) level.hang(part);
  for (const { name: piece, left } of info.instances) if (left !== undefined) level.parts.get(piece)?.leave(left);
  for (const [zone, [box, door]] of Object.entries(info.rooms ?? {})) level.rooms.set(zone, { box: boxOf(box), door: level.parts.get(door)! });
  // Nobody passes through the lift, whether or not it works.
  for (const [piece, part] of level.parts) {
    if (part.zone === "leaf") level.hang(piece);
    if (part.zone === "cabin") part.solid = true;
  }
  // Its displays are dark until somebody shows a storey on them.
  for (const digits of Object.values(level.digits)) for (const digit of digits) digit.visible = false;
  level.settle();
  level.dawn("dia23");
  return level;
}

const ORIGIN = new THREE.Vector3();
const boxOf = (corners: number[]) => new THREE.Box3().setFromArray(corners);

/** One block of cubes around every grid of a level. */
function frameOf(grids: WalkGrid[], [bottom, top]: [number, number]): ConstructorParameters<typeof Cubes>[0] {
  const cell = Math.max(...grids.map(({ info }) => info.cell));
  const low = (pick: (info: GridInfo) => number) => Math.min(...grids.map(({ info }) => pick(info)));
  const high = (pick: (info: GridInfo) => number) => Math.max(...grids.map(({ info }) => pick(info)));
  const x = low((i) => i.x), z = high((i) => i.z);
  return {
    cell,
    x,
    z,
    width: Math.round((high((i) => i.x + i.width * cell) - x) / cell),
    height: Math.round((z - low((i) => i.z - i.height * cell)) / cell),
    bottom,
    layers: Math.ceil((top - bottom) / cell / 32) * 32,
    own: [low((i) => i.own[0]), low((i) => i.own[1]), high((i) => i.own[2]), high((i) => i.own[3])],
  };
}
