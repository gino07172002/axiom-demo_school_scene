// The table of materials (docs/ACCEPTANCE.md, A2-1), read from the built models:
// `node acceptance/materials.mjs` writes docs/MATERIALS.md and exits with 1 when a material lacks a
// picture without a reason.
import fs from "node:fs";
import path from "node:path";

const root = path.join(import.meta.dirname, "..");
const folder = path.join(root, "content", "campus", "mesh");
const plain = [
  [/^glass/, "透明,純色"],
  [/^stain$/, "雨痕,疊在牆面上,只有透明度"],
  [/^(wire|net)$/, "網子,只有透明度"],
  [/^court\.lines$/, "地板上的線,疊在木地板上"],
  [/^tube\./, "燈管,自發光或純色"],
  [/^far/, "圍牆外的遠景,看不出起伏"],
  [/^twigs/, "鏤空的葉片,起伏由每片的法線帶"],
  [/^(ground\.worn|yard\.lines)$/, "疊在地面上的痕跡與白線,起伏由下面的地面帶"],
  [/^leaves\.fallen$/, "地上的落葉,鏤空,疊在路面上"],
  [/^leaves\./, "鏤空的葉片,起伏由每片的法線帶;粗糙度是定值"],
  [/^shade$/, "只投影、不顯示的葉片(TRIANGLES.md)"],
  [/^wheel$/, "鏤空的輪輻,只有幾公分寬"],
  [/\.contact$/, "接觸陰影片,只有透明度"],
];
const found = new Map();
for (const file of fs.readdirSync(folder).filter((f) => f.endsWith(".glb"))) {
  const data = fs.readFileSync(path.join(folder, file));
  const size = data.readUInt32LE(12);
  const g = JSON.parse(data.subarray(20, 20 + size));
  const picture = (t) => {
    if (!t) return null;
    const v = g.bufferViews[g.images[g.textures[t.index].source].bufferView];
    const at = 28 + size + (v.byteOffset ?? 0);
    if (data.toString("latin1", at + 1, at + 4) !== "PNG") throw new Error(file + ": not a PNG");
    return data.readUInt32BE(at + 16) + "×" + data.readUInt32BE(at + 20);
  };
  for (const m of g.materials ?? []) {
    const p = m.pbrMetallicRoughness ?? {};
    const name = m.name.replace(/\.\d{3}$/, "");
    const row = { base: picture(p.baseColorTexture), normal: picture(m.normalTexture), rough: picture(p.metallicRoughnessTexture), open: picture(m.occlusionTexture) };
    const old = found.get(name) ?? { ...row, open: new Set(), files: new Set() };
    if (row.open) old.open.add(row.open);
    old.files.add(file.replace(/^sign\..*/, "sign.*").replace(".glb", ""));
    found.set(name, old);
  }
}
let missing = 0;
const rows = [...found].sort(([a], [b]) => (a < b ? -1 : 1)).map(([name, r]) => {
  const why = plain.find(([test]) => test.test(name))?.[1] ?? "";
  if (!(r.base && r.normal && r.rough) && !why) {
    missing++;
    console.log("MISSING", name, r.base, r.normal, r.rough);
  }
  const files = [...r.files];
  return `| \`${name}\` | ${r.base ?? "—"} | ${r.normal ?? "—"} | ${r.rough ?? "—"} | ${[...r.open].join("、") || "—"} | ${files.slice(0, 3).join("、")}${files.length > 3 ? ` 等 ${files.length} 個` : ""} | ${why} |`;
});
fs.writeFileSync(
  path.join(root, "docs", "MATERIALS.md"),
  `# 材質表

由 \`node acceptance/materials.mjs\` 從建置好的 GLB 讀出,不要手改。貼圖都由 \`blender/surfaces.py\`(程式產生)與 \`textures/src/make.mjs\`(排版的印刷品)做出來,沒有第三方素材。

粗糙度與金屬度在同一張圖(綠、藍色版)。「遮蔽」是每個模型自己烘焙的環境遮蔽,用第二組 UV。

| 材質 | 底色 | 法線 | 粗糙度/金屬度 | 遮蔽 | 用在 | 沒有貼圖的理由 |
|---|---|---|---|---|---|---|
${rows.join("\n")}
`,
);
console.log(`${found.size} materials, ${missing} without a picture they should have`);
process.exit(missing ? 1 : 0);
