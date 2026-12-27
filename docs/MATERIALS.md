# 材質表

由 `node acceptance/materials.mjs` 從建置好的 GLB 讀出,不要手改。貼圖都由 `blender/surfaces.py`(程式產生)與 `textures/src/make.mjs`(排版的印刷品)做出來,沒有第三方素材。

粗糙度與金屬度在同一張圖(綠、藍色版)。「遮蔽」是每個模型自己烘焙的環境遮蔽,用第二組 UV。

| 材質 | 底色 | 法線 | 粗糙度/金屬度 | 遮蔽 | 用在 | 沒有貼圖的理由 |
|---|---|---|---|---|---|---|
| `alu` | 128×128 | 128×128 | 128×128 | 640×640、576×576 | arena.fit、arena.frame、art.fit 等 78 個 |  |
| `asphalt` | 512×512 | 512×512 | 512×512 | — | avenue.shell、bikes.shell、site.ground 等 4 個 |  |
| `ball.orange` | 128×128 | 128×128 | 128×128 | — | arena.fit、club.fit、clubroom.track 等 6 個 |  |
| `ball.volley` | 64×64 | 64×64 | 64×64 | — | arena.fit、clubroom.track、gymstore.fit |  |
| `bark` | 128×128 | 128×128 | 128×128 | — | site.court、tree.cherry.1、tree.cherry.2 等 7 個 |  |
| `bin.blue` | 128×128 | 128×128 | 128×128 | 640×640 | classroom.desks、classroom.fit、club.fit 等 32 個 |  |
| `black` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、art.fit、bikes.row.1 等 55 個 |  |
| `block` | 1024×1024 | 1024×1024 | 1024×1024 | — | site.ground、site.street |  |
| `board` | 2048×640 | 256×256 | 256×256 | 640×640 | classroom.fit |  |
| `board.wool` | 256×256 | 256×256 | 256×256 | — | arena.shell、clubroom.band |  |
| `bone` | 64×64 | 64×64 | 64×64 | — | prep.fit |  |
| `brass` | 64×64 | 64×64 | 64×64 | — | club.fit、clubroom.band、door.wood 等 17 個 |  |
| `canvas` | 256×256 | 256×256 | 256×256 | — | clubroom.field、gymstore.fit、pool.fit 等 6 個 |  |
| `cardboard` | 256×256 | 256×256 | 256×256 | — | club.fit、clubroom.study、clubroom.track 等 10 個 |  |
| `carpet` | 512×512 | 512×512 | 512×512 | — | clubroom.band、principal.shell |  |
| `carpet.grey` | 512×512 | 512×512 | 512×512 | — | felt2.shell、felt3.shell、gymstore.fit 等 5 個 |  |
| `ceiling.board` | 512×512 | 512×512 | 512×512 | 576×576 | classroom.shell、club.shell、clubroom.shell 等 25 個 |  |
| `cement` | 512×512 | 512×512 | 512×512 | — | avenue.fit、avenue.shell、base.bay 等 26 個 |  |
| `ceramic` | 128×128 | 128×128 | 128×128 | — | club.fit、clubroom.band、clubroom.field 等 32 個 |  |
| `ceramic.deep` | 64×64 | 64×64 | 64×64 | — | health.fit、men.fit、poolmen.fit 等 9 個 |  |
| `ceramic.in` | 64×64 | 64×64 | 64×64 | — | health.fit、kitchen.fit、principal.fit 等 7 個 |  |
| `chair.back` | 512×512 | 512×512 | 512×512 | — | classroom.desks、store.fit |  |
| `chalkboard` | 512×512 | 512×512 | 512×512 | — | art.fit、kitchen.fit、music.fit 等 4 個 |  |
| `classroom.desks.contact` | 1024×1024 | — | — | — | classroom.desks | 接觸陰影片,只有透明度 |
| `classroom.desks.far.contact` | 1024×1024 | — | — | — | classroom.desks.far | 接觸陰影片,只有透明度 |
| `classroom.fit.contact` | 512×512 | — | — | — | classroom.fit | 接觸陰影片,只有透明度 |
| `cloth.grey` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、classroom.desks、classroom.fit 等 21 個 |  |
| `cloth.navy` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、art.fit、bikes.row.1 等 37 個 |  |
| `cloth.red` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、classroom.desks、classroom.fit 等 19 個 |  |
| `cloth.white` | 128×128 | 128×128 | 128×128 | — | club.fit、clubroom.field、clubroom.track 等 17 個 |  |
| `club.fit.contact` | 1024×1024 | — | — | — | club.fit | 接觸陰影片,只有透明度 |
| `clubroom.band.contact` | 512×512 | — | — | — | clubroom.band | 接觸陰影片,只有透明度 |
| `clubroom.field.contact` | 512×512 | — | — | — | clubroom.field | 接觸陰影片,只有透明度 |
| `clubroom.study.contact` | 512×512 | — | — | — | clubroom.study | 接觸陰影片,只有透明度 |
| `clubroom.track.contact` | 512×512 | — | — | — | clubroom.track | 接觸陰影片,只有透明度 |
| `computer.fit.contact` | 1024×1024 | — | — | — | computer.fit | 接觸陰影片,只有透明度 |
| `council.fit.contact` | 512×512 | — | — | — | council.fit | 接觸陰影片,只有透明度 |
| `court.lines` | 2048×4096 | — | — | — | arena.lines | 地板上的線,疊在木地板上 |
| `court.paint` | 512×512 | 512×512 | 512×512 | — | hoops.shell |  |
| `curtain` | 512×512 | 512×512 | 512×512 | 640×640 | art.fit、classroom.fit、felt2.shell 等 10 個 |  |
| `curtain.black` | 128×128 | 128×128 | 128×128 | — | clubhouse.outside、prep.fit、science.fit 等 5 個 |  |
| `curtain.gold` | 256×256 | 256×256 | 256×256 | — | music.fit、principal.shell、stage.fit |  |
| `curtain.grey` | 128×128 | 128×128 | 128×128 | — | stage.fit |  |
| `curtain.gym` | 128×128 | 128×128 | 128×128 | — | arena.fit |  |
| `curtain.pale` | 128×128 | 128×128 | 128×128 | — | health.fit、poolshower.fit |  |
| `curtain.wine` | 128×128 | 128×128 | 128×128 | — | arena.fit、film.fit、stage.fit |  |
| `deck` | 512×512 | 512×512 | 512×512 | — | pool.outside、pool.shell |  |
| `desk` | 1024×1024 | 1024×1024 | 1024×1024 | — | art.fit、art.tables、classroom.desks.far 等 14 個 |  |
| `entrance.fit.contact` | 512×512 | — | — | — | entrance.fit | 接觸陰影片,只有透明度 |
| `ext.concrete` | 512×512 | 512×512 | 512×512 | — | clubgallery.shell、clubhouse.outside、corridor.basin 等 21 個 |  |
| `far` | 1024×1024 | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.field` | — | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill.b` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `felt` | 512×512 | 512×512 | 512×512 | 640×640 | arena.fit、art.fit、avenue.fit 等 18 個 |  |
| `film.fit.contact` | 1024×1024 | — | — | — | film.fit | 接觸陰影片,只有透明度 |
| `flag` | 128×128 | 128×128 | 128×128 | — | principal.fit、stage.fit、yard.fit |  |
| `float.blue` | 256×256 | 256×256 | 256×256 | — | pool.fit |  |
| `float.cloth` | 128×128 | 128×128 | 128×128 | — | pool.fit |  |
| `float.red` | 256×256 | 256×256 | 256×256 | — | pool.fit |  |
| `floor.court` | 1024×1024 | 1024×1024 | 1024×1024 | — | arena.shell |  |
| `floor.pale` | 1024×1024 | 1024×1024 | 1024×1024 | — | gymhall.shell、lobby.shell、music.fit 等 5 個 |  |
| `floor.vinyl` | 512×512 | 512×512 | 512×512 | — | arena.frame、club.shell、clubroom.shell 等 17 個 |  |
| `floor.wood` | 1024×1024 | 1024×1024 | 1024×1024 | 640×640、576×576 | classroom.fit、classroom.shell |  |
| `foam.green` | 128×128 | 128×128 | 128×128 | — | pool.fit、poolmen.fit、poolplant.fit 等 4 個 |  |
| `glass` | — | — | — | — | arena.frame、classroom.shell、club.shell 等 34 個 | 透明,純色 |
| `glass.frost` | — | — | — | — | arena.frame、clubroom.shell、door.steel 等 13 個 | 透明,純色 |
| `glass.sky` | — | — | — | — | arena.frame、club.shell、clubhouse.outside 等 19 個 | 透明,純色 |
| `globe` | 128×128 | 128×128 | 128×128 | — | science.fit、store.fit |  |
| `grate` | 64×64 | 64×64 | 64×64 | — | pool.shell、poolplant.shell、poolshower.shell |  |
| `grip` | 128×128 | 128×128 | 128×128 | — | clubgallery.shell、clubhouse.outside、facade.entrance 等 9 個 |  |
| `ground.sand` | 1024×1024 | 1024×1024 | 1024×1024 | — | site.ground、yard.play |  |
| `ground.worn` | 1024×1024 | — | — | — | site.ground | 疊在地面上的痕跡與白線,起伏由下面的地面帶 |
| `gymhall.fit.contact` | 512×512 | — | — | — | gymhall.fit | 接觸陰影片,只有透明度 |
| `gymstore.fit.contact` | 1024×1024 | — | — | — | gymstore.fit | 接觸陰影片,只有透明度 |
| `health.fit.contact` | 1024×1024 | — | — | — | health.fit | 接觸陰影片,只有透明度 |
| `hedge` | 256×256 | 256×256 | 256×256 | — | avenue.fit、site.court、site.street |  |
| `instruments.fit.contact` | 512×512 | — | — | — | instruments.fit | 接觸陰影片,只有透明度 |
| `kitchen.fit.contact` | 1024×1024 | — | — | — | kitchen.fit | 接觸陰影片,只有透明度 |
| `lacquer` | 64×64 | 64×64 | 64×64 | — | clubroom.study、music.fit、stage.fit |  |
| `lawn` | 512×512 | 512×512 | 512×512 | — | avenue.shell、site.court |  |
| `leaf` | 64×64 | 64×64 | 64×64 | — | entrance.fit、gymhall.fit、lobby.fit 等 7 個 |  |
| `leather` | 256×256 | 256×256 | 256×256 | — | clubroom.band、clubroom.field、health.fit 等 7 個 |  |
| `leather.green` | 128×128 | 128×128 | 128×128 | — | gymstore.fit、health.fit、instruments.fit 等 4 個 |  |
| `leaves.cherry` | 1024×1024 | — | — | — | tree.cherry.1、tree.cherry.2、tree.cherry.3 | 鏤空的葉片,起伏由每片的法線帶;粗糙度是定值 |
| `leaves.fallen` | 1024×1024 | — | — | — | avenue.shell | 地上的落葉,鏤空,疊在路面上 |
| `leaves.ginkgo` | 1024×1024 | — | — | — | tree.ginkgo | 鏤空的葉片,起伏由每片的法線帶;粗糙度是定值 |
| `leaves.oak` | 1024×1024 | — | — | — | tree.oak.1、tree.oak.2 | 鏤空的葉片,起伏由每片的法線帶;粗糙度是定值 |
| `lemon` | 64×64 | 64×64 | 64×64 | — | club.fit、clubhouse.outside、clubroom.study 等 21 個 |  |
| `letters.1` | 172×128 | 256×256 | 256×256 | — | gymstore.fit、pool.fit |  |
| `letters.1-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.1-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.10` | 140×128 | 256×256 | 256×256 | — | club.fit |  |
| `letters.17` | 108×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.1F` | 180×128 | 256×256 | 256×256 | — | stair.number.1 |  |
| `letters.1年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.2` | 172×128 | 256×256 | 256×256 | — | gymstore.fit、pool.fit |  |
| `letters.2-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.2-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.24` | 108×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.2F` | 180×128 | 256×256 | 256×256 | — | stair.number.2 |  |
| `letters.2年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.3` | 172×128 | 256×256 | 256×256 | — | gymstore.fit、pool.fit |  |
| `letters.3-1` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-2` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-3` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3-4` | 268×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.3F` | 180×128 | 256×256 | 256×256 | — | stair.number.3 |  |
| `letters.3年` | 184×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.4` | 172×128 | 256×256 | 256×256 | — | club.fit、gymstore.fit、pool.fit |  |
| `letters.4F` | 180×128 | 256×256 | 256×256 | — | stair.number.4 |  |
| `letters.5` | 172×128 | 256×256 | 256×256 | — | club.fit、gymstore.fit、pool.fit |  |
| `letters.5F` | 180×128 | 256×256 | 256×256 | — | stair.number.5 |  |
| `letters.6` | 172×128 | 256×256 | 256×256 | — | club.fit、gymstore.fit、pool.fit |  |
| `letters.6F` | 180×128 | 256×256 | 256×256 | — | stair.number.6 |  |
| `letters.7` | 172×128 | 256×256 | 256×256 | — | club.fit、gymstore.fit |  |
| `letters.8` | 140×128 | 256×256 | 256×256 | — | club.fit |  |
| `letters.9` | 140×128 | 256×256 | 256×256 | — | club.fit |  |
| `letters.AED` | 272×128 | 256×256 | 256×256 | — | gymhall.fit |  |
| `letters.chlorine` | 460×256 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.gate` | 32×256 | 256×256 | 256×256 | — | avenue.fit |  |
| `letters.meeting.0` | 284×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.1` | 272×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.2` | 260×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.pool.log` | 216×256 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.pool.rules` | 424×256 | 256×256 | 256×256 | — | pool.fit |  |
| `letters.pool.today` | 352×256 | 256×256 | 256×256 | — | pool.fit |  |
| `letters.records` | 436×256 | 256×256 | 256×256 | — | gymhall.fit |  |
| `letters.song` | 336×256 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.zone` | 40×256 | 256×256 | 256×256 | — | site.street |  |
| `letters.とびこみ禁止` | 640×128 | 256×256 | 256×256 | — | pool.shell |  |
| `letters.ろ過機 1` | 428×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.ろ過機 2` | 428×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.ろ過機制御盤` | 868×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.コンピュータ室` | 648×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.サッカー部` | 776×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.シャワーを浴びてからプールへ` | 1428×128 | 256×256 | 256×256 | — | poolshower.fit |  |
| `letters.テニスコート` | 640×128 | 256×256 | 256×256 | — | tennis.fit |  |
| `letters.テニス部` | 620×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.ドラフト` | 532×128 | 256×256 | 256×256 | — | science.fit |  |
| `letters.バスケットボール部` | 1180×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.バレーボール部` | 936×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.プール` | 444×128 | 256×256 | 256×256 | — | pool.outside |  |
| `letters.プールへ →` | 720×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.プールより →` | 720×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.一日一汗` | 428×128 | 256×256 | 256×256 | — | club.fit |  |
| `letters.一球入魂` | 660×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.事務室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.事務室  受付` | 800×128 | 256×256 | 256×256 | — | office.shell |  |
| `letters.今月の新着` | 684×128 | 256×256 | 256×256 | — | library.fit |  |
| `letters.体育倉庫` | 564×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.体育館` | 432×128 | 256×256 | 256×256 | — | gym.outside、gymhall.fit、lobby.fit |  |
| `letters.使用後は必ず元の場所へ` | 1432×128 | 256×256 | 256×256 | — | gymstore.fit |  |
| `letters.保健室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.全力疾走` | 456×128 | 256×256 | 256×256 | — | clubroom.field |  |
| `letters.写真部` | 464×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.努力は裏切らない` | 660×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.図書室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.地理 掛図` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、prep.fit、store.fit |  |
| `letters.多目的トイレ` | 564×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.天文部` | 464×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.女子トイレ` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.女子更衣室` | 692×128 | 256×256 | 256×256 | — | arena.fit、poolshower.fit |  |
| `letters.家庭科室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.平成30年度` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、store.fit |  |
| `letters.忘れ物はありませんか` | 1336×128 | 256×256 | 256×256 | — | poolmen.fit、poolwomen.fit |  |
| `letters.放送室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.教材室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.文化祭 備品` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、prep.fit、store.fit |  |
| `letters.文武両道` | 660×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.昇降口` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.暗室` | 296×128 | 256×256 | 256×256 | — | prep.fit |  |
| `letters.校 長` | 704×128 | 256×256 | 256×256 | — | principal.fit |  |
| `letters.校長室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.楽器庫` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.水深 1.2m` | 556×128 | 256×256 | 256×256 | — | pool.shell |  |
| `letters.消火器` | 384×128 | 256×256 | 256×256 | — | corridor.hydrant |  |
| `letters.消火栓` | 452×128 | 256×256 | 256×256 | — | corridor.hydrant |  |
| `letters.渡り廊下` | 572×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.漫画研究部` | 776×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.玄関` | 328×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.理科室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.理科教材` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、store.fit |  |
| `letters.理科準備室` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.生徒会室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.男子トイレ` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.男子更衣室` | 692×128 | 256×256 | 256×256 | — | arena.fit、poolshower.fit |  |
| `letters.登下校時以外は閉門します` | 576×128 | 256×256 | 256×256 | — | avenue.fit |  |
| `letters.県立青葉台高等学校` | 1068×128 | 256×256 | 256×256 | — | arena.fit、entrance.fit |  |
| `letters.給湯室` | 356×128 | 256×256 | 256×256 | — | wide.fit |  |
| `letters.練習室` | 384×128 | 256×256 | 256×256 | — | instruments.fit |  |
| `letters.美術室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.職員室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.自主創造` | 448×128 | 256×256 | 256×256 | — | arena.fit、site.court |  |
| `letters.自己新` | 364×128 | 256×256 | 256×256 | — | clubroom.track |  |
| `letters.舞台袖` | 452×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.英語 カード` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、prep.fit、store.fit |  |
| `letters.落とし物` | 384×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.薬品庫  施錠` | 640×128 | 256×256 | 256×256 | — | prep.fit |  |
| `letters.視聴覚室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.軽音楽部` | 620×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.通用口` | 360×128 | 256×256 | 256×256 | — | corridor.exit |  |
| `letters.野球部` | 464×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.関係者以外立入禁止` | 768×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.陸上部` | 464×128 | 256×256 | 256×256 | — | clubhouse.outside |  |
| `letters.青葉` | 128×128 | 256×256 | 256×256 | — | stage.fit |  |
| `letters.非常口` | 360×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.音楽室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.駐輪場` | 428×128 | 256×256 | 256×256 | — | bikes.shell |  |
| `letters.高置水槽` | 392×128 | 256×256 | 256×256 | — | roof.tank |  |
| `library.fit.contact` | 1024×1024 | — | — | — | library.fit | 接觸陰影片,只有透明度 |
| `lobby.fit.contact` | 512×512 | — | — | — | lobby.fit | 接觸陰影片,只有透明度 |
| `mat.green` | 128×128 | 128×128 | 128×128 | — | clubroom.track、gymstore.fit、hoops.fit 等 4 個 |  |
| `men.fit.contact` | 1024×1024 | — | — | — | men.fit | 接觸陰影片,只有透明度 |
| `mirror` | 64×64 | 64×64 | 64×64 | — | health.fit、men.fit、poolmen.fit 等 9 個 |  |
| `music.fit.contact` | 1024×1024 | — | — | — | music.fit | 接觸陰影片,只有透明度 |
| `net` | 32×32 | — | — | — | arena.fit、hoops.fit、tennis.fit 等 5 個 | 網子,只有透明度 |
| `office` | 2048×2048 | 256×256 | 256×256 | — | arena.fit、computer.fit、entrance.fit 等 22 個 |  |
| `office.fit.contact` | 512×512 | — | — | — | office.fit | 接觸陰影片,只有透明度 |
| `paint.door` | 128×128 | 128×128 | 128×128 | — | arena.frame、art.fit、clubhouse.outside 等 13 個 |  |
| `paint.green` | 128×128 | 128×128 | 128×128 | 640×640 | avenue.fit、avenue.lamps、bikes.row.1 等 33 個 |  |
| `paint.grey` | 128×128 | 128×128 | 128×128 | — | poolplant.shell |  |
| `panel.cloth` | 256×256 | 256×256 | 256×256 | — | film.fit |  |
| `panel.holes` | 512×512 | 512×512 | 512×512 | — | music.fit、radio.fit |  |
| `panel.men` | 128×128 | 128×128 | 128×128 | — | men.fit、poolmen.fit、wc.door.men 等 4 個 |  |
| `panel.women` | 128×128 | 128×128 | 128×128 | — | door.wide、poolwomen.fit、wc.door.women 等 5 個 |  |
| `panel.wood` | 512×512 | 512×512 | 512×512 | — | arena.shell、gymhall.shell、gymstore.shell 等 5 個 |  |
| `paper` | 128×128 | 128×128 | 128×128 | 640×640 | art.fit、classroom.desks.far、classroom.desks 等 45 個 |  |
| `pipe.blue` | 128×128 | 128×128 | 128×128 | — | bikes.row.1、bikes.row.2、poolplant.fit |  |
| `plaster` | 512×512 | 512×512 | 512×512 | 576×576 | arena.frame、arena.shell、art.fit 等 41 個 |  |
| `poolmen.fit.contact` | 1024×1024 | — | — | — | poolmen.fit | 接觸陰影片,只有透明度 |
| `poolplant.fit.contact` | 1024×1024 | — | — | — | poolplant.fit | 接觸陰影片,只有透明度 |
| `poolwomen.fit.contact` | 1024×1024 | — | — | — | poolwomen.fit | 接觸陰影片,只有透明度 |
| `poster.festival` | 512×768 | 256×256 | 256×256 | — | poster.festival |  |
| `prep.fit.contact` | 512×512 | — | — | — | prep.fit | 接觸陰影片,只有透明度 |
| `principal.fit.contact` | 512×512 | — | — | — | principal.fit | 接觸陰影片,只有透明度 |
| `prints` | 2048×2048 | 256×256 | 256×256 | 640×640 | arena.fit、art.fit、avenue.fit 等 40 個 |  |
| `quilt.blue` | 128×128 | 128×128 | 128×128 | — | health.fit、kitchen.fit、pool.fit 等 7 個 |  |
| `quilt.pink` | 128×128 | 128×128 | 128×128 | — | health.fit、kitchen.fit、poolwomen.fit |  |
| `radio.fit.contact` | 512×512 | — | — | — | radio.fit | 接觸陰影片,只有透明度 |
| `red` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、art.fit、bikes.row.1 等 36 個 |  |
| `rock` | 256×256 | 256×256 | 256×256 | — | site.court |  |
| `roof.coat` | 512×512 | 512×512 | 512×512 | — | avenue.fit、clubhouse.outside、gym.outside 等 6 個 |  |
| `roof.steel` | 512×512 | 512×512 | 512×512 | — | bikes.shell、gym.outside、pool.outside 等 4 個 |  |
| `rubber` | 128×128 | 128×128 | 128×128 | — | club.shell、clubroom.shell、corridor.basin 等 26 個 |  |
| `science.fit.contact` | 1024×1024 | — | — | — | science.fit | 接觸陰影片,只有透明度 |
| `screen` | 128×128 | 128×128 | 128×128 | — | pool.fence |  |
| `seat` | 64×64 | 64×64 | 64×64 | — | wc.men、wc.women、wide.fit |  |
| `shade` | — | — | — | — | tree.cherry.1、tree.cherry.2、tree.cherry.3 等 6 個 | 只投影、不顯示的葉片(TRIANGLES.md) |
| `sign.men` | 64×64 | 64×64 | 64×64 | — | wc.men |  |
| `sign.women` | 64×64 | 64×64 | 64×64 | — | wc.women |  |
| `soil` | 512×512 | 512×512 | 512×512 | — | yard.diamond、yard.play |  |
| `special` | 2048×2048 | 256×256 | 256×256 | — | art.fit、club.fit、clubroom.field 等 12 個 |  |
| `staff.fit.contact` | 1024×1024 | — | — | — | staff.fit | 接觸陰影片,只有透明度 |
| `stain` | 256×256 | — | — | — | corridor.basin、corridor.hydrant、corridor.window 等 11 個 | 雨痕,疊在牆面上,只有透明度 |
| `steel` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、arena.frame、arena.lamps 等 85 個 |  |
| `steel.capped` | 128×128 | 128×128 | 128×128 | — | classroom.desks |  |
| `steel.desk` | 128×128 | 128×128 | 128×128 | — | club.fit、clubhouse.outside、clubroom.field 等 19 個 |  |
| `steel.tray` | 256×256 | 256×256 | 256×256 | — | classroom.desks.far、classroom.desks |  |
| `steel.white` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、arena.frame、arena.lamps 等 96 個 |  |
| `stone` | 256×256 | 256×256 | 256×256 | — | poolshower.fit、wc.men、wc.women |  |
| `store.fit.contact` | 512×512 | — | — | — | store.fit | 接觸陰影片,只有透明度 |
| `tank` | 256×256 | 256×256 | 256×256 | — | roof.tank |  |
| `tank.blue` | 256×256 | 256×256 | 256×256 | — | poolplant.fit、yard.play |  |
| `tank.yellow` | 128×128 | 128×128 | 128×128 | — | poolplant.fit |  |
| `terrazzo` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、facade.entrance 等 11 個 |  |
| `tile.deck` | 512×512 | 512×512 | 512×512 | — | poolmen.shell、poolshower.shell、poolwomen.shell |  |
| `tile.floor` | 512×512 | 512×512 | 512×512 | — | wc.shell、wide.shell |  |
| `tile.pool` | 512×512 | 512×512 | 512×512 | — | poolmen.shell、poolshower.fit、poolshower.shell 等 4 個 |  |
| `tile.porch` | 512×512 | 512×512 | 512×512 | — | avenue.fit、entrance.shell、facade.entrance 等 4 個 |  |
| `tile.rim` | 512×512 | 512×512 | 512×512 | — | pool.shell |  |
| `tile.sage` | 512×512 | 512×512 | 512×512 | — | wide.shell |  |
| `tile.wall` | 512×512 | 512×512 | 512×512 | — | corridor.basin、facade.wc、health.fit 等 9 個 |  |
| `tube.off` | — | — | — | — | arena.lamps、avenue.lamps、bikes.lamps 等 24 個 | 燈管,自發光或純色 |
| `tube.on` | — | — | — | — | arena.lamps.lit、avenue.lamps.lit、bikes.lamps.lit 等 22 個 | 燈管,自發光或純色 |
| `turf` | 512×512 | 512×512 | 512×512 | — | tennis.shell |  |
| `twigs` | 256×256 | — | — | — | avenue.fit、site.court、site.street | 鏤空的葉片,起伏由每片的法線帶 |
| `wainscot` | 512×512 | 512×512 | 512×512 | 576×576 | art.fit、classroom.shell、corridor.basin 等 19 個 |  |
| `water` | 64×64 | 64×64 | 64×64 | — | pool.water、wc.men、wc.women 等 4 個 |  |
| `wc.men.contact` | 512×512 | — | — | — | wc.men | 接觸陰影片,只有透明度 |
| `wc.women.contact` | 512×512 | — | — | — | wc.women | 接觸陰影片,只有透明度 |
| `wheel` | 256×256 | — | — | — | bikes.row.1、bikes.row.2 | 鏤空的輪輻,只有幾公分寬 |
| `wide.fit.contact` | 512×512 | — | — | — | wide.fit | 接觸陰影片,只有透明度 |
| `wire` | 32×32 | — | — | — | bikes.row.1、bikes.row.2、gate.pool 等 12 個 | 網子,只有透明度 |
| `women.fit.contact` | 1024×1024 | — | — | — | women.fit | 接觸陰影片,只有透明度 |
| `wood` | 512×512 | 512×512 | 512×512 | 640×640、576×576 | arena.fit、arena.frame、art.fit 等 60 個 |  |
| `wood.dark` | 512×512 | 512×512 | 512×512 | 640×640、576×576 | arena.fit、arena.frame、arena.shell 等 34 個 |  |
| `wood.red` | 512×512 | 512×512 | 512×512 | — | club.fit、clubroom.band、clubroom.field 等 16 個 |  |
| `worktop` | 128×128 | 128×128 | 128×128 | — | prep.fit、science.fit |  |
| `yard.lines` | 4096×2048 | — | — | — | yard.lines | 疊在地面上的痕跡與白線,起伏由下面的地面帶 |
