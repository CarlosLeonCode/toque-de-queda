import * as THREE from "three";
import { Clouds } from "./clouds";
import { LEVELS } from "./levels";
import { type Materials, STREET_LAMPS } from "./materials";
import { faltering } from "./power";

export type MoodName = "dia0" | "dia23";

interface Mood {
  sunElevation: number;
  /** Degrees off the street axis; the light comes from behind and to the left. */
  sunAzimuth: number;
  sun: THREE.Color;
  /** Width of the shadow edges, in metres. */
  softness: number;
  skyLight: THREE.Color;
  groundLight: THREE.Color;
  /** The same two in the rooms of the houses, where walls send it on and on. */
  roomSky: THREE.Color;
  roomGround: THREE.Color;
  /** How soon that soft light fades in corners and under eaves. */
  curve: number;
  reflection: THREE.Color;
  /** Haze and sky are authored as they should look on screen. */
  haze: THREE.Color;
  hazeReach: number;
  /** The air over the city around the street, and how much of it that hides. */
  veil: THREE.Color;
  veilMost: number;
  hill: THREE.Color;
  hillMass: number;
  zenith: THREE.Color;
  horizon: THREE.Color;
  clouds: number;
  lamps: number;
  sign: number;
}

const light = (hex: string, power: number) => new THREE.Color(`#${hex}`).multiplyScalar(power);

const MOODS: Record<MoodName, Mood> = {
  // The sunny afternoon of the concept image.
  dia0: {
    sunElevation: 26,
    sunAzimuth: 30,
    sun: light("ffe0a6", 7.6),
    softness: 0.028,
    skyLight: light("b0c2ea", 1.06),
    groundLight: light("ebc49e", 1.55),
    roomSky: light("b3cbea", 1.9),
    roomGround: light("e2c7a2", 1.9),
    curve: 2.1,
    reflection: light("93c3ee", 0.85),
    haze: light("7fa8d8", 1),
    hazeReach: 1200,
    veil: light("9ebce0", 1),
    veilMost: 0.5,
    hill: light("47535c", 1),
    hillMass: 0,
    zenith: light("3e7ed4", 1),
    horizon: light("a2d4fb", 1),
    clouds: 0,
    lamps: 0,
    sign: 0.6,
  },
  // Overcast, the last light of the day, something burning far away. It is dark
  // without being grey: what light there is keeps the colours clean.
  dia23: {
    sunElevation: 52,
    sunAzimuth: 38,
    sun: light("e6d6c0", 0.42),
    softness: 0.52,
    skyLight: light("8fa6c8", 0.52),
    groundLight: light("a2856a", 0.32),
    roomSky: light("8fa6c8", 0.52),
    roomGround: light("a2856a", 0.32),
    curve: 1.7,
    reflection: light("6f7f92", 0.35),
    haze: light("454a50", 1),
    hazeReach: 420,
    veil: light("454a50", 1),
    veilMost: 0,
    hill: light("161c24", 1),
    hillMass: 0.86,
    zenith: light("191f2a", 1),
    horizon: light("8a6a4a", 1),
    clouds: 1,
    lamps: 1,
    sign: 0.12,
  },
};

/** The first sun after all of it, low in the east; only the end of the story has it. */
const DAWN: Mood = {
  ...MOODS.dia23,
  sunElevation: 9,
  sunAzimuth: -78,
  sun: light("ffc08a", 5.2),
  softness: 0.08,
  skyLight: light("b4b6d8", 0.95),
  groundLight: light("e0a67c", 0.8),
  reflection: light("d8b4a4", 0.6),
  haze: light("c79a84", 1),
  hazeReach: 900,
  hill: light("5c5568", 1),
  hillMass: 0.3,
  zenith: light("4f74b4", 1),
  horizon: light("ffb87c", 1),
  clouds: 0.35,
  lamps: 0.15,
};

