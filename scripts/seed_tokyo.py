"""Create the structured Tokyo itinerary source for the rebuild."""
from pathlib import Path
import json,re
R=Path(__file__).resolve().parents[1]
old=(R/'japan/2026-12-18/index.html').read_text(encoding='utf-8')
overview=re.search(r'<section class="panel active" id="overview">(.*?)<section class="panel" id="d1">',old,re.S)[1]
overview=re.sub(r'</section>\s*$','',overview)
(R/'templates/tokyo-overview.html').write_text(overview,encoding='utf-8')
sources={
'jr':'https://www.jreast.co.jp/press/2016/20160402.pdf',
'metro':'https://www.tokyometro.jp/lang_en/station/index.html',
'keisei':'https://www.keisei.co.jp/keisei/quality/image/youran2023.pdf',
'tokyu':'https://www.tokyu.co.jp/global/railway/line/mg/',
'yuri':'https://www.yurikamome.co.jp/route_guidance/',
'mm':'https://www.mm21railway.co.jp/station/basyamichi/index.html',
'tobu':'https://www.tobu.co.jp/railway/guide/route/',
'fuji':'https://www.fujikyu-railway.jp/fujikaiyuu/'}
lines={k:dict(name=n,color=c,source=sources[src]) for k,n,c,src in [
('JK','JR 京濱東北線','#00b2e5','jr'),('JA','JR 埼京線','#00a46a','jr'),('JY','JR 山手線','#80c241','jr'),('JU','JR 宇都宮線／高崎線','#f68b1e','jr'),('JS','JR 湘南新宿線','#e21f26','jr'),('JB','JR 中央・總武線各站停車','#ffd400','jr'),
('G','銀座線','#f39700','metro'),('H','日比谷線','#b5b5ac','metro'),('C','千代田線','#00a650','metro'),('N','南北線','#00ada9','metro'),('M','丸之內線','#e60012','metro'),('KS','京成線','#005aaa','keisei'),('MG','東急目黑線','#009cd2','tokyu'),('U','百合海鷗線','#00a7db','yuri'),('MM','港未來線','#0b2972','mm'),('TS','東武晴空塔線／大師線','#0098d8','tobu'),('TX','筑波快線','#173f70','metro')]}
# Station signs are our own accessible diagrams of verified station numbers.
station_rows=[('JK38','赤羽','赤羽'),('JK32','日暮里','日暮里'),('JK30','上野','上野'),('JK24','新橋','新橋'),('JK23','濱松町','浜松町'),('JK36','王子','王子'),('JA15','赤羽','赤羽'),('JA11','池袋','池袋'),('JA12','板橋','板橋'),('JA14','十條','十条'),('JA10','新宿','新宿'),('JA09','澀谷','渋谷'),('JA08','惠比壽','恵比寿'),('JU04','赤羽','赤羽'),('JU02','上野','上野'),('JS22','赤羽','赤羽'),('JS13','橫濱','横浜'),('JY17','新宿','新宿'),('JY18','代代木','代々木'),('JY19','原宿','原宿'),('JY20','澀谷','渋谷'),('JY21','惠比壽','恵比寿'),('JY22','目黑','目黒'),('JB10','新宿','新宿'),('JB16','飯田橋','飯田橋'),('JB17','水道橋','水道橋'),('G16','上野','上野'),('G19','淺草','浅草'),('G18','田原町','田原町'),('G08','新橋','新橋'),('H17','上野','上野'),('H04','六本木','六本木'),('H22','北千住','北千住'),('H14','人形町','人形町'),('H11','築地','築地'),('H09','銀座','銀座'),('C18','綾瀨','綾瀬'),('C17','北千住','北千住'),('C04','表參道','表参道'),('N16','王子','王子'),('N10','飯田橋','飯田橋'),('N19','赤羽岩淵','赤羽岩淵'),('N01','目黑','目黒'),('M16','東京','東京'),('M15','銀座','銀座'),('KS02','日暮里','日暮里'),('KS09','青砥','青砥'),('KS48','四木','四ツ木'),('KS50','京成高砂','京成高砂'),('KS51','柴又','柴又'),('KS42','成田機場 T2・T3','空港第2ビル'),('KS41','成田機場 T1','成田空港'),('MG01','目黑','目黒'),('MG03','武藏小山','武蔵小山'),('U01','新橋','新橋'),('U07','台場','台場'),('MM01','橫濱','横浜'),('MM03','港未來','みなとみらい'),('MM04','馬車道','馬車道'),('TS09','北千住','北千住'),('TS13','西新井','西新井'),('TS51','大師前','大師前'),('TX05','北千住','北千住'),('TX06','青井','青井')]
stations={code:dict(name=zh,local=jp,line=re.match('[A-Z]+',code)[0]) for code,zh,jp in station_rows}
places={}
def place(key,name,kind,addr='',hours='營業／開放時間待確認',reco='',source='',note=''):
 places[key]=dict(name=name,kind=kind,address=addr,hours=hours,recommend=reco,source=source,note=note)
