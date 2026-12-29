import * as THREE from "three";
import { type Days, GroundLight, type GridInfo, LAYERS, readGrids, WalkGrid } from "./ground";
import { type Move, Part } from "./hinge";
import type { DoorPlan, Mark } from "./levels";
import { houseMaterial, type HouseState, type Materials, tuneBulbs } from "./materials";
import { Batch, colors, download, type MeshList, place, type Source, stretches, unpack, unseen } from "./meshes";
import type { MoodName } from "./mood";
import { Cubes, isSmall } from "./obstacles";

/** Written by tools/build_houses.py: the rooms of every kind of house, in its own
 *  axes, with the street door towards +z. */
interface HousesInfo extends MeshList {
  /** Strength at full byte of what the street door lets in, the lamps and the day. */
  lights: [number, number, number];
  kinds: { name: string; marks: Record<string, [x: number, y: number, z: number]>; walk: GridInfo[] }[];
  instances: { mesh: number; name: string; kind: number; role: "room" | "after" | "leaf"; matrix: number[]; move?: Move }[];
}

/** Written by tools/build_street.py: a house of the street that one can go into. */
export interface Address {
  key: string;
  kind: string;
  x: number;
  z: number;
  /** Quarter turns about the vertical. */
  turns: number;
  /** Swatches that change their colour in this one, as pairs. */
  look?: [from: number, to: number][];
}

const FILES = ["houses.json", "houses.bin", "houses.walk.bin"];
/** Baked apart, in the builder's order. */
const LIGHTS = 3, DOOR = 0, LAMPS = 1, DAY = 2;
/** From the ground to over the ridge of the highest roof, for the camera. */
const BOTTOM = -0.1, LAYERS_UP = 128;
/** Metres around the player within which a house has walls for his camera. */
const CLOSE = 9;
/** Metres from which one still looks in at an open door. */
const FAR = 34;
/** Depth of the front wall: on this side of it the street answers. */
const PLOT = { front: 2.6 };
/** A shutter whose lower edge is higher than this leaves the shop open to view. */
const AJAR = 0.5;
/** And one higher than this lets him in on his feet. */
const WALKED = 1.8;

/** Every third inner door is shut, always the same ones. */
const shutByChance = (name: string): boolean => [...name].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) >>> 0, 7) % 3 === 0;

const WORDS: [name: RegExp, open: string, close: string][] = [
  [/^shutter/, "Subir la persiana", "Bajar la persiana"],
  [/^door_balcony/, "Abrir el balcón", "Cerrar el balcón"],
  [/^door/, "Abrir la puerta", "Cerrar la puerta"],
];
const isFacade = (name: string): boolean => /^(door_street|door_balcony|shutter)/.test(name);

/** Turns a spot about the vertical by quarters, exactly. */
function turned(x: number, z: number, turns: number): [x: number, z: number] {
  return turns === 1 ? [z, -x] : turns === 2 ? [-x, -z] : turns === 3 ? [-z, x] : [x, z];
}

interface Cells {
  x: number;
  z: number;
  width: number;
  height: number;
}

/** The same cells after some quarter turns, and which of the old ones each was. */
function turnCells({ x, z, width, height }: Cells, cell: number, turns: number): Cells & { from: Uint32Array } {
  const [ax, az] = turned(x, z, turns), [bx, bz] = turned(x + width * cell, z - height * cell, turns);
  const frame = { x: Math.min(ax, bx), z: Math.max(az, bz), width: turns % 2 ? height : width, height: turns % 2 ? width : height };
  const from = new Uint32Array(width * height);
  for (let j = 0; j < frame.height; j++) {
    for (let i = 0; i < frame.width; i++) {
      const [u, v] = turned(frame.x + (i + 0.5) * cell, frame.z - (j + 0.5) * cell, (4 - turns) % 4);
      from[j * frame.width + i] = Math.floor((z - v) / cell) * width + Math.floor((u - x) / cell);
    }
  }
  return { ...frame, from };
}

