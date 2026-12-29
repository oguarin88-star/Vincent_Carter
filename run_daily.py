import src_compat  # noqa: F401
from contextlib import redirect_stdout
from datetime import datetime, timezone
import io
import json
import math
import os
from pathlib import Path
import re
import sys
import time
from zoneinfo import ZoneInfo

from src.ridge_engine import (
    PRESUPUESTO_JORNADA_DEFAULT,
    render_daily_markdown,
    run_ridge_daily,
)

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
        return float(PRESUPUESTO_JORNADA_DEFAULT)
    limpio = raw.replace("$", "").replace(",", "").replace(".", "").strip()
    return float(limpio)


def extraer_sigma(res, log_text: str):
    if isinstance(res, dict):
        if "sigma_final" in res and res["sigma_final"] is not None:
            return round(float(res["sigma_final"]), 4)
    match = re.search(r"sigma_final\s*=\s*([0-9.]+)", log_text)
    if match:
        return round(float(match.group(1)), 4)
    return None


def _json_safe(obj):
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_json_safe(v) for v in obj]
    if hasattr(obj, "item"):
        obj = obj.item()
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    return obj


if __name__ == "__main__":
    dry_run = ("--dry-run" in sys.argv) or (os.getenv("DRY_RUN") == "1")
    auto_fetch_espn = not dry_run and ("--skip-espn" not in sys.argv)

    t0 = time.monotonic()
    started_at_utc = datetime.now(timezone.utc).isoformat()
    fecha = resolver_fecha()
    presupuesto = resolver_presupuesto()
    api_key = None if dry_run else ((os.getenv("ODDS_API_KEY") or "").strip() or None)

    buffer = io.StringIO()
    tee = TeeOutput(sys.stdout, buffer)
    errors: list[str] = []
    exit_code = 0
    res = None

    with redirect_stdout(tee):
        try:
            if dry_run:
                print(
                    f"[DRY-RUN] Validación offline motor Ridge para fecha={fecha}, presupuesto=${presupuesto:,.0f} COP"
                )
            res = run_ridge_daily(
                fecha_objetivo=fecha,
                presupuesto_jornada=presupuesto,
                odds_api_key=api_key,
                auto_fetch_espn=auto_fetch_espn,
                solo_por_jugar=True,
            )
            exit_code = 0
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
        _json_safe(picks_df.to_dict(orient="records"))
        if picks_df is not None and not picks_df.empty
        else []
    )
    n_games = int(res.get("n_games", 0)) if isinstance(res, dict) else 0
    rows_extracted = int(res.get("rows_extracted", 0)) if isinstance(res, dict) else 0
    metrics = res.get("validation_metrics", {}) if isinstance(res, dict) else {}
    bets_df = res.get("bets_df") if isinstance(res, dict) else None

    out_json = BASE_DIR / "picks_latest.json"
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(
            {
                "fecha_objetivo": fecha,
                "actualizado_cot": actualizado_cot,
                "presupuesto_jornada": presupuesto,
                "sigma_final": sigma_val,
                "validation_metrics": _json_safe(metrics),
                "n_games": n_games,
                "picks": picks_records,
            },
            f,
            ensure_ascii=False,
            indent=2,
        )

    out_md = BASE_DIR / "reporte_latest.md"
    if isinstance(res, dict):
        md_text = render_daily_markdown(
            fecha=fecha,
            actualizado_cot=actualizado_cot,
            presupuesto=presupuesto,
            n_games=n_games,
            metrics=metrics,
            df_picks=picks_df,
            bets_df=bets_df,
            audit_log=log_completo,
        )
    else:
        md_text = (
            f"# Reporte Diario NBA — {fecha}\n\n"
            f"- **Actualizado (COT):** {actualizado_cot}\n"
            f"- **Estado:** ERROR\n\n"
            f"```text\n{log_completo.strip()}\n```\n"
        )
    out_md.write_text(md_text, encoding="utf-8")

    summary_path = BASE_DIR / "run_summary.json"
    summary_payload = {
        "mode": "dry_run" if dry_run else "daily",
        "started_at": started_at_utc,
        "duration_seconds": duration_s,
        "discoveries": {
            "fecha_objetivo": fecha,
            "odds_api_configured": bool(api_key),
            "auto_fetch_espn": auto_fetch_espn,
            "sigma_final": sigma_val,
            "n_games": n_games,
            "picks_count": len(picks_records),
        },
        "patterns": [],
        "totals": {
            "succeeded": 1 if exit_code == 0 else 0,
            "failed": 0 if exit_code == 0 else 1,
            "skipped": 0 if auto_fetch_espn else 1,
            "rows_extracted": rows_extracted,
        },
        "errors": errors,
    }
    summary_path.write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    print(
        f"\n[OK] Exportados {out_json.name}, {out_md.name} y {summary_path.name} ({len(picks_records)} picks)."
    )
    sys.exit(exit_code)
