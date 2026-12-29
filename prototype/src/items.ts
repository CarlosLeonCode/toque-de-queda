/** Everything that can be picked up. A new item needs its model in objetos.glb,
 *  under the same name (tools/objetos.py), and one line here. */

export type Group = "comida" | "agua" | "salud" | "luz" | "ruido" | "arma" | "municion" | "herramienta" | "moto" | "musica" | "ropa" | "carga";
/** Where a garment goes: one for each. */
export type BodyPart = "cabeza" | "hombros" | "torso" | "costado" | "pies";

export interface ItemKind {
  name: string;
  /** Its article, for what has to be told about it in a sentence. */
  the?: "el" | "la" | "los" | "las";
  group: Group;
  /** Slots that one pile takes, wherever they are free. */
  size: 0 | 1 | 2;
  /** How many make one pile. */
  stack: number;
  /** Slots of a bag: it is worn, never carried. */
  slots?: number;
  /** Of the body, for clothes: they too are worn, and otherwise in the trunk. */
  part?: BodyPart;
  /** Slots that a garment adds to any bag. */
  room?: number;
  /** How much of his steps is heard in these shoes, from 0 to 1. */
  tread?: number;
  /** Whether he uses it out of the backpack. */
  use?: boolean;
  /** Shots that one of these gives: ammunition is found, kept and spent by the box. */
  shots?: number;
  /** What it is good for, in a few words. */
  note?: string;
}

export const ITEMS = {
  arroz: { name: "Arroz Dayana", group: "comida", size: 1, stack: 3 },
  panela: { name: "Panela", group: "comida", size: 1, stack: 4 },
  atun: { name: "Atún Don Campos", group: "comida", size: 1, stack: 6 },
  frijoles: { name: "Fríjoles Menú", group: "comida", size: 1, stack: 4 },
  chocolate: { name: "Chocolate Diadema", group: "comida", size: 1, stack: 4 },
  arepas: { name: "Arepas", group: "comida", size: 1, stack: 4 },
  cafe: { name: "Café Sello Flojo", group: "comida", size: 1, stack: 4 },
  leche_polvo: { name: "Leche Ehcel", group: "comida", size: 1, stack: 3 },
  huevos: { name: "Huevos", group: "comida", size: 1, stack: 2 },
  harina_maiz: { name: "Harina de maíz", group: "comida", size: 1, stack: 3 },
  aceite: { name: "Aceite", group: "comida", size: 1, stack: 3 },
  papa: { name: "Papas", group: "comida", size: 1, stack: 4 },
  papa_criolla: { name: "Papas criollas", group: "comida", size: 1, stack: 4 },
  mazorca: { name: "Mazorca", group: "comida", size: 1, stack: 4 },
  platano: { name: "Plátano", group: "comida", size: 1, stack: 5 },
  guascas: { name: "Guascas", group: "comida", size: 1, stack: 5 },
  cilantro: { name: "Cilantro", group: "comida", size: 1, stack: 5 },
  queso: { name: "Queso", group: "comida", size: 1, stack: 3 },
  chicharron: { name: "Chicharrón", group: "comida", size: 1, stack: 4 },
  gallina: { name: "Gallina", group: "comida", size: 1, stack: 1 },
  tamal_cerrado: { name: "Tamal", group: "comida", size: 1, stack: 4 },
  ponque: { name: "Chocotramo", group: "comida", size: 1, stack: 6 },
  malta: { name: "Burrito Malta", group: "comida", size: 1, stack: 4 },
  cerveza_lotter: { name: "Cerveza Lotter", group: "comida", size: 1, stack: 4 },
  agua: { name: "Agua Vidrio", group: "agua", size: 1, stack: 3 },
  vendas: { name: "Vendas", group: "salud", size: 1, stack: 5, use: true, note: "curan una herida" },
  sedante: { name: "Sedante", group: "salud", size: 1, stack: 5 },
  alcohol: { name: "Alcohol", group: "salud", size: 1, stack: 3 },
  velas: { name: "Velas", group: "luz", size: 1, stack: 5 },
  fosforos: { name: "Fósforos", group: "luz", size: 1, stack: 6 },
  pilas: { name: "Pilas", group: "luz", size: 1, stack: 6 },
  linterna: { name: "Linterna", group: "luz", size: 1, stack: 1 },
  botella: { name: "Botella vacía", group: "ruido", size: 1, stack: 3 },
  lata_vacia: { name: "Lata vacía", group: "ruido", size: 1, stack: 4 },
  sarten: { name: "Sartén", group: "arma", size: 1, stack: 1 },
  chancla: { name: "Chancla de la mamá", group: "arma", size: 1, stack: 1 },
  palo_escoba: { name: "Palo de escoba", group: "arma", size: 1, stack: 1 },
  cuchillo: { name: "Cuchillo", group: "arma", size: 1, stack: 1 },
  machete: { name: "Machete", the: "el", group: "arma", size: 2, stack: 1 },
  // The sheath comes with the machete: it is never kept on its own.
  machete_funda: { name: "Funda de machete", group: "arma", size: 0, stack: 1 },
  bolillo: { name: "Bolillo", group: "arma", size: 1, stack: 1 },
  martillo: { name: "Martillo", group: "arma", size: 1, stack: 1 },
  tubo: { name: "Tubo", group: "arma", size: 1, stack: 1 },
  pata_de_cabra: { name: "Pata de cabra", the: "la", group: "arma", size: 2, stack: 1 },
  cauchera: { name: "Cauchera", group: "arma", size: 1, stack: 1 },
  revolver: { name: "Revólver", group: "arma", size: 1, stack: 1 },
  pistola: { name: "Pistola", group: "arma", size: 1, stack: 1 },
  escopeta_celador: { name: "Escopeta de celador", the: "la", group: "arma", size: 2, stack: 1 },
  escopeta_doble: { name: "Escopeta de dos cañones", the: "la", group: "arma", size: 2, stack: 1 },
  balas_revolver: { name: "Balas de revólver", group: "municion", size: 1, stack: 4, shots: 3, note: "tres en cada caja" },
  balas_pistola: { name: "Balas de pistola", group: "municion", size: 1, stack: 4, shots: 6, note: "seis en cada caja" },
  cartuchos: { name: "Cartuchos", group: "municion", size: 1, stack: 4, shots: 2, note: "dos en cada caja" },
  cinta: { name: "Cinta", group: "herramienta", size: 1, stack: 4 },
  radio_portatil: { name: "Radio portátil", group: "musica", size: 1, stack: 1 },
  casete_salsa: { name: "Casete de salsa", group: "musica", size: 1, stack: 3 },
  casete_vallenato: { name: "Casete de vallenato", group: "musica", size: 1, stack: 3 },
  casete_cumbia: { name: "Casete de cumbia", group: "musica", size: 1, stack: 3 },
  disco_carranga: { name: "Disco de carranga", group: "musica", size: 1, stack: 2 },
  llave_moto: { name: "Llave de la moto", group: "moto", size: 1, stack: 1 },
  gasolina: { name: "Gasolina", the: "la", group: "moto", size: 2, stack: 1 },
  ruana_doblada: { name: "Ruana", the: "la", group: "ropa", size: 0, stack: 1, part: "hombros" },
  sombrero_suelto: { name: "Sombrero vueltiao", the: "el", group: "ropa", size: 0, stack: 1, part: "cabeza" },
  carriel_suelto: { name: "Carriel", the: "el", group: "ropa", size: 0, stack: 1, part: "costado", room: 2, note: "dos espacios más" },
  alpargatas_par: { name: "Alpargatas", the: "las", group: "ropa", size: 0, stack: 1, part: "pies", tread: 0.45, note: "tus pasos suenan menos" },
  camiseta_doblada: { name: "Camiseta amarilla", the: "la", group: "ropa", size: 0, stack: 1, part: "torso" },
  chaqueta: { name: "Chaqueta", the: "la", group: "ropa", size: 0, stack: 1, part: "torso" },
  tenis: { name: "Tenis", the: "los", group: "ropa", size: 0, stack: 1, part: "pies" },
  morral_chico: { name: "Morral pequeño", group: "carga", size: 1, stack: 1, slots: 8 },
  morral_grande: { name: "Morral grande", group: "carga", size: 1, stack: 1, slots: 16 },
} satisfies Record<string, ItemKind>;

