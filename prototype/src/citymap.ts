import type { Controls } from "./controls";
import { DISTRICTS, LEVELS, type LevelPlan, type Way } from "./levels";
import type { MoodName } from "./mood";
import type { Stage } from "./stage";
import type { Travel } from "./travel";
import "./citymap.css";

/** One part of the city on the map, whether it is built or not. */
interface Place {
  name: string;
  /** Why one would go. */
  about: string;
  /** The middle of its ground, on a sheet of 1680 by 780 with north up. */
  at: [x: number, y: number];
  /** How high its drawing is. */
  tall: number;
  drawing: string;
}

const box = (x: number, y: number, width: number, height: number, fill: string) => `<rect x="${x}" y="${y}" width="${width}" height="${height}" fill="${fill}"/>`;
const shape = (points: string, fill: string) => `<polygon points="${points}" fill="${fill}"/>`;
const dot = (x: number, y: number, r: number, fill: string) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}"/>`;
const many = (count: number, draw: (i: number) => string) => Array.from({ length: count }, (_, i) => draw(i)).join("");

const [INK, PAPER, CLAY, BRICK, GLASS, LIT, DEEP] = ["#16181d", "#f3ead6", "#c4502c", "#a8482a", "#33506b", "#ffd36b", "#2c6b49"];

/** Rows of windows on a front that stands on the ground; a few of them have light. */
const windows = (x: number, top: number, columns: number, rows: number, wide: number, high: number, lit: number[]) =>
  many(columns * rows, (i) => box(x + (i % columns) * wide, top + Math.floor(i / columns) * high, wide * 0.55, high * 0.5, lit.includes(i) ? LIT : GLASS));
/** A house of the old town: clay roof, door and window. */
const house = (x: number, high: number, wall: string, wood: string) =>
  box(x, -high, 46, high, wall) + box(x, -9, 46, 9, wood) + shape(`${x - 5},${-high + 2} ${x + 5},${-high - 17} ${x + 41},${-high - 17} ${x + 51},${-high + 2}`, CLAY) + box(x + 6, -27, 13, 27, wood) + box(x + 27, -32, 13, 14, INK) + box(x + 25, -18, 17, 4, wood);
const cypress = (x: number, high: number) => `<ellipse cx="${x}" cy="${-high / 2}" rx="8" ry="${high / 2}" fill="${DEEP}"/>`;

/** The whole city, from the hills in the east to the airport in the west: the
 *  order in which one goes through it with the arrows. A part exists as soon as
 *  LEVELS has an entry with its name, or with its name as `district`: nothing has
 *  to change here. Until then it is only drawn. */
