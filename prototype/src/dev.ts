import * as THREE from "three";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import { FreeCamera } from "./freecam";
import type { Game } from "./game";
import type { Horde } from "./horde";
import type { Hud } from "./hud";
import { Belongings } from "./inventory";
import { BAGS, type Group, isKept, ITEM_IDS, type ItemId, kind } from "./items";
import { DISTRICTS, LEVELS } from "./levels";
import type { Player } from "./player";
import { pour, type Position, type Saved, TESTING } from "./save";
import type { Sound, Tune } from "./sound";
import type { Stage } from "./stage";
import { HOMES } from "./story/homes";
import { DOCK } from "./story/refuge";
import { FLIGHT, GOES, planOf } from "./story/script";
import { FIRST_DAY, fresh, LEAVING, type StoryState } from "./story/state";
import type { Story } from "./story/story";
import type { Torch } from "./torch";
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
  torch: Torch;
  sound: Sound;
}

const NOTES = "zompol-fallas";

const CASSETTES: readonly { item: ItemId; label: string; tune: Tune | null }[] = [
  { item: "radio_portatil", label: "Estática (radio)", tune: "estatica" },
  { item: "casete_cumbia", label: "Cumbia", tune: "cumbia" },
  { item: "casete_salsa", label: "Salsa", tune: "salsa" },
  { item: "casete_vallenato", label: "Vallenato", tune: "vallenato" },
  { item: "disco_carranga", label: "Carranga (disco)", tune: "carranga" },
];

const ITEM_GROUPS: readonly { title: string; groups: readonly Group[] }[] = [
  { title: "Armas", groups: ["arma"] },
  { title: "Munición", groups: ["municion"] },
  { title: "Salud", groups: ["salud"] },
  { title: "Ruido, herramientas y moto", groups: ["ruido", "herramienta", "moto"] },
  { title: "Comida y agua", groups: ["comida", "agua"] },
];

