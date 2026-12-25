# Skills, where they are, and what they did

| Skill | Where | Measured effect |
|---|---|---|
| Polite, resumable fetching (one request at a time per site, retries, Eurostat's ticket queue) | `pipeline/web.py`, `pipeline/fetch.py` | 92 files, none refused or lost; two sites side by side |
| Raw snapshots, never overwritten | `pipeline/store.py` | 2.2 million numbers in 14 MB; asking again for 2012 and 2013 stored nothing new |
| Data contracts per source | `contracts/*.yml`, `pipeline/contracts.py` | 15 contracts; a broken file is set aside and the last good one stays (tested) |
| Fetch only what changed, refill the past | `pipeline/fetch.py` (`wanted`, `--years`) | first download about 15 min, weekly fetch 5 to 13 s |
| Postgres | `pipeline/load.py`, `docker-compose.yml` | second load adds 0 rows |
| dbt models and tests | `dbt/` | 13 models, 21 tests; caught the 2018 table that is 4.3 times too high |
| Revisions of official figures | `dbt/models/marts/revisions.sql`, `first_vs_final.sql` | 2025: the first months were EUR 7.5m below the final year; 2023: EUR 459m below |
| Mirror statistics | `dbt/models/marts/mirror_year.sql` | partners report 0.94 of Kosovo's own figure (median of 344 products) |
| Airflow in Docker | `dags/import_gap.py`, `Dockerfile` | 5 steps, 58 s, about 1 GB of memory |
| Scheduled GitHub Actions | `.github/workflows/weekly.yml` | 96 s a week |
| Test on the past without looking ahead | `pipeline/rank.py`, `tests/test_pipeline.py` | 36 of 50 against 34 for largest imports (not a clear win) and 19 by chance |

**Did not help:** the "related goods" signal (0 points when learned). Learned points were clearly ahead on the development years and only level with the simple list on the test year.
