import * as THREE from "three";
import { ask } from "./files";
import { ENGINES, MOTORS, Motor, type EngineName, type MotorLoop, type Steady } from "./motor";
import type { Pace } from "./noises";

/** What is heard, in the game and in the test map: a recording of Bogotá while the
 *  city lives, wind afterwards, steps and doors. Its files come from tools/sonidos.py. */

const base = `${import.meta.env.BASE_URL}sonido/`;

/** What is heard and whose it is. The credit is shown while it plays. */
const BEDS = {
  plaza: { title: "Plaza de Bolívar", by: "freeaudiolab · CC BY-NC 4.0" },
  chapinero: { title: "Calle de Chapinero", by: "Jorge Mario Díaz, proyectosonidosias · CC BY 3.0" },
  voces: { title: "Voces en plazas de mercado de Bogotá y Cali", by: "PaisajesSonorosUrbanos · CC BY-NC 4.0" },
  flores: { title: "Pasillo de flores, plaza de mercado", by: "PaisajesSonorosUrbanos · CC BY-NC 4.0" },
  viento: { title: "Viento, una alarma lejana y una persiana suelta", by: "viento y alarma hechos por nosotros, persiana de khenshom · CC0" },
} as const;
export type Bed = keyof typeof BEDS;
export type Floor = "street" | "inside" | "wood" | "metal";

const DOORS = ["puerta_abre_0", "puerta_abre_1", "puerta_abre_2", "puerta_cierra_0", "puerta_cierra_1", "puerta_cierra_2"] as const;
const SHOTS = [...DOORS, "porton_abre", "porton_cierra", "mueble_abre", "mueble_cierra", "carro_abre", "carro_cierra", "bus_abre", "bus_cierra", "cae", "salta", "alarma", "persiana", "persiana_mueve", "cucu", "timbre", "risa_0", "risa_1", "tos", "quejido", "campana", "vidrio",
  "ladra_0", "ladra_1", "trueno", "cruje_0", "cruje_1", "cruje_2", "cruje_3", "moto_arranca", "carro_arranca", "carro_apaga", "frena", "choca", "bocina", "chica_arranca", "diesel_arranca", "diesel_apaga", "bici_pedales", "bici_pinon", "palomas", "arma_vacia", "cinta"] as const;
/** What the infected do, how loud each is, and from how many metres on it fades. */
const CRIES = { vaga: [0.4, 1.6], sospecha: [0.65, 2.4], persigue: [0.8, 3], agarra: [0.9, 2], empujado: [0.75, 2.4], cae: [0.85, 2] } as const;
export type Cry = keyof typeof CRIES;
/** The same for weapons: how loud, and from how many metres on it fades. */
const FIGHT = {
  sarten: [0.8, 3], golpe: [0.7, 2], aire: [0.3, 1.2], revolver: [0.9, 9], pistola: [0.85, 9], escopeta: [1, 12], escopeta_doble: [1, 12],
  bombeo: [0.55, 1.6], cartucho: [0.5, 1.4], recarga: [0.55, 1.4],
} as const;
export type Clash = keyof typeof FIGHT;
/** What a vehicle does once: how loud, and from how many metres on it fades. */
const ROAD = { moto_arranca: [0.6, 4], carro_arranca: [0.6, 4], carro_apaga: [0.5, 3], frena: [0.45, 5], choca: [0.95, 8], bocina: [0.8, 12],
  chica_arranca: [0.5, 3.5], diesel_arranca: [0.7, 6], diesel_apaga: [0.55, 4], bici_pedales: [0.35, 1.5], bici_pinon: [0.35, 1.5] } as const;
export type Road = keyof typeof ROAD;
/** What goes on for as long as it is wanted. */
export type Hold = "ascensor" | "silbido" | "neon" | "latido";
export interface Held {
  /** How loud, reached in about so many seconds. */
  level(to: number, within?: number): void;
  end(): void;
}
/** What a small radio plays. */
export type Tune = "estatica" | "cumbia" | "salsa" | "vallenato" | "carranga";
type Shot = (typeof SHOTS)[number] | `paso_${Floor}_${number}` | `infectado_${Cry}_${number}` | `arma_${Clash}_${number}` | "bus_quieto";
/** Loops start this far into their file, past the silence that mp3 adds. */
const INTO = 0.4;

