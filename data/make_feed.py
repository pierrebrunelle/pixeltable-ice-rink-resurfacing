"""Regenerate the sample feed: three rinks, four scheduled ticks 6 hours apart (deterministic seed)."""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).parent
random.seed(20261213)
RINKS = [
    {'rink_id': 'mtl-arena', 'name': 'Montreal Community Arena', 'tz': 'America/Toronto',
     'deep_clean_every_days': 14, 'last_deep_clean': '2026-12-03'},
    {'rink_id': 'spk-dome', 'name': 'Sapporo Skating Dome', 'tz': 'Asia/Tokyo',
     'deep_clean_every_days': 10, 'last_deep_clean': '2026-12-06'},
    {'rink_id': 'tos-hall', 'name': 'Tromso Ice Hall', 'tz': 'Europe/Oslo',
     'deep_clean_every_days': 21, 'last_deep_clean': '2026-11-30'},
]


def main() -> None:
    (HERE / 'rinks.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in RINKS))
    tzs = {r['rink_id']: ZoneInfo(r['tz']) for r in RINKS}
    base = datetime(2026, 12, 12, 18, 0, tzinfo=timezone.utc)
    ticks = []
    for i in range(3):
        end = base + timedelta(hours=6 * (i + 1))
        checks, floods = [], []
        for r in RINKS:
            for k in range(2):
                t = end - timedelta(hours=6) + timedelta(hours=1 + 2.5 * k, minutes=random.randint(0, 40))
                thick = round(random.uniform(22, 40), 1)
                temp = round(random.uniform(-7, -1.5), 1)
                skaters = random.randint(20, 160)
                local = t.astimezone(tzs[r['rink_id']])
                # tick 3 arrives in UTC, the way a gateway forwards it; the others carry the rink's local offset
                stamp = t.strftime('%Y-%m-%dT%H:%M:%SZ') if i == 2 else local.isoformat()
                checks.append({'check_id': f"{r['rink_id']}-{t.strftime('%Y%m%dT%H%MZ')}", 'rink_id': r['rink_id'],
                               'checked_at': stamp, 'thickness_mm': thick, 'surface_temp_c': temp,
                               'skaters': skaters})
                if temp > -3 or skaters >= 120:
                    s = t + timedelta(minutes=10)
                    f = s + timedelta(minutes=random.randint(9, 16), seconds=random.randint(0, 59))
                    floods.append({'resurface_id': f"{r['rink_id']}-flood-{s.strftime('%Y%m%dT%H%MZ')}",
                                   'rink_id': r['rink_id'], 'started_at': s.astimezone(tzs[r['rink_id']]).isoformat(),
                                   'finished_at': f.astimezone(tzs[r['rink_id']]).isoformat(),
                                   'driver': random.choice(['Ana', 'Bjorn', 'Chloe', 'Dev'])})
        ticks.append({'checks': checks, 'resurfacings': floods})
    # tick 4: the gateway re-sends tick 2 after a timeout, plus one late check
    late = {'check_id': 'spk-dome-20261213T1130Z', 'rink_id': 'spk-dome', 'checked_at': '2026-12-13T20:30:00+09:00',
            'thickness_mm': 24.1, 'surface_temp_c': -2.2, 'skaters': 35}
    ticks.append({'checks': ticks[1]['checks'] + [late], 'resurfacings': ticks[1]['resurfacings']})
    (HERE / 'feed').mkdir(exist_ok=True)
    for n, tick in enumerate(ticks, 1):
        (HERE / 'feed' / f'tick_{n:02d}.json').write_text(json.dumps(tick, indent=1) + '\n')


if __name__ == '__main__':
    main()
