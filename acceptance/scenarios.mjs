// Writes acceptance/scenario/*.json: walks through the school with the same inputs a player has.
// `node acceptance/scenarios.mjs`, then scripts/verify.ps1 runs them without a window.
import fs from "node:fs";
import path from "node:path";
import { Walk, climb, lamps } from "./walk.mjs";

const dir = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "scenario");
fs.mkdirSync(dir, { recursive: true });

// From the ground floor to the roof, on foot.
climb("A", 3).save(dir, "stairs");
climb("A", 3, "stair-east", 54).save(dir, "stairs-east");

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
  .save(dir, "door");

// The classroom switch turns off only its own lamps.
new Walk()
  .call("time", { id: "night", seconds: 0 })
  .call("place", { at: [6.84, 0, -6.4], yaw: 0, pitch: -23 })
  .wait(10)
  .check("/focus", "eq", "A-1F/1-1/switch")
  .check("/lamps_on", "eq", lamps)
  .use()
  .check("/lamps_on", "eq", lamps.slice(1))
  .use()
  .check("/lamps_on/0", "eq", "A-1F/1-1")
  .save(dir, "switch");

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
  .save(dir, "yard");

// Up every aisle between the desks of a classroom, from the back wall to the blackboard.
const desks = new Walk();
for (const z of [-0.28, -1.39, -2.52, -3.65, -4.78, -5.91, -7.08]) {
  desks.call("place", { at: [12.5, 0, z], yaw: -90, pitch: 0 }).wait(5).ahead(340).check("/feet/0", "lt", 6.9);
}
desks.save(dir, "desks");

// From the corridor around the screen into the toilets, and into a cubicle.
new Walk()
  .call("place", { at: [23.45, 0, -8.8], yaw: 180, pitch: 0 })
  .ahead(140)
  .check("/area", "eq", "A-1F/wc-men")
  .turn(-90)
  .ahead(90)
  .turn(90)
  .ahead(150)
  .check("/feet/2", "gt", -5.5)
  .call("place", { at: [27 + 2.3, 0, -2.36], yaw: 90, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "A-1F/wc-women/cubicle-e3")
  .ahead(60)
  .check("/feet/0", "lt", 27 + 2.98)
  .use()
  .wait(100)
  .ahead(60)
  .check("/feet/0", "gt", 27 + 3.05)
  .save(dir, "toilet");

// Into the small rooms, and between their furniture to the window.
const rooms = new Walk();
for (const [id, up, x, z] of [["A-1F/store", 0, 1.5, -1.6], ["A-3F/council", 7.2, 1.0, -1.6]]) {
  rooms.call("place", { at: [49.5 + 0.9, up, -8.6], yaw: 180, pitch: 0 }).wait(10).check("/focus", "eq", id + "/door").use().wait(110).ahead(110).check("/area", "eq", id);
  rooms.call("place", { at: [49.5 + x, up, -6.3], yaw: 180, pitch: 0 }).ahead(300).check("/feet/2", "gt", z);
}
rooms.save(dir, "small-rooms");
