import src_compat  # noqa: F401
from contextlib import redirect_stdout
from datetime import datetime
import inspect
import io
import json
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

import pipeline

BASE_DIR = Path(__file__).resolve().parent


class TeeOutput:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)

    def flush(self):
        for s in self.streams:
            s.flush()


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


def extraer_sigma(res, log_text: str):
    if isinstance(res, dict):
        if "sigma_final" in res and res["sigma_final"] is not None:
            return round(float(res["sigma_final"]), 4)
        trainer = res.get("trainer")
        if trainer is not None and hasattr(trainer, "sigma_final"):
            return round(float(trainer.sigma_final), 4)
    match = re.search(r"sigma_final\s*=\s*([0-9.]+)", log_text)
    if match:
        return round(float(match.group(1)), 4)
    return None


if __name__ == "__main__":
    fecha = resolver_fecha()
    presupuesto = resolver_presupuesto()
    api_key = (os.getenv("ODDS_API_KEY") or "").strip() or None

    buffer = io.StringIO()
    tee = TeeOutput(sys.stdout, buffer)

    with redirect_stdout(tee):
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

    log_completo = buffer.getvalue()
    actualizado_cot = datetime.now(ZoneInfo("America/Bogota")).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    sigma_val = extraer_sigma(res, log_completo)

    picks_records = (
        picks_df.to_dict(orient="records")
        if picks_df is not None and not picks_df.empty
        else []
    )

    out_json = BASE_DIR / "picks_latest.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fecha_objetivo": fecha,
                "actualizado_cot": actualizado_cot,
                "presupuesto_jornada": presupuesto,
                "sigma_final": sigma_val,
                "picks": picks_records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    out_md = BASE_DIR / "reporte_latest.md"
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(f"# Reporte Diario NBA ({fecha})\n\n")
        f.write(f"- **Actualizado (COT):** {actualizado_cot}\n")
        f.write(f"- **Presupuesto jornada:** ${presupuesto:,.0f} COP\n")
        f.write(f"- **Sigma final:** {sigma_val}\n")
        f.write(f"- **Picks recomendados:** {len(picks_records)}\n\n")
        f.write("## Auditoría y Salida del Pipeline\n\n```text\n")
        f.write(log_completo.strip())
        f.write("\n```\n")

    print(f"\n[OK] Exportados {out_json.name} y {out_md.name} ({len(picks_records)} picks).")
