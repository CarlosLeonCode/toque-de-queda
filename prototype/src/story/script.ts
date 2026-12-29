import type { ItemId } from "../items";
import { AWAY, type Step, type StoryState } from "./state";

/** The day on which they leave the refuge, and what is set when they have: the next
 *  stage begins with it. "echados" besides says that they were thrown out. */
export const GOES = 30, LEFT = "salida_instituto";
/** The day in the institute, and the one of the last flight. */
export const DOSE_DAY = 31, FLIGHT = 32;
import type { Task } from "./task";
import type { Mouth } from "./types";

/** What every day asks for and everything that the story says, so that both can be
 *  changed in one place. Natural Colombian/Bogotano Spanish, short lines. Whoever
 *  plays knows since the cards before Day 23 that the dog bit Lucía. At home they
 *  do not talk about it, and nobody else is told: he never lies, he leaves it unsaid. */

/** One line of the note, crossed out as soon as it is met. */
export interface Need {
  line: string;
  /** He has or had so many of something, at home and on him, or something has happened. */
  met: { item: ItemId; count: number } | { flag: string; or?: string };
  /** Only once everything before it is done. */
  then?: true;
}

export interface DayPlan {
  /** What takes him out, besides the food that every day asks for. */
  needs: readonly Need[];
  /** Lucía knocks however much she has eaten, unless she sleeps. */
  knocks?: true;
  /** What the mother says in the dark, before that day begins. */
  night?: string;
  /** Said when he gets up. */
  wakes?: string;
}

export const BURY: Need = { line: "Enterrar al perro en el cementerio.", met: { flag: "perro_enterrado" } };

export const DAYS: Record<number, DayPlan> = {
  // The cupboard: the whole day is learned, and nothing else is asked for.
  23: { needs: [] },
  // The dog.
  24: {
    needs: [BURY, { line: "Conseguir una pata de cabra.", met: { item: "pata_de_cabra", count: 1 } }],
    wakes: "Lucía volvió a golpear de madrugada. Hoy toca enterrar al perro en el cementerio y traer con qué abrir puertas.",
  },
  // Let her sleep.
  25: {
    needs: [{ line: "Un sedante, en El Centro.", met: { item: "sedante", count: 1 } }, { line: "Darle el sedante a Lucía.", met: { flag: "lucia_duerme" }, then: true }],
    knocks: true,
    wakes: "No paró de golpear en toda la noche. Si no la dormimos con un sedante, los vecinos se van a dar cuenta.",
  },
  // Leaving.
  26: {
    needs: [{ line: "La llave de la moto, en El Centro.", met: { item: "llave_moto", count: 1 } }, { line: "Gasolina.", met: { item: "gasolina", count: 1 } }, { line: "Irnos para Hayuelos.", met: { flag: AWAY }, then: true }],
    knocks: true,
    wakes: "En la torre ya no aguantamos otro día. Dicen que en Hayuelos hay un refugio con comida y muros.",
  },
  // The rule: in with her, unseen.
  27: {
    needs: [
      { line: "Un sedante, para que entre dormida en la maleta.", met: { flag: "lucia_duerme", or: "entraron" } },
      { line: "Pasar la entrada. Hay que aportar algo de comer.", met: { flag: "entraron" } },
      { line: "Esconderla en el cuarto de la bodega.", met: { flag: "lucia_escondida" } },
    ],
    knocks: true,
    wakes: "«Cero infectados», dice el letrero. Si queremos entrar, Lucía tiene que pasar dormida y sin hacer ruido.",
  },
  // A place among them.
  28: {
    needs: [{ line: "Lo del tablero: harina, leche y panela.", met: { flag: "aporte_ayuelos" } }, { line: "Cerrar el portón del conjunto, en el barrio.", met: { flag: "paso_cerrado" } }],
    knocks: true,
    night: "«Aquí hay sopita caliente y agua limpia. Por una noche, no quiero pensar en nada más.»",
    wakes: "Aquí nadie vive gratis. Toca aportar a la olla común y asegurar el portón antes de que oscurezca.",
  },
  // The doctor.
  29: {
    needs: [
      { line: "Medicinas para el doctor: en la droguería y el CAI.", met: { flag: "medicinas_rincon" } },
      { line: "Quedarme un rato con Lucía, junto a la puerta.", met: { flag: "se_quedo" }, then: true },
    ],
    knocks: true,
    night: "«Hoy le mentí en la cara a una señora que me prestó su cobija. Ya no sé qué da más miedo.»",
    wakes: "El doctor Rincón preguntó por mí. Algo notó… mejor llevarle lo que necesita y escuchar qué sabe.",
  },
  // The last flight.
  30: {
    needs: [
      { line: "Oír qué alcanzaron a decir en el radio.", met: { flag: "oyo_vuelo" } },
      { line: "Sacar a Lucía. Van a esculcar los cuartos.", met: { flag: "sale_maleta" }, then: true },
      { line: "Salir por la inspección.", met: { flag: LEFT }, then: true },
    ],
    knocks: true,
    night: "«Al otro lado de la pared duerme un bebé. ¿Y si les decimos la verdad antes de que sea tarde?»",
    wakes: "Lucía no pegó ojo. El sedante ya no le hace efecto, y en el radio están hablando del último vuelo.",
  },
  // The dose; whoever sleeps without it has the same day again.
  31: {
    needs: [{ line: "La dosis. Está en frío, en el laboratorio 3.", met: { flag: "dosis" } }, { line: "Salir por la puerta de atrás.", met: { flag: "salieron" }, then: true }],
    knocks: true,
    wakes: "Pasamos la noche apretados en la caseta del instituto. Adentro quedó una sola dosis… y es lo único que tenemos.",
  },
  // The last day.
  32: {
    needs: [
      { line: "Sacar a Lucía de la maleta.", met: { flag: "lucia_afuera" } },
      { line: "De la mano, hasta la puerta 34 y el avión.", met: { flag: "elige" }, then: true },
      { line: "Una sola dosis.", met: { flag: "final" }, then: true },
    ],
    knocks: true,
    wakes: "El aeropuerto. Ya casi cae la noche y solo queda un avión encendido en la pista.",
  },
};