function turnGrid(info: GridInfo, days: Days, turns: number): { info: GridInfo; days: Days } {
  const { from, ...frame } = turnCells(info, info.cell, turns);
  const turn = (bytes: Uint8Array): Uint8Array => {
    const out = new Uint8Array(bytes.length);
    for (let layer = 0; layer < LAYERS; layer++) for (let i = 0; i < from.length; i++) out[layer * from.length + i] = bytes[layer * from.length + from[i]!]!;
    return out;
  };
  const dia23 = turn(days.dia23);
  const [x0, z0, x1, z1] = info.own;
  const [ax, az] = turned(x0, z0, turns), [bx, bz] = turned(x1, z1, turns);
  return { info: { ...info, ...frame, own: [Math.min(ax, bx), Math.min(az, bz), Math.max(ax, bx), Math.max(az, bz)] }, days: { dia23, dia0: days.dia0 === days.dia23 ? dia23 : turn(days.dia0) } };
}

interface Leaf {
  name: string;
  move: Move;
  pin: THREE.Vector3;
  source: Source;
  matrix: number[];
  light: Uint8Array;
}

/** What all houses of a kind have in common, in their own axes. */
class Kind {
  /** Opaque, glass, and what shines. */
  readonly rooms: [THREE.BufferGeometry | null, THREE.BufferGeometry | null, THREE.BufferGeometry | null] = [null, null, null];
  /** What each of them shows on a day. */
  readonly days: (ReturnType<typeof stretches> | null)[] = [null, null, null];
  readonly leaves: Leaf[] = [];
  readonly storeys: { grid: WalkGrid; light: GroundLight }[] = [];
  private readonly cubes: Record<MoodName, Cubes>;
  private readonly turnedCubes = new Map<number, Record<MoodName, Cubes>>();
  private readonly turnedGrids = new Map<number, ReturnType<typeof turnGrid>[]>();

  constructor(
    readonly name: string,
    readonly marks: Record<string, [x: number, y: number, z: number]>,
    private readonly walks: { info: GridInfo; days: Days }[],
  ) {
    for (const { info, days } of walks) {
      const grid = new WalkGrid(info, days);
      this.storeys.push({ grid, light: new GroundLight(grid, LIGHTS) });
    }
    const { x, z, width, height, own } = walks[0]!.info;
    const cubes = () => new Cubes({ x, z, width, height, own, bottom: BOTTOM, layers: LAYERS_UP });
    this.cubes = { dia23: cubes(), dia0: cubes() };
  }

  /** Half its width, and how far it goes back. */
  get plot(): { wide: number; back: number } {
    const [, z0, x1] = this.walks[0]!.info.own;
    return { wide: x1 + 0.1, back: z0 - 0.05 };
  }

  /** A triangle of the rooms: it holds up, lights and hides.
   *  @param after whether it belongs to the mess of Day 23 */
  add(points: Float32Array, light: Uint8Array, first: number, small: boolean, after: boolean): void {
    for (const storey of this.storeys) storey.light.add(points, light, first);
    this.cubes.dia23.add(points, small);
    if (!after) this.cubes.dia0.add(points, small);
  }

  dawn(day: MoodName): void {
    this.rooms.forEach((geometry, slot) => geometry?.setDrawRange(...this.days[slot]![day]));
  }

  cubesOf(turns: number): Record<MoodName, Cubes> {
    let cubes = this.turnedCubes.get(turns);
    if (!cubes) {
      const { info } = this.walks[0]!;
      const { from, ...frame } = turnCells(info, info.cell, turns);
      this.turnedCubes.set(turns, (cubes = { dia23: this.cubes.dia23.rearranged(frame, from), dia0: this.cubes.dia0.rearranged(frame, from) }));
    }
    return cubes;
  }

