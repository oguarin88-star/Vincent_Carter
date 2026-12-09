# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 18:14:10
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-09 23:03:35] [INFO] ============================================================
[2026-12-09 23:03:35] [INFO] NBA Betting Pipeline
[2026-12-09 23:03:35] [INFO] Dates: daily_update
[2026-12-09 23:03:35] [INFO] ============================================================
[2026-12-09 23:03:35] [INFO] ----------------------------------------
[2026-12-09 23:03:35] [INFO] STAGE: Data Collection
[2026-12-09 23:03:35] [INFO] ----------------------------------------
[2026-12-09 23:03:35] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-09 23:03:35] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-09 23:03:35] [INFO] Starting Odds API data collection...
[2026-12-09 23:03:35] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-09 23:03:35] [INFO] Starting NBA Stats collection (dates=daily_update)...
Warning: could not get existing dates: (sqlite3.OperationalError) no such table: team_nbastats_general_traditional
[SQL: SELECT DISTINCT substr(to_date, 1, 10) FROM team_nbastats_general_traditional WHERE season = ?]
[parameters: ('2026-2027',)]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
Warning: could not get existing dates: (sqlite3.OperationalError) no such table: team_nbastats_general_advanced
[SQL: SELECT DISTINCT substr(to_date, 1, 10) FROM team_nbastats_general_advanced WHERE season = ?]
[parameters: ('2026-2027',)]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
[2026-12-09 23:14:10] [ERROR] NBA Stats collection failed: 3 failed requests in a row (likely NBA API throttling) - stopping
[2026-12-09 23:14:10] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-09 23:14:10] [INFO] ----------------------------------------
[2026-12-09 23:14:10] [INFO] STAGE: ETL Pipeline
[2026-12-09 23:14:10] [INFO] ----------------------------------------
[2026-12-09 23:14:10] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  ERROR: Failed to load game data
[2026-12-09 23:14:10] [ERROR] ETL pipeline failed: Execution failed on sql 'SELECT game_id, game_datetime, home_team, away_team, open_line, home_score, away_score, game_completed FROM games WHERE game_datetime >= :start_date AND game_datetime < :end_date': (sqlite3.OperationalError) no such table: games
[SQL: SELECT game_id, game_datetime, home_team, away_team, open_line, home_score, away_score, game_completed FROM games WHERE game_datetime >= ? AND game_datetime < ?]
[parameters: ('2023-09-01', '2026-12-11')]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
[2026-12-09 23:14:10] [ERROR] ETL failed - aborting pipeline
```
