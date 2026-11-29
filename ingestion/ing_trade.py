import pandas as pd
import logging
from openpyxl import load_workbook
from sqlalchemy import Numeric
from utils.common import year_month, year, ryear, date_files, concat_files, load_wb, convert_decimal, generate_hash
from utils.db_conn import engine, schema, execute_sql_file, table_has_data, df_to_sql
from utils.logging_config import setup_logging

logger = logging.getLogger("Trade")

pd.options.display.float_format = "{:,.2f}".format

def main():
    logger.info("Starting Trade data ingestion.")
    date = concat_files(date_files)

    path = f"./data_files/NBS/84_{year_month}.zip"
    fpath = "./data_files/NBS/Trade/"

    logger.info("Loading NBS trade workbook.")
    wb = load_wb(fpath, path)

    ws = wb["TABLE 1"]

    rdata =[]
    start = None
    stop = None
    for row in ws.iter_rows(min_row=30, max_col=3):

        if start is None and any(cell.value == ryear for cell in row):
            start = row[0].row
            continue

        if start is not None and all(cell.value is None for cell in row):
            stop = row[0].row
            break

    if start is None or stop is None:
        raise ValueError("Could not locate the trade data boundaries in the workbook.")
    
    cols = [cell.value for cell in ws[4][1:15]]

    for row in ws.iter_rows(min_row=start, max_row=stop - 1, min_col=2, max_col=15):
        tdata =[]
        for cell in row:
            tdata.append(cell.value)
        rdata.append(tdata)

    fact_trade = pd.DataFrame(rdata, columns=cols)
    fact_trade.columns.values[0] = "year"
    fact_trade.columns.values[1] = "month_name"
    fact_trade["year"] = pd.to_numeric(fact_trade["year"], errors="coerce").astype("Int64")
    fact_trade["year"] = fact_trade["year"].ffill()

    logger.info("Extracted trade data. Rows: %s.", len(fact_trade))

    date_unique = date.drop_duplicates(
        subset=["year", "month_name"],
        keep="first"
    )

    fact_trade = fact_trade.merge(
        date_unique[["id", "year", "month_name"]],
        on= ["year", "month_name"],
        how="left"
    )

    fact_trade.drop(columns=[
        "month_name",
        "year",
        "Total Trade",
        "Non Oils Exports",
        "Exports / Total Trade (%)",
        "Crude Oil /Total Exports (%)",
        "Non Oil Export/Total Export(%)",
        "% Change Imports",
        "% Change Exports"
        ], inplace=True)

    fact_trade = fact_trade[["id"] + [col for col in fact_trade.columns if col !="id"]]
    fact_trade.rename(columns={
        "Imports ": "imports_ngn_m",
        "Exports(fob)": "exports_fob_ngn_m",
        "Balance": "trade_balance_ngn_m",
        "Crude Oil Exports": "crude_oil_exports_ngn_m",
        "Non_Crude Oil Exports": "non_crude_oil_exports_ngn_m"
    }, inplace=True)

    hash_cols = ["imports_ngn_m", 
                "exports_fob_ngn_m",
                "trade_balance_ngn_m",
                "crude_oil_exports_ngn_m",
                "non_crude_oil_exports_ngn_m"]

    fact_trade = convert_decimal(fact_trade, hash_cols)

    fact_trade["record_hash"] = fact_trade.apply(
        lambda row: generate_hash(row, hash_cols),
        axis=1
    )
    logger.info("All existing row hash has been created")

    fact_trade_new = fact_trade[fact_trade["id"].str.contains(str(year), na=False)]
    logger.info(
        "Prepared trade fact data. Total records: %s. Current-year records: %s.",
        len(fact_trade),
        len(fact_trade_new)
    )

    fact_table = "fact_trade"
    fact_conflict = ["id"]
    fact_update = ["imports_ngn_m", 
                "exports_fob_ngn_m",
                "trade_balance_ngn_m",
                "crude_oil_exports_ngn_m",
                "non_crude_oil_exports_ngn_m",
                "record_hash"]
    fact_dtype = {
        "imports_ngn_m": Numeric(20, 2),
        "exports_fob_ngn_m": Numeric(20, 2),
        "trade_balance_ngn_m": Numeric(20, 2),
        "crude_oil_exports_ngn_m": Numeric(20, 2),
        "non_crude_oil_exports_ngn_m": Numeric(20, 2)
    }
    fact_path = "./sql/create_tables/fact_trade.sql"

    logger.info("Creating or verifying trade fact table.")
    execute_sql_file(engine, fact_path)

    if table_has_data(engine, fact_table, schema):
        logger.info("Trade fact table already contains data. Loading current-year records.")
        loaded = df_to_sql(
            fact_trade_new,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
    else:
        logger.info("Trade fact table is empty. Loading all available records.")
        loaded = df_to_sql(
            fact_trade,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
    print(f"Trade records inserted or updated: {loaded}")
    logger.info("Trade data ingestion completed successfully.")

if __name__ == "__main__":
    setup_logging()
    try:
        main()
    except Exception:
        logger.exception("NBS trade data ingestion failed.")
        raise
