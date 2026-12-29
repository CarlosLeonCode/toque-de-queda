import * as THREE from "three";
import { type Armory, spark } from "./armory";
import { BLOW, type Blow, Blows } from "./blows";
import type { Controls } from "./controls";
import type { Views } from "./cameras";
import type { Father } from "./father";
import type { Game } from "./game";
import { Gunplay } from "./gunplay";
import { gunOf } from "./guns";
import type { Hands } from "./hands";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import type { Infected } from "./infected";
import { ITEM_IDS, type ItemId, kind, within } from "./items";
import { airMaterial, type Materials } from "./materials";
import type { Plight } from "./plight";
import type { Player } from "./player";
import type { Clash } from "./sound";
import type { Stage } from "./stage";
import type { Torch } from "./torch";
import { buttOf, FINISH, needed, STATES, type Weapon, weaponOf, WORST } from "./weapons";

/** Seconds before a blow lands at which it cuts the air. */
const WHOOSH = 0.12;
/** Breath that comes back per second, once he has not hit for a moment. */
const BREATH = { back: 0.17, after: 0.7 };
/** Without breath a blow is slower, and worth only half. */
const SPENT = { quick: 0.62, worth: 0.5, very: 1.4 };
/** Seconds that the picture nearly stops when a blow lands. */
const STOP = { hit: 0.06, down: 0.085, share: 0.05 };
/** Radians to each side of where he strikes, and how much farther he turns to
 *  somebody by himself, in metres and radians. */
const ARC = 0.8, HELP = { reach: 0.9, aside: 0.9 };
/** Radians from where somebody faces, past which one is behind them. */
const BEHIND = 1.9;
/** Seconds that E is held before he strikes at somebody on the floor, how near
 *  to the blow the arms are by then, and how far from there he stands. */
const MERCY = { hold: 0.8, ready: 0.07, apart: 0.62 };
/** The flip-flop: metres per second, its fall, and how near it has to pass. */
const THROW = { speed: 10.5, falls: 4.5, near: 0.42, most: 1.6 };
/** Share of his pace that is left while he strikes. */
const SLOW = 0.5;

/** From where the camera behind him sees whom he finishes. */
const SEEN = { angle: 0.9, close: 0.85 };

const vary = () => 0.95 + Math.random() * 0.1;
const wrap = (angle: number) => Math.atan2(Math.sin(angle), Math.cos(angle));
const { damp, smoothstep } = THREE.MathUtils;

/** What the hits on the floor look like to the game. */
interface Chance {
  x: number;
  y: number;
  z: number;
  radius: number;
  words: string;
  act(): void;
}

interface Parts {
  player: Player;
  game: Game;
  horde: Horde;
  plight: Plight;
  hud: Hud;
  controls: Controls;
  torch: Torch;
  stage: Stage;
  materials: Materials;
  camera: THREE.PerspectiveCamera;
  views: Views;
}

/** The weapon in his hand and what he does with it. */
export class Fight {
  readonly blows = new Blows();
  readonly guns: Gunplay;
  /** Without a place it sounds in his own hands. */
  onBreak: (at: THREE.Vector3) => void = () => {};
  onClash: (clash: Clash, at: THREE.Vector3 | undefined, pitch: number) => void = () => {};
  onEmpty: () => void = () => {};
  onTape: () => void = () => {};
  private armory: Armory | null = null;
  private father: Father | null = null;
  private hands: Hands | null = null;
  /** What he took last, also while it is put away. */
  private chosen: ItemId | null = null;
  private breath = 1;
  /** With hunger it comes back slower, and he pants from running as well. */
  recovery = 1;
  pant = 0;
  private rest = 0;
  private stop = 0;
  private strike: { id: ItemId; weapon: Weapon; spent: boolean; landed: boolean } | null = null;
  private finishing: { who: Infected; weapon: Weapon; id: ItemId; held: number; struck: boolean; done: boolean; aim: THREE.Vector3 } | null = null;
  private readonly chances = new Map<Infected, Chance>();
  private flying: { id: ItemId; way: THREE.Vector3; time: number } | null = null;
  /** What flies, for the scene. */
  readonly missile: THREE.Mesh;
  private readonly light = { value: new THREE.Color() };
  /** The flashlight was on before he needed both hands. */
  private lamp = false;
  private told = false;
  private taught = false;
  /** He took the gun out to load it. */
  private reload = false;

