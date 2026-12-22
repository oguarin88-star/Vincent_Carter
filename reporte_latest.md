# Reporte Diario NBA (2026-12-22)

- **Actualizado (COT):** 2026-12-22 16:56:19
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-22 21:45:43] [INFO] ============================================================
[2026-12-22 21:45:43] [INFO] NBA Betting Pipeline
[2026-12-22 21:45:43] [INFO] Dates: daily_update
[2026-12-22 21:45:43] [INFO] ============================================================
[2026-12-22 21:45:43] [INFO] ----------------------------------------
[2026-12-22 21:45:43] [INFO] STAGE: Data Collection
[2026-12-22 21:45:43] [INFO] ----------------------------------------
[2026-12-22 21:45:43] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-22 21:45:43] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-22 21:45:43] [INFO] Starting Odds API data collection...
[2026-12-22 21:45:43] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-22 21:45:43] [INFO] Starting NBA Stats collection (dates=daily_update)...
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
[2026-12-22 21:56:19] [ERROR] NBA Stats collection failed: 3 failed requests in a row (likely NBA API throttling) - stopping
[2026-12-22 21:56:19] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-22 21:56:19] [INFO] ----------------------------------------
[2026-12-22 21:56:19] [INFO] STAGE: ETL Pipeline
[2026-12-22 21:56:19] [INFO] ----------------------------------------
[2026-12-22 21:56:19] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  Loaded 4517 games
  Loaded 36376 stat records from 4 tables
[2026-12-22 21:56:19] [ERROR] ETL pipeline failed: '<' not supported between instances of 'numpy.dtypes.DateTime64DType' and 'StringDtype'
[2026-12-22 21:56:19] [ERROR] ETL failed - aborting pipeline
```
