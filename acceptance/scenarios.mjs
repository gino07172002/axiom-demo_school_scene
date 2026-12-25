// Writes acceptance/scenario/*.json: walks through the school with the same inputs a player has.
// `node acceptance/scenarios.mjs`, then scripts/verify.ps1 runs them without a window.
import fs from "node:fs";
import path from "node:path";

const dir = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "scenario");
const LOOK_RATE = 2.2; // rad/s at full deflection, walk.rs
const TURN_TICKS = 120;

class Walk {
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
    return this.hold({ use: 1 }, 6);
  }
  check(pointer, op, value) {
    this.commands.push({
      tick: this.tick,
      operation: { op: "assert", assertion: { kind: "call", action: "school.inspect", args: {}, pointer, op, value } },
    });
    this.tick += 1;
    return this;
  }
  save(name) {
    const last = { kind: "call", action: "school.inspect", args: {}, pointer: "/mode", op: "eq", value: "walk" };
    const scenario = { ticks: this.tick + 10, inputs: this.inputs, commands: this.commands, assertions: [{ kind: "finite" }, last] };
    fs.writeFileSync(path.join(dir, name + ".json"), JSON.stringify(scenario, null, 1) + "\n");
    console.log(name, scenario.ticks, "ticks");
  }
}

fs.mkdirSync(dir, { recursive: true });

// Ground floor corridor -> stairs -> first floor corridor, without a teleport.
new Walk()
  .check("/area", "eq", "A-1F/corridor")
  .ahead(700)
  .check("/feet/0", "lt", 1.6)
  .turn(-90)
  .ahead(560)
  .check("/feet/1", "gt", 1.7)
  .turn(-90)
  .ahead(140)
  .check("/feet/0", "gt", 2.5)
  .turn(-90)
  .ahead(520)
  .check("/feet/1", "gt", 3.55)
  .check("/feet/1", "lt", 3.65)
  .check("/area", "eq", "A-2F/corridor")
  .save("stairs");

// A closed door stops the player; opened, it lets them into the classroom.
new Walk()
  .call("place", { at: [5.4, 0, -8.6], yaw: 180, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "A-1F/1-1/door-front")
  .ahead(120)
  .check("/feet/2", "lt", -7.7)
  .use()
  .wait(110)
  .check("/open/0", "eq", "A-1F/1-1/door-front")
  .ahead(150)
  .check("/area", "eq", "A-1F/1-1")
  .check("/focus", "eq", null)
  .save("door");

// The classroom switch turns off only its own lamps.
new Walk()
  .call("time", { id: "night", seconds: 0 })
  .call("place", { at: [6.84, 0, -6.4], yaw: 0, pitch: -23 })
  .wait(10)
  .check("/focus", "eq", "A-1F/1-1/switch")
  .check("/lamps_on", "eq", ["A-1F/1-1", "A-1F/1-2", "A-1F/corridor", "A-2F/2-1", "A-2F/2-2", "A-2F/corridor"])
  .use()
  .check("/lamps_on", "eq", ["A-1F/1-2", "A-1F/corridor", "A-2F/2-1", "A-2F/2-2", "A-2F/corridor"])
  .use()
  .check("/lamps_on/0", "eq", "A-1F/1-1")
  .save("switch");

// Out through the yard door, on foot.
new Walk()
  .call("place", { at: [1.9, 0, -8.4], yaw: 0, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "A-1F/corridor/0/exit-west")
  .use()
  .wait(140)
  .ahead(420)
  .check("/feet/2", "lt", -12)
  .check("/feet/1", "lt", -0.1)
  .check("/area", "eq", null)
  .save("yard");

// Up every aisle between the desks of a classroom, from the back wall to the blackboard.
const desks = new Walk();
for (const z of [-0.28, -1.39, -2.52, -3.65, -4.78, -5.91, -7.08]) {
  desks.call("place", { at: [12.5, 0, z], yaw: -90, pitch: 0 }).wait(5).ahead(340).check("/feet/0", "lt", 6.9);
}
desks.save("desks");
