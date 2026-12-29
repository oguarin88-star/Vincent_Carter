"""General utilities: season date lookups and helpers."""

from datetime import datetime

import pandas as pd

from src.config import NBA_IMPORTANT_DATES


def find_season_information(date_str):
    if pd.isna(date_str):
        return {
            "date": None,
            "season": None,
            "year1": None,
            "year2": None,
            "reg_season_start_date": None,
            "reg_season_end_date": None,
            "postseason_start_date": None,
            "postseason_end_date": None,
            "season_type": "Unknown",
        }

    dt = pd.to_datetime(date_str, format="mixed", errors="coerce")
    if pd.isna(dt):
        raise ValueError(f"Could not parse date: {date_str}.")
    date_obj = dt.to_pydatetime().replace(hour=0, minute=0, second=0, microsecond=0)
    norm_str = date_obj.strftime("%Y-%m-%d")

    # Iterate over each season
    for season, info in NBA_IMPORTANT_DATES.items():
        reg_season_start_date = datetime.strptime(info["reg_season_start_date"], "%Y-%m-%d")
        reg_season_end_date = datetime.strptime(info["reg_season_end_date"], "%Y-%m-%d")
        postseason_start_date = datetime.strptime(info["postseason_start_date"], "%Y-%m-%d")
        postseason_end_date = datetime.strptime(info["postseason_end_date"], "%Y-%m-%d")

        # Include preseason window (July 1 of year1 through regular season start)
        year1 = int(season.split("-")[0])
        preseason_start_date = datetime(year1, 7, 1)

        if preseason_start_date <= date_obj <= postseason_end_date:
            season_info = {
                "date": norm_str,
                "season": season,
                "year1": season.split("-")[0],
                "year2": season.split("-")[1],
                "reg_season_start_date": info["reg_season_start_date"],
                "reg_season_end_date": info["reg_season_end_date"],
                "postseason_start_date": info["postseason_start_date"],
                "postseason_end_date": info["postseason_end_date"],
            }

            if date_obj < reg_season_start_date:
                season_info["season_type"] = "Preseason"
            elif reg_season_start_date <= date_obj <= reg_season_end_date:
                season_info["season_type"] = "Regular Season"
            elif postseason_start_date <= date_obj <= postseason_end_date:
                season_info["season_type"] = "Playoffs"
            else:
                season_info["season_type"] = "Other"

            return season_info

    # If no matching season is found, raise an error
    raise ValueError(f"Could not find season information for date: {norm_str}.")


def determine_season_type(date, important_dates):
    date = pd.to_datetime(date, format="mixed", errors="coerce")
    if pd.isna(date):
        return pd.Series([None, None, None, None, None, None])
    day_of_week = date.dayofweek
    month = date.month

    for season, dates in important_dates.items():
        reg_start_date = pd.to_datetime(dates["reg_season_start_date"])
        reg_end_date = pd.to_datetime(dates["reg_season_end_date"])
        post_start_date = pd.to_datetime(dates["postseason_start_date"])
        post_end_date = pd.to_datetime(dates["postseason_end_date"])

        if reg_start_date <= date <= reg_end_date:
            month_of_season = (date.to_period("M") - reg_start_date.to_period("M")).n + 1
            week_of_season = (date.to_period("W-SUN") - reg_start_date.to_period("W-SUN")).n + 1
            return pd.Series([season, "reg", day_of_week, month, month_of_season, week_of_season])
        elif post_start_date <= date <= post_end_date:
            month_of_season = (date.to_period("M") - post_start_date.to_period("M")).n + 1
            week_of_season = (date.to_period("W-SUN") - post_start_date.to_period("W-SUN")).n + 1
            return pd.Series([season, "post", day_of_week, month, month_of_season, week_of_season])

    return pd.Series([None, None, None, None, None, None])


def add_season_timeframe_info(df):
    dt_series = pd.to_datetime(df["game_datetime"], format="mixed", errors="coerce")
    season_info_columns = dt_series.apply(
        lambda x: determine_season_type(x, NBA_IMPORTANT_DATES)
    )
    season_info_columns.columns = [
        "season",
        "season_type",
        "day_of_week",
        "month",
        "month_of_season",
        "week_of_season",
    ]
    df = pd.concat([df, season_info_columns], axis=1)
    return df
