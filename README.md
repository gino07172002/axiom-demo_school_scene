# 校園場景(axiom-demo_school_scene)

以典型日本學校校舍為參考的遊戲用場景,用自研引擎 [Axiom](https://github.com/gino07172002/axiom-game-engine) 與自研介面 [Axiom UI](https://github.com/gino07172002/Axiom_UI) 製作。校名是虛構的,配置參考真實學校但不照抄平面。

整個校園是**一張無縫的地圖**:從教室下樓、穿過中庭、走進對面的昇降口,都在同一個世界裡,沒有載入畫面。

![標題畫面](docs/images/title.jpg)

同一間教室的四個時段:

| 早晨 | 中午 |
|---|---|
| ![早晨的教室](docs/images/classroom-morning.jpg) | ![中午的教室](docs/images/classroom-noon.jpg) |
| **黃昏** | **夜晚** |
| ![黃昏的教室](docs/images/classroom-evening.jpg) | ![夜晚開燈的教室](docs/images/classroom-night.jpg) |

| 早晨的走廊 | 中午的校舍 |
|---|---|
| ![早晨的走廊](docs/images/corridor-morning.jpg) | ![中午的校舍](docs/images/facade-noon.jpg) |
| **夜晚的校舍** | **黃昏的屋頂** |
| ![夜晚的校舍](docs/images/facade-night.jpg) | ![黃昏的屋頂](docs/images/roof-evening.jpg) |
| **樓梯間** | **生徒会室** |
| ![樓梯間](docs/images/stairs-noon.jpg) | ![生徒会室](docs/images/council-noon.jpg) |
| **教材室** | **男廁** |
| ![教材室](docs/images/store-noon.jpg) | ![男廁](docs/images/toilet-noon.jpg) |

管理棟的一樓與中庭:

| 昇降口 | 鞋櫃 |
|---|---|
| ![昇降口](docs/images/entrance-noon.jpg) | ![黃昏的鞋櫃](docs/images/lockers-evening.jpg) |
| **職員室** | **校長室** |
| ![職員室](docs/images/staff-noon.jpg) | ![校長室](docs/images/principal-noon.jpg) |
| **保健室** | **中庭** |
| ![保健室](docs/images/health-noon.jpg) | ![中庭](docs/images/court-morning.jpg) |

管理棟二、三樓的特別教室:

| 圖書室 | 音樂室 |
|---|---|
| ![圖書室](docs/images/library-noon.jpg) | ![音樂室的平台鋼琴](docs/images/music-noon.jpg) |
| **理科室** | **理科準備室** |
| ![理科室](docs/images/science-noon.jpg) | ![理科準備室](docs/images/prep-noon.jpg) |
| **家庭科室** | **電腦教室** |
| ![家庭科室](docs/images/kitchen-noon.jpg) | ![電腦教室](docs/images/computer-noon.jpg) |
| **夜晚的放送室** | **夜晚的視聽教室** |
| ![夜晚的放送室](docs/images/radio-night.jpg) | ![夜晚的視聽教室](docs/images/film-night.jpg) |

體育館,從教室棟與管理棟走有屋頂的渡り廊下過去:

| 主館 | 舞台 |
|---|---|
| ![早晨的體育館](docs/images/gym-morning.jpg) | ![舞台](docs/images/stage-noon.jpg) |
| **二樓環場走道** | **體育倉庫** |
| ![從二樓走道看主館](docs/images/gallery-evening.jpg) | ![體育倉庫](docs/images/gymstore-noon.jpg) |
| **男子更衣室** | **籃球部的部室** |
| ![更衣室](docs/images/changing-noon.jpg) | ![部室](docs/images/club-night.jpg) |
| **夜晚的主館** | **渡り廊下** |
| ![夜晚的體育館](docs/images/gym-night.jpg) | ![渡り廊下](docs/images/way-evening.jpg) |

泳池,在體育館南邊,池畔架高 1.3 m:

| 早晨的泳池 | 水面 |
|---|---|
| ![早晨的泳池](docs/images/pool-morning.jpg) | ![近看水面、池底的泳道線與光紋](docs/images/water-morning.jpg) |
| **淋浴** | **過濾機房** |
| ![打開的淋浴](docs/images/shower-noon.jpg) | ![過濾機房](docs/images/plant-noon.jpg) |
| **泳池的更衣室** | **夜晚** |
| ![泳池的更衣室](docs/images/poolroom-noon.jpg) | ![夜晚的泳池](docs/images/pool-night.jpg) |

校舍外面:正門與櫻花並木、校庭、球場、駐輪場,以及兩層的社團棟:

![從空中看校園](docs/images/above-noon.jpg)

| 櫻花並木 | 黃昏的正門 |
|---|---|
| ![櫻花並木](docs/images/avenue-noon.jpg) | ![黃昏的正門](docs/images/gate-evening.jpg) |
| **朝礼台與校舍** | **黃昏的校庭** |
| ![朝礼台](docs/images/podium-noon.jpg) | ![黃昏的校庭](docs/images/yard-evening.jpg) |
| **籃球場** | **夜晚的駐輪場** |
| ![籃球場](docs/images/hoops-noon.jpg) | ![駐輪場](docs/images/bikes-night.jpg) |
| **早晨的社團棟** | **輕音樂社** |
| ![社團棟](docs/images/clubs-morning.jpg) | ![輕音樂社](docs/images/band-morning.jpg) |

夜裡每間房的燈各自開關。關燈的房間只剩走廊和窗外的光,從外面也看得出哪幾間亮著:

| 部分房間關燈 | 關燈的教室 |
|---|---|
| ![夜晚的校舍,有些窗戶是暗的](docs/images/facade-odd.jpg) | ![關燈的教室,走廊的光從窗戶透進來](docs/images/classroom-dark.jpg) |

準心指到能用的東西時,右下角出現提示:

![右下角的開門提示](docs/images/prompt-door.jpg)

按 M 打開平面圖,黃色箭頭是現在的位置與方向。點建築物看各樓層,右側選樓層,點房間就會過去:

| 校園全圖 | 有好幾層的建築物 |
|---|---|
| ![校園全圖](docs/images/map-campus.jpg) | ![管理棟的平面圖,右側選樓層](docs/images/map-level.jpg) |

都是引擎的實際畫面,只裁掉上方的開發工具列。

## 目前進度

里程碑 M10,目前有兩棟三層校舍、體育館、泳池、社團棟與整片校庭:

- **教室棟**(三層,長 58.5 m):12 間教室、每層男女廁所與走廊洗手台、教材室、生徒会室、東西兩座樓梯,以及有水塔、冷氣室外機與圍網的屋頂。
- **管理棟**(三層,同樣長):
  - 一樓:昇降口、事務室、校長室、職員室、保健室、多目的廁所與給湯室。
  - 二樓:圖書室、放送室、美術室、家庭科室、電腦教室。
  - 三樓:理科室與準備室、音樂室與樂器庫、視聽教室。
- **體育館**:主館(籃球、排球、羽球的場地線,二樓環場走道)、舞台與兩側後台、體育倉庫、玄關、男女更衣室、兩間部室。
- **泳池**:25 m、六水道,可以下水走、從扶梯上岸;淋浴的水可以開關;男女更衣室、過濾機房、看台帳篷與救生椅。
- **社團棟**:兩層的輕鋼架建物,外走廊與外樓梯,七間社團教室(野球、足球、網球、田徑、輕音樂、攝影、漫畫),另有一間鎖著。
- **戶外**:正門與櫻花並木、駐輪場、校庭(一圈 200 m 的跑道、足球場、壘球擋網、朝礼台、單槓、沙坑)、網球場、籃球場,49 棵會隨風輕擺的樹,以及圍牆外的街道。
- 兩棟之間的**中庭**:步道、草地、灌木、長椅與校訓石碑。

所有房間都走得進去。能開門(包括廁所隔間)、能開關燈與淋浴。早晨、中午、黃昏、夜晚四個時段可以隨時切換:太陽、雲、影子和校內的時鐘在 3 秒內慢慢變過去,燈在天快黑時亮起。校舍由描述檔組成:換一間房間只要改一個字,寫錯時建置會拒絕並指出位置,見 [怎麼改校舍](docs/EXTENDING.md)。隱密空間在下一個里程碑,見 [計畫](docs/plan-school.md)。

整個校園約 53 萬個三角形,做法見 [怎麼減面而不改變畫面](docs/TRIANGLES.md)。

已知問題:

- 效能還沒確認達標。目標是 1805×950 下每格 33 ms 以內(GeForce MX150 筆電),但測試機一直過熱降頻,沒有一筆全速的樣本,實機高畫質只有 5–10 FPS。由降頻數據換算,全速時夜晚的教室與走廊約 30 ms,早晨的體育館約 37 ms、走廊約 49 ms,會超過目標。標題畫面可切到低畫質(關閉環境光遮蔽、燈光減半)。
- 鏡子的倒影模糊(引擎沒有平面反射,E-10)。泳池水面的倒影只有天空、雲和四周的牆,看不到人和救生椅(E-48)。
- 白天和黃昏開燈時,同時只算得起最近的 6 盞(E-03),遠處的房間不會亮;家具也擋不住這些燈的光。夜晚沒有這個問題:夜裡的燈光是事先算好的圖。
- 夜裡開關燈是一次跳過去,不會淡入;打開的門也不會多放光進來。

## 操作

| 按鍵 | 動作 |
|---|---|
| 滑鼠、方向鍵 | 看 |
| W A S D | 走 |
| Shift | 跑 |
| E、滑鼠左鍵 | 使用準心指到的東西(門、電燈開關) |
| T | 切換時段 |
| M | 打開或關閉平面圖 |
| Backspace | 回到標題 |
| Esc | 暫停 |

標題畫面可選「自由移動」、「導覽模式」或「校園地圖」。手把:左右搖桿移動與看,A 使用、Y 切換時段、Back 平面圖、B 回到標題。

## 建置

需要 Windows、Rust(`x86_64-pc-windows-gnu`)、Node 24 與 Blender 4.5。重做印刷品貼圖另外需要 Chrome 或 Edge。

引擎以 commit 釘在 `Cargo.toml`,cargo 會自己從 GitHub 抓。第一次要編整個引擎,在作者的電腦上約 12–25 分鐘。

> `scripts/env.ps1`(Rust 工具鏈)與 `scripts/build.ps1`(Blender)裡的路徑是作者電腦上的,在別的電腦請改成自己的。

```powershell
node audio/render.mjs          # 音樂與音效(約 1 分鐘)
scripts/build.ps1 -Kit         # Blender 模組、夜裡的燈光與世界(約 20 分鐘;只改描述檔時不加 `-Kit`)
scripts/build.ps1 -Light       # 只重算夜裡的燈光(房間裡的位置或燈改了的時候)
cargo run -p school-app        # 開始玩
scripts/verify.ps1             # 不開視窗,自動走 26 條路線:樓梯到屋頂、門、開關、中庭到昇降口、管理棟、體育館、泳池與社團棟的每間房間、正門到球場、平面圖與快速移動等
scripts/shots.ps1              # 固定機位截圖
node acceptance/lights.mjs     # 產生時段切換、逐房開關燈的拍攝腳本
node acceptance/coplanar.mjs   # 找出會閃爍的重疊表面
node acceptance/visible.mjs    # 幾個視角送出多少、看得到多少
node acceptance/materials.mjs  # 檢查每種材質的貼圖,更新 docs/MATERIALS.md
acceptance/extend.ps1          # 在副本上換房間、加樓層、加一棟並走一遍,再確認寫錯會被拒絕
acceptance/live.ps1            # 操作真實視窗並截圖(`-Map` 只測平面圖)
acceptance/perf.ps1            # 幀時間,同時記錄 GPU 時脈
node acceptance/cpu.mjs        # 處理器每格的時間花在哪個階段
```

`content/campus`、`audio/*.wav` 都由腳本產生,不進版控。

## 怎麼換、怎麼加

步驟與檢查項目見 [docs/EXTENDING.md](docs/EXTENDING.md)。

| 想做的事 | 改哪裡 |
|---|---|
| 換成另一種房間、加一間 | `site/floors/*.json` 的 `bays` |
| 加一層樓 | `site/buildings/*.json` 的 `floors` |
| 加一棟 | `site/campus.json` 的 `buildings`;房間大小不一的建物(像體育館)用 `spaces` |
| 改某種房間裡的門、燈、開關、擺設 | `kit/rooms/*.json` |
| 換某個模組的模型 | `blender/` 裡同名的函式,再跑 `scripts/build.ps1 -Kit -Only 名稱` |
| 改材質 | `blender/surfaces.py` |
| 改海報、通知、板書、窗外街景 | `textures/src/make.mjs`(管理棟一樓的在 `office.mjs`,特別教室的在 `special.mjs`),執行後再跑 `scripts/build.ps1 -Kit` |
| 改時段、時鐘、導覽路線、出生點 | `site/presentation.json` |
| 改雲、日月、星星 | `site/shaders/sky.wgsl` 與 `textures/src/sky.mjs` |
| 換音樂或音效 | `audio/` 放同名的 WAV,或改 `audio/sounds.json` |

改完 JSON 跑 `scripts/build.ps1` 即可,不必動程式。

## 文件

- [研究:對標學校與尺寸依據](docs/RESEARCH.md)
- [設計與里程碑](docs/plan-school.md)
- [驗收標準](docs/ACCEPTANCE.md)
- [怎麼減面而不改變畫面](docs/TRIANGLES.md)
- [材質表](docs/MATERIALS.md)
- [引擎與 UI 的功能缺口](docs/ENGINE-GAPS.md)
- [大場景:一般引擎怎麼做,Axiom 還缺什麼](docs/ENGINE-LARGE-SCENES.md)
- [工作紀錄](WORKLOG.md)

## 素材來源

- 模型、材質、夜裡的燈光:本 repo 的 Blender 與 NumPy 腳本產生,沒有第三方貼圖。雲與星星由 [sky.mjs](textures/src/sky.mjs)、水面的波紋由 [water.py](textures/src/water.py) 算出。
- 音樂:Gemini(`agy -p`)作曲的樂譜 [after_class.json](audio/score/after_class.json),由 `audio/render.mjs` 算繪。
- 文化祭海報:codex 生成。其他張貼物、板書、書背與街景:本 repo 的 [make.mjs](textures/src/make.mjs) 用 HTML 與 Canvas 排版,印刷品與板書已進版控。
- 門牌與校訓的字形:BIZ UDGothic,只輸出用到的字的外框。
