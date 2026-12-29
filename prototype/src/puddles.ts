import * as THREE from "three";
import type { Level } from "./level";
import { LEVELS, type Puddle } from "./levels";
import type { Materials } from "./materials";
import { stretches } from "./meshes";
import type { Weather } from "./mood";
import { THINGS } from "./props";
import type { Stage } from "./stage";

/** Water in the hollows of a floor. All of it lies at one height, so that one
 *  mirrored picture serves every puddle: small, only of the part of the screen
 *  that they take, and only while one of them is near and in sight. */

/** Height of the water in every level, in metres. */
const WATER = -0.015;
/** The largest that the mirrored picture gets, and its share of the pixels that
 *  the puddles take on the screen. */
const PICTURE = { wide: 768, high: 384, share: 0.7 };
/** Metres from the eye where the mirror fades into a plain colour. */
const FADE = { from: 24, to: 32 };
/** Corners around the edge, how much wider than its ellipse a puddle is, and the
 *  wet floor around it. The stones that stand out of it draw most of its edge. */
const ROUND = 72, WIDER = 1.1, WET = 1.28;
/** Points around a puddle that are looked for from the eye. */
const SIGHTS = 6;

const VERTEX = /* glsl */ `
  attribute float inner; // 1 in the middle, 0 at the edge, and -1 where the stones are dry
  uniform mat4 uMirror;
  varying float vInner;
  varying vec3 vPlace;
  varying vec4 vMirror;
  void main() {
    vec4 place = modelMatrix * vec4( position, 1.0 );
    vInner = inner;
    vPlace = place.xyz;
    vMirror = uMirror * place;
    gl_Position = projectionMatrix * viewMatrix * place;
  }
`;

const FRAGMENT = /* glsl */ `
  uniform sampler2D uPicture;
  uniform vec2 uUsed;
  uniform float uShown;
  uniform float uTime;
  uniform vec3 uPlain;
  uniform vec3 uDeep;
  varying float vInner;
  varying vec3 vPlace;
  varying vec4 vMirror;
  void main() {
    vec3 way = cameraPosition - vPlace;
    float gap = length( way );
    float up = way.y / gap;
    // It hardly moves: long waves, a few millimetres of picture.
    vec2 p = vPlace.xz * 5.0;
    vec2 wave = vec2( sin( p.y * 1.7 + uTime * 0.9 ) + sin( p.x + p.y * 0.6 - uTime * 0.6 ), sin( p.x * 1.3 - uTime * 0.7 ) + sin( p.y * 0.9 + uTime * 0.5 ) );
    vec2 at = ( vMirror.xy + wave * 0.0035 * vMirror.z ) / vMirror.w;
    vec3 seen = texture2D( uPicture, clamp( at, vec2( 0.002 ), vec2( 0.998 ) ) * uUsed ).rgb;
    seen = mix( uPlain, seen, uShown * ( 1.0 - smoothstep( ${FADE.from.toFixed(1)}, ${FADE.to.toFixed(1)}, gap ) ) );
    // From above one looks into it, and sees mud and dark stones; from the side it is a mirror.
    seen = mix( vec3( dot( seen, vec3( 0.3, 0.55, 0.15 ) ) ), seen, 0.8 + 0.2 * pow( 1.0 - up, 2.0 ) ) * vec3( 0.93, 0.93, 0.92 );
    float mirror = mix( 0.20, 0.96, pow( 1.0 - up, 1.7 ) ) * smoothstep( 0.0, 0.05, vInner );
    float mud = mix( 0.50, 0.84, smoothstep( 0.0, 0.5, vInner ) );
    // Around it the stones are still wet.
    mud = vInner < 0.0 ? 0.42 * smoothstep( -1.0, -0.15, vInner ) : mud;
    mud *= 1.0 - mirror;
    gl_FragColor = vec4( seen * mirror + uDeep * mud, mirror + mud );
  }
`;

const RISE = new THREE.Vector3(0, 1, 0);
const plane = new THREE.Plane(), cut = new THREE.Vector4(), corner = new THREE.Vector4();
const spot = new THREE.Vector3(), last = new THREE.Vector3(), eye = new THREE.Vector3();

/** One of them, points along its edge, and how far that is from the middle at most. */
interface Pool {
  middle: THREE.Vector3;
  edge: THREE.Vector3[];
  radius: number;
  /** Whether no wall is before it. */
  seen: boolean;
}

interface Water {
  pools: Pool[];
  mesh: THREE.Mesh;
  /** All that a puddle can show of the level itself, in a few large pieces, for the
   *  mirror alone; null until it is ready. */
  double: THREE.Group | null;
  work: Generator<void, THREE.Group>;
}

