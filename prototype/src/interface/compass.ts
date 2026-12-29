/** Where the north is in every level: degrees, clockwise from it, of what one looks
 *  at along -z. In La Candelaria that is the east, with Monserrate; Hayuelos and the
 *  airport have x to the south-east; the cemetery has it at 145 degrees, along Calle
 *  26; the plan of the institute has the south-west above. */
const AHEAD: Record<string, number> = { street: 90, tower: 90, centro: 0, centro_oeste: 0, ayuelos: 45, aeropuerto: 45, cementerio: 55, instituto: 235, monserrate: 0 };

const turn = 180 / Math.PI;
/** From 0 to 360. */
const round = (degrees: number) => ((degrees % 360) + 360) % 360;

/** What he looks at, in degrees clockwise from the north. */
export const heading = (level: string, yaw: number): number => round((AHEAD[level] ?? 0) - yaw * turn);
/** The same for whatever lies so many metres from him. */
export const bearing = (level: string, dx: number, dz: number): number => heading(level, Math.atan2(-dx, -dz));

const NAMES: Record<number, string> = { 0: "N", 90: "E", 180: "S", 270: "O" };
/** Degrees between two marks, ems of a degree, how far aside a goal can be, and how
 *  much larger the letters are than the strip (`.strip b` in the css): their own ems. */
const MARK = 15, EM = 8.06 / 90, ASIDE = 12.3, LETTERS = 1.2;
/** Ems from the middle from where on its name goes on the other side. */
const FLIPS = 6;

/** The strip that turns with the view, and the goal over it. */
export class Compass {
  private at = NaN;
  private to = NaN;
  private name = "";
  private readonly strip: HTMLElement;
  private readonly goal: HTMLElement;
  private readonly words: HTMLElement;

  constructor(root: HTMLElement) {
    this.strip = root.querySelector(".strip i")!;
    this.goal = root.querySelector(".goal")!;
    this.words = this.goal.querySelector("span")!;
    for (let degrees = -180; degrees <= 540; degrees += MARK) {
      const mark = document.createElement("b");
      mark.textContent = NAMES[round(degrees)] ?? "";
      mark.style.left = `${(degrees * EM) / LETTERS}em`;
      this.strip.append(mark);
    }
  }

  /** @param at what he looks at @param to where the goal is, or null */
  turn(at: number, to: number | null): void {
    if (Math.abs(at - this.at) < 0.1 && (to === null || Math.abs(to - this.to) < 0.2)) return;
    this.at = at;
    this.strip.style.transform = `translateX(${(-at * EM).toFixed(3)}em)`;
    if (to === null) return;
    this.to = to;
    const aside = Math.max(-ASIDE, Math.min(ASIDE, (round(to - at + 180) - 180) * EM));
    this.goal.style.transform = `translateX(${aside.toFixed(3)}em)`;
    this.goal.classList.toggle("left", aside > FLIPS);
  }

  /** What it is called, or null for none, and how far it is. */
  call(name: string | null, far: string): void {
    const words = name === null ? "" : `${name} ${far}`;
    if (words === this.name) return;
    if (!this.name || !name) this.to = NaN;
    this.name = words;
    this.goal.hidden = name === null;
    this.words.firstChild!.textContent = name ?? "";
    this.words.lastElementChild!.textContent = far;
  }
}
