import { type Face, make, type Sheet } from "./sheet";
import { BOX, CURFEW, FUSES, LOCK, STOPPED, TEXT } from "./script";

const wrap = (value: number, count: number) => ((value % count) + count) % count;

/** The forty-four boxes, from storey twelve down to two. */
export function boxes(sheet: Sheet, found: () => void): Face {
  const COLUMNS = 4, STOREYS = 11, EMPTY = new Set(["304", "701", "1003", "804"]);
  const root = make("div", "boxes");
  const buttons: HTMLButtonElement[] = [];
  const tried = (storey: number, door: number, button: HTMLElement) => {
    const name = `${storey}0${door}`;
    if (storey === BOX.storey && door === BOX.door) {
      button.classList.add("right");
      return found();
    }
    button.classList.add("tried");
    const { ours, open, others } = TEXT.boxes;
    sheet.say(name === "502" ? ours : EMPTY.has(name) ? open : others[(storey * 7 + door * 3) % others.length]!);
  };
  for (let row = 0; row < STOREYS; row++) {
    for (let door = 1; door <= COLUMNS; door++) {
      const storey = STOREYS + 1 - row, button = make("button", "", `${storey}0${door}`) as HTMLButtonElement;
      if (storey === 5 && door === 2) button.classList.add("ours");
      button.addEventListener("click", () => tried(storey, door, button));
      buttons.push(button);
    }
  }
  root.append(...buttons);
  let at = -1;
  return {
    title: TEXT.boxes.title,
    help: TEXT.boxes.help,
    root,
    step(right, down) {
      at = at < 0 ? 6 * COLUMNS : Math.floor(at / COLUMNS) * COLUMNS + wrap(at + right, COLUMNS);
      if (down) at = wrap(Math.floor(at / COLUMNS) + down, STOREYS) * COLUMNS + (at % COLUMNS);
      buttons[at]!.focus();
    },
    enter: () => (document.activeElement as HTMLElement | null)?.closest<HTMLElement>(".boxes button")?.click(),
  };
}

/** Three sockets, three fuses and what the fire left of the label. */
export function fuses(sheet: Sheet, right: () => void, wrong: () => void): Face {
  const KINDS = [10, 20, 30], { places, label, lever } = TEXT.fuses;
  const held: (number | null)[] = [null, null, null];
  let at = 0;
  const sockets = places.map((place, i) => {
    const button = make("button", "socket", make("i"), make("b", "", place)) as HTMLButtonElement;
    button.addEventListener("click", () => (point(i), turn(1)));
    return button;
  });
  const pull = make("button", "lever", lever);
  const root = make("div", "fuses", make("div", "sockets", ...sockets), make("div", "label", ...label.map((line) => make("p", "", line)), make("p", "burnt", "\u{a0}")), pull);
  const show = () => sockets.forEach((button, i) => {
    const fuse = button.firstElementChild!;
    button.classList.toggle("at", i === at);
    fuse.className = held[i] ? `fuse a${held[i]}` : "";
    fuse.textContent = held[i] ? String(held[i]) : "";
    button.setAttribute("aria-label", `${places[i]}: ${held[i] ? `${held[i]} amperios` : "vacío"}`);
  });
  const point = (i: number) => {
    at = i;
    show();
  };
  /** The next one that is not in another socket; after the last, none. */
  const turn = (by: number) => {
    const free = [null, ...KINDS.filter((kind) => !held.includes(kind) || held[at] === kind)];
    held[at] = free[wrap(free.indexOf(held[at]!) + by, free.length)]!;
    show();
  };
  const tryIt = () => {
    if (held.includes(null)) return sheet.refuse(TEXT.fuses.empty);
    if (held.every((kind, i) => kind === FUSES[i])) return right();
    held.fill(null);
    show();
    sheet.refuse(TEXT.fuses.wrong);
    wrong();
  };
  pull.addEventListener("click", tryIt);
  show();
  return { title: TEXT.fuses.title, help: TEXT.fuses.help, root, enter: tryIt, step: (aside, down) => (down ? turn(-down) : point(wrap(at + aside, 3))) };
}

