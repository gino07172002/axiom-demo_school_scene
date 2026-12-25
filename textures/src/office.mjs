// What is printed and written in the administration building: textures/office.png, drawn by make.mjs.
const pick = (seed) => { let s = seed; return () => (s = (s * 16807) % 2147483647) / 2147483647; };

function lockers(seed, year) {
  const r = pick(seed);
  let out = "";
  for (let row = 0; row < 5; row++)
    for (let i = 0; i < 10; i++) {
      const [x, y, no] = [i * 100, row * 93.6, row * 10 + i + 1];
      const open = r() < 0.16, shade = 0.94 + 0.07 * r();
      const shoe = (dx, color) => `<div style="position:absolute;left:${dx}px;bottom:9px;width:31px;height:30px;border-radius:14px 14px 5px 5px;background:linear-gradient(#0000 55%,#0006),${color}"></div><div style="position:absolute;left:${dx + 5}px;bottom:26px;width:21px;height:12px;border-radius:10px;background:#1b1815"></div>`;
      const color = ["#efefe9", "#efefe9", "#3b2a20", "#30353f", "#20201f"][Math.floor(r() * 5)];
      out += open
        ? `<div style="position:absolute;left:${x}px;top:${y}px;width:100px;height:93.6px;background:linear-gradient(#120f0c,#3a3026 80%,#5a4a38 81%)">${r() < 0.8 ? shoe(15, color) + shoe(50, color) : ""}</div>`
        : `<div style="position:absolute;left:${x + 5}px;top:${y + 5}px;width:90px;height:84px;background:linear-gradient(#fff3,#0000 12%,#0000 88%,#0003),rgb(${[214, 205, 180].map((v) => Math.round(v * shade)).join()});box-shadow:0 0 5px #0009"><div style="position:absolute;left:26px;top:9px;width:38px;height:17px;background:#fbfaf3;font-size:13px;line-height:17px;white-space:nowrap;text-align:center">${year}-${no}</div><div style="position:absolute;left:30px;bottom:12px;width:30px;height:9px;border-radius:5px;background:linear-gradient(#5b564b,#a19a88)"></div></div>`;
    }
  return `<div style="position:absolute;inset:0;background:#2a231c">${out}</div>`;
}

const week = ["日", "月", "火", "水", "木", "金", "土"];
const plans = {
  1: "衣替え", 2: "職員会議 16:00", 5: "朝会 / 委員会", 6: "PTA役員会", 7: "内科検診 2年", 8: "生徒総会 6限", 9: "漢字検定", 13: "中間考査", 14: "中間考査", 15: "中間考査", 16: "避難訓練 3限",
  19: "教育実習 始", 20: "生徒会選挙", 21: "職員会議 16:00", 22: "清掃活動", 23: "進路説明会 14:00", 26: "学校保健委員会", 27: "授業公開週間", 28: "授業公開週間", 29: "部長会", 30: "合唱練習 始",
};
function month() {
  let cells = "";
  for (let d = 1; d <= 31; d++) {
    const [col, row] = [(d + 3) % 7, Math.floor((d + 3) / 7)];
    const ink = ["#22284f", "#22284f", "#a3271f", "#1d5a37"][(d * 7) % 4];
    cells += `<div style="position:absolute;left:${col * 158}px;top:${74 + row * 82}px;width:158px;height:82px;border:2px solid #7e8a93;padding:2px 6px"><span style="font-size:20px;color:${col === 0 ? "#b8332a" : col === 6 ? "#2a5c94" : "#333"}">${d}</span><div class="hand" style="font-size:19px;line-height:1.15;color:${ink};transform:rotate(${((d * 5) % 5) - 2}deg)">${plans[d] ?? ""}</div></div>`;
  }
  return `<div style="position:absolute;left:10px;top:4px;font-size:30px"><b>10月 行事予定</b></div>
  ${week.map((w, i) => `<div style="position:absolute;left:${i * 158}px;top:42px;width:158px;height:32px;border:2px solid #7e8a93;text-align:center;font-size:20px;background:#dfe7ea">${w}</div>`).join("")}${cells}
  <div class="hand" style="position:absolute;left:1130px;top:8px;width:360px;font-size:24px;line-height:1.55;color:#22284f"><b style="font-size:27px">連絡</b><br>・提出 成績入力 23日<br>・鍵は必ず戻すこと<br><span style="color:#a3271f">・火気 戸締り 当番 上野</span><br>・コピー用紙 節約<br><br><b style="font-size:27px">出張</b><br>8日 大川(研究会)<br>21日 北村(県庁)<br><br><b style="font-size:27px">年休</b><br>9日 石田　16日 中西</div>
  <div style="position:absolute;left:1118px;top:6px;width:3px;height:480px;background:#7e8a93"></div>`;
}

