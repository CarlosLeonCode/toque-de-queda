import * as THREE from "three";
import { Air } from "./air";
import type { Level } from "./level";
import { LEVELS } from "./levels";
import { BULBS, type Materials, NIGHT, OUTDOORS, powerHouses, ROOM_LIGHTS, skyShare, type Zone, ZONES } from "./materials";
import { Weather } from "./mood";
import { faltering } from "./power";

/** The light and the air of one level. Every sun and lamp is in the scene from
 *  the start, because their number is part of every shader. */
export interface Climate {
  readonly lights: THREE.Object3D;
  /** What comes and goes with the level: its sky, what its wind moves. */
  readonly view: THREE.Object3D;
  readonly sun: THREE.DirectionalLight;
  /** Unit vector from the level to the sun, and the width of its shadows' edges. */
  readonly toSun: THREE.Vector3;
  readonly softness: number;
  /** 1 in a building and 0 under the sky. */
  readonly inside: 0 | 1;
  open(level: Level): void;
  update(dt: number, time: number, camera: THREE.PerspectiveCamera, pixels: number): void;
  /** The soft light that reaches whoever or whatever is at a spot. */
  at(x: number, y: number, z: number, out: THREE.Color): THREE.Color;
}

const WHITE = new THREE.Color(1, 1, 1), ROOM_SHARE = new THREE.Color();

/** Open sky: weather, smoke and loose papers. */
export class Sky implements Climate {
  readonly inside = 0;
  readonly view = new THREE.Object3D();
  readonly weather: Weather;
  private level: Level | null = null;
  private readonly airs = new Map<Level, Air>();

  /** @param onShadows when the sun has moved over a level */
  constructor(
    private readonly materials: Materials,
    onShadows: (level: string) => void,
  ) {
    this.weather = new Weather(materials, () => this.level && onShadows(this.level.name));
    this.view.add(this.weather.dome, this.weather.clouds.mesh);
  }

  get lights(): THREE.Object3D {
    return this.weather.group;
  }
  get sun(): THREE.DirectionalLight {
    return this.weather.sun;
  }
  get toSun(): THREE.Vector3 {
    return this.weather.toSun;
  }
  get softness(): number {
    return this.weather.softness;
  }

  open(level: Level): void {
    const [x, z] = LEVELS[level.name]!.sky!.centre;
    const air = new Air(level.grids[0]!, this.materials.air, this.weather.smokeHaze, new THREE.Vector3(x, 0, z));
    this.airs.set(level, air);
    air.group.visible = false;
    this.view.add(air.group);
    if (!this.level) this.enter(level);
  }

  /** From now on it is the sky over this one. */
  enter(level: Level): void {
    if (this.level === level) return;
    this.level = level;
    for (const [each, { group }] of this.airs) group.visible = each === level;
    this.weather.over(level.name, level.lamps);
  }

  update(dt: number, time: number, camera: THREE.PerspectiveCamera, pixels: number): void {
    this.weather.update(dt, time);
    powerHouses(1 - this.weather.gloom); // no mains reaches them on Day 23
    if (this.level) this.airs.get(this.level)!.update(dt, time, camera, pixels, this.weather.gloom);
  }

  at(x: number, y: number, z: number, out: THREE.Color): THREE.Color {
    const { level } = this;
    if (!level) return out.setScalar(1);
    const baked = level.light(x, y, z), lamps = level.bulbs(x, y, z) ** 2;
    out.setScalar(skyShare(baked));
    if (!lamps) return out;
    // Whatever stands there multiplies it by the light of the sky, not of the room.
    const { uSkyLight, uRoomSky } = this.materials.air, bulb = BULBS.value, { r, g, b } = uSkyLight.value;
    out.multiply(ROOM_SHARE.setRGB(uRoomSky.value.r / r, uRoomSky.value.g / g, uRoomSky.value.b / b).lerp(WHITE, THREE.MathUtils.smoothstep(baked, ...OUTDOORS)));
    out.r += (bulb.r * lamps) / r;
    out.g += (bulb.g * lamps) / g;
    out.b += (bulb.b * lamps) / b;
    return out;
  }
}