const PLACES = {
  monserrate: {
    name: "Monserrate",
    about: "El teleférico todavía anda.",
    at: [1588, 286],
    tall: 92,
    drawing: box(-34, -44, 52, 44, PAPER) + shape("-40,-42 -8,-62 24,-42", CLAY) + box(18, -66, 20, 66, PAPER) + shape("15,-65 28,-84 41,-65", CLAY) + box(23, -58, 10, 14, INK) + box(26.5, -92, 3, 10, PAPER) + box(-15, -22, 14, 22, CLAY),
  },
  candelaria: {
    name: "La Candelaria",
    about: "La casa, los vecinos y las tiendas de la cuadra.",
    at: [1392, 678],
    tall: 126,
    drawing: `<g transform="translate(-14 0)">` + box(-74, -126, 46, 126, BRICK) + box(-74, -126, 46, 7, "#7d3420") + windows(-68, -112, 3, 6, 13, 18, [4, 9, 14]) + house(-36, 46, "#f0b93b", "#1f6f5c") + house(12, 54, "#3d8fc4", "#a8322b") + house(60, 42, "#e9dcc0", "#2c6b49") + "</g>",
  },
  centro: {
    name: "El Centro",
    about: "La Séptima, la Jiménez y, por el bus rojo, San Victorino: remedios, morrales y herramientas.",
    at: [1196, 592],
    tall: 136,
    drawing: box(-76, -92, 36, 92, "#4a86ad") + windows(-71, -84, 2, 6, 16, 14, [3, 6]) + box(-36, -136, 38, 136, PAPER) + many(9, (i) => box(-36, -126 + i * 14, 38, 6, "#b23a2e")) + box(6, -74, 34, 74, "#d98032") + windows(11, -66, 2, 4, 15, 16, [1, 4]) + box(44, -108, 32, 108, "#6e5a9c") + windows(49, -100, 2, 7, 14, 14, [2, 9, 11]) + shape("-22,-20 2,-34 26,-20", "#2fa07a") + box(0, -22, 4, 22, INK) + shape("26,-16 46,-28 66,-16", LIT) + box(44, -18, 4, 18, INK),
  },
  cementerio: {
    name: "El cementerio",
    about: "Silencioso y oscuro. Casi nadie se atreve a entrar.",
    at: [990, 512],
    tall: 96,
    drawing: cypress(-66, 74) + cypress(-48, 58) + cypress(66, 78) + cypress(48, 56) + box(-80, -26, 160, 26, "#cfc5ae") + box(-80, -30, 160, 5, PAPER) + box(-34, -66, 68, 66, PAPER) + shape("-40,-64 0,-88 40,-64", "#d8cdb4") + box(-26, -58, 5, 58, "#bdb298") + box(21, -58, 5, 58, "#bdb298") + `<path d="M-15 0V-32a15 15 0 0 1 30 0V0z" fill="${INK}"/>` + box(-2, -96, 4, 10, PAPER) + box(-6, -93, 12, 4, PAPER),
  },
  instituto: {
    name: "El instituto",
    about: "Nadie entra sin permiso.",
    at: [602, 214],
    tall: 104,
    drawing: box(-66, -72, 84, 72, "#dfe6e4") + box(-66, -72, 84, 8, "#2f8f9d") + many(2, (i) => box(-58, -54 + i * 22, 68, 11, GLASS)) + box(-36, -54, 14, 11, LIT) + box(22, -92, 42, 92, "#2f8f9d") + box(34, -80, 18, 6, PAPER) + box(40, -86, 6, 18, PAPER) + box(-52, -104, 8, 32, "#9aa7a5") + box(-36, -94, 8, 22, "#9aa7a5") + box(-82, -20, 164, 4, "#7d8a88") + many(12, (i) => box(-82 + i * 14.6, -28, 4, 28, "#7d8a88")) + many(4, (i) => box(-24 + i * 12, -12, 12, 7, i % 2 ? INK : "#f7b011")),
  },
  ayuelos: {
    name: "Hayuelos",
    about: "El centro comercial y su barrio: comida, herramientas y materiales.",
    at: [366, 480],
    tall: 100,
    drawing: box(-82, -54, 164, 54, "#e4d7bb") + box(-82, -60, 164, 9, "#c4502c") + box(-24, -76, 48, 76, "#4a86ad") + many(3, (i) => box(-9 + i * 16, -70, 3, 70, PAPER)) + box(-24, -40, 48, 4, PAPER) + many(2, (i) => box(-72 + i * 112, -40, 32, 18, GLASS)) + box(48, -40, 12, 18, LIT) + box(56, -100, 6, 44, "#7d8a88") + dot(59, -88, 15, "#f7b011") + `<path d="M59 -98l8 19h-5l-1 -4h-5l-1 4h-5z" fill="${INK}"/>` + box(-78, -24, 62, 19, "#d8362c") + box(-73, -20, 52, 8, INK) + dot(-65, -4, 5, INK) + dot(-29, -4, 5, INK),
  },
  aeropuerto: {
    name: "El aeropuerto",
    about: "Donde termina la 26. Dicen que queda un último vuelo.",
    at: [178, 160],
    tall: 116,
    drawing: box(-78, -30, 112, 30, "#cfd6d4") + box(-72, -22, 100, 10, GLASS) + shape("46,0 50,-66 66,-66 70,0", "#cfc5ae") + shape("40,-86 76,-86 70,-64 46,-64", GLASS) + box(42, -92, 32, 7, "#c4502c") + `<g transform="translate(-34 -74) rotate(-14)"><path d="M-46 0q0 -9 14 -9h56q16 0 22 9q-6 7 -22 7h-56q-14 0 -14 -7z" fill="${PAPER}"/><path d="M-46 -2l-8 -20h12l12 16z" fill="#f7b011"/><path d="M-4 2l-20 22h12l28 -22z" fill="#bdb298"/>${many(5, (i) => dot(-20 + i * 10, -2, 2, GLASS))}</g>`,
  },
} satisfies Record<string, Place>;

