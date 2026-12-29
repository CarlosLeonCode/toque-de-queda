import * as THREE from "three";
import { GLTFLoader, type GLTF } from "three/examples/jsm/loaders/GLTFLoader.js";
import { Body, Door, type Swing } from "./muestra-cuerpo";
import { applyDance, type Dance, DANCE_BPM, DANCE_NAMES, DANCES, type DanceBones, findDanceBones } from "./dance";
import { ENGINES, MOTORS, type EngineName, type Motor } from "./motor";
import { type Bed, type Clash, type Cry, type Floor, Sound } from "./sound";

/** The test map: every finished model at its real size, to walk around it, jump
 *  and go inside. Its list comes from tools/muestra.py. */
interface Entry {
  file: string;
  label: string;
  /** Its pieces one by one: on tables, or on the floor. */
  split?: boolean;
  floor?: boolean;
  /** Clothes, worn by the father. */
  wear?: boolean;
  /** File with the movements that several people share. */
  clips?: string;
  /** A house, and whether it has rooms already. */
  home?: boolean;
  rooms?: boolean;
  tower?: boolean;
  far?: boolean;
}
interface Section {
  title: string;
  models: Entry[];
}
interface Piece {
  object: THREE.Object3D;
  label: string;
}

const TABLE = 0.92;
const WIDE = 24; // widest row, in metres
const LOOK = 0.0022;
const base = `${import.meta.env.BASE_URL}muestra/`;
const element = <T extends HTMLElement>(id: string) => document.querySelector<T>(`#${id}`)!;
const canvas = element<HTMLCanvasElement>("view");
const help = element("help");
const nav = element("sections");
const prompt = element("prompt");
const caption = element("sound");

const renderer = new THREE.WebGLRenderer({ canvas, antialias: true });
renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5));
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(70, 1, 0.06, 2400);
camera.rotation.order = "YXZ";

const sky = new THREE.HemisphereLight(0xffffff, 0xffffff, 1);
const sun = new THREE.DirectionalLight(0xffffff, 1);
const SUN = new THREE.Vector3(-44, 76, 60);
sun.castShadow = true;
sun.shadow.mapSize.set(2048, 2048);
sun.shadow.normalBias = 0.04;
Object.assign(sun.shadow.camera, { left: -26, right: 26, top: 26, bottom: -26, near: 1, far: 200 });
scene.add(sky, sun, sun.target);

const ground = new THREE.Mesh(new THREE.PlaneGeometry(3000, 3000).rotateX(-Math.PI / 2), new THREE.MeshLambertMaterial({ color: 0xb9b2a4 }));
ground.position.y = -0.012;
ground.receiveShadow = true;
scene.add(ground);

let sunny = true;
const hill: { material: THREE.MeshStandardMaterial; color: THREE.Color }[] = [];
function weather(): void {
  const air = new THREE.Color(sunny ? 0x86d2f6 : 0x8d8c84);
  scene.background = air;
  scene.fog = new THREE.Fog(air, sunny ? 110 : 35, sunny ? 420 : 150);
  sky.color.set(sunny ? 0xd6e6fa : 0xb4bfcc);
  sky.groundColor.set(sunny ? 0xcbb797 : 0x8f8272);
  sky.intensity = sunny ? 1.7 : 1.4;
  sun.color.set(sunny ? 0xffebc8 : 0xece4d4);
  sun.intensity = sunny ? 2.6 : 0.6;
  for (const { material, color } of hill) material.color.copy(color).multiplyScalar(sunny ? 1 : 0.45);
}
weather();

/** A few lamps, always at the light marks closest to the eyes. */
const marks: THREE.Vector3[] = [];
const lamps = Array.from({ length: 4 }, () => new THREE.PointLight(0xffd9a0, 0, 7));
scene.add(...lamps);
function lightUp(eyes: THREE.Vector3): void {
  marks.sort((a, b) => a.distanceToSquared(eyes) - b.distanceToSquared(eyes));
  lamps.forEach((lamp, i) => {
    const mark = marks[i];
    lamp.intensity = mark && mark.distanceTo(eyes) < 14 ? 5 : 0;
    if (mark) lamp.position.copy(mark);
  });
}

/** A name that always faces the camera. */
function sign(words: string, size: number): THREE.Sprite {
  const board = document.createElement("canvas");
  const pen = board.getContext("2d")!;
  const font = "600 52px system-ui, sans-serif";
  pen.font = font;
  board.width = Math.ceil(pen.measureText(words).width) + 48;
  board.height = 80;
  pen.font = font;
  pen.fillStyle = "#ffffff";
  pen.beginPath();
  pen.roundRect(0, 0, board.width, board.height, 16);
  pen.fill();
  pen.fillStyle = "#1d2329";
  pen.textBaseline = "middle";
  pen.fillText(words, 24, 43);
  const map = new THREE.CanvasTexture(board);
  map.colorSpace = THREE.SRGBColorSpace;
  const sprite = new THREE.Sprite(new THREE.SpriteMaterial({ map, fog: false }));
  sprite.scale.set((size * board.width) / board.height, size, 1);
  return sprite;
}