const SKY_VERTEX = /* glsl */ `
  varying vec3 vDirection;
  void main() {
    vDirection = position;
    gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * position, 1.0 );
    gl_Position.z = gl_Position.w * 0.999999;
  }
`;

const SKY_FRAGMENT = /* glsl */ `
  uniform vec3 uZenith;
  uniform vec3 uHorizon;
  uniform float uClouds;
  uniform float uTime;
  varying vec3 vDirection;

  float hash( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
  float noise( vec2 p ) {
    vec2 i = floor( p ), f = fract( p );
    f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 );
    return mix( mix( hash( i ), hash( i + vec2( 1, 0 ) ), f.x ), mix( hash( i + vec2( 0, 1 ) ), hash( i + vec2( 1, 1 ) ), f.x ), f.y );
  }
  float fbm( vec2 p, int octaves ) {
    float sum = 0.0, size = 0.5;
    for ( int i = 0; i < octaves; i ++ ) { sum += size * noise( p ); p = mat2( 1.6, 1.2, -1.2, 1.6 ) * p + 7.3; size *= 0.5; }
    return sum;
  }

  void main() {
    vec3 d = normalize( vDirection );
    float up = max( d.y, 0.0 );
    vec3 clear = mix( uHorizon, uZenith, smoothstep( -0.04, 0.66, up ) );
    if ( uClouds == 0.0 ) {
      gl_FragColor = vec4( clear, 1.0 );
      return;
    }

    // A low deck: seen from below it thickens towards the horizon.
    vec2 p = d.xz / ( up + 0.16 ) * 1.05 + uTime * vec2( 0.010, 0.004 );
    float warp = fbm( p * 0.8 + uTime * 0.004, 2 ) * 1.2;
    float body = fbm( p + warp * 1.7, 4 ) * 1.04;
    float belly = smoothstep( 0.30, 0.72, body );
    vec3 dark = uZenith;
    vec3 pale = mix( uZenith * 1.95, uHorizon, 0.22 );
    vec3 deck = mix( pale, dark, belly * 0.85 );
    deck = mix( deck, dark * 0.86, smoothstep( 0.35, 1.0, up ) * 0.55 );
    float glow = exp( - up * 5.2 );
    deck = mix( deck, uHorizon * ( 0.90 + 0.16 * ( 1.0 - belly ) ), glow * 0.88 );

    gl_FragColor = vec4( mix( clear, deck, uClouds ), 1.0 );
  }
`;

/** How much light a candle gives at a moment: it never goes out, and only moves a
 *  little. On purpose no wave here is faster than one in four seconds, for people
 *  with epilepsy. */
const burning = (time: number, lamp: number) => 0.92 + 0.05 * Math.sin(time * 1.5 + lamp * 2.1) + 0.03 * Math.sin(time * 0.83 + lamp * 4.7);

const SUN_REACH = 120;
/** Half the width of what the settings of the shadows were found for, in metres. */
const HALF = 41;
/** Lamps in the scene, wherever they hang. */
const LAMPS = STREET_LAMPS;
/** What a lamp shines like: a warm bulb, or the cold tube of a hospital. */
const BULB = 0xffb868, TUBE = 0xc8dcff;

export class Weather {
  /** The sun and the lamps, which are always in the scene. */
  readonly group = new THREE.Object3D();
  readonly dome: THREE.Mesh;
  readonly clouds: Clouds;
  /** Whether a city goes on around the level under it. */
  private city = false;
  readonly sun = new THREE.DirectionalLight();
  readonly fog = new THREE.FogExp2(0xffffff, 0);
  /** Haze as painted on screen, for shaders that write their colour as is. */
  readonly smokeHaze = new THREE.Color();
  /** The sky that still water shows from afar, as painted on screen. */
  readonly mirrored = new THREE.Color();
  name: MoodName = "dia23";
  /** Unit vector from the street to the sun. */
  readonly toSun = new THREE.Vector3();
  /** 0 is Day 0 and 1 is Day 23. */
  private mix = 1;
  /** The whole level fits one shadow map, so it never swims while walking. */
  private readonly centre = new THREE.Vector3();
  private half = HALF;
  private stride = 0;
  private readonly lamps: THREE.PointLight[];
  /** Which of them are candles. */
  private candles: number[] = [];
  private readonly sky: THREE.ShaderMaterial;
  private readonly now: Mood = structuredCloneMood(MOODS.dia23);

