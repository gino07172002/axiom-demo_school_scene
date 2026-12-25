# 校園場景(axiom-demo_school_scene)

以典型日本學校校舍為參考的遊戲用場景,用自研引擎 [Axiom](https://github.com/gino07172002/axiom-game-engine) 與自研介面 [Axiom UI](https://github.com/gino07172002/Axiom_UI) 製作。校名是虛構的,配置參考真實學校但不照抄平面。

整個校園是**一張無縫的地圖**:從後庭走進校舍、上樓、進教室,都在同一個世界裡,沒有載入畫面。

![標題畫面](docs/images/title.jpg)

| 早晨 | 夜晚 |
|---|---|
| ![早晨的教室](docs/images/classroom-morning.jpg) | ![夜晚開燈的教室](docs/images/classroom-night.jpg) |
| ![早晨的走廊](docs/images/corridor-morning.jpg) | ![夜晚的校舍](docs/images/facade-night.jpg) |

準心指到能用的東西時,右下角出現提示:

![右下角的開門提示](docs/images/prompt-door.jpg)

都是引擎的實際畫面,只裁掉上方的開發工具列。

## 目前進度

里程碑 M2:一棟兩層校舍的西段(4 間教室、走廊、樓梯、後門、可上去的屋頂)。能走、能開門、能開關燈,有早晨與夜晚兩個時段。校舍由描述檔組成:換一間房間只要改一個字,寫錯時建置會拒絕並指出位置,見 [怎麼改校舍](docs/EXTENDING.md)。其餘房間、樹木、另外兩個時段與隱密空間在後續里程碑,見 [計畫](docs/plan-school.md)。

已知問題:

- 效能還沒確認達標。在 GeForce MX150 筆電、1440×900 下,機器涼的時候約 28–38 FPS;GPU 過熱降頻(1480 MHz 降到 139 MHz)時會掉到 5–10 FPS。目標是 1805×950 下每格 33 ms 以內,全速下還沒量到,由降頻時的數據換算,最重的教室夜景約 33 ms,低畫質約 15 ms。標題畫面可切到低畫質(關閉環境光遮蔽、燈光減半)。
- 燈光會穿牆(引擎還沒有局部光的陰影),目前只讓同一層樓的燈發光來遮掩。

## 操作

| 按鍵 | 動作 |
|---|---|
| 滑鼠、方向鍵 | 看 |
| W A S D | 走 |
| Shift | 跑 |
| E、滑鼠左鍵 | 使用準心指到的東西(門、電燈開關) |
| T | 切換時段 |
| M | 回到標題 |
| Esc | 暫停 |

標題畫面可選「自由移動」或「導覽模式」。

## 建置

需要 Windows、Rust(`x86_64-pc-windows-gnu`)、Node 24 與 Blender 4.5。

引擎以 commit 釘在 `Cargo.toml`,cargo 會自己從 GitHub 抓。第一次要編整個引擎,在作者的電腦上約 12–25 分鐘。

> `scripts/env.ps1`(Rust 工具鏈)與 `scripts/build.ps1`(Blender)裡的路徑是作者電腦上的,在別的電腦請改成自己的。

```powershell
node audio/render.mjs          # 音樂與音效(約 1 分鐘)
scripts/build.ps1 -Kit         # Blender 模組與世界(約 20 秒)
cargo run -p school-app        # 開始玩
scripts/verify.ps1             # 不開視窗,自動走一遍樓梯到屋頂、門、開關、後門、桌間走道
scripts/shots.ps1              # 固定機位截圖
node acceptance/coplanar.mjs   # 找出會閃爍的重疊表面
acceptance/extend.ps1          # 在副本上換房間、加樓層、加一棟並走一遍,再確認寫錯會被拒絕
acceptance/live.ps1            # 操作真實視窗並截圖
acceptance/perf.ps1            # 幀時間,同時記錄 GPU 時脈
```

`content/campus`、`audio/*.wav` 都由腳本產生,不進版控。

## 怎麼換、怎麼加

步驟與檢查項目見 [docs/EXTENDING.md](docs/EXTENDING.md)。

| 想做的事 | 改哪裡 |
|---|---|
| 換成另一種房間、加一間 | `site/floors/*.json` 的 `bays` |
| 加一層樓 | `site/buildings/*.json` 的 `floors` |
| 加一棟 | `site/campus.json` 的 `buildings` |
| 改某種房間裡的門、燈、開關、擺設 | `kit/rooms/*.json` |
| 換某個模組的模型 | `blender/kit.py` 裡同名的函式,再跑 `scripts/build.ps1 -Kit -Only 名稱` |
| 改材質 | `blender/surfaces.py` |
| 改時段、導覽路線、出生點 | `site/presentation.json` |
| 換音樂或音效 | `audio/` 放同名的 WAV,或改 `audio/sounds.json` |

改完 JSON 跑 `scripts/build.ps1` 即可,不必動程式。

## 文件

- [研究:對標學校與尺寸依據](docs/RESEARCH.md)
- [設計與里程碑](docs/plan-school.md)
- [驗收標準](docs/ACCEPTANCE.md)
- [引擎與 UI 的功能缺口](docs/ENGINE-GAPS.md)
- [工作紀錄](WORKLOG.md)

## 素材來源

- 模型、材質:本 repo 的 Blender 與 NumPy 腳本產生,沒有第三方貼圖。
- 音樂:Gemini(`agy -p`)作曲的樂譜 [after_class.json](audio/score/after_class.json),由 `audio/render.mjs` 算繪。
- 海報:codex 生成。
- 門牌與校訓的字形:BIZ UDGothic,只輸出用到的字的外框。
