import { Color, Vector3 } from "three";
import type { Hit } from "../game";
import type { Part } from "../hinge";
import type { Level } from "../level";
import { Glows } from "../life/glows";
import { Film, type Shot, type Triple } from "../story/film";
import { Cable, type Parts } from "./cable";
import { photograph } from "./picture";
import { BOOK, DEAF, FLAG, PRINT, TEXT, THINGS } from "./script";

const LEVEL = "monserrate";
/** Frames between two looks at what is offered. */
const GLANCE = 7;
/** Seconds that a question waits for its answer. */
const SURE = 6;
/** The look at the city: seconds for each light, the lens, and how far beyond the
 *  balustrade and over his eyes the camera is. */
const VIEW = { each: 4.2, lens: 30, ahead: 0.7, over: 0.25 };
/** Each light of the city, whatever its distance: how wide it is for the eye, how much
 *  nearer than its lamp, and how strong. What makes glows weaker far away is undone. */
const LIGHT = { wide: 0.014, nearer: 0.02, power: 1.3, fades: 0.0025, from: 80, color: new Color("#ffc26a") };
/** The bell: seconds that he pulls the rope, from one stroke to the next as in the
 *  recording, how far it swings, how soon it rests, and from how near it is loudest. */
const BELL = { pulls: 9, gap: 1, swing: 0.5, fades: 0.4, near: 26 };
/** Seconds after that until they come, how many, and how far from him. */
const COMES = { in: [2, 16, 32], count: 2, least: 18 };

/** Something that E finds up there; it is only there while there is something to say. */
interface Find {
  hit: Hit;
  when(): string | null;
  offered: boolean;
}

/** The hidden map: what he finds on the hill, and what comes of it in the city. The
 *  story does not know about it, and what is not in the level is not offered. */
export class Peak {
  private level: Level | null = null;
  private cable: Cable | null = null;
  private readonly finds: Find[] = [];
  private coming: { in: number; act: () => void }[] = [];
  private readonly film = new Film();
  /** The lights that he has not looked at yet. */
  private views: (() => void)[] = [];
  private asked = 0;
  /** He has just come, and goes back down the cable before anybody sees it. */
  private due = false;
  private swinging: { part: Part; time: number } | null = null;
  private frame = 0;
  private day: number;

  constructor(private readonly parts: Parts) {
    const { story, horde } = parts;
    this.day = story.state.day;
    story.keepsake = () => (this.has(FLAG.photo) && !this.has(FLAG.given) ? { words: TEXT.photo.give, said: TEXT.photo.given, flag: FLAG.given } : null);
    horde.astray = (level, who) => this.quiet && DEAF[level]?.includes(who) === false;
  }

  private has(flag: string): boolean {
    return this.parts.story.has(flag);
  }

  /** Whether the streets of the centre are empty: until the night after the bell. */
  private get quiet(): boolean {
    return this.has(`${FLAG.bell}_${this.parts.story.state.day}`);
  }

  /** Nothing is heard up there from far away, unless he has called them himself. */
  get silent(): boolean {
    return this.parts.stage.level.name === LEVEL && !this.quiet;
  }

  /** He is in another part of the city. */
  arrive(): void {
    const { player: { position }, stage } = this.parts;
    this.due = stage.at(position.x, position.z) === LEVEL && this.cable?.works === true;
  }

  press(code: string): boolean {
    if (this.cable?.press(code)) return true;
    if (!this.views.length) return false;
    if (["KeyE", "Space", "KeyC", "KeyW", "KeyA", "KeyS", "KeyD"].includes(code)) this.stop();
    return true;
  }

