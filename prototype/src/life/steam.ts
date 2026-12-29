import * as THREE from "three";
import type { Moment, Piece, Stuff } from "./piece";

/** Steam or thin smoke from something warm: soft faceted puffs, in one draw. */
export interface SteamPlan {
  kind: "steam";
  at: readonly [number, number, number];
  /** Metres that it climbs, and the width of a puff up there. */
  high: number;
  wide: number;
  color?: string;
  /** Before this has happened it is only a thread. */
  after?: string;
}

const PUFFS = 14, POSE = new THREE.Object3D();

export class Steam implements Piece {
  readonly group = new THREE.Group();
  readonly day = "dia23";
  private readonly mesh: THREE.InstancedMesh;
  private readonly fade = new THREE.InstancedBufferAttribute(new Float32Array(PUFFS), 1);
  private strength = 0;

  constructor(
    private readonly plan: SteamPlan,
    private readonly stuff: Stuff,
  ) {
    const puff = new THREE.IcosahedronGeometry(1, 1);
    puff.setAttribute("fade", this.fade);
    const material = new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { uColor: { value: new THREE.Color(plan.color ?? "#cfd0cc") } },
      vertexShader: /* glsl */ `
        attribute float fade;
        varying float vFade;
        void main() {
          mat4 place = modelViewMatrix * instanceMatrix;
          vec3 turned = normalize( mat3( place ) * normal );
          vec4 seen = place * vec4( position, 1.0 );
          // Thin at its rim, so that no ball shows.
          vFade = fade * smoothstep( 0.15, 0.95, abs( dot( turned, normalize( seen.xyz ) ) ) );
          gl_Position = projectionMatrix * seen;
        }
      `,
      fragmentShader: /* glsl */ `
        uniform vec3 uColor;
        varying float vFade;
        void main() { gl_FragColor = vec4( uColor, vFade ); }
      `,
    });
    this.mesh = new THREE.InstancedMesh(puff, material, PUFFS);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 3;
    this.group.add(this.mesh);
    this.group.name = "steam";
  }

  update({ dt, time, sees }: Moment): void {
    const { at: [x, y, z], high, wide, after } = this.plan;
    this.group.visible = sees(x, y + high / 2, z, high);
    if (!this.group.visible) return;
    this.strength += ((after && !this.stuff.has(after) ? 0.35 : 1) - this.strength) * (1 - Math.exp(-0.8 * dt));
    for (let i = 0; i < PUFFS; i++) {
      const age = (i / PUFFS + time * 0.085) % 1, seed = i * 2.4;
      const sway = age * (0.5 * Math.sin(time * 0.5 + age * 3) + 0.35 * Math.sin(seed));
      POSE.position.set(x + wide * sway, y + high * age, z + wide * age * 0.6 * Math.cos(seed + time * 0.2));
      POSE.rotation.set(seed, seed * 1.7 + time * 0.2, 0);
      POSE.scale.setScalar(wide * (0.22 + 0.78 * age));
      POSE.updateMatrix();
      this.mesh.setMatrixAt(i, POSE.matrix);
      this.fade.setX(i, 0.2 * this.strength * Math.min(1, age * 7) * (1 - age) ** 1.3);
    }
    this.mesh.instanceMatrix.needsUpdate = this.fade.needsUpdate = true;
  }

  leave(): void {
    this.group.removeFromParent();
    this.mesh.geometry.dispose();
    (this.mesh.material as THREE.Material).dispose();
    this.mesh.dispose();
  }
}
