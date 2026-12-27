// Writes acceptance/shots-<set>.json for `school snapshot`, for what no single picture shows
// (docs/ACCEPTANCE.md A5-4, A8-1, A8-3):
//   change  two cameras while one time of day becomes another
//   rooms   both buildings at night with the lamps of every other room off
//   dark    rooms whose lamps are off: `-near` with all others on, `-none` with none on
import fs from "node:fs";
import path from "node:path";

const dir = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const world = JSON.parse(fs.readFileSync(path.join(dir, "../content/campus/world.json"), "utf8"));
const site = world.resources["school.site"];
// One switch for every group of lamps.
const switches = {};
for (const { id, components } of world.entities) {
  const action = components["school.interact"]?.action;
  if (action?.kind === "switch") switches[action.group] ??= id;
}
const call = (action, args) => ({ kind: "call", capability: "school", action, args });
const time = (id, seconds) => call("time", { id, seconds });
const photo = call("mode", { mode: "photo" });
const flip = (groups) => groups.filter((g) => switches[g]).map((g) => call("use", { id: switches[g] }));
const at = ([x, y, z], target, floor = 0) => {
  const [a, b, c] = target.map((v, k) => v - [x, y, z][k]);
  const deg = 180 / Math.PI;
  const inside = [0, -32].some((n) => z < n && z > n - 10);
  return call("place", { at: [x, inside ? 3.6 * Math.floor(y / 3.6) : floor, z], yaw: Math.atan2(a, -c) * deg, pitch: Math.atan2(b, Math.hypot(a, c)) * deg });
};
// The first one waits until the probes were baked again after the start (probes.rs, SETTLED).
const save = (name, [first, ...others], shots = [{ ...first, wait_frames: 400 }, ...others]) => fs.writeFileSync(path.join(dir, `shots-${name}.json`), JSON.stringify({ default_wait_frames: 40, default_fov: 60, shots }, null, 1) + "\n");

const FRONT = { eye: [66, 7.5, 36], target: [28, 4.6, 0], fov: 50 };
const ADMIN = { eye: [40, 1.6, -13.2], target: [22, 6.2, -32], fov: 64 };
const ROOM = { eye: [6.1, 1.6, -1.2], target: [13.0, 1.1, -5.2], fov: 62 };

const change = [];
for (const [place, camera] of Object.entries({ front: FRONT, room: ROOM })) {
  for (const [from, to] of [["morning", "noon"], ["evening", "night"], ["night", "morning"]]) {
    const name = (k) => `${place}-${from}-${to}-${k}`;
    change.push({ ...camera, name: name(0), commands: [photo, time(from, 0), at(camera.eye, camera.target)] });
    for (let k = 1; k <= 5; k++) change.push({ ...camera, name: name(k), commands: k > 1 ? [] : [time(to, 3)], wait_frames: 36 });
  }
}
save("change", change);

const rooms = site.lamps.map((g) => g.id).filter((id) => !id.endsWith("/corridor"));
const odd = rooms.filter((_, i) => i % 2);
save("rooms", [
  { ...FRONT, name: "front-all", commands: [photo, time("night", 0), at(FRONT.eye, FRONT.target)] },
  { ...ADMIN, name: "admin-all", commands: [at(ADMIN.eye, ADMIN.target)] },
  { ...FRONT, name: "front-odd", commands: [...flip(odd), at(FRONT.eye, FRONT.target)] },
  { ...ADMIN, name: "admin-odd", commands: [at(ADMIN.eye, ADMIN.target)] },
]);

const B = -32;
// Below, above and between others.
const inside = {
  "A-2F/2-2": { eye: [15.1, 5.2, -1.2], target: [22, 4.7, -5.2] },
  "B-2F/library": { eye: [6.1, 5.2, B - 5.6], target: [11.9, 4.45, B - 2.2] },
  "B-1F/staff": { eye: [28.5, 1.7, B - 6.7], target: [34.4, 0.85, B - 2.6] },
  // Seen from the deck; and the changing room behind it.
  "D/shower": { eye: [88, 2.9, 2.2], target: [75.6, 2.3, 12.5], floor: 1.3 },
  "D/men": { eye: [71.6, 2.9, 12.3], target: [68.2, 2.0, 7.2], floor: 1.3 },
  // Between the hall and another club.
  "C/club-1": { eye: [75.5, 1.6, -29.0], target: [71.2, 0.9, -33.2] },
};
const dark = [];
const all = site.lamps.map((g) => g.id);
for (const [id, { floor, ...camera }] of Object.entries(inside)) {
  const name = id.split("/")[1];
  dark.push({ ...camera, fov: 64, name: `${name}-near`, commands: [photo, time("noon", 0), time("night", 0), ...flip([id]), at(camera.eye, camera.target, floor)] });
  dark.push({ ...camera, fov: 64, name: `${name}-none`, commands: flip(all.filter((g) => g !== id)) });
}
save("dark", dark);
