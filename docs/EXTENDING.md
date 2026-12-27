# 改校舍:換房間、加樓層、加建物

校園由四層 JSON 描述檔決定,每一層只寫下一層的檔名。改完執行:

```powershell
.\scripts\build.ps1
```

缺少的門牌與夜間燈光會自動用 Blender 補做。寫錯時不會輸出任何檔案,並列出**檔案、欄位、原因**,例如:

```
site/floors/a-2f.json: bays: the floor is 15 bays wide and the one below it (A-1F) 13: its last rooms would stand on nothing
```

| 檔案 | 決定什麼 |
|---|---|
| `site/campus.json` | 有哪些建物,放在哪裡(`at`:x 東、y 上、z 南,單位公尺;`yaw`:逆時針度數,90 的倍數) |
| `site/buildings/*.json` | 建物有哪些樓層(由下往上);有 `roof` 就能從樓梯走上屋頂,四周自動圍上圍網,`roof.parts` 是放在上面的東西 |
| `site/floors/*.json` | 一層樓由西到東放哪些房間,走廊哪一格不是普通窗戶(出入口 `exit`、洗手台 `basin`、消防栓 `hydrant`,見 `kit/corridors.json`) |
| `kit/rooms/*.json` | 一種房間:寬幾格、用哪些模型、門、燈、開關、門牌、到達點、導覽鏡頭 |

一格(開間)寬 4.5 m,一層高 3.6 m。

## 換一間房間

在樓層檔把 `room` 改成另一種房間。`id` 不要動,它是固定編號。

```json
{ "id": "2-1", "room": "art" }
```

門牌、名稱、燈、開關、門、碰撞、到達點和導覽鏡頭會跟著變。整層的總寬度要和下一層相同,所以寬 2 格的房間換成寬 2 格的房間,或用兩個 1 格的補滿。

## 加一層樓

1. 複製 `site/floors/a-3f.json` 成 `a-4f.json`,改 `id`、`name` 和教室的 `id`。
2. 在 `site/buildings/a.json` 的 `floors` 最後加上 `"a-4f"`。

樓梯要和下一層在同一格。屋頂、圍網和屋頂上的東西會自動往上移,樓梯間的樓層牌也會跟著變(做到 6 樓為止;再高要在 `blender/kit.py` 加 `stair.number`)。

拿掉一層就從 `floors` 刪掉那一項。標題畫面的導覽(`site/presentation.json` 的 `tour`)如果指到那層的房間,也要一起拿掉,否則建置會拒絕並說是哪一個。

## 加一棟建物

1. 建立 `site/buildings/x.json` 和它的樓層檔。所有樓層的 `id` 在整個校園不能重複。
2. 在 `site/campus.json` 的 `buildings` 加上 `{ "file": "x", "at": [45, 0, 84], "yaw": 180 }`。

`at` 是建物西南角的位置。建物不能重疊,也不能超出圍牆。

### 不是「一排房間」的建物

體育館這種房間大小不一、沒有走廊的建物,用 `spaces` 取代 `floors`,逐間寫位置(`site/buildings/c.json`):

```json
{
  "id": "C",
  "parts": [{ "mesh": "gym.outside" }],
  "spaces": [
    { "id": "arena", "room": "arena", "at": [6, 0, -7.5], "beside": "stage" },
    { "id": "stage", "room": "stage", "at": [6, 0, -39.5], "beside": "arena" },
    { "id": "club-1", "room": "club", "at": [0, 0, -21.5], "name": "バスケットボール部" }
  ]
}
```

- `at` 是房間西南角,從建物的西南角算起,可以加 `yaw`。
- `parts` 是整棟的東西,例如外牆與屋頂。
- `beside` 寫隔壁那一間,敞開相連或只隔一扇門都要寫:夜裡那一間的燈會照進來,也照在門朝它的那一面。沒寫的話,從隔壁看過去門是黑的。
- 房型用 `size`(寬、高、深,公尺)取代 `bays`。`open` 表示有一面沒有牆,`outside` 表示在室外(渡り廊下)。

移動或旋轉整棟只要改 `campus.json` 的 `at` 與 `yaw`。

### 戶外的區域

平面圖(M 鍵)由描述檔算出,不必另外畫。規則只有名稱:

