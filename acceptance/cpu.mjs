// What the processor does in a frame of the real window: `frame_ms_cpu` and the phases of
// `metrics.frame.last_slow` (kept by the engine for frames over 16 ms), read over one connection
// per sample, without starting a program for each as perf.ps1 does. About a minute.
//   node acceptance/cpu.mjs [EXE] [OUT.json]
// `render_present` holds the wait for the graphics card (`acquire`); `render` here is without it.
// Each view is measured without vsync, with the settings a player starts with, and without vsync
// at half the resolution: a time that stays the same there is not the graphics card's.
import { spawn } from "node:child_process";
import { mkdirSync, openSync, rmSync, writeFileSync } from "node:fs";
import { connect } from "node:net";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const exe = resolve(process.argv[2] ?? join(root, "target/debug/school.exe"));
const dir = join(root, "acceptance/out/perf");
const out = resolve(process.argv[3] ?? join(dir, "cpu.json"));
const port = 4873;
const SECONDS = 2.5;
const CORRIDOR = { at: [44, 0, -8.9], yaw: 270, pitch: 0 };
const VIEWS = [
  ["morning", "corridor", CORRIDOR, ["free", "player", "half"]],
  ["morning", "front", { at: [60, 0, 32], yaw: 315, pitch: 6 }, ["free", "player", "half"]],
  ["morning", "classroom", { at: [12.7, 0, -6.7], yaw: 243, pitch: -4 }, ["free"]],
  ["morning", "arena", { at: [78.2, 0, -16.4], yaw: 32, pitch: 4 }, ["free"]],
  ["morning", "pool", { at: [76.3, 1.3, 1.8], yaw: 122, pitch: -6 }, ["free", "half"]],
  ["morning", "avenue", { at: [-59.6, -0.16, -20.4], yaw: 88, pitch: 4 }, ["free", "half"]],
  ["night", "corridor", CORRIDOR, ["free", "player", "half"]],
];
const SETTINGS = {
  free: { "display.vsync": false, "display.render_scale": 1 },
  player: { "display.vsync": true, "display.render_scale": 1 },
  half: { "display.vsync": false, "display.render_scale": 0.5 },
};

const sleep = (ms) => new Promise((done) => setTimeout(done, ms));
const ask = (request) => new Promise((done, fail) => {
  const socket = connect(port, "127.0.0.1", () => socket.write(JSON.stringify(request) + "\n"));
  const parts = [];
  socket.setTimeout(10_000, () => socket.destroy(new Error("no answer in 10 s")));
  socket.on("data", (part) => parts.push(part)).on("error", fail).on("close", () => {
    try { done(JSON.parse(Buffer.concat(parts))); } catch (error) { fail(error); }
  });
});
const command = async (request) => {
  const answer = await ask({ op: "command", command: request });
  if (answer.ok === false) throw new Error(JSON.stringify(answer));
};
const school = (action, args) => command({ kind: "call", capability: "school", action, args });
const middle = (list) => [...list].sort((a, b) => a - b)[Math.floor(list.length / 2)];
const round = (value) => value === undefined ? undefined : Math.round(value * 10) / 10;

mkdirSync(dir, { recursive: true });
for (const end of ["", "-wal", "-shm"]) rmSync(join(dir, `cpu.sqlite${end}`), { force: true });
const log = openSync(join(dir, "cpu.log"), "w");
const game = spawn(exe, ["--db", join(dir, "cpu.sqlite"), "--pack", join(root, "content/campus"), "play", "--start", "--no-fps", "--port", `${port}`],
  { stdio: ["ignore", log, log], env: { ...process.env, AXIOM_PLAYER_NO_DIALOG: "1" } });
const gpu = [];
const meter = spawn("nvidia-smi", ["--query-gpu=clocks.gr,temperature.gpu,utilization.gpu", "--format=csv,noheader,nounits", "-lms", "250"]);
meter.stdout.on("data", (text) => gpu.push(...`${text}`.split("\n").map((line) => line.split(",").map(Number)).filter((row) => row.length === 3)));
try {
  let ready = false;
  for (let i = 0; i < 240 && !ready; i++) {
    await sleep(250);
    if (game.exitCode !== null) throw new Error("the game ended, see cpu.log");
    ready = await ask({ op: "observe" }).then((a) => a.observation?.metrics?.ready ?? a.observation?.ready, () => false);
  }
  if (!ready) throw new Error("the game was not ready in 60 s");
  // As when walking, but without the prompts, and a real mouse over the window cannot turn the view.
  await school("mode", { mode: "photo" });
  await school("quality", { level: "high" });
  const rows = [];
  let now;
  for (const [time, name, pose, settings] of VIEWS) {
    if (time !== now) {
      await school("time", { id: time, seconds: 0 });
      await sleep(6000); // The probes are baked again for the new light.
      now = time;
    }
    await school("place", pose);
    for (const setting of settings) {
      for (const [key, value] of Object.entries(SETTINGS[setting])) await command({ kind: "setting", key, value });
      await sleep(1000);
      gpu.length = 0;
      const cpu = [], slow = new Map(), begin = performance.now();
      let seen, first;
      while (performance.now() - begin < SECONDS * 1000) {
        const { observation } = await ask({ op: "observe" });
        seen = observation.metrics ? { ...observation, ...observation.metrics } : observation;
        first ??= [performance.now(), seen.frame?.frames];
        cpu.push(seen.frame_ms_cpu);
        if (seen.frame) slow.set(seen.frame.slow_frames, seen.frame.last_slow);
        await sleep(50);
      }
      const frames = seen.frame.frames - first[1];
      const slows = [...slow.values()].slice(1);
      const phase = (key) => round(middle(slows.map((s) => s.phases_ms[key] ?? 0)));
      const clocks = gpu.map((row) => row[0]);
      rows.push({
        time, view: name, setting, frame_ms: round((performance.now() - first[0]) / frames), frame_ms_cpu: round(middle(cpu)),
        slow: slows.length, total: round(middle(slows.map((s) => s.total_ms))),
        simulate: phase("simulate"), extract: phase("extract"),
        render: round(middle(slows.map((s) => s.phases_ms.render_present - s.phases_ms.render_present_acquire_wait))),
        acquire: phase("render_present_acquire_wait"), observation: phase("observation"),
        other: round(middle(slows.map((s) => s.phases_ms.writes_bridge + s.phases_ms.poll_reload_proposals + s.phases_ms.jobs_overlay_ui + s.phases_ms.actions_history_audio))),
        calls: seen.draw.calls, shadow_calls: seen.draw.shadow_calls, lamps: seen.lighting?.local_lights ?? 0, lamp_shadows: seen.local_shadows ?? 0,
        mhz: `${Math.min(...clocks)}-${Math.max(...clocks)}`, busy: round(middle(gpu.map((row) => row[2]))), celsius: Math.max(...gpu.map((row) => row[1])),
        present: seen.display.present_mode, bakes: seen.ibl?.pending_bakes, quality: seen.quality, size: seen.display.size, last_slow: slows.at(-1), observed: seen,
      });
    }
  }
  writeFileSync(out, JSON.stringify(rows, null, 1));
  console.table(rows.map(({ quality, size, last_slow, observed, lamp_shadows, ...row }) => ({ ...row, lamp_shadows: JSON.stringify(lamp_shadows) })));
  console.log(JSON.stringify(rows[0].quality), rows[0].size);
} finally {
  meter.kill();
  game.kill();
}
