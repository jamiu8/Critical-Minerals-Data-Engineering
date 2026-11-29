import pandas as pd
import logging
from datetime import datetime
from sqlalchemy import Numeric
from utils.common import prev_year, year, date_files, convert_decimal, generate_hash, concat_files
from utils.db_conn import engine, schema, table_has_data, df_to_sql, execute_sql_file
from utils.logging_config import setup_logging

logger = logging.getLogger("Fiscal")

def ex_data(df, value_name):
    now = datetime.now()
    year = now.year - 3
    bat = df[["SERIES_CODE", "INDICATOR"]]
    for m in range (4):
        bat = pd.concat([bat, df[[str(year)]]], axis=1)
        year += 1
    bat = bat.melt(
        id_vars=["SERIES_CODE", "INDICATOR"],
        var_name="year",
        value_name=value_name
    )

    bat.drop(columns=["SERIES_CODE", "INDICATOR"], inplace=True)
    return bat

def main():
    logger.info("Fiscal data ingestion started.")

    df1 = pd.read_csv(f"./data_files/IMF/GGR_{prev_year}.csv")
    df2 = pd.read_csv(f"./data_files/IMF/GGX_{prev_year}.csv")
    date = concat_files(date_files)
    logger.info("Source files loaded. GGR rows: %s. GGX rows: %s.", len(df1), len(df2))

    df1 = ex_data(df1, "ggr_ngn_bn")
    df2 = ex_data(df2, "ggx_ngn_bn")
    logger.info("Source data transformed. GGR records: %s. GGX records: %s.", len(df1), len(df2))


    fact_fiscal = df1.merge(
        df2[["year", "ggx_ngn_bn"]],
        on="year",
        how="left"
    )
    fact_fiscal["year"] = fact_fiscal["year"].astype(int)

    dim_year = (
        date[['year', 'id']]
        .drop_duplicates(subset=['year'], keep="first")
    )

    fact_fiscal = fact_fiscal.merge(
        dim_year,
        on='year',
        how='left'
    )
    fact_fiscal = fact_fiscal[["id"] + [col for col in fact_fiscal.columns if col !="id"]]

    hash_cols = ["ggr_ngn_bn", "ggx_ngn_bn"]
    fact_fiscal = convert_decimal(fact_fiscal, hash_cols)
    fact_fiscal["record_hash"] = fact_fiscal.apply(
        lambda row: generate_hash(row, hash_cols), axis=1
    )
    logger.info("All existing row hash has been created")

    fact_fiscal_new = fact_fiscal[fact_fiscal["year"] == year]
    logger.info(
        "Fiscal fact transformation completed. Historical records: %s. Current-year records: %s.",
        len(fact_fiscal), len(fact_fiscal_new)
    )

    fact_table = "fact_fiscal"
    fact_conflict = ["id"]
    fact_update = ["ggr_ngn_bn", "ggx_ngn_bn", "record_hash"]
    fact_dtype = {
        "ggr_ngn_bn": Numeric(20, 2),
        "ggx_ngn_bn": Numeric(20, 6)
    }
    fact_path = "./sql/create_tables/fact_fiscal.sql"

    logger.info("Creating fiscal fact table if required.")
    execute_sql_file(engine, fact_path)
    if table_has_data(engine, fact_table, schema):
        logger.info(
            "Fiscal fact table contains data. Loading current-year records. Total submitted: %s.",
            len(fact_fiscal_new)
        )
        loaded = df_to_sql(
            fact_fiscal_new,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"Records inserted or updated: {loaded}")
              
    else:
        logger.info(
            "Fiscal fact table is empty. Loading historical records. Total submitted: %s.",
            len(fact_fiscal)
        )
        loaded = df_to_sql(
            fact_fiscal,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"Records inserted or updated: {loaded}")

    logger.info("IMF fiscal data ingestion completed successfully.")

if __name__ == "__main__":

    setup_logging()

    try:
        main()
    except Exception:
        logger.exception("Fiscal data ingestion failed.")
        raise