- 樓層的 `name` 寫成「建物 樓層」,中間一個空格,例如「本館 4階」。同一個建物名稱的樓層會合在一起,右側就會多一個選項。
- 用 `spaces` 的建物,在建物檔寫 `"name"`,例如「体育館」;分成兩個檔的上下層寫「部室棟 1階」「部室棟 2階」,在 `site/campus.json` 裡下層排前面。沒有寫就用最大的那個房間的名稱。
- 整棟都是戶外區的建物檔(正門、校庭)不算建物,每一區直接畫在全圖上。

正門的並木、駐輪場、校庭、球場也是 `spaces`,房型寫 `"outside": true`(`site/buildings/f.json`、`g.json`)。這樣它們一樣有名字、導覽點與傳送點。

- 沒有燈的戶外房型(校庭、網球場、籃球場)再加 `"moonlit": true`:夜裡和地面一樣由天空照亮,不必算燈光圖。這種房型不能有 `lamps`,也不能寫 `beside`。
- 有燈的(並木、駐輪場、社團棟的走廊)照常寫 `lamps`。戶外的燈夜裡只存在燈光圖裡,白天打開看不出來。

### 樹和其他單件

不屬於任何房間的東西寫在 `site/campus.json` 的 `ground`,每件可以有位置與方向:

```json
{ "mesh": "tree.oak.2", "at": [24.2, -0.1, -21], "yaw": 130 }
```

樹有 `tree.cherry.1` 到 `3`、`tree.oak.1` 與 `2`、`tree.ginkgo`。一棵 500–900 面,種之前看一下 `report.json` 還剩多少。樹幹有碰撞,樹冠沒有。地面高度是 -0.16。

## 加一種房間

複製 `kit/rooms/classroom.json` 再改。座標以房間西南角的地板為原點,z 往北是負的(教室從 0 到 -7.5,走廊到 -10)。模型名稱來自 `blender/`:校舍與教室在 `kit.py`,廁所在 `wc.py`,一格寬的小房間在 `office.py`,屋頂設施在 `roof.py`,管理棟一樓在 `admin.py`,二、三樓的特別教室在 `special.py`,中庭植栽在 `court.py`,樹在 `trees.py`,校庭與球場在 `yard.py`,正門、駐輪場與街道在 `gate.py`,社團棟在 `clubhouse.py`,體育館的主館與舞台在 `gym.py`,其他房間、外牆與渡り廊下在 `annex.py`;每個 `@module` 函式產生一個 GLB。新增後執行 `.\scripts\build.ps1 -Kit -Only 模型名稱`。

房型還有幾個選填欄位:

- `daylight`:從窗戶照進來的天光,`{ "at": 窗中心, "size": [寬, 高], "range": 照多遠 }`。窗戶不朝北就加 `yaw`(90 朝西、-90 朝東,只能是 90 的倍數),有好幾面窗就寫成陣列。顏色與強度由時段決定(`site/presentation.json` 的 `daylight`),夜晚沒有。相鄰而且窗戶高度相同的房間共用一盞;同時最多亮 `daylight_budget` 盞。
- 模型的 `far`:離房間 4 m 以上(可用 `reach` 改)時換成的低面數替身,例如 `{ "mesh": "classroom.desks", "far": "classroom.desks.far" }`。
- 平開門(`swing`)的 `"both_ways": true`:永遠往使用者的反方向開。沒有寫的話只往 `degrees` 的方向開,有人擋住時會等他退開。
- 模型名稱裡的 `{level}` 會換成樓層的數字。

### 夜裡的燈光

夜裡所有房間的光都是事先算好的圖(引擎同時只算得起幾盞燈,而且家具擋不住它們的光,見 `ENGINE-GAPS.md` E-02、E-03)。房間裡換成另一個模型、多放一樣東西時,`build.ps1` 會自己補算。只改了位置、燈的亮度,或同一個模型的樣子,它看不出來,要執行:

```powershell
.\scripts\build.ps1 -Light
```

只會重算有變動的房型,一種約 20 秒。每種房型分三層:沒燈時的夜色、走廊的燈、自己的燈,引擎把亮著的加起來,所以每一間都能各自開關。同一種房型的每一間共用同一組圖(樓梯的最上層另有一組),旁邊固定假設是普通的小房間。

模型上的每個面都要有自己的位置,由 `blender/layout.py` 自動安排;圖的大小在 `blender/kit.py` 的 `texels_of_light`。透明的面不會拿到光;有顏色的鏤空材質(網子、地板畫線)要列在 `blender/light.py` 的 `FILMS`,否則夜裡是黑的。

## 改時段

`site/presentation.json` 的 `times` 是四個時段。`clock` 是校內時鐘的時刻,`sun` 是太陽或月亮(方位由北順時針、高度,單位度),`environment` 直接交給引擎。沒有 `daylight` 的時段就是夜晚。

