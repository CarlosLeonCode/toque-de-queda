import type * as THREE from "three";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import { FreeCamera } from "./freecam";
import type { Game } from "./game";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import { Belongings } from "./inventory";
import type { ItemId } from "./items";
import { DISTRICTS, LEVELS } from "./levels";
import type { Player } from "./player";
import { pour, type Position, type Saved, TESTING } from "./save";
import type { Stage } from "./stage";
import { HOMES } from "./story/homes";
import { DOCK } from "./story/refuge";
import { FLIGHT, GOES, planOf } from "./story/script";
import { FIRST_DAY, fresh, LEAVING, type StoryState } from "./story/state";
import type { Story } from "./story/story";
import type { Travel } from "./travel";
import "./dev.css";

/** For whoever tests the game: `?dev` in the address opens a panel beside the cover
 *  that goes to any day and any part of the city. It has a game of its own, and none
 *  of this is in what gets published. */

/** Right before the dose is given. */
const END = "final";
/** What happened on each day, for those that come after it. */
const PAST: Record<number, readonly string[]> = {
  24: ["perro_enterrado"],
  26: ["llegada_hayuelos", "mudanza"],
  27: ["entrando", "entraron", "lucia_escondida"],
  28: ["aporte_ayuelos", "paso_cerrado"],
  29: ["medicinas_rincon", "sabe_dosis", "se_quedo"],
  30: ["oyo_vuelo", "sale_maleta", "salida_instituto"],
  31: ["dosis", "salieron", "madre_herida"],
};
const ON_BOARD = ["lucia_afuera", "en_terminal", "paso_control", "elige"];
const BEFORE_PLANE: Position = { level: "aeropuerto", x: -1006, y: -4.85, z: 869.6, yaw: 0 };

const PACK = 16;
const KIT: readonly ItemId[] = ["linterna", "machete", "revolver", "balas_revolver", "balas_revolver", "vendas", "vendas", "vendas", "alcohol", "fosforos", "fosforos", "velas", "botella", "botella", "radio_portatil", "casete_salsa", "pilas"];
const FOOD: readonly (readonly [ItemId, number])[] = [["atun", 9], ["arepas", 9], ["agua", 9]];

function homeOn(day: number): StoryState["home"] {
  return day <= LEAVING ? "tower" : day <= GOES ? "ayuelos" : day < FLIGHT ? "instituto" : "aeropuerto";
}

function gameOf(day: number, end: boolean): Saved {
  const home = homeOn(day), { level, wake, bag } = HOMES[home], arrives = day === LEAVING + 1;
  const belongings = new Belongings(), { pack, stores } = belongings;
  pack.grow(PACK);
  for (const id of KIT) pack.add(id);
  for (const [id, count] of FOOD) stores[home === "tower" ? "alacena" : "maleta"].add(id, count);
  const flags = Object.entries(PAST).flatMap(([past, all]) => (Number(past) < day ? all : []));
  const story: StoryState = {
    ...fresh(),
    opening: null,
    day,
    home,
    awake: end,
    bag: home === "tower" ? "none" : arrives ? DOCK.bag : home === "ayuelos" ? "hidden" : { level, ...bag! },
    flags: [...flags, ...(end ? ON_BOARD : [])],
  };
  const at = end ? BEFORE_PLANE : arrives ? { level, ...DOCK.him } : wake && { level, ...wake };
  return { at, open: [], shut: [], taken: [], dropped: [], ...pour(belongings), wear: [], rounds: [["revolver", 3]], finished: [], vehicles: [], wounds: 0, story };
}

/** The game that the address asks for, or the one that was kept. */
export function prepared(saved: Saved | null): Saved | null {
  if (!TESTING) return saved;
  const address = new URL(location.href), asked = address.searchParams.get("dia");
  if (asked === null) return saved;
  // Once only: loading the page again goes on from where he is.
  address.searchParams.delete("dia");
  history.replaceState(null, "", address);
  const day = asked === END ? FLIGHT : Number(asked);
  if (day === 0) return null; // a new game, from its first picture
  return day >= FIRST_DAY && day <= FLIGHT ? gameOf(day, asked === END) : saved;
}

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  story: Story;
  horde: Horde;
  travel: Travel;
  controls: Controls;
  hud: Hud;
  camera: THREE.PerspectiveCamera;
  views: Views;
}

