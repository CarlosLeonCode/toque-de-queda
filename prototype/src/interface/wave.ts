/** Metres at which a noise fills the picture: a shot. */
const LOUDEST = 40;
/** Seconds between two bars, and what is left of a noise from one to the next. */
const EVERY = 0.06, FADES = 0.62;
/** Pixels of the drawing, twice what is shown, and of a bar and its gap. */
const WIDE = 372, HIGH = 44, STEP = 8, BAR = 4;
/** Less than this is silence. */
const QUIET = 0.03;
const COLOUR = "217 160 78";

/** How far his noises are heard, as a wave that runs off to the right. It is only
 *  drawn while there is something in it. */
export class Wave {
  private readonly pen: CanvasRenderingContext2D;
  private readonly bars: number[] = Array.from({ length: Math.floor(WIDE / STEP) }, () => 0);
  private readonly still = matchMedia("(prefers-reduced-motion: reduce)");
  private level = 0;
  private wait = 0;
  private flat = false;

  constructor(canvas: HTMLCanvasElement) {
    Object.assign(canvas, { width: WIDE, height: HIGH });
    this.pen = canvas.getContext("2d")!;
    this.draw();
  }

  /** @param reach metres at which it is heard */
  hear(reach: number): void {
    this.level = Math.max(this.level, Math.min(1, Math.sqrt(reach / LOUDEST)));
  }

  update(dt: number): void {
    if (!dt || (this.wait -= dt) > 0) return;
    this.wait = EVERY;
    const { bars, level } = this;
    this.level = level < QUIET ? 0 : level * FADES;
    // Without movement it only grows and shrinks where it is.
    if (this.still.matches) bars.forEach((_, i) => (bars[i] = i < 12 ? level * (1 - i / 14) : 0));
    else {
      bars.pop();
      bars.unshift(level * (0.65 + 0.35 * Math.random()));
    }
    const flat = bars.every((bar) => bar < QUIET);
    if (!flat || !this.flat) this.draw();
    this.flat = flat;
  }

  private draw(): void {
    const { pen, bars } = this, middle = HIGH / 2;
    pen.clearRect(0, 0, WIDE, HIGH);
    pen.fillStyle = `rgb(${COLOUR} / 0.4)`;
    pen.fillRect(0, middle - 1, WIDE, 2);
    bars.forEach((bar, i) => {
      if (bar < QUIET) return;
      const high = Math.max(4, bar * HIGH);
      pen.fillStyle = `rgb(${COLOUR} / ${(1 - (0.75 * i) / bars.length).toFixed(2)})`;
      pen.fillRect(i * STEP, middle - high / 2, BAR, high);
    });
  }
}
