import type { Errand } from "../story/types";
import { ASKS } from "./lines";

/** What the survivors ask for. Each spot is on a thing beside whoever asks, so that
 *  talking to them and helping them are two things that E can do. */
export const ERRANDS: readonly Errand[] = [
  // El Centro, the church.
  { id: "velas_por_sedante", level: "centro", at: { x: -909.35, y: 1.02, z: -39.15, radius: 0.24 }, ...ASKS.velas_por_sedante, needs: [["velas", 2]], gives: [["sedante", 1]] },
  { id: "fosforos_banca", level: "centro", at: { x: -916.5, y: 0.95, z: -45.1, radius: 0.24 }, ...ASKS.fosforos_banca, needs: [["fosforos", 1]], gives: [["velas", 2]] },
  // Hayuelos, the refuge.
  { id: "aporte_ayuelos", level: "ayuelos", at: { x: 1112.2, y: 1.25, z: 38.75, radius: 0.3 }, ...ASKS.aporte_ayuelos, needs: [["harina_maiz", 1], ["leche_polvo", 1], ["panela", 1]], gives: [["sedante", 1], ["vendas", 2]] },
  { id: "cinta_costurera", level: "ayuelos", at: { x: 1116.2, y: 0.72, z: 66.4, radius: 0.18 }, ...ASKS.cinta_costurera, needs: [["cinta", 1]], gives: [["ruana_doblada", 1]] },
  { id: "leche_bebe", level: "ayuelos", at: { x: 1127.9, y: 0.72, z: 59.35, radius: 0.24 }, ...ASKS.leche_bebe, needs: [["leche_polvo", 1]], gives: [["chaqueta", 1]] },
  // What the doctor asks for on Day 29; what he tells comes after it, in the story.
  { id: "medicinas_rincon", level: "ayuelos", at: { x: 1112.3, y: 1.0, z: 25.15, radius: 0.36 }, ...ASKS.medicinas_rincon, needs: [["alcohol", 1], ["vendas", 2], ["pilas", 1]], gives: [["sedante", 1]], days: [29, 30] },
  // Takes nothing but the news: the lady of the church answers when he comes back.
  { id: "razon_iglesia", level: "ayuelos", at: { x: 1135.6, y: 0.75, z: 53.2, radius: 0.26 }, ...ASKS.razon_iglesia },
];
