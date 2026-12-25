// What the engine draws from a few places, and what of it one can see: the case for occlusion
// culling (GAP: E-04), instancing (E-06) and streaming (E-15). It draws the whole campus itself, small
// and without light, and counts whose triangles are left in the picture; glass hides nothing.
// `node acceptance/visible.mjs [PACK]`. The engine's distances for stand-ins are not applied.
import fs from "node:fs";
import path from "node:path";

const pack = process.argv[2] ?? path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "../content/campus");
const read = (f) => JSON.parse(fs.readFileSync(path.join(pack, f), "utf8"));
const [world, modules] = [read("world.json"), read("modules.json").modules];

const meshes = {};
function mesh(name) {
  if (meshes[name]) return meshes[name];
  const file = fs.readFileSync(path.join(pack, modules[name].path));
  const end = 20 + file.readUInt32LE(12);
  const json = JSON.parse(file.subarray(20, end));
  const data = file.subarray(end + 8);
  const list = (i) => {
    const a = json.accessors[i], v = json.bufferViews[a.bufferView];
    const n = a.count * { SCALAR: 1, VEC3: 3 }[a.type];
    const at = data.byteOffset + (v.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const type = { 5121: Uint8Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array }[a.componentType];
    return new type(data.buffer.slice(at, at + n * type.BYTES_PER_ELEMENT));
  };
  const parts = json.meshes.flatMap((m) => m.primitives).map((p) => ({ xyz: list(p.attributes.POSITION), index: list(p.indices), clear: json.materials[p.material].alphaMode === "BLEND" }));
  const box = [[Infinity, Infinity, Infinity], [-Infinity, -Infinity, -Infinity]];
  for (const { xyz } of parts) for (let i = 0; i < xyz.length; i++) (box[0][i % 3] = Math.min(box[0][i % 3], xyz[i])), (box[1][i % 3] = Math.max(box[1][i % 3], xyz[i]));
  return (meshes[name] = { parts, box, triangles: parts.reduce((s, p) => s + p.index.length / 3, 0) });
}
const turned = ([x, y, z, w], [a, b, c]) => {
  const [u, v, t] = [2 * (y * c - z * b), 2 * (z * a - x * c), 2 * (x * b - y * a)];
  return [a + w * u + y * t - z * v, b + w * v + z * u - x * t, c + w * t + x * v - y * u];
};
const things = world.entities.flatMap((e) => {
  const name = e.components["render.static_mesh"]?.tags?.[0];
  if (!name) return [];
  const { position, rotation } = e.components["core.transform"];
  return [{ id: e.id, mesh: mesh(name), place: (p) => turned(rotation, p).map((v, k) => v + position[k]) }];
});

const [W, H] = [640, 360];
const [B, F2, F3] = [-32, 3.6, 7.2];
const views = [
  ["教室裡,從後面看黑板", [12.7, 1.6, -6.7], [5, 1.15, -2.8], 62],
  ["圖書室裡", [6.1, F2 + 1.6, B - 5.6], [11.9, F2 + 0.85, B - 2.2], 62],
  ["音樂室裡", [27.4, F3 + 1.6, B - 1.2], [32.9, F3 + 0.9, B - 4.2], 62],
  ["一樓走廊", [21.2, 1.55, -8.9], [4, 1.35, -8.75], 60],
  ["中庭看管理棟", [19, 2.2, -13.2], [10.4, 1.9, B + 1], 62],
  ["操場看整個校舍", [66, 7.5, 36], [28, 4.6, 0], 50],
];
const round = (n) => String(n).padStart(8);
console.log("view | entities drawn/seen | parts drawn/seen | triangles drawn/of what is seen");
for (const [name, eye, target, fov] of views) {
  const unit = (v) => v.map((q) => q / Math.hypot(...v));
  const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  const ahead = unit(target.map((v, k) => v - eye[k]));
  const right = unit(cross(ahead, [0, 1, 0]));
  const up = cross(right, ahead);
  const [ty, tx] = [Math.tan((fov * Math.PI) / 360), (Math.tan((fov * Math.PI) / 360) * W) / H];
  const seen = (p) => { const d = p.map((v, k) => v - eye[k]); return [dot(d, right), dot(d, up), dot(d, ahead)]; };
  const depth = new Float32Array(W * H).fill(Infinity), owner = new Int32Array(W * H).fill(-1);
  const drawn = [], glass = [], found = new Set();
  let id = 0;
  const parts = [];
  const raster = (part, t, mark) => {
    const v = [];
    for (let i = 0; i < part.xyz.length; i += 3) v.push(seen(t.place([part.xyz[i], part.xyz[i + 1], part.xyz[i + 2]])));
    for (let i = 0; i < part.index.length; i += 3) {
      let poly = [v[part.index[i]], v[part.index[i + 1]], v[part.index[i + 2]]];
      const near = 0.05;
      if (poly.some((p) => p[2] < near)) {
        const kept = [];
        poly.forEach((a, k) => {
          const b = poly[(k + 1) % 3];
          if (a[2] >= near) kept.push(a);
          if (a[2] >= near !== b[2] >= near) { const s = (near - a[2]) / (b[2] - a[2]); kept.push(a.map((q, j) => q + s * (b[j] - q))); }
        });
        poly = kept;
      }
      const s = poly.map(([x, y, z]) => [((x / z / tx + 1) * W) / 2, ((1 - y / z / ty) * H) / 2, 1 / z]);
      for (let k = 1; k + 1 < s.length; k++) {
        const [a, b, c] = [s[0], s[k], s[k + 1]];
        const area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]);
        if (!area) continue;
        const [x0, x1] = [Math.max(0, Math.ceil(Math.min(a[0], b[0], c[0]) - 0.5)), Math.min(W - 1, Math.floor(Math.max(a[0], b[0], c[0]) - 0.5))];
        const [y0, y1] = [Math.max(0, Math.ceil(Math.min(a[1], b[1], c[1]) - 0.5)), Math.min(H - 1, Math.floor(Math.max(a[1], b[1], c[1]) - 0.5))];
        for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
          const [px, py] = [x + 0.5, y + 0.5];
          const e0 = ((b[0] - px) * (c[1] - py) - (b[1] - py) * (c[0] - px)) / area;
          const e1 = ((c[0] - px) * (a[1] - py) - (c[1] - py) * (a[0] - px)) / area;
          if (e0 < 0 || e1 < 0 || e0 + e1 > 1) continue;
          mark(y * W + x, 1 / (e0 * a[2] + e1 * b[2] + (1 - e0 - e1) * c[2]));
        }
      }
    }
  };
  for (const t of things) {
    const [lo, hi] = t.mesh.box;
    const c = Array.from({ length: 8 }, (_, i) => seen(t.place([i & 1 ? hi[0] : lo[0], i & 2 ? hi[1] : lo[1], i & 4 ? hi[2] : lo[2]])));
    if ([(p) => p[2] < 0.05, (p) => p[0] > p[2] * tx, (p) => -p[0] > p[2] * tx, (p) => p[1] > p[2] * ty, (p) => -p[1] > p[2] * ty].some((out) => c.every(out))) continue;
    drawn.push(t);
    for (const part of t.mesh.parts) {
      const mine = id++;
      parts.push(t);
      if (part.clear) glass.push([part, t, mine]);
      else raster(part, t, (at, z) => { if (z < depth[at]) (depth[at] = z), (owner[at] = mine); });
    }
  }
  for (const i of owner) if (i >= 0) found.add(i);
  for (const [part, t, mine] of glass) raster(part, t, (at, z) => { if (z < depth[at]) found.add(mine); });
  const visible = new Set([...found].map((i) => parts[i]));
  const sum = (list) => [...list].reduce((s, t) => s + t.mesh.triangles, 0);
  console.log(`${round(drawn.length)} ${round(visible.size)} |${round(parts.length)} ${round(found.size)} |${round(sum(drawn))} ${round(sum(visible))} | ${name}`);
}
console.log(`${things.length} entities, ${things.reduce((s, t) => s + t.mesh.parts.length, 0)} parts, ${things.reduce((s, t) => s + t.mesh.triangles, 0)} triangles in all`);
