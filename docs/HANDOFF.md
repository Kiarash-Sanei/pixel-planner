# mood-pixels 專案交接

> **狀態：本機已驗收提交，待 GH 發布員單線建倉與 Pages 發布**

## 目標與使用情境

- 產品：**每日情緒像素格 Mood Pixels**（9 人陪審團公投榜 #055｜健康健身與醫療照護）。
- 對標：Daylio / Pixels / How We Feel。
- 80/20 純淨核心：免費版限圖示且情緒日記存雲端怕外洩 → 3 秒點選 5 色情緒＋短標籤（選填一句短記），生成年度 12×31 情緒熱力圖與月份日曆，100% 存本機。
- 適用裝置：全裝置 RWD（桌面 `1280×800` 雙欄工作台＋手機 `390×844` 單手直覺堆疊與月份大格檢視）。

## 施工前查核與適用條件

- 查核日期：2026-12-26。
- 已讀規範：`webApp/AGENTS.md`、`webapp-kit/AGENTS.md`、`publishing.md`、`START.md`、`docs/TASTE.md`、`languages.md`、`legal.md`。
- 專案例外／暫緩：
  - 本版為 `v001 · Beta`（`version.js` 維持嚴格格式 `const RELEASE = 'v001';`，頁首顯示 `v001 · Beta`）。
  - 介面語系：Beta 期完整提供繁體中文（`zh-TW`）與英文（`en`）；外殼說明保留 18 語系翻譯，其餘 16 語系的 App 專用標籤暫以英文回退，轉正前補齊全 18 語系。
  - 分類：屬 (C) 可泛化工具（不標記 `data-region`）。
- 授權紀錄：使用者於當次明確授權一次完成實作、自動化驗收、本機 Git 首次提交、多語名稱、交接文件、Local 清單登記與釋放鎖；**嚴禁**本對話執行 `gh repo create`、推送 GitHub 或異動 `webApps`。

## 檔案分工、資料保存、版本與快取機制

- `index.html` / `style.css` / `app.js`：主程式與暖麻紙極簡 RWD 介面（無外部 CDN、無 emoji 圖示、純 SVG 幾何標誌、Canvas 2D 匯出不含文字之年度 PNG）。
- `locales.js`：18 語系外殼＋完整 `en` / `zh-TW` 產品字串。
- `version.js`：`const RELEASE = 'v001';`（預覽／發版共用來源）。
- `site.js` / `sw.js` / `download.js` / `versions.js` / `history/index.json`：沿用 webapp-kit 標準離線更新隔離、未儲存草稿保護（`window.hasUnsavedDraft()`）、GoatCounter `/mood-pixels/` 統計與歷史版本（首版為 `[]`）。
- `manifest.webmanifest` / `icons/app-{180,192,512}.png`：由 `tools/icons.mjs` 繪製之原創 3×3 情緒像素格麻紙圖示。
- 本機儲存鍵（`localStorage`）：`mood-pixels.language`、`mood-pixels.entries.v1`、`mood-pixels.meta.v1`。
- 離線單檔：`offline.html`（由 `node tools/prepare-preview.mjs` 產生，保留白名單意見箱連結與完整 MIT 授權）。

## 單檔離線版產生與驗收、授權和素材來源

- 單檔產生：`node tools/prepare-preview.mjs` → `offline.html`。
- 授權與素材：原創程式與幾何 SVG／Canvas 圖示，MIT License（TaiOne），系統字型，零第三方執行期套件或外部素材。詳見 [RIGHTS.md](RIGHTS.md)。

## 預覽編號與 GitHub 待發布資訊

- 目前本機版號：`v001`（畫面顯示 `v001 · Beta`）。
- 遠端狀態：**待 GH 發布員單線建倉與發布**（無 `origin` 遠端）。
- 目標儲存庫：`peterkuo/mood-pixels`（Public，`main` 分支根目錄啟用 GitHub Pages）。
- 目標正式網址：`https://peterkuo.github.io/mood-pixels/`
- 建議 GitHub About：`Calm, 100% local daily mood tracker and Year in Pixels heatmap. No account, no cloud, zero ads.`
- 建議 `webApps` 公開清單單行簡介草稿（待發布前與作者確認）：
  - 繁中：「3 秒點選 5 色情緒與短標籤，生成年度像素熱力圖，100% 存本機免上雲。」
  - 英文：「Log your mood in 3 seconds and see your Year in Pixels — 100% local, zero cloud.」
