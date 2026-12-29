import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { Mark } from "../levels";
import { coloured, type Pieces } from "./pieces";
import type { StoryState } from "./state";

/** Day 24: he lies wrapped in his blanket under the coats, is carried in both arms,
 *  and gets a grave in the corner of the cemetery, with the gardener's shovel. */
export const DOG_DAY = 24, BURIED = "perro_enterrado";
/** At home, under the coats. */
export const BUNDLE = { level: "tower", x: 4.9, y: 11.846, z: 24.72, yaw: 0.06 } as const;
/** The level of his grave, and the mark where the ground is free. */
export const YARD = "cementerio", GRAVE = "tumba_perro";
/** Against the outer wall of the gardener's hut, in sight of the corner. */
export const SHOVEL = { x: -40.06, y: 0.15, z: 1075.6, yaw: -Math.PI / 2 } as const;

const DEEP = ["#3b2114", "#452717"], SOIL = ["#6b3f24", "#4c2b1a", "#6b3f24", "#5d3620"], BLANKET = ["#b5472f", "#e8dcc0", "#2f5e6b", "#e8dcc0"], ROPE = "#c9a36a";

/** The things of that day, wherever they are. */
export class Dog {
  private readonly bundle: THREE.Group;
  private readonly grave: THREE.Group;
  private readonly shovel: THREE.Group;
  /** The ground that he opens, stroke by stroke. */
  private readonly open: THREE.Group;
  readonly shapes = { dog: bundle(), shovel: shovel() };
  private yard: readonly [x: number, y: number, z: number, yaw: number] | null = null;

  constructor(private readonly pieces: Pieces) {
    this.bundle = pieces.add(this.shapes.dog);
    this.grave = pieces.add(grave());
    this.shovel = pieces.add(this.shapes.shovel);
    this.open = pieces.add(turned());
  }

  /** Where he is dug, once the cemetery is there. */
  settle([x, , z, yaw]: Mark): THREE.Vector3 {
    this.yard = [x, 0.15, z, yaw];
    return new THREE.Vector3(x, 0.35, z);
  }

  /** @param share how much of the hole is dug, or null when there is none */
  dig(share: number | null): void {
    const { open, yard, pieces } = this;
    open.visible = false;
    if (!share || !yard) return;
    pieces.put(open, YARD, ...yard);
    open.scale.set(0.45 + 0.55 * share, share, 0.45 + 0.55 * share);
  }

  /** @param holds the shovel is in his hands */
  show({ day, dog, flags }: StoryState, holds: boolean): void {
    const { bundle, grave, shovel, yard, pieces } = this, buried = flags.includes(BURIED);
    const at = buried || day < DOG_DAY || dog === "arms" ? null : dog === "home" ? BUNDLE : dog;
    if (at) pieces.put(bundle, at.level, at.x, at.y, at.z, at.yaw);
    else bundle.visible = false;
    if (yard && buried) pieces.put(grave, YARD, ...yard);
    else grave.visible = false;
    if (yard && !holds) pieces.put(shovel, YARD, SHOVEL.x, SHOVEL.y, SHOVEL.z, SHOVEL.yaw);
    else shovel.visible = false;
    shovel.rotation.x = -LEANS;
    shovel.rotation.order = "YXZ";
  }
}

/** Radians that it leans against the wall. */
const LEANS = 0.17;

/** A blanket with stripes around something that sleeps, tied twice. */
function bundle(): THREE.BufferGeometry {
  const bands = 10, body = new THREE.SphereGeometry(1, 11, bands).rotateX(Math.PI / 2), at = body.getAttribute("position");
  for (let i = 0; i < at.count; i++) {
    const x = at.getX(i), y = at.getY(i), z = at.getZ(i);
    // Flat underneath, thicker at the shoulders, and a little crooked.
    at.setXYZ(i, x * (0.15 + 0.03 * z) + 0.025 * Math.sin(z * 3), Math.max(0, y * (0.12 + 0.03 * z) + 0.085), z * 0.36);
  }
  const ties = [-0.15, 0.14].map((z) => {
    const tie = new THREE.TorusGeometry(1, 0.075, 4, 12);
    tie.scale(0.142 + 0.03 * (z / 0.36), 0.118 + 0.03 * (z / 0.36), 0.13);
    tie.translate(0.025 * Math.sin((z / 0.36) * 3), 0.085, z);
    return coloured(tie, ROPE);
  });
  return mergeGeometries([coloured(body, (_x, _y, z) => BLANKET[Math.floor((Math.acos(z / 0.36) / Math.PI) * bands) % BLANKET.length]!), ...ties]);
}