function bounds(object: THREE.Object3D): THREE.Box3 {
  object.updateWorldMatrix(true, true);
  return new THREE.Box3().setFromObject(object, true);
}

function shadows(object: THREE.Object3D): void {
  object.traverse((node) => {
    // Spare parts for other poses, such as a bag on the lap.
    if (node.userData.hidden) node.visible = false;
    if (!(node instanceof THREE.Mesh)) return;
    node.castShadow = node.receiveShadow = true;
    node.frustumCulled = !(node instanceof THREE.SkinnedMesh);
  });
}

/** Plays every clip in turn, a few seconds each. */
const players: { root: THREE.Object3D; mixer: THREE.AnimationMixer; clips: THREE.AnimationClip[]; now: number; left: number; pitch: number; cry: { name: Cry; wait: number } | null; danceBones?: DanceBones; danceRest?: [THREE.Bone, THREE.Quaternion][] }[] = [];
const dancers: (typeof players)[number][] = [];
let activeDance: Dance | null = null;
let danceTime = 0;
let stopDanceMusic: (() => void) | null = null;
const danceBar = element("dance");
const danceButtons = new Map<Dance | null, HTMLButtonElement>();
function setDance(next: Dance | null, jump = false): void {
  activeDance = next;
  danceTime = 0;
  stopDanceMusic?.();
  stopDanceMusic = null;
  for (const [key, btn] of danceButtons) btn.setAttribute("aria-pressed", String(key === next));
  for (const dancer of dancers) {
    dancer.mixer.stopAllAction();
    if (next) {
      const idle = dancer.clips.find((clip) => clip.name === "idle") ?? dancer.clips[0];
      if (idle) dancer.mixer.clipAction(idle).play();
    } else {
      dancer.left = 0;
    }
  }
  const lead = dancers[0];
  if (next && lead) {
    const pos = lead.root.getWorldPosition(new THREE.Vector3());
    if (jump && body.position.distanceTo(pos) > 6) visit(pos.x, pos.y, pos.z + 2.6, 0);
    void sound.start().then(() => {
      if (activeDance !== next) return;
      stopDanceMusic?.();
      stopDanceMusic = sound.radio(next, pos);
    });
  }
}
for (const key of [null, ...DANCES] as const) {
  const btn = document.createElement("button");
  btn.type = "button";
  btn.textContent = key === null ? "Normal" : DANCE_NAMES[key];
  btn.setAttribute("aria-pressed", String(key === null));
  btn.addEventListener("click", () => (setDance(key, true), btn.blur()));
  danceButtons.set(key, btn);
  danceBar.append(btn);
}
/** The infected: how deep each voice is, and what is heard in each movement after how many seconds. */
const VOICES: Record<string, number> = { infectado_ruana: 0.88, infectado_hincha: 1, infectado_senora: 1.24 };
const CALLS: Record<string, { name: Cry; wait: number }> = {
  idle: { name: "vaga", wait: 0.6 }, search: { name: "vaga", wait: 0.4 }, walk: { name: "vaga", wait: 0.8 }, chase: { name: "persigue", wait: 0.1 }, notice: { name: "sospecha", wait: 0.4 },
  grab: { name: "agarra", wait: 0.25 }, pushed: { name: "empujado", wait: 0.05 }, fall: { name: "cae", wait: 0.45 },
};
function perform(root: THREE.Object3D, clips: THREE.AnimationClip[], pitch = 0, dances = false): void {
  if (!clips.length) return;
  const entry: (typeof players)[number] = { root, mixer: new THREE.AnimationMixer(root), clips, now: pitch ? (players.length * 3) % clips.length : -1, left: 0, pitch, cry: null };
  if (dances) {
    entry.danceBones = findDanceBones(root);
    entry.danceRest = Object.values(entry.danceBones).filter((b): b is THREE.Bone => !!b).map((b) => [b, b.quaternion.clone()]);
    dancers.push(entry);
  }
  players.push(entry);
}

