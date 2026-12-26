# 旅程頁共用元件

[2026-12-18 東京行程](../japan/2026-12-18/index.html) 是後續旅程的版型、樣式與互動基準。新增或遷移旅程時沿用 `templates/trip.html`、`assets/css/itinerary.css` 與 `assets/js/itinerary.js`，以旅程資料帶入內容。建置會從同一份活動資料產生每日摘要、活動卡、交通區塊、指定地點索引和地圖編號。開啟日期面板時自動載入當日地圖，載入失敗可重試。

## 新增旅程

1. 在 `data/trips.json` 新增目錄項目，填寫唯一的 `id`、`country`、`city`、`startDate`、`endDate`，並用 `data` 指向 `data/trips/` 下的 JSON 檔名。
2. 在旅程 JSON 定義 `timezone`、`places`、`days`。每日依目錄日期順序列出，每一天有 `date`、`title`、`items`，以 `origin` 指定起點、`ready` 指定可出發時間。每日頁首只顯示 `title`，不重複日期或渲染獨立說明；安排理由與提醒透過相關 `items[].note`、`highlights` 或交通備註呈現，避免重複。旅程中段有住宿的日期可用 `showStays` 展開完整住宿資料。
3. 在 `items` 依實際順序列出 `place`、`start`、`end`。每個 `place` 都指向 `places` 的穩定 ID。活動時間未知可省略。顯示時以 `start` 作為開始時間，`end` 作為醒目的預計離開時間；餐廳群組只顯示一次，不以時間區間重複呈現。每日首卡從起點與第一段交通取得預計出發時間，出發前的退房或寄放行李等提醒可放在 `beforeDeparture` 字串陣列。餐廳用 `alternatives` 列備選 ID，指定地點在 `places` 設 `required: true`。用 `operation` 標記入住、領行李或報到等實際操作。已確認預約、班次或演出可加 `appointment: { "label": "…", "time": "…" }`，省略 `time` 時採用活動開始時間。
4. 有航班或住宿時加入 `flights`、`stays`。航班用含 UTC 偏移的 ISO 8601 起降時間。住宿引用 `places` 中的住宿 ID，地址及電話分別記錄在該地點的 `address`、`phone`；電話缺漏時顯示待確認。入住與退房時間用 `checkInTime`、`checkOutTime`（`HH:MM`），若屬飯店標準時段，以 `timeNote` 說明適用範圍。取消期限等重要住宿資訊放在 `reminders`。總覽直接顯示航班與住宿時間，其他資訊可展開。旅程中段適用的日期也共用這些元件。首末日以 `items` 記錄實際的入住、退房、領行李或機場報到，以 `notices` 記錄必要提醒。

使用者要求隱藏指定地點索引時，可設定 `hideScheduledRequiredPlaces: true`；只有所有 `required` 地點均列為每日主要活動時才隱藏，否則自動顯示。
5. 加入已核實的 `mapPoints`（地點 ID → `lat`、`lon` 及來源），也可用 `coordinates` 引用既有座標檔。國家預設日文／韓文與 Google Maps／Naver Map，跨區或其他國家用 `localLanguage`、`navigation`、`navigationUrl` 與 `mapName` 依現地調整。
6. 執行 `python scripts/build.py` 產生入口頁，再執行 `python scripts/check.py` 與手機、桌面預覽。

最小資料範例：

```json
{
  "timezone": "Asia/Tokyo",
  "places": {
    "first": { "kind": "spot", "name": "第一個地點" },
    "second": { "kind": "shop", "name": "第二個地點", "required": true }
  },
  "days": [{
    "date": "2026-12-18",
    "title": "當日地區",
    "items": [
      { "place": "first", "start": "09:30", "end": "10:30" },
      { "place": "second", "start": "11:30", "end": "12:00" }
    ]
  }]
}
```

`kind` 可用 `food`、`shop`、`spot`、`stay`、`other`。地點可加 `local`、`address`、`hours`、`recommend`、`highlights`、`note` 及 `source`，完整內容可查看 [東京旅程資料](../data/trips/tokyo-2026-12-18.json)。

