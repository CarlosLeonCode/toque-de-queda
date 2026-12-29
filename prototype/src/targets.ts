import * as THREE from "three";
import { type Obstacles, SLACK, type Solid } from "./obstacles";

/** Something E can act on. The point is where one looks for it. */
export interface Target extends Solid {
  x: number;
  y: number;
  z: number;
  radius: number;
  /** How far it goes on above and below that, as doors do. */
  tall?: number;
}

export interface Looker {
  camera: THREE.Camera;
  /** His own eyes: a camera behind him sees around corners, he does not. */
  eyes: THREE.Vector3;
  /** Null in first person; otherwise where his body faces. */
  facing: number | null;
}

/** First person: metres from the eyes, and radians that the aim may miss by. */
const AIM = { reach: 2.2, miss: 0.13 };
/** Third person: metres on the floor and up or down, and radians to each side of his chest. */
const BODY = { reach: 1.35, aside: 1.15, close: 0.4, tall: 2 };
/** Per metre of radius: a thing in an open cupboard goes before the cupboard's doors. */
const LARGE = { aimed: 0.12, before: 0.3 };

/** Sine of how wide anything may look: an open door at his shoulder is not
 *  what he is looking at. */
const WIDEST = 0.6;

/** No leaf reaches farther from its middle. */
const LEAF = 1.4;

const aim = new THREE.Vector3();
const from = new THREE.Vector3();

/** The one that E would act on, or null. By aim in first person, with some
 *  patience for small things; by what the father has in front in third. */
export function choose<T extends Target>(targets: Iterable<T>, looker: Looker, obstacles: Obstacles): T | null {
  const { camera, eyes, facing } = looker;
  camera.getWorldDirection(aim);
  from.setFromMatrixPosition(camera.matrixWorld);
  let best: T | null = null, least = Infinity;
  for (const target of targets) {
    const score = facing === null ? aimed(target) : before(target, eyes, facing);
    if (score >= least) continue;
    // Over the rim of whatever it lies behind, or straight at it.
    if (!obstacles.sees(eyes, target.x, target.y + target.radius * 0.5, target.z, target) && !obstacles.sees(eyes, target.x, target.y, target.z, target)) continue;
    if (!target.holds && shutIn(target, targets, eyes)) continue;
    best = target;
    least = score;
  }
  return best;
}

/** Whether a leaf stands right before a thing, in the last stretch of the sight
 *  line, which nobody asks the cubes for: a shallow cupboard is all of it. */
function shutIn({ x, y, z }: Target, targets: Iterable<Target>, eyes: THREE.Vector3): boolean {
  const dx = eyes.x - x, dy = eyes.y - y, dz = eyes.z - z;
  const length = Math.hypot(dx, dy, dz) || 1e-3;
  for (const leaf of targets) {
    if (!leaf.holds || Math.hypot(leaf.x - x, leaf.y - y, leaf.z - z) > LEAF) continue;
    for (let t = 0.05; t < Math.min(length, SLACK + 0.02); t += 0.03) if (leaf.holds(x + (dx * t) / length, y + (dy * t) / length, z + (dz * t) / length)) return true;
  }
  return false;
}

/** Where the aim passes something, no higher or lower than it goes. */
function level({ x, y, z, tall = 0 }: Target): number {
  const slope = aim.y / Math.max(1e-3, Math.hypot(aim.x, aim.z));
  return THREE.MathUtils.clamp(from.y + slope * Math.hypot(x - from.x, z - from.z), y - tall, y + tall);
}

/** Radians between the aim and the edge of something, from the camera. */
function miss(target: Target): number {
  const { x, z, radius } = target;
  const dx = x - from.x, dy = level(target) - from.y, dz = z - from.z;
  const gap = Math.hypot(dx, dy, dz) || 1e-3;
  const angle = Math.acos(THREE.MathUtils.clamp((dx * aim.x + dy * aim.y + dz * aim.z) / gap, -1, 1));
  return Math.max(0, angle - Math.asin(Math.min(WIDEST, radius / gap)));
}

const apart = (a: number, b: number) => Math.abs(Math.atan2(Math.sin(a - b), Math.cos(a - b)));

function aimed(target: Target): number {
  const gap = Math.hypot(target.x - from.x, level(target) - from.y, target.z - from.z);
  if (gap - target.radius > AIM.reach) return Infinity;
  const off = miss(target);
  return off > AIM.miss ? Infinity : off + gap * 0.02 + target.radius * LARGE.aimed;
}

function before(target: Target, eyes: THREE.Vector3, facing: number): number {
  const dx = target.x - eyes.x, dz = target.z - eyes.z;
  const away = Math.hypot(dx, dz);
  const gap = Math.max(0, away - target.radius);
  if (gap > BODY.reach || Math.abs(target.y - eyes.y) > BODY.tall) return Infinity;
  // In front of his chest, or of the camera while he stands turned away: he
  // turns round by himself when he reaches out.
  const way = Math.atan2(-dx, -dz);
  const aside = Math.min(apart(way, facing), 2 * apart(way, Math.atan2(-aim.x, -aim.z)));
  if (aside > BODY.aside && away > BODY.close) return Infinity;
  // Among several within reach, the camera says which one is meant.
  return miss(target) + aside * 0.3 + gap * 0.25 + target.radius * LARGE.before;
}
