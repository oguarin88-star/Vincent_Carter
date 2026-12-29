"""Motor diario NBA (Ridge + LogisticRegression + ESPN + The Odds API).

Port limpio de Untitled16.ipynb sin claves API embebidas.
"""

from __future__ import annotations

import math
import os
import tempfile
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import requests
from scipy.stats import norm
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import brier_score_loss, log_loss, mean_absolute_error
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

REPO_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = REPO_ROOT / "data"
ZONA_COLOMBIA = ZoneInfo("America/Bogota")

SEASON_START_DATE = "2026-10-01"
MIN_TRAIN_DATE = "2018-10-01"

PRESUPUESTO_JORNADA_DEFAULT = 2000.0
MIN_APUESTA_CODERE = 1000.0
PASO_REDONDEO_COP = 100.0

# Hiperparámetros calibrados
RIDGE_ALPHA = 1200.0
MARGIN_WINSOR_ABS = 28.0
LOGIT_C = 0.25
EV_THRESHOLD = 0.03
SIGMA_MIN_NBA = 11.5
SIGMA_MAX_NBA = 18.5
MAX_EV_PARA_PESO = 15.0
ALERTA_EV_ALTO = 25.0
CAP_EV_APUESTA = 30.0
MAX_MU_ABS = 22.0
TEMPORAL_HALFLIFE_DAYS = 210.0
BLEND_MIN_RIDGE_WEIGHT = 0.25
BLEND_MAX_RIDGE_WEIGHT = 0.85

# Control de impacto de lesiones (piso residual para bajas confirmadas y sub-linealidad)
INJURY_PTS_TO_MARGIN_FACTOR = 0.28
INJURY_DECAY_PER_PLAYER = 0.85
INJURY_RECENCY_FULL_DAYS = 5
INJURY_RECENCY_ZERO_DAYS = 21
INJURY_MIN_TAPER_OUT = 0.35
INJURY_MIN_TAPER_DOUBTFUL = 0.20
INJURY_MIN_TAPER_GTD = 0.0
DEFAULT_UNKNOWN_PLAYER_PTS = 2.0
MAX_INJURY_TEAM_PTS = 8.5
MAX_INJURY_DIFF_PTS = 9.0
MAX_PROBA_BRANCH_GAP = 0.18

ABBR_MAP = {
    "GS": "GSW",
    "NY": "NYK",
    "NO": "NOP",
    "SA": "SAS",
    "UTAH": "UTA",
    "WSH": "WAS",
}

TEAM_NAME_MAP = {
    "atlanta hawks": "ATL",
    "boston celtics": "BOS",
    "brooklyn nets": "BKN",
    "charlotte hornets": "CHA",
    "chicago bulls": "CHI",
    "cleveland cavaliers": "CLE",
    "dallas mavericks": "DAL",
    "denver nuggets": "DEN",
    "detroit pistons": "DET",
    "golden state warriors": "GSW",
    "houston rockets": "HOU",
    "indiana pacers": "IND",
    "los angeles clippers": "LAC",
    "la clippers": "LAC",
    "los angeles lakers": "LAL",
    "la lakers": "LAL",
    "memphis grizzlies": "MEM",
    "miami heat": "MIA",
    "milwaukee bucks": "MIL",
    "minnesota timberwolves": "MIN",
    "new orleans pelicans": "NOP",
    "new york knicks": "NYK",
    "oklahoma city thunder": "OKC",
    "orlando magic": "ORL",
    "philadelphia 76ers": "PHI",
    "phoenix suns": "PHX",
    "portland trail blazers": "POR",
    "sacramento kings": "SAC",
    "san antonio spurs": "SAS",
    "toronto raptors": "TOR",
    "utah jazz": "UTA",
    "washington wizards": "WAS",
}

PCT_METRICS = ("fg_pct", "fg3_pct", "ft_pct")
BASE_METRICS = ["pts", "reb", "ast", "stl", "blk", "tov", "fg_pct", "fg3_pct", "ft_pct", "plus_minus"]
CORE_R3_METRICS = ["pts", "plus_minus", "fg_pct", "fg3_pct"]
EXTRAS_CONTEXTO = [
    "active_players_r5",
    "roster_min_r5",
    "roster_pts_r5",
    "top1_pts_r5",
    "rest_days",
    "is_b2b",
    "is_3in4",
    "is_4in6",
    "road_streak",
]
ROLL_COLS = list(
    dict.fromkeys(
        [f"{m}_r3" for m in CORE_R3_METRICS]
        + [f"{m}_r{w}" for w in (5, 10) for m in BASE_METRICS]
        + EXTRAS_CONTEXTO
    )
)
FEATURE_COLS = [f"diff_{c}" for c in ROLL_COLS]


def _resolve_data_path(filename: str) -> Path:
    cand = DATA_DIR / filename
    return cand if cand.exists() else (REPO_ROOT / filename)


def _norm_team_abbr(abbr: object) -> str:
    s = str(abbr or "").strip()
    if not s:
        return ""
    s_low = s.lower()
    if s_low in TEAM_NAME_MAP:
        return TEAM_NAME_MAP[s_low]
    a = s.upper()
    if a in ("NAN", "NONE", "NULL"):
        return ""
    return ABBR_MAP.get(a, a)


def _to_bool_series(s: pd.Series) -> pd.Series:
    if pd.api.types.is_bool_dtype(s):
        return s.fillna(False).astype(bool)
    if pd.api.types.is_numeric_dtype(s):
        return pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan).fillna(0.0).astype(float) != 0.0
    mapped = s.astype(str).str.strip().str.lower().map(
        {"true": 1.0, "1": 1.0, "1.0": 1.0, "false": 0.0, "0": 0.0, "0.0": 0.0}
    )
    return pd.to_numeric(mapped, errors="coerce").fillna(0.0) != 0.0


def _normalize_pct_series(s: pd.Series) -> pd.Series:
    num = pd.to_numeric(s, errors="coerce").replace([np.inf, -np.inf], np.nan)
    mask_100 = num > 1.5
    if mask_100.any():
        num = num.where(~mask_100, num / 100.0)
    return num.where((num >= 0.0) & (num <= 1.0), np.nan)


def _atomic_write_parquet(df: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.stem}_", suffix=".parquet.tmp", dir=str(path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        df.to_parquet(tmp_path, index=False)
        os.replace(str(tmp_path), str(path))
    except Exception:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
        raise


def _safe_read_parquet(path: Path, label: str = "") -> Tuple[Optional[pd.DataFrame], bool]:
    if not path.exists():
        return pd.DataFrame(), True
    try:
        return pd.read_parquet(path), True
    except Exception as exc:
        print(f"[ERROR PARQUET]{f' ({label})' if label else ''} No se pudo leer {path.name}: {exc}")
        return None, False


def _redacta(msg: str, secret: str) -> str:
    return str(msg).replace(secret, "***REDACTED***") if secret else str(msg)


def _sigmoid(x):
    return 1.0 / (1.0 + np.exp(-np.clip(x, -30.0, 30.0)))


def _logit(p):
    p_c = np.clip(p, 1e-6, 1.0 - 1e-6)
    return np.log(p_c / (1.0 - p_c))


def _weighted_std(values: np.ndarray, weights: Optional[np.ndarray] = None) -> float:
    arr = np.asarray(values, dtype=float)
    mask = np.isfinite(arr)
    w = np.asarray(weights, dtype=float) if weights is not None else np.ones(len(arr), dtype=float)
    mask &= np.isfinite(w) & (w > 0)
    arr, w = arr[mask], w[mask]
    if arr.size < 2 or float(w.sum()) <= 0.0:
        return 13.5
    mean_w = float(np.sum(w * arr) / np.sum(w))
    return float(np.sqrt(max(float(np.sum(w * (arr - mean_w) ** 2) / np.sum(w)), 1e-9)))


def _redondear_paso(monto: float, paso: float = PASO_REDONDEO_COP) -> float:
    if not np.isfinite(monto) or monto <= 0:
        return 0.0
    if not np.isfinite(paso) or paso <= 0:
        return float(round(monto, 0))
    return float(np.floor((monto + 1e-9) / paso) * paso)


