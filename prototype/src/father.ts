import * as THREE from "three";
import { Loader } from "./files";
import type { Climate } from "./climate";
import type { Grab, Taker } from "./flights";
import { type Gesture, GESTURES, Gestures } from "./gestures";
import { airMaterial, type Materials } from "./materials";
import { type Armory, Fingers, type Grips, type Held } from "./armory";
import { type Blow, BLOWS, Blows } from "./blows";
import { applyDance, type Dance, DANCE_BPM } from "./dance";
import { Drill } from "./drill";
import { BODY_CLIPS, clipOf, STEPS } from "./guns";
import type { ItemId } from "./items";
import { type Ordeal, ORDEALS, Ordeals } from "./ordeals";
import { JUMP, type Player } from "./player";
import { Posture } from "./posture";
import { Glim } from "./glim";
import { AIM, type Lens } from "./torch";

const CLIPS = ["idle", "walk", "run", "crouch_idle", "crouch_walk", "jump", "fall", "cojea", "cojea_quieto"] as const;
type Clip = (typeof CLIPS)[number];

/** Metres covered by one loop: the speed each was made for times its length. */
const STRIDE: Partial<Record<Clip, number>> = { walk: 2.0 * (44 / 60), run: 4.6 * (36 / 60), crouch_walk: 1.1, cojea: 1.12 };
/** Moments of the jump, in seconds: his feet leave the ground, touch it again,
 *  and he stands straight. */
const AIR = { off: 12 / 60, on: 34 / 60, end: 64 / 60 };
/** He has left the ground before anybody sees him bend his knees, so the picture
 *  catches up: from this moment of the clip, in this many seconds. */
const PUSH = { from: 6 / 60, time: 0.1 };
/** What he can carry, one at a time, as separate meshes of his model. */
const BAGS = ["carga_canguro", "carga_morral_chico", "carga_morral_grande"] as const;
export type Bag = (typeof BAGS)[number];
/** Clips that run by themselves; the others stand where he is in them. */
const RUNS: ReadonlySet<string> = new Set<Clip | "herido_uno">(["idle", "crouch_idle", "fall", "cojea_quieto", "herido_uno"]);
const TURN = 11; // radians per second at most
const LOOK = 1.15; // how far the head follows the camera, in radians

/** The same backpacks off his shoulder, with straps that hang loose. */
const LOOSE = ["suelto_morral_chico", "suelto_morral_grande"] as const;
/** Bones that carry him. The others are free for a gesture while he walks. */
const LEGS = /^(hips|thigh|shin|foot|toes)/;
/** What a closed hand holds, in the space of its bone: the middle of it, and for
 *  the flashlight also the way its lens looks. */
const HELD = {
  thing: new THREE.Vector3(0.0512, 0.0672, -0.0027),
  lamp: new THREE.Matrix4().compose(new THREE.Vector3(-0.0345, 0.0671, 0.0008), new THREE.Quaternion(0.2228, -0.3577, 0.6677, 0.6137), new THREE.Vector3(1, 1, 1)),
  way: new THREE.Vector3(0.1416, 0.7511, -0.6448),
};
/** Metres from the wrist to the middle of the palm, and from the middle of the
 *  flashlight to its lens. */
const PALM = 0.07, LENS = 0.115;
/** Metres of the beam that show in the air. */
const SHAFT = 3.2;
const GLASS = { off: new THREE.Color("#4a4a44"), on: new THREE.Color("#fff6de").multiplyScalar(5) };
/** Bones that move after the clips have, in the order they are turned. */
const POSED = ["spine", "chest", "neck", "head", "upper_armr", "forearmr", "upper_arml", "forearml", "handl"] as const;

const { damp, clamp, smoothstep } = THREE.MathUtils;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));

/** The palette colour of every corner, in the attribute the street uses. */
export function paint(geometry: THREE.BufferGeometry, palette: THREE.Texture): void {
  const image = palette.image as ImageBitmap;
  const canvas = document.createElement("canvas");
  canvas.width = image.width;
  canvas.height = image.height;
  const context = canvas.getContext("2d", { willReadFrequently: true })!;
  context.drawImage(image, 0, 0);
  const { data } = context.getImageData(0, 0, image.width, image.height);
  const uv = geometry.getAttribute("uv");
  const tint = new Uint8Array(uv.count * 4);
  for (let i = 0; i < uv.count; i++) {
    const at = (Math.floor(uv.getY(i) * image.height) * image.width + Math.floor(uv.getX(i) * image.width)) * 4;
    tint.set([data[at]!, data[at + 1]!, data[at + 2]!, 255], i * 4);
  }
  geometry.setAttribute("tint", new THREE.BufferAttribute(tint, 4, true));
  geometry.deleteAttribute("uv");
}

