import * as THREE from "three";
import type { Obstacles } from "./obstacles";
import type { Player } from "./player";

/** Strength in candelas, reach in metres, half the angle of the cone and how
 *  much of it is soft edge. */
const BEAM = { power: 12, reach: 28, angle: 0.52, soft: 0.85, decay: 0.5 };
/** How much stronger it is under the sky, where the night is not as black. */
const OPEN = 2.3;
/** The lamp of a vehicle is stronger by so much, reaches so far and is wider. */
const LAMP = { power: 2.1, reach: 50, angle: 0.68 };
/** A candle: weaker, near, and nearly all around. */
const CANDLE = { power: 4.2, reach: 13, angle: 1.32, colour: new THREE.Color("#ffb871") }, WHITE = new THREE.Color(0xfff0d4);
/** What is nearer than `far` metres gets less light, down to `least` of it, or a
 *  white wall would be only glare: eyes get used to it, a screen does not. */
const GLARE = { far: 4, least: 0.3, every: 5 };
/** Metres before his eyes where the beam meets the middle of the picture. */
export const AIM = { first: 9, third: 12 };
/** Seconds of raising the hand with it and of putting it away. */
const HAND = { up: 0.34, down: 0.3 };

/** Where a flashlight is held: its lens and the way it points, in the world. */
export interface Lens {
  position: THREE.Vector3;
  way: THREE.Vector3;
}

/** The light of a flashlight. It is in the scene from the start, because the
 *  number of lights is part of every shader. */
export class Torch {
  readonly group = new THREE.Group();
  on = false;
  /** 0 in the bag and 1 held out before him. It shines only up there. */
  raised = 0;
  /** His hands are on a vehicle, and the lamp of that, when it shines instead. */
  stowed = false;
  lent: Lens | null = null;
  /** What he holds up is a flame, and the time by which it moves. */
  flame = false;
  clock = 0;
  private wait = 0;
  private power = 0;
  private frame = 0;
  /** Share of the light that does not dazzle, now and wanted. */
  private ease = 1;
  private wanted = 1;
  private readonly light = new THREE.SpotLight(0xfff0d4, 0, BEAM.reach, BEAM.angle, BEAM.soft, BEAM.decay);
  private readonly way = new THREE.Vector3();
  private readonly right = new THREE.Vector3();

  constructor() {
    this.group.add(this.light, this.light.target);
  }

  /** How brightly the lens shines, from 0 to 1. */
  get shining(): number {
    return this.power;
  }

  /** How much of the beam shows in the air: hardly any with a wall before it. */
  get haze(): number {
    return this.flame ? 0 : this.power * Math.min(1, this.ease) ** 2;
  }

  /** Goes on by itself, once his hands are free. */
  take(seconds: number): void {
    this.wait = seconds;
  }

  /** Before anybody is drawn: how far up the hand is. */
  raise(dt: number): void {
    if (this.wait > 0 && (this.wait -= dt) <= 0) this.on = true;
    // First the light goes out, and then the hand down.
    const up = !this.stowed && (this.on || this.power > 0.2);
    this.raised = THREE.MathUtils.clamp(this.raised + (up ? dt / HAND.up : -dt / HAND.down), 0, 1);
    this.power = THREE.MathUtils.damp(this.power, this.lent || (this.on && this.raised > 0.9) ? 1 : 0, 30, dt);
  }

  /** @param lens where his hand holds it, or null in first person
   *  @param obstacles what the light may fall on */
  shine(dt: number, camera: THREE.Camera, player: Player, lens: Lens | null, obstacles: Obstacles): void {
    const { light, way, right, lent } = this;
    lens = lent ?? lens;
    light.intensity = this.power < 0.001 ? 0 : BEAM.power * this.power * this.ease * (lent ? LAMP.power : 1);
    light.distance = lent ? LAMP.reach : BEAM.reach;
    light.angle = lent ? LAMP.angle : BEAM.angle;
    light.color.copy(this.flame && !lent ? CANDLE.colour : WHITE);
    if (this.flame && !lent) {
      light.intensity *= (CANDLE.power / BEAM.power) * (1 + 0.05 * Math.sin(this.clock * 5.1) + 0.03 * Math.sin(this.clock * 8.3));
      light.distance = CANDLE.reach;
      light.angle = CANDLE.angle;
    }
    if (!light.intensity) return;
    if (lens) {
      light.position.copy(lens.position).addScaledVector(lens.way, 0.03);
      light.target.position.copy(lens.position).addScaledVector(lens.way, AIM.third);
      way.copy(lens.way);
    } else {
      camera.getWorldDirection(way);
      right.set(Math.cos(player.yaw), 0, -Math.sin(player.yaw));
      light.position.copy(camera.position).addScaledVector(right, -0.17);
      light.position.y -= 0.16;
      light.target.position.copy(camera.position).addScaledVector(way, AIM.first);
    }
    if (this.frame++ % GLARE.every === 0) {
      const room = obstacles.reach(lens ? light.position : camera.position, way, GLARE.far, 0.06) / GLARE.far;
      this.wanted = THREE.MathUtils.lerp(OPEN, 1, player.shelter) * THREE.MathUtils.lerp(GLARE.least, 1, room);
    }
    this.ease = THREE.MathUtils.damp(this.ease, this.wanted, 7, dt);
  }
}