type Zone = keyof typeof PLACES;
/** Districts that are the same place on the map as another one, where one arrives. */
const PART_OF: Partial<Record<LevelPlan["district"], Zone>> = { centro_oeste: "centro" };
/** A district that is not drawn above stops here, in tsc, instead of missing from the map. */
const known: Record<Exclude<LevelPlan["district"], "centro_oeste">, Place> = PLACES;
const ZONES = Object.keys(known) as Zone[];

/** What the map has to know of the story. */
interface Progress {
  readonly day: number;
  has(flag: string): boolean;
}

/** ---- THE STORY SAYS HERE what is open ------------------------------------------
 *  A part of the city opens on the day that leads there, and stays open. The airport
 *  opens with the news of the flight, so that he may repair its lights beforehand. */
const OPENS: Record<Zone, (story: Progress) => boolean> = {
  candelaria: () => true,
  cementerio: ({ day }) => day >= 24,
  centro: ({ day }) => day >= 25,
  ayuelos: ({ day }) => day >= 26,
  instituto: ({ day }) => day >= 31,
  aeropuerto: (story) => story.day >= 31 || story.has("oyo_vuelo"),
  monserrate: () => true,
};
/** It is not even on the map until he has the card. */
const HIDDEN = (zone: Zone, story: Progress) => zone === "monserrate" && !story.has("tarjeta_teleferico");

type State = "here" | "open" | "closed" | "later" | "unbuilt";
const WORDS: Record<State, string> = { here: "Estás aquí", open: "", closed: "Hoy no", later: "Todavía no", unbuilt: "En construcción" };

/** The level where one arrives in a part of the city: under the open sky, if it has one. */
function levelOf(zone: Zone): string | undefined {
  if (LEVELS[zone]) return zone;
  const names = Object.keys(LEVELS).filter((name) => LEVELS[name]!.district === (zone as string));
  return names.find((name) => LEVELS[name]!.light === "sky") ?? names[0];
}

/** The part of the city that a level belongs to. */
const zoneOf = (level: string) => (level in PLACES ? level : (PART_OF[LEVELS[level]!.district] ?? LEVELS[level]!.district)) as Zone;
const nameOf = (zone: Zone) => (DISTRICTS as Partial<Record<Zone, string>>)[zone] ?? PLACES[zone].name;

/** Where Calle 26 is on the sheet: it climbs to the north-west, and the city with it. */
const LEAN = 10;
const avenue = (x: number) => 470 - (1400 - x) * Math.tan((LEAN * Math.PI) / 180);
/** A street across it, by where it crosses, as far north and south as it goes. */
const across = (x: number, north: number, south: number) => {
  const slope = Math.tan((LEAN * Math.PI) / 180), y = avenue(x);
  return `M${x + north * slope} ${y - north}L${x - south * slope} ${y + south}`;
};

/** The name of one, written up along it from so far north of the avenue, on its west side unless told otherwise. */
const beside = (x: number, north: number, name: string, aside = -13) => `<text transform="translate(${x + north * Math.tan((LEAN * Math.PI) / 180) + aside} ${avenue(x) - north}) rotate(${LEAN - 90})">${name}</text>`;

