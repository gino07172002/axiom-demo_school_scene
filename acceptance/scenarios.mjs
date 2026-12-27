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
climb("B", 3, "stair", 0, -32).save(dir, "stairs-b");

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
  .ahead(320)
  .check("/feet/2", "lt", -12)
  .check("/feet/1", "lt", -0.1)
  .check("/area", "eq", null)
  .save(dir, "yard");

// The same door from outside: it opens away from whoever stands right before it.
new Walk()
  .call("place", { at: [1.9, 0, -11.0], yaw: 180, pitch: 0 })
  .ahead(60)
  .check("/focus", "eq", "A-1F/corridor/0/exit-west")
  .use()
  .wait(140)
  .ahead(120)
  .check("/area", "eq", "A-1F/corridor")
  .save(dir, "yard-in");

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

// Across the court from one building into the other, past the lockers for shoes, on foot.
new Walk()
  .call("place", { at: [1.9, 0, -8.4], yaw: 0, pitch: 0 })
  .wait(10)
  .use()
  .wait(140)
  .ahead(214)
  .turn(90)
  .ahead(511)
  .turn(-90)
  .ahead(1050)
  .check("/feet/2", "lt", -31)
  .check("/focus", "eq", "B-1F/entrance/door-4")
  .use()
  .wait(110)
  .ahead(75)
  .check("/area", "eq", "B-1F/entrance")
  .turn(90)
  .ahead(32)
  .turn(-90)
  .ahead(460)
  .check("/area", "eq", "B-1F/corridor")
  .check("/feet/2", "lt", -40)
  .save(dir, "court");

// Into every room of the staff's building through its own door, and on between the furniture.
const B = -32;
const staff = new Walk();
for (const [id, x, door, inside, deep] of [
  ["office", 18, "door", 1.3, -3.4],
  ["principal", 22.5, "door", 1.5, -2.8],
  ["staff", 27, "door-front", 4.7, -1.0],
  ["health", 40.5, "door", 1.4, -1.0],
  ["wide", 49.5, "door", 3.27, -1.0],
]) {
  staff
    .call("place", { at: [x + 0.88, 0, B - 8.8], yaw: 180, pitch: 0 })
    .wait(10)
    .check("/focus", "eq", `B-1F/${id}/${door}`)
    .use()
    .wait(110)
    .ahead(80)
    .check("/area", "eq", `B-1F/${id}`)
    .call("place", { at: [x + inside, 0, B - 6.6], yaw: 180, pitch: 0 })
    .ahead(420)
    .check("/feet/2", "gt", B + deep);
}
staff.save(dir, "staff-rooms");

// The special classrooms above, one walk for each floor: how far south the way between the furniture goes.
for (const [n, rooms] of [
  [2, [["library", 4.5, "door-front", 1.0, -1.0], ["broadcast", 18, "door", 3.8, -1.0], ["art", 22.5, "door-front", 1.0, -1.0], ["homeec", 31.5, "door-front", 3.0, -1.0], ["computer", 45, "door-front", 2.2, -1.0]]],
  [3, [["science", 4.5, "door-front", 2.9, -1.0], ["science-prep", 18, "door", 1.43, -1.6], ["music", 22.5, "door-front", 1.0, -1.0], ["music-prep", 36, "door", 1.6, -2.2], ["film", 40.5, "door-front", 2.5, -1.0]]],
]) {
  const up = 3.6 * (n - 1);
  const walk = new Walk();
  for (const [id, x, door, inside, deep] of rooms) {
    walk
      .call("place", { at: [x + 0.88, up, B - 8.8], yaw: 180, pitch: 0 })
      .wait(10)
      .check("/focus", "eq", `B-${n}F/${id}/${door}`)
      .use()
      .wait(110)
      .ahead(80)
      .check("/area", "eq", `B-${n}F/${id}`)
      .call("place", { at: [x + inside, up, B - 6.6], yaw: 180, pitch: 0 })
      .ahead(420)
      .check("/feet/2", "gt", B + deep);
  }
  walk.save(dir, `special-${n}f`);
}

