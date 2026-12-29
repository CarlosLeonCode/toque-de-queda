import * as THREE from "three";

export type Triple = readonly [x: number, y: number, z: number];

/** The camera of one picture: from where to where it goes, and what it looks at. */
export interface Shot {
  from: Triple;
  to: Triple;
  look: Triple;
  after?: Triple;
  fov: number;
  seconds: number;
}

/** What the camera does while something is told and he does not look himself. */
export class Film {
  private shot: { plan: Shot; time: number } | null = null;
  /** The lens that he looks through himself. */
  private own: { camera: THREE.PerspectiveCamera; fov: number } | null = null;

  show(plan: Shot): void {
    this.shot = { plan, time: 0 };
  }

  /** He looks himself again. */
  end(): void {
    const { own } = this;
    this.shot = this.own = null;
    if (!own) return;
    own.camera.fov = own.fov;
    own.camera.updateProjectionMatrix();
  }

  readonly look = (camera: THREE.PerspectiveCamera, dt: number): void => {
    const { shot } = this;
    if (!shot) return;
    this.own ??= { camera, fov: camera.fov };
    shot.time += dt;
    const { from, to, look, after = look, fov, seconds } = shot.plan, share = THREE.MathUtils.smootherstep(shot.time / seconds, 0, 1);
    camera.position.set(...from).lerp(A.set(...to), share);
    camera.lookAt(A.set(...look).lerp(B.set(...after), share));
    if (camera.fov === fov) return;
    camera.fov = fov;
    camera.updateProjectionMatrix();
  };
}

const A = new THREE.Vector3(), B = new THREE.Vector3();
