'use strict';

// The existing itinerary HTML and ROUTES file remain the source of this preview.
// Normalize their content once, then render overview, daily cards and maps from it.
const $ = (selector, root = document) => root.querySelector(selector);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const text = node => {
  if (!node) return '';
  const copy=node.cloneNode(true);
  all('br',copy).forEach(br=>br.replaceWith(' · '));
  return (copy.textContent || '').replace(/\s+/g,' ').trim();
};
const esc = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const tripDates = ['2026-08-22','2026-08-23','2026-08-24','2026-08-25','2026-08-26'];
const shortDates = ['08/22（六）','08/23（日）','08/24（一）','08/25（二）','08/26（三）'];
const dayTitles = ['抵達首爾・鐘路','首爾林・聖水','鐘路・明洞・弘大','清潭・新沙・雲西','仁川機場・回台'];
const stateKey = 'itinerary-preview:seoul-2026-08-22:v1';
const categories = {restaurant:{label:'餐廳',icon:'♧'},attraction:{label:'景點',icon:'⌖'},shop:{label:'逛店',icon:'▱'},hotel:{label:'住宿',icon:'⌂'},appointment:{label:'預約',icon:'◷'},other:{label:'活動',icon:'•'}};
const icons = {restaurant:'<path d="M4 2v5m3-5v5M4 5h3M5.5 7v7M12 2v12m0-12c-3 2-3 6 0 6"/>',attraction:'<path d="M13 6c0 4-5 8-5 8S3 10 3 6a5 5 0 0 1 10 0Z"/><circle cx="8" cy="6" r="1.5"/>',shop:'<path d="M3 5h10l1 9H2l1-9Zm3 0V4a2 2 0 0 1 4 0v1"/>',hotel:'<path d="m2 7 6-5 6 5M4 6v8h8V6M7 14v-4h3v4"/>',appointment:'<circle cx="8" cy="8" r="6"/><path d="M8 4v4l3 2"/>'};
let trip;
let current = null;
let view = 'overview';
let positions = {};
let activeMap = null;
let mapLibrary;
let restoreFrame = 0;
try {
  const saved = JSON.parse(sessionStorage.getItem(stateKey));
  if (Number.isInteger(saved?.current) && saved.current >= 0 && saved.current < 5) current = saved.current;
  if (saved?.positions && typeof saved.positions === 'object') {
    for (const [key,value] of Object.entries(saved.positions)) {
      if (Number.isInteger(+key) && +key >= 0 && +key < 5 && Number.isFinite(value) && value >= 0) positions[key] = value;
    }
  }
} catch {}

