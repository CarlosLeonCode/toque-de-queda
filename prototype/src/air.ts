import * as THREE from "three";
import type { Ground } from "./ground";
import type { Materials } from "./materials";
import { airMaterial } from "./materials";

/** Everything the wind moves on Day 23: smoke, loose papers and ash. */

const WIND = new THREE.Vector3(0.75, 0, -0.66);
/** High up it blows the other way, which keeps the smoke off Monserrate. */
const DRIFT = new THREE.Vector3(-0.8, 0, 0.1);

function withTint(geometry: THREE.BufferGeometry, hex: string): THREE.BufferGeometry {
  const flat = geometry.index ? geometry.toNonIndexed() : geometry;
  flat.computeVertexNormals();
  const rgb = [0, 2, 4].map((i) => parseInt(hex.slice(i, i + 2), 16));
  const count = flat.getAttribute("position").count;
  const tint = new Uint8Array(count * 4);
  for (let i = 0; i < count; i++) tint.set([...rgb, 255], i * 4);
  flat.setAttribute("tint", new THREE.BufferAttribute(tint, 4, true));
  return flat;
}

/** Smoke is shaded by hand: it has to melt into whatever sky the mood paints. */
function smokeMaterial(fog: THREE.Color): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    transparent: true,
    uniforms: { uHaze: { value: fog } },
    vertexShader: /* glsl */ `
      attribute float fade;
      varying float vFade;
      varying vec3 vNormalWorld;
      void main() {
        mat4 place = modelMatrix * instanceMatrix;
        vFade = fade;
        vNormalWorld = normalize( mat3( place ) * normal );
        gl_Position = projectionMatrix * viewMatrix * place * vec4( position, 1.0 );
      }
    `,
    fragmentShader: /* glsl */ `
      uniform vec3 uHaze;
      varying float vFade;
      varying vec3 vNormalWorld;
      void main() {
        float lit = dot( vNormalWorld, normalize( vec3( -0.5, 0.75, 0.4 ) ) ) * 0.5 + 0.5;
        vec3 soot = mix( vec3( 0.09, 0.085, 0.09 ), vec3( 0.29, 0.275, 0.27 ), lit );
        gl_FragColor = vec4( mix( uHaze * 0.70, soot, 0.30 + 0.62 * vFade ), vFade );
      }
    `,
  });
}

/** A slow leaning plume of faceted puffs, in the same language as the trees. */
class Smoke {
  readonly mesh: THREE.InstancedMesh;
  private static readonly PUFFS = 46;
  private readonly pose = new THREE.Object3D();
  private readonly fade = new THREE.InstancedBufferAttribute(new Float32Array(Smoke.PUFFS), 1);

  constructor(private readonly foot: THREE.Vector3, private readonly size: number, material: THREE.Material) {
    const puff = new THREE.IcosahedronGeometry(1, 1);
    puff.computeVertexNormals();
    puff.setAttribute("fade", this.fade);
    this.mesh = new THREE.InstancedMesh(puff, material, Smoke.PUFFS);
    this.mesh.frustumCulled = false;
    this.mesh.renderOrder = 2;
  }

  update(time: number, gloom: number): void {
    this.mesh.visible = gloom > 0.02;
    if (!this.mesh.visible) return;
    const { pose, size, foot } = this;
    for (let i = 0; i < Smoke.PUFFS; i++) {
      const seed = i * 2.399;
      const age = (i / Smoke.PUFFS + time * 0.006) % 1;
      const spread = 0.05 + 0.34 * age;
      const lean = age ** 1.5 * 2.6;
      const width = (0.09 + 0.46 * age ** 0.75) * (0.8 + 0.4 * Math.abs(Math.sin(seed * 3.1)));
      pose.position.set(
        foot.x + size * (DRIFT.x * lean + Math.sin(seed) * spread),
        foot.y + size * (age * 2.5 + 0.12 * Math.sin(seed * 5)),
        foot.z + size * (DRIFT.z * lean + Math.cos(seed) * spread),
      );
      pose.rotation.set(seed, seed * 1.7 + time * 0.03, 0);
      pose.scale.setScalar(size * width);
      pose.updateMatrix();
      this.mesh.setMatrixAt(i, pose.matrix);
      this.fade.setX(i, gloom * Math.min(1, (1 - age) * 1.5) ** 1.2 * Math.min(1, age * 12) * 0.95);
    }
    this.mesh.instanceMatrix.needsUpdate = true;
    this.fade.needsUpdate = true;
  }
}

