import * as THREE from "three";
import type { Game } from "./game";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import type { ItemId } from "./items";
import type { Sound, Tune } from "./sound";
import type { Thing } from "./things";

/** What each thing makes the radio play. */
const PLAYS: Partial<Record<ItemId, Tune>> = {
  radio_portatil: "estatica",
  casete_cumbia: "cumbia",
  casete_salsa: "salsa",
  casete_vallenato: "vallenato",
  disco_carranga: "carranga",
};
/** Seconds that a set of batteries lasts, and between two times that they hear it. */
const LASTS = 60, AGAIN = 2.5;
/** Metres from which they come to it: farther than to a bottle. */
const REACH = 26;

interface Parts {
  game: Game;
  horde: Horde;
  hud: Hud;
  sound: Sound;
}

/** The portable radio: left on the floor and playing, it draws them away from him. */
export class Radio {
  private playing: { thing: Thing; tune: Tune; at: THREE.Vector3; left: number; next: number; hush: () => void } | null = null;

  constructor(private readonly parts: Parts) {
    const { game } = parts, { onUse, offers } = game;
    game.offers = (id) => this.offers(id) ?? offers(id);
    game.onUse = (id) => (this.offers(id) ? this.use(id) : onUse(id));
  }

  get on(): boolean {
    return this.playing !== null;
  }

  /** Music genre heard near `at` (for dancing), or null for silence / static. */
  groove(at: THREE.Vector3): Exclude<Tune, "estatica"> | null {
    const { playing } = this;
    if (!playing || playing.tune === "estatica") return null;
    return playing.at.distanceTo(at) <= 12 ? playing.tune : null;
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { playing, parts: { game, horde } } = this;
    if (!playing) return;
    if (!game.things.lying.has(playing.thing)) return this.stop("Apagaste la radio");
    if ((playing.left -= dt) <= 0) return this.stop("A la radio se le acabaron las pilas");
    if ((playing.next -= dt) > 0) return;
    playing.next = AGAIN;
    horde.alarm(REACH, playing.at);
  }

  private stop(words: string | null): void {
    this.playing?.hush();
    this.playing = null;
    if (words) this.parts.hud.say(words, 2400);
  }

  /** Nothing without its recording: then it is a radio that does not work. */
  private offers(id: ItemId): { verb: string; state: string } | null {
    const tune = PLAYS[id];
    if (!tune || !this.parts.sound.has(tune)) return null;
    return { verb: id === "radio_portatil" ? "Dejarla sonando" : "Ponerlo en la radio", state: "" };
  }

  /** Returns why not. */
  private use(id: ItemId): string | null {
    const { game, hud, sound } = this.parts, { pack } = game.belongings;
    if (game.mount) return "Ahora no";
    if (!game.has("radio_portatil")) return "Te falta una radio portátil";
    if (!game.has("pilas")) return "La radio necesita pilas";
    const thing = game.leaveAhead("radio_portatil");
    if (!thing) return "Aquí no hay espacio para dejarla";
    pack.remove("pilas");
    this.stop(null);
    const at = new THREE.Vector3(thing.x, thing.y + 0.1, thing.z);
    const tune = PLAYS[id]!;
    this.playing = { thing, tune, at, left: LASTS, next: 1.2, hush: sound.radio(tune, at) };
    game.leave();
    game.changed();
    hud.say("La radio los va a atraer durante un minuto. Aléjate", 3600);
    return null;
  }
}