  constructor(private readonly parts: Parts) {
    const { game, plight, materials } = parts;
    const material = airMaterial(materials.air, { value: 0 }, { body: this.light, inside: { value: 0 } });
    material.side = THREE.DoubleSide;
    this.missile = new THREE.Mesh(new THREE.BufferGeometry(), material);
    this.missile.visible = false;
    this.missile.frustumCulled = false;
    // So that its shader is there before the first shot.
    this.missile.add(spark());
    this.guns = new Gunplay(parts);
    this.guns.onClash = (clash, at, pitch) => this.onClash(clash, at, pitch);
    this.guns.onEmpty = () => this.onEmpty();
    this.guns.onFinish = (who) => this.bury(who);
    game.onUse = (id) => (id === "vendas" ? plight.bandage() : id === "cinta" ? this.repair() : this.wield(id));
    game.offers = (id) => this.offers(id);
    this.blows.onThing = (thing) => this.show(thing);
  }

  /** Whether both of his hands are busy with it. */
  get both(): boolean {
    const { wanted } = this.blows;
    return this.parts.player.laden || wanted !== null && (weaponOf(wanted) ?? gunOf(wanted))?.both === true;
  }

  equip(armory: Armory): void {
    this.armory = armory;
    this.show(this.blows.thing);
  }

  embody(body: Father | Hands): void {
    body.blows = this.blows;
    body.drill = this.guns.drill;
    if ("facing" in body) this.father = body;
    else this.hands = body;
    this.show(this.blows.thing);
  }

  /** Whether a key was for this. */
  press(code: string): boolean {
    // His hand cannot take things while it strikes.
    if (code === "KeyE" && this.busy) return true;
    if (code === "Digit1") this.toggle();
    else if (code === "Strike" || code === "KeyX") this.hit();
    else if (code === "KeyR" && gunOf(this.blows.thing)) this.guns.load();
    else return false;
    return true;
  }

  /** The seconds of this frame, hardly any while a blow is felt. */
  pace(real: number): number {
    if (this.stop <= 0) return real;
    this.stop -= real;
    return real * STOP.share;
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { blows, parts } = this, { player, game, plight, torch } = parts;
    if (blows.wanted && !game.has(blows.wanted)) blows.wanted = null;
    if (!plight.free) this.give();
    this.rest -= dt;
    if (this.rest <= 0) this.breath = Math.min(1, this.breath + BREATH.back * this.recovery * dt);
    player.tired = blows.tired = damp(blows.tired, smoothstep(Math.max(1 - this.breath, this.pant), 0.3, 0.95), 4, dt);
    player.beat = blows.beat;
    if (this.finishing) this.finish(dt);
    blows.away = !plight.free || game.mount !== null || player.laden || (this.father?.group.visible ? this.father : this.hands)?.taking === true;
    const { strike } = this, cuts = strike ? BLOW[strike.weapon.swing].contact - WHOOSH : 0;
    const before = strike ? blows.time[strike.weapon.swing] : 0;
    blows.update(dt);
    if (strike && before < cuts && blows.time[strike.weapon.swing] >= cuts) this.onClash("aire", undefined, strike.weapon.pitch * vary());
    this.land();
    const able = plight.free && blows.thing === blows.wanted && !blows.away && blows.drawn > 0.9;
    this.guns.update(dt, blows.thing, able && !this.finishing);
    if (this.reload && able) {
      this.reload = false;
      this.guns.load();
    }
    player.drag = this.strike ? SLOW : this.guns.drag;
    if (this.flying) this.fly(dt);
    this.look();
    // With a hand on each side of a stick there is none left for the light.
    if (this.both && torch.on) [torch.on, this.lamp] = [false, true];
    else if (!this.both && this.lamp) [torch.on, this.lamp] = [game.has("linterna"), false];
  }