export class Sound {
  muted = false;
  /** From 0 to 1, as he wants it. */
  private loud = 1;
  private mix = { ambient: 1, effects: 1, infected: 1, music: 1 };
  failed = false;
  /** What is playing, for the caption. */
  playing: Bed | null = null;
  context: AudioContext | null = null;
  master!: GainNode;
  private gameBus!: GainNode;
  private ambient!: GainNode;
  private ambientBus!: GainNode;
  private effectsBus!: GainNode;
  private infectedBus!: GainNode;
  private musicBus!: GainNode;
  private themeBus!: GainNode;
  private wall!: BiquadFilterNode;
  private near!: GainNode;
  private room!: GainNode;
  private readonly buffers = new Map<string, AudioBuffer>();
  private readonly beds = new Map<Bed, GainNode>();
  private waiting = false;
  private walked = 0;
  private last = -1;
  private left = false;
  private steps!: Record<Floor, number>;
  private cries!: Record<Cry, number>;
  /** The voice heard last of each kind: nobody says the same twice in a row. */
  private readonly voiced: Partial<Record<Cry | Clash, number>> = {};
  private fight!: Record<Clash, number>;
  private readonly steady = new Map<MotorLoop, Steady>();
  /** Seconds of each tune that there is a recording of. */
  private readonly tunes = new Map<Tune, number>();
  private readonly holds = new Map<Hold, number>();
  private themeSeconds = 0;
  private themeNode: { gain: GainNode; source: AudioBufferSourceNode } | null = null;
  private themeTarget = -1;
  private themePreview = false;
  private readonly activeRadios = new Set<{ tune: Tune }>();
  /** The wind at the windows of a house. */
  private windows: Held | null = null;
  private next = 6;
  /** From 0, open sky, to 1, under a roof. */
  private shelter = 0;
  private readonly ahead = new THREE.Vector3();

  /** @param wanted the recordings that this page plays */
  constructor(private readonly wanted: readonly Bed[] = Object.keys(BEDS) as Bed[]) {
    document.addEventListener("visibilitychange", () => void (document.hidden ? this.context?.suspend() : this.context?.resume()));
  }