const CITY = `
  <defs>
    <pattern id="blocks" width="58" height="42" patternUnits="userSpaceOnUse" patternTransform="rotate(${LEAN})">
      <rect width="58" height="42" fill="#1d2128"/><rect x="4" y="4" width="50" height="34" rx="3" fill="#262b33"/>
    </pattern>
  </defs>
  <rect x="-2000" y="-2000" width="5600" height="5000" fill="url(#blocks)"/>
  <path d="M700 8l150 26l-16 90l-150 -26z" fill="#22392f"/><path d="M580 510l150 26l-26 150l-150 -26z" fill="#22392f"/><path d="M1010 160l80 14l-14 80l-80 -14z" fill="#22392f"/>
  <path d="M10 -2000V-600C70 -300 -10 -80 44 120S-20 420 30 620S-30 900 20 1400V3000" fill="none" stroke="#2f6d8f" stroke-width="26" stroke-linecap="round"/>
  <path d="M-2000 -2000H-6V-600C54 -300 -26 -80 28 120S-36 420 14 620S-46 900 4 1400V3000H-2000z" fill="#1b2a26"/>
  <g fill="none" stroke-linecap="round">
    <path d="${[1311, 1127, 914, 487, 296].map((x) => across(x, 2000, 2000)).join("")}M-2000 ${avenue(-2000) + 400}L1500 ${avenue(1500) + 400}" stroke="#3a4049" stroke-width="13"/>
  </g>
  <g class="hills" transform="translate(80 0)">
    <path d="M1380 -2000L1396 -900L1420 60L1452 300L1424 520L1470 760L1440 3000H3600V-2000z" fill="#1d3a31"/>
    <path d="M1420 180l52 -110l44 60l40 -90l70 120l60 -60l80 110l90 -140l120 170l130 -120l160 150L3600 160V3000H1450L1426 700L1460 460z" fill="#265041"/>
    <path d="M1440 470l66 -190l34 40l22 -44l78 150l70 -60l110 130l120 -110l150 140L3600 400V3000H1470L1460 870z" fill="#2f6650"/>
    <path d="M1452 800l58 -190l50 70l60 -110l90 160l110 -80l130 120L3600 760V3000H1450z" fill="#265041"/>
    <path d="M1508 278l-30 160" stroke="${PAPER}" stroke-width="3" stroke-dasharray="7 6"/>
    <path d="M1488 282v-26h12v-20l9 -12l9 12v20h14v26z" fill="${PAPER}"/><path d="M1484 258h50l-6 -9h-38z" fill="${CLAY}"/><path d="M1507.500 226v-14h3v14zM1504 220v-3h10v3z" fill="${PAPER}"/>
  </g>
  <g class="streets">
    ${beside(1311, 170, "Carrera Séptima")}${beside(1127, 130, "Avenida Caracas")}${beside(914, 236, "Carrera 30")}${beside(487, 60, "Avenida Boyacá")}${beside(296, 40, "Avenida Ciudad de Cali", 28)}
    <text x="1592" y="196" text-anchor="middle" class="big">Monserrate</text>
    <text transform="translate(66 640) rotate(-84)">Río Bogotá</text>
  </g>
  <g transform="translate(150 570)"><path d="M0 -44l13 40l-13 -9l-13 9z" fill="${PAPER}"/><text class="north" y="24" text-anchor="middle">N</text></g>`;

const pin = (x: number, y: number) =>
  `<g class="pin" transform="translate(${x} ${y})"><g><path d="M-74 -46h148a8 8 0 0 1 8 8v22a8 8 0 0 1 -8 8h-62l-12 14l-12 -14h-62a8 8 0 0 1 -8 -8v-22a8 8 0 0 1 8 -8z"/><text y="-20" text-anchor="middle">${WORDS.here}</text></g></g>`;
const lane = (from: number, colour: string, width: number, more = "") => `<path d="M${from} ${avenue(from)}L1492 ${avenue(1492)}" stroke="${colour}" stroke-width="${width}" stroke-linecap="round" ${more}/>`;

