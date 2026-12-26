"""Build all structured itineraries from the catalog and shared trip template."""
from datetime import date, datetime, timedelta
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re

from trip_components import Cards, RESERVATION_LABELS, TYPES, activity_start, departure_badge, disclosure, external, flight, notes, short_date
from trip_routes import RoutePlanner, clock

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / 'data/trips'
TEMPLATES = ROOT / 'templates'
NAV_PLACEHOLDER = '<!-- TRIP_NAV_START --><!-- TRIP_NAV_END -->'


def read_json(directory, filename):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*\.json', filename):
        raise ValueError(f'Invalid trip data filename: {filename}')
    return json.loads((directory / filename).read_text(encoding='utf-8'))


def template(filename):
    if not re.fullmatch(r'[a-z0-9][a-z0-9-]*\.html', filename):
        raise ValueError(f'Invalid template filename: {filename}')
    return (TEMPLATES / filename).read_text(encoding='utf-8-sig')


def asset_version():
    # A shared content version prevents browsers from mixing old CSS/JS with new pages.
    digest = sha256()
    for path in ('assets/css/navigation.css', 'assets/css/itinerary.css', 'assets/js/itinerary.js'):
        digest.update(path.encode('utf-8'))
        digest.update((ROOT / path).read_text(encoding='utf-8').encode('utf-8'))
    return digest.hexdigest()[:12]


def load(trip):
    data = read_json(DATA_DIR, trip['data'])
    if data.get('routingData'):
        regional = read_json(DATA_DIR, data['routingData'])
        for key in ('lines', 'stations', 'access'):
            data[key] = {**regional.get(key, {}), **data.get(key, {})}
        for key in ('routes', 'connections'):
            data[key] = regional.get(key, []) + data.get(key, [])
    if data.get('stationNavigationData'):
        data['stationNavigation'] = read_json(DATA_DIR, data['stationNavigationData'])
    return data