  gridsOf(turns: number): ReturnType<typeof turnGrid>[] {
    let grids = this.turnedGrids.get(turns);
    if (!grids) this.turnedGrids.set(turns, (grids = this.walks.map(({ info, days }) => turnGrid(info, days, turns))));
    return grids;
  }
}

/** One house of the street: its rooms, its doors and what stops people in it. */
class House {
  readonly solid = new THREE.Group();
  readonly glass = new THREE.Group();
  readonly grids: WalkGrid[];
  readonly parts = new Map<string, Part>();
  /** What opens towards the street. */
  readonly facade: Part[] = [];
  readonly shutters: Part[] = [];
  readonly marks: Record<string, Mark> = {};
  /** The plot, from corner to corner. */
  readonly plot: readonly [x0: number, z0: number, x1: number, z1: number];
  private readonly cubes: Record<MoodName, Cubes>;
  private day: MoodName = "dia23";
  readonly state: HouseState = { value: new THREE.Vector2(0, 1) };

  constructor(
    readonly address: Address,
    private readonly kind: Kind,
    materials: Materials,
  ) {
    const { x, z, turns, key } = address;
    for (const group of [this.solid, this.glass]) {
      group.position.set(x, 0, z);
      group.rotation.y = (turns * Math.PI) / 2;
      group.visible = false;
      group.updateMatrixWorld(true);
    }
    const surfaces = (["solid", "glass", "bulb"] as const).map((surface) => houseMaterial(materials, surface, this.state));
    kind.rooms.forEach((geometry, slot) => {
      if (!geometry) return;
      const mesh = new THREE.Mesh(geometry, surfaces[slot]);
      mesh.receiveShadow = true;
      mesh.matrixAutoUpdate = false;
      (slot === 1 ? this.glass : this.solid).add(mesh);
    });
    this.grids = kind.gridsOf(turns).map(({ info, days }) => {
      const [x0, z0, x1, z1] = info.own;
      return new WalkGrid({ ...info, name: `${key} ${info.name}`, x: info.x + x, z: info.z + z, own: [x0 + x, z0 + z, x1 + x, z1 + z] }, days);
    });
    this.cubes = kind.cubesOf(turns);
    const { wide, back } = kind.plot;
    const [ax, az] = turned(-wide, back, turns), [bx, bz] = turned(wide, PLOT.front, turns);
    this.plot = [x + Math.min(ax, bx), z + Math.min(az, bz), x + Math.max(ax, bx), z + Math.max(az, bz)];
    for (const [name, [u, v, w]] of Object.entries(kind.marks)) {
      const [mx, mz] = turned(u, w, turns);
      this.marks[`${key}:${name}`] = [x + mx, v, z + mz, (turns * Math.PI) / 2];
    }
  }

  /** Metres from a spot to the plot, 0 on it. */
  away(x: number, z: number): number {
    const [x0, z0, x1, z1] = this.plot;
    return Math.hypot(Math.max(x0 - x, 0, x - x1), Math.max(z0 - z, 0, z - z1));
  }

  /** Whether one can look into it from outside. */
  get ajar(): boolean {
    return this.facade.some((part) => part.opened > 0) || this.shutters.some((part) => part.bottom > AJAR);
  }

  /** Light comes in by the street door as far as it is open. */
  refresh(): void {
    let open = 0;
    for (const [name, part] of this.parts) if (!name.startsWith("door_balcony") && this.facade.includes(part)) open = Math.max(open, part.opened);
    this.state.value.x = open;
  }

  show(visible: boolean): void {
    this.solid.visible = this.glass.visible = visible;
  }

  /** On Day 0 the shops are open, until he shuts them. What he did himself stays. */
  dawn(day: MoodName): void {
    this.day = day;
    for (const part of this.shutters) {
      if (day === "dia0" && !part.open && part.bottom <= WALKED) part.leave(1);
      else if (day === "dia23" && part.left !== null) part.jump(false);
    }
  }

