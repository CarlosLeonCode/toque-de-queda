import posthog, { type PostHogConfig } from "posthog-js";
// Part of the game, so that no code is asked from outside.
import "posthog-js/dist/exception-autocapture";
import { HOST, KEY } from "./stats.key";

/** What stats.ts tells goes out through here. It is a file of its own that nothing
 *  waits for: some browsers block it, and the game has to open all the same. */

/** What goes with a notice. */
export type Details = Record<string, string | number | boolean>;

/** Only what the game tells, the visit and the failures. The library would also follow
 *  every click and could record the screen: what is off here stays off, whatever the
 *  project says on the website. The terms (terminos.html) tell everybody what is sent. */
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

/** No cookies: the browser keeps the number in localStorage. */
export function start(): void {
  posthog.init(KEY, { ...ONLY, api_host: HOST });
}

/** It outlives the page, and the game goes on whether it arrives or not. */
export function send(event: string, more: Details): void {
  posthog.capture(event, more, { send_instantly: true, transport: "sendBeacon" });
}