function plan() {
  const room = (x, y, w, h, name, color = "#f7f4e8") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${color}" stroke="#3b4a52" stroke-width="2.5"/><text x="${x + w / 2}" y="${y + h / 2 + 5}" text-anchor="middle" font-size="${name.length * 14 > w ? Math.floor((w - 4) / name.length) : 14}">${name}</text>`;
  const row = (y, rooms) => { let x = 40; return rooms.map(([w, name, color]) => { const s = room(x, y, w * 50, 52, name, color); x += w * 50; return s; }).join(""); };
  const [stair, wc] = ["#d8dde0", "#cfe3ea"];
  return `<div style="background:#2f5d57;color:#fff;font-size:30px;padding:6px 20px"><b>校舎案内図</b><span style="font-size:17px;margin-left:18px">県立青葉台高等学校</span></div>
  <svg width="760" height="440" style="display:block" font-family="BIZ UDPGothic" fill="#222">
  <text x="40" y="28" font-size="18" font-weight="bold">管理棟 1階</text>${row(38, [[1, "階段", stair], [3, "昇降口", "#f3dfb4"], [1, "事務室"], [1, "校長室"], [3, "職員室"], [2, "保健室", "#f2d5d5"], [1, "WC", wc], [1, "階段", stair]])}
  <text x="40" y="128" font-size="18" font-weight="bold">本館</text>
  ${["3階", "2階", "1階"].map((f, i) => `<text x="8" y="${170 + i * 72}" font-size="15">${f}</text>${row(138 + i * 72, [[1, "階段", stair], [2, `${3 - i}-1`], [2, `${3 - i}-2`], [1, "男WC", wc], [1, "女WC", wc], [2, `${3 - i}-3`], [2, `${3 - i}-4`], [1, i ? "教材室" : "生徒会室"], [1, "階段", stair]])}`).join("")}
  <circle cx="165" cy="101" r="8" fill="#c8372d"/><text x="180" y="107" font-size="15" fill="#c8372d" font-weight="bold">現在地</text>
  <text x="40" y="378" font-size="14">グラウンド・体育館・プールは 本館の東側へお回りください。</text><text x="40" y="402" font-size="14">来校の方は 事務室で受付をお願いします。</text><path d="M716 400V366M708 376L716 364L724 376" stroke="#222" stroke-width="3" fill="none"/><text x="709" y="420" font-size="15">北</text></svg>`;
}

const landolt = (x, y, d, way) => `<g transform="translate(${x} ${y}) rotate(${way * 90}) scale(${d / 5})"><circle r="2" fill="none" stroke="#111"/><rect x="1.2" y="-.5" width="1.6" height="1" fill="#f6f5ef"/></g>`;
function eyes() {
  const rows = [[0.1, 78, 1], [0.2, 52, 2], [0.3, 36, 3], [0.4, 29, 3], [0.5, 24, 4], [0.6, 20, 4], [0.7, 17, 5], [0.8, 15, 5], [0.9, 13, 5], [1.0, 12, 5], [1.2, 10, 5], [1.5, 8, 5]];
  let y = 40, out = "";
  rows.forEach(([v, d, n], i) => {
    y += d / 2;
    for (let k = 0; k < n; k++) out += landolt(120 + (k - (n - 1) / 2) * (150 / Math.max(n - 1, 2.2)) + (n === 1 ? 0 : 0), y, d, (i * 3 + k * 5 + 1) % 4);
    out += `<text x="8" y="${y + 5}" font-size="13">${v.toFixed(1)}</text>`;
    y += d / 2 + 23;
  });
  return `<svg width="240" height="675" style="background:#f6f5ef"><text x="120" y="22" text-anchor="middle" font-size="16">視力検査表 (5m用)</text>${out}</svg>`;
}

