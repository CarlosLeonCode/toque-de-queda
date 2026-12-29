export type LookMode = "locked" | "drag";

/** Keyboard and mouse. Captures the pointer where the browser allows it, and
 *  otherwise falls back to looking around with the button held. */
export class Controls {
  playing = false;
  onPlaying: (mode: LookMode | null) => void = () => {};
  onLook: (dx: number, dy: number) => void = () => {};
  /** Also "Strike", for the button of the mouse that hits. The other one is held
   *  like a key, by the name of "Aim". */
  onPress: (code: string) => void = () => {};
  /** Capture refused although it worked before: browsers do so right after Esc. */
  onWait: () => void = () => {};

  /** Takes every key while a panel or a change of level has the screen. */
  private capture: ((event: KeyboardEvent) => void) | null = null;
  private readonly keys = new Set<string>();
  private mode: LookMode | null = null;
  private captured = false;
  private patience = 0;

  constructor(private readonly target: HTMLElement) {
    addEventListener("keydown", (event) => {
      if (!this.playing) return;
      if (event.code === "Tab") event.preventDefault();
      if (this.capture) return this.capture(event);
      // Or it would press the button that was clicked last.
      if (event.code === "Space") event.preventDefault();
      if (event.repeat) return;
      if (event.code === "Escape") return this.pause();
      this.keys.add(event.code);
      this.onPress(event.code);
    });
    addEventListener("keyup", (event) => this.keys.delete(event.code));
    addEventListener("blur", () => this.keys.clear());
    document.addEventListener("pointerlockchange", () => {
      if (document.pointerLockElement === target) this.begin("locked");
      else if (this.mode === "locked") this.pause();
    });
    document.addEventListener("pointerlockerror", () => this.refused());
    target.addEventListener("pointerdown", (event) => {
      if (this.mode === "drag" && event.button === 0) target.setPointerCapture(event.pointerId);
      if (this.mode === "locked" && event.button === 0 && !this.capture) this.onPress("Strike");
      if (this.playing && event.button === 2 && !this.capture) this.keys.add("Aim");
    });
    addEventListener("pointerup", (event) => event.button === 2 && this.keys.delete("Aim"));
    target.addEventListener("contextmenu", (event) => event.preventDefault());
    target.addEventListener("pointermove", (event) => {
      if (this.capture) return;
      if (this.mode === "locked" || (this.mode === "drag" && event.buttons & 1)) this.onLook(event.movementX, event.movementY);
    });
    target.addEventListener("click", () => {
      if (!this.playing) this.start();
      else if (this.mode === "drag" && this.captured && !this.capture) this.lock();
    });
  }

  /** Whether the mouse only looks, so that its buttons are free. */
  get locked(): boolean {
    return this.mode === "locked";
  }

  held(...codes: string[]): 0 | 1 {
    return !this.capture && codes.some((code) => this.keys.has(code)) ? 1 : 0;
  }

  start(): void {
    if (!this.playing) this.lock();
  }

  /** Stops the walking and hands every key over. With `release`, the pointer
   *  is free as well, so that it can click on something. */
  suspend(capture: (event: KeyboardEvent) => void, release: boolean): void {
    this.capture = capture;
    this.keys.clear();
    if (!release || this.mode !== "locked") return;
    this.mode = "drag";
    document.exitPointerLock();
  }

  /** Back to walking at once, even if the browser takes its time to capture
   *  the pointer again or refuses to: until then one looks by dragging. */
  resume(): void {
    this.capture = null;
    if (this.playing && this.mode === "drag" && this.captured) this.lock();
  }

  private lock(): void {
    clearTimeout(this.patience);
    // Some embedded browsers neither grant the capture nor report an error.
    this.patience = window.setTimeout(() => this.refused(), 700);
    try {
      // Older browsers return nothing and only fire the events above.
      Promise.resolve(this.target.requestPointerLock() as Promise<void> | undefined).catch(() => this.refused());
    } catch {
      this.refused();
    }
  }

  pause(): void {
    this.stop();
    if (document.pointerLockElement) document.exitPointerLock();
    this.onPlaying(null);
  }

  private refused(): void {
    if (this.mode === "locked" || this.capture) return;
    clearTimeout(this.patience);
    if (this.captured) this.onWait();
    else if (this.playing) return;
    else this.begin("drag");
  }

  private begin(mode: LookMode): void {
    clearTimeout(this.patience);
    this.captured ||= mode === "locked";
    this.mode = mode;
    this.playing = true;
    this.onPlaying(mode);
  }

  private stop(): void {
    this.mode = null;
    this.playing = false;
    this.keys.clear();
  }
}