export class Puddles {
  /** What is not worth a second look, or would be in the way: hidden in the mirror. */
  readonly hidden: THREE.Object3D[] = [];
  private readonly target = new THREE.WebGLRenderTarget(PICTURE.wide, PICTURE.high, { samples: 4, colorSpace: THREE.SRGBColorSpace, generateMipmaps: false });
  private readonly eye = new THREE.PerspectiveCamera();
  private readonly waters = new Map<Level, Water>();
  private readonly material: THREE.ShaderMaterial;
  /** Part of the screen that the water takes, from -1 to 1. */
  private readonly part = new THREE.Box2();
  /** Frames so far. */
  private turn = 0;

  constructor(
    private readonly stage: Stage,
    private readonly renderer: THREE.WebGLRenderer,
    private readonly scene: THREE.Scene,
    private readonly air: Materials["air"],
  ) {
    // It is painted the way the screen is. That way every material keeps the one
    // program that it has, and the sky, which writes its colours as is, fits in.
    Object.assign(this.target, { isXRRenderTarget: true });
    this.target.texture.internalFormat = "RGBA8";
    this.material = new THREE.ShaderMaterial({
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      uniforms: {
        uPicture: { value: this.target.texture }, uMirror: { value: new THREE.Matrix4() }, uUsed: { value: new THREE.Vector2(1, 1) },
        uShown: { value: 0 }, uTime: { value: 0 }, uPlain: { value: new THREE.Color() }, uDeep: { value: new THREE.Color() },
      },
      transparent: true,
      premultipliedAlpha: true,
      depthWrite: false,
    });
    this.eye.matrixAutoUpdate = false;
  }

  /** The water of a level belongs to it from now on. */
  join(level: Level): void {
    const plan = LEVELS[level.name]!.sky?.puddles;
    if (!plan?.length || this.waters.has(level)) return;
    const mesh = new THREE.Mesh(shape(plan), this.material);
    mesh.renderOrder = -1; // before the glass, which may stand on it
    level.glass.add(mesh);
    const pools = plan.map(poolOf);
    this.waters.set(level, { mesh, pools, double: null, work: double(level, pools) });
  }

  /** A bit of the work per frame, so that nobody notices. */
  private prepare(): void {
    for (const water of this.waters.values()) {
      if (water.double) continue;
      const { done, value } = water.work.next();
      if (!done) return;
      water.double = value;
      value.visible = false;
      this.scene.add(value);
    }
  }

  /** Before the picture itself is drawn.
   *  @param hurried frames run late: then every second one keeps the last mirror
   *  @returns whether the mirror was drawn, and with it all places were worked out */
  update(time: number, camera: THREE.PerspectiveCamera, { mirrored, sun }: Weather, hurried: boolean): boolean {
    const { uTime, uShown, uPlain, uDeep } = this.material.uniforms;
    const { level } = this.stage, water = this.waters.get(level);
    const before = uShown!.value > 0;
    uShown!.value = 0;
    this.turn++;
    this.prepare();
    if (!water?.mesh.parent?.visible) return false;
    uTime!.value = time;
    (uPlain!.value as THREE.Color).copy(mirrored);
    // Mud, as bright as the light that falls on it.
    const { r, g, b } = this.air.uSkyLight.value;
    (uDeep!.value as THREE.Color).setRGB(0.05 * r, 0.036 * g, 0.018 * b).convertLinearToSRGB();
    if (!sun.shadow.map || !this.look(camera, water.pools)) return false;
    uShown!.value = 1;
    // What was drawn stays where it was in the world, not on the screen.
    if (hurried && before && this.turn % 2) return false;
    this.draw(camera, level, water, hurried ? MARGIN * 5 : MARGIN);
    return true;
  }

  /** Whether any water can be seen, and where on the screen. */
  private look(camera: THREE.PerspectiveCamera, pools: Pool[]): boolean {
    const { part, stage: { obstacles } } = this;
    part.makeEmpty();
    const from = camera.position;
    if (from.y < WATER) return false;
    pools.forEach((pool, i) => {
      const { middle, edge } = pool;
      if (middle.distanceTo(from) > FADE.to) return;
      this.measure(camera, edge);
      if (OWN.isEmpty() || !OWN.intersectsBox(SCREEN)) return;
      // Whether a wall is before it is asked of one after the other: once every few frames.
      if (!pool.seen || (this.turn + i) % ASK === 0) {
        pool.seen = [middle, ...edge.filter((_, k) => k % (edge.length / SIGHTS) === 0)].some(({ x, y, z }) => obstacles.sees(from, x, y + 0.1, z));
      }
      if (pool.seen) part.union(OWN);
    });
    part.intersect(SCREEN);
    return part.max.x - part.min.x > 0.004 && part.max.y - part.min.y > 0.004;
  }

