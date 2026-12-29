import * as THREE from "three";
import type { GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { paint } from "./father";
import { airMaterial, type Materials } from "./materials";
import type { Pose } from "./motion";
import type { Kind } from "./vehicles";

/** What shines on it, by the colours of the palette that its model has them in. */
const LENS = 0xedead6, TAIL = 0xc2211c, INK = 0x17181c, LINING = 0xc9ccd0;
const SURFACES = ["solid", "glass", "lens", "tail"] as const;
type Surface = (typeof SURFACES)[number];
/** How brightly: the headlights, the tail light with them, and when it brakes. */
const GLOW = { lens: 2.6, tail: 0.5, brake: 1.5 };
/** The axis of a steering wheel, back and up towards whoever drives. */
const COLUMN = new THREE.Vector3(0, 0.469, -0.883), UPRIGHT = new THREE.Vector3(0, 0.829, -0.559);
/** Metres from the hinge between two bodies to either end of the bellows. */
const FOLDS = 0.42;
/** Metres above the floor of the dark patch under it, and how far it goes on. */
const PATCH = { up: 0.012, past: 0.22 };

const Y = new THREE.Vector3(0, 1, 0), Q = new THREE.Quaternion(), COLOR = new THREE.Color();

/** What every vehicle of a kind has in common: one geometry per surface, in which
 *  each piece hangs from a bone of its own, so that it is drawn at once. */
export interface Mold {
  kind: Kind;
  surfaces: Partial<Record<Surface, THREE.BufferGeometry>>;
  bones: { name: string; parent: number; at: THREE.Matrix4 }[];
  inverses: THREE.Matrix4[];
  /** Metres from the middle of each wheel to the road. */
  radii: Map<string, number>;
}

/** @param gltf of the model, which is used up */
export function mold(kind: Kind, gltf: GLTF): Mold {
  const root = gltf.scene.getObjectByName(kind.root)!;
  root.position.set(0, 0, 0);
  root.quaternion.identity();
  root.removeFromParent();
  root.updateMatrixWorld(true);
  const bones: Mold["bones"] = [], inverses: THREE.Matrix4[] = [], radii = new Map<string, number>();
  const lists = Object.fromEntries(SURFACES.map((name) => [name, { position: [] as number[], normal: [] as number[], tint: [] as number[], bone: [] as number[], weight: [] as number[] }])) as Record<Surface, Record<"position" | "normal" | "tint" | "bone" | "weight", number[]>>;
  const add = (name: string, parent: number, local: THREE.Matrix4, world: THREE.Matrix4) => {
    inverses.push(world.clone().invert());
    return bones.push({ name, parent, at: local.clone() }) - 1;
  };
  let ring = -1;
  const column = kind.wheel?.upright ? UPRIGHT : COLUMN;
  const steering = () => {
    const at = new THREE.Matrix4().compose(new THREE.Vector3(...kind.wheel!.at), new THREE.Quaternion().setFromUnitVectors(Y, column), new THREE.Vector3(1, 1, 1));
    return (ring = add("ring", 0, at, at));
  };
  const leaves = new Map<string, number>();
  const palettes = new Set<THREE.Texture>();
  const point = new THREE.Vector3(), corners = [new THREE.Vector3(), new THREE.Vector3(), new THREE.Vector3()];

  const take = (mesh: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>, bone: number, folds: boolean) => {
    palettes.add(mesh.material.map!);
    paint(mesh.geometry, mesh.material.map!);
    const geometry = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry;
    const position = geometry.getAttribute("position"), tint = geometry.getAttribute("tint"), normal = geometry.getAttribute("normal");
    const turn = new THREE.Matrix3().getNormalMatrix(mesh.matrixWorld), glass = mesh.material.name === "zp_glass";
    for (let i = 0; i < position.count; i += 3) {
      corners.forEach((corner, k) => corner.fromBufferAttribute(position, i + k).applyMatrix4(mesh.matrixWorld));
      const color = (Math.round(tint.getX(i) * 255) << 16) | (Math.round(tint.getY(i) * 255) << 8) | Math.round(tint.getZ(i) * 255);
      const middle = (corners[0]!.z + corners[1]!.z + corners[2]!.z) / 3;
      const surface: Surface = glass ? "glass" : color === LENS && middle > 0.3 ? "lens" : color === TAIL && middle < -0.3 ? "tail" : "solid";
      // The ring of the steering wheel is part of the body: here it comes loose.
      const { wheel } = kind;
      let hold = bone;
      if (wheel && color === INK && corners.every((corner) => { point.set(...wheel.at).sub(corner); return Math.abs(point.dot(column)) < 0.032 && point.length() < wheel.radius + 0.03; })) hold = ring < 0 ? steering() : ring;
      // And so do doors that are only painted on.
      const leaf = color !== INK && color !== LINING && kind.cut?.find(({ from, to }) => corners.every((corner) => corner.x > from[0] && corner.x < to[0] && corner.y > from[1] && corner.y < to[1]) && middle > from[2] && middle < to[2]);
      if (leaf) {
        const at = new THREE.Matrix4().makeTranslation(...leaf.hinge);
        if (!leaves.has(leaf.name)) leaves.set(leaf.name, add(leaf.name, 0, at, at));
        hold = leaves.get(leaf.name)!;
      }
      const list = lists[surface];
      for (let k = 0; k < 3; k++) {
        list.position.push(...corners[k]!.toArray());
        point.fromBufferAttribute(normal, i + k).applyMatrix3(turn).normalize();
        list.normal.push(...point.toArray());
        list.tint.push(tint.getX(i + k) * 255, tint.getY(i + k) * 255, tint.getZ(i + k) * 255, 255);
        // The bellows go along with both bodies, each fold with its share.
        const share = folds ? Math.round(255 * THREE.MathUtils.clamp((FOLDS - corners[k]!.z) / (2 * FOLDS), 0, 1)) : 0;
        list.bone.push(hold, 0, 0, 0);
        list.weight.push(255 - share, share, 0, 0);
      }
    }
  };
  const visit = (node: THREE.Object3D, parent: number) => {
    // Pieces of two materials come as a node with one mesh for each.
    const piece = node instanceof THREE.Mesh && node.parent?.type === "Group" ? parent : add(node.name, parent, parent < 0 ? new THREE.Matrix4() : node.matrix, node.matrixWorld);
    if (/_wheel_/.test(node.name) && !radii.has(node.name)) {
      const box = new THREE.Box3().setFromObject(node, true);
      radii.set(node.name, (box.max.y - box.min.y) / 2);
    }
    if (node instanceof THREE.Mesh) take(node as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>, piece, /_bellows/.test(node.name));
    for (const child of node.children) visit(child, piece);
  };
  visit(root, -1);
  for (const palette of palettes) palette.dispose();
  if (kind.wheel?.missing) wheelOf(kind.wheel.radius, steering(), kind.wheel.at, column, lists.solid);
  const hinge = bones.findIndex(({ name }) => name.endsWith("_rear_joint"));

  const surfaces: Mold["surfaces"] = {};
  for (const name of SURFACES) {
    const { position, normal, tint, bone, weight } = lists[name], count = position.length / 3;
    if (!count) continue;
    const geometry = (surfaces[name] = new THREE.BufferGeometry());
    geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
    geometry.setAttribute("normal", new THREE.Float32BufferAttribute(normal, 3));
    geometry.setAttribute("tint", new THREE.BufferAttribute(Uint8Array.from(tint, Math.round), 4, true));
    geometry.setAttribute("skinIndex", new THREE.BufferAttribute(Uint8Array.from(bone, (one, i) => (i % 4 === 1 && weight[i] ? hinge : one)), 4));
    geometry.setAttribute("skinWeight", new THREE.BufferAttribute(Uint8Array.from(weight), 4, true));
  }
  return { kind, surfaces, bones, inverses, radii };
}

/** A steering wheel for a model that has none: a ring, two spokes and its column. */
function wheelOf(radius: number, bone: number, at: readonly [number, number, number], column: THREE.Vector3, list: Record<"position" | "normal" | "tint" | "bone" | "weight", number[]>): void {
  const place = new THREE.Matrix4().compose(new THREE.Vector3(...at), new THREE.Quaternion().setFromUnitVectors(Y, column), new THREE.Vector3(1, 1, 1));
  const parts = [new THREE.TorusGeometry(radius, 0.015, 4, 10).rotateX(Math.PI / 2), new THREE.BoxGeometry(radius * 1.9, 0.02, 0.05), new THREE.BoxGeometry(0.05, 0.3, 0.05).translate(0, -0.16, 0)];
  for (const part of parts) {
    const { position, normal } = part.toNonIndexed().applyMatrix4(place).attributes, count = position!.count;
    list.position.push(...position!.array);
    list.normal.push(...normal!.array);
    for (let i = 0; i < count; i++) {
      list.tint.push(INK >> 16, (INK >> 8) & 255, INK & 255, 255);
      list.bone.push(bone, 0, 0, 0);
      list.weight.push(255, 0, 0, 0);
    }
  }
}

/** One vehicle as one sees it. It goes where it is told and knows nothing else. */
export class Machine {
  /** What is opaque, and its windows, which are drawn at the end. */
  readonly solid = new THREE.Group();
  readonly glass = new THREE.Group();
  /** The body, for the sun. */
  readonly caster: THREE.SkinnedMesh;
  /** Its frame, on the road and leaning with it: children go along. */
  readonly root = new THREE.Group();
  readonly light = { value: new THREE.Color(1, 1, 1) };
  /** The dark under each of its bodies. */
  private readonly patches: THREE.Mesh[];
  private readonly glows = { lens: { value: 0 }, tail: { value: 0 } };
  private readonly bones: Record<string, THREE.Bone> = {};
  private readonly rest = new Map<THREE.Bone, THREE.Quaternion>();
  private readonly wheels: { bone: THREE.Bone; radius: number; front: boolean; far: boolean }[] = [];
  private readonly balls: THREE.Sphere[] = [];
  /** The most that its front wheels turn. */
  private readonly turn: number;

  constructor(
    { kind, surfaces, bones, inverses, radii }: Mold,
    materials: Materials,
  ) {
    this.turn = kind.build.turn;
    const all = bones.map(({ name, parent, at }) => {
      const bone = new THREE.Bone();
      bone.name = name;
      at.decompose(bone.position, bone.quaternion, bone.scale);
      this.rest.set(bone, bone.quaternion.clone());
      return { bone, parent };
    });
    for (const { bone, parent } of all) {
      this.bones[bone.name] = bone;
      if (parent >= 0) all[parent]!.bone.add(bone);
      const radius = radii.get(bone.name);
      if (radius) this.wheels.push({ bone, radius, front: (kind.build.trailer ? /front_0/ : /front/).test(bone.name), far: /right$/.test(bone.name) });
    }
    this.root.add(all[0]!.bone);
    this.solid.add(this.root);
    const skeleton = new THREE.Skeleton(all.map(({ bone }) => bone), inverses), inside = { value: 0 }, none = { value: 0 };
    let body: THREE.SkinnedMesh | null = null;
    for (const name of SURFACES) {
      const geometry = surfaces[name];
      if (!geometry) continue;
      const glow = name === "lens" ? this.glows.lens : name === "tail" ? this.glows.tail : none;
      const mesh = new THREE.SkinnedMesh(geometry, airMaterial(materials.air, glow, { body: this.light, inside, glass: name === "glass" }));
      mesh.bind(skeleton, new THREE.Matrix4());
      mesh.receiveShadow = true;
      // It moves by its bones: the ball around it goes along by hand.
      const ball = new THREE.Sphere(new THREE.Vector3(), Math.hypot(Math.max(kind.body.front, kind.body.tail ?? 0), kind.body.wide, kind.body.tall) + 0.5);
      mesh.boundingSphere = ball;
      this.balls.push(ball);
      (name === "glass" ? this.glass : this.solid).add(mesh);
      if (name === "solid") body = mesh;
    }
    this.caster = body!;
    const { wide, front, back, tail } = kind.body;
    const dark = (front: number, back: number) => new THREE.Mesh(new THREE.PlaneGeometry(2 * (wide + PATCH.past), front + back + 2 * PATCH.past).rotateX(-Math.PI / 2).translate(0, PATCH.up, (front - back) / 2), patchMaterial(wide + PATCH.past, (front + back) / 2 + PATCH.past, kind.car));
    this.patches = tail ? [dark(front, back), dark(0, tail)] : [dark(front, back)];
    for (const patch of this.patches) patch.renderOrder = -5;
    this.solid.add(...this.patches);
  }

  bone(name: string): THREE.Bone | undefined {
    return this.bones[name];
  }

  /** Puts it where it is now.
   *  @param stand radians that the kickstand is up */
  pose({ x, y, z, yaw, pitch, roll, steer, rolled, bend, dip }: Pose, stand: number): void {
    const { root, bones, rest, wheels, patches } = this;
    root.position.set(x, y, z);
    // Its models look the other way than people do.
    root.rotation.set(-pitch, yaw + Math.PI, -roll, "YXZ");
    for (const [name, bone] of Object.entries(bones)) {
      if (name.endsWith("_steer") || name === "ring") bone.quaternion.copy(rest.get(bone)!).multiply(Q.setFromAxisAngle(Y, name === "ring" ? (WHEEL * steer) / this.turn : steer));
      else if (name.endsWith("_kickstand")) bone.rotation.x = stand;
      else if (name.endsWith("_rear_joint")) bone.rotation.set(pitch - dip, bend, 0, "YXZ");
    }
    for (const { bone, radius, front, far } of wheels) {
      const spin = ((rolled / radius) % (2 * Math.PI)) * (far ? -1 : 1);
      if (/_left$|_right$/.test(bone.name)) bone.rotation.set(spin, (far ? Math.PI : 0) + (front ? steer : 0), 0, "YXZ");
      else bone.rotation.x = spin;
    }
    patches.forEach((patch, i) => {
      patch.position.set(x, y, z);
      patch.rotation.set(-(i ? dip : pitch) * 0.9, yaw + Math.PI + (i ? bend : 0), 0, "YXZ");
    });
    for (const ball of this.balls) ball.center.set(x, y + 0.6, z);
    root.updateMatrixWorld(true);
  }

  /** Turns a door about y, or a lid about x. */
  open(name: string, angle: number): void {
    const bone = this.bones[name];
    if (bone) bone.rotation[/_boot$|_lid$/.test(name) ? "x" : "y"] = angle;
  }

  /** @param lights whether they are on
   *  @param brakes from 0 to 1 */
  shine(lights: boolean, brakes: number): void {
    this.glows.lens.value = lights ? GLOW.lens : 0;
    this.glows.tail.value = Math.max(lights ? GLOW.tail : 0, brakes * GLOW.brake);
  }

  /** The light where it stands.
   *  @param share of the way there */
  lit(light: THREE.Color, share: number): void {
    this.light.value.lerp(COLOR.copy(light), share);
  }
}

/** Radians that a steering wheel turns to each side, as his hands do in the clips. */
const WHEEL = (100 * Math.PI) / 180;

/** The road under it is darker, with soft edges. */
function patchMaterial(wide: number, long: number, car: boolean): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    polygonOffset: true,
    polygonOffsetFactor: -2,
    polygonOffsetUnits: -2,
    uniforms: { uHalf: { value: new THREE.Vector2(wide, long) }, uStrong: { value: car ? 0.72 : 0.4 } },
    vertexShader: `varying vec2 vAt; uniform vec2 uHalf; void main() { vAt = ( uv * 2.0 - 1.0 ) * uHalf; gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 ); }`,
    fragmentShader: `varying vec2 vAt; uniform vec2 uHalf; uniform float uStrong;
      void main() {
        vec2 past = max( abs( vAt ) - uHalf + 0.46, 0.0 );
        float edge = 1.0 - smoothstep( 0.0, 0.44, length( past ) );
        gl_FragColor = vec4( 0.03, 0.027, 0.03, uStrong * edge );
      }`,
  });
}