place('hotel','KOKO HOTEL 赤羽駅前','stay','東京都北区赤羽西1-39-17','入住／退房時間未提供','赤羽站西口步行約 2 分','https://www.tokyotouristinfo.com/cn/detail/M0490')
place('narita_t1','成田機場 T1','other',note='18:30 TR874 抵達；入境與領行李預留 75 分鐘。')
place('narita_t2','成田機場 T2','other',note='20:10 JX805 起飛；以 17:15 前到機場為目標，預留報到與安檢。')
place('asakusa_temple','淺草寺・雷門','spot','東京都台東区浅草2-3-1',reco='雷門、仲見世與羽子板市；市集確切 2026 時段待確認',source='https://www.senso-ji.jp/')
place('chinya_asakusa','ちんや 浅草本店','food','東京都台東区花川戸2-16-1','週六 11:00–21:30；L.O.20:00','熟成和牛壽喜燒；套餐依訂位菜單選擇','https://chinya.co.jp/location/','主選，未訂位；現址在花川戶，並非雷門旁舊店。')
place('kappabashi','合羽橋道具街','shop','東京都台東区松が谷・西浅草','各店不同；以白天採買為主','柳宗理、SUNAO、LUCKYWOOD、日本製不鏽鋼餐具','https://www.kappabashi.or.jp/')
place('odaiba_park','台場海濱公園','spot','東京都港区台場1丁目',reco='海景、傍晚散步；19:00 煙火僅保留為草案，須確認 2026 公告',source='https://www.tptc.co.jp/park/01_02')
place('uomasa','うなぎ 魚政','food','東京都葛飾区東四つ木4-14-4','11:30–14:00／17:30–21:00；午 L.O.12:30、晚 L.O.19:00；週二三休','鰻重／國產鰻魚；種類依預約庫存選擇','https://unagi-uomasa.jp/tokyo/','完全預約制、僅網路預約；晚餐最晚預約時間18:30。')
place('shibamata_taishakuten','柴又帝釋天・參道','spot','東京都葛飾区柴又7-10-3',reco='帝釋天、參道草糰子；庭園末入場待確認',source='https://www.taishakuten.or.jp/')
place('tokyo_midtown','東京 Midtown 聖誕燈飾','spot','東京都港区赤坂9-7-1',reco='冬季燈飾；2026 裝置、泡泡秀與時段待公告核對',source='https://www.tokyo-midtown.com/jp/')
place('tempura_yamanoue','てんぷら山の上 Roppongi','food','東京都港区赤坂9-7-4 ガーデンテラス3F','週日官網舊版頁列 11:00–21:00 L.O.；現行晚餐 L.O.須向店確認','季節天婦羅套餐；預算約 ¥25,000／人為使用者草案','https://www.yamanoue-hotel.co.jp/tempurayamanoue/roppongi/map.html','主選未訂位；與 Midtown 同棟區域，避免另跨區吃飯。')
place('iruca_roppongi','入鹿TOKYO','food','東京都港区六本木4-12-12','當日營業與 L.O.待確認','醬油拉麵（使用者指定品項）','https://guide.michelin.com/en/tokyo-region/tokyo/restaurant/iruca-tokyo','六本木晚餐備選，取代原本第二次跨區前往六本木。')
place('keyakizaka','六本木 Hills 櫸坂','spot','東京都港区六本木6丁目',reco='櫸坂燈飾；2026 點燈時間待核對',source='https://www.roppongihills.com/')
place('nishiarai_daishi','西新井大師・熊手市','spot','東京都足立区西新井1-15-1',reco='歲末參拜、熊手與草糰子；市集攤位時間待確認',source='https://www.nishiaraidaishi.or.jp/')
place('kitasenju_station','北千住午餐・休息','other',reco='午餐候選尚未選定；預留 60 分鐘，不視為已預約餐廳。')
place('naps_adachi','NAPS 足立店','shop','東京都足立区綾瀬7-2-17','門市現行營業時間待確認','手套、安全帽、騎士裝備、Yamaha R3 用品','https://shops.naps-jp.com/shoplist/adachi/')
place('tokyo_dome_city','東京巨蛋城燈飾','spot','東京都文京区後楽1-3-61',reco='冬季燈飾；不沿用往年 Snow Dome／喜拿主題為已確認資訊',source='https://www.tokyo-dome.co.jp/')
place('sushi_rin','神楽坂 鮨りん','food','東京都新宿区神楽坂3-6 神楽坂3丁目テラス2F','12:00–14:00（L.O.13:30）／17:30–22:30（L.O.22:00）；臨休見官方 SNS','江戶前壽司 OMAKASE；依預約選套餐','https://k-sushi-rin.com/information/','主選未訂位；另計10%服務費。飯田橋 B3 徒步3分。')
place('kawaguchiko_station','河口湖站','other','山梨県南都留郡富士河口湖町船津3641',note='富士回遊時刻沿用草案；指定席未提供訂票資料，標示待確認。')
place('fuji_ropeway','富士山全景纜車・湖畔','spot','山梨県南都留郡富士河口湖町浅川1163-1',reco='先看天候與纜車排隊；強風停駛時改湖畔散步',source='https://www.mtfujiropeway.jp/')
place('hoto_fudo','ほうとう不動 河口湖駅前店','food','山梨県南都留郡富士河口湖町船津3631-2','觀光機關手冊列11:00–20:00（L.O.19:00），可能調整／售完提早結束','不動ほうとう：南瓜蔬菜味噌餺飥','https://www.town.fujikawaguchiko.lg.jp/upload/file/kanko/gourmet%20guide2025_J.pdf','午餐安排在搭周遊巴士前。')
place('oishi_park','大石公園','spot','山梨県南都留郡富士河口湖町大石2585',reco='北岸看富士山；巴士延誤時優先確保回程列車',source='https://www.fujisan.ne.jp/')
place('menya_sho','麺屋 翔 西新宿本店','food','東京都新宿区西新宿7-22-34','週二11:00–15:00／18:00–22:00（L.O.21:45）；湯售完提前收店','雞湯鹽味拉麵','https://menya-sho.co.jp/shop/','河口湖回程後主選；太累可直接回飯店。')
place('workshop_knuckle','ワークショップナックル 武蔵小山店','shop',reco='BURTLE AIRCRAFT 衣服、電池、風扇與充電器；先確認冬季庫存及套組相容性',note='地址、門市營業時間與是否仍營業待確認；未確認前不安排不可替代的預約。')
place('tonkatsu_taiyo','もち豚とんかつ たいよう','food','東京都品川区小山3-22-7','店家維護頁列11:30–14:00／17:30–20:00；週一五休；L.O.資料有衝突待確認','里肌豬排或腰內豬排定食','https://tabelog.com/tokyo/A1301/A130101/13059862/','午餐不可預約，僅6席；保留排隊緩衝。')
place('cosme_tokyo','@cosme TOKYO','shop','東京都渋谷区神宮前1-14-27','平日11:00–21:00；週末10:30–21:00','保養、彩妝、防曬與美妝採買','https://www.cosme.net/store/shop/tokyo/')
place('takeshita_street','原宿竹下通・可麗餅','shop','東京都渋谷区神宮前1丁目','各店不同；SWEET BOX／Marion Crepes 當日時間待確認','SWEET BOX 主選、Marion Crepes 備選；鮮奶油水果可麗餅')
place('omotesando','表參道購物・燈飾','shop','東京都渋谷区神宮前4丁目',reco='下午沿竹下通→表參道單向逛；2026 燈飾時段待確認')
place('ebisu_garden_place','惠比壽花園廣場・Baccarat','spot','東京都渋谷区恵比寿4-20',reco='水晶吊燈與冬季裝置；2026 活動檔期待確認',source='https://gardenplace.jp/')
place('minatomirai','橫濱港未來','spot','神奈川県横浜市西区みなとみらい',reco='先在馬車道／新港側散步，再用餐，餐後一路往 Pacifico。')
place('araiya_bankokubashi','荒井屋 万國橋店','food','神奈川県横浜市中区海岸通4-23 相模ビル1F','11:00–14:30（L.O.14:00）／17:00–22:00（L.O.21:00）；週一休','名代牛鍋／壽喜燒套餐；訂位時要求12:45前結束','https://www.araiya.co.jp/shop-menu/bankokubashi.html','主選未訂位；會席須事先確認供餐時間，另計10%服務費。')
place('pacifico_yokohama','Pacifico Yokohama 國立大廳','spot','神奈川県横浜市西区みなとみらい1-1-1','依演唱會票券／主辦公告','FTISLAND 下午與晚上兩場','https://www.pacifico.co.jp/','14:00入場／15:00開演；18:00入場／19:00開演，為使用者提供安排，票券資料未提供。')
place('tsukiji_market','築地場外市場','spot','東京都中央区築地4丁目','各店營業與休市不同','少量早餐，保留今半午餐食量；きつねや／鳥藤／築地すし大列候選',source='https://www.tsukiji.or.jp/')
place('imahan_ningyocho','人形町今半 人形町本店','food','東京都中央区日本橋人形町2-9-12','週五11:00–15:00／17:00–22:00（晚L.O.21:00）；不定休','午間壽喜燒「上／特上」、ふわ玉御飯','https://restaurant.imahan.com/honten/','主選未訂位；官網現列人形町A2出口，A1施工，不沿用舊出口。')
place('ginza','銀座購物','shop','東京都中央区銀座','百貨／店家各異','百貨、生活用品；依採購清單挑店，避免無目的繞路')
place('marunouchi_nakadori','丸之內仲通・KITTE','spot','東京都千代田区丸の内',reco='香檳金燈飾、KITTE聖誕樹；Harry Potter主題未核實，不標為2026確定活動',source='https://www.marunouchi.com/')
place('ueno_ameyoko','上野・阿美橫町','shop','東京都台東区上野6丁目','各店不同，上午10:00後採買','伴手禮與最後採買')
place('sakura_yoshoku','厳選洋食さくらい','food','東京都文京区湯島3-40-7 受付7F','週六11:30–14:30／17:00–21:45（晚L.O.21:00）；週一休','日式漢堡排；可選半份洋食搭配','https://www.yoshoku-sakurai.com/access/','主選未訂位；土日午餐可能限時90分。御徒町站步行3分。')
days=[]
def day(title,why):
 d=dict(id='d'+str(len(days)+1),date='2026-12-'+str(18+len(days)),title=title,why=why,items=[]);days.append(d);return d