export type ItemId = keyof typeof ITEMS;

export const ITEM_IDS = Object.keys(ITEMS) as ItemId[];
export const kind = (id: ItemId): ItemKind => ITEMS[id];
export const isItem = (id: unknown): id is ItemId => typeof id === "string" && Object.hasOwn(ITEMS, id);

/** What keeps things: the two at home, and the suitcase of the refuge. */
export const STORES = {
  alacena: { name: "Alacena", takes: (id: ItemId) => kind(id).group === "comida" || kind(id).group === "agua" },
  baul: { name: "Baúl", takes: (id: ItemId) => kind(id).group !== "comida" && kind(id).group !== "agua" },
  maleta: { name: "Maleta", takes: () => true },
} as const;

export type StoreId = keyof typeof STORES;
export const STORE_IDS = Object.keys(STORES) as StoreId[];
/** What can lie in a backpack or a store. */
export const isKept = (id: ItemId): boolean => kind(id).size > 0 && !kind(id).slots;
/** Where a thing goes at home. */
export const homeOf = (id: ItemId): StoreId => STORE_IDS.find((store) => STORES[store].takes(id))!;

/** What he wears to carry things in. */
export interface Bag {
  id: "canguro" | "morral_chico" | "morral_grande";
  name: string;
  slots: number;
}

const worn = (id: "morral_chico" | "morral_grande"): Bag => ({ id, name: ITEMS[id].name, slots: ITEMS[id].slots });

/** From the smallest, which he has from the start, to the largest. */
export const BAGS: readonly Bag[] = [{ id: "canguro", name: "Canguro", slots: 4 }, worn("morral_chico"), worn("morral_grande")];

/** The one that holds so much. */
export const bagOf = (slots: number): Bag => BAGS.find((bag) => bag.slots >= slots) ?? BAGS[BAGS.length - 1]!;

const BRAND_FIRST = /^(Burrito|Chocotramo)/;
/** A name inside a sentence, where brands keep their capitals. */
export const within = (name: string): string => (BRAND_FIRST.test(name) ? name : name.charAt(0).toLowerCase() + name.slice(1));

/** Why he keeps on what holds some of his things. */
export const TIGHT = "Primero saca algo: así no te cabe todo lo que llevas";

/** Why a bag does not take it. */
export function refusal(id: ItemId, bag: Bag): string {
  const { name, the, size } = kind(id);
  const full = `No cabe en el ${within(bag.name)}`;
  return size > 1 ? `${full}: ${the} ${within(name)} ocupa dos espacios` : full;
}