const NAMES: Record<string, string> = {
  escopeta_celador: "Escopeta de celador", escopeta_doble: "Escopeta de dos cañones", revolver: "Revólver", balas_revolver: "Balas de revólver", balas_pistola: "Balas de pistola",
  cerveza_lotter: "Cerveza Lotter", cerveza_seis: "Sixpack de Lotter", malta: "Burrito Malta", ponque: "Chocotramo", chancla: "Chancla de la mamá", canguro: "Canguro",
  arroz: "Arroz Dayana", chocolate: "Chocolate Diadema", agua: "Agua Vidrio",
  atun: "Atún Don Campos", cafe: "Café Sello Flojo", frijoles: "Fríjoles Menú", fosforos: "Fósforos", sarten: "Sartén", platano: "Plátano", chicharron: "Chicharrón",
  sarten_huevos: "Sartén con huevos", radio_portatil: "Radio", palo_escoba: "Palo de escoba", leche_polvo: "Leche Ehcel", lata_vacia: "Lata vacía",
  machete_funda: "Machete con funda", llave_moto: "Llave de la moto", ruana_doblada: "Ruana", sombrero_suelto: "Sombrero vueltiao",
  carriel_suelto: "Carriel", alpargatas_par: "Alpargatas", camiseta_doblada: "Camiseta amarilla",
  calle_boards: "Tablas", calle_bottle_crate: "Canasta de envases", calle_cables: "Cables", calle_carton: "Cartón", calle_crate: "Guacal",
  calle_drain_cover: "Alcantarilla", calle_lamp_post: "Farol", calle_newspaper: "Periódico", calle_pavement_a: "Andén", calle_pavement_b: "Andén roto",
  calle_road_a: "Calle empedrada", calle_road_b: "Calle con charco", calle_rubbish_bag_a: "Bolsa de basura", calle_rubbish_bag_b: "Bolsa abierta",
  calle_utility_pole: "Poste de luz",
  carrito_dulces: "Carrito de dulces", carrito_dulces_volcado: "Carrito volcado", aviso_minutos: "Minutos", aviso_arriendo: "Se arrienda", aviso_tamales: "Hay tamales",
  aviso_hielo: "Se vende hielo", aviso_pan: "No hay pan", aviso_hijo: "Busco a mi hijo", grafiti_2600: "Grafiti 2600", grafiti_vivos: "Seguimos vivos", grafiti_firmas: "Firmas",
  mural_colibri: "Mural del colibrí", telefono_publico: "Teléfono público", matera_llanta_alta: "Matera de llanta", matera_llanta_baja: "Matera baja", mesa_plastica: "Mesa plástica",
  silla_plastica: "Silla plástica", poste_luz: "Poste con transformador", cables_a_torcido: "Cables al poste torcido", nevera_tienda: "Nevera", exhibidor_mecato: "Mecato",
  balde_escobas: "Escobas", bulto_papa: "Bulto de papa", botellon_agua: "Botellón de agua", panal_huevos: "Huevos", caja_panela: "Caja de panela", caja_veladoras: "Veladoras",
  papel_higienico: "Papel higiénico", colgante_salchichon: "Salchichón", ristra_ajo: "Ajos", aviso_huevos: "Hay huevos", aviso_recargas: "Recargas", aviso_no_hay: "No insista",
  aviso_cerrado: "Cerrado", precio_libra: "Precio", pizarra_precios: "Precios de hoy", nota_rosa: "Nota de doña Rosa",
};
const nice = (name: string) => NAMES[name] ?? (name.charAt(0).toUpperCase() + name.slice(1)).replaceAll("_", " ");

const body = new Body();
const sound = new Sound();
/** Which recording each section has, so that all of them can be compared. */
const HEARD: Record<string, Bed> = { Objetos: "plaza", Gente: "plaza", "Vehículos": "chapinero", "Calle y negocios": "voces", Casas: "flores", "La torre": "chapinero" };
const zones: { from: number; bed: Bed }[] = [];
/** Where the floor is made of boards: the flats and the upper storeys. */
const boards: THREE.Box3[] = [];
/** Vehicles to stand in, whose floor sounds like metal. */
const decks: THREE.Box3[] = [];
const wood = new THREE.MeshLambertMaterial({ color: 0xf2ecdf });

/** Doors of models that do not say themselves how far they open. */
const SWINGS: Record<string, Swing> = {
  door_front: { turn: -88 }, door_bathroom: { turn: -94 }, door_lucia: { turn: 92 }, alacena_door_l: { turn: -112 }, alacena_door_r: { turn: 112 },
  fridge_door: { turn: 100 }, stair_door_5: { turn: 95 }, stair_door_0: { turn: 95 }, entrance_door_l: { turn: 88 }, entrance_door_r: { turn: -88 },
  lift_door_5_l: { slide: -0.52 }, lift_door_5_r: { slide: 0.52 },
  sedan_boot: { tip: 72 }, moto_box_lid: { tip: 95 },
  ...Object.fromEntries(["taxi", "sedan", "compacto", "camioneta"].flatMap((car) => [[`${car}_door_left`, { turn: -62 }], [`${car}_door_right`, { turn: 62 }]])),
  ...Object.fromEntries(["bus_azul", "bus_azul_centro", "buseta_azul", "buseta_azul_centro"].flatMap((bus) => ["front", "rear"].flatMap((at) => [[`${bus}_door_${at}_a`, { turn: 90 }], [`${bus}_door_${at}_b`, { turn: -90 }]]))),
};

/** Makes a model solid, and its doors usable. */
function settle(object: THREE.Object3D): void {
  object.updateWorldMatrix(true, true);
  const doors = new Set<THREE.Object3D>();
  object.traverse((node) => {
    if (node.name.startsWith("light_") && !/window|_503$/.test(node.name)) marks.push(node.getWorldPosition(new THREE.Vector3()));
    if (node.name.startsWith("after_")) node.visible = false;
    const told = node.userData as { open?: number; lift?: number; axis?: string; start?: number };
    const swing = told.open !== undefined ? (told.axis === "x" ? { tip: told.open } : { turn: told.open }) : told.lift !== undefined ? { lift: told.lift } : SWINGS[node.name];
    if (!swing) return;
    doors.add(node);
    const door = new Door(node, swing);
    body.doors.push(door);
    if (told.start) body.use(door); // Its people left it open.
  });
  body.add(object, (node) => doors.has(node) || node.name.startsWith("after_"));
}

