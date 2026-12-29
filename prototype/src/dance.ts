import * as THREE from "three";

export const DANCES = ["cumbia", "salsa", "vallenato", "carranga"] as const;
export type Dance = (typeof DANCES)[number];

export const DANCE_BPM: Record<Dance, number> = {
  cumbia: 96,
  salsa: 110,
  vallenato: 104,
  carranga: 122,
};

export const DANCE_NAMES: Record<Dance, string> = {
  cumbia: "Cumbia",
  salsa: "Salsa",
  vallenato: "Vallenato",
  carranga: "Carranga",
};

export type DanceBones = Partial<
  Record<"spine" | "chest" | "neck" | "head" | "upper_arml" | "forearml" | "handl" | "upper_armr" | "forearmr" | "handr", THREE.Bone>
>;

/** Finds a character's dance bones whether Three stripped dots ("upper_arml") or kept them ("upper_arm.l"). */
export function findDanceBones(root: THREE.Object3D): DanceBones {
  const out: DanceBones = {};
  const map: Record<string, keyof DanceBones> = {
    spine: "spine",
    chest: "chest",
    neck: "neck",
    head: "head",
    upper_arml: "upper_arml",
    "upper_arm.l": "upper_arml",
    forearml: "forearml",
    "forearm.l": "forearml",
    handl: "handl",
    "hand.l": "handl",
    upper_armr: "upper_armr",
    "upper_arm.r": "upper_armr",
    forearmr: "forearmr",
    "forearm.r": "forearmr",
    handr: "handr",
    "hand.r": "handr",
  };
  root.traverse((node) => {
    const key = map[node.name];
    if (key && node instanceof THREE.Bone) out[key] = node;
  });
  return out;
}

const _parentQ = new THREE.Quaternion();
const _worldQ = new THREE.Quaternion();
const _deltaQ = new THREE.Quaternion();
const _turnQ = new THREE.Quaternion();
const _invParent = new THREE.Quaternion();

const _up = new THREE.Vector3(0, 1, 0);
const _left = new THREE.Vector3();
const _forward = new THREE.Vector3();
const _sl = new THREE.Vector3();
const _sr = new THREE.Vector3();
const _targetL = new THREE.Vector3();
const _targetR = new THREE.Vector3();
const _bend = new THREE.Vector3();
const _shoulder = new THREE.Vector3();
const _elbow = new THREE.Vector3();
const _hand = new THREE.Vector3();
const _way = new THREE.Vector3();
const _goal = new THREE.Vector3();

function rotateWorld(bone: THREE.Bone, axis: THREE.Vector3, angle: number): void {
  if (!bone.parent || Math.abs(angle) < 1e-5) return;
  bone.parent.getWorldQuaternion(_parentQ);
  bone.getWorldQuaternion(_worldQ);
  _deltaQ.setFromAxisAngle(axis, angle);
  _worldQ.premultiply(_deltaQ);
  bone.quaternion.copy(_invParent.copy(_parentQ).invert()).multiply(_worldQ);
  bone.updateWorldMatrix(false, true);
}

function pointBone(bone: THREE.Bone, from: THREE.Vector3, to: THREE.Vector3, share: number): void {
  if (!bone.parent || from.lengthSq() < 1e-8 || to.lengthSq() < 1e-8) return;
  bone.parent.getWorldQuaternion(_parentQ);
  _turnQ.setFromUnitVectors(from.normalize(), to.normalize());
  _turnQ.premultiply(_invParent.copy(_parentQ).invert()).multiply(_parentQ);
  _invParent.copy(bone.quaternion).premultiply(_turnQ);
  bone.quaternion.slerp(_invParent, share);
}

