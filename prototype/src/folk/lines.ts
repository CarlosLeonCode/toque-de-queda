import type { StoryView } from "../story/types";

/** Everything that the living say after Day 23, in one place, so that it can be
 *  changed without touching anything else. [P]: none of it is approved yet. Neutral Spanish, "usted", two short
 *  lines at most. What stands first is said first; then they go round. */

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
  { words: "Ella necesita comer. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese las manos. Usted no puede salir así.", when: starved("padre", 2) },
  { words: "Se me va la cabeza. Ya se me pasa.", when: starved("madre", 2) },
  // Day by day.
  { words: "Hoy hubo plato. Mañana veremos.", when: has("repartido_hoy") },
  { words: "Solo queda arroz crudo. Y agua, para hoy.", when: all(day(23), lacks("repartido_hoy")) },
  { words: "Mire en las casas de la cuadra. Alguien dejó algo.", when: all(day(23), lacks("repartido_hoy")) },
  { words: "Hay que enterrarlo hoy. En el cementerio, no en un andén.", when: all(day(24), lacks("perro_enterrado")) },
  { words: "¿Por qué lo dejamos entrar? No me conteste.", when: all(day(24), lacks("perro_enterrado")) },
  { words: "¿Quedó bien hondo?", when: all(day(24), has("perro_enterrado")) },
  { words: "Lucía ya no pregunta por él. Ni por nadie.", when: all(day(24, 25), has("perro_enterrado")) },
  { words: "No paró en toda la noche. Con ese ruido van a subir.", when: all(day(25), lacks("lucia_duerme")) },
  { words: "Algo para que duerma. En El Centro había droguerías.", when: all(day(25), lacks("lucia_duerme")) },
  { words: "Por fin se durmió. Hable pasito.", when: all(day(25), has("lucia_duerme")) },
  { words: "Este silencio tampoco me gusta.", when: all(day(25), has("lucia_duerme")) },
  { words: "Aquí ya no se puede. Hay que irse.", when: day(26) },
  { words: "Consiga la moto y la gasolina. Yo la alisto a ella.", when: day(26) },
  // Hunger that does not show yet: she makes light of her own.
  { words: "Primero el plato de ella. Después vemos.", when: starved("lucia", 1, 1) },
  { words: "Coma usted. Yo no tengo hambre.", when: starved("madre", 1, 1) },
  { words: "Ayer no comió. No se haga el fuerte.", when: starved("padre", 1, 1) },
  { words: "Anoche comimos los tres. Ya es algo.", when: fed },
  // Where she is.
  { words: "Pasaron tres por la esquina. Espere un rato.", when: at("watch") },
  { words: "De la llave no sale ni una gota.", when: at("counter") },
  { words: "Siéntese cinco minutos. Nadie se va a llevar la puerta.", when: at("sofa") },
  // Any time.
  { words: "Vaya tranquilo. Yo me quedo con ella." },
  { words: "El candado déjelo así." },
  { words: "No se demore. Cuando oscurece se oyen más." },
];

/** The same, once they have left the tower. */
export const MOTHER_AWAY: readonly Say[] = [
  { words: "Ella necesita comer. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese las manos. Usted no puede salir así.", when: starved("padre", 2) },
  { words: "Se me va la cabeza. Ya se me pasa.", when: starved("madre", 2) },
  // Before the door.
  { words: "Cero infectados, dice ahí. Que entre dormida.", when: all(day(27), lacks("entraron"), lacks("lucia_duerme")) },
  { words: "En el barrio hay droguería. Yo me quedo con la maleta.", when: all(day(27), lacks("entraron"), lacks("lucia_duerme")) },
  { words: "Ya se durmió. Yo le hablo a la señora, usted no diga nada.", when: all(day(27), lacks("entraron"), has("lucia_duerme")) },
  { words: "Algo de comer hay que dar. Lo que sea.", when: all(day(27), lacks("entraron")) },
  // Inside, and still with the suitcase.
  { words: "Siga. Yo me quedo hablando con ella.", when: all(day(27), has("entraron"), lacks("lucia_escondida")) },
  { words: "Al fondo de la bodega hay un cuarto. Que no lo vean.", when: all(day(27), has("entraron"), lacks("lucia_escondida")) },
  // The last day.
  { words: "Camine despacio. Como si pesara ropa.", when: has("sale_maleta") },
  { words: "Van a abrir todos los cuartos. Hay que sacarla hoy.", when: has("oyo_vuelo") },
  { words: "Quédese con ella un rato antes. Así no golpea.", when: has("oyo_vuelo") },
  { words: "Tienen el radio a todo volumen. Vaya oiga.", when: day(30) },
  // The secret.
  { words: "Van a mirar en la bodega. Hoy no se acerque.", when: has("sospecha_fuerte") },
  { words: "¿Se fijó cómo nos miran?", when: has("sospecha") },
  { words: "Nadie preguntó por la maleta. Todavía.", when: day(27) },
  { words: "Se la oye por la pared. Yo toso cuando se mueve.", when: all(day(28), lacks("lucia_duerme")) },
  { words: "Si aporta, dejan de contar los platos.", when: day(28) },
  { words: "Aquí hay sopa caliente. ¿Cuánto hace que no?", when: day(28) },
  { words: "Rincón preguntó por ella. Por el nombre.", when: all(day(29), lacks("sabe_dosis")) },
  { words: "Al otro lado duerme un bebé. ¿Y si les contamos?", when: day(29) },
  { words: "Una sola. ¿Usted también hizo la cuenta?", when: all(day(29), has("sabe_dosis")) },
  { words: "Espere a que pase el de la ronda. Después sí.", when: (now) => now.story.day >= 28 },
  { words: "Vaya tranquilo. Yo oigo si se mueve." },
];

