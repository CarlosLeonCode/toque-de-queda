import * as THREE from "three";
import type { AirUniforms } from "./materials";

/** One picture for all of them, a tile each: metres in a tile, and its pixels. */
const TILE = { wide: 1.7, tall: 2.3, pixels: 128 };
const COLUMNS = 4, ROWS = 3;
/** Metres from the feet to the middle of a tile. */
const MIDDLE = 0.95;
/** The patch of floor that a shadow may fall on: how far it goes on behind the
 *  feet, and in how many pieces, short enough to step down from a kerb. */
const PATCH = { behind: 0.55, long: 34, wide: 9 };
const LIFT = 0.012;
/** Metres from the camera at which shadows begin to fade, and are gone. */
const FAR = { from: 20, to: 30 };
const VERTICES = (PATCH.long + 1) * (PATCH.wide + 1);

const { clamp, smoothstep } = THREE.MathUtils;

/** Whoever takes light from the floor. */
export interface Caster {
  readonly parts: readonly THREE.SkinnedMesh[];
  readonly position: THREE.Vector3;
  readonly heading: number;
  /** On four legs. */
  readonly beast: boolean;
  readonly light: { value: THREE.Color };
}

/** What people take from the light around their feet. The street's shadow map is
 *  drawn once and costs too much to redraw while somebody walks. So the sun sees
 *  each of them in a small picture, which darkens the floor behind their feet;
 *  close to the soles it takes light from the sky as well. */
export class Shades {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.OrthographicCamera();
  private readonly target = new THREE.WebGLRenderTarget(COLUMNS * TILE.pixels, ROWS * TILE.pixels, { format: THREE.RedFormat, depthBuffer: false });
  private readonly shapes: { meshes: THREE.SkinnedMesh[]; view: THREE.Matrix4 }[];
  private readonly spots = new Float32Array(ROWS * COLUMNS * VERTICES * 3);
  /** Place in the picture, light of the sky there, and what the feet take of it. */
  private readonly looks = new Float32Array(ROWS * COLUMNS * VERTICES * 4);
  /** Strength of the shadow, and how far from the feet it is, from 0 to 1. */
  private readonly fades = new Float32Array(ROWS * COLUMNS * VERTICES * 2);

