import * as THREE from "three";
import { LEVELS } from "./levels";
import { BODY, bodyUniforms, type BodyUniforms, PLACE, PLACE_DECLARE } from "./shade";

/** Uniforms shared by everything that is drawn; mood.ts drives the sky's. */
export interface AirUniforms {
  uSkyLight: THREE.IUniform<THREE.Color>;
  uGroundLight: THREE.IUniform<THREE.Color>;
  /** The same two for the rooms of the houses. */
  uRoomSky: THREE.IUniform<THREE.Color>;
  uRoomGround: THREE.IUniform<THREE.Color>;
  uReflection: THREE.IUniform<THREE.Color>;
  uHill: THREE.IUniform<THREE.Color>;
  uHillMass: THREE.IUniform<number>;
  /** Metres from where to where the city around a level turns into that mass; below 0 without one. */
  uHillReach: THREE.IUniform<THREE.Vector2>;
  /** The air over the city around a level by day: its colour, as painted on screen,
   *  and how much of what is furthest it hides; 0 where there is none. */
  uVeil: THREE.IUniform<THREE.Color>;
  uVeilMost: THREE.IUniform<number>;
  /** How soon the sky's light fades where it hardly reaches: more on Day 0, whose shadows are deeper. */
  uCurve: THREE.IUniform<number>;
  /** Floor share of ambient light left in unlit corners: drops sharply at night so a flashlight matters. */
  uDarkest: THREE.IUniform<number>;
  /** Which of the two lights baked in the street counts: 1 for that of Day 0. */
  uNoon: THREE.IUniform<number>;
}

/** Where the soft light of a surface comes from: baked in its corners (one sky,
 *  or the five lights of a building), or measured where a body or a thing is. */
type Source = "sky" | "rooms" | "body" | "thing" | "house" | "leaf";
/** The houses are lit by the sky like the street, and by two lights more. */
const NUMBERS: Record<Source, number> = { sky: 0, house: 0, leaf: 0, rooms: 1, body: 2, thing: 3 };

/** Day, lamps, flames, the exit sign and the lift's own, in the builder's order. */
export const ROOM_LIGHTS = 5;

const DECLARE: Record<Source, string> = {
  sky: "attribute vec4 noon;\nuniform float uNoon;",
  rooms: "attribute vec4 lights;\nvarying vec4 vLights;",
  body: "uniform vec3 uStandLight;\nvarying vec4 vOwn;",
  thing: "varying vec4 vOwn;",
  house: "attribute vec4 lights;\nvarying vec4 vLights;",
  leaf: "attribute vec4 lights;\nvarying vec4 vLights;\nvarying vec4 vHouse;",
};

const HAND_OVER: Record<Source, string> = {
  // Beside the normal there is the light of Day 0.
  sky: "vTint.a = mix( tint.a, noon.w * 0.5 + 0.5, uNoon );",
  rooms: "vLights = lights;",
  body: "vOwn = vec4( uStandLight, 0.0 );",
  // Light where it lies, and how brightly it answers to being looked at.
  thing: "vOwn = getBatchingColor( getIndirectIndex( gl_DrawID ) );",
  house: "vLights = lights;",
  // Doors of all houses are one batch, each with the state of its house.
  leaf: "vLights = lights;\nvHouse = getBatchingColor( getIndirectIndex( gl_DrawID ) );",
};

const HOUSE: Partial<Record<Source, string>> = { house: "#define HOUSE uHouse\nuniform vec2 uHouse;", leaf: "#define HOUSE vHouse\nvarying vec4 vHouse;" };

const DECODE = /* glsl */ `
  attribute vec4 tint;
  varying vec4 vTint;
`;

const VARY = /* glsl */ `
  vTint = vec4( mix( pow( ( tint.rgb + 0.055 ) / 1.055, vec3( 2.4 ) ), tint.rgb / 12.92, vec3( lessThanEqual( tint.rgb, vec3( 0.04045 ) ) ) ), tint.a );
`;

