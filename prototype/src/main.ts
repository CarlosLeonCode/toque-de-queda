import * as THREE from "three";
import { Armory } from "./armory";
import { type ViewName, Views } from "./cameras";
import { CityMap } from "./citymap"; // map
import { Controls } from "./controls";
import { panel, prepared } from "./dev"; // dev
import { Father } from "./father";
import { Fight } from "./fight";
import { Garage } from "./garage";
import { Folk } from "./folk/folk";
import { Game } from "./game";
import { Hands } from "./hands";
import { Horde } from "./horde";
import { Hud } from "./hud";
import { drawIcons } from "./icons";
import { Menu } from "./interface/menu";
import { Settings } from "./interface/settings";
import { Status } from "./interface/status";
import { FIRST_LEVEL, LEVELS } from "./levels";
import { Life } from "./life/life";
import { createMaterials } from "./materials";
import type { MoodName } from "./mood";
import { Peak } from "./peak/peak";
import { People } from "./people";
import { Player } from "./player";
import { Plight } from "./plight";
import { Props } from "./props";
import { Puddles } from "./puddles";
import { Pulse } from "./pulse";
import { Radio } from "./radio";
import { Ride } from "./ride";
import { Riddles } from "./riddles/riddles";
import { Resolution } from "./resolution";
import { BodyShade } from "./shade";
import { storage, TESTING } from "./save";
import { Sound } from "./sound";
import { Stage } from "./stage";
import { Stats } from "./stats";
import { Story } from "./story/story";
import { Torch } from "./torch";
import { Travel } from "./travel";
import { Uses } from "./uses";

const MAX_STEP = 0.05;
/** Slower landings than this, in metres per second, make no noise of their own. */
const SOFT = 1.5;
/** Frames between two looks at what is heard around him. */
const LISTEN = 6;
/** Milliseconds that the cover waits for the father before it does without him. */
const PATIENCE = 8000;

const hud = new Hud();
const settings = new Settings();
const menu = new Menu(settings);
settings.follow(({ frames }) => hud.showStats(frames));
const stats = new Stats(settings);
const canvas = document.querySelector<HTMLCanvasElement>("#view")!;
const renderer = paint();
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFShadowMap;
// The map is drawn only when the light or something that casts a shadow has moved.
renderer.shadowMap.autoUpdate = false;
renderer.info.autoReset = false;

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(68, 1, 0.06, 2600);
const resolution = new Resolution(Math.min(devicePixelRatio, 1.5), () => resize());

/** A browser without hardware acceleration has nothing to draw with: he has to be
 *  told, or he waits forever. */
function paint(): THREE.WebGLRenderer {
  try {
    return new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: "high-performance" });
  } catch (error) {
    stats.failed("sin_3d");
    hud.unfit();
    throw error;
  }
}

function resize(): void {
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
  renderer.setPixelRatio(resolution.ratio);
  renderer.setSize(innerWidth, innerHeight, false);
  game?.resize(innerWidth, innerHeight);
}

let game: Game | undefined;