/** The player's body, seen only from outside. It follows the player and never
 *  moves him: clips, heading and light all come from what he really does. */
export class Father implements Taker {
  readonly scale = 1;
  readonly group = new THREE.Group();
  /** Top of the head above the floor. */
  height = 1.78;
  private heading = 0;
  private roll = 0;
  private pace = 0;
  private moving = 0;
  private crouch = 0;
  private air = 0;
  /** Seconds into the jump. */
  private leap = 0;
  /** Seconds since he pushed himself off, and metres that the picture is behind. */
  private push = -1;
  private behind = 0;
  /** How much of a long fall it is. */
  private falling = 0;
  private phase = 0;
  private look = 0;
  private fresh = true;
  private readonly light = { value: new THREE.Color() };
  private readonly inside = { value: 0 };
  private readonly goal = new THREE.Color();
  private readonly gestures = new Gestures();
  /** What befalls him, kept by plight.ts. */
  ordeals = new Ordeals();
  /** What he does with a weapon, kept by fight.ts, and the weapon in his hand. */
  blows = new Blows();
  /** Puts his arms round something that he carries, after all the rest. */
  carries: () => void = () => {};
  private weapon: Held | null = null;
  /** What he does with a gun, kept by gunplay.ts, and what his left fingers bring. */
  drill = new Drill();
  private fingers: Fingers | null = null;
  private readonly rolls: Partial<Record<Ordeals["stuff"], THREE.BufferGeometry>> = {};
  /** What is left of the bandage, in his right hand. */
  private bandage: THREE.Mesh | null = null;
  private loose = false;
  /** He sits in a car. */
  private sunk = false;
  private bag: Bag | null = null;
  /** The flashlight in his left hand, how far aside it points, and its glow. */
  private lamp: THREE.Group | null = null;
  /** What he holds up when it is no flashlight. */
  glim: Glim | null = null;
  private glass: THREE.Mesh<THREE.BufferGeometry, THREE.MeshBasicMaterial> | null = null;
  private readonly beam = beamMaterial();
  /** Shapes of the model that close his hands. */
  private fists: Record<string, number> = {};
  private swing = 0;
  glowing = 0;
  haze = 0;
  /** Music genre currently heard near him, for dancing when standing still. */
  groove: Dance | null = null;
  private lastGroove: Dance = "cumbia";
  private danceTime = 0;
  private danceWeight = 0;
  private danceNow = false;
  readonly lens: Lens = { position: new THREE.Vector3(), way: new THREE.Vector3(0, 0, -1) };
  private readonly mixer: THREE.AnimationMixer;
  /** Every clip in two halves, legs and the rest, which may play different ones. */
  private readonly clips: Record<Clip | Gesture | Ordeal | Blow | "herido_uno", { legs: THREE.AnimationAction; rest: THREE.AnimationAction }>;
  /** Of the guns, from the waist up. */
  private readonly armed: Record<string, THREE.AnimationAction> = {};
  readonly bones: Record<string, THREE.Bone> = {};
  /** What a vehicle makes of him, kept by ride.ts. */
  readonly posture: Posture;
  private readonly rest = POSED.map(() => new THREE.Quaternion());
  readonly body: THREE.SkinnedMesh<THREE.BufferGeometry, THREE.Material>;
  /** Body and bags, all with the body's material, and their veils. */
  readonly parts: THREE.SkinnedMesh[] = [];
  /** Garments he has on, by the names of their meshes (wardrobe.ts). */
  readonly worn = new Set<string>();
  private readonly veils: THREE.Group;
  readonly copies: THREE.Group[] = [];

  static async load(materials: Materials): Promise<Father> {
    const gltf = await new Loader().bring("padre");
    return new Father(gltf.scene, gltf.animations, materials);
  }

