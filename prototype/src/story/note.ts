import { NOTE } from "./script";

/** A line of the note, and whether that is done. */
export interface Line {
  words: string;
  done: boolean;
}

/** Milliseconds that a corner of it shows when something else is needed. */
const PEEK = 4200;

/** The sheet on which he writes down what is missing at home. He keeps walking
 *  while it is open; when the need changes, only its edge comes in for a moment. */
export class Note {
  private readonly sheet = document.createElement("aside");
  private readonly tab = document.createElement("p");
  private wanted = false;
  private hiding = 0;

  constructor() {
    this.sheet.id = "note";
    this.sheet.setAttribute("aria-label", "Nota");
    this.tab.id = "need";
    this.tab.className = "hud";
    this.tab.setAttribute("role", "status");
    document.body.insertBefore(this.sheet, document.querySelector("#dark"));
    document.body.insertBefore(this.tab, this.sheet);
  }

  get open(): boolean {
    return this.wanted;
  }

  toggle(open = !this.wanted): void {
    this.wanted = open;
    this.sheet.classList.toggle("on", open);
    if (open) this.hide();
  }

  /** @param clues what he has found out, with its title */
  write(day: number, lines: readonly Line[], clues: readonly string[] = []): void {
    const title = document.createElement("b");
    title.textContent = NOTE.title(day);
    const list = document.createElement("ul");
    for (const { words, done } of lines) {
      const line = document.createElement("li"), text = document.createElement("span");
      text.textContent = words;
      if (done) line.className = "done";
      line.append(text);
      list.append(line);
    }
    this.sheet.replaceChildren(title, list);
    if (!clues.length) return;
    const [head, ...found] = clues, about = document.createElement("b"), more = document.createElement("ul");
    about.textContent = head!;
    more.append(...found.map((words) => Object.assign(document.createElement("li"), { textContent: words })));
    this.sheet.append(about, more);
  }

  /** Something else is needed now. */
  peek(words: string): void {
    if (this.wanted) return;
    const key = document.createElement("kbd"), text = document.createElement("span");
    key.textContent = "J";
    text.textContent = words;
    this.tab.replaceChildren(key, text);
    this.tab.classList.add("on");
    clearTimeout(this.hiding);
    this.hiding = window.setTimeout(() => this.hide(), PEEK);
  }

  private hide(): void {
    this.tab.classList.remove("on");
  }
}
