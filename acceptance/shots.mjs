// Writes acceptance/shots-<time>.json for `school snapshot`: the fixed cameras of the visual
// acceptance (docs/ACCEPTANCE.md, B), and the view of whoever arrives in each kind of room.
// `node acceptance/shots.mjs [ROOT]`: ROOT is a changed school of acceptance/extend.ps1, of which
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
const cameras = root ? [fixed[0], plate, ...arrivals] : [...fixed, plate, ...roof, ...arrivals];
for (const time of ["morning", "night"]) {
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