  constructor(
    private readonly materials: Materials,
    private readonly onShadows: () => void,
  ) {
    this.sky = new THREE.ShaderMaterial({
      vertexShader: SKY_VERTEX,
      fragmentShader: SKY_FRAGMENT,
      uniforms: { uZenith: { value: new THREE.Color() }, uHorizon: { value: new THREE.Color() }, uClouds: { value: 1 }, uTime: { value: 0 } },
      side: THREE.BackSide,
      depthWrite: false,
    });
    const dome = (this.dome = new THREE.Mesh(new THREE.IcosahedronGeometry(1, 5), this.sky));
    dome.frustumCulled = false;
    dome.renderOrder = 1; // after the opaque street, only where nothing covers it
    this.clouds = new Clouds(this.toSun, this.sky.uniforms.uHorizon as THREE.IUniform<THREE.Color>);

    const { sun } = this;
    sun.castShadow = true;
    this.lamps = Array.from({ length: LAMPS }, () => new THREE.PointLight(BULB, 0, 7.5, 1.6));
    this.group.add(sun, sun.target, ...this.lamps);
    this.over("street", []);
  }

  /** The sun and the lamps go to a level: these are the ones that it has. */
  over(level: string, lamps: THREE.Vector3[]): void {
    const { sun, centre } = this, { centre: [x, z], half, stride = 0, candles = [], cold = [], hills = [-1, 0] } = LEVELS[level]!.sky!;
    this.materials.air.uHillReach.value.set(...hills);
    this.city = hills[0] >= 0;
    this.half = half;
    this.stride = stride;
    this.candles = candles;
    sun.target.position.copy(centre.set(x, 0, z));
    Object.assign(sun.shadow.camera, { left: -half, right: half, top: half, bottom: -half, near: 20, far: 230 * (half / HALF) });
    sun.shadow.camera.updateProjectionMatrix();
    lamps.forEach((place, i) => {
      const lamp = this.lamps[i]!;
      lamp.position.copy(place).y -= 0.12;
      lamp.color.set(cold.includes(i) ? TUBE : BULB);
    });
    this.apply();
  }

  /** In a level longer than its shadows they go along with whoever looks.
   *  @returns whether they have moved */
  along({ x, z }: THREE.Vector3): boolean {
    const { stride, centre } = this;
    if (!stride || Math.hypot(x - centre.x, z - centre.z) < stride) return false;
    this.sun.target.position.copy(centre.set(x, 0, z));
    this.apply();
    return true;
  }

  set(name: MoodName, instantly = false): void {
    this.name = name;
    if (instantly) {
      this.mix = name === "dia23" ? 1 : 0;
      this.apply();
    }
  }

  private dawned = false;

  /** It gets light, and stays so. */
  dawn(): void {
    this.dawned = true;
    this.apply();
  }

  /** How readily the lamps of a zone go out, from 0 to 1; below 0 they hold. */
  mains = 0.36;

  /** How present Day 23 is, for effects that belong to it. */
  get gloom(): number {
    return THREE.MathUtils.smoothstep(this.mix, 0, 1);
  }

  /** Width of the shadow edges, in metres. */
  get softness(): number {
    return this.now.softness;
  }

