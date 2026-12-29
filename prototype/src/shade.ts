import * as THREE from "three";
import type { Father } from "./father";
import type { Climate } from "./climate";

/** What the player's body takes from the light around it; shade.ts drives them. */
export interface BodyUniforms {
  /** Depth of the body alone as the sun sees it, and the way into that map. */
  uBodyMap: THREE.IUniform<THREE.DepthTexture | null>;
  uBodyMatrix: THREE.IUniform<THREE.Matrix4>;
  /** Depth of the body's axis along the map (offset, slope), softness in map widths, map depth in metres. */
  uBodySun: THREE.IUniform<THREE.Vector4>;
  /** Point on the floor below the body and its height; 0 when nobody shows. */
  uBodyStand: THREE.IUniform<THREE.Vector4>;
  /** Heel and toes of each shoe. */
  uBodyFeet: THREE.IUniform<THREE.Vector3[]>;
}

export function bodyUniforms(): BodyUniforms {
  return {
    uBodyMap: { value: null },
    uBodyMatrix: { value: new THREE.Matrix4() },
    uBodySun: { value: new THREE.Vector4(0, 0, 0, 1) },
    uBodyStand: { value: new THREE.Vector4() },
    uBodyFeet: { value: [0, 1, 2, 3].map((i) => new THREE.Vector3(i, -9, 0)) },
  };
}

const BODY_TAPS = 12;

export const PLACE_DECLARE = /* glsl */ `
  #ifdef USE_SHADOWMAP
  varying vec3 vPlace;
  #endif
`;

export const PLACE = /* glsl */ `
  #include <shadowmap_vertex>
  #ifdef USE_SHADOWMAP
    vPlace = worldPosition.xyz;
  #endif
`;

/** The level's shadow map is drawn once, without the player. His own small map
 *  shades the same sunlight, and simple solids stand in for him in the sky light. */
export const BODY = /* glsl */ `
  #define BODY_TAPS ${BODY_TAPS}
  #ifdef USE_SHADOWMAP
  varying vec3 vPlace;
  uniform sampler2DShadow uBodyMap;
  uniform mat4 uBodyMatrix;
  uniform vec4 uBodySun;
  uniform vec4 uBodyStand;
  uniform vec3 uBodyFeet[ 4 ];

  float bodyShadow() {
    if ( uBodyStand.w == 0.0 ) return 1.0;
    vec3 p = ( uBodyMatrix * vec4( vPlace, 1.0 ) ).xyz;
    if ( any( lessThan( p, vec3( 0.0 ) ) ) || any( greaterThan( p.xy, vec2( 1.0 ) ) ) ) return 1.0;
    // Edges soften with the distance to the part of him that casts them.
    float away = max( 0.0, ( p.z - uBodySun.x - uBodySun.y * p.y ) * uBodySun.w );
    float spread = uBodySun.z * clamp( away * 0.7, 0.12, 1.2 );
    float z = min( p.z, 1.0 ) - 0.012 / uBodySun.w - spread * 0.35;
    float turn = interleavedGradientNoise( gl_FragCoord.xy ) * PI2;
    float sum = 0.0;
    for ( int i = 0; i < BODY_TAPS; i ++ ) sum += texture( uBodyMap, vec3( p.xy + vogelDiskSample( i, BODY_TAPS, turn ) * spread, z ) );
    return sum / float( BODY_TAPS );
  }

  float shoe( vec3 heel, vec3 toe, vec3 up ) {
    vec3 along = toe - heel;
    vec3 way = heel + along * clamp( dot( vPlace - heel, along ) / dot( along, along ), 0.0, 1.0 ) - vPlace;
    float gap = dot( way, way );
    return max( 0.0, dot( up, way ) / sqrt( gap ) * 0.5 + 0.5 ) * min( 1.0, 0.0075 / gap );
  }

  /** Share of the sky he leaves to a point beside him: a post and two shoes. */
  float bodyRoom( vec3 up ) {
    if ( uBodyStand.w == 0.0 ) return 1.0;
    vec2 way = uBodyStand.xz - vPlace.xz;
    float gap = length( way );
    if ( gap > 2.2 ) return 1.0;
    float rise = vPlace.y - uBodyStand.y;
    float above = max( 0.0, uBodyStand.w - rise );
    float width = 0.21 / max( gap, 0.21 );
    float tall = above * above / ( above * above + gap * gap );
    float facing = max( 0.0, dot( up.xz, way / max( gap, 1e-3 ) ) );
    float post = width * tall * ( 0.72 * max( 0.0, up.y ) + 0.62 * facing ) * ( 1.0 - smoothstep( 1.2, 2.2, gap ) );
    float shoes = shoe( uBodyFeet[ 0 ], uBodyFeet[ 1 ], up ) + shoe( uBodyFeet[ 2 ], uBodyFeet[ 3 ], up );
    return ( 1.0 - post ) * ( 1.0 - min( 0.8, 0.75 * shoes ) );
  }
  #endif
`;


const HALF = 1.25; // metres around the middle of the body, arms and stride included
const TO_UV = new THREE.Matrix4().set(0.5, 0, 0, 0.5, 0, 0.5, 0, 0.5, 0, 0, 0.5, 0.5, 0, 0, 0, 1);

/** Draws the body, and only the body, as the sun sees it. The street's own map
 *  costs too much to redraw while he walks; this is one small draw per frame. */
export class BodyShade {
  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.OrthographicCamera(-HALF, HALF, HALF, -HALF, 0, HALF * 2);
  private target: THREE.WebGLRenderTarget | null = null;

  constructor(
    private readonly uniforms: BodyUniforms,
    private readonly father: Father,
  ) {
    const silhouette = father.copy(new THREE.MeshBasicMaterial({ colorWrite: false, side: THREE.DoubleSide }));
    this.scene.add(silhouette);
  }

  update(renderer: THREE.WebGLRenderer, climate: Pick<Climate, "toSun" | "softness">): void {
    const { uBodyMap, uBodyMatrix, uBodySun, uBodyStand, uBodyFeet } = this.uniforms;
    const { father, camera } = this;
    uBodyStand.value.w = father.group.visible ? father.height : 0;
    if (!father.group.visible) return;
    const { x, y, z } = father.group.position;
    uBodyStand.value.set(x, y, z, father.height);
    father.shoes(uBodyFeet.value);

    const { toSun, softness } = climate;
    camera.position.set(x, y + 0.9, z).addScaledVector(toSun, HALF);
    camera.lookAt(x, y + 0.9, z);
    camera.updateMatrixWorld();
    uBodyMatrix.value.multiplyMatrices(TO_UV, camera.projectionMatrix).multiply(camera.matrixWorldInverse);
    // His axis is a line in the map: up the map it comes closer to the sun.
    const rise = Math.hypot(toSun.x, toSun.z);
    uBodySun.value.set(0.5 + (0.5 * toSun.y) / rise, -toSun.y / rise, softness / (2 * HALF), 2 * HALF);

    const size = softness > 0.25 ? 96 : 512; // the wider the blur, the coarser and smoother
    if (this.target?.width !== size) {
      this.target?.dispose();
      const depth = new THREE.DepthTexture(size, size, THREE.UnsignedIntType);
      depth.compareFunction = THREE.LessEqualCompare;
      depth.minFilter = depth.magFilter = THREE.LinearFilter;
      this.target = new THREE.WebGLRenderTarget(size, size, { depthTexture: depth });
      uBodyMap.value = depth;
    }
    renderer.setRenderTarget(this.target);
    renderer.render(this.scene, camera);
    renderer.setRenderTarget(null);
  }
}