def validate(trip, data):
    start, end = date.fromisoformat(trip['startDate']), date.fromisoformat(trip['endDate'])
    expected = [(start + timedelta(days=offset)).isoformat() for offset in range((end - start).days + 1)]
    if [day['date'] for day in data['days']] != expected:
        raise ValueError(f'{trip["id"]}: days must match the catalog in date order')
    if not re.fullmatch(r'[A-Za-z_+-]+(?:/[A-Za-z0-9_+-]+)*', data['timezone']):
        raise ValueError(f'{trip["id"]}: invalid timezone')
    places = data['places']
    for key, place in places.items():
        if not re.fullmatch(r'[a-z0-9_-]+', key) or place['kind'] not in TYPES or not place['name'].strip():
            raise ValueError(f'Invalid place: {key}')
        if 'cuisine' in place and (place['kind'] != 'food' or not isinstance(place['cuisine'], str)
                                   or not place['cuisine'].strip()):
            raise ValueError(f'Invalid restaurant cuisine: {key}')
    stations, lines = data.get('stations', {}), data.get('lines', {})
    for key, station in stations.items():
        if station['line'] not in lines:
            raise ValueError(f'Unknown line for station {key}')
    for key, line in lines.items():
        if not re.fullmatch(r'#[a-fA-F0-9]{6}', line['color']):
            raise ValueError(f'Invalid line color: {key}')

    for route_key, profiles in data.get('stationNavigation', {}).items():
        endpoints = route_key.split('|')
        if len(endpoints) != 2 or any(key not in places for key in endpoints) or not isinstance(profiles, dict):
            raise ValueError(f'Invalid station navigation route: {route_key}')
        for segment, profile in profiles.items():
            pair = segment.split('|')
            if (len(pair) != 2 or any(key not in stations for key in pair)
                    or not isinstance(profile, dict)
                    or any(not isinstance(profile.get(key), str) or not profile[key].strip()
                           for key in ('board', 'car', 'alight'))
                    or not isinstance(profile.get('sources'), dict) or not profile['sources']
                    or any(not isinstance(url, str) or not url.startswith('https://')
                           for url in profile['sources'].values())):
                raise ValueError(f'Invalid station navigation: {route_key} / {segment}')
            date.fromisoformat(profile['checked'])

    def validate_leg(leg):
        for key in ('fromStation', 'toStation'):
            if leg[key] not in stations or ('line' in leg and stations[leg[key]]['line'] != leg['line']):
                raise ValueError(f'Invalid station or line for {leg[key]}: {leg}')
        if type(leg['minutes']) is not int or leg['minutes'] <= 0:
            raise ValueError(f'Invalid minutes: {leg}')

    def validate_access(data, destination):
        if data and (not data.get('source') or not any(data.get(key) for key in ('exit', 'elevator', 'escalator'))):
            raise ValueError(f'Arrival access needs a verified instruction and source: {destination}')

    def validate_route(route, destination):
        if any(not re.fullmatch(r'[a-z0-9_-]+', key) for key in (route['from'], destination)):
            raise ValueError(f'Invalid endpoints: {route["from"]} -> {destination}')
        legs = route.get('legs', [])
        for leg in legs:
            validate_leg(leg)
        validate_access(route.get('arrivalAccess'), destination)
        riding = sum(leg['minutes'] for leg in legs)
        if type(route['total']) is not int or route['total'] <= 0 or riding > route['total']:
            raise ValueError(f'Invalid route duration: {route["from"]} -> {destination}')
        if 'walkMinutes' in route:
            walking = route['walkMinutes']
            waiting = sum(leg.get('wait', 0) for leg in legs)
            if type(walking) is not int or not 0 <= walking <= route['total'] - riding - waiting:
                raise ValueError(f'Invalid walking duration: {route["from"]} -> {destination}')

    for route in data.get('routes', []):
        validate_route(route, route['to'])
    for edge in data.get('connections', []):
        validate_leg(edge)
        if 'line' in edge and (type(edge.get('wait')) is not int or edge['wait'] < 0):
            raise ValueError(f'Invalid service wait time: {edge}')
        if 'line' not in edge and (not edge.get('walk') or edge.get('wait')):
            raise ValueError(f'Transfer missing directions: {edge}')
    for entries in data.get('access', {}).values():
        for entry in entries:
            if entry['station'] not in stations or any(type(entry[key]) is not int or entry[key] <= 0 for key in ('in', 'out') if key in entry):
                raise ValueError(f'Invalid station access: {entry}')
            validate_access(entry.get('arrivalAccess'), entry['station'])
    for stay in data.get('stays', []):
        if places[stay['place']]['kind'] != 'stay' or date.fromisoformat(stay['checkIn']) >= date.fromisoformat(stay['checkOut']):
            raise ValueError(f'Invalid stay: {stay["place"]}')
        if any(stay.get(key) is not None and clock(stay[key]) is None for key in ('checkInTime', 'checkOutTime')):
            raise ValueError(f'Invalid stay time: {stay["place"]}')
    for segment in data.get('flights', []):
        departure = datetime.fromisoformat(segment['departure']['at'])
        arrival = datetime.fromisoformat(segment['arrival']['at'])
        if departure.utcoffset() is None or arrival.utcoffset() is None or departure >= arrival:
            raise ValueError(f'Invalid flight dates or offsets: {segment["number"]}')
    for day in data['days']:
        if day.get('origin') and day['origin'] not in places:
            raise ValueError(f'Unknown origin: {day["origin"]}')
        for item in day['items']:
            place = places[item['place']]
            if place['kind'] == 'food' and not re.fullmatch(
                r'(早餐|早午餐|午餐|晚餐|點心)(?:｜\S.*)?', item.get('mealLabel') or '',
            ):
                raise ValueError(f'Missing or invalid meal label: {day["date"]} {item["place"]}')
            for alternative in item.get('alternatives', []):
                if alternative == item['place'] or places[alternative]['kind'] != 'food' or place['kind'] != 'food':
                    raise ValueError(f'Invalid restaurant candidate: {alternative}')
            if 'reservation' in item:
                reservation = item['reservation']
                if (place['kind'] != 'food' or not isinstance(reservation, dict)
                        or reservation.get('status') not in RESERVATION_LABELS):
                    raise ValueError(f'Invalid restaurant reservation: {item["place"]}')
                party = reservation.get('partySize')
                if party is not None and (type(party) is not int or party < 1):
                    raise ValueError(f'Invalid reservation party size: {item["place"]}')
            transport = item.get('transport')
            if transport:
                if transport['from'] not in places:
                    raise ValueError(f'Unknown transport origin: {transport["from"]}')
                validate_route(transport, item['place'])
            departure = item.get('departure')
            if departure and (departure['from'] not in places or clock(departure['at']) is None):
                raise ValueError(f'Invalid departure: {item["place"]}')
            if 'arrivalBuffer' in item and (type(item['arrivalBuffer']) is not int or item['arrivalBuffer'] < 0):
                raise ValueError(f'Invalid arrival buffer: {item["place"]}')