  join(level: Level): void {
    if (level.name !== LEVEL || this.level) return;
    this.level = level;
    const { hud, game, story, riddles: { sheet } } = this.parts, { marks } = level;
    this.cable = new Cable(this.parts, level);

    this.find("use_mirador", 0.5, 1.15, 0.5, () => (TEXT.view.lights.some(([mark]) => marks[mark]) ? TEXT.view.words : null), () => this.look());
    this.shine(level);
    this.find("use_foto", 0.6, 1.2, 0.5, () => (this.has(FLAG.photo) ? null : TEXT.photo.words), () =>
      sheet.open({ title: "", help: PRINT.help, root: photograph() }, () => {
        story.mark(FLAG.photo);
        this.hide("prop_foto");
        hud.say(TEXT.photo.taken, 3600);
      }));
    if (this.has(FLAG.photo)) this.hide("prop_foto");
    this.find("use_campana", 0.5, 1.4, 0.5, () => (this.has(FLAG.bell) ? null : this.asked > 0 ? TEXT.bell.sure : TEXT.bell.words), () => {
      if (this.asked > 0) return this.ring();
      this.asked = SURE;
      hud.say(TEXT.bell.warns, SURE * 1000);
    });
    this.find("use_libro", 0.55, 1, 0.5, () => TEXT.book, () => sheet.read(BOOK));

    if (this.has(FLAG.stocked)) return;
    THINGS.forEach((id, i) => {
      const spot = marks[`spot_${i + 1}`];
      if (spot) game.leaveAt(id, ...spot);
    });
    story.mark(FLAG.stocked);
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { story, horde, stage } = this.parts, { coming } = this;
    if (this.day !== story.state.day) {
      const { day } = this;
      this.day = story.state.day;
      // The night after the bell they are back in their streets.
      if (this.has(`${FLAG.bell}_${day}`)) horde.renew();
    }
    if (!this.level || stage.level.name !== LEVEL) return;
    if (this.due) {
      this.due = false;
      this.cable!.begin();
    }
    for (const one of [...coming]) if ((one.in -= dt) <= 0) (coming.splice(coming.indexOf(one), 1), one.act());
    this.asked = Math.max(0, this.asked - dt);
    // Somebody has got hold of him while he was looking.
    if (this.views.length && this.parts.player.held) this.stop();
    this.swing(dt);
    if (this.frame++ % GLANCE === 0) this.offer();
  }

  private after(seconds: number, act: () => void): void {
    this.coming.push({ in: seconds, act });
  }

  private find(mark: string, ahead: number, up: number, radius: number, when: () => string | null, act: () => void): void {
    const at = this.level!.marks[mark];
    if (!at) return;
    const [x, y, z, yaw] = at;
    this.finds.push({ hit: { x: x - Math.sin(yaw) * ahead, y: y + up, z: z - Math.cos(yaw) * ahead, radius, words: "", act }, when, offered: false });
  }

  private offer(): void {
    const { game } = this.parts;
    for (const find of this.finds) {
      const words = find.when();
      if (words) (find.hit as { words: string }).words = words;
      if (find.offered === (words !== null)) continue;
      find.offered = words !== null;
      if (words) game.meet([find.hit]);
      else game.part([find.hit]);
    }
  }

  private hide(name: string): void {
    const part = this.level!.parts.get(name);
    if (!part) return;
    part.group.visible = part.pane.visible = false;
    this.parts.stage.redraw(LEVEL);
  }

  // The view: from one light to the next, and he can stop whenever he wants.

  /** The mist would swallow the lamps down there, and they are what is left to see. */
  private shine({ marks, solid }: Level): void {
    const from = marks.use_mirador, glows = new Glows(TEXT.view.lights.length);
    if (!from) return;
    TEXT.view.lights.forEach(([mark], i) => {
      const light = marks[mark];
      if (!light) return;
      const eye = new Vector3(from[0], from[1] + 1.6, from[2]), at = new Vector3(light[0], light[1], light[2]).lerp(eye, LIGHT.nearer), far = at.distanceTo(eye);
      glows.place(i, at.x, at.y, at.z, far * LIGHT.wide);
      glows.shine(i, LIGHT.color, LIGHT.power * Math.exp(Math.max(0, far - LIGHT.from) * LIGHT.fades));
    });
    solid.add(glows.points);
  }

