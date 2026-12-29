import type { Settings } from "./settings";

/** The game over the whole screen. Where the browser lets a page keep Esc, that key
 *  pauses as always and one leaves by holding it; elsewhere Esc leaves as well, and
 *  going on with the game comes back to it. */
export class Whole {
  readonly can = document.fullscreenEnabled;
  private readonly keys = (navigator as { keyboard?: { lock?(codes: string[]): Promise<void> } }).keyboard;

  constructor(private readonly settings: Settings) {
    document.addEventListener("fullscreenchange", () => {
      const on = document.fullscreenElement !== null;
      if (on) void this.keys?.lock?.(["Escape"]).catch(() => {});
      if (on || this.keys?.lock) settings.set({ whole: on });
    });
  }

  toggle(): void {
    if (!this.can) return;
    if (document.fullscreenElement) {
      this.settings.set({ whole: false });
      void document.exitFullscreen();
    } else if (this.settings.now.whole) this.settings.set({ whole: false });
    else this.enter();
  }

  enter(): void {
    if (!this.can || document.fullscreenElement) return;
    this.settings.set({ whole: true });
    document.documentElement.requestFullscreen({ navigationUI: "hide" }).catch(() => this.settings.set({ whole: false }));
  }
}