/** Whoever is not ready for the next stage has the last day of this one again. */
export const LAST = Math.max(...Object.keys(DAYS).map(Number));
export const planOf = (day: number): DayPlan => DAYS[Math.min(day, LAST)]!;

export const NAMES: Record<Mouth, string> = { lucia: "Lucía", madre: "La mamá", padre: "Tú" };

export const NOTE = {
  title: (day: number) => `Día ${day}`,
  food: ["Comida para tres.", "Comida para tres. Va una.", "Comida para tres. Van dos.", "Comida para tres."] as const,
  water: "Agua.",
  both: "Comida para tres y agua.",
  share: "Repartir la comida.",
  plate: "Llevarle el plato a Lucía.",
  sleep: "Dormir.",
  /** Of those who have not eaten while there is still something. */
  left: (who: readonly Mouth[]) => (who.length > 1 ? "Falta que coman los demás." : { lucia: "Falta Lucía.", madre: "Falta la mamá.", padre: "Faltas tú." }[who[0]!]),
};

export const TEXT = {
  card: (day: number) => `DÍA ${day}`,
  first: "La mamá: No queda ni un grano para hoy, mijo. Baje a buscar comida —y si ve una linterna, cójala antes de que caiga la noche. Yo le hago guardia a Lucía.",
  /** Before the first day. */
  opening: {
    intro: [
      "En Bogotá, después de la pandemia, la gente se acostumbró a vivir entre alertas y olas nuevas.",
      "Cuando empezó la novena ola, en La Candelaria casi nadie le paró bolas. Las tiendas abrieron como cualquier día.",
      "Esa tarde bajé con mi esposa, mi hija Lucía y el perro… solo por lo del almuerzo.",
    ] as const,
    /** Why the tower, the map and the rest have to wait. */
    first: { lunch: "Primero, el almuerzo.", hide: "Primero, Lucía.", dog: "Primero, el perro." },
    pack: "Hoy solo llevas la bolsa del mercado.",
    shop: { words: "Comprar lo del almuerzo", says: ["Doña Rosa: ¿Lo de siempre, vecino? Perdón que lo atienda así, es que el sobrino amaneció como maluco. Puro sereno, digo yo."] },
    arepa: { words: "Recoger la arepa", says: ["Don Hernando: Y esta otra para Lucía, que es la ñapa.", "Don Hernando: Perdóneme la tos, vecino. Estoy medio maluco desde anoche."] },
    /** She laughs and runs to another place. */
    heard: ["Una risita. Lucía te oyó y se voló a otro lado.", "Otra risita. Así no: agáchate con C y llegas pasito."] as const,
    early: { words: "Llamar a Lucía", says: "Lucía: ¡No vale, todavía no!" },
    found: { words: "¡Te encontré!", says: ["Lucía: ¡Qué trampa! No lo oí ni llegar.", "Lucía: Papi, el perro se salió para la plaza y no ha vuelto."] },
    dog: { words: "Cargar al perro", says: ["La vecina: Algo le metió el diente. Tenga, envuélvalo en esta cobijita."] },
    enter: "Entrar a la torre",
    door: ["La mamá: ¡Ay, Dios! Está mordido… ¿y si lo dejamos abajo en la portería?", "Lucía: Papi, porfa, déjelo entrar."] as const,
    lets: "Dejarlo entrar",
    cards: [
      "Por no dejarlo en la calle, metimos al perro herido a la casa.",
      "A los nueve días cerraron la ciudad. Sin luz por las noches, y con toque de queda.",
      "A los veinte, el perro se puso agresivo. Antes de morir, mordió a Lucía.",
      "No se murió. Quedó encerrada en el cuarto… y ya no nos reconoce.",
      "Cuando le da hambre, golpea la puerta. Y esa bulla atrae a los de afuera.",
      "Hoy es el Día 23. Nadie puede saber lo que pasa aquí adentro.",
    ] as const,
  },
  table: {
    words: "Repartir la comida",
    later: "Mirar la mesa",
    done: "Ya comieron.",
    empty: "No hay nada que se coma frío.",
    /** By how many have got a plate. */
    served: ["", "Alcanzó para uno.", "Alcanzó para dos.", "Alcanzó para los tres."] as const,
    dry: "Sin agua, nadie se repone.",
  },
  plates: {
    title: "Repartir la comida",
    food: "Se come frío",
    table: "La mesa",
    count: (left: number) => (left < 1 ? "no queda más" : left === 1 ? "queda 1 ración" : `quedan ${left} raciones`),
    water: "Agua",
    none: "Nada",
    serve: "Servir",
    help: "Flechas y Entrar, o clic: poner y quitar · Esc cierra",
    had: "Ya comió hoy",
    poured: "Ya está en la mesa",
    lacks: "No queda más comida",
    dry: "No hay agua",
    first: "Pon algo en un plato",
    full: "Los tres platos están servidos",
    hungry: ["", "ayer no comió", "lleva dos días sin comer", "lleva días sin comer"] as const,
    yours: ["", "ayer no comiste", "llevas dos días sin comer", "llevas días sin comer"] as const,
  },
  door: {
    words: "Puerta de Lucía",
    leave: "Dejar el plato",
    left: "Le dejas el plato.",
    /** She has walked up and down until now, or knocked. */
    calm: ["Deja de caminar. Se le siente más tranquila.", "Deja de golpear. Al fin se calma."] as const,
    back: "El plato volvió vacío. Tiene arañazos por el borde.",
    /** What he hears there: nothing, steps, knocks. */
    hears: ["Ahora no.", "Se oye que va y viene.", "No para de golpear."] as const,
    hadIt: "Ya está tranquila.",
    asleep: "Se quedó dormida.",
    /** In the refuge: nobody may see a plate before that door. */
    passed: "Le pasas el plato pasito y cierras.",
    closet: "Cuarto de las escobas",
    /** From Day 30 on, with a sedative in the backpack. */
    useless: "Ya no le hace ni cosquillas.",
    /** What the doctor said is true. */
    stays: "Te sientas pegado a la puerta. Al fin se le oye respirar parejo.",
    bag: "Mirar la maleta",
    soothe: "Darle el sedante",
    /** By how many she had before: every one lasts less. */
    soothed: ["Se lo pasas con agua. Al ratico, silencio.", "Se lo pasas con agua. Esta vez se demora más en caer.", "Se lo pasas con agua. Ya casi no le coge."] as const,
  },
  dog: {
    take: "Cargar al perro",
    taken: "Va envuelto en su cobija. 1 lo deja en el piso",
    first: "Primero, el plato de Lucía.",
    arms: "Lo llevas en los brazos.",
    leave: "Dejarlo aquí",
    look: "Mirar el rincón",
    /** With him laid down there, and without. */
    needs: "Sin pala no hay cómo. El jardinero dejaba una en su caseta.",
    here: "Aquí, pegado al muro.",
    dig: "Cavar",
    buried: "Ahí queda.",
  },
  shovel: { take: "Coger prestada la pala", back: "Devolver la pala", busy: "Tienes las dos manos ocupadas." },
  /** In Hayuelos with all it takes, but still on the motorbike. */
  loading: "Cargando…",
  arrives: "Hayuelos. Aquí toca bajarse.",
  /** The flat, once they have left it. */
  gone: { table: "Quedaron solo las migajas.", door: "No quedó nada.", bed: "Aquí ya no dormimos." },
  bag: {
    take: "Llevar la maleta",
    awake: "Está despierta. Se va a sentir el ruido.",
    taken: "No pesa nada. 1 la deja en el piso",
    hide: "Esconder la maleta",
    hidden: "Queda atrás de las escobas. Cierras la puerta sin hacer bulla.",
    first: "Primero ella.",
  },
  check: {
    words: "Pasar la revisión",
    first: "Centinela: Primero la requisa, vecino.",
    empty: "Centinela: Aquí el que entra aporta. Aunque sea una panela.",
    guard: {
      arms: "Centinela: Suba las mangas. Los dos brazos, por favor.",
      /** While Lucía sleeps, and while she can be heard. */
      calm: ["Centinela: Listo, al fondo. Dos baldes de agua por familia.", "Centinela: Aquí no entra ni uno infectado. Sigan."] as const,
      noise: ["Centinela: ¿Y esa bulla ahí adentro?", "Centinela: … Sigan. Yo paso a mirar luego."] as const,
    },
    mother: { water: "La mamá: ¿Tendrá un poquito de agua? Llevamos todo el día dando vueltas.", children: "La mamá: ¿Y sí hay niños acá? Qué alivio volver a oírlos.", noise: "La mamá: Un frasco, perdón. Se nos rodó en la maleta." },
  },
  secret: {
    watched: "Te están echando ojo. Mejor espérate.",
    /** What E offers at her door while somebody looks. */
    despite: (words: string) => `${words}, así te estén mirando`,
  },
  doctor: [
    "Rincón: Yo trabajé en el instituto antes del cierre. Allá quedó una dosis experimental. Una sola.",
    "Rincón: El sedante ya no la está durmiendo como antes. Tranquilo… yo también lo noté.",
    "Rincón: A ella no la calma la comida. La calma oír su voz y saber que usted sigue ahí.",
  ],
  radio: {
    words: "Oír el radio",
    lines: [
      "Radio: … último vuelo desde el aeropuerto. Sale antes de que amanezca. No hay otro.",
      "El del radio: Ahora sí se oyó clarito. Nos vamos esta noche.",
      "El de la libreta: Nadie sale sin revisión. Primero esculcamos los cuartos, uno por uno.",
    ],
  },
  leave: {
    out: "Sacar la maleta",
    outside: "Adentro está golpeando. Afuera toca llevarla como si fuera ropa.",
    quiet: "Pesa como ropa doblada. Ni un ruido.",
    go: "Por la inspección, antes de que empiecen a esculcar.",
    first: "Centinela: Un momento, venga acá.",
    words: "Salir",
    guard: { quiet: "Centinela: ¿Ustedes también se van a pegar la vuelta?", noise: "Centinela: Esa maleta se mueve." },
    mother: { quiet: "La mamá: Nos están esperando.", noise: "La mamá: Déjela en paz. Es mi hija." },
    end: { helped: "Centinela: Corran. Yo aquí no vi nada.", quiet: "Centinela: Que les rinda, y cuídense.", noise: "Centinela: Salgan. Ya. Y lo de la olla se queda." },
    dose: "Rincón: Al instituto. Queda una sola dosis.",
  },
  found: {
    who: "¿Y usted con quién habla ahí adentro?",
    mother: "La mamá: Con mi hija. Ya nos vamos.",
    /** In the dark. */
    night: "«Ahí adentro hay alguien escondido. ¡Abran esa puerta!»",
    dose: "El doctor alcanzó a avisarnos: en el instituto quedó una sola dosis.",
    door: "Tocar",
    back: "Centinela: Ustedes aquí ya no entran.",
  },
  pot: { words: "Dejar algo para la olla", empty: "No traes nada de comer.", done: "Lo apuntan. Nadie dice mucho, pero se fijan." },
  dose: {
    look: "Mirar el frasco",
    take: "Sacar la dosis",
    label: "Un solo frasco. «Prueba 12», escrito de afán a mano.",
    later: "Todavía no. Primero sacarlas a ellas.",
    taken: "Está helada. Cabe en la palma.",
    exit: "Empujar la salida",
    shut: "Está trancada por fuera.",
    stuck: "No cede. Hay alguien haciendo fuerza desde afuera.",
    calls: "La mamá: ¡Soy yo! ¡Se trabó esta berraca! ¡Aguante!",
    opens: "La mamá: ¡Ahora sí! ¡Salga!",
    holds: { door: "La mamá: ¡Yo la aguanto! ¡Corra!", gate: "La mamá: ¡Pase rápido! ¡Yo sostengo la reja!" },
    goes: "La mamá: ¡Hágale! ¡Eso no se puede quebrar!",
    /** In the dark. */
    hurt: ["«No me mordieron. Fue el vidrio, se lo juro.»", "«Mire bien. Es un corte nada más. Camino despacio, pero camino.»"] as const,
  },
  flight: {
    open: "Abrir la maleta",
    out: "La mamá: Despacito. Lleva días encerrada, sin ver la luz.",
    hand: "Lucía te agarra la mano. Si te alejas, se frena y empieza a golpear",
    call: "Altavoz: Último llamado para el vuelo. Puerta 34.",
    wave: "La mamá: Ya se metieron a la terminal. No le suelte la mano y no se quede quieto.",
    shy: "A ella no la atacan. Y mientras no le sueltes la mano, los otros dudan.",
    alone: "Lucía se quedó atrás.",
    control: ["Altavoz: Pasajeros con síntomas, aguarden en esta zona.", "La mamá: No hay nadie vigilando. Siga derecho."] as const,
    plane: ["Desde la escalera: Solo gente sin síntomas. La niña no puede subir.", "Rincón: Con esa dosis puedo replicar más y salvar a muchos. Pero la necesito entera.", "La mamá: Decida usted, mijo. Yo me quedo donde se quede ella."] as const,
    stays: "Ya no hay para dónde devolverse.",
    one: "Es una sola dosis.",
    away: "Es una sola dosis. Nadie en la fila se atreve a mirar.",
    gives: { lucia: "Arrodillarte frente a Lucía", rincon: "Entregarle la dosis a Rincón" },
    /** What E says once he has been asked again. */
    sure: { lucia: "Dársela a Lucía. No hay vuelta atrás", rincon: "Dársela a Rincón. No hay vuelta atrás" },
    waits: { lucia: "Lucía mira el frasco.", rincon: "Rincón abre la mano." },
  },
  ends: {
    lucia: {
      gives: "Se la pones despacio. Ella no aparta los ojos de los tuyos.",
      doctor: "Rincón: Entonces llévensela adonde la hicieron. Yo ya no puedo hacer más.",
      name: "Te escribe un nombre en la palma. Queda lejos de Bogotá.",
      leaves: "El avión despega en la oscuridad, sin ustedes.",
      dawn: "Por fin amanece. Nadie ha dicho una palabra en toda la noche.",
      first: "Lucía: Papi… tengo hambre.",
    },
    rincon: {
      gives: "Rincón: Con esto sacamos más. Se lo juro por ella.",
      seat: "Desde la escalera: Queda un puesto, señora. Suba usted.",
      mother: "La mamá: Que suba otro. Yo no dejo sola a mi hija.",
      beside: "Te sientas junto a Lucía en el asfalto. Esta vez no hay puerta de por medio.",
      quiet: "No golpea. Solo te aprieta la mano.",
      radio: ["Un radio, meses después:", "«Sirvió. Si nos oyen… vengan.»"] as const,
    },
    remembers: {
      aboard: (count: string) => `De los cuarenta y tres del refugio, alcanzaron a subir ${count}.`,
      all: "Alcanzaron a subir los cuarenta y tres del refugio.",
      church: "En una iglesia del centro, cada mediodía, alguien sigue poniendo cuarenta y tres platos.",
      candle: "En el cementerio, la vela junto a la tumba no se ha apagado.",
      dog: "En la puerta de la torre quedó un perro. Todavía espera.",
      photo: "Lucía aprieta la foto en la mano. Ahí seguimos los cuatro juntos.",
      bell: "Un día sonó la campana de Monserrate. Toda Bogotá supo que quedaba alguien vivo.",
    },
    goesOn: "Continuará",
    where: "En otra ciudad de Colombia.",
  },
  trunk: { ayuelos: "Abrir la maleta de la ropa", instituto: "Abrir el cajón" },
  gate: { words: "Cerrar el portón", through: "Pasar por el portón", outside: "Toca cerrarlo por fuera.", done: "Quedó cerrado. Ese golpe se oyó hasta lejos." },
  bed: {
    words: "Acostarte",
    sleep: "Dormir",
    anyway: "Dormir así",
    notYet: "Todavía no.",
    look: "Mirar la cama",
    plate: "Todavía tienes el plato de Lucía en la mano.",
    unshared: "Hoy no ha comido nadie.",
    nothing: "No hay nada para comer.",
    awake: "Lucía sigue despierta. Se va a oír toda la noche.",
    empty: "Hoy no aportaste nada a la olla.",
    searched: "Mañana ya habrán esculcado los cuartos.",
  },
  errands: { floor: "No te cabe: queda en el piso" },
};