/** The same, in the booth of the institute. */
export const MOTHER_CAMP: readonly Say[] = [
  { words: "Si algo suena, corro a la puerta de atrás. Salga por ahí.", when: lacks("dosis") },
  { words: "Ella necesita comer. Así se pone peor.", when: starved("lucia", 2) },
  { words: "Mírese las manos. Usted no puede entrar así.", when: starved("padre", 2) },
  { words: "Dije que era mi hija. Se sintió bien decirlo.", when: has("echados") },
  { words: "Nos miraron como nosotros miramos a los otros.", when: has("echados") },
  { words: "Él dijo «en frío». Busque el frío." },
  { words: "Una sola dosis. No diga nada todavía." },
  { words: "Una caseta con puerta. Hemos dormido en peores." },
];

/** On the last day, with a cut in her leg. */
export const MOTHER_HURT: readonly Say[] = [
  { words: "No me mire la pierna. Mire el avión." },
  { words: "Fue el vidrio. Ya le dije que fue el vidrio." },
  { words: "Lleve a Lucía de la mano. Yo voy detrás." },
];

/** The last queue, before the plane: what they say, and what they say to somebody
 *  they have thrown out. */
export const QUEUE = {
  doctor: [{ words: "Yo hago la fila como todos." }, { words: "¿La trajo? No me la muestre todavía." }],
  mama_bebe: [{ words: "No me hable, por favor. Nos ven.", when: has("echados") }, { words: "Él nunca ha visto un avión. Yo tampoco, de cerca." }],
  libreta: [{ words: "No están anotados. Lo siento.", when: has("echados") }, { words: "Los conté tres veces. No cabemos todos." }],
  costurera: [{ words: "Esa noche no dije nada. Perdone.", when: has("echados") }, { words: "Llevo hilo. En todas partes se rompe la ropa." }],
  aguatero: [{ words: "Yo sí les habría abierto.", when: has("echados") }, { words: "Voy a escribirle a la señora de las velas." }],
  vecino_camiseta: [{ words: "Era mi turno. Era mi trabajo.", when: has("echados") }, { words: "Anoche no hice la ronda. No supe qué hacer." }],
} satisfies Record<string, readonly Say[]>;

/** Those of the church of El Centro. The bus to Tunja and the sheets on the wall say
 *  why so few are left there. */
export const CHURCH = {
  lady: [
    // She kept the hour of the soup for those who left.
    { words: "¿Y allá comen a las doce? Yo todavía les pongo el plato.", when: has("razon_iglesia"), once: true },
    { words: "Cambio velas por sedantes. La noche es larga aquí.", when: lacks("velas_por_sedante") },
    { words: "Éramos cuarenta y tres. Los demás se fueron en el bus a Tunja." },
    { words: "¿Quién está enfermo en su casa? No me conteste.", when: has("velas_por_sedante") },
    { words: "Ya no me quedan sedantes. Rece, si es de los que rezan.", when: has("velas_por_sedante") },
    { words: "La sopa es a las doce. Hoy no hay sopa." },
    { words: "Cierre la puerta cuando salga. Pasito." },
  ],
  old: [
    { words: "Siéntese al calor, si quiere." },
    { words: "Esta banca es mía desde el nueve. Desde que salió el bus." },
    { words: "Con las velas uno sabe cuánto falta para que amanezca." },
  ],
  asleep: [{ words: "Respira. Solo está dormido." }, { words: "Duerme con los zapatos puestos." }],
} satisfies Record<string, readonly Say[]>;

