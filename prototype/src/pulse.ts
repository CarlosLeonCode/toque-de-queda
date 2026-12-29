import type { Horde } from "./horde";
import type { Player } from "./player";
import type { Held, Sound } from "./sound";

/** Metres from which somebody after him is felt, and how loud his heart gets for
 *  that and for each wound past the first. */
const FELT = 14, LOUD = { chase: 0.7, wound: 0.35 };

/** His own heart: when somebody is after him, or when one more wound would be the last. */
export class Pulse {
  private beat: Held | null = null;
  private wait = 0;

  constructor(private readonly parts: { sound: Sound; horde: Horde; player: Player; wounds: { count: number } }) {}

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    if ((this.wait -= dt) > 0) return;
    this.wait = 0.25;
    const { sound, horde, player: { position: { x, z } }, wounds } = this.parts;
    let near = Infinity;
    for (const { keen, position } of horde.present) if (keen) near = Math.min(near, Math.hypot(position.x - x, position.z - z));
    const loud = Math.max(LOUD.chase * Math.max(0, 1 - near / FELT), LOUD.wound * Math.max(0, wounds.count - 1));
    if (!loud && !this.beat) return;
    this.beat ??= sound.hold("latido");
    this.beat?.level(loud, loud ? 1 : 3);
  }
}
