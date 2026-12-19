# 通用 CAD 組裝到模擬流程設計

日期：2026-12-20。這是調查與設計，候選工具的完整整合、效能與閉鏈尚未驗收。

## 目標

從既有資產與新建零件建立靜態 CAD 組裝，逐步加入機構與動力學，交付一個機器專案，使 hw-console 可顯示與操作，MuJoCo 可執行物理模擬。進一步可接相同控制軟體、韌體或實體控制器，驗證更多行為。

## 職責邊界

- hw-assets 儲存和搜尋可重用的零件與既有組裝。記錄版本、授權、來源及近似程度。
- 個別機器 repo 擁有整機設計、零件引用、座標、組裝、關節、物理假設、MJCF、控制與驗證。
- build123d 組合幾何，cad-khana 做可表達的幾何聲明與驗證。
- MuJoCo 負責剛體物理，MJCF 是其原生模型。其它物理領域使用適當引擎，hw-console 目前只明確支援 MuJoCo 路徑。
- hw-console 定位為物理環境可視化工具。它接收機器專案準備的 MJCF、網格、hwc.json 和執行中的 Session，提供顯示、操作、通訊與回放，以及現有的模型建構與資料契約輔助。hwc/1 保持相容，不把設備資料搬進 hw-console。

## 流程與交接

1. 選取 hw-assets 資產或新建元件，固定資產庫 checkout commit 與 STEP SHA-256。git pin hwparts 本身目前不固定 catalog。
2. 在設備 repo 定義各零件實例與位置，使用 CAD 座標框和 build123d 接合方式輸出靜態 STEP。檢查零件數、相對位置及合理碰撞。此階段允許只做外觀和配置。
3. 為剛性連接的零件分組成 link，定義關節父子、型別、位置、方向、限位、零位，定義閉鏈額外連結。規格值只有一處來源，輸出是衍生物；採用既有工具原生表示與標準格式，不預先發明新語言。
4. 指定質量、重心、慣量、材料、摩擦、阻尼、馬達和感測器，標明來源及估計值。CAD 外觀網格和物理碰撞幾何分開；用簡單幾何或 CoACD 處理凹形碰撞。
5. 優先採用實測可用的現成匯出工具，產生 MJCF 和網格，閉鏈用 MJCF equality 並驗證初始閉合；開鏈可額外輸出 URDF。不要承諾靜態 STEP 可自動推斷正確機構或控制模型。
6. 機器 repo 提供 hwc.json、home pose，執行 hwc check/build 生成 hw-console 模型和 provenance。關節名、順序、尺度與座標需一致。建立真正呼叫 mj_step 的 session、致動器控制和 frame 推送，才算具備物理模擬；只設定關節位置屬運動學預覽。
7. 穩定的模型可連接既有控制程式或虛擬韌體；實體控制器為 HIL，增加系統辨識與實物量測時可校正模型。不以模擬通過代表實機保證。

## 工具調查

| 工具 | 價值 | 是否直接採用 |
|---|---|---|
| build123d joints + cad-khana | 現有工具，STEP、接合與幾何驗證 | 沿用；joint attach 是定位機制，閉鏈需額外解姿態 |
| PartCAD + partcad-sim-mujoco | 有資產、組裝、關節與 MJCF 模擬；有潛力減少自建轉換 | 優先做隔離 PoC，驗證與 hw-assets、hwc 和固定 MuJoCo 版本的相容。文件有預設材料假設，不能默認 |
| text-to-cad 上游 CAD → MJCF | 上游文件描述實際匯出功能與閉鏈限制 | 本機固定 0.8.4 未找到該功能。隔離測試上游固定版，不更動已安裝版本 |
| build123things | build123d 之上提供裝配與 MuJoCo 匯出 | 隔離實測；Ubuntu/Python 3.12 的上游說明不能證明本機可用或閉鏈支援 |
| FreeCAD Assembly2MuJoCo | 已有 FreeCAD 組裝的候選匯出 | 針對既有 FreeCAD 使用者研究，不把 GUI 作為現有路線的必要條件 |
| sw2robot | SolidWorks mates 可導出 URDF/MJCF | 有 SolidWorks 資料時考慮；提取需要 Windows 與 SolidWorks |
| Onshape-to-robot | Onshape 裝配轉機器人格式 | 已有 Onshape 專案時適用，需要雲端與 API |

## 驗收設計

先用兩個互補例子測試候選方案，以同一套基準評估：

- 開鏈兩連桿手臂。從兩個 hw-assets 零件開始，靜態組裝、建立兩關節、質量與致動器、匯出並接 hw-console。用數值驗關節軸、零位、限位、姿態，以及重力下有無真正運動。更改一個 CAD 尺寸後重建，確認關聯和版本一致。
- 閉鏈 Stewart 簡化腿或四連桿。測裝配零位、閉鏈殘差、全行程、碰撞與約束，在關閉重力條件下先量幾何殘差。比對 MuJoCo 與獨立 IK/Drake 結果，測 viewer 顯示一致。

兩者都要測 STEP 裝配、MJCF 編譯與讀回、單位、質量慣量、碰撞替代形狀、hwc check/build 和動力學 session。故意放反關節軸或造成干涉的反例應能被相應驗證發現。缺少支援的候選必須明確報告，不能靜默刪除關節或改成固定。

現有 hw-console 對球關節、同一 body 多個 wire joint 有限制，viewer 不自行解 equality/tendon。閉鏈及多自由度要用已證明的顯示模型、狀態映射或提出相容性變更，不能宣稱任意模型一鍵可用。

## 決策規則

保留既有工具。先在隔離環境固定依賴與 commit，對照代表案例與測試結果。如果 PartCAD 或其他工具已解決關鍵步驟就採用或薄封裝；只在經驗證有缺口時，於機器專案中寫最小轉換，第二個機器有相同需求才考慮抽共用。任何 hwc/1 變更遵守凍結契約。

## 主要資料來源

- https://partcad.readthedocs.io/en/latest/config_assemblies.html
- https://github.com/partcad/partcad-sim-mujoco
- https://github.com/zoulamar/build123things
- https://github.com/earthtojake/text-to-cad/blob/main/skills/cad/references/kinematics.md
- https://github.com/AnesBenmerzoug/FreeCAD-Assembly2MuJoCo
- https://scikit-robot.readthedocs.io/en/latest/reference/how_to_create_urdf_from_cad.html
- https://mujoco.readthedocs.io/en/stable/computation/
- 本機 hw-console/README.md、stewart-platform-2-0/docs/architecture.md、duck-sim/README.md

## 本機實驗紀錄

使用隔離 uv 環境測試 build123things 官方串聯機械臂例子，固定上游 commit `39e65b8262767a55a4bc5dcae48529d5854cbce9`。第一次安裝後因缺少 `pystl` 無法啟動，補上其 requirements.txt 指定的 `pystl==0.1.1` 後，例子產出 MJCF 和 8 個 STL。MuJoCo 3.17.0 可載入並前進一步，模型報 20 個 body、4 個 joint、0 個 actuator，時間 0.002 秒。這只證明範例能輸出並執行一步，尚未驗證幾何位置、關節限位、閉鏈、控制或 hw-console 相容性。上游依賴 build123d 0.9.1，和現有專案版本有差異；其匯出程式的關節限位輸出被註解，且尚未合併固定連桿。
