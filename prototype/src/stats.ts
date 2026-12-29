import type { Settings } from "./interface/settings";
import type { Details } from "./posthog";
import { counts } from "./stats.key";
import type { Heir } from "./story/ending";

/** Minutes of play between two notices. */
const EVERY = 5;
/** A frame longer than this, in seconds, is a computer that slept, not somebody playing. */
const ASLEEP = 1;
/** Less than this, in minutes, is not worth telling when he leaves. */
const LEAST = 0.1;

/** How many people come and how long they play, without knowing who they are: a
 *  number at random stands for each browser. */
export class Stats {
  /** Seconds of play that have not been told. */
  private untold = 0;
  private day = -1;
  private playing = false;
  private sender: typeof import("./posthog") | null = null;
  /** What happened before the sender was there, or null when nothing has to wait. */
  private waiting: [string, Details][] | null = [];

  constructor(private readonly settings: Settings) {
    if (!counts) return;
    let asked = false;
    settings.follow(({ stats }) => {
      this.sender?.consent(stats);
      if (!stats || asked) return;
      asked = true;
      import("./posthog").then((sender) => {
        this.sender = sender;
        sender.consent(settings.now.stats);
        for (const [event, more] of this.waiting ?? []) this.tell(event, more);
      }).catch(() => console.info("No statistics: this browser does not let them through")).finally(() => (this.waiting = null));
    });
    const leaves = () => this.untold > LEAST * 60 && this.minutes();
    addEventListener("pagehide", leaves);
    document.addEventListener("visibilitychange", () => document.hidden && leaves());
  }

  /** He is in the game for the first time since the page was opened. */
  begin(saved: boolean, day: number): void {
    if (this.playing) return;
    this.playing = true;
    this.day = day;
    this.tell("partida empezada", { partida: saved ? "guardada" : "nueva", dia: day, hora: new Date().getHours() });
  }

  /** @param dt seconds of play, 0 while the game waits */
  update(dt: number, day: number): void {
    if (!this.playing) return;
    if (dt < ASLEEP) this.untold += dt;
    if (this.untold >= EVERY * 60) this.minutes();
    if (day === this.day) return;
    this.day = day;
    this.tell("dia alcanzado", { dia: day });
  }

  end(heir: Heir): void {
    this.tell("final elegido", { final: heir });
  }

  /** The cover is ready, so many seconds after he opened the page. */
  loaded(saved: boolean, seconds: number): void {
    this.tell("juego_cargado", { partida: saved ? "guardada" : "nueva", segundos: Math.round(seconds * 10) / 10 });
  }

  failed(why: "sin_3d" | "descarga"): void {
    this.tell("carga_fallida", { motivo: why });
  }

  skipped(): void {
    this.tell("prologo_saltado");
  }

  restarted(day: number): void {
    this.tell("partida_reiniciada", { dia: day });
  }

  died(day: number, zone: string): void {
    this.tell("jugador_murio", { dia: day, zona: zone });
  }

  travelled(zone: string, day: number): void {
    this.tell("viaje_realizado", { zona: zone, dia: day });
  }

  rode(vehicle: "moto" | "carro" | "bus", day: number): void {
    this.tell("vehiculo_usado", { tipo: vehicle, dia: day });
  }

  /** @param plates how many of the family have eaten today */
  shared(plates: number, water: boolean, day: number): void {
    this.tell("comida_repartida", { platos: plates, agua: water, dia: day });
  }

  errand(id: string, day: number): void {
    this.tell("encargo_completado", { encargo: id, dia: day });
  }

  moved(home: string, thrown: boolean, day: number): void {
    this.tell("hogar_cambiado", { hogar: home, echados: thrown, dia: day });
  }

  private minutes(): void {
    this.tell("minutos jugados", { minutos: Math.round(this.untold / 6) / 10, dia: this.day });
    this.untold = 0;
  }

  private tell(event: string, more: Details = {}): void {
    if (!counts || !this.settings.now.stats) return;
    if (this.sender) this.sender.send(event, more);
    else this.waiting?.push([event, more]);
  }
}
