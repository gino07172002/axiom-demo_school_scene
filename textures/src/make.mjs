// Draws what is printed, written and pinned up in a classroom: textures/prints.png, an atlas with
// its places in textures/prints.json, textures/office.png, the same for the administration building
// (office.mjs), and textures/board.png, the used blackboard.
// `node textures/src/make.mjs` (needs Chrome or Edge; the results are in the repository).
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { pathToFileURL } from "node:url";
import { office } from "./office.mjs";
import { special } from "./special.mjs";

const out = path.join(import.meta.dirname, "..");
const browser = [
  process.env.CHROME,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe",
].find((p) => p && fs.existsSync(p));
if (!browser) throw new Error("set CHROME to a Chrome or Edge");

const css = `
*{box-sizing:border-box;margin:0;padding:0}
body{position:relative;font-family:"BIZ UDPGothic","BIZ UDGothic";color:#26282b;overflow:hidden}
.r{position:absolute;overflow:hidden;background:#f3f1ea}
.min{font-family:"Yu Mincho","BIZ UDPMincho"} .hand{font-family:"UD Digi Kyokasho N-R","UD Digi Kyokasho NK-R"}
h1{font-size:23px;line-height:1.25;text-align:center} p{font-size:12px;line-height:1.55}
.n{padding:14px 15px} .n h1{border-bottom:2px solid #333;padding-bottom:5px;margin-bottom:8px}
.head{color:#fff;margin:-14px -15px 8px;padding:10px 8px;border:0!important}
table{border-collapse:collapse;width:100%} td,th{border:1.5px solid #555;text-align:center;font-size:12px;padding:2px}
.brush{font-family:"DFKai-SB","KaiTi","Yu Mincho";writing-mode:vertical-rl;display:flex;align-items:center;justify-content:center;color:#17171a;font-weight:700}
`;