切換時一切在 3 秒內漸變,條件是四個時段的 `sky` 都用 `gradient`、`exposure` 都相同;引擎對其他設定會一次跳過去(E-29)。

雲、日、月、星畫在 `site/campus.json` 的 `sky` 指定的穹頂上,由 `site/shaders/sky.wgsl` 依太陽的方向與顏色決定;拿掉 `sky` 就只剩漸層。

## 讓模型用自己的著色器

`site/materials.json` 以模型名為鍵,`shader` 是 `site/shaders/` 裡的檔案,`textures` 是 `textures/` 裡的圖(最多 4 張),`parameters` 依序是著色器的 `params0` 到 `params3`(最多 16 個數字),`blend` 是半透明,`mask` 是照模型原本的材質決定哪些面鏤空。目前有天空、泳池水面、淋浴的水、樹四種。引擎不接受迴圈與 `discard`。

用自己的著色器的模型不拿燈光圖,受光要自己算。夜裡的燈只畫在燈光圖上,著色器看不到;`lit` 寫燈亮著時要改成多少的參數,例如 `"lit": { "lamps": 1 }`,房間或隔壁的燈打開時就會換過去。

泳池的水是一片平面:池底、池壁、泳道線和水裡的光紋都由 `water.wgsl` 依參數算出來(引擎沒有折射)。改了 `blender/pool.py` 的 `TANK`、`DEPTH` 或 `LANES`,要一起改參數的 `length`、`width`、`depth`、`lanes`;其餘參數是四周的牆有多遠、多高,只影響倒影。

## 放水

- **可以走進去的水**:房型的 `water` 給兩個角落 `from`、`to`。腳在裡面時走得慢,腳步聲換成 `audio/sounds.json` 的 `wading`。水只管走路,池子本身的牆與出水的斜坡是模型的碰撞。
- **可以開關的水**:`use` 的 `action` 寫 `{ "kind": "flow", "stream": 模型, "hum": 音效 }`。`stream` 以閥門為原點,打開時才出現;`hum` 是持續的水聲。

## 掛一個時鐘

在模型裡呼叫 `wall_clock(m, x, y, z)`(朝東的牆)。鐘面留在模型上,指針由建置工具另外放上去,會跟著時段轉。

牆上要貼的紙、螢幕畫面、招牌都在圖集裡:`textures/src/` 的 `make.mjs`(教室)、`office.mjs`(行政)、`special.mjs`(特別教室)。加一塊之後跑 `node textures/src/make.mjs special`,模型裡用 `m.print(名稱, ...)` 貼上。

只想換模型的樣子,改 `blender/` 裡同名的函式,或直接換掉 `content/campus/mesh` 的 GLB:所有同型房間會一起變。不過夜裡的燈光圖是照原本模型的第二組座標排的,直接換掉的 GLB 夜裡會有錯位的亮塊;要在夜裡也正確,就把模型做進 `blender/`。減面的做法見 [TRIANGLES.md](TRIANGLES.md)。

## 換海報、通知、板書、遠景

這些是排版出來的貼圖,內容都在 `textures/src/make.mjs`(HTML 與 Canvas)。改完執行 `node textures/src/make.mjs`(需要 Chrome 或 Edge),再執行 `.\scripts\build.ps1 -Kit`。圍牆外的街景由 `site/campus.json` 的 `backdrop` 指定;離中心約 380 m 以外會被天空穹頂蓋住。

## 建置時會檢查什麼

- 樓層比下一層寬或窄、上下層樓梯對不上、沒有樓梯
- 門前或門後半公尺內有牆或家具,電燈開關被擋住
- 站在某處時,6 m 內的燈超過 `lamp_budget`
- 到達點在家具裡或沒有地板
- 建物重疊或超出基地,同一棟的兩個 `spaces` 重疊
- 面數、顯存、模型種類、燈、物件數超過上限(實際數字在 `content/campus/report.json`)
- 自己的著色器:沒有這個模型、檔案或貼圖,參數超過 16 個,`lit` 改了不存在的參數
- 找不到的房間、模型、音效、燈組、導覽房間,以及重複的 id

驗收:`.\acceptance\extend.ps1` 會在副本上實際換房間、減成兩層樓、加到四層樓、加一棟有樓層的建物、一間自由擺放的小屋,並走一遍,只換一個模型檔,再確認 45 種錯誤都被拒絕。
