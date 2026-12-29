import * as THREE from "three";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { ItemId } from "../items";
import type { Shapes } from "../props";
import { coloured, type Pieces } from "./pieces";

/** Outline of an enamel plate from its middle outwards, and the colour up to there. */
const PROFILE: [radius: number, height: number, colour: string][] = [[0, 0.006, "#e4e6dd"], [0.068, 0.006, "#e4e6dd"], [0.088, 0.018, "#cfd5cf"], [0.112, 0.024, "#eceee6"], [0.121, 0.026, "#2f6fa3"], [0.121, 0.02, "#2f6fa3"], [0.07, 0, "#c3cac6"]];
const SIDES = 14;
/** How large the food is on it, at most, in metres. */
const HELPING = 0.13;
/** A plate that stands somewhere in the flat, with food on it or without. */
interface Dish {
  group: THREE.Group;
  food: THREE.Mesh;
}

/** The plates that he serves: on the table and at her door. */
export class Crockery {
  private readonly dishes = new Map<string, Dish>();
  private readonly plate = plateGeometry();

  constructor(
    private readonly pieces: Pieces,
    /** The level where he serves them. */
    private readonly home: () => string,
    private readonly shapes: Shapes,
  ) {}

  /** Puts a plate somewhere, or takes it away. */
  set(name: string, at: readonly [x: number, y: number, z: number, yaw: number] | null, food: ItemId | null = null): void {
    let dish = this.dishes.get(name);
    if (!at) return void (dish && (dish.group.visible = false));
    if (!dish) this.dishes.set(name, (dish = this.make()));
    const { group, food: helping } = dish;
    this.pieces.put(group, this.home(), ...at);
    helping.visible = food !== null;
    if (food) this.help(helping, food);
  }

  /** The same plate for his hands, drawn like the rest of him. */
  carried(food: ItemId, material: THREE.Material): THREE.Group {
    const group = new THREE.Group(), helping = new THREE.Mesh(this.plate, material);
    this.help(helping, food);
    return group.add(new THREE.Mesh(this.plate, material), helping);
  }

  /** The food lies in the middle, and does not hang over the rim. */
  private help(helping: THREE.Mesh, food: ItemId): void {
    const { geometry, size } = this.shapes[food], scale = Math.min(1, HELPING / Math.max(size.x, size.z));
    helping.geometry = geometry;
    helping.scale.setScalar(scale);
    geometry.boundingBox!.getCenter(helping.position).multiplyScalar(-scale).setY(0.007 - geometry.boundingBox!.min.y * scale);
  }

  private make(): Dish {
    const group = this.pieces.add(this.plate, this.plate);
    return { group, food: group.children[1] as THREE.Mesh };
  }
}

/** Flat faces and flat colours, like everything else in the flat. */
function plateGeometry(): THREE.BufferGeometry {
  return mergeGeometries(PROFILE.slice(1).map(([radius, height, colour], i) => {
    const [inner, low] = PROFILE[i]!;
    return coloured(new THREE.LatheGeometry([new THREE.Vector2(inner, low), new THREE.Vector2(radius, height)], SIDES), colour);
  }));
}
