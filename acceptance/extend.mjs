// Is the school as easy to change as it should be (docs/ACCEPTANCE.md, A1)? Every case is a copy of
// the descriptions with a change: some must build and can then be walked through, the others must
// be refused with the file, the field and the reason. `node acceptance/extend.mjs [case...]` prepares
// and checks the refusals; acceptance/extend.ps1 does all of it.
import fs from "node:fs";
import path from "node:path";
import { spawnSync } from "node:child_process";
import { Walk, climb, lamps } from "./walk.mjs";

const here = path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1"));
const root = path.join(here, "..");
const out = path.join(here, "out", "extend");
const tool = path.join(root, "target", "debug", "school-build.exe");

const edit = (dir, file, change) => {
  const at = path.join(dir, file);
  const value = fs.existsSync(at) ? JSON.parse(fs.readFileSync(at, "utf8")) : {};
  fs.writeFileSync(at, JSON.stringify(change(value) ?? value, null, 2));
};
/** Another storey on top like the second one. */
const storey = (dir, n) => JSON.parse(fs.readFileSync(path.join(dir, "site/floors/a-2f.json"), "utf8").replaceAll("A-2F", `A-${n}F`).replaceAll("2階", `${n}階`).replace(/"2-(\d)"/g, `"${n}-$1"`));
const high = (storeys) => (dir) => {
  for (let n = 4; n <= storeys; n++) edit(dir, `site/floors/a-${n}f.json`, () => storey(dir, n));
  edit(dir, "site/buildings/a.json", (b) => void (b.floors = Array.from({ length: storeys }, (_, i) => `a-${i + 1}f`)));
  // The tour must not stop where there is nothing any more.
  edit(dir, "site/presentation.json", (p) => void (p.tour = p.tour.filter((stop) => !stop.room || Number(stop.room[2]) <= storeys)));
};
const annex = (at, yaw) => (dir) => {
  edit(dir, "site/floors/x-1f.json", () => ({ ...JSON.parse(fs.readFileSync(path.join(dir, "site/floors/a-1f.json"))), id: "X-1F", name: "別館 1階" }));
  edit(dir, "site/buildings/x.json", () => ({ id: "X", floors: ["x-1f"] }));
  edit(dir, "site/campus.json", (c) => void c.buildings.push({ file: "x", at, yaw }));
};

const good = {
  // A1-1: one word in one file.
  art: {
    change: (dir) => edit(dir, "site/floors/a-2f.json", (f) => void (f.bays[1].room = "art")),
    walk: () =>
      new Walk()
        .call("go", { id: "A-2F/2-1" })
        .wait(10)
        .check("/area_kind", "eq", "art")
        .check("/area_name", "eq", "美術室")
        .call("time", { id: "night", seconds: 0 })
        .call("place", { at: [6.84, 3.6, -6.4], yaw: 0, pitch: -23 })
        .wait(10)
        .check("/focus", "eq", "A-2F/2-1/switch")
        .use()
        .check("/lamps_on", "eq", lamps.filter((id) => id !== "A-2F/2-1"))
        .call("place", { at: [5.4, 3.6, -8.6], yaw: 180, pitch: 0 })
        .ahead(120)
        .check("/feet/2", "lt", -7.7)
        .use()
        .wait(110)
        .ahead(150)
        .check("/area", "eq", "A-2F/2-1")
        // Between the tables to the windows.
        .call("place", { at: [9.25, 3.6, -7.0], yaw: 180, pitch: 0 })
        .ahead(330)
        .check("/feet/2", "gt", -1.2),
  },
  // A1-4: one model file is another, and nothing else. Every classroom then looks like that.
  "one-model": {
    change: (dir) => fs.copyFileSync(path.join(dir, "content/campus/mesh/art.fit.glb"), path.join(dir, "content/campus/mesh/classroom.fit.glb")),
    walk: () => new Walk().call("go", { id: "A-1F/1-2" }).wait(10).check("/area_kind", "eq", "classroom").call("go", { id: "A-2F/2-1" }).wait(10).check("/area_kind", "eq", "classroom"),
  },
  // A kind of room nobody has seen: its plate is made and its light baked without being asked for.
  "new-kind": {
    change: (dir) => {
      const room = JSON.parse(fs.readFileSync(path.join(dir, "kit/rooms/council.json"), "utf8"));
      edit(dir, "kit/rooms/literature.json", () => ({ ...room, name: "文芸部室", plate: "文芸部室" }));
      edit(dir, "site/floors/a-2f.json", (f) => void (f.bays.find((b) => b.id === "store").room = "literature"));
    },
    walk: () => new Walk().call("go", { id: "A-2F/store" }).wait(10).check("/area_kind", "eq", "literature").check("/area_name", "eq", "文芸部室"),
  },
  // A1-2
  "two-storeys": { change: high(2), walk: () => climb("A", 2) },
  "four-storeys": { change: high(4), walk: () => climb("A", 4) },
  // A1-3, turned round: its north side looks south.
  annex: {
    change: annex([45, 0, 84], 180),
    walk: () =>
      new Walk()
        .call("place", { at: [43.2, 0, 98], yaw: 0, pitch: 0 })
        .ahead(140)
        .check("/focus", "eq", "X-1F/corridor/0/exit-west")
        .use()
        .wait(140)
        .ahead(120)
        .check("/area", "eq", "X-1F/corridor"),
  },
  // A room that stands by itself, turned, without a storey or a corridor.
  hut: {
    change: (dir) => {
      edit(dir, "site/buildings/x.json", () => ({ id: "X", spaces: [{ id: "hut", room: "council", at: [0, 0, 0], yaw: 90, name: "小屋" }] }));
      edit(dir, "site/campus.json", (c) => void c.buildings.push({ file: "x", at: [-20, 0, 99], yaw: 0 }));
    },
    walk: () => new Walk().call("time", { id: "night", seconds: 0 }).call("go", { id: "X/hut" }).wait(10).check("/area", "eq", "X/hut").check("/area_name", "eq", "小屋").check("/lamps_on", "eq", [...lamps, "X/hut"]),
  },
};

