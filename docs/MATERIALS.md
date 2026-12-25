# 材質表

由 `node acceptance/materials.mjs` 從建置好的 GLB 讀出,不要手改。貼圖都由 `blender/surfaces.py`(程式產生)與 `textures/src/make.mjs`(排版的印刷品)做出來,沒有第三方素材。

粗糙度與金屬度在同一張圖(綠、藍色版)。「遮蔽」是每個模型自己烘焙的環境遮蔽,用第二組 UV。

| 材質 | 底色 | 法線 | 粗糙度/金屬度 | 遮蔽 | 用在 | 沒有貼圖的理由 |
|---|---|---|---|---|---|---|
| `alu` | 128×128 | 128×128 | 128×128 | 1024×1024、512×512 | art.fit、classroom.fit、classroom.shell 等 14 個 |  |
| `asphalt` | 512×512 | 512×512 | 512×512 | — | site.ground |  |
| `bin.blue` | 128×128 | 128×128 | 128×128 | 1024×1024 | classroom.desks、classroom.fit |  |
| `black` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 4 個 |  |
| `board` | 1024×320 | 256×256 | 256×256 | 1024×1024 | classroom.fit |  |
| `ceiling.board` | 512×512 | 512×512 | 512×512 | 512×512 | classroom.shell、corridor.exit、corridor.window 等 5 個 |  |
| `cement` | 512×512 | 512×512 | 512×512 | — | base.bay、base.east、base.west 等 8 個 |  |
| `chair.back` | 512×512 | 512×512 | 512×512 | — | classroom.desks |  |
| `chalkboard` | 512×512 | 512×512 | 512×512 | — | art.fit |  |
| `classroom.desks.contact` | 1024×1024 | — | — | — | classroom.desks | 接觸陰影片,只有透明度 |
| `classroom.desks.far.contact` | 1024×1024 | — | — | — | classroom.desks.far | 接觸陰影片,只有透明度 |
| `classroom.fit.contact` | 512×512 | — | — | — | classroom.fit | 接觸陰影片,只有透明度 |
| `cloth.grey` | 256×256 | 256×256 | 256×256 | 1024×1024 | classroom.desks、classroom.fit |  |
| `cloth.navy` | 256×256 | 256×256 | 256×256 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 4 個 |  |
| `cloth.red` | 256×256 | 256×256 | 256×256 | 1024×1024 | classroom.desks、classroom.fit |  |
| `curtain` | 512×512 | 512×512 | 512×512 | 1024×1024 | art.fit、classroom.fit |  |
| `desk` | 1024×1024 | 1024×1024 | 1024×1024 | — | art.fit、art.tables、classroom.desks.far 等 4 個 |  |
| `ext.concrete` | 512×512 | 512×512 | 512×512 | — | corridor.exit、corridor.window、end.east 等 10 個 |  |
| `far` | 1024×1024 | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.field` | — | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill.b` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `felt` | 512×512 | 512×512 | 512×512 | 1024×1024 | art.fit、classroom.fit |  |
| `floor.vinyl` | 512×512 | 512×512 | 512×512 | — | corridor.exit、corridor.window、stair.floor 等 4 個 |  |
| `floor.wood` | 1024×1024 | 1024×1024 | 1024×1024 | 1024×1024、512×512 | classroom.fit、classroom.shell |  |
| `glass` | — | — | — | — | classroom.shell、corridor.exit、corridor.window 等 9 個 | 透明,純色 |
| `ground.sand` | 1024×1024 | 1024×1024 | 1024×1024 | — | site.ground |  |
| `letters.1-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.美術室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `paint.door` | 128×128 | 128×128 | 128×128 | — | art.fit、door.slide |  |
| `paint.green` | 128×128 | 128×128 | 128×128 | 1024×1024 | classroom.fit |  |
| `paper` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 7 個 |  |
| `plaster` | 512×512 | 512×512 | 512×512 | 512×512 | art.fit、classroom.shell、corridor.exit 等 10 個 |  |
| `poster.festival` | 512×768 | 256×256 | 256×256 | — | poster.festival |  |
| `prints` | 1024×1024 | 256×256 | 256×256 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 4 個 |  |
| `red` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.fit、switch.plate |  |
| `rubber` | 128×128 | 128×128 | 128×128 | — | corridor.exit、corridor.window、stair.flight 等 4 個 |  |
| `steel` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、art.tables、classroom.desks.far 等 7 個 |  |
| `steel.capped` | 128×128 | 128×128 | 128×128 | — | classroom.desks |  |
| `steel.tray` | 256×256 | 256×256 | 256×256 | — | classroom.desks.far、classroom.desks |  |
| `steel.white` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.fit、classroom.lamps 等 10 個 |  |
| `terrazzo` | 512×512 | 512×512 | 512×512 | — | corridor.exit、roof.house、stair.flight 等 4 個 |  |
| `tube.off` | — | — | — | — | classroom.lamps、corridor.lamps、stair.lamps | 燈管,自發光或純色 |
| `tube.on` | — | — | — | — | classroom.lamps.lit、corridor.lamps.lit、stair.lamps.lit | 燈管,自發光或純色 |
| `wainscot` | 512×512 | 512×512 | 512×512 | 512×512 | art.fit、classroom.shell、corridor.exit 等 7 個 |  |
| `wood` | 512×512 | 512×512 | 512×512 | 1024×1024、512×512 | art.fit、art.tables、classroom.fit 等 8 個 |  |
| `wood.dark` | 512×512 | 512×512 | 512×512 | 1024×1024、512×512 | art.fit、classroom.fit、classroom.shell |  |
