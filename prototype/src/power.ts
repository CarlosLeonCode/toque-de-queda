/** What is left of the mains since the outbreak. */

const spot = (n: number, lamp: number) => {
  const wave = Math.sin(n * 127.1 + lamp * 311.7) * 43758.5453;
  return wave - Math.floor(wave);
};

/** Wanders smoothly between 0 and 1, changing its mind once per unit of time. */
function wander(time: number, lamp: number): number {
  const n = Math.floor(time), f = time - n;
  return spot(n, lamp) + (spot(n + 1, lamp) - spot(n, lamp)) * f * f * (3 - 2 * f);
}

const between = (x: number, from: number, to: number) => {
  const t = Math.min(1, Math.max(0, (x - from) / (to - from)));
  return t * t * (3 - 2 * t);
};

/** How much light a lamp gives at a moment, from 0 to 1. It holds, falters and
 *  goes out for a while, every lamp in its own time. On purpose it changes about
 *  twice a second at most: faster flashes can harm people with epilepsy.
 *  @param dead how readily it goes out, from 0 to 1 */
export function faltering(time: number, lamp: number, dead: number): number {
  const mains = wander(time * 0.17 + lamp * 7.3, lamp);
  if (mains < dead) return 0.02 + 0.1 * between(wander(time * 0.9, lamp + 60), 0.8, 0.95);
  const steady = between(mains, dead + 0.1, dead + 0.3);
  const weak = 0.15 + 0.85 * between(wander(time * 2.2, lamp + 30), 0.25, 0.6);
  return weak + (0.94 + 0.06 * wander(time * 1.3, lamp + 90) - weak) * steady;
}