def panel_id(day):
    return f'day-{day}'


def source_links(records):
    links = {}
    for record in records:
        if record.get('source'):
            links.setdefault(record['source'], record.get('name') or record.get('label') or '查證連結')
        for label, url in record.get('sources', {}).items():
            if url:
                links.setdefault(url, label)
    return links


def render_sources(groups, heading='查證資料'):
    seen = set()
    sections = []
    for title, sources in groups:
        links = []
        for url, label in sources.items():
            if url and url not in seen:
                seen.add(url)
                links.append(f'<li>{external(url, label, "source-link")}</li>')
        if links:
            sections.append(f'<section><h3>{title}</h3><ul>{"".join(links)}</ul></section>')
    if not sections:
        return ''
    return (f'<details class="trip-sources"><summary>{heading}</summary>'
            f'<div class="source-groups">{"".join(sections)}</div></details>')


def render_day(day, data, cards, planner, flights, stays):
    day_date = date.fromisoformat(day['date'])
    panel = panel_id(day['date'])
    previous = day.get('origin')
    previous_end = day.get('ready')
    before_optional = None
    first_transport = None
    items, map_points, jumps, appointments = [], [], [], []
    transport_sources = {}
    map_id = f'map-{panel}'
    number = 0
    if previous:
        map_points.append((previous, '', False))
    for index, item in enumerate(day['items'], start=1):
        key = item['place']
        place = cards.places[key]
        kind = place['kind']
        anchor = f'{panel}-stop-{index}'
        if kind != 'stay':
            number += 1
        label = '' if kind == 'stay' else str(number)
        title = item.get('operation') or place['name']
        start = item.get('start')
        when = f'<time>{escape(start)}</time>' if clock(start) is not None else f'<span class="agenda-time">{escape(start or "待安排")}</span>'
        jumps.append(f'<li><a href="#{anchor}">{when}<span>{escape(title)}</span></a></li>')
        appointment = item.get('appointment')
        if not appointment and item.get('reservation', {}).get('status') == 'confirmed':
            appointment = {'label': f'{title}・{RESERVATION_LABELS["confirmed"]}'}
        if appointment:
            time = appointment.get('time', start)
            appointment_label = appointment.get('label', title)
            html = f'<span>{escape(time)}</span>' if time else ''
            appointments.append(f'<li><a href="#{anchor}">{html}<strong>{escape(appointment_label)}</strong></a></li>')
        route_html = ''
        luggage = item.get('luggage', False)
        optional = item.get('optional', False)
        if previous != key and (previous or day.get('originRequired')):
            route = planner.resolve(previous, item, day_date, previous_end, luggage)
            if first_transport is None and previous == day.get('origin'):
                first_transport = (route.get('depart'), previous, title, anchor)
            via_optional = before_optional is not None and not optional
            context = '有選逛' if via_optional else ''
            route_html = cards.transport(previous, key, route, transport_sources, context=context)
            if via_optional:
                main_origin, main_end = before_optional
                fallback = planner.resolve(main_origin, item, day_date, main_end, luggage)
                route_html += cards.transport(main_origin, key, fallback, transport_sources, context='略過選逛')
        if kind == 'food':
            candidates = [key, *item.get('alternatives', [])]
            count = len(candidates)
            controls = ''
            if count > 1:
                controls = f'''
                  <div class="meal-controls">
                    <button type="button" data-meal-shift="-1" aria-label="上一間餐廳">← 上一間</button>
                    <span aria-live="polite" data-meal-count>1 / {count}</span>
                    <button type="button" data-meal-shift="1" aria-label="下一間餐廳">下一間 →</button>
                  </div>'''
            heading = f'{activity_start(item)} <span>{escape(item["mealLabel"])}</span>{departure_badge(item, has_next=index < len(day["items"]))}'
            grid = ''.join(cards.activity(candidate, item, label if not offset else f'{label}-{offset}',
                                          day_date, anchor, candidate=offset)
                           for offset, candidate in enumerate(candidates))
            items.append(f'''
              <section id="{anchor}" class="meal-section itinerary-stop" data-kind="food">
                <h3 class="meal-heading">{heading}</h3>{notes(item.get('highlights'), 'reservation-highlights')}{controls}
                <div class="meal-grid{' single-meal' if count == 1 else ''}">{grid}</div>
                {route_html}
              </section>''')
            map_points.append((key, label, optional))
            map_points.extend((candidate, f'{label}-{offset}', True) for offset, candidate in enumerate(candidates[1:], start=1))
        else:
            items.append(cards.activity(key, item, label, day_date, anchor, route=route_html, has_next=index < len(day['items'])))
            map_points.append((key, label, optional))
        before_optional = (before_optional or (previous, previous_end)) if optional else None
        previous, previous_end = key, item.get('end')
    unplaced = [
        f'<li>{cards.place_title(cards.places[item["place"]])} · {escape(item["reason"])}</li>'
        for item in day.get('unplaced', [])
    ]
    unplaced_html = (f'<section class="card"><h3>日期待安排</h3><ul class="note-list">{"".join(unplaced)}</ul></section>'
                     if unplaced else '')
    day_flights, day_stays = [], []
    if day['date'] not in (data['days'][0]['date'], data['days'][-1]['date']):
        day_flights = [segment for segment in flights if day['date'] in (
            segment['departure']['at'][:10], segment['arrival']['at'][:10])]
        day_stays = [booking for booking in stays if day['date'] in (booking['checkIn'], booking['checkOut'])
                     or (day.get('showStays') and booking['checkIn'] < day['date'] < booking['checkOut'])]
    day_stay_html = ''.join(cards.stay(booking) for booking in day_stays)
    day_flight_cards = ''.join(flight(segment) for segment in day_flights)
    flight_html = f'<div class="overview-flights">{day_flight_cards}</div>' if day_flight_cards else ''
    departure_html = ''
    if day.get('showDepartureAtEnd'):
        departures = [segment for segment in flights if segment['departure']['at'][:10] == day['date']]
        for segment in departures:
            departure = datetime.fromisoformat(segment['departure']['at'])
            anchor = f'{panel}-departure-{segment["number"]}'
            label = f'{segment["number"]} 起飛'
            jumps.append(f'<li><a href="#{escape(anchor)}"><time>{departure:%H:%M}</time><span>{escape(label)}</span></a></li>')
            departure_html += (f'<div class="card" id="{escape(anchor)}"><strong>'
                               f'{departure:%H:%M} {escape(label)}</strong>'
                               f' · {escape(segment["departure"]["code"])}（機場當地時間）</div>')

    place_keys = [key for key, _, _ in map_points]
    place_keys.extend(booking['place'] for booking in day_stays)
    place_keys.extend(item['place'] for item in day.get('unplaced', []))
    if day.get('scheduleSource'):
        transport_sources.setdefault(day['scheduleSource'], '本日班次')
    sources = render_sources((
        ('地點與營業時間', source_links(cards.places[key] for key in dict.fromkeys(place_keys))),
        ('交通與出口', transport_sources),
        ('當日補充資料', source_links([day, *day_flights, *day_stays])),
    ), '本日查證資料')
    map_html = ''
    if map_points:
        map_html = f'''
          <section class="daily-map" aria-labelledby="map-title-{panel}">
            <h3 id="map-title-{panel}">本日路線地圖</h3>
            <p class="map-status" role="status"></p>
            <button class="btn map-load" type="button" data-map-day="{panel}" aria-controls="{map_id}" hidden>重試載入地圖</button>
            <div id="{map_id}" class="route-map" hidden></div>
            <div class="map-legend"><span>住宿</span><span>餐廳</span><span>購物</span><span>景點</span><span>一般地點</span></div>
            <p>虛線表示行程順序。{escape(data.get('mapChecked', ''))}</p>
          </section>'''
    shortcuts = ''.join(jumps)
    if map_html:
        shortcuts += f'<li><a href="#map-title-{panel}">本日路線地圖 ↓</a></li>'
    agenda = f'<details class="agenda"><summary>本日行程速覽</summary><ol>{shortcuts}</ol></details>' if shortcuts else ''
    fixed = ('<section class="appointments"><h3>本日固定安排</h3><ul>'
             + ''.join(appointments) + '</ul></section>') if appointments else ''
    start_card = day_start_card(day, data['days'][0]['date'], cards, flights, first_transport)
    return f'''
      <section class="panel" id="{panel}" data-date="{day['date']}" hidden>
        <div class="dayhead"><h2>{escape(day['title'])}</h2></div>
        {start_card}{fixed}{flight_html}{day_stay_html}{agenda}
        <div class="itinerary-list">{"".join(items) or '<p>行程待安排</p>'}{departure_html}{unplaced_html}</div>
        {notes(day.get('notices'), 'note-list')}{map_html}{sources}
      </section>''', map_points


