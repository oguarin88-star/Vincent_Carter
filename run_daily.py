from datetime import datetime
import inspect
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

import pipeline

BASE_DIR = Path(__file__).resolve().parent


def resolver_fecha() -> str:
    env_date = (os.getenv("FECHA_OBJETIVO") or "").strip()
    if env_date:
        return env_date
    return datetime.now(ZoneInfo("America/Bogota")).strftime("%Y-%m-%d")


def resolver_presupuesto() -> float:
    raw = (os.getenv("PRESUPUESTO_JORNADA") or "").strip()
    if not raw:
        return float(getattr(pipeline, "PRESUPUESTO_JORNADA_DEFAULT", 2000.0))
    limpio = raw.replace("$", "").replace(",", "").replace(".", "").strip()
    return float(limpio)


if __name__ == "__main__":
    fecha = resolver_fecha()
    presupuesto = resolver_presupuesto()
    api_key = (os.getenv("ODDS_API_KEY") or "").strip() or None

    kwargs_candidatos = {
        "fecha_objetivo": fecha,
        "team_pq": str(BASE_DIR / "nba_team_gamelogs_2010_2027.parquet"),
        "player_pq": str(BASE_DIR / "nba_player_gamelogs_2010_2027.parquet"),
        "injury_pq": str(BASE_DIR / "nba_injuries_2010_2027.parquet"),
        "bets_log_pq": str(BASE_DIR / "nba_apuestas_log.parquet"),
        "presupuesto_jornada": presupuesto,
        "min_apuesta": getattr(pipeline, "MIN_APUESTA_CODERE", 1000.0),
        "ridge_alpha": getattr(pipeline, "RIDGE_ALPHA", 10.0),
        "odds_api_key": api_key,
        "use_cache": False,
        "auto_fetch_espn": True,
    }

    for attr in ("BASE_METRICS", "ROLL_COLS", "FEATURE_COLS"):
        if hasattr(pipeline, attr):
            kwargs_candidatos[attr.lower()] = getattr(pipeline, attr)

    sig = inspect.signature(pipeline.main)
    kwargs_validos = {
        k: v for k, v in kwargs_candidatos.items() if k in sig.parameters
    }

    res = pipeline.main(**kwargs_validos)

    picks_df = res.get("picks") if isinstance(res, dict) else None
    if hasattr(pipeline, "imprimir_cartelera_organizada"):
        pipeline.imprimir_cartelera_organizada(picks_df, fecha)

    picks_records = (
        picks_df.to_dict(orient="records")
        if picks_df is not None and not picks_df.empty
        else []
    )

    trainer = res.get("trainer") if isinstance(res, dict) else None
    sigma_val = (
        round(float(trainer.sigma_final), 4)
        if trainer is not None and hasattr(trainer, "sigma_final")
        else None
    )

    out_json = BASE_DIR / "picks_latest.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fecha_objetivo": fecha,
                "actualizado_cot": datetime.now(ZoneInfo("America/Bogota")).strftime(
                    "%Y-%m-%d %H:%M:%S"
                ),
                "presupuesto_jornada": presupuesto,
                "sigma_final": sigma_val,
                "picks": picks_records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\n[OK] Exportado {out_json.name} con {len(picks_records)} filas.")
