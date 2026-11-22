"""Render the Tokyo trip from one structured source; preserve overview documents."""
from pathlib import Path
from html import escape as e
from urllib.parse import urlencode
from datetime import datetime,timedelta
import json,re
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/trips/tokyo-2026-12-18.json'
D=json.loads(DATA.read_text(encoding='utf-8'))
P=D['places']; S=D['stations']; L=D['lines']
from trip_components import configure, transport, activity, map_icon, maps, external
configure(D)
def render_day(d):
 body=[f'<section class="panel" id="{d["id"]}"><div class="dayhead"><h2>{d["date"][5:].replace("-","/")}｜{e(d["title"])}</h2></div><p class="day-reason">{e(d["why"])}</p><div class="day-stay"><b>住宿／行李</b> KOKO HOTEL 赤羽駅前・'+('早上退房寄放行李，下午回飯店領取。' if d['id']=='d9' else '12/18入住，12/26退房；重要時限依確認信。')+'</div>']
 body.append('<div class="itinerary-list">')
 previous=P['hotel'];num=0;map_items=[]
 if d['id']!='d1':map_items.append(dict(key='hotel',label='',kind='stay',name=P['hotel']['name']))
 for item in d['items']:
  p=P[item['place']];route=('<p class="note">前往此地的交通：待重新規劃。</p>' if item.get('route_pending') else transport(item,previous))
  if p['kind']!='stay':num+=1
  if p['kind']=='food':
   keys=[item['place']]+item['alternatives']
   body.append('<div class="meal-section itinerary-stop" data-kind="food">')
   if len(keys)>1:body.append('<div class="meal-controls"><button type="button" data-meal-shift="-1" aria-label="上一間餐廳">← 上一間</button><span>主選／備選</span><button type="button" data-meal-shift="1" aria-label="下一間餐廳">下一間 →</button></div>')
   body.append('<div class="meal-grid '+('single-meal' if len(keys)==1 else '')+'">')
   for j,key in enumerate(keys):
    label=str(num) if j==0 else f'{num}-{j}'
    body.append(activity(key,item,label,j>0))
    if j:map_items.append(dict(key=key,label=label,kind='food',name=P[key]['name'],alternative=True))
   body.append('</div>'+route+'</div>')
  else:body.append(activity(item['place'],item,num if p['kind']!='stay' else '⌂',route=route))
  map_items.append(dict(key=item['place'],label='' if p['kind']=='stay' else str(num),kind=p['kind'],name=p['name']))
  previous=p
 if d.get('unplaced'):
  body.append('<section class="card"><h3>原行程保留・日期待安排</h3><ul>'+''.join('<li>'+e(P[x['place']]['name'])+'：'+e(x['reason'])+'</li>' for x in d['unplaced'])+'</ul></section>')
 body.append(f'</div><section class="daily-map" aria-labelledby="map-title-{d["id"]}"><h3 id="map-title-{d["id"]}">整日路線地圖</h3><p>虛線表示行程順序，非道路導航軌跡；未核實位置不繪製</p><div class="map-legend"><span>住宿・房屋圖示</span><span>餐廳・橘色</span><span>購物・藍色</span><span>景點・青綠色</span></div><button class="btn tokyo-map-load" type="button" data-day="{d["id"]}">載入本日路線地圖</button><p class="map-missing" data-map-missing="{d["id"]}" aria-live="polite"></p><div id="map-{d["id"]}" class="tokyo-map" hidden></div><p class="source-link">© OpenStreetMap contributors；座標資料核對日2026-11-13</p></section></section>')
 return '\n'.join(body),map_items
def weekday_label(day):
 return '\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u65e5'[datetime.fromisoformat(day).weekday()]