def day_start_card(day, first_date, cards, flights, first_transport):
    depart, origin, destination, anchor = first_transport or (None, None, None, None)
    departure = f'<time datetime="{escape(depart)}">{escape(depart)}</time>' if depart else '<strong>時間待安排</strong>'
    route = ''
    if origin and destination:
        start = escape(cards.places[origin]['name'])
        route = f'<a href="#{escape(anchor)}">{start} → {escape(destination)}</a>'
    flight_note = ''
    if day['date'] == first_date:
        outbound = next((segment for segment in flights if segment['departure']['at'][:10] == first_date), None)
        if outbound:
            endpoint = outbound['departure']
            at = datetime.fromisoformat(endpoint['at'])
            flight_note = (f'<p class="day-start-flight"><time datetime="{escape(endpoint["at"])}">{at:%H:%M}</time> '
                           f'{escape(endpoint["code"])} 起飛（機場當地時間）</p>')
    return f'''
        <section class="card day-start">
          <h3>本日預計出發</h3>
          {notes(day.get('beforeDeparture'), 'day-start-notes')}{flight_note}
          <div class="day-start-route">{departure}{route}</div>
        </section>'''


def map_payload(data, cards, points):
    coords = data.get('mapPoints', {})
    if data.get('coordinates'):
        coords = {**read_json(DATA_DIR, data['coordinates'])['points'], **coords}
    result = {}
    for day, entries in points.items():
        result[day] = []
        for key, label, alternative in entries:
            place = cards.places[key]
            coord = coords.get(key, {})
            lat, lon = coord.get('lat'), coord.get('lon')
            position = None
            if (not coord.get('missing') and type(lat) in (int, float) and type(lon) in (int, float)
                    and -90 <= lat <= 90 and -180 <= lon <= 180):
                position = [lat, lon]
            result[day].append(dict(key=key, label=label, alternative=alternative, name=place['name'],
                                    kind=place['kind'], url=cards.place_url(place), position=position))
    overview_map = data.get('overviewMap', {})
    overview_points = []
    for entry in overview_map.get('points', []):
        coord = coords.get(entry['point'], {})
        lat, lon = coord.get('lat'), coord.get('lon')
        if type(lat) not in (int, float) or type(lon) not in (int, float) or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            raise ValueError(f'Overview map point missing coordinates: {entry["point"]}')
        overview_points.append(dict(name=entry['name'], reference=entry['reference'], position=[lat, lon], labelOffset=entry.get('labelOffset', 0), labelY=entry.get('labelY', 0), regional=entry.get('regional', False)))
    return json.dumps(dict(timezone=data['timezone'], maps=result, overviewMap=overview_points), ensure_ascii=False).replace('<', r'\u003c')


