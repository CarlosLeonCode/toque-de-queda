import * as THREE from "three";
import { Loader } from "./files";
import type { Climate } from "./climate";
import { type Armory, Fingers, type Held } from "./armory";
import { BLOW, type Blow, Blows } from "./blows";
import { Drill } from "./drill";
import { paint } from "./father";
import type { Grab, Taker } from "./flights";
import { Glim } from "./glim";
import { Grasp } from "./grasp";
import { gunOf, STEPS } from "./guns";
import type { ItemId } from "./items";
import { airMaterial, type Materials } from "./materials";
import { ORDEAL, Ordeals } from "./ordeals";
import type { Player } from "./player";

/** Drawn this much smaller and nearer to the eyes, which gives the same picture
 *  and keeps the hands out of the walls that he stands against. */
const SMALL = 0.4;
/** Metres in the space of the eyes: right, up and back. */
const LAMP = { up: new THREE.Vector3(-0.18, -0.16, -0.4), down: new THREE.Vector3(-0.27, -0.62, -0.36), aside: new THREE.Vector3(-0.27, -0.13, -0.42) };
const HAND = { from: new THREE.Vector3(0.34, -0.55, -0.34), stow: new THREE.Vector3(0.12, -0.6, -0.34) };
/** How near and how far from the eyes his hand closes, in metres. */
const ARM = { least: 0.38, most: 0.46 };
/** The hand stops a bit short of the thing, below and to its right, so that one
 *  sees what it takes; and the arm comes from below, not across the picture. */
const SHORT = new THREE.Vector3(0.05, -0.055, 0), RISE = 0.42;
/** Seconds of reaching out for a thing, of closing the hand on it, and of putting
 *  it away; and the share of the last after which it is out of sight. */
const REACH = { out: 0.26, hold: 0.1, back: 0.46, gone: 0.75 };
/** The backpack before him, open: where it is held, from where it comes, and how
 *  far it leans towards his eyes. */
const BAG = { up: new THREE.Vector3(0.04, -0.11, -0.45), down: new THREE.Vector3(0.05, -0.72, -0.36), tilt: Math.PI / 3, rise: 0.34, fall: 0.3 };
/** The way of the hand into it: over it, at its mouth, and inside. */
const OVER = new THREE.Vector3(0.25, -0.025, -0.42), MOUTH = new THREE.Vector3(0.07, -0.115, -0.44), INSIDE = new THREE.Vector3(0.07, -0.18, -0.55);
/** Seconds of each part of that way, and those that the bag waits for more. */
const PUT = { over: 0.46, in: 0.17, out: 0.34, linger: 0.45 };
/** How far his hands follow each step, in metres. */
const STEP = { aside: 0.007, up: 0.009 };

/** Both hands against somebody who holds him: from where they come, how much of
 *  the push they are ahead before it, and seconds until they are gone after it. */
const PUSH = { from: new THREE.Vector3(0.24, -0.62, -0.26), strain: 0.35, back: 0.3 };

/** Radians and metres that both arms go up and down with the butt of a gun. */
const CLUB = { up: { turn: 0.42, y: 0.02, z: 0.06 }, down: { turn: 0.15, y: 0, z: -0.28 } };
/** The arms with a gun: metres that they are lower, and radians turned down, while
 *  it is put away; how far below the left one waits when it has no use; and how much
 *  lower the sights are than the middle of the picture, so that one sees whom he aims at. */
const GUN = { low: 0.34, tilt: 0.5, idle: 0.3, under: 0.02 };

const { clamp, degToRad, smoothstep } = THREE.MathUtils;

/** What he sees of himself in first person: the hand with the flashlight, and
 *  the one that takes things. */