function head(i) {
  const hair = ["#1d1b19", "#8d8a85", "#5d5a56", "#24211f", "#a9a6a0", "#3a3734"][i];
  const w = [27, 29, 26, 28, 27, 25][i];
  return `<svg width="140" height="181"><defs><radialGradient id="b${i}" cy=".35"><stop offset="0" stop-color="#b9b3a6"/><stop offset="1" stop-color="#7d776c"/></radialGradient><linearGradient id="s${i}"><stop offset="0" stop-color="#d9cfbf"/><stop offset="1" stop-color="#a3998a"/></linearGradient><filter id="f${i}"><feGaussianBlur stdDeviation=".9"/></filter></defs>
  <rect width="140" height="181" fill="url(#b${i})"/><g filter="url(#f${i})"><path d="M6 181C8 142 34 130 56 124H84C106 130 132 142 134 181Z" fill="#26272b"/><path d="M56 124L70 162L84 124Z" fill="#e9e5da"/><path d="M66 131H74L77 160L70 170L63 160Z" fill="${["#4a3a3a", "#39424e", "#43433a", "#3a3f4a", "#4b4440", "#383838"][i]}"/><rect x="59" y="100" width="22" height="28" fill="#b3a898"/>
  <ellipse cx="70" cy="80" rx="${w}" ry="36" fill="url(#s${i})"/><path d="M${70 - w - 2} 78C${68 - w} 34 ${72 + w} 34 ${72 + w} 78C${66 + w} 62 ${60 + w / 2} 56 70 56S${74 - w} 62 ${70 - w - 2} 78Z" fill="${hair}"/>
  <path d="M55 78h10M75 78h10" stroke="#3a342e" stroke-width="2.6"/><path d="M54 72h12M74 72h12" stroke="${hair}" stroke-width="2"/><path d="M69 82L67 92H73" stroke="#8a7f70" stroke-width="2" fill="none"/><path d="M61 101H79" stroke="#7a5f55" stroke-width="2.4"/>${i % 2 ? `<path d="M52 74h15v9H52zM73 74h15v9H73zM67 77h6" fill="none" stroke="#222" stroke-width="1.6"/>` : ""}</g></svg>`;
}

const award = (title, text) => `<div style="height:100%;background:#f4ecd2;border:5px double #b08a3c;outline:3px solid #cfae62;outline-offset:-11px;text-align:center;padding-top:13px;font-family:'Yu Mincho'"><b style="font-size:24px;letter-spacing:10px">${title}</b><p style="font-size:8px;line-height:1.5;padding:4px 24px">${text}</p><div style="position:absolute;right:26px;bottom:15px;width:18px;height:18px;border:2px solid #b2322a"></div></div>`;
const sheetOf = (title, body) => `<div style="padding:12px 13px"><div style="font-size:13px;text-align:center;border-bottom:1px solid #444;padding-bottom:4px;margin-bottom:5px"><b>${title}</b></div>${body}</div>`;
const bars = (n, seed) => { const r = pick(seed); return Array.from({ length: n }, () => `<div style="height:3px;margin:6px 0;background:#8b8e93;width:${60 + 40 * r()}%"></div>`).join(""); };
const grid = (rows, cols, seed) => { const r = pick(seed); return `<table>${Array.from({ length: rows }, (_, i) => `<tr>${Array.from({ length: cols }, (_, k) => `<td style="font-size:7px;padding:0;height:11px">${i ? (k ? Math.floor(40 + r() * 60) : i) : "番国数英理社"[k] ?? ""}</td>`).join("")}</tr>`).join("")}</table>`; };
const poster = (title, color, body) => `<div style="height:100%;background:#fbf9f0"><div style="background:${color};color:#fff;font-size:25px;text-align:center;padding:11px 0"><b>${title}</b></div><div style="padding:12px 16px">${body}</div></div>`;
const tile = (color, a, b) => `<div style="display:flex;gap:10px;align-items:center;margin:8px 0"><div style="width:44px;height:44px;border-radius:50%;background:${color};color:#fff;font-size:23px;line-height:44px;text-align:center;flex:none"><b>${a}</b></div><div style="font-size:14px;line-height:1.35">${b}</div></div>`;

