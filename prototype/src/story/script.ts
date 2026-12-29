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
 *  changed in one place. Neutral Spanish, short lines. Whoever plays knows since the
 *  cards before Day 23 that the dog bit Lucía. At home they do not talk about it, and
 *  nobody else is told: he never lies, he leaves it unsaid. */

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

export const BURY: Need = { line: "Enterrar al perro, en el cementerio.", met: { flag: "perro_enterrado" } };

export const DAYS: Record<number, DayPlan> = {
  // The cupboard: the whole day is learned, and nothing else is asked for.
  23: { needs: [] },
  // The dog.
  24: {
    needs: [BURY, { line: "Conseguir una pata de cabra.", met: { item: "pata_de_cabra", count: 1 } }],
    wakes: "Anoche volvió a golpear. Y al perro hay que enterrarlo hoy.",
  },
  // Let her sleep.
  25: { needs: [{ line: "Sedante, en El Centro.", met: { item: "sedante", count: 1 } }, { line: "Darle el sedante a Lucía.", met: { flag: "lucia_duerme" }, then: true }], knocks: true, wakes: "No ha parado de golpear." },
  // Leaving.
  26: {
    needs: [{ line: "La llave de la moto, en El Centro.", met: { item: "llave_moto", count: 1 } }, { line: "Gasolina.", met: { item: "gasolina", count: 1 } }, { line: "Irnos para Hayuelos.", met: { flag: AWAY }, then: true }],
    knocks: true,
    wakes: "Aquí ya no se puede.",
  },
  // The rule: in with her, unseen.
  27: {
    needs: [
      { line: "Un sedante, para que duerma en la maleta.", met: { flag: "lucia_duerme", or: "entraron" } },
      { line: "Entrar. Hay que aportar algo de comer.", met: { flag: "entraron" } },
      { line: "Esconderla en el cuarto de la bodega.", met: { flag: "lucia_escondida" } },
    ],
    knocks: true,
    wakes: "Cero infectados. Lo dice la puerta.",
  },
  // A place among them.
  28: {
    needs: [{ line: "Lo del tablero: harina, leche y panela.", met: { flag: "aporte_ayuelos" } }, { line: "Cerrar el portón del conjunto, en el barrio.", met: { flag: "paso_cerrado" } }],
    knocks: true,
    night: "«Aquí hay sopa. Quedémonos.»",
    wakes: "El que come, aporta. Está en el tablero.",
  },
  // The doctor.
  29: {
    needs: [
      { line: "Medicinas para el doctor: la droguería y el CAI.", met: { flag: "medicinas_rincon" } },
      { line: "Quedarme con Lucía, al lado de la puerta.", met: { flag: "se_quedo" }, then: true },
    ],
    knocks: true,
    night: "«Hoy le mentí a una señora que me dio su cobija.»",
    wakes: "El doctor Rincón mandó a decir que quiere verte.",
  },
  // The last flight.
  30: {
    needs: [
      { line: "Oír qué dice la radio.", met: { flag: "oyo_vuelo" } },
      { line: "Sacar a Lucía. Van a revisar los cuartos.", met: { flag: "sale_maleta" }, then: true },
      { line: "Salir por la inspección.", met: { flag: LEFT }, then: true },
    ],
    knocks: true,
    night: "«Hay un bebé al otro lado de la pared. Contémosles.»",
    wakes: "No durmió. El sedante ya no le hace nada.",
  },
  // The dose; whoever sleeps without it has the same day again.
  31: {
    needs: [{ line: "La dosis. Está en frío, en el laboratorio 3.", met: { flag: "dosis" } }, { line: "Salir por la puerta de atrás.", met: { flag: "salieron" }, then: true }],
    knocks: true,
    wakes: "La caseta de la entrada. Cabemos todos, apretados.",
  },
  // The last day.
  32: {
    needs: [
      { line: "Sacar a Lucía de la maleta.", met: { flag: "lucia_afuera" } },
      { line: "De la mano, hasta la puerta 34 y el avión.", met: { flag: "elige" }, then: true },
      { line: "Una sola dosis.", met: { flag: "final" }, then: true },
    ],
    knocks: true,
    wakes: "El aeropuerto. Hay un solo avión con luz.",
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
  left: (who: readonly Mouth[]) => (who.length > 1 ? "Falta que coman los demás." : { lucia: "Falta Lucía.", madre: "Falta la mamá.", padre: "Falto yo." }[who[0]!]),
};

export const TEXT = {
  card: (day: number) => `DÍA ${day}`,
  first: "La mamá: Se acabó la comida. Yo me quedo con Lucía. Baje usted, y vuelva.",
  /** Before the first day. */
  opening: {
    intro: ["Después de la pandemia nos acostumbramos a las olas.", "A la novena casi nadie le hizo caso.", "Ese día solo me mandaron por lo del almuerzo."] as const,
    /** Why the tower, the map and the rest have to wait. */
    first: { lunch: "Primero, el almuerzo.", hide: "Primero, Lucía.", dog: "Primero, el perro." },
    pack: "Hoy solo llevas la bolsa del almuerzo.",
    shop: { words: "Comprar lo del almuerzo", says: ["Doña Rosa: Lo de siempre, ¿no? Mi sobrino amaneció raro. Será gripa."] },
    arepa: { words: "Recoger la arepa", says: ["Don Hernando: Y otra para Lucía. Esa es la ñapa.", "Don Hernando: Perdone la tos. Estoy maluco desde anoche."] },
    /** She laughs and runs to another place. */
    heard: ["Una risa. Lucía te oyó y cambió de sitio.", "Otra risa. Así no: agáchate con C y acércate despacio."] as const,
    early: { words: "Llamar a Lucía", says: "Lucía: ¡Todavía no!" },
    found: { words: "¡Te encontré!", says: ["Lucía: ¡No vale! No lo oí llegar.", "Lucía: Papi, el perro se fue para la plaza y no volvió."] },
    dog: { words: "Cargar al perro", says: ["La vecina: Algo lo mordió. Tenga, envuélvalo en esta cobija."] },
    enter: "Entrar a la torre",
    door: ["La mamá: Está mordido. ¿Y si se queda en la portería?", "Lucía: Papi, déjelo entrar."],
    lets: "Dejarlo entrar",
    cards: ["Lo dejamos entrar.", "A los nueve días decretaron toque de queda.", "A los veinte, el perro mordió a Lucía.", "No se murió. Pero ya no nos conoce.", "Golpea cuando tiene hambre, y los golpes atraen a los de afuera."] as const,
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
    calm: ["Deja de caminar. Está más tranquila.", "Deja de golpear. Está más tranquila."] as const,
    back: "El plato volvió vacío. Tiene arañazos.",
    /** What he hears there: nothing, steps, knocks. */
    hears: ["Ahora no.", "Se oye que camina.", "No para de golpear."] as const,
    hadIt: "Ya está tranquila.",
    asleep: "Está dormida.",
    /** In the refuge: nobody may see a plate before that door. */
    passed: "Le pasas el plato y cierras.",
    closet: "Cuarto de las escobas",
    /** From Day 30 on, with a sedative in the backpack. */
    useless: "Ya no le hace nada.",
    /** What the doctor said is true. */
    stays: "Te sientas al otro lado. Se le oye respirar.",
    bag: "Mirar la maleta",
    soothe: "Darle el sedante",
    /** By how many she had before: every one lasts less. */
    soothed: ["Se lo pasas con agua. Al rato, silencio.", "Se lo pasas con agua. Esta vez tarda más en dormirse.", "Se lo pasas con agua. Ya casi no le hace nada."] as const,
  },
  dog: {
    take: "Cargar al perro",
    taken: "Va envuelto en su cobija. 1 lo deja en el piso",
    first: "Primero, el plato de Lucía.",
    arms: "Lo llevas en brazos.",
    leave: "Dejarlo aquí",
    look: "Mirar la esquina",
    /** With him laid down there, and without. */
    needs: "Hace falta una pala. El jardinero tenía una.",
    here: "Aquí, al lado del muro.",
    dig: "Cavar",
    buried: "Ahí queda.",
  },
  shovel: { take: "Tomar prestada la pala", back: "Devolver la pala", busy: "Tienes las dos manos ocupadas." },
  /** In Hayuelos with all it takes, but still on the motorbike. */
  loading: "Cargando…",
  arrives: "Hayuelos. Aquí hay que bajarse.",
  /** The flat, once they have left it. */
  gone: { table: "Quedaron las migas.", door: "Está vacío.", bed: "Ya no dormimos aquí." },
  bag: {
    take: "Llevar la maleta",
    awake: "Está despierta. Se va a oír.",
    taken: "Pesa poco. 1 la deja en el piso",
    hide: "Esconder la maleta",
    hidden: "Queda detrás de las escobas. Cierras la puerta.",
    first: "Primero ella.",
  },
  check: {
    words: "Pasar la revisión",
    first: "Centinela: Primero la revisión.",
    empty: "Centinela: Quien entra, aporta. Aunque sea una panela.",
    guard: {
      arms: "Centinela: Los brazos. Las dos caras.",
      /** While Lucía sleeps, and while she can be heard. */
      calm: ["Centinela: Al fondo. Dos baldes por familia.", "Centinela: Cero infectados. Sigan."] as const,
      noise: ["Centinela: ¿Qué suena ahí?", "Centinela: … Sigan. Yo miro después."] as const,
    },
    mother: { water: "La mamá: ¿Tiene agua? Llevamos todo el día en la calle.", children: "La mamá: ¿Y hay niños? Qué bueno oír niños.", noise: "La mamá: Un frasco. Se rodó un frasco." },
  },
  secret: {
    watched: "Te está mirando. Mejor esperar.",
    /** What E offers at her door while somebody looks. */
    despite: (words: string) => `${words}, aunque te miren`,
  },
  doctor: [
    "Rincón: Trabajé en el instituto. Allá quedó una dosis. Una sola.",
    "Rincón: El sedante se le está acabando. Usted ya lo notó.",
    "Rincón: A ella no la calma el plato. La calma que usted se quede.",
  ],
  radio: {
    words: "Oír la radio",
    lines: [
      "Radio: … último vuelo desde el aeropuerto. No habrá otro.",
      "El del radio: Ahora sí se oyó completo.",
      "El de la libreta: Nos vamos todos. Antes revisamos los cuartos, uno por uno.",
    ],
  },
  leave: {
    out: "Sacar la maleta",
    outside: "Adentro golpea. Afuera, que parezca ropa.",
    quiet: "Pesa como si fuera ropa. No hace ruido.",
    go: "Por la inspección, antes de que revisen.",
    first: "Centinela: Un momento. Venga.",
    words: "Salir",
    guard: { quiet: "Centinela: ¿Ustedes también se van?", noise: "Centinela: Esa maleta suena." },
    mother: { quiet: "La mamá: Nos esperan.", noise: "La mamá: Es mi hija." },
    end: { helped: "Centinela: Corran. Yo no vi nada.", quiet: "Centinela: Que les vaya bien.", noise: "Centinela: Salgan. Ya. La comida se queda." },
    dose: "Rincón: Al instituto. Hay una sola dosis.",
  },
  found: {
    who: "¿Con quién habla ahí adentro?",
    mother: "La mamá: Con mi hija. Ya nos vamos.",
    /** In the dark. */
    night: "«Hay alguien en ese cuarto. Ábranlo.»",
    dose: "El doctor alcanzó a decirlo: en el instituto hay una sola dosis.",
    door: "Tocar",
    back: "Centinela: Ustedes no.",
  },
  pot: { words: "Dejar algo para la olla", empty: "No llevas nada de comer.", done: "Lo anotan. Nadie dice nada, pero lo anotan." },
  dose: {
    look: "Mirar el frasco",
    take: "Sacar la dosis",
    label: "Un solo frasco. «Prueba 12», escrito a mano.",
    later: "Todavía no. Primero, sacarlas de allá.",
    taken: "Está helada. Cabe en una mano.",
    exit: "Empujar la salida",
    shut: "Está trancada por fuera.",
    stuck: "No abre. Alguien la está empujando.",
    calls: "La mamá: ¡Soy yo! ¡Está trabada! ¡Espere!",
    opens: "La mamá: ¡Ya! ¡Salga!",
    holds: { door: "La mamá: ¡Yo la sostengo! ¡Corra!", gate: "La mamá: ¡Pase! ¡Yo sostengo la reja!" },
    goes: "La mamá: ¡Que corra! ¡Eso no se puede romper!",
    /** In the dark. */
    hurt: ["«No me mordieron. Fue el vidrio.»", "«Mire bien. Es un corte. Camino despacio, pero camino.»"] as const,
  },
  flight: {
    open: "Abrir la maleta",
    out: "La mamá: Despacio. Hace días que no ve la luz.",
    hand: "Lucía te da la mano. Si te alejas, se queda quieta y golpea",
    call: "Altavoz: Último llamado. Puerta 34.",
    wave: "La mamá: Ya entraron. No la suelte y no se quede quieto.",
    shy: "A ella no la tocan. Y a ti, mientras vas de su mano, dudan.",
    alone: "Lucía se quedó atrás.",
    control: ["Altavoz: Con síntomas, espere aquí.", "La mamá: No hay nadie. Siga."] as const,
    plane: ["Desde la escalera: Sin síntomas. La niña no sube.", "Rincón: Con esa dosis puedo hacer más. Pero la necesito entera.", "La mamá: Decida usted. Yo me quedo donde se quede ella."] as const,
    stays: "Ya no hay a dónde volver.",
    one: "Es una sola.",
    away: "Es una sola. Los de la fila miran para otro lado.",
    gives: { lucia: "Arrodillarte frente a Lucía", rincon: "Entregarle la dosis a Rincón" },
    /** What E says once he has been asked again. */
    sure: { lucia: "Dársela a Lucía. No hay otra", rincon: "Dársela a Rincón. No hay otra" },
    waits: { lucia: "Lucía mira el frasco.", rincon: "Rincón abre la mano." },
  },
  ends: {
    lucia: {
      gives: "Se la pones despacio. Ella no cierra los ojos.",
      doctor: "Rincón: Entonces vayan a donde la hicieron.",
      name: "Te escribe un nombre en la mano. No queda en Bogotá.",
      leaves: "El avión se va sin ustedes.",
      dawn: "Amanece. Nadie ha dicho nada en toda la noche.",
      first: "Lucía: Tengo hambre.",
    },
    rincon: {
      gives: "Rincón: Con esto hacemos más. Se lo prometo a ella.",
      seat: "Desde la escalera: Queda un puesto, señora.",
      mother: "La mamá: Que lo use otro. Yo me quedo con ella.",
      beside: "Te sientas al lado de Lucía. Esta vez no hay puerta.",
      quiet: "No golpea.",
      radio: ["Un radio, mucho después:", "«Funciona. Vengan.»"] as const,
    },
    remembers: {
      aboard: (count: string) => `De los cuarenta y tres, subieron ${count}.`,
      all: "Subieron los cuarenta y tres.",
      church: "En una iglesia, a las doce, alguien sirve cuarenta y tres platos.",
      candle: "En el cementerio, la vela sigue prendida.",
      dog: "En la puerta de la torre hay un perro. Espera.",
      photo: "Lucía tiene la foto en la mano. Ahí siguen los cuatro.",
      bell: "Un día sonó la campana del cerro. Toda la ciudad supo que quedaba alguien vivo.",
    },
    goesOn: "Continuará",
    where: "En otra ciudad de Colombia.",
  },
  trunk: { ayuelos: "Abrir la maleta de la ropa", instituto: "Abrir el cajón" },
  gate: { words: "Cerrar el portón", through: "Pasar por el portón", outside: "Hay que cerrarlo desde afuera.", done: "Queda cerrado. Se tuvo que oír lejos." },
  bed: {
    words: "Acostarte",
    sleep: "Dormir",
    anyway: "Dormir así",
    notYet: "Todavía no.",
    look: "Mirar la cama",
    plate: "El plato de Lucía sigue en tus manos.",
    unshared: "Hoy nadie ha comido.",
    nothing: "No hay qué comer.",
    awake: "Lucía está despierta. Se va a oír toda la noche.",
    empty: "Hoy no has aportado nada.",
    searched: "Mañana ya habrán revisado los cuartos.",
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
  how: some ? "Sigue buscando en otras casas, o reparte en la mesa lo que hay." : { tower: "Baja a la calle y entra a las casas y tiendas. E recoge.", ayuelos: "Sal al barrio y entra a los locales y apartamentos. E recoge.", instituto: "Mira en las oficinas y las casetas. E recoge.", aeropuerto: "Mira en los mostradores. E recoge." }[home],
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
