import * as THREE from "three";
import type { Views } from "./cameras";
import type { Controls } from "./controls";
import type { Horde } from "./horde";
import type { Player } from "./player";
import type { Stage } from "./stage";

/** A camera that flies, for whoever tests the maps (`?dev`): the world waits, nobody
 *  attacks, and roofs can be cut off to look into the houses. */

/** Metres per second, the share that a turn of the wheel adds, and with Shift. */
const SPEED = 14, WHEEL = 1.18, FAST = 4;
/** Radians per pixel of the mouse, and as far up or down as it looks. */
const TURN = 0.0022, STEEP = Math.PI / 2 - 0.0001;
/** How high it starts, and how much of the map is seen from a corner. */
const START = 26, FROM_CORNER = 0.8;
/** Metres that a key cuts off per second, and what the game itself uses. */
const CUT = 14, USUAL = { near: 0.06, fov: 68 } as const;
/** Metres over the floor, beside him. */
const EYES = 1.65;
const HELP = [
  ["WASD", "moverte"], ["Espacio / C", "subir y bajar"], ["Mayús", "más rápido"], ["Rueda", "velocidad"],
  ["1", "desde arriba"], ["2", "desde una esquina"], ["3", "a la altura del papá"],
  ["Q / E", "quitar o poner techos"], ["K", "más luz"], ["B", "sin bruma"], ["G", "volver al papá"], ["Esc", "elegir otro mapa"],
] as const;

interface Parts {
  camera: THREE.PerspectiveCamera;
  controls: Controls;
  views: Views;
  player: Player;
  stage: Stage;
  horde: Horde;
}

export class FreeCamera {
  on = false;
  private readonly at = new THREE.Vector3();
  private yaw = 0;
  private pitch = 0;
  private speed = SPEED;
  private cut = USUAL.near as number;
  private corner = 0;
  private bright = false;
  private clear = false;
  private roam: Horde["update"] | null = null;
  private readonly held = new Set<string>();
  private readonly legend = document.createElement("p");
  private readonly where = document.createElement("b");

  constructor(private readonly parts: Parts) {
    const { legend, where, parts: { controls, stage } } = this;
    legend.id = "freecam";
    legend.hidden = true;
    legend.append(where, ...HELP.flatMap(([key, does]) => {
      const pair = document.createElement("span"), cap = document.createElement("kbd");
      cap.textContent = key;
      pair.append(cap, ` ${does}`);
      return pair;
    }));
    document.body.append(legend);
    addEventListener("keyup", ({ code }) => this.held.delete(code));
    addEventListener("blur", () => this.held.clear());
    addEventListener("pointermove", ({ movementX, movementY, buttons, target }) => {
      if (!this.on || !controls.playing || !(controls.locked || (buttons & 1 && target instanceof HTMLCanvasElement))) return;
      this.yaw -= movementX * TURN;
      this.pitch = THREE.MathUtils.clamp(this.pitch - movementY * TURN, -STEEP, STEEP);
    });
    addEventListener("wheel", ({ deltaY }) => this.on && (this.speed = THREE.MathUtils.clamp(this.speed * (deltaY < 0 ? WHEEL : 1 / WHEEL), 1, 400)), { passive: true });
    // The weather writes the haze in every frame; here it can be taken away.
    const { fog } = stage.sky.weather;
    let kept = fog.density;
    Object.defineProperty(fog, "density", { get: () => (this.on && this.clear ? 0 : kept), set: (value: number) => (kept = value) });
  }

  toggle(): void {
    if (this.on) this.leave();
    else this.enter();
  }

  /** Over the map where he is now. */
  enter(): void {
    const { views, controls, player, horde } = this.parts;
    if (!this.on) {
      this.on = true;
      this.roam = horde.update.bind(horde);
      horde.update = () => {};
      views.film = (camera, dt) => this.fly(camera, dt);
      controls.suspend(this.key, false);
      document.body.classList.add("flies");
      this.legend.hidden = false;
    }
    player.held = true;
    this.at.copy(player.position).y += START;
    this.yaw = player.yaw;
    this.pitch = -0.7;
    this.cut = USUAL.near;
  }