  private constructor(private readonly model: THREE.Object3D, animations: THREE.AnimationClip[], materials: Materials) {
    this.body = model.getObjectByName("padre_mesh") as Father["body"];
    const old = this.body.material as THREE.MeshStandardMaterial;
    for (const name of ["padre_mesh", ...BAGS, ...LOOSE]) {
      const part = model.getObjectByName(name) as THREE.SkinnedMesh | undefined;
      if (!part) continue;
      paint(part.geometry, old.map!);
      this.parts.push(part);
    }
    old.map!.dispose();
    old.dispose();
    const material = airMaterial(materials.air, { value: 0 }, { body: this.light, inside: this.inside });
    material.side = THREE.DoubleSide;
    // Always in the blended pass, so that fading never compiles a new shader,
    // but before the glass, which has to cover him.
    material.transparent = true;
    for (const part of this.parts) {
      part.material = material;
      part.renderOrder = -1;
      part.receiveShadow = true;
      part.frustumCulled = false;
    }
    this.fists = this.body.morphTargetDictionary ?? {};
    // Depth first while he fades, or his far side would show through the near one.
    this.veils = this.copy(new THREE.MeshBasicMaterial({ colorWrite: false, transparent: true, side: THREE.DoubleSide }));
    for (const veil of this.veils.children) veil.renderOrder = -2;

    model.traverse((node) => {
      if (node instanceof THREE.Bone) this.bones[node.name] = node;
    });
    this.mixer = new THREE.AnimationMixer(model);
    this.clips = Object.fromEntries(
      [...CLIPS, ...GESTURES, ...ORDEALS, ...BLOWS, "herido_uno"].map((name) => {
        const clip = THREE.AnimationClip.findByName(animations, name)!;
        const half = (legs: boolean) => {
          const action = this.mixer.clipAction(new THREE.AnimationClip(`${name} ${legs ? "legs" : "rest"}`, clip.duration, clip.tracks.filter((track) => LEGS.test(track.name) === legs)));
          if (!RUNS.has(name)) action.timeScale = 0; // set by what he does instead
          return action.play().setEffectiveWeight(0);
        };
        return [name, { legs: half(true), rest: half(false) }];
      }),
    ) as Father["clips"];
    for (const name of BODY_CLIPS) {
      const clip = THREE.AnimationClip.findByName(animations, name)!;
      const action = this.mixer.clipAction(new THREE.AnimationClip(name, clip.duration, clip.tracks.filter((track) => !LEGS.test(track.name))));
      action.timeScale = 0;
      this.armed[name] = action.play().setEffectiveWeight(0);
    }
    this.posture = new Posture(this.mixer, animations, this.bones);
    this.group.add(model, this.veils);
    this.group.visible = false;
    this.carry("carga_canguro");
  }

  /** The same moving body, with all he may carry, in another material. */
  copy(material: THREE.Material): THREE.Group {
    const group = new THREE.Group();
    for (const part of this.parts) {
      const mesh = new THREE.SkinnedMesh(part.geometry, material);
      mesh.name = part.name;
      mesh.bind(part.skeleton, part.bindMatrix);
      mesh.frustumCulled = false;
      mesh.visible = part.visible;
      mesh.morphTargetInfluences = part.morphTargetInfluences;
      group.add(mesh);
    }
    this.copies.push(group);
    return group;
  }

  /** Puts on one bag, or none. */
  carry(bag: Bag | null): void {
    this.bag = bag;
    // Against the seat of a car there is no room for a backpack.
    const { sunk } = this, worn = sunk && bag !== "carga_canguro" ? null : this.loose ? bag?.replace("carga", "suelto") : bag;
    for (const mesh of [this.parts, ...this.copies.map((copy) => copy.children)].flat()) mesh.visible = mesh.name === "padre_mesh" || mesh.name === worn || (this.worn.has(mesh.name) && !((this.loose || sunk) && mesh.name.startsWith("tirantes")));
  }

  /** Gives him a flashlight, which stays out of sight until he raises it. */
  equip(flashlight: THREE.BufferGeometry, rolls: Record<Ordeals["stuff"], THREE.BufferGeometry>, candle: THREE.BufferGeometry): void {
    Object.assign(this.rolls, rolls);
    this.bandage = new THREE.Mesh(rolls.vendas, this.body.material);
    this.bandage.position.copy(HELD.thing);
    this.bandage.renderOrder = -1;
    this.bandage.frustumCulled = this.bandage.visible = false;
    this.bones.handr!.add(this.bandage);
    // Modelled lying on its side, with the lens towards -X.
    const mesh = new THREE.Mesh(flashlight.clone().translate(-0.0115, -0.0315, -0.0016).rotateY(-Math.PI / 2), this.body.material);
    const glass = (this.glass = new THREE.Mesh(new THREE.CircleGeometry(0.028, 12), new THREE.MeshBasicMaterial({ color: GLASS.off.clone(), side: THREE.DoubleSide, transparent: true })));
    glass.position.z = -LENS;
    mesh.renderOrder = glass.renderOrder = -1;
    mesh.frustumCulled = glass.frustumCulled = false;
    const shaft = new THREE.Mesh(new THREE.CylinderGeometry(0.028, 0.028 + SHAFT * Math.tan(0.3), SHAFT, 20, 1, true).translate(0, -SHAFT / 2, 0).rotateX(Math.PI / 2), this.beam);
    shaft.position.z = -LENS;
    shaft.frustumCulled = false;
    this.lamp = new THREE.Group().add(mesh, glass, shaft);
    this.glim = new Glim(this.lamp, [mesh, glass, shaft], candle, this.body.material as THREE.Material, true);
    this.lamp.matrixAutoUpdate = false;
    this.lamp.visible = false;
    this.group.add(this.lamp);
  }

