(() => {
  const data = JSON.parse(document.getElementById('trip-data').textContent);
  const panels = new Map([...document.querySelectorAll('.panel')].map(panel => [panel.id, panel]));
  const tabs = [...document.querySelectorAll('.tab')];
  const picker = document.getElementById('day-picker');
  const controls = document.querySelector('.trip-controls');
  new ResizeObserver(() => {
    document.body.style.setProperty('--trip-controls-height', controls.offsetHeight + 12 + 'px');
  }).observe(controls);
  const maps = new Map();
  const mapLoaders = new Map();
  const completedCards = new Map();
  let active = null;

  function defaultPanel() {
    const firstDay = document.querySelector('[data-date]');
    try {
      const parts = new Intl.DateTimeFormat('en-CA', {
        timeZone: data.timezone, year: 'numeric', month: '2-digit', day: '2-digit'
      }).formatToParts();
      const values = Object.fromEntries(parts.map(part => [part.type, part.value]));
      const today = 'day-' + [values.year, values.month, values.day].join('-');
      if (panels.has(today)) return today;
    } catch {}
    return firstDay?.id || 'overview';
  }

  function open(panelId, stop) {
    if (!panels.has(panelId)) return;
    const changed = active !== panelId;
    if (changed) completedCards.forEach((control, card) => {
      if (card.closest('.panel')?.id === active) control.restore();
    });
    active = panelId;
    panels.forEach((panel, id) => {
      panel.hidden = id !== panelId;
      panel.classList.toggle('active', id === panelId);
    });
    tabs.forEach(tab => {
      const selected = tab.dataset.day === panelId;
      tab.classList.toggle('active', selected);
      tab.setAttribute('aria-pressed', String(selected));
      if (selected) {
        const container = tab.parentElement.getBoundingClientRect();
        const bounds = tab.getBoundingClientRect();
        if (bounds.left < container.left || bounds.right > container.right) {
          tab.parentElement.scrollLeft += bounds.left - container.left - 12;
        }
      }
    });
    picker.value = panels.get(panelId).hasAttribute('data-date') ? panelId : '';
    if (changed) mapLoaders.get(panelId)?.();
    requestAnimationFrame(() => {
      if (active !== panelId) return;
      const target = stop && document.getElementById(stop);
      if (target) {
        // Search results and daily shortcuts must remain usable for completed stops.
        completedCards.get(target.closest('.itinerary-stop'))?.reveal();
        const grid = target.closest('.meal-grid');
        if (grid) grid.scrollLeft += target.getBoundingClientRect().left - grid.getBoundingClientRect().left;
        target.tabIndex = -1;
        target.focus({preventScroll: true});
        target.scrollIntoView({block: 'start'});
      } else if (changed) {
        window.scrollTo({top: 0, behavior: 'instant'});
      }
      maps.get(panelId)?.invalidateSize({pan: false});
    });
  }

  history.scrollRestoration = 'manual';
  tabs.forEach(tab => tab.addEventListener('click', () => open(tab.dataset.day)));
  picker.addEventListener('change', () => open(picker.value));
  document.querySelectorAll('[data-open-day]').forEach(button => {
    button.addEventListener('click', () => open(button.dataset.openDay, button.dataset.stop));
  });
  document.querySelectorAll('.day-start a, .agenda a, .appointments a').forEach(link => {
    link.addEventListener('click', event => {
      event.preventDefault();
      open(active, link.hash.slice(1));
    });
  });

  // Keep private completion state on this browser, scoped to this itinerary.
  // Date + place + title survive time changes and insertion/reordering of other stops.
  const completionStorageKey = 'travel.completed.v1:' + location.pathname.replace(/index\.html$/, '').replace(/\/?$/, '/');
  function readCompleted() {
    try {
      const values = JSON.parse(localStorage.getItem(completionStorageKey) || '[]');
      return new Set(Array.isArray(values) ? values.filter(value => typeof value === 'string') : []);
    } catch {
      return new Set();
    }
  }
  let completed = readCompleted();
  document.querySelectorAll('.panel[data-date]').forEach(panel => {
    const occurrences = new Map();
    const controls = [];
    const list = panel.querySelector('.itinerary-list');
    const stops = list?.querySelectorAll(':scope > .itinerary-stop');
    if (!stops?.length) return;
    list.classList.add('has-completion');
    const progress = document.createElement('p');
    progress.className = 'completion-progress';
    progress.setAttribute('role', 'status');
    panel.querySelector('.dayhead').append(progress);
    function updateProgress() {
      progress.textContent = `已完成 ${controls.filter(control => control.checked).length} / ${controls.length} 項`;
    }
    stops.forEach(stop => {
      const meal = stop.matches('.meal-section');
      const card = meal ? stop.querySelector('.meal[data-place]') : stop;
      const heading = card.querySelector('.activity-content h3');
      const title = heading.cloneNode(true);
      title.querySelector('.activity-number')?.remove();
      const name = title.textContent.trim();
      const time = meal ? stop.querySelector('.meal-heading').textContent.trim()
        : [...card.querySelector('.time').childNodes].filter(node => node.nodeType === Node.TEXT_NODE)
          .map(node => node.textContent).join('').trim();
      const identity = JSON.stringify([panel.dataset.date, card.dataset.place, name]);
      const occurrence = (occurrences.get(identity) || 0) + 1;
      occurrences.set(identity, occurrence);
      const key = JSON.stringify([identity, occurrence]);

      const body = document.createElement('div');
      body.className = 'completion-body';
      body.id = stop.id + '-completion-body';
      body.append(...stop.childNodes);

      const label = document.createElement('label');
      label.className = 'completion-check';
      const checkbox = document.createElement('input');
      checkbox.type = 'checkbox';
      checkbox.setAttribute('aria-label', '標記完成：' + (meal ? time : name));
      checkbox.setAttribute('aria-controls', body.id);
      const dot = document.createElement('span');
      dot.setAttribute('aria-hidden', 'true');
      label.append(checkbox, dot);
      const summary = document.createElement('button');
      summary.type = 'button';
      summary.className = 'completion-summary';
      summary.setAttribute('aria-controls', body.id);
      const summaryTitle = document.createElement('strong');
      summaryTitle.textContent = name;
      const summaryMeta = document.createElement('span');
      summaryMeta.textContent = time;
      summary.append(summaryTitle, summaryMeta);
      stop.append(label, summary, body);
      controls.push(checkbox);

      function setCollapsed(collapsed) {
        body.hidden = collapsed;
        stop.classList.toggle('is-completed-collapsed', collapsed);
        summary.hidden = !checkbox.checked;
        summary.setAttribute('aria-expanded', String(!collapsed));
        summary.setAttribute('aria-label', (collapsed ? '展開' : '收合') + '：' + name);
      }
      function apply(checked) {
        checkbox.checked = checked;
        label.title = checked ? '取消完成' : '標記完成';
        stop.classList.toggle('is-completed', checked);
        setCollapsed(checked);
      }
      apply(completed.has(key));
      checkbox.addEventListener('change', () => {
        // Read the latest stored values so changes in another tab aren't overwritten.
        try {
          const saved = localStorage.getItem(completionStorageKey);
          if (saved !== null) completed = readCompleted();
        } catch {}
        if (checkbox.checked) completed.add(key);
        else completed.delete(key);
        apply(checkbox.checked);
        updateProgress();
        try {
          localStorage.setItem(completionStorageKey, JSON.stringify([...completed]));
        } catch {
          progress.textContent += '（此瀏覽器無法儲存）';
        }
      });
      summary.addEventListener('click', () => setCollapsed(!body.hidden));
      completedCards.set(stop, {
        reveal: () => { if (body.hidden) setCollapsed(false); },
        restore: () => { if (checkbox.checked) setCollapsed(true); },
        sync: () => {
          const checked = completed.has(key);
          if (checked !== checkbox.checked) apply(checked);
          updateProgress();
        }
      });
    });
    updateProgress();
  });
  window.addEventListener('storage', event => {
    if (event.key !== completionStorageKey && event.key !== null) return;
    completed = readCompleted();
    completedCards.forEach(control => control.sync());
  });

  const search = document.getElementById('trip-search');
  const searchInput = document.getElementById('trip-search-input');
  const searchStatus = search.querySelector('.search-status');
  const searchResults = search.querySelector('.search-results');
  const searchEntries = [];
  document.querySelectorAll('.panel[data-date]').forEach(panel => {
    panel.querySelectorAll('.itinerary-list article[data-place]').forEach((card, index) => {
      const heading = card.querySelector('.activity-content h3');
      if (!heading) return;
      if (!card.id) card.id = `${panel.id}-search-${index}`;
      const name = heading.textContent.trim().replace(/^\d+(?:-\d+)?\s*/, '');
      const localName = card.querySelector('.local-name')?.textContent.trim() || '';
      const content = card.querySelector('.activity-content');
      const group = card.closest('.meal-section');
      const time = group?.querySelector('.meal-heading')?.textContent.trim() || card.querySelector('.time')?.textContent.trim() || '';
      searchEntries.push({panel: panel.id, id: card.id, name, time, localName,
        date: panel.dataset.date.slice(5).replace('-', '/'),
        text: (name + ' ' + localName + ' ' + content.textContent).normalize('NFKC').toLocaleLowerCase()});
    });
  });
  function updateSearch() {
    const words = searchInput.value.normalize('NFKC').trim().toLocaleLowerCase().split(/\s+/).filter(Boolean);
    searchResults.replaceChildren();
    if (!words.length) { searchStatus.textContent = '輸入關鍵字搜尋每日行程'; return; }
    const matches = searchEntries.filter(entry => words.every(word => entry.text.includes(word)));
    searchStatus.textContent = matches.length ? `找到 ${matches.length} 筆行程` : '找不到符合的行程，請試試其他關鍵字';
    matches.forEach(entry => {
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'search-result';
      const title = document.createElement('strong');
      title.textContent = entry.name;
      const detail = document.createElement('span');
      detail.textContent = [entry.date, entry.time, entry.localName].filter(Boolean).join(' · ');
      button.append(title, detail);
      button.addEventListener('click', () => { search.close(); open(entry.panel, entry.id); });
      searchResults.append(button);
    });
  }
  document.querySelector('.search-open').addEventListener('click', () => {
    search.showModal();
    searchInput.focus();
  });
  search.querySelector('.search-close').addEventListener('click', () => search.close());
  searchInput.addEventListener('input', updateSearch);

  document.querySelectorAll('.place-info-toggle').forEach(button => {
    const info = document.getElementById(button.getAttribute('aria-controls'));
    info.hidden = true;
    button.setAttribute('aria-expanded', 'false');
    button.hidden = false;
    button.addEventListener('click', () => {
      info.hidden = !info.hidden;
      button.setAttribute('aria-expanded', String(!info.hidden));
    });
  });

  function copyAddress(button) {
    const row = button.parentElement;
    const status = row.querySelector('.address-copy-status');
    let statusTimer;
    button.addEventListener('click', async () => {
      let fallback = row.querySelector('textarea');
      clearTimeout(statusTimer);
      try {
        await navigator.clipboard.writeText(button.dataset.address);
        fallback?.remove();
        status.classList.add('copy-success');
        status.textContent = '地址已複製';
        statusTimer = setTimeout(() => {
          status.textContent = '';
          status.classList.remove('copy-success');
        }, 1000);
      } catch {
        status.classList.remove('copy-success');
        if (!fallback) {
          fallback = document.createElement('textarea');
          fallback.value = button.dataset.address;
          fallback.readOnly = true;
          fallback.setAttribute('aria-label', '手動複製地址');
          status.after(fallback);
        }
        status.textContent = '請手動複製';
        fallback.focus();
        fallback.select();
      }
    });
  }
  document.querySelectorAll('.copy-address').forEach(copyAddress);

  document.querySelectorAll('.meal-section:has(.meal-controls)').forEach(group => {
    const grid = group.querySelector('.meal-grid');
    const counter = group.querySelector('[data-meal-count]');
    const buttons = [...group.querySelectorAll('[data-meal-shift]')];
    const cards = [...grid.children];
    const reducedMotion = matchMedia('(prefers-reduced-motion: reduce)');
    const narrow = matchMedia('(max-width: 600px)');
    let current = 0;
    function update() {
      current = Math.min(cards.length - 1, Math.round(grid.scrollLeft / (grid.clientWidth || 1)));
      counter.textContent = (current + 1) + ' / ' + cards.length;
      buttons[0].disabled = current === 0;
      buttons[1].disabled = current === cards.length - 1;
    }
    grid.addEventListener('scroll', update, {passive: true});
    narrow.addEventListener('change', () => {
      grid.scrollLeft = 0;
      update();
    });
    buttons.forEach(button => button.addEventListener('click', () => {
      grid.scrollTo({
        left: (current + Number(button.dataset.mealShift)) * grid.clientWidth,
        behavior: reducedMotion.matches ? 'instant' : 'smooth'
      });
    }));
    update();
  });

  const leafletBase = 'https://unpkg.com/leaflet@1.9.4/dist/leaflet';
  let leaflet;
  function loadAsset(tag, attributes) {
    return new Promise((resolve, reject) => {
      const node = Object.assign(document.createElement(tag), attributes);
      const timeout = setTimeout(fail, 8000);
      function fail() {
        clearTimeout(timeout);
        node.remove();
        reject(new Error('地圖元件載入失敗'));
      }
      node.onload = () => { clearTimeout(timeout); resolve(node); };
      node.onerror = fail;
      document.head.append(node);
    });
  }

  function loadLeaflet() {
    if (!leaflet) {
      leaflet = Promise.allSettled([
        loadAsset('link', {rel: 'stylesheet', href: leafletBase + '.css'}),
        loadAsset('script', {src: leafletBase + '.js'})
      ]).then(results => {
        if (results.some(result => result.status === 'rejected') || !window.L) {
          results.forEach(result => result.value?.remove());
          throw new Error('地圖元件載入失敗');
        }
      }).catch(error => {
        leaflet = null;
        throw error;
      });
    }
    return leaflet;
  }

  const colors = {food: '#ffb078', shop: 'var(--shop)', spot: '#7cdbbf', other: '#a2adba'};
  function drawMap(container, places, status, missing) {
    const map = L.map(container, {scrollWheelZoom: false});
    const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 19,
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
    });
    let loaded = false;
    let failed = false;
    tiles.on('tileload', () => { loaded = true; });
    tiles.on('tileerror', () => { failed = true; });
    tiles.on('load', () => {
      if (!loaded && failed) status.textContent = ['底圖載入失敗，仍可點標記或使用活動導航。', missing].filter(Boolean).join(' ');
    });

    const groups = new Map();
    let path = [];
    function drawPath() {
      if (path.length > 1) {
        L.polyline(path, {color: '#49704c', weight: 4, dashArray: '7 8'}).addTo(map);
      }
      path = [];
    }
    for (const point of places) {
      if (!point.position) {
        if (!point.alternative) drawPath();
        continue;
      }
      if (!point.alternative) path.push(point.position);
      const group = groups.get(point.key) || [];
      group.push(point);
      groups.set(point.key, group);
    }
    drawPath();

    for (const group of groups.values()) {
      const point = group[0];
      const house = point.kind === 'stay';
      const labels = group.map(place => place.label).filter(Boolean).join('、');
      const pin = document.createElement('span');
      pin.className = 'route-map-pin';
      pin.style.setProperty('--pin', colors[point.kind] || colors.other);
      pin.textContent = house ? '⌂' : labels || '出發';
      const popup = document.createElement('div');
      const title = document.createElement('strong');
      title.textContent = (labels ? labels + ' · ' : '') + point.name;
      popup.append(title);
      if (point.alternative && point.kind === 'food') {
        const note = document.createElement('p');
        note.textContent = '備選餐廳';
        popup.append(note);
      }
      if (point.url) {
        const link = document.createElement('a');
        link.href = point.url;
        link.target = '_blank';
        link.rel = 'noopener noreferrer';
        link.textContent = '開啟導航';
        popup.append(document.createElement('br'), link);
      }
      const marker = L.divIcon({className: 'route-map-icon', html: pin, iconSize: [44, 44], iconAnchor: [22, 22]});
      L.marker(point.position, {icon: marker, title: point.name, alt: point.name}).addTo(map).bindPopup(popup);
    }
    map.fitBounds([...groups.values()].map(group => group[0].position), {padding: [24, 24], maxZoom: 15});
    tiles.addTo(map);
    return map;
  }

  const overviewMap = document.getElementById('overview-map');
  if (overviewMap && data.overviewMap?.length) {
    const status = overviewMap.parentElement.querySelector('.map-status');
    const button = overviewMap.parentElement.querySelector('[data-overview-map-retry]');
    const scopeButtons = [...overviewMap.parentElement.querySelectorAll('[data-map-scope]')];
    const areaList = overviewMap.parentElement.querySelector('.overview-area-list');
    let areaMarkers = [];
    let arrangeAreas = () => {};
    let mapScope = 'city';
    function setMapScope(scope) {
      mapScope = scope;
      scopeButtons.forEach(control => control.setAttribute('aria-pressed', String(control.dataset.mapScope === scope)));
      const map = maps.get('overview');
      if (map) map.fitBounds(data.overviewMap.filter(point => scope === 'all' || !point.regional).map(point => point.position), {padding: [40, 40], maxZoom: 13});
    }
    scopeButtons.forEach(control => control.addEventListener('click', () => setMapScope(control.dataset.mapScope)));
    async function loadOverviewMap() {
      if (maps.has('overview') || button.disabled) return;
      button.disabled = true;
      overviewMap.hidden = false;
      status.textContent = '地圖載入中…';
      try {
        await loadLeaflet();
        if (active !== 'overview') { overviewMap.hidden = true; status.textContent = ''; return; }
        const map = L.map(overviewMap, {scrollWheelZoom: false});
        const tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
          maxZoom: 19, attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
        });
        let loaded = false;
        tiles.on('tileload', () => { loaded = true; status.textContent = ''; });
        tiles.on('load', () => {
          if (!loaded) { status.textContent = '底圖載入失敗，請重試。'; button.hidden = false; map.remove(); maps.delete('overview'); overviewMap.hidden = true; }
        });
        areaList.replaceChildren();
        areaMarkers = [];
        data.overviewMap.forEach((point, index) => {
          const markerBody = document.createElement('div');
          markerBody.className = 'overview-area-marker';
          const line = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
          line.classList.add('overview-area-line');
          const segment = document.createElementNS('http://www.w3.org/2000/svg', 'line');
          segment.setAttribute('stroke', '#174d32');
          segment.setAttribute('stroke-width', '1.5');
          line.append(segment);
          const label = document.createElement('span');
          label.className = 'overview-area-label';
          label.textContent = point.name;
          markerBody.append(line, label);
          const popup = document.createElement('span');
          popup.textContent = `${point.name}：以${point.reference}作為參考點`;
          const marker = L.marker(point.position, {icon: L.divIcon({className: 'route-map-icon', html: markerBody, iconSize: [1, 1], iconAnchor: [0, 0]}), title: point.name, alt: point.name}).addTo(map).bindPopup(popup);
          areaMarkers.push(marker);
          const control = document.createElement('button');
          control.type = 'button';
          control.textContent = point.name;
          control.addEventListener('click', () => {
            if (point.regional && mapScope !== 'all') setMapScope('all');
            map.setView(point.position, Math.max(map.getZoom(), 12));
            areaMarkers[index].openPopup();
            overviewMap.scrollIntoView({block: 'center'});
          });
          areaList.append(control);
        });
        arrangeAreas = () => {
          const occupied = [];
          const width = overviewMap.clientWidth, height = overviewMap.clientHeight;
          data.overviewMap.forEach((point, index) => {
            const marker = areaMarkers[index], el = marker.getElement();
            if (!el) return;
            const label = el.querySelector('.overview-area-label');
            const segment = el.querySelector('line');
            const p = map.latLngToContainerPoint(point.position);
            const visible = p.x >= 0 && p.x <= width && p.y >= 0 && p.y <= height;
            el.style.visibility = visible ? '' : 'hidden';
            if (!visible) return;
            const w = label.offsetWidth, h = label.offsetHeight;
            let best = null;
            for (let radius = 0; radius <= 220; radius += 12) {
              for (let dy = -radius; dy <= radius; dy += 12) {
                for (const dx of radius ? [-radius, radius] : [0]) {
                  const x = Math.max(3, Math.min(width - w - 3, p.x - w / 2 + dx));
                  const y = Math.max(3, Math.min(height - h - 3, p.y - h - 5 + dy));
                  if (occupied.some(r => x < r.x + r.w + 2 && x + w + 2 > r.x && y < r.y + r.h + 2 && y + h + 2 > r.y)) continue;
                  const distance = Math.hypot(x + w / 2 - p.x, y + h / 2 - p.y);
                  if (!best || distance < best.distance) best = {x, y, w, h, distance};
                }
              }
              if (best) break;
            }
            if (!best) best = {x: Math.max(3, Math.min(width - w - 3, p.x - w / 2)), y: Math.max(3, Math.min(height - h - 3, p.y - h - 5)), w, h};
            occupied.push(best);
            const dx = best.x - p.x, dy = best.y - p.y;
            label.style.transform = `translate(${dx}px, ${dy}px)`;
            segment.setAttribute('x2', String(dx + w / 2));
            segment.setAttribute('y2', String(dy + h / 2));
          });
        };
        map.on('moveend zoomend resize', arrangeAreas);
        maps.set('overview', map);
        setMapScope(mapScope);
        tiles.addTo(map);
        requestAnimationFrame(arrangeAreas);
        button.hidden = true;
      } catch {
        status.textContent = '地圖載入失敗，請重試。';
        button.hidden = false;
        overviewMap.hidden = true;
      } finally { button.disabled = false; }
    }
    mapLoaders.set('overview', loadOverviewMap);
    button.addEventListener('click', loadOverviewMap);
  }

  document.querySelectorAll('[data-map-day]').forEach(button => {
    const id = button.dataset.mapDay;
    const status = button.parentElement.querySelector('.map-status');
    const container = document.getElementById(button.getAttribute('aria-controls'));
    const places = data.maps[id];
    const omitted = [...new Set(places.filter(place => !place.position).map(place => place.name))];
    const missing = omitted.length ? '位置未核實，未繪製 ' + omitted.join('、') + '。' : '';
    status.textContent = missing;
    if (!places.some(place => place.position)) return;

    async function loadMap() {
      if (maps.has(id) || button.disabled) return;
      button.disabled = true;
      container.hidden = false;
      status.textContent = '地圖載入中…';
      try {
        await loadLeaflet();
        if (active !== id) {
          container.hidden = true;
          status.textContent = missing;
          return;
        }
        const map = drawMap(container, places, status, missing);
        maps.set(id, map);
        status.textContent = missing;
        button.hidden = true;
      } catch {
        status.textContent = ['地圖載入失敗，可重試或使用活動導航。', missing].filter(Boolean).join(' ');
        container.hidden = true;
        button.hidden = false;
      } finally {
        button.disabled = false;
      }
    }

    mapLoaders.set(id, loadMap);
    button.addEventListener('click', loadMap);
  });
  open(defaultPanel());
})();