  constructor(
    people: readonly Caster[],
    air: AirUniforms,
    private readonly floor: (x: number, z: number) => number,
  ) {
    this.shapes = people.map(({ parts }) => {
      const view = new THREE.Matrix4();
      const material = new THREE.ShaderMaterial({ vertexShader: SHAPE, fragmentShader: "void main() { gl_FragColor = vec4( 1.0 ); }", uniforms: { uSun: { value: view } }, side: THREE.DoubleSide, depthTest: false, depthWrite: false });
      const meshes = parts.map((part) => {
        const mesh = new THREE.SkinnedMesh(part.geometry, material);
        mesh.bind(part.skeleton, part.bindMatrix);
        mesh.frustumCulled = false;
        return mesh;
      });
      this.scene.add(...meshes);
      return { meshes, view };
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", new THREE.BufferAttribute(this.spots, 3).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute("look", new THREE.BufferAttribute(this.looks, 4).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute("fade", new THREE.BufferAttribute(this.fades, 2).setUsage(THREE.DynamicDrawUsage));
    const corners: number[] = [];
    for (let k = 0; k < ROWS * COLUMNS; k++) {
      for (let i = 0; i < PATCH.long; i++) {
        for (let j = 0; j < PATCH.wide; j++) {
          const a = k * VERTICES + i * (PATCH.wide + 1) + j, b = a + PATCH.wide + 1;
          corners.push(a, a + 1, b, b, a + 1, b + 1);
        }
      }
    }
    geometry.setIndex(corners);
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        vertexShader: FLOOR,
        fragmentShader: DARKEN,
        uniforms: { uShapes: { value: this.target.texture }, uStreet: { value: null }, uStreetMatrix: { value: new THREE.Matrix4() }, uSky: air.uSkyLight, uSunLight: { value: new THREE.Color() } },
        transparent: true,
        depthWrite: false,
        polygonOffset: true,
        polygonOffsetFactor: -2,
        polygonOffsetUnits: -2,
        side: THREE.DoubleSide,
        blending: THREE.CustomBlending,
        blendSrc: THREE.ZeroFactor,
        blendDst: THREE.SrcColorFactor,
        blendSrcAlpha: THREE.ZeroFactor,
        blendDstAlpha: THREE.OneFactor,
      }),
    );
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = -4; // before the father, who may stand on it
  }

  dispose(): void {
    this.target.dispose();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
    for (const { meshes } of this.shapes) for (const { material } of meshes) (material as THREE.Material).dispose();
  }

  /** So that the first person who comes into view does not hold up a frame. */
  prepare(renderer: THREE.WebGLRenderer): Promise<unknown> {
    return renderer.compileAsync(this.scene, this.camera);
  }

  /** @param seen those whose shadow may be in the picture, by their number */
  update(renderer: THREE.WebGLRenderer, sun: THREE.DirectionalLight, toSun: THREE.Vector3, people: readonly Caster[], seen: readonly boolean[], eye: THREE.Vector3): void {
    const flat = Math.hypot(toSun.x, toSun.z);
    RIGHT.set(toSun.z / flat, 0, -toSun.x / flat);
    ABOVE.crossVectors(toSun, RIGHT);
    const long = (MIDDLE * flat + TILE.tall / 2) / toSun.y;
    let drawn = 0;
    this.shapes.forEach(({ meshes, view }, i) => {
      const person = people[i]!, { position } = person;
      const away = Math.hypot(position.x - eye.x, position.z - eye.z);
      const shown = seen[i]! && away < FAR.to && drawn < COLUMNS * ROWS;
      meshes.forEach((mesh, k) => (mesh.visible = shown && person.parts[k]!.visible));
      if (!shown) return;
      const column = drawn % COLUMNS, row = Math.floor(drawn / COLUMNS);
      const wide = 2 / (TILE.wide * COLUMNS), tall = 2 / (TILE.tall * ROWS);
      MID.copy(position).y += MIDDLE;
      const u0 = (2 * (column + 0.5)) / COLUMNS - 1, v0 = (2 * (row + 0.5)) / ROWS - 1;
      view.set(
        RIGHT.x * wide, RIGHT.y * wide, RIGHT.z * wide, u0 - RIGHT.dot(MID) * wide,
        ABOVE.x * tall, ABOVE.y * tall, ABOVE.z * tall, v0 - ABOVE.dot(MID) * tall,
        0, 0, 0, 0,
        0, 0, 0, 1,
      );
      this.spread(drawn++, person, view, long, -toSun.x / flat, -toSun.z / flat, 1 - smoothstep(away, FAR.from, FAR.to));
    });
    const { geometry, material } = this.mesh;
    this.mesh.visible = drawn > 0;
    if (!drawn) return;
    geometry.setDrawRange(0, drawn * PATCH.long * PATCH.wide * 6);
    for (const name of ["position", "look", "fade"]) {
      const attribute = geometry.getAttribute(name) as THREE.BufferAttribute;
      attribute.clearUpdateRanges();
      attribute.addUpdateRange(0, drawn * VERTICES * attribute.itemSize);
      attribute.needsUpdate = true;
    }
    const { uStreet, uStreetMatrix, uSunLight } = material.uniforms;
    uStreet!.value = sun.shadow.map?.depthTexture ?? null;
    uStreetMatrix!.value = sun.shadow.matrix;
    (uSunLight!.value as THREE.Color).copy(sun.color).multiplyScalar((sun.intensity * toSun.y) / Math.PI);
    renderer.setRenderTarget(this.target);
    renderer.render(this.scene, this.camera);
    renderer.setRenderTarget(null);
  }

  /** Lays one patch over the floor, away from the sun. */
  private spread(tile: number, { position, heading, beast, light }: Caster, view: THREE.Matrix4, long: number, dx: number, dz: number, strength: number): void {
    const { spots, looks, fades, floor } = this;
    const m = view.elements;
    const row = Math.floor(tile / COLUMNS), low = (row + 0.02) / ROWS, high = (row + 0.98) / ROWS;
    // Both shoes, or the paws in front and those behind.
    const fx = beast ? -Math.sin(heading) * 0.24 : Math.cos(heading) * 0.1, fz = beast ? -Math.cos(heading) * 0.24 : -Math.sin(heading) * 0.1;
    const sky = light.value.g;
    for (let i = 0, at = tile * VERTICES; i <= PATCH.long; i++) {
      // Shorter pieces near the feet, where one looks.
      const share = i / PATCH.long, along = (long + PATCH.behind) * share * (0.45 + 0.55 * share) - PATCH.behind;
      for (let j = 0; j <= PATCH.wide; j++, at++) {
        const aside = (j / PATCH.wide - 0.5) * (TILE.wide - 0.1);
        const x = position.x + dx * along - dz * aside, z = position.z + dz * along + dx * aside;
        const y = floor(x, z) + LIFT;
        spots[at * 3] = x;
        spots[at * 3 + 1] = y;
        spots[at * 3 + 2] = z;
        const gap = Math.min(Math.hypot(x - position.x - fx, z - position.z - fz), Math.hypot(x - position.x + fx, z - position.z + fz));
        const near = Math.exp(-((gap / 0.2) ** 2)) * Math.max(0, 1 - 4 * Math.abs(y - LIFT - position.y));
        looks[at * 4] = (m[0]! * x + m[4]! * y + m[8]! * z + m[12]!) * 0.5 + 0.5;
        looks[at * 4 + 1] = clamp((m[1]! * x + m[5]! * y + m[9]! * z + m[13]!) * 0.5 + 0.5, low, high);
        looks[at * 4 + 2] = sky;
        looks[at * 4 + 3] = near;
        fades[at * 2] = strength;
        fades[at * 2 + 1] = Math.max(0, along / long);
      }
    }
  }
}