// Where a building that is added stands in the list, and a stop of the tour that is a room.
const read = (file) => JSON.parse(fs.readFileSync(path.join(root, file), "utf8"));
const last = read("site/campus.json").buildings.length;
const stop = read("site/presentation.json").tour.findIndex((t) => t.room);

const floor2 = (change) => (dir) => edit(dir, "site/floors/a-2f.json", (f) => void change(f));
const classroom = (change) => (dir) => edit(dir, "kit/rooms/classroom.json", (r) => void change(r));
const shower = (change) => (dir) => edit(dir, "kit/rooms/pool-shower.json", (r) => void change(r.use[0]));
const gym = (change) => (dir) => edit(dir, "site/buildings/c.json", (b) => void change(b));
// A1-5: what is changed, and what the refusal must say.
const bad = {
  "a room beyond the floor below": [floor2((f) => f.bays.push({ id: "2-3", room: "classroom" })), "site/floors/a-2f.json: bays: ", "stand on nothing"],
  "stairs that do not meet": [floor2((f) => f.bays.push(f.bays.shift())), "site/floors/a-2f.json: bays: ", "would not meet"],
  "a door against a wall": [classroom((r) => (r.use[0].at[0] = 3.4)), "kit/rooms/classroom.json: use[0].at: ", "nobody can walk through"],
  "a cupboard before the switch": [classroom((r) => r.parts.push({ mesh: "door.slide", at: [2.0, 0, -7.0], solid: [0.8, 1.8, 0.4] })), "kit/rooms/classroom.json: use[2].at: ", "nobody can reach it"],
  "too many lamps": [(dir) => edit(dir, "site/presentation.json", (p) => void (p.lamp_budget = 3)), "site/floors/a-1f.json: bays: ", "lamp_budget"],
  "stairs that end below the roof": [(dir) => edit(dir, "kit/rooms/stair.json", (r) => void delete r.roof), "kit/rooms/stair.json: roof: ", "would end below it"],
  "an unknown room": [floor2((f) => (f.bays[1].room = "artt")), "site/floors/a-2f.json: bays[1].room: ", "there is no kit/rooms/artt.json"],
  "the same id twice": [floor2((f) => (f.bays[2].id = "2-1")), "site/floors/a-2f.json: bays[2].id: ", "twice"],
  "a floor used twice": [(dir) => edit(dir, "site/buildings/a.json", (b) => void (b.floors[1] = "a-1f")), "site/buildings/a.json: floors[1]: ", "used twice"],
  "a corridor bay that is not there": [floor2((f) => (f.corridor = { 13: "exit" })), "site/floors/a-2f.json: corridor.13: ", "13 bays wide"],
  "an unknown corridor": [floor2((f) => (f.corridor = { 0: "gate" })), "site/floors/a-2f.json: corridor.0: ", "no kind gate"],
  "a building in a building": [annex([15, 0, 0], 0), `site/campus.json: buildings[${last}].at: `, "stands in buildings[0]"],
  "a building outside the plot": [annex([100, 0, 0], 0), `site/campus.json: buildings[${last}].at: `, "outside the plot"],
  "an unknown module": [classroom((r) => (r.parts[1].mesh = "classroom.fitt")), "kit/rooms/classroom.json: parts[1].mesh: ", "no module classroom.fitt"],
  "an arrival inside a desk": [classroom((r) => (r.arrive.at = [2.7, 0, -0.8])), "kit/rooms/classroom.json: arrive: ", "stands inside"],
  "a start in the air": [(dir) => edit(dir, "site/presentation.json", (p) => void (p.spawn.at[1] = 1)), "site/presentation.json: spawn: ", "no floor"],
  "a tour to nowhere": [(dir) => edit(dir, "site/presentation.json", (p) => void (p.tour[stop].room = "A-9F/x")), `site/presentation.json: tour[${stop}].room: `, "there is no room"],
  "a word that means nothing": [floor2((f) => (f.bays[1].rooom = "art")), "site/floors/a-2f.json", "unknown field `rooom`"],
  "no sound": [classroom((r) => (r.use[2].sound = "clack")), "kit/rooms/classroom.json: use[2].sound: ", "no clip clack"],
  "a window without a size": [classroom((r) => (r.daylight.size = [8, 0])), "kit/rooms/classroom.json: daylight: ", "must be positive"],
  "an unknown stand-in": [classroom((r) => (r.parts[2].far = "classroom.desks.farr")), "kit/rooms/classroom.json: parts[2].far: ", "no module classroom.desks.farr"],
  "a model whose light is that of another": [classroom((r) => (r.parts[1].mesh = "art.fit")), "kit/rooms/classroom.json: ", "no light is baked for parts/1:"],
  "a stand-in shown from inside": [classroom((r) => (r.parts[2].reach = 0)), "kit/rooms/classroom.json: parts[2].reach: ", "at least 1 m"],
  "an unknown backdrop": [(dir) => edit(dir, "site/campus.json", (c) => void (c.backdrop = ["site.farr"])), "site/campus.json: backdrop[0]: ", "no module site.farr"],
  "a lamp without a size": [(dir) => edit(dir, "kit/corridors.json", (c) => void (c.lamps.light.size = [4, 0])), "kit/corridors.json: lamps.light: ", "must be positive"],
  "an unknown thing on the roof": [(dir) => edit(dir, "site/buildings/a.json", (b) => void (b.roof.parts[2].mesh = "roof.tnak")), "site/buildings/a.json: roof.parts[2].mesh: ", "no module roof.tnak"],
  "a building askew": [annex([45, 0, 84], 30), `site/campus.json: buildings[${last}].yaw: `, "right angles"],
  "a window askew": [(dir) => edit(dir, "kit/rooms/club.json", (r) => void (r.daylight.yaw = 45)), "kit/rooms/club.json: daylight: ", "right angles"],
  "a room in a room": [gym((b) => (b.spaces[5].at = [0, 0, -9])), "site/buildings/c.json: spaces[6].at: ", "stands in spaces[5]"],
  "a room beside nothing": [gym((b) => (b.spaces[3].beside = "arenaa")), "site/buildings/c.json: spaces[3].beside: ", "no other space arenaa"],
  "a hall open to nothing": [gym((b) => void delete b.spaces[0].beside), "site/buildings/c.json: spaces[0].beside: ", "say which space"],
  "a building of nothing": [gym((b) => (b.spaces = [])), "site/buildings/c.json: floors: ", "either floors or spaces"],
  "a hall on a storey": [floor2((f) => (f.bays[1].room = "arena")), "site/floors/a-2f.json: bays[1].room: ", "one of the spaces"],
  "a room with bays and a size": [classroom((r) => (r.size = [9, 3, 7])), "kit/rooms/classroom.json: bays: ", "instead of bays"],
  "an unknown stream": [shower((u) => (u.action.stream = "poolshower.streem")), "kit/rooms/pool-shower.json: use[0].action.stream: ", "no module poolshower.streem"],
  "a stream without a sound": [shower((u) => (u.action.hum = "rain")), "kit/rooms/pool-shower.json: use[0].action.hum: ", "no clip rain"],
  "a pool upside down": [(dir) => edit(dir, "kit/rooms/pool.json", (r) => void (r.water.to[1] = -1)), "kit/rooms/pool.json: water: ", "from must be lower"],
  "a shader for nothing": [(dir) => edit(dir, "site/materials.json", (m) => void (m["pool.watr"] = m["pool.water"])), "site/materials.json: pool.watr: ", "no module pool.watr"],
  "a light for no parameter": [(dir) => edit(dir, "site/materials.json", (m) => void (m["pool.water"].lit = { lamp: 1 })), "site/materials.json: pool.water.lit: ", "no parameter lamp"],
  "a sky without a shader": [(dir) => edit(dir, "site/materials.json", (m) => void delete m["sky.dome"]), "site/campus.json: sky: ", "no shader for sky.dome"],
  "a lamp in the moonlight": [(dir) => edit(dir, "kit/rooms/bikes.json", (r) => void (r.moonlit = true)), "kit/rooms/bikes.json: moonlit: ", "has no lamps"],
  "moonlight in a room": [(dir) => edit(dir, "kit/rooms/yard.json", (r) => void delete r.outside), "kit/rooms/yard.json: moonlit: ", "only what is outside"],
  "a yard beside something": [(dir) => edit(dir, "site/buildings/g.json", (b) => void (b.spaces[0].beside = "tennis")), "site/buildings/g.json: spaces[0].beside: ", "no lamps shine in there"],
  "an unknown tree": [(dir) => edit(dir, "site/campus.json", (c) => void (c.ground[2].mesh = "tree.oka.2")), "site/campus.json: ground[2].mesh: ", "no module tree.oka.2"],
  "a storey without a number": [high(7), "kit/rooms/stair.json: parts[5].mesh: ", "no module stair.number.7"],
};

