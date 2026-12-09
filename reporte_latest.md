# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 16:37:16
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-09 21:37:15] [INFO] ============================================================
[2026-12-09 21:37:15] [INFO] NBA Betting Pipeline
[2026-12-09 21:37:15] [INFO] Dates: daily_update
[2026-12-09 21:37:15] [INFO] ============================================================
[2026-12-09 21:37:15] [INFO] ----------------------------------------
[2026-12-09 21:37:15] [INFO] STAGE: Data Collection
[2026-12-09 21:37:15] [INFO] ----------------------------------------
[2026-12-09 21:37:15] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-09 21:37:15] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-09 21:37:15] [INFO] Starting Odds API data collection...
[2026-12-09 21:37:15] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-09 21:37:15] [INFO] Starting NBA Stats collection (dates=daily_update)...
[2026-12-09 21:37:16] [ERROR] NBA Stats collection failed: No module named 'nba_api'
[2026-12-09 21:37:16] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-09 21:37:16] [INFO] ----------------------------------------
[2026-12-09 21:37:16] [INFO] STAGE: ETL Pipeline
[2026-12-09 21:37:16] [INFO] ----------------------------------------
[2026-12-09 21:37:16] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
[2026-12-09 21:37:16] [ERROR] ETL pipeline failed: No module named 'sqlalchemy'
[2026-12-09 21:37:16] [ERROR] ETL failed - aborting pipeline
```
