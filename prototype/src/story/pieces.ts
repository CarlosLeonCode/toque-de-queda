import * as THREE from "three";
import { airMaterial, type Materials } from "../materials";
import type { Stage } from "../stage";

/** Frames between two looks at the light where they stand: candles flicker. */
const GLANCE = 5;

const color = new THREE.Color();

/** Flat faces with the palette's kind of colours, from a shape of three.js.
 *  @param paint the colour of a face, from its middle */
export function coloured(shape: THREE.BufferGeometry, paint: string | ((x: number, y: number, z: number) => string)): THREE.BufferGeometry {
  const flat = shape.index ? shape.toNonIndexed() : shape;
  flat.deleteAttribute("uv");
  flat.computeVertexNormals();
  const at = flat.getAttribute("position"), tint = new Uint8Array(at.count * 4), hue = new THREE.Color();
  for (let i = 0; i < at.count; i += 3) {
    const middle = (axis: "getX" | "getY" | "getZ") => (at[axis](i) + at[axis](i + 1) + at[axis](i + 2)) / 3;
    const hex = hue.set(typeof paint === "string" ? paint : paint(middle("getX"), middle("getY"), middle("getZ"))).getHex();
    for (let k = i; k < i + 3; k++) tint.set([(hex >> 16) & 255, (hex >> 8) & 255, hex & 255, 255], k * 4);
  }
  flat.setAttribute("tint", new THREE.BufferAttribute(tint, 4, true));
  return flat;
}

interface Piece {
  group: THREE.Group;
  level: string;
  light: THREE.Color;
  inside: { value: number };
}

/** Small things that the story puts into a level, with the light of their place. */
export class Pieces {
  private readonly all = new Map<THREE.Object3D, Piece>();
  private frame = 0;

  constructor(
    private readonly stage: Stage,
    private readonly materials: Materials,
  ) {}

  /** Something of one or more shapes that is nowhere yet. */
  add(...shapes: THREE.BufferGeometry[]): THREE.Group {
    const light = new THREE.Color(), inside = { value: 0 }, group = new THREE.Group();
    const material = airMaterial(this.materials.air, { value: 0 }, { body: { value: light }, inside });
    material.side = THREE.DoubleSide;
    for (const shape of shapes) {
      const mesh = new THREE.Mesh(shape, material);
      mesh.receiveShadow = true;
      group.add(mesh);
    }
    group.visible = false;
    this.all.set(group, { group, level: "", light, inside });
    return group;
  }

  /** It stands there from now on, once that level is there. */
  put(group: THREE.Object3D, name: string, x: number, y: number, z: number, yaw: number): void {
    const level = this.stage.get(name), piece = this.all.get(group)!;
    group.visible = !!level;
    if (!level) return;
    level.solid.add(group);
    group.position.set(x, y, z);
    group.rotation.y = yaw;
    piece.level = name;
    const climate = this.stage.climateOf(name);
    piece.inside.value = climate.inside;
    climate.at(x, y, z, piece.light);
  }

  update(): void {
    if (this.frame++ % GLANCE) return;
    for (const { group: { visible, position: { x, y, z } }, level, light } of this.all.values()) if (visible) light.lerp(this.stage.climateOf(level).at(x, y, z, color), 0.5);
  }
}
