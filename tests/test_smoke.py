"""Smoke tests for package structure, date normalization, preseason lookup, and downcast."""

import pandas as pd

import src_compat  # noqa: F401
from src.etl.main_etl import ETLPipeline, _normalize_dt
from src.utils.general_utils import find_season_information


def test_normalize_dt_handles_mixed_and_string_dtype():
    s = pd.Series(["2023-10-05", "2024-01-15 19:30:00", None, "bad-date"], dtype="string")
    out = _normalize_dt(s)
    assert str(out.dtype) == "datetime64[ns]"
    assert pd.notna(out.iloc[0])
    assert pd.notna(out.iloc[1])
    assert pd.isna(out.iloc[2])
    assert pd.isna(out.iloc[3])


def test_find_season_information_handles_preseason():
    info = find_season_information("2023-10-05")
    assert info["season"] == "2023-2024"
    assert info["season_type"] == "Preseason"


def test_downcast_handles_datetime_and_string_dtype():
    df = pd.DataFrame({
        "to_date": pd.Series(["2026-12-28", "2026-12-29"], dtype="datetime64[ns]"),
        "team_name": pd.Series(["LAC", "CHA"], dtype="string"),
        "pts": pd.Series([110.5, 115.2], dtype="float64"),
    })
    out, info = ETLPipeline.downcast_data_types(df, downcast_floats=True)
    assert len(out) == 2
    assert "Savings" in info


if __name__ == "__main__":
    test_normalize_dt_handles_mixed_and_string_dtype()
    test_find_season_information_handles_preseason()
    test_downcast_handles_datetime_and_string_dtype()
    print("[OK] Smoke tests passed.")
