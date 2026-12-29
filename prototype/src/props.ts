import * as THREE from "three";
import { Loader } from "./files";
import { mergeGeometries } from "three/examples/jsm/utils/BufferGeometryUtils.js";
import { paint } from "./father";
import { ITEM_IDS, type ItemId } from "./items";
import { airMaterial, type Materials } from "./materials";

/** The shape of one kind, as the rest of the game needs to know it. */
export interface Shape {
  /** Opaque and glass faces together, for icons and outlines. */
  geometry: THREE.BufferGeometry;
  size: THREE.Vector3;
  /** Of the ball around it. */
  radius: number;
}

export type Shapes = Record<ItemId, Shape>;
/** Opaque and glass faces of every kind. */
type Models = Record<ItemId, [THREE.BufferGeometry, THREE.BufferGeometry]>;

export interface Catalog {
  models: Models;
  shapes: Shapes;
}

const NOTHING = (() => {
  // Batches need the same instances in both materials; most things have no glass.
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(new Float32Array(9), 3));
  geometry.setAttribute("normal", new THREE.BufferAttribute(new Float32Array(9), 3));
  geometry.setAttribute("tint", new THREE.BufferAttribute(new Uint8Array(12), 4, true));
  geometry.setIndex([0, 1, 2]);
  return geometry;
})();

const GLOW = 0.3; // how much of its own colour a thing gives back when looked at
const MOST = 128; // things in one level at once; it grows by itself

/** Name of the group with all small things of a level. */
export const THINGS = "things";

/** Every thing lying around in one level, in two draws, one more for the shade under them and
 *  one for the outline of the one being looked at. */
const MODEL_ALIAS: Partial<Record<ItemId, ItemId>> = { disco_carranga: "casete_cumbia" };

export class Props {
  readonly group = new THREE.Group();
  readonly shapes: Shapes;
  private readonly batches: [THREE.BatchedMesh, THREE.BatchedMesh];
  private readonly geometries: Record<ItemId, [number, number]>;
  private readonly shade: THREE.InstancedMesh;
  private readonly outline: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly lights: THREE.Color[] = [];
  private readonly outlines = new Map<ItemId, THREE.BufferGeometry>();
  private room = MOST;
  private lit = -1;

  static async load(): Promise<Catalog> {
    const gltf = await new Loader().bring("objetos");
    const palettes = new Set<THREE.Texture>();
    const models = Object.fromEntries(
      ITEM_IDS.map((id) => {
        const node = gltf.scene.getObjectByName(MODEL_ALIAS[id] ?? id);
        if (!node) throw new Error(`No model for ${id}`);
        const faces: [THREE.BufferGeometry[], THREE.BufferGeometry[]] = [[], []];
        node.traverse((part) => {
          if (!(part instanceof THREE.Mesh)) return;
          const material = part.material as THREE.MeshStandardMaterial;
          const geometry = MODEL_ALIAS[id] ? part.geometry.clone() : part.geometry;
          if (!geometry.getAttribute("tint")) {
            paint(geometry, material.map!);
            palettes.add(material.map!);
          }
          faces[material.name.includes("glass") ? 1 : 0].push(geometry);
        });
        return [id, faces.map((list) => (list.length ? mergeGeometries(list) : NOTHING))];
      }),
    ) as Models;
    for (const palette of palettes) palette.dispose();
    const shapes = Object.fromEntries(
      ITEM_IDS.map((id) => {
        const [solid, glass] = models[id];
        const geometry = glass === NOTHING ? solid : mergeGeometries([solid, glass]);
        geometry.computeBoundingBox();
        const size = geometry.boundingBox!.getSize(new THREE.Vector3());
        return [id, { geometry, size, radius: size.length() / 2 }];
      }),
    ) as Shapes;
    return { models, shapes };
  }

