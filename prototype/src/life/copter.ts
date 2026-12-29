import * as THREE from "three";
import { Glows } from "./glows";
import { Swarm } from "./lit";
import type { Moment, Piece, Stuff } from "./piece";

/** Now and then a helicopter crosses under the clouds with its lamp on the city. It
 *  never comes down: until late, that is all there is of the government. */
export interface CopterPlan {
  kind: "copter";
  /** Metres up. */
  high: number;
}

/** Seconds until the first one, and between them. */
const FIRST = [35, 70] as const, AGAIN = [150, 330] as const;
const FAST = 24, FAR = 260;
const RED = new THREE.Color("#ff4530"), LAMP = new THREE.Color("#dfe9ff"), WHITE = new THREE.Color(1, 1, 1);
/** [P] What he says the first time. */
const WORDS = "Un helicóptero. Pasa y no baja.";
const POSE = new THREE.Object3D(), HUB = new THREE.Matrix4().makeTranslation(0, 3.62, 0), SPIN = new THREE.Matrix4();
const between = ([least, most]: readonly [number, number]) => least + Math.random() * (most - least);
let told = false;

export class Copter implements Piece {
  readonly group = new THREE.Group();
  readonly day = "dia23";
  private readonly body: Swarm;
  private readonly rotor: Swarm;
  private readonly glows = new Glows(2);
  private readonly beam: THREE.Mesh;
  private wait = between(FIRST);
  private way = 0;
  private readonly from = new THREE.Vector3();
  private heading = 0;

  constructor(
    private readonly plan: CopterPlan,
    private readonly stuff: Stuff,
  ) {
    this.body = new Swarm(stuff.shapes.get("helicoptero")!, stuff.materials, 1);
    this.rotor = new Swarm(stuff.shapes.get("rotor")!, stuff.materials, 1);
    for (const swarm of [this.body, this.rotor]) swarm.light(0, WHITE);
    const cone = new THREE.CylinderGeometry(0.35, 7, 1, 14, 1, true).translate(0, -0.5, 0);
    this.beam = new THREE.Mesh(
      cone,
      new THREE.ShaderMaterial({
        transparent: true,
        depthWrite: false,
        side: THREE.DoubleSide,
        blending: THREE.AdditiveBlending,
        vertexShader: /* glsl */ `
          varying float vDown;
          varying float vFace;
          void main() {
            vDown = - position.y;
            vec4 seen = modelViewMatrix * vec4( position, 1.0 );
            vec3 turned = normalize( mat3( modelViewMatrix ) * vec3( position.x, 0.0, position.z ) );
            vFace = abs( dot( turned, normalize( seen.xyz ) ) );
            gl_Position = projectionMatrix * seen;
          }
        `,
        fragmentShader: /* glsl */ `
          varying float vDown;
          varying float vFace;
          void main() { gl_FragColor = vec4( vec3( 0.74, 0.80, 0.90 ) * 0.17 * vFace * vFace * pow( 1.0 - vDown, 1.4 ), 1.0 ); }
        `,
      }),
    );
    this.beam.frustumCulled = false;
    this.beam.renderOrder = 4;
    this.group.add(this.body.mesh, this.rotor.mesh, this.beam, this.glows.points);
    this.group.name = "copter";
    this.group.visible = false;
  }

  /** It sets off now, for a look. */
  call(): void {
    this.wait = 0;
  }

  update({ dt, time, eye }: Moment): void {
    if (this.way <= 0) {
      this.group.visible = false;
      if ((this.wait -= dt) > 0) return;
      // Past him, not over him, on some line across the city.
      this.heading = Math.random() * 6.283;
      const aside = (30 + Math.random() * 45) * (Math.random() < 0.5 ? 1 : -1), [dx, dz] = [-Math.sin(this.heading), -Math.cos(this.heading)];
      this.from.set(eye.x - dx * FAR - dz * aside, this.plan.high * (0.9 + Math.random() * 0.25), eye.z - dz * FAR + dx * aside);
      this.way = 1e-3;
    }
    this.group.visible = true;
    this.way += FAST * dt;
    const [dx, dz] = [-Math.sin(this.heading), -Math.cos(this.heading)];
    const x = this.from.x + dx * this.way, z = this.from.z + dz * this.way, y = this.from.y + Math.sin(time * 0.6) * 0.8;
    if (this.way > FAR * 2) {
      this.way = 0;
      this.wait = between(AGAIN);
      return;
    }
    // Only out of doors, where he can see it.
    if (!told && Math.hypot(x - eye.x, z - eye.z) < 110 && this.stuff.light(eye.x, eye.y, eye.z) > 0.4) {
      told = true;
      this.stuff.say(WORDS);
    }
    POSE.position.set(x, y, z);
    POSE.rotation.set(0.1 + 0.02 * Math.sin(time * 0.9), this.heading + Math.PI, 0.04 * Math.sin(time * 0.5), "YXZ");
    POSE.scale.setScalar(1);
    POSE.updateMatrix();
    this.body.set(0, POSE.matrix);
    this.rotor.set(0, SPIN.makeRotationY(time * 23).premultiply(HUB).premultiply(POSE.matrix));
    this.body.send();
    this.rotor.send();
    // The lamp wanders over the roofs.
    this.beam.position.set(x + dx * 3.4, y + 0.4, z + dz * 3.4);
    this.beam.rotation.set(0.35 * Math.sin(time * 0.31) + 0.3, this.heading + Math.PI + 0.7 * Math.sin(time * 0.23), 0, "YXZ");
    this.beam.scale.set(1, y + 6, 1);
    this.glows.place(0, x, y + 0.3, z, 3.2);
    this.glows.shine(0, RED, 0.15 + 0.85 * Math.max(0, Math.sin(time * 4.2)) ** 2); // two in three seconds
    this.glows.place(1, x + dx * 3.7, y + 0.35, z + dz * 3.7, 4.5);
    this.glows.shine(1, LAMP, 0.8);
  }

  leave(): void {
    this.group.removeFromParent();
    this.body.leave();
    this.rotor.leave();
    this.glows.leave();
    this.beam.geometry.dispose();
    (this.beam.material as THREE.Material).dispose();
  }
}
