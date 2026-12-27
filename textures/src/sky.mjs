// textures/sky.png, for site/shaders/sky.wgsl: large clouds in red, small ones in green, stars in blue. It
// repeats without a seam. The engine reads pictures as sRGB, so the numbers are written that way.
// `node textures/src/sky.mjs`
import fs from "node:fs";
import path from "node:path";
import zlib from "node:zlib";

const N = 1024;
let seed = 20;
const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;

/** Smooth noise with `cells` along each side. */
function noise(cells) {
  const g = Float32Array.from({ length: cells * cells }, random);
  const ease = (t) => t * t * t * (t * (t * 6 - 15) + 10);
  return (x, y) => {
    const [u, v] = [(x / N) * cells, (y / N) * cells];
    const [i, j] = [Math.floor(u), Math.floor(v)];
    const [a, b] = [ease(u - i), ease(v - j)];
    const at = (p, q) => g[(q % cells) * cells + (p % cells)];
    return (at(i, j) * (1 - a) + at(i + 1, j) * a) * (1 - b) + (at(i, j + 1) * (1 - a) + at(i + 1, j + 1) * a) * b;
  };
}
/** Several sizes on top of each other, stretched to 0..1. */
function layers(first, count, billow) {
  const all = Array.from({ length: count }, (_, k) => noise(first * 2 ** k));
  const out = new Float32Array(N * N);
  let [low, high] = [9, -9];
  for (let y = 0; y < N; y++)
    for (let x = 0; x < N; x++) {
      let sum = 0;
      all.forEach((f, k) => (sum += (billow ? 1 - Math.abs(2 * f(x, y) - 1) : f(x, y)) * 0.52 ** k));
      out[y * N + x] = sum;
      [low, high] = [Math.min(low, sum), Math.max(high, sum)];
    }
  return out.map((v) => (v - low) / (high - low));
}
const [large, small] = [layers(5, 6, false), layers(8, 6, true)];
const stars = new Float32Array(N * N);
for (let k = 0; k < 2600; k++) {
  const [x, y, r] = [random() * N, random() * N, 0.55 + 0.5 * random()];
  const bright = 0.12 + 0.88 * random() ** 7;
  for (let j = -3; j <= 3; j++)
    for (let i = -3; i <= 3; i++) {
      const [p, q] = [Math.floor(x) + i, Math.floor(y) + j];
      const v = bright * Math.exp(-((p + 0.5 - x) ** 2 + (q + 0.5 - y) ** 2) / (r * r));
      const at = ((q + N) % N) * N + ((p + N) % N);
      stars[at] = Math.max(stars[at], v);
    }
}
const srgb = (v) => Math.round(255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055));
const raw = Buffer.alloc(N * (N * 3 + 1));
for (let y = 0; y < N; y++)
  for (let x = 0; x < N; x++) [large, small, stars].forEach((c, k) => (raw[y * (N * 3 + 1) + 1 + 3 * x + k] = srgb(c[y * N + x])));
const chunk = (type, data) => {
  const body = Buffer.concat([Buffer.from(type), data]);
  const out = Buffer.alloc(body.length + 8);
  out.writeUInt32BE(data.length, 0);
  body.copy(out, 4);
  out.writeUInt32BE(zlib.crc32(body), body.length + 4);
  return out;
};
const head = Buffer.alloc(13);
head.writeUInt32BE(N, 0);
head.writeUInt32BE(N, 4);
head.set([8, 2, 0, 0, 0], 8);
const file = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..", "sky.png");
fs.writeFileSync(file, Buffer.concat([Buffer.from("\x89PNG\r\n\x1a\n", "latin1"), chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(raw, { level: 9 })), chunk("IEND", Buffer.alloc(0))]));
console.log("textures/sky.png", N, "x", N);