/** The doors that open together with one: both leaves. */
function leaves(door: Door): Door[] {
  const pair = (name: string) => name.replace(/_(l|r|a|b|left|right)(_fold)?$/, "");
  return body.doors.filter((other) => pair(other.node.name) === pair(door.node.name) && other.middle.distanceTo(door.middle) < 1.3);
}

/** What goes on a wall gets a piece of one, at the height of the eyes. */
const ON_WALL = /^(aviso|grafiti|mural|toldo|precio|pizarra|nota|colgante|ristra)/;
function hang(object: THREE.Object3D): void {
  const box = bounds(object), tall = box.max.y - box.min.y;
  object.position.y += Math.max(0.35, 1.55 - tall / 2) - box.min.y;
  const high = Math.max(2.2, Math.max(0.35, 1.55 - tall / 2) + tall + 0.25);
  const wall = new THREE.Mesh(new THREE.BoxGeometry(box.max.x - box.min.x + 0.3, high, 0.08), wood);
  wall.position.set((box.min.x + box.max.x) / 2, high / 2, box.min.z - 0.04);
  shadows(wall);
  scene.add(wall);
  body.add(wall);
}

/** Sets things out from left to right, in as many rows as they need, with their
 *  fronts in line. Returns where the last row ends. */
function rows(pieces: Piece[], from: number, gap: number, wide = WIDE): number {
  const sizes = pieces.map(({ object }) => bounds(object));
  let z = from;
  for (let first = 0; first < pieces.length; ) {
    let width = -gap, depth = 0, last = first;
    for (; last < pieces.length; last++) {
      const box = sizes[last]!;
      const more = box.max.x - box.min.x + gap;
      if (last > first && width + more > wide) break;
      width += more;
      depth = Math.max(depth, box.max.z - box.min.z);
    }
    let x = -width / 2;
    for (let i = first; i < last; i++) {
      const { object, label } = pieces[i]!, box = sizes[i]!;
      object.position.x += x - box.min.x;
      object.position.z += z - box.max.z;
      // Paving is modelled below the kerb: here it lies on the floor.
      object.position.y -= Math.min(0, box.min.y);
      if (ON_WALL.test(object.name)) hang(object);
      const tag = sign(label, 0.17);
      tag.position.set(x + (box.max.x - box.min.x) / 2, Math.min(box.max.y, 3.4) + 0.3, z);
      scene.add(object, tag);
      const engine = object.userData.engine as EngineName | null | undefined;
      if (engine !== undefined) vehicles.push({ engine, name: label, at: new THREE.Vector3(tag.position.x, 0.6, z + (box.min.z - box.max.z) / 2), half: [(box.max.x - box.min.x) / 2, (box.max.z - box.min.z) / 2] });
      x += box.max.x - box.min.x + gap;
    }
    z -= depth + 2.6;
    first = last;
  }
  return z;
}

/** What some things sound like: each noise, and after how many seconds. */
const SWUNG: [Clash, number][] = [["aire", 0], ["golpe", 0.2]];
const NOISES: Record<string, [Clash, number][]> = {
  sarten: [["aire", 0], ["sarten", 0.2]], revolver: [["revolver", 0]], pistola: [["pistola", 0]], escopeta_celador: [["escopeta", 0], ["bombeo", 0.7]], escopeta_doble: [["escopeta_doble", 0]],
  balas_revolver: [["recarga", 0]], balas_pistola: [["recarga", 0]], cartuchos: [["cartucho", 0], ["cartucho", 0.45]],
  machete: SWUNG, cuchillo: SWUNG, bolillo: SWUNG, martillo: SWUNG, tubo: SWUNG, pata_de_cabra: SWUNG, palo_escoba: SWUNG, chancla: SWUNG,
};
const noisy: { at: THREE.Vector3; noises: [Clash, number][] }[] = [];
let heard: (typeof noisy)[number] | null = null;
/** The noisy thing one looks at from close by. */
function listen(): (typeof noisy)[number] | null {
  const ahead = camera.getWorldDirection(new THREE.Vector3());
  let best: (typeof noisy)[number] | null = null, score = 0.86;
  for (const thing of noisy) {
    const way = thing.at.clone().sub(camera.position), far = way.length();
    const facing = far < 2.6 ? way.normalize().dot(ahead) : 0;
    if (facing > score) [best, score] = [thing, facing];
  }
  return best;
}

/** A short ride that is only heard: it starts, idles, goes up and down, brakes and
 *  sounds its horn. Seconds, and how fast the engine turns at each. */
