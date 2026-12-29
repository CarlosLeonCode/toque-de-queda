import type { Disc, Lattice, Point } from "./routes";

interface Errand {
  who: object;
  from: Point;
  to: Point;
  avoid: Disc | null;
  done: (path: Point[]) => void;
}

/** Looks for ways one after the other, a little in every frame. */
export class Errands {
  private readonly queue: Errand[] = [];
  private search: Generator<void, Point[] | null> | null = null;

  constructor(private readonly lattice: Lattice) {}

  /** Whoever asks again before the answer gets only the last one. */
  ask(errand: Errand): void {
    const at = this.queue.findIndex(({ who }, i) => who === errand.who && (i > 0 || !this.search));
    if (at >= 0) this.queue[at] = errand;
    else this.queue.push(errand);
  }

  /** What stands in the way has moved. */
  renew(): void {
    this.lattice.forget();
  }

  clear(): void {
    this.queue.length = 0;
    this.search = null;
  }

  /** @param ms how long it may take in this frame */
  work(ms: number): void {
    const until = performance.now() + ms;
    while (this.queue.length) {
      const { from, to, avoid, done } = this.queue[0]!;
      this.search ??= this.lattice.search(from, to, true, avoid);
      for (let step = this.search.next(); ; step = this.search.next()) {
        if (step.done) {
          this.search = null;
          this.queue.shift();
          done(step.value ?? []);
          break;
        }
        if (performance.now() > until) return;
      }
      if (performance.now() > until) return;
    }
  }
}