- 統計：GoatCounter `https://taione.goatcounter.com/count`，固定路徑 `/mood-pixels/`（本機與離線檔不送出）。

## 共用測試清單與公開目錄

- `tools/directory-names.json`：已填妥 18 語系當地顯示名稱並通過 `validateDirectoryNames`。
- Local 清單：`catalog.local` 已透過 `node tools/catalog.mjs --add mood-pixels "每日情緒像素格 Mood Pixels"` 登記並 `--refresh`。
- GitHub 公開目錄 `webApps`：**待 GH 發布員發布後投遞 `directory-queue`**。

## 本機預覽、測試與建置指令

```sh
node tools/icons.mjs
node tools/prepare-preview.mjs
node --test tools/verify.mjs
node tools/preview.mjs
```

共用庫靜態與無頭瀏覽器煙霧測試：

```sh
node ../webapp-kit/tools/stability-lint.mjs mood-pixels
node ../webapp-kit/tools/stability-smoke.mjs mood-pixels
```

## 已測項目與結果、實機待測項目

- `node --test tools/verify.mjs`：**19/19 PASS**（含 18 語系外殼與 `data-text`、離線單檔一致性與白名單、GoatCounter `/mood-pixels/` 隔離、歷史版本隔離、`directory-names.json` 18 語系驗證、`preview.mjs` 放行清單、無孤兒控件）。
- `node ../webapp-kit/tools/stability-lint.mjs mood-pixels`：**PASS（0 error(s), 0 warn(s)）**。
- `node ../webapp-kit/tools/stability-smoke.mjs mood-pixels`：**PASS（5/5 gates）**。
- 無頭 Edge（Playwright）端到端驗收（`desktop 1280×800`、`mobile 390×844`、`de`/`ar` RTL、`file://offline.html`）：**12/12 PASS**（0 `console.error` / `pageerror` / 失敗請求、無重複 `id`、無寫死根路徑、無水平溢位、無遮擋控件、手機按鈕均 ≥ 36px；完成開箱範例清除＋復原、5 色情緒＋標籤＋自訂標籤＋短記重整留存、圖例篩選、年度／月份切換、JSON 備份與 PNG 匯出 100 KB、`?` 說明頁與意見箱連結、兩段確認清除全部＋復原、繁中／`de`／`ar` RTL 切換、`file://offline.html` 離線互動）；已人工檢視桌面與手機實繪畫面並確認視覺品質，暫存驗證腳本與截圖已刪除。
- 實機待測（需發布至 HTTPS 後驗收）：iPhone/iPad Safari「加入主畫面」名稱與獨立快取更新、頂端安全區清晰度、Android Chrome 安裝與下載 JSON/PNG、正式站 GoatCounter 入帳。

## 已知限制與下一步

1. 交由常駐窗口「**GH 發布員**」單線排隊執行：建立 `peterkuo/mood-pixels`、推送 `main`、啟用 Pages、線上驗收後投遞 `directory-queue`。
2. 轉正式版（移除 `Beta` 標記）前：補齊其餘 16 語系的 App 專用標籤，並通過 5 角色黑盒假人驗貨（`webapp-kit/docs/PERSONA-QA.md`）。

## GitHub 發布紀錄（GH 發布員）
- **發布時間**：2026-12-26T13:06:28.011Z
- **GitHub 儲存庫**：https://github.com/peterkuo/mood-pixels（Public，分支 `main`）
- **Pages 來源**：`main` 根目錄（`/`）
- **正式網址**：https://peterkuo.github.io/mood-pixels/
- **發布版號**：v001
- **公關佇列**：已透過 `publish-app.mjs mood-pixels --sync --queue` 投遞至 `webApps` 待合批收錄。

- 2026-12-27 (v002): 依 R105/R154 補齊 `[hidden] { display: none !important; }` / `#toast:not(:popover-open):not(.show)` 防護，`stability-lint` 0 錯誤與 `stability-smoke` 8/8 通過。