/** Two-bone world-space arm IK relative to character's anatomical frame. */
function solveArm(
  upper: THREE.Bone,
  fore: THREE.Bone,
  wrist: THREE.Bone,
  target: THREE.Vector3,
  elbowHint: THREE.Vector3,
  share: number,
): void {
  _shoulder.setFromMatrixPosition(upper.matrixWorld);
  _elbow.setFromMatrixPosition(fore.matrixWorld);
  _hand.setFromMatrixPosition(wrist.matrixWorld);
  const a = _shoulder.distanceTo(_elbow);
  const b = _elbow.distanceTo(_hand);
  _way.subVectors(target, _shoulder);
  const len = THREE.MathUtils.clamp(_way.length(), 0.16, (a + b) * 0.96);
  if (len < 1e-4) return;
  _way.normalize();

  _bend.copy(elbowHint);
  _bend.addScaledVector(_way, -_bend.dot(_way));
  if (_bend.lengthSq() < 1e-6) _bend.set(0, -1, 0);
  else _bend.normalize();

  const along = (a * a - b * b + len * len) / (2 * len);
  const perp = Math.sqrt(Math.max(0, a * a - along * along));
  _goal.copy(_shoulder).addScaledVector(_way, along).addScaledVector(_bend, perp);
  pointBone(upper, _elbow.sub(_shoulder), _goal.sub(_shoulder), share);
  fore.updateWorldMatrix(true, true);

  _elbow.setFromMatrixPosition(fore.matrixWorld);
  _hand.setFromMatrixPosition(wrist.matrixWorld);
  _goal.copy(_shoulder).addScaledVector(_way, len);
  pointBone(fore, _hand.sub(_elbow), _goal.sub(_elbow), share);
  fore.updateWorldMatrix(false, true);
}

function handOffset(
  out: THREE.Vector3,
  shoulder: THREE.Vector3,
  forward: number,
  height: number,
  outward: number,
  sideSign: number,
): void {
  out
    .copy(shoulder)
    .addScaledVector(_forward, forward)
    .addScaledVector(_up, height)
    .addScaledVector(_left, outward * sideSign);
}

/**
 * Applies a genre-specific dance pose in true anatomical world space using
 * torso world-axis rotations and 2-bone arm IK (never local Blender bone Euler axes).
 */
