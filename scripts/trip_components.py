"""Shared itinerary card and transit renderers. Call configure(data) before rendering."""
from html import escape as e
from urllib.parse import urlencode
from datetime import datetime, timedelta

def configure(data):
 global P, S, L
 P, S, L = data['places'], data['stations'], data['lines']

TYPES={'food':'餐廳','shop':'購物','spot':'景點','stay':'住宿','other':'一般活動'}
def icon(name):
 paths={'chevron':'<path d="m6 9 6 6 6-6"/>','home':'<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-8H9v8H4a1 1 0 0 1-1-1Z"/>','route':'<circle cx="6" cy="5" r="2"/><circle cx="18" cy="19" r="2"/><path d="M6 7v8a4 4 0 0 0 4 4h6M18 17V9a4 4 0 0 0-4-4h-4"/>'}
 return '<svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+paths[name]+'</svg>'
def maps(name,route=True):
 return 'https://www.google.com/maps/'+('dir/?'+urlencode(dict(api=1,destination=name)) if route else 'search/?'+urlencode(dict(api=1,query=name)))
def external(url,label,cls='btn'):
 return f'<a class="{cls}" href="{e(url,quote=True)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>'
def actions(p):
 out=''
 if p['address']:out+=f'<button class="btn copy-address" type="button" data-address="{e(p["address"],quote=True)}">複製地址</button>'
 return '<div class="actions">'+out+'</div>'

def map_icon(url,label):
 svg='<svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="m3 10 18-7-7 18-3-8-8-3Z"/><path d="m11 13 10-10"/></svg>'
 return f'<a class="map-icon" href="{e(url,quote=True)}" aria-label="{e(label,quote=True)}" title="{e(label,quote=True)}" target="_blank" rel="noopener noreferrer">{svg}</a>'
def station(code):
 s=S[code]; line=L[s['line']]; display=s.get('displayCode',code)
 local=s['local']
 japanese=f'<span class="station-jp" lang="ja">{e(local)}</span>' if local!=s['name'] else ''
 note=f'<small class="translation-note">{e(s["englishNote"])}</small>' if s.get('englishNote') else ''
 return f'<a class="station-sign" style="--rail:{line["color"]}" href="{e(maps(local+("" if s["line"]=="BUS" else "駅"),False),quote=True)}" target="_blank" rel="noopener noreferrer"><b>{e(display)}</b><span><span class="station-zh" lang="{("ja" if local==s["name"] else "zh-Hant")}">{e(s["name"])}</span>{japanese}<small class="station-en" lang="en">{e(s.get("english","英文站名待確認"))}</small>{note}</span></a>'
def arrival(item):
 try:return (datetime.strptime(item['depart'],'%H:%M')+timedelta(minutes=item['total'])).strftime('%H:%M')
 except (ValueError,TypeError):return f'出發後約{item["total"]}分鐘'