  /** Where his right hand holds the weapons that came before armas.glb. */
  get grips(): Grips {
    return (this.model.getObjectByName("agarre_r")?.userData.grips ?? {}) as Grips;
  }

  /** A weapon in his right hand, or nothing. */
  wield(armory: Armory, thing: ItemId | null): void {
    const { model, bones, body } = this;
    this.weapon?.group.removeFromParent();
    this.weapon = armory.hold(thing, body.material);
    if (this.weapon) (model.getObjectByName("agarre_r") ?? bones.handr!).add(this.weapon.group);
    const pinch = model.getObjectByName("dedos_l");
    if (!this.fingers && pinch && armory.loose.size) this.fingers = new Fingers(armory, pinch, body.material);
  }

  /** Whether his hands are busy with something else. */
  get taking(): boolean {
    return this.gestures.whole > 0.02;
  }

  /** Faces where the player looks, at once: for a change of view or of place. */
  face(player: Player): void {
    this.heading = player.yaw;
    this.gestures.stop();
    this.look = this.roll = this.air = this.behind = this.falling = 0;
    this.fresh = true;
  }

  /** Where he faces, as an angle like the player's. */
  get facing(): number {
    return this.heading;
  }

  reach(point: THREE.Vector3, keep: boolean): Grab {
    return this.gestures.reach(point, point.y - this.group.position.y, this.bag !== "carga_canguro", keep);
  }

  hand(out: THREE.Vector3, turn: THREE.Quaternion): void {
    const { matrixWorld } = this.bones.handr!;
    out.copy(HELD.thing).applyMatrix4(matrixWorld);
    turn.setFromRotationMatrix(matrixWorld);
  }

  /** @param raised how far up he holds the flashlight, from 0 to 1 */
  update(dt: number, player: Player, climate: Climate, camera: THREE.Camera, raised: number): void {
    // To load a gun he needs the hand of the flashlight.
    raised *= 1 - this.drill.loading;
    this.gestures.update(dt);
    if (this.gestures.loose !== this.loose || this.posture.sunk !== this.sunk) {
      this.loose = this.gestures.loose;
      this.sunk = this.posture.sunk;
      this.carry(this.bag);
    }
    this.turn(dt, player);
    this.step(dt, player);
    const { group, model, body, veils } = this;
    group.position.copy(player.position);
    group.position.y -= this.behind;
    group.rotation.set(0, this.heading + Math.PI, this.roll, "YXZ");
    this.posture.place(group);

    const { position } = player;
    climate.at(position.x, position.y, position.z, this.goal);
    const share = this.fresh ? 1 : 1 - Math.exp(-7 * dt);
    this.light.value.lerp(this.goal, share);
    this.inside.value += (climate.inside - this.inside.value) * share;
    this.fresh = false;

    // Too close to be anything but a wall of denim: let the street show instead.
    const { x, y, z } = camera.position;
    const over = Math.max(0, y - group.position.y - this.height);
    const shown = smoothstep(Math.hypot(x - group.position.x, z - group.position.z, over), 0.5, 0.95);
    body.material.opacity = shown;
    model.visible = shown > 0.01;
    veils.visible = model.visible && shown < 1;
    group.updateMatrixWorld(true);
    this.stretch();
    this.posture.still();
    for (const [name, share] of this.posture.fists) this.fist(name, share);
    this.carries();
    this.shineOn(dt, camera, raised);
  }

  /** Heel and toes of both shoes, at the height of the ankle's shade. */
  shoes(out: THREE.Vector3[]): void {
    (["l", "r"] as const).forEach((side, i) => {
      const heel = out[i * 2]!.setFromMatrixPosition(this.bones[`foot${side}`]!.matrixWorld);
      const toe = out[i * 2 + 1]!.setFromMatrixPosition(this.bones[`toes${side}`]!.matrixWorld);
      const dx = toe.x - heel.x, dz = toe.z - heel.z;
      heel.set(heel.x - dx * 0.5, heel.y - 0.05, heel.z - dz * 0.5);
      toe.set(toe.x + dx * 0.7, toe.y + 0.03, toe.z + dz * 0.7);
    });
  }

