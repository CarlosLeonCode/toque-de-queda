import "./needle.css";

/** Degrees from empty to full, and the share under which it changes colour. */
const SWEEP = 100, LOW = 0.15;

/** How much petrol is left, as its own needle would show it. */
export class Needle {
  private readonly place = document.createElement("div");
  private readonly hand: SVGLineElement;
  private at = -1;

  constructor() {
    this.place.id = "petrol";
    this.place.className = "hud";
    this.place.setAttribute("aria-hidden", "true");
    this.place.innerHTML = `<svg viewBox="0 0 64 40" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round">
      <path d="M10.6 14A28 28 0 0 1 53.4 14" opacity="0.6"/><path d="M10.6 14l3 2.6M53.4 14l-3 2.6M32 4v4"/>
      <line x1="32" y1="32" x2="32" y2="10"/><circle cx="32" cy="32" r="2.4" fill="currentColor"/>
      <g fill="currentColor" stroke="none" font-size="10" font-weight="700" text-anchor="middle"><text x="8" y="30">E</text><text x="56" y="30">F</text></g></svg>`;
    this.hand = this.place.querySelector("line")!;
    document.body.append(this.place);
  }

  /** @param share of the tank, or null when he is on nothing */
  show(share: number | null): void {
    this.place.classList.toggle("on", share !== null);
    if (share === null || Math.abs(share - this.at) < 0.004) return;
    this.at = share;
    this.place.classList.toggle("low", share < LOW);
    this.hand.style.transform = `rotate(${((share - 0.5) * SWEEP).toFixed(1)}deg)`;
  }
}
