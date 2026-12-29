import type { StoryView } from "../story/types";

/** Everything that the living say after Day 23, in one place, so that it can be
 *  changed without touching anything else. Natural Colombian/Bogotano Spanish,
 *  "usted" where appropriate, short lines with distinct voices. What stands first is
 *  said first; then they go round. */

/** What somebody knows when he speaks to them. */
export interface Moment {
  story: StoryView;
  /** What they were doing: the name of the gesture. */
  doing: string;
}

export interface Say {
  words: string;
  when?: (now: Moment) => boolean;
  /** News: said a single time, not again on another day. */
  once?: true;
}

const day = (from: number, to = from) => ({ story }: Moment) => story.day >= from && story.day <= to;
const all = (...tests: ((now: Moment) => boolean)[]) => (now: Moment) => tests.every((test) => test(now));
const has = (flag: string) => ({ story }: Moment) => story.has(flag);
const lacks = (flag: string) => ({ story }: Moment) => !story.has(flag);
const at = (...doing: string[]) => (now: Moment) => doing.includes(now.doing);
const starved = (who: Parameters<StoryView["hunger"]>[0], from: number, to = Infinity) => ({ story }: Moment) => story.hunger(who) >= from && story.hunger(who) <= to;
const fed = ({ story }: Moment) => story.day > 23 && (["lucia", "madre", "padre"] as const).every((who) => story.hunger(who) === 0);

/** She has no name yet. Both know what Lucía has, and neither says it. */
export const MOTHER: readonly Say[] = [
  // What cannot wait.
  { words: "Ella tiene que comer, mijo. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese cómo le tiemblan las manos. Así embalado no sale a esa calle; coma algo primero.", when: starved("padre", 2) },
  { words: "Se me va como la cabeza… ya se me pasa, tranquilo.", when: starved("madre", 2) },
  // Day by day.
  { words: "Hoy al menos hubo plato. Mañana miramos cómo nos las arreglamos.", when: has("repartido_hoy") },
  { words: "Solo queda arroz crudo. Y el agua alcanza apenas para hoy.", when: all(day(23), lacks("repartido_hoy")) },
  { words: "Échele ojo a las casas de la cuadra. Alguien tuvo que dejar algo.", when: all(day(23), lacks("repartido_hoy")) },
  { words: "Hay que enterrarlo hoy, mijo. En el cementerio, no tirado en un andén.", when: all(day(24), lacks("perro_enterrado")) },
  { words: "¿Para qué lo dejamos entrar? … No, no me conteste.", when: all(day(24), lacks("perro_enterrado")) },
  { words: "¿Sí quedó bien hondo?", when: all(day(24), has("perro_enterrado")) },
  { words: "Lucía ya no pregunta por él. Ni por nadie.", when: all(day(24, 25), has("perro_enterrado")) },
  { words: "No paró en toda la noche. Con ese escándalo se van a subir.", when: all(day(25), lacks("lucia_duerme")) },
  { words: "Algo para que descanse. En El Centro había varias droguerías.", when: all(day(25), lacks("lucia_duerme")) },
  { words: "Al fin se quedó dormida. Hable pasito.", when: all(day(25), has("lucia_duerme")) },
  { words: "Ay, no… este silencio tampoco me gusta nada.", when: all(day(25), has("lucia_duerme")) },
  { words: "Aquí ya no aguantamos, mijo. Toca irnos.", when: day(26) },
  { words: "Busque la llave y la gasolina. Yo la voy alistando a ella.", when: day(26) },
  // Hunger that does not show yet: she makes light of her own.
  { words: "Primero el plato de ella. Nosotros miramos después.", when: starved("lucia", 1, 1) },
  { words: "Coma usted, que es el que sale. Yo no tengo tanta hambre.", when: starved("madre", 1, 1) },
  { words: "Ayer ni probó bocado. No se haga el fuerte conmigo.", when: starved("padre", 1, 1) },
  { words: "Anoche comimos los tres. Ya con eso es mucho.", when: fed },
  // Where she is.
  { words: "Ahorita pasaron tres por la esquina. Espérese un ratico.", when: at("watch") },
  { words: "De esa llave no sale ni una gota.", when: at("counter") },
  { words: "Siéntese cinco minutos, mijo. La puerta no se va a ir sola.", when: at("sofa") },
  // Any time.
  { words: "Vaya con cuidado. Yo me quedo haciéndole guardia." },
  { words: "Ese candado déjelo quieto así." },
  { words: "No se demore mucho, ¿sí? Cuando cae la tarde se alborotan más." },
];