def overview(data, cards, flights, stays):
    flight_html = ''.join(flight(segment) for segment in flights) or '<p>航班資料未提供</p>'
    stay_html = ''.join(cards.stay(booking, full_address=True) for booking in stays) or '<p>住宿資料未提供</p>'
    summaries, reservation_rows = [], []
    for day in data['days']:
        when = date.fromisoformat(day['date'])
        panel = panel_id(day['date'])
        highlights, activities, operations = [], [], []
        for index, item in enumerate(day['items'], start=1):
            place = cards.places[item['place']]
            name = place['name']
            start = item.get('start') or ''
            status = item.get('reservation', {}).get('status')
            appointment = item.get('appointment')
            if status in ('confirmed', 'pending'):
                reservation_rows.append(f'''
                  <li><button type="button" data-open-day="{panel}" data-stop="{panel}-stop-{index}" data-reservation="{status}">
                    <span class="reservation-time">{when:%m/%d} {escape(start)}</span><strong>{escape(name)}</strong>
                    <span class="reservation-badge">{RESERVATION_LABELS[status]}</span></button></li>''')
            if appointment:
                highlights.append(' '.join(filter(None, (appointment.get('time', start), appointment.get('label') or name))))
            elif status == 'confirmed':
                highlights.append(' '.join(filter(None, (start, name))))
            elif item.get('operation'):
                operations.append(item['operation'])
            elif place['kind'] != 'stay':
                activities.append(name)
        summary = day.get('summary') or '、'.join(list(dict.fromkeys(highlights or activities or operations))[:2])
        descriptions = f'<small>{escape(summary)}</small>' if summary else ''
        summaries.append(f'''
          <button type="button" data-open-day="{panel}">
            <time datetime="{when}">{when:%m/%d}</time>
            <span class="summary-day-content"><strong>{escape(day['title'])}</strong>{descriptions}</span>
            <span class="summary-arrow" aria-hidden="true">→</span>
          </button>''')
    notices = notes(data.get('notices'), 'note-list')
    reservations = f'<ul class="overview-reservations">{"".join(reservation_rows)}</ul>' if reservation_rows else ''
    reminders = disclosure('行前提醒', notices) if notices else ''
    conditions = (f'<div class="card overview-notices">{reservations}{reminders}</div>'
                  if reservations or reminders else '<p>目前沒有補充事項。</p>')
    extras = template(data['extras']) if data.get('extras') else ''
    overview_map = data.get('overviewMap')
    map_html = ''
    if overview_map and overview_map.get('points'):
        coords = read_json(DATA_DIR, data['coordinates'])['points'] if data.get('coordinates') else {}
        coords = {**coords, **data.get('mapPoints', {})}
        map_sources = {}
        for entry in overview_map['points']:
            coord = coords.get(entry['point'], {})
            source = coord.get('source_url') or coord.get('source')
            if not source and coord.get('osm_id') and coord.get('osm_type') in ('node', 'way', 'relation'):
                source = f'https://www.openstreetmap.org/{coord["osm_type"]}/{coord["osm_id"]}'
            if source:
                map_sources[source] = f'{entry["name"]}・{entry["reference"]}'
        map_source_html = render_sources((('地區參考點', map_sources),), '位置圖查證資料')
        map_html = f'''
        <h2 class="section-title">{escape(overview_map['title'])}</h2>
        <section class="card overview-map" aria-label="{escape(overview_map['title'])}">
          <p>標籤顯示行程地區，連線指向車站或地標；點選下方地區可放大查看。</p>
          <div class="overview-map-controls" role="group" aria-label="地圖範圍"><button class="btn" type="button" data-map-scope="city" aria-pressed="true">東京市區</button><button class="btn" type="button" data-map-scope="all" aria-pressed="false">包含橫濱・河口湖・成田</button></div>
          <p class="map-status" role="status"></p>
          <button class="btn map-load" type="button" data-overview-map-retry hidden>重試載入地圖</button>
          <div id="overview-map" class="route-map" hidden></div>
          <div class="overview-area-list" aria-label="地區列表"></div>
          <p>底圖：<a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noopener noreferrer">OpenStreetMap</a>。</p>{map_source_html}
        </section>'''
    lodging_places = [cards.places[booking['place']] for booking in stays]
    sources = render_sources((
        ('航班與住宿', source_links([*flights, *stays, *lodging_places])),
        ('旅程補充資料', source_links([data])),
    ))
    return f'''
      <section class="panel active" id="overview">
        <div class="overview-section-heading"><h2 class="section-title">往返航班</h2>{'<span>機場當地時間</span>' if flights else ''}</div>
        <div class="overview-flights">{flight_html}</div>
        <h2 class="section-title">住宿</h2>{stay_html}
        <h2 class="section-title">每日摘要</h2><div class="day-summary">{"".join(summaries)}</div>
        {map_html}<h2 class="section-title">注意事項</h2>{conditions}{extras}{sources}
      </section>'''


