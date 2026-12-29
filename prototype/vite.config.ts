import { readFileSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import { join, resolve } from "node:path";
import { gzipSync } from "node:zlib";
import { defineConfig, type Plugin } from "vite";

/** Of the four recordings of Bogotá the game plays one; the others are for the test map. */
const UNUSED = ["muestra", "sonido/chapinero.mp3", "sonido/voces.mp3", "sonido/flores.mp3"];

/** The credits and licences that go beside the game, and where the project keeps them. */
const TEXTS = {
  "CREDITOS.txt": "CREDITS.md",
  "LICENCIA.txt": "LICENCIA.md",
  "LICENCIA-codigo.txt": "licencias/PolyForm-Noncommercial-1.0.0.md",
  "LICENCIA-arte.txt": "licencias/CC-BY-NC-SA-4.0.txt",
  "LICENCIA-three.txt": "prototype/node_modules/three/LICENSE",
  "LICENCIA-posthog.txt": "prototype/node_modules/posthog-js/LICENSE",
};

/** The mark in front tells the browser that it is UTF-8 when the host does not. */
const text = (path: string): string => `\uFEFF${readFileSync(resolve(import.meta.dirname, "..", path), "utf8")}`;

/** The address of the site, for the picture that social networks show: Netlify says it. */
const SITE = process.env.URL ?? "";

/** What is only for the published game: nothing of the test map, levels and models
 *  compressed (src/files.ts opens them), and the credits and licences beside it. */
function publish(): Plugin {
  let out = "";
  return {
    name: "publish",
    configResolved: (config) => void (out = resolve(config.root, config.build.outDir)),
    transformIndexHtml: (html) => html.replaceAll("%SITE%", SITE),
    configureServer: ({ middlewares }) => {
      // The testing mode was at the root before the site had a page of its own.
      middlewares.use((asked, answer, next) => {
        const { pathname, searchParams, search } = new URL(asked.url ?? "/", "http://localhost");
        const old = pathname === "/dev" ? "?dev" : pathname === "/" && searchParams.has("dev") ? search : null;
        // As Netlify does: without it /game/ would show the other page.
        if (pathname === "/game/") return void answer.writeHead(302, { location: `/game${search}` }).end();
        if (old === null) return next();
        answer.writeHead(302, { location: `/game${old}` }).end();
      });
      for (const [name, path] of Object.entries(TEXTS)) middlewares.use(`/${name}`, (_, answer) => void answer.setHeader("content-type", "text/plain; charset=utf-8").end(text(path)));
    },
    closeBundle() {
      for (const name of UNUSED) rmSync(join(out, name), { recursive: true, force: true });
      for (const folder of ["level", "models"]) {
        for (const name of readdirSync(join(out, folder))) {
          const path = join(out, folder, name);
          writeFileSync(`${path}.pack`, gzipSync(readFileSync(path), { level: 9 }));
          rmSync(path);
        }
      }
      for (const [name, path] of Object.entries(TEXTS)) writeFileSync(join(out, name), text(path));
    },
  };
}

/** What the game is, at the root; the game itself, at /game; and the terms, at /terminos. */
const input = ["index.html", "game.html", "terminos.html"].map((page) => resolve(import.meta.dirname, page));

/** What both pages share has a plain name: a blocker that takes it for a tracker
 *  because of the name would leave him without a game. Only what sends keeps its own. */
const chunkFileNames = ({ name }: { name: string }) => `assets/${name === "posthog" ? name : "comun"}-[hash].js`;

export default defineConfig({ base: "/", plugins: [publish()], build: { chunkSizeWarningLimit: 1800, rolldownOptions: { input, output: { chunkFileNames } } } });
