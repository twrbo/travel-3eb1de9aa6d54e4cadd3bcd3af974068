# 旅程頁共用元件

目前共用的是活動卡、餐廳候選卡、站牌、可收合交通與手機樣式；每日頁、總覽、地圖及資料來源仍由各旅程負責。範例實作為 `scripts/render_tokyo.py`，行程資料為 `data/trips/tokyo-2026-12-18.json`。

## 產生活動與交通

Python 產生程式在 `scripts/` 下執行時：

```python
from trip_components import configure, transport, activity

configure(trip_data)  # places、stations、lines 使用同一份資料
route_html = transport(item, previous_place)
card_html = activity(item['place'], item, number, route=route_html)
```

`item` 依東京資料範例包含 `place`、`start`、`end`、`depart`、`total`、`legs`、`walk`、`exit`、`note`；站點含 `name`、`local`、`english`、`line`，路線含 `name`、`color`、`source`。未確認的資料保留狀態文字，不能複製東京站名或時間。`luggage_warning` 可提供必須直接顯示的行李提醒。

同一餐的主選及備選使用 `activity(..., alternative=True)` 產生各張候選卡，外層依東京的 `meal-section`、`meal-grid` 結構放置共同交通。地圖與實際主選必須同步；備選不可加入主要路線。

## 樣式與互動

頁面載入 `assets/css/itinerary.css`，body 使用 `itinerary-trip` class；既有 `tokyo-trip` 也相容。樣式依賴本專案既有的 `japan.css`、`korea.css`、`flights.css` 與 `navigation.css` 的基礎元件。收合使用原生 `details`，可由滑鼠、觸控及鍵盤操作；日期切換、候選切換、地址複製與地圖需接上對應旅程腳本。

注意：共用 Python 元件目前的目的地與車站連結使用 Google Maps，日文站名標示為 `ja`。其他國家不可直接當成適用：先依當地導航與語言調整元件，再產生並驗證。`scripts/render_tokyo.py` 含東京專用的住宿、日期、總覽與地圖資料，不能直接拿來產生另一趟旅程；新旅程的完整通用產生器尚未實作。

修改東京資料後執行 `python scripts/render_tokyo.py` 與 `python scripts/check.py`。其他旅程加入目錄或導覽時，依 `AGENTS.md` 執行 `scripts/build.py` 與檢查，並完成手機及桌面預覽。
