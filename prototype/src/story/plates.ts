import { iconAt } from "../icons";
import { type ItemId, kind } from "../items";
import type { Larder } from "./food";
import { NAMES, TEXT } from "./script";
import { MOUTHS, type StoryState } from "./state";
import type { Mouth } from "./types";

const { plates: WORDS } = TEXT;
/** Slots shown at least, in two rows. */
const SHELF = 8, ROWS = 2;

export interface Sharing {
  plates: Partial<Record<Mouth, ItemId>>;
  water: boolean;
}

interface Events {
  onServe(sharing: Sharing): void;
  onOpen(): void;
  onClose(): void;
}

/** One thing that has the keyboard or not: a food, a plate or the bottle. */
interface Cell {
  button: HTMLButtonElement;
  about: string;
  act(): void;
}

/** The table with its three plates, beside what there is to eat. It has the look
 *  and the keys of the backpack. When there is enough, all of them are filled
 *  already; when there is not, he has to say who eats. */
export class Plates {
  private readonly root = document.createElement("section");
  private readonly foods: HTMLElement;
  private readonly table: HTMLElement;
  private readonly count: HTMLElement;
  private readonly about: HTMLElement;
  private readonly plates: Partial<Record<Mouth, ItemId>> = {};
  private water = false;
  private state!: StoryState;
  private cells: Cell[] = [];
  private at = 0;
  private quiet = 0;

  constructor(
    private readonly larder: Larder,
    private readonly events: Events,
  ) {
    const { root } = this;
    root.id = "plates";
    root.hidden = true;
    root.setAttribute("role", "dialog");
    root.setAttribute("aria-label", WORDS.title);
    root.innerHTML = `
      <div class="side"><header><h2>${WORDS.food}</h2><span></span></header><div class="slots"></div></div>
      <div class="side"><header><h2>${WORDS.table}</h2></header><div class="cloth"></div></div>
      <footer><p class="about" aria-live="polite"></p><button class="small serve" type="button">${WORDS.serve} <kbd>R</kbd></button><p class="help">${WORDS.help}</p></footer>`;
    this.foods = root.querySelector(".slots")!;
    this.table = root.querySelector(".cloth")!;
    this.count = root.querySelector("header span")!;
    this.about = root.querySelector(".about")!;
    root.querySelector(".serve")!.addEventListener("click", () => this.serve());
    document.body.insertBefore(root, document.querySelector("#hint"));
  }

  get shown(): boolean {
    return !this.root.hidden;
  }

  /** Pixels of the screen that it covers. */
  get height(): number {
    return this.root.offsetHeight;
  }

  open(state: StoryState): void {
    const { larder, plates } = this;
    this.state = state;
    this.quiet = 0;
    for (const who of MOUTHS) delete plates[who];
    const hungry = MOUTHS.filter((who) => !state.served[who]);
    if (larder.total >= hungry.length) for (const who of hungry) plates[who] = this.next()!;
    this.water = !state.water && larder.count("agua") > 0;
    this.root.hidden = false;
    this.refresh();
    this.focus(this.cells.length - 1 - MOUTHS.length);
    this.events.onOpen();
  }

  close(): void {
    if (!this.shown) return;
    (document.activeElement as HTMLElement | null)?.blur();
    this.root.hidden = true;
    this.events.onClose();
  }

  /** Every key while it is open. */
  readonly key = (event: KeyboardEvent): void => {
    const { code } = event;
    const step = STEPS[code];
    if (step) {
      event.preventDefault();
      return this.walk(...step);
    }
    if (event.repeat) return;
    if (code === "Tab" || code === "Escape" || code === "KeyE") return this.close();
    if (code === "KeyR") return this.serve();
    // The button with the focus would be pressed a second time by the browser.
    if (code === "Enter" || code === "NumpadEnter" || code === "Space") {
      event.preventDefault();
      if (document.activeElement?.classList.contains("serve")) return this.serve();
      this.cells[this.at]?.act();
    }
  };

  /** How many of a food are not on a plate yet. */
  private left(id: ItemId): number {
    return this.larder.count(id) - MOUTHS.filter((who) => this.plates[who] === id).length;
  }

  private next(): ItemId | undefined {
    return this.larder.rations.find(({ id }) => this.left(id) > 0)?.id;
  }