def _compute_spread_probs(pick_line: float, mu_home: float, sigma: float, is_home: bool) -> Tuple[float, float, float]:
    s = max(float(sigma), 1e-6)
    line = float(pick_line)
    is_int = abs(line - round(line)) < 1e-6
    if is_home:
        if is_int:
            p_win = float(1.0 - norm.cdf(-line + 0.5, loc=mu_home, scale=s))
            p_push = float(norm.cdf(-line + 0.5, loc=mu_home, scale=s) - norm.cdf(-line - 0.5, loc=mu_home, scale=s))
            p_loss = float(norm.cdf(-line - 0.5, loc=mu_home, scale=s))
        else:
            p_win = float(1.0 - norm.cdf(-line, loc=mu_home, scale=s))
            p_push, p_loss = 0.0, float(1.0 - p_win)
    else:
        if is_int:
            p_win = float(norm.cdf(line - 0.5, loc=mu_home, scale=s))
            p_push = float(norm.cdf(line + 0.5, loc=mu_home, scale=s) - norm.cdf(line - 0.5, loc=mu_home, scale=s))
            p_loss = float(1.0 - norm.cdf(line + 0.5, loc=mu_home, scale=s))
        else:
            p_win = float(norm.cdf(line, loc=mu_home, scale=s))
            p_push, p_loss = 0.0, float(1.0 - p_win)
    p_win = float(np.clip(p_win, 0.0, 1.0))
    p_push = float(np.clip(p_push, 0.0, 1.0 - p_win))
    p_loss = float(np.clip(p_loss, 0.0, 1.0 - p_win - p_push))
    return p_win, p_push, p_loss


def _prioridad_auditoria(auditoria: object) -> int:
    aud = str(auditoria or "").strip().upper()
    if "SIGNO_MIXTO" in aud or "EV_EXTREMO" in aud:
        return 2
    if aud == "OK":
        return 0
    if "EV_ALTO" in aud:
        return 1
    return 2


def _calcular_coherencia_score(signo_ok: bool, ev_alto: bool, p_win_pick: float, ev_ref: float, ev_extremo: bool = False) -> float:
    return (
        (1.0 if signo_ok else -2.0)
        + (-1.50 if ev_extremo else (-0.75 if ev_alto else 0.0))
        + (float(np.clip(p_win_pick, 0.0, 1.0)) * 0.35)
        + (float(np.clip(ev_ref, 0.0, MAX_EV_PARA_PESO)) / 100.0)
    )


class NBADataUpdater:
    """Actualización incremental de juegos y lesiones desde ESPN (solo lectura en dry_run)."""

    def __init__(self, team_pq: Path, player_pq: Path, injury_pq: Path):
        self.team_pq = Path(team_pq)
        self.player_pq = Path(player_pq)
        self.injury_pq = Path(injury_pq)
        self._session = requests.Session()

    def _http_get_json(self, url: str, params: Optional[dict] = None, timeout: int = 15, retries: int = 2) -> Optional[object]:
        for attempt in range(retries + 1):
            try:
                resp = self._session.get(url, params=params, timeout=timeout)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                    continue
                resp.raise_for_status()
                return resp.json()
            except Exception as exc:
                if attempt >= retries:
                    print(f"[Aviso ESPN] Falló GET {url}: {exc}")
                    return None
        return None

    def _upsert(self, path: Path, new_df: pd.DataFrame, keys: List[str], sort_cols: List[str]) -> None:
        if new_df is None or new_df.empty:
            return
        new_df = new_df.copy()
        if "game_date" in new_df.columns:
            new_df["game_date"] = pd.to_datetime(new_df["game_date"], errors="coerce").dt.normalize()
        old_df, ok = _safe_read_parquet(path, label=path.name)
        if not ok or old_df is None:
            print(f"[Aviso _upsert] Se omite escritura en {path.name} para no sobrescribir datos.")
            return
        if not old_df.empty:
            old_df = old_df.copy()
            if "game_date" in old_df.columns:
                old_df["game_date"] = pd.to_datetime(old_df["game_date"], errors="coerce").dt.normalize()
            combined = pd.concat([old_df, new_df], ignore_index=True)
        else:
            combined = new_df
        for str_col in ("game_id", "team_abbr", "player_name"):
            if str_col in combined.columns:
                combined[str_col] = combined[str_col].fillna("").astype(str).str.strip()
        if "team_abbr" in combined.columns:
            combined["team_abbr"] = combined["team_abbr"].map(_norm_team_abbr)
        for pct_col in PCT_METRICS:
            if pct_col in combined.columns:
                combined[pct_col] = _normalize_pct_series(combined[pct_col])
        valid_keys = [k for k in keys if k in combined.columns]
        if valid_keys:
            combined = combined.drop_duplicates(subset=valid_keys, keep="last")
        valid_sort = [c for c in sort_cols if c in combined.columns]
        if valid_sort:
            combined = combined.sort_values(valid_sort).reset_index(drop=True)
        _atomic_write_parquet(combined, path)

    def fetch_recent_games_from_espn(self, target_date: str, lookback_days: int = 5) -> pd.DataFrame:
        target_d = pd.to_datetime(target_date).date()
        end_dt = target_d - timedelta(days=1)
        start_dt = target_d - timedelta(days=lookback_days)
        if self.team_pq.exists():
            old_t, ok = _safe_read_parquet(self.team_pq, label="equipos")
            if ok and old_t is not None and not old_t.empty and "game_date" in old_t.columns:
                last_dt = pd.to_datetime(old_t["game_date"], errors="coerce").max()
                if pd.notna(last_dt):
                    start_dt = max(start_dt, last_dt.date() - timedelta(days=1))
        if start_dt > end_dt:
            return pd.DataFrame()
        url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard"
        rows: List[dict] = []
        for dt in pd.date_range(start_dt, end_dt, freq="D"):
            payload = self._http_get_json(url, params={"dates": dt.strftime("%Y%m%d")})
            events = payload.get("events", []) if isinstance(payload, dict) else []
            for ev in events or []:
                if not isinstance(ev, dict):
                    continue
                if not bool(((ev.get("status") or {}).get("type") or {}).get("completed", False)):
                    continue
                game_id = str(ev.get("id", "")).strip()
                comps = ev.get("competitions") or []
                competitors = (comps[0].get("competitors") if comps and isinstance(comps[0], dict) else None) or []
                if not game_id or len(competitors) != 2:
                    continue
                scores: Dict[str, float] = {}
                valid = True
                for c in competitors:
                    ab = _norm_team_abbr((c.get("team") or {}).get("abbreviation", ""))
                    try:
                        sc = float(c.get("score"))
                    except (TypeError, ValueError):
                        valid = False
                        break
                    if not ab or not np.isfinite(sc) or sc <= 0:
                        valid = False
                        break
                    scores[ab] = sc
                if not valid or len(scores) != 2:
                    continue
                for c in competitors:
                    ab = _norm_team_abbr((c.get("team") or {}).get("abbreviation", ""))
                    opp = next(k for k in scores if k != ab)
                    my_sc, opp_sc = scores[ab], scores[opp]
                    stats_map = {s.get("name", ""): s.get("displayValue", "") for s in (c.get("statistics") or []) if isinstance(s, dict)}
                    def _f(k):
                        try:
                            v = float(str(stats_map.get(k, "")).replace("%", "").strip())
                            return v if np.isfinite(v) else np.nan
                        except (TypeError, ValueError):
                            return np.nan
                    def _pct(k):
                        v = _f(k)
                        if not np.isfinite(v):
                            return np.nan
                        if v > 1.5:
                            v /= 100.0
                        return v if 0.0 <= v <= 1.0 else np.nan
                    rows.append({
                        "game_id": game_id,
                        "game_date": pd.to_datetime(dt.date()),
                        "team_abbr": ab,
                        "home": c.get("homeAway") == "home",
                        "pts": my_sc,
                        "reb": _f("rebounds"),
                        "ast": _f("assists"),
                        "stl": _f("steals"),
                        "blk": _f("blocks"),
                        "tov": _f("turnovers"),
                        "fg_pct": _pct("fieldGoalPct"),
                        "fg3_pct": _pct("threePointFieldGoalPct"),
                        "ft_pct": _pct("freeThrowPct"),
                        "plus_minus": my_sc - opp_sc,
                        "win": 1 if my_sc > opp_sc else 0,
                    })
        return pd.DataFrame(rows)

    def fetch_live_injuries(self, target_date: str) -> pd.DataFrame:
        url = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/injuries"
        data = self._http_get_json(url, timeout=15)
        rows: List[dict] = []
        for tb in (data.get("injuries", []) if isinstance(data, dict) else []) or []:
            if not isinstance(tb, dict):
                continue
            tinfo = tb.get("team") or {}
            team_abbr = _norm_team_abbr(tinfo.get("abbreviation", "") or tinfo.get("displayName", ""))
            for item in tb.get("injuries") or []:
                if not isinstance(item, dict):
                    continue
                ath = item.get("athlete") or {}
                pname = str(ath.get("displayName", "")).strip()
                if not pname:
                    continue
                at = ath.get("team") or {}
                ath_abbr = _norm_team_abbr(at.get("abbreviation", "") or at.get("displayName", ""))
                rows.append({
                    "game_date": pd.to_datetime(target_date).normalize(),
                    "team_abbr": team_abbr or ath_abbr,
                    "player_name": pname,
                    "status": str(item.get("status", "Questionable")).strip(),
                    "comment": str(item.get("shortComment", "")).strip(),
                })
        return pd.DataFrame(rows)

    def run(self, target_date: str, auto_fetch_espn: bool = True) -> dict:
        res = {"team_rows_added": 0, "injury_rows_added": 0}
        if not auto_fetch_espn:
            return res
        t_df = self.fetch_recent_games_from_espn(target_date)
        if not t_df.empty:
            self._upsert(self.team_pq, t_df, keys=["game_id", "team_abbr"], sort_cols=["game_date", "game_id", "team_abbr"])
            res["team_rows_added"] = len(t_df)
        inj_df = self.fetch_live_injuries(target_date)
        if not inj_df.empty:
            self._upsert(self.injury_pq, inj_df, keys=["game_date", "team_abbr", "player_name"], sort_cols=["game_date", "team_abbr", "player_name"])
            res["injury_rows_added"] = len(inj_df)
        return res