  /** Browsers only allow sound after a click or a key. */
  async start(): Promise<void> {
    if (this.context) {
      if (this.context.state === "suspended") void this.context.resume();
      return;
    }
    const context = (this.context = new AudioContext());
    this.master = new GainNode(context, { gain: this.muted ? 0 : this.loud });
    this.master.connect(context.destination);
    // Game SFX, ambient and radios hush during pause/menu; themeBus bypasses hush for Options.
    this.gameBus = new GainNode(context, { gain: this.waiting ? 0.15 : 1 });
    this.gameBus.connect(this.master);
    this.ambientBus = new GainNode(context, { gain: this.mix.ambient });
    this.ambientBus.connect(this.gameBus);
    this.effectsBus = new GainNode(context, { gain: this.mix.effects });
    this.effectsBus.connect(this.gameBus);
    this.infectedBus = new GainNode(context, { gain: this.mix.infected });
    this.infectedBus.connect(this.gameBus);
    this.musicBus = new GainNode(context, { gain: this.mix.music });
    this.musicBus.connect(this.gameBus);
    this.themeBus = new GainNode(context, { gain: this.mix.music });
    this.themeBus.connect(this.master);
    // The street goes through the walls; steps and doors echo inside.
    this.wall = new BiquadFilterNode(context, { type: "lowpass", frequency: 18000, Q: 0.4 });
    this.ambient = new GainNode(context, { gain: 1 });
    this.ambient.connect(this.wall).connect(this.ambientBus);
    this.near = new GainNode(context, { gain: 1 });
    this.near.connect(this.effectsBus);
    this.room = new GainNode(context, { gain: 0 });
    this.near.connect(new ConvolverNode(context, { buffer: this.echo(context) })).connect(this.room).connect(this.effectsBus);
    const get = async (name: string): Promise<void> => {
      const answer = await ask(`${base}${name}.mp3`);
      this.buffers.set(name, await context.decodeAudioData(await answer.arrayBuffer()));
    };
    try {
      const lengths = (await (await ask(`${base}loops.json`)).json()) as Record<Bed, number> & { steps: Record<Floor, number>; cries: Record<Cry, number>; fight: Record<Clash, number>; holds?: Partial<Record<Hold, number>>; tunes?: Partial<Record<Tune, number>>; theme?: number; motors: Record<MotorLoop, Omit<Steady, "buffer">> };
      this.steps = lengths.steps;
      this.cries = lengths.cries;
      this.fight = lengths.fight;
      const fight = Object.entries(lengths.fight).flatMap(([clash, count]) => Array.from({ length: count }, (_, i) => `arma_${clash}_${i}`));
      const cries = Object.entries(lengths.cries).flatMap(([cry, count]) => Array.from({ length: count }, (_, i) => `infectado_${cry}_${i}`));
      const steps = Object.entries(lengths.steps).flatMap(([floor, count]) => Array.from({ length: count }, (_, i) => `paso_${floor}_${i}`));
      const motors = Object.keys(lengths.motors) as MotorLoop[];
      const tunes = Object.entries(lengths.tunes ?? {}) as [Tune, number][];
      const holds = Object.entries(lengths.holds ?? {}) as [Hold, number][];
      const extras = lengths.theme ? ["tema"] : [];
      await Promise.all([...this.wanted, ...SHOTS, ...steps, ...cries, ...fight, ...motors, ...tunes.map(([tune]) => `radio_${tune}`), ...holds.map(([hold]) => hold), ...extras].map(get));
      for (const [tune, seconds] of tunes) this.tunes.set(tune, seconds);
      for (const [hold, seconds] of holds) this.holds.set(hold, seconds);
      this.themeSeconds = lengths.theme ?? 0;
      for (const loop of motors) this.steady.set(loop, { buffer: this.buffers.get(loop)!, ...lengths.motors[loop] });
      for (const bed of this.wanted) {
        const gain = new GainNode(context, { gain: 0 });
        const source = new AudioBufferSourceNode(context, { buffer: this.buffers.get(bed)!, loop: true, loopStart: INTO, loopEnd: INTO + lengths[bed] });
        source.connect(gain).connect(this.ambient);
        source.start(0, INTO + Math.random() * lengths[bed]);
        this.beds.set(bed, gain);
      }
    } catch (error) {
      this.failed = true;
      console.warn("sound", error);
    }
  }

  mute(): void {
    this.muted = !this.muted;
    this.level();
  }

  /** A thing chosen in the menu, or taken: a shell that slides into its place. It is
   *  heard although the game is hushed. */
  tick(taken: boolean): void {
    const buffer = this.buffers.get("arma_cartucho_0"), { context } = this;
    if (!context || !buffer || this.muted) return;
    const source = new AudioBufferSourceNode(context, { buffer, playbackRate: taken ? 0.9 : 1.9 });
    source.connect(new GainNode(context, { gain: this.loud * (taken ? 0.4 : 0.1) })).connect(context.destination);
    source.start();
  }

  /** Low while the game waits. */
  hush(waiting: boolean): void {
    this.waiting = waiting;
    this.level();
  }

  set volume(loud: number) {
    this.loud = loud;
    this.level();
  }

  /** Set per-channel multipliers (0 to 1). */
  channels(next: Partial<typeof this.mix>): void {
    Object.assign(this.mix, next);
    if (!this.context) return;
    const now = this.context.currentTime;
    this.ambientBus.gain.setTargetAtTime(this.mix.ambient, now, 0.06);
    this.effectsBus.gain.setTargetAtTime(this.mix.effects, now, 0.06);
    this.infectedBus.gain.setTargetAtTime(this.mix.infected, now, 0.06);
    this.musicBus.gain.setTargetAtTime(this.mix.music, now, 0.06);
    this.themeBus.gain.setTargetAtTime(this.mix.music, now, 0.06);
  }