const RIDE: [number, number][] = [[0, 0], [2.4, 0], [4.6, 0.95], [5.2, 0.6], [7, 1], [8.6, 0.15], [9.4, 0], [11, 0]];
interface Vehicle { engine: EngineName | null; name: string; at: THREE.Vector3; half: [x: number, z: number] }
const vehicles: Vehicle[] = [];
let parked: Vehicle | null = null;
let ride: { motor: Motor; at: THREE.Vector3; engine: EngineName; time: number; last: number; braked: boolean } | null = null;
function setOff({ engine, at }: Vehicle): void {
  if (ride) return void (ride.time = Math.max(ride.time, 9.4));
  if (!engine) {
    sound.road("bici_pedales", at);
    return void setTimeout(() => sound.road("bici_pinon", at), 3700);
  }
  const motor = sound.motor(engine);
  if (!motor) return;
  sound.road(MOTORS[ENGINES[engine].motor].start, at, { pitch: ENGINES[engine].tune, strength: ENGINES[engine].loud });
  ride = { motor, at, engine, time: 0, last: 0, braked: false };
}
function drive(dt: number): void {
  if (!ride) return;
  const { motor, at, engine } = ride, { motor: kind, tune } = ENGINES[engine], recorded = MOTORS[kind];
  ride.time += dt;
  const next = RIDE.findIndex(([when]) => when > ride!.time);
  if (next < 0) {
    motor.stop();
    if ("stop" in recorded) sound.road(recorded.stop, at, { pitch: tune });
    setTimeout(() => motor.dispose(), 800);
    ride = null;
    return;
  }
  const [from, low] = RIDE[next - 1]!, [to, high] = RIDE[next]!;
  const turns = THREE.MathUtils.lerp(low, high, (ride.time - from) / (to - from));
  if (ride.time > ("stop" in recorded ? 1.6 : 0.5)) motor.run(turns, high > low ? 1 : 0, at);
  if (ride.last < 7.2 && ride.time >= 7.2) sound.road("frena", at);
  if (ride.last < 9.8 && ride.time >= 9.8) sound.road("bocina", at, { pitch: recorded.horn * tune ** 0.5 });
  ride.last = ride.time;
}
/** The nearest vehicle. A bicycle has no engine, but its pedals and its freewheel. */
function beside(): Vehicle | null {
  let best: Vehicle | null = null, near = 1.6;
  for (const vehicle of vehicles) {
    const { at, half } = vehicle, out = (a: number, b: number, reach: number) => Math.max(0, Math.abs(a - b) - reach);
    const far = Math.hypot(out(at.x, camera.position.x, half[0]), out(at.z, camera.position.z, half[1]));
    if (far < near) [best, near] = [vehicle, far];
  }
  return best;
}

/** The same on a table, so that small things are close to the eyes. */
function table(pieces: Piece[], z: number, gap: number): number {
  const sizes = pieces.map(({ object }) => bounds(object));
  const width = sizes.reduce((sum, box) => sum + (box.max.x - box.min.x) + gap, -gap);
  const depth = Math.max(...sizes.map((box) => box.max.z - box.min.z));
  let x = -width / 2;
  pieces.forEach(({ object, label }, i) => {
    const box = sizes[i]!;
    object.position.x += x - box.min.x;
    object.position.y += TABLE - box.min.y;
    object.position.z += z - (box.min.z + box.max.z) / 2;
    const tag = sign(label, 0.055);
    tag.position.set(x + (box.max.x - box.min.x) / 2, TABLE + box.max.y - box.min.y + 0.09, z);
    const noises = NOISES[object.name];
    if (noises) noisy.push({ at: new THREE.Vector3(tag.position.x, TABLE, z), noises });
    scene.add(object, tag);
    x += box.max.x - box.min.x + gap;
  });
  const desk = new THREE.Group();
  const top = new THREE.Mesh(new THREE.BoxGeometry(width + 0.5, 0.06, depth + 0.3), wood);
  top.position.set(0, TABLE - 0.03, z);
  const foot = new THREE.Mesh(new THREE.BoxGeometry(width, TABLE - 0.06, depth * 0.6), wood);
  foot.position.set(0, (TABLE - 0.06) / 2, z);
  desk.add(top, foot);
  shadows(desk);
  scene.add(desk);
  body.add(desk);
  return z - depth - 1.7;
}

/** Houses on both sides of a street, facing each other. */
function street(homes: Piece[], from: number): number {
  const ends: [number, number] = [from, from];
  homes.forEach(({ object, label }, i) => {
    const side = i % 2;
    object.rotation.y = side ? -Math.PI / 2 : Math.PI / 2;
    const box = bounds(object);
    object.position.x += side ? 5.5 - box.min.x : -5.5 - box.max.x;
    object.position.z += ends[side]! - box.max.z;
    const tag = sign(label, 0.2);
    tag.position.set(side ? 5.3 : -5.3, 2.9, ends[side]! - (box.max.z - box.min.z) / 2);
    scene.add(object, tag);
    ends[side] = ends[side]! - (box.max.z - box.min.z) - 0.3;
  });
  return Math.min(...ends);
}

let yaw = 0;
let pitch = 0;
function visit(x: number, y: number, z: number, turn = 0): void {
  body.place(x, y, z);
  yaw = turn;
  pitch = -0.14;
}
function button(title: string, go: () => void): void {
  const made = document.createElement("button");
  made.type = "button";
  made.textContent = title;
  made.addEventListener("click", () => {
    go();
    made.blur();
  });
  nav.append(made);
}

