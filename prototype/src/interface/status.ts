import type { Fight } from "../fight";
import type { Game } from "../game";
import { gunOf } from "../guns";
import type { Horde } from "../horde";
import { iconAt } from "../icons";
import { kind } from "../items";
import type { Player } from "../player";
import { overhear } from "../senses";
import type { Stage } from "../stage";
import type { Story } from "../story/story";
import type { Task } from "../story/task";
import type { Torch } from "../torch";
import type { Views } from "../cameras";
import { STATES, weaponOf } from "../weapons";
import { bearing, Compass, heading } from "./compass";
import { type Goal, goalOf } from "./goals";
import { Wave } from "./wave";
import "./status.css";

/** Frames between two looks at what seldom changes. */
const GLANCE = 12;
/** Scratches that kill. */
const FATAL = 3;
/** Metres around him in which a noise is his. */
const HIS = 3;
/** Seconds that things stay in sight: at the start, after a change, and what a noise has. */
const GREETS = 7, STAYS = 4, RINGS = 1.6;
/** Seconds that he has to read what comes next, and how it is done. */
const READS = 11;
/** Metres at which a noise is worth showing: farther than a step at a walk. */
const LOUD = 5;
/** Metres from home at which nobody has to be led there. */
const THERE = 6;

const icon = (path: string) => `<svg viewBox="0 0 24 24" aria-hidden="true">${path}</svg>`;
const HEALTH = icon(`<path fill="currentColor" fill-rule="evenodd" d="M8 6V4.5A2.5 2.5 0 0 1 10.5 2h3A2.5 2.5 0 0 1 16 4.5V6h3.5A2.5 2.5 0 0 1 22 8.5v10a2.5 2.5 0 0 1-2.5 2.5h-15A2.5 2.5 0 0 1 2 18.5v-10A2.5 2.5 0 0 1 4.5 6zm2 0h4V4.5a.5.5 0 0 0-.5-.5h-3a.5.5 0 0 0-.5.5zm.7 3.5v2.7H8v2.6h2.7v2.7h2.6v-2.7H16v-2.6h-2.7V9.5z"/>`);
const BREATH = icon(`<path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M2 9h12.5a3 3 0 1 0-2.9-3.8M2 13h17a2.8 2.8 0 1 1-2.7 3.6M2 17h8.5a2.3 2.3 0 1 1-2.2 3"/>`);
const NOISE = icon(`<path fill="currentColor" d="M2 9v6h4l6 5V4L6 9z"/><path fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" d="M15.5 9a4.3 4.3 0 0 1 0 6M18.5 6a8.5 8.5 0 0 1 0 12"/>`);

interface Parts {
  player: Player;
  game: Game;
  horde: Horde;
  fight: Fight;
  story: Story;
  stage: Stage;
  views: Views;
  torch: Torch;
}

/** What he is told while he plays: where to go, how he is, and what he has in his
 *  hand. Hunger has no bar: it is only felt. */
export class Status {
  private readonly root = document.createElement("div");
  private readonly compass: Compass;
  private readonly wave: Wave;
  private readonly find = (selector: string) => this.root.querySelector<HTMLElement>(selector)!;
  /** What every element says or shows already. */
  private readonly kept = new Map<string, string | number | boolean>();
  private goal: (Goal & { x: number; y: number; z: number }) | null = null;
  private playing = false;
  private frame = 0;
  /** Seconds that each thing stays in sight yet. */
  private readonly awake = new Map<string, number>();
  private met = "";

  constructor(private readonly parts: Parts) {
    const { root, parts: { player, horde, game } } = this;
    root.id = "status";
    root.innerHTML = `
      <div class="task" hidden><h2></h2><p></p></div>
      <div class="compass"><p class="goal" hidden><i></i><span> <em></em></span></p><div class="strip"><i></i></div><p class="day"></p></div>
      <div class="body">
        <p class="health" role="img">${HEALTH}<span><i></i><i></i><i></i></span></p>
        <p class="breath" aria-hidden="true">${BREATH}<span><i></i></span></p>
        <p class="noise" aria-hidden="true">${NOISE}<canvas></canvas></p>
      </div>
      <div class="hand">
        <div class="weapon" hidden><i class="shape"></i><div><strong></strong><span class="wear"><i></i></span></div></div>
        <p class="heal" hidden><kbd>H</kbd> Vendarte</p>
        <p class="torch" hidden><kbd>F</kbd> <span></span></p>
        <p class="view"><kbd>V</kbd> <span></span></p>
      </div>`;
    this.find(".weapon div").prepend(document.getElementById("rounds")!);
    // Behind the cover and everything else.
    document.body.insertBefore(root, document.getElementById("cover"));
    this.compass = new Compass(this.find(".compass"));
    this.wave = new Wave(root.querySelector("canvas")!);
    overhear(player.noises, () => game.belongings.clothes.tread, (reach) => this.heard(reach));
    const { onAlarm } = horde;
    horde.onAlarm = (reach, at) => {
      onAlarm(reach, at);
      if (Math.hypot(at.x - player.position.x, at.z - player.position.z) < HIS) this.heard(reach);
    };
  }

  show(playing: boolean): void {
    if (playing && !this.playing) this.greet();
    this.playing = playing;
    this.frame = 0;
  }

