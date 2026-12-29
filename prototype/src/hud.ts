import type { LookMode } from "./controls";

const find = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;

/** Start screen, hints, the prompt of what E does and the F3 readout. */
export class Hud {
  private readonly cover = find("cover");
  private readonly bar = find("bar").firstElementChild as HTMLElement;
  private readonly button = find<HTMLButtonElement>("go");
  private readonly label = this.button.firstElementChild!;
  private readonly hint = find("hint");
  private readonly readout = find("stats");
  private readonly prompt = find("prompt");
  private readonly dot = find("aim");
  private readonly loaded = find("rounds");
  private readonly night = find("dark");
  private readonly film = find("scene");
  private words: string | null = null;
  private fade = 0;
  private started = false;

  constructor() {
    this.cover.classList.add("loading");
  }

  progress(share: number): void {
    this.bar.style.width = `${Math.round(share * 100)}%`;
  }

  /** @param kept whether there is a game to go on with, or to erase */
  ready(kept: boolean, onStart: () => void, onAgain: () => void): void {
    this.cover.classList.remove("loading");
    this.button.disabled = false;
    this.label.textContent = kept ? "Continuar" : "Empezar";
    this.button.addEventListener("click", onStart);
    const again = find("again"), sure = find("sure"), choices = find("choices");
    again.hidden = !kept;
    const ask = (asking: boolean) => {
      sure.hidden = !asking;
      choices.hidden = asking;
      find(asking ? "no" : "again").focus();
    };
    again.addEventListener("click", () => ask(true));
    find("no").addEventListener("click", () => ask(false));
    find("yes").addEventListener("click", onAgain);
  }

  /** A file did not come. */
  fail(): void {
    this.cover.classList.remove("loading");
    this.label.textContent = "No se pudo cargar";
    find("why").hidden = false;
  }

  /** This browser has no 3D to draw with: a sign in the middle says so, and where to go. */
  unfit(): void {
    this.cover.classList.remove("loading");
    this.label.textContent = "No se puede abrir";
    const sign = find<HTMLDialogElement>("unfit"), copy = find("copy");
    const { userAgentData } = navigator as Navigator & { userAgentData?: { brands: { brand: string }[] } };
    // Whoever is in Chrome already has nowhere else to go: only the setting is left.
    if (userAgentData?.brands.some(({ brand }) => brand === "Google Chrome")) {
      sign.classList.add("chrome");
      find("unfit-title").textContent = "Los gráficos 3D están apagados";
      sign.lastElementChild!.textContent = "Activa la aceleración por hardware en la configuración de Chrome, ciérralo y ábrelo de nuevo.";
    }
    copy.addEventListener("click", () => {
      navigator.clipboard.writeText(location.href).then(() => (copy.textContent = "Enlace copiado"), () => (copy.textContent = location.host));
    });
    sign.addEventListener("cancel", (event) => event.preventDefault());
    sign.showModal();
  }

  /** What E would do now, or nothing. */
  offer(words: string | null): void {
    if (words === this.words) return;
    this.words = words;
    this.prompt.hidden = !words;
    if (words) this.prompt.lastElementChild!.textContent = words;
  }

  /** The key of the prompt has been pressed, and it counted. */
  pulse(): void {
    this.prompt.firstElementChild!.animate([{ transform: "scale(1.5)", background: "var(--taxi)", color: "var(--ink)" }, { transform: "none" }], { duration: 170, easing: "ease-out" });
  }

  aim(shown: boolean): void {
    if (this.dot.hidden === shown) this.dot.hidden = !shown;
  }

  /** What is in the gun, and how many more he carries. */
  rounds(loaded: string | null, spare: number): void {
    if (this.loaded.hidden !== (loaded === null)) this.loaded.hidden = loaded === null;
    const [now, more] = this.loaded.children;
    if (loaded === null || (now!.textContent === loaded && more!.textContent === String(spare))) return;
    now!.textContent = loaded;
    more!.textContent = String(spare);
  }

  playing(mode: LookMode | null): void {
    this.cover.classList.toggle("gone", mode !== null);
    if (mode === "drag") this.say("Mantén pulsado el botón del ratón y arrastra para mirar", 7000);
    else if (mode && !this.started) this.say("E recoger · Tab morral · J lo que falta · Esc controles", 6000);
    this.started ||= mode !== null;
    this.label.textContent = "Continuar";
    // There is something to erase as soon as one has walked a little.
    find("again").hidden = false;
  }

  /** A panel covers the place where hints go. */
  raise(raised: boolean): void {
    this.hint.classList.toggle("over", raised);
  }

  say(words: string, ms = 1800): void {
    this.hint.textContent = words;
    this.hint.classList.add("on");
    clearTimeout(this.fade);
    this.fade = window.setTimeout(() => this.hint.classList.remove("on"), ms);
  }

  /** Darkness over everything, with a word in it, or none any more.
   *  @param now from one moment to the next */
  dark(words: string | null, now = false): void {
    if (words !== null) {
      this.night.textContent = words;
      this.night.classList.toggle("day", /^DÍA \d+$/.test(words));
    }
    this.night.classList.toggle("now", now);
    this.night.classList.toggle("on", words !== null);
  }

  /** Black bars above and below while something is told, and nothing else of the game. */
  scene(on: boolean): void {
    this.film.classList.toggle("on", on);
    if (!on) this.tell(null);
  }

  /** What is said in a scene. */
  tell(words: string | null): void {
    const line = this.film.firstElementChild!;
    line.classList.toggle("on", words !== null);
    if (words !== null) line.textContent = words;
  }

  showStats(shown: boolean): void {
    this.readout.hidden = !shown;
  }

  stats({ fps, slowest, calls, triangles }: { fps: number; slowest: number; calls: number; triangles: number }): void {
    if (this.readout.hidden) return;
    this.readout.textContent = [
      `${fps.toFixed(0)} cuadros por segundo (peor cuadro: ${slowest.toFixed(1)} ms)`,
      `${calls} llamadas de dibujo`,
      `${triangles.toLocaleString("es-CO")} triángulos`,
    ].join("\n");
  }
}
