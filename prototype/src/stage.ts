import * as THREE from "three";
import { type Climate, Rooms, Sky } from "./climate";
import { type Ground, under, type WalkGrid } from "./ground";
import { type Level, loadLevel } from "./level";
import { LEVELS } from "./levels";
import type { Materials } from "./materials";
import { Obstacles } from "./obstacles";
import { Sirens } from "./sirens";

/** What is drawn first hides the rest cheaply: where one is, then what one
 *  sees from there, the sky, and glass over everything. */
const ORDER = { here: 0, there: 10, sky: 20, glass: 30 };

/** What covers him no higher than this above his chest is a roof, unless his level says otherwise. */
const ROOF = 5;
const UP = new THREE.Vector3(0, 1, 0);
const AROUND = [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1]] as const;

/** Whether two levels belong to the same part of the city. */
const together = (one: string, other: string) => LEVELS[one]!.district === LEVELS[other]!.district;

const frame = () => new Promise(requestAnimationFrame);

/** Every level that is loaded, in one space. It knows which of them somebody is
 *  in, which can be seen, and what holds him up. */
export class Stage {
  /** Where the player is. */
  level!: Level;
  climate!: Climate;
  readonly obstacles = new Obstacles();
  readonly sky: Sky;
  readonly rooms: Rooms;
  private readonly sirens = new Sirens();
  private readonly levels = new Map<string, Level>();
  private readonly loading = new Map<string, Promise<Level>>();
  /** Levels whose shadows are out of date. */
  private readonly due = new Set<string>();
  private readonly views = new THREE.Group();
  private footing!: WalkGrid;
  /** Day 23 has become Day 0, or the other way round: things may stand where he is. */
  onDay: () => void = () => {};
  /** A level is there, but nobody has seen it yet. */
  onOpen: (level: Level) => void = () => {};
  private readonly ears = new THREE.Vector3();

  constructor(
    private readonly scene: THREE.Scene,
    private readonly camera: THREE.Camera,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly materials: Materials,
  ) {
    this.sky = new Sky(materials, (name) => this.redraw(name));
    this.rooms = new Rooms(materials);
    for (const { lights, view, sun } of [this.sky, this.rooms]) {
      sun.shadow.autoUpdate = false;
      scene.add(lights);
      this.views.add(view);
    }
    this.views.renderOrder = ORDER.sky;
    scene.add(this.views);
    scene.fog = this.sky.weather.fog;
  }

  /** What is still to be loaded of the part of the city that a level belongs to. */
  missing(name = this.level.name): string[] {
    return Object.keys(LEVELS).filter((other) => together(name, other) && !this.levels.has(other));
  }

  /** Whether there is nothing left to load around him. */
  get whole(): boolean {
    return !this.missing().length;
  }

  get all(): Iterable<Level> {
    return this.levels.values();
  }

  get(name: string): Level | undefined {
    return this.levels.get(name);
  }

  climateOf(name: string): Climate {
    return LEVELS[name]!.light === "sky" ? this.sky : this.rooms;
  }

  /** @param patient while somebody plays: in small pieces, a little per frame */
  open(name: string, patient = false, onProgress?: (share: number) => void): Promise<Level> {
    let level = this.loading.get(name);
    if (!level) {
      level = this.bring(name, patient, onProgress);
      this.loading.set(name, level);
      level.catch(() => this.loading.delete(name)); // so that it can be tried again
    }
    return level;
  }

  /** The storey or flight under some feet; between two levels, the last one. */
  ground(x: number, y: number, z: number): Ground {
    let found: WalkGrid | null = null, least = Infinity;
    for (const level of this.levels.values()) {
      const grid = under(level.grids, x, y, z);
      const gap = grid ? Math.abs(grid.floor(x, z) - y) : Infinity;
      if (gap < least) [found, least] = [grid, gap];
    }
    if (found) this.footing = found;
    return this.footing;
  }

  /** The name of the level that answers for a spot. */
  at(x: number, z: number): string {
    for (const [name, level] of this.levels) if (level.grids.some((grid) => grid.owns(x, z))) return name;
    return this.level.name;
  }

  /** How much of the sky a roof takes from a spot, from 0 to 1: looks up from
   *  it, and from around it as far as no wall is in between. */
  shelter({ x, y, z }: THREE.Vector3): number {
    const { obstacles, ears } = this;
    ears.set(x, y + 1.2, z);
    const { height, roof = ROOF } = LEVELS[this.at(x, z)]!;
    const high = Math.min(roof, height[1] - ears.y - 0.1);
    let spots = 0, covered = 0;
    for (const [dx, dz] of AROUND) {
      if (!obstacles.sees(ears, x + dx, ears.y, z + dz, undefined, 0)) continue;
      spots++;
      ears.x += dx;
      ears.z += dz;
      if (obstacles.reach(ears, UP, high, 0.02) < high) covered++;
      ears.x = x;
      ears.z = z;
    }
    return spots ? covered / spots : 1;
  }

