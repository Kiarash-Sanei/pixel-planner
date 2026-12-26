# mood-pixels 專案規則

此為獨立的 GitHub Pages Web App（**每日情緒像素格 Mood Pixels**，Top 100 #055｜健康健身與醫療照護）。先讀全域指示指定的共用庫，或相鄰的 `../webapp-kit/AGENTS.md` 及其共用章節。無法存取時，讀 [完整規則快照](docs/WEBAPP-RULES.md)。本專案的具體例外優先。用繁體中文溝通。

- 每次施工先依共用開工流程檢查規範更新。已登記時從共用庫執行 `node tools/audit.mjs changes mood-pixels`，核對收件匣和適用範圍。無可靠基準時重讀完整原文。再按固定順序查本專案的 `README.md`、`docs/HANDOFF.md`、`docs/KNOWLEDGE.md`（必先完整讀完第一層與第二層）、`docs/RIGHTS.md` 和 Git 工作區；預設嚴格隔離不讀其他專案。保留既有修改。討論定案、出現隱性技術取捨、解坑或換題時依共用庫 `docs/KNOWLEDGE.md` 自動記錄重點並定期壓縮；使用者說「`收尾`」時依共用庫標準收尾 SOP 辦理。
- 只有本產品負責窗口可依授權改本產品。跨案問題回報，不代改其他 App。
- App 交付內容修改後先核對 `origin/main`（首次未建倉前略過），第一次預覽前執行 `node tools/prepare-preview.mjs` 編下一版並建置單檔，再跑 `node --test tools/verify.mjs` 及共用庫 `stability-lint.mjs` / `stability-smoke.mjs` 驗證。用 `node tools/preview.mjs` 預覽。
- 明確同意 Git 與 GH 後才依共用流程推送發布。**新 App 首發採 GH 單線發布解耦模式**：本專案已完成本機驗收提交，統一由常駐窗口「**GH 發布員**」單線建倉、推送、啟用 Pages 與投遞 `directory-queue`。

## 新舊 App 交付重點

- 版號 `version.js` 維持小寫 `v` 加三位數格式（`v001`），頁首於 Beta 試作期低調顯示 `v001 · Beta`（旁附不可點擊純文字 `by TaiOne`）。
- 從瀏覽器及公開清單開啟工具自動查版；從主畫面安裝版啟動則僅於「？」按「檢查更新並安裝」時更新（有未儲存短記草稿時不強制重載）。快取隔離，下載 HTML 固定版本。
- 保留「？」歷史版本（`history/index.json` 首版為 `[]`）。
- 保留「？」底部意見與許願箱連結（精確指向 `https://peterkuo.github.io/webApps/feedback/`）並列入 `verify.mjs` 離線白名單。
- 填妥 `tools/directory-names.json` 18 語系當地名稱；Beta 期間介面提供完整 `en`＋`zh-TW`，其餘 16 語系暫以英文顯示 App 專用標籤（外殼說明維持 18 語系），轉正（移除 `Beta`）前再補齊全 18 語系並通過 5 角色黑盒假人驗貨（Persona QA）。

## 本專案特有需求

- **80/20 純淨核心**：3 秒點選 5 色情緒＋短標籤（最多 5 個，支援自訂）＋選填一句短記（≤ 140 字），即時生成年度 12×31 情緒像素熱力圖與月份日曆雙檢視。
- **零上傳隱私底線**：100% 純前端靜態網頁（零後端、免登入、零廣告、零外部執行期 CDN），所有情緒紀錄、標籤與短記只存在瀏覽器 `localStorage`（鍵前綴 `mood-pixels.`）。
- **開箱範例資料**：首次造訪（尚無儲存資料時）載入標記 `demo: true` 的年度範例紀錄，可立即點擊互動體驗，並附一鍵「清除範例重新開始」＋ 9 秒內可復原（Undo）。
- **匯出與備份**：一鍵匯出／匯入 JSON 備份（匯入採日期合併並支援 Undo，檔案上限 2 MB）；「匯出年度圖（PNG）」僅繪製色格與統計數字，**嚴禁包含私人短記或標籤**。
- **防 iOS Safari 坑**：無 40MB+ AI 模型、無 FFmpeg.wasm / COOP / COEP；輸入框字體維持 `1rem`（16px）防自動放大；採 `100dvh` 與 `env(safe-area-inset-*)`；使用本地 `YYYY-MM-DD` 避免 `toISOString()` 跨時區偏移。
- **視覺品味（TASTE.md）**：暖麻紙色極簡文具風格，禁廉價 emoji 充當主介面圖示，5 色情緒採低彩度植物／礦物色盤搭配等寬線條 SVG 幾何標誌與可點擊篩選圖例。
