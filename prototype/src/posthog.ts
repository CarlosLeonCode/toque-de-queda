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
 *  project says on the website. Options (game.html) tells the player what is sent. */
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
export function consent(agrees: boolean): void {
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

/** It outlives the page, and the game goes on whether it arrives or not. */
export function send(event: string, more: Details): void {
  posthog.capture(event, more, { send_instantly: true, transport: "sendBeacon" });
}
