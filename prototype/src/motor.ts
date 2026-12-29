import type * as THREE from "three";
import type { Road } from "./sound";

interface Recorded {
  loops: readonly string[];
  /** Firings per second standing still, where the slowest recording is faster than that. */
  idle?: number;
  top: number;
  level: number;
  reference: number;
  /** What one hears when it is switched on and off, and the pitch of its horn. */
  start: Road;
  stop?: Road;
  horn: number;
}
/** Recordings of an engine at steady speeds, from slow to fast, and how far it goes
 *  up, in firings per second. The files come from tools/sonidos.py (MOTORS). */
export const MOTORS = {
  moto: { loops: ["moto_quieta", "moto_media", "moto_alta"], top: 112, level: 0.8, reference: 4, start: "moto_arranca", horn: 1.2 },
  chica: { loops: ["chica_media"], idle: 21, top: 104, level: 0.8, reference: 4, start: "chica_arranca", horn: 1.25 },
  carro: { loops: ["carro_quieto"], top: 118, level: 0.8, reference: 5, start: "carro_arranca", stop: "carro_apaga", horn: 1 },
  camioneta: { loops: ["camioneta_quieta"], top: 116, level: 0.8, reference: 5, start: "carro_arranca", stop: "carro_apaga", horn: 0.95 },
  buseta: { loops: ["buseta_quieta"], top: 100, level: 0.8, reference: 6, start: "diesel_arranca", stop: "diesel_apaga", horn: 0.85 },
  bus: { loops: ["bus_quieto"], top: 92, level: 0.8, reference: 7, start: "diesel_arranca", stop: "diesel_apaga", horn: 0.72 },
} as const satisfies Record<string, Recorded>;
export type MotorKind = keyof typeof MOTORS;
export type MotorLoop = (typeof MOTORS)[MotorKind]["loops"][number];

/** How the engine of one model differs from the recording that it is made of. */
interface Character {
  motor: MotorKind;
  /** A small engine turns faster for the same speed: times the recording's pitch. */
  tune: number;
  /** Decibels under 200 hertz, where a big engine is, and over 2500, where a small one is. */
  body: number;
  edge: number;
  /** Times the level of its kind. */
  loud: number;
}
/** One engine for each model, from the smallest to the biggest. Bicycles have none. */
export const ENGINES = {
  moto: { motor: "chica", tune: 1, body: 0, edge: 0, loud: 0.62 }, // 125 cc
  moto_domicilios: { motor: "chica", tune: 1.14, body: -4, edge: 2, loud: 0.58 }, // 110 cc
  moto_negra: { motor: "moto", tune: 1.18, body: -5, edge: 1, loud: 0.72 }, // 150 cc
  moto_ns: { motor: "moto", tune: 0.92, body: 5, edge: 0, loud: 1 }, // 200 cc
  compacto: { motor: "carro", tune: 1.2, body: -7, edge: 3, loud: 0.72 }, // 1.0
  taxi: { motor: "carro", tune: 1.1, body: -3, edge: 4, loud: 0.85 }, // 1.2, worn out
  sedan: { motor: "carro", tune: 0.98, body: 1, edge: -1, loud: 0.85 }, // 1.6
  camioneta: { motor: "camioneta", tune: 0.9, body: 3, edge: 0, loud: 1.1 }, // 2.8
  buseta_azul: { motor: "buseta", tune: 1, body: 1, edge: 0, loud: 1.1 }, // diesel, 4 litres
  bus_azul: { motor: "bus", tune: 1, body: 2, edge: 0, loud: 1.2 }, // diesel, 7 litres
  bus_articulado: { motor: "bus", tune: 0.82, body: 5, edge: -2, loud: 1.3 }, // diesel, 12 litres
} as const satisfies Record<string, Character>;
export type EngineName = keyof typeof ENGINES;
export interface Steady {
  buffer: AudioBuffer;
  seconds: number;
  /** Firings per second in the recording. */
  pitch: number;
}

/** An engine that runs. Made by Sound.motor(); silent until run() is called. */
export class Motor {
  private readonly character: Character;
  private voices: { source: AudioBufferSourceNode; gain: GainNode; pitch: number }[] = [];
  private readonly out: GainNode;
  private readonly bright: BiquadFilterNode;
  private readonly place: PannerNode;
  private on = false;

  /** @param into where the loops start in their files */
  constructor(private readonly context: AudioContext, name: EngineName, steady: readonly Steady[], end: AudioNode, into: number) {
    const { motor, body, edge } = (this.character = ENGINES[name]);
    this.out = new GainNode(context, { gain: 0 });
    const low = new BiquadFilterNode(context, { type: "lowshelf", frequency: 200, gain: body });
    const high = new BiquadFilterNode(context, { type: "highshelf", frequency: 2500, gain: edge });
    this.bright = new BiquadFilterNode(context, { type: "lowpass", frequency: 2000, Q: 0.4 });
    this.place = new PannerNode(context, { panningModel: "equalpower", distanceModel: "inverse", refDistance: MOTORS[motor].reference });
    this.bright.connect(low).connect(high).connect(this.out).connect(this.place).connect(end);
    for (const { buffer, seconds, pitch } of steady) {
      const source = new AudioBufferSourceNode(context, { buffer, loop: true, loopStart: into, loopEnd: into + seconds });
      const gain = new GainNode(context, { gain: 0 });
      source.connect(gain).connect(this.bright);
      source.start(0, into);
      this.voices.push({ source, gain, pitch });
    }
  }

  /** Called in every frame while it is on.
   *  @param turns from 0, idling, to 1, as fast as it goes
   *  @param load how hard it pulls, from 0 to 1 */
  run(turns: number, load: number, at: THREE.Vector3): void {
    const { motor, tune, loud } = this.character, recorded: Recorded = MOTORS[motor], now = this.context.currentTime;
    const { top, level, idle = this.voices[0]!.pitch } = recorded;
    const pitch = idle * (top / idle) ** Math.min(1, Math.max(0, turns));
    // Each recording is heard near its own speed; the first and the last beyond it too.
    const near = this.voices.map((voice, i) => {
      const away = Math.log2(pitch / voice.pitch);
      if ((i === 0 && away < 0) || (i === this.voices.length - 1 && away > 0)) return 1;
      return Math.max(0, 1 - Math.abs(away) / 0.9);
    });
    const all = Math.hypot(...near) || 1;
    this.voices.forEach(({ source, gain, pitch: own }, i) => {
      source.playbackRate.setTargetAtTime((pitch / own) * tune, now, 0.04);
      gain.gain.setTargetAtTime(near[i]! / all, now, 0.05);
    });
    this.bright.frequency.setTargetAtTime(1800 + 3500 * turns + 6000 * load, now, 0.06);
    this.out.gain.setTargetAtTime(level * loud * (0.55 + 0.2 * turns + 0.25 * load), now, this.on ? 0.06 : 0.15);
    this.place.positionX.setTargetAtTime(at.x, now, 0.02);
    this.place.positionY.setTargetAtTime(at.y, now, 0.02);
    this.place.positionZ.setTargetAtTime(at.z, now, 0.02);
    this.on = true;
  }

  /** It dies away; run() brings it back. */
  stop(): void {
    this.on = false;
    this.out.gain.setTargetAtTime(0, this.context.currentTime, 0.12);
  }

  /** For good, when its vehicle leaves the level. */
  dispose(): void {
    for (const { source } of this.voices) source.stop();
    this.voices = [];
    this.place.disconnect();
  }
}
