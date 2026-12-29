import * as THREE from "three";
import { clone } from "three/examples/jsm/utils/SkeletonUtils.js";
import { shifted } from "./posture";
import type { Kind } from "./vehicles";

/** His hands on a bar or on a steering wheel, as he sees them himself. They hang
 *  from the vehicle and not from his eyes, so that they stay on it wherever he looks. */
export class Grasp {
  private readonly group = new THREE.Group();
  private readonly mixer: THREE.AnimationMixer;
  /** One clip for each kind of bar: from full right to full left. */
  private readonly turns = new Map<string, THREE.AnimationAction>();

  /** @param arms both of them with their bones, which stay as they are */
  constructor(arms: THREE.Object3D, clips: readonly THREE.AnimationClip[]) {
    const own = clone(arms);
    own.visible = true;
    own.traverse((part) => {
      part.frustumCulled = false;
      if (!(part instanceof THREE.Mesh)) return;
      part.visible = part.receiveShadow = true;
      const shut = part.morphTargetDictionary?.cierra;
      if (shut !== undefined) part.morphTargetInfluences![shut] = 1;
    });
    this.group.add(own);
    this.mixer = new THREE.AnimationMixer(own);
    for (const clip of clips) {
      if (!clip.name.endsWith("_giro")) continue;
      const action = this.mixer.clipAction(clip);
      action.timeScale = 0;
      this.turns.set(clip.name, action.play().setEffectiveWeight(0));
    }
  }

  /** @param frame of the vehicle, or null when he lets go
   *  @param steer from -1, full right, to 1, full left */
  hold(frame: THREE.Object3D | null, kind: Kind, steer: number): void {
    const { group, turns } = this, turn = turns.get(`vista_${kind.clips}_giro`);
    if (!frame || !turn) return void group.removeFromParent();
    if (group.parent !== frame) frame.add(group);
    shifted(kind, group.position);
    for (const action of turns.values()) action.setEffectiveWeight(action === turn ? 1 : 0);
    turn.time = THREE.MathUtils.clamp((0.5 + steer / 2) * turn.getClip().duration, 0, turn.getClip().duration - 1e-3);
    this.mixer.update(0);
    group.updateMatrixWorld(true);
  }
}
