import type { Father } from "./father";
import type { Fight } from "./fight";
import type { Game } from "./game";
import type { Flame } from "./glim";
import type { Hands } from "./hands";
import type { Hud } from "./hud";
import { type ItemId, kind } from "./items";
import type { Plight } from "./plight";
import { purpose } from "./purposes";
import type { Sound } from "./sound";
import { COLD } from "./story/food";
import type { Story } from "./story/story";
import type { Torch } from "./torch";

/** Seconds that each one burns, and how long before its end he is told. */
const BURNS: Record<Flame, number> = { vela: 120, fosforo: 14 }, WARNS = 12;
/** Share of his breath above which he keeps the food for the others. */
const RESTED = 0.9;
/** Milliseconds that one can read what something is good for. */
const READ = 4200;

const DRINKS: readonly ItemId[] = ["agua", "cerveza_lotter", "malta"];
const eaten = (id: ItemId) => COLD.includes(id) || DRINKS.includes(id);

interface Parts {
  game: Game;
  fight: Fight;
  plight: Plight;
  story: Story;
  torch: Torch;
  hud: Hud;
  sound: Sound;
}

/** What he does with things that are no weapons: he heals, eats and makes light. */
export class Uses {
  private flame: Flame | null = null;
  /** Seconds that it still burns. */
  private left = 0;
  private clock = 0;
  private readonly bodies: (Father | Hands)[] = [];
  /** What he has been told about in this visit. */
  private readonly known = new Set<ItemId>();

  constructor(private readonly parts: Parts) {
    const { game } = parts, { onUse, offers } = game;
    game.offers = (id) => this.offers(id) ?? offers(id);
    game.onUse = (id) => (this.offers(id) ? this.use(id) : onUse(id));
  }

  embody(body: Father | Hands): void {
    this.bodies.push(body);
  }

  get burning(): boolean {
    return this.flame !== null;
  }

  /** Whether a key was for this. */
  press(code: string): boolean {
    if (code !== "KeyH") return false;
    const { game, plight, hud } = this.parts;
    const refused = game.has("vendas") || !game.wounds.count ? plight.bandage() : "No llevas vendas. Búscalas en botiquines y droguerías";
    if (refused) hud.say(refused, 3000);
    return true;
  }

  /** The first of its kind that he picks up. */
  picked(id: ItemId): void {
    if (this.known.has(id) || this.parts.story.telling) return;
    this.known.add(id);
    const words = purpose(id);
    if (words) this.parts.hud.say(`${kind(id).name}: ${words}`, READ);
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { torch, hud } = this.parts;
    this.clock += dt;
    if (this.flame) {
      const before = this.left;
      this.left -= dt;
      if (this.flame === "vela" && before > WARNS && this.left <= WARNS) hud.say("La vela se está acabando", 2400);
      // Whoever takes a stick in both hands has none left for it.
      if (this.left <= 0 || !torch.on) this.snuff(this.left <= 0 ? null : "Se apagó");
    }
    torch.flame = this.flame !== null;
    torch.clock = this.clock;
    for (const { glim } of this.bodies) glim?.show(this.flame, this.clock);
  }

  /** The light goes out, and what was left of it is lost. */
  snuff(words: string | null = null): void {
    const { torch, hud } = this.parts;
    this.flame = null;
    torch.on = torch.flame = false;
    if (words) hud.say(words);
  }

  /** What there is to see with when he has no flashlight. */
  light(): void {
    const refused = this.kindle("velas");
    if (refused) this.parts.hud.say(refused, 3000);
  }

  private offers(id: ItemId): { verb: string; state: string } | null {
    if (id === "alcohol") return { verb: "Curarte", state: "" };
    if (id === "velas" || id === "fosforos") return { verb: "Prender", state: "" };
    if (eaten(id)) return { verb: DRINKS.includes(id) ? "Beber" : "Comer", state: "" };
    return null;
  }

  /** Returns why not. */
  private use(id: ItemId): string | null {
    if (id === "alcohol") return this.clean();
    if (id === "velas" || id === "fosforos") return this.kindle(id);
    return this.eat(id);
  }

  private eat(id: ItemId): string | null {
    const { game, story, fight, hud } = this.parts;
    if (story.breath > RESTED && fight.fresh) return "No estás cansado. Guárdalo para la casa";
    game.belongings.pack.remove(id);
    story.refresh();
    fight.refresh();
    game.leave();
    game.changed();
    hud.say(`${kind(id).name}: recuperaste el aire`, 2400);
    return null;
  }

  private clean(): string | null {
    const { game, plight } = this.parts, { wounds, belongings } = game;
    if (!wounds.count) return "No tienes heridas";
    if (!game.has("vendas")) return "También necesitas una venda";
    return plight.mend({
      stuff: "vendas",
      words: "Te limpias las heridas. No te muevas",
      broken: "No terminaste de curarte",
      done: () => {
        belongings.pack.remove("alcohol");
        wounds.heal(wounds.count);
        return "Ya no tienes heridas";
      },
    });
  }

  private kindle(id: "velas" | "fosforos"): string | null {
    const { game, fight, torch, hud, sound } = this.parts, { pack } = game.belongings;
    if (game.mount) return "Ahora no";
    if (fight.both) return "Tienes las dos manos ocupadas";
    if (!game.has("fosforos")) return id === "velas" && !game.has("velas") ? "No tienes linterna. Busca una, o fósforos y velas" : "Te faltan fósforos";
    const flame: Flame = game.has("velas") ? "vela" : "fosforo";
    pack.remove("fosforos");
    if (flame === "vela") pack.remove("velas");
    this.flame = flame;
    this.left = BURNS[flame];
    torch.flame = torch.on = true;
    sound.clash("aire", undefined, 1.7);
    game.leave();
    game.changed();
    hud.say(flame === "vela" ? "La vela dura dos minutos. F la apaga" : "El fósforo dura poco. Con una vela alumbra más", 3000);
    return null;
  }
}