  /** What E or the panel can do with something, and how it is. */
  private offers(id: ItemId): { verb: string; state: string } | null {
    if (id === "vendas") return { verb: "Usar", state: "" };
    if (id === "cinta") return { verb: "Reparar", state: "sube un estado a un arma" };
    if (gunFor(id)) return { verb: "Cargar", state: this.guns.state(id) };
    if (gunOf(id)) return { verb: this.blows.wanted === id ? "Guardar" : "Empuñar", state: this.guns.state(id) };
    if (!weaponOf(id)) return null;
    if (weaponOf(id)!.swing === "lanza") return { verb: this.blows.wanted === id ? "Guardar" : "Lanzar", state: "" };
    return { verb: this.blows.wanted === id ? "Guardar" : "Empuñar", state: weaponOf(id)!.lasts ? STATES[this.state(id)]! : "" };
  }

  private state(id: ItemId): number {
    return Math.min(WORST, Math.floor(this.parts.game.wear.get(id) ?? 0));
  }

  private wield(id: ItemId): string | null {
    const { game, plight } = this.parts, load = gunFor(id);
    if (load && !load.some((gun) => game.has(gun))) return "No llevas un arma para esto";
    if (!load && !weaponOf(id) && !gunOf(id)) return "Esto no se usa";
    if (!plight.free || this.busy) return "Ahora no";
    game.leave();
    if (load) {
      const gun = load.find((one) => one === this.blows.wanted) ?? load.find((one) => game.has(one))!;
      if (gun !== this.blows.wanted) this.take(gun);
      this.reload = true;
      return null;
    }
    this.take(this.blows.wanted === id ? null : id);
    return null;
  }

  private toggle(): void {
    const { game, plight } = this.parts;
    if (!plight.free || this.busy) return;
    if (this.blows.wanted) return this.take(null);
    // What is thrown comes last: he does not want to lose it by mistake.
    const { piles } = game.belongings.pack, any = (piles.find(({ id }) => gunOf(id) ?? (weaponOf(id) && weaponOf(id)!.swing !== "lanza")) ?? piles.find(({ id }) => weaponOf(id) && id !== this.flying?.id))?.id ?? null;
    const id = this.chosen && game.has(this.chosen) && this.chosen !== this.flying?.id ? this.chosen : any;
    if (id) this.take(id);
    else this.parts.hud.say("No llevas ningún arma");
  }

  private take(id: ItemId | null): void {
    this.blows.wanted = id;
    this.reload = false;
    if (!id) return;
    // 1 brings back a weapon, never something that he throws away.
    if (weaponOf(id)?.swing !== "lanza") this.chosen = id;
    const { locked } = this.parts.controls;
    if (gunOf(id)) {
      if (!this.taught) this.parts.hud.say(`${locked ? "Clic derecho" : "Q"} para apuntar · ${locked ? "clic izquierdo" : "X"} para disparar · R para recargar`, 5200);
      this.taught = true;
      return;
    }
    if (weaponOf(id)?.swing === "lanza") return this.parts.hud.say(`${locked ? "Clic izquierdo o X" : "X"} para lanzarla a donde miras`, 3200);
    if (this.told) return;
    this.told = true;
    this.parts.hud.say(`${locked ? "Clic izquierdo o X" : "X"} para golpear · 1 para guardar el arma`, 4200);
  }

  /** Whether he has his breath, and what gives it back at once. */
  get fresh(): boolean {
    return this.breath > 0.9;
  }

  refresh(): void {
    this.breath = 1;
  }

  private get busy(): boolean {
    return this.strike !== null || this.finishing !== null;
  }

  private get head(): THREE.Vector3 {
    const { position, eye } = this.parts.player;
    return HEAD.copy(position).setY(position.y + eye);
  }

  private show(thing: ItemId | null): void {
    const { armory } = this;
    if (armory) for (const body of [this.father, this.hands]) body?.wield(armory, thing);
  }

  /** He is needed elsewhere: somebody has him, or he bandages himself. */
  private give(): void {
    if (this.busy) this.blows.end();
    this.strike = this.finishing = null;
  }