  private look(): void {
    const { player, game, views, hud } = this.parts, { x, y, z } = player.position, { marks } = this.level!, [, , , yaw] = marks.use_mirador!;
    const from: Triple = [x - Math.sin(yaw) * VIEW.ahead, y + player.eye + VIEW.over, z - Math.cos(yaw) * VIEW.ahead];
    let last: Triple = [from[0] - Math.sin(yaw) * 100, from[1] - 6, from[2] - Math.cos(yaw) * 100];
    this.views = TEXT.view.lights.flatMap(([mark, words]) => {
      const light = marks[mark];
      if (!light) return [];
      const after: Triple = [light[0], light[1], light[2]], shot: Shot = { from, to: from, look: last, after, fov: VIEW.lens, seconds: 1.6 };
      last = after;
      return [() => (this.film.show(shot), hud.say(words, VIEW.each * 1000 - 300))];
    });
    player.velocity.set(0, 0, 0);
    game.mount = { move: () => {}, words: TEXT.view.stop };
    views.film = this.film.look;
    this.next();
  }

  private next(): void {
    const { views } = this, show = views[0];
    if (!show) return;
    show();
    this.after(VIEW.each, () => {
      if (this.views[0] !== show) return; // he has stopped, and may look again
      if (views.length === 1) return this.stop();
      views.shift();
      this.next();
    });
  }

  private stop(): void {
    const { game, views } = this.parts;
    this.views = [];
    this.film.end();
    game.mount = null;
    views.film = null;
  }

  // The bell: once in the whole game.

  private ring(): void {
    const { story, hud, horde, player, sound } = this.parts, { level } = this, part = level!.parts.get("prop_campana") ?? null;
    const { x, y, z } = part?.pin ?? player.position, at = new Vector3(x, y, z);
    this.asked = 0;
    story.mark(FLAG.bell, `${FLAG.bell}_${story.state.day}`);
    if (part) this.swinging = { part, time: 0 };
    sound.play("campana", 1, at, { reference: BELL.near });
    horde.alarm(Infinity, at);
    const over = BELL.pulls;
    this.after(over, () => hud.say(TEXT.bell.rung, 4200));
    COMES.in.forEach((seconds, i) => this.after(over + seconds, () => {
      const spot = this.unseen();
      if (spot) horde.summon(COMES.count, spot);
      horde.rouse(Infinity, player.position);
      if (!i) hud.say(TEXT.bell.come, 3600);
    }));
  }

  /** The place from which they come up: far from him, and out of his sight. */
  private unseen(): [number, number] | null {
    const { player: { position, eye }, stage: { obstacles } } = this.parts;
    EYES.copy(position).y += eye;
    const all = Object.entries(this.level!.marks).flatMap(([name, [x, y, z]]) => (/^errante_/.test(name) ? [{ x, y, z, far: Math.hypot(x - position.x, z - position.z) }] : []));
    const hidden = all.filter(({ x, y, z, far }) => far > COMES.least && !obstacles.sees(EYES, x, y + 1.2, z, undefined, 0));
    const best = (hidden.length ? hidden : all).sort((a, b) => b.far - a.far)[0];
    return best ? [best.x, best.z] : null;
  }

  private swing(dt: number): void {
    const { swinging } = this;
    if (!swinging || !dt) return;
    swinging.time += dt;
    const { part, time } = swinging, held = Math.min(1, time / BELL.gap), left = Math.max(0, time - BELL.pulls);
    const turn = BELL.swing * held * Math.exp(-left * BELL.fades) * Math.sin((time * Math.PI) / BELL.gap);
    const rests = left * BELL.fades > 5;
    for (const piece of [part.group, part.pane]) {
      piece.rotation.x = rests ? 0 : turn;
      piece.updateMatrixWorld(true);
    }
    if (rests) this.swinging = null;
  }
}

const EYES = new Vector3();
