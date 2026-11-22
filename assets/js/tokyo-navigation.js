(() => {
  const panels = [...document.querySelectorAll('.panel')];
  const tabs = [...document.querySelectorAll('.tab')];
  const picker = document.getElementById('day-picker');
  const key = 'tokyo-2026-navigation';
  let state = {active:'overview',day:'d1',positions:{}};
  try { Object.assign(state, JSON.parse(sessionStorage.getItem(key)) || {}); } catch (_) {}
  const today = new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
  const initialDay = today >= '2026-12-18' && today <= '2026-12-26' ? `d${Number(today.slice(-2))-17}` : 'd1';
  let saved = false;
  try { saved = Boolean(sessionStorage.getItem(key)); } catch (_) {}
  if (!saved) state.day = initialDay;
  function persist() { try { sessionStorage.setItem(key,JSON.stringify(state)); } catch (_) {} }
  function open(id) {
    if (!panels.some(p=>p.id===id)) id='overview';
    state.positions[state.active]=window.scrollY;
    state.active=id;
    if (/^d\d+$/.test(id)) state.day=id;
    panels.forEach(p=>p.classList.toggle('active',p.id===id));
    tabs.forEach(t=>{const active=t.dataset.day===id;t.classList.toggle('active',active);t.setAttribute('aria-selected',String(active));});
    picker.value=id;
    persist();
    requestAnimationFrame(()=>{window.scrollTo(0,state.positions[id]||0);window.dispatchEvent(new Event('resize'));});
  }
  tabs.forEach(t=>t.addEventListener('click',()=>open(t.dataset.day)));
  picker.addEventListener('change',()=>open(picker.value));
  document.querySelectorAll('[data-open-day]').forEach(b=>b.addEventListener('click',()=>open(b.dataset.openDay)));
  window.addEventListener('pagehide',()=>{state.positions[state.active]=window.scrollY;persist();});
  const target = saved ? state.active : state.day;
  const position = state.positions[target]||0;
  open(target);
  requestAnimationFrame(()=>window.scrollTo(0,position));
})();