  update(dt: number, time: number): void {
    this.sky.uniforms.uTime!.value = time;
    this.clouds.update(time, this.gloom);
    const goal = this.name === "dia23" ? 1 : 0;
    if (this.mix !== goal) {
      this.mix = THREE.MathUtils.clamp(this.mix + Math.sign(goal - this.mix) * (dt / 1.6), 0, 1);
      this.apply();
    }
    this.lamps.forEach((lamp, i) => {
      const power = this.now.lamps * (this.candles.includes(i) ? burning(time, i) : faltering(time, i, this.mains));
      lamp.intensity = power * LAMP_POWER;
      this.materials.heads[i]!.glow.value = 0.6 * (1 - this.now.lamps) + 2.3 * power;
    });
  }

  private apply(): void {
    const { now, sun, materials } = this;
    if (this.dawned) blend(now, DAWN, DAWN, 0);
    else blend(now, MOODS.dia0, MOODS.dia23, this.gloom);
    const up = THREE.MathUtils.degToRad(now.sunElevation);
    const side = THREE.MathUtils.degToRad(now.sunAzimuth);
    this.toSun.set(-Math.sin(side) * Math.cos(up), Math.sin(up), Math.cos(side) * Math.cos(up));
    const wide = this.half / HALF;
    sun.position.copy(this.toSun).multiplyScalar(SUN_REACH * wide).add(this.centre);
    sun.color.copy(now.sun);
    // Blurred shadows need no detail, and a coarse map filters smoother.
    const size = now.softness > 0.25 ? 1024 : 4096;
    if (sun.shadow.mapSize.x !== size) {
      sun.shadow.mapSize.set(size, size);
      sun.shadow.map?.dispose();
      sun.shadow.map = null;
    }
    sun.shadow.radius = (now.softness / (2 * this.half)) * size;
    sun.shadow.normalBias = (size === 1024 ? 0.11 : 0.035) * wide;
    sun.shadow.bias = size === 1024 ? -0.0014 : -0.0006;
    materials.air.uSkyLight.value.copy(now.skyLight);
    materials.air.uGroundLight.value.copy(now.groundLight);
    materials.air.uRoomSky.value.copy(now.roomSky);
    materials.air.uRoomGround.value.copy(now.roomGround);
    materials.air.uCurve.value = now.curve;
    materials.air.uReflection.value.copy(now.reflection);
    materials.glow.off.value = 0.6 * (1 - now.lamps);
    materials.glow.sign.value = now.sign;
    materials.air.uVeil.value.copy(now.veil).convertLinearToSRGB();
    materials.air.uVeilMost.value = this.city ? now.veilMost : 0;
    materials.air.uHill.value.copy(now.hill).convertLinearToSRGB();
    materials.air.uHillMass.value = now.hillMass;
    this.fog.color.copy(now.haze);
    this.fog.density = 1 / now.hazeReach;
    this.smokeHaze.copy(now.haze).convertLinearToSRGB();
    (this.sky.uniforms.uZenith!.value as THREE.Color).copy(now.zenith).convertLinearToSRGB();
    (this.sky.uniforms.uHorizon!.value as THREE.Color).copy(now.horizon).convertLinearToSRGB();
    this.sky.uniforms.uClouds!.value = now.clouds;
    this.mirrored.lerpColors(this.sky.uniforms.uHorizon!.value as THREE.Color, this.sky.uniforms.uZenith!.value as THREE.Color, 0.4);
    this.onShadows();
  }
}

const LAMP_POWER = 6.5;

function structuredCloneMood(mood: Mood): Mood {
  return Object.fromEntries(Object.entries(mood).map(([k, v]) => [k, v instanceof THREE.Color ? v.clone() : v])) as unknown as Mood;
}

function blend(out: Mood, a: Mood, b: Mood, t: number): void {
  for (const key of Object.keys(out) as (keyof Mood)[]) {
    const from = a[key], to = b[key], target = out[key];
    if (target instanceof THREE.Color) target.lerpColors(from as THREE.Color, to as THREE.Color, t);
    else (out as unknown as Record<string, number>)[key] = THREE.MathUtils.lerp(from as number, to as number, t);
  }
}
