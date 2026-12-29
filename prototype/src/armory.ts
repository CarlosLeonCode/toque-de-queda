import * as THREE from "three";
import { Loader } from "./files";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import type { Drill } from "./drill";
import { paint } from "./father";
import { gunOf, type Loose } from "./guns";
import { ITEM_IDS, type ItemId } from "./items";
import type { Shapes } from "./props";
import { weaponOf } from "./weapons";

/** Where a hand holds each thing, in the space of that thing. */
export type Grips = Record<string, { translation: number[]; rotation: number[] }>;

/** Along or round what the parts of the guns move, as they lie in the file: the
 *  barrel towards +X, and the top towards -Z. */
const MOVES: Record<string, { turns?: THREE.Vector3; slides?: THREE.Vector3 }> = {
  revolver_crane: { turns: new THREE.Vector3(-1, 0, 0) },
  revolver_cylinder: { turns: new THREE.Vector3(1, 0, 0) },
  revolver_hammer: { turns: new THREE.Vector3(0, 1, 0) },
  pistola_slide: { slides: new THREE.Vector3(-1, 0, 0) },
  pistola_magazine: { slides: new THREE.Vector3(-0.2787, 0, 0.9604) },
  escopeta_celador_pump: { slides: new THREE.Vector3(-1, 0, 0) },
  escopeta_doble_barrels: { turns: new THREE.Vector3(0, -1, 0) },
};

interface Part {
  name: string;
  geometry: THREE.BufferGeometry;
  at: THREE.Vector3;
  parts: Part[];
}

/** A weapon as the file has it. */
interface Piece extends Part {
  /** Puts it where the grip of a hand is. */
  grip: THREE.Matrix4;
  /** Its mouth, and the part that it is on. */
  muzzle: { on: string; at: THREE.Vector3 } | null;
}

/** A weapon in one of the bodies that may hold it. */
export class Held {
  readonly group = new THREE.Group();
  private readonly moving: { node: THREE.Object3D; name: string; home: THREE.Vector3 }[] = [];
  private readonly flash: THREE.Mesh | null = null;

  constructor(readonly piece: Piece, material: THREE.Material) {
    this.group.matrixAutoUpdate = false;
    const add = (part: Part, parent: THREE.Object3D) => {
      const mesh = new THREE.Mesh(part.geometry, material);
      mesh.name = part.name;
      parent.add(mesh);
      if (part !== piece) {
        mesh.position.copy(part.at);
        this.moving.push({ node: mesh, name: part.name, home: part.at });
      }
      for (const child of part.parts) add(child, mesh);
      if (piece.muzzle?.on !== part.name) return;
      const flash = spark();
      flash.position.copy(piece.muzzle.at);
      mesh.add(flash);
      Object.assign(this, { flash });
    };
    add(piece, this.group);
    this.group.traverse((part) => {
      part.frustumCulled = false;
      if (part === this.flash) return;
      part.receiveShadow = true;
      part.renderOrder = -1;
    });
  }

  /** @param size from 0 to 1, while it comes out
   *  @param droops radians that the barrel goes down, round the hand */
  pose(drill: Drill, size: number, droops = 0): void {
    const { grip } = this.piece;
    this.group.visible = size > 0.2;
    this.group.matrix.makeScale(size, size, size);
    if (droops) this.group.matrix.multiply(TURNED.makeRotationAxis(ACROSS.set(0, -1, 0).transformDirection(grip), droops));
    this.group.matrix.multiply(grip);
    if (!this.moving.length) return;
    for (const { node, name, home } of this.moving) {
      const { turns, slides } = MOVES[name]!, open = drill.open(name);
      if (turns) node.quaternion.setFromAxisAngle(turns, THREE.MathUtils.degToRad(open));
      if (slides) node.position.copy(home).addScaledVector(slides, open);
      if (name === "pistola_magazine") node.visible = !drill.empty;
    }
    const { flash } = this;
    if (!flash) return;
    if (drill.flash > 0 && !flash.visible) flash.rotation.x = Math.random() * 3;
    flash.visible = drill.flash > 0;
    flash.scale.setScalar(drill.gun?.both ? 1.5 : 1);
  }
}

/** What the left fingers bring to a gun, at the place of a hand that has them. */
export class Fingers {
  private readonly things = new Map<Loose, THREE.Mesh>();

  constructor(armory: Armory, place: THREE.Object3D, material: THREE.Material) {
    const grips = (place.userData.grips ?? {}) as Grips;
    for (const [name, geometry] of armory.loose) {
      if (!grips[name]) continue;
      const mesh = new THREE.Mesh(geometry, material);
      mesh.matrixAutoUpdate = mesh.frustumCulled = mesh.visible = false;
      mesh.renderOrder = -1;
      mesh.matrix.copy(inverse(grips[name]));
      place.add(mesh);
      this.things.set(name, mesh);
    }
  }

  show(thing: Loose | null): void {
    for (const [name, mesh] of this.things) mesh.visible = name === thing;
  }
}

/** The weapons in the hand. The first ones are among the other things and the
 *  father knows how he holds them; the later ones bring their own grips. */
