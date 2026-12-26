"""Cards shared by generated itinerary pages."""
from datetime import date, datetime
from html import escape as e
import re
from urllib.parse import quote, urlencode

from trip_routes import clock, time_label, transfers

TYPES = {'food': '餐廳', 'shop': '購物', 'spot': '景點', 'stay': '住宿', 'other': '一般活動'}
RESERVATION_LABELS = {'confirmed': '已預訂', 'pending': '等待回覆', 'unbooked': '未預訂'}
WEEKDAYS = '一二三四五六日'
ADDRESS_HALFWIDTH = str.maketrans({
    **{code: code - 0xFEE0 for code in range(0xFF01, 0xFF5F)},
    '　': ' ', '−': '-', '–': '-', '—': '-', '〜': '~',
})


def weekday(day):
    return WEEKDAYS[day.weekday()]


def short_date(day):
    return f'{day:%m/%d}（{weekday(day)}）'


def external(url, label, cls='btn'):
    return f'<a class="{cls}" href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(label)}</a>' if url else ''


def gmail_confirmation(query):
    if not query:
        return ''
    url = 'https://mail.google.com/mail/u/0/#search/' + quote(query, safe='')
    return external(url, '已核對・Gmail 確認信 ↗', 'btn gmail-confirmation')


def icon(name):
    paths = {
        'chevron': '<path d="m6 9 6 6 6-6"/>',
        'home': '<path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-8H9v8H4a1 1 0 0 1-1-1Z"/>',
        'route': '<circle cx="6" cy="5" r="2"/><circle cx="18" cy="19" r="2"/><path d="M6 7v8a4 4 0 0 0 4 4h6M18 17V9a4 4 0 0 0-4-4h-4"/>',
        'navigate': '<path d="m21 3-6.5 18-4-7.5L3 9.5 21 3ZM10.5 13.5 21 3"/>',
    }
    return ('<svg class="ui-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" '
            'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">' + paths[name] + '</svg>')


def notes(values, css=''):
    if isinstance(values, str):
        values = [values] if values else []
    if not values:
        return ''
    return f'<ul class="{css}">' + ''.join(f'<li>{e(value)}</li>' for value in values) + '</ul>'


def activity_start(item):
    start = item.get('start') or '時間待安排'
    return f'<time datetime="{e(start)}">{e(start)}</time>' if clock(start) is not None else e(start)


def departure_badge(item, *, has_next=True):
    end = item.get('end')
    if clock(end) is not None:
        return f'<span class="departure-badge">預計離開 <time datetime="{e(end)}">{e(end)}</time></span>'
    if end:
        return f'<span class="departure-badge flexible">離開：{e(end)}</span>'
    if has_next:
        return '<span class="departure-badge flexible">離開時間未定</span>'
    return ''


def disclosure(label, content):
    return (f'<details class="place-details"><summary><span>{e(label)}</span>{icon("chevron")}</summary>'
            f'<div class="detail-body">{content}</div></details>')


def reservation_disclosure(reservation, day, start):
    if not reservation:
        return ''
    status = reservation['status']
    badge = f'<span class="reservation-badge">{RESERVATION_LABELS[status]}</span>'
    attributes = f'class="meal-reservation" data-reservation="{status}"'
    if status == 'unbooked':
        return f'<p {attributes}>{badge}</p>'

    when = f'{short_date(day)} {start}' if start else short_date(day)
    party = reservation.get('partySize')
    fields = [
        ('預訂時段' if status == 'confirmed' else '申請時段', when),
        ('人數', f'{party} 位' if party else ''),
        ('管道', reservation.get('channel')),
        ('套餐', reservation.get('course')),
    ]
    rows = ''.join(f'<dt>{label}</dt><dd>{e(value)}</dd>' for label, value in fields if value)
    return f'''
        <details {attributes}>
          <summary>{badge}<span>預約詳情</span>{icon('chevron')}</summary>
          <dl>{rows}</dl>{notes(reservation.get('details'), 'note-list')}{gmail_confirmation(reservation.get('gmailSearch'))}
        </details>'''


