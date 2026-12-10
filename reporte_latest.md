# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 20:46:39
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-10 01:46:38] [INFO] ============================================================
[2026-12-10 01:46:38] [INFO] NBA Betting Pipeline
[2026-12-10 01:46:38] [INFO] Dates: daily_update
[2026-12-10 01:46:38] [INFO] ============================================================
[2026-12-10 01:46:38] [INFO] ----------------------------------------
[2026-12-10 01:46:38] [INFO] STAGE: Data Collection
[2026-12-10 01:46:38] [INFO] ----------------------------------------
[2026-12-10 01:46:38] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-10 01:46:38] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-10 01:46:38] [INFO] Starting Odds API data collection...
[2026-12-10 01:46:38] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-10 01:46:38] [INFO] Starting NBA Stats collection (dates=daily_update)...
[2026-12-10 01:46:38] [ERROR] NBA Stats collection failed: expected an indented block after class definition on line 141 (nbastats_fetcher.py, line 142)
[2026-12-10 01:46:38] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-10 01:46:38] [INFO] ----------------------------------------
[2026-12-10 01:46:38] [INFO] STAGE: ETL Pipeline
[2026-12-10 01:46:38] [INFO] ----------------------------------------
[2026-12-10 01:46:38] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
[2026-12-10 01:46:39] [ERROR] ETL pipeline failed: unexpected indent (database.py, line 60)
[2026-12-10 01:46:39] [ERROR] ETL failed - aborting pipeline
```