def leg(line,a,b,direction,minutes):return dict(line=line,fromStation=a,toStation=b,direction=direction,minutes=minutes)
def add(d,key,start,end,depart=None,total=0,legs=None,walk='',exit='',alternatives=None,note=''):
 d['items'].append(dict(place=key,start=start,end=end,depart=depart,total=total,legs=legs or [],walk=walk,exit=exit,alternatives=alternatives or [],note=note))
d=day('抵達東京・赤羽','抵達後直接回飯店，晚餐以附近為主。')
add(d,'narita_t1','18:30','19:45')
add(d,'hotel','21:30','', '19:45',95,[leg('KS','KS41','KS02','Skyliner 往京成上野',40),leg('JK','JK32','JK38','往大宮',15)],'入境大廳→京成月台約10分；日暮里轉JR預留15分；赤羽出站至飯店約5分；另留候車10分。','赤羽西口；電梯連續路徑未確認',note='晚餐在赤羽站周邊彈性處理，店家待選。')
d=day('淺草・合羽橋・台場','先參拜→花川戶午餐→合羽橋採買，再搭車往台場；煙火未成行仍可看夜景。')
add(d,'asakusa_temple','09:00','10:45','08:00',60,[leg('JK','JK38','JK30','往大船',17),leg('G','G16','G19','往淺草',5)],'飯店至車站5分；上野換線10分；淺草站至雷門10分；其餘候車緩衝。')
add(d,'chinya_asakusa','11:15','12:45','10:50',20,walk='淺草寺向東北步行至花川戶2-16-1；約15–20分。')
add(d,'kappabashi','13:15','15:30','12:50',25,walk='花川戶往西走至合羽橋道具街；約20–25分。')
add(d,'odaiba_park','17:00','19:15','15:40',75,[leg('G','G18','G08','往澀谷',20),leg('U','U01','U07','往豐洲',15)],'道具街至田原町10–15分；新橋換線10–15分；台場站至公園5分，另候車。',note='17:30–18:15 晚餐留在台場；商場餐廳待選。若煙火有舉行，提早就定位。')
add(d,'hotel','20:45','','19:30',75,[leg('U','U07','U01','往新橋',15),leg('JK','JK24','JK38','往大宮',35)],'公園至台場站10分；新橋換JR10分；飯店5分，另候車。')
d=day('四木・柴又・六本木','下町安排在白天；晚餐、Midtown與櫸坂集中六本木同一晚，刪除另一天重複跨區。')
add(d,'uomasa','11:30','13:00','09:45',85,[leg('JK','JK38','JK32','往大船',15),leg('KS','KS02','KS09','京成本線往成田方向',20),leg('KS','KS09','KS48','押上線普通車往押上',5)],'飯店至車站5分；日暮里跨公司換線15分；青砥換線與候車20分；魚政步行1–5分。',note='青砥必須換成會停四ツ木的普通車；不是一站，途中經京成立石。')
add(d,'shibamata_taishakuten','14:00','15:00','13:10',40,[leg('KS','KS48','KS09','普通車往青砥',5),leg('KS','KS09','KS50','往京成高砂',3),leg('KS','KS50','KS51','金町線往京成金町',3)],'預留兩次換車15–20分；柴又站至帝釋天步行5–10分。')
add(d,'tokyo_midtown','17:00','17:45','15:10',100,[leg('KS','KS51','KS50','往京成高砂',3),leg('KS','KS50','KS02','京成本線往京成上野，選停日暮里班次',25),leg('JK','JK32','JK30','往大船',5),leg('H','H17','H04','往中目黑',35)],'柴又至車站5分；高砂、日暮里、上野合計換車候車約20分；六本木至Midtown10分。')
add(d,'tempura_yamanoue','18:00','19:30','17:45',10,walk='Midtown園區步行至Garden Terrace 3F；約5–10分。',alternatives=['iruca_roppongi'])
add(d,'keyakizaka','20:00','20:30','19:35',20,walk='由Midtown往六本木Hills櫸坂步行約15–20分。')
add(d,'hotel','21:45','','20:40',65,[leg('H','H04','H17','往北千住',35),leg('JK','JK30','JK38','往大宮',17)],'櫸坂至六本木站約10分；上野換線10分；返飯店5分；視實際候車延後。')
d=day('西新井・足立採買・神樂坂','西新井大師→北千住午餐→NAPS，再往文京區與神樂坂，購物後留用餐緩衝。')
add(d,'nishiarai_daishi','09:30','11:00','08:10',75,[leg('JK','JK38','JK32','往大船',15),leg('JK','JK32','JK30','往大船',5),leg('H','H17','H22','往北千住',12),leg('TS','TS09','TS13','往春日部，選停西新井班次',10),leg('TS','TS13','TS51','大師線往大師前',2)],'日暮里不用下車，兩段JK連乘；上野、北千住、西新井換乘合計約20分；大師前步行5分。')
add(d,'kitasenju_station','11:45','12:45','11:10',30,[leg('TS','TS51','TS13','往西新井',2),leg('TS','TS13','TS09','往淺草／北千住',10)],'參道至車站5分；西新井轉車5–10分；北千住出站步行5分。')
add(d,'naps_adachi','13:30','15:30','12:50',40,[leg('TX','TX05','TX06','往筑波，普通車',3)],'北千住站內進TX預留10分；青井站至店約15–20分；含候車。')
add(d,'tokyo_dome_city','17:00','17:40','15:40',75,[leg('C','C18','C17','往代代木上原',4),leg('H','H22','H17','往中目黑',12),leg('JK','JK30','JK32','往大宮',5)],'此路段不採上列JR繞路：改由綾瀨千代田線到新御茶之水，站外步行至御茶之水，再搭總武線至水道橋。各站號待核對；完整實際路線見下方補充。',note='綾瀨→新御茶之水約25分；步行換御茶之水約10分；總武線往三鷹方向1站到水道橋約3分；NAPS→綾瀨步行15分，含候車。')
d['items'][-1]['legs']=[]
add(d,'sushi_rin','19:00','21:00','17:50',35,[leg('JB','JB17','JB16','往三鷹',2)],'巨蛋城至水道橋站10分；飯田橋西口至神樂坂餐廳10–15分；另候車。','JR飯田橋西口；若由Metro到達可用店家指引B3')
add(d,'hotel','22:00','','21:10',45,[leg('N','N10','N16','往赤羽岩淵／浦和美園',17),leg('JK','JK36','JK38','往大宮',6)],'餐廳至Metro飯田橋B3約3–5分；王子轉JR約10分；赤羽至飯店5分。')
d=day('河口湖・富士山','固定12/22；纜車與午餐靠站區，下午只走大石公園，避免多點巴士拖延回程。')
add(d,'kawaguchiko_station','09:28','09:40','06:20',188,[leg('JA','JA15','JA10','往新宿',15)],'飯店至赤羽5分；新宿前往特急月台預留20分；07:30富士回遊→09:28河口湖為草案時刻，購票時核對。')
add(d,'fuji_ropeway','10:00','11:15','09:40',20,walk='河口湖站步行至纜車山麓約15–20分；另留現場排隊時間。')
add(d,'hoto_fudo','11:45','12:45','11:20',20,walk='由纜車區步行回河口湖站前店，約15–20分。')
add(d,'oishi_park','13:30','14:20','12:50',40,walk='河口湖站搭紅線周遊巴士往河口湖自然生活館；車程約30分、候車約10分。站牌號與2026冬季班表待確認；在自然生活館下車即大石公園。')
add(d,'kawaguchiko_station','15:30','16:30','14:30',60,walk='自然生活館站搭紅線回河口湖站；車程約30–40分，加候車20分。16:15前到站候車；延誤時提前離開大石公園。')
add(d,'menya_sho','19:15','20:00','16:48',147,walk='草案富士回遊16:48→新宿18:48；新宿西口步行至西新宿本店約15分，留12分出站緩衝。')
add(d,'hotel','21:00','','20:10',45,[leg('JA','JA10','JA15','往大宮／川越',15)],'餐廳回新宿站15分；候車10分；赤羽至飯店5分。')
d=day('武藏小山・原宿・表參道・惠比壽','南邊採買與豬排午餐後往原宿；竹下通→表參道步行接續，晚間改到惠比壽。')
add(d,'workshop_knuckle','10:00','11:00','08:30',80,[leg('JA','JA15','JA10','往新宿',15),leg('JY','JY17','JY22','往澀谷／品川',15),leg('MG','MG01','MG03','往日吉，普通或急行均確認停站',3)],'新宿轉山手線10分；目黑換東急10分；店面地址未確認，最後步行時間暫留15分。')
add(d,'tonkatsu_taiyo','11:30','12:45','11:05',15,walk='武藏小山商圈步行至小山3-22-7；店址確認後重核前段步行。11:20前到店排隊。')
add(d,'cosme_tokyo','13:45','15:00','12:55',40,[leg('MG','MG03','MG01','往目黑',3),leg('JY','JY22','JY19','往澀谷／新宿',9)],'餐廳至武藏小山站5分；目黑換JR10分；原宿站至@cosme約3分；另候車。')
add(d,'takeshita_street','15:10','16:10','15:00',10,walk='由@cosme走至竹下通入口約5–10分；主選與備選可麗餅擇一。')
add(d,'omotesando','16:30','18:00','16:10',20,walk='沿竹下通往明治通，再向南接表參道，步行約15–20分。',note='18:00–19:00在表參道或惠比壽晚餐；餐廳待選。')
add(d,'ebisu_garden_place','19:45','20:30','19:00',40,[leg('G','G02','G01','往澀谷',2),leg('JY','JY20','JY21','往品川',2)],'表參道進站5分；澀谷換JR10–15分；惠比壽東口經Skywalk約10分；另候車。','惠比壽東口；Skywalk通行時段與無障礙路徑待確認')
stations['G02']=dict(name='表參道',local='表参道',line='G');stations['G01']=dict(name='澀谷',local='渋谷',line='G')
add(d,'hotel','21:30','','20:40',50,[leg('JA','JA08','JA15','埼京線往大宮／川越',25)],'花園廣場至JR惠比壽15分；候車5分；飯店5分。搭JA埼京線，不搭相同月台其他方向列車。')
d=day('橫濱・FTISLAND兩場','上午在馬車道／新港側散步，用餐後沿港邊往國立大廳；兩場中間留在會場附近。')
add(d,'minatomirai','10:00','10:40','08:20',95,[leg('JS','JS22','JS13','湘南新宿線往逗子／小田原，須停橫濱',55),leg('MM','MM01','MM04','往元町・中華街',6)],'飯店進站5分；橫濱換港未來線15分；馬車道出站與步行10分；另候車。')
add(d,'araiya_bankokubashi','11:00','12:45','10:40',15,walk='新港／馬車道一帶步行到荒井屋；約10–15分。',exit='馬車道6號赤レンガ倉庫口；店家官方指引步行1分')
add(d,'pacifico_yokohama','13:30','演唱會結束','12:50',35,walk='從荒井屋沿港邊往Pacifico國立大廳步行約25–35分；不需要回橫濱站搭車。',note='14:00／18:00入場，15:00／19:00開演；中場休息、補給與排隊都留在會場附近。')
add(d,'hotel','結束後約95分鐘','','演唱會結束後',95,[leg('MM','MM03','MM01','往橫濱／澀谷方向',3),leg('JS','JS13','JS22','湘南新宿線往大宮，確認停赤羽',55)],'國立大廳至港未來站約15分；橫濱換JR10–15分；赤羽到飯店5分。末班需依演唱會實際結束時間確認。')
d=day('築地・人形町・銀座・丸之內','上午少量市場早餐，午餐今半，下午銀座沿北向逛到丸之內；不再跨區去惠比壽。')
add(d,'tsukiji_market','09:00','10:30','07:45',70,[leg('JK','JK38','JK30','往大船',17),leg('H','H17','H11','往中目黑',17)],'飯店進站5分；上野換Metro10分；築地站至市場10分；另候車。')
add(d,'imahan_ningyocho','12:00','13:30','11:00',40,[leg('H','H11','H14','往北千住',8)],'市場至築地站10分；人形町A2出口步行1分；加候車、找路與提早報到。','人形町A2；A1施工，依店家官網現行指引')
add(d,'ginza','14:15','16:30','13:40',30,[leg('H','H14','H09','往中目黑',12)],'今半至人形町站5分；銀座出站至購物區5分；另候車。')
add(d,'marunouchi_nakadori','17:00','19:30','16:35',25,walk='從銀座北側經有樂町，步行至KITTE與丸之內仲通約20–25分；不用再進站。',note='19:30–20:30東京站周邊晚餐，餐廳待選。')
add(d,'hotel','21:30','','20:30',50,[leg('JK','JK26','JK38','往大宮',30)],'仲通至東京站約10分；候車5分；飯店5分。')
stations['JK26']=dict(name='東京',local='東京',line='JK')
d=day('上野採買・取行李・返台','行李留赤羽飯店；上野輕裝採買，回飯店領行李後搭Skyliner，避免在購物區拖行李。')
add(d,'ueno_ameyoko','10:00','11:00','09:15',40,[leg('JK','JK38','JK30','往大船',17)],'09:00退房並寄放行李；飯店進站5分；上野站至阿美橫町約10分；另候車。')
add(d,'sakura_yoshoku','11:30','12:45','11:10',15,walk='沿阿美橫町向南走至上野廣小路／湯島3-40-7，約10–15分。')
add(d,'ueno_ameyoko','13:00','14:00','12:45',10,walk='餐廳步行回御徒町／阿美橫町購物區約5–10分。')
add(d,'hotel','14:45','15:15','14:05',35,[leg('JK','JK30','JK38','往大宮',17)],'採買區至上野站約10分；候車3分；飯店5分；預留30分領行李與整理。')
add(d,'narita_t2','17:00','20:10','15:15',100,[leg('JK','JK38','JK32','往大船',15),leg('KS','KS02','KS42','Skyliner 往成田機場，在T2・T3下車',40)],'飯店進站5分；日暮里換京成預留15分；候車與指定席15分；機場站至T2出境大廳10分。','成田空港第2・3航廈站→T2出境；電梯路徑待逐段確認')
# Final numbering is checked against the linked operator documents.
renumber={'JA08':'JA09','JA09':'JA10','JA10':'JA11','JA11':'JA12','JA12':'JA13','KS41':'KS42','KS42':'KS41','C18':'C19','C17':'C18'}
stations={renumber.get(k,k):v for k,v in stations.items()}
for d in days:
 for item in d['items']:
  for segment in item['legs']:
   for field in ('fromStation','toStation'):segment[field]=renumber.get(segment[field],segment[field])
