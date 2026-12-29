import * as THREE from "three";
import { along, type Gun, type Loose, type Step, STEPS } from "./guns";

const { clamp, damp } = THREE.MathUtils;
const each = (): Record<Step, number> => Object.fromEntries(STEPS.map((step) => [step, 0])) as Record<Step, number>;
/** Seconds from one clip to the next, and of bringing the gun down again. */
const BLEND = 0.1, LOWER = 0.3;
/** Seconds of the clips in which he only holds it: any will do, they go round. */
const ROUND = 6;

/** What his hands do with a gun. Like the blows it only keeps the time: his body
 *  and the arms that he sees play it. */
export class Drill {
  gun: Gun | null = null;
  step: Step = "lista";
  readonly share = each();
  readonly time = each();
  /** From 0 at rest to 1 before his eyes. */
  aimed = 0;
  aiming = false;
  /** Where he turns while he aims, or null. */
  aim: THREE.Vector3 | null = null;
  /** From 0 to 1, how much his left hand is busy with it. */
  loading = 0;
  /** Seconds that the flash of a shot still lasts. */
  flash = 0;
  /** Steps of the cylinder, and whether there is a second shell to put in. */
  turns = 0;
  second = true;

  begin(step: Step): void {
    this.step = step;
    this.time[step] = 0;
  }

  /** Another gun, or none: nothing is left of what he was doing. */
  take(gun: Gun | null): void {
    this.gun = gun;
    this.step = "lista";
    this.aimed = this.loading = this.flash = 0;
    this.aiming = false;
    this.aim = null;
    for (const step of STEPS) this.share[step] = step === "lista" ? 1 : 0;
  }

  /** Whether he is loading it. */
  get busy(): boolean {
    return this.step !== "lista" && this.step !== "dispara" && this.step !== "corre";
  }

  /** Whether the clip is at its end. */
  get over(): boolean {
    return this.time[this.step] >= (this.gun?.steps[this.step]?.seconds ?? 0);
  }

  /** Whether a moment of the step came in the last so many seconds. */
  passes(moment: number | undefined, dt: number): boolean {
    const now = this.time[this.step];
    return moment !== undefined && now >= moment && now - dt < moment;
  }

  /** How far a part of it is open. */
  open(part: string): number {
    const line = this.gun?.steps[this.step]?.parts?.[part];
    return (line ? along(line, this.time[this.step]) : 0) + (part === "revolver_cylinder" ? this.turns * 60 : 0);
  }

  /** Whether its own magazine is out of sight, on the ground or in his hand. */
  get empty(): boolean {
    const { drop, meets } = this.when, now = this.time[this.step];
    return drop !== undefined && now >= drop && now < meets!;
  }

  /** What is in his left fingers. */
  get fingers(): Loose | null {
    const { take, in: goes, in2, meets } = this.when, now = this.time[this.step];
    return take !== undefined && now >= take && now < (meets ?? (this.second && in2 ? in2 : goes!)) ? this.gun!.brings : null;
  }

  /** How closed the left hand that he sees is. */
  get shut(): number {
    const line = this.gun?.steps[this.step]?.shuts;
    return line ? along(line, this.time[this.step]) : this.gun?.both ? 0.8 : 0.35;
  }

  private get when() {
    return this.gun?.steps[this.step]?.when ?? NOTHING;
  }

  update(dt: number): void {
    const { gun, share, time, step } = this;
    if (!gun) return;
    this.aimed = clamp(this.aimed + (this.aiming ? dt / gun.raise : -dt / LOWER), 0, 1);
    this.loading = damp(this.loading, this.busy ? 1 : 0, 12, dt);
    this.flash = Math.max(0, this.flash - dt);
    if (step !== "lista") time[step] += dt;
    time.lista = time.apunta = (time.lista + dt) % ROUND;
    const up = THREE.MathUtils.smoothstep(this.aimed, 0, 1);
    let sum = 0;
    for (const name of STEPS) {
      const goal = name === "apunta" ? (step === "lista" ? up : 0) : name === "lista" ? (step === "lista" ? 1 - up : 0) : name === step ? 1 : 0;
      // A shot begins at once.
      share[name] = step === "dispara" ? goal : share[name] + clamp(goal - share[name], -dt / BLEND, dt / BLEND);
      sum += share[name];
    }
    if (sum) for (const name of STEPS) share[name] /= sum;
  }
}

const NOTHING: Partial<Record<"take" | "in" | "in2" | "drop" | "meets", number>> = {};
