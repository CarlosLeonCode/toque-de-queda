import * as THREE from "three";
import type { Horde } from "../horde";
import type { Sound } from "../sound";

/** How she is behind her door: quiet, walking up and down, or knocking. */
export type Unrest = 0 | 1 | 2;

/** Seconds between two times that she is heard, from and to. */
const EVERY: Record<1 | 2, [number, number]> = { 1: [7, 13], 2: [9, 17] };
/** Seconds from one step or blow to the next, and how many there are. */
const WALK = { gap: 0.56, least: 4, more: 4, level: 0.5, wide: 1.1 };
const KNOCK = { gap: 0.42, least: 2, more: 2, level: 0.85 };
/** Through a door: what is left of the sound, in hertz, and how deep it is. */
const MUFFLED = { walk: 1100, knock: 700, pitch: 0.62 };
/** Lucía is only heard: the room stays closed. */
export class Lucia {
  private next = 4;
  /** Seconds until each sound that is on its way. */
  private readonly coming: { due: number; play(): void }[] = [];
  private readonly at = new THREE.Vector3();

  constructor(
    /** The middle of her door, or of what she is in. */
    readonly door: THREE.Vector3,
    private readonly sound: Sound,
    private readonly horde: Horde,
    /** How far her knocks are heard outside, in metres, and from where on. */
    private readonly outside: () => { reach: number; x: number; z: number } | null,
  ) {}

  update(dt: number, unrest: Unrest): void {
    for (let i = this.coming.length - 1; i >= 0; i--) {
      const one = this.coming[i]!;
      if ((one.due -= dt) > 0) continue;
      this.coming.splice(i, 1);
      one.play();
    }
    if (!unrest) return void (this.next = Math.min(this.next, 3));
    if ((this.next -= dt) > 0) return;
    const [least, most] = EVERY[unrest];
    this.next = least + Math.random() * (most - least);
    if (unrest === 1) return this.walk();
    this.knock();
    const outside = this.outside();
    if (outside) this.horde.alarm(outside.reach, outside);
  }

  /** She stops at once. */
  hush(): void {
    this.coming.length = 0;
    this.next = 3;
  }

  /** Up and down the room, a little away from the door. */
  walk(): void {
    const count = WALK.least + Math.floor(Math.random() * WALK.more), way = Math.random() < 0.5 ? -1 : 1;
    for (let i = 0; i < count; i++) this.coming.push({ due: i * WALK.gap, play: () => {
      const { x, y, z } = this.door;
      this.at.set(x + way * WALK.wide * (1 - (2 * i) / Math.max(1, count - 1)), y - 1, z - 0.7);
      this.sound.play(`paso_wood_${Math.floor(Math.random() * 8)}`, WALK.level, this.at, { reference: 1.8, bright: MUFFLED.walk, pitch: 1.12 });
    } });
  }

  /** @param strength from 0 to 1 */
  knock(count = KNOCK.least + Math.floor(Math.random() * KNOCK.more), strength = 1): void {
    for (let i = 0; i < count; i++) this.coming.push({ due: i * KNOCK.gap * (0.9 + Math.random() * 0.2), play: () => this.sound.play(`arma_golpe_${Math.floor(Math.random() * 6)}`, KNOCK.level * strength, this.door, { reference: 2.4, bright: MUFFLED.knock, pitch: MUFFLED.pitch }) });
  }
}
