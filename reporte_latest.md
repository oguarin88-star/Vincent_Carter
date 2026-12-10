# Reporte Diario NBA (2026-12-09)

- **Actualizado (COT):** 2026-12-09 21:31:48
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[2026-12-10 02:21:12] [INFO] ============================================================
[2026-12-10 02:21:12] [INFO] NBA Betting Pipeline
[2026-12-10 02:21:12] [INFO] Dates: daily_update
[2026-12-10 02:21:12] [INFO] ============================================================
[2026-12-10 02:21:12] [INFO] ----------------------------------------
[2026-12-10 02:21:12] [INFO] STAGE: Data Collection
[2026-12-10 02:21:12] [INFO] ----------------------------------------
[2026-12-10 02:21:12] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-10 02:21:12] [WARN] Covers spider directory not found (/home/runner/work/Vincent_Carter/src/data_sources/game); skipping Covers collection.
[2026-12-10 02:21:12] [INFO] Starting Odds API data collection...
[2026-12-10 02:21:12] [WARNING] Odds API collection failed (non-critical): No module named 'src.data_sources.game.odds_api'
[2026-12-10 02:21:12] [INFO] Starting NBA Stats collection (dates=daily_update)...
Warning: could not get existing dates: (sqlite3.OperationalError) no such column: season
[SQL: SELECT DISTINCT substr(to_date, 1, 10) FROM team_nbastats_general_traditional WHERE season = ?]
[parameters: ('2026-2027',)]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
Warning: could not get existing dates: (sqlite3.OperationalError) no such column: season
[SQL: SELECT DISTINCT substr(to_date, 1, 10) FROM team_nbastats_general_advanced WHERE season = ?]
[parameters: ('2026-2027',)]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
  Retry 1/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
  Retry 2/3 after error: HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
API Error (after 3 retries): HTTPSConnectionPool(host='stats.nba.com', port=443): Read timed out. (read timeout=30)
[2026-12-10 02:31:48] [ERROR] NBA Stats collection failed: 3 failed requests in a row (likely NBA API throttling) - stopping
[2026-12-10 02:31:48] [WARNING] NBA Stats collection failed - continuing with existing data
[2026-12-10 02:31:48] [INFO] ----------------------------------------
[2026-12-10 02:31:48] [INFO] STAGE: ETL Pipeline
[2026-12-10 02:31:48] [INFO] ----------------------------------------
[2026-12-10 02:31:48] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  Loaded 4517 games
  ERROR: Failed to load team_nbastats_general_opponent
[2026-12-10 02:31:48] [ERROR] ETL pipeline failed: Execution failed on sql 'SELECT team_name, to_date, games, opp_fgm, opp_fga, opp_fg_pct, opp_fg3m, opp_fg3a, opp_fg3_pct, opp_ftm, opp_fta, opp_ft_pct, opp_oreb, opp_dreb, opp_reb, opp_ast, opp_tov, opp_stl, opp_blk, opp_blka, opp_pf, opp_pfd, opp_pts, plus_minus FROM team_nbastats_general_opponent WHERE to_date >= :start_date AND to_date < :end_date': (sqlite3.OperationalError) no such column: opp_fgm
[SQL: SELECT team_name, to_date, games, opp_fgm, opp_fga, opp_fg_pct, opp_fg3m, opp_fg3a, opp_fg3_pct, opp_ftm, opp_fta, opp_ft_pct, opp_oreb, opp_dreb, opp_reb, opp_ast, opp_tov, opp_stl, opp_blk, opp_blka, opp_pf, opp_pfd, opp_pts, plus_minus FROM team_nbastats_general_opponent WHERE to_date >= ? AND to_date < ?]
[parameters: ('2023-09-01', '2026-12-11')]
(Background on this error at: https://sqlalche.me/e/21/e3q8)
[2026-12-10 02:31:48] [ERROR] ETL failed - aborting pipeline
```
