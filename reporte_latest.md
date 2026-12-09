# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 16:43:44
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-09 21:43:43] [INFO] ============================================================
[2026-12-09 21:43:43] [INFO] NBA Betting Pipeline
[2026-12-09 21:43:43] [INFO] Dates: daily_update
[2026-12-09 21:43:43] [INFO] ============================================================
[2026-12-09 21:43:43] [INFO] ----------------------------------------
[2026-12-09 21:43:43] [INFO] STAGE: Data Collection
[2026-12-09 21:43:43] [INFO] ----------------------------------------
[2026-12-09 21:43:43] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-09 21:43:43] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-09 21:43:43] [INFO] Starting Odds API data collection...
[2026-12-09 21:43:43] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-09 21:43:43] [INFO] Starting NBA Stats collection (dates=daily_update)...
[2026-12-09 21:43:44] [ERROR] NBA Stats collection failed: No module named 'nba_api'
[2026-12-09 21:43:44] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-09 21:43:44] [INFO] ----------------------------------------
[2026-12-09 21:43:44] [INFO] STAGE: ETL Pipeline
[2026-12-09 21:43:44] [INFO] ----------------------------------------
[2026-12-09 21:43:44] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
[2026-12-09 21:43:44] [ERROR] ETL pipeline failed: No module named 'sqlalchemy'
[2026-12-09 21:43:44] [ERROR] ETL failed - aborting pipeline
```
