import type { Game } from "./game";
import type { Hud } from "./hud";
import { DISTRICTS, LEVELS, type Way } from "./levels";
import type { Player } from "./player";
import type { Stage } from "./stage";
import "./travel.css";

/** Milliseconds: how long the cover takes to come or go, as in travel.css, and how
 *  long one can read where he is at least. */
const FADE = 450, READ = 1300;

const wait = (ms: number) => new Promise((done) => setTimeout(done, ms));

/** Ways to other parts of the city: the picture goes dark with a name on it, what is
 *  there is loaded the first time, and he stands somewhere else. */
export class Travel {
  /** He is about to stand in another part of the city. */
  onLeave: () => void = () => {};
  /** Whether he comes with what he rides, and has been put there already. */
  carry: (at: { level: string; x: number; z: number; yaw: number }) => boolean = () => false;
  /** He is there, and the rest of it may still have to come. */
  onArrive: (level: string) => void = () => {};
  private busy = false;
  private readonly cover = document.createElement("div");
  private readonly title = document.createElement("h2");
  private readonly bar = document.createElement("i");

  constructor(
    private readonly stage: Stage,
    private readonly game: Game,
    private readonly player: Player,
    private readonly hud: Hud,
  ) {
    this.cover.id = "travel";
    this.cover.setAttribute("role", "status");
    this.cover.append(this.title, this.bar);
    document.body.append(this.cover);
  }

  async go({ level: name, mark }: Pick<Way, "level" | "mark">): Promise<void> {
    const { stage, game, player, cover, bar, hud } = this, plan = LEVELS[name]!;
    if (this.busy) return;
    if (plan.late && stage.sky.weather.name === "dia0") return hud.say("Hoy no.", 2600);
    this.busy = true;
    player.held = true;
    this.title.textContent = DISTRICTS[plan.district];
    bar.className = stage.get(name) ? "done" : "";
    bar.style.setProperty("--share", "0");
    cover.classList.add("on");
    const since = performance.now();
    try {
      await wait(FADE);
      const level = await stage.open(name, false, (share) => bar.style.setProperty("--share", share.toFixed(3)));
      bar.className = "done";
      this.onLeave();
      game.join(level);
      const [x, y, z, yaw] = level.marks[mark ?? (level.marks.from_26 ? "from_26" : plan.start)]!;
      if (!this.carry({ level: name, x, z, yaw })) game.arrive({ level: name, x, y, z, yaw });
      this.onArrive(name);
      game.save();
      await wait(Math.max(FADE, READ - (performance.now() - since)));
    } catch (error) {
      console.warn("No way to", name, error);
      hud.say("No se pudo cargar. Inténtalo otra vez.", 3200);
    } finally {
      player.held = false;
      cover.classList.remove("on");
      this.busy = false;
    }
  }
}
