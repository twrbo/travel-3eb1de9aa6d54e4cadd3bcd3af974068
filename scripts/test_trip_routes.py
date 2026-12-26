"""Regression checks for adding or moving a stop in a structured trip."""
from datetime import date
import json
from tempfile import TemporaryDirectory
import unittest
from pathlib import Path
from unittest.mock import patch

from render_trip import render_trip
from trip_components import Cards, activity_start, departure_badge
from trip_routes import RoutePlanner

FRIDAY = date(2026, 12, 25)


class TripRoutesTest(unittest.TestCase):
    def test_departure_time_has_separate_highlight_and_respects_unknown_end(self):
        item = {'start': '12:58', 'end': '13:25'}
        self.assertEqual(activity_start(item), '<time datetime="12:58">12:58</time>')
        self.assertIn('預計離開 <time datetime="13:25">13:25</time>', departure_badge(item))
        self.assertIn('離開：午場散場', departure_badge({'end': '午場散場'}))
        self.assertIn('離開時間未定', departure_badge({}))
        self.assertEqual(departure_badge({}, has_next=False), '')

    def test_inserted_stop_invalidates_old_origin_and_uses_faster_bus(self):
        item = {
            'place': 'dinner', 'start': '17:00', 'arrivalBuffer': 15,
            'transport': {'from': 'hotel', 'total': 10, 'depart': '16:35'},
        }
        planner = RoutePlanner({'routes': [
            {'from': 'shop', 'to': 'dinner', 'total': 35, 'mode': 'walking'},
            {'from': 'shop', 'to': 'dinner', 'total': 20, 'mode': 'transit', 'weekdays': [5],
             'walkMinutes': 5, 'legs': [{'line': 'BUS', 'fromStation': 'A', 'toStation': 'B',
                                        'direction': '往晚餐地點', 'minutes': 10, 'wait': 5}]},
        ]})
        self.assertEqual(planner.resolve('hotel', item, FRIDAY, '15:40', False)['depart'], '16:35')
        route = planner.resolve('shop', item, FRIDAY, '15:40', False)
        self.assertEqual((route['mode'], route['depart']), ('transit', '16:25'))
        saturday = date(2026, 12, 26)
        self.assertEqual(planner.resolve('shop', item, saturday, '15:40', False)['depart'], '16:10')
        self.assertTrue(planner.resolve('shop', item, FRIDAY, '16:50', False)['conflict'])
        self.assertEqual(item['start'], '17:00')
        self.assertTrue(planner.resolve('museum', item, FRIDAY, '15:40', False)['pending'])
        self.assertTrue(planner.resolve('shop', item, FRIDAY, '15:40', True)['pending'])

    def test_network_composes_walk_wait_rail_and_transfer(self):
        planner = RoutePlanner({
            'stations': {key: {'name': key} for key in 'ABCD'},
            'access': {
                'origin': [{'station': 'A', 'out': 6}],
                'destination': [{'station': 'D', 'in': 3}],
            },
            'connections': [
                {'fromStation': 'A', 'toStation': 'B', 'line': 'L', 'minutes': 5, 'wait': 4},
                {'fromStation': 'B', 'toStation': 'C', 'minutes': 7, 'walk': '換月台'},
                {'fromStation': 'C', 'toStation': 'D', 'line': 'M', 'minutes': 10, 'wait': 5},
            ],
        })
        item = {'place': 'destination', 'start': '12:00', 'departure': {'from': 'old', 'at': '11:10'}}
        route = planner.resolve('origin', item, FRIDAY, '10:00', False)
        self.assertEqual((route['total'], route['depart']), (40, '11:15'))
        self.assertEqual([leg['line'] for leg in route['legs']], ['L', 'M'])
        self.assertIn('換月台', route['steps'][2])

    def test_navigation_fields_are_visible_and_direction_specific(self):
        cards = Cards({'places': {}, 'stations': {'A': {'name': '甲'}, 'B': {'name': '乙'}},
                       'lines': {'L': {'name': '鐵路'}, 'BUS': {'name': '巴士'}}}, 'japan')
        leg = {'line': 'L', 'fromStation': 'A', 'toStation': 'B'}
        profile = {'A|B': {'board': '東改札 1番線', 'car': '6號車', 'alight': '西改札 2號出口'}}
        self.assertEqual(dict(cards.leg_navigation(leg, profile))['車廂'], '6號車')
        self.assertIn('待確認', dict(cards.leg_navigation(leg, {'B|A': profile['A|B']}))['車廂'])
        self.assertIn('留在車上', dict(cards.leg_navigation(leg, profile, True))['出站／轉乘'])
        bus = dict(cards.leg_navigation(dict(leg, line='BUS'), {}))
        self.assertIn('上車站牌', bus)
        self.assertNotIn('車廂', bus)

    def test_transport_summary_excludes_walk_and_car_details_and_transfers_are_nested(self):
        data = {
            'places': {'start': {'name': '起點'}, 'end': {'name': '終點'}},
            'lines': {'L1': {'name': '甲線', 'color': '#00aaff'}, 'L2': {'name': '乙線', 'color': '#aabbcc'}},
            'stations': {'A': {'name': '甲站', 'line': 'L1'}, 'B': {'name': '轉乘站', 'line': 'L1'},
                         'C': {'name': '轉乘站', 'line': 'L2'}, 'D': {'name': '乙站', 'line': 'L2'}},
            'stationNavigation': {'start|end': {
                'A|B': {'board': '首站進站門', 'car': '6號車', 'alight': '轉乘舊閘'},
                'C|D': {'board': '轉乘新閘', 'car': '8號車', 'alight': '最終出口'},
            }},
        }
        cards = Cards(data, 'japan')
        route = {'total': 30, 'depart': '10:00', 'walkMinutes': 8,
                 'legs': [{'line': 'L1', 'fromStation': 'A', 'toStation': 'B', 'minutes': 8},
                          {'line': 'L2', 'fromStation': 'C', 'toStation': 'D', 'minutes': 9,
                           'interchange': ['搭電梯至下一樓層']}],
                 'approach': ['到起點車站'], 'arrivalWalk': ['步行到終點']}
        html = cards.transport('start', 'end', route, {})
        summary, body = html.split('</summary>', 1)
        self.assertIn('10:00 → 約 10:30', summary)
        self.assertIn('1 次轉乘', summary)
        self.assertIn('甲站 → 轉乘站', summary)
        for hidden in ['首站進站門', '6號車', '搭電梯至下一樓層', '最終出口', '轉乘新閘']:
            self.assertNotIn(hidden, summary)
            self.assertIn(hidden, body)
        self.assertIn('<details class="transport-subdetail transfer-disclosure"><summary>', body)
        transfer = body.split('class="transport-subdetail transfer-disclosure"', 1)[1].split('</details>', 1)[0]
        self.assertIn('轉乘舊閘', transfer)
        self.assertIn('轉乘新閘', transfer)
        self.assertIn('搭電梯至下一樓層', transfer)
        self.assertNotIn('6號車', transfer)
        self.assertNotIn('open=', html)
        self.assertEqual(html.count('轉乘新閘'), 1)
        route['legs'][1]['through'] = True
        through = cards.transport('start', 'end', route, {})
        self.assertIn('留在車上', through)
        self.assertNotIn('transfer-disclosure', through)
        self.assertIn('免轉乘', through.split('</summary>', 1)[0])

    def test_new_trip_renders_without_tokyo_assets_and_links_pending_endpoints(self):
        data = {
            'timezone': 'Asia/Seoul',
            'places': {
                'hotel': {'name': '住宿', 'local': '호텔', 'kind': 'stay'},
                'museum': {'name': '博物館', 'local': '박물관', 'kind': 'spot', 'required': True,
                           'address': '測試地址', 'hours': '09:00–17:00', 'source': 'https://example.com/hours'},
                'park': {'name': '公園', 'kind': 'spot', 'source': 'https://example.com/park'},
            },
            'routes': [{'from': 'hotel', 'to': 'park', 'total': 15, 'walk': '步行 15 分',
                        'source': 'https://example.com/route'}],
            'days': [
                {'date': '2026-12-25', 'title': '市區', 'origin': 'hotel', 'items': [
                    {'place': 'museum', 'start': '10:00', 'appointment': {'label': '預約導覽'}},
                ]},
                {'date': '2026-12-26', 'title': '公園', 'origin': 'hotel', 'items': [
                    {'place': 'park', 'start': '10:00'},
                ]},
            ],
        }
        trip = {'id': 'test', 'country': 'korea', 'city': '首爾', 'startDate': '2026-12-25',
                'endDate': '2026-12-26', 'data': 'test.json'}
        with TemporaryDirectory() as temp:
            root = Path(temp)
            (root / 'test.json').write_text(json.dumps(data, ensure_ascii=False), encoding='utf-8')
            with patch('render_trip.DATA_DIR', root):
                html = render_trip(trip)
        self.assertIn('首爾 2 日行程', html)
        self.assertIn('lang="ko"', html)
        self.assertIn('map.naver.com/p/search/', html)
        self.assertIn('路線與車程待確認', html)
        self.assertIn('origin=', html)
        self.assertIn('id="day-2026-12-25-stop-1"', html)
        self.assertIn('預約導覽', html)
        self.assertIn('<span class="activity-number">1</span>', html)
        self.assertIn('"label": "1"', html)
        self.assertIn('data-address="測試地址"', html)
        self.assertIn('class="trip-dates"', html)
        self.assertIn('09:00–17:00', html)
        overview_html, days_html = html.split('id="day-2026-12-25"', 1)
        first_day_html, rest = days_html.split('id="day-2026-12-26"', 1)
        second_day_html, places_html = rest.split('id="places"', 1)
        self.assertIn('class="card day-start"', first_day_html)
        self.assertIn('<strong>時間待安排</strong>', first_day_html)
        self.assertIn('<time datetime="09:40">09:40</time>', second_day_html)
        self.assertIn('<a href="#day-2026-12-26-stop-1">住宿 → 公園</a>', second_day_html)
        self.assertIn('https://example.com/hours', first_day_html)
        self.assertIn('aria-controls="day-2026-12-25-stop-1-info"', first_day_html)
        self.assertIn('id="day-2026-12-25-stop-1-info"', first_day_html)
        self.assertIn('aria-controls="places-museum-info"', places_html)
        self.assertIn('id="places-museum-info"', places_html)
        self.assertIn('https://example.com/hours', places_html)
        self.assertNotIn('https://example.com/hours', second_day_html)
        self.assertNotIn('https://example.com/route', first_day_html)
        self.assertIn('https://example.com/route', second_day_html)
        self.assertIn('https://example.com/park', second_day_html)
        self.assertNotIn('https://example.com/', overview_html)
        self.assertNotIn('https://example.com/', html.split('<footer')[1])
        self.assertNotIn('地址與來源', html)
        self.assertNotIn('tokyo', html.lower())


if __name__ == '__main__':
    unittest.main()