  /** Moves with the player, and draws only what his camera can see. */
  follow({ x, z }: THREE.Vector3): void {
    this.dawn();
    this.enter(this.at(x, z));
    const eye = this.camera.position;
    const here = this.at(eye.x, eye.z);
    if (this.climate === this.sky && this.sky.weather.along(eye)) this.redraw(this.level.name);
    const looksOut = this.levels.get(here)?.looksOut(eye) ?? true;
    for (const [name, level] of this.levels) {
      const own = name === here, near = together(name, here), open = looksOut && near, { shows } = LEVELS[name]!;
      level.solid.visible = level.glass.visible = own || open;
      level.solid.renderOrder = own ? ORDER.here : ORDER.there;
      level.show(eye, own ? undefined : shows);
      if (own || open) level.houses?.follow(eye);
      if (near || this.climateOf(name) !== this.climateOf(here)) this.climateOf(name).view.visible = own || (open && !shows);
    }
    this.shadows();
  }

  update(dt: number, time: number, camera: THREE.PerspectiveCamera, pixels: number): void {
    this.sky.update(dt, time, camera, pixels);
    this.rooms.night = this.sky.weather.darkness;
    this.rooms.update(dt, time);
    this.sirens.update(time);
  }

  /** Something that casts a shadow has moved. */
  redraw(name: string): void {
    this.due.add(name);
  }

  /** Every level looks like the day that the sky has. */
  private dawn(): void {
    const { name: day } = this.sky.weather;
    const late = [...this.levels.values()].filter((level) => level.day !== day);
    if (!late.length) return;
    this.materials.air.uNoon.value = day === "dia0" ? 1 : 0;
    for (const level of late) {
      level.dawn(day);
      this.redraw(level.name);
    }
    this.onDay();
  }

  private enter(name: string): void {
    if (this.level?.name === name) return;
    this.level = this.levels.get(name)!;
    this.climate = this.climateOf(name);
    if (this.climate === this.sky) this.sky.enter(this.level);
  }

  /** One level's shadows per frame, and only while all of it is drawn: what
   *  belongs to the other must not be in them. */
  private shadows(): void {
    for (const name of this.due) {
      if (!this.levels.get(name)?.whole) continue;
      for (const [other, { casters }] of this.levels) for (const caster of casters) caster.castShadow = other === name;
      this.climateOf(name).sun.shadow.needsUpdate = true;
      this.renderer.shadowMap.needsUpdate = true;
      this.due.delete(name);
      return;
    }
  }

  private async bring(name: string, patient: boolean, onProgress?: (share: number) => void): Promise<Level> {
    const { scene, renderer, camera } = this;
    const level = await loadLevel(name, this.materials, patient, onProgress);
    const climate = this.climateOf(name);
    level.glass.renderOrder = ORDER.glass;
    this.sirens.add(level);
    climate.open(level);
    this.onOpen(level);
    const all = new THREE.Group().add(level.solid, level.glass);
    await renderer.compileAsync(all, camera, scene);
    await renderer.compileAsync(climate.view, camera, scene);
    if (patient) await this.reveal([level.solid, level.glass]);
    else scene.add(level.solid, level.glass);
    this.levels.set(name, level);
    this.obstacles.levels.push(level.cubes);
    if (level.houses) this.obstacles.levels.push(level.houses);
    if (!this.level) this.enter(name);
    this.join();
    if (!this.missing("tower").length) this.rooms.unveil();
    this.redraw(name);
    return level;
  }

  /** Every door stands in the way of all storeys around it, on both sides of
   *  the border between two levels. Until both are there nobody crosses it. */
  private join(): void {
    const doors = [...this.levels.values()].flatMap(({ gates }) => [...gates]);
    for (const { name, grids, border } of this.levels.values()) {
      for (const grid of grids) {
        grid.gates.length = 0;
        if (border && this.missing(name).length) grid.gates.push(border);
        for (const [{ pin, reach }, gate] of doors) {
          if (reach ? reach.includes(grid) : grid.owns(pin.x, pin.z, 1.2) && Math.abs(grid.floor(pin.x, pin.z) - pin.y) < 1) grid.gates.push(gate);
        }
      }
    }
  }

  /** Hands the shapes to the graphics card one by one: all of them in the same
   *  frame would make it stumble. */
  private async reveal(groups: THREE.Group[]): Promise<void> {
    for (const group of groups) {
      const pieces = [...group.children];
      group.clear();
      this.scene.add(group);
      for (const piece of pieces) {
        group.add(piece);
        piece.traverse((mesh) => (mesh.frustumCulled = false));
        await frame();
        await frame();
        piece.traverse((mesh) => (mesh.frustumCulled = true));
      }
    }
  }
}