async function boot(): Promise<void> {
  const began = performance.now();
  const materials = createMaterials();
  const saved = prepared(storage.load()); // dev: before, storage.load()
  const stage = new Stage(scene, camera, renderer, materials);
  const puddles = new Puddles(stage, renderer, scene, materials.air);
  stage.onOpen = (opened) => puddles.join(opened);
  const torch = new Torch();
  scene.add(torch.group);
  // He loads beside the level, which never waits for him.
  const loading = Father.load(materials);
  loading.catch((error: unknown) => console.warn("No father, first person only", error));
  const first = saved?.at?.level ?? (saved ? FIRST_LEVEL : "street"); // a new game begins outside
  menu.where(saved && (saved.story.opening ? 0 : saved.story.day));
  const things = Props.load();
  const level = await stage.open(first, false, (share) => hud.progress(share));
  const catalog = await things;

  const controls = new Controls(canvas);
  const player = new Player(controls);
  const views = new Views(stage.obstacles);
  const loop = (game = new Game(stage, catalog, materials, player, controls, views, hud, camera, saved));
  const garage = new Garage(stage, materials, renderer, scene, camera, saved?.vehicles ?? []);
  const sound = new Sound(["plaza", "viento"]);
  settings.follow(({ volume, ambient, effects, infected, music }) => {
    sound.volume = volume / 100;
    sound.channels({ ambient: ambient / 100, effects: effects / 100, infected: infected / 100, music: music / 100 });
  });
  menu.onMove = (taken) => sound.tick(taken);
  menu.onOpenOptions = () => void sound.start();
  const horde = new Horde(stage, materials, renderer, scene, camera);
  const story = new Story({ game: loop, player, stage, hud, horde, sound, controls, materials, shapes: catalog.shapes, camera }, saved?.story ?? null);
  loop.onJoin = (joined) => (garage.join(joined), story.join(joined));
  loop.fleet = () => garage.state;
  loop.join(level);
  loop.arrive(saved?.at ?? story.starts);
  stage.onDay = () => loop.shift();
  const people = new People(stage, materials, renderer, scene, camera);
  people.onCome = (who) => loop.meet(who);
  people.onGo = (who) => loop.part(who);
  people.onSay = (words) => hud.say(words, 3200);
  story.people = people;
  // On Day 0 they are part of what happens: without them it goes on to the next day.
  const neighbours = story.prologue && people.load().catch((error: unknown) => (console.warn("Nobody in the street", error), story.skipPrologue()));
  const folk = new Folk(stage, materials, renderer, scene, camera);
  Object.assign(folk, { onCome: people.onCome, onGo: people.onGo, onSay: (words: string) => hud.say(words, 4200) });
  folk.story = story;
  story.folk = folk;
  story.views = views;
  // The flats have wooden floors; the rest of the building does not.
  let boards: THREE.Box3[] = [];
  const isDay23 = () => stage.climate !== stage.sky || stage.sky.weather.name === "dia23";
  Object.assign(player.noises, {
    step: (floor, pace) => sound.step(floor === "inside" && boards.some((box) => box.containsPoint(player.position)) ? "wood" : floor, pace, loop.belongings.clothes.tread),
    jump: () => sound.play("salta", 0.5),
    land: (speed) => speed > SOFT && sound.play("cae", Math.min(0.8, speed * 0.14)),
    door: (name, open, at) => sound.door(name, open, at),
  } satisfies Partial<Player["noises"]>);
  horde.listen(player, () => loop.belongings.clothes.tread);
  // Nobody has recorded the call of the arepa seller yet.
  horde.onCry = (cry, at, pitch) => cry !== "pregon" && sound.cry(cry, at, pitch);
  horde.finished = loop.finished;
  const plight = new Plight(player, loop, horde, hud, views);
  const fight = new Fight({ player, game: loop, horde, plight, hud, controls, torch, stage, materials, camera, views });
  story.brace(fight);
  fight.onClash = (clash, at, pitch) => sound.clash(clash, at, pitch);
  fight.onEmpty = () => sound.dryFire();
  fight.onTape = () => sound.tape();
  fight.onBreak = (at) => sound.shatter(at);
  scene.add(fight.missile);
  const uses = new Uses({ game: loop, fight, plight, story, torch, hud, sound });
  const radio = new Radio({ game: loop, horde, hud, sound });
  const ride = new Ride({ game: loop, garage, horde, hud, controls, player, stage, torch, views, camera, sound });
  const life = new Life({ stage, materials, renderer, scene, camera, player, horde, people, say: (words) => story.telling || hud.say(words, 3200) });
  life.story = story;
  life.wings = (x, y, z) => sound.flock(new THREE.Vector3(x, y, z));
  const pulse = new Pulse({ sound, horde, player, wounds: loop.wounds });
  const riddles = new Riddles({ game: loop, player, stage, hud, horde, sound, views, controls, story });
  riddles.join(level);
  const peak = new Peak({ game: loop, player, stage, hud, horde, sound, views, controls, story, riddles });
  peak.join(level);
  loop.onJoin = (joined) => (garage.join(joined), story.join(joined), riddles.join(joined), peak.join(joined));
  life.game = loop;
  const status = new Status({ torch, player, game: loop, horde, fight, story, stage, views });
  let armory: Armory | undefined;
  let body: { father: Father; shade: BodyShade } | undefined;
  let hands: Hands | undefined;
  let missing = false;
  /** He has picked a camera himself. */
  let chosen = false;
  let wholeMs = 0;

  const setMood = (name: MoodName, instantly = false) => {
    if (stage.climate !== stage.sky) return hud.say(`Aquí adentro siempre es el Día ${story.date}, por ahora`);
    if (LEVELS[stage.level.name]!.late) return hud.say("Aquí siempre es el Día 23, por ahora");
    stage.sky.weather.set(name, instantly);
    hud.say(`Día ${name === "dia0" ? 0 : story.date}`);
  };

  const setView = (name: ViewName) => {
    if (name === "third" && !body) return hud.say(missing ? "La tercera persona no está disponible" : "El personaje todavía se está cargando");
    if (name === "third" && !views.outside) body?.father.face(player);
    views.name = name;
    hud.say(name === "third" ? "Tercera persona" : "Primera persona");
  };

  /** Every game starts behind him; V changes to his eyes. */
  const showHim = () => {
    body?.father.face(player);
    views.cut(body ? "third" : "first");
  };
  const dressed = loading.then(async (father) => {
    father.equip(catalog.shapes.linterna.geometry, { vendas: catalog.shapes.vendas.geometry, cinta: catalog.shapes.cinta.geometry }, catalog.shapes.velas.geometry);
    fight.equip((armory = new Armory(catalog.shapes, father.grips)));
    plight.embody(father);
    ride.embody(father);
    fight.embody(father);
    uses.embody(father);
    story.embody(father);
    const shade = new BodyShade(materials.air, father);
    await renderer.compileAsync(father.group, camera, scene);
    scene.add(father.group);
    body = { father, shade };
    loop.father = father;
    loop.dress();
    if (!chosen) showHim();
  }).catch(() => void (missing = true));

  Hands.load(materials, catalog.shapes.linterna.geometry, catalog.shapes.velas.geometry).then(async (loaded) => {
    await renderer.compileAsync(loaded.group, camera, scene);
    scene.add(loaded.group);
    puddles.hidden.push(loaded.group); // they are only right from where his eyes are
    loop.hands = hands = loaded;
    ride.grasp = loaded.grasp;
    plight.embody(loaded);
    fight.embody(loaded);
    uses.embody(loaded);
    story.embody(loaded);
    loop.dress();
  }).catch((error: unknown) => console.warn("No hands in first person", error));

  resize();
  addEventListener("resize", resize);
  await renderer.compileAsync(scene, camera);
  await drawIcons(renderer, catalog.shapes);
  await Promise.race([Promise.all([dressed, neighbours]), new Promise((late) => setTimeout(late, PATIENCE))]);

  hud.ready(saved !== null, () => controls.start(), () => (stats.restarted(story.date), loop.restart()));
  menu.ready();
  stats.loaded(saved !== null, performance.now() / 1000);
  for (const event of ["pointerdown", "keydown"]) addEventListener(event, () => void sound.start());
  // The rest of the world comes while he looks around.
  let peopled = false, armed = false;
  const others = async () => {
    for (const name of stage.missing(stage.at(player.position.x, player.position.z))) loop.join(await stage.open(name, true));
    wholeMs ||= performance.now() - began;
    const tower = stage.get("tower");
    if (!armed) armory?.load().then(() => fight.equip(armory!)).catch((error: unknown) => console.warn("Not all the weapons are there", error));
    armed = true;
    // Nothing waits for them, nor for the people, and the game goes on without them.
    const crowd = horde.load().catch((error: unknown) => console.warn("No infected out there", error));
    if (!tower || peopled || stage.missing("tower").length) return;
    peopled = true;
    boards = ["flat", "501", "503", "401"].map((zone) => tower.bounds(zone));
    crowd.then(() => people.load()).catch((error: unknown) => console.warn("Nobody in the street", error));
  };
  const insist = () => void others().catch((error: unknown) => (console.warn("Still loading", error), setTimeout(insist, 4000)));
  insist();
  const travel = new Travel(stage, loop, player, hud);
  travel.onLeave = () => horde.calm();
  travel.carry = (at) => ride.bring(at);
  travel.onArrive = (name) => (peak.arrive(), insist(), stats.travelled(name, story.date));
  story.onArrive = insist;
  story.onChoice = (heir) => stats.end(heir);
  story.onShare = (plates, water) => stats.shared(plates, water, story.date);
  story.onErrand = (id) => stats.errand(id, story.date);
  story.onMove = (home, thrown) => stats.moved(home, thrown, story.date);
  plight.onDeath = () => stats.died(story.date, stage.level.name);
  ride.onMount = (vehicle) => stats.rode(vehicle, story.date);
  const map = new CityMap(stage, controls, travel, story); // map
  map.free = () => !story.bound && controls.playing && plight.free && !player.held && !loop.reading; // map
  loop.onWay = (way) => void (story.bound ? hud.say(story.stays, 3200) : way.passage ? map.free() && travel.go(way) : map.open(way)); // map: before, travel.go(way)
  loop.onPick = (id) => {
    uses.picked(id);
  };
  loop.onStowed = (id) => {
    if (id === "linterna") torch.take(0.1);
  };
  const skip = document.querySelector<HTMLButtonElement>("#skip")!;
  skip.addEventListener("click", () => (stats.skipped(), story.skipPrologue(), controls.start()));
  controls.onPlaying = (mode) => {
    skip.hidden = !story.prologue;
    hud.playing(mode);
    if (!mode) {
      menu.where(story.date);
      menu.soundDetail(sound.detail);
    }
    menu.show(!mode);
    status.show(mode !== null);
    if (mode) story.begin();
    if (mode) stats.begin(saved !== null, story.date);
    sound.hush(!mode);
  };
  controls.onWait = () => hud.say(controls.playing ? "Haz clic para mirar con el ratón" : "Espera un segundo y vuelve a hacer clic");
  controls.onLook = (dx, dy) => player.look((dx * settings.now.look) / 100, (dy * settings.now.look) / 100);
  controls.onPress = (code) => {
    if (peak.press(code) || story.press(code) || plight.press(code) || ride.press(code) || fight.press(code) || uses.press(code)) return;
    if (code === "KeyC") player.toggleCrouch();
    if (code === "KeyV") {
      chosen = true;
      setView(views.name === "first" ? "third" : "first");
    }
    if (code === "KeyM" && !map.open()) hud.say("Ahora no"); // map
    if (code === "KeyN") { // map: before, KeyM
      sound.mute();
      hud.say(sound.muted ? "Sonido apagado" : "Sonido prendido");
    }
    if (code === "KeyF") {
      if (fight.both) hud.say(player.laden ? "Tienes las dos manos ocupadas." : "Con esta arma necesitas las dos manos");
      else if (uses.burning) uses.snuff();
      else if (loop.has("linterna")) torch.on = !torch.on;
      else uses.light();
    }
    if (code === "KeyT" && TESTING) setMood(stage.sky.weather.name === "dia23" ? "dia0" : "dia23");
    loop.press(code);
  };
  panel({ game: loop, player, stage, story, horde, travel, controls, hud, camera, views, torch, sound }); // dev
  addEventListener("keydown", (event) => {
    if (event.code !== "F3" || event.repeat) return;
    event.preventDefault();
    settings.set({ frames: !settings.now.frames });
  });

  const frame = { fps: 0, calls: 0, triangles: 0, slowest: 0 };
  let last = performance.now();
  let clock = 0, heard = 0;
  let spent = 0, frames = 0, worst = 0;
  let warnedDay = -1;

  renderer.setAnimationLoop((now) => {
    const real = Math.max(0, (now - last) / 1000);
    last = now;
    if (controls.playing) resolution.frame(real);
    const dt = map.shown ? 0 : fight.pace(Math.min(real, MAX_STEP)); // map: the world waits
    clock += dt;
    garage.update(player.position);
    loop.move(dt);
    garage.swing(dt);
    views.update(camera, player, dt);
    camera.updateMatrixWorld();
    stage.follow(player.position);
    people.update(dt, player);
    folk.update(dt, player);
    // They wait while the cover is up, and only then.
    horde.update(controls.playing ? dt : 0, player, torch.shining);
    plight.update(controls.playing ? dt : 0);
    fight.update(controls.playing ? dt : 0);
    loop.update(dt);
    story.update(controls.playing ? dt : 0, real);
    status.update(controls.playing ? dt : 0);
    stats.update(controls.playing ? real : 0, story.date);
    if (++heard % LISTEN === 0) {
      sound.surround(isDay23() ? "viento" : "plaza", player.shelter);
      sound.listen(camera);
    }
    if (controls.playing && !peak.silent) sound.wander(dt, player.position, isDay23());
    const wantTheme = menu.optionsOpen || (!!controls.playing && !map.shown && story.crucial && !radio.on && !sound.anyRadio);
    sound.theme(wantTheme ? (menu.optionsOpen ? 0.45 : 0.32) : 0, menu.optionsOpen ? 0.6 : 1.5);
    stage.sky.weather.flowing = !!controls.playing && !map.shown;
    stage.update(dt, clock, camera, renderer.domElement.height);
    if (controls.playing && !story.prologue && stage.sky.weather.darkness >= 0.65 && warnedDay !== story.date && !loop.has("linterna")) {
      warnedDay = story.date;
      hud.say("Está cayendo la noche. Necesito una linterna.", 4200);
    }
    life.update(dt, clock);
    uses.update(controls.playing ? dt : 0);
    radio.update(controls.playing ? dt : 0);
    riddles.update(controls.playing ? dt : 0);
    peak.update(controls.playing ? dt : 0);
    pulse.update(controls.playing ? dt : 0);
    if (torch.on && !uses.burning && !loop.has("linterna")) torch.on = false; // left somewhere
    torch.raise(dt);
    renderer.info.reset();
    if (body) {
      body.father.group.visible = views.outside;
      body.father.glowing = torch.shining;
      body.father.haze = torch.haze;
      body.father.groove = radio.on ? radio.groove(player.position) : sound.groove;
      if (views.outside) body.father.update(dt, player, stage.climate, camera, torch.raised);
      body.shade.update(renderer, stage.climate);
    }
    if (hands) {
      hands.group.visible = !views.outside && !ride.on;
      hands.update(dt, player, stage.climate, camera, torch.raised, torch.shining);
    }
    torch.shine(dt, camera, player, body && views.outside ? body.father.lens : null, stage.obstacles);
    // Where everything is has been worked out already when the mirror was drawn.
    scene.matrixWorldAutoUpdate = !puddles.update(clock, camera, stage.sky.weather, resolution.hurried);
    renderer.render(scene, camera);
    scene.matrixWorldAutoUpdate = true;

    spent += real;
    frames++;
    worst = Math.max(worst, real);
    if (spent < 0.5) return;
    Object.assign(frame, { fps: frames / spent, slowest: worst * 1000, calls: renderer.info.render.calls, triangles: renderer.info.render.triangles });
    spent = frames = worst = 0;
    hud.stats(frame);
  });

  window.__test = {
    ready: true,
    stats: () => ({
      ...frame,
      loadMs: Math.round(loadMs),
      wholeMs: Math.round(wholeMs),
      pixelRatio: resolution.ratio,
      size: [renderer.domElement.width, renderer.domElement.height],
      memory: { ...renderer.info.memory },
      level: stage.level.name,
      mood: stage.climate === stage.sky ? stage.sky.weather.name : "dia23",
      view: views.name,
      father: body ? "ready" : missing ? "missing" : "loading",
      body: player.body,
      speed: player.speed,
      yaw: player.yaw,
      position: player.position.toArray(),
      clearance: player.walk.clearance(player.position.x, player.position.z, player.body),
    }),
    teleport: (x, z, yaw = player.yaw, pitch = 0, y = player.position.y) => {
      const ground = stage.ground(x, y, z);
      if (ground.clearance(x, z, "crouch") < ground.radius) throw new Error(`No room to stand at ${x}, ${z}`);
      player.walk = ground;
      player.teleport(x, z, yaw);
      player.pitch = pitch;
      body?.father.face(player);
    },
    setMood: (name) => setMood(name, true),
    setTime: (phase: number) => {
      stage.sky.weather.setTime(phase);
      stage.rooms.night = stage.sky.weather.darkness;
    },
    setView,
    inside: { peak, riddles, radio, story, life, puddles, people, folk, horde, plight, fight, sound, torch, player, camera, views, stage, game: loop, garage, ride, controls, scene, renderer, father: () => body?.father, hands: () => hands },
  };
  const loadMs = performance.now() - began;
}

declare global {
  interface Window {
    __test?: {
      ready: boolean;
      stats(): Record<string, unknown>;
      /** Metres and radians in Three.js space: the street runs along -z. */
      teleport(x: number, z: number, yaw?: number, pitch?: number, y?: number): void;
      setMood(name: MoodName): void;
      setTime(phase: number): void;
      setView(name: ViewName): void;
      /** The running parts, for checks that need more than a picture. */
      inside: Record<string, unknown>;
    };
  }
}

boot().catch((error: unknown) => {
  console.error(error);
  stats.failed("descarga");
  hud.fail();
});