def transport(item,previous):
 p=P[item['place']]
 if not item['depart']:return ''
 sections=[]
 for i,leg in enumerate(item['legs']):
  a=S[leg['fromStation']];b=S[leg['toStation']];line=L[leg['line']]
  if i:
   before=item['legs'][i-1]
   same=S[before['toStation']]['local']==a['local']
   text='同車繼續搭乘，不需下車' if leg.get('through') and same else ('在'+a['name']+'轉乘 '+line['name'] if same else '出站步行轉乘至'+a['name'])
   sections.append(f'<li class="transfer-label">{e(text)}</li>')
  sections.append(f'<li class="rail-leg" style="--rail:{line["color"]}"><div class="route-station boarding"><span class="station-role">上車</span>{station(leg["fromStation"])}</div><div class="rail-heading"><b>{e(line["name"])}</b><span>約 {leg["minutes"]} 分</span></div><p class="ride-direction">{e(leg["direction"])}</p><div class="route-station alighting"><span class="station-role">下車</span>{station(leg["toStation"])}</div><details class="rail-source"><summary>官方站圖與名稱來源</summary>{external(line["source"],"路線／站圖","source-link")}{external(a.get("nameSource",line["source"]),"日英站名來源","source-link")}</details></li>')
 steps='<ol class="rail-steps">'+''.join(sections)+'</ol>' if sections else ''
 mode='鐵路／巴士＋步行' if item['legs'] else '步行／文字交通步驟'
 href='https://www.google.com/maps/dir/?'+urlencode(dict(api=1,origin=previous['name']+' '+previous['address'],destination=p['name']+' '+p['address'],travelmode='transit' if item['legs'] else 'walking'))
 # Bus / intercity instructions carried in walk text still require transit routing.
 if any(w in item['walk'] for w in ('巴士','富士回遊')):href=href.replace('travelmode=walking','travelmode=transit');mode='特急／巴士＋步行'
 transfers=sum(1 for a,b in zip(item['legs'],item['legs'][1:]) if not b.get('through') or a['toStation']!=b['fromStation'])
 if item['legs']:
  transfer_text=f'{transfers} 次轉乘' if transfers else '免轉乘'
  route_names=' → '.join(dict.fromkeys(L[x['line']]['name'] for x in item['legs']))
 else:
  transfer_text='搭乘詳見步驟' if any(w in item['walk'] for w in ('巴士','富士回遊')) else '步行'
  route_names=''
 warning=item.get('luggage_warning','')
 access=''
 if item.get('exit') or warning:
  access='<div class="access-info"><b>出口與無障礙</b><p>'
  if item.get('exit'): access+='出口：'+e(item['exit'])
  if warning: access+=('<br>' if item.get('exit') else '')+e(warning)
  access+='</p></div>'
 return f'<details class="transport-disclosure"><summary><span class="transport-symbol">{icon("route")}</span><span class="transport-summary"><span class="transport-top"><span>如何前往</span><span>約 {item["total"]} 分 · {transfer_text}</span></span><span class="transport-time">{e(item["depart"])} 出發 <span aria-hidden="true">→</span> 約 {e(arrival(item))} 抵達</span>{("<span class=\"transport-lines\">"+e(route_names)+"</span>") if route_names else ""}{("<span class=\"transport-warning\">"+warning+"</span>") if warning else ""}</span><span class="transport-toggle"><span class="when-closed">展開</span><span class="when-open">收起</span>{icon("chevron")}</span></summary><div class="transport-body"><p class="transport-origin">{e(previous["name"])} → {e(p["name"])}</p>{steps}<p class="walking"><b>步行、換車與候車</b><br>{e(item["walk"])}</p>{access}{map_icon(href,"以 Google Maps 開啟本段交通")}</div></details>'
def activity(key,item,num,alternative=False,route=''):
 p=P[key];kind=p['kind'];cls='meal food' if kind=='food' else 'card '+('shop' if kind=='shop' else 'stay' if kind=='stay' else 'spot')
 label=str(num);tag='備選' if alternative else '主選' if kind=='food' else TYPES[kind]
 note_parts=[]
 for value in (p['note'],item.get('note',[]) if not alternative else []):
  if isinstance(value,list):note_parts.extend(value)
  elif value:note_parts.append(value)
 highlights='<ul class="reservation-highlights">'+''.join('<li>'+e(x)+'</li>' for x in p.get('highlights',[]))+'</ul>' if p.get('highlights') else ''
 address=f'<div class="addr">{e(p["address"])}</div>' if p['address'] else '<div class="addr">完整地址待確認</div>'
 label_html=icon('home') if kind=='stay' else e(label)
 note_html=('<ul class="note note-list">'+''.join('<li>'+e(x)+'</li>' for x in note_parts)+'</ul>') if len(note_parts)>1 else ('<p class="note">'+e(note_parts[0])+'</p>' if note_parts else '')
 return f'<article class="{cls}'+(' itinerary-stop' if kind!='food' else '')+f'" data-kind="{kind}" data-place="{key}"><div class="activity-content">{map_icon(maps(p["name"]+" "+p["address"]), "以 Google Maps 導航至 "+p["name"])}<div class="time">{e(item["start"])}{("–"+e(item["end"])) if item["end"] else ""} <span class="badge">{tag}</span></div><h3><span class="activity-number">{label_html}</span>{e(p["name"])}</h3><div class="store-info"><div class="info-row"><span class="info-label">營業</span><span>{e(p["hours"])}</span></div><div class="info-row reco"><span class="info-label">{("推薦" if kind=="food" else "重點")}</span><span>{e(p["recommend"] or "依當日狀況安排")}</span></div></div>{highlights}{note_html}</div>{route}</article>'