class NBAFeatureBuilder:
    STATUS_WEIGHTS = {"out": 1.0, "doubtful": 0.60, "questionable": 0.25, "day-to-day": 0.25, "gtd": 0.25}

    def __init__(self, team_pq: Path, player_pq: Path, injury_pq: Path):
        self.team_pq = Path(team_pq)
        self.player_pq = Path(player_pq)
        self.injury_pq = Path(injury_pq)
        self._player_pts_cache: Dict[str, Dict[str, Tuple[float, Optional[pd.Timestamp]]]] = {}
        self._player_df_cache: Optional[pd.DataFrame] = None
        self._injury_df_cache: Optional[pd.DataFrame] = None

    def _load_player_raw(self) -> pd.DataFrame:
        if self._player_df_cache is None:
            p_df, ok = _safe_read_parquet(self.player_pq, label="jugadores")
            self._player_df_cache = p_df if (ok and p_df is not None) else pd.DataFrame()
        return self._player_df_cache

    def _load_injury_raw(self) -> pd.DataFrame:
        if self._injury_df_cache is None:
            df, ok = _safe_read_parquet(self.injury_pq, label="lesiones")
            self._injury_df_cache = df if (ok and df is not None) else pd.DataFrame()
        return self._injury_df_cache

    def _get_player_recent_stats_map(self, cutoff_date: Optional[str] = None) -> Dict[str, Tuple[float, Optional[pd.Timestamp]]]:
        ck = str(pd.to_datetime(cutoff_date).normalize().date()) if cutoff_date else "__ALL__"
        if ck in self._player_pts_cache:
            return self._player_pts_cache[ck]
        p_df = self._load_player_raw()
        if p_df.empty:
            self._player_pts_cache[ck] = {}
            return {}
        cols = {c.lower(): c for c in p_df.columns}
        c_p = cols.get("player_name") or cols.get("name") or cols.get("athlete")
        c_pts = cols.get("pts")
        c_dt = cols.get("game_date") or cols.get("date")
        if not (c_p and c_pts):
            self._player_pts_cache[ck] = {}
            return {}
        work = p_df[[c_p, c_pts] + ([c_dt] if c_dt else [])].copy()
        work["_pts"] = pd.to_numeric(work[c_pts], errors="coerce").replace([np.inf, -np.inf], np.nan)
        work = work[work["_pts"].notna()]
        if c_dt:
            work["_dt"] = pd.to_datetime(work[c_dt], errors="coerce").dt.normalize()
            work = work[work["_dt"].notna()]
            if cutoff_date:
                work = work[work["_dt"] < pd.to_datetime(cutoff_date).normalize()]
            work = work.sort_values("_dt")
        else:
            work["_dt"] = pd.NaT
        if work.empty:
            self._player_pts_cache[ck] = {}
            return {}
        work["_key"] = work[c_p].astype(str).str.strip().str.lower()
        tail10 = work.groupby("_key", sort=False).tail(10)
        pts_mean = tail10.groupby("_key", sort=False)["_pts"].mean()
        last_dt = work.groupby("_key", sort=False)["_dt"].max()
        res = {str(k): (float(v), last_dt.get(k, pd.NaT) if pd.notna(last_dt.get(k, pd.NaT)) else None) for k, v in pts_mean.items()}
        self._player_pts_cache[ck] = res
        return res

    def _load_team_gamelogs(self) -> pd.DataFrame:
        df, ok = _safe_read_parquet(self.team_pq, label="equipos")
        if not ok or df is None or df.empty or "team_abbr" not in df.columns:
            return pd.DataFrame()
        df = df.copy()
        df["team_abbr"] = df["team_abbr"].map(_norm_team_abbr)
        df = df[df["team_abbr"] != ""]
        df["game_date"] = pd.to_datetime(df["game_date"], errors="coerce").dt.normalize()
        df = df[df["game_date"].notna()].copy()
        df["game_id"] = (df["game_id"] if "game_id" in df.columns else "").astype(str).str.strip() if "game_id" in df.columns else ""
        for col in BASE_METRICS:
            if col not in df.columns:
                df[col] = np.nan
            elif col in PCT_METRICS:
                df[col] = _normalize_pct_series(df[col])
            else:
                df[col] = pd.to_numeric(df[col], errors="coerce").replace([np.inf, -np.inf], np.nan)
        pm_win = (pd.to_numeric(df["plus_minus"], errors="coerce") > 0).astype(float)
        df["win"] = pm_win if "win" not in df.columns else pd.to_numeric(df["win"], errors="coerce").fillna(pm_win)
        df["home"] = _to_bool_series(df["home"]) if "home" in df.columns else False
        return df.drop_duplicates(subset=["game_id", "team_abbr"], keep="last").sort_values(["team_abbr", "game_date", "game_id"]).reset_index(drop=True)

    def _add_rolling_and_context(self, df: pd.DataFrame) -> pd.DataFrame:
        if df.empty:
            return df
        df = df.sort_values(["team_abbr", "game_date", "game_id"]).reset_index(drop=True).copy()
        g = df.groupby("team_abbr", sort=False)
        r3_vals = g[CORE_R3_METRICS].shift(1).groupby(df["team_abbr"], sort=False).rolling(3, min_periods=1).mean().reset_index(level=0, drop=True)
        for col in CORE_R3_METRICS:
            df[f"{col}_r3"] = r3_vals[col]
        base_s = g[BASE_METRICS].shift(1)
        for w in (5, 10):
            rw = base_s.groupby(df["team_abbr"], sort=False).rolling(w, min_periods=1).mean().reset_index(level=0, drop=True)
            for col in BASE_METRICS:
                df[f"{col}_r{w}"] = rw[col]
        prev1, prev2, prev3 = g["game_date"].shift(1), g["game_date"].shift(2), g["game_date"].shift(3)
        df["rest_days"] = (df["game_date"] - prev1).dt.days.clip(lower=0, upper=15).fillna(3.0)
        df["is_b2b"] = (df["rest_days"] <= 1).astype(float)
        df["is_3in4"] = ((df["game_date"] - prev2).dt.days <= 3).fillna(False).astype(float)
        df["is_4in6"] = ((df["game_date"] - prev3).dt.days <= 5).fillna(False).astype(float)
        away_int = (~df["home"]).astype(int)
        reset_grp = (df["home"] | (df["team_abbr"] != df["team_abbr"].shift(1))).cumsum()
        df["road_streak"] = away_int.groupby(reset_grp, sort=False).cumsum().astype(float)

        raw_cnt = pd.Series(np.nan, index=df.index)
        raw_pts_sum = pd.Series(np.nan, index=df.index)
        raw_pts_max = pd.Series(np.nan, index=df.index)
        raw_min_sum = pd.Series(np.nan, index=df.index)
        p_df = self._load_player_raw()
        if not p_df.empty and {"game_id", "team_abbr"}.issubset(p_df.columns):
            pw = p_df.copy()
            pw["game_id"] = pw["game_id"].fillna("").astype(str).str.strip()
            pw["team_abbr"] = pw["team_abbr"].map(_norm_team_abbr)
            pw = pw[pw["team_abbr"] != ""]
            agg_spec: Dict[str, Any] = {"player_count": ("game_id", "count")}
            if "pts" in pw.columns:
                pw["pts"] = pd.to_numeric(pw["pts"], errors="coerce").replace([np.inf, -np.inf], np.nan)
                agg_spec["pts_sum"] = ("pts", "sum")
                agg_spec["pts_max"] = ("pts", "max")
            if "min" in pw.columns:
                pw["min"] = pd.to_numeric(pw["min"], errors="coerce").replace([np.inf, -np.inf], np.nan)
                agg_spec["min_sum"] = ("min", "sum")
            p_agg = pw.groupby(["game_id", "team_abbr"], as_index=False).agg(**agg_spec).set_index(["game_id", "team_abbr"])
            pidx = pd.MultiIndex.from_frame(df[["game_id", "team_abbr"]])
            raw_cnt = pd.Series(pd.to_numeric(pidx.map(p_agg["player_count"]), errors="coerce"), index=df.index)
            if "pts_sum" in p_agg.columns:
                raw_pts_sum = pd.Series(pd.to_numeric(pidx.map(p_agg["pts_sum"]), errors="coerce"), index=df.index)
                raw_pts_max = pd.Series(pd.to_numeric(pidx.map(p_agg["pts_max"]), errors="coerce"), index=df.index)
            if "min_sum" in p_agg.columns:
                raw_min_sum = pd.Series(pd.to_numeric(pidx.map(p_agg["min_sum"]), errors="coerce"), index=df.index)
        df["_raw_cnt"], df["_raw_pts_sum"], df["_raw_pts_max"], df["_raw_min_sum"] = raw_cnt, raw_pts_sum, raw_pts_max, raw_min_sum
        rc = ["_raw_cnt", "_raw_pts_sum", "_raw_pts_max", "_raw_min_sum"]
        r5 = df.groupby("team_abbr", sort=False)[rc].shift(1).groupby(df["team_abbr"], sort=False).rolling(5, min_periods=1).mean().reset_index(level=0, drop=True)
        df["active_players_r5"] = r5["_raw_cnt"].fillna(10.0)
        df["roster_pts_r5"] = r5["_raw_pts_sum"].fillna(df["pts_r5"])
        df["top1_pts_r5"] = r5["_raw_pts_max"]
        df["roster_min_r5"] = r5["_raw_min_sum"].fillna(240.0)
        return df.drop(columns=rc)

    def build_matchup_dataset(self) -> Tuple[pd.DataFrame, pd.DataFrame]:
        raw = self._load_team_gamelogs()
        if raw.empty:
            return pd.DataFrame(), pd.DataFrame()
        feat = self._add_rolling_and_context(raw)
        feat["game_id"] = feat["game_id"].astype(str)
        home_df = feat[feat["home"]].drop_duplicates(subset=["game_id", "game_date"], keep="last").copy()
        away_df = feat[~feat["home"]].drop_duplicates(subset=["game_id", "game_date"], keep="last").copy()
        m = home_df.merge(away_df, on=["game_id", "game_date"], suffixes=("_home", "_away"), how="inner")
        if m.empty:
            return feat, pd.DataFrame()
        m = m[m["team_abbr_home"] != m["team_abbr_away"]].copy()
        m["home_margin"] = pd.to_numeric(m["pts_home"], errors="coerce") - pd.to_numeric(m["pts_away"], errors="coerce")
        m["home_win"] = (m["home_margin"] > 0).astype(int)
        diffs = {
            f"diff_{c}": (pd.to_numeric(m[f"{c}_home"], errors="coerce") - pd.to_numeric(m[f"{c}_away"], errors="coerce")).replace([np.inf, -np.inf], np.nan)
            if (f"{c}_home" in m.columns and f"{c}_away" in m.columns) else np.nan
            for c in ROLL_COLS
        }
        m = pd.concat([m, pd.DataFrame(diffs, index=m.index)], axis=1)
        return feat, m.sort_values(["game_date", "game_id"]).reset_index(drop=True)

    @staticmethod
    def _min_taper(st_low: str) -> float:
        if "out" in st_low:
            return INJURY_MIN_TAPER_OUT
        if "doubtful" in st_low:
            return INJURY_MIN_TAPER_DOUBTFUL
        return INJURY_MIN_TAPER_GTD

    def _compute_injury_impact(self, team_norm: str, target_dt: pd.Timestamp) -> Tuple[str, float]:
        inj = self._load_injury_raw()
        if inj.empty:
            return "Sin bajas reportadas", 0.0
        cols = {c.lower(): c for c in inj.columns}
        c_team = cols.get("team_abbr") or cols.get("team") or cols.get("equipo")
        c_player = cols.get("player_name") or cols.get("player") or cols.get("jugador")
        c_status = cols.get("status") or cols.get("estado") or cols.get("injury_status")
        c_date = cols.get("game_date") or cols.get("date") or cols.get("fecha")
        if not (c_team and c_player):
            return "Sin bajas reportadas", 0.0
        w = inj[[c_team, c_player] + ([c_status] if c_status else []) + ([c_date] if c_date else [])].copy()
        w["_tn"] = w[c_team].map(_norm_team_abbr)
        w = w[w["_tn"] == team_norm]
        if w.empty:
            return "Sin bajas reportadas", 0.0
        if c_date:
            w["_dt"] = pd.to_datetime(w[c_date], errors="coerce").dt.normalize()
            w = w[w["_dt"].notna() & (w["_dt"] <= target_dt.normalize())]
            if w.empty:
                return "Sin bajas reportadas", 0.0
            latest = w["_dt"].max()
            if (target_dt.normalize() - latest).days > 7:
                return "Sin reporte reciente (>7d)", 0.0
            w = w[w["_dt"] == latest].copy()
        w["_pname"] = w[c_player].fillna("").astype(str).str.strip()
        w["_pkey"] = w["_pname"].str.lower()
        w = w[w["_pkey"] != ""]
        if w.empty:
            return "Sin bajas reportadas", 0.0
        w["_status"] = w[c_status].fillna("Out").astype(str).str.strip() if c_status else "Out"
        w = w[~w["_status"].str.lower().str.contains("healthy|available|probable|active", regex=True, na=False)].copy()
        if w.empty:
            return "Sin bajas reportadas", 0.0
        def _sw(v):
            s = str(v).lower()
            for k, val in self.STATUS_WEIGHTS.items():
                if k in s:
                    return val
            return 0.0
        w["_w"] = w["_status"].map(_sw)
        w = w[w["_w"] > 0.0].sort_values("_w", ascending=False).drop_duplicates(subset=["_pkey"], keep="first")
        if w.empty:
            return "Sin bajas reportadas", 0.0
        smap = self._get_player_recent_stats_map(target_dt.strftime("%Y-%m-%d"))
        tn = target_dt.normalize()
        impacts, names = [], []
        for pname, pkey, st_lbl, w_st in zip(w["_pname"], w["_pkey"], w["_status"], w["_w"]):
            mt = self._min_taper(st_lbl.lower())
            if pkey in smap:
                avg_pts, last_p = smap[pkey]
                if last_p is not None:
                    dm = max(0, (tn - last_p).days)
                    rt = 1.0 if dm <= INJURY_RECENCY_FULL_DAYS else (0.0 if dm >= INJURY_RECENCY_ZERO_DAYS else (INJURY_RECENCY_ZERO_DAYS - dm) / float(INJURY_RECENCY_ZERO_DAYS - INJURY_RECENCY_FULL_DAYS))
                    taper = max(rt, mt)
                else:
                    taper = max(0.5, mt)
            else:
                avg_pts, taper = DEFAULT_UNKNOWN_PLAYER_PTS, max(0.5, mt)
            imp = float(avg_pts) * INJURY_PTS_TO_MARGIN_FACTOR * float(w_st) * float(taper)
            if imp > 0.0:
                impacts.append(imp)
                names.append(f"{pname} ({st_lbl}, -{imp:.1f}p{' piso' if taper <= mt + 1e-9 and mt > 0 else ''})")
            else:
                names.append(f"{pname} ({st_lbl}, ya descontado)")
        stacked = sum(x * (INJURY_DECAY_PER_PLAYER ** idx) for idx, x in enumerate(sorted(impacts, reverse=True)))
        team_pts = float(MAX_INJURY_TEAM_PTS * math.tanh(stacked / max(MAX_INJURY_TEAM_PTS, 1e-6)))
        return f"{', '.join(names)} [Total adj: -{team_pts:.1f} pts]", round(team_pts, 2)

    def get_team_snapshot(self, feat_df: pd.DataFrame, team_abbr: str, target_date: str, is_home: Optional[bool] = None) -> Dict[str, object]:
        tn = _norm_team_abbr(team_abbr)
        tdt = pd.to_datetime(target_date).normalize()
        sub = feat_df[(feat_df["team_abbr"] == tn) & (pd.to_datetime(feat_df["game_date"], errors="coerce").dt.normalize() < tdt)].sort_values(["game_date", "game_id"]) if (feat_df is not None and not feat_df.empty) else pd.DataFrame()
        ssub = sub[sub["game_date"] >= pd.to_datetime(SEASON_START_DATE)] if not sub.empty else pd.DataFrame()
        wins = int(ssub["win"].sum()) if not ssub.empty else 0
        losses = int(len(ssub) - wins) if not ssub.empty else 0
        last5 = "".join(["W" if float(w) > 0 else "L" for w in sub["win"].tail(5)]) if not sub.empty else ""
        last_g = sub["game_date"].max().strftime("%Y-%m-%d") if not sub.empty else "N/A"
        les_str, w_pts = self._compute_injury_impact(tn, tdt)
        snap: Dict[str, object] = {"record": f"{wins}-{losses}", "last5_wl": last5, "last_game": last_g, "lesiones_str": les_str, "injury_out_pts": w_pts}
        if not sub.empty:
            lr = sub.iloc[-1]
            for c in ROLL_COLS:
                v = lr.get(c, np.nan)
                snap[c] = float(v) if pd.notna(v) and np.isfinite(float(v)) else np.nan
            pdates = sub["game_date"].tolist()
            snap["rest_days"] = float(min(max(0, (tdt - pdates[-1]).days), 15))
            snap["is_b2b"] = 1.0 if snap["rest_days"] <= 1.0 else 0.0
            snap["is_3in4"] = 1.0 if len(pdates) >= 2 and (tdt - pdates[-2]).days <= 3 else 0.0
            snap["is_4in6"] = 1.0 if len(pdates) >= 3 and (tdt - pdates[-3]).days <= 5 else 0.0
            if is_home is not None:
                snap["road_streak"] = 0.0 if is_home else float(lr.get("road_streak", 0.0) or 0.0) + 1.0
        else:
            for c in ROLL_COLS:
                snap[c] = np.nan
        return snap


