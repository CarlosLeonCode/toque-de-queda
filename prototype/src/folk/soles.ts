import * as THREE from "three";

/** Half the side of the patch under somebody, and how high over the floor it lies. */
const HALF = 0.46, LIFT = 0.012;
/** Metres from the camera at which it begins to fade, and is gone. */
const FAR = { from: 16, to: 24 };

/** What people take from the light around their feet, where no sun reaches the
 *  floor: one soft patch each, all of them in one draw. */
export class Soles {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;
  private readonly spots: Float32Array;
  private readonly fades: Float32Array;

  constructor(private readonly count: number) {
    this.spots = new Float32Array(count * 12);
    this.fades = new Float32Array(count * 4);
    const geometry = new THREE.BufferGeometry(), corner: number[] = [], index: number[] = [];
    for (let i = 0; i < count; i++) {
      corner.push(-1, -1, 1, -1, 1, 1, -1, 1);
      const a = i * 4;
      index.push(a, a + 2, a + 1, a, a + 3, a + 2);
    }
    geometry.setAttribute("position", new THREE.BufferAttribute(this.spots, 3).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute("fade", new THREE.BufferAttribute(this.fades, 1).setUsage(THREE.DynamicDrawUsage));
    geometry.setAttribute("corner", new THREE.Float32BufferAttribute(corner, 2));
    geometry.setIndex(index);
    this.mesh = new THREE.Mesh(
      geometry,
      new THREE.ShaderMaterial({
        vertexShader: PATCH,
        fragmentShader: DARKEN,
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
    this.mesh.renderOrder = -4;
  }

  /** @param shown whether the feet of that one stand on the floor */
  set(i: number, { x, y, z }: THREE.Vector3, heading: number, away: number, shown: boolean): void {
    const { spots, fades } = this;
    const c = Math.cos(heading) * HALF, s = Math.sin(heading) * HALF;
    for (const [k, u, v] of CORNERS) {
      const at = i * 4 + k;
      spots[at * 3] = x + u * c + v * s;
      spots[at * 3 + 1] = y + LIFT;
      spots[at * 3 + 2] = z - u * s + v * c;
      fades[at] = shown ? 1 - THREE.MathUtils.smoothstep(away, FAR.from, FAR.to) : 0;
    }
  }

  flush(): void {
    const { geometry } = this.mesh;
    let any = false;
    for (let i = 0; i < this.count; i++) any ||= this.fades[i * 4]! > 0;
    this.mesh.visible = any;
    if (any) for (const name of ["position", "fade"]) geometry.getAttribute(name).needsUpdate = true;
  }

  dispose(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    this.mesh.material.dispose();
  }
}

const CORNERS = [[0, -1, -1], [1, 1, -1], [2, 1, 1], [3, -1, 1]] as const;

const PATCH = /* glsl */ `
  attribute float fade;
  attribute vec2 corner;
  varying vec2 vCorner;
  varying float vFade;
  void main() {
    vCorner = corner * ${HALF.toFixed(2)};
    vFade = fade;
    gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  }
`;

/** Two shoes side by side, and a little under the body. */
const DARKEN = /* glsl */ `
  varying vec2 vCorner;
  varying float vFade;
  void main() {
    vec2 foot = vec2( abs( vCorner.x ) - 0.1, vCorner.y * 0.8 );
    float near = 0.5 * exp( - dot( foot, foot ) / 0.016 ) + 0.3 * exp( - dot( vCorner, vCorner ) / 0.045 );
    gl_FragColor = vec4( vec3( pow( 1.0 - near * vFade, 0.4545 ) ), 1.0 );
  }
`;