/** Bare earth where the grass was, and what came out of it in a heap to the side. */
function turned(): THREE.BufferGeometry {
  const lump = (wide: number, tall: number, long: number, x: number) => {
    const heap = new THREE.SphereGeometry(1, 10, 5, 0, Math.PI * 2, 0, Math.PI / 2), at = heap.getAttribute("position");
    for (let i = 0; i < at.count; i++) {
      const u = at.getX(i), v = at.getY(i), w = at.getZ(i), rough = 1 + 0.12 * Math.sin(u * 8 + w * 6) * Math.cos(w * 9);
      at.setXYZ(i, u * wide * rough + x, v * tall * rough - 0.01, w * long * rough);
    }
    return coloured(heap, (a, _b, c) => (tall < 0.05 ? DEEP : SOIL)[Math.abs(Math.floor(a * 23 + c * 17)) % 2]!);
  };
  return mergeGeometries([lump(0.3, 0.03, 0.5, 0), lump(0.2, 0.15, 0.34, 0.55)]);
}

/** A tool like the others of that place, its edge at the bottom. */
function shovel(): THREE.BufferGeometry {
  const shaft = new THREE.CylinderGeometry(0.018, 0.018, 1.06, 6).translate(0, 0.79, 0), grip = new THREE.CylinderGeometry(0.018, 0.018, 0.13, 6).rotateZ(Math.PI / 2).translate(0, 1.32, 0);
  const blade = new THREE.BoxGeometry(0.21, 0.3, 0.03), at = blade.getAttribute("position");
  for (let i = 0; i < at.count; i++) if (at.getY(i) < 0) at.setX(i, at.getX(i) * 0.62);
  return mergeGeometries([coloured(shaft, "#b58b58"), coloured(grip, "#8d693f"), coloured(blade.translate(0, 0.15, 0), "#8b9299")]);
}

/** Turned earth, a cross of two boards tied together, and stones around it. */
function grave(): THREE.BufferGeometry {
  const mound = new THREE.SphereGeometry(1, 12, 7, 0, Math.PI * 2, 0, Math.PI / 2), at = mound.getAttribute("position");
  for (let i = 0; i < at.count; i++) {
    const x = at.getX(i), y = at.getY(i), z = at.getZ(i), rough = 1 + 0.09 * Math.sin(x * 9 + z * 5) * Math.cos(z * 11);
    at.setXYZ(i, x * 0.36 * rough, y * 0.19 * rough - 0.02, z * 0.58 * rough);
  }
  const board = (width: number, height: number, y: number, turn: number, z: number, colour: string) => coloured(new THREE.BoxGeometry(width, height, 0.028).rotateZ(turn).translate(0, y, z), colour);
  const stones = Array.from({ length: 9 }, (_, i) => {
    const way = (i / 9) * Math.PI * 2 + 0.2, stone = new THREE.IcosahedronGeometry(0.056 + 0.016 * Math.sin(i * 5), 0).scale(1.2, 0.75, 1).rotateY(i);
    return coloured(stone.translate(Math.sin(way) * 0.42, 0.02, Math.cos(way) * 0.66), ["#a79f92", "#c2baab", "#857d72"][i % 3]!);
  });
  return mergeGeometries([
    coloured(mound, (x, _y, z) => SOIL[Math.abs(Math.floor(x * 23 + z * 17)) % SOIL.length]!),
    board(0.07, 0.66, 0.31, 0.05, -0.55, "#b58b58"), board(0.38, 0.075, 0.44, -0.06, -0.522, "#8d693f"),
    coloured(new THREE.BoxGeometry(0.1, 0.1, 0.075).rotateZ(0.8).translate(0, 0.44, -0.536), "#b99e78"),
    ...stones,
  ]);
}
