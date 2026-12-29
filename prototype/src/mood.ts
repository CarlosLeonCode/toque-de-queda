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
  /** Ambient floor kept in unlit corners and interiors (lower at night so flashlights matter). */
  darkest: number;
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
    darkest: 0.08,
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
  // Overcast dusk, last warm light of the day: moody and dark without turning grey,
  // keeping flat colours alive and carving relief across the cobbles.
  dia23: {
    sunElevation: 15,
    sunAzimuth: 34,
    sun: light("ffb673", 1.45),
    softness: 0.2,
    skyLight: light("7492c2", 0.52),
    groundLight: light("986c52", 0.36),
    roomSky: light("758eb0", 0.44),
    roomGround: light("8c6e58", 0.3),
    curve: 1.8,
    darkest: 0.05,
    reflection: light("6f82a0", 0.38),
    haze: light("454a5c", 1),
    hazeReach: 440,
    veil: light("454a5c", 1),
    veilMost: 0,
    hill: light("192130", 1),
    hillMass: 0.76,
    zenith: light("1b2840", 1),
    horizon: light("c96f3e", 1),
    clouds: 0.94,
    lamps: 0.88,
    sign: 0.16,
  },
};

/** Overcast afternoon on Day 23+ before dusk sets in. */
const AFTERNOON: Mood = {
  ...MOODS.dia23,
  sunElevation: 32,
  sunAzimuth: 32,
  sun: light("ffe2be", 2.35),
  softness: 0.16,
  skyLight: light("9ab5da", 0.88),
  groundLight: light("ab9077", 0.64),
  roomSky: light("9db2cc", 0.72),
  roomGround: light("aa927b", 0.56),
  curve: 1.55,
  darkest: 0.085,
  reflection: light("8ba3bf", 0.55),
  haze: light("6f7c92", 1),
  hazeReach: 720,
  hill: light("2e3a4d", 1),
  hillMass: 0.45,
  zenith: light("3e5270", 1),
  horizon: light("b89a82", 1),
  clouds: 0.82,
  lamps: 0.22,
  sign: 0.22,
};

/** Deep Bogotá night: cool moonlight silhouettes and warm glowing lamps; a flashlight is essential. */
const NIGHT: Mood = {
  ...MOODS.dia23,
  sunElevation: 38,
  sunAzimuth: 52,
  sun: light("6d89bd", 0.2),
  softness: 0.32,
  skyLight: light("2c3e5e", 0.15),
  groundLight: light("171d2a", 0.07),
  roomSky: light("222e46", 0.11),
  roomGround: light("141923", 0.05),
  curve: 2.6,
  darkest: 0.014,
  reflection: light("26344d", 0.14),
  haze: light("090d16", 1),
  hazeReach: 230,
  hill: light("060910", 1),
  hillMass: 0.92,
  zenith: light("060a14", 1),
  horizon: light("141f33", 1),
  clouds: 0.88,
  lamps: 1,
  sign: 0.3,
};

/** Seconds for a full playable transition from overcast afternoon (0) to deep night (1). */
const DAY_SPAN = 360;
/** Default starting point on Day 23+ (late afternoon) and for late/urgent zones. */
const START_PHASE = 0.18;
const LATE_PHASE = 0.56;
/** Only re-upload uniforms/shadows when phase moves meaningfully. */
const PHASE_STEP = 0.004;

/** The first sun after all of it, low in the east; only the end of the story has it. */
const DAWN: Mood = {
  ...MOODS.dia23,
  sunElevation: 9,
  sunAzimuth: -78,
  sun: light("ffc08a", 5.2),
  softness: 0.08,
  skyLight: light("b4b6d8", 0.95),
  groundLight: light("e0a67c", 0.8),
  darkest: 0.07,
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
  /** Time of day on Day 23+: 0 overcast afternoon, 0.5 warm dusk, 1 deep night. */
  private phase = START_PHASE;
  private appliedPhase = START_PHASE;
  private readonly dayNow: Mood = structuredCloneMood(AFTERNOON);
  /** Whether the day clock advances (paused in lobby, map, and Day 0). */
  flowing = false;
  /** Set true by tests/dev controls so automatic progression holds still until reset. */
  private pinned = false;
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
    if (!this.pinned && LEVELS[level]!.late && this.phase < LATE_PHASE) {
      this.phase = this.appliedPhase = LATE_PHASE;
    }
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

  /** Jump to a specific time of day (0 afternoon, 0.5 dusk, 1 deep night). */
  setTime(phase: number): void {
    this.pinned = true;
    this.phase = this.appliedPhase = THREE.MathUtils.clamp(phase, 0, 1);
    this.apply();
  }

  /** Reset the day clock when waking up after sleeping. */
  resetDay(phase = START_PHASE): void {
    this.pinned = false;
    this.phase = this.appliedPhase = THREE.MathUtils.clamp(phase, 0, 1);
    this.apply();
  }

  /** Current time-of-day progress on Day 23+ (0 afternoon -> 1 deep night). */
  get time(): number {
    return this.phase;
  }

  /** Effective darkness right now (0 on Day 0 / Dawn, 0..1 on Day 23+). */
  get darkness(): number {
    return this.dawned ? 0 : this.gloom * this.phase;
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
    let changed = false;
    if (this.mix !== goal) {
      this.mix = THREE.MathUtils.clamp(this.mix + Math.sign(goal - this.mix) * (dt / 1.6), 0, 1);
      changed = true;
    }
    if (this.flowing && !this.pinned && !this.dawned && this.name === "dia23" && this.phase < 1) {
      this.phase = Math.min(1, this.phase + dt / DAY_SPAN);
      if (this.phase - this.appliedPhase >= PHASE_STEP || this.phase === 1) {
        this.appliedPhase = this.phase;
        changed = true;
      }
    }
    if (changed) this.apply();
    const lampPower = THREE.MathUtils.lerp(LAMP_POWER, LAMP_NIGHT, THREE.MathUtils.smoothstep(this.darkness, 0.4, 1));
    const bulbGlow = THREE.MathUtils.lerp(2.2, 3.1, THREE.MathUtils.smoothstep(this.darkness, 0.4, 1));
    this.lamps.forEach((lamp, i) => {
      const power = this.now.lamps * (this.candles.includes(i) ? burning(time, i) : faltering(time, i, this.mains));
      lamp.intensity = power * lampPower;
      this.materials.heads[i]!.glow.value = 0.6 * (1 - this.now.lamps) + bulbGlow * power;
    });
  }

  private apply(): void {
    const { now, dayNow, sun, materials } = this;
    if (this.dawned) blend(now, DAWN, DAWN, 0);
    else {
      if (this.phase < 0.5) blend(dayNow, AFTERNOON, MOODS.dia23, THREE.MathUtils.smoothstep(this.phase * 2, 0, 1));
      else blend(dayNow, MOODS.dia23, NIGHT, THREE.MathUtils.smoothstep((this.phase - 0.5) * 2, 0, 1));
      blend(now, MOODS.dia0, dayNow, this.gloom);
    }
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
    materials.air.uDarkest.value = now.darkest;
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

const LAMP_POWER = 11.5;
const LAMP_NIGHT = 15.5;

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
