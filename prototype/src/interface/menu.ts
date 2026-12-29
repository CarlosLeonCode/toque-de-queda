import { counts } from "../stats.key";
import type { Settings } from "./settings";
import { Whole } from "./whole";
import "./menu.css";

const find = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const PAGES = ["options", "keys", "credits"] as const;
type Page = (typeof PAGES)[number];
/** Pixels that an arrow moves a page with nothing to choose on it. */
const SCROLL = 60;

/** The start screen, which is the pause as well: its list, its pages and its keys.
 *  What starts or erases a game is in hud.ts. */
export class Menu {
  private readonly cover = find("cover");
  private readonly list = find("choices");
  private shown = true;
  /** Another thing is chosen, or it is taken: something is heard. */
  onMove: (taken: boolean) => void = () => {};
  /** Called when the Options page is opened (so audio can start immediately). */
  onOpenOptions: () => void = () => {};
  /** What opened the page that is there. */
  private opener: HTMLElement | null = null;

  constructor(settings: Settings) {
    const { cover } = this;
    for (const button of cover.querySelectorAll<HTMLElement>("[data-page]")) button.addEventListener("click", () => this.open(button));
    for (const button of cover.querySelectorAll(".back")) button.addEventListener("click", () => this.back());
    // One thing is chosen at a time, by the mouse or by the arrows.
    cover.addEventListener("pointerover", ({ target }) => {
      const item = (target as Element).closest<HTMLElement>("button, input");
      if (item && this.items.includes(item)) item.focus({ preventScroll: true });
    });
    cover.addEventListener("focusin", () => this.onMove(false));
    cover.addEventListener("click", ({ target }) => (target as Element).closest("button") && this.onMove(true));
    addEventListener("keydown", (event) => this.shown && this.key(event));
    this.bind(settings);
    const whole = new Whole(settings);
    for (const id of ["whole", "full"]) {
      find(id).hidden = !whole.can;
      find(id).addEventListener("click", () => whole.toggle());
    }
    // Asked for after the mouse, which needs the same click.
    find("go").addEventListener("click", () => settings.now.whole && setTimeout(() => whole.enter()));
    addEventListener("keydown", ({ code, repeat, metaKey, ctrlKey }) => code === "KeyL" && !repeat && !metaKey && !ctrlKey && whole.toggle());
    settings.follow((now) => find("whole").setAttribute("aria-checked", String(now.whole)));
  }

  /** @param day of the game that waits, or null when there is none */
  where(day: number | null): void {
    find("place").textContent = day === null ? "" : `Día ${day}`;
  }

  /** Shows what soundscape/channels are active inside Options. */
  soundDetail(text: string): void {
    const el = document.getElementById("sound-detail");
    if (el) el.textContent = text;
  }

  /** The game goes on, or waits behind this. */
  show(shown: boolean): void {
    this.shown = shown;
    this.cover.inert = !shown;
    if (!shown) return this.cover.classList.add("begun");
    this.back();
    find("go").focus();
  }

  /** Everything is there: Enter begins, unless he is reading something else. */
  ready(): void {
    if (!this.cover.contains(document.activeElement)) find("go").focus();
  }

  private get items(): HTMLElement[] {
    return [...this.cover.querySelectorAll<HTMLElement>("button:enabled:not(#full), input, a[href]")].filter((item) => item.offsetParent !== null);
  }

  get optionsOpen(): boolean {
    return this.shown && !find("options").hidden;
  }

  private get page(): HTMLElement | undefined {
    return PAGES.map(find).find(({ hidden }) => !hidden);
  }

  private open(button: HTMLElement): void {
    const page = find(button.dataset.page as Page);
    this.opener = button;
    this.list.hidden = true;
    page.hidden = false;
    page.scrollTop = 0;
    this.cover.classList.add("reading");
    if (button.dataset.page === "options") this.onOpenOptions();
    page.querySelector<HTMLElement>("input, .back")!.focus({ preventScroll: true });
  }

  private back(): void {
    const { page } = this;
    if (!find("sure").hidden) return find("no").click();
    if (!page) return;
    page.hidden = true;
    this.list.hidden = false;
    this.cover.classList.remove("reading");
    this.opener?.focus();
  }

  private key(event: KeyboardEvent): void {
    const { code } = event, { items, page } = this, at = items.indexOf(document.activeElement as HTMLElement);
    const way = code === "ArrowDown" ? 1 : code === "ArrowUp" ? -1 : 0;
    if (code === "Escape") return this.back();
    if (code === "Enter" && at < 0 && document.activeElement === document.body) return items[0]?.click();
    if (!way) return;
    event.preventDefault();
    if (page && !page.querySelector("input")) return page.scrollBy(0, way * SCROLL);
    items[at < 0 ? 0 : (at + way + items.length) % items.length]?.focus();
  }

  private bind(settings: Settings): void {
    const frames = find("frames");
    for (const name of ["volume", "ambient", "effects", "infected", "music", "look"] as const) {
      const slider = find<HTMLInputElement>(name);
      slider.addEventListener("input", () => settings.set({ [name]: slider.valueAsNumber }));
      settings.follow((now) => {
        slider.value = String(now[name]);
        slider.style.setProperty("--share", String((now[name] - Number(slider.min)) / (Number(slider.max) - Number(slider.min))));
        slider.nextElementSibling!.textContent = `${now[name]} %`;
      });
    }
    frames.addEventListener("click", () => settings.set({ frames: !settings.now.frames }));
    settings.follow((now) => frames.setAttribute("aria-checked", String(now.frames)));
    for (const id of ["count", "counted", "counting"]) find(id).hidden = !counts;
    find("count").addEventListener("click", () => settings.set({ stats: !settings.now.stats }));
    settings.follow((now) => find("count").setAttribute("aria-checked", String(now.stats)));
  }
}