/** The same, once they have left the tower. */
export const MOTHER_AWAY: readonly Say[] = [
  { words: "Ella tiene que comer, mijo. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese cómo le tiemblan las manos. Así embalado no sale a esa calle; coma algo primero.", when: starved("padre", 2) },
  { words: "Se me va como la cabeza… ya se me pasa.", when: starved("madre", 2) },
  // Before the door.
  { words: "Cero infectados, dice ese letrero. Toca que entre dormida.", when: all(day(27), lacks("entraron"), lacks("lucia_duerme")) },
  { words: "En el barrio hay una droguería. Yo me quedo con la maleta.", when: all(day(27), lacks("entraron"), lacks("lucia_duerme")) },
  { words: "Ya se durmió. Yo le echo el cuento a la señora, usted calladito.", when: all(day(27), lacks("entraron"), has("lucia_duerme")) },
  { words: "Toca aportar algo de comer. Lo que sea, para no dar visaje.", when: all(day(27), lacks("entraron")) },
  // Inside, and still with the suitcase.
  { words: "Siga. Yo me quedo haciéndole conversa.", when: all(day(27), has("entraron"), lacks("lucia_escondida")) },
  { words: "Al fondo de la bodega hay un cuartico. Que nadie nos pille.", when: all(day(27), has("entraron"), lacks("lucia_escondida")) },
  // The last day.
  { words: "Camine tranquilo, como si llevara pura ropa.", when: has("sale_maleta") },
  { words: "Van a esculcar todos los cuartos. Toca sacarla hoy mismo.", when: has("oyo_vuelo") },
  { words: "Quédese un ratico con ella antes. Así no se pone a golpear.", when: has("oyo_vuelo") },
  { words: "Tienen el radio a todo volumen. Vaya y eche oído.", when: day(30) },
  // The secret.
  { words: "Van a mirar allá en la bodega. Hoy ni se asome.", when: has("sospecha_fuerte") },
  { words: "¿Sí se fijó cómo nos están mirando?", when: has("sospecha") },
  { words: "Por la maleta no preguntaron… todavía.", when: day(27) },
  { words: "Se siente al otro lado de la pared. Yo toso cuando se mueve.", when: all(day(28), lacks("lucia_duerme")) },
  { words: "Si uno aporta a la olla, dejan de contar los platos.", when: day(28) },
  { words: "Aquí sirven sopita caliente. ¡Cuánto hacía que no!", when: day(28) },
  { words: "Rincón preguntó por ella. Y hasta dijo el nombre.", when: all(day(29), lacks("sabe_dosis")) },
  { words: "Al otro lado duerme un bebé, mijo. ¿Y si mejor les contamos?", when: day(29) },
  { words: "Una sola dosis… ¿usted también hizo la cuenta?", when: all(day(29), has("sabe_dosis")) },
  { words: "Espérese a que pase el de la ronda. Ahí sí.", when: (now) => now.story.day >= 28 },
  { words: "Vaya tranquilo. Yo pongo oído por si se mueve." },
];

/** The same, in the booth of the institute. */
export const MOTHER_CAMP: readonly Say[] = [
  { words: "Si algo se prende ahí adentro, corro a la puerta de atrás. Salga por ahí.", when: lacks("dosis") },
  { words: "Ella tiene que comer. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese las manos. Así no se meta allá adentro.", when: starved("padre", 2) },
  { words: "Les dije en la cara que era mi hija. Qué descanso decirlo.", when: has("echados") },
  { words: "Nos miraron feo… igual que nosotros mirábamos a los demás.", when: has("echados") },
  { words: "Él dijo que estaba en frío. Busque los cuartos fríos." },
  { words: "Una sola dosis. No le digamos nada todavía." },
  { words: "Una casetica con puerta. Hemos pasado noches peores." },
];

/** On the last day, with a cut in her leg. */
export const MOTHER_HURT: readonly Say[] = [
  { words: "No me mire la pierna, mire el avión." },
  { words: "Fue el vidrio, mijo. Ya le dije que fue el vidrio." },
  { words: "No suelte a Lucía. Yo le sigo el paso." },
];

/** The last queue, before the plane: what they say, and what they say to somebody
 *  they have thrown out. */
