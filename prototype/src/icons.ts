import * as THREE from "three";
import { ITEM_IDS, kind, type ItemId } from "./items";
import type { Shapes } from "./props";

const SIDE = 256; // pixels; twice what a slot shows, so that edges come out smooth
const COLUMNS = 8;
const EDGE = 5; // pixels: a thin pale line around everything, or dark things are lost in the dark slots
const PALE = "rgb(243 234 214 / 0.8)";

/** How many squares of the sheet a thing has: as many as the slots it takes. */
const span = (id: ItemId): number => kind(id).size || 1;
const PLACES = {} as Record<ItemId, { column: number; row: number }>;
let filled = 0;
for (const id of ITEM_IDS) {
  if ((filled % COLUMNS) + span(id) > COLUMNS) filled += COLUMNS - (filled % COLUMNS);
  PLACES[id] = { column: filled % COLUMNS, row: Math.floor(filled / COLUMNS) };
  filled += span(id);
}
const ROWS = Math.ceil(filled / COLUMNS);

/** Draws every thing once, from its real model, on one sheet that the panels
 *  use as background. The label looks at the viewer, a little from above. */
export async function drawIcons(renderer: THREE.WebGLRenderer, shapes: Shapes): Promise<void> {
  const width = SIDE * COLUMNS, height = SIDE * ROWS;
  const target = new THREE.WebGLRenderTarget(width, height);
  const scene = new THREE.Scene();
  const mesh = new THREE.Mesh(undefined as THREE.BufferGeometry | undefined, material());
  scene.add(mesh);
  const camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0.01, 10);
  const middle = new THREE.Vector3();
  const clear = renderer.getClearAlpha();
  const color = renderer.getClearColor(new THREE.Color());

  renderer.setRenderTarget(target);
  renderer.setClearColor(0x000000, 0);
  renderer.clear();
  renderer.autoClear = false;
  for (const id of ITEM_IDS) {
    const { column, row } = PLACES[id], squares = span(id);
    const { geometry, size } = shapes[id];
    mesh.geometry = geometry;
    geometry.boundingBox!.getCenter(middle);
    // Long, flat things lie across the corner and are seen from higher up; with
    // two slots they lie along them.
    const long = size.x > size.y * 3, along = long && squares > 1;
    camera.position.set(along ? 0 : -0.45, long ? 1.6 : 0.55, along ? 0.9 : 1.25).normalize().multiplyScalar(3).add(middle);
    camera.up.set(along ? 0.12 : long ? 0.75 : 0, 1, 0);
    camera.lookAt(middle);
    camera.updateMatrixWorld();
    let left = Infinity, right = -Infinity, low = Infinity, high = -Infinity;
    const position = geometry.getAttribute("position");
    for (let k = 0; k < position.count; k++) {
      SPOT.fromBufferAttribute(position, k).applyMatrix4(camera.matrixWorldInverse);
      left = Math.min(left, SPOT.x);
      right = Math.max(right, SPOT.x);
      low = Math.min(low, SPOT.y);
      high = Math.max(high, SPOT.y);
    }
    const reach = (Math.max(high - low, (right - left) / squares) / 2) * 1.08, x = (left + right) / 2, y = (low + high) / 2;
    Object.assign(camera, { left: x - reach * squares, right: x + reach * squares, top: y + reach, bottom: y - reach });
    camera.updateProjectionMatrix();
    target.viewport.set(column * SIDE, (ROWS - 1 - row) * SIDE, SIDE * squares, SIDE);
    renderer.setRenderTarget(target);
    renderer.render(scene, camera);
  }
  renderer.autoClear = true;
  renderer.setClearColor(color, clear);
  renderer.setRenderTarget(null);

  const pixels = new Uint8Array(width * height * 4);
  await renderer.readRenderTargetPixelsAsync(target, 0, 0, width, height, pixels);
  target.dispose();
  mesh.material.dispose();
  const canvas = document.createElement("canvas");
  canvas.width = width;
  canvas.height = height;
  const image = new ImageData(width, height);
  const line = width * 4;
  for (let row = 0; row < height; row++) image.data.set(pixels.subarray(row * line, (row + 1) * line), (height - 1 - row) * line);
  const draw = canvas.getContext("2d")!;
  draw.putImageData(image, 0, 0);
  // The same drawing moved a little to every side, all in one colour, and under it.
  const plain = await createImageBitmap(canvas);
  for (let i = 0; i < 12; i++) draw.drawImage(plain, EDGE * Math.cos((i * Math.PI) / 6), EDGE * Math.sin((i * Math.PI) / 6));
  draw.globalCompositeOperation = "source-in";
  draw.fillStyle = PALE;
  draw.fillRect(0, 0, width, height);
  draw.globalCompositeOperation = "source-over";
  draw.drawImage(plain, 0, 0);
  plain.close();
  const blob = await new Promise<Blob | null>((done) => canvas.toBlob(done));
  if (!blob) return;
  const { style } = document.documentElement;
  style.setProperty("--icons", `url(${URL.createObjectURL(blob)})`);
  style.setProperty("--icons-size", `${COLUMNS * 100}% ${ROWS * 100}%`);
  style.setProperty("--icons-size-wide", `${COLUMNS * 50}% ${ROWS * 100}%`);
}

/** Where a thing is on the sheet, as a CSS background position. */
export function iconAt(id: ItemId): string {
  const { column, row } = PLACES[id];
  return `${(column / (COLUMNS - span(id))) * 100}% ${(row / (ROWS - 1)) * 100}%`;
}

const SPOT = new THREE.Vector3();

function material(): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    side: THREE.DoubleSide,
    vertexShader: /* glsl */ `
      attribute vec4 tint;
      varying vec3 vColor;
      varying vec3 vNormalSeen;
      void main() {
        vColor = tint.rgb;
        vNormalSeen = normalMatrix * normal;
        gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
      }
    `,
    fragmentShader: /* glsl */ `
      varying vec3 vColor;
      varying vec3 vNormalSeen;
      void main() {
        float key = max( 0.0, dot( normalize( gl_FrontFacing ? vNormalSeen : - vNormalSeen ), normalize( vec3( -0.4, 0.75, 0.7 ) ) ) );
        gl_FragColor = vec4( min( vec3( 1.0 ), vColor * ( 0.62 + 0.48 * key ) ), 1.0 );
      }
    `,
  });
}