  get detail(): string {
    if (this.failed) return "Error cargando archivos de sonido.";
    if (!this.context) return "Haz clic en jugar para activar el audio y ver el detalle.";
    const bed = this.playing ? BEDS[this.playing].title : "cargando…";
    const tunes = [...this.tunes.keys()].join(", ") || "ninguno";
    const missing = (["cumbia", "salsa", "vallenato", "carranga"] as const).filter((t) => !this.tunes.has(t));
    return `Ambiente: ${bed} · Tema: ${this.hasTheme ? "sí" : "no"} · Clips cargados: ${this.buffers.size} · Radio: ${tunes}${missing.length ? ` (sin grabación: ${missing.join(", ")})` : ""} · N apaga el sonido.`;
  }

  private level(): void {
    if (!this.context) return;
    const now = this.context.currentTime;
    this.master.gain.setTargetAtTime(this.muted ? 0 : this.loud, now, 0.08);
    this.gameBus.gain.setTargetAtTime(this.waiting ? 0.15 : 1, now, 0.08);
  }

  get caption(): string {
    if (this.failed) return "El sonido no cargó";
    if (!this.context) return "Clic en el mapa para activar el sonido";
    if (this.muted) return "Sonido apagado · N para prenderlo";
    if (!this.playing) return "Cargando sonido…";
    const { title, by } = BEDS[this.playing];
    return `Suena: ${title} · ${by} · N para apagarlo`;
  }

  /** Called often. `shelter` goes from 0, open sky, to 1, under a roof. */
  surround(bed: Bed, shelter: number): void {
    if (!this.context || !this.beds.size) return;
    const now = this.context.currentTime;
    if (bed !== this.playing) {
      this.playing = bed;
      for (const [name, gain] of this.beds) gain.gain.setTargetAtTime(name === bed ? 1 : 0, now, 0.5);
    }
    this.wall.frequency.setTargetAtTime(18000 * (650 / 18000) ** shelter, now, 0.25);
    this.shelter = shelter;
    // The wind comes and goes: never the same for long.
    const gust = bed === "viento" ? 0.86 + 0.17 * Math.sin(now * 0.19) + 0.11 * Math.sin(now * 0.47 + 1.3) : 1;
    this.ambient.gain.setTargetAtTime(gust * (1 - 0.65 * shelter), now, 0.25);
    this.room.gain.setTargetAtTime(0.5 * shelter, now, 0.2);
    this.windows ??= this.hold("silbido");
    this.windows?.level(bed === "viento" ? 0.3 * shelter * gust : 0, 0.8);
  }

  listen(camera: THREE.Camera): void {
    if (!this.context) return;
    const { listener, currentTime } = this.context;
    if (!listener.positionX) return;
    const { x, y, z } = camera.position;
    camera.getWorldDirection(this.ahead);
    const set = (param: AudioParam, value: number) => param.setTargetAtTime(value, currentTime, 0.02);
    set(listener.positionX, x);
    set(listener.positionY, y);
    set(listener.positionZ, z);
    set(listener.forwardX, this.ahead.x);
    set(listener.forwardY, this.ahead.y);
    set(listener.forwardZ, this.ahead.z);
  }

  /** Far noises of an empty city, each from somewhere else. */
  wander(dt: number, around: THREE.Vector3, quiet: boolean): void {
    if (!quiet || !this.playing || (this.next -= dt) > 0) return;
    this.next = 9 + Math.random() * 15;
    const turn = Math.random() * Math.PI * 2, which = Math.random();
    const from = (far: number, up = 1.6) => new THREE.Vector3(around.x + Math.cos(turn) * far, around.y + up, around.z + Math.sin(turn) * far);
    // Under a roof, the building itself.
    if (this.shelter > 0.55 && which < 0.42) return this.play(`cruje_${Math.floor(Math.random() * 4) as 0 | 1 | 2 | 3}`, 0.34, from(6, 2.4), { reference: 5, bright: 3200, pitch: 0.8 + Math.random() * 0.3 });
    const rare = Math.random();
    if (rare < 0.16) return this.play(`ladra_${Math.random() < 0.5 ? 0 : 1}`, 0.55, from(60), { reference: 48, outside: true, bright: 2200 });
    if (rare < 0.23) return this.play("trueno", 0.6, from(80, 30), { reference: 80, outside: true, pitch: 0.85 + Math.random() * 0.2 });
    // Somebody infected, streets away: heard, and nowhere to be seen.
    if (which < 0.34 && this.cries) return this.play(`infectado_vaga_${this.another("vaga", this.cries.vaga)}`, 0.5, from(42), { reference: 34, outside: true, bright: 900, pitch: 0.8 + Math.random() * 0.25 });
    if (which < 0.5) return this.play(`puerta_cierra_${Math.floor(Math.random() * 3) as 0 | 1 | 2}`, 0.6, from(30), { reference: 26, outside: true, bright: 1300, pitch: 0.85 });
    if (which < 0.58 && this.fight) {
      const shots = 1 + Math.floor(Math.random() * 3);
      for (let i = 0; i < shots; i++) this.play("arma_pistola_0", 0.42, from(90), { reference: 70, outside: true, bright: 620, pitch: 0.8, delay: i * (0.45 + Math.random() * 0.3) });
      return;
    }
    const alarm = which < 0.76;
    const far = alarm ? 60 : 24;
    this.play(alarm ? "alarma" : "persiana", alarm ? 0.5 : 0.6, new THREE.Vector3(around.x + Math.cos(turn) * far, around.y + 3, around.z + Math.sin(turn) * far), { reference: far, outside: true });
  }