export function office(put) {
  put("lockers", 8, 8, 1000, 468, lockers(17, "1"));
  put("lockers.b", 1024, 8, 1000, 468, lockers(71, "2"));
  put("month", 8, 492, 1500, 492, month(), "background:#f4f5f1");
  put("eyes", 1524, 492, 240, 675, eyes());
  put("wheelchair", 1780, 492, 240, 268, `<svg width="240" height="268" style="background:#1f5fa8"><g fill="none" stroke="#fff" stroke-width="15" stroke-linecap="round" stroke-linejoin="round"><path d="M104 88V150H160L182 200L202 192"/><path d="M106 114H150"/><path d="M84 124A54 54 0 1 0 152 190"/></g><circle cx="104" cy="54" r="17" fill="#fff"/></svg>`);
  put("notice.call", 1780, 776, 240, 144, `<div style="height:100%;background:#fff;border:7px solid #c8372d;text-align:center;padding-top:14px"><div style="font-size:33px;color:#c8372d"><b>非常呼出</b></div><div style="font-size:17px;margin-top:8px">緊急のとき 押してください</div></div>`);
  put("notice.visit", 1780, 936, 248, 184, `<div style="height:100%;border:5px solid #2f5d57;text-align:center;padding-top:12px"><div style="font-size:23px;color:#2f5d57"><b>来校者の方へ</b></div><div style="font-size:14px;line-height:1.75;margin-top:7px">受付簿にご記入のうえ<br>名札をお付けください<br>御用の方は ベルを<br>鳴らしてください</div></div>`);
  put("plan", 8, 1000, 760, 496, plan(), "background:#fdfcf6");
  put("landscape", 784, 1000, 560, 346, `<svg width="560" height="346"><defs><linearGradient id="sky" x2="0" y2="1"><stop offset="0" stop-color="#7f9fb5"/><stop offset=".6" stop-color="#e8d9b8"/></linearGradient><filter id="oil"><feTurbulence baseFrequency=".035 .06" numOctaves="3" seed="8"/><feDisplacementMap in="SourceGraphic" scale="16"/></filter></defs><rect width="560" height="346" fill="url(#sky)"/><g filter="url(#oil)"><path d="M-20 190L90 110L170 165L290 70L420 170L500 120L600 190V360H-20Z" fill="#6f8794"/><path d="M-20 230Q120 170 280 215T600 200V360H-20Z" fill="#5d7a4e"/><path d="M-20 270Q180 235 330 262T600 250V360H-20Z" fill="#a9a04f"/><path d="M250 360Q300 300 285 262Q283 250 300 240" stroke="#c9d6d6" stroke-width="22" fill="none"/>${[40, 90, 420, 470, 520].map((x, i) => `<ellipse cx="${x}" cy="${236 - (i % 2) * 12}" rx="24" ry="42" fill="${["#3f5b36", "#b0702f", "#47653a", "#c08a35", "#3b5533"][i]}"/>`).join("")}</g></svg>`);
  put("ruler", 1484, 1000, 24, 940, Array.from({ length: 98 }, (_, i) => `<div style="position:absolute;right:0;bottom:${i * 9.59}px;width:${i % 5 ? 7 : 13}px;height:1.5px;background:#222"></div>${i % 10 ? "" : `<div style="position:absolute;left:0;bottom:${i * 9.59 + 1}px;font-size:9px">${i * 2}</div>`}`).join(""), "background:#f7f3d9");
  put("trays", 784, 1362, 690, 330, Array.from({ length: 45 }, (_, i) => { const r = pick(i * 7919 + 105)(); return `<div style="position:absolute;left:${(i % 9) * 76.6}px;top:${Math.floor(i / 9) * 66}px;width:76.6px;height:66px;border:4px solid #d9dbd8;background:linear-gradient(#17191b,#33383b 70%)"><div style="position:absolute;left:5px;right:5px;bottom:0;height:${8 + 30 * r}px;background:repeating-linear-gradient(#f0eee4 0 3px,#c9c6ba 3px 4px)"></div><div style="position:absolute;left:14px;right:14px;top:-3px;height:12px;background:#fff;font-size:9px;line-height:12px;text-align:center">${["青木", "石田", "上野", "大川", "北村", "佐野", "田口", "中西", "野村", "橋本", "藤井", "松田", "森", "山本", "渡辺"][i % 15]}</div></div>`; }).join(""), "background:#d9dbd8");
  ["校長室だより 案", "学年会 資料", "備品 点検表"].forEach((title, i) => put("sheet." + "abc"[i], 8 + i * 190, 1512, 180, 255, sheetOf(title, i === 1 ? grid(16, 6, 9) : bars(8, 3 + i) + (i ? grid(9, 5, 4) : bars(12, 8)))));
  put("award.a", 584, 1512, 184, 132, award("賞状", "全国高等学校総合文化祭 優秀賞<br>県立青葉台高等学校 合唱部<br>日頃の努力を認め ここに賞します"));
  put("award.b", 584, 1660, 184, 132, award("感謝状", "地域清掃活動に長年にわたり<br>尽力されました ここに深く<br>感謝の意を表します"));
  put("keys", 900, 1708, 230, 230, Array.from({ length: 42 }, (_, i) => { const [x, y] = [(i % 7) * 32 + 4, Math.floor(i / 7) * 38 + 2]; return `<div style="position:absolute;left:${x}px;top:${y}px;width:26px;height:9px;background:#fff;font-size:6.5px;line-height:9px;text-align:center">${["1-1", "1-2", "理科", "音楽", "美術", "体育", "放送"][i % 7]}</div>${(i * 11) % 9 ? `<div style="position:absolute;left:${x + 9}px;top:${y + 10}px;width:9px;height:9px;border:2px solid #9a8a4c;border-radius:50%"></div><div style="position:absolute;left:${x + 12}px;top:${y + 19}px;width:3px;height:13px;background:#9a8a4c"></div><div style="position:absolute;left:${x + 4}px;top:${y + 19}px;width:7px;height:14px;background:${["#c8372d", "#2f6ea5", "#d9a12f"][i % 3]}"></div>` : ""}`; }).join(""), "background:#b9c0bd");
  for (let i = 0; i < 6; i++) put("head." + i, 8 + i * 148, 1856, 140, 181, head(i));
  put("notice.heat", 1140, 1708, 234, 332, poster("熱中症に注意", "#d2653a", tile("#3f86b8", "水", "のどがかわく前に<br>こまめに水分補給") + tile("#4d9a6a", "休", "暑い日の部活動は<br>30分ごとに休憩") + tile("#d9a12f", "帽", "屋外では帽子<br>かぶりましょう") + `<p style="font-size:14px;border-top:2px dashed #d2653a;padding-top:8px">気分が悪いときは<br>すぐに保健室へ</p>`));
  put("screen.table", 1524, 1184, 250, 150, `<div style="height:100%;background:#fff"><div style="height:13px;background:#1f7246"></div><div style="height:15px;background:#e6e8e6"></div><div style="font-size:7px">${grid(11, 6, 21).replaceAll("height:11px", "height:10px")}</div></div>`);
  put("screen.mail", 1782, 1184, 250, 150, `<div style="height:100%;background:linear-gradient(90deg,#24507e 0 62px,#f7f8fa 62px 146px,#fff 146px)"><div style="position:absolute;left:68px;top:8px;width:72px">${bars(13, 31)}</div><div style="position:absolute;left:154px;top:12px;width:88px">${bars(11, 77)}</div></div>`);
  put("screen.off", 1524, 1350, 250, 150, `<div style="height:100%;background:linear-gradient(150deg,#22272b,#0d0f11 45%,#15191c)"></div>`);
  put("notice.staff", 1782, 1350, 250, 178, `<div style="height:100%;border:4px solid #a3271f;padding:9px 12px"><div style="font-size:18px;text-align:center;color:#a3271f"><b>個人情報の取扱い</b></div><div style="font-size:12.5px;line-height:1.75;margin-top:4px">・答案を机上に置かない<br>・離席時は画面をロック<br>・USBメモリ 持出し禁止<br>・退勤時 施錠を確認</div></div>`);
  put("notice.shoes", 1524, 1544, 240, 340, poster("上履きのきまり", "#2f6ea5", tile("#2f6ea5", "一", "土足は タイルまで") + tile("#2f6ea5", "二", "靴のかかとを<br>踏まない") + tile("#2f6ea5", "三", "下駄箱の扉は<br>きちんと閉める") + `<p style="font-size:15px;text-align:center;margin-top:12px;color:#2f6ea5"><b>美化委員会</b></p>`));
  put("notice.wash", 1782, 1544, 240, 340, poster("正しい手洗い", "#3b8f8a", ["手のひら", "手のこう", "指先とつめ", "指のあいだ", "手くび"].map((t, i) => `<div style="display:flex;gap:9px;align-items:center;margin:7px 0"><div style="width:32px;height:32px;border-radius:8px;background:#cfe7e4;color:#25645f;font-size:19px;line-height:32px;text-align:center">${i + 1}</div><div style="font-size:16px">${t}</div></div>`).join("") + `<p style="font-size:14px;text-align:center;border-top:2px dashed #3b8f8a;padding-top:8px">30秒かけて ていねいに</p>`));
}
