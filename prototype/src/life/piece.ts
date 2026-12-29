import type * as THREE from "three";
import type { Climate } from "../climate";
import type { Game } from "../game";
import type { Level } from "../level";
import type { Materials } from "../materials";
import type { MoodName } from "../mood";
import type { Creature, Kind } from "./plumage";

/** Somebody on foot, as the animals see him. */
export interface Walker {
  x: number;
  y: number;
  z: number;
  /** Whether he is after somebody with all he has. */
  keen: boolean;
}

/** What everything that lives in a zone knows of a frame. */
export interface Moment {
  dt: number;
  time: number;
  day: MoodName;
  /** The player, or what he rides. */
  him: { x: number; y: number; z: number; speed: number; low: boolean; inside: boolean };
  /** Everybody else in the street. */
  others: readonly Walker[];
  eye: THREE.Vector3;
  /** Whether any of a ball can be seen. */
  sees(x: number, y: number, z: number, radius: number): boolean;
}

/** What a piece is made of. */
export interface Stuff {
  level: Level;
  materials: Materials;
  creatures: Record<Kind, Creature>;
  /** Shapes that are not alive, by their name in the file. */
  shapes: ReadonlyMap<string, THREE.BufferGeometry>;
  /** Height of the floor that one sees. */
  floor(x: number, z: number): number;
  /** Metres to whatever stands there now. */
  room(x: number, z: number): number;
  /** Share of the sky's light at a spot. */
  light(x: number, y: number, z: number): number;
  /** The soft light there, lamps included. */
  shade(x: number, y: number, z: number, out: THREE.Color): THREE.Color;
  sky: Climate;
  /** What E finds and what he carries, once there is a game. */
  hands(): Pick<Game, "meet" | "part" | "belongings" | "changed"> | null;
  /** Whether something of the story has happened. */
  has(flag: string): boolean;
  /** Something is heard, so many metres away. */
  noise(reach: number, x: number, z: number): void;
  /** Wings burst upward when a flock scatters. */
  wings?(x: number, y: number, z: number): void;
  /** The father says something. */
  say(words: string): void;
}

/** Something of a zone that moves. */
export interface Piece {
  readonly group: THREE.Object3D;
  /** The only day on which it is there. */
  readonly day?: MoodName;
  update(now: Moment): void;
  /** A loud noise somewhere, heard up to so many metres. */
  hear?(reach: number, x: number, z: number): void;
  /** It is there again, after a day without it. */
  begin?(now: Moment): void;
  leave(): void;
}
