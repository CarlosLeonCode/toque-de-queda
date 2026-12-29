import type { Paper } from "./sheet";

/** What has been found out in the tower, kept among the flags of the story. */
export const FLAG = {
  log: "torre_minuta",
  key: "torre_llave_aseo",
  fuses: "torre_fusibles",
  lift: "torre_ascensor",
  decree: "torre_decreto",
  cuckoo: "torre_cucu",
  drawer: "torre_cajon",
  letter: "torre_carta",
  photo: "torre_foto",
  flat: "torre_401",
  card: "tarjeta_teleferico",
} as const;

/** The box with the key: storey and door. */
export const BOX = { storey: 7, door: 4 };
/** Amperes from left to right: doors, light, motor. */
export const FUSES = [20, 10, 30] as const;
/** The curfew, in minutes of a dial of twelve hours, and where the clock stopped. */
export const CURFEW = 9 * 60, STOPPED = 4 * 60 + 35;
/** His first day at work: the 27th of September. */
export const LOCK = "2709";

/** Every text of the puzzles is [P]. */
export const PAPERS = {
  log: {
    look: "ruled",
    title: "Minuta de la portería",
    lines: [
      "Día 8. Se quedó quieto el ascensor: saltaron los tres fusibles. Dejé unos nuevos en el cuarto de aseo.",
      "Día 9. Me voy a buscar a los míos. La llave del aseo se la dejo a doña Nubia, la del 704, en su buzón.",
      "Día 10. Nadie ha bajado por el correo.",
    ],
    sign: "Álvaro, portero",
  },
  decree: {
    look: "print",
    title: "Decreto 091",
    lines: ["Toque de queda", "De 9 de la noche a 5 de la mañana, en toda la ciudad.", "Quien salga, sale por su cuenta."],
  },
  letter: {
    look: "ruled",
    title: "A quien abra este cajón",
    lines: [
      "Llévese lo que le sirva. Nosotros nos vamos por los tejados.",
      "No le tengan rabia al señor del 401. Él mismo pidió que lo encerráramos, el Día 9.",
      "El candado es suyo. Le puso la fecha de su primer día de trabajo: decía que fue el más feliz.",
    ],
    sign: "Los del piso 3",
  },
  photo: {
    look: "photo",
    title: "Don Efraín",
    lines: ["Mi primer día", "27 de septiembre"],
  },
  farewell: {
    look: "ruled",
    title: "",
    lines: [
      "Subí y bajé ese cerro cuarenta años.",
      "Allá arriba hay una campana que se oye en toda Bogotá. Si alguien la toca, van a saber que queda gente.",
      "Yo ya no alcancé. La tarjeta todavía sirve.",
    ],
    sign: "Efraín",
  },
} as const satisfies Record<string, Paper>;

export const TEXT = {
  noted: "Anotado en la nota (J)",
  log: { words: "Leer la minuta" },
  boxes: {
    words: "Revisar los buzones",
    title: "Buzones",
    help: "Flechas elegir · Entrar abrir · Esc salir",
    ask: "¿Cuál abres?",
    ours: "El nuestro. Una carta del colegio de Lucía.",
    open: "Ya lo vaciaron.",
    others: ["Recibos vencidos.", "Vacío.", "Propaganda de una pizzería.", "Una carta para alguien que ya no está.", "Una citación a la asamblea."],
    key: "Adentro hay una llave con una etiqueta: ASEO.",
  },
  closet: { words: "Cuarto de aseo", shut: "Está con candado. El portero seguro dejó la llave en algún lado.", unlock: "Abrir con la llave", take: "Recoger los fusibles", took: "Tres fusibles nuevos: de 10, de 20 y de 30." },
  fuses: {
    words: "Mirar los fusibles",
    title: "Fusibles del ascensor",
    help: "Flechas elegir y cambiar · Entrar subir la palanca · Esc salir",
    none: "Faltan los tres fusibles. Así no hay ascensor.",
    places: ["Puertas", "Luz", "Motor"],
    label: ["El más grueso: motor", "El más delgado: luz"],
    lever: "Subir la palanca",
    empty: "Todavía falta alguno.",
    wrong: "Chispazo. Ese no era el orden.",
    right: "El ascensor volvió a andar.",
    done: "Mirar los fusibles",
    after: "Siguen firmes.",
  },
  lift: {
    call: "Llamar el ascensor",
    dead: "No responde. Los fusibles están en el piso 2.",
    coming: "Ya viene.",
    down: "Bajar a la portería",
    up: "Subir al quinto piso",
    warns: "El ascensor suena en todo el edificio.",
    decree: "Leer el decreto",
  },
  cuckoo: {
    words: "Mover las manecillas",
    title: "Reloj cucú",
    note: ["La llave la tiene el cucú.", "Sale a la hora en que nos encerraron."],
    help: "Arriba y abajo, la hora · Izquierda y derecha, los minutos · Esc salir",
    hour: "Hora",
    minute: "Minutos",
    right: "Salió el cucú, con una llave en el pico.",
    done: "Mirar el reloj",
    after: "Las nueve. A esa hora nos encerraron.",
  },
  drawer: { words: "Abrir el cajón", shut: "Está con llave.", opened: "Alguien dejó esto guardado para el que llegara.", letter: "Leer la carta" },
  photo: { words: "Mirar la foto" },
  flat: {
    words: "Mirar el candado",
    title: "Candado del 401",
    help: "Flechas elegir y girar · Esc salir",
    warns: "«No abran el 401.»",
    right: "Abrió.",
    uniform: "Tomar la tarjeta",
    took: "La tarjeta del teleférico de Monserrate.",
    letter: "Leer la carta",
    bath: "Puerta del baño",
    never: "Ahí adentro hay alguien. Ni loco abro esa puerta.",
  },
  /** What the note on J says of all this. */
  clues: {
    title: "En el edificio:",
    log: "La llave del aseo está en el buzón de doña Nubia, la del 704.",
    key: "Abrir el cuarto de aseo, debajo de la escalera de la portería.",
    fuses: "Poner los fusibles del ascensor, en el piso 2.",
    decree: "Toque de queda: de 9 de la noche a 5 de la mañana.",
    cuckoo: "Abrir el cajón del piso 3.",
    letter: "El candado del 401 tiene la fecha del primer día de trabajo de don Efraín.",
    photo: "Su primer día: 27 de septiembre.",
    card: "Tienes la tarjeta del teleférico de Monserrate.",
  },
} as const;