/** The end of the afternoon on Day 23, the only hour the building has for now. */
const ROOM = {
  sky: new THREE.Color("#46505c"),
  sun: new THREE.Color("#e8b887"),
  sunPower: 1.5,
  /** The way it comes into the flat in between the planks. */
  toSun: new THREE.Vector3(0.2, 0.62, -0.74).normalize(),
  softness: 0.03,
};

const FLAME = "#ff9e4a", SIGN = "#4fd08a", LIFT = "#fff0d0";
const TUBES = ["#c6d6e4", "#ffe9c4", FLAME, SIGN, LIFT];
/** Colour of every baked light, zone by zone, in the order of ROOM_LIGHTS. */
const COLORS: Record<Zone, THREE.Color[]> = (() => {
  const own: Partial<Record<Zone, string[]>> = {
    flat: ["#a9c4e0", "#ffc98a", FLAME, SIGN, LIFT],
    501: ["#a9c4e0", "#ffd09a", FLAME, SIGN, LIFT],
    503: ["#b9cbdc", "#ffc98a", FLAME, SIGN, LIFT],
    401: ["#c9cfc4", "#ffd09a", FLAME, SIGN, LIFT],
    stairs: ["#c6d6e4", "#ffe0a8", FLAME, SIGN, LIFT],
    // The lift carries its lamp along, and knows no other.
    cabin: ["#000000", "#000000", "#000000", "#000000", LIFT],
  };
  return Object.fromEntries(ZONES.map((zone) => [zone, (own[zone] ?? TUBES).map((hex) => new THREE.Color(hex))])) as Record<Zone, THREE.Color[]>;
})();
const DAY = 0, LAMPS = 1, FLAMES = 2, LIFT_LAMP = 4;
/** Share of baked daylight across overcast afternoon (0), dusk (0.5) and deep night (1). */
const DAY_LIGHT = [0.28, 0.12, 0.016] as const;
const SUN_LIGHT = [2.1, 1.0, 0.1] as const;
const SKY_AFTERNOON = new THREE.Color("#697b94"), SKY_DUSK = new THREE.Color("#46505c"), SKY_NIGHT = new THREE.Color("#0b111d");
const windowSky = new THREE.Color();
const dayShare = (night: number) =>
  night < 0.5
    ? THREE.MathUtils.lerp(DAY_LIGHT[0], DAY_LIGHT[1], THREE.MathUtils.smoothstep(night * 2, 0, 1))
    : THREE.MathUtils.lerp(DAY_LIGHT[1], DAY_LIGHT[2], THREE.MathUtils.smoothstep((night - 0.5) * 2, 0, 1));
const sunShare = (night: number) =>
  night < 0.5
    ? THREE.MathUtils.lerp(SUN_LIGHT[0], SUN_LIGHT[1], THREE.MathUtils.smoothstep(night * 2, 0, 1))
    : THREE.MathUtils.lerp(SUN_LIGHT[1], SUN_LIGHT[2], THREE.MathUtils.smoothstep((night - 0.5) * 2, 0, 1));
/** Where the mains still give something: how much, and how readily they fail.
 *  Everywhere else the lamps are dead. */
const MAINS: Partial<Record<Zone, [power: number, dead: number]>> = { flat: [0.42, 0.5], hall: [0.6, 0.42], between: [0.5, 0.45], stairs: [0.5, 0.45], lobby: [0.5, 0.42] };

const here = new THREE.Vector3();

/** A building: the lights baked into it, and one narrow sun that only finds its
 *  way through the window of the flat. */
export class Rooms implements Climate {
  readonly inside = 1;
  readonly lights = new THREE.Object3D();
  readonly view = new THREE.Object3D();
  readonly toSun = ROOM.toSun;
  readonly softness = ROOM.softness;
  readonly sun = new THREE.DirectionalLight(ROOM.sun, ROOM.sunPower);
  /** How much of the lift's light gets out, from 0 to 1. */
  lift = 0;
  /** Effective darkness synced from the sky (0 afternoon -> 1 deep night). */
  night = 0.18;
  private level: Level | null = null;
  /** What every zone gets from the mains right now. */
  private readonly mains = Object.fromEntries(ZONES.map((zone) => [zone, 0])) as Record<Zone, number>;
  private boxes: [Zone, THREE.Box3][] = [];
  private flame = 1;
  /** Skies behind the windows that look onto the street, until it is there. */
  private readonly front: THREE.Mesh[] = [];