/** Cuts away what a mesh has inside a box, given in its own axes. */
function carve(mesh: THREE.Mesh, box: THREE.Box3): void {
  const flat = mesh.geometry.index ? mesh.geometry.toNonIndexed() : mesh.geometry;
  const names = Object.keys(flat.attributes);
  const sizes = names.map((name) => flat.getAttribute(name).itemSize);
  const at = names.indexOf("position");
  const shift = sizes.slice(0, at).reduce((sum, size) => sum + size, 0);
  const read = (i: number) => names.flatMap((name, k) => Array.from({ length: sizes[k]! }, (_, c) => flat.getAttribute(name).getComponent(i, c)));
  const kept: number[][] = [];
  const count = flat.getAttribute("position").count;
  for (let i = 0; i < count; i += 3) {
    let rest = [read(i), read(i + 1), read(i + 2)];
    // Plane by plane, what lies outside is kept and the rest goes on.
    for (const axis of [0, 1, 2]) {
      for (const [limit, sense] of [[box.min.getComponent(axis), 1], [box.max.getComponent(axis), -1]] as const) {
        const side = (corner: number[]) => (corner[shift + axis]! - limit) * sense;
        const inner: number[][] = [], outer: number[][] = [];
        rest.forEach((corner, k) => {
          const next = rest[(k + 1) % rest.length]!;
          const a = side(corner), b = side(next);
          (a >= 0 ? inner : outer).push(corner);
          if (a >= 0 === b >= 0) return;
          const cut = corner.map((value, c) => value + (next[c]! - value) * (a / (a - b)));
          inner.push(cut);
          outer.push(cut);
        });
        for (let k = 2; k < outer.length; k++) kept.push(outer[0]!, outer[k - 1]!, outer[k]!);
        rest = inner;
      }
    }
  }
  const made = new THREE.BufferGeometry();
  let from = 0;
  names.forEach((name, k) => {
    const size = sizes[k]!, start = from;
    made.setAttribute(name, new THREE.BufferAttribute(new Float32Array(kept.flatMap((corner) => corner.slice(start, start + size))), size));
    from += size;
  });
  mesh.geometry = made;
}

/** Front, hallways and flat share one set of axes once they are moved together. */
function raise(models: Map<string, THREE.Object3D>, x: number, z: number): void {
  const front = models.get("torre_fachada"), inside = models.get("torre"), flat = models.get("apartamento");
  if (!front || !inside || !flat) return;
  front.position.set(x, 0, z);
  const parts = [inside, flat];
  for (const number of [501, 503]) {
    const home = models.get(`apto_${number}`);
    if (home) {
      parts.push(home);
      inside.getObjectByName(`hull_${number}`)?.removeFromParent();
    } else delete inside.getObjectByName(`door_${number}`)?.userData.open; // Nothing behind it yet: it stays shut.
  }
  for (const part of parts) part.position.set(x - 7, 11.84, z - 6.6);
  for (const name of ["lobby_stub", "entrance_door_l", "entrance_door_r"]) front.getObjectByName(name)?.removeFromParent();
  // Its wall goes on behind the entrance, where the lobby is.
  front.getObjectByName("tower_front")?.traverse((node) => {
    if (node instanceof THREE.Mesh) carve(node, new THREE.Box3(new THREE.Vector3(-3.52, -1, -13), new THREE.Vector3(3.52, 3.1, -0.3)));
  });
  for (const part of [front, ...parts]) {
    scene.add(part);
    settle(part);
  }
  for (const home of parts.slice(1)) boards.push(new THREE.Box3().setFromObject(home));
  const bed = flat.getObjectByName("spawn_bed")?.getWorldPosition(new THREE.Vector3());
  if (bed) button("Apartamento 502", () => visit(bed.x, bed.y, bed.z, Math.PI));
}

