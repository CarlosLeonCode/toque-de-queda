import { type Group, type ItemId, kind } from "./items";
import { COLD } from "./story/food";

/** What everything is good for, in a few words: the backpack says it, and so does
 *  the first one that he picks up. What nobody cooks yet is told as it is. */
const EACH: Partial<Record<ItemId, string>> = {
  agua: "para la casa · beberla devuelve el aire",
  cerveza_lotter: "beberla devuelve el aire",
  vendas: "H cura una herida",
  alcohol: "con una venda cura todas las heridas",
  sedante: "es para Lucía: dáselo en su puerta",
  velas: "alumbran dos minutos · se prenden con fósforos",
  fosforos: "alumbran un momento o prenden una vela · F",
  pilas: "las piden el doctor y otra gente",
  linterna: "F la prende y la apaga",
  botella: "lánzala lejos: el ruido se los lleva",
  lata_vacia: "lánzala lejos: el ruido se los lleva",
  chancla: "lánzala: los aturde un momento",
  cinta: "repara un arma gastada",
  cauchera: "un juguete: no sirve de arma",
  radio_portatil: "con pilas suena y atrae infectados",
  casete_salsa: "suena en la radio, con pilas",
  casete_vallenato: "suena en la radio, con pilas",
  disco_carranga: "suena en la radio, con pilas",
  casete_cumbia: "suena en la radio, con pilas",
  llave_moto: "abre las motos de la calle de tu casa",
  gasolina: "E junto a una moto o un carro sin tanque",
};
const GROUPS: Partial<Record<Group, string>> = {
  arma: "1 la saca y la guarda",
  municion: "se carga con R",
};

export function purpose(id: ItemId): string {
  const { group, note } = kind(id);
  if (group === "comida" && !EACH[id]) return COLD.includes(id) ? "para la mesa de la casa · comerlo devuelve el aire" : "cruda no se come: sirve de aporte en el refugio";
  return [EACH[id] ?? GROUPS[group], EACH[id] ? null : note].filter(Boolean).join(" · ");
}