export class Hands implements Taker {
  readonly scale = SMALL;
  readonly group = new THREE.Group();
  private readonly lamp = new THREE.Group();
  /** What he holds up when it is no flashlight. */
  readonly glim: Glim;
  private readonly glass = new THREE.Mesh(new THREE.CircleGeometry(0.028, 12), new THREE.MeshBasicMaterial({ color: "#fff6de", side: THREE.DoubleSide }));
  private readonly aim = new THREE.Vector3();
  private readonly spot = new THREE.Vector3();
  private readonly palm = new THREE.Vector3();
  readonly material: THREE.MeshLambertMaterial;
  private readonly light = { value: new THREE.Color() };
  private readonly inside = { value: 0 };
  private readonly goal = new THREE.Color();
  private reaching = Infinity;
  private grab: Grab | null = null;
  private sway = 0;
  /** The backpacks by the name of what he wears, the one in use, and how far up
   *  it is. The pouch at his waist needs none of this. */
  private readonly bags: Record<string, THREE.Mesh> = {};
  private bag: THREE.Mesh | null = null;
  private lifted = 0;
  private linger = 0;
  private keep = false;
  private readonly start = new THREE.Vector3();
  /** What befalls him, kept by plight.ts. */
  ordeals = new Ordeals();
  private readonly goalAt = new THREE.Vector3();
  /** What he does with a weapon, kept by fight.ts; the hand that holds it, and the
   *  places it goes through. */
  blows = new Blows();
  private weapon: Held | null = null;
  /** What he does with a gun, kept by gunplay.ts, and the arms that do it. */
  drill = new Drill();
  private fingers: Fingers | null = null;
  private readonly arms = new THREE.Group();
  /** The same arms on a vehicle, kept by ride.ts. */
  readonly grasp: Grasp;
  private readonly left: { mesh: THREE.Mesh; bone: THREE.Object3D; rest: THREE.Vector3 };
  private readonly mixer: THREE.AnimationMixer;
  private readonly acts = new Map<string, THREE.AnimationAction>();
  private readonly wielding: { mesh: THREE.Mesh; hold: Place; up: Place; hit: Place };
  private last: Blow = "golpe_corto";
  private readonly pushing: { mesh: THREE.Mesh; ready: Place; pushed: Place }[];

  static async load(materials: Materials, flashlight: THREE.BufferGeometry, candle: THREE.BufferGeometry): Promise<Hands> {
    const gltf = await new Loader().bring("manos");
    const part = (name: string) => {
      const mesh = gltf.scene.getObjectByName(name);
      if (!(mesh instanceof THREE.Mesh)) throw new Error(`No model for ${name}`);
      return mesh as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
    };
    return new Hands(part("mano_izq_linterna"), part("mano_der"), { morral_chico: part("morral_chico_abierto"), morral_grande: part("morral_grande_abierto") }, [part("mano_izq_empuja"), part("mano_der_empuja")], part("mano_der_mango"), { rig: gltf.scene.getObjectByName("vista")!, right: part("vista_der"), left: part("vista_izq"), clips: gltf.animations }, materials, flashlight, candle);
  }

  private constructor(
    holding: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>,
    readonly right: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>,
    bags: Record<string, THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>>,
    pushing: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>[],
    wielding: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>,
    gun: { rig: THREE.Object3D; right: Part; left: Part; clips: THREE.AnimationClip[] },
    materials: Materials,
    flashlight: THREE.BufferGeometry,
    candle: THREE.BufferGeometry,
  ) {
    const palettes = new Set<THREE.Texture>();
    const material = (this.material = airMaterial(materials.air, { value: 0 }, { body: this.light, inside: this.inside }));
    material.side = THREE.DoubleSide;
    for (const mesh of [holding, right, wielding, gun.right, gun.left, ...pushing, ...Object.values(bags)]) {
      paint(mesh.geometry, mesh.material.map!);
      palettes.add(mesh.material.map!);
      (mesh as THREE.Mesh).material = material;
      mesh.position.set(0, 0, 0);
    }
    for (const palette of palettes) palette.dispose();
    // Modelled lying on its side, with the lens towards -X.
    const torch = new THREE.Mesh(flashlight.clone().rotateY(-Math.PI / 2).translate(0.0016, -0.0315, -0.0115), material);
    this.glass.position.z = -0.1155;
    this.lamp.add(holding, torch, this.glass);
    this.glim = new Glim(this.lamp, [torch, this.glass], candle, material);
    this.group.add(this.lamp, right);
    for (const [name, mesh] of Object.entries(bags)) {
      this.bags[name] = mesh;
      mesh.visible = false;
      this.group.add(mesh);
    }
    this.pushing = pushing.map((mesh) => {
      const { ready, pushed } = mesh.userData as Record<string, number[]>;
      this.group.add(mesh);
      return { mesh, ready: placed(ready!), pushed: placed(pushed!) };
    });
    const { hold, up, hit } = wielding.userData as Record<string, number[]>;
    this.wielding = { mesh: wielding, hold: placed(hold!), up: placed(up!), hit: placed(hit!) };
    wielding.visible = this.arms.visible = false;
    this.arms.add(gun.rig, gun.right, gun.left);
    this.grasp = new Grasp(this.arms, gun.clips);
    this.group.add(wielding, this.arms);
    const bone = gun.rig.getObjectByName("vista_mano_l")!;
    this.left = { mesh: gun.left, bone, rest: bone.position.clone() };
    this.mixer = new THREE.AnimationMixer(gun.rig);
    for (const clip of gun.clips) {
      const action = this.mixer.clipAction(clip);
      action.timeScale = 0;
      this.acts.set(clip.name, action.play().setEffectiveWeight(0));
    }
    this.group.traverse((part) => {
      part.frustumCulled = false;
      part.receiveShadow = part instanceof THREE.Mesh;
    });
    this.group.visible = false;
  }