class NBABettingModel:
    def __init__(self, alpha: float = RIDGE_ALPHA, ev_threshold: float = EV_THRESHOLD):
        self.alpha = alpha
        self.alpha_used = alpha
        self.ev_threshold = ev_threshold
        self.ridge_pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=self.alpha))
        self.clf_pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=LOGIT_C, max_iter=1000))
        self.sigma_final = 13.5
        self.sigma_raw = 13.5
        self.sigma_prob_cal = 13.5
        self.sigma_saturated = False
        self.inj_logit_slope = 1.65 / 13.5
        self.blend_alpha_ridge = BLEND_MIN_RIDGE_WEIGHT
        self.validation_metrics: Dict[str, float] = {}
        self.is_fitted = False
        self._session = requests.Session()

    @staticmethod
    def _pesos_temporales(game_dates: pd.Series) -> np.ndarray:
        dt = pd.to_datetime(game_dates, errors="coerce")
        mx = dt.max()
        if pd.isna(mx):
            return np.ones(len(dt), dtype=float)
        age = (mx - dt).dt.days.clip(lower=0).fillna(0).to_numpy(dtype=float)
        return np.clip(np.power(0.5, age / max(TEMPORAL_HALFLIFE_DAYS, 1.0)), 0.05, 1.0)

    def fit(self, matchups_df: pd.DataFrame) -> None:
        if matchups_df is None or matchups_df.empty:
            raise ValueError("No hay enfrentamientos históricos para entrenar.")
        df = matchups_df.copy()
        df["game_date"] = pd.to_datetime(df["game_date"], errors="coerce")
        df = df[df["game_date"].notna() & (df["game_date"] >= pd.to_datetime(MIN_TRAIN_DATE))].sort_values(["game_date", "game_id"]).reset_index(drop=True)
        X = df[FEATURE_COLS].apply(pd.to_numeric, errors="coerce").replace([np.inf, -np.inf], np.nan)
        y_reg = pd.to_numeric(df["home_margin"], errors="coerce").replace([np.inf, -np.inf], np.nan)
        y_cls = pd.to_numeric(df["home_win"], errors="coerce").replace([np.inf, -np.inf], np.nan)
        ok = y_reg.notna() & y_cls.notna()
        Xv, yrv, ycv, dv = X.loc[ok].reset_index(drop=True), y_reg.loc[ok].reset_index(drop=True), y_cls.loc[ok].astype(int).reset_index(drop=True), df.loc[ok, "game_date"].reset_index(drop=True)
        yrf = yrv.clip(lower=-MARGIN_WINSOR_ABS, upper=MARGIN_WINSOR_ABS)
        w_all = self._pesos_temporales(dv)
        n = len(Xv)
        split = int(n * 0.80)
        if split > 100 and (n - split) > 50 and len(np.unique(ycv.iloc[:split])) >= 2:
            Xtr, Xva = Xv.iloc[:split], Xv.iloc[split:]
            ytr_r, yva_r = yrf.iloc[:split], yrv.iloc[split:]
            ytr_c, yva_c = ycv.iloc[:split], ycv.iloc[split:]
            wtr, wva = w_all[:split], w_all[split:]
            best_a, best_rmse, mu_val = float(self.alpha), float("inf"), None
            for ca in sorted({float(self.alpha), 1200.0, 2000.0, 3200.0}):
                cp = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=ca))
                cp.fit(Xtr, ytr_r, ridge__sample_weight=wtr)
                cm = cp.predict(Xva)
                rm = float(np.sqrt(np.mean((yva_r.to_numpy(dtype=float) - cm) ** 2)))
                if rm < best_rmse:
                    best_rmse, best_a, mu_val = rm, ca, cm
            self.alpha_used = best_a
            vc = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), LogisticRegression(C=LOGIT_C, max_iter=1000))
            vc.fit(Xtr, ytr_c, logisticregression__sample_weight=wtr)
            p_clf_val = vc.predict_proba(Xva)[:, 1]
            res = yva_r.to_numpy(dtype=float) - mu_val
            s_unw = float(np.std(res, ddof=1))
            s_w = _weighted_std(res, wva)
            yva_ca, yva_ra = yva_c.to_numpy(dtype=int), yva_r.to_numpy(dtype=float)
            ntr, nva = split, n - split
        else:
            self.ridge_pipe.fit(Xv, yrf, ridge__sample_weight=w_all)
            self.clf_pipe.fit(Xv, ycv, logisticregression__sample_weight=w_all)
            mu_val = self.ridge_pipe.predict(Xv)
            p_clf_val = self.clf_pipe.predict_proba(Xv)[:, 1]
            res = yrv.to_numpy(dtype=float) - mu_val
            s_unw, s_w = float(np.std(res, ddof=1)) if n > 1 else 13.5, _weighted_std(res, w_all)
            yva_ca, yva_ra = ycv.to_numpy(dtype=int), yrv.to_numpy(dtype=float)
            ntr, nva = n, n

        self.sigma_raw = float(s_w)
        self.sigma_final = float(np.clip(s_w, SIGMA_MIN_NBA, SIGMA_MAX_NBA))
        self.sigma_saturated = bool(s_w <= SIGMA_MIN_NBA or s_w >= SIGMA_MAX_NBA)
        # Calibración sigma prob y peso blend
        best_s, best_ll = self.sigma_final, float("inf")
        for s in np.linspace(max(SIGMA_MIN_NBA, self.sigma_final * 0.75), self.sigma_final * 1.45, 29):
            ll = float(log_loss(yva_ca, np.clip(norm.cdf(mu_val / s), 1e-6, 1 - 1e-6), labels=[0, 1]))
            if ll < best_ll:
                best_ll, best_s = ll, float(s)
        self.sigma_prob_cal = best_s
        p_ridge_v = np.clip(norm.cdf(mu_val / self.sigma_prob_cal), 1e-6, 1 - 1e-6)
        p_clf_v = np.clip(p_clf_val, 1e-6, 1 - 1e-6)
        best_ba, best_bl = BLEND_MIN_RIDGE_WEIGHT, float("inf")
        for a in np.linspace(BLEND_MIN_RIDGE_WEIGHT, BLEND_MAX_RIDGE_WEIGHT, 13):
            bl = float(brier_score_loss(yva_ca, np.clip(a * p_ridge_v + (1 - a) * p_clf_v, 1e-6, 1 - 1e-6)))
            if bl < best_bl:
                best_bl, best_ba = bl, float(a)
        self.blend_alpha_ridge = best_ba
        p_fin_v = np.clip(self.blend_alpha_ridge * p_ridge_v + (1 - self.blend_alpha_ridge) * p_clf_v, 1e-6, 1 - 1e-6)
        try:
            cal = LogisticRegression(C=10.0, max_iter=500)
            cal.fit(mu_val.reshape(-1, 1), yva_ca)
            sl = float(cal.coef_[0][0])
            self.inj_logit_slope = float(np.clip(sl, 0.8 / self.sigma_final, 2.2 / self.sigma_final)) if (np.isfinite(sl) and sl > 0) else 1.65 / self.sigma_final
        except Exception:
            self.inj_logit_slope = 1.65 / self.sigma_final

        self.validation_metrics = {
            "n_train": float(ntr),
            "n_val": float(nva),
            "ridge_alpha_used": float(self.alpha_used),
            "sigma_emp_w": round(s_w, 4),
            "sigma_emp_unw": round(s_unw, 4),
            "sigma_final": round(self.sigma_final, 4),
            "sigma_prob_cal": round(self.sigma_prob_cal, 4),
            "sigma_saturated": 1.0 if self.sigma_saturated else 0.0,
            "ridge_mae": round(float(mean_absolute_error(yva_ra, mu_val)), 4),
            "ridge_rmse": round(float(np.sqrt(np.mean(res ** 2))), 4),
            "ridge_bias": round(float(np.mean(res)), 4),
            "brier_clf_raw": round(float(brier_score_loss(yva_ca, p_clf_v)), 5),
            "brier_ridge": round(float(brier_score_loss(yva_ca, p_ridge_v)), 5),
            "brier_final": round(float(brier_score_loss(yva_ca, p_fin_v)), 5),
            "logloss_clf_raw": round(float(log_loss(yva_ca, p_clf_v, labels=[0, 1])), 5),
            "logloss_ridge": round(float(log_loss(yva_ca, p_ridge_v, labels=[0, 1])), 5),
            "logloss_final": round(float(log_loss(yva_ca, p_fin_v, labels=[0, 1])), 5),
            "signo_mixto_raw_%": round(float(((mu_val >= 0) != (p_clf_v >= 0.5)).mean() * 100.0), 2),
            "signo_mixto_final_%": round(float(((mu_val >= 0) != (p_fin_v >= 0.5)).mean() * 100.0), 2),
            "blend_alpha_ridge": round(float(self.blend_alpha_ridge), 3),
            "inj_logit_slope": round(float(self.inj_logit_slope), 5),
        }
        self.ridge_pipe = make_pipeline(SimpleImputer(strategy="median"), StandardScaler(), Ridge(alpha=self.alpha_used))
        self.ridge_pipe.fit(Xv, yrf, ridge__sample_weight=w_all)
        self.clf_pipe.fit(Xv, ycv, logisticregression__sample_weight=w_all)
        self.is_fitted = True

    def fetch_consensus_odds(self, target_date: str, api_key: Optional[str], solo_por_jugar: bool = True) -> Tuple[List[dict], int]:
        if not api_key:
            print("[Aviso Odds API] ODDS_API_KEY vacía; sin cuotas en vivo.")
            return [], 0
        url = "https://api.the-odds-api.com/v4/sports/basketball_nba/odds"
        try:
            resp = self._session.get(url, params={"apiKey": api_key, "regions": "us,eu,uk", "markets": "spreads", "oddsFormat": "decimal"}, timeout=20)
            resp.raise_for_status()
            events = resp.json()
        except Exception as exc:
            print(f"[Aviso Odds API] No se pudieron obtener cuotas: {_redacta(str(exc), api_key)}")
            return [], 0
        if not isinstance(events, list):
            return [], 0
        now_cot = datetime.now(ZONA_COLOMBIA)
        target_dt = pd.to_datetime(target_date).date()
        parsed = []
        for ev in events:
            if not isinstance(ev, dict):
                continue
            dt_utc = pd.to_datetime(ev.get("commence_time", ""), utc=True, errors="coerce")
            if pd.isna(dt_utc):
                continue
            dt_cot = dt_utc.tz_convert(ZONA_COLOMBIA)
            if dt_cot.date() != target_dt or (solo_por_jugar and dt_cot.to_pydatetime() <= now_cot):
                continue
            h_ab, a_ab = _norm_team_abbr(ev.get("home_team", "")), _norm_team_abbr(ev.get("away_team", ""))
            if not h_ab or not a_ab or h_ab == a_ab:
                continue
            by_abs: Dict[float, Dict[str, List[Tuple[float, str, float]]]] = {}
            for bm in ev.get("bookmakers") or []:
                bt = str(bm.get("title") or bm.get("key") or "N/A")
                for mkt in bm.get("markets") or []:
                    if mkt.get("key") != "spreads":
                        continue
                    pair = []
                    for out in mkt.get("outcomes") or []:
                        ta = _norm_team_abbr(out.get("name", ""))
                        if ta not in {h_ab, a_ab}:
                            continue
                        try:
                            pt, pr = float(out.get("point")), float(out.get("price"))
                        except (TypeError, ValueError):
                            continue
                        if np.isfinite(pt) and np.isfinite(pr) and 1.01 <= pr <= 100.0:
                            pair.append((ta, 0.0 if pt == 0.0 else pt, pr))
                    if len(pair) == 2 and pair[0][0] != pair[1][0] and abs(pair[0][1] + pair[1][1]) <= 0.05:
                        al = round(abs(pair[0][1]), 1)
                        for ta, lv, pr in pair:
                            by_abs.setdefault(al, {}).setdefault(ta, []).append((pr, bt, lv))
            if not by_abs:
                continue
            best_abs = max(by_abs, key=lambda k: sum(len(v) for v in by_abs[k].values()))
            opciones = []
            for ta, qs in by_abs[best_abs].items():
                if not qs:
                    continue
                bp, bb, lv = max(qs, key=lambda x: x[0])
                mp = float(np.median([x[0] for x in qs]))
                ls = f"{lv:+.1f}".replace("+-", "-").replace("-0.0", "+0.0")
                opciones.append({"pick_team": ta, "pick_line": float(lv), "pick": f"{ta} {ls}", "mejor_cuota": round(float(bp), 2), "cuota_med": round(mp, 3), "casas_lin": len(qs), "casa": bb})
            if opciones:
                parsed.append({"hora_cot": dt_cot.strftime("%H:%M"), "partido": f"{a_ab} @ {h_ab}", "home_abbr": h_ab, "away_abbr": a_ab, "opciones": opciones})
        return parsed, len(parsed)

    def evaluate_slate(self, feat_df: pd.DataFrame, fb: NBAFeatureBuilder, target_date: str, api_key: Optional[str], solo_por_jugar: bool = True) -> Tuple[pd.DataFrame, int]:
        if not self.is_fitted:
            raise RuntimeError("El modelo debe entrenarse con .fit() antes de evaluar.")
        raw_games, n_games = self.fetch_consensus_odds(target_date, api_key, solo_por_jugar=solo_por_jugar)
        if not raw_games:
            return pd.DataFrame(), n_games
        rows = []
        for g in raw_games:
            ha, aa = g["home_abbr"], g["away_abbr"]
            sh = fb.get_team_snapshot(feat_df, ha, target_date, is_home=True)
            sa = fb.get_team_snapshot(feat_df, aa, target_date, is_home=False)
            x_row = {f"diff_{c}": (float(sh.get(c, np.nan)) - float(sa.get(c, np.nan)) if pd.notna(sh.get(c, np.nan)) and pd.notna(sa.get(c, np.nan)) else np.nan) for c in ROLL_COLS}
            Xp = pd.DataFrame([x_row])[FEATURE_COLS]
            mu_hb = float(self.ridge_pipe.predict(Xp)[0])
            mu_hb = 0.0 if not np.isfinite(mu_hb) else mu_hb
            ih, ia = float(sh.get("injury_out_pts", 0.0) or 0.0), float(sa.get("injury_out_pts", 0.0) or 0.0)
            idiff_h = float(np.clip(ih - ia, -MAX_INJURY_DIFF_PTS, MAX_INJURY_DIFF_PTS))
            mu_raw = mu_hb - idiff_h
            mu_cap = abs(mu_raw) > MAX_MU_ABS
            mu_h = float(np.clip(mu_raw, -MAX_MU_ABS, MAX_MU_ABS))
            pw_cr = float(self.clf_pipe.predict_proba(Xp)[0][1])
            pw_ca = float(_sigmoid(_logit(pw_cr) + (-idiff_h) * self.inj_logit_slope))
            pw_ri = float(norm.cdf(mu_h / self.sigma_prob_cal))
            pw_h = float(np.clip(self.blend_alpha_ridge * pw_ri + (1.0 - self.blend_alpha_ridge) * pw_ca, 1e-6, 1.0 - 1e-6))
            bgap = abs(pw_ri - pw_ca)
            best_op = None
            for op in g["opciones"]:
                ihp = op["pick_team"] == ha
                pw = pw_h if ihp else (1.0 - pw_h)
                pwr = pw_cr if ihp else (1.0 - pw_cr)
                mup = mu_h if ihp else -mu_h
                pc, pp, _ = _compute_spread_probs(op["pick_line"], mu_h, self.sigma_final, is_home=ihp)
                ev_max = ((pc * op["mejor_cuota"]) + pp - 1.0) * 100.0
                ev_med = ((pc * op["cuota_med"]) + pp - 1.0) * 100.0
                c = {**op, "p_win_%": round(pw * 100, 2), "p_win_raw_%": round(pwr * 100, 2), "mu_margen": round(mup, 2), "p_cover_%": round(pc * 100, 2), "p_push_%": round(pp * 100, 2), "EV_med_%": round(ev_med, 2), "EV_%": round(ev_max, 2)}
                if best_op is None or c["EV_med_%"] > best_op["EV_med_%"]:
                    best_op = c
            if best_op is None:
                continue
            ev_ref, pwp, mup = best_op["EV_med_%"], best_op["p_win_%"] / 100.0, best_op["mu_margen"]
            signo_ok = ((mup >= 0 and pwp >= 0.5) or (mup < 0 and pwp < 0.5)) and (bgap <= MAX_PROBA_BRANCH_GAP)
            ev_ext = ev_ref > CAP_EV_APUESTA
            ev_alt = ALERTA_EV_ALTO < ev_ref <= CAP_EV_APUESTA
            dec = "APOSTAR (+EV)" if (ev_ref >= self.ev_threshold * 100.0 and signo_ok and not ev_ext) else ("MARGINAL" if ev_ref > 0.0 else "NO ENTRAR (-EV)")
            flags = ([] if signo_ok else ["SIGNO_MIXTO"]) + (["EV_EXTREMO"] if ev_ext else (["EV_ALTO"] if ev_alt else []))
            aud = "+".join(flags) if flags else "OK"
            rows.append({
                "hora_cot": g["hora_cot"], "partido": g["partido"], "pick": best_op["pick"],
                "mejor_cuota": best_op["mejor_cuota"], "cuota_med": best_op["cuota_med"], "casas_lin": best_op["casas_lin"], "casa": best_op["casa"],
                "p_win_%": best_op["p_win_%"], "mu_margen": best_op["mu_margen"], "p_cover_%": best_op["p_cover_%"],
                "EV_med_%": best_op["EV_med_%"], "EV_%": best_op["EV_%"], "peso_ev_%": 0.0, "monto_sug_COP": 0.0, "EV_COP": 0.0,
                "decision": dec, "auditoria": aud, "coherencia_score": round(_calcular_coherencia_score(signo_ok, ev_alt, pwp, ev_ref, ev_ext), 4),
                "prioridad_tier": _prioridad_auditoria(aud), "p_win_raw_%": best_op["p_win_raw_%"], "p_push_%": best_op["p_push_%"],
                "mu_base": round(mu_hb if best_op["pick_team"] == ha else -mu_hb, 2),
                "inj_diff_pts": round(-idiff_h if best_op["pick_team"] == ha else idiff_h, 2),
                "mu_cap_flag": bool(mu_cap), "branch_gap": round(bgap, 4),
                "ult_home": sh["last_game"], "ult_away": sa["last_game"], "record_away": sa["record"], "record_home": sh["record"],
                "ult5_away": sa["last5_wl"], "ult5_home": sh["last5_wl"], "lesiones_away": sa["lesiones_str"], "lesiones_home": sh["lesiones_str"],
            })
        return (pd.DataFrame(rows).sort_values(["prioridad_tier", "coherencia_score", "EV_med_%"], ascending=[True, False, False]).reset_index(drop=True) if rows else pd.DataFrame()), n_games


