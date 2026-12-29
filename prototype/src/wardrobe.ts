import * as THREE from "three";
import { Loader } from "./files";
import { type Bag, type Father, paint } from "./father";
import type { ItemId } from "./items";

/** How each garment is called once he has it on. */
const FITTED: Partial<Record<ItemId, string>> = {
  ruana_doblada: "ruana",
  sombrero_suelto: "sombrero_vueltiao",
  carriel_suelto: "carriel",
  alpargatas_par: "alpargatas",
  camiseta_doblada: "camiseta_amarilla",
};
/** Straps of the backpacks that go over a ruana. */
const STRAPS: Partial<Record<Bag, string>> = { carga_morral_chico: "tirantes_ruana_chico", carga_morral_grande: "tirantes_ruana" };

/** Triangles of the father's body that a garment takes the place of. */
interface Rule {
  bones: number[];
  colours: number[] | null;
}

/** The clothes on the father, seen from outside. They come with the first one
 *  that he puts on, and move with his bones. */
export class Wardrobe {
  private readonly hides = new Map<string, Uint8Array>();
  private readonly whole: THREE.BufferAttribute;
  private readonly left: THREE.BufferAttribute;
  private wanted: { names: string[]; bag: Bag } | null = null;
  private loading: Promise<void> | null = null;
  private ready = false;

  constructor(private readonly father: Father) {
    const { geometry } = father.body;
    this.whole = geometry.index!;
    this.left = this.whole.clone();
  }

  /** Dresses him in this and in nothing else, as soon as it is there. */
  dress(worn: Iterable<ItemId>, bag: Bag): void {
    const names = [...worn].flatMap((id) => FITTED[id] ?? []);
    if (names.includes("ruana") && STRAPS[bag]) names.push(STRAPS[bag]);
    this.wanted = { names, bag };
    if (this.ready || !names.length) return this.change();
    this.father.carry(bag);
    this.loading ??= this.load().catch((error: unknown) => {
      console.warn("No clothes for him", error);
      this.loading = null;
    });
  }

  private async load(): Promise<void> {
    const gltf = await new Loader().bring("ropa");
    const palettes = new Set<THREE.Texture>();
    for (const mesh of [...gltf.scene.children] as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>[]) {
      const { hide } = mesh.userData as { hide?: Rule };
      paint(mesh.geometry, mesh.material.map!);
      palettes.add(mesh.material.map!);
      if (hide) this.hides.set(mesh.name, covered(this.father.body.geometry, this.whole, hide));
      this.sew(mesh.name, mesh.geometry);
    }
    for (const palette of palettes) palette.dispose();
    this.ready = true;
    this.change();
  }

  /** Onto his bones, and onto those of everything that is drawn after him. */
  private sew(name: string, geometry: THREE.BufferGeometry): void {
    const { body, parts, copies } = this.father;
    const fit = (model: THREE.SkinnedMesh) => {
      const mesh = new THREE.SkinnedMesh(geometry, model.material);
      mesh.name = name;
      mesh.bind(body.skeleton, body.bindMatrix);
      mesh.renderOrder = model.renderOrder;
      mesh.receiveShadow = model.receiveShadow;
      mesh.frustumCulled = mesh.visible = false;
      model.parent!.add(mesh);
      return mesh;
    };
    parts.push(fit(body));
    for (const copy of copies) fit(copy.children[0] as THREE.SkinnedMesh);
  }

  private change(): void {
    const { father, wanted, whole, left } = this;
    const { names, bag } = wanted!;
    father.worn.clear();
    for (const name of names) father.worn.add(name);
    father.carry(bag);

    const hides = names.flatMap((name) => this.hides.get(name) ?? []);
    let count = 0;
    for (let at = 0; at < whole.count; at += 3) {
      if (hides.some((hidden) => hidden[at / 3])) continue;
      for (let i = 0; i < 3; i++) left.setX(count++, whole.getX(at + i));
    }
    left.needsUpdate = true;
    const { geometry } = father.body;
    geometry.setIndex(hides.length ? left : whole);
    geometry.setDrawRange(0, hides.length ? count : Infinity);
  }
}

/** A triangle belongs to the bone that weighs most on its corners. */
function covered(geometry: THREE.BufferGeometry, index: THREE.BufferAttribute, { bones, colours }: Rule): Uint8Array {
  const joints = geometry.getAttribute("skinIndex"), shares = geometry.getAttribute("skinWeight");
  const tint = geometry.getAttribute("tint").array;
  const hidden = new Uint8Array(index.count / 3), theirs = new Set(bones), painted = colours && new Set(colours);
  for (let at = 0; at < index.count; at += 3) {
    const sums = new Map<number, number>();
    for (let i = 0; i < 3; i++) {
      const corner = index.getX(at + i);
      for (let k = 0; k < 4; k++) {
        const bone = joints.getComponent(corner, k);
        sums.set(bone, (sums.get(bone) ?? 0) + shares.getComponent(corner, k));
      }
    }
    const [bone] = [...sums].reduce((most, one) => (one[1] > most[1] ? one : most));
    const first = index.getX(at) * 4;
    const colour = (tint[first]! << 16) | (tint[first + 1]! << 8) | tint[first + 2]!;
    hidden[at / 3] = Number(theirs.has(bone) && (!painted || painted.has(colour)));
  }
  return hidden;
}