const AIR = /* glsl */ `
  varying vec4 vTint;
  uniform vec3 uSkyLight;
  uniform vec3 uGroundLight;
  uniform vec3 uReflection;
  uniform float uGlow;
  uniform float uCurve;
  uniform float uDarkest;
  uniform vec3 uVeil;
  uniform float uVeilMost;
  uniform vec3 uHill;
  uniform float uHillMass;
  uniform vec2 uHillReach;
  #if SOURCE == 1
    varying vec4 vLights;
    uniform vec3 uRoomLights[ ${ROOM_LIGHTS} ];
  #elif SOURCE > 1
    varying vec4 vOwn;
    /** Whether what moves is under the sky, 0, or in the building, 1. */
    uniform float uInside;
  #endif

  #ifdef HOUSE
    varying vec4 vLights;
    uniform vec3 uRoomSky;
    uniform vec3 uRoomGround;
    /** What a house's lamps give at full byte. */
    uniform vec3 uBulbs;
    /** Baked sky: through the windows, and through the street door as far as it is open. */
    float houseSky() { return min( 1.0, sqrt( vTint.a * vTint.a + HOUSE.x * vLights.x * vLights.x ) ); }
  #endif

  /** There are two suns: the street's and the one that gets into the building.
   *  They stand in one scene, and everything answers to its own. */
  float share( int sun ) {
    #if defined( HOUSE )
      // Its roof casts a shadow, but the edges of a shadow map leak into rooms.
      return float( 1 - sun ) * smoothstep( 0.30, 0.62, houseSky() );
    #elif SOURCE == 0
      return float( 1 - sun );
    #elif SOURCE == 1
      return float( sun );
    #else
      return sun == 0 ? 1.0 - uInside : uInside;
    #endif
  }

  // Wide, evenly filtered shadow edges. A single loop on purpose: leaving early
  // when the first taps agree measured slower on Apple GPUs.
  #ifdef USE_SHADOWMAP
  float softShadow( sampler2DShadow map, vec2 size, float bias, float spread, vec4 at, float beyond ) {
    vec3 p = at.xyz / at.w;
    p.z += bias;
    if ( any( lessThan( p, vec3( 0.0 ) ) ) || any( greaterThan( p, vec3( 1.0 ) ) ) ) return beyond;
    float turn = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
    float sum = 0.0;
    for ( int i = 0; i < SHADOW_TAPS; i ++ ) sum += texture( map, vec3( p.xy + vogelDiskSample( i, SHADOW_TAPS, turn ) * spread / size, p.z ) );
    return sum / float( SHADOW_TAPS );
  }
  #endif
`;

const SHADOW_TAPS = 8;
/** Stock lighting loop with the wider filter in place of getShadow, and every sun
 *  and lamp only where it belongs. Past the edge of its map the street's sun
 *  shines and the building's does not. */
const LIGHTS = THREE.ShaderChunk.lights_fragment_begin
  .replace("#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct )", "#if ( NUM_POINT_LIGHTS > 0 ) && defined( RE_Direct ) && SOURCE != 1 && ! defined( HOUSE )")
  .replace("getPointLightInfo( pointLight, geometryPosition, directLight );", "getPointLightInfo( pointLight, geometryPosition, directLight );\ndirectLight.color *= share( 0 );")
  .replace(
    /\( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap\[ i \], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowIntensity, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord\[ i \] \) : 1\.0/,
    `share( UNROLLED_LOOP_INDEX ) > 0.0 ? share( UNROLLED_LOOP_INDEX ) * softShadow( directionalShadowMap[ i ], directionalLightShadow.shadowMapSize, directionalLightShadow.shadowBias, directionalLightShadow.shadowRadius, vDirectionalShadowCoord[ i ], float( 1 - UNROLLED_LOOP_INDEX ) ) * bodyShadow() : 0.0`,
  );

/** Share of the sky light that a baked corner keeps; it is stored as a square root.
 *  A little is always left, because no eye reads the inside of a shop as black. */
const DARKEST = 0.08, CURVE = 1.7;
export const skyShare = (baked: number): number => DARKEST + (1 - DARKEST) * baked ** CURVE;

/** Baked sky from which to which a spot of a house stands in the street. */
export const OUTDOORS = [0.75, 0.95] as const;

/** What eyes that are used to the dark still make out in a building. */
export const NIGHT = [0.012, 0.015, 0.021] as const;

