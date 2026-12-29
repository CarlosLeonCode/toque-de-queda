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
      ["luz_hayuelos", "Hayuelos. Una luz quietica… allá queda gente."],
      ["luz_instituto", "Una sola ventana prendida en el Instituto de Salud. Alguien sigue metiéndole el hombro."],
      ["luz_aeropuerto", "Allá al fondo, el aeropuerto. Todavía esperan que baje un avión."],
    ],
  },
  photo: { words: "Mirar la foto", taken: "Los cuatro, juntos. Te guardas la foto.", give: "Pasarle la foto", given: "Se la pasas por debajo de la puerta. Se oye que la agarra… y deja de golpear." },
  bell: {
    words: "Tocar la campana",
    warns: "Eso se va a oír hasta el otro lado de Bogotá.",
    sure: "Tocarla",
    rung: "Ahora toda la ciudad sabe que alguien sigue vivo.",
    come: "Algo viene subiendo por el camino.",
  },
  book: "Leer el libro de viajes",
} as const;

export const BOOK: Paper = {
  look: "ruled",
  title: "Libro de viajes",
  lines: [
    "Día 2. Subieron treinta y dos, con cobijas. Dicen que duermen en la iglesia.",
    "Día 6. Se acabó la comida arriba. Bajaron treinta y uno.",
    "Día 7. Subí por la que faltaba. Estaba prendiendo velas. Ya no me reconoció.",
    "Día 8. Me metió el diente. La dejé allá arriba: aquí no le hace mal a nadie.",
    "Último viaje. Cuarenta años en esto, y nunca dejé a nadie botado a mitad del cable.",
  ],
  sign: "Efraín",
};
export const PRINT = { lines: ["Recuerdo de Monserrate", "Diciembre del año pasado"], help: "E o Esc guardar" } as const;