def asignar_presupuesto_por_ev(df_picks: pd.DataFrame, presupuesto_jornada: float, min_apuesta: float = MIN_APUESTA_CODERE, paso_redondeo: float = PASO_REDONDEO_COP) -> pd.DataFrame:
    df = df_picks.copy()
    if df.empty:
        return df
    df["peso_ev_%"], df["monto_sug_COP"], df["EV_COP"] = 0.0, 0.0, 0.0
    if not np.isfinite(presupuesto_jornada) or presupuesto_jornada <= 0:
        return df
    ev_num = pd.to_numeric(df["EV_med_%"], errors="coerce").replace([np.inf, -np.inf], np.nan)
    aud_u = df["auditoria"].astype(str).str.upper()
    mask = (df["decision"] == "APOSTAR (+EV)") & ev_num.notna() & (ev_num > 0.0) & (~aud_u.str.contains("SIGNO_MIXTO", na=False)) & (~aud_u.str.contains("EV_EXTREMO", na=False))
    cands = df[mask].sort_values(["prioridad_tier", "coherencia_score", "EV_med_%"], ascending=[True, False, False]).copy()
    if cands.empty or presupuesto_jornada < min_apuesta:
        return df
    max_t = max(1, int(math.floor(presupuesto_jornada / min_apuesta)))
    cands = cands.iloc[:max_t].copy()
    ev_ac = pd.to_numeric(cands["EV_med_%"], errors="coerce").fillna(0.0).clip(lower=0.0, upper=MAX_EV_PARA_PESO)
    ev_p = ev_ac * np.where(cands["prioridad_tier"] == 0, 1.0, 0.5)
    pesos = ev_p / float(ev_p.sum()) if float(ev_p.sum()) > 0 else pd.Series(1.0 / len(cands), index=cands.index)
    asig = {idx: float(min_apuesta) for idx in cands.index}
    rem = max(0.0, float(presupuesto_jornada) - sum(asig.values()))
    if rem >= paso_redondeo:
        for idx in cands.index:
            asig[idx] += _redondear_paso(rem * float(pesos.loc[idx]), paso_redondeo)
    sob = round(float(presupuesto_jornada) - sum(asig.values()), 2)
    if sob >= paso_redondeo:
        for idx in cands.index:
            if sob < paso_redondeo:
                break
            asig[idx] += paso_redondeo
            sob = round(sob - paso_redondeo, 2)
    for idx in cands.index:
        m = float(asig[idx])
        df.loc[idx, "peso_ev_%"] = round(float(pesos.loc[idx]) * 100.0, 2)
        df.loc[idx, "monto_sug_COP"] = m
        df.loc[idx, "EV_COP"] = round(m * (float(ev_num.loc[idx]) / 100.0), 2)
    return df


