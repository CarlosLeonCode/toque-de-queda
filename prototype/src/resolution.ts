/** Keeps the frame rate by trading pixels: drops quickly when frames run late,
 *  climbs back one careful step at a time. Where fewer pixels buy no speed, as
 *  in some embedded browsers, it gives the sharp picture back. */
export class Resolution {
  private spent = 0;
  private frames = 0;
  private calm = 0;
  private wait = 6;
  /** Frame time before the first drop, to tell whether dropping helped. */
  private before = 0;
  private atWorst = 0;
  private hold = 0;

  constructor(
    private readonly best: number,
    private readonly apply: (ratio: number) => void,
    private readonly worst = Math.min(0.75, best),
    public ratio = best,
  ) {}

  /** Whether frames run late: it is trading pixels, or found out that this does not help. */
  get hurried(): boolean {
    return this.ratio < this.best || this.hold > 0;
  }

  /** Seconds since the previous frame. */
  frame(seconds: number): void {
    if (seconds > 0.25) return; // the tab was away, or something was loading
    this.spent += seconds;
    this.frames++;
    if (this.spent < 0.75) return;
    const mean = this.spent / this.frames;
    this.spent = this.frames = 0;
    this.hold = Math.max(0, this.hold - 0.75);

    if (this.before && this.ratio <= this.worst && ++this.atWorst === 2) {
      const helped = mean < this.before * 0.9;
      this.before = 0;
      if (!helped) {
        this.hold = 120;
        this.calm = 0;
        this.set(this.best);
        return;
      }
    }

    if (mean > 1 / 52 && this.ratio > this.worst && !this.hold) {
      if (this.ratio === this.best) {
        this.before = mean;
        this.atWorst = 0;
      }
      // A step up that did not hold makes the next attempt wait longer.
      if (this.calm < 3) this.wait = Math.min(120, this.wait * 2);
      this.calm = 0;
      this.set(this.ratio * Math.max(0.7, Math.sqrt(1 / 60 / mean)));
    } else if (mean < 1 / 57 && this.ratio < this.best) {
      this.calm += 0.75;
      if (this.calm < this.wait) return;
      this.calm = 0;
      this.set(this.ratio * 1.12);
    } else this.calm += 0.75;
  }

  private set(ratio: number): void {
    this.ratio = Math.min(this.best, Math.max(this.worst, ratio));
    this.apply(this.ratio);
  }
}