  /** Towards where he moves; against a wall, towards where he wants to go. */
  private turn(dt: number, player: Player): void {
    const { velocity, intent, speed } = player;
    const from = this.heading, { posture } = this;
    if (posture.frame) {
      this.roll = damp(this.roll, 0, 8, dt);
      return void (this.heading += wrap(posture.yaw - from) * (posture.share ? 1 : 1 - Math.exp(-dt * 14)));
    }
    const way = speed > 0.35 ? velocity : intent;
    const led = this.ordeals.aim ?? this.blows.aim ?? this.drill.aim;
    const busy = led !== null || this.gestures.facing, aim = led ?? this.gestures.aim;
    if (busy || way.x || way.z) {
      const x = busy ? aim.x - player.position.x : way.x, z = busy ? aim.z - player.position.z : way.z;
      const gap = wrap(Math.atan2(-x, -z) - this.heading);
      const step = gap * (1 - Math.exp(-dt * 10));
      this.heading += clamp(step, -TURN * dt, TURN * dt);
    }
    const rate = dt > 0 ? wrap(this.heading - from) / dt : 0;
    this.roll = damp(this.roll, clamp(-rate * speed * 0.006, -0.12, 0.12), 8, dt);
  }

  private step(dt: number, player: Player): void {
    const { clips, bones, gestures, ordeals, blows, drill, posture } = this;
    // On a vehicle his feet do nothing, however fast he goes.
    const speed = posture.frame && (posture.share || posture.whole) ? 0 : player.speed;
    this.pace = damp(this.pace, speed, 16, dt);
    this.crouch = damp(this.crouch, player.body === "crouch" ? 1 : 0, 9, dt);
    const low = this.crouch, high = 1 - low;
    // Whole strides even when a wall slows him down: a half walk drags its feet.
    this.moving = damp(this.moving, smoothstep(speed, 0.08, 0.5), 11, dt);
    const { moving } = this;
    const running = smoothstep(this.pace, 2.3, 4.2);
    // A long fall ends in the same landing as a jump, but not from one frame to the next.
    this.falling = damp(this.falling, this.rise(dt, player), 20, dt);
    const { falling } = this;
    const { air } = this, ground = 1 - air;
    // What befalls him has all of him, and leaves the others the rest.
    const free = (1 - ordeals.whole) * (1 - posture.whole), { lame, hurt } = ordeals, sound = 1 - lame;
    // A gun has him from the waist up.
    const armed = drill.gun ? smoothstep(blows.drawn, 0, 1) * (1 - blows.whole) : 0, arms = free * (1 - armed);
    for (const action of Object.values(this.armed)) action.setEffectiveWeight(0);
    if (drill.gun && armed) for (const step of STEPS) {
      const action = drill.share[step] ? this.armed[clipOf(drill.gun, step)] : undefined;
      if (!action) continue;
      const { duration } = action.getClip();
      action.time = step === "lista" || step === "apunta" ? drill.time[step] % duration : Math.min(drill.time[step], duration - 1e-3);
      action.setEffectiveWeight(drill.share[step] * armed * free);
    }
    const weights: Record<Clip, number> = {
      idle: ground * high * (1 - moving) * sound,
      walk: ground * high * moving * (1 - running) * sound,
      run: ground * high * moving * running * sound,
      crouch_idle: ground * low * (1 - moving),
      crouch_walk: ground * low * moving,
      jump: air * (1 - falling),
      fall: air * falling,
      cojea: ground * high * moving * lame,
      cojea_quieto: ground * high * (1 - moving) * lame,
    };
    clips.jump.legs.time = clips.jump.rest.time = this.leap;
    // A gesture takes over from the hips up; his legs join in only if he stands.
    const struck = blows.whole, whole = gestures.whole * (1 - struck) + struck, planted = ground * high * (1 - moving);
    const sum = Math.max(1, GESTURES.reduce((all, name) => all + gestures.share[name], 0));
    for (const name of GESTURES) {
      const { legs, rest } = clips[name], share = (gestures.share[name] / sum) * (1 - struck);
      legs.time = rest.time = gestures.time[name];
      legs.setEffectiveWeight(share * planted * free);
      rest.setEffectiveWeight(share * arms);
    }
    const hits = Math.max(1, BLOWS.reduce((all, name) => all + blows.share[name], 0));
    for (const name of BLOWS) {
      const { legs, rest } = clips[name], share = blows.share[name] / hits;
      legs.time = rest.time = Math.min(blows.time[name], legs.getClip().duration - 1e-3);
      legs.setEffectiveWeight(share * planted * free);
      rest.setEffectiveWeight(share * arms);
    }
    const all = Math.max(1, ORDEALS.reduce((sum, name) => sum + ordeals.share[name], 0));
    for (const name of ORDEALS) {
      const { legs, rest } = clips[name];
      legs.time = rest.time = Math.min(ordeals.time[name], legs.getClip().duration - 1e-3);
      legs.setEffectiveWeight(ordeals.share[name] / all);
      rest.setEffectiveWeight(ordeals.share[name] / all);
    }
    // One scratch: he holds his arm, whatever his legs do.
    const holds = hurt * ground;
    clips.herido_uno.rest.setEffectiveWeight(holds * (1 - whole) * arms);
    // A blend with standing still shortens the stride, so it needs more steps
    // for the same ground: that is what keeps the feet from sliding.
    let stride = 0, longest = 0;
    for (const name of CLIPS) {
      clips[name].legs.setEffectiveWeight(weights[name] * (1 - whole * planted) * free);
      clips[name].rest.setEffectiveWeight(weights[name] * (1 - whole) * (1 - holds) * arms);
      stride += weights[name] * (STRIDE[name] ?? 0);
      longest += (weights[name] / (moving || 1)) * (STRIDE[name] ?? 0);
    }
    // While he aims he may walk backwards.
    const back = drill.aim && player.velocity.x * Math.sin(this.heading) + player.velocity.z * Math.cos(this.heading) > 0.3 * player.speed ? -1 : 1;
    if (longest) this.phase = (this.phase + (back * player.speed * dt * ground) / Math.max(stride, longest * 0.5) + 1) % 1;
    for (const name of CLIPS) if (STRIDE[name]) clips[name].legs.time = clips[name].rest.time = this.phase * clips[name].legs.getClip().duration;

    // The mixer skips bones whose clip has not changed, so undo the pose first.
    const neck = bones.neck!, head = bones.head!;
    POSED.forEach((name, i) => bones[name]!.quaternion.copy(this.rest[i]!));
    posture.play();
    this.mixer.update(dt);
    posture.keep();
    POSED.forEach((name, i) => this.rest[i]!.copy(bones[name]!.quaternion));
    const aside = wrap(player.yaw - this.heading);
    this.look = damp(this.look, Math.abs(aside) > 2.2 || ordeals.whole > 0.5 ? 0 : clamp(aside, -LOOK, LOOK), 6, dt);
    // Out of breath he bends a little, and his chest goes up and down.
    const { tired } = blows, pants = tired * free;
    bones.spine!.rotateX((0.1 + 0.02 * Math.sin(blows.beat)) * pants);
    bones.chest!.rotateX((0.06 + 0.055 * Math.sin(blows.beat)) * pants);
    for (const side of ["forearml", "forearmr"]) bones[side]!.rotateZ(blows.shake * 0.04 * free);
    neck.rotateY(this.look * 0.4);
    head.rotateY(this.look * 0.6);
    if (this.groove) this.lastGroove = this.groove;
    const dancing = this.groove !== null && this.moving < 0.15 && free > 0.5 && whole < 0.2 && !this.sunk && !this.drill.aim && !this.blows.thing;
    this.danceWeight = damp(this.danceWeight, dancing ? 1 : 0, 5, dt);
    this.danceNow = this.danceWeight > 0.01;
    if (this.danceNow) {
      const bpm = DANCE_BPM[this.groove ?? this.lastGroove];
      if (!Number.isFinite(this.danceTime)) this.danceTime = 0;
      this.danceTime = (this.danceTime + dt * (bpm / 60) * Math.PI * 2) % (Math.PI * 8);
    } else {
      this.danceTime = 0;
    }
    this.height = 1.78 - 0.4 * this.crouch;
  }

