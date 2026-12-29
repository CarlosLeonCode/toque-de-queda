import posthog, { type PostHogConfig } from "posthog-js";
// Part of the game, so that no code is asked from outside.
import "posthog-js/dist/exception-autocapture";
import type { Settings } from "./interface/settings";
import { HOST, KEY, SITES } from "./stats.key";
import type { Heir } from "./story/ending";

/** Minutes of play between two notices. */
const EVERY = 5;
/** A frame longer than this, in seconds, is a computer that slept, not somebody playing. */
const ASLEEP = 1;
/** Less than this, in minutes, is not worth telling when he leaves. */
const LEAST = 0.1;

/** Whether this copy of the game counts at all: never while it is being made. */
export const counts = import.meta.env.PROD && KEY !== "" && HOST !== "" && (SITES.length ? SITES.includes(location.hostname) : location.protocol === "https:");

/** Only what the game tells, the visit and the failures. The library would also follow
 *  every click and could record the screen: what is off here stays off, whatever the
 *  project says on the website. Options (index.html) tells the player what is sent. */
const ONLY: Partial<PostHogConfig> = {
  defaults: "2026-08-30",
  persistence: "localStorage",
  person_profiles: "never",
  capture_exceptions: { capture_unhandled_errors: true, capture_unhandled_rejections: true, capture_console_errors: false },
  capture_pageleave: false,
  autocapture: false,
  rageclick: false,
  capture_dead_clicks: false,
  capture_heatmaps: false,
  capture_performance: false,
  disable_session_recording: true,
  disable_surveys: true,
  disable_external_dependency_loading: true,
  advanced_disable_flags: true,
};

/** Starts PostHog the first time he agrees to count, and stops or resumes it when he
 *  changes his mind. No cookies: the browser keeps the number in localStorage. */
function consent(agrees: boolean): void {
  if (!agrees) {
    if (!posthog.__loaded || posthog.has_opted_out_capturing()) return;
    // With true the library forgets the number of the device too: nothing links him
    // to what was sent if he ever comes back.
    posthog.reset(true);
    posthog.opt_out_capturing();
    return;
  }
  if (!posthog.__loaded) posthog.init(KEY, { ...ONLY, api_host: HOST });
  if (posthog.has_opted_out_capturing()) posthog.opt_in_capturing({ captureEventName: false });
}

/** How many people come and how long they play, without knowing who they are: a
 *  number at random stands for each browser. */
export class Stats {
  /** Seconds of play that have not been told. */
  private untold = 0;
  private day = -1;
  private playing = false;

  constructor(private readonly settings: Settings) {
    if (!counts) return;
    settings.follow(({ stats }) => consent(stats));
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

  failed(): void {
    this.tell("carga_fallida");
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

  private tell(event: string, more: Record<string, string | number | boolean> = {}): void {
    if (!counts || !this.settings.now.stats) return;
    // It outlives the page, and the game goes on whether it arrives or not.
    posthog.capture(event, more, { send_instantly: true, transport: "sendBeacon" });
  }
}