  /** @param inside 1 in a building, 0 under the sky */
  constructor(
    { models, shapes }: Catalog,
    materials: Materials,
    readonly level: string,
    inside: 0 | 1,
  ) {
    const none = { value: 0 };
    const all = Object.values(models);
    this.batches = [0, 1].map((side) => {
      const corners = all.reduce((sum, faces) => sum + faces[side]!.getAttribute("position").count, 0);
      const indices = all.reduce((sum, faces) => sum + faces[side]!.index!.count, 0);
      const material = airMaterial(materials.air, none, { thing: true, glass: side === 1, inside: { value: inside } });
      // Some lids and labels were modelled facing in: from close by they show.
      material.side = THREE.DoubleSide;
      const batch = new THREE.BatchedMesh(MOST, corners, indices, material);
      // A few thousand triangles in all: sorting them out every frame costs more.
      batch.perObjectFrustumCulled = batch.sortObjects = batch.frustumCulled = false;
      batch.receiveShadow = true;
      return batch;
    }) as Props["batches"];
    this.geometries = Object.fromEntries(ITEM_IDS.map((id) => [id, models[id].map((faces, side) => this.batches[side]!.addGeometry(faces))])) as Record<ItemId, [number, number]>;
    // The material reads a colour per thing, and three only makes room for them
    // with the first one: without it, a level with nothing in it fails to draw.
    this.batches.forEach((batch, side) => {
      const first = batch.addInstance(this.geometries[ITEM_IDS[0]!][side]!);
      batch.setColorAt(first, OWN.set(1, 1, 1, 0));
      batch.deleteInstance(first);
    });
    this.shapes = shapes;

    this.shade = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), shadeMaterial(), MOST);
    this.shade.count = 0;
    this.shade.frustumCulled = false;
    this.outline = new THREE.Mesh(solidGeometry(models), outlineMaterial());
    this.outline.matrixAutoUpdate = false;
    this.outline.frustumCulled = false;
    this.outline.visible = false;
    this.group.add(...this.batches, this.shade, this.outline);
    this.group.name = THINGS;
  }

  /** What casts a shadow. */
  get caster(): THREE.Object3D {
    return this.batches[0];
  }

  /** @returns a number that stands for it until it is removed */
  add(id: ItemId, matrix: THREE.Matrix4, light: THREE.Color): number {
    const used = this.batches[0].instanceCount;
    if (used >= this.room) {
      this.room *= 2;
      for (const batch of this.batches) batch.setInstanceCount(this.room);
    }
    const [at] = this.batches.map((batch, side) => batch.addInstance(this.geometries[id][side]!)) as [number, number];
    this.lights[at] = (this.lights[at] ?? new THREE.Color()).copy(light);
    this.color(at, 0);
    this.move(at, matrix);
    return at;
  }

  move(at: number, matrix: THREE.Matrix4): void {
    for (const batch of this.batches) batch.setMatrixAt(at, matrix);
  }

  remove(at: number): void {
    if (this.lit === at) this.look(null);
    for (const batch of this.batches) batch.deleteInstance(at);
  }

  /** The dark patch under everything that rests on something. */
  settle(resting: Iterable<{ id: ItemId; x: number; y: number; z: number; yaw: number }>): void {
    const { shade } = this;
    let count = 0;
    for (const { id, x, y, z, yaw } of resting) {
      if (count === shade.instanceMatrix.count) break;
      const { size } = this.shapes[id];
      POSE.position.set(x, y + 0.004, z);
      POSE.rotation.set(0, yaw, 0);
      POSE.scale.set(size.x + 0.07, 1, size.z + 0.07);
      POSE.updateMatrix();
      shade.setMatrixAt(count++, POSE.matrix);
    }
    shade.count = count;
    shade.instanceMatrix.needsUpdate = true;
  }

  /** Marks the thing that E would pick up. */
  look(at: number | null, id?: ItemId): void {
    if (this.lit === (at ?? -1)) return;
    if (this.lit >= 0) this.color(this.lit, 0);
    this.lit = at ?? -1;
    this.outline.visible = at !== null;
    if (at === null || !id) return;
    this.color(at, GLOW);
    let shape = this.outlines.get(id);
    if (!shape) this.outlines.set(id, (shape = rounded(this.shapes[id].geometry)));
    this.outline.geometry = shape;
    this.batches[0].getMatrixAt(at, this.outline.matrix);
    this.outline.matrixWorldNeedsUpdate = true;
  }

  resize(width: number, height: number): void {
    this.outline.material.uniforms.uPixel!.value.set(2 / width, 2 / height);
  }

  private color(at: number, glow: number): void {
    const { r, g, b } = this.lights[at]!;
    for (const batch of this.batches) batch.setColorAt(at, OWN.set(r, g, b, glow));
  }
}

const POSE = new THREE.Object3D();
const OWN = new THREE.Vector4();

/** Any geometry will do until something is looked at. */
const solidGeometry = (models: Models) => models.arroz[0];

function shadeMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    vertexShader: /* glsl */ `
      varying vec2 vAt;
      void main() {
        vAt = uv * 2.0 - 1.0;
        gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 );
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec2 vAt;
      void main() {
        vec2 edge = 1.0 - smoothstep( 0.45, 1.0, abs( vAt ) );
        gl_FragColor = vec4( vec3( 0.05, 0.04, 0.04 ), 0.55 * edge.x * edge.y );
      }
    `,
  });
}

/** A line of constant width around the thing, whatever its size or distance. It
 *  lies a little deeper than the thing itself, which is never painted over. */
function outlineMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    side: THREE.BackSide,
    uniforms: { uPixel: { value: new THREE.Vector2(1e-3, 1e-3) }, uColor: { value: new THREE.Color("#ffc933").convertLinearToSRGB() } },
    vertexShader: /* glsl */ `
      uniform vec2 uPixel;
      void main() {
        vec4 seen = modelViewMatrix * vec4( position, 1.0 );
        gl_Position = projectionMatrix * seen;
        vec4 deeper = projectionMatrix * ( seen - vec4( 0.0, 0.0, 0.008, 0.0 ) );
        gl_Position.z = deeper.z / deeper.w * gl_Position.w;
        vec2 way = ( projectionMatrix * vec4( normalMatrix * normal, 0.0 ) ).xy / uPixel;
        gl_Position.xy += way / max( length( way ), 1e-4 ) * uPixel * 3.0 * gl_Position.w;
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uColor;
      void main() { gl_FragColor = vec4( uColor, 1.0 ); }
    `,
  });
}

/** The same shape with one normal per corner, so that an outline has no gaps. */
function rounded(flat: THREE.BufferGeometry): THREE.BufferGeometry {
  const position = flat.getAttribute("position"), normal = flat.getAttribute("normal");
  const sums = new Map<string, THREE.Vector3>();
  const key = (i: number) => `${Math.round(position.getX(i) * 4000)},${Math.round(position.getY(i) * 4000)},${Math.round(position.getZ(i) * 4000)}`;
  const step = new THREE.Vector3();
  for (let i = 0; i < position.count; i++) {
    const sum = sums.get(key(i)) ?? new THREE.Vector3();
    sums.set(key(i), sum.add(step.fromBufferAttribute(normal, i)));
  }
  const smooth = new Float32Array(position.count * 3);
  for (let i = 0; i < position.count; i++) step.copy(sums.get(key(i))!).normalize().toArray(smooth, i * 3);
  const out = new THREE.BufferGeometry();
  out.setAttribute("position", position);
  out.setAttribute("normal", new THREE.BufferAttribute(smooth, 3));
  out.setIndex(flat.index);
  return out;
}