  touches(x: number, y: number, z: number, radius: number): 0 | 1 | 2 {
    const { address, plot, parts } = this;
    // Nobody looks over the walls between two houses.
    const [x0, z0, x1, z1] = plot, { turns } = address;
    if ((turns !== 3 && x - radius < x0) || (turns !== 1 && x + radius > x1) || (turns !== 2 && z - radius < z0) || (turns !== 0 && z + radius > z1)) return 2;
    const hit = this.cubes[this.day].touches(x - address.x, y, z - address.z, radius);
    if (hit === 2) return 2;
    for (const part of parts.values()) if (part.touches(x, y, z, radius)) return 2;
    return hit;
  }

  /** Baked light at some feet, as a square root: what comes from the sky, or from its lamps. */
  light(grid: WalkGrid, x: number, z: number, lamps: boolean): number {
    const { address, kind, state } = this;
    const { light } = kind.storeys[this.grids.indexOf(grid)]!;
    const [u, v] = turned(x - address.x, z - address.z, (4 - address.turns) % 4);
    if (lamps) return light.sample(u, v, LAMPS) * Math.sqrt(state.value.y);
    return Math.min(1, Math.hypot(light.sample(u, v, DAY), light.sample(u, v, DOOR) * Math.sqrt(state.value.x)));
  }
}

interface Drawn {
  house: House;
  /** In the batch of opaque leaves, and in that of the glass ones. */
  at: [number, number];
  facade: boolean;
}

/** All houses that one can go into, as part of the street. */
export class Houses {
  readonly solid = new THREE.Group();
  readonly glass = new THREE.Group();
  readonly doors: DoorPlan[] = [];
  /** Parts that hang in the way and that nobody moves. */
  readonly fixed: string[] = [];
  readonly parts = new Map<string, Part>();
  readonly marks: Record<string, Mark> = {};
  private close: House[] = [];
  private readonly centre = new THREE.Vector2(Infinity, 0);

  constructor(
    readonly all: House[],
    private readonly leaves: [THREE.BatchedMesh, THREE.BatchedMesh],
    private readonly drawn: Drawn[],
    private readonly kinds: Kind[],
  ) {
    this.solid.add(leaves[0]);
    this.glass.add(leaves[1]);
    for (const { solid, glass, address, parts, marks } of all) {
      this.solid.add(solid);
      this.glass.add(glass);
      Object.assign(this.marks, marks);
      const groups = new Map<string, string[]>();
      for (const [name, part] of parts) {
        this.parts.set(`${address.key}:${name}`, part);
        // Nobody needs to lift a shutter that he can walk under.
        if (name.startsWith("shutter") && part.bottom > WALKED) {
          this.fixed.push(`${address.key}:${name}`);
          continue;
        }
        const door = name.replace(/_[lr]$/, "");
        groups.set(door, [...(groups.get(door) ?? []), `${address.key}:${name}`]);
      }
      for (const [door, names] of groups) {
        const [, open, close] = WORDS.find(([name]) => name.test(door))!;
        this.doors.push({ parts: names, open, close });
      }
    }
  }

  get grids(): WalkGrid[] {
    return this.all.flatMap(({ grids }) => grids);
  }

  /** What casts a shadow in the street besides the fronts. */
  get caster(): THREE.Object3D {
    return this.leaves[0];
  }

  /** The mess in the rooms comes or goes, and the shops shut or open. */
  dawn(day: MoodName): void {
    for (const kind of this.kinds) kind.dawn(day);
    for (const house of this.all) house.dawn(day);
  }

  near(x: number, z: number, radius: number): boolean {
    return this.around(x, z).some((house) => house.away(x, z) < radius);
  }

  touches(x: number, y: number, z: number, radius: number): 0 | 1 | 2 {
    let found: 0 | 1 | 2 = 0;
    for (const house of this.around(x, z)) {
      if (house.away(x, z) >= radius) continue;
      const hit = house.touches(x, y, z, radius);
      if (hit > found) found = hit;
    }
    return found;
  }