  /** Where the jump is, from how fast he goes up or down, and how much of him it
   *  takes. Returns how much of a long fall it has become. */
  private rise(dt: number, player: Player): number {
    if (player.grounded) {
      // The rest of the clip sinks his weight and brings it back, less when he runs on.
      this.leap = clamp(this.leap + dt, AIR.on, AIR.end);
      this.air = damp(this.air, 0, this.leap < AIR.end ? 9 * this.moving : 16, dt);
      this.behind = 0;
      this.push = -1;
      return 0;
    }
    const way = (JUMP - player.velocity.y) / (2 * JUMP);
    if (this.push < 0) this.push = way < 0.3 ? 0 : Infinity;
    this.push += dt;
    const pushed = clamp(this.push / PUSH.time, 0, 1);
    this.air = damp(this.air, 1, pushed < 1 ? 30 : 22, dt);
    this.leap = THREE.MathUtils.lerp(THREE.MathUtils.lerp(PUSH.from, AIR.off, pushed), AIR.on, clamp(way, 0, 1));
    this.behind = pushed < 1 ? JUMP * this.push * (1 - way) * (1 - pushed * pushed) : 0;
    return smoothstep(way, 1, 1.4);
  }

  /** The clips know where a thing usually lies; the arm does the rest of the way. */
  private stretch(): void {
    const { gestures, bones, ordeals, bandage, blows, weapon, drill } = this;
    const holds = weapon && blows.thing ? smoothstep(blows.drawn, 0, 0.7) : 0;
    if (this.danceNow && !gestures.lead && !holds && !drill.aim) {
      applyDance(bones, this.groove ?? this.lastGroove, this.danceTime, this.danceWeight);
    }
    this.fist("mango_r", holds);
    this.fist("puno_r", Math.max(gestures.fist, ordeals.fist) * (1 - holds));
    if (drill.aim) this.level(drill.aim, smoothstep(drill.aimed, 0, 1) * (1 - ordeals.whole));
    if (weapon) {
      weapon.pose(drill, holds, drill.gun?.droops);
      weapon.group.updateMatrixWorld(true);
    }
    this.fingers?.show(drill.fingers);
    this.fist("puno_l", drill.gun ? holds * (drill.gun.both ? 0.5 : 0.35) : 0);
    if (bandage) {
      bandage.geometry = this.rolls[ordeals.stuff] ?? bandage.geometry;
      bandage.visible = ordeals.roll > 0.3;
      bandage.scale.setScalar(smoothstep(ordeals.roll, 0.3, 0.9) || 0.01);
    }
    const { lead, dip, aim } = gestures;
    if (!lead) return;
    const { target, shoulder } = JOINTS;
    const upper = bones.upper_armr!, spine = bones.spine!, chest = bones.chest!;
    // With the backpack before him no clip bends him down to what lies low.
    const low = clamp((this.group.position.y + 1.1 - aim.y) / 1.1, 0, 1) * dip;
    if (low) {
      spine.rotateX(0.5 * low);
      chest.rotateX(0.3 * low);
      spine.updateWorldMatrix(false, true);
    }
    // It is the palm that has to get there, not the wrist.
    shoulder.setFromMatrixPosition(upper.matrixWorld);
    target.copy(shoulder).sub(aim).setLength(PALM).add(aim);
    this.arm("r", target, lead);
  }

