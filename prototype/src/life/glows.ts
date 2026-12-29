import * as THREE from "three";

/** Small lights that shine by themselves, as soft discs that always look at the eye,
 *  in one draw. They light nothing else: the zones have no room for more lamps. */
export class Glows {
  readonly points: THREE.Points;
  private readonly at: THREE.BufferAttribute;
  private readonly color: THREE.BufferAttribute;
  private readonly size: THREE.BufferAttribute;

  constructor(count: number) {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute("position", (this.at = new THREE.BufferAttribute(new Float32Array(count * 3), 3)));
    geometry.setAttribute("shine", (this.color = new THREE.BufferAttribute(new Float32Array(count * 3), 3)));
    geometry.setAttribute("wide", (this.size = new THREE.BufferAttribute(new Float32Array(count), 1)));
    this.points = new THREE.Points(
      geometry,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        blending: THREE.AdditiveBlending,
        uniforms: { uPixels: { value: 900 } },
        vertexShader: /* glsl */ `
          attribute vec3 shine;
          attribute float wide;
          uniform float uPixels;
          varying vec3 vShine;
          varying float vCore;
          void main() {
            vec4 seen = modelViewMatrix * vec4( position, 1.0 );
            gl_Position = projectionMatrix * seen;
            float size = uPixels * wide / max( 0.2, - seen.z );
            // Far away it stays a point, and only grows weaker.
            gl_PointSize = clamp( size, 2.5, 220.0 );
            vShine = shine * min( 1.0, size / 2.5 + 0.25 ) * exp( - max( 0.0, - seen.z - 80.0 ) * 0.0025 );
            vCore = 1.0 - smoothstep( 3.0, 14.0, gl_PointSize );
          }
        `,
        fragmentShader: /* glsl */ `
          varying vec3 vShine;
          varying float vCore;
          void main() {
            float d = length( gl_PointCoord - 0.5 ) * 2.0;
            float halo = pow( max( 0.0, 1.0 - d ), 2.4 );
            gl_FragColor = vec4( vShine * mix( halo + 0.9 * smoothstep( 0.16, 0.05, d ), 1.0 - smoothstep( 0.5, 1.0, d ), vCore ), 1.0 );
          }
        `,
      }),
    );
    this.points.frustumCulled = false;
    this.points.renderOrder = 4;
    this.points.name = "glows";
    this.points.onBeforeRender = (renderer, _, camera) => {
      const lens = (camera as THREE.PerspectiveCamera).projectionMatrix.elements[5]!;
      (this.points.material as THREE.ShaderMaterial).uniforms.uPixels!.value = (renderer.domElement.height * lens) / 2;
    };
  }

  place(i: number, x: number, y: number, z: number, wide: number): void {
    this.at.setXYZ(i, x, y, z);
    this.size.setX(i, wide);
    this.at.needsUpdate = this.size.needsUpdate = true;
  }

  shine(i: number, { r, g, b }: THREE.Color, power: number): void {
    this.color.setXYZ(i, r * power, g * power, b * power);
    this.color.needsUpdate = true;
  }

  leave(): void {
    this.points.removeFromParent();
    this.points.geometry.dispose();
    (this.points.material as THREE.Material).dispose();
  }
}
