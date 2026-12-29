import type { Blows } from "../blows";
import type { Player } from "../player";

/** By days without food: seconds that he can run, seconds until he has all his
 *  breath again, how fast it comes back after a blow, and how much he trembles. */
const HUNGER = [
  { run: 40, back: 11, blow: 1, shake: 0 },
  { run: 40, back: 22, blow: 0.5, shake: 0 },
  { run: 20, back: 22, blow: 0.5, shake: 1 },
] as const;
/** He runs again with so much of it, and pants visibly below that. */
const AGAIN = 0.22, PANTS = 0.55;
/** Seconds that he stands still before it starts to come back. */
const AFTER = 0.5;

/** What hunger does to the father: no bar shows it, only his breath, how far he
 *  runs, and his hands. */
export class Strain {
  /** From 1, rested, to 0. */
  private wind = 1;
  private rest = 0;
  private time = 0;

  constructor(
    private readonly player: Player,
    private readonly fight: { blows: Blows; recovery: number; pant: number },
  ) {}

  /** What he has left of his breath, from 0 to 1. */
  get left(): number {
    return this.wind;
  }

  /** A night's sleep. */
  renew(): void {
    this.wind = 1;
    this.player.winded = false;
  }

  /** @param days without food */
  update(dt: number, days: number): void {
    const { player, fight } = this, { run, back, blow, shake } = HUNGER[Math.min(days, HUNGER.length - 1)]!;
    if (player.running && player.speed > 1) {
      this.wind = Math.max(0, this.wind - dt / run);
      this.rest = AFTER;
      if (!this.wind) player.winded = true;
    } else if ((this.rest -= dt) <= 0) this.wind = Math.min(1, this.wind + dt / back);
    if (this.wind > AGAIN) player.winded = false;
    fight.recovery = blow;
    fight.pant = Math.max(0, 1 - this.wind / PANTS);
    // Two tremors that never meet, with pauses in between.
    this.time += dt;
    const { time } = this;
    fight.blows.shake = shake * (0.55 + 0.45 * Math.sin(time * 1.7)) * (0.6 * Math.sin(time * 47) + 0.4 * Math.sin(time * 61));
  }
}