各類活動卡的地點名稱都可開啟旅程設定的地圖服務。地點有指定 `navigationUrl` 時使用該連結。缺少可用位置或明確設定 `navigation: false` 時，名稱顯示為文字。

`recommend` 可使用字串或條列陣列。購物商場可依逛店順序逐條列出樓層、品牌與購買品項。選逛的購物點可在 `items[]` 設 `optional: true`，並在卡片名稱和備註寫出選逛條件。地圖保留該點標記，主要虛線略過該點。下一個正式活動會顯示依兩個起點計算的交通。

活動備註需要附操作文件時，在 `items[].noteLinks` 填寫「連結名稱 → 公開網址」，連結會顯示在該活動的備註下方。

依當天安排而異的提醒放在 `items[].note`；需要醒目提示的時間限制或行李事項可用 `items[].highlights`。餐廳活動的 `highlights` 顯示在候選群組，切換候選仍看得到。只有出門前需要處理的事項放入 `beforeDeparture`。

新增景點、餐廳或店家須查核對應分店的 `address`、造訪日期適用的 `hours` 及 `source`。營業時間列出已核實的午休、最後點餐／入場、定休或節日特別時段。商圈與公園可寫適用的開放範圍或具名店家的時段。多個來源用 `sources` 的「連結名稱 → 網址」記錄，來源不一致時在時段文字標註。每日及指定地點卡片透過名稱旁的箭頭展開 `hours` 和 `address`，地址可點按複製。推薦與重點直接顯示，當日會影響行程的限制可另列在可見的 `highlights` 或 `reservation.reminders`。

「本日查證資料」由當日呈現的地點、餐廳候選及實際採用的交通方案產生，同一網址在同一面板顯示一次。當日額外的來源可放在 `days[].sources`，本日班表可用 `scheduleSource` 記錄。總覽引用航班、住宿及旅程層級的 `sources`，指定地點頁籤引用所列地點的資料。

每個餐廳活動的 `mealLabel` 填「早餐」「早午餐」「午餐」「晚餐」或「點心」，需要地區或情境時使用「午餐｜淺草」格式。群組標題先顯示 `start`、`end` 產生的時間，再顯示 `mealLabel`，例如「12:00–13:30 午餐｜淺草」。主選與備選共用標題，單家餐廳也採用相同格式。

有餐廳活動時，建置會從每日活動與地點資料產生「餐廳」頁籤。每餐顯示開始時間、主選與所有備選，點選可跳到對應的餐廳卡。在餐廳的 `places[].cuisine` 填料理類型或代表餐點短名稱，例如「豚骨拉麵」，顯示在店名後。主選顯示已知預約狀態，菜名優先取用 `items[].reservation.course`，其次取用主選地點的 `recommend`。

餐廳預約放在對應日期的 `items[].reservation`。`status` 使用 `confirmed`（已預訂）、`pending`（等待回覆）或 `unbooked`（未預訂）。`partySize`、`channel`、`course` 有確認資料才填。`reminders` 放報到及遲到等直接可見的提醒，`details` 放可展開的費用或取消規則。日期與時段引用活動資料，已預訂會出現在本日固定安排，已預訂與等待回覆都會出現在總覽。

總覽住宿詳情直接使用含郵遞區號的完整 `address`。其他卡片由同一欄位產生半形、不含郵遞區號的顯示和複製文字。日本郵遞區號放在地址開頭（例如 `〒115-0055`），韓國郵遞區號可用括號放在地址前後（例如 `(03126) 서울특별시 …`）。

已與 Gmail 核對的餐廳預約、航班、住宿及活動票券可設定 `gmailSearch`，放在 `reservation`、航段、住宿或 `items[]`。查詢只使用寄件網域、日期、店家名稱、班次等非私人條件；私人信件的識別碼、取票碼及訂單資料留在 Gmail。

## 交通如何自動帶入