interface Sheet {
  at: THREE.Vector3;
  speed: THREE.Vector3;
  turn: THREE.Vector3;
  loose: number;
}

/** Newspaper sheets that slide, lift and settle again with each gust. */
class Papers {
  readonly mesh: THREE.InstancedMesh;
  private readonly sheets: Sheet[] = [];
  private readonly pose = new THREE.Object3D();

  constructor(private readonly walk: Ground, material: THREE.Material, count = 16) {
    const sheet = new THREE.PlaneGeometry(0.3, 0.22, 3, 1).rotateX(-Math.PI / 2);
    const p = sheet.getAttribute("position");
    for (let i = 0; i < p.count; i++) p.setY(i, 0.05 * Math.cos((p.getX(i) / 0.15) * 1.9));
    this.mesh = new THREE.InstancedMesh(withTint(sheet, "e9e4d6"), material, count);
    this.mesh.frustumCulled = false;
    for (let i = 0; i < count; i++) {
      this.sheets.push({ at: new THREE.Vector3(1e3, 0, 0), speed: new THREE.Vector3(), turn: new THREE.Vector3(0, Math.random() * 6, 0), loose: Math.random() });
    }
  }

  update(dt: number, time: number, near: THREE.Vector3, gloom: number): void {
    this.mesh.visible = gloom > 0.5;
    if (!this.mesh.visible) return;
    this.sheets.forEach((sheet, i) => {
      const { at, speed, turn } = sheet;
      if (Math.hypot(at.x - near.x, at.z - near.z) > 17) this.drop(sheet, near);
      const gust = Math.max(0, Math.sin(time * 0.55 + at.x * 0.12 + at.z * 0.09) - 0.25 - sheet.loose * 0.35);
      const floor = this.walk.floor(at.x, at.z) + 0.02;
      const air = at.y - floor;
      speed.x += (WIND.x * gust * 5.2 - speed.x) * dt * 1.6;
      speed.z += (WIND.z * gust * 5.2 + Math.sin(time * 2 + i) * gust - speed.z) * dt * 1.6;
      speed.y += (gust * (1.7 + Math.sin(time * 3.1 + i * 2)) - 0.75 - speed.y * 1.4) * dt * 2.2;
      const x = at.x + speed.x * dt, z = at.z + speed.z * dt;
      if (this.walk.clearance(x, z, "stand") > 0.16) at.set(x, at.y, z);
      else speed.multiplyScalar(0.4);
      at.y = Math.max(floor, at.y + speed.y * dt);
      const spin = Math.min(1, air * 4) * (0.6 + gust * 6);
      turn.x += dt * spin * (1 + (i % 3));
      turn.z += dt * spin * 0.8;
      turn.y += dt * (gust * 1.5 + spin * 0.4);
      if (air < 0.03) {
        turn.x -= (((turn.x % (2 * Math.PI)) + 3 * Math.PI) % (2 * Math.PI) - Math.PI) * Math.min(1, dt * 8);
        turn.z -= (((turn.z % (2 * Math.PI)) + 3 * Math.PI) % (2 * Math.PI) - Math.PI) * Math.min(1, dt * 8);
      }
      this.pose.position.copy(at);
      this.pose.rotation.set(turn.x, turn.y, turn.z);
      this.pose.updateMatrix();
      this.mesh.setMatrixAt(i, this.pose.matrix);
    });
    this.mesh.instanceMatrix.needsUpdate = true;
  }