def main():
 current=(ROOT/'japan/2026-12-18/index.html').read_text(encoding='utf-8')
 nav=re.search(r'<!-- TRIP_NAV_START -->.*?<!-- TRIP_NAV_END -->',current,re.S)[0]
 overview=(ROOT/'templates/tokyo-overview.html').read_text(encoding='utf-8')
 # Rebuild daily summaries from the same data as the day panels.
 overview=re.sub(r'<h2 class="section-title">每日摘要</h2>.*?<div class="checklist">','<div class="checklist">',overview,flags=re.S)
 overview=re.sub(r'<h2 class="section-title">行程狀態與待確認</h2>','',overview)
 summary='<h2 class="section-title">每日摘要</h2><div class="day-summary">'+''.join(f'<button type="button" data-open-day="{d["id"]}"><b>{d["date"][5:].replace("-","/")}</b><span>{e(d["title"])}</span></button>' for d in D['days'])+'</div><h2 class="section-title">注意事項</h2>'
 overview=overview.replace('<div class="checklist">',summary+'<div class="checklist">',1)
 overview=overview.replace('    <h2 class="section-title">旅程總覽</h2>','')
 overview=overview.replace('<h3>住宿｜KOKO HOTEL 赤羽駅前</h3>',map_icon(maps(P['hotel']['name']+' '+P['hotel']['address']),'以 Google Maps 導航至住宿')+'<h3>住宿｜KOKO HOTEL 赤羽駅前</h3>')
 tabs='<button class="tab" type="button" data-day="overview">總覽</button>'+''.join(f'<button class="tab" type="button" data-day="{d["id"]}">{d["date"][5:].replace("-","/")} ({weekday_label(d["date"])}) {e(d["title"].split("・")[0])}</button>' for d in D['days'])+'<button class="tab" type="button" data-day="places">指定地點</button>'
 options='<option value="overview">總覽</option>'+''.join(f'<option value="{d["id"]}">{d["date"][5:].replace("-","/")} ({weekday_label(d["date"])}) {e(d["title"])}</option>' for d in D['days'])+'<option value="places">指定地點</option>'
 days=[];map_days={}
 for d in D['days']:
  html,points=render_day(d);days.append(html);map_days[d['id']]=points
 places='<section class="panel" id="places"><h2>指定地點</h2><p>固定日期保留12/22河口湖與12/24兩場演唱會；12/25晚餐已確認。部分日期及動線待重新規劃。</p>'+''.join(f'<div class="card"><h3>{e(D["days"][i]["title"])}</h3><button class="btn" data-open-day="d{i+1}">開啟當日行程</button></div>' for i in (4,6,7))+'<h3>查證來源與資料狀態</h3><p>車程、步行與候車時間為規劃估算；預排抵達時間由出發時間加總時間計算。2026年12月活動、營業臨休與指定列車仍須核對。未提供票券確認資料不代表未訂票。</p>'+''.join(external(v,k.upper()+' 官方交通資料','source-link') for k,v in D['sources'].items())+'</section>'
 doc='''<!doctype html><html lang="zh-Hant"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover"><meta name="robots" content="noindex,nofollow"><title>東京 2026｜12/18–12/26 行程</title><link rel="stylesheet" href="../../assets/css/japan.css"><link rel="stylesheet" href="../../assets/css/korea.css"><link rel="stylesheet" href="../../assets/css/flights.css"><link rel="stylesheet" href="../../assets/css/navigation.css"><link rel="stylesheet" href="../../assets/css/tokyo.css"><link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"></head><body class="tokyo-trip"><main class="shell">'''+nav+'<header class="hero"><p class="eyebrow">JAPAN / TOKYO</p><h1>東京 9 日行程</h1><p>2026/12/18–12/26・九天八夜</p><div class="legend"><span>餐廳・橘色</span><span>購物・藍色</span><span>景點・青綠色</span></div></header><nav class="tabs" aria-label="切換旅程日期">'+tabs+'</nav><label class="day-picker">直接選日<select id="day-picker">'+options+'</select></label><section class="panel" id="overview">'+overview+'</section>'+'\n'.join(days)+places+'<footer class="foot">交通與店家資訊查核：'+D['checked']+'；預排時間皆為日本當地時間。</footer></main><script id="trip-map-data" type="application/json">'+json.dumps(map_days,ensure_ascii=False).replace('</','<\\/')+'</script><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script><script src="../../assets/js/tokyo-2026.js"></script><script src="../../assets/js/tokyo-navigation.js"></script></body></html>'
 doc=doc.replace('JAPAN / TOKYO','日本・東京')
 (ROOT/'japan/2026-12-18/index.html').write_text(doc,encoding='utf-8')
 print('Rendered Tokyo: 9 days, structured station signs and restaurant cards.')
if __name__=='__main__':main()
