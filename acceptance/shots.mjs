// Writes acceptance/shots-<time>.json for `school snapshot`: the fixed cameras of the visual
// acceptance (docs/ACCEPTANCE.md, B), and the view of whoever arrives in each kind of room.
// `node acceptance/shots.mjs [ROOT]`. The environment variable SHOTS, beginnings of names with commas
// between them, leaves the others out. ROOT is a changed school of acceptance/extend.ps1, of which
// only the front and the rooms are taken; its files are written there.
import fs from "node:fs";
import path from "node:path";

const dir = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const root = process.argv[2];
// Where some rooms begin; the storeys are 3.6 m high.
const [MEN, WOMEN, SMALL, F2, F3, RF] = [22.5, 27, 49.5, 3.6, 7.2, 10.86];
// Building B stands 32 m further north.
const B = -32;
const [HALL, OFFICE, HEAD, STAFF, SICK, WIDE] = [4.5, 18, 22.5, 27, 40.5, 49.5];
// A view from inside a room of its upper floors, in the room's own metres.
const upper = (name, floor, x, eye, target, fov) => ({ name, eye: [x + eye[0], floor + eye[1], B + eye[2]], target: [x + target[0], floor + target[1], B + target[2]], fov });
// The gymnasium, in its own metres east and north; `floor` is what one stands on there.
const gym = (name, [x, h, y], [tx, th, ty], fov, floor = 0) => ({ name: "gym-" + name, eye: [70 + x, h, -7 - y], target: [70 + tx, th, -7 - ty], fov, floor });
// The swimming pool, in the same way; most of it stands on its deck.
const swim = (name, [x, h, y], [tx, th, ty], fov, floor = 1.3) => ({ name: "pool-" + name, eye: [67 + x, h, 20 - y], target: [67 + tx, th, 20 - ty], fov, floor });
// Outdoors, in the metres of the campus, east and north; and the clubhouse in its own.
const out = (name, [x, h, y], [tx, th, ty], fov, floor = -0.16) => ({ name: "out-" + name, eye: [x, h, -y], target: [tx, th, -ty], fov, floor });
const clubs = (name, [x, h, y], [tx, th, ty], fov, floor = 0) => ({ name: "clubs-" + name, eye: [x - 60, h, 17 - y], target: [tx - 60, th, 17 - ty], fov, floor });
const fixed = [
  { name: "facade-south", eye: [66, 7.5, 36], target: [28, 4.6, 0], fov: 50 },
  { name: "facade-near", eye: [15, 1.6, 15], target: [7, 6.6, 0], fov: 64 },
  { name: "yard-north", eye: [-9, 2.6, -29], target: [16, 5.2, -10], fov: 56 },
  { name: "exit-near", eye: [3.6, 1.55, -14.6], target: [2.1, 1.5, -10], fov: 58 },
  { name: "corridor-1f", eye: [21.2, 1.55, -8.9], target: [4, 1.35, -8.75], fov: 60 },
  { name: "corridor-2f", eye: [35.5, 5.15, -8.6], target: [18, 4.8, -8.9], fov: 60 },
  { name: "basin-near", eye: [17.2, 1.5, -8.2], target: [20.2, 0.75, -9.8], fov: 60 },
  { name: "hydrant-near", eye: [37.8, 1.5, -8.0], target: [39.6, 1.0, -10], fov: 58 },
  { name: "classroom-back", eye: [12.7, 1.6, -6.7], target: [5.0, 1.15, -2.8], fov: 62 },
  { name: "classroom-front", eye: [6.1, 1.6, -1.2], target: [13.0, 1.1, -5.2], fov: 62 },
  { name: "classroom-window", eye: [6.4, 1.55, -6.6], target: [11.5, 1.15, -0.6], fov: 62 },
  { name: "locker-near", eye: [11.2, 1.45, -4.9], target: [13.4, 1.0, -4.1], fov: 58 },
  { name: "board-near", eye: [7.6, 1.5, -4.2], target: [4.6, 1.45, -3.4], fov: 58 },
  { name: "desk-near", eye: [7.0, 1.2, -1.2], target: [8.0, 0.62, -2.2], fov: 52 },
  { name: "door-near", eye: [5.2, 1.55, -9.4], target: [5.6, 1.25, -7.5], fov: 62 },
  { name: "stairs-up", eye: [1.2, 1.55, -8.4], target: [2.3, 1.75, -2.0], fov: 66 },
  { name: "stairs-down", eye: [3.4, 5.15, -6.6], target: [1.6, 2.4, -1.0], fov: 66 },
  { name: "men-near", eye: [MEN + 2.6, 1.55, -5.0], target: [MEN + 0.6, 0.85, -2.2], fov: 62 },
  { name: "women-basins", eye: [WOMEN + 1.9, 1.55, -4.7], target: [WOMEN + 3.3, 1.15, -7.3], fov: 62 },
  { name: "store-window", eye: [SMALL + 2.3, 1.6, -1.1], target: [SMALL + 2.9, 0.95, -6.0], fov: 64 },
  { name: "council-board", eye: [SMALL + 3.4, F3 + 1.55, -5.6], target: [SMALL + 0.6, F3 + 1.05, -2.4], fov: 62 },
  { name: "court", eye: [19.0, 2.2, -13.2], target: [10.4, 1.9, B + 1], fov: 62 },
  { name: "entrance-front", eye: [HALL + 8.6, 1.6, B + 8.4], target: [HALL + 6.2, 1.7, B], fov: 60 },
  { name: "entrance-lockers", eye: [HALL + 5.3, 1.6, B - 0.7], target: [HALL + 9.8, 0.95, B - 5.0], fov: 64 },
  { name: "entrance-hall", eye: [HALL + 0.9, 1.6, B - 9.2], target: [HALL + 10.5, 1.15, B - 5.0], fov: 62 },
  { name: "office-near", eye: [OFFICE + 1.1, 1.6, B - 5.9], target: [OFFICE + 2.7, 0.9, B - 1.6], fov: 64 },
  { name: "office-counter", eye: [OFFICE + 1.2, 1.55, B - 9.5], target: [OFFICE + 3.2, 1.35, B - 7.4], fov: 60 },
  { name: "principal-desk", eye: [HEAD + 1.15, 1.6, B - 6.2], target: [HEAD + 2.6, 0.85, B - 1.6], fov: 64 },
  { name: "principal-sofa", eye: [HEAD + 3.5, 1.6, B - 2.6], target: [HEAD + 1.4, 0.8, B - 5.2], fov: 66 },
  { name: "staff-desks", eye: [STAFF + 1.5, 1.7, B - 6.7], target: [STAFF + 7.4, 0.85, B - 2.6], fov: 62 },
  { name: "staff-board", eye: [STAFF + 4.7, 1.6, B - 5.6], target: [STAFF + 0.1, 1.35, B - 2.9], fov: 62 },
  { name: "staff-near", eye: [STAFF + 7.85, 1.5, B - 4.6], target: [STAFF + 6.4, 0.85, B - 2.9], fov: 60 },
  { name: "health-beds", eye: [SICK + 3.6, 1.6, B - 6.3], target: [SICK + 7.8, 0.75, B - 2.6], fov: 62 },
  { name: "health-desk", eye: [SICK + 4.9, 1.6, B - 5.4], target: [SICK + 0.9, 0.95, B - 1.9], fov: 64 },
  { name: "wide-toilet", eye: [WIDE + 0.62, 1.6, B - 7.1], target: [WIDE + 1.9, 0.6, B - 4.9], fov: 70 },
  { name: "wide-kitchen", eye: [WIDE + 3.2, 1.6, B - 7.0], target: [WIDE + 3.95, 0.9, B - 2.4], fov: 64 },
  { name: "admin-facade", eye: [40, 1.6, -13.2], target: [22, 6.2, B], fov: 64 },
  { name: "admin-corridor", eye: [20.5, F2 + 1.55, B - 8.9], target: [4, F2 + 1.35, B - 8.75], fov: 60 },
  upper("library-tables", F2, 4.5, [1.6, 1.6, -5.6], [7.4, 0.85, -2.2], 62),
  upper("library-stacks", F2, 4.5, [7.5, 1.6, -5.9], [10.6, 1.1, -2.4], 62),
  upper("library-counter", F2, 4.5, [5.2, 1.6, -4.7], [2.9, 0.95, -6.6], 62),
  upper("radio-desk", F2, 18, [2.9, 1.6, -6.2], [1.4, 0.95, -3.2], 64),
  upper("radio-studio", F2, 18, [3.9, 1.6, -2.9], [1.5, 0.85, -1.6], 66),
  upper("kitchen-islands", F2, 31.5, [3.0, 1.65, -6.4], [8.2, 0.7, -2.4], 62),
  upper("kitchen-china", F2, 31.5, [11.1, 1.6, -5.9], [13.2, 1.0, -2.2], 62),
  upper("kitchen-near", F2, 31.5, [6.0, 1.5, -3.1], [4.7, 0.8, -4.7], 60),
  upper("computer-rows", F2, 45, [8.3, 1.6, -5.9], [1.2, 1.0, -2.6], 62),
  upper("computer-near", F2, 45, [5.3, 1.45, -3.1], [4.3, 0.85, -1.4], 60),
  upper("science-benches", F3, 4.5, [2.8, 1.65, -6.4], [8.4, 0.75, -2.2], 62),
  upper("science-near", F3, 4.5, [3.1, 1.45, -3.2], [4.4, 0.8, -1.6], 60),
  upper("science-fume", F3, 4.5, [10.9, 1.6, -5.9], [13.2, 1.05, -3.2], 62),
  upper("prep-bench", F3, 18, [1.3, 1.6, -5.9], [2.8, 0.95, -1.6], 64),
  upper("prep-bones", F3, 18, [2.9, 1.55, -2.0], [4.0, 1.15, -4.4], 62),
  upper("music-piano", F3, 22.5, [5.7, 1.6, -5.8], [2.2, 0.95, -4.2], 62),
  upper("music-choir", F3, 22.5, [4.9, 1.6, -1.2], [10.4, 0.9, -4.2], 62),
  upper("music-wall", F3, 22.5, [6.4, 1.6, -3.4], [4.4, 1.7, -7.4], 60),
  upper("instruments-shelf", F3, 36, [1.4, 1.6, -4.4], [3.6, 1.0, -1.6], 64),
  upper("instruments-basses", F3, 36, [2.7, 1.6, -3.9], [0.6, 0.9, -1.4], 64),
  upper("film-screen", F3, 40.5, [9.0, 1.6, -3.5], [0.4, 1.5, -3.5], 60),
  upper("film-seats", F3, 40.5, [2.6, 1.6, -1.2], [8.4, 0.6, -4.2], 62),
  gym("outside", [-14, 2.0, -14], [14, 4.4, 8], 60, -0.16),
  gym("north", [-7.5, 1.7, 9.5], [3.5, 4.2, 32], 68, -0.16),
  gym("court", [8.2, 1.6, 9.4], [19.5, 2.4, 34], 66),
  gym("south", [27, 1.6, 37.5], [14, 2.4, 9], 66),
  gym("gallery", [31.2, 5.2, 11], [13, 1.4, 33], 66, 3.6),
  gym("hoop", [16.5, 1.6, 15.5], [19.4, 3.6, 9], 60),
  gym("carts", [13.2, 1.55, 11.4], [16.4, 0.7, 7.6], 60),
  gym("stage", [14.6, 1.6, 31.0], [19.6, 3.2, 42], 62),
  gym("wing", [9.4, 2.55, 44.6], [6.6, 1.5, 40.3], 66, 1),
  gym("speech", [19, 2.6, 44], [19, 2.4, 20], 66, 1),
  gym("hall", [0.7, 1.6, 6.9], [8.6, 1.0, 3.2], 66),
  gym("trophies", [5.6, 1.5, 4.9], [4.9, 1.35, 7.2], 56),
  gym("stairs", [11.3, 1.55, 8.6], [12.9, 2.0, 2.2], 66),
  gym("store", [17.9, 1.6, 7.0], [23.4, 0.8, 1.4], 66),
  gym("store-east", [30.6, 1.6, 5.8], [23.5, 0.8, 1.6], 66),
  gym("men", [5.2, 1.6, 13.9], [1.6, 0.9, 9.0], 68),
  gym("women", [5.2, 1.6, 20.9], [1.6, 0.9, 16.0], 68),
  gym("club", [5.5, 1.6, 22.0], [1.2, 0.9, 26.2], 68),
  gym("lobby", [0.6, 1.6, 38.6], [4.8, 0.9, 34.2], 68),
  gym("way", [-14.6, 1.6, 5.9], [0, 1.4, 5.9], 62),
  gym("annex", [-4.5, 1.6, 14], [0, 1.7, 30], 66, -0.16),
  gym("east", [38.5, 1.6, -3], [32, 4.4, 22], 66, -0.16),
  swim("deck", [9.3, 2.95, 18.2], [27, 1.1, 7], 62),
  swim("far", [39.2, 2.9, 1.0], [15, 1.1, 11], 62),
  swim("surface", [20, 2.75, 2.2], [25, 1.15, 9], 60),
  swim("low", [11.4, 1.75, 9.2], [30, 1.2, 10], 60),
  swim("wade", [25, 1.55, 8.5], [10, 1.9, 11], 64, 0),
  swim("blocks", [34.4, 2.85, 1.7], [37.6, 1.5, 6.5], 60),
  swim("chair", [20.5, 2.9, 4.6], [24.5, 2.3, 0.6], 62),
  swim("canvas", [15.6, 2.9, 16.3], [21.5, 1.9, 19.2], 62),
  swim("house", [21, 2.9, 17.8], [8.6, 2.3, 7.5], 62),
  swim("showers", [8.3, 2.9, 19.0], [5.6, 2.3, 9.5], 68),
  swim("men", [4.6, 2.9, 7.7], [1.2, 2.0, 12.8], 70),
  swim("women", [4.5, 2.9, 19.5], [1.2, 2.0, 14.2], 70),
  swim("plant", [7.0, 1.65, 0.9], [2.0, 1.1, 5.2], 70, 0),
  swim("plant-east", [0.7, 1.65, 2.5], [7.6, 0.9, 5.0], 70, 0),
  swim("landing", [-4.6, 1.5, 24.5], [0.2, 2.2, 15], 62, -0.16),
  swim("way-in", [6.2, 1.5, 26.8], [10.2, 2.0, 19], 66, -0.16),
  swim("field", [30, 2.2, -16], [14, 2.6, 4], 62, -0.16),
  swim("above", [42, 14, -14], [18, 1, 11], 58, -0.16),
  out("avenue", [-59.6, 1.5, 20.4], [-30, 2.6, 21.4], 64),
  out("gate", [-41, 1.5, 21.8], [-62, 1.7, 21], 58),
  out("street", [-69.4, 1.7, 12], [-60.5, 2.0, 23], 64),
  out("bikes", [-12.8, 1.5, 34.2], [-26, 0.7, 36.4], 62),
  out("yard", [60, 5.0, -31], [2, 0, -64], 58),
  out("yard-back", [-22, 1.5, -78], [26, 4.6, -10], 60),
  out("podium", [32, 1.5, -21], [25, 1.7, -8], 58),
  out("fountain", [-1.5, 1.5, -13], [6, 0.8, -8], 60),
  out("tennis", [69.4, 2.2, -27.4], [86, 0.4, -45], 62),
  out("hoops", [-43, 1.6, -54.4], [-52, 2.0, -32], 62),
  out("diamond", [74, 1.6, -78], [92, 1.2, -96], 62),
  out("bars", [-46, 1.5, -72], [-55, 0.7, -81], 62),
  out("trees", [-52, 1.5, -100], [-20, 2.6, -106], 62),
  out("above", [-78, 38, -84], [6, 0, -8], 56),
  clubs("front", [23.5, 1.5, -9.5], [8, 2.5, 2], 62, -0.16),
  clubs("stairs", [23.2, 1.5, 9], [18.4, 2.0, 2.2], 62, -0.16),
  clubs("gallery", [20.8, 4.4, 0.9], [3, 4.1, 1.3], 62, 2.9),
  clubs("field", [0.7, 1.55, 2.4], [3.4, 0.8, 6.2], 72),
  clubs("track", [5.2, 1.55, 2.4], [8.0, 0.8, 6.2], 72),
  clubs("band", [0.8, 4.45, 2.5], [2.9, 3.5, 5.9], 72, 2.9),
  clubs("study", [5.2, 4.45, 2.4], [8.0, 3.7, 6.2], 72, 2.9),
];
const doors = [
  { ...swim("shower-on", [8.1, 2.85, 12.4], [5.4, 2.1, 8.4], 66), use: "D/shower/shower-a" },
  { name: "cubicle-near", eye: [WOMEN + 2.05, 1.55, -2.62], target: [WOMEN + 3.9, 0.55, -2.36], fov: 62, use: "A-1F/wc-women/cubicle-e3" },
];
const report = JSON.parse(fs.readFileSync(path.join(root ?? path.join(dir, ".."), "content/campus/report.json"), "utf8"));
const arrivals = report.views.map(({ kind, at: { at, yaw, pitch } }) => {
  const [y, p] = [(yaw * Math.PI) / 180, ((pitch ?? 0) * Math.PI) / 180];
  const eye = [at[0], at[1] + 1.54, at[2]];
  const ahead = [Math.sin(y) * Math.cos(p), Math.sin(p), -Math.cos(y) * Math.cos(p)];
  return { name: "arrive-" + kind, eye, target: eye.map((v, i) => v + 5 * ahead[i]), fov: 66, feet: at };
});
const plate = { name: "plate-2f", eye: [7.6, 5.2, -9.5], target: [4.8, 5.85, -7.7], fov: 50 };
const roof = [
  { name: "roof-door", eye: [9.4, RF + 1.6, -9.2], target: [3.4, RF + 1.25, -7.6], fov: 60 },
  { name: "roof-tank", eye: [29.5, RF + 1.6, -9.0], target: [36, RF + 1.0, -5.6], fov: 60 },
  { name: "roof-fence", eye: [27, RF + 1.6, -3.4], target: [21, RF + 1.0, 4], fov: 62 },
  { name: "facade-roof", eye: [-15, 19, -27], target: [15, 10.5, -5], fov: 50 },
];
const only = process.env.SHOTS?.split(",");
// SHOTS=random: 24 places nobody chose, 16 in a classroom and 8 outside, for acceptance/differ.py.
let seed = 5;
const any = (low, high) => low + (high - low) * ((seed = (seed * 16807) % 2147483647) / 2147483647);
const random = Array.from({ length: 24 }, (_, i) => {
  const inside = i < 16;
  const eye = inside ? [any(4.8, 13), any(0.95, 2.1), any(-7.2, -0.4)] : [any(-60, 80), 1.55, any(8, 80)];
  const [turn, dip] = [any(0, 2 * Math.PI), any(-0.7, inside ? 0.4 : 0.1)];
  const ahead = [Math.sin(turn) * Math.cos(dip), Math.sin(dip), Math.cos(turn) * Math.cos(dip)];
  return { name: `random-${String(i).padStart(2, "0")}`, eye, target: eye.map((v, k) => v + 3 * ahead[k]), fov: 66 };
});
const cameras = (root ? [fixed[0], plate, ...arrivals] : [...fixed, plate, ...roof, ...arrivals, ...doors, ...(only?.includes("random") ? random : [])]).filter((c) => !only || only.some((o) => c.name.startsWith(o)));
if (!cameras.length) throw new Error("no such camera");
for (const time of ["morning", "noon", "evening", "night"]) {
  const setup = [
    { kind: "call", capability: "school", action: "mode", args: { mode: "photo" } },
    { kind: "call", capability: "school", action: "time", args: { id: time, seconds: 0 } },
  ];
  // The lamps that shine depend on where the player stands: put them where the camera is.
  const shots = cameras.map((c, i) => {
    const inside = [0, B].some((z) => c.eye[2] < z && c.eye[2] > z - 10);
    const storey = !inside ? 0 : c.eye[1] > RF ? RF : 3.6 * Math.floor(c.eye[1] / 3.6);
    const { feet, use, floor, ...camera } = c;
    // The player looks there too: that decides which probes are baked first.
    const [x, y, z] = c.target.map((v, k) => v - c.eye[k]);
    const degrees = (rad) => (rad * 180) / Math.PI;
    const place = { at: feet ?? [c.eye[0], floor ?? storey, c.eye[2]], yaw: degrees(Math.atan2(x, -z)), pitch: degrees(Math.atan2(y, Math.hypot(x, z))) };
    const call = (action, args) => ({ kind: "call", capability: "school", action, args });
    const commands = [...(i ? [] : setup), call("place", place), ...(use ? [call("use", { id: use })] : [])];
    // The first waits until the probes were baked again after the start (probes.rs, SETTLED), one
    // with something to use until that has moved.
    const frames = i ? use && 120 : 400;
    return { ...camera, name: `${time}-${c.name}`, commands, ...(frames ? { wait: "frames", wait_frames: frames } : {}) };
  });
  fs.writeFileSync(path.join(root ?? dir, `shots-${time}.json`), JSON.stringify({ wait: "settled", default_wait_frames: 90, default_fov: 60, shots }, null, 1) + "\n");
}
