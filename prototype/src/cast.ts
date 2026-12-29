/** Who is in the street on Day 0, where, and what they say when nothing else is
 *  asked of them: what happens that day is in `story/prologue.ts`. */
export interface Role {
  /** In public/models/. */
  file: string;
  /** What the story calls them, when that is not their file. */
  id?: string;
  /** Not there until the story brings them. */
  waits?: true;
  /** Another coat for the same model. */
  dye?: readonly [light: string, dark: string];
  /** Gestures out of gente_clips besides those that everybody has. */
  also?: readonly string[];
  /** Shown before what they say, for those one knows. */
  name?: string;
  words: string;
  lines: string[];
  /** Where they stand, and the way they look, as an angle like the player's. */
  at?: readonly [x: number, z: number, heading: number];
  /** Talks with somebody: whose turn it is first. */
  chat?: 0 | 1;
  /** Metres from which somebody who comes near is waved at. */
  hail?: number;
  /** Skips rope while nobody is near. */
  skips?: boolean;
  /** Where they walk, and the seconds they stay at each place. */
  route?: readonly (readonly [x: number, z: number, wait: number])[];
  round?: boolean;
  beast?: boolean;
}

/** Heading of somebody who looks along x and z. */
const facing = (x: number, z: number) => Math.atan2(-x, -z);

export const CAST: readonly Role[] = [
  {
    file: "lucia",
    name: "Lucía",
    words: "Saludar a Lucía",
    lines: ["¡Papi, mire cuántos llevo!", "¡Quiubo, papi! Ya casi completo veinte.", "¿Salta un ratico conmigo?"],
    at: [-0.9, 12.7, facing(0.25, 1)],
    hail: 5,
    skips: true,
  },
  {
    file: "don_alvaro",
    name: "Don Álvaro",
    words: "Saludar a don Álvaro",
    lines: ["Buenas, vecino. Bien pueda, siga.", "¿Qué tal, don? Qué tarde tan bonita.", "Que le rinda, vecino."],
    at: [1.75, 14.75, facing(-0.5, -1)],
  },
  {
    file: "dona_rosa",
    name: "Doña Rosa",
    words: "Saludar a doña Rosa",
    lines: ["Buenas, vecino. ¿Qué se le ofrece?", "Siga, siga, con confianza.", "Hoy me llegó tomate del bueno."],
    at: [-3.15, -14.75, facing(1, 0.25)],
    hail: 4,
  },
  {
    file: "perro",
    words: "Acariciar al perro",
    lines: ["El perro mueve la cola.", "Le gusta que le rasquen la oreja."],
    route: [[-2.35, -15.6, 14], [-1.1, -13.4, 6], [-2.75, -10.2, 11], [-1.4, -16.9, 7]],
    round: true,
    beast: true,
  },
  // The family's own: he is not the one of the block.
  { file: "perro", id: "perro_casa", waits: true, dye: ["#c9a57e", "#6e4a32"], words: "Acariciar al perro", lines: ["El perro mueve la cola."], at: [0, 0, 0], beast: true },
  { file: "madre", name: "La mamá", waits: true, words: "Hablar con ella", lines: ["Entre, que se enfría el almuerzo."], at: [0, 0, 0] },
  {
    file: "domiciliario",
    words: "Saludar al domiciliario",
    lines: ["¿Qué más, vecino? Todo bien.", "Ya salgo con otro pedido.", "Con este sol sí da gusto rodar."],
    at: [1.3, -1.7, facing(-1, 0.45)],
  },
  {
    file: "don_hernando",
    name: "Don Hernando",
    words: "Saludar a don Hernando",
    lines: ["Buenas, veci. ¿Qué más de su vida?", "Sí salió el sol hoy, ¿no?", "Que le vaya bien, vecino."],
    at: [-2.95, -4.1, facing(0.12, -1)],
    chat: 0,
    also: ["cough"],
  },
  {
    file: "peaton_a",
    words: "Saludar",
    lines: ["Buenas tardes, ¿cómo va?", "Aquí, echando carreta un rato para no aburrirme.", "Que le vaya bonito."],
    at: [-2.85, -5.2, facing(0.08, 1)],
    chat: 1,
  },
  {
    file: "vecina_cartera",
    words: "Saludar",
    lines: ["Buenas tardes, vecino. ¿Por casualidad vio pasar el azul?", "Aquí sigo esperando el bus… hoy sí se demoró.", "Que esté muy bien."],
    at: [-2.7, -19.65, facing(1, -0.7)],
  },
  {
    file: "vecino_camiseta",
    words: "Saludar",
    lines: ["¡Quiubo, vecino! ¿Se anima a un partidito?", "Todo bien, ¿y usted?", "Nos vemos en la cancha."],
    route: [[-1.7, 10.6, 4], [-2.9, 3.4, 0], [-1.2, -4.6, 0], [-2.8, -8.9, 6]],
  },
  {
    file: "peaton_b",
    words: "Saludar",
    lines: ["Buenas, vecino, ¿qué tal?", "¿Cómo me le ha ido?", "Cuídese, pues."],
    route: [[2.9, 12.9, 5], [2.95, 6.6, 0], [1.2, 0.6, 0], [2.9, -9.6, 4], [2.85, -17.6, 6]],
  },
  {
    file: "peaton_c",
    words: "Saludar",
    lines: ["¿Qué más? ¿Bien o no?", "Por ahí dando una vuelta.", "Listo, vecino, que esté bien."],
    route: [[-1.4, -18.6, 0], [-5.2, -24.6, 0], [-11.6, -30.4, 5], [-6.2, -35.4, 0], [4.5, -35, 6], [12.6, -30.4, 0], [7.4, -22.2, 4], [1.2, -22.3, 0]],
    round: true,
  },
];