  /** One step for each stride. Running is louder, crouching almost silent. */
  walk(distance: number, floor: Floor, pace: Pace): void {
    this.walked += distance;
    if (this.walked < { walk: 0.78, run: 1.25, crouch: 0.62 }[pace]) return;
    this.walked = 0;
    this.step(floor, pace);
  }

  /** @param tread how much of it his shoes let through, from 0 to 1 */
  step(floor: Floor, pace: Pace, tread = 1): void {
    if (!this.steps) return;
    let pick = Math.floor(Math.random() * this.steps[floor]);
    if (pick === this.last) pick = (pick + 1) % this.steps[floor];
    this.last = pick;
    this.left = !this.left;
    // A careful foot also sounds duller, not only quieter.
    const level = { walk: 0.34, run: 0.62, crouch: 0.1 }[pace] * (0.88 + Math.random() * 0.24) * tread;
    this.play(`paso_${floor}_${pick}`, level, undefined, { side: this.left ? -0.12 : 0.12, bright: { walk: 7000, run: 14000, crouch: 1800 }[pace] * (0.4 + 0.6 * tread) });
  }

  door(name: string, open: boolean, at: THREE.Vector3): void {
    if (/shutter/.test(name)) this.play("persiana_mueve", 0.7, at);
    else if (/bus|lift/.test(name)) this.play(open ? "bus_abre" : "bus_cierra", 0.7, at);
    else if (/taxi|boot|box_lid|sedan|compacto|camioneta/.test(name)) this.play(open ? "carro_abre" : "carro_cierra", 0.7, at);
    else if (/alacena|armario|botiquin|nevera|fridge|caneca|ropas|baul/.test(name)) this.play(open ? "mueble_abre" : "mueble_cierra", 0.7, at);
    else if (/street|front|entrance|stair_door|door_50[13]$|shop/.test(name)) this.play(open ? "porton_abre" : "porton_cierra", 0.9, at);
    else this.play(`puerta_${open ? "abre" : "cierra"}_${Math.floor(Math.random() * 3) as 0 | 1 | 2}`, 0.8, at);
  }

  /** Somebody infected is heard.
   *  @param pitch of the voice: below 1 deeper, above 1 higher */
  cry(cry: Cry, at: THREE.Vector3, pitch = 1): void {
    if (!this.cries) return;
    const [level, reference] = CRIES[cry];
    this.play(`infectado_${cry}_${this.another(cry, this.cries[cry])}`, level, at, { reference, pitch, bus: "infected" });
  }

  /** Real CC0 pigeon flock wing-flap burst when birds scatter. */
  flock(at: THREE.Vector3): void {
    this.play("palomas", 0.72, at, { reference: 8, pitch: 0.95 + Math.random() * 0.1 });
  }

  /** Mechanical click when pulling the trigger on an empty gun. */
  dryFire(): void {
    this.play("arma_vacia", 0.55);
  }

