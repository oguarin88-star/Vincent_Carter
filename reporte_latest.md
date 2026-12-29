# Reporte Diario NBA (2026-12-29)

- **Actualizado (COT):** 2026-12-29 14:13:06
- **Presupuesto jornada:** $2,000 COP
- **Sigma final:** None
- **Picks recomendados:** 0

## Auditoría y Salida del Pipeline

```text
[DRY-RUN] Ejecutando validacion segura para fecha=2026-12-29, presupuesto=2000.0
[2026-12-29 19:12:48] [INFO] ============================================================
[2026-12-29 19:12:48] [INFO] NBA Betting Pipeline
[2026-12-29 19:12:48] [INFO] Dates: daily_update
[2026-12-29 19:12:48] [INFO] ============================================================
[2026-12-29 19:12:48] [INFO] ----------------------------------------
[2026-12-29 19:12:48] [INFO] STAGE: Data Collection
[2026-12-29 19:12:48] [INFO] ----------------------------------------
[2026-12-29 19:12:48] [INFO] Starting Covers.com data collection (dates=daily_update)...
[2026-12-29 19:12:48] [WARN] Covers collection failed; continuing without Covers scrape.
[2026-12-29 19:12:48] [INFO] Skipping Odds API (--skip-odds-api flag set)
[2026-12-29 19:12:48] [INFO] Skipping NBA Stats (--skip-nbastats flag set)
[2026-12-29 19:12:48] [INFO] ----------------------------------------
[2026-12-29 19:12:48] [INFO] STAGE: ETL Pipeline
[2026-12-29 19:12:48] [INFO] ----------------------------------------
[2026-12-29 19:12:48] [INFO] Starting ETL pipeline (start_date=2023-09-01)...
  Loaded 4517 games
  Loaded 36376 stat records from 4 tables
  Created 89 features for 4517 games
[2026-12-29 19:13:05] [INFO] ETL pipeline complete
[2026-12-29 19:13:05] [INFO] ----------------------------------------
[2026-12-29 19:13:05] [INFO] STAGE: Predictions
[2026-12-29 19:13:05] [INFO] ----------------------------------------
[2026-12-29 19:13:05] [INFO] Starting predictions (2026-12-28 to 2026-12-30)...
[2026-12-29 19:13:06] [INFO] Predictions complete
[2026-12-29 19:13:06] [INFO] ============================================================
[2026-12-29 19:13:06] [INFO] Pipeline completed successfully!
[2026-12-29 19:13:06] [INFO] ============================================================
```
