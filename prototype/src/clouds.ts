import * as THREE from "three";

/** The few clouds of Day 0: each one mass with large faces, a peak or two off its
 *  middle, a flat belly and thin ends. They stand as far away as the sky itself,
 *  all of them in one draw. */

/** Where a cloud stands and how large it looks, in degrees: its bearing from
 *  Monserrate (-z) towards +x, how high its belly is, and how wide it is. */
type Place = [bearing: number, up: number, wide: number];

/** One or two for wherever one looks. Monserrate and its slopes stay free. */
const PLACES: Place[] = [
  [83, 21, 21], [111, 26, 23], [99, 13.5, 12], [71, 12.5, 6],
  [147, 15, 9], [168, 25, 22], [198, 14, 13],
  [236, 14, 12], [259, 21.5, 21], [289, 28, 17], [309, 14, 9],
  [340, 33, 19], [33, 25, 16],
];

/** The crest of a cloud from one thin end to the other: how far along it, and how
 *  high, both as shares of its width. Few corners on purpose: its faces are large. */
type Crest = readonly (readonly [along: number, high: number])[];
const CRESTS: readonly Crest[] = [
  [[-0.5, 0], [-0.375, 0.03], [-0.29, 0.088], [-0.205, 0.094], [-0.125, 0.182], [-0.035, 0.188], [0.045, 0.098], [0.13, 0.074], [0.215, 0.088], [0.305, 0.036], [0.5, 0]],
  [[-0.5, 0], [-0.4, 0.052], [-0.3, 0.09], [-0.215, 0.076], [-0.14, 0.158], [-0.02, 0.176], [0.055, 0.084], [0.155, 0.118], [0.245, 0.106], [0.33, 0.034], [0.5, 0]],
  [[-0.5, 0], [-0.31, 0.034], [-0.17, 0.06], [-0.07, 0.136], [0.045, 0.118], [0.15, 0.052], [0.27, 0.036], [0.5, 0]],
];
/** From the crest down the side that one sees, and in under the belly: how far
 *  out, how high, and how low, as shares of its depth, its crest and its belly. */
const SECTION = [[0.35, 0.92, 0], [-0.38, 0.74, 0], [-1, 0.16, -0.1], [-0.62, 0, 1], [0.7, 0, 0.8]] as const;

const FAR = 1000;
/** Radians that they move to and fro, and how slowly. */
const DRIFT = { reach: 0.09, pace: 0.006 };

const VERTEX = /* glsl */ `
  attribute vec2 own; // 0 to 1 through its depth, and its place in the row
  uniform float uTime;
  uniform vec3 uToSun;
  varying vec3 vColor;
  varying float vUp;
  void main() {
    float turn = ${DRIFT.reach.toFixed(3)} * sin( uTime * ${DRIFT.pace.toFixed(4)} + own.y * 2.4 );
    mat3 drift = mat3( cos( turn ), 0.0, - sin( turn ), 0.0, 1.0, 0.0, sin( turn ), 0.0, cos( turn ) );
    vec3 at = drift * position, n = drift * normal;
    vUp = normalize( at ).y;
    vColor = mix( vec3( 0.690, 0.745, 0.885 ), vec3( 0.835, 0.866, 0.950 ), smoothstep( -0.5, 0.35, n.y ) );
    vColor = mix( vColor, vec3( 1.0, 0.985, 0.955 ), smoothstep( 0.05, 0.85, dot( n, uToSun ) ) );
    // Like the sky they turn with the eye but never come closer, and stand
    // behind everything there is; a peak still hides what is behind it.
    gl_Position = projectionMatrix * vec4( mat3( viewMatrix ) * at, 1.0 );
    gl_Position.z = gl_Position.w * ( 0.999975 + 0.0000235 * own.x );
  }
`;

const FRAGMENT = /* glsl */ `
  uniform vec3 uHorizon;
  uniform float uShown;
  varying vec3 vColor;
  varying float vUp;
  void main() {
    float air = 1.0 - smoothstep( 0.12, 0.42, vUp );
    gl_FragColor = vec4( mix( vColor, uHorizon, 0.45 * air ), uShown );
  }
`;