def restaurant_overview(data, cards):
    days = []
    for day in data['days']:
        when = date.fromisoformat(day['date'])
        panel = panel_id(day['date'])
        meals = []
        for index, item in enumerate(day['items'], start=1):
            key = item['place']
            place = cards.places[key]
            if place['kind'] != 'food':
                continue
            meal = item['mealLabel'].partition('｜')[0]
            start = item.get('start') or '時間待安排'
            reservation = item.get('reservation', {})
            status = reservation.get('status')
            badge = (f'<span class="reservation-badge">{RESERVATION_LABELS[status]}</span>'
                     if status else '')
            course = reservation.get('course')
            recommendation = place.get('recommend')
            if isinstance(recommendation, list):
                recommendation = '、'.join(recommendation)
            dish = course or recommendation
            dish_label = '已選' if course else '推薦'
            dish_html = (f'<span class="restaurant-dish">{dish_label}｜{escape(dish)}</span>'
                         if dish else '')
            alternatives = item.get('alternatives', [])
            choices = []
            for candidate, place_id in enumerate([key, *alternatives]):
                restaurant = cards.places[place_id]
                cuisine = restaurant.get('cuisine')
                cuisine_html = f'<span class="restaurant-cuisine">・{escape(cuisine)}</span>' if cuisine else ''
                label = f'備選 {candidate}' if candidate else '主選'
                role = f'<small class="restaurant-role">{label}</small>' if alternatives else ''
                details = '' if candidate else dish_html
                reservation_badge = '' if candidate else badge
                choice_status = '' if candidate else (status or '')
                choices.append(f'''
                  <li><button type="button" data-open-day="{panel}" data-stop="{panel}-stop-{index}-meal-{candidate}"
                              data-reservation="{choice_status}">
                    <span class="restaurant-details">
                      <span class="restaurant-name">{role}<span><strong>{escape(restaurant['name'])}</strong>{cuisine_html}</span>{reservation_badge}</span>
                      {details}
                    </span>
                    <span class="restaurant-arrow" aria-hidden="true">›</span>
                  </button></li>''')
            meals.append(f'''
              <li class="restaurant-meal">
                <span class="restaurant-time"><b>{escape(meal)}</b><span>{escape(start)}</span></span>
                <ol class="restaurant-choices">{"".join(choices)}</ol>
              </li>''')
        rows = (f'<ul class="restaurant-list">{"".join(meals)}</ul>' if meals
                else '<p class="restaurant-empty">本日無用餐安排資料</p>')
        days.append(f'''
          <section class="restaurant-day">
            <h3><time datetime="{when}">{short_date(when)}</time><span>{escape(day['title'])}</span></h3>
            {rows}
          </section>''')
    return f'''
      <section class="panel" id="restaurants" hidden>
        <h2 class="section-title">餐廳</h2>
        {"".join(days)}
      </section>'''