  // Hitting.

  private hit(): void {
    const { blows, parts } = this, { player, plight, game } = parts;
    const id = blows.thing, weapon = id && weaponOf(id);
    if (gunOf(id) && id === blows.wanted) return this.guns.trigger();
    if (!plight.free || this.busy || game.reading || !player.grounded || player.held) return;
    if (!blows.wanted && game.belongings.pack.piles.some((pile) => weaponOf(pile.id) ?? gunOf(pile.id))) return this.toggle();
    if (!id || !weapon || id !== blows.wanted || blows.drawn < 0.9) return;
    const spent = this.breath < weapon.breath;
    this.strike = { id, weapon, spent, landed: false };
    this.tire(weapon.breath * (weapon.lasts && this.state(id) === WORST ? SPENT.very : 1));
    blows.begin(weapon.swing, weapon.quick * (spent ? SPENT.quick : 1), this.aim(weapon));
  }

  private tire(share: number): void {
    this.breath = Math.max(0, this.breath - share);
    this.rest = BREATH.after;
  }

  /** At whoever is nearly before him, or straight on. */
  private aim({ reach, swing }: Weapon): THREE.Vector3 {
    const { player } = this.parts, thrown = swing === "lanza";
    const who = this.before(player.yaw, reach + (thrown ? 0 : HELP.reach), thrown ? 0.28 : HELP.aside);
    if (who) return who.position;
    const { x, y, z } = player.position;
    return new THREE.Vector3(x - Math.sin(player.yaw) * 6, y, z - Math.cos(player.yaw) * 6);
  }

  /** The nearest one that stands before him with nothing in between. */
  private before(way: number, reach: number, arc: number): Infected | null {
    const { player, horde, stage } = this.parts, { position } = player;
    let best: Infected | null = null, least = Infinity;
    for (const who of horde.present) {
      if (who.lying) continue;
      const dx = who.position.x - position.x, dz = who.position.z - position.z, away = Math.hypot(dx, dz);
      const aside = Math.abs(wrap(Math.atan2(-dx, -dz) - way));
      if (away > reach || Math.abs(who.position.y - position.y) > 1 || aside > (away < 0.8 ? Math.max(arc, 1.3) : arc)) continue;
      if (away + aside >= least || !stage.obstacles.sees(this.head, who.position.x, who.position.y + 1.25, who.position.z)) continue;
      best = who;
      least = away + aside;
    }
    return best;
  }

  /** What becomes of a blow once its moment has come. */
  private land(): void {
    const { strike, blows, parts } = this, { horde, player } = parts;
    if (!strike) return;
    const { weapon, id, spent } = strike, { swing } = weapon;
    if (!strike.landed && blows.time[swing] >= BLOW[swing].contact) {
      strike.landed = true;
      if (swing === "lanza") return this.launch(id);
      // With the camera behind him it is his body that strikes, not the camera.
      const who = this.before(this.father?.group.visible ? this.father.facing : player.yaw, weapon.reach, ARC);
      if (!who) return;
      const { x, z } = player.position;
      const behind = who.unaware && Math.abs(wrap(Math.atan2(who.position.x - x, who.position.z - z) - who.heading)) > BEHIND;
      const down = horde.strike(who, behind ? 1 : (spent ? SPENT.worth : 1) / needed(weapon, this.state(id)), player.position);
      this.stop = down ? STOP.down : STOP.hit;
      this.sounds(weapon, who.mouth);
      if (!(behind && weapon.quiet)) horde.alarm(weapon.loud, who.position);
      this.wear(id, weapon, 1);
    }
    if (blows.act !== swing) this.strike = null;
  }

  private sounds({ pitch, rings }: Weapon, at: THREE.Vector3): void {
    this.onClash("golpe", at, pitch * vary());
    if (rings) this.onClash("sarten", at, pitch * vary());
  }

