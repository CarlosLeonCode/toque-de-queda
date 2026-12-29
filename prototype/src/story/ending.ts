import * as THREE from "three";
import type { Views } from "../cameras";
import type { Game } from "../game";
import type { Horde } from "../horde";
import type { Player } from "../player";
import type { Stage } from "../stage";
import type { Family } from "./family";
import { Film, type Shot } from "./film";
import { DOCTOR } from "./flight";
import { coloured, type Pieces } from "./pieces";
import { TEXT } from "./script";
import type { StoryState } from "./state";

/** Who gets the dose. */
export type Heir = "lucia" | "rincon";

const APRON = -4.8, PLACE = "aeropuerto";
const SHOTS = {
  kneels: { from: [-1009.5, -3.7, 866.7], to: [-1009.9, -3.75, 866.3], look: [-1011.4, -4.05, 864.75], fov: 38, seconds: 9 },
  doctor: { from: [-1004.3, -3.3, 865.9], to: [-1004.6, -3.3, 865.6], look: [-1006.9, -3.65, 863.1], fov: 40, seconds: 9 },
  sky: { from: [-1008, -3.9, 877.6], to: [-1008, -3.7, 877.6], look: [-1040, 3, 875.5], after: [-1040, 9, 875.5], fov: 52, seconds: 9 },
  sits: { from: [-1008.3, -3.6, 877.2], to: [-1009.1, -3.6, 876.8], look: [-1030, -0.9, 875.9], after: [-1030, 0.3, 875.9], fov: 46, seconds: 13 },
  road: { from: [-932.6, 0.75, 1000.4], to: [-930.6, 0.75, 1000.1], look: [-900, 1.7, 999.2], fov: 40, seconds: 16 },
} satisfies Record<string, Shot>;
/** Where the plane is seen in the sky, from and to, and seconds of that. */
const AWAY = { from: [-1052, 7, 866], to: [-1330, 96, 905], seconds: 12 } as const;
/** How long a line is there for itself in the dark. */
const READ = 3.6;
/** How many got on the plane, by how many of them he has helped; "43" is everybody. */
const ABOARD = ["siete", "quince", "veintidós", "veintinueve", "treinta y seis"];
const HELPED = ["leche_bebe", "aporte_ayuelos", "cinta_costurera", "razon_iglesia", "paso_cerrado"];

interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  horde: Horde;
  pieces: Pieces;
  family: Family;
}

interface Hooks {
  has(flag: string): boolean;
  say(words: string, ms?: number): void;
  dark(words: string | null): void;
}

/** The two ends, told with a camera that stands still, and what they remember.
 *  Nothing of it is kept: the game goes on before the plane. */
export class Ending {
  told = false;
  private steps: (readonly [at: number, act: () => void])[] = [];
  private time = 0;
  private readonly film = new Film();
  private plane: { group: THREE.Group; time: number } | null = null;
  /** He still has the dose in his hand. */
  holds = true;

  constructor(private readonly parts: Parts, private readonly state: StoryState, private readonly hooks: Hooks) {}

  begin(heir: Heir, views: Views): void {
    const { parts: { game, player, horde }, hooks: { dark } } = this;
    this.told = game.still = player.held = true;
    horde.shy = true;
    dark("");
    views.film = this.film.look;
    this.show("kneels");
    this.steps = [...(heir === "lucia" ? this.hers() : this.theirs())];
  }

  private show(name: keyof typeof SHOTS): void {
    this.film.show(SHOTS[name]);
  }

  private stand(x: number, z: number, y: number, towards: readonly [x: number, z: number], kneels: boolean): void {
    const { player, game } = this.parts;
    player.teleport(x, z, Math.atan2(-(towards[0] - x), -(towards[1] - z)), y);
    player.kneels = kneels;
    game.father?.face(player);
  }

  update(dt: number): void {
    const { steps, plane, parts: { family, player } } = this;
    this.time += dt;
    player.held = true;
    while (steps.length && steps[0]![0] <= this.time) steps.shift()![1]();
    family.update(dt, PLACE);
    if (!plane) return;
    plane.time += dt;
    const share = Math.min(1, plane.time / AWAY.seconds);
    plane.group.position.set(...AWAY.from).lerp(A.set(...AWAY.to), share ** 1.25);
    plane.group.scale.setScalar(1 - 0.35 * share);
  }

  private flies(): void {
    const { parts: { pieces } } = this, group = pieces.add(aircraft());
    pieces.put(group, PLACE, ...AWAY.from, Math.atan2(-(AWAY.to[0] - AWAY.from[0]), -(AWAY.to[2] - AWAY.from[2])));
    group.rotation.order = "YXZ";
    group.rotation.x = 0.3;
    this.plane = { group, time: 0 };
  }

  /** For Lucía: it works slowly, and the plane leaves without them. */
  private hers(): (readonly [number, () => void])[] {
    const { parts: { family, stage, game }, hooks: { say, dark } } = this, t = TEXT.ends.lucia;
    const reach = () => game.taker?.reach(A.set(-1011.55, APRON + 0.95, 864.75), false);
    return [
      [0.9, () => {
        this.stand(-1010.75, 865.0, APRON, [-1011.7, 864.7], true);
        family.gather(PLACE, { lucia: [-1011.7, 864.7, -1.85], madre: [-1012.6, 865.5, -1.9] });
      }],
      [1.5, () => dark(null)],
      [2.6, () => (reach(), say(t.gives, 4000))],
      [3.6, () => void (this.holds = false)],
      [7.2, () => (this.show("doctor"), this.stand(-1007.35, 863.7, APRON, [DOCTOR.x, DOCTOR.z], false), say(t.doctor, 3600))],
      [11.2, () => say(t.name, 4000)],
      [15.4, () => dark("")],
      [16.4, () => {
        this.stand(-1013.2, 875.9, APRON, [-1040, 875.5], false);
        family.gather(PLACE, { lucia: [-1013.2, 876.6, Math.PI / 2], madre: [-1013.1, 877.4, Math.PI / 2] });
        this.show("sky");
        this.flies();
      }],
      [17, () => (dark(null), say(t.leaves, 4200))],
      [23.6, () => dark("")],
      [24.6, () => {
        stage.sky.weather.dawn();
        this.stand(-926.6, 999.1, 0, [-900, 999.1], false);
        family.gather(PLACE, { lucia: [-926.6, 999.75, -Math.PI / 2], madre: [-926.5, 1000.45, -Math.PI / 2] });
        this.show("road");
      }],
      [25.6, () => dark(null)],
      [27.4, () => say(t.dawn, 4200)],
      [33.4, () => say(t.first, 5000)],
      [39.6, () => dark("")],
      ...this.remembers(41),
    ];
  }