  /** Duct tape tearing while repairing a weapon. */
  tape(): void {
    this.play("cinta", 0.55);
  }

  /** A weapon is heard: a blow, a shot or its reload.
   *  @param at where; without it, in his own hands */
  clash(clash: Clash, at?: THREE.Vector3, pitch = 1): void {
    if (!this.fight) return;
    const [level, reference] = FIGHT[clash];
    const name = `arma_${clash}_${this.another(clash, this.fight[clash])}` as const;
    this.play(name, level, at, { reference, pitch });
    // A shot comes back from the houses across the street.
    if (reference < 9 || this.shelter > 0.5) return;
    this.play(name, level * 0.26, at, { reference: reference * 1.6, pitch: pitch * 0.92, bright: 1500, delay: 0.29 });
    this.play(name, level * 0.14, at, { reference: reference * 2, pitch: pitch * 0.86, bright: 800, delay: 0.61 });
  }

  /** What he throws breaks there. */
  shatter(at: THREE.Vector3): void {
    this.play("vidrio", 0.85, at, { reference: 5 });
  }

  /** An engine of its own for one vehicle. Null until the sounds have loaded. */
  motor(name: EngineName): Motor | null {
    const steady = MOTORS[ENGINES[name].motor].loops.map((loop) => this.steady.get(loop));
    if (!this.context || steady.some((loop) => !loop)) return null;
    return new Motor(this.context, name, steady as Steady[], this.near, INTO);
  }

  /** A vehicle starts, brakes hard, crashes or sounds its horn. */
  road(noise: Road, at: THREE.Vector3, { pitch = 1, strength = 1 } = {}): void {
    const [level, reference] = ROAD[noise];
    this.play(noise, level * strength, at, { reference, pitch });
  }

  has(tune: Tune): boolean {
    return this.tunes.has(tune);
  }

  get hasTheme(): boolean {
    return this.themeSeconds > 0 && this.buffers.has("tema");
  }

  /** Whether any radio tune (in-world or preview) is currently playing. */
  get anyRadio(): boolean {
    return this.activeRadios.size > 0;
  }

  /** Most recent non-static tune playing anywhere (used for ?dev preview dancing). */
  get groove(): Exclude<Tune, "estatica"> | null {
    let last: Exclude<Tune, "estatica"> | null = null;
    for (const { tune } of this.activeRadios) if (tune !== "estatica") last = tune;
    return last;
  }

  /** Fade the story main theme on the music bus (starts from the intro on first play). */
  theme(level: number, within = 1.2): void {
    if (this.themePreview) return;
    this.setTheme(level, within);
  }

  /** Force-preview or release the main theme (used by ?dev). */
  previewTheme(on: boolean, level = 0.65): void {
    this.themePreview = on;
    this.setTheme(on ? level : 0, 0.5);
  }

  private setTheme(level: number, within: number): void {
    const { context } = this, buffer = this.buffers.get("tema");
    if (!context || !buffer || !this.themeSeconds) return;
    if (!this.themeNode && level <= 0) return;
    if (!this.themeNode) {
      const source = new AudioBufferSourceNode(context, { buffer, loop: true, loopStart: INTO, loopEnd: INTO + this.themeSeconds });
      const gain = new GainNode(context, { gain: 0 });
      source.connect(gain).connect(this.themeBus);
      source.start(0, INTO);
      this.themeNode = { gain, source };
    }
    if (Math.abs(level - this.themeTarget) < 0.005) return;
    this.themeTarget = level;
    this.themeNode.gain.gain.setTargetAtTime(level, context.currentTime, within / 3);
  }

