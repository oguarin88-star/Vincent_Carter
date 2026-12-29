"""
Seed lightweight CI SQLite database (data/nba_betting.db) from local parquet data
starting at 2023-09-01 so main_etl.py has historical games and all 4 feature tables.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

import config
from database import ensure_tables_created, get_engine

START_DATE = "2023-09-01"

NBA_TEAM_ID_TO_ABBR = {
    1610612737: "ATL",
    1610612738: "BOS",
    1610612739: "CLE",
    1610612740: "NOP",
    1610612741: "CHI",
    1610612742: "DAL",
    1610612743: "DEN",
    1610612744: "GSW",
    1610612745: "HOU",
    1610612746: "LAC",
    1610612747: "LAL",
    1610612748: "MIA",
    1610612749: "MIL",
    1610612750: "MIN",
    1610612751: "BKN",
    1610612752: "NYK",
    1610612753: "ORL",
    1610612754: "IND",
    1610612755: "PHI",
    1610612756: "PHX",
    1610612757: "POR",
    1610612758: "SAC",
    1610612759: "SAS",
    1610612760: "OKC",
    1610612761: "TOR",
    1610612762: "UTA",
    1610612763: "MEM",
    1610612764: "WAS",
    1610612765: "DET",
    1610612766: "CHA",
}


def _map_team(val) -> str | None:
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return None
    try:
        tid = int(val)
        if tid in NBA_TEAM_ID_TO_ABBR:
            abbr = NBA_TEAM_ID_TO_ABBR[tid]
            return config.TEAM_MAP.get(abbr, abbr)
    except (ValueError, TypeError):
        pass
    s = str(val).strip()
    return config.TEAM_MAP.get(s, s if s in set(config.TEAM_MAP.values()) else None)


def _season_str(val) -> str:
    try:
        yr = int(float(val))
        return f"{yr - 1}-{yr}"
    except (ValueError, TypeError):
        return "2026-2027"


def _load_gamelogs(parquet_path: Path, start_date: str = START_DATE) -> pd.DataFrame:
    df = pd.read_parquet(parquet_path)
    if df.empty:
        return df

    df["game_date_dt"] = pd.to_datetime(df["game_date"], errors="coerce")
    df = df[df["game_date_dt"] >= pd.Timestamp(start_date)].copy()
    df = df.dropna(subset=["game_date_dt"]).sort_values(["game_date_dt", "game_id"]).reset_index(drop=True)
    df["home_code"] = df["team_id"].apply(_map_team)
    df["away_code"] = df["opp_team_id"].apply(_map_team)
    df = df.dropna(subset=["home_code", "away_code"])
    return df


def _build_games_df(logs: pd.DataFrame) -> pd.DataFrame:
    home_rows = logs[logs["home"] == 1].copy()
    if home_rows.empty:
        home_rows = logs.drop_duplicates(subset=["game_id"], keep="first").copy()

    away_lookup = logs.set_index(["game_id", "team_id"])

    records = []
    for _, r in home_rows.iterrows():
        gid = str(r["game_id"])
        h_code = r["home_code"]
        a_code = r["away_code"]
        h_pts = float(r.get("pts", 0.0) or 0.0)

        try:
            away_row = away_lookup.loc[(r["game_id"], r["opp_team_id"])]
            if isinstance(away_row, pd.DataFrame):
                away_row = away_row.iloc[0]
            a_pts = float(away_row.get("pts", 0.0) or 0.0)
        except KeyError:
            a_pts = max(0.0, h_pts - float(r.get("plus_minus", 0.0) or 0.0))

        records.append(
            {
                "game_id": gid,
                "game_datetime": r["game_date_dt"].strftime("%Y-%m-%d %H:%M:%S"),
                "home_team": h_code,
                "away_team": a_code,
                "open_line": 0.0,
                "home_score": h_pts,
                "away_score": a_pts,
                "game_completed": 1,
            }
        )

    return pd.DataFrame(records).drop_duplicates(subset=["game_id"]).reset_index(drop=True)


def _f(row, col: str, default: float = 0.0) -> float:
    val = row.get(col, default)
    if val is None or (isinstance(val, float) and np.isnan(val)):
        return default
    return float(val)


def _build_feature_tables(logs: pd.DataFrame) -> dict[str, pd.DataFrame]:
    tables: dict[str, pd.DataFrame] = {}

    logs = logs.copy()
    logs["team_code"] = logs["team_id"].apply(_map_team)
    logs = logs.dropna(subset=["team_code"]).sort_values(["team_code", "game_date_dt", "game_id"])

    opp_lookup = logs.set_index(["game_id", "team_id"])

    rows_by_team: dict[str, list[dict]] = {}
    for _, r in logs.iterrows():
        t_code = r["team_code"]
        dt_str = r["game_date_dt"].strftime("%Y-%m-%d")
        season_label = _season_str(r.get("season"))
        hist = rows_by_team.setdefault(t_code, [])
        gp_after = len(hist) + 1

        win_val = 1.0 if _f(r, "win", 0.0) > 0 else 0.0
        w_sum = sum(x["win"] for x in hist) + win_val
        l_sum = gp_after - w_sum
        w_pct = w_sum / gp_after if gp_after > 0 else 0.0

        pts_val = _f(r, "pts", 110.0)
        pm_val = _f(r, "plus_minus", 0.0)
        min_val = _f(r, "min", 48.0)
        fga_val = max(_f(r, "fga", 85.0), 1.0)
        fgm_val = _f(r, "fgm", 40.0)
        fg3m_val = _f(r, "fg3m", 12.0)
        fta_val = _f(r, "fta", 20.0)
        tov_val = _f(r, "tov", 13.0)
        oreb_val = _f(r, "oreb", 10.0)
        dreb_val = _f(r, "dreb", 33.0)
        ast_val = _f(r, "ast", 25.0)
        pf_val = _f(r, "pf", 20.0)
        pfd_val = _f(r, "pfd", 20.0)

        try:
            opp_r = opp_lookup.loc[(r["game_id"], r["opp_team_id"])]
            if isinstance(opp_r, pd.DataFrame):
                opp_r = opp_r.iloc[0]
        except KeyError:
            opp_r = {}

        opp_fgm = _f(opp_r, "fgm", fgm_val)
        opp_fga = max(_f(opp_r, "fga", fga_val), 1.0)
        opp_fg_pct = _f(opp_r, "fg_pct", opp_fgm / opp_fga)
        opp_fg3m = _f(opp_r, "fg3m", fg3m_val)
        opp_fg3a = max(_f(opp_r, "fg3a", 34.0), 1.0)
        opp_fg3_pct = _f(opp_r, "fg3_pct", opp_fg3m / opp_fg3a)
        opp_ftm = _f(opp_r, "ftm", 17.0)
        opp_fta = max(_f(opp_r, "fta", fta_val), 1.0)
        opp_ft_pct = _f(opp_r, "ft_pct", opp_ftm / opp_fta)
        opp_oreb = _f(opp_r, "oreb", oreb_val)
        opp_dreb = _f(opp_r, "dreb", dreb_val)
        opp_reb = _f(opp_r, "reb", opp_oreb + opp_dreb)
        opp_ast = _f(opp_r, "ast", ast_val)
        opp_tov = _f(opp_r, "tov", tov_val)
        opp_stl = _f(opp_r, "stl", 7.5)
        opp_blk = _f(opp_r, "blk", 5.0)
        opp_blka = _f(opp_r, "blka", 5.0)
        opp_pf = _f(opp_r, "pf", pfd_val)
        opp_pfd = _f(opp_r, "pfd", pf_val)
        opp_pts = _f(opp_r, "pts", max(pts_val - pm_val, 0.0))

        poss_est = max(fga_val + 0.44 * fta_val - oreb_val + tov_val, 1.0)
        opp_poss = max(opp_fga + 0.44 * opp_fta - opp_oreb + opp_tov, 1.0)

        off_rtg = (pts_val / poss_est) * 100.0
        def_rtg = (opp_pts / opp_poss) * 100.0
        net_rtg = off_rtg - def_rtg

        efg_pct = (fgm_val + 0.5 * fg3m_val) / fga_val
        ts_pct = pts_val / max(2.0 * (fga_val + 0.44 * fta_val), 1.0)
        fta_rate = fta_val / fga_val
        tm_tov_pct = (tov_val / poss_est) * 100.0
        oreb_pct = oreb_val / max(oreb_val + opp_dreb, 1.0)
        dreb_pct = dreb_val / max(dreb_val + opp_oreb, 1.0)
        ast_pct = ast_val / max(fgm_val, 1.0)
        ast_to = ast_val / max(tov_val, 1.0)
        pace = poss_est * (48.0 / max(min_val, 1.0))

        opp_efg_pct = (opp_fgm + 0.5 * opp_fg3m) / opp_fga
        opp_fta_rate = opp_fta / opp_fga
        opp_tov_pct = (opp_tov / opp_poss) * 100.0
        opp_oreb_pct = opp_oreb / max(opp_oreb + dreb_val, 1.0)

        base_record = {
            "season": season_label,
            "team_name": t_code,
            "to_date": dt_str,
            "games": int(gp_after),
            "gp": int(gp_after),
            "w": float(w_sum),
            "l": float(l_sum),
            "w_pct": float(w_pct),
            "min": float(min_val),
            "pts": float(pts_val),
            "plus_minus": float(pm_val),
            "off_rating": float(off_rtg),
            "e_off_rating": float(off_rtg),
            "def_rating": float(def_rtg),
            "e_def_rating": float(def_rtg),
            "net_rating": float(net_rtg),
            "e_net_rating": float(net_rtg),
            "ast_pct": float(ast_pct),
            "ast_to": float(ast_to),
            "ast_ratio": float(ast_pct * 100.0),
            "oreb_pct": float(oreb_pct),
            "dreb_pct": float(dreb_pct),
            "reb_pct": float(min(oreb_pct + dreb_pct, 1.0)),
            "tm_tov_pct": float(tm_tov_pct),
            "efg_pct": float(efg_pct),
            "ts_pct": float(ts_pct),
            "pace": float(pace),
            "e_pace": float(pace),
            "pace_per40": float(pace * (40.0 / 48.0)),
            "poss": float(poss_est),
            "pie": float(max(min(0.5 + (net_rtg / 100.0), 0.99), 0.01)),
            "fta_rate": float(fta_rate),
            "opp_efg_pct": float(opp_efg_pct),
            "opp_fta_rate": float(opp_fta_rate),
            "opp_tov_pct": float(opp_tov_pct),
            "opp_oreb_pct": float(opp_oreb_pct),
            "opp_fgm": float(opp_fgm),
            "opp_fga": float(opp_fga),
            "opp_fg_pct": float(opp_fg_pct),
            "opp_fg3m": float(opp_fg3m),
            "opp_fg3a": float(opp_fg3a),
            "opp_fg3_pct": float(opp_fg3_pct),
            "opp_ftm": float(opp_ftm),
            "opp_fta": float(opp_fta),
            "opp_ft_pct": float(opp_ft_pct),
            "opp_oreb": float(opp_oreb),
            "opp_dreb": float(opp_dreb),
            "opp_reb": float(opp_reb),
            "opp_ast": float(opp_ast),
            "opp_tov": float(opp_tov),
            "opp_stl": float(opp_stl),
            "opp_blk": float(opp_blk),
            "opp_blka": float(opp_blka),
            "opp_pf": float(opp_pf),
            "opp_pfd": float(opp_pfd),
            "opp_pts": float(opp_pts),
        }
        hist.append({"win": win_val, "record": base_record})

    all_records = [item["record"] for team_list in rows_by_team.values() for item in team_list]
    base_df = pd.DataFrame(all_records)

    for table_name in config.ACTIVE_FEATURE_TABLES:
        info = config.FEATURE_TABLE_INFO[table_name]
        cols = list(dict.fromkeys(["season"] + info["info_columns"] + info["feature_columns"]))
        available_cols = [c for c in cols if c in base_df.columns]
        tbl_df = base_df[available_cols].drop_duplicates(subset=info["primary_key"]).reset_index(drop=True)
        tables[table_name] = tbl_df

    return tables


def main() -> None:
    repo_dir = Path(__file__).resolve().parent
    parquet_file = repo_dir / "data" / "nba_team_gamelogs_2010_2027.parquet"
    if not parquet_file.exists():
        parquet_file = repo_dir / "nba_team_gamelogs_2010_2027.parquet"
    if not parquet_file.exists():
        raise FileNotFoundError(f"Parquet source not found: {parquet_file}")

    db_path = Path(os.environ.get("DB_PATH", str(repo_dir / "data" / "nba_betting.db")))
    db_path.parent.mkdir(parents=True, exist_ok=True)

    os.environ["DB_PATH"] = str(db_path)
    engine = get_engine()
    ensure_tables_created(engine)

    logs = _load_gamelogs(parquet_file, start_date=START_DATE)
    games_df = _build_games_df(logs)
    feature_tables = _build_feature_tables(logs)

    with engine.begin() as conn:
        games_df.to_sql("games", conn, if_exists="replace", index=False)
        for t_name, t_df in feature_tables.items():
            t_df.to_sql(t_name, conn, if_exists="replace", index=False)

    engine.dispose()
    size_mb = db_path.stat().st_size / (1024 * 1024)
    print(f"[OK] Seeded {db_path} ({size_mb:.2f} MB) with {len(games_df)} games from {START_DATE}.")
    for t_name, t_df in feature_tables.items():
        print(f"  - {t_name}: {len(t_df)} rows ({len(t_df.columns)} cols)")


if __name__ == "__main__":
    main()
