import type { LevelPlan } from "../levels";

/** The hill over the city: the upper station of the cable car, the way up, the church
 *  and the balustrade. Nobody tells him about it, and only the cable gets there. */
export const PEAK: LevelPlan = {
  district: "monserrate",
  files: ["monserrate.json", "monserrate.bin", "monserrate.walk.bin"],
  light: "sky",
  height: [-1.5, 14.5],
  roof: 9,
  // The candles and the lantern that still burn, and the last three lights of the city.
  sky: {
    centre: [-1000, -1002], half: 56, chunk: 24,
    powered: [[-959, -998.5], [-976.4, -1003.4], [-980.7, -990.9], [-1035.7, -1025.3], [-954.9, -1017.8], [-1489.7, -1077.5], [-1351.4, -1147], [-1426.3, -1313.3]],
    candles: [0, 1, 2, 3, 4],
  },
  late: true,
  afoot: true,
  start: "start",
  marks: {},
  ways: [{ spot: { mark: "use_cabina", ahead: 0.55, up: 1.15, radius: 0.5 }, words: "Bajar a la ciudad", level: "street" }],
  doors: [
    { parts: ["door_santuario_l", "door_santuario_r"], open: "Abrir la iglesia", close: "Cerrar la iglesia" },
    { parts: ["door_estacion"], open: "Abrir la puerta", close: "Cerrar la puerta" },
  ],
  stores: [],
  remarks: [],
};