/** A dial whose hands one turns: it opens when it is let go at the hour. */
export function clock(moved: (minutes: number) => void, right: () => void): Face {
  const REST = 0.7, STEP = 5, { note, hour, minute } = TEXT.cuckoo;
  let minutes = STOPPED, still = 0, over = false;
  const root = make("div", "clock");
  const marks = Array.from({ length: 12 }, (_, i) => {
    const a = (i * Math.PI) / 6;
    return `<text x="${(100 + 71 * Math.sin(a)).toFixed(1)}" y="${(106.5 - 71 * Math.cos(a)).toFixed(1)}">${i || 12}</text>`;
  }).join("");
  const dial = make("div", "dial");
  dial.innerHTML = `<svg viewBox="0 0 200 200" aria-hidden="true"><path class="wood" d="M62 4h76l58 58v76l-58 58H62L4 138V62z"/><path class="plate" d="M68 18h64l50 50v64l-50 50H68L18 132V68z"/>${marks}<path class="hand" d="m94 104 2-52 4-8 4 8 2 52z"/><path class="hand" d="m96 106 2-76 2-6 2 6 2 76z"/><circle cx="100" cy="100" r="6"/></svg>`;
  const [short, long] = dial.querySelectorAll<SVGPathElement>(".hand");
  const show = () => {
    short!.setAttribute("transform", `rotate(${minutes / 2} 100 100)`);
    long!.setAttribute("transform", `rotate(${minutes * 6} 100 100)`);
    moved(minutes);
  };
  const turn = (by: number) => {
    if (over) return;
    minutes = wrap(minutes + by, 720);
    still = 0;
    show();
  };
  const pair = (words: string, by: number) => {
    const back = make("button", "", "−"), on = make("button", "", "+");
    back.setAttribute("aria-label", `${words}: atrás`);
    on.setAttribute("aria-label", `${words}: adelante`);
    back.addEventListener("click", () => turn(-by));
    on.addEventListener("click", () => turn(by));
    return make("div", "turns", back, make("span", "", words), on);
  };
  root.append(dial, make("div", "beside", make("div", "scrap", ...note.map((line) => make("p", "", line))), pair(hour, 60), pair(minute, STEP)));
  show();
  return {
    title: TEXT.cuckoo.title,
    help: TEXT.cuckoo.help,
    root,
    step: (aside, down) => turn(down ? -down * 60 : aside * STEP),
    update(dt) {
      if (over || minutes !== CURFEW || (still += dt) < REST) return;
      over = true;
      right();
    },
  };
}

/** Four wheels of brass. */
export function lock(clicked: () => void, right: () => void): Face {
  const REST = 0.35, digits = [0, 0, 0, 0];
  let at = 0, still = 0, over = false;
  const wheels = digits.map((_, i) => {
    const up = make("button", "", "▲"), down = make("button", "", "▼");
    up.setAttribute("aria-label", `Rueda ${i + 1}: subir`);
    down.setAttribute("aria-label", `Rueda ${i + 1}: bajar`);
    up.addEventListener("click", () => ((at = i), turn(1)));
    down.addEventListener("click", () => ((at = i), turn(-1)));
    return make("div", "wheel", up, make("b", "", "0"), down);
  });
  const show = () => wheels.forEach((wheel, i) => {
    wheel.classList.toggle("at", i === at);
    wheel.children[1]!.textContent = String(digits[i]);
  });
  const turn = (by: number) => {
    if (over) return;
    digits[at] = wrap(digits[at]! + by, 10);
    still = 0;
    clicked();
    show();
  };
  show();
  return {
    title: TEXT.flat.title,
    help: TEXT.flat.help,
    root: make("div", "lock", make("div", "shackle"), make("div", "wheels", ...wheels)),
    step(aside, down) {
      if (down) return turn(-down);
      at = wrap(at + aside, 4);
      show();
    },
    update(dt) {
      if (over || digits.join("") !== LOCK || (still += dt) < REST) return;
      over = true;
      right();
    },
  };
}