  private wear(id: ItemId, { lasts }: Weapon, blows: number): void {
    if (!lasts) return;
    const { wear } = this.parts.game, before = this.state(id);
    wear.set(id, Math.min(WORST + 0.999, (wear.get(id) ?? 0) + blows / lasts));
    if (this.state(id) > before) this.parts.hud.say(`${kind(id).name}: ${STATES[this.state(id)]}. Se repara con cinta`, 3200);
  }

  // Finishing.

  /** E means them only while there is something in his hand to do it with. */
  private look(): void {
    const { chances, blows, parts } = this, { game, horde } = parts;
    const weapon = blows.thing === blows.wanted ? this.blunt(blows.thing) : null, { drill } = this.guns;
    const able = weapon !== null && weapon.swing !== "lanza" && !this.busy && blows.drawn > 0.9 && !drill.busy && !drill.aiming;
    for (const [who, chance] of chances) {
      if (horde.all.includes(who)) continue; // left behind in another part of the city
      game.part([chance]);
      chances.delete(who);
    }
    for (const who of horde.all) {
      const chance = chances.get(who), offered = able && who.down && horde.present.includes(who);
      if (offered === (chance !== undefined)) continue;
      if (chance) {
        game.part([chance]);
        chances.delete(who);
        continue;
      }
      const { x, y, z } = who.chest;
      const fresh = { x, y: y + 0.2, z, radius: 0.4, words: "Mantén para rematar", act: () => this.begin(who) };
      chances.set(who, fresh);
      game.meet([fresh]);
    }
  }

  /** What finishes somebody: a gun does it with its butt. */
  private blunt(id: ItemId | null): Weapon | null {
    const gun = gunOf(id);
    return gun ? buttOf(gun) : id && weaponOf(id);
  }

  private begin(who: Infected): void {
    const { blows, parts } = this, id = blows.thing, weapon = this.blunt(id);
    if (!id || !weapon || this.busy || !parts.plight.free || !parts.player.grounded) return;
    parts.player.rise();
    parts.player.held = true;
    this.finishing = { who, weapon, id, held: 0, struck: false, done: false, aim: who.chest.clone() };
    blows.begin(weapon.both ? "remata_dos" : "remata", 0, this.finishing.aim);
    parts.views.focus = { at: this.finishing.aim, ...SEEN };
  }

  /** The arms come up while E is held. Whoever lets go in time has done nothing. */
  private finish(dt: number): void {
    const { blows, parts } = this, { player, controls, horde, views } = parts;
    const state = this.finishing!, { who, aim, weapon, id } = state;
    const act: Blow = weapon.both ? "remata_dos" : "remata", { contact } = BLOW[act];
    const dx = aim.x - player.position.x, dz = aim.z - player.position.z, away = Math.hypot(dx, dz) || 1;
    const step = THREE.MathUtils.clamp(away - MERCY.apart, -1.2 * dt, 1.2 * dt);
    if (!state.done) player.push((dx / away) * step, (dz / away) * step);
    // The camera behind him goes round him instead, or it would end over his head.
    if (!views.outside) player.watch(LOW.copy(aim).setY(aim.y + 0.25), 1 - Math.exp(-dt * 6));
    if (!state.struck) {
      if (!controls.held("KeyE") || !who.down) {
        blows.end();
        return this.over();
      }
      state.held += dt;
      blows.time[act] = Math.min(1, state.held / MERCY.hold) * (contact - MERCY.ready);
      if (state.held < MERCY.hold) return;
      state.struck = true;
      blows.release();
      this.onClash("aire", undefined, weapon.pitch * vary());
      this.tire(FINISH.breath);
    }
    if (!state.done && blows.time[act] >= contact) {
      state.done = true;
      this.stop = STOP.down;
      horde.alarm(FINISH.loud, who.position);
      this.sounds(weapon, aim);
      this.wear(id, weapon, FINISH.wear);
      this.bury(who);
    }
    if (blows.act !== act) this.over();
  }

  private bury(who: Infected): void {
    const { game, horde } = this.parts;
    horde.bury(who);
    game.save();
  }

  private over(): void {
    const { player, views } = this.parts;
    this.finishing = views.focus = null;
    player.held = false;
  }

  // Repairing.

