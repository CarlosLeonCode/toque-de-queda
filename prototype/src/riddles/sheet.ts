import "./riddles.css";

/** Something to read: handwriting, print or a photograph. */
export interface Paper {
  look: "ruled" | "print" | "photo";
  title: string;
  lines: readonly string[];
  sign?: string;
}

/** Something to work out. The keys only reach it while it is open. */
export interface Face {
  title: string;
  help: string;
  /** Its picture, made once. */
  readonly root: HTMLElement;
  /** With the arrows. */
  step?(right: number, down: number): void;
  enter?(): void;
  update?(dt: number): void;
}

const STEPS: Record<string, [right: number, down: number]> = {
  ArrowLeft: [-1, 0], KeyA: [-1, 0], ArrowRight: [1, 0], KeyD: [1, 0],
  ArrowUp: [0, -1], KeyW: [0, -1], ArrowDown: [0, 1], KeyS: [0, 1],
};

/** An element with its class and what is in it. */
export function make(tag: string, name = "", ...inside: (Node | string)[]): HTMLElement {
  const element = document.createElement(tag);
  if (name) element.className = name;
  element.append(...inside);
  if (element instanceof HTMLButtonElement) element.type = "button";
  return element;
}

interface Events {
  onOpen(): void;
  onClose(): void;
}

/** What he holds before his eyes, or leans over: a paper, a lock, a clock. The world
 *  goes on behind it. */
export class Sheet {
  /** The picture does not move up for it. */
  readonly height = 0;
  private readonly root = make("section", "", make("h2"), make("div", "face"), make("p", "said"), make("p", "help"));
  private face: Face | null = null;
  private then: (() => void) | null = null;

  constructor(private readonly events: Events) {
    this.root.id = "riddle";
    this.root.hidden = true;
    this.root.setAttribute("role", "dialog");
    document.body.insertBefore(this.root, document.querySelector("#dark"));
    this.root.addEventListener("click", (event) => event.target === this.root && this.close());
  }

  get shown(): boolean {
    return !this.root.hidden;
  }

  open(face: Face, then: (() => void) | null = null): void {
    const [title, frame, said, help] = this.root.children as unknown as HTMLElement[];
    this.face = face;
    this.then = then;
    title!.textContent = face.title;
    title!.hidden = !face.title;
    frame!.replaceChildren(face.root);
    said!.textContent = "";
    help!.textContent = face.help;
    this.root.setAttribute("aria-label", face.title || "Papel");
    this.root.hidden = false;
    this.events.onOpen();
  }

  read(paper: Paper, then: (() => void) | null = null): void {
    const { look, title, lines, sign } = paper;
    const root = make("div", `paper ${look}`, ...(title ? [make("b", "", title)] : []), ...(look === "photo" ? [portrait()] : []), ...lines.map((line) => make("p", "", line)), ...(sign ? [make("i", "", sign)] : []));
    this.open({ title: "", help: "E o Esc guardar", root }, then);
  }

  /** What comes of what he tried. */
  say(words: string): void {
    const said = this.root.children[2]!;
    said.textContent = words;
    said.getAnimations().forEach((one) => one.cancel());
    said.animate([{ opacity: 0, transform: "translateY(4px)" }, { opacity: 1, transform: "none" }], { duration: 160 });
  }

  /** A wrong answer shakes. */
  refuse(words: string): void {
    this.say(words);
    this.face?.root.animate([0, -7, 6, -4, 2, 0].map((x) => ({ transform: `translateX(${x}px)` })), { duration: 260 });
  }

  close(): void {
    if (!this.shown) return;
    (document.activeElement as HTMLElement | null)?.blur();
    this.root.hidden = true;
    this.face = null;
    const { then } = this;
    this.then = null;
    this.events.onClose();
    then?.();
  }

  update(dt: number): void {
    this.face?.update?.(dt);
  }

  readonly key = (event: KeyboardEvent): void => {
    const { code } = event, { face } = this, step = STEPS[code];
    if (step && face?.step) {
      event.preventDefault();
      return face.step(...step);
    }
    if (event.repeat) return;
    if (code === "Escape" || code === "KeyE" || code === "Tab") {
      event.preventDefault();
      return this.close();
    }
    if (code !== "Enter" && code !== "Space") return;
    event.preventDefault();
    if (face?.enter) face.enter();
    else if (!face?.step) this.close();
  };
}

/** An old man beside a red cabin, the white church on its hill behind. */
function portrait(): HTMLElement {
  const root = make("div", "portrait");
  root.innerHTML = `<svg viewBox="0 0 200 150" aria-hidden="true"><path fill="#8fb6c4" d="M0 0h200v150H0z"/><path fill="#3f6b4a" d="M0 96 58 44l34 22 36-34 72 62v56H0z"/><path fill="#355c40" d="M0 122l64-30 60 22 76-26v62H0z"/><path fill="#f3ead6" d="M116 24h18v16h-18zM122 12h6v12h-6z"/><path fill="none" stroke="#22252c" stroke-width="1.6" d="M0 30 200 62"/><path fill="#22252c" d="M138 51h4v18h-4z"/><path fill="#c8402c" d="M112 68h58l6 8v44l-6 8h-58l-6-8V76z"/><path fill="#cfe3e6" d="M113 78h15v22h-15zM133 78h15v22h-15zM153 78h15v22h-15z"/><path fill="#22385f" d="m40 150 4-46 16-10h14l16 10 4 46z"/><path fill="#c98e67" d="M58 62h18v24l-9 8-9-8z"/><path fill="#c8402c" d="M54 58h26v8H54zM54 66h30v3H54z"/><path fill="#e2b84a" d="M65 104h4v4h-4zM65 116h4v4h-4zM65 128h4v4h-4z"/><path fill="none" stroke="#7a3b2b" stroke-width="2" d="M62 82q5 4 10 0"/></svg>`;
  return root;
}