/* ---- beyond the wall: what trees and houses look like, instead of modelling it ---- */
// Runs in the browser. Its places are named again in blender/kit.py (FAR).
function paintFar(c) {
  let s = 11;
  const r = (a = 1, b = 0) => b + ((s = (s * 16807) % 2147483647) / 2147483647) * (a - b);
  // Four trees of 256 px.
  [[[62, 84, 48], 1], [[78, 92, 46], 0.86], [[52, 76, 52], 1.1], [[104, 92, 48], 0.92]].forEach(([tone, wide], t) => {
    const ox = 256 * t + 128;
    c.fillStyle = "#4d4137";
    c.beginPath(); c.moveTo(ox - 9, 256); c.lineTo(ox - 5, 150); c.lineTo(ox + 5, 150); c.lineTo(ox + 9, 256); c.fill();
    const lobes = Array.from({ length: 11 }, (_, i) => { const a = (i / 11) * 6.283; const k = i % 2 ? 0.62 : 0.34; return [ox + Math.cos(a) * 82 * k * wide * 1.15, 106 + Math.sin(a) * 78 * k * 1.1, r(44, 34)]; });
    lobes.sort((a, b) => a[1] - b[1]);
    for (const [x, y, q] of lobes)
      for (let i = 0; i < 330; i++) {
        const a = r(6.283), d = Math.sqrt(r()) * q, px = x + Math.cos(a) * d, py = y + Math.sin(a) * d * 0.9;
        if (Math.abs(px - ox) > 122 || py < 6) continue;
        const light = 0.8 + 0.42 * ((y - py) / q) * 0.6 + r(0.16, -0.16) + (106 - y) / 420;
        c.fillStyle = `rgb(${tone.map((v) => Math.round(v * light)).join(",")})`;
        c.beginPath(); c.ellipse(px, py, r(7, 3.5), r(5, 2.5), r(3), 0, 6.283); c.fill();
      }
  });
  // Fronts of houses, 256 x 160, the last one is a side with little in it.
  const pane = (x, y, w, h) => {
    c.fillStyle = "#d9d8d2"; c.fillRect(x - 2, y - 2, w + 4, h + 4);
    const g = c.createLinearGradient(x, y, x + w * 0.4, y + h); g.addColorStop(0, "#75858f"); g.addColorStop(1, "#3c4850");
    c.fillStyle = g; c.fillRect(x, y, w, h);
    c.fillStyle = "#c9c9c4"; c.fillRect(x + w / 2 - 1, y, 2, h);
    c.fillStyle = "#e9e4d655"; c.fillRect(x + 1, y, w * 0.2, h);
    c.fillStyle = "#0003"; c.fillRect(x - 2, y + h + 2, w + 4, 3);
  };
  const wall = (x, y, color, lines) => {
    c.fillStyle = color; c.fillRect(x, y, 256, 160);
    c.fillStyle = "#0000000c"; if (lines) for (let k = 4; k < 160; k += 5) c.fillRect(x, y + k, 256, 1);
    for (let i = 0; i < 26; i++) { c.fillStyle = "#00000007"; c.fillRect(x + r(256), y, r(12, 2), r(160, 30)); }
    const g = c.createLinearGradient(0, y, 0, y + 160); g.addColorStop(0, "#0004"); g.addColorStop(0.09, "#0000"); g.addColorStop(0.9, "#0000"); g.addColorStop(1, "#0003");
    c.fillStyle = g; c.fillRect(x, y, 256, 160);
  };
  const storey = (x, y) => { c.fillStyle = "#0002"; c.fillRect(x, y + 78, 256, 2); };
  const veranda = (x, y, w) => { c.fillStyle = "#0004"; c.fillRect(x, y + 30, w, 4); c.fillStyle = "#cfccc2"; c.fillRect(x, y, w, 30); c.fillStyle = "#0002"; for (let k = 5; k < w; k += 6) c.fillRect(x + k, y + 3, 1.5, 25); };
  const door = (x, y) => { c.fillStyle = "#5b4334"; c.fillRect(x, y, 26, 52); c.fillStyle = "#8f8d86"; c.fillRect(x - 10, y - 9, 46, 5); c.fillStyle = "#0003"; c.fillRect(x - 10, y - 4, 46, 5); };
  wall(0, 256, "#d8d2c3", true); storey(0, 256); pane(26, 274, 52, 42); pane(150, 270, 70, 48); veranda(138, 300, 96); pane(24, 352, 66, 46); door(118, 364); pane(170, 356, 58, 40);
  wall(256, 256, "#bdb0a0", false); storey(256, 256); pane(290, 276, 40, 34); pane(360, 276, 40, 34); pane(440, 276, 44, 34); door(282, 364); pane(338, 350, 74, 62); pane(440, 356, 44, 38);
  wall(512, 256, "#e2ded4", true); storey(512, 256); pane(536, 272, 84, 46); veranda(524, 300, 110); pane(670, 278, 40, 32); pane(532, 350, 88, 62); pane(664, 356, 60, 42);
  wall(768, 256, "#cbc6ba", true); storey(768, 256); pane(858, 282, 26, 26); pane(930, 360, 34, 30); c.fillStyle = "#a9a69d"; c.fillRect(800, 384, 22, 30);
  // One storey, 256 x 96, and a block of flats, 256 x 192.
  c.save(); c.beginPath(); c.rect(0, 432, 256, 96); c.clip(); wall(0, 432 - 32, "#cfc6b2", false); pane(20, 460, 62, 48); door(108, 476); pane(160, 460, 74, 48); c.restore();
  c.fillStyle = "#cdcac1"; c.fillRect(272, 432, 256, 192);
  for (let k = 0; k < 5; k++) { for (let i = 0; i < 6; i++) { pane(279 + i * 42, 440 + k * 38, 30, 24); } c.fillStyle = "#0003"; c.fillRect(272, 455 + k * 38, 256, 2); c.fillStyle = "#dddad1"; c.fillRect(272, 457 + k * 38, 256, 12); c.fillStyle = "#8a887f"; for (let i = 0; i < 7; i++) c.fillRect(272 + i * 42.3, 438 + k * 38, 2, 32); }
  // Roofs of tiles, 160 x 96.
  ["#4a5058", "#6d4a3e", "#59605f"].forEach((color, i) => {
    const x = 544 + i * 160; c.fillStyle = color; c.fillRect(x, 432, 160, 96);
    for (let k = 0; k < 96; k += 7) { c.fillStyle = "#0004"; c.fillRect(x, 432 + k, 160, 1.6); c.fillStyle = "#ffffff10"; c.fillRect(x, 434 + k, 160, 2); }
    for (let k = 0; k < 160; k += 6) { c.fillStyle = "#0000001c"; c.fillRect(x + k, 432, 1.2, 96); }
    for (let k = 0; k < 40; k++) { c.fillStyle = r() < 0.5 ? "#00000014" : "#ffffff10"; c.fillRect(x + Math.floor(r(26)) * 6, 432 + Math.floor(r(13)) * 7, 6, 7); }
  });
}