  /** Bends his back up or down, until a gun points where he aims. */
  private level(aim: THREE.Vector3, share: number): void {
    const { bones, heading } = this, { target, way, goal } = JOINTS;
    target.setFromMatrixPosition(bones.neck!.matrixWorld);
    const rise = clamp(Math.atan2(aim.y - target.y, Math.hypot(aim.x - target.x, aim.z - target.z)), -1, 1) * share;
    for (const name of ["spine", "chest"] as const) {
      way.set(-Math.sin(heading), 0, -Math.cos(heading));
      goal.copy(way).multiplyScalar(Math.cos(rise / 2)).setY(Math.sin(rise / 2));
      point(bones[name]!, way, goal, 1);
      bones[name]!.updateWorldMatrix(false, true);
    }
  }

  /** The left arm with the flashlight, before him and towards where he looks. */
  private shineOn(dt: number, camera: THREE.Camera, raised: number): void {
    const { lamp, lens, bones, group } = this;
    if (!lamp) return;
    lamp.visible = raised > 0.25;
    const strength = smoothstep(raised, 0, 1);
    if (!strength) return;
    this.fist("puno_l", Math.max(this.body.morphTargetInfluences![this.fists.puno_l!] ?? 0, smoothstep(raised, 0, 0.6)));
    const { target, aim, inverse } = HOLD;
    // Never behind his back: then it lights the way he goes.
    camera.getWorldDirection(aim).multiplyScalar(AIM.third).add(camera.position).sub(target.setFromMatrixPosition(bones.chest!.matrixWorld));
    const aside = wrap(Math.atan2(-aim.x, -aim.z) - this.heading);
    this.swing = damp(this.swing, Math.abs(aside) > 2.2 ? 0 : clamp(aside, -1.1, 0.9), 14, dt);
    const yaw = this.heading + this.swing;
    const rise = Math.abs(aside) > 2.2 ? -0.12 : clamp(Math.asin(aim.y / aim.length()), -1, 0.9);
    lens.way.set(-Math.sin(yaw) * Math.cos(rise), Math.sin(rise), -Math.cos(yaw) * Math.cos(rise));

    // Beside his shoulder and not before his chest, or his back would hide it.
    target.setFromMatrixPosition(bones.upper_arml!.matrixWorld).addScaledVector(lens.way, 0.27);
    target.x -= Math.cos(this.heading) * 0.27;
    target.z += Math.sin(this.heading) * 0.27;
    target.y -= 0.01 - 0.012 * Math.sin(this.phase * Math.PI * 4) * this.moving;
    this.arm("l", target, strength);

    // The wrist turns until the flashlight, across his fingers, points that way.
    const wrist = bones.handl!;
    point(wrist, aim.copy(HELD.way).transformDirection(wrist.matrixWorld), target.copy(lens.way), strength);
    wrist.updateWorldMatrix(false, true);
    lamp.matrix.multiplyMatrices(inverse.copy(group.matrixWorld).invert(), wrist.matrixWorld).multiply(HELD.lamp).scale(target.setScalar(Math.max(0.01, smoothstep(raised, 0.25, 0.5))));
    lamp.updateMatrixWorld(true);
    lens.position.setFromMatrixPosition(lamp.matrixWorld).addScaledVector(lens.way, LENS);
    this.glass?.material.color.copy(GLASS.off).lerp(GLASS.on, this.glowing);
    this.beam.uniforms.power!.value = this.haze;
  }