  private drop(sheet: Sheet, near: THREE.Vector3): void {
    for (let tries = 0; tries < 12; tries++) {
      const angle = Math.random() * Math.PI * 2, reach = 4 + Math.random() * 11;
      const x = near.x + Math.cos(angle) * reach, z = near.z + Math.sin(angle) * reach;
      if (this.walk.clearance(x, z, "stand") < 0.4) continue;
      sheet.at.set(x, this.walk.floor(x, z) + 0.02, z);
      sheet.speed.set(0, 0, 0);
      return;
    }
  }
}

/** Sparse ash around the viewer; wraps in the shader, so it costs one draw. */
function ash(count = 110): THREE.Points {
  const at = new Float32Array(count * 3).map(() => Math.random() * 16);
  const geometry = new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(at, 3));
  const material = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: { uTime: { value: 0 }, uGloom: { value: 1 }, uScale: { value: 1 } },
    vertexShader: /* glsl */ `
      uniform float uTime;
      uniform float uScale;
      varying float vFade;
      void main() {
        float own = fract( position.x * 7.31 + position.z * 3.17 );
        vec3 drift = vec3( 0.55, -0.16 - 0.12 * own, -0.48 ) * uTime + 0.25 * sin( uTime * 0.7 + position.yzx * 2.0 );
        vec3 box = vec3( 16.0, 8.0, 16.0 );
        vec3 p = mod( position + drift - cameraPosition, box ) - box * 0.5;
        vec4 seen = viewMatrix * vec4( p + cameraPosition, 1.0 );
        gl_Position = projectionMatrix * seen;
        gl_PointSize = uScale * ( 0.020 + 0.022 * own ) / - seen.z;
        vFade = smoothstep( 0.8, 1.8, - seen.z ) * ( 1.0 - smoothstep( 5.0, 7.8, length( p ) ) );
      }
    `,
    fragmentShader: /* glsl */ `
      uniform float uGloom;
      varying float vFade;
      void main() {
        vec2 c = abs( gl_PointCoord - 0.5 );
        if ( c.x + c.y > 0.5 ) discard;
        gl_FragColor = vec4( 0.66, 0.64, 0.60, 0.8 * vFade * uGloom );
      }
    `,
  });
  const points = new THREE.Points(geometry, material);
  points.frustumCulled = false;
  points.renderOrder = 3;
  return points;
}

export class Air {
  readonly group = new THREE.Object3D();
  private readonly smoke: Smoke[];
  private readonly papers: Papers;
  private readonly ash = ash();

  /** @param middle of the level: what burns is a long way from it */
  constructor(walk: Ground, uniforms: Materials["air"], haze: THREE.Color, middle: THREE.Vector3) {
    const material = smokeMaterial(haze);
    const paper = airMaterial(uniforms, { value: 0 });
    paper.side = THREE.DoubleSide;
    this.smoke = [new Smoke(new THREE.Vector3(-48, 0, -471).add(middle), 62, material), new Smoke(new THREE.Vector3(14, 0, 179).add(middle), 32, material)];
    this.papers = new Papers(walk, paper);
    this.papers.mesh.castShadow = false;
    this.group.add(...this.smoke.map((s) => s.mesh), this.papers.mesh, this.ash);
  }

  update(dt: number, time: number, camera: THREE.PerspectiveCamera, pixels: number, gloom: number): void {
    for (const plume of this.smoke) plume.update(time, gloom);
    this.papers.update(dt, time, camera.position, gloom);
    const { uTime, uGloom, uScale } = (this.ash.material as THREE.ShaderMaterial).uniforms as Record<string, THREE.IUniform<number>>;
    uTime!.value = time;
    uGloom!.value = gloom;
    uScale!.value = pixels / (2 * Math.tan(THREE.MathUtils.degToRad(camera.fov) / 2));
    this.ash.visible = gloom > 0.02;
  }
}
