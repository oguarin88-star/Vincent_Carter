import src_compat  # noqa: F401
from contextlib import redirect_stdout
from datetime import datetime, timezone
import inspect
import io
import json
import os
from pathlib import Path
import re
import sys
import time
from zoneinfo import ZoneInfo

from src import pipeline

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


class TeeOutput:
    def __init__(self, *streams):
        self.streams = streams

    def write(self, data):
        for s in self.streams:
            s.write(data)

    def flush(self):
        for s in self.streams:
            s.flush()


def _resolve_data_file(filename: str) -> str:
    candidate = DATA_DIR / filename
    if candidate.exists():
        return str(candidate)
    return str(BASE_DIR / filename)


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
    dry_run = ("--dry-run" in sys.argv) or (os.getenv("DRY_RUN") == "1")
    skip_nbastats = ("--skip-nbastats" in sys.argv) or dry_run

    t0 = time.monotonic()
    started_at_utc = datetime.now(timezone.utc).isoformat()
    fecha = resolver_fecha()
    presupuesto = resolver_presupuesto()
    api_key = (os.getenv("ODDS_API_KEY") or "").strip() or None

    buffer = io.StringIO()
    tee = TeeOutput(sys.stdout, buffer)
    errors: list[str] = []
    exit_code = 0
    res = None

    with redirect_stdout(tee):
        try:
            if dry_run:
                print(f"[DRY-RUN] Ejecutando validacion segura para fecha={fecha}, presupuesto={presupuesto}")
            ok = pipeline.run_pipeline(
                dates="daily_update",
                stage="all",
                skip_odds_api=dry_run and not api_key,
                skip_nbastats=skip_nbastats,
                etl_start_date="2023-09-01",
            )
            res = {"ok": bool(ok), "picks": None}
            exit_code = 0 if ok else 1
        except Exception as exc:
            errors.append(str(exc))
            print(f"[ERROR] run_daily failure: {exc}")
            exit_code = 1

    duration_s = round(time.monotonic() - t0, 3)
    log_completo = buffer.getvalue()
    actualizado_cot = datetime.now(ZoneInfo("America/Bogota")).strftime(
        "%Y-%m-%d %H:%M:%S"
    )
    sigma_val = extraer_sigma(res, log_completo)

    picks_df = res.get("picks") if isinstance(res, dict) else None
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

    # Update run_summary.json with real execution metrics
    summary_path = BASE_DIR / "run_summary.json"
    summary_payload = {
        "mode": "dry_run" if dry_run else "daily",
        "started_at": started_at_utc,
        "duration_seconds": duration_s,
        "discoveries": {
            "fecha_objetivo": fecha,
            "odds_api_configured": bool(api_key),
            "skip_nbastats": skip_nbastats,
        },
        "patterns": [],
        "totals": {
            "succeeded": 1 if exit_code == 0 else 0,
            "failed": 0 if exit_code == 0 else 1,
            "skipped": 1 if skip_nbastats else 0,
            "rows_extracted": 0,
        },
        "errors": errors,
    }
    summary_path.write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(f"\n[OK] Exportados {out_json.name}, {out_md.name} y {summary_path.name} ({len(picks_records)} picks).")
    sys.exit(exit_code)