  private refresh(): void {
    const { larder, state, plates } = this;
    const cells: Cell[] = [];
    const foods = larder.rations.map(({ id }) => ({ id, count: this.left(id) }));
    const slots = Math.max(SHELF, ROWS * Math.ceil(foods.length / ROWS)), columns = slots / ROWS;
    const free: HTMLButtonElement[] = [];
    for (let i = 0; i < slots; i++) {
      const food = foods[i];
      const button = document.createElement("button");
      button.type = "button";
      button.className = food ? "slot" : "slot empty";
      if (!food) {
        button.disabled = true;
        free.push(button);
        continue;
      }
      const { name } = kind(food.id);
      button.classList.toggle("gone", food.count === 0);
      button.append(icon(food.id), label(food.count > 1 ? String(food.count) : ""));
      button.setAttribute("aria-label", `${name}, ${food.count}`);
      cells.push({ button, about: name, act: () => this.put(food.id) });
    }
    this.foods.style.setProperty("--columns", String(columns));
    this.foods.replaceChildren(...cells.map(({ button }) => button), ...free);
    const left = foods.reduce((sum, { count }) => sum + count, 0);
    this.count.textContent = WORDS.count(left);

    const places = MOUTHS.map((who) => {
      const had = state.served[who], id = had ?? plates[who];
      const button = document.createElement("button"), dish = document.createElement("span"), name = document.createElement("em");
      button.type = "button";
      button.className = "plate";
      button.classList.toggle("had", had !== undefined);
      if (id) dish.append(icon(id));
      name.textContent = NAMES[who];
      button.append(dish, name);
      const without = (who === "padre" ? WORDS.yours : WORDS.hungry)[state.hunger[who]] ?? "";
      const about = had ? WORDS.had : [id ? kind(id).name : WORDS.none, without].filter(Boolean).join(" · ");
      button.setAttribute("aria-label", `${NAMES[who]}: ${about}`);
      cells.push({ button, about: `${NAMES[who]}: ${about}`, act: () => this.turn(who) });
      return button;
    });
    const bottle = document.createElement("button"), glass = document.createElement("span"), name = document.createElement("em");
    bottle.type = "button";
    bottle.className = "plate glass";
    bottle.classList.toggle("had", state.water);
    if (state.water || this.water) glass.append(icon("agua"));
    name.textContent = WORDS.water;
    bottle.append(glass, name);
    const about = state.water ? WORDS.poured : this.water ? kind("agua").name : larder.count("agua") ? WORDS.none : WORDS.dry;
    bottle.setAttribute("aria-label", `${WORDS.water}: ${about}`);
    cells.push({ button: bottle, about: `${WORDS.water}: ${about}`, act: () => this.pour() });
    this.table.replaceChildren(...places, bottle);

    this.cells = cells;
    cells.forEach(({ button, act }, i) => {
      button.addEventListener("focus", () => this.point(i));
      button.addEventListener("pointerenter", () => this.describe(i));
      button.addEventListener("pointerleave", () => this.describe(this.at));
      button.addEventListener("click", () => {
        this.at = i;
        act();
      });
    });
  }

  /** A food goes onto the first plate that is empty. */
  private put(id: ItemId): void {
    const { state, plates } = this;
    if (!this.left(id)) return this.say(WORDS.lacks);
    const who = MOUTHS.find((one) => !state.served[one] && !plates[one]);
    if (!who) return this.say(WORDS.full);
    plates[who] = id;
    this.changed();
  }

  private turn(who: Mouth): void {
    const { state, plates } = this;
    if (state.served[who]) return this.say(WORDS.had);
    if (plates[who]) delete plates[who];
    else {
      const id = this.next();
      if (!id) return this.say(WORDS.lacks);
      plates[who] = id;
    }
    this.changed();
  }

  private pour(): void {
    if (this.state.water) return this.say(WORDS.poured);
    if (!this.larder.count("agua")) return this.say(WORDS.dry);
    this.water = !this.water;
    this.changed();
  }

  private serve(): void {
    const { plates, water } = this;
    if (!Object.keys(plates).length && !water) return this.say(WORDS.first);
    const sharing = { plates: { ...plates }, water };
    this.close();
    this.events.onServe(sharing);
  }

  private changed(): void {
    const { at } = this;
    this.quiet = 0;
    this.refresh();
    this.focus(at);
  }

  private focus(at: number): void {
    this.at = Math.max(0, Math.min(at, this.cells.length - 1));
    this.cells[this.at]!.button.focus();
    this.describe(this.at);
  }

  private point(at: number): void {
    this.at = at;
    this.describe(at);
  }

  private describe(at: number): void {
    if (performance.now() >= this.quiet) this.about.textContent = this.cells[at]?.about ?? "";
  }

  /** A reason, in place of the name for a moment. */
  private say(words: string): void {
    this.about.textContent = words;
    this.quiet = performance.now() + 2000;
    setTimeout(() => this.shown && this.describe(this.at), 2050);
  }

  /** With the arrows: to the nearest one that way on the screen. */
  private walk(right: number, down: number): void {
    const middle = ({ button }: Cell) => {
      const { x, y, width, height } = button.getBoundingClientRect();
      return [x + width / 2, y + height / 2] as const;
    };
    const [x, y] = middle(this.cells[this.at]!);
    let best = -1, least = Infinity;
    this.cells.forEach((cell, i) => {
      const [cx, cy] = middle(cell), along = (cx - x) * right + (cy - y) * down, aside = Math.abs((cx - x) * down) + Math.abs((cy - y) * right);
      if (along < 4 || (down && aside > along)) return;
      const far = along + aside * 1.5;
      if (far < least) [best, least] = [i, far];
    });
    if (best >= 0) this.focus(best);
  }
}

function icon(id: ItemId): HTMLElement {
  const picture = document.createElement("i");
  picture.style.backgroundPosition = iconAt(id);
  return picture;
}

function label(words: string): HTMLElement {
  const text = document.createElement("b");
  text.textContent = words;
  return text;
}

const STEPS: Record<string, [right: number, down: number]> = {
  ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0],
  ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1],
};