  constructor(private readonly materials: Materials) {
    const { sun } = this;
    sun.castShadow = true;
    sun.shadow.mapSize.set(2048, 2048);
    this.lights.add(sun, sun.target);
  }

  open(level: Level): void {
    this.level = level;
    this.boxes = (["flat", "501", "503", "401", "lobby", "hall", "between", "stairs"] as const).map((zone) => [zone, level.bounds(zone)]);
    const { sun } = this;
    const reach = level.bounds("flat").getBoundingSphere(new THREE.Sphere());
    sun.target.position.copy(reach.center);
    sun.position.copy(reach.center).addScaledVector(this.toSun, reach.radius + 1);
    Object.assign(sun.shadow.camera, { left: -reach.radius, right: reach.radius, top: reach.radius, bottom: -reach.radius, near: 0.5, far: reach.radius * 2 + 2 });
    sun.shadow.camera.updateProjectionMatrix();
    sun.shadow.radius = (this.softness / (2 * reach.radius)) * sun.shadow.mapSize.x;
    sun.shadow.normalBias = 0.02;
    sun.shadow.bias = -0.0005;
    // A card with the sky behind every window. The street comes later.
    for (const [name, [x, y, z, yaw]] of Object.entries(level.marks)) {
      if (!/^light_(hall_\d_|501_)?window|^light_(living|bedroom_\d)_503$/.test(name)) continue;
      const card = new THREE.Mesh(new THREE.PlaneGeometry(name === "light_window" ? 7 : 5, 2.6), new THREE.MeshBasicMaterial({ color: ROOM.sky, side: THREE.DoubleSide, fog: false }));
      card.position.set(x + Math.sin(yaw) * 0.7, y, z + Math.cos(yaw) * 0.7);
      card.rotation.y = yaw;
      this.view.add(card);
      if (/^light_(501_)?window/.test(name)) this.front.push(card);
    }
  }

  /** There is a city behind the windows at the front. */
  unveil(): void {
    for (const card of this.front) card.visible = false;
  }

  update(_dt: number, time: number): void {
    // Small flames in still air.
    const flame = 0.93 + 0.05 * Math.sin(time * 7.3) * Math.sin(time * 2.9) + 0.03 * Math.sin(time * 19.1);
    const { level, materials } = this;
    if (!level) return;
    this.flame = flame;
    const dusk = dayShare(this.night);
    this.sun.intensity = sunShare(this.night);
    if (this.night < 0.5) windowSky.lerpColors(SKY_AFTERNOON, SKY_DUSK, THREE.MathUtils.smoothstep(this.night * 2, 0, 1));
    else windowSky.lerpColors(SKY_DUSK, SKY_NIGHT, THREE.MathUtils.smoothstep((this.night - 0.5) * 2, 0, 1));
    for (const card of this.front) (card.material as THREE.MeshBasicMaterial).color.copy(windowSky);
    ZONES.forEach((zone, i) => {
      const [power, dead] = MAINS[zone] ?? [0, 1];
      this.mains[zone] = power && power * faltering(time, 10 + i, dead);
      materials.zones[zone].glow.value = power && (this.mains[zone] / power) * 1.5;
    });
    for (const zone of ZONES) {
      const { value } = materials.zones[zone].lights;
      for (let i = 0; i < ROOM_LIGHTS; i++) {
        const power = i === DAY ? dusk : i === LAMPS ? this.mains[zone] : i === FLAMES ? flame : i === LIFT_LAMP && zone !== "cabin" && zone !== "leaf" ? this.lift : 1;
        value[i]!.copy(COLORS[zone][i]!).multiplyScalar(level.scales[i]! * power);
      }
    }
  }

  at(x: number, y: number, z: number, out: THREE.Color): THREE.Color {
    out.setRGB(...NIGHT);
    const { level } = this;
    if (!level) return out;
    here.set(x, y + 0.5, z);
    const zone = this.boxes.find(([, box]) => box.containsPoint(here))?.[0] ?? "hall";
    const power = [dayShare(this.night), this.mains[zone], this.flame, 1];
    for (let i = 0; i < LIFT_LAMP; i++) {
      const color = COLORS.hall[i]!, share = level.light(x, y, z, i) ** 2 * level.scales[i]! * power[i]!;
      out.r += color.r * share;
      out.g += color.g * share;
      out.b += color.b * share;
    }
    return out;
  }
}
