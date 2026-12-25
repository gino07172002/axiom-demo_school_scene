// Writes acceptance/scenario/*.json: walks through the school with the same inputs a player has.
// `node acceptance/scenarios.mjs`, then scripts/verify.ps1 runs them without a window.
import fs from "node:fs";
import path from "node:path";
import { Walk, climb } from "./walk.mjs";

const dir = path.join(path.dirname(new URL(import.meta.url).pathname.replace(/^\/([A-Za-z]:)/, "$1")), "scenario");
fs.mkdirSync(dir, { recursive: true });

// From the ground floor to the roof, on foot.
climb("A", 2).save(dir, "stairs");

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
  .check("/lamps_on", "eq", ["A-1F/1-1", "A-1F/1-2", "A-1F/corridor", "A-2F/2-1", "A-2F/2-2", "A-2F/corridor", "A-RF/corridor"])
  .use()
  .check("/lamps_on", "eq", ["A-1F/1-2", "A-1F/corridor", "A-2F/2-1", "A-2F/2-2", "A-2F/corridor", "A-RF/corridor"])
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
