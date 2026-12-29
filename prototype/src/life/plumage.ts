import * as THREE from "three";
import type { Materials } from "../materials";
import { airMaterial } from "../materials";

/** How birds are drawn: all of a kind in one draw, bent at their joints on the
 *  graphics card. art/src/vida.py makes them, one mesh for each limb. */

/** The limbs of a creature, in the order in which the shader knows them. A name in
 *  the file is that of the creature and one of these. */
const LIMBS = ["cuerpo", "plegadas", "cola", "cabeza", "pata_a", "pata_b", "ala_a", "ala_b", "mano_a", "mano_b"] as const;
/** Radians that the body of each is tipped up while it stands, as vida.py has it. */
export const LEAN = { paloma: 0.297, gallinazo: 0.524 } as const;
export type Kind = keyof typeof LEAN;
/** Colours of the file that change from one pigeon to the next, and how bright each
 *  is beside the first one. */
const COAT: Record<string, number> = { "9aa3b4": 1, b9c0cc: 1.22 };

/** One shape with a joint for every limb. */
export interface Creature {
  kind: Kind;
  geometry: THREE.BufferGeometry;
  joints: THREE.Vector3[];
}

/** How one bird holds itself. Angles in radians. */
export interface Pose {
  /** Up and down of the arm of each wing, and of the hand beyond it. */
  arm: number;
  hand: number;
  /** From 0, folded, to 1. The legs are drawn in as the wings open. */
  open: number;
  /** The whole body but the legs, bent forward about the hips. */
  bow: number;
  /** The head, down and aside. */
  nod: number;
  turn: number;
  /** One leg ahead and the other behind. */
  stride: number;
  /** Share of the sky's light where it is. */
  light: number;
}
export const pose = (): Pose => ({ arm: 0, hand: 0, open: 0, bow: 0, nod: 0, turn: 0, stride: 0, light: 1 });

/** Makes one shape of the limbs.
 *  @param root the creature in the file, whose meshes have their colours already */