const NOTES = "zompol-fallas";

export function panel({ game, player, stage, story, horde, travel, controls, hud, camera, views }: Parts): void {
  if (!TESTING) return;
  const root = document.createElement("aside");
  root.id = "dev";
  root.setAttribute("aria-label", "Modo de prueba");
  document.body.append(root);

  const row = (title: string) => {
    const head = document.createElement("h2"), body = document.createElement("div");
    head.textContent = title;
    root.append(head, body);
    return body;
  };
  const button = (into: HTMLElement, words: string, act: (it: HTMLButtonElement) => void) => {
    const it = document.createElement("button");
    it.type = "button";
    it.textContent = words;
    it.addEventListener("click", () => act(it));
    into.append(it);
  };
  const flip = (it: HTMLButtonElement) => {
    const on = it.getAttribute("aria-pressed") !== "true";
    it.setAttribute("aria-pressed", String(on));
    return on;
  };

  const flying = new FreeCamera({ camera, controls, views, player, stage, horde });
  const maps = row("Ver los mapas");
  button(maps, "Cámara libre (G)", () => {
    controls.start();
    flying.enter();
  });

  const go = (day: string) => location.assign(`?dev&dia=${day}`);
  const days = row("Empezar en el día");
  button(days, "0", () => go("0"));
  for (let day = FIRST_DAY; day <= FLIGHT; day++) button(days, String(day), () => go(String(day)));
  button(days, "Antes de elegir el final", () => go(END));

  const zones = row("Ir a una zona");
  for (const level of ["street", "tower", "cementerio", "centro", "centro_oeste", "ayuelos", "instituto", "aeropuerto", "monserrate"]) {
    button(zones, level === "tower" ? "La torre" : DISTRICTS[LEVELS[level]!.district], () => {
      controls.start();
      void travel.go({ level }).then(() => flying.on && flying.enter());
    });
  }

  const help = row("Ayudas");
  const roam = horde.update.bind(horde), move = game.move.bind(game);
  button(help, "Infectados quietos", (it) => (horde.update = flip(it) ? () => {} : roam));
  button(help, "Caminar rápido", (it) => {
    const times = flip(it) ? 3 : 1;
    game.move = (dt) => move(dt * times);
  });
  button(help, "Curarme", () => game.wounds.set(0));
  button(help, "Lo que pide el día", () => {
    for (const { met } of planOf(story.day).needs) if ("item" in met) for (let i = 0; i < met.count; i++) game.give(met.item);
  });

  const faults = row("Fallas marcadas con P");
  const list = document.createElement("pre");
  const kept = (): string[] => JSON.parse(localStorage.getItem(NOTES) ?? "[]") as string[];
  const show = (all: readonly string[]) => (list.textContent = all.length ? all.map((one, i) => `${i + 1}. ${one}`).join("\n") : "Ninguna todavía.");
  const keep = (all: string[]) => (localStorage.setItem(NOTES, JSON.stringify(all)), show(all));
  faults.before(list);
  show(kept());
  button(faults, "Copiar todas", (it) => void navigator.clipboard.writeText(list.textContent!).then(() => (it.textContent = "Copiadas"), () => (it.textContent = "No se pudo copiar")));
  button(faults, "Borrar", () => keep([]));

  const { onPress, onPlaying } = controls;
  controls.onPress = (code) => {
    if (code === "KeyG") return flying.enter();
    if (code !== "KeyP") return onPress(code);
    const { x, y, z } = player.position, all = [...kept(), `Día ${story.day}, ${stage.at(x, z)} (${[x, y, z].map((v) => v.toFixed(1)).join(", ")}) mira ${player.yaw.toFixed(2)}`];
    keep(all);
    hud.say(`Falla ${all.length} marcada`, 2400);
  };
  controls.onPlaying = (mode) => {
    root.hidden = mode !== null;
    onPlaying(mode);
  };
}
