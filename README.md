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
- 軸承由 hw-assets/parts 的 hwparts 產生。兩個範例固定在 af4c92be396f2ad5d3e03265d33b25b45883d571。pipeline/hwparts 只讀取固定版本的 parts 子目錄，不會切換工作樹。ASSETS 可指定其他 hw-assets 路徑。STEP、網格、assets、輸出報告均可重建。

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