def _badge(dec: str, aud: str) -> str:
    d, a = str(dec).upper(), str(aud).upper()
    if "APOSTAR" in d and a == "OK":
        return "🟢 APOSTAR"
    if "APOSTAR" in d:
        return "🟡 REVISAR"
    if "EV_EXTREMO" in a or "SIGNO_MIXTO" in a:
        return "⚠️ MARGINAL"
    return "⚪ PASAR"


def render_daily_markdown(fecha: str, actualizado_cot: str, presupuesto: float, n_games: int, metrics: dict, df_picks: pd.DataFrame, bets_df: pd.DataFrame, audit_log: str = "") -> str:
    df = df_picks.copy() if df_picks is not None else pd.DataFrame()
    asignado = float(df["monto_sug_COP"].sum()) if (not df.empty and "monto_sug_COP" in df.columns) else 0.0
    n_act = int((df["monto_sug_COP"] > 0).sum()) if (not df.empty and "monto_sug_COP" in df.columns) else 0
    ev_tot = float(df["EV_COP"].sum()) if (not df.empty and "EV_COP" in df.columns) else 0.0

    hist_txt = "Sin registros"
    if bets_df is not None and not bets_df.empty:
        cerr = bets_df[bets_df["estado"].isin(["Ganada", "Perdida", "Push"])]
        g, p, e = int((cerr["estado"] == "Ganada").sum()), int((cerr["estado"] == "Perdida").sum()), int((cerr["estado"] == "Push").sum())
        wr = (g / (g + p) * 100.0) if (g + p) > 0 else 0.0
        jug = float(cerr["stake_cop"].fillna(0).sum())
        net = float(cerr["neto_cop"].fillna(0).sum())
        roi = (net / jug * 100.0) if jug > 0 else 0.0
        hist_txt = f"**{g}G - {p}P - {e}E** · Win Rate **{wr:.1f}%** · Neto **${net:+,.0f} COP** · ROI **{roi:+.2f}%**"

    lines = [
        f"# Reporte Diario NBA — {fecha}",
        f"*Actualizado (COT): {actualizado_cot}*",
        "",
        "| Métrica | Valor |",
        "| :--- | :--- |",
        f"| Presupuesto jornada | **${presupuesto:,.0f} COP** (mín. Codere ${MIN_APUESTA_CODERE:,.0f}) |",
        f"| Asignado hoy | **${asignado:,.0f} COP** en **{n_act} ticket(s)** ({n_games} juegos) |",
        f"| EV esperado hoy | **+${ev_tot:,.0f} COP** |",
        f"| `sigma_final` | **{metrics.get('sigma_final', 0):.3f}** (saturada: {'SI' if metrics.get('sigma_saturated') else 'NO'}) |",
        f"| Histórico | {hist_txt} |",
        "",
    ]

    if df.empty:
        lines += ["## Cartelera evaluada", "", "> Sin partidos pendientes o sin `ODDS_API_KEY` configurada para hoy.", ""]
    else:
        lines += [
            "## Cartelera evaluada",
            "",
            "| Hora | Partido | Pick | Med (Max) | Casas | Margen | P(Cov) | EV Med | Estado | Monto | Audit |",
            "| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :--- | ---: | :--- |",
        ]
        for _, r in df.iterrows():
            lines.append(
                f"| {r['hora_cot']} | {r['partido']} | **{r['pick']}** | {r['cuota_med']:.3f} ({r['mejor_cuota']:.2f}) | "
                f"{int(r['casas_lin'])} | {r['mu_margen']:+.2f} | {r['p_cover_%']:.1f}% | {r['EV_med_%']:+.1f}% | "
                f"{_badge(r['decision'], r['auditoria'])} | ${r['monto_sug_COP']:,.0f} | `{r['auditoria']}` |"
            )
        apostar = df[df["decision"] == "APOSTAR (+EV)"]
        if not apostar.empty:
            lines += ["", "## Detalle de jugadas `+EV`", ""]
            for i, (_, r) in enumerate(apostar.iterrows(), start=1):
                away, home = [x.strip() for x in str(r["partido"]).split("@")]
                st = float(r["monto_sug_COP"])
                ex = (
                    f"**${st:,.0f} COP** (peso {r['peso_ev_%']:.1f}%) → Retorno ref ${st*r['cuota_med']:,.0f} | Neto ref +${st*(r['cuota_med']-1):,.0f}"
                    if st > 0 else f"Omitida (mín. Codere ${MIN_APUESTA_CODERE:,.0f} o anomalía `{r['auditoria']}`)"
                )
                lines += [
                    f"### {i}. {r['partido']} — `{r['pick']}` ({r['hora_cot']} COT) · `{r['auditoria']}`",
                    f"- **Ejecución:** {ex}",
                    f"- **Métricas:** P(Cover) **{r['p_cover_%']:.2f}%** · P(Win) **{r['p_win_%']:.2f}%** · Margen **{r['mu_margen']:+.2f}** · EV med **{r['EV_med_%']:+.2f}%** (max {r['EV_%']:+.2f}%) · EV **${r['EV_COP']:+.2f} COP**",
                    f"- **Forma:** {away} **{r['record_away']}** `{r['ult5_away']}` (últ. {r['ult_away']}) vs. {home} **{r['record_home']}** `{r['ult5_home']}` (últ. {r['ult_home']})",
                    f"- **Modelo:** `mu_base {r['mu_base']:+.2f}` · `delta_inj {r['inj_diff_pts']:+.2f}` · `P(Win raw) {r['p_win_raw_%']:.2f}%` · `P(Push) {r['p_push_%']:.2f}%`",
                    "<details><summary>Ver lesiones y ajustes</summary>\n",
                    f"- **{away}:** {r['lesiones_away']}",
                    f"- **{home}:** {r['lesiones_home']}",
                    "\n</details>\n",
                ]

    lines += [
        "<details><summary>Validación temporal del modelo</summary>\n",
        f"- Holdout: **{int(metrics.get('n_val', 0))}** partidos (train: {int(metrics.get('n_train', 0))}) · `alpha={metrics.get('ridge_alpha_used', RIDGE_ALPHA):.0f}`",
        f"- Ridge: MAE `{metrics.get('ridge_mae', 0):.3f}` · RMSE `{metrics.get('ridge_rmse', 0):.3f}` · Bias `{metrics.get('ridge_bias', 0):+.3f}`",
        f"- Brier final `{metrics.get('brier_final', 0):.4f}` (clf `{metrics.get('brier_clf_raw', 0):.4f}`, ridge `{metrics.get('brier_ridge', 0):.4f}`) · Log-Loss `{metrics.get('logloss_final', 0):.4f}`",
        f"- `SIGNO_MIXTO`: raw `{metrics.get('signo_mixto_raw_%', 0):.2f}%` → final `{metrics.get('signo_mixto_final_%', 0):.2f}%` · `peso_ridge={metrics.get('blend_alpha_ridge', 0):.2f}`",
        "\n</details>\n",
    ]
    if audit_log:
        lines += ["<details><summary>Log técnico de ejecución</summary>\n", "```text", audit_log.strip(), "```", "\n</details>\n"]
    return "\n".join(lines) + "\n"


