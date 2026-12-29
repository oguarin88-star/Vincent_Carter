# Reporte Diario NBA (2026-12-29)

- **Actualizado (COT):** 2026-12-29 14:49:36
- **Presupuesto jornada:** $3,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-29 19:49:10] [INFO] ============================================================
[2026-12-29 19:49:10] [INFO] NBA Betting Pipeline
[2026-12-29 19:49:10] [INFO] Dates: daily_update
[2026-12-29 19:49:10] [INFO] ============================================================
[2026-12-29 19:49:10] [INFO] ----------------------------------------
[2026-12-29 19:49:10] [INFO] STAGE: Data Collection
[2026-12-29 19:49:10] [INFO] ----------------------------------------
[2026-12-29 19:49:10] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-29 19:49:11] [WARN] Covers collection failed; continuing without Covers scrape.
[2026-12-29 19:49:11] [INFO] Starting Odds API data collection...
  [Odds API] Guardados 9 juegos en data/odds_cache_2026-12-29.json
[2026-12-29 19:49:12] [INFO] Odds API collection complete
[2026-12-29 19:49:12] [INFO] Starting NBA Stats collection (dates=daily_update)...
API Error (after 1 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=10)
[2026-12-29 19:49:23] [ERROR] NBA Stats collection failed: 1 failed requests in a row (likely NBA API throttling) - stopping
  [Fallback] Usando caché local: nba_team_gamelogs_2010_2027.parquet (44639 filas)
[2026-12-29 19:49:23] [WARNING] NBA Stats fallback status: fallback_parquet (44639 rows)
[2026-12-29 19:49:23] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-29 19:49:23] [INFO] ----------------------------------------
[2026-12-29 19:49:23] [INFO] STAGE: ETL Pipeline
[2026-12-29 19:49:23] [INFO] ----------------------------------------
[2026-12-29 19:49:23] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  Loaded 4517 games
  Loaded 36376 stat records from 4 tables
  Created 89 features for 4517 games
[2026-12-29 19:49:35] [INFO] ETL pipeline complete
[2026-12-29 19:49:35] [INFO] ----------------------------------------
[2026-12-29 19:49:35] [INFO] STAGE: Predictions
[2026-12-29 19:49:35] [INFO] ----------------------------------------
[2026-12-29 19:49:35] [INFO] Starting predictions (2026-12-28 to 2026-12-30)...
[2026-12-29 19:49:36] [INFO] Predictions complete
[2026-12-29 19:49:36] [INFO] ============================================================
[2026-12-29 19:49:36] [INFO] Pipeline completed successfully!
[2026-12-29 19:49:36] [INFO] ============================================================
```
