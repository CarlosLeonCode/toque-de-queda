import type { ItemId } from "../items";
import type { Paper } from "../riddles/sheet";

/** What has happened up there, kept among the flags of the story. With the day after it,
 *  the last one says on which day the bell was rung. */
export const FLAG = { stocked: "cerro_cosas", photo: "foto_familia", given: "foto_lucia", bell: "campana_cerro" } as const;

/** What lies on `spot_1`, `spot_2`… when he comes for the first time. */
export const THINGS: readonly ItemId[] = ["vendas", "agua", "panela", "ruana_doblada", "tamal_cerrado", "velas", "alcohol", "pilas", "queso", "chocolate", "sombrero_suelto", "fosforos"];

/** Whoever does not follow the bell, by the zones that hear it. */
export const DEAF: Record<string, readonly string[]> = { street: ["infectado_senora"], centro: ["centro-1", "centro-2"], centro_oeste: ["centro_oeste-1", "centro_oeste-2"] };

/** Every text is [P]. */
export const TEXT = {
  view: {
    words: "Mirar la ciudad",
    stop: "Dejar de mirar",
    /** The three lights that are left, in the order in which he finds them. */
    lights: [
      ["luz_hayuelos", "Hayuelos. Una luz quieta. Ahí hay gente."],
      ["luz_instituto", "Una sola ventana, en el Instituto de Salud. Alguien sigue trabajando."],
      ["luz_aeropuerto", "Al fondo, el aeropuerto. Todavía esperan un avión."],
    ],
  },
  photo: { words: "Mirar la foto", taken: "Los cuatro. Te guardas la foto.", give: "Pasarle la foto", given: "La pasas por debajo de la puerta. Se oye que la recoge. Deja de golpear." },
  bell: {
    words: "Tocar la campana",
    warns: "Se va a oír en toda la ciudad.",
    sure: "Tocarla",
    rung: "Ya saben que queda alguien vivo.",
    come: "Algo sube por el camino.",
  },
  book: "Leer el libro de viajes",
} as const;

export const BOOK: Paper = {
  look: "ruled",
  title: "Libro de viajes",
  lines: [
    "Día 2. Suben treinta y dos, con cobijas. Van a dormir en la iglesia.",
    "Día 6. Ya no hay comida arriba. Bajan treinta y uno.",
    "Día 7. Subí por la que faltaba. Estaba prendiendo las velas. No me conoció.",
    "Día 8. Me mordió. La dejé arriba: aquí no le hace daño a nadie.",
    "Último viaje. Cuarenta años, y nunca dejé a nadie en la mitad del cable.",
  ],
  sign: "Efraín",
};
export const PRINT = { lines: ["Recuerdo de Monserrate", "Diciembre del año pasado"], help: "E o Esc guardar" } as const;