/** Baked light replaces the ambient term. */
const AMBIENT = /* glsl */ `
  #include <lights_fragment_end>
  #if SOURCE == 1
    vec4 baked = vLights * vLights;
    vec3 ambient = vec3( ${NIGHT.map((c) => c.toFixed(4)).join(", ")} ) + uRoomLights[ 0 ] * baked.x + uRoomLights[ 1 ] * baked.y + uRoomLights[ 2 ] * baked.z + uRoomLights[ 3 ] * baked.w + uRoomLights[ 4 ] * vTint.a * vTint.a;
  #else
    float worldUp = dot( normal, ( viewMatrix * vec4( 0.0, 1.0, 0.0, 0.0 ) ).xyz );
    vec3 ambient = mix( uGroundLight, uSkyLight, worldUp * 0.5 + 0.5 );
  #endif
  #if defined( USE_SHADOWMAP ) && SOURCE != 2
    ambient *= bodyRoom( transformNormalByInverseViewMatrix( normal, viewMatrix ) );
  #endif
  #if SOURCE > 1
    // Indoors light comes from everywhere, a bit less from below.
    ambient = mix( ambient, vec3( 0.75 + 0.2 * ( worldUp + 1.0 ) ), uInside ) * vOwn.rgb;
    totalEmissiveRadiance += diffuseColor.rgb * vOwn.a;
  #elif defined( HOUSE )
    // The outer side of its doors stands in the street.
    ambient = mix( mix( uRoomGround, uRoomSky, worldUp * 0.5 + 0.5 ), ambient, smoothstep( ${OUTDOORS[0].toFixed(2)}, ${OUTDOORS[1].toFixed(2)}, vTint.a ) );
    ambient = ambient * mix( uDarkest, 1.0, pow( houseSky(), ${CURVE.toFixed(1)} ) ) + uBulbs * HOUSE.y * vLights.y * vLights.y;
  #elif SOURCE == 0
    ambient *= mix( uDarkest, 1.0, pow( vTint.a, uCurve ) );
  #endif
  reflectedLight.indirectDiffuse += diffuseColor.rgb * ambient;
  totalEmissiveRadiance += diffuseColor.rgb * uGlow;
`;

/** Shop windows mirror the street; from inside one looks through them. */
const GLASS = /* glsl */ `
  float facing = abs( dot( normalize( vViewPosition ), normal ) );
  float mirror = pow( 1.0 - facing, 3.0 );
  #if SOURCE == 1
    outgoingLight = mix( outgoingLight, uReflection, 0.18 + 0.6 * mirror );
    diffuseColor.a = mix( 0.13, 0.75, mirror );
  #else
    outgoingLight = mix( outgoingLight, uReflection * ( 0.35 + 0.65 * vTint.a ), 0.18 + 0.6 * mirror );
    diffuseColor.a = mix( 0.55, 0.92, mirror );
  #endif
  #include <opaque_fragment>
`;

/** Metres from where the air over a city counts, and how soon it is as thick as it
 *  gets. What one can walk to stays clean. */
const VEIL = { from: 60, reach: 150 };
const THROUGH_AIR = /* glsl */ `
  gl_FragColor.rgb = mix( gl_FragColor.rgb, uVeil, uVeilMost * ( 1.0 - exp( - max( 0.0, vFogDepth - ${VEIL.from.toFixed(1)} ) / ${VEIL.reach.toFixed(1)} ) ) );
`;

/** Aerial perspective: exponential, so the street stays clear and the hill fades. */
const HAZE = /* glsl */ `
  #ifdef USE_FOG
    gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, 1.0 - exp( - vFogDepth * fogDensity ) );
    ${THROUGH_AIR}
    // Under the clouds of Day 23 what stands behind the level turns dark, as all of the city does.
    if ( uHillReach.x >= 0.0 ) gl_FragColor.rgb = mix( gl_FragColor.rgb, uHill, uHillMass * smoothstep( uHillReach.x, uHillReach.y, vFogDepth ) );
  #endif
`;

/** Metres at which the air before the mountains behind a city is as thick as
 *  anywhere else. Nearer it is thicker, so that they stand apart from each other. */
const CITY = 1120;

/** The hill can turn into a dark mass under the clouds. The church keeps more
 *  of its own light, because it is what makes the silhouette Monserrate. Where a
 *  city goes on around the level, what is near keeps some colour, and what is
 *  furthest takes a little of the air. */
