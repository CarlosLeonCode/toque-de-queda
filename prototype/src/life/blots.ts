import * as THREE from "three";

const POSE = new THREE.Object3D();

/** The little light that small creatures take from the floor under them, in one draw:
 *  without it they seem to float. */
export class Blots {
  readonly mesh: THREE.InstancedMesh;

  constructor(count: number) {
    const material = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
      vertexShader: /* glsl */ `
        varying vec2 vAt;
        void main() {
          vAt = uv * 2.0 - 1.0;
          gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 );
        }
      `,
      fragmentShader: /* glsl */ `
        varying vec2 vAt;
        void main() {
          gl_FragColor = vec4( vec3( 0.05, 0.04, 0.04 ), 0.6 * ( 1.0 - smoothstep( 0.25, 1.0, length( vAt ) ) ) );
        }
      `,
    });
    this.mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2), material, count);
    this.mesh.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    this.mesh.frustumCulled = false;
    this.mesh.name = "blots";
  }

  /** @param wide and `long` in metres; 0 for none */
  set(i: number, x: number, floor: number, z: number, heading: number, wide: number, long: number): void {
    POSE.position.set(x, floor + 0.012, z);
    POSE.rotation.set(0, heading, 0);
    POSE.scale.set(wide, 1, long);
    POSE.updateMatrix();
    this.mesh.setMatrixAt(i, POSE.matrix);
  }

  send(): void {
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  leave(): void {
    this.mesh.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}
