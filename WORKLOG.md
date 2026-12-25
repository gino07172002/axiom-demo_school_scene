# WORKLOG

## 2026-12-25 — Claude (Opus 5.6) — M1 結案

**做到哪**:自審第 3、4 輪與計畫補記 3 完成。M1 的驗收動作全部通過;幀時間(C-1)沒有合格樣本,依計畫留到 M4 判定。

**自審第 3 輪修掉的**:`lamps.every: 0` 會讓 `school-build` 崩潰;時段的 `environment` 不是物件時,要到遊戲裡切時段才崩潰;走廊描述寫了不存在的開間會被默默忽略(三項現在都在建置時拒絕並說明,已用壞檔實測);`perf.ps1` 用遊戲時間計算,低於 10 FPS 時低估(引擎每格最多前進 100 ms);`perf.ps1` 啟動失敗會留下時脈記錄程式。第 4 輪零新發現。

**驗證過**:單元測試 6/6、`verify.ps1` 5/5、`coplanar.mjs` 0 組、`live.ps1` 成功;不帶參數執行 `school.exe` 能進標題、沒有 FPS 列、能正常關閉。夜晚走完一樓走廊,探針重烤 0 次。

**幀時間(1805×950,全部是降頻樣本)**:夜晚教室高畫質 48–49 百萬週期、低畫質 22 百萬;早晨教室高畫質 47 百萬。換算 1480 MHz 約 33 / 15 / 31 ms。降到 139 MHz 時實機只有 4–10 FPS。

**還沒驗證**:時脈 ≥ 1400 MHz 的幀時間、聲音聽感(要使用者聽)、手按 Esc 與 T、別台電腦建置。

**下一步**:M2(四層描述檔、檢查、建置報告;A1-1、A1-2、A1-5)。引擎補好 E-18、E-13 後再升 `rev`,升完重拍全部機位。

**踩過的坑**:另一個 session 在編譯時,GPU 閒置也有 70°C,量不到有效幀時間;連結 `school.exe` 也會從一分鐘變成十分鐘。

## 2026-12-25 — Claude (Opus 5.6) — 使用者試玩回報的四項

| 回報 | 根因 | 修法 |
|---|---|---|
| 門框破圖 | 木框與牆柱的面在同一平面(不是陰影,先前 README 寫錯) | 木框凸出 12 mm;新增 `acceptance/coplanar.mjs` 掃整個校園,可見重疊 22 組 → 0 |
| 卡 | 反射探針用預設的 `on_change`,相機一動就全部重烤,每格 2 個 × 6 面,永遠烤不完(E-18);不透明物件沒有排序(E-17) | `refresh: on_load`,只在光線改變時由外掛要求重烤;外掛自己由近到遠排序;玩家視窗預設改小 |
| 桌子和地板分不出來 | 同一種棕色木紋 | 新材質 `desk`(淺米色),地板調深 |
| 走不進桌間 | 走道 37 cm,人的碰撞體 48 cm | 走道 48 cm、桌子碰撞體每側內縮 6 cm、椅子推近桌子並加碰撞;新走查 `desks` 走完七條走道 |

**順帶找到並修好**:聲音的聆聽位置停在標題鏡頭(相機實體沒跟著動);世界格式改變後,舊的 `data/play.sqlite` 會讓遊戲打不開,現在改名保留再建新檔(E-19)。

**驗證過**:單元測試 6/6;`verify.ps1` 5/5;`coplanar.mjs` 0 組;`live.ps1` 與 20 張機位圖看過;舊存檔啟動兩次都成功。同一台機器的實機 FPS 由 10–25 變成 28–38(視窗也從 1805×950 變成 1440×900,所以不全是程式的功勞)。移動中每格重烤 2 → 0。

**還沒驗證**:全速時脈下的幀時間(GPU 仍會降到 139 MHz)、聲音實際聽感。

## 2026-12-25 — Claude (Opus 5.6) — M1 骨架可玩,推上 GitHub

**做到哪**:M1 的東西都在,而且能玩:兩層校舍西段(4 間教室、走廊、樓梯、後門)、無縫單一世界、標題/導覽/自由移動、門與電燈開關、早晨與夜晚、音樂與音效。