const HILL = /* glsl */ `
  float pale = smoothstep( 0.55, 0.80, min( vTint.r, min( vTint.g, vTint.b ) ) );
  float away = vFogDepth, mass = uHillMass;
  vec3 dark = uHill;
  if ( uHillReach.x >= 0.0 ) {
    #ifndef CITY
      away = ${CITY.toFixed(1)} * pow( away / ${CITY.toFixed(1)}, mix( 0.6, 1.0, min( 1.0, uHillMass * 1.17 ) ) );
    #endif
    mass *= smoothstep( uHillReach.x, uHillReach.y, vFogDepth );
    dark = mix( uHill, fogColor, 0.16 * smoothstep( 300.0, ${CITY.toFixed(1)}, vFogDepth ) );
  }
  float haze = 1.0 - exp( - away * fogDensity );
  gl_FragColor.rgb = mix( gl_FragColor.rgb, fogColor, haze * ( 1.0 - 0.6 * mass * pale ) );
  #ifdef CITY
    ${THROUGH_AIR}
  #endif
  gl_FragColor.rgb = mix( gl_FragColor.rgb, dark, mass * ( 1.0 - pale ) );
`;

interface Options {
  glass?: boolean;
  hill?: boolean;
  /** Of a hill: it is a piece of the city before it. */
  city?: boolean;
  /** The lights of a zone of the building. */
  rooms?: THREE.IUniform<THREE.Color[]>;
  /** Light where the body stands, since it has none of its own. */
  body?: THREE.IUniform<THREE.Color>;
  /** Things drawn as one batch, each with its light in the batch's colours. */
  thing?: boolean;
  /** The state of one house, or a batch where every piece has that of its own. */
  house?: HouseState | "each";
  /** For bodies and things: 1 in the building, 0 under the sky. */
  inside?: THREE.IUniform<number>;
}

export function airMaterial(air: AirUniforms & BodyUniforms, glow: THREE.IUniform<number>, options: Options = {}): THREE.MeshLambertMaterial {
  const material = new THREE.MeshLambertMaterial({ transparent: options.glass ?? false, depthWrite: !options.glass });
  const source: Source = options.body ? "body" : options.thing ? "thing" : options.rooms ? "rooms" : options.house ? (options.house === "each" ? "leaf" : "house") : "sky";
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, air, { uGlow: glow });
    if (options.body) shader.uniforms.uStandLight = options.body;
    if (options.rooms) Object.assign(shader.uniforms, { uRoomLights: options.rooms, uReflection: ROOM_REFLECTION });
    if (options.house) shader.uniforms.uBulbs = BULBS;
    if (options.house && options.house !== "each") shader.uniforms.uHouse = options.house;
    if (options.inside) shader.uniforms.uInside = options.inside;
    const declare = `#define SOURCE ${NUMBERS[source]}\n${HOUSE[source] ?? ""}\n${AIR}${BODY}\n${options.city ? "#define CITY" : ""}`;
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", `#include <common>\n${DECODE}${DECLARE[source]}\n${PLACE_DECLARE}`)
      .replace("#include <color_vertex>", `${VARY}\n${HAND_OVER[source]}`)
      .replace("#include <shadowmap_vertex>", PLACE);
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <shadowmap_pars_fragment>", `#include <shadowmap_pars_fragment>\n#define SHADOW_TAPS ${SHADOW_TAPS}\n${declare}`)
      .replace("#include <lights_fragment_begin>", LIGHTS)
      .replace("#include <color_fragment>", "diffuseColor.rgb *= vTint.rgb;")
      .replace("#include <lights_fragment_end>", AMBIENT)
      .replace("#include <fog_fragment>", options.hill ? HILL : HAZE);
    if (options.glass) shader.fragmentShader = shader.fragmentShader.replace("#include <opaque_fragment>", GLASS);
  };
  material.customProgramCacheKey = () => `air-${source}${options.glass ? "-glass" : options.city ? "-city" : options.hill ? "-hill" : ""}`;
  return material;
}

/** How far the street door of a house is open, and how strong its lamps are. */
export type HouseState = THREE.IUniform<THREE.Vector2>;
const BULB = new THREE.Color("#ffc98a");
/** What the lamps of the houses give, and how brightly they shine themselves. */
export const BULBS = { value: BULB.clone() };
const BULB_GLOW = { value: 0 };
let bulbScale = 1;
/** @param scale strength of the baked lamps at full byte */
export const tuneBulbs = (scale: number): void => void (bulbScale = scale);
/** @param power 0 without mains, as on Day 23, and 1 with them */
export function powerHouses(power: number): void {
  BULBS.value.copy(BULB).multiplyScalar(bulbScale * power);
  BULB_GLOW.value = 1.3 * power;
}

