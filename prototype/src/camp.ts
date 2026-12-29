import * as THREE from "three";
import type { WalkGrid } from "./ground";
import { crowd, HAUNTS, sheltered } from "./haunts";
import type { Gate } from "./hinge";
import type { Mould } from "./husk";
import { type Call, Infected, type World } from "./infected";
import type { Level } from "./level";
import { LEVELS } from "./levels";
import type { Materials } from "./materials";
import { Errands } from "./paths";
import { footing, Lattice } from "./routes";
import { sees, type Showing } from "./senses";
import { Shades } from "./shades";

/** Radius of a body: the player stops this far plus his own from its middle. */
const GIRTH = 0.2;
/** Metres between two places asked for along a straight way, and room on it. */
const PROBE = 0.12, SLIM = 0.27;
/** Metres from the end of a level where they turn back. */
const EDGE = 0.4;

/** What the infected of any zone are made with, and whom they answer to. */
export interface Outfit {
  renderer: THREE.WebGLRenderer;
  scene: THREE.Scene;
  camera: THREE.Camera;
  materials: Materials;
  clips: THREE.AnimationClip[];
  showing: Showing;
  mould(file: string): Promise<Mould>;
  /** Whether one of them is there today. */
  stays(who: string): boolean;
  /** Between two pieces of work: somebody is playing already. */
  breathe(): Promise<void>;
  seize(who: Infected): void;
  cry(cry: Call, who: Infected): void;
}

/** The infected of one zone, and what they know of it. They are made when he comes
 *  to that part of the city, and nothing is left of them when he goes. */
export class Camp {
  private readonly group = new THREE.Group();
  private readonly gate: Gate = {
    alive: true,
    distance: (x, z) => {
      let least = Infinity;
      if (this.world.shy) return least;
      for (const { position, lying } of this.all) if (!lying) least = Math.min(least, Math.hypot(position.x - x, position.z - z) - GIRTH);
      return least;
    },
  };

  private constructor(
    readonly level: Level,
    private readonly grid: WalkGrid,
    readonly world: World,
    readonly all: readonly Infected[],
    readonly shades: Shades,
  ) {
    this.group.add(shades.mesh, ...all.map(({ group }) => group));
  }

  /** Makes them, a little per frame. */
  static async pitch(level: Level, { renderer, scene, camera, materials, clips, showing, mould, stays, breathe, seize, cry }: Outfit): Promise<Camp> {
    const [own] = level.grids, all: Infected[] = [];
    const grid = own!.on("dia23"); // he may be on Day 0 while they come
    const haunt = HAUNTS[level.name]!, wide = haunt.within ?? ((x: number, z: number) => own!.owns(x, z, -EDGE));
    const within = (x: number, z: number) => wide(x, z) && !sheltered(haunt, x, z);
    const room = (x: number, z: number) => grid.lasting(x, z);
    const floor = (x: number, z: number) => footing(grid, x, z);
    const lattice = new Lattice(grid, { road: 1.1, within });
    const world: World = {
      player: { x: 0, y: 0, z: 0 },
      eyes: new THREE.Vector3(),
      all,
      floor,
      room,
      within,
      open: (ax, az, bx, bz) => {
        const far = Math.hypot(bx - ax, bz - az), steps = Math.ceil(far / PROBE);
        for (let i = 1; i <= steps; i++) {
          const x = ax + ((bx - ax) * i) / steps, z = az + ((bz - az) * i) / steps;
          // Its first step may lead away from a wall that it touches.
          if (!within(x, z) || (i > 2 && room(x, z) < SLIM)) return false;
        }
        return true;
      },
      sees: (who) => sees(who.mouth, who.heading, who.keen, showing),
      errands: new Errands(lattice),
      mercy: false,
      shy: false,
      seize,
      cry,
    };
    const [x, , z] = level.marks[LEVELS[level.name]!.start]!;
    for (const who of crowd(level.name, level.marks, [x, z], (spot) => lattice.free(spot))) {
      if (!stays(who.id)) continue;
      all.push(new Infected(who, await mould(who.file), clips.filter(({ name }) => name !== "pregon" || who.calls), materials));
      await breathe();
    }
    const camp = new Camp(level, own!, world, all, new Shades(all, materials.air, floor));
    await renderer.compileAsync(camp.group, camera, scene);
    await camp.shades.prepare(renderer);
    return camp;
  }

  /** They are there. Asked in every frame: a level that has just been loaded has
   *  all the gates of the others put up again. */
  stand(): void {
    const { grid: { gates }, gate, group, level } = this;
    if (!gates.includes(gate)) gates.push(gate);
    if (group.parent !== level.solid) level.solid.add(group);
  }

  /** Nobody is there, as on Day 0. */
  hide(): void {
    const { grid: { gates }, gate, group } = this, at = gates.indexOf(gate);
    if (at >= 0) gates.splice(at, 1);
    group.removeFromParent();
  }

  /** For good. */
  leave(): void {
    this.hide();
    this.shades.dispose();
    for (const infected of this.all) infected.dispose();
  }
}