export class Armory {
  readonly loose = new Map<Loose, THREE.BufferGeometry>();
  private readonly pieces = new Map<ItemId, Piece>();
  private readonly made = new Map<THREE.Material, Map<ItemId, Held>>();

  constructor(shapes: Shapes, grips: Grips) {
    for (const id of ITEM_IDS) {
      const grip = grips[id] ?? UPRIGHT[id];
      if (weaponOf(id) && grip) this.pieces.set(id, { name: id, geometry: shapes[id].geometry, at: new THREE.Vector3(), parts: [], grip: inverse(grip), muzzle: null });
    }
  }

  shape(id: ItemId): THREE.BufferGeometry | null {
    return this.pieces.get(id)?.geometry ?? null;
  }

  /** The one for whoever is drawn with that material. */
  hold(id: ItemId | null, material: THREE.Material): Held | null {
    const piece = id && this.pieces.get(id);
    if (!piece) return null;
    let mine = this.made.get(material);
    if (!mine) this.made.set(material, (mine = new Map()));
    let held = mine.get(id);
    if (!held) mine.set(id, (held = new Held(piece, material)));
    return held;
  }

  async load(): Promise<void> {
    const { scene } = await new Loader().bring("armas");
    const palettes = new Set<THREE.Texture>();
    scene.traverse((node) => {
      if (!(node instanceof THREE.Mesh)) return;
      const { map } = node.material as THREE.MeshStandardMaterial;
      palettes.add(map!);
      paint(node.geometry, map!);
    });
    for (const palette of palettes) palette.dispose();
    for (const id of ITEM_IDS) {
      const node = (weaponOf(id) || gunOf(id)) && scene.getObjectByName(id);
      const grip = node && (node.getObjectByName(`${id}_fist_r`) ?? node.getObjectByName(`${id}_grip_r`));
      if (!node || !grip) continue;
      grip.updateMatrix();
      const muzzle = gunOf(id) && node.getObjectByName(`${id}_muzzle`);
      this.pieces.set(id, { ...gather(node), grip: grip.matrix.clone().invert(), muzzle: muzzle ? { on: muzzle.parent!.name, at: muzzle.position.clone() } : null });
    }
    for (const name of ["bala_suelta", "cartucho_suelto", "pistola_magazine"] as const) {
      const node = scene.getObjectByName(name);
      if (node instanceof THREE.Mesh) this.loose.set(name, node.geometry);
    }
    this.made.clear();
  }
}

/** One draw for all that never moves by itself, and one for each part that does. */
function gather(node: THREE.Object3D): Part {
  const still: THREE.BufferGeometry[] = [], parts: Part[] = [];
  if (node instanceof THREE.Mesh) still.push(node.geometry);
  for (const child of node.children) {
    if (!(child instanceof THREE.Mesh)) continue;
    if (MOVES[child.name]) parts.push(gather(child));
    else still.push(child.geometry.clone().translate(child.position.x, child.position.y, child.position.z));
  }
  return { name: node.name, geometry: still.length > 1 ? mergeGeometries(still) : still[0]!, at: node.position.clone(), parts };
}

/** By the neck, or round the middle: things that stand and that nobody made to be held. */
const UPRIGHT: Partial<Grips> = {
  botella: { translation: [0, 0.19, 0], rotation: [0, 0, -Math.SQRT1_2, Math.SQRT1_2] },
  lata_vacia: { translation: [0, 0.1, 0], rotation: [0, 0, -Math.SQRT1_2, Math.SQRT1_2] },
};

const TURNED = new THREE.Matrix4(), ACROSS = new THREE.Vector3();
const ONE = new THREE.Vector3(1, 1, 1);
const inverse = ({ translation, rotation }: Grips[string]) => new THREE.Matrix4().compose(new THREE.Vector3(...translation), new THREE.Quaternion(...rotation), ONE).invert();

/** The fire of a shot, out of sight. */
export function spark(): THREE.Mesh {
  const flash = new THREE.Mesh(FLASH.geometry, FLASH.material);
  flash.visible = false;
  return flash;
}

/** Fire before the mouth: three blades along it, and a star across. */
const FLASH = (() => {
  const blades: THREE.BufferGeometry[] = [];
  for (let i = 0; i < 3; i++) blades.push(new THREE.CircleGeometry(0.5, 4).scale(0.26, 0.07, 1).translate(0.12, 0, 0).rotateX((i * Math.PI) / 3));
  const star = new THREE.Shape();
  for (let i = 0; i < 12; i++) {
    const far = i % 2 ? 0.022 : i % 4 ? 0.05 : 0.085, angle = (i * Math.PI) / 6;
    if (i) star.lineTo(Math.cos(angle) * far, Math.sin(angle) * far);
    else star.moveTo(far, 0);
  }
  blades.push(new THREE.ShapeGeometry(star.closePath()).rotateY(Math.PI / 2).translate(0.03, 0, 0));
  const material = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffb347").multiplyScalar(1.8), side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending });
  return { geometry: mergeGeometries(blades), material };
})();
