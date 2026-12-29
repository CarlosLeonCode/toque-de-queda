import * as THREE from "three";
import type { Materials } from "../materials";
import { airMaterial } from "../materials";

const WHITE = { value: new THREE.Color(1, 1, 1) }, SKY = { value: 0 }, DARK = { value: 0 };

/** The game's look for things that each have their own light and colour: an attribute
 *  `own` with the light at their place and how much they shine themselves, and `dye`,
 *  which multiplies their colour. Both sides of a face are drawn.
 *  @param begin what moves a vertex: it may change `transformed`
 *  @param key of the program: the same one for the same `head` and `begin` */
export function litMaterial(materials: Materials, key: string, head = "", begin = "", uniforms: Record<string, THREE.IUniform> = {}): THREE.Material {
  const material = airMaterial(materials.air, DARK, { body: WHITE, inside: SKY });
  const dress = material.onBeforeCompile;
  material.side = THREE.DoubleSide;
  material.onBeforeCompile = (shader, renderer) => {
    dress.call(material, shader, renderer);
    Object.assign(shader.uniforms, uniforms);
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\nattribute vec4 own;\nattribute vec3 dye;\n${head}`)
      .replace("vOwn = vec4( uStandLight, 0.0 );", "vOwn = own;\nvTint.rgb *= dye;")
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n${begin}`);
  };
  material.customProgramCacheKey = () => `air-lit-${key}`;
  return material;
}

/** Many of one shape, in one draw. */
export class Swarm {
  readonly mesh: THREE.InstancedMesh;
  private readonly own: THREE.InstancedBufferAttribute;
  private readonly tones: THREE.InstancedBufferAttribute;

  constructor(shape: THREE.BufferGeometry, materials: Materials, count: number) {
    const geometry = new THREE.BufferGeometry();
    for (const name of ["position", "normal", "tint"]) geometry.setAttribute(name, shape.getAttribute(name));
    geometry.setIndex(shape.index);
    geometry.setAttribute("own", (this.own = new THREE.InstancedBufferAttribute(new Float32Array(count * 4).map((_, i) => (i % 4 < 3 ? 1 : 0)), 4)));
    geometry.setAttribute("dye", (this.tones = new THREE.InstancedBufferAttribute(new Float32Array(count * 3).fill(1), 3)));
    this.mesh = new THREE.InstancedMesh(geometry, litMaterial(materials, "swarm"), count);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.receiveShadow = true;
  }

  dye(i: number, { r, g, b }: THREE.Color): void {
    this.tones.setXYZ(i, r, g, b);
    this.tones.needsUpdate = true;
  }

  /** @param glow how much it shines by itself */
  light(i: number, { r, g, b }: THREE.Color, glow = 0): void {
    this.own.setXYZW(i, r, g, b, glow);
    this.own.needsUpdate = true;
  }

  set(i: number, matrix: THREE.Matrix4): void {
    this.mesh.setMatrixAt(i, matrix);
  }

  send(): void {
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  leave(): void {
    this.mesh.removeFromParent();
    // The shape itself belongs to the file.
    for (const name of ["position", "normal", "tint"]) this.mesh.geometry.deleteAttribute(name);
    this.mesh.geometry.setIndex(null);
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}

/** Joins shapes, each in its place, for a material of `litMaterial`. Every vertex gets
 *  `more` numbers besides, for whatever moves it. */
export class Batch {
  private readonly rows: { place: number[]; normal: number[]; tint: number[]; dye: number[]; extra: number[] } = { place: [], normal: [], tint: [], dye: [], extra: [] };

  constructor(private readonly more = 0) {}

  /** How many vertices there are by now. */
  get size(): number {
    return this.rows.place.length / 3;
  }

  /** @param extra the numbers for a vertex, from where it is in its own shape */
  add(shape: THREE.BufferGeometry, matrix: THREE.Matrix4, dye = WHITE.value, extra?: (at: THREE.Vector3) => number[]): void {
    const { place, normal, tint, dye: tones, extra: extras } = this.rows, { index, attributes } = shape;
    const at = new THREE.Vector3(), turn = new THREE.Matrix3().getNormalMatrix(matrix), colors = attributes.tint!.array;
    for (let i = 0; i < (index?.count ?? attributes.position!.count); i++) {
      const v = index ? index.getX(i) : i;
      at.fromBufferAttribute(attributes.position as THREE.BufferAttribute, v);
      if (this.more) extras.push(...extra!(at));
      place.push(...at.applyMatrix4(matrix).toArray());
      normal.push(...at.fromBufferAttribute(attributes.normal as THREE.BufferAttribute, v).applyMatrix3(turn).normalize().toArray());
      tint.push(colors[v * 4]!, colors[v * 4 + 1]!, colors[v * 4 + 2]!, 255);
      tones.push(dye.r, dye.g, dye.b);
    }
  }

  finish(name = "extra"): THREE.BufferGeometry {
    const { place, normal, tint, dye, extra } = this.rows, geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(place, 3));
    geometry.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    geometry.setAttribute("tint", new THREE.BufferAttribute(new Uint8Array(tint), 4, true));
    geometry.setAttribute("dye", new THREE.Float32BufferAttribute(dye, 3));
    geometry.setAttribute("own", new THREE.Float32BufferAttribute(new Float32Array(this.size * 4).map((_, i) => (i % 4 < 3 ? 1 : 0)), 4));
    if (this.more) geometry.setAttribute(name, new THREE.Float32BufferAttribute(extra, this.more));
    geometry.computeBoundingSphere();
    return geometry;
  }
}
