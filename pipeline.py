"""Scheduled ingest for the ice rink resurfacing log.

Each tick reads one feed file from data/feed/, inserts its ice checks and floods with if_exists='ignore' (a re-sent
batch adds nothing), and records the run in `ticks`. Run it once per schedule slot (cron, a systemd timer, or
`--interval` for a local loop):

    python pipeline.py rink                    # play every pending feed file once
    python pipeline.py rink --interval 5       # same, 5 s apart, like a cron loop
    python pipeline.py pxt://<your-org>:<your-db>/rink   # the same ticks against a hosted database
"""

import argparse
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import pixeltable as pxt
import pixeltable.functions as pxtf

from app import IceChecks, Resurfacings, Rinks, TableModel, Ticks

DATA = Path(__file__).parent / 'data'


def _ts(value: str) -> datetime:
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def seed_rinks() -> None:
    rows = [json.loads(line) for line in (DATA / 'rinks.jsonl').read_text().splitlines() if line.strip()]
    for r in rows:
        r['last_deep_clean'] = datetime.fromisoformat(r['last_deep_clean']).date()
    Rinks.insert(rows, if_exists='ignore')


def run_tick(feed: Path, target: str) -> dict:
    tick_id = feed.stem
    batch = json.loads(feed.read_text())
    ran_at = datetime.now(timezone.utc)
    checks = [{**c, 'checked_at': _ts(c['checked_at']), 'tick_id': tick_id} for c in batch['checks']]
    floods = [
        {**f, 'started_at': _ts(f['started_at']), 'finished_at': _ts(f['finished_at']), 'tick_id': tick_id}
        for f in batch['resurfacings']
    ]
    status = IceChecks.insert(checks, if_exists='ignore')
    if floods:
        Resurfacings.insert(floods, if_exists='ignore')
    inserted = status.row_count_stats.inserted_rows
    run = {
        'tick_id': tick_id,
        'ran_at': ran_at,
        'finished_at': datetime.now(timezone.utc),
        'feed_file': feed.name,
        'rows_in': len(checks),
        'rows_inserted': inserted,
        'rows_skipped': len(checks) - inserted,
        'target': target,
    }
    Ticks.insert([run], if_exists='ignore')
    return run


def report() -> None:
    print('\nper rink and local day:')
    daily = (
        IceChecks.group_by(IceChecks.rink_id, IceChecks.local_date)
        .select(
            IceChecks.rink_id,
            IceChecks.local_date,
            checks=pxtf.count(IceChecks.check_id),
            min_thickness=pxtf.min(IceChecks.thickness_mm),
            max_skaters=pxtf.max(IceChecks.skaters),
        )
        .order_by(IceChecks.rink_id, IceChecks.local_date)
        .collect()
    )
    for row in daily:
        print(f"  {row['rink_id']:<10} {row['local_date']}  checks={row['checks']}  "
              f"min_mm={row['min_thickness']}  max_skaters={row['max_skaters']}")

    print('\nneeds attention (condition != ok):')
    queue = (
        IceChecks.where(IceChecks.condition != 'ok')
        .order_by(IceChecks.checked_at)
        .select(IceChecks.check_id, IceChecks.local_time, IceChecks.condition, IceChecks.days_to_deep_clean)
        .collect()
    )
    for row in queue:
        print(f"  {row['check_id']:<28} {row['local_time']}  {row['condition']:<9} "
              f"deep clean in {row['days_to_deep_clean']} d")

    floods = Resurfacings.group_by(Resurfacings.rink_id).select(
        Resurfacings.rink_id, floods=pxtf.count(Resurfacings.resurface_id), avg_s=pxtf.mean(Resurfacings.duration_s)
    ).collect()
    print('\nfloods:', [(r['rink_id'], r['floods'], round(r['avg_s'])) for r in floods])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('target', nargs='?', default='rink', help="catalog directory, e.g. 'rink' or 'pxt://<your-org>:<your-db>/rink'")
    parser.add_argument('--interval', type=float, default=0.0, help='seconds to sleep between ticks')
    args = parser.parse_args()

    TableModel.bind_all(args.target)
    seed_rinks()
    for feed in sorted((DATA / 'feed').glob('tick_*.json')):
        run = run_tick(feed, args.target)
        print(f"{run['tick_id']}: in={run['rows_in']} inserted={run['rows_inserted']} skipped={run['rows_skipped']}")
        if args.interval:
            time.sleep(args.interval)
    report()


if __name__ == '__main__':
    main()