def run_ridge_daily(
    fecha_objetivo: str,
    presupuesto_jornada: float = PRESUPUESTO_JORNADA_DEFAULT,
    odds_api_key: Optional[str] = None,
    auto_fetch_espn: bool = True,
    solo_por_jugar: bool = True,
) -> Dict[str, Any]:
    team_pq = _resolve_data_path("nba_team_gamelogs_2010_2027.parquet")
    player_pq = _resolve_data_path("nba_player_gamelogs_2010_2027.parquet")
    injury_pq = _resolve_data_path("nba_injuries_2010_2027.parquet")
    bets_pq = _resolve_data_path("nba_apuestas_log.parquet")

    upd_info = NBADataUpdater(team_pq, player_pq, injury_pq).run(target_date=fecha_objetivo, auto_fetch_espn=auto_fetch_espn)
    print(f"[1/4] Datos actualizados para {fecha_objetivo} (espn_games={upd_info['team_rows_added']}, espn_inj={upd_info['injury_rows_added']}).")

    fb = NBAFeatureBuilder(team_pq, player_pq, injury_pq)
    feat_df, matchups_df = fb.build_matchup_dataset()
    print(f"[2/4] Dataset histórico listo: {len(matchups_df)} filas x {len(matchups_df.columns) if not matchups_df.empty else 0} columnas.")

    model = NBABettingModel(alpha=RIDGE_ALPHA, ev_threshold=EV_THRESHOLD)
    model.fit(matchups_df)
    print(f"[3/4] Modelos entrenados (desde {MIN_TRAIN_DATE}) | sigma_final = {model.sigma_final:.3f}")

    df_picks, n_games = model.evaluate_slate(feat_df=feat_df, fb=fb, target_date=fecha_objetivo, api_key=odds_api_key, solo_por_jugar=solo_por_jugar)
    print(f"[4/4] Cuotas de consenso obtenidas (us,eu,uk) para {fecha_objetivo}: {n_games} partidos pendientes.")

    if df_picks is not None and not df_picks.empty:
        df_picks = asignar_presupuesto_por_ev(df_picks, presupuesto_jornada=presupuesto_jornada)

    bets_df, ok_b = _safe_read_parquet(bets_pq, label="bitácora")
    bets_df = bets_df if (ok_b and bets_df is not None) else pd.DataFrame()
    return {
        "sigma_final": round(float(model.sigma_final), 4),
        "validation_metrics": model.validation_metrics,
        "picks": df_picks,
        "n_games": int(n_games),
        "bets_df": bets_df,
        "rows_extracted": int(len(matchups_df)),
    }