export const QUEUE = {
  doctor: [{ words: "Yo hago la fila como cualquier hijo de vecino." }, { words: "¿Sí la sacó? Mejor no la saque todavía." }],
  mama_bebe: [{ words: "No me hable, por favor. Nos están mirando.", when: has("echados") }, { words: "Él nunca ha visto un avión. Yo tampoco, tan cerquita." }],
  libreta: [{ words: "Ustedes no están en la lista. Qué pena.", when: has("echados") }, { words: "Los conté tres veces. No cabemos todos, hermano." }],
  costurera: [{ words: "Esa noche me quedé callada. Perdóneme.", when: has("echados") }, { words: "Echo hilo y aguja. Donde uno llegue se descose la ropa." }],
  aguatero: [{ words: "Si hubiera sido por mí, les abría.", when: has("echados") }, { words: "Le voy a mandar una cartica a la señora de las velas." }],
  vecino_camiseta: [{ words: "Era mi turno, vecino. Me tocaba responder.", when: has("echados") }, { words: "Anoche ni di la ronda. No me daba la cabeza." }],
} satisfies Record<string, readonly Say[]>;

/** Those of the church of El Centro. The bus to Tunja and the sheets on the wall say
 *  why so few are left there. */
export const CHURCH = {
  lady: [
    // She kept the hour of the soup for those who left.
    { words: "¿Allá también sirven a las doce? Yo todavía les dejo el plato puesto.", when: has("razon_iglesia"), once: true },
    { words: "Le cambio velas por sedantes. Aquí las noches se hacen eternas.", when: lacks("velas_por_sedante") },
    { words: "Éramos cuarenta y tres. El resto se trepó en el bus pa’ Tunja." },
    { words: "¿Alguien enfermo en su casa? No, ni me diga.", when: has("velas_por_sedante") },
    { words: "Ya no me quedan sedantes, mijo. Échele un padrenuestro si es creyente.", when: has("velas_por_sedante") },
    { words: "La sopita es a las doce. Aunque hoy no hubo olla." },
    { words: "Cierre la puerta pasito cuando salga." },
  ],
  old: [
    { words: "Arrímese al calor, vecino, si quiere." },
    { words: "Esta banca es mía desde el nueve. Desde que arrancó el bus." },
    { words: "Por la vela uno va calculando cuánto falta pa’ que aclare." },
  ],
  asleep: [{ words: "Respira parejo. Solo cayó rendido." }, { words: "Duerme hasta con los zapatos puestos." }],
} satisfies Record<string, readonly Say[]>;