  /** Where on the screen an edge is, without what lies behind the eye. */
  private measure(camera: THREE.PerspectiveCamera, edge: THREE.Vector3[]): void {
    OWN.makeEmpty();
    const [wide, high] = [camera.projectionMatrix.elements[0]!, camera.projectionMatrix.elements[5]!];
    const add = ({ x, y, z }: THREE.Vector3) => OWN.expandByPoint(FLAT.set((x * wide) / -z, (y * high) / -z));
    last.copy(edge[edge.length - 1]!).applyMatrix4(camera.matrixWorldInverse);
    for (const point of edge) {
      spot.copy(point).applyMatrix4(camera.matrixWorldInverse);
      if (spot.z < -NEAR !== last.z < -NEAR) add(eye.lerpVectors(last, spot, (-NEAR - last.z) / (spot.z - last.z)));
      if (spot.z < -NEAR) add(spot);
      last.copy(spot);
    }
  }

  private draw(camera: THREE.PerspectiveCamera, level: Level, { mesh, pools, double }: Water, margin: number): void {
    const { eye, part, target, renderer, scene, hidden, material } = this;
    const { uMirror, uUsed } = material.uniforms;
    // The eye under the water, as far down as the real one is above it, looking
    // up. Its picture is the other way round.
    const m = eye.matrix.copy(camera.matrixWorld).elements;
    for (const i of [0, 2, 5, 9]) m[i] = -m[i]!;
    m[13] = 2 * WATER - m[13]!;
    eye.updateMatrixWorld(true);

    const wide = 1 / camera.projectionMatrix.elements[0]!, high = 1 / camera.projectionMatrix.elements[5]!;
    const { near, far } = camera;
    const left = -part.max.x - margin, right = -part.min.x + margin, bottom = part.min.y - margin, top = part.max.y + margin;
    eye.projectionMatrix.makePerspective(left * wide * near, right * wide * near, top * high * near, bottom * high * near, near, far);
    uMirror!.value.set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1).multiply(eye.projectionMatrix).multiply(eye.matrixWorldInverse);

    // Nothing under the water: its surface is the near plane (Lengyel).
    plane.setFromNormalAndCoplanarPoint(RISE, spot.set(0, WATER, 0)).applyMatrix4(eye.matrixWorldInverse);
    cut.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
    const p = eye.projectionMatrix.elements as number[];
    corner.set((Math.sign(cut.x) + p[8]!) / p[0]!, (Math.sign(cut.y) + p[9]!) / p[5]!, -1, (1 + p[10]!) / p[14]!);
    cut.multiplyScalar(2 / cut.dot(corner));
    [p[2], p[6], p[10], p[14]] = [cut.x, cut.y, cut.z + 1, cut.w];
    eye.projectionMatrixInverse.copy(eye.projectionMatrix).invert();

    const { width, height } = renderer.domElement;
    const w = Math.min(PICTURE.wide, Math.ceil(((right - left) / 2) * width * PICTURE.share));
    const h = Math.min(PICTURE.high, Math.ceil(((top - bottom) / 2) * height * PICTURE.share));
    target.viewport.set(0, 0, w, h);
    target.scissor.set(0, 0, w, h);
    target.scissorTest = true;
    uUsed!.value.set(w / PICTURE.wide, h / PICTURE.high);

    // Other levels are not to be seen from any puddle, nor are rooms further off.
    const rooms = level.houses?.all.filter((house) => pools.every(({ middle }) => house.away(middle.x, middle.z) > ROOMS)).map(({ solid }) => solid) ?? [];
    const others = [...this.stage.all].filter((other) => other !== level).flatMap(({ solid, glass }) => [solid, glass]);
    // Cans and jars are one batch for the whole level, and too small for water to show.
    const own = level.solid.children.filter((child) => child.name === THINGS || (double && child instanceof THREE.Mesh));
    const shown = [mesh, ...hidden, ...rooms, ...others, ...own].filter(({ visible }) => visible);
    for (const one of shown) one.visible = false;
    if (double) {
      double.visible = true;
      for (const { geometry, userData } of double.children as THREE.Mesh[]) geometry.setDrawRange(...(userData.days as Days)[level.day]);
    }
    // The sun's shadows stay as they are: they are drawn with the picture itself.
    const { shadowMap } = renderer, due = shadowMap.needsUpdate;
    shadowMap.needsUpdate = false;
    renderer.setRenderTarget(target);
    renderer.render(scene, eye);
    renderer.setRenderTarget(null);
    shadowMap.needsUpdate = due;
    if (double) double.visible = false;
    for (const one of shown) one.visible = true;
  }
}