async function build(): Promise<void> {
  const loader = new GLTFLoader();
  const sections = (await (await fetch(`${base}list.json`, { cache: "no-store" })).json()) as Section[];
  const failed: string[] = [];
  const loaded = new Map<Entry, GLTF>();
  const moves = new Map<string, THREE.AnimationClip[]>();
  const shared = new Set(sections.flatMap(({ models }) => models.flatMap(({ clips }) => clips ?? [])));
  await Promise.all([...shared].map(async (name) => moves.set(name, (await loader.loadAsync(base + name)).animations)));
  await Promise.all(
    sections.flatMap((section) =>
      section.models.map(async (entry) => {
        try {
          loaded.set(entry, await loader.loadAsync(base + entry.file));
        } catch {
          failed.push(entry.file);
        }
      }),
    ),
  );
  const file = (name: string) => [...loaded].find(([entry]) => entry.file.startsWith(`${name}.`));
  let z = 0;
  for (const section of sections) {
    const start = z;
    zones.push({ from: start + 4.5, bed: HEARD[section.title] ?? "chapinero" });
    let tabled = false;
    const whole: Piece[] = [], homes: Piece[] = [], buses: THREE.Object3D[] = [];
    const tower = new Map<string, THREE.Object3D>();
    for (const entry of section.models) {
      const gltf = loaded.get(entry);
      if (!gltf) continue;
      const model = gltf.scene;
      shadows(model);
      if (entry.far) {
        model.traverse((node) => {
          if (!(node instanceof THREE.Mesh)) return;
          node.castShadow = node.receiveShadow = false;
          const material = node.material as THREE.MeshStandardMaterial;
          material.fog = false;
          if (!hill.some((known) => known.material === material)) hill.push({ material, color: material.color.clone() });
        });
        model.position.set(60, 0, z - 1050);
        scene.add(model);
      } else if (entry.tower) tower.set(entry.file.split(".")[0]!, model);
      else if (entry.home) homes.push({ object: model, label: entry.rooms ? entry.label : `${entry.label} · interior en camino` });
      else if (entry.split) {
        const root = model.children.length === 1 ? model.children[0]! : model;
        const pieces = [...root.children].map((object) => {
          scene.attach(object);
          return { object, label: nice(object.name) };
        });
        if (entry.floor) whole.push(...pieces);
        else for (tabled = true; pieces.length; pieces.splice(0, 9)) z = table(pieces.slice(0, 9), z, 0.28);
      } else if (entry.wear) {
        const clothes = model.children.filter((child) => !child.name.endsWith("_rig"));
        tabled = true;
        z = table(clothes.map((object) => ({ object, label: nice(object.name) })), z, 0.35) - 0.6;
        const father = file("padre");
        if (!father) continue;
        const wearer = await loader.loadAsync(base + father[0].file);
        shadows(wearer.scene);
        model.add(wearer.scene);
        perform(wearer.scene, father[1].animations, 0, true);
        perform(model.children.find((child) => child.name.endsWith("_rig")) ?? model, father[1].animations, 0, true);
        whole.push({ object: model, label: entry.label });
      } else {
        perform(model, entry.clips ? (moves.get(entry.clips) ?? []) : gltf.animations, VOICES[entry.file.split(".")[0]!], entry.file.startsWith("padre."));
        if (/^moto[._]/.test(entry.file)) model.rotation.z = -0.166; // it rests on its stand
        whole.push({ object: model, label: entry.label });
        const name = entry.file.split(".")[0]!.replace(/_centro$/, "");
        if (name in ENGINES) model.userData.engine = name;
        else if (/^bicicleta/.test(name)) model.userData.engine = null;
        if (/^bus/.test(entry.file)) buses.push(model);
      }
    }
    if (whole.length) {
      z = rows(whole, z, section.title === "Gente" ? 0.7 : 1.1);
      // People are walked through: some of them move.
      if (section.title !== "Gente") for (const { object } of whole) settle(object);
    }
    decks.push(...buses.map(bounds));
    if (homes.length) {
      z = street(homes, z - 3);
      for (const { object } of homes) {
        settle(object);
        const upstairs = new THREE.Box3().setFromObject(object);
        upstairs.min.y += 1.5;
        boards.push(upstairs);
      }
    }
    if (tower.size) {
      z -= 7;
      button(section.title, () => visit(-3, 0, z + 8));
      raise(tower, -3, z);
    } else button(section.title, () => visit(0, 0, start + (tabled ? 1.5 : 3.6)));
    z -= 3.5;
  }
  help.textContent = "Clic para mirar con el ratón · W A S D caminar · Mayús correr · Espacio saltar · C agacharse · E abrir y oír armas · R oír motores · T sol o nublado · M sonido · Esc soltar el ratón";
  setTimeout(() => help.classList.add("small"), 15000);
  if (failed.length) help.textContent += ` · No cargó: ${failed.join(", ")}`;
  if (import.meta.env.DEV) Object.assign(window, { __test: { ready: true, body, sound, scene, renderer, visit, vehicles, turn: (y: number, p = 0) => ((yaw = y), (pitch = p)) } });
}

/** Opens or shuts both leaves, with one sound for the two. */
function use(door: Door): void {
  const before = door.open;
  for (const leaf of leaves(door)) body.use(leaf);
  if (door.open !== before) sound.door(door.node.name, door.open, door.middle);
}

/** What one hears here: the city while it lives, and the wind afterwards. */
let shelter = 0;
function surround(): void {
  const { x, y, z } = body.position;
  shelter = body.shelter();
  const here = zones.filter(({ from }) => z < from).at(-1) ?? zones[0];
  if (here) sound.surround(sunny ? here.bed : "viento", shelter);
  floor = decks.some((deck) => x > deck.min.x && x < deck.max.x && z > deck.min.z && z < deck.max.z && y > 0.2) ? "metal" : shelter <= 0.5 ? "street" : boards.some((box) => box.containsPoint(body.position)) ? "wood" : "inside";
  caption.textContent = sound.caption;
}
let floor: Floor = "street";

