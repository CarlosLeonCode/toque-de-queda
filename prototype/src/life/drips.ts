import * as THREE from "three";
import type { Moment, Piece } from "./piece";

/** Water that falls from a pipe, drop by drop, into its own small pool. */
export interface DripsPlan {
  kind: "drips";
  /** Where the drop lets go, and the height of the floor. */
  drops: readonly { x: number; z: number; from: number; floor: number; every: number }[];
}

const G = 9.8, POSE = new THREE.Object3D();

export class Drips implements Piece {
  readonly group = new THREE.Group();
  private readonly mesh: THREE.InstancedMesh;
  private readonly kind: THREE.InstancedBufferAttribute;

  constructor(private readonly plan: DripsPlan) {
    // For each: its pool, the ring that opens in it, and the drop.
    const count = plan.drops.length * 3, shape = new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2);
    shape.setAttribute("kind", (this.kind = new THREE.InstancedBufferAttribute(new Float32Array(count * 2), 2)));
    const material = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      side: THREE.DoubleSide,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2,
      vertexShader: /* glsl */ `
        attribute vec2 kind;
        varying vec2 vAt;
        varying vec2 vKind;
        void main() {
          vAt = uv * 2.0 - 1.0;
          vKind = kind;
          if ( kind.x > 1.5 ) {
            vec4 seen = modelViewMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 );
            gl_Position = projectionMatrix * ( seen + vec4( vAt * vec2( 0.007, 0.022 ), 0.0, 0.0 ) );
          } else gl_Position = projectionMatrix * modelViewMatrix * instanceMatrix * vec4( position, 1.0 );
        }
      `,
      fragmentShader: /* glsl */ `
        varying vec2 vAt;
        varying vec2 vKind;
        void main() {
          float d = length( vAt );
          if ( d > 1.0 ) discard;
          if ( vKind.x < 0.5 ) {
            float edge = 0.86 + 0.09 * sin( atan( vAt.y, vAt.x ) * 5.0 + 1.0 );
            gl_FragColor = vec4( 0.07, 0.09, 0.11, 0.5 * ( 1.0 - smoothstep( edge - 0.05, edge, d ) ) );
          } else if ( vKind.x < 1.5 ) gl_FragColor = vec4( 0.62, 0.70, 0.76, 0.5 * vKind.y * smoothstep( 0.78, 0.9, d ) * ( 1.0 - smoothstep( 0.92, 1.0, d ) ) );
          else gl_FragColor = vec4( 0.66, 0.75, 0.82, 0.85 );
        }
      `,
    });
    this.mesh = new THREE.InstancedMesh(shape, material, count);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 1;
    plan.drops.forEach((_, i) => [0, 1, 2].forEach((kind) => this.kind.setXY(i * 3 + kind, kind, 0)));
    this.group.add(this.mesh);
    this.group.name = "drips";
  }

  update({ time, eye }: Moment): void {
    const { drops } = this.plan;
    this.group.visible = drops.some(({ x, z }) => Math.hypot(x - eye.x, z - eye.z) < 22);
    if (!this.group.visible) return;
    drops.forEach(({ x, z, from, floor, every }, i) => {
      const age = time % every, fall = Math.sqrt((2 * (from - floor)) / G), after = age - fall;
      const put = (kind: number, y: number, size: number) => {
        POSE.position.set(x, y, z);
        POSE.scale.setScalar(size);
        POSE.updateMatrix();
        this.mesh.setMatrixAt(i * 3 + kind, POSE.matrix);
      };
      put(0, floor + 0.006, 0.34);
      put(1, floor + 0.01, after > 0 && after < 0.9 ? 0.03 + after * 0.3 : 0);
      this.kind.setY(i * 3 + 1, Math.max(0, 1 - after / 0.9));
      put(2, after < 0 ? from - 0.5 * G * age * age : from, after < 0 || age > every - 0.5 ? 1 : 0);
    });
    this.mesh.instanceMatrix.needsUpdate = this.kind.needsUpdate = true;
  }

  leave(): void {
    this.group.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}