/* ---- the atlas ---- */
let regions = {};
let html = [];
function put(name, x, y, w, h, body, style = "", cls = "") {
  if (regions[name]) throw new Error(name);
  regions[name] = [x, y, w, h];
  const pin = cls === "n" || name.startsWith("shodo") || ["year", "cleaning"].includes(name) ? `<div style="position:absolute;left:${w / 2 - 6}px;top:5px;width:13px;height:13px;border-radius:50%;background:radial-gradient(circle at 35% 30%,#fff9,#0000 45%),${["#c8372d", "#2f6ea5", "#d9a12f", "#3d8a57"][Object.keys(regions).length % 4]};box-shadow:2px 3px 3px #0006"></div>` : "";
  // The paper goes 3 px beyond its place, so that nothing of the neighbour bleeds in.
  html.push(`<div class="r" style="left:${x - 3}px;top:${y - 3}px;width:${w + 6}px;height:${h + 6}px;${style}"><div class="${cls}" style="position:absolute;left:3px;top:3px;width:${w}px;height:${h}px">${body}${pin}</div></div>`);
}
const lines = (n, w = 100) => Array.from({ length: n }, (_, i) => `<div style="height:5px;margin:7px 0;background:#8d9094;width:${i % 4 === 3 ? w * 0.55 : w - ((i * 7) % 9)}%"></div>`).join("");
const table = (rows, size = 12) => `<table>${rows.map((r) => `<tr>${r.map((c) => `<td style="font-size:${size}px">${c}</td>`).join("")}</tr>`).join("")}</table>`;

const notices = [
  ["news", "", `<h1 class="head" style="background:#3c6e9f">学級通信</h1><p style="text-align:right">10月13日 第18号</p><p><b>中間考査が終わりました</b></p>${lines(5)}<p><b>来週の予定</b></p>${table([["月", "振替授業"], ["火", "生徒会選挙"], ["水", "避難訓練"], ["金", "合唱練習"]])}${lines(4)}`],
  ["career", "", `<h1 class="head" style="background:#8a4a3c">進路だより</h1><p style="text-align:right">進路指導室</p><p><b>オープンキャンパスに行こう</b></p>${lines(6)}<div style="display:flex;gap:8px;align-items:end;height:74px;margin:8px 0">${[38, 56, 47, 70, 62].map((h) => `<div style="flex:1;height:${h}px;background:#c78d6b"></div>`).join("")}</div>${lines(4)}`],
  ["library", "", `<h1 class="head" style="background:#4d7a55">図書室だより</h1><p><b>秋の読書週間</b></p>${lines(4)}<div style="display:flex;gap:8px;margin:10px 0">${["#b35c44", "#3f6a8a", "#c9a24b"].map((c) => `<div style="width:58px;height:78px;background:${c}"></div>`).join("")}</div><p>開館時間 8:20〜17:00</p>${lines(5)}`],
  ["health", "", `<h1 class="head" style="background:#c06a7c">ほけんだより</h1><p><b>かぜの予防</b></p><p>・手洗い ・うがい ・換気</p>${lines(5)}<div style="height:70px;border:2px dashed #c06a7c;border-radius:10px;margin:8px 0;padding:8px"><p>早寝・早起き・朝ごはん</p></div>${lines(4)}`],
  ["escape", "", `<h1>避難経路図</h1><div style="position:relative;height:150px;border:3px solid #333;margin:6px 0"><div style="position:absolute;left:0;right:0;top:92px;height:3px;background:#333"></div>${[48, 98, 148].map((x) => `<div style="position:absolute;left:${x}px;top:0;width:3px;height:92px;background:#333"></div>`).join("")}<div style="position:absolute;left:18px;top:112px;width:150px;height:8px;background:#2f8f4e"></div><div style="position:absolute;left:2px;top:104px;border:12px solid transparent;border-right-color:#2f8f4e;border-left:0"></div><div style="position:absolute;left:60px;top:32px;width:24px;height:24px;border-radius:50%;background:#c8372d"></div></div><p><span style="color:#c8372d">●</span> 現在地 <span style="color:#2f8f4e">→</span> 避難方向</p><p>1. あわてず先生の指示に従う<br>2. おさない・かけない・しゃべらない<br>3. 校庭に集合する</p>`],
  ["rules", "", `<h1>教室の約束</h1><p style="font-size:16px;line-height:2">一、時間を守る<br>一、あいさつをする<br>一、話を最後まで聞く<br>一、整理整頓をする<br>一、使った物は元の<br>　　場所に戻す</p>`],
  ["council", "", `<h1 class="head" style="background:#5b5391">生徒会選挙</h1><p style="font-size:15px;text-align:center"><b>10月20日(火) 6限</b></p><p style="text-align:center">体育館</p><div style="margin:14px auto;width:120px;height:84px;border:3px solid #5b5391;text-align:center;line-height:78px;font-size:24px;color:#5b5391"><b>投票</b></div>${lines(6)}`],
  ["club", "", `<h1 class="head" style="background:#c98a2b">部員募集中</h1><p style="font-size:26px;text-align:center;line-height:1.6"><b>天文部</b></p><svg width="200" height="120" style="display:block;margin:auto;background:#1c2748"><g fill="#fff">${Array.from({ length: 40 }, (_, i) => `<circle cx="${(i * 61) % 197}" cy="${(i * 37) % 117}" r="${1 + (i % 3) * 0.6}"/>`).join("")}</g><circle cx="150" cy="38" r="20" fill="#f3e2a0"/></svg><p style="text-align:center;margin-top:8px">活動日 火・木<br>理科教室にて</p>${lines(2)}`],
];
notices.forEach(([name, , body], i) => put(name, 8 + i * 254, 8, 240, 340, body, i % 3 === 1 ? "background:#f0ead6" : "", "n"));