  /** The bag that he wears. */
  carry(name: string): void {
    if (this.bag) this.bag.visible = false;
    this.bag = this.bags[name] ?? null;
  }

  reach(point: THREE.Vector3, keep: boolean): Grab {
    // He is quicker than his hand: the last thing is in the bag now.
    if (this.grab) this.grab.taken = this.grab.stowed = true;
    this.aim.copy(point);
    this.reaching = 0;
    this.keep = keep;
    return (this.grab = { taken: false, stowed: false, share: 0 });
  }

  /** A weapon in his right hand, or nothing. */
  wield(armory: Armory, thing: ItemId | null): void {
    const { arms, material, wielding } = this;
    this.weapon?.group.removeFromParent();
    this.weapon = armory.hold(thing, material);
    const place = gunOf(thing) ? arms.getObjectByName("agarre_vista")! : (wielding.mesh.getObjectByName("agarre_mango") ?? wielding.mesh);
    if (this.weapon) place.add(this.weapon.group);
    if (!this.fingers && armory.loose.size) this.fingers = new Fingers(armory, arms.getObjectByName("dedos_vista")!, material);
  }

  /** Whether his hands are busy with something else. */
  get taking(): boolean {
    return this.right.visible;
  }

  hand(out: THREE.Vector3, turn: THREE.Quaternion): void {
    out.copy(this.palm);
    this.right.getWorldQuaternion(turn);
  }

  /** @param raised how far up he holds the flashlight, from 0 to 1 */
  update(dt: number, player: Player, climate: Climate, camera: THREE.Camera, raised: number, shining: number): void {
    const { group, lamp, right, spot } = this;
    group.position.copy(camera.position);
    group.quaternion.copy(camera.quaternion);
    group.scale.setScalar(SMALL);

    const { position } = player;
    climate.at(position.x, position.y, position.z, this.goal);
    this.light.value.lerp(this.goal, 1 - Math.exp(-7 * dt));
    this.inside.value += (climate.inside - this.inside.value) * (1 - Math.exp(-7 * dt));

    this.sway += (Math.min(1, player.speed / 2.4) - this.sway) * Math.min(1, dt * 7);
    const stride = (player.travelled / (player.running ? 1.05 : 0.74)) * Math.PI;
    const strength = this.sway * (player.running ? 2.2 : 1);
    const aside = Math.cos(stride) * STEP.aside * strength, up = -Math.abs(Math.sin(stride)) * STEP.up * strength;

    // Both hands are needed for that: the light stays, the flashlight goes.
    raised *= (1 - this.push()) * (1 - this.drill.loading);
    lamp.visible = raised > 0;
    this.lift(dt);
    this.strike(aside, up);
    this.handle(aside, up, raised);
    lamp.position.lerpVectors(LAMP.down, spot.lerpVectors(LAMP.up, LAMP.aside, this.lifted), smoothstep(raised, 0, 1));
    lamp.position.x += aside;
    lamp.position.y += up + this.blows.shake * 0.004;
    lamp.rotation.set(0.05 - 0.6 * (1 - raised), -0.06, 0);
    this.glass.material.color.set("#4a4a44").lerp(LIT, shining);

    const { out, hold, back, gone } = REACH;
    const time = (this.reaching += dt), bag = this.keep ? this.bag : null, closed = out + hold;
    // Seconds from the closed hand until the thing is out of sight, and to the end.
    const put = bag ? PUT.over + PUT.in : back * gone, end = closed + (bag ? put + PUT.out : back);
    const { grab } = this;
    if (grab) {
      grab.taken = time >= out + hold * 0.4;
      grab.share = clamp((time - closed) / put, 0, 1);
      if (grab.share === 1) {
        grab.stowed = true;
        this.grab = null;
      }
    }
    right.visible = time < end && !this.pushing[0]!.mesh.visible;
    if (!right.visible) return;
    const shut = smoothstep(time, out * 0.75, closed);
    right.morphTargetInfluences![0] = bag ? shut * (1 - smoothstep(time, closed + put - 0.06, closed + put + 0.06)) : shut;
    // Along the line from his eyes to the thing, no farther than his arm goes.
    camera.updateMatrixWorld();
    if (time < closed) {
      spot.copy(this.aim).applyMatrix4(camera.matrixWorldInverse);
      if (spot.z > -0.1) spot.set(0, -0.3, -1);
      spot.setLength(clamp(spot.length(), ARM.least, ARM.most)).add(SHORT);
      this.start.copy(spot);
      if (time < out) spot.lerpVectors(HAND.from, spot, smoothstep(time, 0, out));
    } else if (!bag) spot.lerpVectors(this.start, HAND.stow, smoothstep(time, closed, closed + back));
    else if (time < closed + PUT.over) bend(spot, this.start, OVER, MOUTH, smoothstep(time, closed, closed + PUT.over));
    else if (time < closed + put) spot.lerpVectors(MOUTH, INSIDE, smoothstep(time, closed + PUT.over, closed + put));
    else bend(spot, INSIDE, OVER, HAND.from, smoothstep(time, closed + put, end));
    right.position.copy(spot);
    const flat = bag ? smoothstep(time, closed, closed + PUT.over) : 0;
    right.rotation.set(RISE * (1 - flat) + clamp(spot.y * 0.8, -0.5, 0.4), clamp(-spot.x * 1.2, -0.6, 0.6), 0);
    // Where it is drawn, not where it seems to be: the bag has to cover it.
    this.palm.copy(spot).multiplyScalar(SMALL).applyMatrix4(camera.matrixWorld);
  }