/** The descriptions with a change; `models` also takes the kit's modules, for a pack that runs. */
function copy(name, change, models) {
  const dir = path.join(out, name.replaceAll(" ", "-"));
  fs.rmSync(dir, { recursive: true, force: true });
  for (const part of ["site", "kit", "audio"]) fs.cpSync(path.join(root, part), path.join(dir, part), { recursive: true });
  fs.mkdirSync(path.join(dir, "textures"));
  for (const file of ["sky.png", "water.png"]) fs.copyFileSync(path.join(root, "textures", file), path.join(dir, "textures", file));
  const pack = path.join(dir, "content", "campus");
  fs.mkdirSync(pack, { recursive: true });
  for (const file of ["modules.json", "light.json"]) fs.copyFileSync(path.join(root, "content/campus", file), path.join(pack, file));
  for (const folder of models ? ["mesh", "light"] : []) fs.cpSync(path.join(root, "content/campus", folder), path.join(pack, folder), { recursive: true });
  change(dir);
  return dir;
}

const wanted = process.argv.slice(2);
const chosen = (cases) => Object.entries(cases).filter(([name]) => !wanted.length || wanted.includes(name));
let failed = 0;
for (const [name, [change, where, why]] of chosen(bad)) {
  const dir = copy(name, change, false);
  const run = spawnSync(tool, [dir], { encoding: "utf8" });
  const said = run.stderr;
  const wrote = fs.existsSync(path.join(dir, "content/campus/world.json"));
  const ok = run.status !== 0 && !wrote && said.includes(why) && said.replaceAll("\\", "/").includes(where);
  if (!ok) failed++;
  console.log(`${ok ? "PASS" : "FAIL"} refused: ${name}`);
  console.log("     " + said.trim().split("\n").slice(0, ok ? 3 : 12).join("\n     "));
  fs.rmSync(dir, { recursive: true, force: true });
}
for (const [name, { change, walk }] of chosen(good)) {
  const dir = copy(name, change, true);
  walk().save(dir, "walk");
}
process.exit(failed ? 1 : 0);