const words = ["希望", "努力", "挑戦", "友情", "秋空", "創造", "飛躍", "自然"];
const students = ["青木", "石田", "上野", "大川", "北村", "佐野", "田口", "中西"];
words.forEach((word, i) =>
  put("shodo." + i, 8 + i * 254, 364, 240, 330, `<div class="brush" style="position:absolute;inset:14px 30px 40px 40px;font-size:${122 + (i % 3) * 5}px;line-height:1;white-space:nowrap;transform:rotate(${((i * 7) % 5) - 2}deg) skewY(${((i * 3) % 4) - 2}deg)">${word}</div><div class="brush" style="position:absolute;left:8px;bottom:12px;font-size:24px">${students[i]}</div>`, "background:#f6f4ee"));

const day = ["月", "火", "水", "木", "金"];
const plan = [["国語", "数学Ⅰ", "体育", "英語", "化学"], ["数学Ⅰ", "英語", "国語", "歴史", "数学Ⅰ"], ["英語", "公共", "化学", "体育", "国語"], ["化学", "国語", "数学A", "数学Ⅰ", "英語"], ["芸術", "情報", "英語", "家庭", "歴史"], ["芸術", "体育", "ＨＲ", "家庭", "総合"]];
const period = ["8:50", "9:50", "10:50", "11:50", "13:30", "14:30"];
put("timetable", 8, 712, 620, 430, `<h1 style="font-size:32px;margin:10px 0 8px">時間割</h1><div style="padding:0 16px">${`<table><tr><th style="font-size:22px;background:#d9e4ea"></th>${day.map((d) => `<th style="font-size:24px;background:#d9e4ea;height:40px">${d}</th>`).join("")}</tr>${plan.map((r, i) => `<tr><th style="font-size:20px;width:86px;height:52px;background:#ece7d8">${i + 1}<div style="font-size:12px;font-weight:400">${period[i]}</div></th>${r.map((c) => `<td style="font-size:24px">${c}</td>`).join("")}</tr>`).join("")}</table>`}</div>`);
const events = [["4月", "入学式・対面式"], ["5月", "中間考査・遠足"], ["6月", "体育祭"], ["7月", "期末考査・終業式"], ["9月", "始業式・文化祭"], ["10月", "中間考査・生徒会選挙"], ["11月", "校外学習・合唱祭"], ["12月", "期末考査・終業式"], ["1月", "始業式・実力考査"], ["2月", "マラソン大会"], ["3月", "卒業式・修了式"]];
put("year", 644, 712, 410, 580, `<h1 style="font-size:28px;margin:14px 0 10px">年間行事予定</h1><div style="padding:0 16px"><table>${events.map(([m, e], i) => `<tr><th style="font-size:20px;width:74px;height:44px;background:${["#e6d9e4", "#dbe8d8", "#d7e4ee", "#f0dfcf"][i % 4]}">${m}</th><td style="font-size:18px;text-align:left;padding-left:10px">${e}</td></tr>`).join("")}</table></div>`);
const jobs = ["教室", "廊下", "階段", "黒板", "ごみ", "トイレ"];
const slice = (i, r) => { const a = (i * 60 - 90) * Math.PI / 180; return [200 + r * Math.cos(a), 200 + r * Math.sin(a)]; };
put("cleaning", 1070, 712, 400, 460, `<h1 style="font-size:28px;margin-top:12px">掃除当番表</h1><svg width="400" height="400" style="display:block">${jobs.map((j, i) => { const [x, y] = slice(i, 180), [u, v] = slice(i + 1, 180), [tx, ty] = slice(i + 0.5, 140); return `<path d="M200 200L${x} ${y}A180 180 0 0 1 ${u} ${v}Z" fill="${["#e8c9b8", "#cfe0c6", "#c9d9ea", "#efe2b4", "#ddcbe2", "#c8e2de"][i]}" stroke="#444" stroke-width="2"/><text x="${tx}" y="${ty + 8}" text-anchor="middle" font-size="25">${j}</text>`; }).join("")}<circle cx="200" cy="200" r="94" fill="#fbf8ee" stroke="#444" stroke-width="2"/>${jobs.map((_, i) => { const [x, y] = slice(i + 0.5, 64); return `<text x="${x}" y="${y + 7}" text-anchor="middle" font-size="21">${i + 1}班</text>`; }).join("")}<circle cx="200" cy="200" r="7" fill="#b98d3e"/></svg>`, "background:#f7f3e6");
put("motto", 1486, 712, 550, 226, `<div style="height:100%;display:flex;align-items:center;justify-content:center;font-size:124px;letter-spacing:8px;color:#17171a;font-family:'DFKai-SB';-webkit-text-stroke:4px #17171a"><b>自主創造</b></div>`, "background:#f5f2e8");
put("goal", 1486, 954, 550, 210, `<div style="height:100%;border:9px solid #3e7a68;text-align:center;padding-top:14px"><div style="font-size:27px;color:#3e7a68">学級目標</div><div class="hand" style="font-size:68px;color:#b2402f;line-height:1.55"><b>一歩ずつ前へ</b></div></div>`, "background:#fbf6de");
const minute = Array.from({ length: 60 }, (_, i) => `<line x1="128" y1="${i % 5 ? 14 : 12}" x2="128" y2="${i % 5 ? 20 : 27}" stroke="#222" stroke-width="${i % 5 ? 2 : 5}" transform="rotate(${i * 6} 128 128)"/>`).join("");
put("clock", 8, 1160, 256, 256, `<svg width="256" height="256">${minute}${Array.from({ length: 12 }, (_, i) => { const a = ((i + 1) * 30 - 90) * Math.PI / 180; return `<text x="${128 + 84 * Math.cos(a)}" y="${128 + 84 * Math.sin(a) + 12}" text-anchor="middle" font-size="34" font-weight="700" fill="#222">${i + 1}</text>`; }).join("")}</svg>`, "background:#f7f6f1");
const cal = Array.from({ length: 35 }, (_, i) => i - 3).map((d) => (d >= 1 && d <= 31 ? d : ""));
put("calendar", 280, 1160, 340, 256, `<div style="background:#2f5d8a;color:#fff;font-size:30px;text-align:center;padding:4px"><b>10月</b></div><table><tr>${["日", "月", "火", "水", "木", "金", "土"].map((d, i) => `<th style="font-size:16px;color:${i === 0 ? "#c33" : i === 6 ? "#36a" : "#222"}">${d}</th>`).join("")}</tr>${[0, 1, 2, 3, 4].map((w) => `<tr>${cal.slice(w * 7, w * 7 + 7).map((d, i) => `<td style="font-size:19px;height:33px;color:${i === 0 ? "#c33" : i === 6 ? "#36a" : "#222"}">${d}</td>`).join("")}</tr>`).join("")}</table>`);
// Spines of books and files, read from top to bottom.
const books = [["現代の国語", "#c9503f"], ["数学Ⅰ", "#2f6ea5"], ["数学A", "#4a90a4"], ["化学基礎", "#5b8f4a"], ["歴史総合", "#a8743a"], ["公共", "#7a5a94"], ["英語", "#d9a12f"], ["国語辞典", "#20386b"], ["英和辞典", "#8c1f2c"], ["地図帳", "#3d7d74"], ["情報Ⅰ", "#6b7785"], ["保健体育", "#cf6f8a"], ["家庭基礎", "#d98a5a"], ["資料集", "#e8e2cf"], ["漢字練習帳", "#e9e4d4"], ["学級日誌", "#1f2a33"]];
let at = 0;
const spines = books.map(([title, color], i) => { const w = [46, 52, 40, 44, 58, 36, 50, 74, 78, 40, 38, 54, 42, 60, 30, 42][i]; const light = ["#e8e2cf", "#e9e4d4"].includes(color); const h = [226, 236, 236, 230, 240, 222, 238, 206, 200, 250, 232, 236, 230, 250, 244, 250][i]; const one = `<div style="position:absolute;left:${at}px;bottom:0;width:${w}px;height:${h}px;background:linear-gradient(90deg,#0005,#fff3 25%,#0000 60%,#0004),${color};color:${light ? "#333" : "#fff"};writing-mode:vertical-rl;display:flex;align-items:center;padding-top:16px;font-size:${Math.min(22, w * 0.55)}px">${title}</div>`; at += w; return one; }).join("");
put("books", 1070, 1190, at, 256, spines, "background:#b9b09a");
const more = [["古典探究", "#6b4a35"], ["物理基礎", "#31507d"], ["生物基礎", "#7fa05a"], ["地理総合", "#c46a3c"], ["論理国語", "#a33b4d"], ["単語帳", "#e6b93f"], ["問題集", "#4d8fa8"], ["文法", "#8878a6"], ["世界史", "#5c6b3e"], ["音楽Ⅰ", "#d08ba0"], ["書道", "#3b3b3f"], ["美術", "#dcd3bd"], ["漢和辞典", "#5a2230"], ["学習ノート", "#cfd8dc"], ["進路の手引", "#2c7a78"]];
at = 0;
const spines2 = more.map(([title, color], i) => { const w = [44, 40, 42, 50, 48, 28, 56, 34, 60, 38, 30, 46, 72, 32, 44][i]; const light = ["#dcd3bd", "#cfd8dc", "#e6b93f"].includes(color); const h = [232, 240, 228, 238, 224, 180, 250, 214, 236, 244, 230, 250, 198, 240, 226][i]; const lean = i === 6 ? "transform-origin:bottom left;transform:rotate(3deg);" : ""; const one = `<div style="position:absolute;left:${at}px;bottom:0;width:${w}px;height:${h}px;${lean}background:linear-gradient(90deg,#0005,#fff3 25%,#0000 60%,#0004),${color};color:${light ? "#333" : "#fff"};writing-mode:vertical-rl;display:flex;align-items:center;padding-top:16px;font-size:${Math.min(22, w * 0.55)}px">${title}</div>`; at += w; return one; }).join("");
put("books2", 1272, 1990 - 256 + 40, at, 256, spines2, "background:#b9b09a");
const thin = [["ノート", "#5d86b5"], ["英語表現", "#c3643f"], ["資料集", "#3f6f58"], ["ファイル", "#d9d5c9"], ["国語便覧", "#8c3f52"], ["地図帳", "#4a6fa0"], ["数学B", "#6f9ab0"], ["プリント", "#e0c98a"], ["保健", "#7d9f63"], ["辞典", "#2e3f5c"], ["日誌", "#a2683a"], ["作品集", "#b9b4c9"]];
at = 0;
const spines3 = thin.map(([title, color], i) => { const w = [34, 38, 52, 60, 44, 36, 34, 48, 32, 64, 30, 14][i]; const light = ["#d9d5c9", "#e0c98a", "#b9b4c9"].includes(color); const h = [206, 238, 246, 252, 226, 244, 238, 250, 230, 188, 214, 248][i]; const one = `<div style="position:absolute;left:${at}px;bottom:0;width:${w}px;height:${h}px;background:linear-gradient(90deg,#0005,#fff3 25%,#0000 60%,#0004),${color};color:${light ? "#333" : "#fff"};writing-mode:vertical-rl;display:flex;align-items:center;padding-top:16px;font-size:${Math.min(20, w * 0.55)}px">${title}</div>`; at += w; return one; }).join("");
put("books3", 394, 1770, at, 256, spines3, "background:#b9b09a");
put("speaker", 8, 1750, 370, 220, `<div style="height:100%;background:radial-gradient(circle,#6d675d 0 2.6px,#0000 3.2px) 0 0/11px 11px,#827b70;border:9px solid #6b645b;border-radius:10px"></div><div style="position:absolute;right:16px;bottom:14px;width:52px;height:15px;background:#d8d4c8;font-size:10px;text-align:center">SP-20</div>`);
put("page", 8, 1434, 420, 300, `<div class="hand" style="display:flex;height:100%"><div style="flex:1;padding:16px;background:repeating-linear-gradient(#0000 0 17px,#9db7cf 17px 18px)"><p style="font-size:15px;line-height:18px">二次関数 y = a(x−p)² + q<br>頂点 (p, q)<br>軸 x = p<br><br>例題3<br>y = x² − 4x + 7<br>　= (x−2)² + 3<br>頂点 (2, 3)</p></div><div style="flex:1;padding:16px;border-left:2px solid #b5b0a2;background:repeating-linear-gradient(#0000 0 17px,#9db7cf 17px 18px)"><svg width="170" height="200"><path d="M20 180H160M60 195V10" stroke="#333" stroke-width="2"/><path d="M35 20Q92 270 150 20" fill="none" stroke="#2a4f8f" stroke-width="3"/></svg></div></div>`, "background:#faf8f0");
put("textbook", 444, 1434, 210, 300, `<div style="height:100%;background:linear-gradient(160deg,#2f6ea5 55%,#dfe8ee 55%);color:#fff;padding:26px 16px"><div style="font-size:40px"><b>数学Ⅰ</b></div><div style="font-size:15px;margin-top:8px">高等学校</div></div>`);
put("notebook", 670, 1434, 210, 300, `<div style="height:100%;background:#d8b03c;padding:26px 16px"><div style="background:#fbf8ee;border:2px solid #555;height:86px;padding:10px;font-size:24px" class="hand">英語</div></div>`);
put("festival", 896, 1462, 360, 509, `<div style="height:100%;background:radial-gradient(circle at 50% 62%,#f7d774 0 22%,#e98a4b 22% 24%,#d2553f 60%,#8f2f3f);color:#fff;text-align:center"><div style="padding-top:34px;font-size:78px;line-height:1.05;letter-spacing:6px"><b>文化祭</b></div><div style="font-size:25px;margin-top:10px">9月12日(土)・13日(日)</div><div style="position:absolute;left:0;right:0;top:262px;font-size:62px;color:#8f2f3f"><b>彩</b></div><div style="position:absolute;left:0;right:0;bottom:26px;font-size:23px">県立青葉台高等学校</div></div>`);
put("sort", 1272, 1462, 240, 170, `<div style="text-align:center;padding-top:26px;font-size:50px;color:#2f6b3e"><b>もえるごみ</b></div>`, "font-size:40px");
html[html.length - 1] = html[html.length - 1].replace("font-size:50px", "font-size:42px");
put("sort2", 1528, 1462, 240, 170, `<div style="text-align:center;padding-top:30px;font-size:42px;color:#2a5c94"><b>プラスチック</b></div>`);
html[html.length - 1] = html[html.length - 1].replace("font-size:42px", "font-size:36px");
put("broom", 1784, 1462, 250, 110, `<div style="text-align:center;font-size:36px;line-height:106px"><b>掃除用具入</b></div>`, "background:#f7f6ef");
put("names", 1272, 1650, 762, 60, `<div style="display:flex;height:100%">${Array.from({ length: 14 }, (_, i) => `<div style="flex:1;border:1px solid #999;text-align:center;font-size:30px;line-height:58px">${i + 1}</div>`).join("")}</div>`);

const page = (w, h, body, extra = "") => `<!doctype html><meta charset="utf-8"><style>${css}body{width:${w}px;height:${h}px;${extra}}</style>${body}`;
const size = 2048;
const sheets = { prints: [page(size, size, html.join("\n"), "background:#e8e4d8;"), regions] };
[regions, html] = [{}, []];
office(put);
sheets.office = [page(size, size, html.join("\n"), "background:#e8e4d8;"), regions];
[regions, html] = [{}, []];
special(put);
sheets.special = [page(size, size, html.join("\n"), "background:#e8e4d8;"), regions];

/* ---- the blackboard: 3.9 x 1.2 m ---- */
const [bw, bh] = [2048, 640];
const board = page(bw, bh, `
<canvas id="c" width="${bw}" height="${bh}" style="position:absolute;left:0;top:0"></canvas>
<svg width="0" height="0"><filter id="chalk" x="-2%" y="-5%" width="104%" height="110%"><feTurbulence type="fractalNoise" baseFrequency=".55" numOctaves="2" seed="4" result="n"/><feDisplacementMap in="SourceGraphic" in2="n" scale="3" result="d"/><feColorMatrix in="n" type="matrix" values="0 0 0 0 1 0 0 0 0 1 0 0 0 0 1 2.6 0 0 0 -.55" result="m"/><feComposite in="d" in2="m" operator="in"/></filter></svg>
<div class="hand" style="position:absolute;inset:0;filter:url(#chalk);color:#eef0e6">
 <div style="position:absolute;right:26px;top:34px;font-size:40px;writing-mode:vertical-rl;letter-spacing:6px">十月十六日(金)</div>
 <div style="position:absolute;right:26px;top:392px;font-size:31px;writing-mode:vertical-rl;letter-spacing:1px;white-space:nowrap">日直 佐野 田口</div>
 <div style="position:absolute;right:98px;top:20px;width:4px;height:600px;background:#eef0e6"></div>
 <div style="position:absolute;left:90px;top:44px;font-size:58px">二次関数のグラフ</div>
 <div style="position:absolute;left:92px;top:122px;width:480px;height:5px;background:#f2d56b"></div>
 <div style="position:absolute;left:100px;top:160px;font-size:50px;line-height:1.55">y = x² − 4x + 7<br>　= (x − 2)² + 3</div>
 <div style="position:absolute;left:100px;top:360px;font-size:46px;color:#f2d56b">頂点 (2, 3)</div>
 <div style="position:absolute;left:1240px;top:60px;font-size:44px;line-height:1.7">練習 p.84<br>① y = x² + 6x + 5<br>② y = −2x² + 8x</div>
 <div style="position:absolute;left:1240px;top:400px;font-size:42px;color:#f0a9a0">提出 月曜日まで!</div>
 <svg style="position:absolute;left:720px;top:60px" width="420" height="520"><path d="M20 440H400M90 505V20" stroke="#eef0e6" stroke-width="5"/><path d="M386 430L402 440L386 450M80 36L90 18L100 36" fill="none" stroke="#eef0e6" stroke-width="5"/><path d="M41 53Q220 607 399 53" fill="none" stroke="#f2d56b" stroke-width="6"/><path d="M220 330V440M90 330H220" stroke="#eef0e6" stroke-width="3" stroke-dasharray="12 9"/><g fill="#eef0e6" font-size="34"><text x="212" y="480">2</text><text x="58" y="342">3</text><path d="M82 183H98" stroke="#eef0e6" stroke-width="4"/><text x="58" y="195">7</text><text x="56" y="478">O</text><text x="384" y="482">x</text><text x="52" y="44">y</text></g></svg>
</div>
<script>
 const c=document.getElementById("c").getContext("2d");let s=9;const r=()=>(s=(s*16807)%2147483647)/2147483647;
 c.fillStyle="#2f5546";c.fillRect(0,0,${bw},${bh});
 // Clouds of dust, then the arcs of the eraser.
 for(let i=0;i<90;i++){const x=r()*${bw},y=r()*${bh},q=80+r()*260,g=c.createRadialGradient(x,y,0,x,y,q);g.addColorStop(0,"rgba(214,226,214,.035)");g.addColorStop(1,"rgba(214,226,214,0)");c.fillStyle=g;c.fillRect(0,0,${bw},${bh})}
 c.lineCap="butt";for(let i=0;i<70;i++){const x=r()*${bw},y=${bh}*(.25+r()*.7),q=160+r()*260,a=-Math.PI*(.95-r()*.3),w=46+r()*22;for(let k=0;k<14;k++){c.strokeStyle="rgba(220,230,220,"+(.004+r()*.022)+")";c.lineWidth=2+r()*4;c.beginPath();c.arc(x,y+q*.7,q+k*w/14,a,a+.5+r()*.35);c.stroke()}}
</script>`);

const FAR = 1024;
const far = `<!doctype html><style>body{margin:0;background:#0000;overflow:hidden}</style><canvas id="c" width="${FAR}" height="${FAR}"></canvas><script>(${paintFar})(document.getElementById("c").getContext("2d"))</script>`;

const work = fs.mkdtempSync(path.join(os.tmpdir(), "prints-"));
// `node make.mjs NAME...` draws only those.
const only = process.argv.slice(2);
function shoot(name, w, h, text, ...more) {
  if (only.length && !only.includes(name)) return;
  const source = path.join(work, name + ".html");
  fs.writeFileSync(source, text);
  const picture = path.join(out, name + ".png");
  execFileSync(browser, ["--headless=new", ...more, "--disable-gpu", "--hide-scrollbars", "--force-device-scale-factor=1", `--user-data-dir=${path.join(work, "profile")}`, "--virtual-time-budget=2000", `--window-size=${w},${h}`, `--screenshot=${picture}`, pathToFileURL(source).href], { stdio: "ignore", timeout: 60000 });
  console.log(name, fs.statSync(picture).size);
}
for (const [name, [atlas, places]] of Object.entries(sheets)) {
  shoot(name, size, size, atlas);
  fs.writeFileSync(path.join(out, name + ".json"), JSON.stringify({ size, regions: places }, null, 1) + "\n");
}
shoot("board", bw, bh, board);
shoot("far", FAR, FAR, far, "--default-background-color=00000000");
fs.rmSync(work, { recursive: true, force: true });