/** @param state of the house, or "each" for the doors of all of them */
export function houseMaterial({ air }: Materials, surface: "solid" | "glass" | "bulb", state: HouseState | "each"): THREE.MeshLambertMaterial {
  return airMaterial(air, surface === "bulb" ? BULB_GLOW : { value: 0 }, { house: state, glass: surface === "glass" });
}

const ROOM_REFLECTION = { value: new THREE.Color("#c4d3de").multiplyScalar(0.16) };

/** Lamps in the street that still have power on Day 23. */
export const STREET_LAMPS = Math.max(...Object.values(LEVELS).map(({ sky }) => sky?.powered.length ?? 0));

/** What the slots of a mesh turn into. */
export type Surface = "solid" | "hill" | "city" | "glass" | "lampOn" | "lampOff" | "sign" | "pane";
export type Surfaces = Record<Surface, THREE.MeshLambertMaterial>;

/** Stretches of the building that are drawn and coloured on their own: the flat,
 *  the neighbours' ones, the hallway, those on the way down, stairs, lobby, shaft,
 *  and the lift with its leaves. */
export const ZONES = ["flat", "501", "503", "401", "hall", "between", "stairs", "lobby", "shaft", "cabin", "leaf"] as const;
export type Zone = (typeof ZONES)[number];

export interface Materials {
  air: AirUniforms & BodyUniforms;
  glow: Record<"off" | "sign" | "flame" | "pane", THREE.IUniform<number>>;
  street: Surfaces;
  /** The street lamps that still get some power, each with its own glow. */
  heads: { glow: THREE.IUniform<number>; surface: THREE.MeshLambertMaterial }[];
  /** In a building the lamps of a zone share theirs. */
  zones: Record<Zone, { lights: THREE.IUniform<THREE.Color[]>; glow: THREE.IUniform<number>; surfaces: Surfaces }>;
}

export function createMaterials(): Materials {
  const air: AirUniforms & BodyUniforms = {
    uSkyLight: { value: new THREE.Color() },
    uGroundLight: { value: new THREE.Color() },
    uRoomSky: { value: new THREE.Color() },
    uRoomGround: { value: new THREE.Color() },
    uReflection: { value: new THREE.Color() },
    uHill: { value: new THREE.Color() },
    uHillMass: { value: 0 },
    uHillReach: { value: new THREE.Vector2(-1, 0) },
    uVeil: { value: new THREE.Color() },
    uVeilMost: { value: 0 },
    uCurve: { value: CURVE },
    uDarkest: { value: DARKEST },
    uNoon: { value: 0 },
    ...bodyUniforms(),
  };
  const none = { value: 0 };
  const glow = { off: { value: 0 }, sign: { value: 0 }, flame: { value: 1.3 }, pane: { value: 0.16 } };
  const building = () => {
    const lights = { value: Array.from({ length: ROOM_LIGHTS }, () => new THREE.Color()) };
    const wall = airMaterial(air, none, { rooms: lights });
    const flame = airMaterial(air, glow.flame, { rooms: lights });
    const power = { value: 0 };
    const bulb = airMaterial(air, power, { rooms: lights });
    const glass = airMaterial(air, none, { glass: true, rooms: lights });
    const pane = airMaterial(air, glow.pane, { rooms: lights });
    // Walls are single faces that have to stop the sun from whichever side it
    // comes, and a few small details were modelled facing in.
    wall.side = flame.side = bulb.side = pane.side = THREE.DoubleSide;
    wall.fog = flame.fog = bulb.fog = pane.fog = glass.fog = false;
    return { lights, glow: power, surfaces: { solid: wall, hill: wall, city: wall, glass, lampOn: bulb, lampOff: wall, sign: flame, pane } };
  };
  const heads = Array.from({ length: STREET_LAMPS }, () => {
    const power = { value: 0 };
    return { glow: power, surface: airMaterial(air, power) };
  });
  return {
    air,
    glow,
    heads,
    street: {
      solid: airMaterial(air, none),
      pane: airMaterial(air, none),
      hill: airMaterial(air, none, { hill: true }),
      city: airMaterial(air, none, { hill: true, city: true }),
      glass: airMaterial(air, none, { glass: true }),
      lampOn: heads[0]!.surface,
      lampOff: airMaterial(air, glow.off),
      sign: airMaterial(air, glow.sign),
    },
    zones: Object.fromEntries(ZONES.map((zone) => [zone, building()])) as Materials["zones"],
  };
}