/** Those of the refuge of Hayuelos: zero infected, and whoever eats brings something. */
export const REFUGE = {
  guard: [
    { words: "Se nos cuelan por el portón del conjunto, allá al fondo. Si nos hace el favor de cerrarlo, se lo agradecemos.", when: all((now) => now.story.day >= 28, lacks("paso_cerrado")) },
    { words: "Anoche no se metió ni uno. Eso fue el portón, ¿sí o no?", when: has("paso_cerrado"), once: true },
    { words: "Mañana mismo abro esa bodega con mis propias manos.", when: has("sospecha_fuerte") },
    { words: "Nos vamos todos. Antes reviso cada cuarto. Regla es regla.", when: has("oyo_vuelo") },
    { words: "Aquí entraron dos… y yo estoy contando tres platos. No me haga hacerme el de la vista gorda.", when: has("sospecha") },
    { words: "Cero infectados. No es nada personal, pero así nos salvamos todos." },
    { words: "El que sale vuelve a pasar por aquí. Sin excepciones." },
    { words: "Si va a toser, hágase lejos. Aquí cualquiera se pega un susto." },
  ],
  notebook: [
    { words: "Cuarenta y tres cupos en total. El que no llegue, se queda.", when: has("oyo_vuelo") },
    { words: "Lo pillé llevando dos platos. ¿Es que anda repitiendo?", when: has("sospecha") },
    { words: "Ya tenía las cuentas cuadradas y usted me las descuadra.", when: lacks("aporte_ayuelos") },
    { words: "El que come, aporta. Ahí está bien clarito en el tablero.", when: lacks("aporte_ayuelos") },
    { words: "Usted ya cumplió su parte. Aquí eso no se olvida.", when: has("aporte_ayuelos") },
    { words: "Yo apunto todo lo que entra. Y lo que sale también." },
  ],
  /** He walks the hall and looks into the store. */
  round: [
    { words: "De noche se oye traquetear allá en la bodega. Deben ser ratas.", when: has("sospecha") },
    { words: "Me la paso dando vueltas: pasillo, bodega, pasillo." },
    { words: "De esa bodega no saca nadie ni un alfiler sin firma." },
  ],
  cook: [
    { words: "Hoy hay arroz. Mañana, arroz disfrazado de otra cosa." },
    { words: "Un cucharón por cabeza. Ni mire la olla, mejor siga la fila." },
  ],
  mender: [
    { words: "Yo remiendo lo de todos. Ya ni pregunto de quién era." },
    { words: "Esta camisa no tiene dueño; se la pone al que le sirva." },
    { words: "Le quedó pintada la ruana. Aquí nadie pide talla.", when: has("cinta_costurera") },
  ],
  /** He came in the bus that left the church: forty of them, and three from the road. */
  water: [
    { words: "El bus pa’ Tunja no alcanzó a salir de aquí. Veníamos desde una iglesia del centro." },
    { words: "Íbamos hasta las patas, pero igual recogimos a tres en la vía." },
    { words: "¿Se dio la vuelta por la iglesia? Ella se hace la fuerte, pero sigue esperando.", when: has("razon_iglesia") },
    { words: "Dos baldes por familia. Y bueno… yo soy toda mi familia." },
  ],
  mother: [
    { words: "Apenas cuatro meses. Nació cuando todavía había luz." },
    { words: "¿Ustedes tienen hijos? Tranqui, no tiene que contestarme.", when: day(29, 30) },
    { words: "Casi no chilla. Por eso nos dejaron quedar.", when: lacks("leche_bebe") },
    { words: "Mírelo, vecino. Por fin llenó la barriguita.", when: has("leche_bebe") },
  ],
  radio: [
    { words: "Lo soltó enterito. No creo que lo repita.", when: has("oyo_vuelo") },
    { words: "Espérese. Como a las seis se agarra mejor la señal." },
    { words: "Solo dicen «último vuelo» y se corta en la misma parte. Qué jartera." },
    { words: "No me le meta mano al radio. Pregúnteme primero." },
  ],
  doctor: [
    { words: "Una sola dosis. Ya saqué la cuenta y no da para más.", when: has("sabe_dosis") },
    { words: "En la caseta de la entrada caben los tres, bien apretaditos.", when: has("sabe_dosis") },
    { words: "No es mordida. Ya me revisaron de arriba abajo dos veces." },
    { words: "Después hablamos. Aquí las paredes oyen todo." },
    { words: "Me quedan cuatro sedantes. Ni me pregunte para quién los guardo." },
    { words: "Si le preguntan, diga que vino por una venda." },
  ],
  asleep: [{ words: "Se echó toda la noche en vela. Déjelo quieto." }, { words: "Duerme con la linterna metida bajo la almohada." }],
} satisfies Record<string, readonly Say[]>;

/** Said by themselves when he comes near, one at each visit. */
export const CALLS = {
  guard: ["¡Quieto ahí! Muéstreme los brazos."],
  balcony: ["No se bote por la plaza. Se llenó entre los puestos.", "Váyase por la orillita, pegado a las rejas."],
} as const;

/** What they ask for, and what they answer. The things themselves are in errands.ts. */
export const ASKS = {
  medicinas_rincon: {
    words: "Darle lo que pidió",
    ask: "Tráigame alcohol y dos vendas de la droguería, y unas pilas del CAI.",
    done: "Rincón: Siéntese, vecino. Yo ya sé qué hay en esa maleta.",
  },
  velas_por_sedante: {
    words: "Dar dos velas por un sedante",
    ask: "Me trae dos velas y le paso un sedante. Sin luz no doy con nada.",
    done: "Tome. Con ese le alcanza para pasar la noche.",
  },
  fosforos_banca: {
    words: "Dejarle fósforos",
    ask: "A cada rato se me apaga. Si se cruza unos fósforos, acuérdese de mí.",
    done: "Dios le pague, mijo. Lleve estas velas, que sin fuego aquí no sirven de nada.",
  },
  razon_iglesia: {
    words: "Preguntarle si necesita algo",
    ask: "Nada que usted pueda echar en el morral.",
    done: "Si vuelve por el centro, dígale a la señora de las velas que sí llegamos.",
  },
  aporte_ayuelos: {
    words: "Aportar comida",
    ask: "Harina, leche y panela. En el Yumbo todavía quedaba algo.",
    done: "Listo, anotado. Esto lo saqué de la enfermería… no diga que fui yo.",
  },
  cinta_costurera: {
    words: "Darle cinta",
    ask: "Si me consigue cinta termino esta ruana, y se la dejo para usted.",
    done: "Quedó medio torcidita, pero calienta sabroso.",
  },
  leche_bebe: {
    words: "Darle leche para el niño",
    ask: "Le cambio el abrigo por leche. Es para el chiquito.",
    done: "Llévese la chaqueta de mi esposo. A él ya no le hace falta.",
  },
} as const;
