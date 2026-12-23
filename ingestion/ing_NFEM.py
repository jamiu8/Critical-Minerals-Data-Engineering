import pandas as pd
import logging
from sqlalchemy import Numeric
from utils.common import year, year_month, date_files, concat_files, merge_datefiles, generate_hash, convert_decimal
from utils.db_conn import engine, schema, table_has_data, execute_sql_file, df_to_sql
from utils.logging_config import setup_logging

logger = logging.getLogger("NFX")

def main():
    logger.info("Starting exchange rate ingestion.")
    cbnfx = pd.read_excel(f"./data_files/CBN/ExchRateByCurrency_{year_month}.xlsx")
    date = concat_files(date_files)
    logger.info("Loaded CBN exchange rate data. Rows: %s.", len(cbnfx))

    cbnfx = cbnfx[["ratedate", "weightedAvgRate", "closingrate"]].rename(
        columns={
            "ratedate": "full_date",
            "weightedAvgRate": "rate_ngn_usd",
            "closingrate": "close"
        }
    )
    cbnfx["full_date"] = pd.to_datetime(cbnfx["full_date"], format="%B-%d-%Y")
    cbnfx = cbnfx[cbnfx["full_date"] >= "2025-01-01"]
    logger.info("Prepared CBN exchange rates from 2025 onward. Records: %s.", len(cbnfx))

    hash_cols = ["rate_ngn_usd", "close"]
    fact_table = "fact_nfx"
    fact_conflict = ["id"]
    fact_update = ["rate_ngn_usd", "close", "record_hash"]
    detype = ["rate_ngn_usd", "close"]
    fact_dtype = {
            "rate_ngn_usd": Numeric(20, 2),
            "close": Numeric(20, 2)
    }
    fact_path = "./sql/create_tables/fact_nfx.sql"

    logger.info("Creating or verifying exchange rate fact table.")
    execute_sql_file(engine, fact_path)

    if table_has_data(engine, fact_table, schema):
        logger.info("Exchange rate fact table already contains data.")
        cbnfx = merge_datefiles(cbnfx, date)
        cbnfx.drop_duplicates(subset=["id"], inplace=True)
        cbnfx["year"] = cbnfx["id"].str[-4:].astype(int)
        cbnfx = cbnfx[["id", "year", "rate_ngn_usd", "close"]]
        cbnfx = cbnfx[cbnfx["year"] == year]
        cbnfx["record_hash"] = cbnfx.apply(
            lambda row: generate_hash(row, hash_cols),
            axis=1
        )
        fact_nfx = convert_decimal(cbnfx, detype)
        logger.info("Prepared current-year exchange rate records. Rows: %s.", len(cbnfx))

        loaded = df_to_sql(
            cbnfx,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )

    else:
        logger.info("Exchange rate fact table is empty. Preparing historical data.")
        url = "https://raw.githubusercontent.com/bukunmialuko/cbn-rates/main/data/rates.csv"

        df = pd.read_csv(url)
        df["date"] = pd.to_datetime(df["date"])
        gitfx = df[
            (df["date"] >= "2023-01-01") &
            (df["date"] < "2025-01-01") &
            (df["code"] == "USD")
        ].copy().reset_index()
        gitfx = gitfx[["date", "mid"]].rename(columns={"date": "full_date", "mid": "rate_ngn_usd"})
        logger.info("Prepared historical USD exchange rates from GitHub. Rows: %s.", len(gitfx))

        fact_nfx = pd.concat([cbnfx, gitfx], ignore_index=True, sort=False)
        fact_nfx.sort_values("full_date", inplace=True)

        fact_nfx = merge_datefiles(fact_nfx, date)
        fact_nfx.drop_duplicates(subset=["id"], inplace=True)
        fact_nfx["year"] = fact_nfx["id"].str[-4:].astype(int)
        fact_nfx = fact_nfx[["id", "year", "rate_ngn_usd", "close"]]
        fact_nfx = convert_decimal(fact_nfx, detype)
        logger.info("Prepared combined historical and CBN exchange rate data. Rows: %s.", len(fact_nfx))

        fact_nfx["record_hash"] = fact_nfx.apply(
                lambda row: generate_hash(row, hash_cols),
                axis=1
            )
        logger.info("All existing row hash has been created")

        loaded = df_to_sql(
            fact_nfx,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
    print(f"Exchange rate records inserted or updated: {loaded}")
    logger.info("Exchange rate ingestion completed successfully.")


if __name__ == "__main__":
    setup_logging()
    try:
        main()
    except Exception:
        logger.exception("CBN exchange rate ingestion failed.")
        raise