  /** The weapon before him, over his shoulder, and down on somebody. */
  private strike(aside: number, up: number): void {
    const { blows, wielding, goalAt } = this, { mesh, hold } = wielding;
    mesh.visible = blows.drawn > 0 && blows.thing !== null && !this.drill.gun;
    if (!mesh.visible) return;
    this.weapon?.pose(this.drill, 1);
    this.last = blows.act ?? this.last;
    const time = blows.time[this.last], share = smoothstep(blows.share[this.last], 0, 1), { contact, seconds } = BLOW[this.last];
    const raised = smoothstep(time, 0, contact * 0.62), hit = smoothstep(time, contact * 0.7, contact), back = smoothstep(time, contact + (seconds - contact) * 0.25, seconds);
    mesh.position.copy(hold.at);
    TILT.copy(hold.turn);
    for (const [place, part] of [[wielding.up, raised], [wielding.hit, hit], [hold, back]] as const) {
      mesh.position.lerp(place.at, part * share);
      TILT.lerp(place.turn, part * share);
    }
    // Out of breath the hand goes up and down with his chest.
    mesh.position.x += aside;
    mesh.position.y += up + (Math.sin(blows.beat) * 0.012 - 0.01) * blows.tired + blows.shake * 0.004;
    mesh.rotation.set(TILT.x, TILT.y, TILT.z);
    mesh.position.lerpVectors(goalAt.copy(HAND.from), this.spot.copy(mesh.position), smoothstep(blows.drawn, 0, 1));
  }

  /** Both arms with a gun, as the clips have them. */
  private handle(aside: number, up: number, raised: number): void {
    const { arms, blows, drill, acts, left } = this, { gun, share, time } = drill;
    arms.visible = gun !== null && blows.drawn > 0;
    if (!gun || !arms.visible) return;
    for (const action of acts.values()) action.setEffectiveWeight(0);
    for (const step of STEPS) {
      const action = share[step] ? acts.get(`vista_${gun.view}_${step}`) : undefined;
      if (!action) continue;
      const { duration } = action.getClip();
      action.time = step === "lista" || step === "apunta" ? time[step] % duration : Math.min(time[step], duration - 1e-3);
      action.setEffectiveWeight(share[step]);
    }
    // The mixer leaves alone what its clips do not change.
    left.bone.position.copy(left.rest);
    this.mixer.update(0);
    left.rest.copy(left.bone.position);
    // With the flashlight in it, the left hand comes only to load.
    const busy = gun.both ? 1 : Math.max(drill.loading, 1 - smoothstep(raised, 0, 0.7));
    left.bone.position.y -= GUN.idle * (1 - busy);
    left.mesh.visible = busy > 0.02;
    left.mesh.morphTargetInfluences![0] = drill.shut;
    const away = 1 - smoothstep(blows.drawn, 0, 1), steady = 1 - 0.7 * drill.aimed;
    arms.position.set(aside * steady, up * steady + (Math.sin(blows.beat) * 0.012 - 0.01) * blows.tired + blows.shake * 0.003 - GUN.low * away - GUN.under * drill.aimed, 0);
    arms.rotation.x = -GUN.tilt * away;
    this.club(arms);
    this.weapon?.pose(drill, 1);
    this.fingers?.show(drill.fingers);
  }

