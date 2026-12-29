import { iconAt } from "./icons";
import type { Belongings, Pile, Store } from "./inventory";
import { homeOf, type ItemId, kind, refusal, STORES, TIGHT } from "./items";
import { purpose } from "./purposes";

const find = (id: string) => document.getElementById(id)!;
const ROWS = 2;
/** Slots shown of a store that holds little. It has room for everything. */
const SHELF = 12;
/** From left to right: the backpack, what he wears, and the pantry or the trunk. */
const PACK = 0, WORN = 1, STORE = 2;
const SIDES = ["pack", "worn", "store"] as const;
type Side = 0 | 1 | 2;

interface Events {
  /** Things changed place. */
  onChange(): void;
  /** One thing out of a pile of the backpack, onto the floor. Says whether it could. */
  onDrop(at: number): boolean;
  /** He uses something that he carries. Says why not, or nothing. */
  onUse(id: ItemId): string | null;
  /** What he can do with it from here, and in what state it is. */
  offers(id: ItemId): { verb: string; state: string } | null;
  onClose(): void;
}

/** A pile or a free slot, where it is drawn. */
interface Cell {
  button: HTMLButtonElement;
  row: number;
  column: number;
  size: number;
  pile: Pile | null;
}

const garment = (cell: Cell | undefined) => (cell?.pile && kind(cell.pile.id).part ? cell.pile.id : null);

/** The backpack and his clothes, alone or beside the pantry or the trunk. */
export class Panel {
  private readonly root = find("panel");
  private readonly about = find("about");
  private readonly cells: [Cell[], Cell[], Cell[]] = [[], [], []];
  private store: Store | null = null;
  /** Where the keyboard is: side and cell. */
  private side: Side = 0;
  private at = 0;
  private quiet = 0;

  constructor(
    private readonly belongings: Belongings,
    private readonly events: Events,
  ) {
    find("all").addEventListener("click", () => this.putAll());
    find("drop").addEventListener("click", () => this.drop());
    find("use").addEventListener("click", () => this.use());
  }

  get shown(): boolean {
    return !this.root.hidden;
  }

  /** Pixels of the screen that it covers. */
  get height(): number {
    return this.root.offsetHeight;
  }

  open(store: Store | null = null): void {
    this.store = store;
    this.quiet = 0;
    this.root.hidden = false;
    this.root.setAttribute("aria-label", store ? STORES[store.id].name : this.belongings.pack.bag.name);
    find("store").hidden = !store;
    if (store) find("store").querySelector("h2")!.textContent = STORES[store.id].name;
    find("help").textContent = store ? "Clic o Entrar mueve uno · con Mayús, todos · Esc cierra" : "Elige con el ratón o las flechas · Tab cierra";
    this.side = PACK;
    this.at = Math.max(0, this.belongings.pack.piles.findIndex(({ id }) => !store || store.takes(id)));
    this.refresh();
  }

  close(): void {
    if (!this.shown) return;
    (document.activeElement as HTMLElement | null)?.blur();
    this.root.hidden = true;
    this.events.onClose();
  }

  /** Every key while it is open. */
  readonly key = (event: KeyboardEvent): void => {
    const { code, shiftKey } = event;
    const step = STEPS[code];
    if (step) {
      event.preventDefault();
      return this.walk(...step);
    }
    if (event.repeat) return;
    if (code === "Tab" || code === "Escape" || code === "KeyE") return this.close();
    if (code === "KeyQ") return this.drop();
    if (code === "KeyR") return this.use();
    if (code === "KeyG") return this.putAll();
    if ((code === "Enter" || code === "Space") && document.activeElement?.classList.contains("slot")) {
      event.preventDefault();
      this.move(shiftKey);
    }
  };

  private get current(): Cell | undefined {
    return this.cells[this.side][this.at];
  }

