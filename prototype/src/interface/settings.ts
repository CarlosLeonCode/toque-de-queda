/** What the player chooses in the options. It is no part of his game: it stays when
 *  that is erased. */
export interface Options {
  /** From 0 to 100. */
  volume: number;
  /** Per cent of the usual speed of the mouse. */
  look: number;
  /** Frames per second in the corner. */
  frames: boolean;
  /** The whole screen is for the game. */
  whole: boolean;
}

const KEY = "zompol-opciones";
const USUAL: Options = { volume: 100, look: 100, frames: false, whole: false };

const within = (value: unknown, low: number, high: number, usual: number) => (typeof value === "number" && Number.isFinite(value) ? Math.min(high, Math.max(low, value)) : usual);

function recall(): Options {
  try {
    const { volume, look, frames, whole } = JSON.parse(localStorage.getItem(KEY) ?? "{}") as Partial<Record<keyof Options, unknown>>;
    return { volume: within(volume, 0, 100, USUAL.volume), look: within(look, 20, 200, USUAL.look), frames: frames === true, whole: whole === true };
  } catch {
    return { ...USUAL };
  }
}

export class Settings {
  readonly now: Readonly<Options> = recall();
  private readonly listeners: ((now: Readonly<Options>) => void)[] = [];

  set(some: Partial<Options>): void {
    Object.assign(this.now, some);
    try {
      localStorage.setItem(KEY, JSON.stringify(this.now));
    } catch {
      // Then they last one visit, like the game.
    }
    for (const listener of this.listeners) listener(this.now);
  }

  /** Told at once, and after every change. */
  follow(listener: (now: Readonly<Options>) => void): void {
    this.listeners.push(listener);
    listener(this.now);
  }
}
