# 材質表

由 `node acceptance/materials.mjs` 從建置好的 GLB 讀出,不要手改。貼圖都由 `blender/surfaces.py`(程式產生)與 `textures/src/make.mjs`(排版的印刷品)做出來,沒有第三方素材。

粗糙度與金屬度在同一張圖(綠、藍色版)。「遮蔽」是每個模型自己烘焙的環境遮蔽,用第二組 UV。

| 材質 | 底色 | 法線 | 粗糙度/金屬度 | 遮蔽 | 用在 | 沒有貼圖的理由 |
|---|---|---|---|---|---|---|
| `alu` | 128×128 | 128×128 | 128×128 | 640×640、576×576 | arena.fit、arena.frame、art.fit 等 73 個 |  |
| `asphalt` | 512×512 | 512×512 | 512×512 | — | site.ground |  |
| `ball.orange` | 128×128 | 128×128 | 128×128 | — | arena.fit、club.fit、gymstore.fit |  |
| `ball.volley` | 64×64 | 64×64 | 64×64 | — | arena.fit、gymstore.fit |  |
| `bark` | 128×128 | 128×128 | 128×128 | — | site.court |  |
| `bin.blue` | 128×128 | 128×128 | 128×128 | 640×640 | classroom.desks、classroom.fit、club.fit 等 27 個 |  |
| `black` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、art.fit、classroom.desks.far 等 44 個 |  |
| `board` | 2048×640 | 256×256 | 256×256 | 640×640 | classroom.fit |  |
| `board.wool` | 256×256 | 256×256 | 256×256 | — | arena.shell |  |
| `bone` | 64×64 | 64×64 | 64×64 | — | prep.fit |  |
| `brass` | 64×64 | 64×64 | 64×64 | — | club.fit、door.wood、entrance.fit 等 15 個 |  |
| `canvas` | 256×256 | 256×256 | 256×256 | — | gymstore.fit、pool.fit、poolplant.fit |  |
| `cardboard` | 256×256 | 256×256 | 256×256 | — | club.fit、council.fit、entrance.fit 等 8 個 |  |
| `carpet` | 512×512 | 512×512 | 512×512 | — | principal.shell |  |
| `carpet.grey` | 512×512 | 512×512 | 512×512 | — | felt2.shell、felt3.shell、gymstore.fit 等 5 個 |  |
| `ceiling.board` | 512×512 | 512×512 | 512×512 | 576×576 | classroom.shell、club.shell、corridor.basin 等 24 個 |  |
| `cement` | 512×512 | 512×512 | 512×512 | — | base.bay、base.east、base.west 等 20 個 |  |
| `ceramic` | 128×128 | 128×128 | 128×128 | — | club.fit、computer.fit、corridor.hydrant 等 27 個 |  |
| `ceramic.deep` | 64×64 | 64×64 | 64×64 | — | health.fit、men.fit、poolmen.fit 等 9 個 |  |
| `ceramic.in` | 64×64 | 64×64 | 64×64 | — | health.fit、kitchen.fit、principal.fit 等 7 個 |  |
| `chair.back` | 512×512 | 512×512 | 512×512 | — | classroom.desks、store.fit |  |
| `chalkboard` | 512×512 | 512×512 | 512×512 | — | art.fit、kitchen.fit、music.fit 等 4 個 |  |
| `classroom.desks.contact` | 1024×1024 | — | — | — | classroom.desks | 接觸陰影片,只有透明度 |
| `classroom.desks.far.contact` | 1024×1024 | — | — | — | classroom.desks.far | 接觸陰影片,只有透明度 |
| `classroom.fit.contact` | 512×512 | — | — | — | classroom.fit | 接觸陰影片,只有透明度 |
| `cloth.grey` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、classroom.desks、classroom.fit 等 20 個 |  |
| `cloth.navy` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、art.fit、classroom.desks.far 等 29 個 |  |
| `cloth.red` | 256×256 | 256×256 | 256×256 | 640×640 | arena.fit、classroom.desks、classroom.fit 等 14 個 |  |
| `cloth.white` | 128×128 | 128×128 | 128×128 | — | club.fit、computer.fit、film.fit 等 14 個 |  |
| `club.fit.contact` | 1024×1024 | — | — | — | club.fit | 接觸陰影片,只有透明度 |
| `computer.fit.contact` | 1024×1024 | — | — | — | computer.fit | 接觸陰影片,只有透明度 |
| `council.fit.contact` | 512×512 | — | — | — | council.fit | 接觸陰影片,只有透明度 |
| `court.lines` | 2048×4096 | — | — | — | arena.lines | 地板上的線,疊在木地板上 |
| `curtain` | 512×512 | 512×512 | 512×512 | 640×640 | art.fit、classroom.fit、felt2.shell 等 10 個 |  |
| `curtain.black` | 128×128 | 128×128 | 128×128 | — | prep.fit、science.fit、stage.fit 等 4 個 |  |
| `curtain.gold` | 256×256 | 256×256 | 256×256 | — | music.fit、principal.shell、stage.fit |  |
| `curtain.grey` | 128×128 | 128×128 | 128×128 | — | stage.fit |  |
| `curtain.gym` | 128×128 | 128×128 | 128×128 | — | arena.fit |  |
| `curtain.pale` | 128×128 | 128×128 | 128×128 | — | health.fit、poolshower.fit |  |
| `curtain.wine` | 128×128 | 128×128 | 128×128 | — | arena.fit、film.fit、stage.fit |  |
| `deck` | 512×512 | 512×512 | 512×512 | — | pool.outside、pool.shell |  |
| `desk` | 1024×1024 | 1024×1024 | 1024×1024 | — | art.fit、art.tables、classroom.desks.far 等 13 個 |  |
| `entrance.fit.contact` | 512×512 | — | — | — | entrance.fit | 接觸陰影片,只有透明度 |
| `ext.concrete` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、corridor.hydrant 等 19 個 |  |
| `far` | 1024×1024 | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.field` | — | — | — | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `far.hill.b` | 256×256 | 256×256 | 256×256 | — | site.far | 圍牆外的遠景,看不出起伏 |
| `felt` | 512×512 | 512×512 | 512×512 | 640×640 | arena.fit、art.fit、classroom.fit 等 17 個 |  |
| `film.fit.contact` | 1024×1024 | — | — | — | film.fit | 接觸陰影片,只有透明度 |
| `flag` | 128×128 | 128×128 | 128×128 | — | principal.fit、stage.fit |  |
| `float.blue` | 256×256 | 256×256 | 256×256 | — | pool.fit |  |
| `float.cloth` | 128×128 | 128×128 | 128×128 | — | pool.fit |  |
| `float.red` | 256×256 | 256×256 | 256×256 | — | pool.fit |  |
| `floor.court` | 1024×1024 | 1024×1024 | 1024×1024 | — | arena.shell |  |
| `floor.pale` | 1024×1024 | 1024×1024 | 1024×1024 | — | gymhall.shell、lobby.shell、music.fit 等 5 個 |  |
| `floor.vinyl` | 512×512 | 512×512 | 512×512 | — | arena.frame、club.shell、corridor.basin 等 16 個 |  |
| `floor.wood` | 1024×1024 | 1024×1024 | 1024×1024 | 640×640、576×576 | classroom.fit、classroom.shell |  |
| `foam.green` | 128×128 | 128×128 | 128×128 | — | pool.fit、poolmen.fit、poolplant.fit 等 4 個 |  |
| `glass` | — | — | — | — | arena.frame、classroom.shell、club.shell 等 32 個 | 透明,純色 |
| `glass.frost` | — | — | — | — | arena.frame、door.steel、entrance.fit 等 12 個 | 透明,純色 |
| `glass.sky` | — | — | — | — | arena.frame、club.shell、corridor.basin 等 17 個 | 透明,純色 |
| `globe` | 128×128 | 128×128 | 128×128 | — | science.fit、store.fit |  |
| `grate` | 64×64 | 64×64 | 64×64 | — | pool.shell、poolplant.shell、poolshower.shell |  |
| `grip` | 128×128 | 128×128 | 128×128 | — | facade.entrance、pool.fit、stage.shell 等 6 個 |  |
| `ground.sand` | 1024×1024 | 1024×1024 | 1024×1024 | — | site.ground |  |
| `gymhall.fit.contact` | 512×512 | — | — | — | gymhall.fit | 接觸陰影片,只有透明度 |
| `gymstore.fit.contact` | 1024×1024 | — | — | — | gymstore.fit | 接觸陰影片,只有透明度 |
| `health.fit.contact` | 1024×1024 | — | — | — | health.fit | 接觸陰影片,只有透明度 |
| `hedge` | 256×256 | 256×256 | 256×256 | — | site.court |  |
| `instruments.fit.contact` | 512×512 | — | — | — | instruments.fit | 接觸陰影片,只有透明度 |
| `kitchen.fit.contact` | 1024×1024 | — | — | — | kitchen.fit | 接觸陰影片,只有透明度 |
| `lacquer` | 64×64 | 64×64 | 64×64 | — | music.fit、stage.fit |  |
| `lawn` | 512×512 | 512×512 | 512×512 | — | site.court |  |
| `leaf` | 64×64 | 64×64 | 64×64 | — | entrance.fit、gymhall.fit、lobby.fit 等 7 個 |  |
| `leather` | 256×256 | 256×256 | 256×256 | — | health.fit、instruments.fit、principal.fit 等 5 個 |  |
| `leather.green` | 128×128 | 128×128 | 128×128 | — | gymstore.fit、health.fit、instruments.fit 等 4 個 |  |
| `lemon` | 64×64 | 64×64 | 64×64 | — | club.fit、corridor.basin、entrance.fit 等 16 個 |  |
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
| `letters.meeting.0` | 284×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.1` | 272×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.meeting.2` | 260×256 | 256×256 | 256×256 | — | council.fit |  |
| `letters.pool.log` | 216×256 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.pool.rules` | 424×256 | 256×256 | 256×256 | — | pool.fit |  |
| `letters.pool.today` | 352×256 | 256×256 | 256×256 | — | pool.fit |  |
| `letters.records` | 436×256 | 256×256 | 256×256 | — | gymhall.fit |  |
| `letters.song` | 336×256 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.とびこみ禁止` | 640×128 | 256×256 | 256×256 | — | pool.shell |  |
| `letters.ろ過機 1` | 428×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.ろ過機 2` | 428×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.ろ過機制御盤` | 868×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.コンピュータ室` | 648×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.シャワーを浴びてからプールへ` | 1428×128 | 256×256 | 256×256 | — | poolshower.fit |  |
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
| `letters.努力は裏切らない` | 660×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.図書室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.地理 掛図` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、prep.fit、store.fit |  |
| `letters.多目的トイレ` | 564×128 | 256×256 | 256×256 | — | sign.* |  |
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
| `letters.玄関` | 328×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.理科室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.理科教材` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、store.fit |  |
| `letters.理科準備室` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.生徒会室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.男子トイレ` | 480×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.男子更衣室` | 692×128 | 256×256 | 256×256 | — | arena.fit、poolshower.fit |  |
| `letters.県立青葉台高等学校` | 1068×128 | 256×256 | 256×256 | — | arena.fit、entrance.fit |  |
| `letters.給湯室` | 356×128 | 256×256 | 256×256 | — | wide.fit |  |
| `letters.練習室` | 384×128 | 256×256 | 256×256 | — | instruments.fit |  |
| `letters.美術室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.職員室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.自主創造` | 448×128 | 256×256 | 256×256 | — | arena.fit、site.court |  |
| `letters.舞台袖` | 452×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.英語 カード` | 320×128 | 256×256 | 256×256 | — | gymstore.fit、prep.fit、store.fit |  |
| `letters.落とし物` | 384×128 | 256×256 | 256×256 | — | entrance.fit |  |
| `letters.薬品庫  施錠` | 640×128 | 256×256 | 256×256 | — | prep.fit |  |
| `letters.視聴覚室` | 396×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.通用口` | 360×128 | 256×256 | 256×256 | — | corridor.exit |  |
| `letters.関係者以外立入禁止` | 768×128 | 256×256 | 256×256 | — | poolplant.fit |  |
| `letters.青葉` | 128×128 | 256×256 | 256×256 | — | stage.fit |  |
| `letters.非常口` | 360×128 | 256×256 | 256×256 | — | arena.fit |  |
| `letters.音楽室` | 312×128 | 256×256 | 256×256 | — | sign.* |  |
| `letters.高置水槽` | 392×128 | 256×256 | 256×256 | — | roof.tank |  |
| `library.fit.contact` | 1024×1024 | — | — | — | library.fit | 接觸陰影片,只有透明度 |
| `lobby.fit.contact` | 512×512 | — | — | — | lobby.fit | 接觸陰影片,只有透明度 |
| `mat.green` | 128×128 | 128×128 | 128×128 | — | gymstore.fit |  |
| `men.fit.contact` | 1024×1024 | — | — | — | men.fit | 接觸陰影片,只有透明度 |
| `mirror` | 64×64 | 64×64 | 64×64 | — | health.fit、men.fit、poolmen.fit 等 8 個 |  |
| `music.fit.contact` | 1024×1024 | — | — | — | music.fit | 接觸陰影片,只有透明度 |
| `net` | 32×32 | — | — | — | arena.fit | 網子,只有透明度 |
| `office` | 2048×2048 | 256×256 | 256×256 | — | arena.fit、computer.fit、entrance.fit 等 22 個 |  |
| `office.fit.contact` | 512×512 | — | — | — | office.fit | 接觸陰影片,只有透明度 |
| `paint.door` | 128×128 | 128×128 | 128×128 | — | arena.frame、art.fit、door.slide 等 10 個 |  |
| `paint.green` | 128×128 | 128×128 | 128×128 | 640×640 | classroom.fit、club.fit、council.fit 等 21 個 |  |
| `paint.grey` | 128×128 | 128×128 | 128×128 | — | poolplant.shell |  |
| `panel.cloth` | 256×256 | 256×256 | 256×256 | — | film.fit |  |
| `panel.holes` | 512×512 | 512×512 | 512×512 | — | music.fit、radio.fit |  |
| `panel.men` | 128×128 | 128×128 | 128×128 | — | men.fit、poolmen.fit、wc.door.men 等 4 個 |  |
| `panel.women` | 128×128 | 128×128 | 128×128 | — | door.wide、poolwomen.fit、wc.door.women 等 5 個 |  |
| `panel.wood` | 512×512 | 512×512 | 512×512 | — | arena.shell、gymhall.shell、gymstore.shell 等 5 個 |  |
| `paper` | 128×128 | 128×128 | 128×128 | 640×640 | art.fit、classroom.desks.far、classroom.desks 等 37 個 |  |
| `pipe.blue` | 128×128 | 128×128 | 128×128 | — | poolplant.fit |  |
| `plaster` | 512×512 | 512×512 | 512×512 | 576×576 | arena.frame、arena.shell、art.fit 等 40 個 |  |
| `poolmen.fit.contact` | 1024×1024 | — | — | — | poolmen.fit | 接觸陰影片,只有透明度 |
| `poolplant.fit.contact` | 1024×1024 | — | — | — | poolplant.fit | 接觸陰影片,只有透明度 |
| `poolwomen.fit.contact` | 1024×1024 | — | — | — | poolwomen.fit | 接觸陰影片,只有透明度 |
| `poster.festival` | 512×768 | 256×256 | 256×256 | — | poster.festival |  |
| `prep.fit.contact` | 512×512 | — | — | — | prep.fit | 接觸陰影片,只有透明度 |
| `principal.fit.contact` | 512×512 | — | — | — | principal.fit | 接觸陰影片,只有透明度 |
| `prints` | 2048×2048 | 256×256 | 256×256 | 640×640 | arena.fit、art.fit、classroom.desks.far 等 35 個 |  |
| `quilt.blue` | 128×128 | 128×128 | 128×128 | — | health.fit、kitchen.fit、pool.fit 等 7 個 |  |
| `quilt.pink` | 128×128 | 128×128 | 128×128 | — | health.fit、kitchen.fit、poolwomen.fit |  |
| `radio.fit.contact` | 512×512 | — | — | — | radio.fit | 接觸陰影片,只有透明度 |
| `red` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、art.fit、classroom.fit 等 28 個 |  |
| `rock` | 256×256 | 256×256 | 256×256 | — | site.court |  |
| `roof.coat` | 512×512 | 512×512 | 512×512 | — | gym.outside、roof.bay、roof.house |  |
| `roof.steel` | 512×512 | 512×512 | 512×512 | — | gym.outside、pool.outside、way.shell |  |
| `rubber` | 128×128 | 128×128 | 128×128 | — | club.shell、corridor.basin、corridor.exit 等 24 個 |  |
| `science.fit.contact` | 1024×1024 | — | — | — | science.fit | 接觸陰影片,只有透明度 |
| `screen` | 128×128 | 128×128 | 128×128 | — | pool.fence |  |
| `seat` | 64×64 | 64×64 | 64×64 | — | wc.men、wc.women、wide.fit |  |
| `sign.men` | 64×64 | 64×64 | 64×64 | — | wc.men |  |
| `sign.women` | 64×64 | 64×64 | 64×64 | — | wc.women |  |
| `special` | 2048×2048 | 256×256 | 256×256 | — | art.fit、club.fit、computer.fit 等 11 個 |  |
| `staff.fit.contact` | 1024×1024 | — | — | — | staff.fit | 接觸陰影片,只有透明度 |
| `stain` | 256×256 | — | — | — | corridor.basin、corridor.hydrant、corridor.window 等 11 個 | 雨痕,疊在牆面上,只有透明度 |
| `steel` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、arena.frame、arena.lamps 等 67 個 |  |
| `steel.capped` | 128×128 | 128×128 | 128×128 | — | classroom.desks |  |
| `steel.desk` | 128×128 | 128×128 | 128×128 | — | club.fit、computer.fit、health.fit 等 14 個 |  |
| `steel.tray` | 256×256 | 256×256 | 256×256 | — | classroom.desks.far、classroom.desks |  |
| `steel.white` | 128×128 | 128×128 | 128×128 | 640×640 | arena.fit、arena.frame、arena.lamps 等 85 個 |  |
| `stone` | 256×256 | 256×256 | 256×256 | — | poolshower.fit、wc.men、wc.women |  |
| `store.fit.contact` | 512×512 | — | — | — | store.fit | 接觸陰影片,只有透明度 |
| `tank` | 256×256 | 256×256 | 256×256 | — | roof.tank |  |
| `tank.blue` | 256×256 | 256×256 | 256×256 | — | poolplant.fit |  |
| `tank.yellow` | 128×128 | 128×128 | 128×128 | — | poolplant.fit |  |
| `terrazzo` | 512×512 | 512×512 | 512×512 | — | corridor.basin、corridor.exit、facade.entrance 等 11 個 |  |
| `tile.deck` | 512×512 | 512×512 | 512×512 | — | poolmen.shell、poolshower.shell、poolwomen.shell |  |
| `tile.floor` | 512×512 | 512×512 | 512×512 | — | wc.shell、wide.shell |  |
| `tile.pool` | 512×512 | 512×512 | 512×512 | — | poolmen.shell、poolshower.fit、poolshower.shell 等 4 個 |  |
| `tile.porch` | 512×512 | 512×512 | 512×512 | — | entrance.shell、facade.entrance、gymhall.shell |  |
| `tile.rim` | 512×512 | 512×512 | 512×512 | — | pool.shell |  |
| `tile.sage` | 512×512 | 512×512 | 512×512 | — | wide.shell |  |
| `tile.wall` | 512×512 | 512×512 | 512×512 | — | corridor.basin、facade.wc、health.fit 等 8 個 |  |
| `tube.off` | — | — | — | — | arena.lamps、changing.lamps、classroom.lamps 等 19 個 | 燈管,自發光或純色 |
| `tube.on` | — | — | — | — | arena.lamps.lit、changing.lamps.lit、classroom.lamps.lit 等 18 個 | 燈管,自發光或純色 |
| `twigs` | 256×256 | — | — | — | site.court | 鏤空的葉片,起伏由每片的法線帶 |
| `wainscot` | 512×512 | 512×512 | 512×512 | 576×576 | art.fit、classroom.shell、corridor.basin 等 19 個 |  |
| `water` | 64×64 | 64×64 | 64×64 | — | pool.water、wc.men、wc.women 等 4 個 |  |
| `wc.men.contact` | 512×512 | — | — | — | wc.men | 接觸陰影片,只有透明度 |
| `wc.women.contact` | 512×512 | — | — | — | wc.women | 接觸陰影片,只有透明度 |
| `wide.fit.contact` | 512×512 | — | — | — | wide.fit | 接觸陰影片,只有透明度 |
| `wire` | 32×32 | — | — | — | gate.pool、gymstore.fit、pool.fence 等 6 個 | 網子,只有透明度 |
| `women.fit.contact` | 1024×1024 | — | — | — | women.fit | 接觸陰影片,只有透明度 |
| `wood` | 512×512 | 512×512 | 512×512 | 640×640、576×576 | arena.fit、arena.frame、art.fit 等 49 個 |  |
| `wood.dark` | 512×512 | 512×512 | 512×512 | 640×640、576×576 | arena.fit、arena.frame、arena.shell 等 30 個 |  |
| `wood.red` | 512×512 | 512×512 | 512×512 | — | club.fit、door.wood、entrance.fit 等 14 個 |  |
| `worktop` | 128×128 | 128×128 | 128×128 | — | prep.fit、science.fit |  |