  private repair(): string | null {
    const { game, plight } = this.parts;
    const worn = game.belongings.pack.piles.map(({ id }) => id).filter((id) => weaponOf(id) && this.state(id) > 0);
    const id = this.blows.wanted && worn.includes(this.blows.wanted) ? this.blows.wanted : worn.sort((a, b) => this.state(b) - this.state(a))[0];
    if (!id) return "Nada de lo que llevas necesita cinta";
    const name = within(kind(id).name);
    this.onTape();
    return plight.mend({
      stuff: "cinta",
      words: `Estás reparando: ${name}. No te muevas`,
      broken: "No terminaste de repararlo",
      done: () => {
        const state = this.state(id) - 1;
        if (state) game.wear.set(id, state);
        else game.wear.delete(id);
        return `${kind(id).name}: ${STATES[state]}`;
      },
    });
  }

  // Throwing.

  /** It is his until it has come down, so that nothing can lose it on the way. */
  private launch(id: ItemId): void {
    const { missile, parts, blows } = this, { player, camera, stage } = parts;
    const shape = this.armory?.shape(id) ?? null;
    const aimed = blows.aim;
    (this.father?.group.visible ? this.father : this.hands)?.hand(missile.position, missile.quaternion);
    if (!this.father?.group.visible) missile.position.copy(this.head).add(camera.getWorldDirection(LOW).multiplyScalar(0.35));
    const way = new THREE.Vector3();
    const who = parts.horde.present.find(({ position }) => position === aimed);
    if (who) way.copy(who.mouth).setY(who.position.y + 1.45).sub(missile.position);
    else camera.getWorldDirection(way).multiplyScalar(7).add(this.head).sub(missile.position);
    // Up a little, for what it falls on the way.
    const seconds = way.length() / THROW.speed;
    way.divideScalar(seconds).y += (THROW.falls * seconds) / 2;
    if (shape) missile.geometry = shape;
    stage.climate.at(player.position.x, player.position.y, player.position.z, this.light.value);
    missile.visible = shape !== null;
    this.flying = { id, way, time: 0 };
    blows.lose();
  }

  private fly(dt: number): void {
    const { missile, parts } = this, { horde, stage, game, player } = parts, flying = this.flying!;
    const { way } = flying, far = way.length() * dt, weapon = weaponOf(flying.id)!;
    if (!far) return;
    flying.time += dt;
    const free = stage.obstacles.reach(missile.position, LOW.copy(way).normalize(), far, 0.05);
    missile.position.addScaledVector(LOW, free);
    way.y -= THROW.falls * dt;
    missile.rotateX(dt * 13);
    const { x, y, z } = missile.position;
    const who = horde.present.find(({ position, lying, tall }) => !lying && Math.hypot(position.x - x, position.z - z) < THROW.near && y > position.y && y < position.y + tall + 0.1);
    const floor = stage.ground(x, y, z).floor(x, z);
    if (!who && free > far * 0.98 && y > floor + 0.05 && flying.time < THROW.most) return;
    if (who) {
      horde.daze(who, player.position);
      this.stop = STOP.hit;
      this.sounds(weapon, who.mouth);
    } else if (weapon.rings && !weapon.breaks) this.onClash("sarten", missile.position, weapon.pitch * vary());
    if (weapon.breaks) this.onBreak(missile.position);
    horde.alarm(weapon.loud, missile.position);
    missile.visible = false;
    this.flying = null;
    if (weapon.breaks) {
      game.belongings.pack.remove(flying.id);
      return game.changed();
    }
    // Down before whom it hit, not under their feet.
    game.toss(flying.id, missile.position.addScaledVector(LOW.setY(0).normalize(), who ? -0.55 : -0.1));
  }
}

/** The guns that take a kind of ammunition, or null when it is something else. */
function gunFor(ammo: ItemId): ItemId[] | null {
  const guns = ITEM_IDS.filter((id) => gunOf(id)?.ammo === ammo);
  return guns.length ? guns : null;
}

const HEAD = new THREE.Vector3(), LOW = new THREE.Vector3();
