import pandas as pd
import glob
import logging
from decimal import Decimal
from sqlalchemy import Numeric
from utils.common import year, date_files, concat_files, merge_datefiles, generate_hash
from utils.db_conn import engine, schema, table_has_data, execute_sql_file, df_to_sql
from utils.logging_config import setup_logging

logger = logging.getLogger("Minerals")

def main():
    path = "./data_files/comtrade"
    files = glob.glob(path + f"/*.csv")
    txt = glob.glob(path + f"/*.txt")
    df = concat_files(files)
    date = concat_files(date_files)
    logger.info("Loaded Comtrade source data. Rows: %s.", len(df))

    df_dim_mineral = df[["cmdCode", "cmdDesc"]]
    df_dim_mineral = df_dim_mineral.drop_duplicates()
    df_dim_mineral["cmdDesc"] = df_dim_mineral["cmdDesc"].str.replace(" ores and concentrates", "", regex=False)
    df_dim_mineral.rename(columns={"cmdCode": "mineral_id", "cmdDesc": "mineral_title"}, inplace=True)
    logger.info("Prepared mineral dimension. Records: %s.", len(df_dim_mineral))

    df_fact_mineral = df[["refPeriodId", "cmdCode", "netWgt", "fobvalue"]].sort_values("refPeriodId").reset_index(drop=True)
    df_fact_mineral.rename(columns={"refPeriodId": "full_date", 
                                "cmdCode": "mineral_id", 
                                "netWgt": "net_weight_kg",
                                "fobvalue": "fob_usd"}, inplace=True)

    df_fact_mineral = merge_datefiles(df_fact_mineral, date)
    df_fact_mineral = df_fact_mineral[["id"] + [col for col in df_fact_mineral.columns if col !="id"]]
    logger.info("Merged Comtrade records with the date dimension.")

    source = []
    for t in txt:
        with open(t, "r") as file:
            slist = file.read()[-15:]
        source.append(slist)
    source_map = {
        file.split("_")[0]: file
        for file in source
    }
    df_fact_mineral["source"] = (df_fact_mineral["mineral_id"].astype(str).map(source_map))

    df_fact_mineral["unit_usd_kg"] = (df_fact_mineral["fob_usd"] / df_fact_mineral["net_weight_kg"])

    df_fact_mineral["fob_usd"] = df_fact_mineral["fob_usd"].apply(
        lambda x: Decimal(str(x)).quantize(Decimal("0.01"))
        if pd.notna(x) else None
    )
    df_fact_mineral["unit_usd_kg"] = df_fact_mineral["unit_usd_kg"].apply(
        lambda x: Decimal(str(x)).quantize(Decimal("0.01"))
        if pd.notna(x) else None
    )

    hash_cols = ["net_weight_kg",	"fob_usd", "unit_usd_kg"]

    df_fact_mineral["record_hash"] = df_fact_mineral.apply(
        lambda row: generate_hash(row, hash_cols),
        axis=1
    )
    logger.info("All existing row hash has been created")
    df_fact_mineral_new = df_fact_mineral[df_fact_mineral["id"].str.contains(str(year), na=False)]

    logger.info(
        "Prepared fact data. Total records: %s. Current-year records: %s.",
        len(df_fact_mineral),
        len(df_fact_mineral_new)
    )

    dim_table = "dim_mineral"
    dim_conflict = ["mineral_id"]
    dim_path = "./sql/create_tables/dim_mineral.sql"

    fact_table = "fact_mineral"
    fact_conflict = ["id", "mineral_id"]
    fact_update = ["net_weight_kg",	"fob_usd", "unit_usd_kg", "record_hash", "source"]
    fact_dtype = {
        "fob_usd": Numeric(20, 2),
        "unit_usd_kg": Numeric(20, 6)
    }
    fact_path = "./sql/create_tables/fact_mineral.sql"

    logger.info("Creating or verifying mineral dimension table.")
    execute_sql_file(engine, dim_path)

    loaded = df_to_sql(
            df_dim_mineral,
            engine,
            dim_table,
            schema,
            dim_conflict
        )
    print(f"Mineral dimension records inserted: {loaded}")

    logger.info("Creating or verifying mineral fact table.")
    execute_sql_file(engine, fact_path)

    if table_has_data(engine, fact_table, schema):
        loaded = df_to_sql(
            df_fact_mineral_new,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
    else:
        loaded = df_to_sql(
            df_fact_mineral,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )

    print(f"Mineral fact records inserted or updated: {loaded}")
    logger.info("Comtrade mineral ingestion completed successfully.")


if __name__ == "__main__":
    setup_logging()
    try:
        main()
    except Exception:
        logger.exception("Comtrade mineral ingestion failed.")
        raise