/** What a task depends on besides the need itself. */
interface Case {
  home: StoryState["home"];
  /** There is something to eat at home or on him, but not for the three. */
  some: boolean;
  /** Where the dog is: at home, in his arms, beside his grave, or elsewhere. */
  dog: "home" | "arms" | "brought" | "elsewhere";
  /** He is in the cemetery, and he has the shovel. */
  yard: boolean;
  shovel: boolean;
}

const food = (title: string) => ({ home, some }: Case): Task => ({
  title,
  how: some ? "Sigue buscando en otras casas antes de que oscurezca, o reparte en la mesa lo que hay." : { tower: "Baja a la calle y entra a las casas y tiendas. Si ves linterna, cógela. E recoge.", ayuelos: "Sal al barrio y entra a los locales y apartamentos. E recoge.", instituto: "Revisa oficinas y casetas con cuidado. E recoge.", aeropuerto: "Revisa mostradores y locales de la terminal. E recoge." }[home],
});

/** What there is to do now. What has to be looked for only says what kind of place has it. */
export const TASKS: { opening: Partial<Record<Step, Task>>; needs: Record<string, Task | ((now: Case) => Task)> } = {
  opening: {
    lunch: { title: "Compra lo del almuerzo", how: "Camina con W A S D. La brújula te lleva a la tienda de doña Rosa; habla con E." },
    arepa: { title: "Recoge la arepa", how: "Don Hernando te la guarda, frente al carrito de arepas. E la recibe." },
    hide: { title: "Encuentra a Lucía", how: "Está escondida cerca de la torre. Si vas de pie, te oye: agáchate con C." },
    dog: { title: "Busca al perro", how: "Se fue para la plaza, al final de la calle. E lo carga." },
    home: { title: "Lleva al perro a la casa", how: "La mamá espera en la puerta de la torre. E lo deja entrar." },
  },
  /** By the flag or the thing that a need waits for, or by its line in `NOTE`. */
  needs: {
    [NOTE.food[0]]: food("Busca comida para tres"),
    [NOTE.both]: food("Busca comida y agua"),
    [NOTE.water]: { title: "Consigue agua", how: "Una botella alcanza para los tres. Mira en cocinas y tiendas." },
    [NOTE.share]: ({ home }) => ({ title: "Reparte la comida", how: `${home === "tower" ? "En la mesa de la casa" : home === "ayuelos" ? "En una mesa del comedor" : "En el escritorio de la caseta"}, con E. Un plato para cada uno.` }),
    [NOTE.plate]: ({ home }) => ({ title: "Llévale el plato a Lucía", how: home === "ayuelos" ? "Al cuarto de la bodega, con E, cuando nadie mire." : home === "instituto" ? "Déjalo junto a la maleta con E y quédate a su lado." : "Déjalo en su puerta con E y quédate al lado hasta que se calme." }),
    [NOTE.sleep]: { title: "Acuéstate a dormir", how: "En tu cama, con E. Ahí termina el día." },
    [NOTE.left(["lucia", "madre"])]: { title: "Reparte lo que queda", how: "Todavía hay comida y alguien no ha comido. E en la mesa." },
    [NOTE.left(["lucia"])]: { title: "Sírvele a Lucía", how: "Todavía hay comida para ella. E en la mesa." },
    [NOTE.left(["madre"])]: { title: "Sírvele a la mamá", how: "Todavía hay comida para ella. E en la mesa." },
    [NOTE.left(["padre"])]: { title: "Come algo", how: "Todavía hay comida para ti. E en la mesa." },
    perro_enterrado: ({ dog, yard, shovel }) => ({
      title: "Entierra al perro",
      how: dog === "home" ? "Está en su cobija, debajo de los abrigos. E lo carga."
        : dog === "arms" ? (yard ? "En la esquina, al lado del muro. E lo deja en el piso." : "Llévalo al cementerio. M abre el mapa.")
        : dog === "elsewhere" ? "Lo dejaste en el piso. E lo vuelve a cargar."
        : shovel ? "Ya tienes la pala. E cava." : "Toma prestada la pala del jardinero, junto a su caseta. E la coge.",
    }),
    pata_de_cabra: { title: "Consigue una pata de cabra", how: "Mira donde se guardan herramientas: patios, casetas y ferreterías." },
    sedante: { title: "Consigue un sedante", how: "Mira en las droguerías y los botiquines. En El Centro hay más; M abre el mapa." },
    lucia_duerme: ({ home }) => ({ title: "Dale el sedante a Lucía", how: home === "tower" ? "En su puerta, con E. Dormida no golpea." : "Si no te queda, mira en la droguería del barrio. E en la maleta." }),
    llave_moto: { title: "Busca la llave de la moto", how: "Alguien la dejó en un local de El Centro. M abre el mapa." },
    gasolina: { title: "Consigue gasolina", how: "Un bidón: mira en bodegas, casetas y bombas. M abre el mapa." },
    [AWAY]: { title: "Váyanse para Hayuelos", how: "Súbete a la moto con E, o elige Hayuelos en el mapa con M." },
    entraron: { title: "Entra al refugio", how: "Lleva algo de comer y pasa la revisión en la puerta, con E." },
    lucia_escondida: { title: "Esconde a Lucía", how: "En el cuarto de las escobas, al fondo de la bodega. Que nadie te vea." },
    aporte_ayuelos: { title: "Aporta a la olla", how: "Harina, leche en polvo y panela, de las casas del barrio. Entrégalas en el comedor." },
    paso_cerrado: { title: "Cierra el portón del conjunto", how: "Está en el barrio. Se cierra desde afuera, con E, y hace ruido." },
    medicinas_rincon: { title: "Consigue las medicinas", how: "Alcohol, dos vendas y pilas: la droguería y el CAI. Llévalas al doctor." },
    se_quedo: { title: "Quédate con Lucía", how: "Junto a su puerta, sin que nadie mire, hasta que se calme." },
    oyo_vuelo: { title: "Oye la radio", how: "En el refugio, donde se reúnen todos. E la oye." },
    sale_maleta: { title: "Saca a Lucía", how: "En el cuarto de la bodega, con E, cuando nadie mire." },
    [LEFT]: { title: "Sal por la inspección", how: "Con la maleta en la mano, y rápido. E para salir." },
    dosis: { title: "Busca la dosis", how: "En el laboratorio 3, donde hay frío. Agachado con C no te oyen." },
    salieron: { title: "Sal por la puerta de atrás", how: "Empújala con E y aguanta. La mamá abre desde afuera." },
    lucia_afuera: { title: "Saca a Lucía de la maleta", how: "E la abre. Después va de tu mano." },
    elige: { title: "Lleva a Lucía al avión", how: "Por la puerta 34, de tu mano y sin quedarte quieto." },
    final: { title: "Decide a quién se la das", how: "E frente a Lucía o frente a Rincón. No hay otra." },
  },
};

/** What each line of the days waits for. */
export const WAITS = new Map([BURY, ...Object.values(DAYS).flatMap(({ needs }) => needs)].map(({ line, met }) => [line, "flag" in met ? met.flag : met.item]));