/** Always the same number between 0 and 1 for the same three. */
const chance = (a: number, b: number, c: number) => {
  const n = Math.sin(a * 127.1 + b * 311.7 + c * 74.7) * 43758.5453;
  return n - Math.floor(n);
};

function shape(): THREE.BufferGeometry {
  const position: number[] = [], own: number[] = [];
  const out = new THREE.Vector3();
  PLACES.forEach(([bearing, up, wide], c) => {
    const [a, e] = [bearing, up].map(THREE.MathUtils.degToRad) as [number, number];
    const span = 2 * FAR * Math.tan(THREE.MathUtils.degToRad(wide / 2));
    out.set(Math.sin(a), Math.tan(e), -Math.cos(a)).multiplyScalar(FAR * Math.cos(e));
    const crest = CRESTS[wide < 14 ? 2 : c % 2]!, side = chance(c, 0, 1) < 0.5 ? -1 : 1;
    const row = crest.map(([along, high], i) => {
      const grown = high * (0.88 + 0.26 * chance(c, i, 5)), end = i === 0 || i === crest.length - 1;
      const deep = end ? 0 : 0.03 + grown * 0.42, low = end ? 0 : 0.02 + 0.012 * chance(c, i, 6);
      return SECTION.map(([far, rise, hang], k): [number, number, number] => [
        along * side + (end ? 0 : 0.035 * (chance(c, i, k + 10) - 0.5)),
        // Seen from down here a flat belly would hang where the cloud is deep.
        grown * rise * (1 + 0.16 * (chance(c, i, k + 20) - 0.5)) - low * hang + deep * far * Math.tan(e),
        deep * far,
      ]);
    });
    if (side < 0) row.reverse();
    const put = (corner: [number, number, number]) => {
      const [x, y, z] = corner.map((n) => n * span) as [number, number, number];
      // To the left as one looks at it, up, and away.
      position.push(out.x - Math.cos(a) * x + Math.sin(a) * z, out.y + y, out.z - Math.sin(a) * x - Math.cos(a) * z);
      own.push(THREE.MathUtils.clamp(corner[2] / 0.3 + 0.5, 0, 1), c);
    };
    for (let i = 0; i + 1 < row.length; i++) {
      for (let k = 0; k + 1 < SECTION.length; k++) {
        const [p, q, r, s] = [row[i]![k]!, row[i + 1]![k]!, row[i + 1]![k + 1]!, row[i]![k + 1]!];
        // Which way a face is folded changes from one to the next.
        for (const corner of chance(c, i, k + 30) < 0.5 ? [p, q, r, p, r, s] : [p, q, s, q, r, s]) put(corner);
      }
    }
  });
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute("own", new THREE.Float32BufferAttribute(own, 2));
  geometry.computeVertexNormals(); // no corner is shared: every face has its own
  return geometry;
}

export class Clouds {
  readonly mesh: THREE.Mesh<THREE.BufferGeometry, THREE.ShaderMaterial>;

  /** @param horizon colour of the sky down there, as painted on screen */
  constructor(toSun: THREE.Vector3, horizon: THREE.IUniform<THREE.Color>) {
    const material = new THREE.ShaderMaterial({
      vertexShader: VERTEX,
      fragmentShader: FRAGMENT,
      uniforms: { uTime: { value: 0 }, uShown: { value: 0 }, uToSun: { value: toSun }, uHorizon: horizon },
      transparent: true,
      side: THREE.DoubleSide,
    });
    this.mesh = new THREE.Mesh(shape(), material);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1;
  }

  /** @param gloom 0 on Day 0, and 1 on Day 23, which has a sky of its own */
  update(time: number, gloom: number): void {
    const { uTime, uShown } = this.mesh.material.uniforms;
    this.mesh.visible = gloom < 0.98;
    uTime!.value = time;
    uShown!.value = 1 - gloom;
  }
}
