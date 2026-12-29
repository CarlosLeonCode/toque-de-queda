import * as THREE from "three";
import type { Focus, Views } from "./cameras";
import type { Father } from "./father";
import type { Game } from "./game";
import type { Horde } from "./horde";
import type { Hands } from "./hands";
import type { Hud } from "./hud";
import type { Infected } from "./infected";
import { ORDEAL, Ordeals } from "./ordeals";
import type { Player } from "./player";

/** Seconds from the hands on him until he fights back. */
const TAKEN = 0.167;
/** Seconds after his death: it gets dark, he is where the game was kept, and it
 *  gets light again. */
const DEATH = { dark: 1.15, back: 3.1, light: 3.6 };
/** In his eyes the view goes to whoever has him, in about this many seconds. */
const TURNS = 0.25;
/** Metres from the joint of the head up to the eyes. */
const BROW = 0.13;
/** What the camera behind him does, so that he does not hide what happens. */
const SEEN = { held: { angle: 0.98, close: 0.78 }, mending: { angle: 0.87, close: 0.8 } };
/** Radians that he may turn before he falls, to have room for it. */
const ROUND = [0, 0.6, -0.6, 1.2, -1.2, 1.9, -1.9, 2.6, -2.6, Math.PI];
/** Room that he needs where he comes to lie. */
const LAIN = 0.2;

type State = "well" | "held" | "shoving" | "mending" | "dying";

/** What he does standing still for some seconds, with a roll of something. */
export interface Mending {
  stuff: "vendas" | "cinta";
  words: string;
  /** What is said when he moves too early. */
  broken: string;
  /** It is done, and something of it is used up. Returns what is said. */
  done(): string;
}

/** What befalls him: this is where the infected, the player, his body and what
 *  is on the screen meet. */
export class Plight {
  readonly ordeals = new Ordeals();
  onDeath: () => void = () => {};
  private father: Father | null = null;
  private state: State = "well";
  /** Seconds that it has lasted. */
  private time = 0;
  private fighting = false;
  private mending: Mending | null = null;
  private mended = false;
  private who: Infected | null = null;
  /** Where he falls. */
  private readonly aim = new THREE.Vector3();

  constructor(
    private readonly player: Player,
    private readonly game: Game,
    private readonly horde: Horde,
    private readonly hud: Hud,
    private readonly views: Views,
  ) {
    horde.onSeize = (who) => this.seized(who);
    horde.onShove = () => this.shoves();
    horde.onFree = () => this.freed();
    horde.onCalm = () => this.calmed();
    game.wounds.onChange = (count) => this.show(count);
    this.show(game.wounds.count);
  }

  /** His body has arrived, or the hands that he sees. */
  embody(body: Father | Hands): void {
    body.ordeals = this.ordeals;
    if ("facing" in body) this.father = body;
  }

  /** Whether a key is of no use now, or for getting free. */
  press(code: string): boolean {
    if (this.state === "dying") return code !== "KeyV" && code !== "KeyM";
    if (!this.horde.press(code)) return false;
    if (code === "KeyE" && this.state === "held") {
      this.ordeals.jolt = 1;
      this.hud.pulse();
    }
    return true;
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { ordeals, player, game, horde, views } = this;
    this.time += dt;
    ordeals.effort = horde.effort;
    if (this.state === "held" && this.time < TURNS * 1.3 && !views.outside) {
      const face = this.who!.face;
      face.y += BROW;
      player.watch(face, 1 - Math.exp((-dt * 4) / TURNS));
    }
    if (this.state === "held" && !this.fighting && this.time >= TAKEN) {
      this.fighting = true;
      ordeals.begin("forcejeo", this.who!.position);
    }
    if (this.state === "mending") {
      // Whoever walks off has not lost the roll, only his time.
      if (player.speed > 0.3 || !player.grounded || player.body === "crouch") {
        if (!this.mended) this.hud.say(this.mending!.broken, 1800);
        this.rest();
      } else if (!this.mended && this.time >= ORDEAL.venda.tight) {
        this.mended = true;
        game.belongings.pack.remove(this.mending!.stuff);
        this.hud.say(this.mending!.done(), 2400);
        game.save();
      } else if (this.time >= ORDEAL.venda.seconds) this.rest();
    }
    if (this.state === "dying") this.die(dt);
    ordeals.update(dt);
  }

