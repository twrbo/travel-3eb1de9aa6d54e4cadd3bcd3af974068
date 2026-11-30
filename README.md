# Travel Index

旅途中查閱行程的手機優先靜態網站。網址採「國家／出發日期」，城市在行程資料內設定。

[2026-12-18 東京行程](japan/2026-12-18/index.html) 是新增旅程的共用頁面範例。全站規範見 [AGENTS.md](AGENTS.md)，資料欄位和交通安排方式見 [旅程頁共用元件](docs/itinerary-components.md)。

## 本機使用

需要 Python 3.10 以上，檢查 JavaScript 另需 Node.js 18 以上。

```powershell
python scripts/build.py
python scripts/check.py
python -m http.server 8000
```

開啟 http://localhost:8000/ 。產生的 HTML 與資源可直接部署成靜態網站。

## 新增或修改旅程

- 在 [data/trips.json](data/trips.json) 登錄國家、城市與日期，`data` 指向 `data/trips/` 下的旅程 JSON。建置會產生 `<country>/<startDate>/index.html`，以及相應的首頁、國家頁、旅程導覽和轉址。旅程 ID 與國家／出發日期組合須唯一。
- 修改已採用共用模板的行程時，更新旅程 JSON 中的活動順序、交通與座標，重新建置。新增地點後，建置依新起訖查找可用路線，預估出發、抵達與轉乘，並標示時間衝突或資料缺漏。
- 共用頁面在 `templates/trip.html`。首頁、國家列表的版面分別由 `templates/home.html`、`templates/country.html` 管理。2027 東京與 2026 首爾目前仍使用各自的 HTML。
- 執行 `python -m unittest discover -s scripts` 可檢查插入行程時的交通重算、區域交通串接與跨國頁面生成。

## 舊網址

舊的 `tokyo/`、`tokyo/2026/`、`tokyo/2027/`、`korea/2026/` 對照維護在 `data/trips.json` 的 `legacyRoutes`。

- Cloudflare Pages／Netlify 使用建置生成的 `_redirects` 做 HTTP 301。
- GitHub Pages 透過根目錄的 `404.html` 與 JavaScript 轉到現行網址，保留專案子路徑、query string 與 hash。
- `python -m http.server` 僅供預覽現行頁面。正式主機的轉址需在部署站驗證。

公開頁面請依 [個人資料與分享規範](AGENTS.md#個人資料與分享) 維護資料。