  light(grid: WalkGrid, x: number, z: number, lamps: boolean): number | null {
    for (const house of this.around(x, z)) if (house.grids.includes(grid)) return house.light(grid, x, z, lamps);
    return null;
  }

  /** Draws only the rooms that can be seen from a point, all at once or none. */
  follow({ x, z }: { x: number; z: number }): void {
    for (const house of this.all) {
      const away = house.away(x, z), before = house.solid.visible, open = house.state.value.x;
      house.refresh();
      house.show(away < 0.3 || (away < FAR && house.ajar));
      if (house.solid.visible !== before || house.state.value.x !== open) this.dress(house);
    }
  }

  /** Tells the leaves of a house how it stands. Those of the front always show. */
  dress(house: House): void {
    const { x, y } = house.state.value;
    for (const { house: owner, at, facade } of this.drawn) {
      if (owner !== house) continue;
      this.leaves.forEach((batch, side) => {
        if (at[side]! < 0) return;
        batch.setVisibleAt(at[side]!, facade || house.solid.visible);
        batch.setColorAt(at[side]!, STATE.set(x, y, 0, 0));
      });
    }
  }

  /** The houses that matter where he is: asked for thousands of times per frame. */
  private around(x: number, z: number): House[] {
    if (Math.hypot(x - this.centre.x, z - this.centre.y) > CLOSE / 3) {
      this.centre.set(x, z);
      this.close = this.all.filter((house) => house.away(x, z) < CLOSE);
    }
    return this.close;
  }
}

const STATE = new THREE.Vector4();
const ORIGIN = new THREE.Vector3();
const SLOTS = 3, GLASS = 1;

/** @param breathe waits a frame now and then, for whoever plays in the meantime
 *  @param street its grid, which leads through the street doors */
