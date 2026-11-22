(() => {
  const days=JSON.parse(document.getElementById('trip-map-data').textContent);
  const colors={food:'#ffb078',shop:'#5aa7ff',spot:'#7cdbbf',other:'#a2adba'};
  const escape=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  let points=null;
  const maps=new Map();
  function draw(day,button){
    if(!points||typeof L==='undefined'){button.textContent='地圖載入失敗；請使用活動導航';return;}
    if(maps.has(day))return;
    const el=document.getElementById(`map-${day}`);el.hidden=false;
    const map=L.map(el,{scrollWheelZoom:false});
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png',{maxZoom:19,attribution:'© OpenStreetMap contributors'}).addTo(map);
    const all=[],lines=[];let segment=[];const hotels=new Set();
    for(const p of days[day]){
      const coord=points[p.key];
      if(!coord||coord.missing||!Number.isFinite(coord.lat)||!Number.isFinite(coord.lon)){
        if(!p.alternative){if(segment.length>1)lines.push(segment);segment=[];}continue;
      }
      const pos=[coord.lat,coord.lon];all.push(pos);
      if(!p.alternative)segment.push(pos);
      if(p.kind==='stay'){if(hotels.has(pos.join()))continue;hotels.add(pos.join());}
      const house=p.kind==='stay';
      const icon=L.divIcon({className:'tokyo-map-icon',html:`<span class="tokyo-pin" style="--pin:${colors[p.kind]||colors.other}">${house?'⌂':escape(p.label)}</span>`,iconSize:[36,36],iconAnchor:[18,18]});
      L.marker(pos,{icon,zIndexOffset:house?600:0}).addTo(map).bindPopup(`<b>${escape(p.name)}</b><br>${p.alternative?'備選・不加入主要路線':''}<br><a href="https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(p.name)}" target="_blank" rel="noopener noreferrer">Google Maps 導航</a>`);
    }
    if(segment.length>1)lines.push(segment);
    lines.forEach(x=>L.polyline(x,{color:'#bce7c8',weight:3,dashArray:'7 9'}).addTo(map));
    if(all.length){map.fitBounds(all,{padding:[24,24],maxZoom:15});maps.set(day,map);setTimeout(()=>map.invalidateSize(),50);}
    else {map.remove();el.textContent='本日尚無核實座標，請使用活動卡導航。';}
    button.hidden=true;
  }
  document.querySelectorAll('.tokyo-map-load').forEach(b=>b.addEventListener('click',()=>draw(b.dataset.day,b)));
  window.addEventListener('resize',()=>maps.forEach(m=>m.invalidateSize()));
  fetch('../../data/trips/tokyo-2026-12-18-map-points.json').then(r=>{if(!r.ok)throw Error();return r.json();}).then(d=>{
    points=d.points;
    for(const [day,items] of Object.entries(days)){
      const missing=[...new Set(items.filter(p=>!points[p.key]||points[p.key].missing||!Number.isFinite(points[p.key].lat)).map(p=>p.name))];
      document.querySelector(`[data-map-missing="${day}"]`).textContent=missing.length?'未核實座標，未繪製：'+missing.join('、'):'主要地點均有位置資料。';
    }
  }).catch(()=>document.querySelectorAll('.map-missing').forEach(el=>el.textContent='座標資料讀取失敗；活動與導航仍可使用。'));
  document.querySelectorAll('.copy-address').forEach(b=>b.addEventListener('click',async()=>{
    try {await navigator.clipboard.writeText(b.dataset.address);b.textContent='已複製';}
    catch(_){let fallback=b.parentElement.querySelector('textarea');if(!fallback){fallback=document.createElement('textarea');fallback.value=b.dataset.address;fallback.readOnly=true;fallback.setAttribute('aria-label','請手動複製地址');b.parentElement.append(fallback);}fallback.focus();fallback.select();b.textContent='請手動複製下方地址';}
  }));
  document.querySelectorAll('[data-meal-shift]').forEach(b=>b.addEventListener('click',()=>{const grid=b.closest('.meal-section').querySelector('.meal-grid');grid.scrollBy({left:Number(b.dataset.mealShift)*(grid.clientWidth+12),behavior:'smooth'});}));
})();
