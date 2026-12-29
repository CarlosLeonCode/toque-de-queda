import { Quaternion, Vector3 } from "three";
import type { Controls } from "../controls";
import type { Part } from "../hinge";
import type { Level } from "../level";
import type { Story } from "../story/story";
import type { Hit } from "../game";
import { boxes, clock, fuses, lock } from "./faces";
import { Lift, type LiftParts } from "./lift";
import { FLAG, PAPERS, STOPPED, TEXT } from "./script";
import { type Paper, Sheet } from "./sheet";

interface Parts extends LiftParts {
  controls: Controls;
  story: Story;
}

/** Something that E finds in the tower, from a mark: metres ahead of whoever stands
 *  there and up from the floor. It is only there while there is something to say. */
interface Find {
  hit: Hit;
  when(): string | null;
  offered: boolean;
}

/** Frames between two looks at what is offered. */
const GLANCE = 7;
/** Seconds between two times that somebody knocks in the bathroom of 401. */
const KNOCKS = { least: 9, more: 11, gap: 0.62, near: 5.5 };
/** Metres from which a spark and the cuckoo are heard. */
const HEARD = { spark: 12, cuckoo: 16 };
/** How far the drawer and the bird come out. */
const OUT = { drawer: 0.3, bird: 0.11 }, SECONDS = 0.7;
const DRAWER = [["atun", 1], ["cinta", 2], ["ponque", 3]] as const;

/** The four puzzles of the tower, one on each storey, and what comes of them. What is
 *  not in the level yet is not offered. */
export class Riddles {
  readonly sheet: Sheet;
  private level: Level | null = null;
  private lift: Lift | null = null;
  private readonly finds: Find[] = [];
  /** Pieces on their way out. */
  private readonly moving: { part: Part; way: Vector3; share: number }[] = [];
  private readonly coming: { in: number; act: () => void }[] = [];
  private frame = 0;
  private knock = 4;

  constructor(private readonly parts: Parts) {
    const { game, controls, hud, story } = parts;
    this.sheet = new Sheet({
      onOpen: () => (controls.suspend(this.sheet.key, true), hud.raise(true)),
      onClose: () => (hud.raise(false), controls.resume()),
    });
    game.sheets.push(this.sheet);
    story.clues = () => this.clues;
  }

  private has(flag: keyof typeof FLAG): boolean {
    return this.parts.story.has(FLAG[flag]);
  }

  private mark(flag: keyof typeof FLAG): void {
    if (!this.has(flag)) this.parts.story.mark(FLAG[flag]);
  }

  /** What he has written down of all this, for the note. */
  private get clues(): string[] {
    const { clues } = TEXT, found: string[] = [];
    if (this.has("log") && !this.has("key")) found.push(clues.log);
    if (this.has("key") && !this.has("fuses")) found.push(clues.key);
    if (this.has("fuses") && !this.has("lift")) found.push(clues.fuses);
    if (this.has("decree") && !this.has("cuckoo")) found.push(clues.decree);
    if (this.has("cuckoo") && !this.has("drawer")) found.push(clues.cuckoo);
    if (this.has("letter") && !this.has("flat")) found.push(clues.letter);
    if (this.has("photo") && !this.has("flat")) found.push(clues.photo);
    if (this.has("card")) found.push(clues.card);
    return found.length ? [clues.title, ...found] : [];
  }