  /** With the butt of a gun: up, and down on whoever lies there. */
  private club({ position, rotation }: THREE.Object3D): void {
    const { share, time } = this.blows, act = share.remata_dos > share.remata ? "remata_dos" : "remata", part = smoothstep(share[act], 0, 1);
    if (!part) return;
    const { contact, seconds } = BLOW[act], now = time[act];
    const up = smoothstep(now, 0, contact * 0.62) * (1 - smoothstep(now, contact * 0.7, contact));
    const down = smoothstep(now, contact * 0.7, contact) * (1 - smoothstep(now, contact + (seconds - contact) * 0.25, seconds));
    rotation.x += part * (CLUB.up.turn * up + CLUB.down.turn * down);
    position.y += part * (CLUB.up.y * up + CLUB.down.y * down);
    position.z += part * (CLUB.up.z * up + CLUB.down.z * down);
  }

  /** Against whoever holds him, and away with him. Returns how far they are up. */
  private push(): number {
    const { share, time, effort, jolt } = this.ordeals, { lands, seconds } = ORDEAL.empuja;
    const shoves = share.empuja > 0;
    const up = Math.min(1, share.forcejeo + share.empuja) * (shoves ? 1 - smoothstep(time.empuja, seconds - PUSH.back, seconds) : 1);
    const ahead = shoves ? THREE.MathUtils.lerp(PUSH.strain * effort, 1, smoothstep(time.empuja, 0, lands)) : PUSH.strain * effort;
    const now = performance.now() / 1000;
    this.pushing.forEach(({ mesh, ready, pushed }, i) => {
      mesh.visible = up > 0;
      if (!up) return;
      const side = i ? 1 : -1;
      mesh.position.lerpVectors(ready.at, pushed.at, ahead);
      mesh.rotation.set(THREE.MathUtils.lerp(ready.turn.x, pushed.turn.x, ahead), 0, 0);
      // A little all the time, and much more with every effort.
      const shake = 0.0015 + 0.009 * jolt;
      mesh.position.x += Math.sin(now * 47 + i * 2) * shake;
      mesh.position.y += Math.sin(now * 61 + i) * shake;
      mesh.position.z -= 0.035 * jolt;
      this.spot.set(PUSH.from.x * side, PUSH.from.y, PUSH.from.z);
      mesh.position.lerpVectors(this.spot, this.goalAt.copy(mesh.position), smoothstep(up, 0, 1));
    });
    return up;
  }

  /** The backpack comes up once he holds the thing, waits for more, and goes. */
  private lift(dt: number): void {
    const { bag } = this, { out, hold } = REACH, time = this.reaching;
    const busy = this.keep && time < out + hold + PUT.over + PUT.in;
    this.linger = busy ? PUT.linger : this.linger - dt;
    // While he reaches for the next thing it stays lower, out of the way.
    const goal = !bag || this.linger <= 0 ? 0 : busy && time < out + hold * 0.6 ? Math.min(this.lifted, 0.4) : 1;
    this.lifted += clamp(goal - this.lifted, -dt / BAG.fall, dt / BAG.rise);
    if (!bag) return;
    bag.visible = this.lifted > 0;
    const share = smoothstep(this.lifted, 0, 1);
    bag.position.lerpVectors(BAG.down, BAG.up, share);
    bag.rotation.x = BAG.tilt * (0.55 + 0.45 * share);
  }
}

type Part = THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;

const TILT = new THREE.Vector3();
const LIT = new THREE.Color("#fff6de").multiplyScalar(5);

interface Place {
  at: THREE.Vector3;
  turn: THREE.Vector3;
}
/** As the model has it: metres, and degrees around each axis. */
const placed = ([x, y, z, ...turn]: number[]): Place => ({ at: new THREE.Vector3(x, y, z), turn: new THREE.Vector3(...turn.map(degToRad)) });

/** A point of the curve from `a` to `c` that bends towards `b`. */
function bend(out: THREE.Vector3, a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, t: number): THREE.Vector3 {
  return out.copy(a).multiplyScalar((1 - t) ** 2).addScaledVector(b, 2 * t * (1 - t)).addScaledVector(c, t * t);
}
