// Writes acceptance/shots-<time>.json for `school snapshot`: the fixed cameras of the visual
// acceptance (docs/ACCEPTANCE.md, B), and the view of whoever arrives in each kind of room.
// `node acceptance/shots.mjs [ROOT]`. The environment variable SHOTS, beginnings of names with commas
// between them, leaves the others out. ROOT is a changed school of acceptance/extend.ps1, of which
// only the front and the rooms are taken; its files are written there.
import fs from "node:fs";
import path from "node:path";

const dir = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const root = process.argv[2];
const fixed = [
  { name: "facade-south", eye: [31, 4.2, 22], target: [10, 3.4, 0], fov: 48 },
  { name: "yard-north", eye: [-5, 2.6, -25], target: [10, 3.2, -10], fov: 52 },
  { name: "exit-near", eye: [3.6, 1.55, -14.6], target: [2.1, 1.5, -10], fov: 58 },
  { name: "corridor-1f", eye: [21.2, 1.55, -8.9], target: [4, 1.35, -8.75], fov: 60 },
  { name: "classroom-back", eye: [12.7, 1.6, -6.7], target: [5.0, 1.15, -2.8], fov: 62 },
  { name: "classroom-front", eye: [6.1, 1.6, -1.2], target: [13.0, 1.1, -5.2], fov: 62 },
  { name: "classroom-window", eye: [6.4, 1.55, -6.6], target: [11.5, 1.15, -0.6], fov: 62 },
  { name: "locker-near", eye: [11.2, 1.45, -4.9], target: [13.4, 1.0, -4.1], fov: 58 },
  { name: "board-near", eye: [7.6, 1.5, -4.2], target: [4.6, 1.45, -3.4], fov: 58 },
  { name: "desk-near", eye: [7.0, 1.2, -1.2], target: [8.0, 0.62, -2.2], fov: 52 },
  { name: "door-near", eye: [5.2, 1.55, -9.4], target: [5.6, 1.25, -7.5], fov: 62 },
  { name: "stairs-up", eye: [1.2, 1.55, -8.4], target: [2.3, 1.75, -2.0], fov: 66 },
  { name: "stairs-down", eye: [3.4, 5.15, -6.6], target: [1.6, 2.4, -1.0], fov: 66 },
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
  { name: "roof-door", eye: [12, 8.9, -9.2], target: [3.4, 8.6, -6.5], fov: 58, feet: [12, 7.26, -9.2] },
  { name: "facade-roof", eye: [-9, 11.5, -19], target: [5, 7.2, -5], fov: 50 },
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
const cameras = (root ? [fixed[0], plate, ...arrivals] : [...fixed, plate, ...roof, ...arrivals, ...(only?.includes("random") ? random : [])]).filter((c) => !only || only.some((o) => c.name.startsWith(o)));
if (!cameras.length) throw new Error("no such camera");
for (const time of ["morning", "noon", "evening", "night"]) {
  const setup = [
    { kind: "call", capability: "school", action: "mode", args: { mode: "photo" } },
    { kind: "call", capability: "school", action: "time", args: { id: time, seconds: 0 } },
  ];
  // The lamps that shine depend on where the player stands: put them where the camera is.
  const shots = cameras.map((c, i) => {
    const storey = c.eye[1] > 3.6 && c.eye[2] < 0 && c.eye[2] > -10 ? 3.6 : 0;
    const { feet, ...camera } = c;
    const place = { at: feet ?? [c.eye[0], storey, c.eye[2]], yaw: 0 };
    return { ...camera, name: `${time}-${c.name}`, commands: [...(i ? [] : setup), { kind: "call", capability: "school", action: "place", args: place }] };
  });
  fs.writeFileSync(path.join(root ?? dir, `shots-${time}.json`), JSON.stringify({ default_wait_frames: 24, default_fov: 60, shots }, null, 1) + "\n");
}