stations['C12']=dict(name='新御茶之水',local='新御茶ノ水',line='C')
stations['JB18']=dict(name='御茶之水',local='御茶ノ水',line='JB')
sources['bus']='https://transfer-cloud.navitime.biz/5931bus/courses?busstop=00020451'
lines['BUS']=dict(name='國際興業巴士 赤27',color='#26813c',source=sources['bus'])
stations['bus_akabane']=dict(name='赤羽站東口',local='赤羽駅東口',line='BUS',displayCode='赤27')
stations['bus_daishi']=dict(name='西新井大師',local='西新井大師',line='BUS',displayCode='赤27')
days[3]['items'][0].update(depart='08:15',total=65,legs=[leg('BUS','bus_akabane','bus_daishi','環七經由西新井站方向',40)],walk='飯店經赤羽站通道走到東口約10分；赤27候車10分；西新井大師站牌至寺院約5分。道路壅塞時可能延誤；站牌乘車處號碼待確認。')
days[3]['items'][3].update(legs=[leg('C','C19','C12','往代代木上原',25),leg('JB','JB18','JB17','往三鷹',3)],walk='NAPS步行至綾瀨約20分；新御茶之水依JR指標站外步行至御茶之水約10分；水道橋出站至巨蛋城約5分；另候車。',note='新御茶之水→御茶之水是站外步行換車，需出Metro閘門再進JR。')
places['naps_adachi']['hours']='10:00–20:00；年末年始與臨休除外（官方2026/9起現行時間）'
places['kitasenju_station'].update(name='ここのつ 北千住本店',kind='food',address='東京都足立区千住旭町43-13',hours='平日／週六11:00–15:00、17:30–22:00；L.O.與臨休待確認',recommend='韭菜炒雞肝定食、雞肉定食',source='https://kitasenju9.com/',note='由原候選選為動線主選，尚未訂位；大はし不排為午餐。')
places['workshop_knuckle'].update(address='東京都品川区荏原2-18-6',source='https://workshopknuckle.com/shopnews/monthlycampaign.html',note='官方近期公告仍列此門市；冬季空調服庫存與營業時間須先詢問。')
days[5]['items'][0]['walk']='飯店至赤羽站5分；新宿轉山手線10分；目黑換東急10分；武藏小山站至荏原2-18-6步行約15分；另候車。'
days[5]['items'][1]['walk']='ナックル荏原2-18-6沿商圈步行至たいよう小山3-22-7，估計10–15分；11:20前到店排隊。'
data=dict(timezone='Asia/Tokyo',checked='2026-11-13',sources=sources,lines=lines,stations=stations,places=places,days=days)
(R/'data/trips/tokyo-2026-12-18.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('Created structured source: 9 days; transport and places are independent of presentation.')
