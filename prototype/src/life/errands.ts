import type { Errand } from "../story/types";

/** Small things to do in the zones. The story runs them; what they change is in
 *  places.ts, by the same flags. Every text here is [P]. */
export const ERRANDS: readonly Errand[] = [
  {
    id: "cementerio_vela",
    level: "cementerio",
    at: { x: 26.6, y: 0.55, z: 1007.85, radius: 0.5 },
    words: "Encender una vela",
    ask: "Estas se consumieron. Si trajeras una vela, se la prendías.",
    needs: [["velas", 1]],
    done: "Por los que no alcanzamos a despedir.",
    wordsAfter: "Mirar la vela",
    after: "Todavía sigue prendida.",
  },
  {
    // In the police post, whose board says that of four patrols one came back.
    id: "hayuelos_radio",
    level: "ayuelos",
    at: { x: 1151.6, y: 1.08, z: 144.5, radius: 0.42 },
    words: "Ponerle pilas al radio",
    ask: "No prende. Toca conseguirle pilas.",
    needs: [["pilas", 1]],
    done: "Se oye bajito: «Aquí Hayuelos. Seguimos cuarenta y tres.»",
    wordsAfter: "Escuchar el radio",
    after: "Ahí siguen. Cuarenta y tres.",
  },
  {
    id: "instituto_luz",
    level: "instituto",
    at: { x: 1009.5, y: 1.42, z: 1036.55, radius: 0.55 },
    words: "Prender la planta",
    ask: "La planta no da más. Si aparece un bidón de gasolina, se prende.",
    needs: [["gasolina", 1]],
    done: "Volvió la luz. Al menos aguanta unas horas.",
    wordsAfter: "Mirar la planta",
    after: "Mejor dejarla quieta.",
  },
  {
    id: "aeropuerto_pista",
    level: "aeropuerto",
    at: { x: -1018.1, y: -4.1, z: 867.7, radius: 0.6 },
    words: "Encender la pista",
    ask: "Se peló el cable. Con cinta sale andando.",
    needs: [["cinta", 1]],
    done: "Al menos la pista ya se alcanza a ver desde arriba.",
    wordsAfter: "Mirar la consola",
    after: "Las luces de la pista siguen encendidas.",
  },
  {
    id: "centro_ajedrez",
    level: "centro",
    at: { x: -903.6, y: 0.74, z: 36.2, radius: 0.5 },
    words: "Mover un peón",
    ask: "",
    done: "Le toca al otro.",
    wordsAfter: "Mirar el tablero",
    after: "Le toca al otro.",
  },
];
