<!-- pixeltable-example-app: 20261213-ice-rink-resurfacing -->
# ice rink resurfacing pipeline built with Pixeltable

![ice rink resurfacing pipeline built with Pixeltable](.github/social-preview.png)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-ice-rink-resurfacing?quickstart=1)
[![Built with Pixeltable](https://img.shields.io/badge/built%20with-Pixeltable-5b4bff)](https://pixeltable.com)
[![PyPI - pixeltable](https://img.shields.io/pypi/v/pixeltable?label=pixeltable)](https://pypi.org/project/pixeltable/)
[![GitHub stars](https://img.shields.io/github/stars/pixeltable/pixeltable?style=social)](https://github.com/pixeltable/pixeltable)
[![License: Apache-2.0](https://img.shields.io/badge/license-Apache--2.0-blue)](LICENSE)

Three rinks (Montreal, Sapporo, Tromso) report ice-surface checks (thickness, surface temperature, skaters since the last flood) to a gateway, and a scheduled job ingests one batch per tick. rinks holds each rink's time zone and deep-clean cadence, with the next deep clean computed by Date.add_days and labelled with strftime and isocalendar. ice_checks reads the rink's time zone through a @pxt.query column and derives the rink-local time, local date, hour, ISO weekday and week straight from the stored timestamp, a resurfacing decision (a small UDF) and the days left until the deep clean (Date.toordinal arithmetic). resurfacings logs each flood with its duration (Timestamp.seconds_since). pipeline.py plays four ticks: inserts use if_exists='ignore', so the gateway's re-sent batch adds nothing and a full replay is a no-op, and each tick writes a row to the ticks ledger (rows in, inserted, skipped, run time). The daily rollup and the attention queue are group_by and where queries evaluated on read. Observability comes from the ledger plus pxt history, pxt errors, pxt status and, on Pixeltable Cloud, pxt db status, pxt db logs, pxt db spans and pxt db stop / pxt db start. export_training.py follows the 'Export data for ML training' recipe: a Parquet export and a PyTorch DataLoader over the same query.

[Pixeltable](https://pixeltable.com) is open-source, Python-native **multimodal AI data infrastructure**: tables, incremental computed columns, UDFs, indexes and serving in one library, running locally or on Pixeltable Cloud.

> ⭐ **Like this example?** Star [pixeltable/pixeltable](https://github.com/pixeltable/pixeltable) on GitHub. It helps other developers find it.

## What this example shows

- **Incremental computed columns** powered by plain Python UDFs (`@pxt.udf`)
- **Importable UDF module**: UDFs live in `udfs.py`; tables and queries live in `app.py` (Pixeltable resolves UDFs by module path)
- **`pixeltable.toml`** declares a local database and a **Pixeltable Cloud** database, so the same code deploys with `pxt db update`



## What's inside

| File | What it is |
|------|------------|
| `.devcontainer/devcontainer.json` | GitHub Codespaces / Dev Container config: Python 3.12, installs `requirements.txt` |
| `.github/social-preview.png` | Social preview image (1280x640) |
| `CITATION.cff` | Citation metadata (authors, license, release date, keywords) |
| `app.py` | Tables declared as Python classes and `@pxt.query` functions |
| `data/feed/tick_01.json` | Sample data |
| `data/feed/tick_02.json` | Sample data |
| `data/feed/tick_03.json` | Sample data |
| `data/feed/tick_04.json` | Sample data |
| `data/make_feed.py` | Regenerate the sample feed: three rinks, four scheduled ticks 6 hours apart (deterministic seed) |
| `data/rinks.jsonl` | Sample data |
| `export_training.py` | Export the ice checks as training data (follows the Pixeltable 'Export data for ML training' recipe) |
| `pipeline.py` | Scheduled ingest for the ice rink resurfacing log |
| `pixeltable.toml` | Project config: the local database plus a Pixeltable Cloud database (sizing, deploy excludes) |
| `udfs.py` | Pixeltable UDFs (`@pxt.udf`) in their own importable module, imported by `app.py` |
| `requirements.txt` / `pyproject.toml` | Dependencies (`pixeltable>=0.7.27`) |

**Tables**

| Table | Stored columns | Computed columns |
|-------|---------|------------------|
| `rinks` | `rink_id`, `name`, `tz`, `deep_clean_every_days`, `last_deep_clean` | `next_deep_clean`, `next_deep_clean_label`, `next_deep_clean_week` |
| `ice_checks` | `check_id`, `rink_id`, `checked_at`, `thickness_mm`, `surface_temp_c`, `skaters`, `tick_id` | `rink_tz`, `local_time`, `local_date`, `local_weekday`, `iso_week`, `condition`, `deep_clean_on` |
| `resurfacings` | `resurface_id`, `rink_id`, `started_at`, `finished_at`, `driver`, `tick_id` | `rink_tz`, `duration_s`, `local_date` |
| `ticks` | `tick_id`, `ran_at`, `finished_at`, `feed_file`, `rows_in`, `rows_inserted`, `rows_skipped`, `target` | `ran_on`, `took_s` |

## Run in your browser (GitHub Codespaces)

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/pierrebrunelle/pixeltable-ice-rink-resurfacing?quickstart=1)

1. Click **Open in GitHub Codespaces** above (or [this link](https://codespaces.new/pierrebrunelle/pixeltable-ice-rink-resurfacing?quickstart=1)). The dev container installs Python 3.12 and `pixeltable>=0.7.27` from `requirements.txt`.
2. In the codespace terminal, create the tables, seed them and run the app:

   ```bash
   pxt schema update app.py rink
   python pipeline.py rink --interval 1    # play the four scheduled ticks, then print the rollup
   python pipeline.py rink                 # replay: every batch is skipped, nothing is inserted twice
   pxt rows rink/ticks                     # the run ledger: rows in / inserted / skipped per tick
   pxt history rink/ice_checks             # one table version per tick
   python export_training.py rink          # Parquet export + a PyTorch DataLoader over the same query
   ```


## Quickstart

Requires Python 3.11+ and `pixeltable>=0.7.27`.

```bash
git clone https://github.com/pierrebrunelle/pixeltable-ice-rink-resurfacing.git
cd pixeltable-ice-rink-resurfacing
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Create the tables in a local catalog directory named `rink`
pxt schema update app.py rink

python pipeline.py rink --interval 1    # play the four scheduled ticks, then print the rollup
python pipeline.py rink                 # replay: every batch is skipped, nothing is inserted twice
pxt rows rink/ticks                     # the run ledger: rows in / inserted / skipped per tick
pxt history rink/ice_checks             # one table version per tick
python export_training.py rink          # Parquet export + a PyTorch DataLoader over the same query
```

## Deploy to Pixeltable Cloud

The same `app.py` runs on [Pixeltable Cloud](https://pixeltable.com). Sign in (or get a free trial database with `pxt new`), point the second database entry in `pixeltable.toml` at your own database, then deploy:

```bash
pxt login                       # or: export PIXELTABLE_API_KEY=<your-api-key>
# edit pixeltable.toml: name = 'pxt://<your-org>:<your-db>'
pxt db update pxt://<your-org>:<your-db>                 # build the image and upload the project
pxt schema update app.py pxt://<your-org>:<your-db>       # create the tables at the database root (no per-app folder)
```

Keep keys in environment variables or `pxt secret set`, never in code.

## Code walkthrough

**1. Business logic is plain Python, in `udfs.py`.** A `@pxt.udf` function can be used as a column expression. Pixeltable records UDFs by module path (`udfs.ice_condition`), so they live in their own importable module rather than inline in the app: the daemon, serving workers and Pixeltable Cloud import it again by that path.

```python
# udfs.py
@pxt.udf
def ice_condition(thickness_mm: float, surface_temp_c: float, skaters: int) -> str:
    """Classify one ice check: 'close' (too thin), 'resurface' (soft or chewed up) or 'ok'."""
    if thickness_mm < MIN_THICKNESS_MM:
        return 'close'
    if surface_temp_c > MAX_SURFACE_TEMP_C or skaters >= SKATERS_PER_FLOOD:
        return 'resurface'
    return 'ok'
```

**2. Tables are Python classes (`app.py`).** Annotated attributes are stored columns; attributes assigned an expression are **computed columns** (`rink_tz`, `local_time`, `local_date`, `local_weekday`, `iso_week`, `condition`, `deep_clean_on`), evaluated incrementally on every insert or update and recomputed when their inputs change.

```python
# app.py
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
```

**3. Queries are functions (`app.py`).** `@pxt.query` wraps a Pixeltable query so it can be called from Python or exposed as a route:

```python
# app.py
@pxt.query
def rink_tz(rink_id: str) -> pxt.Query:
    return Rinks.where(Rinks.rink_id == rink_id).select(Rinks.tz).limit(1)
```

## Learn more

- 🌐 Website: https://pixeltable.com
- 📚 Docs: https://docs.pixeltable.com
- 💻 Source: https://github.com/pixeltable/pixeltable (⭐ star it if Pixeltable is useful to you)
- 📦 PyPI: https://pypi.org/project/pixeltable/
- 🧩 More example apps: https://pierrebrunelle.github.io/awesome-pixeltable-apps/

**[More Pixeltable example apps →](https://pierrebrunelle.github.io/awesome-pixeltable-apps/)**

---

<sub>Built as part of a daily series of Pixeltable example apps · Pixeltable 0.7.27 · Python, incremental computed columns · Licensed under Apache-2.0.</sub>
