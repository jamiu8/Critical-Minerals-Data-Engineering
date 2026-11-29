import pandas as pd
import logging
from glob import glob
from utils.common import year, year_month, date_files, concat_files, merge_datefiles, generate_hash
from utils.db_conn import engine,schema, table_has_data, df_to_sql, execute_sql_file
from utils.logging_config import setup_logging

logger = logging.getLogger("CPI")

def main():
    logger.info("CPI ingestion started.")

    df = pd.read_excel(f"./data_files/CBN/inflrates_{year_month}.xlsx")
    logger.info("inflation data loaded. Rows: %s.", len(df))

    date = concat_files(date_files)

    Cpi_data = df[df["tyear"]>= 2023]

    Cpi_data = Cpi_data[["tyear", "period", "allItemsYearOn", "foodYearOn", "allItemsLessFrmProdAndEnergyYearOn"]]

    Cpi_data.rename(columns={
        "tyear": "year",
        "period": "full_date",
        "allItemsYearOn": "headline_inflation_pct",
        "foodYearOn": "food_inflation_pct",
        "allItemsLessFrmProdAndEnergyYearOn": "core_inflation_pct"
    }, inplace=True)

    Cpi_data = merge_datefiles(Cpi_data, date, format="%B %Y")

    Cpi_data = Cpi_data[["id", "headline_inflation_pct", "food_inflation_pct", "core_inflation_pct"]]

    source = []
    with open(f"./data_files/CBN/inflrates_{year_month}.txt", "r") as file:
            slist = file.read()[-22:]
    Cpi_data["source"] = slist

    hash_cols = ["headline_inflation_pct", "food_inflation_pct", "core_inflation_pct"]
    Cpi_data["record_hash"] = Cpi_data.apply(
            lambda row: generate_hash(row, hash_cols),
            axis=1
    )
    logger.info("All existing row hash has been created")

    Cpi_data_new = Cpi_data[Cpi_data["id"].str.contains(str(year), na=False)]

    logger.info(
        "CPI transformation completed. Historical records: %s. Current-year records: %s.",
        len(Cpi_data), len(Cpi_data_new))

    fact_table = "fact_cpi"
    fact_conflict = ["id"]
    fact_update = ["headline_inflation_pct", "food_inflation_pct", "core_inflation_pct", "record_hash", "source"]
    fact_dtype = None
    fact_path = "./sql/create_tables/fact_cpi.sql"

    logger.info("Creating CPI fact table if required.")
    execute_sql_file(engine, fact_path)
    if table_has_data(engine, fact_table, schema):
        logger.info(
            "CPI fact table contains data. Loading current-year records. Total submitted: %s.",
            len(Cpi_data_new)
        )
        loaded = df_to_sql(
            Cpi_data_new,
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
            "CPI fact table is empty. Loading historical records. Total submitted: %s.",
            len(Cpi_data)
        )
        loaded = df_to_sql(
            Cpi_data,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"Records inserted: {loaded}")

    logger.info("CBN CPI ingestion completed successfully.")

if __name__ == "__main__":
    setup_logging()

    try:
        main()
    except Exception:
        logger.exception("CPI ingestion failed.")
        raise
