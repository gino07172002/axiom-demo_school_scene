# 材質表

由 `node acceptance/materials.mjs` 從建置好的 GLB 讀出,不要手改。貼圖都由 `blender/surfaces.py`(程式產生)與 `textures/src/make.mjs`(排版的印刷品)做出來,沒有第三方素材。

粗糙度與金屬度在同一張圖(綠、藍色版)。「遮蔽」是每個模型自己烘焙的環境遮蔽,用第二組 UV。

| 材質 | 底色 | 法線 | 粗糙度/金屬度 | 遮蔽 | 用在 | 沒有貼圖的理由 |
|---|---|---|---|---|---|---|
| `alu` | 128×128 | 128×128 | 128×128 | 1024×1024、512×512 | art.fit、classroom.fit、classroom.shell 等 39 個 |  |
| `asphalt` | 512×512 | 512×512 | 512×512 | — | site.ground |  |
| `bark` | 128×128 | 128×128 | 128×128 | — | site.court |  |
| `bin.blue` | 128×128 | 128×128 | 128×128 | 1024×1024 | classroom.desks、classroom.fit、council.fit 等 11 個 |  |
| `black` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 18 個 |  |
| `board` | 1024×320 | 256×256 | 256×256 | 1024×1024 | classroom.fit |  |
| `brass` | 64×64 | 64×64 | 64×64 | — | door.wood、entrance.fit、office.fit 等 6 個 |  |
| `cardboard` | 256×256 | 256×256 | 256×256 | — | council.fit、entrance.fit、staff.fit 等 4 個 |  |
| `carpet` | 512×512 | 512×512 | 512×512 | — | principal.shell |  |
| `ceiling.board` | 512×512 | 512×512 | 512×512 | 512×512 | classroom.shell、corridor.basin、corridor.exit 等 15 個 |  |
| `cement` | 512×512 | 512×512 | 512×512 | — | base.bay、base.east、base.west 等 13 個 |  |
| `ceramic` | 128×128 | 128×128 | 128×128 | — | corridor.hydrant、council.fit、entrance.fit 等 14 個 |  |
| `ceramic.deep` | 64×64 | 64×64 | 64×64 | — | health.fit、wc.men、wc.shell 等 5 個 |  |
| `ceramic.in` | 64×64 | 64×64 | 64×64 | — | health.fit、principal.fit、wc.men 等 6 個 |  |
| `chair.back` | 512×512 | 512×512 | 512×512 | — | classroom.desks、store.fit |  |
| `chalkboard` | 512×512 | 512×512 | 512×512 | — | art.fit |  |
| `classroom.desks.contact` | 1024×1024 | — | — | — | classroom.desks | 接觸陰影片,只有透明度 |
| `classroom.desks.far.contact` | 1024×1024 | — | — | — | classroom.desks.far | 接觸陰影片,只有透明度 |
| `classroom.fit.contact` | 512×512 | — | — | — | classroom.fit | 接觸陰影片,只有透明度 |
| `cloth.grey` | 256×256 | 256×256 | 256×256 | 1024×1024 | classroom.desks、classroom.fit、health.fit 等 10 個 |  |
| `cloth.navy` | 256×256 | 256×256 | 256×256 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 9 個 |  |
| `cloth.red` | 256×256 | 256×256 | 256×256 | 1024×1024 | classroom.desks、classroom.fit、council.fit |  |
| `cloth.white` | 128×128 | 128×128 | 128×128 | — | health.fit、wide.fit |  |
| `council.fit.contact` | 512×512 | — | — | — | council.fit | 接觸陰影片,只有透明度 |
| `curtain` | 512×512 | 512×512 | 512×512 | 1024×1024 | art.fit、classroom.fit、health.shell 等 7 個 |  |
| `curtain.gold` | 256×256 | 256×256 | 256×256 | — | principal.shell |  |
| `curtain.pale` | 128×128 | 128×128 | 128×128 | — | health.fit |  |
| `desk` | 1024×1024 | 1024×1024 | 1024×1024 | — | art.fit、art.tables、classroom.desks.far 等 8 個 |  |
| `entrance.fit.contact` | 512×512 | — | — | — | entrance.fit | 接觸陰影片,只有透明度 |
| `ext.concrete` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、corridor.hydrant 等 14 個 |  |
| `far` | 1024×1024 | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.field` | — | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill.b` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `felt` | 512×512 | 512×512 | 512×512 | 1024×1024 | art.fit、classroom.fit、health.fit 等 6 個 |  |
| `flag` | 128×128 | 128×128 | 128×128 | — | principal.fit |  |
| `floor.vinyl` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、corridor.hydrant 等 12 個 |  |
| `floor.wood` | 1024×1024 | 1024×1024 | 1024×1024 | 1024×1024、512×512 | classroom.fit、classroom.shell |  |
| `glass` | — | — | — | — | classroom.shell、corridor.basin、corridor.exit 等 20 個 | 透明,純色 |
| `glass.frost` | — | — | — | — | entrance.fit、facade.wc、health.shell 等 4 個 | 透明,純色 |
| `glass.sky` | — | — | — | — | corridor.basin、corridor.exit、corridor.hydrant 等 7 個 | 透明,純色 |
| `globe` | 128×128 | 128×128 | 128×128 | — | store.fit |  |
| `grip` | 128×128 | 128×128 | 128×128 | — | facade.entrance、stair.flight、stair.slab |  |
| `ground.sand` | 1024×1024 | 1024×1024 | 1024×1024 | — | site.ground |  |
| `health.fit.contact` | 1024×1024 | — | — | — | health.fit | 接觸陰影片,只有透明度 |
| `hedge` | 256×256 | 256×256 | 256×256 | — | site.court |  |
| `lawn` | 512×512 | 512×512 | 512×512 | — | site.court |  |
| `leaf` | 64×64 | 64×64 | 64×64 | — | entrance.fit、office.fit、principal.fit 等 5 個 |  |
| `leather` | 256×256 | 256×256 | 256×256 | — | health.fit、principal.fit、staff.fit |  |
| `leather.green` | 128×128 | 128×128 | 128×128 | — | health.fit |  |
| `lemon` | 64×64 | 64×64 | 64×64 | — | corridor.basin、entrance.fit、health.fit 等 5 個 |  |
| `letters.1-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1F` | 180×128 | 256×256 | 256×256 | — | stair.number.1 |  |
| `letters.1年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.2-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2F` | 180×128 | 256×256 | 256×256 | — | stair.number.2 |  |
| `letters.2年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.3-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3F` | 180×128 | 256×256 | 256×256 | — | stair.number.3 |  |
| `letters.3年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.4F` | 180×128 | 256×256 | 256×256 | — | stair.number.4 |  |
| `letters.5F` | 180×128 | 256×256 | 256×256 | — | stair.number.5 |  |
| `letters.6F` | 180×128 | 256×256 | 256×256 | — | stair.number.6 |  |
| `letters.meeting.0` | 284×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.1` | 272×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.2` | 260×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.事務室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.事務室  受付` | 800×128 | 256×256 | 256×256 | — | office.shell |  |
| `letters.保健室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.地理 掛図` | 320×128 | 256×256 | 256×256 | — | store.fit |  |
| `letters.多目的トイレ` | 564×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.女子トイレ` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.平成30年度` | 320×128 | 256×256 | 256×256 | — | store.fit |  |
| `letters.教材室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.文化祭 備品` | 320×128 | 256×256 | 256×256 | — | store.fit |  |
| `letters.昇降口` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.校 長` | 704×128 | 256×256 | 256×256 | — | principal.fit |  |
| `letters.校長室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.消火器` | 384×128 | 256×256 | 256×256 | — | corridor.hydrant |  |
| `letters.消火栓` | 452×128 | 256×256 | 256×256 | — | corridor.hydrant |  |
| `letters.理科教材` | 320×128 | 256×256 | 256×256 | — | store.fit |  |
| `letters.生徒会室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.男子トイレ` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.県立青葉台高等学校` | 1408×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.給湯室` | 356×128 | 256×256 | 256×256 | — | wide.fit |  |
| `letters.美術室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.職員室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.自主創造` | 324×128 | 256×256 | 256×256 | — | site.court |  |
| `letters.英語 カード` | 320×128 | 256×256 | 256×256 | — | store.fit |  |
| `letters.落とし物` | 384×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.通用口` | 360×128 | 256×256 | 256×256 | — | corridor.exit |  |
| `letters.高置水槽` | 392×128 | 256×256 | 256×256 | — | roof.tank |  |
| `mirror` | 64×64 | 64×64 | 64×64 | — | health.fit、wc.shell、wide.fit |  |
| `office` | 1024×1024 | 256×256 | 256×256 | — | entrance.fit、health.fit、office.fit 等 8 個 |  |
| `office.fit.contact` | 512×512 | — | — | — | office.fit | 接觸陰影片,只有透明度 |
| `paint.door` | 128×128 | 128×128 | 128×128 | — | art.fit、door.slide |  |
| `paint.green` | 128×128 | 128×128 | 128×128 | 1024×1024 | classroom.fit、council.fit、health.fit 等 9 個 |  |
| `panel.men` | 128×128 | 128×128 | 128×128 | — | wc.door.men、wc.men |  |
| `panel.women` | 128×128 | 128×128 | 128×128 | — | door.wide、wc.door.women、wc.women |  |
| `paper` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 19 個 |  |
| `plaster` | 512×512 | 512×512 | 512×512 | 512×512 | art.fit、classroom.shell、corridor.basin 等 24 個 |  |
| `poster.festival` | 512×768 | 256×256 | 256×256 | — | poster.festival |  |
| `principal.fit.contact` | 512×512 | — | — | — | principal.fit | 接觸陰影片,只有透明度 |
| `prints` | 1024×1024 | 256×256 | 256×256 | 1024×1024 | art.fit、classroom.desks.far、classroom.desks 等 16 個 |  |
| `quilt.blue` | 128×128 | 128×128 | 128×128 | — | health.fit、wide.fit |  |
| `quilt.pink` | 128×128 | 128×128 | 128×128 | — | health.fit |  |
| `red` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.fit、corridor.basin 等 14 個 |  |
| `rock` | 256×256 | 256×256 | 256×256 | — | site.court |  |
| `roof.coat` | 512×512 | 512×512 | 512×512 | — | roof.bay、roof.house |  |
| `rubber` | 128×128 | 128×128 | 128×128 | — | corridor.basin、corridor.exit、corridor.hydrant 等 11 個 |  |
| `seat` | 64×64 | 64×64 | 64×64 | — | wc.men、wc.women、wide.fit |  |
| `sign.men` | 64×64 | 64×64 | 64×64 | — | wc.men |  |
| `sign.women` | 64×64 | 64×64 | 64×64 | — | wc.women |  |
| `staff.fit.contact` | 1024×1024 | — | — | — | staff.fit | 接觸陰影片,只有透明度 |
| `stain` | 256×256 | — | — | — | corridor.basin、corridor.hydrant、corridor.window 等 9 個 | 雨痕,疊在牆面上,只有透明度 |
| `steel` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、art.tables、classroom.desks.far 等 33 個 |  |
| `steel.capped` | 128×128 | 128×128 | 128×128 | — | classroom.desks |  |
| `steel.desk` | 128×128 | 128×128 | 128×128 | — | health.fit、office.fit、principal.fit 等 5 個 |  |
| `steel.tray` | 256×256 | 256×256 | 256×256 | — | classroom.desks.far、classroom.desks |  |
| `steel.white` | 128×128 | 128×128 | 128×128 | 1024×1024 | art.fit、classroom.fit、classroom.lamps 等 46 個 |  |
| `stone` | 256×256 | 256×256 | 256×256 | — | wc.men、wc.women |  |
| `store.fit.contact` | 512×512 | — | — | — | store.fit | 接觸陰影片,只有透明度 |
| `tank` | 256×256 | 256×256 | 256×256 | — | roof.tank |  |
| `terrazzo` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、facade.entrance 等 6 個 |  |
| `tile.floor` | 512×512 | 512×512 | 512×512 | — | wc.shell、wide.shell |  |
| `tile.porch` | 512×512 | 512×512 | 512×512 | — | entrance.shell、facade.entrance |  |
| `tile.sage` | 512×512 | 512×512 | 512×512 | — | wide.shell |  |
| `tile.wall` | 512×512 | 512×512 | 512×512 | — | corridor.basin、facade.wc、health.fit 等 6 個 |  |
| `tube.off` | — | — | — | — | classroom.lamps、corridor.lamps、hall.lamps 等 6 個 | 燈管,自發光或純色 |
| `tube.on` | — | — | — | — | classroom.lamps.lit、corridor.lamps.lit、hall.lamps.lit 等 6 個 | 燈管,自發光或純色 |
| `twigs` | 256×256 | — | — | — | site.court | 鏤空的葉片,起伏由每片的法線帶 |
| `wainscot` | 512×512 | 512×512 | 512×512 | 512×512 | art.fit、classroom.shell、corridor.basin 等 16 個 |  |
| `water` | 64×64 | 64×64 | 64×64 | — | wc.men、wc.women、wide.fit |  |
| `wc.men.contact` | 512×512 | — | — | — | wc.men | 接觸陰影片,只有透明度 |
| `wc.women.contact` | 512×512 | — | — | — | wc.women | 接觸陰影片,只有透明度 |
| `wide.fit.contact` | 512×512 | — | — | — | wide.fit | 接觸陰影片,只有透明度 |
| `wire` | 32×32 | — | — | — | roof.fence.end、roof.fence、roof.fence.side | 圍網,只有透明度 |
| `wire.far` | 16×16 | — | — | — | roof.fence.end.far、roof.fence.far、roof.fence.side.far | 圍網,只有透明度 |
| `wood` | 512×512 | 512×512 | 512×512 | 1024×1024、512×512 | art.fit、art.tables、classroom.fit 等 20 個 |  |
| `wood.dark` | 512×512 | 512×512 | 512×512 | 1024×1024、512×512 | art.fit、classroom.fit、classroom.shell 等 11 個 |  |
| `wood.red` | 512×512 | 512×512 | 512×512 | — | door.wood、entrance.fit、health.fit 等 8 個 |  |