/** The avenue that crosses the city: only drawn, nobody goes there. */
const ROAD = `<g class="road">
    ${lane(206, INK, 30)}${lane(206, "#f7b011", 20, 'class="lane"')}${lane(214, INK, 2.5, 'stroke-dasharray="16 14" style="stroke-linecap:butt"')}
    <text class="label" transform="translate(560 ${avenue(560) + 38}) rotate(${LEAN})">Calle 26</text>
  </g>`;

/** A long name takes two lines, or it would run over the streets beside it. */
const lines = (name: string): string[] => {
  if (name.length < 17) return [name];
  const spaces = [...name.matchAll(/ /g)].map((space) => space.index).sort((a, b) => Math.abs(a - name.length / 2) - Math.abs(b - name.length / 2));
  return spaces.length ? [name.slice(0, spaces[0]), name.slice(spaces[0]! + 1)] : [name];
};
const DOWN = 30;

const drawn = (zone: Zone): string => {
  const { at, tall, drawing } = PLACES[zone], name = lines(nameOf(zone));
  return `<g class="place" data-zone="${zone}" role="button" tabindex="-1" transform="translate(${at})">
    <rect class="near" x="-108" y="${-tall - 14}" width="216"/>
    <ellipse class="ground" rx="90" ry="14"/>
    <g class="drawing">${drawing}</g>
    ${name.map((line, i) => `<text class="name" y="${48 + i * DOWN}" text-anchor="middle">${line}</text>`).join("")}<text class="state" y="${72 + (name.length - 1) * DOWN}" text-anchor="middle"></text>
    ${pin(0, -tall - 12)}
  </g>`;
};

/** The city on one sheet: where he is, and where he can go. While it is open the
 *  pointer is free, every key is its own, and the world waits. */
export class CityMap {
  /** Whether he is free to stop and look at it. */
  free: () => boolean = () => true;
  shown = false;
  private readonly sheet = document.createElement("section");
  private zone: Zone = "candelaria";
  /** The way that he was about to take, when he did not only want to look. */
  private way: Way | null = null;

  constructor(
    private readonly stage: Stage,
    private readonly controls: Controls,
    private readonly travel: Travel,
    private readonly story: Progress,
  ) {}

  /** @param way where he comes from it: its destination is chosen already */
  open(way: Way | null = null): boolean {
    if (this.shown || !this.free()) return false;
    if (!this.sheet.isConnected) this.build();
    this.shown = true;
    this.way = way;
    this.sheet.classList.remove("leaving");
    this.sheet.classList.add("on");
    for (const place of this.sheet.querySelectorAll<SVGGElement>(".place")) {
      const zone = place.dataset.zone as Zone, state = this.state(zone);
      place.dataset.state = state;
      place.style.display = this.there(zone) ? "" : "none";
      const words = state === "here" ? "" : WORDS[state];
      place.querySelector(".state")!.textContent = words;
      place.querySelector(".near")?.setAttribute("height", `${PLACES[zone].tall + (words ? 104 : 78) + (place.querySelectorAll(".name").length - 1) * DOWN}`);
      place.setAttribute("aria-label", [nameOf(zone), WORDS[state]].filter(Boolean).join(". "));
    }
    this.sheet.querySelector<SVGElement>(".streets .big")!.style.display = this.there("monserrate") ? "none" : "";
    this.controls.suspend(this.key, true);
    this.choose(way ? zoneOf(way.level) : this.here);
    return true;
  }

  /** @param leaving it stays until the cover of the trip hides it */
  close(leaving = false): void {
    if (!this.shown) return;
    this.shown = false;
    this.sheet.classList.toggle("leaving", leaving);
    this.sheet.classList.remove("on");
    (document.activeElement as HTMLElement | null)?.blur();
    this.controls.resume();
  }

  private get here(): Zone {
    return zoneOf(this.stage.level.name);
  }

  private there(zone: Zone): boolean {
    return zone === this.here || !HIDDEN(zone, this.story);
  }

