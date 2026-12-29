import { type GLTF, GLTFLoader } from "three/examples/jsm/loaders/GLTFLoader.js";

/** Where a file of public/ is. The published game carries the heavy ones compressed,
 *  under a name that no server takes for something it should open itself. */
export const where = (path: string): string => `${import.meta.env.BASE_URL}${path}${import.meta.env.PROD ? ".pack" : ""}`;

/** Milliseconds before each new attempt. */
const AGAIN = [400, 1500, 4000];

/** Asks for a file, and once more when the connection drops: one of three hundred
 *  must not leave him without a game. What is not there is not asked for again. */
export async function ask(url: string): Promise<Response> {
  for (let tries = 0; ; tries++) {
    const answer = await fetch(url).catch((error: unknown) => {
      if (tries === AGAIN.length) throw error;
      return null;
    });
    if (answer?.ok) return answer;
    if (answer && (answer.status < 500 || tries === AGAIN.length)) throw new Error(`${url}: ${answer.status}`);
    await new Promise((done) => setTimeout(done, AGAIN[tries]));
  }
}

/** Opens what vite.config.ts compressed; anything else stays as it is. */
export async function inflate(bytes: Uint8Array<ArrayBuffer>): Promise<Uint8Array<ArrayBuffer>> {
  if (bytes[0] !== 0x1f || bytes[1] !== 0x8b) return bytes;
  const open = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
  return new Uint8Array(await new Response(open).arrayBuffer());
}

/** Models by their name in public/models/. */
export class Loader extends GLTFLoader {
  async bring(name: string): Promise<GLTF> {
    const answer = await ask(where(`models/${name}.glb`));
    return this.parseAsync((await inflate(new Uint8Array(await answer.arrayBuffer()))).buffer, "");
  }
}
