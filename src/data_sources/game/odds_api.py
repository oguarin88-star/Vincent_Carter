"""Live NBA odds fetcher using The Odds API (optional secondary source)."""

from __future__ import annotations

import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import requests

API_BASE_URL = "https://api.the-odds-api.com/v4/sports/basketball_nba/odds"
REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data"


def update_game_data(past_games: bool = False, timeout: int = 15) -> dict:
    """Fetch upcoming NBA odds and persist them into data/odds_cache_<date>.json.

    If ODDS_API_KEY is not configured, skips cleanly without raising an error.
    """
    api_key = (os.getenv("ODDS_API_KEY") or "").strip()
    if not api_key:
        print("  [Odds API] ODDS_API_KEY no configurada; se omite descarga de momios en vivo.")
        return {"status": "skipped", "reason": "missing_api_key", "games": 0}

    params = {
        "apiKey": api_key,
        "regions": "us",
        "markets": "h2h,spreads,totals",
        "oddsFormat": "decimal",
    }

    resp = requests.get(API_BASE_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    payload = resp.json()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    today_cot = datetime.now(ZoneInfo("America/Bogota")).strftime("%Y-%m-%d")
    cache_path = DATA_DIR / f"odds_cache_{today_cot}.json"
    cache_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"  [Odds API] Guardados {len(payload)} juegos en {cache_path.relative_to(REPO_ROOT)}")
    return {"status": "ok", "games": len(payload), "cache_path": str(cache_path)}
