// Written by tools/aeropuerto_ts.py: change it there.
import type { ItemId } from "./items";
import type { LevelPlan } from "./levels";

/** The airport after the real El Dorado, Terminal 1: the bridge of departures, a part of its hall, the control of symptoms, a waiting room and the apron with the last aircraft. */
export const AEROPUERTO: LevelPlan = {
  district: "aeropuerto",
  files: ["aeropuerto.json", "aeropuerto.bin", "aeropuerto.walk.bin"],
  light: "sky",
  height: [-5.3, 17.4],
  sky: { centre: [-992, 935], half: 126, chunk: 34, powered: [[-989, 953], [-1019.6, 932], [-949.5, 956], [-977.6, 968.4], [-971.5, 902], [-980, 994], [-1020.5, 865.5], [-1009, 850]], cold: [0, 1, 2, 3, 4, 6], candles: [0, 3, 4, 6, 7] },
  late: true,
  start: "start",
  marks: {},
  ways: [{ spot: { mark: "to_26", ahead: 1.2, up: 1, radius: 0.8 }, words: "Ir a otra zona", level: "street" }],
  doors: [
    { parts: ["door_sal_l", "door_sal_r"], open: "Abrir la puerta 5", close: "Cerrar la puerta 5" },
    { parts: ["door_gate_l", "door_gate_r"], open: "Abrir la puerta 34", close: "Cerrar la puerta 34" },
    { parts: ["door_stairs"], open: "Abrir la puerta a la pista", close: "Cerrar la puerta a la pista" },
    { parts: ["door_passage_l", "door_passage_r"], open: "Abrir la puerta", close: "Cerrar la puerta" },
    { parts: ["door_staff"], open: "Abrir la puerta", close: "Cerrar la puerta" },
    { parts: ["door_radio"], open: "Abrir la puerta", close: "Cerrar la puerta" },
    { parts: ["door_belts"], open: "Abrir la puerta", close: "Cerrar la puerta" },
    { parts: ["door_wait_l", "door_wait_r"], open: "Abrir la puerta", close: "Cerrar la puerta" },
  ],
  stores: [],
  remarks: [
    { spot: { mark: "mira_tablero", ahead: 0, up: 2.6, radius: 1.6 }, words: "Mirar el tablero", line: "Todo cancelado. Menos uno: la 34." },
    { spot: { mark: "mira_lista", ahead: 0, up: 1.5, radius: 0.8 }, words: "Leer la lista", line: "Los tachados no volvieron a la fila." },
    { spot: { mark: "mira_dibujos", ahead: 0, up: 1.3, radius: 0.8 }, words: "Mirar los dibujos", line: "Un avión, una casa, un perro. Alguien esperó aquí con sus hijos." },
    { spot: { mark: "mira_radio", ahead: 0, up: 1.0, radius: 0.6 }, words: "Oír la radio", line: "«...pista libre hasta que amanezca. Repito: no hay otro vuelo.»" },
    { spot: { mark: "mira_registro", ahead: 0, up: 1.6, radius: 0.9 }, words: "Leer el registro", line: "Siete vuelos. Dos ya no contestan." },
    { spot: { mark: "mira_cama", ahead: 0, up: 0.4, radius: 0.7 }, words: "Mirar la cama", line: "Tendida. Quien dormía aquí pensaba volver." },
    { spot: { mark: "mira_turnos", ahead: 0, up: 1.6, radius: 0.9 }, words: "Leer los turnos", line: "Diez nombres. Ocho tachados." },
    { spot: { mark: "mira_comida", ahead: 0, up: 0.85, radius: 0.35 }, words: "Leer el papel", line: "Comida para dos. Para un día más." },
    { spot: { mark: "mira_ambulancia", ahead: 0, up: 0.8, radius: 0.7 }, words: "Mirar la camilla", line: "La bajaron con prisa. Nadie la volvió a subir." },
    { spot: { mark: "mira_mostrador", ahead: 0, up: 1.2, radius: 0.7 }, words: "Leer la planilla", line: "«Sobran sillas. Faltan los que no pasaron el control.»" },
    { spot: { mark: "mira_puestos", ahead: 0, up: 0.8, radius: 0.7 }, words: "Leer la hoja", line: "«Un puesto por persona sana. Sin excepciones.»" },
  ],
};

/** What one finds there: key, thing, metres, and how it is turned. */
export const AEROPUERTO_LOOT: [key: string, id: ItemId, x: number, y: number, z: number, yaw: number][] = [
  ["ae-drogueria-sedante", "sedante", -947.6, 1.215, 953.6, 0.4],
  ["ae-drogueria-vendas", "vendas", -951.6, 1.53, 959.1, 1.2],
  ["ae-drogueria-alcohol", "alcohol", -951.6, 1.53, 952.1, 0.2],
  ["ae-cafe-ponque", "ponque", -947.9, 1.21, 968.6, 0.3],
  ["ae-cafe-cafe", "cafe", -952.2, 1.22, 971.6, 0.9],
  ["ae-cafe-agua", "agua", -952.5, 1.22, 966.4, 0],
  ["ae-sala-pilas", "pilas", -991.1, 1.27, 940, 0.5],
  ["ae-sala-cinta", "cinta", -978.8, 1.27, 940, 1.1],
  ["ae-sala-chaqueta", "chaqueta", -998, 0.61, 977, 0.3],
  ["ae-control-vendas", "vendas", -1015.6, 0.92, 934.7, 0.2],
  ["ae-control-alcohol", "alcohol", -1015.6, 0.92, 930.1, 0.8],
  ["ae-ambulancia-sedante", "sedante", -1000.35, 0.98, 995.85, 0.4],
  ["ae-ambulancia-vendas", "vendas", -1001, 0.98, 995.95, 1.2],
  ["ae-bandas-morral", "morral_chico", -988.4, 0.79, 935.6, 0.6],
  ["ae-bandas-tenis", "tenis", -979.4, 0.79, 935.7, 0.3],
  ["ae-bandas-tubo", "tubo", -974.8, 0.18, 924.6, 0.7],
  ["ae-personal-chocolate", "chocolate", -967.38, 0.9, 933.05, 0.2],
  ["ae-personal-malta", "malta", -967.28, 0.9, 932.75, 0.1],
  ["ae-personal-linterna", "linterna", -966.98, 0.9, 932.9, 1.4],
  ["ae-radio-pilas", "pilas", -963.4, 0.9, 926.4, 0.3],
  ["ae-radio-portatil", "radio_portatil", -963.4, 0.9, 925.6, 1.57],
  ["ae-espera-agua", "agua", -1028.9, 0.23, 901.4, 0.4],
  ["ae-espera-atun", "atun", -990.1, 0.18, 902.6, 0.9],
  ["ae-pista-vendas", "vendas", -1012.8, -4.03, 861.8, 0.5],
  ["ae-pista-fosforos", "fosforos", -1012.8, -4.03, 860.9, 1],
];