type Days = ReturnType<typeof stretches>;

/** Whether a puddle can show a triangle, given by a corner and its normal, which
 *  is twice as long as it is large: it has to turn towards some of the water, and
 *  to look larger than a speck from there. */
function shows({ middle, radius }: Pool, ax: number, ay: number, az: number, nx: number, ny: number, nz: number): boolean {
  const x = middle.x - ax, y = middle.y - ay, z = middle.z - az;
  const toward = nx * x + ny * y + nz * z + Math.hypot(nx, nz) * radius;
  if (toward <= 0) return false;
  const gap = Math.max(1, Math.hypot(x, y, z) - radius);
  return toward > 2 * SPECK * gap * gap * gap;
}

/** The corners of a mesh that the mirror may show, a day after the other as in the
 *  mesh itself. All that lies flat on the floor, every back wall and specks stay
 *  out: what is left is about a third of a street.
 *  @param turns first corners of what always stands and of what only stands on Day 0 */
function kept(position: ArrayLike<number>, pools: Pool[], [always, late]: [number, number]): [first: number[], always: number[], last: number[]] {
  const out: [number[], number[], number[]] = [[], [], []];
  for (let i = 0; i < position.length / 3; i += 3) {
    const o = i * 3;
    const ax = position[o]!, ay = position[o + 1]!, az = position[o + 2]!;
    if (ay < STONES && position[o + 4]! < STONES && position[o + 7]! < STONES) continue;
    const ux = position[o + 3]! - ax, uy = position[o + 4]! - ay, uz = position[o + 5]! - az;
    const vx = position[o + 6]! - ax, vy = position[o + 7]! - ay, vz = position[o + 8]! - az;
    const nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx;
    if (pools.some((pool) => shows(pool, ax, ay, az, nx, ny, nz))) out[i < always ? 0 : i < late ? 1 : 2].push(i);
  }
  return out;
}

/** What puddles can show of a level, one mesh for each of its materials. It would
 *  take as long as the level itself to draw its many pieces once more: it is their
 *  number that costs. Works in small steps, a mesh of the level at a time. */
function* double(level: Level, pools: Pool[]): Generator<void, THREE.Group> {
  const found = new Map<THREE.Material, { mesh: THREE.Mesh; corners: ReturnType<typeof kept> }[]>();
  // Doors and rooms are groups: they move, or come and go. The nearest goes first, and hides the rest.
  const gap = ({ geometry: { boundingSphere } }: THREE.Mesh) => Math.min(...pools.map(({ middle }) => boundingSphere!.distanceToPoint(middle)));
  const meshes = level.solid.children.filter((child): child is THREE.Mesh => child instanceof THREE.Mesh).sort((a, b) => gap(a) - gap(b));
  for (const mesh of meshes) {
    const { array, count } = mesh.geometry.getAttribute("position");
    const days = level.phases.find((phase) => phase.mesh === mesh)?.days;
    const corners = kept(array, pools, days ? [days.dia0[0], days.dia23[1]] : [0, count]);
    const { material } = mesh as { material: THREE.Material };
    found.set(material, [...(found.get(material) ?? []), { mesh, corners }]);
    yield;
  }
  const group = new THREE.Group();
  for (const [material, pieces] of found) {
    const sizes = [0, 1, 2].map((turn) => pieces.reduce((sum, { corners }) => sum + corners[turn]!.length, 0)) as [number, number, number];
    const total = (sizes[0] + sizes[1] + sizes[2]) * 3;
    if (!total) continue;
    const geometry = new THREE.BufferGeometry(), like = pieces[0]!.mesh.geometry.attributes as Record<string, THREE.BufferAttribute>;
    const made = new Map<THREE.BufferAttribute, THREE.BufferAttribute>(); // two names may share one
    for (const [name, attribute] of Object.entries(like)) {
      const { array, itemSize, normalized } = attribute;
      if (!made.has(attribute)) made.set(attribute, new THREE.BufferAttribute(new (array.constructor as Float32ArrayConstructor)(total * itemSize), itemSize, normalized));
      geometry.setAttribute(name, made.get(attribute)!);
    }
    const names = Object.keys(like).filter((name, i, all) => all.findIndex((other) => like[other] === like[name]) === i);
    let at = 0;
    for (const turn of [0, 1, 2]) {
      for (const { mesh, corners } of pieces) {
        for (const name of names) {
          const from = mesh.geometry.getAttribute(name).array as Float32Array, to = geometry.getAttribute(name).array as Float32Array;
          const size = like[name]!.itemSize;
          corners[turn]!.forEach((corner, i) => {
            for (let k = 0; k < 3 * size; k++) to[(at + i * 3) * size + k] = from[corner * size + k]!;
          });
        }
        at += corners[turn]!.length * 3;
        if (corners[turn]!.length > 1000) yield;
      }
    }
    // The graphics card keeps them; nobody asks for them again.
    for (const attribute of made.values()) attribute.onUpload(function (this: THREE.BufferAttribute) { this.array = this.array.slice(0, 0); });
    const mesh = new THREE.Mesh(geometry, material);
    mesh.receiveShadow = pieces.some(({ mesh }) => mesh.receiveShadow);
    mesh.matrixAutoUpdate = mesh.frustumCulled = false;
    mesh.userData.days = stretches(sizes);
    geometry.boundingSphere = new THREE.Sphere(pools[0]!.middle, 200); // or it would look for the corners that are gone
    group.add(mesh);
  }
  return group;
}