export function panel({ game, player, stage, story, horde, travel, controls, hud, camera, views, torch, sound }: Parts): void {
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

  const hours = row("Hora del día");
  for (const [label, phase] of [["Tarde", 0], ["Atardecer", 0.5], ["Noche", 1]] as const) {
    button(hours, label, () => {
      stage.sky.weather.setTime(phase);
      stage.rooms.night = stage.sky.weather.darkness;
      hud.say(`${label} (${Math.round(phase * 100)} %)`, 1800);
    });
  }

  const section = (title: string, open = false) => {
    const details = document.createElement("details"), summary = document.createElement("summary"), body = document.createElement("div");
    details.open = open;
    summary.textContent = title;
    details.append(summary, body);
    root.append(details);
    return { details, body };
  };

  // Helper to sync clothes & bag buttons with live state.
  const wearButtons = new Map<ItemId, HTMLButtonElement>();
  const bagButtons = new Map<number, HTMLButtonElement>();
  const syncGear = () => {
    const worn = new Set(game.belongings.clothes.worn.values());
    for (const [id, it] of wearButtons) it.setAttribute("aria-pressed", String(worn.has(id)));
    for (const [slots, it] of bagButtons) it.setAttribute("aria-pressed", String(game.belongings.pack.size === slots));
  };

  // Atuendos y morrales.
  const outfits = section("Atuendos y morrales", false);
  for (const id of ITEM_IDS.filter((one) => kind(one).part)) {
    const it = document.createElement("button");
    it.type = "button";
    it.textContent = kind(id).name;
    it.title = kind(id).part!;
    it.addEventListener("click", () => {
      const changed = game.belongings.change(id);
      if (changed === false) return hud.say("Primero saca algo del morral para quitar esa prenda", 2600);
      game.dress();
      game.changed();
      syncGear();
      const isOn = [...game.belongings.clothes.worn.values()].includes(id);
      hud.say(`${isOn ? "Puesto" : "Quitado"}: ${kind(id).name}`, 1600);
    });
    wearButtons.set(id, it);
    outfits.body.append(it);
  }
  const bagsRow = document.createElement("div");
  bagsRow.style.marginTop = "6px";
  for (const bag of BAGS) {
    const it = document.createElement("button");
    it.type = "button";
    it.textContent = `${bag.name} (${bag.slots})`;
    it.addEventListener("click", () => {
      if (game.belongings.pack.used > bag.slots + game.belongings.pack.extra) return hud.say("No cabe lo que llevas en ese morral", 2400);
      game.belongings.pack.size = bag.slots;
      game.dress();
      game.changed();
      syncGear();
      hud.say(`Equipado: ${bag.name}`, 1600);
    });
    bagButtons.set(bag.slots, it);
    bagsRow.append(it);
  }
  outfits.details.append(bagsRow);

  // Linterna y luces.
  const lights = section("Linterna y luces", false);
  const removeAll = (ids: readonly ItemId[]) => {
    for (const id of ids) while (game.belongings.pack.remove(id)) {}
    game.changed();
  };
  button(lights.body, "Dar linterna", () => {
    game.give("linterna");
    torch.take(0.1);
    game.changed();
    hud.say("Linterna agregada", 1600);
  });
  button(lights.body, "Prender / apagar", () => {
    if (!game.has("linterna")) return hud.say("No tienes linterna todavía", 1800);
    torch.on = !torch.on;
    hud.say(torch.on ? "Linterna encendida" : "Linterna apagada", 1500);
  });
  button(lights.body, "Velas + fósforos + pilas", () => {
    for (const id of ["velas", "velas", "fosforos", "fosforos", "pilas", "pilas"] as const) game.give(id);
    game.changed();
    hud.say("Velas, fósforos y pilas agregados", 1800);
  });
  button(lights.body, "Quitar luces", () => {
    torch.on = false;
    removeAll(["linterna", "velas", "fosforos"]);
    hud.say("Sin luces: ya puedes probar el aviso de buscar linterna", 2400);
  });

  // Radio y casetes (muestra qué audio existe realmente).
  const media = section("Radio y casetes", false);
  const statusLine = document.createElement("p");
  statusLine.className = "note";
  media.details.insertBefore(statusLine, media.body);
  let stopTune: (() => void) | null = null;
  const tuneButtons: { btn: HTMLButtonElement; tune: Tune | null; label: string }[] = [];
  const syncTunes = () => {
    const ok: string[] = [], missing: string[] = [];
    for (const entry of tuneButtons) {
      const works = entry.tune !== null && sound.has(entry.tune);
      entry.btn.classList.toggle("ok", works);
      entry.btn.classList.toggle("bad", !works);
      entry.btn.textContent = `${works ? "✓" : "✗"} ${entry.label}`;
      (works ? ok : missing).push(entry.label);
    }
    statusLine.textContent = `Audio real: ${ok.length} OK (${ok.join(", ") || "ninguno"})${missing.length ? ` · Sin audio: ${missing.join(", ")}` : ""}`;
  };
  button(media.body, "Kit radio + pilas + casetes", () => {
    game.belongings.pack.grow(16);
    for (const id of ["radio_portatil", "pilas", "pilas", "casete_cumbia", "casete_salsa", "casete_vallenato", "disco_carranga"] as const) game.give(id);
    game.dress();
    game.changed();
    syncGear();
    hud.say("Radio, pilas, 3 casetes y disco de carranga agregados", 2400);
  });
  button(media.body, "Probar palomas", () => {
    sound.flock(new THREE.Vector3(player.position.x, player.position.y + 1, player.position.z));
    hud.say("Probando aleteo real de palomas (CC0)", 1800);
  });
  button(media.body, "Probar clic vacío", () => {
    sound.dryFire();
    hud.say("Probando clic de arma vacía (CC0)", 1800);
  });
  button(media.body, "Probar cinta", () => {
    sound.tape();
    hud.say("Probando cinta al reparar (CC0)", 1800);
  });
  button(media.body, "Probar tema (Bogotá Rain)", async () => {
    await sound.start();
    syncTunes();
    if (!sound.hasTheme) return hud.say("El tema principal no está cargado", 2200);
    stopTune?.();
    stopTune = null;
    sound.previewTheme(true, 0.7);
    hud.say("Probando tema principal: Bogotá Rain", 2400);
  });
  button(media.body, "Detener audio", () => {
    stopTune?.();
    stopTune = null;
    sound.previewTheme(false);
    hud.say("Audio detenido", 1400);
  });
  for (const { item, label, tune } of CASSETTES) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.addEventListener("click", async () => {
      game.give(item);
      game.changed();
      await sound.start();
      syncTunes();
      if (!tune || !sound.has(tune)) {
        return hud.say(`${kind(item).name}: NO tiene archivo de audio cargado (sin soporte en radio.ts/sound.ts)`, 3400);
      }
      stopTune?.();
      sound.previewTheme(false);
      const ahead = new THREE.Vector3(player.position.x - Math.sin(player.yaw) * 1.4, player.position.y + 0.4, player.position.z - Math.cos(player.yaw) * 1.4);
      stopTune = sound.radio(tune, ahead);
      hud.say(`Probando ${label} · el personaje baila en 3ra persona`, 2600);
    });
    tuneButtons.push({ btn, tune, label });
    media.body.append(btn);
  }
  media.details.addEventListener("toggle", () => media.details.open && syncTunes());

  // Todo lo que se puede encontrar, agrupado por tipo.
  const loot = section("Todo el botín (objetos)", false);
  button(loot.body, "Morral 16 + vaciar", () => {
    game.belongings.pack.piles.length = 0;
    game.belongings.pack.grow(16);
    game.dress();
    game.changed();
    syncGear();
    hud.say("Morral grande vacío", 1600);
  });
  button(loot.body, "Todas las armas + balas", () => {
    game.belongings.pack.grow(16);
    for (const id of ITEM_IDS.filter((one) => (kind(one).group === "arma" && one !== "machete_funda") || kind(one).group === "municion")) game.give(id);
    game.dress();
    game.changed();
    syncGear();
    hud.say("Armas y munición entregadas (lo que no cabe queda en el piso)", 2600);
  });
  for (const { title, groups } of ITEM_GROUPS) {
    const sub = document.createElement("details");
    const sum = document.createElement("summary");
    const grid = document.createElement("div");
    sum.textContent = title;
    sub.append(sum, grid);
    for (const id of ITEM_IDS.filter((one) => isKept(one) && one !== "machete_funda" && groups.includes(kind(one).group))) {
      button(grid, kind(id).name, () => {
        const fit = game.give(id);
        game.changed();
        hud.say(`${kind(id).name}${fit ? " en el morral" : " dejado en el piso"}`, 1600);
      });
    }
    loot.details.append(sub);
  }
  syncGear();
  syncTunes();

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
