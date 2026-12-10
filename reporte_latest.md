# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 20:55:10
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-10 01:55:09] [INFO] ============================================================
[2026-12-10 01:55:09] [INFO] NBA Betting Pipeline
[2026-12-10 01:55:09] [INFO] Dates: daily_update
[2026-12-10 01:55:09] [INFO] ============================================================
[2026-12-10 01:55:09] [INFO] ----------------------------------------
[2026-12-10 01:55:09] [INFO] STAGE: Data Collection
[2026-12-10 01:55:09] [INFO] ----------------------------------------
[2026-12-10 01:55:09] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-10 01:55:09] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-10 01:55:09] [INFO] Starting Odds API data collection...
[2026-12-10 01:55:09] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-10 01:55:09] [INFO] Starting NBA Stats collection (dates=daily_update)...
[2026-12-10 01:55:10] [ERROR] NBA Stats collection failed: name '_IN_CI' is not defined
[2026-12-10 01:55:10] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-10 01:55:10] [INFO] ----------------------------------------
[2026-12-10 01:55:10] [INFO] STAGE: ETL Pipeline
[2026-12-10 01:55:10] [INFO] ----------------------------------------
[2026-12-10 01:55:10] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  Loaded 0 games
  Loaded 0 stat records from 4 tables
[2026-12-10 01:55:10] [ERROR] ETL pipeline failed: No objects to concatenate
[2026-12-10 01:55:10] [ERROR] ETL failed - aborting pipeline
```
