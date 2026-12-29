import { Box3, type PerspectiveCamera, Vector3 } from "three";
import type { Views } from "../cameras";
import type { Controls } from "../controls";
import type { Game } from "../game";
import type { Part } from "../hinge";
import type { Horde } from "../horde";
import type { Hud } from "../hud";
import type { Level } from "../level";
import type { Player } from "../player";
import type { Riddles } from "../riddles/riddles";
import type { Held, Sound } from "../sound";
import type { Stage } from "../stage";
import type { Story } from "../story/story";

export interface Parts {
  game: Game;
  player: Player;
  stage: Stage;
  hud: Hud;
  horde: Horde;
  sound: Sound;
  views: Views;
  controls: Controls;
  story: Story;
  riddles: Riddles;
}

/** Seconds of the ride, from how far on it goes slower, and how long the leaves wait. */
const RIDE = 9, SLOWS = 0.62, WAIT = 0.6;
/** Behind him in the cabin: how far, how far to his right, and how near the walls. */
const BACK = 1.7, ASIDE = 0.34, WALL = 0.24;
/** Metres over the floor between which the camera stays. */
const LOW = 0.5, HIGH = 2.05;

/** He comes up in the cabin: it carries him, and he only looks around. */
export class Cable {
  private readonly cabin: Part | undefined;
  private readonly leaves: Part[];
  /** From the platform to where the cabin comes into sight, and where he stands in it. */
  private readonly way: Vector3 | null;
  private readonly stand: Vector3 | null;
  private readonly yaw: number = 0;
  /** What it leaves free inside, from its floor. */
  private readonly room = new Box3();
  private time = 0;
  /** The cover of the trip is still there. */
  private covered = true;
  private was: Views["name"] = "third";
  private hum: Held | null = null;

  constructor(private readonly parts: Parts, private readonly level: Level) {
    const { marks, parts: pieces } = level, far = marks.cabina_lejos, inside = marks.cabina_dentro;
    this.cabin = pieces.get("prop_cabina");
    this.leaves = ["door_cabina_l", "door_cabina_r"].flatMap((name) => pieces.get(name) ?? []);
    const { cabin } = this;
    this.way = cabin && far ? new Vector3(...(far.slice(0, 3) as [number, number, number])).sub(cabin.pin) : null;
    this.stand = cabin && inside ? new Vector3(...(inside.slice(0, 3) as [number, number, number])).sub(cabin.pin) : null;
    if (inside) this.yaw = inside[3];
    if (cabin) {
      cabin.group.updateMatrixWorld(true);
      this.room.setFromObject(cabin.group).translate(cabin.pin.clone().negate()).expandByVector(new Vector3(-WALL, 0, -WALL));
    }
    for (const leaf of this.leaves) leaf.jump(true);
    level.settle();
  }

  /** Whether everything for a ride is there. */
  get works(): boolean {
    return this.way !== null && this.stand !== null;
  }

  private get riding(): boolean {
    return this.parts.game.mount === this.mount;
  }

  private readonly mount = { move: (dt: number) => this.move(dt), words: null };

  /** While the cover hides it, he and the cabin go back down the cable. */
  begin(): void {
    const { game, player, views } = this.parts;
    this.time = 0;
    this.covered = true;
    this.was = views.name;
    player.velocity.set(0, 0, 0);
    player.yaw = this.yaw;
    player.pitch = 0;
    game.mount = this.mount;
    // Whoever comes back to a game that was left here is at the platform.
    game.still = true;
    for (const leaf of this.leaves) leaf.jump(false);
    this.put(1);
    this.level.settle(); // nothing stands at the platform for the camera
    game.father?.face(player);
  }

  /** Whether a key was for this: in the cabin he only looks. */
  press(code: string): boolean {
    return this.riding && ["KeyE", "KeyC", "KeyM", "Space", "Tab", "KeyJ"].includes(code);
  }

  private move(dt: number): void {
    const { player, views, sound } = this.parts;
    if (this.covered) {
      if (player.held) return this.look();
      this.covered = false;
    }
    this.hum ??= sound.hold("ascensor");
    this.hum?.level(0.6, 1.2);
    player.held = true;
    this.time += dt;
    const t = Math.min(1, this.time / RIDE), rest = 1 - SLOWS;
    // At the same pace until the station is near, and then to a stop.
    const pace = 1 / (SLOWS + rest / 2), left = (1 - t) / rest;
    this.put(t < SLOWS ? 1 - t * pace : (pace * rest * left * left) / 2);
    this.look();
    if (views.name !== this.was) views.cut((this.was = views.name));
    if (t === 1) this.arrive();
  }

  /** @param share of the way that is left */
  private put(share: number): void {
    const { parts: { player }, way, stand, cabin, leaves } = this;
    for (const part of [cabin!, ...leaves]) {
      for (const piece of [part.group, part.pane]) {
        piece.position.copy(part.pin).addScaledVector(way!, share);
        piece.updateMatrixWorld(true);
      }
    }
    player.position.copy(cabin!.pin).addScaledVector(way!, share).add(stand!);
  }

  /** Behind him, but never out of the cabin. In first person there is nothing to do. */
  private look(): void {
    const { views } = this.parts;
    views.film = views.name === "third" ? this.watch : null;
  }

  private readonly watch = (camera: PerspectiveCamera): void => {
    const { parts: { player: { yaw, pitch, position, eye } }, room, stand } = this;
    const flat = Math.cos(pitch);
    AT.set(Math.sin(yaw) * flat * BACK + Math.cos(yaw) * ASIDE, eye - Math.sin(pitch) * BACK + 0.08, Math.cos(yaw) * flat * BACK - Math.sin(yaw) * ASIDE);
    AT.x = Math.min(room.max.x - stand!.x, Math.max(room.min.x - stand!.x, AT.x));
    AT.z = Math.min(room.max.z - stand!.z, Math.max(room.min.z - stand!.z, AT.z));
    // Without room behind him it looks over his head.
    AT.y = Math.min(HIGH, Math.max(LOW, AT.y + Math.max(0, 0.9 - Math.hypot(AT.x, AT.z)) * 0.6));
    camera.position.copy(position).add(AT);
    camera.up.set(0, 1, 0);
    camera.rotation.set(pitch, yaw, 0, "YXZ");
  };

  private arrive(): void {
    const { game, player, stage, sound, views } = this.parts, { x, y, z } = player.position, { yaw, pitch } = player;
    game.mount = null;
    game.still = player.held = false;
    views.film = null;
    player.walk = stage.ground(x, y, z);
    player.teleport(x, z, yaw);
    player.pitch = pitch;
    this.level.settle();
    stage.redraw(this.level.name);
    this.hum?.end();
    this.hum = null;
    sound.play("arma_golpe_1", 0.35, this.cabin!.center, { pitch: 0.6, bright: 1200 });
    sound.play("timbre", 0.4, this.cabin!.center, { reference: 3 });
    setTimeout(() => {
      for (const leaf of this.leaves) leaf.open = true;
      sound.play("bus_abre", 0.4, this.cabin!.center, { reference: 2, pitch: 0.8 });
    }, WAIT * 1000);
    game.save();
  }
}

const AT = new Vector3();
