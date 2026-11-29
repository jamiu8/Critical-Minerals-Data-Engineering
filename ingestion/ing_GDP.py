import pandas as pd
import logging
from sqlalchemy import Numeric
from utils.common import year_month, year, date_files, concat_files, load_wb, convert_decimal, generate_hash
from utils.GDP_utils import sectors, ex_data_v
from utils.db_conn import engine, schema, df_to_sql, table_has_data, execute_sql_file
from utils.logging_config import setup_logging

logger = logging.getLogger("GDP")
pd.options.display.float_format = "{:,.2f}".format

def main():
    logger.info("GDP ingestion started.")

    path = f"./data_files/NBS/147_{year_month}.zip"
    fpath = "./data_files/NBS/GDP/"

    date = concat_files(date_files)

    logger.info("Loading GDP workbook.")

    wb = load_wb(fpath, path)
    ws1 = wb["GDP_Curr_K_dfl_%Distrn"]
    ws2 = wb["real gdp growth rate %"]

    dim_sector = pd.DataFrame(sectors, columns=["sector_name"])
    dim_sector["sector_id"] = pd.Series(range(1, len(dim_sector)+1)).astype(str).str.zfill(3)

    logger.info("Extracting GDP value data.")
    start_v = "Gross Domestic Product At 2019 Constant Basic Prices (=N=Million)"
    stop_v = "Implicit Price Deflators"
    p_row = [4, 5]
    observation1 = ex_data_v(ws1, start_v, stop_v, p_row, 50)

    fact_GDP = observation1.melt(
        id_vars="sector_name",
        var_name="period",
        value_name="gdp_ngn_m"
    )

    logger.info("Extracting GDP growth data.")
    startv = "AGRICULTURE"
    stopv = "46. OTHER SERVICES"
    pcol = [6, 7]
    df2 = ex_data_v(ws2, startv, stopv, pcol, 5)

    for x in df2.columns.values:
        if x == "Q2_Q1":
            df2.rename(columns={"Q2_Q1":
                            "2026_Q2"}, inplace=True)
    df2 = df2.melt(
        id_vars="sector_name",
        var_name="period",
        value_name="gdp_growth_pct"   
    )


    fact_GDP = fact_GDP.merge(
        df2[["sector_name", "period", "gdp_growth_pct"]],
        on=["sector_name", "period"],
        how="left"
    )

    fact_GDP[["year", "quarters"]] = fact_GDP["period"].str.split("_", expand=True)
    fact_GDP["year"] = fact_GDP["year"].astype(int)
    fact_GDP.drop(columns=["period"], inplace=True)

    date_unique = date.drop_duplicates(
        subset=["year", "quarters"],
        keep="first" # the 1st day of a quarter is used as id of the quarter. for continuity with other data sets.
    )
    fact_GDP = fact_GDP.merge(
        date_unique[["id", "year", "quarters"]],
        on=["year", "quarters"],
        how="left"
    )

    fact_GDP = fact_GDP.merge(
        dim_sector[["sector_id", "sector_name"]],
        on="sector_name",
        how="left"
    )

    fact_GDP.drop(columns=["quarters", "year", "sector_name"], inplace=True)
    fact_GDP = fact_GDP[["id", "sector_id", "gdp_ngn_m", "gdp_growth_pct"]]
    fact_GDP = convert_decimal(fact_GDP, columns=["gdp_ngn_m"])
    fact_GDP["record_hash"] = fact_GDP.apply(
        lambda row: generate_hash(row, columns=["gdp_ngn_m", "gdp_growth_pct"]), 
        axis=1
    )
    logger.info("All existing row hash has been created")

    fact_GDP_new = fact_GDP[fact_GDP["id"].str.contains(str(year), na=False)]
    
    logger.info(
        "GDP transformation completed. Historical records: %s. Current-year records: %s.",
        len(fact_GDP), len(fact_GDP_new)
    )

    dim_table = "dim_gdp"
    dim_conflict = ["sector_id"]
    dim_path = "./sql/create_tables/dim_gdp.sql"

    fact_table = "fact_gdp"
    fact_conflict = ["id", "sector_id"]
    fact_update = ["gdp_ngn_m", "gdp_growth_pct", "record_hash"]
    fact_dtype = {
        "gdp_ngn_m": Numeric(20, 2)
    }
    fact_path = "./sql/create_tables/fact_gdp.sql"

    logger.info("Creating GDP dimension table if required.")
    execute_sql_file(engine, dim_path)

    logger.info("Loading GDP dimension records. Total submitted: %s.", len(dim_sector))
    loaded = df_to_sql(
        dim_sector,
        engine,
        dim_table,
        schema,
        dim_conflict
    )
    print(f"GDP dimension records inserted: {loaded}")

    logger.info("Creating GDP fact table if required.")
    execute_sql_file(engine, fact_path)

    if table_has_data(engine, fact_table, schema):
        logger.info(
            "GDP fact table contains data. Loading current-year records. Total submitted: %s.",
            len(fact_GDP_new)
        )
        loaded = df_to_sql(
            fact_GDP_new,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"GDP records inserted or updated: {loaded}")

    else:
        logger.info(
            "GDP fact table is empty. Loading historical records. Total submitted: %s.",
            len(fact_GDP)
        )

        loaded = df_to_sql(
            fact_GDP,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"GDP records inserted: {loaded}")

    logger.info("GDP ingestion completed successfully.")


if __name__ == "__main__":

    setup_logging()

    try:
        main()
    except Exception:
        logger.exception("GDP ingestion failed.")
        raise