/** Those of the refuge of Hayuelos: zero infected, and whoever eats brings something. */
export const REFUGE = {
  guard: [
    { words: "Se meten por el portón del conjunto, al fondo del barrio. Si lo cierra, aquí se lo agradecen.", when: all((now) => now.story.day >= 28, lacks("paso_cerrado")) },
    { words: "Anoche no entró ninguno. Fue por el portón, ¿no?", when: has("paso_cerrado"), once: true },
    { words: "Mañana abro esa bodega yo misma.", when: has("sospecha_fuerte") },
    { words: "Se van todos. Antes abro cada cuarto. Es la regla.", when: has("oyo_vuelo") },
    { words: "Entraron dos personas. Yo cuento tres platos.", when: has("sospecha") },
    { words: "Cero infectados. No es por usted, es la regla." },
    { words: "El que sale vuelve a pasar por aquí. Siempre." },
    { words: "Si tose, tosa lejos. Aquí la gente se asusta fácil." },
  ],
  notebook: [
    { words: "Cuarenta y tres cupos. El que falte, falta.", when: has("oyo_vuelo") },
    { words: "Lo vi con dos platos. ¿Comió doble?", when: has("sospecha") },
    { words: "Ya tenía la cuenta hecha. Con usted se me daña.", when: lacks("aporte_ayuelos") },
    { words: "Quien come aporta. Está en el tablero.", when: lacks("aporte_ayuelos") },
    { words: "Usted ya cumplió. Eso aquí se recuerda.", when: has("aporte_ayuelos") },
    { words: "Anoto lo que entra. Lo que sale también." },
  ],
  /** He walks the hall and looks into the store. */
  round: [
    { words: "Algo suena de noche en la bodega. Deben ser ratas.", when: has("sospecha") },
    { words: "Doy la vuelta cada rato. Pasillo, bodega, pasillo." },
    { words: "De la bodega no sale nada sin firma." },
  ],
  cook: [
    { words: "Hoy es arroz. Mañana es arroz con otro nombre." },
    { words: "Una taza por persona. No mire la olla, mire la fila." },
  ],
  mender: [
    { words: "Coso lo de todos. Ya no pregunto de quién era." },
    { words: "Esta camisa no tiene dueño. Se la pone el que llegue." },
    { words: "Le quedó bien la ruana. Aquí nadie pide talla.", when: has("cinta_costurera") },
  ],
  /** He came in the bus that left the church: forty of them, and three from the road. */
  water: [
    { words: "El bus a Tunja no pasó de aquí. Veníamos de una iglesia del centro." },
    { words: "Íbamos llenos. Igual recogimos a tres por el camino." },
    { words: "¿Volvió a la iglesia? Ella finge que no espera a nadie.", when: has("razon_iglesia") },
    { words: "Dos baldes por familia. Yo soy mi familia." },
  ],
  mother: [
    { words: "Tiene cuatro meses. Nació cuando había luz." },
    { words: "¿Ustedes tienen hijos? No tiene que contestar.", when: day(29, 30) },
    { words: "Casi no llora. Por eso nos dejaron quedar.", when: lacks("leche_bebe") },
    { words: "Mírelo. Por fin comió.", when: has("leche_bebe") },
  ],
  radio: [
    { words: "Lo dijo completo. No lo vuelve a decir.", when: has("oyo_vuelo") },
    { words: "Espere. Se oye mejor a las seis." },
    { words: "Dicen «último vuelo» y se corta. Siempre en la misma parte." },
    { words: "No toque el radio. Pregunte." },
  ],
  doctor: [
    { words: "Una sola dosis. Yo ya hice la cuenta.", when: has("sabe_dosis") },
    { words: "En la caseta de la entrada cabe una familia, si se aprieta.", when: has("sabe_dosis") },
    { words: "No es una mordida. Ya me revisaron dos veces." },
    { words: "Hablemos otro día. Aquí se oye todo." },
    { words: "Quedan cuatro sedantes. No me pregunte para quién." },
    { words: "Si le preguntan, vino por una venda." },
  ],
  asleep: [{ words: "Hizo guardia toda la noche. Mejor no hacer ruido." }, { words: "Tiene la linterna debajo de la almohada." }],
} satisfies Record<string, readonly Say[]>;

/** Said by themselves when he comes near, one at each visit. */
export const CALLS = {
  guard: ["¡Alto! Muéstreme los brazos."],
  balcony: ["No cruce la plaza. Están entre los puestos.", "Vaya por la orilla, pegado a las rejas."],
} as const;

/** What they ask for, and what they answer. The things themselves are in errands.ts. */
export const ASKS = {
  medicinas_rincon: {
    words: "Darle lo que pidió",
    ask: "Alcohol y dos vendas, en la droguería. Pilas, en el CAI.",
    done: "Rincón: Siéntese. Yo sé qué hay en esa maleta.",
  },
  velas_por_sedante: {
    words: "Dar dos velas por un sedante",
    ask: "Dos velas y le doy un sedante. Sin luz no lo encuentro.",
    done: "Tome. Uno alcanza para una noche.",
  },
  fosforos_banca: {
    words: "Dejarle fósforos",
    ask: "Se me apagan. Si ve fósforos, me acuerda.",
    done: "Dios le pague. Lleve estas velas, que aquí sobran sin fuego.",
  },
  razon_iglesia: {
    words: "Preguntarle si necesita algo",
    ask: "Nada que usted cargue.",
    done: "Si vuelve al centro, dígale a la señora de las velas que llegamos.",
  },
  aporte_ayuelos: {
    words: "Aportar comida",
    ask: "Harina, leche y panela. En el Yumbo quedaba.",
    done: "Anotado. Esto es de la enfermería: no diga que fui yo.",
  },
  cinta_costurera: {
    words: "Darle cinta",
    ask: "Con cinta termino esta ruana. Y se la queda usted.",
    done: "Quedó torcida, pero abriga.",
  },
  leche_bebe: {
    words: "Darle leche para el niño",
    ask: "Cambio abrigo por leche. Es para él.",
    done: "Lleve la chaqueta de mi esposo. A él ya no le hace falta.",
  },
} as const;