class Cards:
    def __init__(self, data, country):
        self.places = data['places']
        self.stations = data.get('stations', {})
        self.lines = data.get('lines', {})
        self.navigation = data.get('stationNavigation', {})
        self.country = country
        self.language = data.get('localLanguage', {'japan': 'ja', 'korea': 'ko'}.get(country, 'und'))
        self.naver = data.get('navigation', 'naver' if country == 'korea' else 'google') == 'naver'

    def query(self, place):
        return ' '.join(filter(None, (place.get('mapName', place.get('local', place['name'])), place.get('address'))))

    def google_url(self, place, origin=None, search=False):
        if not self.query(place):
            return ''
        if search:
            return 'https://www.google.com/maps/search/?' + urlencode({'api': 1, 'query': self.query(place)})
        params = {'api': 1, 'destination': self.query(place)}
        if origin and self.query(origin):
            params['origin'] = self.query(origin)
        return 'https://www.google.com/maps/dir/?' + urlencode(params)

    def place_url(self, place, search=False):
        if place.get('navigation') is False:
            return ''
        if place.get('navigationUrl'):
            return place['navigationUrl']
        if self.naver:
            return 'https://map.naver.com/p/search/' + quote(self.query(place), safe='') if self.query(place) else ''
        return self.google_url(place, search=search)

    def place_title(self, place, title=None):
        title = title or place['name']
        url = self.place_url(place, search=True)
        return external(url, title, 'place-title-link') if url else e(title)

    def address(self, place, *, full=False):
        address = (place.get('address') or '').strip()
        if not full:
            address = address.translate(ADDRESS_HALFWIDTH).strip()
            if self.country == 'japan':
                address = re.sub(
                    r'^(?:〒\s*[0-9]{3}-[0-9]{4}(?![0-9-])|[0-9]{3}-[0-9]{4}(?=\s|$))\s*', '', address,
                )
            elif self.country == 'korea':
                address = re.sub(r'^(?:\([0-9]{5}\)|[0-9]{5}(?=\s|$))\s*|\s*\([0-9]{5}\)$', '', address)
        if not address:
            return '<p>地址待確認</p>' if full else ''
        address = e(address)
        return (f'<div class="info-row address-row"><span class="info-label">地址</span>'
                f'<button class="addr copy-address" type="button" data-address="{address}" '
                f'aria-label="複製地址：{address}">{address}</button>'
                '<span class="address-copy-status" role="status"></span></div>')

    def place_info(self, place, info_id, *, show_hours=False):
        hours = place.get('hours')
        rows = ''
        if (hours and place['kind'] != 'stay') or show_hours:
            rows = ('<div class="info-row"><span class="info-label">營業</span>'
                    f'<span>{e(hours or "營業／開放時間待確認")}</span></div>')
        rows += self.address(place)
        if not rows:
            return '', ''
        toggle = (f'<button type="button" class="place-info-toggle" aria-controls="{e(info_id)}" '
                  f'aria-expanded="true" aria-label="{e(place["name"])}的地點資訊" hidden>'
                  f'{icon("chevron")}</button>')
        return toggle, f'<div class="store-info place-info" id="{e(info_id)}">{rows}</div>'

    def place_navigation(self, place):
        url = self.place_url(place)
        if not url:
            return ''
        provider = 'Naver Map' if self.naver else 'Google Maps'
        label = f'用 {provider} 導航至 {place["name"]}'
        return (f'<a class="place-navigation" href="{e(url)}" aria-label="{e(label)}" title="{e(label)}" '
                f'target="_blank" rel="noopener noreferrer">{icon("navigate")}</a>')

    def local_name(self, place):
        name = place.get('local')
        return f'<p class="local-name" lang="{e(self.language)}">{e(name)}</p>' if name and name != place['name'] else ''

    def station(self, key):
        station = self.stations[key]
        line = self.lines[station['line']]
        local = station.get('local')
        label = station.get('displayCode', key)
        native = (f'<span class="station-local" lang="{e(self.language)}">{e(local)}</span>'
                  if local and local != station['name'] else '')
        english = f'<small class="station-en" lang="en">{e(station["english"])}</small>' if station.get('english') else ''
        note = f'<small class="translation-note">{e(station["englishNote"])}</small>' if station.get('englishNote') else ''
        name = station.get('mapName') or local or station['name']
        if not station.get('mapName') and station['line'] != 'BUS' and line.get('mode') != 'bus':
            suffix = {'ja': '駅', 'ko': '역'}.get(self.language, '')
            if suffix and not name.endswith(suffix):
                name += suffix
        query = dict(station, mapName=name)
        return (f'<a class="station-sign" style="--rail:{e(line["color"])}" href="{e(self.place_url(query, search=True))}" '
                'target="_blank" rel="noopener noreferrer">'
                f'<b>{e(label)}</b><span><span class="station-zh">{e(station["name"])}</span>{native}{english}{note}</span></a>')

    def leg_navigation(self, leg, profiles, through_next=False):
        key = f"{leg['fromStation']}|{leg['toStation']}"
        profile = profiles.get(key, {})
        line_name = self.lines[leg['line']]['name']
        bus = '巴士' in line_name
        start = self.stations[leg['fromStation']]['name']
        end = self.stations[leg['toStation']]['name']
        return (
            ('上車站牌', profile.get('board') or f'{start}（乘車處號碼依站牌）') if bus else
            ('進站／月台', '直通列車：留在車上' if leg.get('through') else profile.get('board', '改札口及月台待確認')),
            ('車廂', profile.get('car', '依實際編成；車廂位置待確認')) if not bus else
            ('乘車方向', leg.get('direction', '方向待確認')),
            ('下車站牌', profile.get('alight') or end) if bus else
            ('出站／轉乘', '直通列車：留在車上' if through_next else profile.get('alight', '改札口及出口／轉乘動線待確認')),
        )

    @staticmethod
    def nav_rows(rows):
        return ('<dl class="rail-navigation">' +
                ''.join(f'<div><dt>{e(label)}</dt><dd>{e(value)}</dd></div>' for label, value in rows) +
                '</dl>') if rows else ''

    @staticmethod
    def transport_detail(label, content, css=''):
        """Each group opens independently; detailed walking never leaks into a summary."""
        if not content:
            return ''
        return (f'<details class="transport-subdetail {css}"><summary><span>{e(label)}</span>{icon("chevron")}</summary>'
                f'<div class="transport-subdetail-body">{content}</div></details>')

    def rail_steps(self, legs, ordered_steps=None, profiles=None):
        profiles = profiles or {}
        sections = []
        index = 0
        instructions = []
        for leg in ordered_steps or legs:
            if isinstance(leg, str):
                instructions.append(leg)
                continue
            start = self.stations[leg['fromStation']]
            end = self.stations[leg['toStation']]
            line = self.lines[leg['line']]
            nav = self.leg_navigation(leg, profiles, index + 1 < len(legs) and legs[index + 1].get('through'))
            if index:
                previous = legs[index - 1]
                before = self.stations[previous['toStation']]
                same = before.get('local', before['name']) == start.get('local', start['name'])
                instructions = list(leg.get('interchange', [])) + instructions
                if leg.get('through'):
                    label = f'{start["name"]}｜直通 {line["name"]}，留在車上'
                    sections.append(f'<li class="transfer-label through-service">{e(label)}'
                                    + self.transport_detail('直通補充說明', notes(instructions, 'transfer-instructions')) + '</li>')
                else:
                    title = f'{start["name"]}｜轉乘 {line["name"]}' if same else (
                        f'{before["name"]} → {start["name"]}｜轉乘 {line["name"]}')
                    # The preceding arrival gate and next boarding gate belong to this transfer,
                    # not two repeated rail-leg rows. Keep the walk itself closed by default.
                    prev_nav = self.leg_navigation(previous, profiles)
                    content = self.nav_rows([('下車側', prev_nav[-1][1]), ('上車側', nav[0][1])])
                    content += notes(instructions, 'transfer-instructions')
                    sections.append('<li class="transfer-label">' +
                                    self.transport_detail(title, content, 'transfer-disclosure') + '</li>')
                instructions = []
            elif instructions:
                sections.append('<li class="walking-step">' +
                                self.transport_detail('前往上車站', notes(instructions, 'walking-list')) + '</li>')
                instructions = []
            if leg.get('wait'):
                sections.append(f'<li class="walking-step">{e(start["name"])}候車約 {leg["wait"]} 分</li>')
            through_next = index + 1 < len(legs) and legs[index + 1].get('through')
            last_label = '途經' if through_next else '下車'
            first_label = '直通' if leg.get('through') else '上車'
            # Show the trip's first entry and final exit, and every rail car recommendation.
            # For buses the direction is already in the line heading rather than repeated in a row.
            boarding = self.nav_rows([nav[0]]) if not index else ''
            car = self.nav_rows([nav[1]]) if nav[1][0] == '車廂' else ''
            arrival = self.nav_rows([('出站／出口' if nav[2][0] == '出站／轉乘' else nav[2][0], nav[2][1])]) if index == len(legs) - 1 else ''
            sections.append(f''' 
              <li class="rail-leg" style="--rail:{e(line["color"])}">
                <div class="rail-heading"><b>{e(line['name'])}</b><span>約 {leg['minutes']} 分</span></div>
                <p class="ride-direction">{e(leg.get('direction', '方向待確認'))}</p>
                <div class="route-station"><span class="station-role">{first_label}</span>{self.station(leg['fromStation'])}</div>
                {boarding}{car}
                <div class="route-station"><span class="station-role">{last_label}</span>{self.station(leg['toStation'])}</div>
                {arrival}
              </li>''')
            index += 1
        if instructions:
            sections.append('<li class="walking-step">' +
                            self.transport_detail('步行動線', notes(instructions, 'walking-list')) + '</li>')
        return '<ol class="rail-steps">' + ''.join(sections) + '</ol>' if sections else ''

    def transport_preview(self, legs):
        """Compact route outline; detailed station navigation lives inside the card."""
        segments = []
        for leg in legs:
            line = self.lines[leg['line']]
            start = self.stations[leg['fromStation']]['name']
            end = self.stations[leg['toStation']]['name']
            code = leg['line']
            prefix = f'<span class="preview-code">{e(code)}</span>' if re.fullmatch(r'[A-Z]{1,3}[0-9]{0,2}', code) else ''
            continuation = '<small>直通</small>' if leg.get('through') else ''
            segments.append(f'<span class="transport-preview-leg" style="--rail:{e(line["color"])}">'
                            f'<span class="preview-line">{prefix}{e(line["name"])}{continuation}</span>'
                            f'<span class="preview-stations">{e(start)} → {e(end)}</span></span>')
        return '<span class="transport-preview">' + ''.join(segments) + '</span>' if segments else ''

    def transport(self, origin_key, destination_key, route, sources, *, context=''):
        destination = self.places[destination_key]
        origin = self.places.get(origin_key)
        legs = route.get('legs', [])
        profiles = self.navigation.get(f'{origin_key}|{destination_key}', {})
        pending = route.get('pending')
        mode = route.get('mode', 'transit' if legs else 'walking')
        metrics = []
        total_html = ''
        changes = ''
        split_note = ''
        arrival_buffer = route.get('arrival_buffer')
        if pending:
            times = '路線與車程待確認'
        else:
            count = transfers(legs)
            mode_label = {'walking': '步行', 'transit': '大眾運輸', 'driving': '開車'}.get(mode, '交通')
            changes = f'{count} 次轉乘' if legs and count else '免轉乘' if legs else mode_label
            total = route['total']
            total_html = f'<span class="transport-total">共 {total} 分</span>'
            buffer = max(arrival_buffer or 0, 0)
            if legs:
                riding = sum(leg['minutes'] for leg in legs)
                walking = route.get('walkMinutes')
                if walking is None:
                    metrics.extend(('步行待確認', f'乘車 {riding} 分', '預留待確認'))
                    split_note = '現有交通估時未拆分步行與候車。'
                    if buffer:
                        split_note += f'另已留抵達後緩衝 {buffer} 分。'
                else:
                    reserve = total - riding - walking + buffer
                    metrics.extend((f'步行 {walking} 分', f'乘車 {riding} 分', f'預留 {reserve} 分'))
            elif mode == 'walking':
                if arrival_buffer is not None and arrival_buffer >= 0:
                    metrics.append(f'預留 {buffer} 分')
            else:
                metrics.append('乘車待確認')
            depart = route.get('depart')
            departure = clock(depart)
            if departure is not None:
                times = f'{depart} → 約 {time_label(departure + total)}'
            elif depart:
                times = f'{depart}出發 → 約 {total} 分抵達'
            else:
                times = '出發時間待安排'
        warning = route.get('luggage_warning')
        warning_html = ''.join(f'<span class="transport-warning">{e(message)}</span>'
                               for message in (warning, route.get('conflict')) if message)
        steps = route.get('steps') or [*route.get('approach', []), *legs]
        walking = route.get('arrivalWalk') or ([route['walk']] if route.get('walk') else [])
        walk_html = notes(walking, 'walking-list')
        arrival_access = route.get('arrivalAccess') or {}
        final_nav = self.leg_navigation(legs[-1], profiles)[-1][1] if legs else ''
        exit_rows = ''.join(f'<div><dt>{label}</dt><dd>{e(arrival_access[key])}</dd></div>'
                            for key, label in (('exit', '出口'), ('elevator', '電梯'), ('escalator', '手扶梯'))
                            if arrival_access.get(key) and not (key == 'exit' and arrival_access[key] == final_nav))
        exit_info = f'<dl class="arrival-access">{exit_rows}</dl>' if exit_rows else ''
        arrival_detail = self.transport_detail('出站後步行／電梯動線', exit_info + walk_html) if legs else exit_info + walk_html
        route_note = ('這段起訖尚無可用的車程資料，請開啟地圖查詢。' if pending and origin else
                      '起點待安排，可用卡片右上角開啟目的地導航。' if pending else '')
        route_link = ''
        if pending and origin and self.place_url(destination):
            route_link = external(self.google_url(destination, origin), '查詢本段交通', 'btn primary')
        origin_name = origin['name'] if origin else '起點待安排'
        source_links = {arrival_access.get('source'): f'{destination["name"]} · 出口與設備',
                        route.get('source'): f'{destination["name"]} · 路線或步行指引'}
        source_links.update((url, label) for label, url in route.get('sources', {}).items())
        for leg in legs:
            profile = profiles.get(f"{leg['fromStation']}|{leg['toStation']}", {})
            source_links.update((url, label) for label, url in profile.get('sources', {}).items())
            line = self.lines[leg['line']]
            source_links.setdefault(line.get('source'), line['name'])
            for key in ('fromStation', 'toStation'):
                station = self.stations[leg[key]]
                source_links.setdefault(station.get('nameSource'), station['name'] + '站')
        for url, label in source_links.items():
            if url:
                sources.setdefault(url, label)
        nav_preview = self.transport_preview(legs)
        metrics_html = ' · '.join(e(metric) for metric in metrics)
        metrics_html = f'<span class="transport-metrics">{metrics_html}</span>' if metrics_html else ''
        change_html = f'<span class="transport-changes">{e(changes)}</span>' if changes else ''
        split_note_html = f'<p class="route-note">{e(split_note)}</p>' if split_note else ''
        note_html = f'<p class="route-note">{e(route_note)}</p>' if route_note else ''
        context_text = f'（{e(context)}）' if context else ''
        return f'''
            <details class="transport-disclosure">
              <summary><span class="transport-symbol">{icon('route')}</span><span class="transport-summary">
                <span class="transport-main"><strong>前往 {e(destination['name'])}{context_text}</strong>
                <span class="transport-meta"><span class="transport-time">{e(times)}</span>{total_html}{change_html}</span></span>
                {nav_preview}{metrics_html}{warning_html}
                </span><span class="transport-toggle">{icon('chevron')}</span></summary>
              <div class="transport-body"><p class="transport-origin">{e(origin_name)} → {e(destination['name'])}</p>
                {split_note_html}
                {self.rail_steps(legs, steps, profiles)}{arrival_detail}{self.transport_detail('其他交通備註', notes(route.get('notes'), 'route-notes'))}{note_html}
                {route_link}
              </div>
            </details>'''

    def activity(self, key, item, label, day, anchor, *, candidate=None, route='', has_next=True):
        place = self.places[key]
        kind = place['kind']
        alternative = bool(candidate)
        classes = 'meal food' if kind == 'food' else f'card itinerary-stop {kind}'
        category = ('備選' if alternative else '主選') if kind == 'food' else TYPES[kind]
        number = icon('home') if kind == 'stay' else e(str(label))
        designation = '<span class="designated">指定</span>' if place.get('required') else ''
        time = activity_start(item) + departure_badge(item, has_next=has_next) if kind != 'food' else ''
        reservation = item.get('reservation', {}) if not alternative else {}
        reservation_html = reservation_disclosure(reservation, day, item.get('start'))
        reminders = notes(reservation.get('reminders'), 'reservation-highlights')
        activity_highlights = notes(item.get('highlights'), 'reservation-highlights') if kind != 'food' else ''
        activity_notes = notes(place.get('note'), 'note note-list')
        if not alternative:
            activity_notes += notes(item.get('note'), 'note note-list')
            activity_notes += ''.join(external(url, label, 'btn') for label, url in item.get('noteLinks', {}).items())
            activity_notes += gmail_confirmation(item.get('gmailSearch'))
        local = self.local_name(place)
        info_id = f'{anchor}-info' if candidate is None else f'{anchor}-meal-{candidate}-info'
        toggle, place_info = self.place_info(place, info_id, show_hours=kind != 'stay' and not item.get('operation'))
        recommend = place.get('recommend')
        info = '<div class="store-info">'
        if recommend and not item.get('operation'):
            recommendation = notes(recommend, 'note-list') if isinstance(recommend, list) else f'<span>{e(recommend)}</span>'
            info += (f'<div class="info-row reco"><span class="info-label">{"推薦" if kind == "food" else "重點"}</span>'
                     f'{recommendation}</div>')
        if activity_notes and kind in ('food', 'spot'):
            info += (f'<div class="info-row activity-note-row"><span class="info-label">備註</span>'
                     f'<div>{activity_notes}</div></div>')
            activity_notes = ''
        info += '</div>'
        title = item.get('operation') or place['name']
        if item.get('operation'):
            local = f'<p class="local-name">{e(place["name"])}</p>' + local
        anchor_attr = f' id="{anchor}-meal-{candidate}"' if candidate is not None else f' id="{anchor}"'
        return f'''
            <article{anchor_attr} class="{classes}" data-kind="{kind}" data-place="{e(key)}">
              <div class="activity-content">
                <div class="place-heading"><div>
                  <div class="time">{time}<span class="badge">{category}</span>{designation}</div>
                  <div class="place-title-row"><h3><span class="activity-number">{number}</span>{self.place_title(place, title)}</h3>{toggle}</div>{local}
                </div>{self.place_navigation(place)}</div>
                {reservation_html}{reminders}{notes(place.get('highlights'), 'reservation-highlights')}{activity_highlights}{activity_notes}{place_info}{info}
              </div>{route}
            </article>'''

    def stay(self, booking, *, full_address=False):
        place = self.places[booking['place']]
        station = f'<p>{e(booking["station"])}</p>' if booking.get('station') else ''
        times = []
        for label, key in (('入住', 'checkIn'), ('退房', 'checkOut')):
            when = date.fromisoformat(booking[key])
            at = booking.get(key + 'Time')
            clock_text = f'<strong>{e(at)}</strong>' if at else ''
            times.append(f'<div><dt>{label}</dt><dd><time datetime="{when}">{when:%m/%d}</time>{clock_text}</dd></div>')
        time_note = booking.get('timeNote')
        if not time_note and not (booking.get('checkInTime') or booking.get('checkOutTime')):
            time_note = place.get('hours') or '入住與退房時限待確認'
        phone = f'<p>電話：{e(place.get("phone") or "待確認")}</p>'
        details = self.address(place, full=full_address) + phone + station + notes(booking.get('notes'), 'note-list')
        details += gmail_confirmation(booking.get('gmailSearch'))
        details_html = disclosure('住宿詳情', details) if details else ''
        return f'''
            <article class="card stay-summary" data-kind="stay">
              <div class="place-heading"><div><h3>{icon('home')} {self.place_title(place)}</h3>{self.local_name(place)}</div>{self.place_navigation(place)}</div>
              <dl class="stay-times">{"".join(times)}</dl>
              {f'<p class="stay-time-note">{e(time_note)}</p>' if time_note else ''}
              {notes(booking.get('reminders'), 'reservation-highlights')}{details_html}
            </article>'''