  /** Everything once, so that he knows that it is there. */
  greet(): void {
    for (const name of [".task", ".day", ".health", ".breath", ".noise", ".torch", ".view"]) this.wake(name, GREETS);
  }

  private wake(name: string, seconds: number): void {
    this.awake.set(name, Math.max(seconds, this.awake.get(name) ?? 0));
  }

  private heard(reach: number): void {
    this.wave.hear(reach);
    if (reach > LOUD) this.wake(".noise", RINGS);
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { root, compass, goal, parts: { player, game, story, stage } } = this;
    const shown = this.playing && !story.telling;
    this.once("on", shown, () => root.classList.toggle("on", shown));
    if (!shown) return;
    if (this.frame++ % GLANCE === 0) this.glance();
    const { name } = stage.level, { x, z } = player.position;
    if (name !== this.met) {
      this.met = name;
      this.wake(".day", GREETS);
    }
    this.once("under", game.covered, () => root.classList.toggle("under", game.covered));
    if (game.wounds.count) this.wake(".health", STAYS);
    if (story.breath < 0.985) this.wake(".breath", RINGS);
    for (const [part, left] of this.awake) {
      this.awake.set(part, left - dt);
      this.once(`${part} up`, left > 0, () => this.find(part).classList.toggle("up", left > 0));
    }
    compass.turn(heading(name, player.yaw), goal && bearing(name, goal.x - x, goal.z - z));
    this.wounds(game.wounds.count);
    this.bar("breath", Math.round(story.breath * 100) / 100);
    this.wave.update(dt);
  }

  private glance(): void {
    const { compass, parts: { player: { position }, game, fight, story, stage, views, torch } } = this, { level } = stage;
    const goal = game.still ? null : goalOf(story, level.name, position.y, level.marks);
    const far = goal ? Math.hypot(goal.x - position.x, goal.y - position.y, goal.z - position.z) : 0;
    this.goal = goal?.home && far < THERE ? null : goal;
    compass.call(this.goal && this.goal.name, `${Math.round(far)} m`);
    this.order(story.task);
    this.write(".day", `Día ${stage.sky.weather.name === "dia0" ? 0 : story.date}`);
    if (this.write(".view span", views.name === "third" ? "Tercera persona" : "Primera persona")) this.wake(".view", STAYS);
    // On a vehicle F is for its own lights; once dusk deepens without any light, urge finding a flashlight.
    const hasLight = torch.flame || game.has("linterna") || game.has("velas") || game.has("fosforos");
    const needTorch = !hasLight && stage.sky.weather.darkness >= 0.55 && !story.prologue && game.mount === null;
    this.hide(".torch", (!hasLight && !needTorch) || game.mount !== null);
    this.find(".torch").classList.toggle("urgent", needTorch);
    const light = needTorch ? "Buscar linterna" : torch.flame ? "Apagar" : game.has("linterna") ? "Linterna" : game.has("velas") ? "Vela" : "Fósforo";
    if (this.write(".torch span", light) || needTorch) this.wake(".torch", STAYS);
    this.hide(".heal", !game.wounds.count || !game.has("vendas") || game.mount !== null);
    this.wake(".heal", STAYS);

    const { thing } = fight.blows, weapon = thing && weaponOf(thing), gun = gunOf(thing);
    this.hide(".weapon", !weapon && !gun);
    if (!thing || (!weapon && !gun)) return;
    this.once("thing", thing, () => {
      const shape = this.find(".shape");
      shape.style.setProperty("--at", iconAt(thing));
      shape.dataset.thing = thing;
      shape.classList.toggle("wide", kind(thing).size > 1);
    });
    this.hide(".weapon strong", gun !== null);
    this.write(".weapon strong", kind(thing).name);
    this.hide(".wear", !weapon?.lasts);
    if (weapon?.lasts) this.bar("wear", Math.max(0, 1 - (game.wear.get(thing) ?? 0) / STATES.length));
  }

  /** What to do now stays in the corner; how, only until he has read it. */
  private order(task: Task | null): void {
    this.hide(".task", !task);
    if (!task) return;
    const news = this.write(".task h2", task.title);
    if (this.write(".task p", task.how) || news) this.wake(".task", READS);
  }

  /** One piece of three goes with every wound. */
  private wounds(count: number): void {
    this.once("wounds", count, () => {
      const root = this.find(".health");
      root.querySelectorAll("i").forEach((piece, i) => piece.classList.toggle("lost", i >= FATAL - count));
      root.classList.toggle("last", count === FATAL - 1);
      root.setAttribute("aria-label", `Salud: ${FATAL - count} de ${FATAL}`);
    });
  }

  /** Touches the page only when something is not as it was. */
  private once(key: string, value: string | number | boolean, change: () => void): boolean {
    if (this.kept.get(key) === value) return false;
    this.kept.set(key, value);
    change();
    return true;
  }

  private write(selector: string, words: string): boolean {
    return this.once(selector, words, () => (this.find(selector).textContent = words));
  }

  private hide(selector: string, hidden: boolean): void {
    this.once(`${selector} hidden`, hidden, () => (this.find(selector).hidden = hidden));
  }

  private bar(name: "breath" | "wear", share: number): void {
    this.once(name, share, () => (this.find(`.${name} i`).style.transform = `scaleX(${share})`));
  }
}