  /** For everybody: he stays with her, and this time there is no door. */
  private theirs(): (readonly [number, () => void])[] {
    const { parts: { family, game }, hooks: { say, dark } } = this, t = TEXT.ends.rincon;
    return [
      [0.9, () => {
        this.stand(-1007.2, 863.55, APRON, [DOCTOR.x, DOCTOR.z], false);
        this.show("doctor");
      }],
      [1.5, () => dark(null)],
      [2.6, () => (game.taker?.reach(A.set(DOCTOR.x, APRON + 1.1, DOCTOR.z), false), say(t.gives, 4000))],
      [3.6, () => void (this.holds = false)],
      [7.4, () => say(t.seat, 3600)],
      [11.4, () => say(t.mother, 4000)],
      [15.6, () => dark("")],
      [16.6, () => {
        this.state.flags.push("subieron");
        this.stand(-1013.4, 876.5, APRON, [-1040, 876], true);
        family.gather(PLACE, { lucia: [-1013.4, 875.75, Math.PI / 2], madre: [-1012.6, 874.4, Math.PI / 2 - 0.2] });
        family.lucia!.rests = "crouch_idle";
        this.show("sits");
        this.flies();
      }],
      [17.4, () => dark(null)],
      [19, () => say(t.beside, 4600)],
      [25, () => say(t.quiet, 4200)],
      [30.6, () => dark("")],
      [31.8, () => dark(t.radio[0])],
      [31.8 + READ, () => dark(t.radio[1])],
      ...this.remembers(31.8 + READ * 2),
    ];
  }

  /** What he has done on the way, each in one line, and only if it happened. */
  private remembers(from: number): (readonly [number, () => void])[] {
    const { hooks: { has, dark } } = this, t = TEXT.ends.remembers, helped = HELPED.filter(has).length;
    const lines = [
      helped === HELPED.length ? t.all : t.aboard(ABOARD[helped]!),
      ...(has("razon_iglesia") ? [t.church] : []), ...(has("cementerio_vela") ? [t.candle] : []), ...(has("perro_enterrado") ? [t.dog] : []), ...(has("campana_cerro") ? [t.bell] : []), ...(has("foto_lucia") ? [t.photo] : []),
      TEXT.ends.goesOn, TEXT.ends.where,
    ];
    return [...lines.map((words, i) => [from + i * READ, () => dark(words)] as const), [from + lines.length * READ + 0.6, () => location.reload()] as const];
  }
}

const A = new THREE.Vector3();

/** The plane as it is seen from far away: its nose towards -Z, 38 metres long. */
function aircraft(): THREE.BufferGeometry {
  const parts: [THREE.BufferGeometry, string][] = [], add = (shape: THREE.BufferGeometry, hue: string) => parts.push([shape, hue]);
  add(new THREE.CylinderGeometry(1.9, 1.9, 28, 10).rotateX(Math.PI / 2), "#e9e6dc");
  add(new THREE.ConeGeometry(1.9, 4, 10).rotateX(-Math.PI / 2).translate(0, 0, -16), "#e9e6dc");
  add(new THREE.ConeGeometry(1.9, 7, 10).rotateX(Math.PI / 2).translate(0, 0, 17.5), "#2f6f9f");
  for (const side of [-1, 1]) {
    add(new THREE.BoxGeometry(16, 0.35, 4).rotateY(side * -0.42).translate(side * 8.6, -0.6, 2.6), "#cfd3d4");
    add(new THREE.BoxGeometry(6, 0.25, 2.2).rotateY(side * -0.42).translate(side * 3.4, 0.8, 17.4), "#cfd3d4");
    add(new THREE.CylinderGeometry(0.95, 0.95, 3.4, 8).rotateX(Math.PI / 2).translate(side * 6, -1.7, 0.4), "#2f6f9f");
    // The lights at the ends of the wings.
    add(new THREE.BoxGeometry(0.7, 0.7, 0.7).translate(side * 16, -0.5, 6), side < 0 ? "#ff5a4a" : "#57e08a");
  }
  add(new THREE.BoxGeometry(0.35, 6, 4).rotateX(-0.45).translate(0, 4, 17.6), "#f2c230");
  const flat = parts.map(([shape, hue]) => coloured(shape, hue)), all = new THREE.BufferGeometry();
  for (const name of ["position", "normal", "tint"] as const) {
    const size = name === "tint" ? 4 : 3, lists = flat.map((one) => one.getAttribute(name).array), Kind = name === "tint" ? Uint8Array : Float32Array;
    const out = new Kind(lists.reduce((sum, { length }) => sum + length, 0));
    let at = 0;
    for (const list of lists) out.set(list, at), (at += list.length);
    all.setAttribute(name, new THREE.BufferAttribute(out, size, name === "tint"));
  }
  return all;
}
