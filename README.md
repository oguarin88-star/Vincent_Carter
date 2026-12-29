# Vincent_Carter — Pipeline Diario NBA

Pipeline automatizado de ingeniería de datos, ETL, modelado y seguimiento de predicciones NBA con ejecución diaria en GitHub Actions.

## Arquitectura del repositorio

```text
Vincent_Carter/
├── .github/workflows/daily_nba.yml   # Orquestación diaria (cron 17:00 UTC / manual)
├── src/
│   ├── config.py                     # Configuración de equipos, fechas NBA y modelos
│   ├── database.py / database_orm.py # Acceso SQLite/SQLAlchemy
│   ├── pipeline.py                   # Orquestador de recolección, ETL y predicciones
│   ├── data_sources/
│   │   ├── game/                     # Odds API + spider de Covers.com (Scrapy)
│   │   └── team/                     # nbastats_fetcher.py (con fallback local)
│   ├── etl/                          # main_etl.py y feature_creation.py
│   ├── modeling/                     # trainer.py y train_models.py
│   ├── predictions/                  # generator.py y backfill_predictions.py
│   ├── betting/                      # Gestión de banca y log de apuestas
│   ├── utils/                        # Utilidades de fechas, fuentes y modelado
│   └── visualization/                # Scripts de gráficas de precisión/Vegas
├── data/                             # Archivos .parquet, caché de momios y DuckDB
├── notebooks/                        # Exploratory_Analysis.ipynb
├── docs/                             # Manuales y licencias de referencia
├── tests/                            # Smoke tests (imports y normalización de fechas)
├── run_daily.py                      # Entrypoint diario (genera picks/reporte/summary)
├── seed_ci_db.py                     # Inicializa SQLite ligero en CI desde data/*.parquet
└── src_compat.py                     # Capa de compatibilidad para imports `src.*`
```

## Variables de entorno y secretos

- `ODDS_API_KEY`: clave de [The Odds API](https://the-odds-api.com/) para descarga de momios en vivo (opcional; si no está presente se omite sin romper el flujo).
- `FECHA_OBJETIVO`: fecha objetivo `YYYY-MM-DD` (por defecto hoy en zona horaria `America/Bogota`).
- `PRESUPUESTO_JORNADA`: presupuesto en COP (por defecto `2000`).
- `DRY_RUN=1`: ejecuta en modo seguro omitiendo llamadas externas a `stats.nba.com`.

## Ejecución local

```bash
export PYTHONPATH=".:./src"
python -m compileall -q src tests
python seed_ci_db.py
python run_daily.py --dry-run
```

## Automatización (`daily_nba.yml`)

1. Ejecuta `compileall` sobre `src/` y `tests/`.
2. Inicializa `data/nba_betting.db` desde los archivos `data/*.parquet`.
3. Corre `python run_daily.py` y actualiza `picks_latest.json`, `reporte_latest.md` y `run_summary.json`.
4. Hace `git pull --rebase --autostash origin main` antes del `push` y **no sobrescribe `data/nba_apuestas_log.parquet`** para proteger liquidaciones manuales.

## Licencias y atribución de datos

- **Código del repositorio:** licencia `MIT` (ver `LICENSE`).
- **Metadatos de dataset referenciados:** `dataset-metadata.json` corresponde al dataset público de Kaggle `wyattowalsh/basketball` bajo licencia `CC-BY-SA-4.0`.
