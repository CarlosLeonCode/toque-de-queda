import * as THREE from "three";
import type { Level } from "./level";

/** Seconds of a whole turn. Every lamp throws two beams, so that one passes over a
 *  spot every three seconds: far below three flashes a second, for people with epilepsy. */
const TURN = 6;
/** Metres that the light reaches on the ground, and how high the lamp stands. */
const REACH = 11, HIGH = 2.72;
/** Half the width of a beam. */
const WIDE = 0.3;
const COLORS: [RegExp, number][] = [[/^sirena_roja/, 0xff2418], [/^sirena_ambar/, 0xff9a1c]];

/** Two beams from a turning lamp: what crosses the haze and what falls on the ground.
 *  They are only added to what is behind them, so a colour that goes to black fades. */
function beams(color: number): THREE.BufferGeometry {
  const places: number[] = [], tints: number[] = [];
  const bright = new THREE.Color(color);
  const put = (x: number, y: number, z: number, share: number) => {
    places.push(x, y, z);
    tints.push(bright.r * share, bright.g * share, bright.b * share);
  };
  const RINGS = 5, PARTS = 6;
  for (const back of [0, Math.PI]) {
    const spot = (ring: number, part: number, air: boolean) => {
      const far = 0.35 + (REACH - 0.35) * (ring / RINGS), side = (part / PARTS) * 2 - 1, turn = back + side * WIDE;
      const share = (1 - side * side) * (1 - ring / RINGS) ** 1.4 * (air ? 0.16 : 0.5);
      put(Math.sin(turn) * far, air ? HIGH - 0.07 * far : 0.035, Math.cos(turn) * far, share);
    };
    for (const air of [false, true]) {
      for (let ring = 0; ring < RINGS; ring++) {
        for (let part = 0; part < PARTS; part++) {
          for (const [r, p] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]] as const) spot(ring + r, part + p, air);
        }
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(places, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(tints, 3));
  return geometry;
}

/** The turning lights of ambulances and lorries: marks `sirena_roja_1`, `sirena_ambar_1`
 *  on the ground under each lamp. */
export class Sirens {
  private readonly heads: THREE.Mesh[] = [];
  private readonly material = new THREE.MeshBasicMaterial({ vertexColors: true, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false, side: THREE.DoubleSide, fog: false });

  add(level: Level): void {
    for (const [name, [x, y, z]] of Object.entries(level.marks)) {
      const color = COLORS.find(([pattern]) => pattern.test(name))?.[1];
      if (color === undefined) continue;
      const head = new THREE.Mesh(beams(color), this.material);
      head.position.set(x, y, z);
      level.glass.add(head);
      this.heads.push(head);
    }
  }

  update(time: number): void {
    this.heads.forEach((head, i) => (head.rotation.y = (time / TURN + i * 0.37) * Math.PI * 2));
  }
}
