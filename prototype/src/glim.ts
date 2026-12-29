import * as THREE from "three";

/** What gives light without a flashlight. */
export type Flame = "vela" | "fosforo";

/** Where the wick of the tallest candle is, in its model. */
const WICK = new THREE.Vector3(-0.035, 0.163, -0.02);
const FIRE = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ff9d33").multiplyScalar(1.5) });
const WOOD = new THREE.MeshBasicMaterial({ color: "#8d6b41" });

/** A candle or a match in the hand that holds the flashlight otherwise. */
export class Glim {
  private readonly held: Record<Flame, THREE.Group>;
  private readonly fires: THREE.Mesh[] = [];
  private shown: Flame | null = null;

  /** @param lamp what the hand holds up, with the flashlight in it already
   *  @param only the parts of it that are of the flashlight
   *  @param over whether up is down in that hand */
  constructor(lamp: THREE.Object3D, private readonly only: readonly THREE.Object3D[], candle: THREE.BufferGeometry, material: THREE.Material, over = false) {
    const stand = new THREE.Group();
    if (over) stand.rotation.z = Math.PI;
    lamp.add(stand);
    const group = (thing: THREE.Mesh, wick: THREE.Vector3, size: number) => {
      const fire = new THREE.Mesh(new THREE.ConeGeometry(0.011, 0.042, 6).translate(0, 0.02, 0), FIRE);
      fire.position.copy(wick);
      this.fires.push(fire);
      const all = new THREE.Group().add(thing, fire);
      all.scale.setScalar(size);
      all.visible = false;
      for (const mesh of [thing, fire]) {
        mesh.frustumCulled = false;
        mesh.renderOrder = -1;
      }
      stand.add(all);
      return all;
    };
    const vela = group(new THREE.Mesh(candle, material), WICK, 0.85), fosforo = group(new THREE.Mesh(new THREE.BoxGeometry(0.005, 0.09, 0.005).translate(0, 0.045, 0), WOOD), new THREE.Vector3(0, 0.088, 0), 0.9);
    vela.position.y = -0.03;
    fosforo.position.y = 0.015;
    this.held = { vela, fosforo };
  }

  show(flame: Flame | null, clock: number): void {
    // Slowly, and never off: nobody needs a flash.
    if (flame) for (const fire of this.fires) fire.scale.set(1, 1 + 0.14 * Math.sin(clock * 5.1) + 0.08 * Math.sin(clock * 8.3), 1);
    if (flame === this.shown) return;
    this.shown = flame;
    for (const part of this.only) part.visible = flame === null;
    for (const name of ["vela", "fosforo"] as const) this.held[name].visible = name === flame;
  }
}