  join(level: Level): void {
    if (level.name !== "tower" || this.level) return;
    this.level = level;
    const { game, hud } = this.parts, { sheet } = this;
    const read = (paper: Paper, flag?: keyof typeof FLAG, then?: () => void) => sheet.read(paper, () => {
      if (flag && !this.has(flag)) {
        this.mark(flag);
        hud.say(TEXT.noted, 2400);
      }
      then?.();
    });

    // The lobby.
    this.find("use_desk", 0.75, 1.1, 0.4, () => TEXT.log.words, () => read(PAPERS.log, "log"));
    this.find("use_mailboxes", 0.62, 1.35, 0.5, () => (this.has("key") ? null : TEXT.boxes.words), () => sheet.open(boxes(sheet, () => this.after(0.7, () => {
      this.mark("key");
      this.open("door_buzon");
      sheet.close();
      hud.say(TEXT.boxes.key, 3600);
      this.after(1.4, () => this.hide("prop_llave_aseo"));
    }))));
    const closet = level.parts.get("door_aseo");
    if (closet && !this.has("key")) game.lock("door_aseo", true);
    this.find("use_aseo", 0.55, 1.2, 0.45, () => (closet && this.has("key") && !closet.open && !this.has("fuses") ? TEXT.closet.unlock : this.has("key") ? null : TEXT.closet.words), () => {
      if (!this.has("key")) return hud.say(TEXT.closet.shut, 2800);
      game.lock("door_aseo", false);
      game.leaf("door_aseo", true);
    });
    this.find("prop_fusibles", 0, 0, 0.3, () => (this.has("key") && !this.has("fuses") && (closet?.opened ?? 1) > 0.6 ? TEXT.closet.take : null), () => {
      this.mark("fuses");
      this.hide("prop_fusibles");
      hud.say(TEXT.closet.took, 3200);
    });

    // The lift and its fuses.
    if (level.parts.has("lift_cabin")) this.lift = new Lift(this.parts, level);
    const { lift } = this;
    this.find("use_fusibles", 0.6, 1.4, 0.45, () => (this.has("lift") ? TEXT.fuses.done : TEXT.fuses.words), () => {
      if (this.has("lift")) return hud.say(TEXT.fuses.after);
      if (!this.has("fuses")) return hud.say(TEXT.fuses.none, 2800);
      sheet.open(fuses(sheet, () => {
        this.mark("lift");
        for (const n of [1, 2, 3]) this.show(`prop_fusible_${n}`);
        lift?.wake();
        sheet.close();
        this.parts.sound.play("persiana", 0.35, undefined, { pitch: 1.7 });
        hud.say(TEXT.fuses.right, 3200);
      }, () => this.noise(HEARD.spark, "arma_golpe_2")));
    });
    if (lift) {
      for (const [mark, storey] of [["use_lift_5", 5], ["use_lift_0", 1]] as const) {
        this.find(mark, 0.7, 1.2, 0.5, () => (lift.inside || (lift.storey === storey && level.parts.get(`lift_door_${storey === 5 ? 5 : 0}_l`)!.open) ? null : TEXT.lift.call), () => (this.has("lift") ? lift.call(storey) : hud.say(TEXT.lift.dead, 2800)));
      }
      const { pin } = level.parts.get("lift_cabin")!;
      const inside = (dx: number, dy: number, dz: number, radius: number, words: () => string, act: () => void) =>
        this.add({ x: pin.x + dx, get y() { return lift.floor + dy; }, z: pin.z + dz, radius, words: "", act }, () => (lift.inside && !lift.busy ? words() : null));
      inside(-0.72, 1.28, -0.52, 0.34, () => (lift.storey === 5 ? TEXT.lift.down : TEXT.lift.up), () => lift.ride());
      const decree = level.marks.use_decreto;
      if (decree) {
        const [x, y, z, yaw] = decree;
        inside(x - Math.sin(yaw) * 0.6 - pin.x, y + 1.5 - pin.y, z - Math.cos(yaw) * 0.6 - pin.z, 0.36, () => TEXT.lift.decree, () => read(PAPERS.decree, "decree"));
      }
    }

    // The camp on the third storey.
    this.find("use_cucu", 0.6, 1.5, 0.45, () => (this.has("cuckoo") ? TEXT.cuckoo.done : TEXT.cuckoo.words), () => {
      if (this.has("cuckoo")) return hud.say(TEXT.cuckoo.after, 2600);
      sheet.open(clock((minutes) => this.hands(minutes), () => {
        this.mark("cuckoo");
        this.open("door_cucu");
        this.slide("prop_cucu", "use_cucu", OUT.bird);
        this.after(0.2, () => this.noise(HEARD.cuckoo, null));
        this.after(1.1, () => {
          sheet.close();
          hud.say(TEXT.cuckoo.right, 3600);
        });
      }));
    });
    this.find("use_cajon", 0.6, 0.8, 0.45, () => (this.has("drawer") ? null : TEXT.drawer.words), () => {
      if (!this.has("cuckoo")) return hud.say(TEXT.drawer.shut);
      this.mark("drawer");
      this.slide("prop_cajon", "use_cajon", OUT.drawer);
      this.parts.sound.play("mueble_abre", 0.6, this.where("use_cajon"));
      hud.say(TEXT.drawer.opened, 3000);
      this.after(SECONDS, () => {
        this.show("prop_carta");
        for (const [id, n] of DRAWER) {
          const spot = level.marks[`spot_cajon_${n}`];
          if (spot) game.leaveAt(id, ...spot);
        }
      });
    });
    // Once read, what it says is on his note, and it is not in the way of the rest.
    this.find("prop_carta", 0, 0, 0.26, () => (this.has("drawer") && !this.has("letter") ? TEXT.drawer.letter : null), () => read(PAPERS.letter, "letter"), "use_cajon");

    // The altar on the fourth, and the flat behind it.
    this.find("use_altar", 0.85, 0.35, 0.45, () => TEXT.photo.words, () => read(PAPERS.photo, "photo"));
    const home = level.parts.get("door_401");
    if (home && !this.has("flat")) game.lock("door_401", true);
    this.find("use_door_401", 0.6, 1.1, 0.42, () => (this.has("flat") ? null : TEXT.flat.words), () => {
      sheet.open(lock(() => this.parts.sound.tick(false), () => {
        this.mark("flat");
        sheet.close();
        for (const name of ["prop_candado_401", "prop_cinta_401"]) this.hide(name);
        game.lock("door_401", false);
        this.parts.sound.play("arma_golpe_4", 0.4, this.where("use_door_401"), { pitch: 1.5 });
        hud.say(TEXT.flat.right, 2200);
      }));
      if (!this.has("letter")) sheet.say(TEXT.flat.warns);
    });
    this.find("use_uniforme", 0.6, 1.35, 0.42, () => (this.has("card") ? null : TEXT.flat.uniform), () => {
      this.mark("card");
      this.hide("prop_tarjeta");
      hud.say(TEXT.flat.took, 4200);
    });
    this.find("use_carta_401", 0.6, 0.78, 0.36, () => TEXT.flat.letter, () => read(PAPERS.farewell));
    this.find("use_bano_401", 0.6, 1.1, 0.45, () => TEXT.flat.bath, () => {
      this.knock = 0.5;
      hud.say(TEXT.flat.never, 3000);
    });

    this.rest();
  }