  leave(): void {
    if (!this.on) return;
    const { views, controls, player, camera, horde } = this.parts;
    this.on = player.held = false;
    horde.update = this.roam!;
    views.film = null;
    controls.resume();
    this.held.clear();
    document.body.classList.remove("flies", "bright");
    this.bright = false;
    this.legend.hidden = true;
    Object.assign(camera, USUAL);
    camera.updateProjectionMatrix();
  }

  private readonly key = (event: KeyboardEvent): void => {
    const { code } = event;
    if (code === "Escape") return this.parts.controls.pause();
    if (!event.metaKey && !event.ctrlKey) event.preventDefault();
    this.held.add(code);
    if (event.repeat) return;
    if (code === "KeyG") this.leave();
    if (code === "Digit1") this.above();
    if (code === "Digit2") this.aside();
    if (code === "Digit3") this.beside();
    if (code === "KeyB") this.clear = !this.clear;
    if (code === "KeyK") document.body.classList.toggle("bright", (this.bright = !this.bright));
  };

  /** The middle of the map, and half of what it measures. */
  private get ground(): { x: number; z: number; half: number } {
    const [x0, z0, x1, z1] = this.parts.stage.level.grids[0]!.info.own;
    return { x: (x0 + x1) / 2, z: (z0 + z1) / 2, half: Math.max(x1 - x0, z1 - z0) / 2 };
  }

  /** The whole map, straight down. */
  private above(): void {
    const { x, z, half } = this.ground;
    this.at.set(x, this.parts.player.position.y + (half * 1.1) / Math.tan(THREE.MathUtils.degToRad(USUAL.fov / 2)), z);
    this.yaw = 0;
    this.pitch = -STEEP;
    this.cut = USUAL.near;
  }

  /** The whole map from one of its corners; again, from the next one. */
  private aside(): void {
    const { x, z, half } = this.ground, turn = Math.PI / 4 + (this.corner++ * Math.PI) / 2, away = half * 2 * FROM_CORNER;
    this.at.set(x + Math.sin(turn) * away, this.parts.player.position.y + away * 0.75, z + Math.cos(turn) * away);
    this.yaw = turn;
    this.pitch = -Math.atan2(0.75, 1);
    this.cut = USUAL.near;
  }

  private beside(): void {
    const { position, yaw } = this.parts.player;
    this.at.set(position.x + Math.sin(yaw) * 3, position.y + EYES, position.z + Math.cos(yaw) * 3);
    this.yaw = yaw;
    this.pitch = 0;
    this.cut = USUAL.near;
  }

  private fly(camera: THREE.PerspectiveCamera, dt: number): void {
    const { held, at, parts: { player, stage, controls } } = this, key = (...codes: string[]) => (codes.some((code) => held.has(code)) ? 1 : 0);
    player.held = true;
    if (controls.playing) {
      const pace = this.speed * dt * (key("ShiftLeft", "ShiftRight") ? FAST : 1);
      const ahead = key("KeyW", "ArrowUp") - key("KeyS", "ArrowDown"), right = key("KeyD", "ArrowRight") - key("KeyA", "ArrowLeft");
      const sin = Math.sin(this.yaw), cos = Math.cos(this.yaw);
      // Straight down, ahead is up on the screen; otherwise it is where one looks.
      const level = this.pitch < -1.4 ? 1 : Math.cos(this.pitch), rise = this.pitch < -1.4 ? 0 : Math.sin(this.pitch);
      at.x += (-sin * ahead * level + cos * right) * pace;
      at.z += (-cos * ahead * level - sin * right) * pace;
      at.y += (ahead * rise + key("Space") - key("KeyC")) * pace;
      this.cut = Math.max(USUAL.near, this.cut + (key("KeyQ") - key("KeyE")) * CUT * dt * (key("ShiftLeft", "ShiftRight") ? FAST : 1));
    }
    camera.position.copy(at);
    camera.rotation.set(this.pitch, this.yaw, 0, "YXZ");
    if (camera.near !== this.cut || camera.fov !== USUAL.fov) {
      camera.near = this.cut;
      camera.fov = USUAL.fov;
      camera.updateProjectionMatrix();
    }
    this.where.textContent = `${stage.level.name} · ${at.x.toFixed(0)}, ${at.y.toFixed(0)}, ${at.z.toFixed(0)}`;
  }
}