const RIGHT = new THREE.Vector3(), ABOVE = new THREE.Vector3(), MID = new THREE.Vector3();

/** Straight into the tile, whatever the camera of that pass is. */
const SHAPE = /* glsl */ `
  #include <common>
  #include <skinning_pars_vertex>
  uniform mat4 uSun;
  void main() {
    #include <skinbase_vertex>
    #include <begin_vertex>
    #include <skinning_vertex>
    gl_Position = uSun * modelMatrix * vec4( transformed, 1.0 );
  }
`;

const FLOOR = /* glsl */ `
  attribute vec4 look;
  attribute vec2 fade;
  uniform mat4 uStreetMatrix;
  varying vec4 vLook;
  varying vec2 vFade;
  varying vec3 vStreet;
  void main() {
    vLook = look;
    vFade = fade;
    vStreet = ( uStreetMatrix * vec4( position, 1.0 ) ).xyz;
    gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  }
`;

/** By how much the floor gets darker. Where a house already keeps the sun away
 *  there is nothing to take. */
const DARKEN = /* glsl */ `
  uniform sampler2D uShapes;
  uniform sampler2DShadow uStreet;
  uniform vec3 uSky;
  uniform vec3 uSunLight;
  varying vec4 vLook;
  varying vec2 vFade;
  varying vec3 vStreet;
  void main() {
    vec2 grain = vec2( ${(1 / (COLUMNS * TILE.pixels)).toFixed(7)}, ${(1 / (ROWS * TILE.pixels)).toFixed(7)} ) * mix( 0.8, 2.6, vFade.y );
    float shape = 0.0, sun = 0.0;
    for ( int i = -1; i <= 1; i ++ ) for ( int j = -1; j <= 1; j ++ ) shape += texture2D( uShapes, vLook.xy + vec2( i, j ) * grain ).r;
    for ( int i = 0; i < 4; i ++ ) sun += texture( uStreet, vec3( vStreet.xy + vec2( i & 1, i >> 1 ) * 0.0004 - 0.0002, vStreet.z - 0.0008 ) );
    vec3 sky = uSky * vLook.z, light = uSunLight * sun * 0.25;
    vec3 left = ( sky * ( 1.0 - 0.62 * vLook.w ) + light * ( 1.0 - shape / 9.0 ) ) / ( sky + light );
    // What it darkens is on the screen already, encoded.
    gl_FragColor = vec4( mix( vec3( 1.0 ), pow( left, vec3( 0.4545 ) ), vFade.x ), 1.0 );
  }
`;