  private state(zone: Zone): State {
    if (zone === this.here) return "here";
    if (!levelOf(zone)) return "unbuilt";
    // On Day 0 nobody leaves the neighbourhood.
    const today: MoodName = this.stage.sky.weather.name;
    if (today !== "dia23") return zone === "candelaria" ? "open" : "closed";
    return OPENS[zone](this.story) ? "open" : "later";
  }

  private readonly key = (event: KeyboardEvent): void => {
    const { code } = event;
    // The browser would press what has the focus, or scroll.
    if (!event.metaKey && !event.ctrlKey && !/^F\d/.test(code)) event.preventDefault();
    if (code === "ArrowLeft" || code === "KeyA") return this.step(1);
    if (code === "ArrowRight" || code === "KeyD") return this.step(-1);
    if (code === "ArrowUp" || code === "KeyW") return this.over(-1);
    if (code === "ArrowDown" || code === "KeyS") return this.over(1);
    if (event.repeat) return;
    if (code === "Escape" || code === "KeyM") return this.close();
    if (code === "Enter" || code === "NumpadEnter" || code === "Space" || code === "KeyE") this.go();
  };

  /** Along the avenue, to the west with 1. */
  private step(by: number): void {
    const zones = ZONES.filter((zone) => this.there(zone)), next = zones[zones.indexOf(this.zone) + by];
    if (next) this.choose(next);
  }

  /** The nearest one further up or down the sheet, to the south with 1. */
  private over(way: number): void {
    const [x, y] = PLACES[this.zone].at;
    const far = (zone: Zone) => Math.abs(PLACES[zone].at[0] - x);
    const next = ZONES.filter((zone) => this.there(zone) && (PLACES[zone].at[1] - y) * way > 60).sort((a, b) => far(a) - far(b))[0];
    if (next) this.choose(next);
  }

  private choose(zone: Zone): void {
    const { sheet } = this, state = this.state(zone);
    this.zone = zone;
    for (const place of sheet.querySelectorAll<SVGGElement>(".place")) {
      const chosen = place.dataset.zone === zone;
      place.classList.toggle("chosen", chosen);
      if (chosen) place.focus({ preventScroll: true });
    }
    sheet.querySelector("h3")!.textContent = nameOf(zone);
    sheet.querySelector("footer p")!.textContent = PLACES[zone].about;
    const go = sheet.querySelector<HTMLButtonElement>(".go")!, why = sheet.querySelector<HTMLElement>(".why")!;
    go.hidden = state !== "open";
    why.hidden = state === "open";
    why.textContent = WORDS[state];
  }

  private go(): void {
    const { zone, way } = this;
    if (this.state(zone) !== "open") return;
    this.close(true);
    if (way && zoneOf(way.level) === zone) return void this.travel.go(way);
    void this.travel.go({ level: levelOf(zone)! });
  }

  private build(): void {
    const { sheet } = this;
    sheet.id = "citymap";
    sheet.setAttribute("role", "dialog");
    sheet.setAttribute("aria-label", "Mapa de Bogotá");
    sheet.innerHTML = `
      <svg viewBox="0 0 1680 780">${CITY}${ROAD}${ZONES.map(drawn).join("")}</svg>
      <header><h2>Bogotá<small>La Novena</small></h2><button class="small shut" type="button">Cerrar <kbd>Esc</kbd></button></header>
      <footer>
        <div><h3 aria-live="polite"></h3><p></p></div>
        <button class="go" type="button">Ir <kbd>Entrar</kbd></button><strong class="why"></strong>
        <small><kbd>←</kbd> <kbd>→</kbd> o el ratón eligen</small>
      </footer>`;
    sheet.querySelector(".shut")!.addEventListener("click", () => this.close());
    sheet.querySelector(".go")!.addEventListener("click", () => this.go());
    for (const place of sheet.querySelectorAll<SVGGElement>(".place")) {
      place.addEventListener("click", () => this.choose(place.dataset.zone as Zone));
      place.addEventListener("dblclick", () => this.go());
    }
    document.body.append(sheet);
    sheet.getBoundingClientRect(); // or it would not fade in the first time
  }
}
