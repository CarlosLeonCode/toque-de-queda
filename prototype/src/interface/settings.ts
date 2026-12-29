/** What the player chooses in the options. It is no part of his game: it stays when
 *  that is erased. */
export interface Options {
  /** From 0 to 100. */
  volume: number;
  /** Ambient beds, wind, distant city noises. From 0 to 100. */
  ambient: number;
  /** Footsteps, doors, weapons, vehicles, birds. From 0 to 100. */
  effects: number;
  /** Infected cries and chases. From 0 to 100. */
  infected: number;
  /** Portable radio and cassettes. From 0 to 100. */
  music: number;
  /** Per cent of the usual speed of the mouse. */
  look: number;
  /** Frames per second in the corner. */
  frames: boolean;
  /** The whole screen is for the game. */
  whole: boolean;
  /** His visits and minutes count, without his name (stats.ts). */
  stats: boolean;
}

const KEY = "zompol-opciones";

/** Whether his browser asks every site not to follow him. */
function refuses(): boolean {
  const { globalPrivacyControl, doNotTrack } = navigator as Navigator & { globalPrivacyControl?: boolean };
  return globalPrivacyControl === true || doNotTrack === "1";
}

const USUAL: Options = { volume: 100, ambient: 100, effects: 100, infected: 100, music: 100, look: 100, frames: false, whole: false, stats: true };

const within = (value: unknown, low: number, high: number, usual: number) => (typeof value === "number" && Number.isFinite(value) ? Math.min(high, Math.max(low, value)) : usual);

function recall(): Options {
  try {
    const saved = JSON.parse(localStorage.getItem(KEY) ?? "{}") as Partial<Record<keyof Options, unknown>>;
    return {
      volume: within(saved.volume, 0, 100, USUAL.volume),
      ambient: within(saved.ambient, 0, 100, USUAL.ambient),
      effects: within(saved.effects, 0, 100, USUAL.effects),
      infected: within(saved.infected, 0, 100, USUAL.infected),
      music: within(saved.music, 0, 100, USUAL.music),
      look: within(saved.look, 20, 200, USUAL.look),
      frames: saved.frames === true,
      whole: saved.whole === true,
      stats: typeof saved.stats === "boolean" ? saved.stats : !refuses(),
    };
  } catch {
    return { ...USUAL, stats: !refuses() };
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
