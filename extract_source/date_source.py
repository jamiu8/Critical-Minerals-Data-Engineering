import pandas as pd
import logging
from datetime import datetime
from utils.common import year
from utils.logging_config import setup_logging

logger = logging.getLogger("Date_data")

def date_data(year):
    logger.info("Starting date dimension generation for year=%s", year)

    date = pd.date_range(
        start=f"{year}-01-01",
        end=f"{year}-12-31",
        freq="D"
    )

    df = pd.DataFrame(
        {"full_date": date}
    )

    df["year"] = df["full_date"].dt.year
    df["month"] = df["full_date"].dt.month
    df["month_name"] = df["full_date"].dt.month_name()
    df["day"] = df["full_date"].dt.day
    df["quarters"] = "Q" + df["full_date"].dt.quarter.astype(str)
    df["id"] = (
        df["quarters"].astype(str)
        + df["day"].astype(str)
        + df["month_name"].astype(str).str[:3]
        + df["year"].astype(str)
    )

    df = df[["id"] + [col for col in df.columns if col != "id"]]

    df.to_csv(f"./data_files/date/{year}.csv", index=False)
    logger.info("Date dimension saved successfully for year=%s. Total records=%s", year, len(df))


if __name__ == "__main__":
    setup_logging()

    try:
        date_data(year)
    except Exception:
        logger.exception("Date dimension generation failed for year=%s", year)
        raise
