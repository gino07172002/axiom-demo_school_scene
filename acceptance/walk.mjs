// A walk through the school with the inputs a player has, written as a scenario of the engine.
import fs from "node:fs";
import path from "node:path";

const LOOK_RATE = 2.2; // rad/s at full deflection, walk.rs
const TURN_TICKS = 120;

const saved = new Set();

export class Walk {
  constructor() {
    this.tick = 1;
    this.inputs = [];
    this.commands = [];
    this.call("mode", { mode: "walk" });
  }
  call(action, args) {
    this.commands.push({ tick: this.tick, operation: { op: "command", command: { kind: "call", capability: "school", action, args } } });
    this.tick += 2;
    return this;
  }
  hold(actions, ticks) {
    this.inputs.push({ tick: this.tick, actions });
    this.tick += ticks;
    const off = Object.fromEntries(Object.keys(actions).map((k) => [k, 0]));
    this.inputs.push({ tick: this.tick, actions: off });
    this.tick += 2;
    return this;
  }
  ahead(ticks) {
    return this.hold({ "move.forward": 1 }, ticks);
  }
  wait(ticks) {
    this.tick += ticks;
    return this;
  }
  /** Degrees to the right; `up` in degrees. */
  turn(right, up = 0) {
    const rate = (deg) => ((deg * Math.PI) / 180 / LOOK_RATE) * (120 / TURN_TICKS);
    return this.hold({ "look.x": rate(right), "look.y": rate(up) }, TURN_TICKS);
  }
  use() {
    return this.press("use");
  }
  press(button) {
    return this.hold({ [button]: 1 }, 6);
  }
  check(pointer, op, value) {
    this.commands.push({
      tick: this.tick,
      operation: { op: "assert", assertion: { kind: "call", action: "school.inspect", args: {}, pointer, op, value } },
    });
    this.tick += 1;
    return this;
  }
  save(dir, name) {
    const file = path.join(dir, name + ".json");
    if (saved.has(file)) throw new Error(`two walks are called ${file}`);
    saved.add(file);
    const last = { kind: "call", action: "school.inspect", args: {}, pointer: "/mode", op: "eq", value: "walk" };
    const scenario = { ticks: this.tick + 10, inputs: this.inputs, commands: this.commands, assertions: [{ kind: "finite" }, last] };
    fs.writeFileSync(file, JSON.stringify(scenario, null, 1) + "\n");
    console.log(name, scenario.ticks, "ticks");
  }
}

/** Every lamp group of the school, in the order in which `school.inspect` names them. */
export const lamps = [1, 2, 3].flatMap((n) => {
  const rooms = [1, 2, 3, 4].map((k) => `${n}-${k}`);
  return [...rooms, "corridor", n === 3 ? "council" : "store", "wc-men", "wc-women"].map((id) => `A-${n}F/${id}`);
}).concat("A-RF/corridor", ["corridor", "entrance", "health", "office", "principal", "staff", "wide"].map((id) => `B-1F/${id}`), ["art", "broadcast", "computer", "corridor", "homeec", "library"].map((id) => `B-2F/${id}`), ["corridor", "film", "music", "music-prep", "science", "science-prep"].map((id) => `B-3F/${id}`), "B-RF/corridor", ["arena", "club-1", "club-2", "entrance", "lobby", "men", "stage", "store", "way-a", "way-b", "women"].map((id) => `C/${id}`), ["men", "plant", "shower", "women"].map((id) => `D/${id}`), ["101", "102", "103", "104", "gallery"].map((id) => `E-1F/${id}`), ["201", "202", "203", "gallery"].map((id) => `E-2F/${id}`), "F/bikes", "F/gate");

/** From the ground floor's corridor of a building over all its stairs and out on the roof.
 * `stairs` is the id of their room and `x` where it begins; the building's front stands at `z`. */
export function climb(id, storeys, stairs = "stair", x = 0, z = 0) {
  const walk = new Walk().call("place", { at: [x || 14, 0, z - 8.8], yaw: x ? 90 : -90, pitch: 0 }).check("/area", "eq", `${id}-1F/corridor`);
  if (x) walk.ahead(60).turn(90).turn(90);
  else walk.ahead(700);
  for (let level = 1; level <= storeys; level++) {
    const height = 3.6 * level;
    walk.check("/feet/0", "lt", x + 1.6).check("/feet/0", "gt", x).turn(-90).ahead(560).check("/feet/1", "gt", height - 1.9);
    walk.turn(-90).ahead(140).check("/feet/0", "gt", x + 2.5).turn(-90).ahead(520);
    walk.check("/feet/1", "gt", height - 0.05).check("/feet/1", "lt", height + 0.1);
    if (level < storeys) walk.check("/area", "eq", `${id}-${level + 1}F/corridor`).turn(-90).ahead(140);
  }
  walk.check("/focus", "eq", `${id}-RF/${stairs}/roof-door`).use().wait(140).ahead(200);
  return walk.check("/area", "eq", `${id}-RF`).check("/feet/2", "lt", z - 8.2);
}
