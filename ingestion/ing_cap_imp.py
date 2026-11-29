import pandas as pd
import logging
from sqlalchemy import Numeric
from utils.common import year_month, ryear, year, date_files, load_wb, concat_files, generate_hash, convert_decimal
from utils.db_conn import engine, schema, table_has_data, df_to_sql, execute_sql_file
from utils.logging_config import setup_logging

logger = logging.getLogger("cap_imp")

pd.options.display.float_format = "{:,.2f}".format

def main():

    logger.info("Capital import ingestion started.")

    inv_type = [
        "Foreign Direct Investment",
        "Portfolio Investment",
        "Other Investment"
    ]

    path = f"./data_files/NBS/143_{year_month}.zip"
    fpath = "./data_files/NBS/capital_imp/"
    date = concat_files(date_files)

    logger.info("Loading capital import workbook.")

    wb = load_wb(fpath, path)
    ws = wb["Table 1 Cap Impt by Type"]

    start_col = None
    stop_col = None

    for row in ws.iter_rows(max_row=10, min_col=40):
        for cell in row:
            if cell.value == ryear and start_col is None:
                start_col = cell.column 

            if cell.value == "qtr on qtr":
                stop_col = cell.column 

            if start_col is not None and stop_col is not None:
                break
        if start_col is not None and stop_col is not None:
            break

    nrow = []
    rdata = []
    to_delete = set()
    for row in ws.iter_rows():
        for cell in row:
            if cell.value in inv_type:
                nrow.append(cell.row)

    nrow = sorted(set(nrow + [3, 4]))

    for cell in ws[4]:
        if isinstance(cell.value, str) and "total" in cell.value.lower():
            to_delete.add(cell.column)

    for row_num in nrow:
        data = [
            ws.cell(row=row_num, column=2).value,
            *[ws.cell(row=row_num, column=col).value 
            for col in range(start_col, stop_col) 
            if col not in to_delete]]
        rdata.append(data)

    df = pd.DataFrame(rdata)
    period = df.iloc[0:2].T
    observation = df.iloc[2:]
    period = period.ffill()
    period.columns = ["year", "quarter"]
    pcol_name = [
        f"{year}_{quarter}"
        for year, quarter in period[["year", "quarter"]].itertuples(index=False, name=None)
    ]

    observation.columns =  pcol_name
    observation.columns.values[0] = "inv_type"

    fact_cap_imp = observation.melt(
        id_vars="inv_type",
        var_name="period",
        value_name="cap_imp_usd_m"
    )

    dim_cap_imp = pd.DataFrame(inv_type, columns=["inv_type"])
    dim_cap_imp["inv_id"] = pd.Series(range(1, len(inv_type)+1)).astype(str).str.zfill(3)

    fact_cap_imp = fact_cap_imp.merge(
        dim_cap_imp[["inv_id", "inv_type"]],
        on=["inv_type"],
        how="left"
    )

    fact_cap_imp[["year", "quarters"]] = fact_cap_imp["period"].str.split("_", expand=True)
    fact_cap_imp["year"] = fact_cap_imp["year"].astype(int)
    date_unique = date.drop_duplicates(
        subset=["year", "quarters"],
        keep="first"
    )

    fact_cap_imp = fact_cap_imp.merge(
        date_unique[["id", "year", "quarters"]],
        on=["year", "quarters"],
        how="left"
    )
    fact_cap_imp.drop(columns=["inv_type", "quarters", "period", "year"], inplace=True)
    fact_cap_imp = fact_cap_imp[["id", "inv_id"] + [col for col in fact_cap_imp.columns if col not in ["id", "inv_id"]]]

    logger.info(
        "Fact table transformation completed. Records: %s.",
        len(fact_cap_imp)
    )

    hash_cols = ["cap_imp_usd_m"]
    fact_cap_imp = convert_decimal(fact_cap_imp, hash_cols)

    fact_cap_imp["record_hash"] = fact_cap_imp.apply(
        lambda row: generate_hash(row, hash_cols), axis=1
    )
    logger.info("All existing row hash has been created")

    fact_cap_imp_new = fact_cap_imp[fact_cap_imp["id"].str.contains(str(year), na=False)]
    logger.info( "Current-year records identified. Year: %s. Records: %s.", year, len(fact_cap_imp_new))


    dim_table = "dim_cap_imp"
    dim_conflict = ["inv_id"]
    dim_path = "./sql/create_tables/dim_cap_imp.sql"

    fact_table = "fact_cap_imp"
    fact_conflict = ["id", "inv_id"]
    fact_update = ["cap_imp_usd_m", "record_hash"]
    fact_dtype = {
        "cap_imp_usd_m": Numeric(20, 2)
    }
    fact_path = "./sql/create_tables/fact_cap_imp.sql"

    logger.info("Creating dimension table if required.")
    execute_sql_file(engine, dim_path)
    
    logger.info("Loading dimension table: %s.", dim_table)
    df_to_sql(
        dim_cap_imp,
        engine,
        dim_table,
        schema,
        dim_conflict
    )

    logger.info("Creating fact table if required.")
    execute_sql_file(engine, fact_path)
    if table_has_data(engine, fact_table, schema):
        logger.info("Fact table contains data. Loading current-year records. total=%s", len(fact_cap_imp_new))
        loaded = df_to_sql(
            fact_cap_imp_new,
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
        logger.info("Fact table is empty. Loading complete historical dataset.")
        loaded = df_to_sql(
            fact_cap_imp,
            engine,
            fact_table,
            schema,
            fact_conflict,
            fact_dtype,
            fact_update,
            "record_hash"
        )
        print(f"Records inserted: {loaded}")

    logger.info("Capital import ingestion completed successfully.")


if __name__ == "__main__":
    setup_logging()

    try:
        main()
    except Exception:
        logger.exception("Capital import ingestion failed.")
        raise