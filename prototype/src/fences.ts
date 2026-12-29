import * as THREE from "three";
import type { Loader } from "./files";
import { paint } from "./father";
import type { Vehicle } from "./garage";
import type { Gate } from "./hinge";
import type { Level } from "./level";
import type { Mark } from "./levels";
import { airMaterial, type Materials } from "./materials";
import type { Stage } from "./stage";

/** Metal barriers, for levels that have no marks named valla_1, valla_2 and so on: on
 *  the ground, in the middle of each, and radians from the x axis. */
const PLACES: Record<string, readonly (readonly [x: number, y: number, z: number, yaw: number])[]> = {};
/** Metres: half its length, half its thickness, and how far off it is hit. */
const HALF = 1.15, THICK = 0.05, REACH = 0.14;
/** Radians that it goes over, seconds that it takes, and how it slides on. */
const FALL = { most: 1.47, seconds: 0.34, share: 0.75, most_slide: 8, rubs: 9, spin: 0.16 };

const TIP = new THREE.Quaternion(), UP = new THREE.Vector3(0, 1, 0), ALONG = new THREE.Vector3(1, 0, 0);

interface Fence {
  mesh: THREE.Mesh | null;
  x: number;
  y: number;
  z: number;
  yaw: number;
  /** From 0, upright, to 1, on the ground, and to which side. */
  down: number;
  falls: 1 | -1;
  hit: boolean;
  /** Metres per second that it still slides. */
  vx: number;
  vz: number;
}

/** Barriers that stop whoever walks and whatever is light, and go down before a bus.
 *  They stand again whenever the game is loaded. */
export class Fences {
  private readonly all = new Map<string, Fence[]>();
  private readonly gates = new Map<string, Gate>();

  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
    private readonly loader: Loader,
  ) {}

  /** What stands in the way in a level. */
  gate(level: string): Gate {
    let gate = this.gates.get(level);
    if (!gate) {
      gate = {
        distance: (x, z) => {
          let room = Infinity;
          for (const one of this.all.get(level) ?? []) if (!one.hit) room = Math.min(room, away(one, x, z));
          return room;
        },
      };
      this.gates.set(level, gate);
    }
    return gate;
  }

  /** @param there vehicles in that level */
  join(level: Level, there: readonly Vehicle[], places = marked(level) ?? PLACES[level.name]): void {
    if (!places || this.all.has(level.name)) return;
    const fences = places.map(([x, y, z, yaw]): Fence => ({ mesh: null, x, y, z, yaw, down: 0, falls: 1, hit: false, vx: 0, vz: 0 }));
    for (const one of fences) if (there.some((vehicle) => near(one, vehicle) < REACH)) one.hit = !!(one.down = 1);
    this.all.set(level.name, fences);
    void this.draw(level, fences).catch((error: unknown) => console.warn("No barriers", error));
  }

  private async draw(level: Level, fences: readonly Fence[]): Promise<void> {
    const gltf = await this.loader.bring("valla");
    let model: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial> | undefined;
    gltf.scene.traverse((part) => part instanceof THREE.Mesh && (model = part as typeof model));
    const { geometry, material } = model!;
    paint(geometry, material.map!);
    material.map!.dispose();
    const { x, y, z } = fences[0]!, body = { value: new THREE.Color() };
    this.stage.climateOf(level.name).at(x, y + 0.6, z, body.value);
    const own = airMaterial(this.materials.air, { value: 0 }, { body, inside: { value: 0 } });
    for (const one of fences) {
      one.mesh = new THREE.Mesh(geometry, own);
      one.mesh.receiveShadow = true;
      pose(one);
      level.solid.add(one.mesh);
      level.casters.push(one.mesh);
    }
    this.stage.redraw(level.name);
  }

  /** What a vehicle runs into goes down.
   *  @param way its velocity
   *  @returns where */
  strike(vehicle: Vehicle, way: { x: number; z: number }, dt: number): { x: number; y: number; z: number } | null {
    const fast = Math.hypot(way.x, way.z), { level, kind, motion, size } = vehicle, { breaks } = kind.build;
    if (breaks === undefined || fast < breaks) return null;
    let found: Fence | null = null;
    for (const one of this.all.get(level) ?? []) {
      if (one.hit || Math.hypot(one.x - motion.x, one.z - motion.z) > size + HALF + 1) continue;
      if (near(one, vehicle) > REACH + fast * dt * 1.5) continue;
      const side = way.x * Math.sin(one.yaw) + way.z * Math.cos(one.yaw), slides = Math.min(fast * FALL.share, FALL.most_slide) / fast;
      Object.assign(one, { hit: true, falls: side < 0 ? -1 : 1, vx: way.x * slides, vz: way.z * slides });
      found = one;
    }
    return found;
  }

  /** @param room at a spot of a level */
  update(dt: number, room: (level: string, x: number, z: number) => number): void {
    for (const [level, fences] of this.all) {
      for (const one of fences) {
        const fast = Math.hypot(one.vx, one.vz);
        if (!one.hit || (one.down === 1 && !fast)) continue;
        one.down = Math.min(1, one.down + dt / FALL.seconds);
        const left = Math.max(0, fast - FALL.rubs * dt) / (fast || 1), x = one.x + one.vx * dt, z = one.z + one.vz * dt;
        if (room(level, x, z) > 0.6) [one.x, one.z] = [x, z];
        else one.vx = one.vz = 0;
        one.vx *= left;
        one.vz *= left;
        one.yaw += one.falls * fast * FALL.spin * dt;
        pose(one);
        if (one.down === 1 && !one.vx && !one.vz) this.stage.redraw(level);
      }
    }
  }
}

/** Those that a level has marks for, or undefined. */
function marked({ marks }: Level): readonly Mark[] | undefined {
  const found = Object.keys(marks).filter((name) => /^valla_\d+$/.test(name)).map((name) => marks[name]!);
  return found.length ? found : undefined;
}

function pose({ mesh, x, y, z, yaw, down, falls }: Fence): void {
  if (!mesh) return;
  mesh.position.set(x, y + 0.05 * down, z);
  mesh.quaternion.setFromAxisAngle(UP, yaw).multiply(TIP.setFromAxisAngle(ALONG, falls * FALL.most * down * down));
}

/** Metres from a point to one of them. */
function away({ x, z, yaw }: Fence, u: number, v: number): number {
  const dx = u - x, dz = v - z, cos = Math.cos(yaw), sin = Math.sin(yaw);
  return Math.hypot(Math.max(0, Math.abs(dx * cos - dz * sin) - HALF), Math.max(0, Math.abs(dx * sin + dz * cos) - THICK));
}

/** Metres from a vehicle to the nearest part of it. */
function near({ x, z, yaw }: Fence, vehicle: Vehicle): number {
  let least = Infinity;
  for (let i = -4; i <= 4; i++) {
    const along = (i / 4) * HALF;
    least = Math.min(least, vehicle.distance(x + Math.cos(yaw) * along, z - Math.sin(yaw) * along));
  }
  return least;
}