  private become(state: State): void {
    this.state = state;
    this.time = 0;
  }

  private rest(): void {
    this.become("well");
    this.views.focus = null;
    this.ordeals.end();
  }

  private seized(who: Infected): void {
    this.become("held");
    this.fighting = false;
    this.who = who;
    // Until he fights back he only turns.
    this.ordeals.end();
    this.ordeals.aim = who.position;
    this.views.focus = { at: who.position, ...SEEN.held };
    this.player.held = true;
    this.game.seize("Presiona varias veces");
  }

  private shoves(): void {
    this.become("shoving");
    this.ordeals.begin("empuja", this.who!.position);
    this.game.seize(null);
  }

  private freed(): void {
    const { game, hud } = this;
    this.player.held = false;
    this.rest();
    game.wounds.add();
    if (game.wounds.count < 3) return hud.say(game.has("vendas") ? "Estás herido. Quédate quieto y presiona H para vendarte" : "Estás herido. Busca vendas en botiquines y droguerías", 4600);
    this.become("dying");
    this.fall();
    this.onDeath();
  }

  private calmed(): void {
    this.player.held = false;
    this.game.seize(null);
    this.rest();
  }

  private show(count: number): void {
    this.player.hurt = this.ordeals.wounds = count;
  }

  /** Whether nothing befalls him, so that his hands are his. */
  get free(): boolean {
    return this.state === "well";
  }

  /** Returns why not. */
  bandage(): string | null {
    const { wounds } = this.game;
    if (!wounds.count) return "No tienes heridas";
    return this.mend({
      stuff: "vendas",
      words: "Te estás vendando. No te muevas",
      broken: "No terminaste de vendarte",
      done: () => {
        wounds.heal(1);
        return wounds.count ? "Todavía estás herido" : "Ya estás mejor";
      },
    });
  }

  /** Returns why not. */
  mend(mending: Mending): string | null {
    const { player } = this;
    if (!this.free || !player.grounded || player.held) return "Ahora no";
    player.rise();
    this.game.leave();
    this.become("mending");
    this.mending = mending;
    this.mended = false;
    this.ordeals.stuff = mending.stuff;
    this.ordeals.begin("venda");
    this.views.focus = this.before();
    this.hud.say(mending.words, 2300);
    return null;
  }

  /** What he does with his hands, before him. */
  private before(): Focus {
    const way = this.father?.facing ?? this.player.yaw, { position } = this.player;
    return { at: new THREE.Vector3(position.x - Math.sin(way) * 0.3, position.y, position.z - Math.cos(way) * 0.3), ...SEEN.mending };
  }

  /** He falls to his right, so first he turns to where there is room for it. */
  private fall(): void {
    const { player, ordeals, aim } = this;
    const { x, z } = player.position;
    const facing = this.father?.facing ?? player.yaw;
    const room = (way: number) => Math.min(...[0.35, 0.6, ORDEAL.cae.side].map((off) => player.walk.clearance(x + Math.cos(way) * off, z - Math.sin(way) * off, "crouch")));
    const ways = ROUND.map((turn) => facing + turn);
    const way = ways.find((one) => room(one) > LAIN) ?? ways.reduce((best, one) => (room(one) > room(best) ? one : best));
    ordeals.begin("cae", aim.set(x - Math.sin(way) * 2, player.position.y, z - Math.cos(way) * 2));
    player.held = player.fallen = true;
    this.horde.spare();
  }

  private die(dt: number): void {
    const { time, hud, player, game, horde } = this, before = time - dt;
    const passes = (moment: number) => before < moment && time >= moment;
    if (passes(DEATH.dark)) hud.dark("Moriste");
    if (passes(DEATH.back)) {
      player.fallen = false;
      this.ordeals.end();
      game.back();
      horde.calm();
    }
    if (passes(DEATH.light)) {
      hud.dark(null);
      player.held = false;
      this.become("well");
    }
  }
}