  /** Closes the fingers of a hand, if the model can. */
  fist(name: string, share: number): void {
    const at = this.fists[name];
    if (at !== undefined) this.body.morphTargetInfluences![at] = share;
  }

  /** Bends an arm so that its hand is at a spot, or as near as it gets. */
  arm(side: "l" | "r", target: THREE.Vector3, strength: number): void {
    if (!strength) return;
    const { bones, group } = this;
    const { shoulder, elbow, hand, way, bend } = JOINTS;
    const upper = bones[`upper_arm${side}`]!, fore = bones[`forearm${side}`]!, wrist = bones[`hand${side}`]!;
    shoulder.setFromMatrixPosition(upper.matrixWorld);
    elbow.setFromMatrixPosition(fore.matrixWorld);
    hand.setFromMatrixPosition(wrist.matrixWorld);
    const a = shoulder.distanceTo(elbow), b = elbow.distanceTo(hand);
    way.subVectors(target, shoulder);
    const length = clamp(way.length(), 0.18, (a + b) * 0.97);
    way.normalize();
    // The elbow points down and outwards, square to the way.
    bend.set(side === "r" ? -0.6 : 0.45, -1, -0.3).applyQuaternion(group.quaternion);
    bend.addScaledVector(way, -bend.dot(way)).normalize();
    const along = (a * a - b * b + length * length) / (2 * length);
    const goal = JOINTS.goal.copy(shoulder).addScaledVector(way, along).addScaledVector(bend, Math.sqrt(Math.max(0, a * a - along * along)));
    point(upper, elbow.sub(shoulder), goal.sub(shoulder), strength);
    fore.updateWorldMatrix(true, true);

    elbow.setFromMatrixPosition(fore.matrixWorld);
    hand.setFromMatrixPosition(wrist.matrixWorld);
    goal.copy(shoulder).addScaledVector(way, length);
    point(fore, hand.sub(elbow), goal.sub(elbow), strength);
    fore.updateWorldMatrix(false, true);
  }
}

/** The dust that the light shows on its way: brighter near the lens and in the
 *  middle, and nothing where it ends. */
function beamMaterial(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    uniforms: { power: { value: 0 } },
    vertexShader: `varying float along; varying vec3 side; varying vec3 eye; varying vec3 axis;
      void main() { along = uv.y; axis = normalize(normalMatrix * vec3(0.0, 0.0, 1.0)); vec4 seen = modelViewMatrix * vec4(position, 1.0); side = normalMatrix * normal; eye = -seen.xyz; gl_Position = projectionMatrix * seen; }`,
    fragmentShader: `uniform float power; varying float along; varying vec3 side; varying vec3 eye; varying vec3 axis;
      void main() {
        // From the side its middle is the brightest; along it, from behind him, all of it is.
        float facing = abs(dot(normalize(side), normalize(eye))), behind = abs(dot(axis, normalize(eye)));
        facing = mix(facing * facing, 1.5, behind * behind);
        gl_FragColor = vec4(vec3(1.0, 0.93, 0.78) * power * 0.24 * along * along * facing, 1.0); }`,
    transparent: true,
    depthWrite: false,
    side: THREE.DoubleSide,
    blending: THREE.AdditiveBlending,
  });
}

const HOLD = { target: new THREE.Vector3(), aim: new THREE.Vector3(), inverse: new THREE.Matrix4() };
const JOINTS = { shoulder: new THREE.Vector3(), elbow: new THREE.Vector3(), hand: new THREE.Vector3(), target: new THREE.Vector3(), way: new THREE.Vector3(), bend: new THREE.Vector3(), goal: new THREE.Vector3() };
const TURNS = { full: new THREE.Quaternion(), parent: new THREE.Quaternion() };

/** Turns a bone so that what pointed along `from` points along `to`, in the world. */
function point(bone: THREE.Bone, from: THREE.Vector3, to: THREE.Vector3, share: number): void {
  const { full, parent } = TURNS;
  bone.parent!.getWorldQuaternion(parent);
  full.setFromUnitVectors(from.normalize(), to.normalize());
  // The same turn, seen from the bone's parent.
  full.premultiply(INVERSE.copy(parent).invert()).multiply(parent);
  bone.quaternion.slerp(NEXT.copy(full).multiply(bone.quaternion), share);
}

const INVERSE = new THREE.Quaternion(), NEXT = new THREE.Quaternion();