  private refresh(): void {
    const { store } = this;
    const { pack, clothes } = this.belongings;
    const single = (id: ItemId): Pile => ({ id, count: 1 });
    this.lay(PACK, pack.piles, pack.slots);
    // Until he finds something to change into there is nothing to say about it.
    const worn = clothes.any && store?.id !== "alacena" ? [...clothes.worn.values()].map(single) : [];
    find("worn").hidden = !worn.length;
    this.lay(WORN, worn, worn.length);
    const held = [...(store?.piles ?? []), ...(store?.id === "baul" ? [...clothes.trunk].map(single) : [])];
    // In whole columns, because a store has room for everything.
    this.lay(STORE, held, store ? 2 * ROWS * Math.ceil(Math.max(SHELF, held.reduce((sum, { id }) => sum + wide(id), 1)) / ROWS / 2) : 0);
    find("pack").querySelector("h2")!.textContent = pack.bag.name;
    find("pack").querySelector("header span")!.textContent = `${pack.used} de ${pack.slots} espacios`;
    if (!this.cells[this.side].length) this.side = PACK;
    this.at = Math.min(this.at, this.cells[this.side].length - 1);
    this.current!.button.focus();
    this.usable();
    this.describe(this.current);
  }

  /** Piles in order and then the free slots. A pile of two slots goes where two
   *  are left side by side; a single one fills the gap it may leave before. */
  private lay(side: Side, piles: Pile[], slots: number): void {
    const grid = find(SIDES[side]).querySelector<HTMLElement>(".slots")!;
    const columns = side === WORN ? Math.ceil(slots / ROWS) : 2 * Math.ceil(slots / ROWS / 2);
    const taken = new Set<number>();
    const cells: Cell[] = [];
    const free = Array.from({ length: columns * ROWS }, (_, i) => i);
    const add = (pile: Pile | null, size: number) => {
      const first = free.find((i) => !taken.has(i) && (size === 1 || (i % columns < columns - 1 && !taken.has(i + 1))));
      if (first === undefined) return;
      for (let i = 0; i < size; i++) taken.add(first + i);
      cells.push({ button: this.cell(side, cells.length, pile), row: Math.floor(first / columns), column: first % columns, size, pile });
    };
    for (const pile of piles) add(pile, wide(pile.id));
    while (taken.size < slots) add(null, 1);
    for (const { button, row, column, size } of cells) button.style.gridArea = `${row + 1} / ${column + 1} / auto / span ${size}`;
    this.cells[side] = cells;
    grid.style.setProperty("--columns", String(columns));
    grid.replaceChildren(...cells.map(({ button }) => button));
  }

  private cell(side: Side, at: number, pile: Pile | null): HTMLButtonElement {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "slot";
    button.setAttribute("aria-label", pile ? `${kind(pile.id).name}, ${pile.count}` : "Vacío");
    if (pile) {
      const icon = document.createElement("i"), count = document.createElement("b");
      icon.style.backgroundPosition = iconAt(pile.id);
      icon.classList.toggle("wide", wide(pile.id) > 1); // its picture fills both slots
      count.textContent = pile.count > 1 ? String(pile.count) : "";
      button.append(icon, count);
      button.classList.toggle("other", side === PACK && this.store !== null && !this.store.takes(pile.id));
    } else button.classList.add("empty");
    button.addEventListener("focus", () => this.point(side, at));
    button.addEventListener("pointerenter", () => this.describe(this.cells[side][at]));
    button.addEventListener("pointerleave", () => this.describe(this.current));
    button.addEventListener("click", (event) => {
      this.point(side, at);
      this.move(event.shiftKey);
    });
    return button;
  }

  private describe(cell: Cell | undefined): void {
    if (performance.now() < this.quiet) return;
    const pile = cell?.pile;
    if (!pile) return void (this.about.textContent = "");
    const { name, stack, size } = kind(pile.id), note = purpose(pile.id);
    if (garment(cell)) return this.tell(name, "", note);
    const packed = this.cells[PACK].includes(cell);
    const state = this.events.offers(pile.id)?.state;
    this.tell(name, `${pile.count}${packed ? ` de ${stack}` : ""}`, [note, state, size > 1 && "ocupa dos espacios"].filter(Boolean).join(" · "));
  }

