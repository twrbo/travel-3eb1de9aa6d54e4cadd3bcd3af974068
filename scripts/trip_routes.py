"""Resolve itinerary segments from directed routes and a regional transit network."""
from collections import defaultdict
from heapq import heappop, heappush
from itertools import count
import re


def clock(value):
    if not isinstance(value, str) or not re.fullmatch(r'(?:[01]\d|2[0-3]):[0-5]\d', value):
        return None
    hours, minutes = map(int, value.split(':'))
    return hours * 60 + minutes


def time_label(minutes):
    day, minutes = divmod(minutes, 1440)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02d}:{minutes:02d}' + (f'（+{day} 日）' if day else '')


def transfers(legs):
    return sum(not leg.get('through') for leg in legs[1:])


class RoutePlanner:
    def __init__(self, data):
        self.routes = defaultdict(list)
        self.stations = data.get('stations', {})
        self.access = data.get('access', {})
        self.connections = defaultdict(list)
        for route in data.get('routes', []):
            self.routes[route['from'], route['to']].append(route)
        for edge in data.get('connections', []):
            self.connections[edge['fromStation']].append(edge)

    def network_route(self, origin, destination, date, luggage):
        """Find the shortest supported access + service + egress combination."""
        starts = self.access.get(origin, [])
        ends = self.access.get(destination, [])
        if not starts or not ends:
            return None
        target = object()
        queue = []
        sequence = count()
        visited = set()

        def push(total, rides, stop, steps):
            heappush(queue, (total, rides, next(sequence), stop, steps))

        for entry in starts:
            if entry.get('out') and (not luggage or entry.get('luggage')):
                name = self.stations[entry['station']]['name']
                push(entry['out'], 0, entry['station'], [f'步行至{name}約 {entry["out"]} 分'])
        while queue:
            total, rides, _, stop, steps = heappop(queue)
            if stop is target:
                *steps, entry = steps
                legs = [step for step in steps if isinstance(step, dict)]
                walk_minutes = total - sum(leg['minutes'] + leg['wait'] for leg in legs)
                station = self.stations[entry['station']]['name']
                arrival_walk = entry.get('arrivalWalk') or [f'從{station}步行至目的地約 {entry["in"]} 分']
                return dict(total=total, walkMinutes=walk_minutes, legs=legs, steps=steps,
                            arrivalWalk=arrival_walk, arrivalAccess=entry.get('arrivalAccess'),
                            mode='transit', estimated=True, luggage=luggage)
            if stop in visited:
                continue
            visited.add(stop)
            for entry in ends:
                if rides and entry['station'] == stop and entry.get('in') and (not luggage or entry.get('luggage')):
                    push(total + entry['in'], rides, target, steps + [entry])
            for edge in self.connections[stop]:
                if ((luggage and not edge.get('luggage'))
                        or (edge.get('weekdays') and date.isoweekday() not in edge['weekdays'])):
                    continue
                ride = 'line' in edge
                minutes = edge['minutes'] + (edge['wait'] if ride else 0)
                step = edge if ride else f'{edge["walk"]}（約 {edge["minutes"]} 分）'
                push(total + minutes, rides + ride, edge['toStation'], steps + [step])
        return None

    def resolve(self, origin, item, date, previous_end, luggage):
        destination = item['place']
        pinned = item.get('transport')
        if pinned and pinned['from'] == origin:
            route = pinned
        else:
            options = [
                route for route in self.routes[origin, destination]
                if (not route.get('weekdays') or date.isoweekday() in route['weekdays'])
                and (not luggage or route.get('luggage'))
            ]
            network = self.network_route(origin, destination, date, luggage)
            if network:
                options.append(network)
            route = min(options, key=lambda r: (r['total'], transfers(r.get('legs', []))), default=None)
        if not route:
            return dict(pending=True)

        mode = route.get('mode', 'transit' if route.get('legs') else 'walking')
        if mode == 'transit' and (not route.get('legs') or 'walkMinutes' not in route):
            raise ValueError(f'{date}: transit route {origin} → {destination} needs legs and walkMinutes')

        result = dict(route)
        if route is not pinned:
            result['estimated'] = True
        total = route['total']
        start = clock(item.get('start'))
        ready = clock(previous_end)
        buffer = item.get('arrivalBuffer', 5)
        depart = route.get('depart')
        plan = item.get('departure', {})
        if not depart and plan.get('from') == origin:
            depart = plan.get('at')
        if not depart and start is not None:
            depart = time_label(max(start - total - buffer, ready or 0))
        elif not depart and ready is not None:
            depart = time_label(ready)
        result['depart'] = depart
        departure = clock(depart)
        if departure is not None and ready is not None and departure < ready:
            result['conflict'] = f'前一活動到 {previous_end}，晚於此段預排出發。'
        if departure is not None and start is not None:
            remaining = start - departure - total
            result['arrival_buffer'] = remaining
            if remaining < 0:
                result['conflict'] = f'預估晚於活動開始 {abs(remaining)} 分。'
            elif result.get('estimated') and remaining < buffer:
                result['conflict'] = f'預估抵達後只剩 {remaining} 分，少於預留的 {buffer} 分。'
        return result