/** Metres up to which there is only paving: at most the very edge of a puddle would show it. */
const STONES = 0.06;
/** The smallest that is worth it, as a solid angle: some three points of the picture. */
const SPECK = 6e-6;
/** Metres from a puddle within which it may show the rooms of a house. */
const ROOMS = 11;
/** Room around the puddles in the picture, for the waves, in shares of half the screen. */
const MARGIN = 0.02;
const NEAR = 0.06;
const OWN = new THREE.Box2(), FLAT = new THREE.Vector2();
const SCREEN = new THREE.Box2(new THREE.Vector2(-1, -1), new THREE.Vector2(1, 1));
/** Frames after which a puddle that is in sight is asked again whether it still is. */
const ASK = 8;

/** How far the edge of a puddle is from its middle in some direction, in half sizes. */
const reach = (angle: number, n: number) =>
  WIDER * (1 + 0.13 * Math.sin(angle * 2 + n * 1.9 + 0.6) + 0.12 * Math.sin(angle * 3 + n * 4.1) + 0.06 * Math.sin(angle * 5 + n * 2.7) + 0.035 * Math.sin(angle * 9 + n));

function around([x, z, wide, deep, turn]: Puddle, n: number, angle: number, out: THREE.Vector3, far = reach(angle, n)): THREE.Vector3 {
  const t = THREE.MathUtils.degToRad(turn);
  const u = Math.cos(angle) * wide * far, v = Math.sin(angle) * deep * far;
  return out.set(x + u * Math.cos(t) + v * Math.sin(t), WATER, z - u * Math.sin(t) + v * Math.cos(t));
}

function poolOf(puddle: Puddle, n: number): Pool {
  const [x, z] = puddle;
  const edge = Array.from({ length: SIGHTS * 3 }, (_, i) => around(puddle, n, (i / (SIGHTS * 3)) * 2 * Math.PI, new THREE.Vector3()));
  const middle = new THREE.Vector3(x, WATER, z);
  return { middle, edge, radius: Math.max(...edge.map((point) => point.distanceTo(middle))), seen: false };
}

/** Every puddle of a level in one shape: a fan from its middle to its edge, and a ring of wet floor. */
function shape(plan: Puddle[]): THREE.BufferGeometry {
  const position: number[] = [], inner: number[] = [], index: number[] = [];
  plan.forEach((puddle, n) => {
    const first = position.length / 3;
    position.push(puddle[0], WATER, puddle[1]);
    inner.push(1);
    for (let i = 0; i < ROUND; i++) {
      const angle = (i / ROUND) * 2 * Math.PI, edge = reach(angle, n);
      position.push(...around(puddle, n, angle, spot).toArray(), ...around(puddle, n, angle, spot, Math.max(WET, edge + 0.12)).toArray());
      inner.push(0, -1);
      const here = first + 1 + 2 * i, next = first + 1 + 2 * ((i + 1) % ROUND);
      index.push(first, next, here, here, next, next + 1, here, next + 1, here + 1);
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute("inner", new THREE.Float32BufferAttribute(inner, 1));
  geometry.setIndex(index);
  geometry.computeBoundingSphere();
  return geometry;
}
