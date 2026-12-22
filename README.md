# CAD → MuJoCo → hw-console

在這個目錄執行。需要 uv、Node/npm、make、khana，及含指定 commit 的同層 hw-assets。
工作區以 jobdesk 排程。每個 run 會先建模並驗證，成功才啟動本機模擬。

```sh
jobdesk submit --why "Arm preview" -- ./lab run arm
jobdesk submit --why "Closed loop preview" -- ./lab run stewart
```

- [手臂](http://127.0.0.1:8765/control.html) 與 [六腿平台](http://127.0.0.1:18766/control.html) 各自共用一個物理世界。Components 可開關面板，標題可拖曳。Power 僅控制模擬致動器。
- 只重建用 `./lab build arm`。已有產物只啟動用 `./lab serve stewart --port 18766`。停止時用 `jobdesk kill <本次任務編號>`。
- 兩個案例已建好後，以 `jobdesk run --why "Operator integration" -- uv run python pipeline/integration.py` 在臨時埠測試網頁資產與完整控制回路。初次使用先執行 `npm ci --ignore-scripts`，serve 也會自動安裝。
- 軸承由 hw-assets/parts 的 hwparts 產生。兩個範例固定在 0e226b7101faa0d81db4ba16b628647f3f4e1387。pipeline/hwparts 只讀取固定版本的 parts 子目錄與 catalog.json，支援查詢與參數化生成。下載完整 library 模型請在對應版本的 hw-assets checkout 中執行 hwparts，不會切換工作樹。ASSETS 可指定其他 hw-assets 路徑。STEP、網格、assets、輸出報告均可重建。

## 第三台機器

從 arm 的 Makefile 和 hwc.json 開始，閉鏈則參考 stewart。執行
`./lab run /path/to/device --port 18767`。請僅使用信任的專案，建置會執行其 Makefile 及 Python。

| 所有者 | 維護內容 |
|---|---|
| hw-assets | 可搜尋零件、生成器、來源與授權 |
| 裝置 | Makefile 的 cad、model、verify 三個目標，組裝 STEP、關節與致動器 MJCF、hwc.json、驗證和選用的 operator.toml |
| lab / pipeline | 協調建置與檢查、驅動 MuJoCo、把姿態交給 hwc.serve。全部裝置共用一份 Session |
| hw-console | 產生視覺資產、FK 驗證、連線、操作頁、面板、相機、視角方塊和顯示單位 |

1. 查 hwparts find 及既有裝置，先用現有零件。由同一組尺寸產出 CAD 與對應的 MJCF。明確區分實際測量、估計值和純視覺模型。
2. model 產出 default 場景。支援有範圍的單軸、單位傳動比位置致動器，每個驅動關節需與顯示樹同名。旋轉使用 rad，滑動在 MuJoCo 使用 m，畫面及通訊用 mm。重力、慣量、碰撞和閉鏈條件由機構定義。
3. 直接顯示的樹狀模型只要一份 MJCF。若閉鏈需要不同顯示樹，另放 physics.xml 與 mapping.py 的 transfer(pm,pd,vm,vd)，核對不同姿態的世界座標。只有物理模型步進。
4. operator.toml 只設定 title、view、floor 和初始 panels。面板從 hello.controls 辨識致動器，直接顯示主機回傳的實際位置。無需另寫 HTML、WebSocket 或渲染器。
5. verify 至少檢查運動範圍、故意出錯的反例、致動器反應與獨立運動學。數值驗證後以瀏覽器操作確認。建模需要機構知識，無法從任意 STEP 推斷完整動力學。韌體仿真與實機控制由其他主機實作。

[PartCAD 調查](research/partcad.md) 記錄現有工具的適用範圍。

## 從現有 STEP 開始，或只做到運動學

有 Shapr3D 或其他來源的 STEP 時，先用 khana 內建的 build123d 匯入。以下三步可各自停止。只有要求模擬或操作頁時才需要上面的完整流程。

```sh
jobdesk run --why "Inventory" -- sh -c './lab inspect "$1" 2 > "$2"' sh /path/to/input.step /tmp/inventory.json
jobdesk run --why "Static assembly" -- ./lab cad /path/to/device
jobdesk run --why "Check mechanism" -- ./lab kinematics /path/to/device
```

- `inspect` 不需要裝置目錄。深度預設 1，0 只看整體。JSON 記錄來源 SHA-256、每次出現的索引路徑、原標籤、含子件的實體數與世界座標包圍盒（mm）。中心為包圍盒中心。不要把父子件數相加。索引只對應本次匯入，換檔後重查。多實體葉節點會再展開。核對已內嵌的現成品，避免重複加入。把含私人路徑或未授權的資料留在本機。
- `cad` 只執行裝置 Makefile 的同名目標，產出分組 STEP，檢查尺寸、干涉及拆裝路徑。既有專案可只用這一步。
- `kinematics` 先執行 cad，成功後執行裝置的同名目標。由裝置提供關節、限位與解算，驗證非零姿態、極限、閉鏈殘差、間隙及不可達反例，失敗時回傳非零。STEP 本身不保存這套解算。這兩個目標應可獨立於 hwc、動力學與韌體運行。需要哪個階段才實作對應目標。
- 回歸測試用 `jobdesk run --why "Static workflow" -- uv run --no-project python pipeline/test_static.py`。
## 只重做有變動的工作

`./lab build arm`、`./lab build stewart` 保留原本的完整重建。需要重複建置這兩個範例時，加 `--incremental`。第一次仍完整重建，成功才在裝置目錄儲存 `.lab-build.json`。建置同一台裝置時請勿另開完整建置或修改輸入。

```sh
jobdesk run --why "Arm checked build" -- ./lab build arm --incremental
jobdesk run --why "Stewart checked build" -- ./lab build stewart --incremental
jobdesk run --why "Stewart file check" -- ./lab summary stewart
```

- 比較本機實際輸入內容，包含未提交的修改、裝置 Makefile、管線程式、uv.lock、hwparts 固定版本、uv 與 khana 工具環境。每次沿用前逐檔重算 CAD、模型、軸承與 hwc 資產的 SHA-256。缺檔、內容不符或紀錄損壞時自動完整重建。
- 相同版本省略幾何、模擬模型與畫面資產的生成。每次都執行 hwc check 與裝置 make verify，保留手臂工作空間和 Stewart 閉鏈、控制、顯示映射的獨立驗證。驗證失敗或中途變更會移除本次通過紀錄。變更工具安裝方式或直接修改外部安裝的依賴後，請完整重建。
- 只在固定資產與相依關係的兩個內建範例啟用。實作沿用 [Bazel 的輸入、輸出及環境相依原則](https://bazel.build/remote/caching)，只核對原地的檔案。沒有遠端快取或新服務。

### 既有裝置的交付與摘要

```sh
jobdesk run --why "Project delivery" -- ./lab deliver /path/to/device
jobdesk run --why "Release file check" -- ./lab summary /path/to/release
```

`deliver` 只會在受信任的裝置目錄執行 `make deliver`，由裝置自行處理版本、相依、過期判斷及驗收。未提供此目標的裝置繼續使用 cad 或 kinematics。

`summary` 唯讀檢查本機 `manifest.json`，內建範例使用 `.lab-build.json`。格式為 `schema: 1`、`stages` 內每個步驟有 `key`（64 位小寫十六進位字元）與非空 `files`（目錄內相對檔名至 SHA-256 的對照）。完成時要有版本字串 `variant` 與摘要物件 `summary`，可在步驟記錄 `reused`。檔案不能重複登記或經過符號連結。成功輸出一行 JSON。這能確認清單中檔案內容相符，輸入是否最新、交付是否完整及工程是否可製作仍由原裝置判定。

回歸測試使用 `jobdesk run --why "Delivery checks" -- uv run --no-project --python 3.13 python pipeline/test_delivery.py`。需要專案標準的 uv tool 版 khana。