function button(url, label = '導航 ↗', primary = true) {
  if (!url || !/^https:\/\//.test(url)) return '';
  return `<a class="button ${primary ? 'primary' : ''}" href="${esc(url)}" target="_blank" rel="noopener">${esc(label)}</a>`;
}
function badge(category, extra = '') {
  const config = categories[category] || categories.other;
  const icon = icons[category] ? `<svg class="category-icon" aria-hidden="true" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round">${icons[category]}</svg>` : '';
  return `<span class="tag">${icon}${config.label}${extra ? ' · ' + esc(extra) : ''}</span>`;
}
function links(node) {
  return all('a[href]',node).map(a => ({label:text(a),url:a.getAttribute('data-fallback') || a.getAttribute('href')})).filter(a => a.url?.startsWith('https://'));
}
function cleanTitle(node) {
  const title = $('h3, h4, .meal-name',node)?.cloneNode(true);
  if (!title) return '';
  all('.badge',title).forEach(b => b.remove());
  return text(title);
}
function fields(node) {
  return all('.shop-row, .info-row',node).map(row => {
    const spans = [...row.children];
    return {label:text(spans[0]),value:spans.slice(1).map(text).join(' ')};
  });
}
function readCard(node, extra = {}) {
  const name = cleanTitle(node);
  const badges = all('.badge',node).map(text);
  let category = node.matches('.food, .meal') || $('.foodtag',node) ? 'restaurant' : node.matches('.shop') ? 'shop' : 'other';
  if (/^(Jongno Blue Duck Hotel|Incheon Airport Global Hotel)/.test(name)) category = 'hotel';
  if (/拿寄放行李/.test(name)) category = 'hotel';
  if (name === 'LUNN Dermatology Cheongdam') category = 'appointment';
  if (name === 'Money Box 明洞本店') category = 'other';
  if (name === '弘大／延南洞逛街') category = 'shop';
  const notes = all('.note, .meal-note',node).map(text).filter(Boolean);
  const access = all('.access-panel',node).map(text).filter(Boolean);
  const important = notes.flatMap(n => n.split(/(?<=[。；])/u).filter(sentence => /最後(?:點餐|入場)|報到|前到(?:店|場)|前進店|週一固定休息|10:00 離店|今晚營業|候位|15:00 開始/.test(sentence)));
  const timedFields = fields(node).filter(f => /今晚營業|怎麼去/.test(f.label) || /最後點餐|最後入場|前進店|前到店/.test(f.value));
  const critical = [...important,...timedFields.map(f=>`${f.label}：${f.value}`),...access];
  return {kind:'activity',name,category,time:text($('.time',node)) || extra.time || '時間待安排',localName:text($('.ko',node)),address:text($('.addr',node)),fields:fields(node),notes,critical,links:links(node),status:badges.find(b=>/指定|主選|新增|目前安排|建議/.test(b)) || '',alternatives:[],...extra};
}
function readTransit(node) {
  const timing = all('.triptime > span',node).map(text);
  const total = text($('.triptime .total',node));
  const movement = timing.filter(t => /搭車|步行|轉乘/.test(t)).join(' · ');
  const route = all('.transit-row',node).map(row => [...row.children].map(el => ({text:text(el),url:el.getAttribute('href') || ''})));
  const access = all('.access-panel',node).map(text);
  return {kind:'transit',destination:text($('.transit-go-dest, .ctx-dest .ctx-main',node)),purpose:text($('.transit-go-sub, .ctx-dest .ctx-sub',node)),summary:movement || timing.join(' · ') || '交通方式與預估時間未提供',total,route,access,notes:all('.walk-note, .triptime small',node).map(text),links:links(node).filter(a => /NAVER|Naver|路線/.test(a.label))};
}
function flightData(node, index) {
  const airports = all('.airport',node).map(a => {
    const parts = text($('b',a)).split(' ');
    const code = parts.at(-1);
    return {time:parts[0],code,name:code === 'TPE' ? '桃園國際機場' : '仁川國際機場',terminal:text($('.terminal',a)) || '航廈待確認'};
  });
  const date = index === 0 ? tripDates[0] : tripDates[4];
  const [origin,destination] = airports;
  const offset = code => code === 'TPE' ? '+08:00' : '+09:00';
  const minutes = (new Date(`${date}T${destination.time}:00${offset(destination.code)}`) - new Date(`${date}T${origin.time}:00${offset(origin.code)}`)) / 60000;
  return {kind:'flight',label:index === 0 ? '去程' : '回程',date:index === 0 ? shortDates[0] : shortDates[4],airline:text($('.flight-no',node)).replace(/^(去程|回程)[｜|]\s*/,''),origin,destination,duration:`${Math.floor(minutes/60)} 小時 ${minutes%60} 分`};
}
function normalize(doc) {
  // Match the existing seoul.js rule: this breakfast was cancelled in the trip.
  $('#d3 .meal-section',doc)?.remove();
  const hotels = all('.quick-hotel',doc).map((node,index) => ({name:text($('h4',node)),localName:text($('.ko',node)),address:text($('.addr',node)),dates:index === 0 ? '08/22 入住 → 08/25 退房' : '08/25 入住 → 08/26 退房',links:links(node),index}));
  const flights = all('.overview-flights .flight',doc).map(flightData);
  const days = tripDates.map((iso,index) => {
    const id = 'd' + (index + 1);
    const panel = $('#'+id,doc);
    const items = [];
    const optional = [];
    const notes = [];
    let lunchMain;
    for (const node of [...panel.children]) {
      if (node.matches('.dayhead, .map-card, .section-title')) continue;
      if (node.matches('.transit')) { items.push(readTransit(node)); continue; }
      if (node.matches('.walk-note')) { items.push({kind:'note',text:text(node)}); continue; }
      if (node.matches('.meal-section')) {
        const context = text($('h3',node));
        const cards = all('.meal',node).map(n => readCard(n));
        if (!cards.length) continue;
        if (context.startsWith('其他午餐備案')) {
          optional.push(...cards.map(c=>({...c,context,status:'備選'})));
          continue;
        }
        const chosen = cards.findIndex(c=>c.status === '主選' || c.status === '指定');
        const primary = cards.splice(chosen < 0 ? 0 : chosen,1)[0];
        primary.time = context.match(/\d{1,2}:\d{2}[–~至]\d{1,2}:\d{2}/)?.[0] || context.match(/\d{1,2}:\d{2}/)?.[0] || '時間待安排';
        primary.context = context;
        if (chosen < 0) primary.status = '原候選 1 · 尚未選定';
        primary.alternatives = cards.map(c=>({...c,status:'備選',context}));
        items.push(primary);
        continue;
      }
      if (node.matches('.card')) {
        const card = readCard(node);
        if (!card.name) continue;
        if(card.name==='Blue Duck Hotel 拿寄放行李'){
          card.links=hotels[0].links;card.address=hotels[0].address;card.localName=hotels[0].localName;
        }
        if (/Jeju Air 7C610[12]/.test(card.name)) { items.push(flights[index === 0 ? 0 : 1]); continue; }
        if (card.name === 'Ancci Brush') { notes.push({name:'未安排：Ancci Brush',text:card.notes.join(' ')}); continue; }
        if (index === 2 && all('.badge.alt',node).length) { optional.push({...card,status:'備選'}); continue; }
        if (index === 2 && card.name.startsWith('嚴龍白')) lunchMain = card;
        items.push(card);
      }
    }
    if (lunchMain) lunchMain.alternatives.push(...optional);
    // Source HTML places the trip to Oasis after the Oasis card. Put movement before its destination.
    if (index === 3) {
      const oasisIndex = items.findIndex(item=>item.kind === 'activity' && item.name === 'Oasis 清潭店');
      const transitIndex = items.findIndex(item=>item.kind === 'transit' && item.destination.startsWith('Oasis'));
      if (oasisIndex >= 0 && transitIndex > oasisIndex) {
        const [travel] = items.splice(transitIndex,1);
        items.splice(oasisIndex,0,travel);
        const next = items.findIndex(item=>item.kind === 'activity' && item.name === 'Oasis 清潭店');
        items.splice(next+1,0,{kind:'transit',destination:'LUNN Dermatology Cheongdam',purpose:'原行程：10:00 離開 Oasis，10:10 前報到。',summary:'步行約 5–8 分鐘',total:'',route:[],access:[],notes:[],links:[]});
      }
      const appointment = items.find(item=>item.category === 'appointment');
      if (appointment) appointment.critical.unshift('10:10 前報到，10:30 開始。');
    }
    // Make missing movement data visible instead of silently joining two stops.
    const timeline=[];
    let previousStop=null;
    let hasMovement=false;
    for(const item of items){
      if(item.kind==='transit')hasMovement=true;
      if(item.kind==='activity'||item.kind==='flight'){
        if(previousStop&&!hasMovement){
          const walking=index===1&&previousStop.category==='shop'&&['shop','restaurant'].includes(item.category);
          timeline.push({kind:'transit',destination:item.name||'下一站',purpose:walking?'原行程說明：首爾林／聖水逛店以步行串聯。':'原行程未提供這兩站間的獨立交通資料。',summary:walking?'步行 · 預估時間未提供':'移動方式與時間待確認',total:'',route:[],access:[],notes:[],links:[]});
        }
        previousStop=item;hasMovement=false;
      }
      timeline.push(item);
    }
    const dayRoute = ROUTES[id];
    return {id,iso,date:shortDates[index],title:dayTitles[index],summary:text($('.dayhead p',panel)),items:timeline,notes,hotel:index < 3 ? hotels[0] : index === 3 ? hotels[1] : null,route:dayRoute,mapUrl:$('.map-head a',panel)?.getAttribute('href') || '',caveats:index===0?['原資料的晚餐、換錢與 Olive Young 時段部分重疊；此預覽保留原時間，尚未重新排程。']:index===3?['原資料同時有約 15:30／16:30 結束與 15:20 吃烤黨的安排，另有兩種抵達雲西時間；此預覽保留原資料，時段需再確認。']:[]};
  });
  return {hotels,flights,days};
}
function fieldRows(list) {
  return list.length ? `<dl class="field-list">${list.map(f=>`<div class="field"><dt>${esc(f.label)}</dt><dd>${esc(f.value)}</dd></div>`).join('')}</dl>` : '';
}
function primaryLink(item) {
  return item.links.find(link=>link.url.includes('map.naver.com')) || item.links[0];
}
function renderFlight(f) {
  return `<article class="card"><div class="eyebrow"><span class="tag">${f.label}</span><span>${esc(f.airline)}</span><span>${esc(f.date)}</span></div><div class="route"><div><strong>${esc(f.origin.time)}</strong><small>${esc(f.origin.code)} ${esc(f.origin.name)}</small><small>${esc(f.origin.terminal)}</small></div><span class="arrow">→</span><div class="end"><strong>${esc(f.destination.time)}</strong><small>${esc(f.destination.code)} ${esc(f.destination.name)}</small><small>${esc(f.destination.terminal)}</small></div></div><p class="muted small">飛行時間 ${esc(f.duration)} · 各機場當地時間</p><details><summary>行李、座位與備註</summary><p>行李額度待確認<br>座位資料未提供</p></details></article>`;
}
function renderHotel(h,compact=false) {
  const main = primaryLink(h);
  return `<article class="card ${compact?'stay':''}"><div class="eyebrow">${compact?'今晚住宿':esc(h.dates)}</div><h3>${esc(h.name)}</h3><p class="muted small">${esc(h.address)}</p>${compact&&current===3?'<div class="alert">今天換飯店：Blue Duck 退房時間未提供；需寄放行李，晚餐後回去拿取。</div>':''}<div class="actions">${button(main?.url)}</div><details><summary>住宿詳細資料</summary>${fieldRows([{label:'住宿期間',value:h.dates},{label:'當地名稱',value:h.localName},{label:'入住時間',value:'資料未提供'},{label:'退房時間',value:'資料未提供'},{label:'房型／訂單',value:'資料未提供'}])}<div class="actions">${h.links.filter(link=>link!==main).map(link=>button(link.url,link.label,false)).join('')}</div></details></article>`;
}
function renderActivity(item,alternative=false) {
  const main = primaryLink(item);
  const extraFields = [...(item.localName?[{label:'當地名稱',value:item.localName}]:[]),{label:'完整地址',value:item.address||'資料未提供'},...item.fields];
  const important = [...new Set(item.critical)];
  const notes = item.notes.filter(note=>!important.includes(note));
  return `<article class="card ${alternative?'':'activity'} category-${item.category}"><div class="eyebrow"><span>${esc(item.time)}</span>${badge(item.category)}${item.status?`<span class="status-label">${esc(item.status)}</span>`:''}</div>${item.context?`<p class="meal-context">${esc(item.context)}</p>`:''}<h3 class="card-title">${esc(item.name)}</h3>${important.map(note=>`<div class="alert">${esc(note)}</div>`).join('')}<div class="actions">${main?button(main.url):'<span class="muted small">位置連結未提供，暫無導航入口。</span>'}</div><details><summary>詳細資料</summary>${fieldRows(extraFields)}${notes.map(note=>`<p>${esc(note)}</p>`).join('')}<div class="actions">${item.links.filter(link=>link!==main).map(link=>button(link.url,link.label,false)).join('')}</div></details>${item.alternatives.length?`<details class="alternatives"><summary>備選 ${item.alternatives.length} 間</summary><p class="meal-remaining">擇一替換主選，不是額外必去行程。</p>${item.alternatives.map(card=>renderActivity(card,true)).join('')}</details>`:''}</article>`;
}
function renderTransit(item) {
  const hasLuggage = current===0 || current===3 || current===4;
  const mode=item.route.length?(/AREX|A0[18]|A10/.test(JSON.stringify(item.route))?'鐵路＋步行':'地鐵＋步行'):'';
  const details = item.route.map(row=>`<div class="route-step">${row.map(step=>step.url?`<a href="${esc(step.url)}" target="_blank" rel="noopener">${esc(step.text)}</a>`:`<span>${esc(step.text)}</span>`).join(' ')}</div>`).join('');
  return `<div class="transit"><div class="transit-title">↓ ${esc(item.destination || '前往下一站')}</div><p class="transport-summary">${esc((mode?mode+' · ':'')+(item.total || item.summary))}</p>${hasLuggage&&item.access.length?`<div class="alert">${item.access.map(esc).join('<br>')}</div>`:''}<details><summary>查看交通路線</summary><div class="transport-detail"><p>${esc(item.purpose)}</p><p>${esc(item.summary)}</p>${details}${!hasLuggage?item.access.map(note=>`<p>${esc(note)}</p>`).join(''):''}${item.notes.map(note=>`<p>${esc(note)}</p>`).join('')}<div class="actions">${item.links[0]?button(item.links[0].url,'Naver 路線 ↗',false):''}</div></div></details></div>`;
}
function legend() {
  return '<div class="legend" aria-label="活動分類配色"><span style="--category:var(--restaurant)"><i></i>餐廳</span><span style="--category:var(--attraction)"><i></i>景點</span><span style="--category:var(--shop)"><i></i>逛店</span><span style="--category:var(--hotel)"><i></i>住宿</span></div>';
}
function renderOverview() {
  $('#overview').innerHTML = `<h2>機票</h2><div class="grid">${trip.flights.map(renderFlight).join('')}</div><h2>住宿</h2><div class="grid">${trip.hotels.map(h=>renderHotel(h)).join('')}</div><h2>每日摘要</h2><div class="list">${trip.days.map((day,index)=>`<button class="day-link" data-day="${index}"><strong>${day.date}</strong><span>${esc(day.title)}<small>${esc(day.summary)}</small><span class="summary-stay">${day.hotel?'宿：'+esc(day.hotel.name):'當晚住宿資料未提供'}</span></span><span class="arrow">↗</span></button>`).join('')}</div><h2>注意事項</h2><article class="card reminders"><div class="alert">08/25（換飯店）：早上退房並寄放行李；10:10 前到 LUNN 報到，晚餐後回 Blue Duck 拿行李。</div><div class="alert">08/26 回程 09:05 由仁川 T1 起飛；請依原行程提早前往機場。</div><p class="source-caveat">原行程的 08/22 晚間與 08/25 部分時段有重疊，已在對應日期標示，需另行確認。</p><details><summary>一般提醒與補充資料</summary><p>08/24 Ancci Brush 週一休息，原行程未列為必去。</p><p>飯店入住／退房時間、機票行李與座位資料尚未提供。</p><p>營業時間、路線與店家介紹沿用原行程資料，這次僅調整呈現方式。</p></details></article>`;
}
function renderMap(day) {
  const points = day.route?.points || [];
  return `<aside class="map-panel card"><div class="eyebrow">當日地圖</div><h3>${esc(day.title)}</h3><div id="map" class="map-surface"><p class="muted">按需載入地圖，<br>行程與導航可直接使用。</p><button id="load-map" class="primary">載入當日地圖</button></div><p id="map-status" class="map-state" role="status"></p>${button(day.mapUrl,'Google Maps 全日路線 ↗',false)}<ul class="map-point">${points.map(point=>`<li><span class="map-dot pin-${esc(point.category)}">${esc(point.label||'宿')}</span><span>${esc(point.name)}<br><span class="muted">${esc(point.time)}</span></span></li>`).join('')}</ul><p class="source-note">沿用原行程位置點；載入後顯示主路線示意連線，不代表實際步行或搭車路徑。</p></aside>`;
}
function renderDay() {
  if (activeMap) { activeMap.remove(); activeMap=null; }
  const day = trip.days[current];
  $('#day-content').innerHTML = `<div class="day-layout"><div><h2>${esc(day.title)}</h2><p class="muted">${esc(day.summary)}</p>${legend()}${day.caveats.map(note=>`<div class="alert schedule-note">${esc(note)}</div>`).join('')}${day.notes.map(note=>`<div class="general-note"><strong>${esc(note.name)}</strong><p>${esc(note.text)}</p></div>`).join('')}${day.hotel?renderHotel(day.hotel,true):'<p class="muted small" style="margin:16px 0">當晚住宿資料未提供。</p>'}<div class="timeline">${day.items.map(item=>item.kind==='flight'?`<div class="flight-day">${renderFlight(item)}</div>`:item.kind==='activity'?renderActivity(item):item.kind==='transit'?renderTransit(item):`<div class="general-note">${esc(item.text)}</div>`).join('')}</div></div>${renderMap(day)}</div>`;
  $('#date').value = String(current);
  $('#prev').disabled = current===0;
  $('#next').disabled = current===4;
  $('#load-map').onclick = () => loadMap(day);
}
function save() { try { sessionStorage.setItem(stateKey,JSON.stringify({current,positions})); } catch {} }
function remember() { if (view==='daily' && current!==null) {positions[current]=window.scrollY;save();} }
function defaultDay(now=new Date()) {
  const parts=new Intl.DateTimeFormat('en-US',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(now);
  const part=type=>parts.find(p=>p.type===type).value;
  const today=`${part('year')}-${part('month')}-${part('day')}`;
  return Math.max(0,tripDates.indexOf(today));
}
function restore(y) {
  cancelAnimationFrame(restoreFrame);
  restoreFrame=requestAnimationFrame(()=>window.scrollTo({top:y,behavior:'instant'}));
}
function show(next,dayIndex) {
  if (!trip) return;
  remember();
  if (Number.isInteger(dayIndex)) current=dayIndex;
  if (next==='daily' && current===null) current=defaultDay();
  view=next;
  for(const id of ['overview','daily']) {
    $('#'+id).classList.toggle('hidden',id!==next);
    $('#'+id+'-tab').setAttribute('aria-selected',String(id===next));
  }
  if (next==='daily') renderDay();
  save();
  restore(next==='daily'?(positions[current]||0):0);
}
function changeDay(index) {
  if(index<0||index>4)return;
  remember();current=index;renderDay();save();restore(positions[index]||0);
}
function ensureMapLibrary() {
  if (window.L) return Promise.resolve(window.L);
  if (!mapLibrary) mapLibrary=new Promise((resolve,reject)=>{
    const css=document.createElement('link');css.rel='stylesheet';css.href='https://unpkg.com/leaflet@1.9.4/dist/leaflet.css';document.head.append(css);
    const script=document.createElement('script');script.src='https://unpkg.com/leaflet@1.9.4/dist/leaflet.js';script.onload=()=>resolve(window.L);script.onerror=()=>reject(new Error('無法載入地圖套件'));document.head.append(script);
  }).catch(error=>{mapLibrary=null;throw error;});
  return mapLibrary;
}
async function loadMap(day) {
  const target=$('#map');const status=$('#map-status');const trigger=$('#load-map');
  trigger.disabled=true;trigger.textContent='載入地圖中…';
  try {
    const L=await ensureMapLibrary();
    if(!target.isConnected || current!==trip.days.indexOf(day))return;
    target.innerHTML='<div class="live-map" aria-label="當日行程地圖"></div>';
    const map=L.map($('.live-map',target),{scrollWheelZoom:false});activeMap=map;
    const tiles=L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png',{attribution:'&copy; OpenStreetMap &copy; CARTO',maxZoom:19}).addTo(map);
    tiles.on('tileerror',()=>{status.textContent='部分地圖底圖載入失敗，仍可閱讀下方地點清單或開啟導航。';});
    const points=day.route?.points || [];
    const coords=points.map(p=>[p.lat,p.lng]);
    if(coords.length){L.polyline(coords,{color:'#8cb7d5',weight:2,dashArray:'5 7',opacity:.7}).addTo(map);map.fitBounds(coords,{padding:[25,25],maxZoom:15});}
    for(const point of points){
      const icon=L.divIcon({className:'',html:`<div class="pin pin-${esc(point.category)}">${esc(point.label||'⌂')}</div>`,iconSize:[30,30],iconAnchor:[15,15]});
      const popup=document.createElement('div');const title=document.createElement('strong');title.textContent=point.name;popup.append(title);
      const link=document.createElement('a');link.href='https://map.naver.com/p/search/'+encodeURIComponent(point.name);link.target='_blank';link.rel='noopener';link.textContent='Naver Map ↗';link.style.cssText='display:block;padding:12px 0';popup.append(link);
      L.marker([point.lat,point.lng],{icon}).addTo(map).bindPopup(popup);
    }
  } catch(error) {
    if(!target.isConnected)return;
    target.innerHTML='<p class="muted">地圖暫時無法載入。<br>請使用下方全日路線或各活動導航。</p><button id="retry-map">重試載入</button>';
    $('#retry-map').onclick=()=>{target.innerHTML='<button id="load-map">載入當日地圖</button>';loadMap(day);};
    status.textContent='地圖載入失敗不影響行程內容。';
  }
}

async function init() {
  try {
    const response=await fetch('../../korea/2026-08-22/index.html');
    if(!response.ok)throw new Error('無法讀取原行程資料');
    trip=normalize(new DOMParser().parseFromString(await response.text(),'text/html'));
    renderOverview();
    $('#date').innerHTML=trip.days.map((day,index)=>`<option value="${index}">${day.date} · ${esc(day.title)}</option>`).join('');
    $('#overview-tab').onclick=()=>show('overview');
    $('#daily-tab').onclick=()=>show('daily');
    $('#prev').onclick=()=>changeDay(current-1);
    $('#next').onclick=()=>changeDay(current+1);
    $('#date').onchange=event=>changeDay(+event.target.value);
    $('#overview').onclick=event=>{const button=event.target.closest('[data-day]');if(button)show('daily',+button.dataset.day);};
    $('#loading').remove();
    window.addEventListener('pagehide',remember);
    window.addEventListener('scroll',()=>{if(view==='daily'&&current!==null)positions[current]=window.scrollY;},{passive:true});
  } catch(error) {
    $('#loading').textContent='首爾行程資料載入失敗，請重新整理頁面。';
    console.error(error);
  }
}
init();
