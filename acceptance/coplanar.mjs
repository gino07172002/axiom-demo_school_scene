// Finds surfaces that lie in one another and would flicker: pairs of triangles of the built campus
// that face the same way along an axis, are less than GAP apart, overlap, and have different
// materials. Pairs inside a solid do not count: nobody sees them. `node acceptance/coplanar.mjs [ROOT]`; exits with 1 when it finds any.
import fs from "node:fs";
import path from "node:path";

const repo = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "..");
const root = path.join(process.argv[2] ?? repo, "content", "campus");
const GAP = 0.0015; // m
const AREA = 0.0002; // m2, below this nobody sees it

function triangles(file) {
  const data = fs.readFileSync(file);
  const json = data.readUInt32LE(12);
  const gltf = JSON.parse(data.subarray(20, 20 + json));
  const bin = data.subarray(28 + json);
  const read = (index) => {
    const a = gltf.accessors[index];
    const view = gltf.bufferViews[a.bufferView];
    const at = (view.byteOffset ?? 0) + (a.byteOffset ?? 0);
    const n = a.count * { SCALAR: 1, VEC3: 3 }[a.type];
    const get = { 5121: ["readUInt8", 1], 5123: ["readUInt16LE", 2], 5125: ["readUInt32LE", 4], 5126: ["readFloatLE", 4] }[a.componentType];
    return Array.from({ length: n }, (_, i) => bin[get[0]](at + i * get[1]));
  };
  return gltf.meshes.flatMap((mesh) =>
    mesh.primitives.flatMap((p) => {
      const v = read(p.attributes.POSITION);
      const f = read(p.indices);
      const name = gltf.materials[p.material].name;
      const out = [];
      for (let i = 0; i < f.length; i += 3) out.push({ name, p: [0, 1, 2].map((k) => v.slice(f[i + k] * 3, f[i + k] * 3 + 3)) });
      return out;
    }),
  );
}

const sub = (a, b) => a.map((x, i) => x - b[i]);
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
function turn([x, y, z, w], v) {
  const t = cross([x, y, z], v).map((c) => 2 * c);
  const u = cross([x, y, z], t);
  return v.map((c, i) => c + w * t[i] + u[i]);
}
const area = (p) => Math.abs(p.reduce((s, a, i) => s + a[0] * p[(i + 1) % p.length][1] - a[1] * p[(i + 1) % p.length][0], 0)) / 2;
/** The part of polygon `p` inside triangle `q`. */
function clip(p, q) {
  const side = Math.sign((q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]));
  for (let i = 0; i < 3 && p.length; i++) {
    const [a, b] = [q[i], q[(i + 1) % 3]];
    const d = (c) => side * ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
    const next = [];
    p.forEach((c, k) => {
      const e = p[(k + 1) % p.length];
      const [dc, de] = [d(c), d(e)];
      if (dc >= 0) next.push(c);
      if (dc * de < 0) next.push([0, 1].map((m) => c[m] + ((e[m] - c[m]) * dc) / (dc - de)));
    });
    p = next;
  }
  return p;
}

const world = JSON.parse(fs.readFileSync(path.join(root, "world.json")));
const entities = Array.isArray(world.entities) ? world.entities : Object.entries(world.entities).map(([id, e]) => ({ id, ...e }));
const cache = new Map();
const mesh = (id) => {
  if (!cache.has(id)) cache.set(id, triangles(path.join(root, "mesh", id + ".glb")));
  return cache.get(id);
};
const planes = new Map();
let faces = 0;
for (const e of entities) {
  const id = e.components?.["render.static_mesh"]?.tags?.[0];
  if (!id) continue;
  const t = e.components["core.transform"];
  for (const { name, p } of mesh(id)) {
    const q = p.map((v) => turn(t.rotation ?? [0, 0, 0, 1], v).map((c, i) => c + t.position[i]));
    const n = cross(sub(q[1], q[0]), sub(q[2], q[0]));
    const size = Math.hypot(...n);
    const k = n.findIndex((c) => Math.abs(c) > 0.99999 * size);
    if (k < 0 || size === 0) continue;
    const flat = q.map((v) => v.filter((_, i) => i !== k));
    const lo = [0, 1].map((i) => Math.min(...flat.map((v) => v[i])));
    const hi = [0, 1].map((i) => Math.max(...flat.map((v) => v[i])));
    const key = `${"xyz"[k]}${n[k] > 0 ? "+" : "-"}`;
    if (!planes.has(key)) planes.set(key, []);
    planes.get(key).push({ mesh: id, name, d: q[0][k], flat, lo, hi, axis: k });
    faces++;
  }
}
/** Whether the point just in front of a surface is inside something: the next face along the
 * surface's normal then faces away. Where two walls touch, two faces are equally far: one is enough. */
function buried(sign, axis, at, c) {
  let best = { gap: Infinity, away: false };
  for (const side of ["+", "-"]) {
    for (const f of planes.get("xyz"[axis] + side) ?? []) {
      const gap = sign * (f.d - at);
      if (gap < 0.0016 || gap > best.gap + 1e-4 || [0, 1].some((m) => c[m] < f.lo[m] || c[m] > f.hi[m])) continue;
      const turns = [0, 1, 2].map((i) => {
        const [a, b] = [f.flat[i], f.flat[(i + 1) % 3]];
        return Math.sign((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0]));
      });
      if (turns.includes(1) && turns.includes(-1)) continue;
      const away = (side === "+") === sign > 0;
      best = { gap, away: away || (best.away && Math.abs(gap - best.gap) <= 1e-4) };
    }
  }
  return best.away;
}
const found = new Map();
let hidden = 0;
for (const [key, list] of planes) {
  list.sort((a, b) => a.d - b.d);
  for (let i = 0; i < list.length; i++) {
    const a = list[i];
    for (let j = i + 1; j < list.length && list[j].d - a.d < GAP; j++) {
      const b = list[j];
      // A stand-in for the distance is never drawn together with what it stands for.
      if (a.mesh !== b.mesh && a.mesh.replace(/\.far$/, "") === b.mesh.replace(/\.far$/, "")) continue;
      if (a.name === b.name || [0, 1].some((m) => a.hi[m] <= b.lo[m] || b.hi[m] <= a.lo[m])) continue;
      const shared = clip(a.flat, b.flat);
      const s = shared.length > 2 ? area(shared) : 0;
      if (s < AREA) continue;
      const c = [0, 1].map((m) => shared.reduce((t, v) => t + v[m], 0) / shared.length);
      if (buried(key[1] === "+" ? 1 : -1, a.axis, a.d, c)) {
        hidden++;
        continue;
      }
      const pair = [`${a.mesh}/${a.name}`, `${b.mesh}/${b.name}`].sort().join("  ~  ");
      const f = found.get(pair) ?? { count: 0, area: 0 };
      f.count++;
      f.area += s;
      c.splice(a.axis, 0, a.d);
      f.at ??= `${key} at ${c.map((v) => v.toFixed(3)).join(", ")}`;
      found.set(pair, f);
    }
  }
}
console.log(`${faces} axis-aligned triangles, ${found.size} visible pairs of surfaces in one another (${hidden} overlaps are inside solids)`);
for (const [pair, f] of [...found].sort((a, b) => b[1].area - a[1].area)) console.log(`${f.area.toFixed(3)} m2  ${pair}  (${f.at})`);
process.exit(found.size ? 1 : 0);