def required_places(data, cards):
    schedule = {}
    for day in data['days']:
        for index, item in enumerate(day['items'], start=1):
            schedule.setdefault(item['place'], []).append((day['date'], index))
    items, places = [], []
    for key, place in cards.places.items():
        if not place.get('required'):
            continue
        places.append(place)
        date_links = ''.join(f'<button type="button" class="btn" data-open-day="{panel_id(when)}" '
                             f'data-stop="{panel_id(when)}-stop-{index}">{short_date(date.fromisoformat(when))}</button>'
                             for when, index in schedule.get(key, [])) or '<span>尚未排入日程</span>'
        toggle, place_info = cards.place_info(place, f'places-{key}-info')
        items.append(f'''
          <article class="card"><div class="place-heading"><div>
            <div class="place-title-row"><h3>{cards.place_title(place)}</h3>{toggle}</div>
            {cards.local_name(place)}</div>{cards.place_navigation(place)}</div>
            <div class="actions">{date_links}</div>
            {place_info}
          </article>''')
    sources = render_sources((('地點與營業時間', source_links(places)),))
    return ('<section class="panel" id="places" hidden><h2 class="section-title">指定地點</h2>'
            + (''.join(items) or '<p>目前沒有指定地點。</p>') + sources + '</section>')


def render_trip(trip):
    data = load(trip)
    validate(trip, data)
    cards = Cards(data, trip['country'])
    planner = RoutePlanner(data)
    flights, stays = data.get('flights', []), data.get('stays', [])
    rendered_days = []
    map_entries = {}
    required_keys = {key for key, place in cards.places.items() if place.get('required')}
    scheduled_keys = {item['place'] for day in data['days'] for item in day['items']}
    show_required_places = not (data.get('hideScheduledRequiredPlaces') and required_keys and required_keys <= scheduled_keys)
    tabs = [('overview', '總覽')]
    has_restaurants = any(cards.places[key]['kind'] == 'food' for key in scheduled_keys)
    if has_restaurants:
        tabs.append(('restaurants', '餐廳'))
    options = []
    for day in data['days']:
        key = panel_id(day['date'])
        when = date.fromisoformat(day['date'])
        title = escape(day['title'])
        tabs.append((key, short_date(when)))
        options.append(f'<option value="{key}">{when:%m/%d}｜{title}</option>')
        html, map_entries[key] = render_day(day, data, cards, planner, flights, stays)
        rendered_days.append(html)
    if show_required_places:
        tabs.append(('places', '指定地點'))
    tab_html = '\n'.join(f'<button class="tab" type="button" data-day="{key}" aria-controls="{key}" '
                         f'aria-pressed="{str(key == "overview").lower()}">{label}</button>' for key, label in tabs)
    date_range = f'{trip["startDate"].replace("-", "/")}–{trip["endDate"].replace("-", "/")}'
    title = escape(data.get('title', f'{trip["city"]} {len(data["days"])} 日行程'))
    checked = f'資料查核日 {escape(data["checked"])} · ' if data.get('checked') else ''
    footer = f'<p>{checked}時間依各地當地時間 · 交通時間為預估</p>'
    values = {
        'TITLE': title, 'DATES': date_range, 'NAV': NAV_PLACEHOLDER, 'TABS': tab_html, 'OPTIONS': '\n'.join(options),
        'ASSETVERSION': asset_version(),
        'OVERVIEW': overview(data, cards, flights, stays), 'DAYS': '\n'.join(rendered_days),
        'RESTAURANTS': restaurant_overview(data, cards) if has_restaurants else '',
        'PLACES': required_places(data, cards) if show_required_places else '', 'FOOTER': footer, 'PAYLOAD': map_payload(data, cards, map_entries),
    }
    html = re.sub(r'\{\{([A-Z]+)\}\}', lambda match: values[match[1]], template('trip.html'))
    return '\n'.join(line.rstrip() for line in html.splitlines()) + '\n'
