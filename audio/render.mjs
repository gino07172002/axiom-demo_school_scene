// Renders the score that Gemini composed (through `agy -p`) and the foley to 22,050 Hz mono WAV,
// the engine's own format. `node audio/render.mjs [NAME...]`. To use another recording, put a
// WAV or OGG with the same name here and leave that name out of the rendering.
import fs from "node:fs";
import path from "node:path";

const dir = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const RATE = 22050;

function random(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function save(name, samples, peak) {
  let top = 1e-9;
  for (const s of samples) top = Math.max(top, Math.abs(s));
  const out = Buffer.alloc(44 + samples.length * 2);
  out.write("RIFF", 0);
  out.writeUInt32LE(36 + samples.length * 2, 4);
  out.write("WAVEfmt ", 8);
  out.writeUInt32LE(16, 16);
  out.writeUInt16LE(1, 20);
  out.writeUInt16LE(1, 22);
  out.writeUInt32LE(RATE, 24);
  out.writeUInt32LE(RATE * 2, 28);
  out.writeUInt16LE(2, 32);
  out.writeUInt16LE(16, 34);
  out.write("data", 36);
  out.writeUInt32LE(samples.length * 2, 40);
  samples.forEach((s, i) => out.writeInt16LE(Math.round((s / top) * peak * 32767), 44 + i * 2));
  fs.writeFileSync(path.join(dir, name), out);
  console.log(name, (samples.length / RATE).toFixed(2) + " s");
}

// One piano string group: stretched partials, two slightly detuned strings, a felt hammer thump.
function piano(out, start, note, velocity, held, noise) {
  const f0 = 440 * 2 ** ((note - 69) / 12);
  const inharmonic = 0.00018 * 2 ** ((note - 60) / 14);
  const loud = (velocity / 127) ** 1.6;
  const bright = 0.55 + 0.75 * (velocity / 127);
  const release = 0.16;
  const ring = Math.min(held + 1.2, 6);
  const length = Math.floor(ring * RATE);
  const partials = Math.min(14, Math.floor(9000 / f0));
  for (let k = 1; k <= partials; k++) {
    const f = f0 * k * Math.sqrt(1 + inharmonic * k * k);
    if (f > 9500) break;
    const strike = Math.abs(Math.sin(Math.PI * k * 0.121)) + 0.08;
    const amp = (loud * strike * Math.exp(-(k - 1) / (3.2 * bright))) / k ** 0.75;
    const fast = 1.1 + 0.32 * k + f / 1500;
    const slow = 0.22 + 0.06 * k + f / 6000;
    for (const [detune, weight] of [[-0.00022, 0.55], [0.00028, 0.45]]) {
      const w = (2 * Math.PI * f * (1 + detune)) / RATE;
      const c = 2 * Math.cos(w);
      let s0 = Math.sin(noise() * 6.283), s1 = Math.sin(Math.asin(s0) + w);
      for (let i = 0; i < length; i++) {
        const t = i / RATE;
        const attack = Math.min(1, t / 0.004);
        const damp = t > held ? Math.exp(-(t - held) / release) : 1;
        const env = attack * damp * (0.72 * Math.exp(-t * fast) + 0.28 * Math.exp(-t * slow));
        out[(start + i) % out.length] += s0 * env * amp * weight;
        const s2 = c * s1 - s0;
        s0 = s1;
        s1 = s2;
      }
    }
  }
  let low = 0;
  for (let i = 0; i < RATE * 0.05; i++) {
    low += (noise() * 2 - 1 - low) * 0.12;
    out[(start + i) % out.length] += low * loud * 0.25 * Math.exp(-i / (RATE * 0.009));
  }
}

// A small hall. The buffer is a circle, so its tail runs into the start and the loop has no seam.
function reverb(dry, wet) {
  const n = dry.length;
  const sum = new Float64Array(n);
  for (const [delay, gain] of [[1361, 0.79], [1481, 0.785], [1601, 0.78], [1733, 0.77], [1867, 0.76], [1999, 0.75]]) {
    const line = new Float64Array(delay);
    let damp = 0;
    for (let i = 0, at = 0; i < n * 2; i++) {
      const y = line[at];
      damp += (y - damp) * 0.42;
      line[at] = dry[i % n] + damp * gain;
      at = (at + 1) % delay;
      if (i >= n) sum[i - n] += y / 6;
    }
  }
  for (const delay of [223, 89]) {
    const line = new Float64Array(delay);
    for (let i = 0, at = 0; i < n * 2; i++) {
      const v = sum[i % n], held = line[at];
      const y = held - 0.6 * v;
      line[at] = v + 0.6 * y;
      at = (at + 1) % delay;
      if (i >= n) sum[i - n] = y;
    }
  }
  return dry.map((d, i) => d + sum[i] * wet);
}

const jobs = {
  after_class() {
    const score = JSON.parse(fs.readFileSync(path.join(dir, "score/after_class.json"), "utf8"));
    const beat = 60 / score.bpm;
    const total = score.bars * score.beats_per_bar * beat;
    const out = new Float64Array(Math.round(total * RATE));
    const r = random(11);
    const bars = new Map();
    for (const n of score.notes) {
      const bar = Math.floor(n.t / score.beats_per_bar);
      if (!bars.has(bar)) bars.set(bar, []);
      bars.get(bar).push(n);
    }
    for (const n of score.notes) {
      // The left hand's pedal holds a chord until its bar ends.
      const barEnd = (Math.floor(n.t / score.beats_per_bar) + 1) * score.beats_per_bar;
      const length = n.h === "L" ? Math.max(n.d, barEnd - n.t) : n.d * 1.04;
      const late = (r() - 0.35) * 0.012 + (n.h === "R" ? 0.008 : 0);
      const start = Math.max(0, Math.round((n.t * beat + late) * RATE));
      piano(out, start, n.n, n.v * (n.h === "L" ? 0.86 : 1), length * beat, r);
    }
    save("after_class.wav", reverb(out, 0.42), 0.8);
  },
  door_slide() {
    // Rollers on a rail, then the leaf meets the frame.
    const r = random(3), out = new Float64Array(Math.round(RATE * 1.0));
    let a = 0, b = 0;
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE, x = r() * 2 - 1;
      a += (x - a) * 0.22;
      b += (a - b) * 0.05;
      const run = Math.min(1, t / 0.05) * (t < 0.74 ? 1 : Math.exp(-(t - 0.74) / 0.02));
      const rattle = 0.65 + 0.35 * Math.sin(2 * Math.PI * 27 * t + 2 * Math.sin(9 * t));
      out[i] = (a - b) * run * rattle * 0.55;
      if (t > 0.75) {
        const u = t - 0.75;
        out[i] += (Math.sin(2 * Math.PI * 92 * u) * 0.9 + (a - b) * 1.6) * Math.exp(-u / 0.035);
      }
    }
    save("door_slide.wav", out, 0.7);
  },
  door_swing() {
    const r = random(5), out = new Float64Array(Math.round(RATE * 1.2));
    let low = 0;
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE;
      low += (r() * 2 - 1 - low) * 0.09;
      const latch = Math.exp(-t / 0.012) * (r() * 2 - 1) * 0.8 + Math.sin(2 * Math.PI * 640 * t) * Math.exp(-t / 0.03) * 0.4;
      const air = low * Math.sin(Math.min(1, t / 1.05) * Math.PI) * 0.9;
      const u = t - 1.0;
      const thud = u > 0 ? Math.sin(2 * Math.PI * 78 * u) * Math.exp(-u / 0.05) * 0.7 : 0;
      out[i] = latch + air + thud;
    }
    save("door_swing.wav", out, 0.6);
  },
  switch() {
    const r = random(7), out = new Float64Array(Math.round(RATE * 0.12));
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE;
      for (const [at, tone, gain] of [[0, 2300, 0.7], [0.028, 1500, 1]]) {
        const u = t - at;
        if (u > 0) out[i] += (Math.sin(2 * Math.PI * tone * u) * 0.5 + (r() * 2 - 1) * 0.6) * Math.exp(-u / 0.0045) * gain;
      }
    }
    save("switch.wav", out, 0.55);
  },
  shower() {
    // Many drops on tiles, two seconds of them that go on without a seam.
    const r = random(13), n = RATE * 2, out = new Float64Array(n);
    let low = 0, high = 0;
    for (let i = 0; i < n * 2; i++) {
      const x = r() * 2 - 1;
      low += (x - low) * 0.5;
      high += (low - high) * 0.08;
      const at = i % n, w = i < n ? i / n : 1 - (i - n) / n;
      out[at] += (low - high) * 0.5 * Math.sqrt(w);
    }
    for (let k = 0; k < 900; k++) {
      const start = Math.floor(r() * n), tone = 900 + r() * 2600, loud = 0.05 + 0.2 * r() * r();
      for (let i = 0; i < RATE * 0.012; i++) out[(start + i) % n] += Math.sin(2 * Math.PI * tone * i / RATE) * Math.exp(-i / (RATE * 0.0025)) * loud;
    }
    save("shower.wav", out, 0.5);
  },
  valve() {
    // The wheel squeaks through a third of a turn.
    const r = random(17), out = new Float64Array(Math.round(RATE * 0.55));
    let a = 0, phase = 0;
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE, on = Math.sin(Math.PI * Math.min(1, t / 0.5)) ** 0.7 || 0;
      a += (r() * 2 - 1 - a) * 0.3;
      phase += 2 * Math.PI * (560 + 160 * Math.sin(7 * t) + 30 * a) / RATE;
      out[i] = (Math.sin(phase) * 0.22 + Math.sin(phase * 2.02) * 0.1 + a * 0.35) * on * (0.6 + 0.4 * Math.sin(2 * Math.PI * 31 * t));
    }
    save("valve.wav", out, 0.35);
  },
  wade() {
    // A leg through water: a swell of noise, and bubbles behind it.
    const r = random(19), out = new Float64Array(Math.round(RATE * 0.75));
    let a = 0, b = 0;
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE;
      a += (r() * 2 - 1 - a) * 0.12;
      b += (a - b) * 0.012;
      out[i] = (a - b) * Math.exp(-(((t - 0.22) / 0.14) ** 2)) * 1.2;
    }
    for (let k = 0; k < 14; k++) {
      const start = Math.floor((0.12 + 0.42 * r()) * RATE), tone = 320 + 620 * r(), loud = 0.05 + 0.1 * r();
      for (let i = 0; i < RATE * 0.05 && start + i < out.length; i++) out[start + i] += Math.sin(2 * Math.PI * (tone + i * 0.12) * i / RATE) * Math.exp(-i / (RATE * 0.012)) * loud;
    }
    save("wade.wav", out, 0.5);
  },
  step() {
    const r = random(9), out = new Float64Array(Math.round(RATE * 0.22));
    let a = 0;
    for (let i = 0; i < out.length; i++) {
      const t = i / RATE;
      a += (r() * 2 - 1 - a) * 0.16;
      const toe = t > 0.07 ? Math.exp(-(t - 0.07) / 0.02) * 0.5 : 0;
      out[i] = a * (Math.exp(-t / 0.022) + toe) + Math.sin(2 * Math.PI * 105 * t) * Math.exp(-t / 0.03) * 0.35;
    }
    save("step.wav", out, 0.5);
  },
};

const wanted = process.argv.slice(2);
for (const name of wanted.length ? wanted : Object.keys(jobs)) {
  if (!jobs[name]) throw new Error("unknown sound " + name);
  jobs[name]();
}