// From the classrooms through the covered way into the gymnasium, on foot.
new Walk()
  .call("place", { at: [55.9, 0, -8.4], yaw: 0, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "A-1F/corridor/12/exit-west")
  .use()
  .wait(140)
  .ahead(268)
  .check("/area", "eq", "C/way-a")
  .turn(90)
  .ahead(700)
  .check("/focus", "eq", "C/entrance/door-north")
  .use()
  .wait(110)
  .ahead(160)
  .check("/area", "eq", "C/entrance")
  .call("place", { at: [77.7, 0, -12.6], yaw: 0, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "C/entrance/hall-west")
  .use()
  .wait(140)
  .ahead(260)
  .check("/area", "eq", "C/arena")
  .save(dir, "gym-in");

// Up its stairs to the gallery, whose railing holds; and up to the stage.
new Walk()
  .call("place", { at: [80.8, 0, -15.6], yaw: 180, pitch: 0 })
  .wait(5)
  .ahead(560)
  .check("/feet/1", "gt", 1.7)
  .turn(-90)
  .ahead(140)
  .turn(-90)
  .ahead(620)
  .check("/feet/1", "gt", 3.55)
  .check("/feet/1", "lt", 3.7)
  .check("/feet/2", "gt", -15.7)
  .check("/area", "eq", "C/arena")
  // Between the columns and the railing.
  .call("place", { at: [76.75, 3.6, -15.2], yaw: 0, pitch: 0 })
  .ahead(900)
  .check("/feet/1", "gt", 3.55)
  .check("/feet/2", "lt", -28)
  .call("place", { at: [78.05, 0, -44.4], yaw: 0, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "C/stage/wing-west")
  .use()
  .wait(110)
  .ahead(330)
  .check("/feet/1", "gt", 0.95)
  .check("/area", "eq", "C/stage")
  .save(dir, "gym-up");

// Into every room beside the hall through its own door, and some way on.
const side = new Walk();
for (const [id, door, north] of [["men", "door", 11.55], ["women", "door", 15.85], ["club-1", "door", 22.15], ["club-2", "door", 28.15], ["lobby", "hall-south", 37.4]]) {
  side.call("place", { at: [77.5, 0, -7 - north], yaw: -90, pitch: 0 }).wait(10).check("/focus", "eq", `C/${id}/${door}`).use().wait(130).ahead(130).check("/area", "eq", `C/${id}`);
}
side.call("place", { at: [88.9, 0, -16.2], yaw: 180, pitch: 0 }).wait(10).check("/focus", "eq", "C/arena/store-west").use().wait(180).ahead(170).check("/area", "eq", "C/store");
side.call("place", { at: [100.8, 0, -32.95], yaw: 90, pitch: 0 }).wait(10).check("/focus", "eq", "C/arena/escape-south").use().wait(130).ahead(170).check("/area", "eq", null);
side.save(dir, "gym-rooms");

// To the swimming pool: up the steps, through a changing room and past the showers to the water.
const pool = (x, up, y) => [67 + x, up, 20 - y];
const swim = new Walk()
  .call("place", { at: pool(-0.95, -0.16, 22.6), yaw: 180, pitch: 0 })
  .ahead(360)
  .check("/feet/1", "gt", 1.25)
  .turn(-90)
  .check("/focus", "eq", "D/women/door-out")
  .use()
  .wait(130)
  .ahead(110)
  .check("/area", "eq", "D/women");
for (const [id, y] of [["women", 14.55], ["men", 12.45]]) {
  swim.call("place", { at: pool(3.75, 1.3, y), yaw: 90, pitch: 0 }).wait(10).check("/focus", "eq", `D/${id}/door-in`).use().wait(130).ahead(120).check("/area", "eq", "D/shower");
}
swim
  .ahead(170)
  .check("/area", "eq", "D/pool")
  .check("/feet/1", "gt", 1.25)
  .call("place", { at: pool(-1.2, 1.3, 10.05), yaw: 90, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "D/men/door-out")
  .use()
  .wait(130)
  .ahead(110)
  .check("/area", "eq", "D/men")
  // The gate at the head of the other steps.
  .call("place", { at: pool(9.65, -0.16, 24.4), yaw: 180, pitch: 0 })
  .ahead(222)
  .check("/feet/1", "gt", 1.25)
  .check("/focus", "eq", "D/pool/gate")
  .use()
  .wait(130)
  .ahead(150)
  .check("/area", "eq", "D/pool")
  .save(dir, "pool-in");

// Into the water, slowly through it, and out again at each of the ladders; nowhere else.
const wade = new Walk().call("place", { at: pool(20, 1.3, 1.8), yaw: 0, pitch: 0 }).ahead(240).check("/feet/1", "lt", 0.05).check("/area", "eq", "D/pool").turn(90).turn(90).ahead(700).check("/feet/1", "lt", 0.05);
for (const [x, y, yaw] of [[13.2, 6, 180], [35.8, 6, 180], [13.2, 13, 0], [35.8, 13, 0]]) {
  wade.call("place", { at: pool(x, 0.02, y), yaw, pitch: 0 }).ahead(480).check("/feet/1", "gt", 1.25);
}
wade.save(dir, "pool-wade");

// A shower is turned on and off; and the room of the filters, which has its door at the back.
new Walk()
  .call("place", { at: pool(6.25, 1.3, 11.45), yaw: -90, pitch: -22 })
  .wait(10)
  .check("/focus", "eq", "D/shower/shower-a")
  .use()
  .check("/open", "eq", ["D/shower/shower-a"])
  .use()
  .check("/open", "eq", [])
  .call("place", { at: pool(6.75, -0.16, -1.3), yaw: 0, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "D/plant/door")
  .use()
  .wait(130)
  .ahead(130)
  .check("/area", "eq", "D/plant")
  .save(dir, "pool-plant");

// From the classrooms to the swimming pool, on foot.
new Walk()
  .call("place", { at: [55.9, 0, -8.4], yaw: 0, pitch: 0 })
  .wait(10)
  .use()
  .wait(140)
  .ahead(268)
  .turn(90)
  .ahead(530)
  .turn(90)
  .ahead(950)
  .check("/feet/1", "gt", 1.25)
  .turn(-90)
  .check("/focus", "eq", "D/women/door-out")
  .save(dir, "pool-way");

// Out of the entrance hall, along the avenue to the gate, which is shut.
new Walk()
  .call("place", { at: [11.2, -0.16, -29.4], yaw: 270, pitch: 0 })
  .ahead(1055)
  .check("/feet/0", "lt", -8)
  .turn(-90)
  .ahead(410)
  .turn(90)
  .ahead(1500)
  .check("/area", "eq", "F/gate")
  .ahead(1500)
  .check("/feet/0", "gt", -61.4)
  .check("/feet/0", "lt", -60)
  // and to the bicycles
  .call("place", { at: [-9, -0.16, -35.5], yaw: 270, pitch: 0 })
  .ahead(420)
  .check("/area", "eq", "F/bikes")
  .save(dir, "gate");

// The clubhouse: along the lower gallery and into its rooms, up the stairs, and into those above.
const clubs = (x, up, y) => [-60 + x, up, 17 - y];
const clubhouse = new Walk().call("place", { at: clubs(23, -0.16, 0.9), yaw: 270, pitch: 0 }).ahead(330).check("/area", "eq", "E-1F/gallery").check("/feet/1", "gt", -0.05);
const clubrooms = (floor, up, count) => {
  for (let i = 0; i < count; i++) {
    const id = `${floor}/${floor[2]}0${i + 1}`;
    clubhouse.call("place", { at: clubs(4.5 * i + 0.8, up, 0.9), yaw: 0, pitch: 0 }).wait(10).check("/focus", "eq", id + "/door").use().wait(130).ahead(130).check("/area", "eq", id).check("/feet/1", "gt", up - 0.05);
  }
};
clubrooms("E-1F", 0, 4);
clubhouse
  .call("place", { at: clubs(19.55, -0.16, 7.6), yaw: 180, pitch: 0 })
  .ahead(470)
  .check("/feet/1", "gt", 2.85)
  .check("/area", "eq", "E-2F/gallery")
  .turn(90)
  .ahead(260)
  .check("/feet/1", "gt", 2.85)
  .check("/area", "eq", "E-2F/gallery");
clubrooms("E-2F", 2.9, 3);
clubhouse
  // The last door stays shut, and the railing keeps everybody up there.
  .call("place", { at: clubs(14.3, 2.9, 0.9), yaw: 0, pitch: 0 })
  .ahead(150)
  .check("/area", "eq", "E-2F/gallery")
  .turn(90)
  .turn(90)
  .ahead(200)
  .check("/feet/1", "gt", 2.85)
  .save(dir, "clubhouse");

// Across the yard: up on the podium, over the track, to tennis and to basketball.
new Walk()
  .call("place", { at: [25, -0.16, 6.6], yaw: 180, pitch: 0 })
  .ahead(190)
  .check("/feet/1", "gt", 0.75)
  .check("/area", "eq", "G/yard")
  .call("place", { at: [40, -0.16, 14], yaw: 180, pitch: 0 })
  .ahead(1500)
  .check("/feet/2", "gt", 40)
  .check("/area", "eq", "G/yard")
  .call("place", { at: [86, -0.16, 24.9], yaw: 180, pitch: 0 })
  .wait(10)
  .check("/focus", "eq", "G/tennis/gate")
  .use()
  .wait(130)
  .ahead(180)
  .check("/area", "eq", "G/tennis")
  .call("place", { at: [-39.5, -0.16, 42], yaw: 270, pitch: 0 })
  .ahead(250)
  .check("/area", "eq", "G/hoops")
  .save(dir, "grounds");

// Nobody leaves: at each side of the plot the wall holds.
const wall = new Walk();
for (const [x, z, yaw, i, op, limit] of [[-20, 104, 180, 2, "lt", 110], [104, 60, 90, 0, "lt", 110], [30, -53, 0, 2, "gt", -60], [-55, 66, 270, 0, "gt", -62], [-55, -8, 270, 0, "gt", -62]]) {
  wall.call("place", { at: [x, -0.16, z], yaw, pitch: 0 }).ahead(620).check(`/feet/${i}`, op, limit).check("/feet/1", "gt", -0.3);
}
wall.save(dir, "wall");

// The map: M opens it on the storey one is on, a place is reached through black, and nobody walks
// or hears a second wish on the way.
new Walk()
  .call("place", { at: [10, 3.6, -8.8], yaw: 90, pitch: 0 })
  .wait(10)
  .press("map")
  .check("/mode", "eq", "map")
  .check("/sheet", "eq", "本館 2階")
  .ahead(60)
  .check("/feet/0", "lt", 10.1)
  .press("map")
  .check("/mode", "eq", "walk")
  .press("map")
  .call("map", {})
  .check("/sheet", "eq", "県立青葉台高等学校")
  .call("map", { building: "管理棟", level: 2 })
  .check("/sheet", "eq", "管理棟 3階")
  .call("go", { id: "B-3F/music", fade: true })
  .call("go", { id: "D/pool", fade: true })
  .check("/mode", "eq", "map")
  .wait(45)
  .check("/dark", "eq", 1)
  .check("/mode", "eq", "walk")
  .check("/area", "eq", "B-3F/music")
  .wait(420)
  .check("/dark", "eq", 0)
  .check("/area", "eq", "B-3F/music")
  .call("mode", { mode: "title", fade: true })
  .wait(420)
  .check("/mode", "eq", "title")
  .call("mode", { mode: "walk", fade: true })
  .check("/mode", "eq", "title")
  .wait(420)
  .check("/mode", "eq", "walk")
  .save(dir, "map");