  private tell(name: string, count: string, note: string): void {
    const title = document.createElement("b"), number = document.createElement("i");
    title.textContent = `${name} `;
    number.textContent = count;
    title.append(number);
    this.about.replaceChildren(title, note && `${note[0]!.toUpperCase()}${note.slice(1)}`);
  }

  /** A reason, in place of the name for a moment. */
  private say(words: string): void {
    this.about.textContent = words;
    this.quiet = performance.now() + 2000;
    setTimeout(() => this.shown && this.describe(this.current), 2050);
  }

  private point(side: Side, at: number): void {
    this.side = side;
    this.at = at;
    this.usable();
    this.describe(this.current);
  }

  /** With the arrows, from one side straight into the next. */
  private walk(right: number, down: number): void {
    const { row, column, size } = this.current!;
    const columns = (side: Side) => this.cells[side].reduce((most, cell) => Math.max(most, cell.column + cell.size), 0);
    const line = Math.min(ROWS - 1, Math.max(0, row + down));
    const there = (side: Side, at: number) => this.cells[side].find((cell) => cell.row === line && cell.column <= at && at < cell.column + cell.size);
    let { side } = this;
    let to = there(side, right > 0 ? column + size : column + right);
    // The last row of a side may be shorter than the first.
    while (!to && right && SIDES[side + right]) to = there((side += right) as Side, right > 0 ? 0 : columns(side as Side) - 1) ?? this.cells[side as Side].at(right > 0 ? 0 : -1);
    to?.button.focus();
  }

  private move(all: boolean): void {
    const { store, belongings, at } = this;
    const id = this.current?.pile?.id;
    if (id && garment(this.current)) return this.change(id);
    if (!store || !id) return;
    if (this.side === PACK) {
      if (!store.takes(id)) return this.say(`Eso va en ${homeOf(id) === "baul" ? "el baúl" : "la alacena"}`);
      belongings.put(at, store, all);
    } else if (!belongings.fetch(id, store, all)) return this.say(refusal(id, belongings.pack.bag));
    this.changed(id);
  }

  /** Clothes are changed at home, where the rest of them is. */
  private change(id: ItemId): void {
    if (this.store?.id !== "baul") return this.say("La ropa te la cambias en el baúl de la casa");
    if (this.belongings.clothes.keeps(id)) return this.say("Ponte otra cosa y esto queda en el baúl");
    if (this.belongings.change(id) === false) return this.say(TIGHT);
    this.changed();
  }

  private putAll(): void {
    if (!this.store) return;
    if (!this.belongings.putAll(this.store)) return this.say("No llevas nada que vaya aquí");
    this.changed();
  }

  /** What of the backpack one can use where one stands. */
  private usable(): ItemId | null {
    const id = this.side === PACK ? this.current?.pile?.id : undefined;
    const offer = id === undefined ? null : this.events.offers(id);
    find("use").hidden = !offer;
    if (offer) find("use").firstChild!.textContent = `${offer.verb} `;
    return offer ? id! : null;
  }

  private use(): void {
    const id = this.usable();
    const refused = id ? this.events.onUse(id) : "Esto no se usa desde aquí";
    if (refused) this.say(refused);
    else if (this.shown) this.usable();
  }

  private drop(): void {
    if (this.side !== PACK || !this.current?.pile) return this.say("Elige algo de lo que llevas");
    if (!this.events.onDrop(this.at)) return this.say("Aquí no hay dónde dejarlo");
    this.changed();
  }

  /** The keyboard stays on the same kind in a store, whatever comes before it. */
  private changed(id?: ItemId): void {
    this.quiet = 0;
    if (this.side === STORE && id) {
      const piles = this.store!.piles;
      const same = piles.findIndex((pile) => pile.id === id);
      this.at = same >= 0 ? same : Math.max(0, Math.min(this.at, piles.length - 1));
    }
    this.refresh();
    this.events.onChange();
  }
}

/** Slots that it is drawn on: a garment in the trunk is one more thing there. */
const wide = (id: ItemId) => kind(id).size || 1;

const STEPS: Record<string, [right: number, down: number]> = {
  ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0],
  ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1],
};