**驗證過**(指令與結果):
- `cargo test --workspace`:5/5。單元測試抓到走不上 16 cm 教壇,已修(`walk.rs`,靠膠囊圓底爬,不用 rapier 的 autostep)。
- `scripts/verify.ps1`:door、stairs、switch、yard 4/4。
- `acceptance/live.ps1`:真實視窗的標題、導覽、開門與開關燈提示、暗房。抓到兩個只有實機才看得到的問題,已修:提示沒有白框(U-01)、HUD 編譯失敗時整個停用但腳本照樣回報成功。
- `scripts/shots.ps1`:10 機位 × 2 時段,全部看過。

**還沒驗證**:有效條件下的 GPU 時間(C-1)、顯存、聲音實際聽感、不帶參數直接執行 `school.exe`、手按 Esc 與 T。實機約 10–25 FPS,**未達標**,但樣本全部無效:`perf.ps1` 跑了 12 組加 4 組冷卻後的單組,時脈都只有 139–1063 MHz(旗標 0x20),等 3 分鐘也降不到 60°C。對抗自審只跑了第一輪(找到掉出地圖無法救回,已修),所以 M1 **還沒結案**。

**新增**:低畫質設定(`school.quality`,標題選單可切;關 SSAO、燈光減半)。實測 SSAO 確實關閉。

**下一步**:機器冷的時候跑 `acceptance/perf.ps1 -CoolTo 60 -Times night -Levels high -Only classroom` → 自審第二輪 → 計畫補記 → M2。

**踩過的坑**:
- 只用 `cargo build --workspace`;`-p` 的 feature 不同,會重編整個引擎(約 25 分鐘)。
- 實機截圖時,真實滑鼠會轉動視角;`live.ps1` 在每張圖之前重新定位。
- AUL 容器的框線要寫 `border_color` + `stroke_width`;`border` 靜默無效,`border_width` 會讓整份 HUD 停用。
- `agy` 1.6.4 有 Lyria 音樂,但本帳號未開放(X-01);改用 `agy -p` 作曲、本地算繪。更正上一條的「沒有音訊工具」。

**環境**:引擎改由 GitHub 取得,釘在 `911b8da`(與原本的 `53f74aa` 只差兩份文件,程式碼相同)。用 `cargo update --workspace` 換,其他套件版本不變。文件裡提到的 `53f74aa` 指同一份程式。

## 2026-12-25 — Claude (Opus 5.6) — 研究、規劃、驗收標準

**做到哪**:規劃階段完成,尚未寫任何正式程式。產出:
- `docs/RESEARCH.md`:對標學校(久喜北陽高校定配置、旧足利西高校定氛圍)、法規尺寸
- `docs/plan-school.md`:決策、結構、配置、13 個里程碑、風險
- `docs/ACCEPTANCE.md`:驗收項目、視覺驗收流程、門檻
- `docs/ENGINE-GAPS.md`:引擎與 UI 缺口(使用者要求持續記錄)
- `docs/evidence/spike/`:原型截圖與生成素材樣本

**下一步**:等使用者確認計畫,並回覆計畫書第 8 節的兩個問題(是否先補 E-01、E-02;BGM 來源)。確認後開始 M1。本目錄還不是 git repo,M1 第一步要建立。

**踩過的坑**:
- 本機 MX150 到 74°C 會降到 139 MHz,效能數字差三倍以上。量測前先冷卻到 65°C 以下,每輪間隔 30 秒,並用 `nvidia-smi --query-gpu=clocks.gr,clocks_throttle_reasons.active` 確認旗標沒有 `0x20`。
- 系統沒有可用的 Python(PATH 上的是 Windows 商店捷徑)。用 Blender 內附的,或 Node。
- Blender MCP 連線逾時;改用 `D:\rust_learn\.tools\blender\blender-4.5.3-windows-x64\blender.exe` 無頭執行,正常。
- 引擎的 `docs/lighting.zh-TW.md` 部分過時,以程式碼為準(E-43)。
- `agy` 沒有音訊工具;codex 出圖品質好,約 2 萬 token 一張。

**環境**:引擎 `53f74aa`(分支 `engine-separation`,只在本機),執行檔 `D:\rust_learn\target\release\axiom.exe`(12/17 建置;之後 `mesh_render`、`lighting`、`ssao`、`static_mesh`、`snapshot` 都沒有改動)。沒有修改引擎或 UI 的 repo。
