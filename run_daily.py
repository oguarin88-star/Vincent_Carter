from datetime import datetime
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

from pipeline import (
    BASE_METRICS,
    FEATURE_COLS,
    imprimir_cartelera_organizada,
    main,
    MIN_APUESTA_CODERE,
    PRESUPUESTO_JORNADA_DEFAULT,
    RIDGE_ALPHA,
    ROLL_COLS,
)

BASE_DIR = Path(__file__).resolve().parent


def resolver_fecha() -> str:
    env_date = (os.getenv("FECHA_OBJETIVO") or "").strip()
    if env_date:
        return env_date
    return datetime.now(ZoneInfo("America/Bogota")).strftime("%Y-%m-%d")


def resolver_presupuesto() -> float:
    raw = (os.getenv("PRESUPUESTO_JORNADA") or "").strip()
    if not raw:
        return float(PRESUPUESTO_JORNADA_DEFAULT)
    limpio = raw.replace("$", "").replace(",", "").replace(".", "").strip()
    return float(limpio)


if __name__ == "__main__":
    fecha = resolver_fecha()
    presupuesto = resolver_presupuesto()
    api_key = (os.getenv("ODDS_API_KEY") or "").strip() or None

    res = main(
        fecha_objetivo=fecha,
        team_pq=str(BASE_DIR / "nba_team_gamelogs_2010_2027.parquet"),
        player_pq=str(BASE_DIR / "nba_player_gamelogs_2010_2027.parquet"),
        injury_pq=str(BASE_DIR / "nba_injuries_2010_2027.parquet"),
        bets_log_pq=str(BASE_DIR / "nba_apuestas_log.parquet"),
        base_metrics=BASE_METRICS,
        roll_cols=ROLL_COLS,
        feature_cols=FEATURE_COLS,
        presupuesto_jornada=presupuesto,
        min_apuesta=MIN_APUESTA_CODERE,
        ridge_alpha=RIDGE_ALPHA,
        odds_api_key=api_key,
        use_cache=False,
        auto_fetch_espn=True,
    )

    imprimir_cartelera_organizada(res["picks"], fecha)

    picks_records = (
        res["picks"].to_dict(orient="records")
        if res["picks"] is not None and not res["picks"].empty
        else []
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
                "sigma_final": round(float(res["trainer"].sigma_final), 4),
                "picks": picks_records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )
    print(f"\n[OK] Exportado {out_json.name} con {len(picks_records)} filas.")