const keys = new Set<string>();
let aimed: Door | null = null;
addEventListener("keydown", (event) => {
  if (event.code === "Space") event.preventDefault();
  void sound.start();
  if (!event.repeat) {
    if (event.code === "KeyT") {
      sunny = !sunny;
      weather();
    } else if (event.code === "KeyM") sound.mute();
    else if (event.code === "Space") {
      if (body.jump()) sound.play("salta", 0.5);
    }
    else if (event.code === "KeyC") body.wantsCrouch = !body.wantsCrouch;
    else if (event.code === "KeyR" && parked) setOff(parked);
    else if (event.code === "KeyE" && aimed) use(aimed);
    else if (event.code === "KeyE" && heard) for (const [clash, wait] of heard.noises) setTimeout(() => sound.clash(clash), wait * 1000);
  }
  keys.add(event.code);
});
addEventListener("keyup", (event) => keys.delete(event.code));
addEventListener("blur", () => keys.clear());
addEventListener("pointerdown", () => void sound.start());
canvas.addEventListener("click", () => {
  // Where the browser refuses, one still looks around with the button held.
  if (document.pointerLockElement !== canvas) Promise.resolve(canvas.requestPointerLock()).catch(() => {});
});
canvas.addEventListener("pointermove", (event) => {
  if (document.pointerLockElement !== canvas && !(event.buttons & 1)) return;
  yaw -= event.movementX * LOOK;
  pitch = THREE.MathUtils.clamp(pitch - event.movementY * LOOK, -1.45, 1.45);
});

function resize(): void {
  renderer.setSize(innerWidth, innerHeight, false);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
addEventListener("resize", resize);
resize();

/** The door one looks at from close by. */
function aim(): Door | null {
  const ahead = camera.getWorldDirection(new THREE.Vector3());
  let best: Door | null = null, score = 0.55;
  for (const door of body.doors) {
    const way = door.middle.clone().sub(camera.position);
    const far = Math.hypot(way.x, way.z);
    if (far > 2.3 || Math.abs(way.y) > 1.7) continue;
    way.y = 0;
    const facing = far < 0.5 ? 0.6 : way.normalize().dot(ahead);
    if (facing > score) [best, score] = [door, facing];
  }
  return best;
}

const timer = new THREE.Timer();
const wish = new THREE.Vector3();
const up = new THREE.Vector3(0, 1, 0);
let blink = 0;
const mouth = new THREE.Vector3();
visit(0, 0, 1.5);
renderer.setAnimationLoop((now) => {
  timer.update(now);
  const dt = Math.min(timer.getDelta(), 0.1);
  const held = (...codes: string[]) => (codes.some((code) => keys.has(code)) ? 1 : 0);
  wish.set(held("KeyD", "ArrowRight") - held("KeyA", "ArrowLeft"), 0, held("KeyS", "ArrowDown") - held("KeyW", "ArrowUp"));
  wish.normalize().applyAxisAngle(up, yaw);
  const run = held("ShiftLeft", "ShiftRight") === 1;
  const before = { x: body.position.x, z: body.position.z };
  body.update(dt, wish, run);
  if (body.landed > 1.5) sound.play("cae", Math.min(0.8, body.landed * 0.14));
  body.landed = 0;
  if (body.grounded) sound.walk(Math.hypot(body.position.x - before.x, body.position.z - before.z), floor, body.crouched ? "crouch" : run ? "run" : "walk");
  body.look(camera.position);
  camera.rotation.set(pitch, yaw, 0);
  if ((blink = (blink + 1) % 6) === 0) {
    camera.updateMatrixWorld();
    aimed = aim();
    heard = aimed ? null : listen();
    parked = heard ? null : beside();
    prompt.hidden = !aimed && !heard && !parked;
    if (aimed) prompt.textContent = aimed.open ? "E · Cerrar" : "E · Abrir";
    else if (heard) prompt.textContent = "E · Oír";
    if (parked) prompt.textContent = `${aimed ? `${prompt.textContent}   ` : ""}R · ${parked.engine ? "Oír el motor" : "Oír los pedales"}: ${parked.name}`;
    lightUp(camera.position);
    surround();
    sound.listen(camera);
  }
  drive(dt);
  sound.wander(dt, body.position, !sunny);
  sun.target.position.copy(body.position);
  sun.position.copy(body.position).add(SUN);
  if (activeDance) danceTime = (danceTime + dt * (DANCE_BPM[activeDance] / 60) * Math.PI * 2) % (Math.PI * 8);
  for (const player of players) {
    if (activeDance && player.danceBones) {
      if (player.danceRest) for (const [bone, q] of player.danceRest) bone.quaternion.copy(q);
      player.mixer.update(dt);
      player.root.updateMatrixWorld(true);
      applyDance(player.danceBones, activeDance, danceTime, 1);
      continue;
    }
    player.left -= dt;
    if (player.left <= 0) {
      player.now = (player.now + 1) % player.clips.length;
      player.mixer.stopAllAction();
      const clip = player.clips[player.now]!, action = player.mixer.clipAction(clip);
      if (clip.userData.loop === false) action.setLoop(THREE.LoopOnce, 1).clampWhenFinished = true;
      action.play();
      // The infected neither move nor cry all at once.
      player.left = player.pitch ? 3.6 + Math.random() * 1.6 : 4;
      if (player.pitch && CALLS[clip.name]) player.cry = { ...CALLS[clip.name]! };
    }
    if (player.cry && (player.cry.wait -= dt) <= 0) {
      player.root.getWorldPosition(mouth).y += 1.5;
      if (mouth.distanceTo(camera.position) < 14) sound.cry(player.cry.name, mouth, player.pitch);
      player.cry = null;
    }
    player.mixer.update(dt);
  }
  renderer.render(scene, camera);
});

void build();