def flight(data):
    departure = datetime.fromisoformat(data['departure']['at'])
    arrival = datetime.fromisoformat(data['arrival']['at'])
    difference = (arrival.date() - departure.date()).days
    minutes = round((arrival - departure).total_seconds() / 60)
    hours, remaining = divmod(minutes, 60)

    def airport(endpoint, when, offset=0):
        terminal = endpoint.get('terminal') or '航廈待確認'
        short_terminal = re.search(r'\bT\d+[A-Z]?$', terminal)
        shown = short_terminal[0] if short_terminal else terminal
        date_suffix = f'<small class="flight-offset">{offset:+d} 日</small>' if offset else ''
        return (f'<div class="flight-airport"><time datetime="{e(when.isoformat())}">{when:%H:%M}</time>{date_suffix}'
                f'<span><b>{e(endpoint["code"])}</b> <span class="flight-terminal">{e(shown)}</span></span></div>')

    flight_details = [f'飛行 {hours} 小時 {remaining} 分']
    flight_details.extend((f'座位 {data.get("seats") or "資料未提供"}', f'行李 {data.get("baggage") or "資料未提供"}'))
    flight_details_html = disclosure('航班詳情', notes(flight_details, 'note-list')
                                     + notes(data.get('notes'), 'note-list') + gmail_confirmation(data.get('gmailSearch')))
    return f'''
        <article class="flight">
          <div class="flight-top">
            <span>{e(data['label'])}</span><time datetime="{departure.date()}">{departure:%m/%d}</time>
            <h3>{e(data['airline'])} {e(data['number'])}</h3>
          </div>
          <div class="flight-route">{airport(data['departure'], departure)}<span class="flight-arrow" aria-hidden="true">→</span>
            {airport(data['arrival'], arrival, difference)}</div>
          {flight_details_html}
        </article>'''
