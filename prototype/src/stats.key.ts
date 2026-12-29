/** Where the anonymous numbers go (stats.ts). While KEY or HOST is empty nothing is
 *  sent and the game does not speak of it. Both come from .env (see .env.example),
 *  which Vite reads when it builds. */

/** The "Project token" of PostHog. It is public: with it one can send, not read. */
export const KEY: string = import.meta.env.VITE_POSTHOG_PROJECT_TOKEN ?? "";

/** The address that receives them, which depends on where the account was opened. */
export const HOST: string = import.meta.env.VITE_POSTHOG_HOST ?? "";

/** The only addresses that count, such as "toque.netlify.app", so that the copies of
 *  other people do not. With none, every published copy counts. */
export const SITES: readonly string[] = [];

/** Whether this copy of the game counts at all: never while it is being made. */
export const counts = import.meta.env.PROD && KEY !== "" && HOST !== "" && (SITES.length ? SITES.includes(location.hostname) : location.protocol === "https:");