export function applyDance(bones: DanceBones, dance: Dance, time: number, weight: number): void {
  if (weight <= 0.01) return;
  const { spine, chest, neck, head, upper_arml, forearml, handl, upper_armr, forearmr, handr } = bones;
  if (!spine || !chest || !upper_arml || !forearml || !handl || !upper_armr || !forearmr || !handr) return;

  // Derive anatomical left (+1 = left side) and forward strictly from current shoulder line.
  _sl.setFromMatrixPosition(upper_arml.matrixWorld);
  _sr.setFromMatrixPosition(upper_armr.matrixWorld);
  _left.subVectors(_sl, _sr);
  _left.y = 0;
  if (_left.lengthSq() < 1e-6) _left.set(1, 0, 0);
  else _left.normalize();
  _forward.crossVectors(_left, _up).normalize();

  const w = THREE.MathUtils.clamp(weight, 0, 1);
  const half = Math.sin(time * 0.5) * w;
  const beat = Math.sin(time) * w;
  const double = Math.sin(time * 2) * w;
  const cosHalf = Math.cos(time * 0.5) * w;

  if (dance === "salsa") {
    // Crisp caleño/cuban counter-twist, lively chest bounce, alternating mid-chest hands.
    rotateWorld(spine, _forward, half * 0.09);
    rotateWorld(spine, _up, half * 0.14);
    rotateWorld(chest, _up, -half * 0.24);
    rotateWorld(chest, _left, 0.04 * w + double * 0.03);
    if (neck) rotateWorld(neck, _up, half * 0.08);
    if (head) {
      rotateWorld(head, _up, half * 0.08);
      rotateWorld(head, _forward, -half * 0.05);
      rotateWorld(head, _left, beat * 0.04);
    }
    _sl.setFromMatrixPosition(upper_arml.matrixWorld);
    _sr.setFromMatrixPosition(upper_armr.matrixWorld);
    handOffset(_targetL, _sl, 0.28 + half * 0.07, -0.15 + beat * 0.03, 0.05 + cosHalf * 0.03, 1);
    handOffset(_targetR, _sr, 0.28 - half * 0.07, -0.15 - beat * 0.03, 0.05 - cosHalf * 0.03, -1);
    solveArm(upper_arml, forearml, handl, _targetL, _bend.copy(_left).multiplyScalar(0.55).addScaledVector(_up, -0.85).addScaledVector(_forward, -0.35), w);
    solveArm(upper_armr, forearmr, handr, _targetR, _bend.copy(_left).multiplyScalar(-0.55).addScaledVector(_up, -0.85).addScaledVector(_forward, -0.35), w);
  } else if (dance === "vallenato") {
    // Warm paseo sway, nostalgic head tilt, hands closer in front like playing an accordion.
    rotateWorld(spine, _forward, half * 0.11);
    rotateWorld(spine, _left, 0.03 * w + beat * 0.025);
    rotateWorld(chest, _up, half * 0.12);
    rotateWorld(chest, _forward, -half * 0.04);
    if (neck) rotateWorld(neck, _forward, half * 0.05);
    if (head) {
      rotateWorld(head, _forward, half * 0.09);
      rotateWorld(head, _left, beat * 0.045);
    }
    const squeeze = 0.045 * Math.sin(time * 0.5 + 0.4) * w;
    _sl.setFromMatrixPosition(upper_arml.matrixWorld);
    _sr.setFromMatrixPosition(upper_armr.matrixWorld);
    handOffset(_targetL, _sl, 0.3 + squeeze, -0.18 + beat * 0.025, -0.06 + squeeze * 0.9, 1);
    handOffset(_targetR, _sr, 0.3 - squeeze, -0.18 + beat * 0.025, -0.06 - squeeze * 0.9, -1);
    solveArm(upper_arml, forearml, handl, _targetL, _bend.copy(_left).multiplyScalar(0.45).addScaledVector(_up, -0.9).addScaledVector(_forward, -0.25), w);
    solveArm(upper_armr, forearmr, handr, _targetR, _bend.copy(_left).multiplyScalar(-0.45).addScaledVector(_up, -0.9).addScaledVector(_forward, -0.25), w);
  } else if (dance === "carranga") {
    // Upbeat Boyacense bounce: cheerful vertical spring, wider hands bobbing briskly.
    const hop = Math.abs(beat);
    rotateWorld(spine, _forward, half * 0.08);
    rotateWorld(spine, _left, 0.04 * w + hop * 0.045);
    rotateWorld(chest, _up, half * 0.18);
    rotateWorld(chest, _left, double * 0.035);
    if (head) {
      rotateWorld(head, _forward, -half * 0.08);
      rotateWorld(head, _left, hop * 0.065);
    }
    _sl.setFromMatrixPosition(upper_arml.matrixWorld);
    _sr.setFromMatrixPosition(upper_armr.matrixWorld);
    handOffset(_targetL, _sl, 0.25 + beat * 0.04, -0.12 + hop * 0.06, 0.12 + cosHalf * 0.04, 1);
    handOffset(_targetR, _sr, 0.25 - beat * 0.04, -0.12 + hop * 0.06, 0.12 - cosHalf * 0.04, -1);
    solveArm(upper_arml, forearml, handl, _targetL, _bend.copy(_left).multiplyScalar(0.65).addScaledVector(_up, -0.75).addScaledVector(_forward, -0.35), w);
    solveArm(upper_armr, forearmr, handr, _targetR, _bend.copy(_left).multiplyScalar(-0.65).addScaledVector(_up, -0.75).addScaledVector(_forward, -0.35), w);
  } else {
    // Grounded cumbia sway: wide relaxed hips, mellow wave, low loose arms drifting together.
    const wave = Math.sin(time * 0.5 - 0.55) * w;
    rotateWorld(spine, _forward, half * 0.13);
    rotateWorld(chest, _forward, -wave * 0.08);
    rotateWorld(chest, _up, wave * 0.14);
    rotateWorld(chest, _left, beat * 0.02);
    if (neck) rotateWorld(neck, _forward, -half * 0.04);
    if (head) {
      rotateWorld(head, _forward, -half * 0.07);
      rotateWorld(head, _up, -wave * 0.08);
    }
    _sl.setFromMatrixPosition(upper_arml.matrixWorld);
    _sr.setFromMatrixPosition(upper_armr.matrixWorld);
    handOffset(_targetL, _sl, 0.24 + wave * 0.04, -0.26 + beat * 0.025, 0.09 + half * 0.05, 1);
    handOffset(_targetR, _sr, 0.24 - wave * 0.04, -0.26 + beat * 0.025, 0.09 - half * 0.05, -1);
    solveArm(upper_arml, forearml, handl, _targetL, _bend.copy(_left).multiplyScalar(0.5).addScaledVector(_up, -0.9).addScaledVector(_forward, -0.3), w);
    solveArm(upper_armr, forearmr, handr, _targetR, _bend.copy(_left).multiplyScalar(-0.5).addScaledVector(_up, -0.9).addScaledVector(_forward, -0.3), w);
  }
}