  /** A small radio plays there, over and over. Returns what makes it stop. */
  radio(tune: Tune, at: THREE.Vector3): () => void {
    const { context } = this, buffer = this.buffers.get(`radio_${tune}`), seconds = this.tunes.get(tune);
    if (!context || !buffer || !seconds) return () => {};
    const source = new AudioBufferSourceNode(context, { buffer, loop: true, loopStart: INTO, loopEnd: INTO + seconds });
    const gain = new GainNode(context, { gain: 0.9 });
    const entry = { tune };
    this.activeRadios.add(entry);
    // Its speaker has neither depth nor shine.
    source
      .connect(new BiquadFilterNode(context, { type: "highpass", frequency: 340, Q: 0.6 }))
      .connect(new BiquadFilterNode(context, { type: "lowpass", frequency: 3800, Q: 0.6 }))
      .connect(gain)
      .connect(new PannerNode(context, { panningModel: "HRTF", distanceModel: "inverse", refDistance: 3.5, positionX: at.x, positionY: at.y, positionZ: at.z }))
      .connect(this.musicBus);
    source.start(0, INTO);
    let stopped = false;
    return () => {
      if (stopped) return;
      stopped = true;
      this.activeRadios.delete(entry);
      gain.gain.setTargetAtTime(0, context.currentTime, 0.04);
      source.stop(context.currentTime + 0.3);
    };
  }

  /** Starts silent. Null while there is no recording of it, or no sound yet.
   *  @param at where, if anywhere */
  hold(name: Hold, at?: THREE.Vector3, reference = 2): Held | null {
    const { context } = this, buffer = this.buffers.get(name), seconds = this.holds.get(name);
    if (!context || !buffer || !seconds) return null;
    const source = new AudioBufferSourceNode(context, { buffer, loop: true, loopStart: INTO, loopEnd: INTO + seconds }), gain = new GainNode(context, { gain: 0 });
    source.connect(gain);
    if (at) gain.connect(new PannerNode(context, { panningModel: "HRTF", distanceModel: "inverse", refDistance: reference, positionX: at.x, positionY: at.y, positionZ: at.z })).connect(this.near);
    else gain.connect(this.near);
    source.start(0, INTO + Math.random() * seconds);
    return {
      level: (to, within = 0.4) => gain.gain.setTargetAtTime(to, context.currentTime, within / 3),
      end: () => (gain.gain.setTargetAtTime(0, context.currentTime, 0.1), source.stop(context.currentTime + 0.8)),
    };
  }

  /** Any of several recordings, but not the one heard last. */
  private another(name: Cry | Clash, count: number): number {
    let pick = Math.floor(Math.random() * count);
    if (pick === this.voiced[name]) pick = (pick + 1) % count;
    return (this.voiced[name] = pick);
  }

  /** Counts what has been played, for the tests. */
  readonly played: Record<string, number> = {};

  play(name: Shot, level: number, at?: THREE.Vector3, { reference = 1.2, outside = false, side = 0, bright = 0, pitch = 1, delay = 0, bus }: { reference?: number; outside?: boolean; side?: number; bright?: number; pitch?: number; delay?: number; bus?: "ambient" | "effects" | "infected" | "music" } = {}): void {
    const buffer = this.buffers.get(name);
    if (!this.context || !buffer) return;
    this.played[name] = (this.played[name] ?? 0) + 1;
    const source = new AudioBufferSourceNode(this.context, { buffer, playbackRate: pitch * (outside ? 1 : 0.95 + Math.random() * 0.1) });
    const gain = new GainNode(this.context, { gain: level });
    let way: AudioNode = source.connect(gain);
    if (bright) way = way.connect(new BiquadFilterNode(this.context, { type: "lowpass", frequency: bright, Q: 0.3 }));
    if (side) way = way.connect(new StereoPannerNode(this.context, { pan: side }));
    const end = bus === "infected" ? this.infectedBus : bus === "music" ? this.musicBus : bus === "ambient" || outside ? this.ambient : this.near;
    if (at) way.connect(new PannerNode(this.context, { panningModel: "HRTF", distanceModel: "inverse", refDistance: reference, positionX: at.x, positionY: at.y, positionZ: at.z })).connect(end);
    else way.connect(end);
    source.start(delay && this.context.currentTime + delay);
  }

  /** A small room: half a second of fading noise. */
  private echo(context: AudioContext): AudioBuffer {
    const made = context.createBuffer(2, context.sampleRate * 0.55, context.sampleRate);
    for (const side of [0, 1]) {
      const data = made.getChannelData(side);
      let soft = 0;
      for (let i = 0; i < data.length; i++) {
        soft += (Math.random() * 2 - 1 - soft) * 0.45;
        data[i] = soft * Math.exp((-7 * i) / data.length);
      }
    }
    return made;
  }
}
