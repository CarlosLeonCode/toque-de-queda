import { Settings } from "../interface/settings";
import { counts } from "../stats.key";

/** The page of the game, at the root of the site: what it is, before /game. */

const all = <T extends HTMLElement>(what: string): T[] => [...document.querySelectorAll<T>(what)];
const one = <T extends HTMLElement>(what: string): T => document.querySelector<T>(what)!;

/** A phone or a tablet: the game needs a keyboard, so the link is sent to the computer. */
const handheld = matchMedia("(hover: none) and (pointer: coarse)").matches;
document.documentElement.classList.toggle("handheld", handheld);

const told = one("#told");
let hush = 0;
function say(words: string): void {
  told.textContent = words;
  clearTimeout(hush);
  hush = window.setTimeout(() => (told.textContent = ""), 3600);
}

// He may have played before, in this browser.
try {
  if (localStorage.getItem("zompol")) for (const link of all(".play")) link.textContent = "Continuar";
} catch {
  // Then there is nothing to go on with.
}

for (const button of all(".send")) {
  button.addEventListener("click", async () => {
    const url = new URL("/", location.href).href;
    try {
      if (navigator.share) return await navigator.share({ title: "Toque de queda", text: "Para jugar en el computador", url });
      await navigator.clipboard.writeText(url);
      say("Enlace copiado. Ábrelo en tu computador.");
    } catch (error) {
      if ((error as Error).name !== "AbortError") say(`Escríbelo en tu computador: ${location.host}`);
    }
  });
}

// ---------------------------------------------------------------- the trailer
const screen = one<HTMLDialogElement>("dialog");
for (const button of all(".film")) {
  button.addEventListener("click", () => {
    const film = document.createElement("video"), tall = innerHeight > innerWidth;
    film.src = `/landing/${tall ? "trailer-vertical" : "trailer"}.mp4`;
    Object.assign(film, { controls: true, autoplay: true, playsInline: true });
    screen.classList.toggle("tall", tall);
    screen.prepend(film);
    screen.showModal();
  });
}
screen.addEventListener("click", ({ target }) => (target === screen || target instanceof HTMLButtonElement) && screen.close());
// Taken away, so that it stops downloading as well.
screen.addEventListener("close", () => {
  const film = screen.querySelector("video");
  film?.pause();
  film?.removeAttribute("src");
  film?.load();
  film?.remove();
});

// ---------------------------------------------------------------- the same street, before and after
const compare = one(".compare"), range = one<HTMLInputElement>(".compare input");
const divide = (at: number) => compare.style.setProperty("--at", String(Math.min(100, Math.max(0, at))));
range.addEventListener("input", () => divide(range.valueAsNumber));
const follow = ({ clientX }: PointerEvent) => {
  const { left, width } = compare.getBoundingClientRect(), at = ((clientX - left) / width) * 100;
  range.value = String(at);
  divide(at);
};
compare.addEventListener("pointermove", (event) => (event.pointerType === "mouse" || event.buttons > 0) && follow(event));
compare.addEventListener("pointerdown", follow);

// ---------------------------------------------------------------- the backpack
const [name, what] = [one(".about b"), one(".about span")], slots = all<HTMLButtonElement>(".slots button");
for (const slot of slots) {
  const show = () => {
    for (const other of slots) other.setAttribute("aria-pressed", String(other === slot));
    name.textContent = slot.textContent;
    what.textContent = slot.dataset.what!;
  };
  for (const event of ["pointerenter", "focus", "click"]) slot.addEventListener(event, show);
}

// ---------------------------------------------------------------- the visits
if (counts) {
  const settings = new Settings(), count = one("#count");
  for (const id of ["#count", "#counted"]) one(id).hidden = false;
  settings.follow(({ stats }) => count.setAttribute("aria-checked", String(stats)));
  count.addEventListener("click", () => settings.set({ stats: !settings.now.stats }));
  // The page first; what counts it, once it can be seen.
  const start = () => void import("../stats").then(({ Stats }) => new Stats(settings));
  if (document.readyState === "complete") start();
  else addEventListener("load", start);
}