- 建置逐日讀取活動順序，找出相鄰地點。活動內的 `transport` 可保留指定席、固定班次與行李路線，僅在 `from` 相符時套用。有既定預排出發時間但路線可共用時，可填 `departure: { "from": "...", "at": "08:00" }`。
- 新增、移動活動或更改時間時，核對前後兩段與備選路線。排入行程的大眾運輸必須有 `legs`（各段乘車分鐘）與 `walkMinutes`（含轉乘步行），缺項會使建置報錯。交通總時間 `total` 包含步行、乘車與途中候車。剩餘的途中候車與抵達後的緩衝會合併成卡片上的「預留」。構內圖用於核對步行動線，班表用於核對車程；估計的步行及候車時間不視為確定班次。
- `routes` 是已查核起訖的方案，每個方案有 `from`、`to`、`total`、`mode`，乘車段用 `legs` 提供路線與站號。起點步行與等車用 `approach`、換車用下一段 `leg.interchange`、出站後路徑用 `arrivalWalk`，三處均為依序排列的文字陣列。簡短步行可用一行 `walk`。可新增多條方案，建置會比較含步行、候車和轉乘的總時間，同時間優先少轉乘。可用 `weekdays` 限制適用星期（1 為一、7 為日）。
- 可用 `routingData` 引用區域交通檔。區域交通的 `lines`、`stations`、`routes` 可跨旅程共用，地點 ID 必須對應同一實體。也可用 `access` 記錄地點和車站的 `out`、`in` 步行分鐘數，用 `connections` 記錄站與站之間的方向、分鐘數與候車時間，建置會自動組合。轉乘步行用不含 `line` 的連線，附 `walk` 說明。攜行李路段在活動標 `luggage: true`，自動方案僅採用同樣標記的路線或連線。
- 預設預留 5 分鐘抵達緩衝，固定預約可用 `arrivalBuffer` 拉長。插入或移動活動後，若預估抵達太晚或出發早於前一活動結束，頁面直接提示。
- 已查證的到站資訊放在路線或車站接駁點的 `arrivalAccess`，可填 `exit`、`elevator`、`escalator` 和 `source`。省略未查證的設備，電梯或手扶梯註明對應的樓層、改札或出口。
- 區域資料沒有涵蓋的起訖顯示「路線與車程待確認」，並提供當段起訖導航。新增城市時需補進當地官方交通資料。網頁上的車程是排程估計，跨日或依散場時間出發的路段需保留原有的日期與出發條件。

[東京區域路線資料](../data/trips/tokyo-transit.json) 示範既有起訖方案與透過車站連線自動組合的路段。外部導航的起點與目的地依 [Google Maps URLs 官方格式](https://developers.google.com/maps/documentation/urls/get-started) 組成。

### 車站動線資料（每段搭乘）

旅程可設定 `"stationNavigationData": "tokyo-station-navigation.json"`。檔案為 JSON：
```json
{
  "origin_id|destination_id": {
    "BOARD_STATION|ALIGHT_STATION": {
      "board": "入口 → 改札口 → 番線及方向",
      "car": "適用編成：推薦車廂／車門，或指定席依票面",
      "alight": "下車 → 改札口 → 地面出口或下段轉乘",
      "checked": "2026-12-26",
      "sources": {"構內圖": "https://example.com/station-map"}
    }
  }
}
```
以上為欄位範例，不是實際車站資料。動線只在前後活動與上下車站號皆吻合時採用；重新排序或改線不會誤用舊路線。收合摘要只呈現路線、上下車站、時間、轉乘次數及必要提醒；展開後顯示進站、車廂與最後出口。各轉乘區獨立預設收合，內含前段下車側、後段上車側及 `interchange`／站內步行指引；起點步行與終點電梯／步行細節另可展開。資訊不從摘要重複列到詳情，來源同步列於每日查證資料。缺資料顯示「待確認」；直通顯示留在車上；巴士顯示上下車站牌及方向。新增旅程或改動路線後須查證所有已採用路線的動線；無法確定時明示部分待確認，不編造數字或把同名車站不同路線混用。優先最短合理步行路線，行李則優先無階差。