  /** @param dt nothing while the game waits */
  update(dt: number): void {
    const { level, sheet, coming, moving } = this;
    if (!level) return;
    sheet.update(dt);
    for (const one of [...coming]) {
      if ((one.in -= dt) > 0) continue;
      coming.splice(coming.indexOf(one), 1);
      one.act();
    }
    for (const one of [...moving]) {
      one.share = Math.min(1, one.share + dt / SECONDS);
      this.put(one.part, one.way, one.share);
      if (one.share === 1) moving.splice(moving.indexOf(one), 1);
    }
    if (this.has("lift")) this.lift?.update(dt);
    if (this.frame++ % GLANCE === 0) this.offer();
    if (dt) this.listen(dt);
  }

  /** How everything stands when he comes back. */
  private rest(): void {
    const { level } = this;
    if (this.has("key")) {
      level!.parts.get("door_buzon")?.jump(true);
      this.hide("prop_llave_aseo");
    }
    if (this.has("fuses")) this.hide("prop_fusibles");
    for (const n of [1, 2, 3]) this.show(`prop_fusible_${n}`, this.has("lift"));
    if (this.has("lift")) this.lift?.wake();
    this.hands(this.has("cuckoo") ? 9 * 60 : STOPPED);
    if (this.has("cuckoo")) {
      level!.parts.get("door_cucu")?.jump(true);
      this.slide("prop_cucu", "use_cucu", OUT.bird, 1);
    }
    if (this.has("drawer")) this.slide("prop_cajon", "use_cajon", OUT.drawer, 1);
    else this.hide("prop_carta");
    if (this.has("flat")) for (const name of ["prop_candado_401", "prop_cinta_401"]) this.hide(name);
    if (this.has("card")) this.hide("prop_tarjeta");
    this.parts.stage.redraw("tower");
  }