export async function loadHouses(addresses: Address[], street: WalkGrid, materials: Materials, breathe: () => Promise<void>, onProgress?: (share: number) => void): Promise<Houses> {
  const [json, binary, walks] = (await download(FILES, onProgress ?? (() => {}))) as [Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>, Uint8Array<ArrayBuffer>];
  const info = JSON.parse(new TextDecoder().decode(json)) as HousesInfo;
  const { sources, end } = unpack(info, binary.buffer);
  const palette = colors(info);
  tuneBulbs(info.lights[LAMPS]);
  const days = readGrids(info.kinds.flatMap(({ walk }) => walk), walks);
  const kinds = info.kinds.map(({ name, marks, walk }) => new Kind(name, marks, walk.map((about) => ({ info: about, days: days.shift()! }))));

  const batches = kinds.map((): Batch[] => []);
  const points = new Float32Array(9);
  const step = LIGHTS * 3;
  let lit = end;
  const lights = new Map(info.instances.map((one) => [one, binary.subarray(lit, (lit += sources[one.mesh]!.swatch.length * step))]));
  const counts = kinds.map(() => Array.from({ length: SLOTS }, (): [number, number, number] => [0, 0, 0]));
  // The mess first: then the days are two stretches of one mesh.
  for (const one of [...info.instances].sort((a, b) => Number(b.role === "after") - Number(a.role === "after"))) {
    const { mesh, name, kind, role, matrix, move } = one;
    await breathe();
    const source = sources[mesh]!, count = source.swatch.length, light = lights.get(one)!;
    const home = kinds[kind]!;
    if (role === "leaf" && move) {
      home.leaves.push({ name, move, source, matrix, light, pin: new THREE.Vector3(matrix[3], matrix[7], matrix[11]) });
      continue;
    }
    const small = isSmall(name);
    for (let t = 0; t < count; t++) {
      if (unseen(light, t * step, step)) continue;
      place(source, t, matrix, ORIGIN, points);
      home.add(points, light, t * step, small, role === "after");
      counts[kind]![source.slot[t]!]![role === "after" ? 0 : 1]++;
      const batch = (batches[kind]![source.slot[t]!] ??= new Batch(LIGHTS));
      batch.reserve(1);
      batch.triangle(points, palette[source.swatch[t]!]!, light, t * step);
    }
  }
  kinds.forEach((home, i) => batches[i]!.forEach((batch, slot) => {
    home.rooms[slot] = batch.geometry();
    home.days[slot] = stretches(counts[i]![slot]!);
  }));

  const houses = addresses.flatMap((address) => {
    const kind = kinds.find(({ name }) => name === address.kind);
    return kind ? { house: new House(address, kind, materials), kind } : [];
  });
  // Doors of one kind and one paint have one shape, however many there are.
  const shapes = new Map<string, (THREE.BufferGeometry | null)[]>();
  const pieces: { house: House; name: string; part: Part; shape: (THREE.BufferGeometry | null)[]; facade: boolean }[] = [];
  for (const { house, kind } of houses) {
    await breathe();
    const { address } = house;
    const look = new Map(address.look);
    for (const { name, move, pin, source, matrix, light } of kind.leaves) {
      const key = `${kind.name} ${name} ${JSON.stringify(address.look ?? 0)}`;
      let shape = shapes.get(key);
      if (!shape) {
        const slots = Array.from({ length: SLOTS }, () => new Batch(LIGHTS)), used = new Set<number>();
        for (let t = 0; t < source.swatch.length; t++) {
          const slot = source.slot[t]! === GLASS ? GLASS : 0, swatch = source.swatch[t]!;
          place(source, t, matrix, pin, points);
          slots[slot]!.reserve(1);
          slots[slot]!.triangle(points, palette[look.get(swatch) ?? swatch]!, light, t * step);
          used.add(slot);
        }
        shapes.set(key, (shape = [0, GLASS].map((slot) => (used.has(slot) ? slots[slot]!.geometry() : null))));
      }
      const part = new Part(pin, move, "street");
      house.solid.add(part.group);
      for (const geometry of shape) if (geometry) part.measure(geometry);
      const facade = isFacade(name);
      if (facade) house.facade.push(part);
      if (name.startsWith("shutter")) house.shutters.push(part);
      house.parts.set(name, part);
      const storeys = house.grids.filter(({ info: { tall } }) => !tall || (pin.y + 0.3 >= tall[0] && pin.y + 0.3 < tall[1]));
      part.reach = /^door_street|^shutter/.test(name) ? [...storeys, street] : storeys;
      pieces.push({ house, name, part, shape, facade });
    }
  }

  const all = [...shapes.values()];
  const leaves = [0, 1].map((side) => {
    const own = all.flatMap((shape) => shape[side] ?? []);
    const corners = own.reduce((sum, geometry) => sum + geometry.getAttribute("position").count, 0);
    const batch = new THREE.BatchedMesh(Math.max(1, pieces.length), Math.max(3, corners), undefined, houseMaterial(materials, side ? "glass" : "solid", "each"));
    batch.receiveShadow = true;
    batch.frustumCulled = batch.sortObjects = false;
    batch.visible = own.length > 0;
    return batch;
  }) as [THREE.BatchedMesh, THREE.BatchedMesh];
  const ids = new Map<THREE.BufferGeometry, number>();
  for (const shape of all) shape.forEach((geometry, side) => geometry && ids.set(geometry, leaves[side]!.addGeometry(geometry)));
  const drawn = pieces.map(({ house, name, part, shape, facade }): Drawn => {
    const at = shape.map((geometry, side) => (geometry ? leaves[side]!.addInstance(ids.get(geometry)!) : -1)) as [number, number];
    part.onPlace = (matrix) => at.forEach((id, side) => id >= 0 && leaves[side]!.setMatrixAt(id, matrix));
    if (facade || shutByChance(`${house.address.key}:${name}`)) part.jump(false);
    else part.leave(1);
    return { house, at, facade };
  });
  const found = new Houses(houses.map(({ house }) => house), leaves, drawn, kinds);
  for (const house of found.all) found.dress(house);
  return found;
}