export function assemble(kind: Kind, root: THREE.Object3D): Creature {
  const joints: THREE.Vector3[] = [], places: number[] = [], normals: number[] = [], tints: number[] = [], limbs: number[] = [];
  LIMBS.forEach((name, which) => {
    const limb = root.getObjectByName(`${kind}_${name}`) as THREE.Mesh | undefined;
    if (!limb) throw new Error(`No ${name} in ${kind}`);
    const joint = limb.position;
    joints.push(joint.clone());
    const { index, attributes } = limb.geometry;
    const { position, normal, tint } = attributes as Record<string, THREE.BufferAttribute>;
    for (let i = 0; i < (index?.count ?? position!.count); i++) {
      const at = index ? index.getX(i) : i;
      places.push(position!.getX(at) + joint.x, position!.getY(at) + joint.y, position!.getZ(at) + joint.z);
      normals.push(normal!.getX(at), normal!.getY(at), normal!.getZ(at));
      const color = [0, 1, 2].map((k) => (tint!.array as Uint8Array)[at * 4 + k]!);
      tints.push(...color, 255);
      limbs.push(which, COAT[color.map((c) => c.toString(16).padStart(2, "0")).join("")] ?? 0);
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(places, 3));
  geometry.setAttribute("normal", new THREE.Float32BufferAttribute(normals, 3));
  geometry.setAttribute("tint", new THREE.BufferAttribute(new Uint8Array(tints), 4, true));
  geometry.setAttribute("limb", new THREE.Float32BufferAttribute(limbs, 2));
  return { kind, geometry, joints };
}

const BEND = /* glsl */ `
  attribute vec2 limb;
  attribute vec4 wing;
  attribute vec4 stance;
  attribute vec3 coat;
  uniform vec3 uJoints[ ${LIMBS.length} ];
  uniform vec3 uSpine;

  vec3 about( vec3 p, vec3 axis, float a ) { return p * cos( a ) + cross( axis, p ) * sin( a ) + axis * dot( axis, p ) * ( 1.0 - cos( a ) ); }

  /** A point of a limb, or with whole = 0 only its direction. */
  vec3 bend( vec3 p, float whole ) {
    const vec3 ACROSS = vec3( 1.0, 0.0, 0.0 ), UP = vec3( 0.0, 1.0, 0.0 );
    int one = int( limb.x + 0.5 );
    vec3 joint = uJoints[ one ] * whole;
    float open = wing.z;
    p -= joint;
    if ( one == 1 ) p *= mix( 1.0, 1.0 - smoothstep( 0.0, 0.6, open ), whole );
    else if ( one == 3 ) p = about( about( p, ACROSS, stance.x ), UP, stance.y );
    else if ( one == 4 || one == 5 ) return about( p, ACROSS, ( one == 4 ? stance.z : - stance.z ) + 1.45 * open ) * mix( 1.0, 1.0 - 0.45 * open, whole ) + joint;
    else if ( one >= 6 ) {
      float side = one == 6 || one == 8 ? 1.0 : - 1.0;
      if ( one >= 8 ) {
        vec3 arm = uJoints[ one - 2 ] * whole;
        p = about( p, uSpine, side * wing.y ) + joint - arm;
        joint = arm;
      }
      p = about( p, uSpine, side * wing.x ) * mix( 1.0, smoothstep( 0.0, 1.0, open ), whole );
    }
    vec3 hips = uJoints[ 0 ] * whole;
    return about( p + joint - hips, ACROSS, wing.w ) + hips;
  }
`;

const WHITE = { value: new THREE.Color(1, 1, 1) };

function plumage(materials: Materials, { kind, joints }: Creature): THREE.Material {
  const material = airMaterial(materials.air, { value: 0 }, { body: WHITE, inside: { value: 0 } });
  const dress = material.onBeforeCompile;
  material.side = THREE.DoubleSide;
  material.onBeforeCompile = (shader, renderer) => {
    dress.call(material, shader, renderer);
    Object.assign(shader.uniforms, { uJoints: { value: joints }, uSpine: { value: new THREE.Vector3(0, Math.sin(LEAN[kind]), Math.cos(LEAN[kind])) } });
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\n${BEND}`)
      .replace("vOwn = vec4( uStandLight, 0.0 );", "vOwn = vec4( uStandLight * stance.w, 0.0 );\nif ( limb.y > 0.0 ) vTint.rgb = min( vec3( 1.0 ), coat * limb.y );")
      .replace("#include <beginnormal_vertex>", "#include <beginnormal_vertex>\nobjectNormal = normalize( bend( objectNormal, 0.0 ) );")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\ntransformed = bend( transformed, 1.0 );");
  };
  material.customProgramCacheKey = () => "air-plumage";
  return material;
}

const AT = new THREE.Matrix4(), PLACE = new THREE.Vector3(), SIZE = new THREE.Vector3(), TURN = new THREE.Quaternion(), TILT = new THREE.Euler(0, 0, 0, "YXZ");

/** Birds of one kind, as many as there is room for. */
export class Birds {
  readonly mesh: THREE.InstancedMesh;
  private readonly wing: THREE.InstancedBufferAttribute;
  private readonly stance: THREE.InstancedBufferAttribute;
  private readonly coat: THREE.InstancedBufferAttribute;

  constructor(creature: Creature, materials: Materials, count: number) {
    // What all of the kind share stays in the file's shape.
    const geometry = new THREE.BufferGeometry();
    for (const [name, attribute] of Object.entries(creature.geometry.attributes)) geometry.setAttribute(name, attribute);
    const own = (size: number) => new THREE.InstancedBufferAttribute(new Float32Array(count * size), size).setUsage(THREE.DynamicDrawUsage) as THREE.InstancedBufferAttribute;
    geometry.setAttribute("wing", (this.wing = own(4)));
    geometry.setAttribute("stance", (this.stance = own(4)));
    geometry.setAttribute("coat", (this.coat = own(3)));
    this.mesh = new THREE.InstancedMesh(geometry, plumage(materials, creature), count);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false; // whoever moves them knows where they are
    this.mesh.receiveShadow = true;
    this.mesh.name = creature.kind;
  }

  /** The colour of the feathers that are not the same on all of them. */
  dye(i: number, { r, g, b }: THREE.Color): void {
    this.coat.setXYZ(i, r, g, b);
    this.coat.needsUpdate = true;
  }

  /** @param heading as everywhere: 0 looks towards -z
   *  @param pitch nose down, and `roll` towards its left */
  set(i: number, { x, y, z }: { x: number; y: number; z: number }, heading: number, pitch: number, roll: number, size: number, how: Pose): void {
    AT.compose(PLACE.set(x, y, z), TURN.setFromEuler(TILT.set(pitch, heading + Math.PI, roll)), SIZE.setScalar(size));
    this.mesh.setMatrixAt(i, AT);
    this.wing.setXYZW(i, how.arm, how.hand, how.open, how.bow);
    this.stance.setXYZW(i, how.nod, how.turn, how.stride, how.light);
  }

  /** Hands what has been set to the graphics card. */
  send(): void {
    this.mesh.instanceMatrix.needsUpdate = this.wing.needsUpdate = this.stance.needsUpdate = true;
  }

  leave(): void {
    this.mesh.removeFromParent();
    // The shared part of the shape goes on with the next ones.
    for (const name of ["position", "normal", "tint", "limb"]) this.mesh.geometry.deleteAttribute(name);
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}