  /** @param mark one that must be there too, when the place is a piece */
  private find(place: string, ahead: number, up: number, radius: number, when: () => string | null, act: () => void, mark = place): void {
    const { marks, parts } = this.level!, piece = parts.get(place);
    if (!marks[mark] && !piece) return;
    if (piece) {
      const { center } = piece;
      return this.add({ get x() { return center.x; }, get y() { return center.y; }, get z() { return center.z; }, radius, words: "", act }, when);
    }
    const { x, y, z } = this.where(place, ahead, up);
    this.add({ x, y, z, radius, words: "", act }, when);
  }

  private add(hit: Hit, when: () => string | null): void {
    this.finds.push({ hit, when, offered: false });
  }

  private offer(): void {
    const { game } = this.parts;
    for (const find of this.finds) {
      const words = find.when();
      if (words) (find.hit as { words: string }).words = words;
      if (find.offered === (words !== null)) continue;
      find.offered = words !== null;
      if (words) game.meet([find.hit]);
      else game.part([find.hit]);
    }
  }

  private after(seconds: number, act: () => void): void {
    this.coming.push({ in: seconds, act });
  }

  /** A place ahead of a mark. */
  private where(mark: string, ahead = 0.6, up = 1): Vector3 {
    const [x, y, z, yaw] = this.level!.marks[mark]!;
    return new Vector3(x - Math.sin(yaw) * ahead, y + up, z - Math.cos(yaw) * ahead);
  }

  private hide(name: string): void {
    this.show(name, false);
  }

  private show(name: string, shown = true): void {
    const part = this.level!.parts.get(name);
    if (!part) return;
    part.group.visible = part.pane.visible = shown;
    this.parts.stage.redraw("tower");
  }

  private open(name: string): void {
    const part = this.level!.parts.get(name);
    if (part) part.open = true;
  }

  /** Towards whoever stands at a mark. */
  private slide(name: string, mark: string, far: number, share = 0): void {
    const { parts, marks } = this.level!, part = parts.get(name), at = marks[mark];
    if (!part || !at) return;
    const way = new Vector3(Math.sin(at[3]) * far, 0, Math.cos(at[3]) * far);
    if (share === 1) this.put(part, way, 1);
    else this.moving.push({ part, way, share });
  }

  private put(part: Part, way: Vector3, share: number): void {
    for (const piece of [part.group, part.pane]) {
      piece.position.copy(part.pin).addScaledVector(way, share * share * (3 - 2 * share));
      piece.updateMatrixWorld(true);
    }
    this.parts.stage.redraw("tower");
  }

  /** Both hands of the clock, as whoever stands before it sees them. */
  private hands(minutes: number): void {
    const { parts, marks } = this.level!, at = marks.use_cucu;
    if (!at) return;
    const towards = new Vector3(Math.sin(at[3]), 0, Math.cos(at[3])), turn = new Quaternion();
    for (const [name, turns] of [["cucu_hora", minutes / 720], ["cucu_minuto", (minutes % 60) / 60]] as const) {
      const part = parts.get(name);
      if (!part) continue;
      part.group.quaternion.copy(turn.setFromAxisAngle(towards, -turns * 2 * Math.PI));
      part.group.updateMatrixWorld(true);
    }
    this.parts.stage.redraw("tower");
  }

  private noise(reach: number, shot: "arma_golpe_2" | null): void {
    const { player, horde, sound } = this.parts, { x, z } = player.position;
    if (shot) sound.play(shot, 0.7, player.position, { pitch: 1.9 });
    else sound.play("cucu", 0.8, this.where("use_cucu", 0.6, 1.6), { reference: 3 });
    horde.alarm(reach, { x, z });
  }

  /** Whoever is in the bathroom of 401 hears him. */
  private listen(dt: number): void {
    const mark = this.level!.marks.use_bano_401;
    if (!mark || !this.has("flat") || (this.knock -= dt) > 0) return;
    this.knock = KNOCKS.least + Math.random() * KNOCKS.more;
    const { player, sound } = this.parts, [x, y, z] = mark;
    if (Math.hypot(player.position.x - x, player.position.z - z) > KNOCKS.near || Math.abs(player.position.y - y) > 1.5) return;
    const at = this.where("use_bano_401", 1);
    for (let i = 0; i < 3; i++) this.after(i * KNOCKS.gap, () => sound.play(`arma_golpe_${(i * 2) as 0 | 2 | 4}`, 0.7, at, { reference: 1.6, bright: 620, pitch: 0.55 }));
  }
}
