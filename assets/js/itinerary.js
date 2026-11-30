(() => {
  const data = JSON.parse(document.getElementById('trip-data').textContent);
  const panels = new Map([...document.querySelectorAll('.panel')].map(panel => [panel.id, panel]));
  const tabs = [...document.querySelectorAll('.tab')];
  const picker = document.getElementById('day-picker');
  const controls = document.querySelector('.trip-controls');
  new ResizeObserver(() => {
    document.body.style.setProperty('--trip-controls-height', controls.offsetHeight + 12 + 'px');
  }).observe(controls);
  const storageKey = 'itinerary:' + location.pathname.replace(/index\.html$/, '').replace(/\/?$/, '/');
  let saved = {};
  try { saved = JSON.parse(sessionStorage.getItem(storageKey)) || {}; } catch {}
  const positions = new Map(Object.entries(saved.positions || {}));
  const maps = new Map();
  const mapLoaders = new Map();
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

  function persist() {
    try {
      sessionStorage.setItem(storageKey, JSON.stringify({
        active, positions: Object.fromEntries(positions)
      }));
    } catch {}
  }

  function open(panelId, stop) {
    if (!panels.has(panelId)) return;
    if (active && active !== panelId) positions.set(active, window.scrollY);
    const changed = active !== panelId;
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
    persist();
    if (changed) mapLoaders.get(panelId)?.();
    requestAnimationFrame(() => {
      if (active !== panelId) return;
      const target = stop && document.getElementById(stop);
      if (target) {
        target.tabIndex = -1;
        target.focus({preventScroll: true});
        target.scrollIntoView({block: 'start'});
      } else if (changed) {
        const y = positions.get(panelId);
        if (typeof y === 'number') window.scrollTo(0, y);
        else window.scrollTo(0, 0);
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
  document.querySelectorAll('.agenda a, .appointments a').forEach(link => {
    link.addEventListener('click', event => {
      event.preventDefault();
      open(active, link.hash.slice(1));
    });
  });
  window.addEventListener('pagehide', () => {
    positions.set(active, window.scrollY);
    persist();
  });

  function copyAddress(button) {
    const row = button.parentElement;
    const status = row.querySelector('.address-copy-status');
    button.addEventListener('click', async () => {
      let fallback = row.querySelector('textarea');
      try {
        await navigator.clipboard.writeText(button.dataset.address);
        fallback?.remove();
        status.textContent = '';
      } catch {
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

  const colors = {food: '#ffb078', shop: '#5aa7ff', spot: '#7cdbbf', other: '#a2adba'};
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
      if (point.alternative) {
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
  open(panels.has(saved.active) ? saved.active : defaultPanel());
})();
