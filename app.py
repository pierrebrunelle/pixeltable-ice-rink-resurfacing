"""Ice rink resurfacing log built with Pixeltable.

`Rinks` holds each rink's time zone and deep-clean cadence; `IceChecks` stores the ice-surface checks a scheduled
pipeline ingests (thickness, surface temperature, skaters since the last flood) with the rink-local date, hour and
ISO week and a resurfacing decision; `Resurfacings` logs each flood with its duration; `Ticks` is the run ledger of
the pipeline itself, so every scheduled run can be observed and replayed.

    pxt schema update app.py rink
    python pipeline.py rink
"""

import pixeltable as pxt

from udfs import ice_condition

TableModel = pxt.model_base()


class Rinks(TableModel, name='rinks'):
    rink_id = pxt.Column(type=pxt.String, primary_key=True)
    name: pxt.String
    tz: pxt.String
    deep_clean_every_days: pxt.Int
    last_deep_clean: pxt.Date
    next_deep_clean = last_deep_clean.add_days(deep_clean_every_days)
    next_deep_clean_label = next_deep_clean.strftime('%a %d %b %Y')
    next_deep_clean_week = next_deep_clean.isocalendar()


@pxt.query
def rink_tz(rink_id: str) -> pxt.Query:
    return Rinks.where(Rinks.rink_id == rink_id).select(Rinks.tz).limit(1)


@pxt.query
def rink_next_deep_clean(rink_id: str) -> pxt.Query:
    return Rinks.where(Rinks.rink_id == rink_id).select(Rinks.next_deep_clean).limit(1)


# Every rink-local field is derived from checked_at directly. A stored astimezone() value comes back in the default
# time zone, so .hour or .date() chained off a stored local column would change on a backfill or recompute.
class IceChecks(TableModel, name='ice_checks'):
    check_id = pxt.Column(type=pxt.String, primary_key=True)
    rink_id: pxt.String
    checked_at: pxt.Timestamp
    thickness_mm: pxt.Float
    surface_temp_c: pxt.Float
    skaters: pxt.Int
    tick_id: pxt.String
    rink_tz = rink_tz(rink_id)
    local_time = checked_at.astimezone(rink_tz).strftime('%Y-%m-%d %H:%M %Z')
    local_date = checked_at.astimezone(rink_tz).date()
    local_hour = checked_at.astimezone(rink_tz).hour
    local_weekday = local_date.isoweekday()
    iso_week = local_date.isocalendar()
    condition = ice_condition(thickness_mm, surface_temp_c, skaters)
    deep_clean_on = rink_next_deep_clean(rink_id)
    days_to_deep_clean = deep_clean_on.toordinal() - local_date.toordinal()


class Resurfacings(TableModel, name='resurfacings'):
    resurface_id = pxt.Column(type=pxt.String, primary_key=True)
    rink_id: pxt.String
    started_at: pxt.Timestamp
    finished_at: pxt.Timestamp
    driver: pxt.String
    tick_id: pxt.String
    rink_tz = rink_tz(rink_id)
    duration_s = finished_at.seconds_since(started_at)
    local_date = started_at.astimezone(rink_tz).date()


class Ticks(TableModel, name='ticks'):
    tick_id = pxt.Column(type=pxt.String, primary_key=True)
    ran_at: pxt.Timestamp
    finished_at: pxt.Timestamp
    feed_file: pxt.String
    rows_in: pxt.Int
    rows_inserted: pxt.Int
    rows_skipped: pxt.Int
    target: pxt.String
    ran_on = ran_at.date()
    took_s = finished_at.seconds_since(ran_at)
