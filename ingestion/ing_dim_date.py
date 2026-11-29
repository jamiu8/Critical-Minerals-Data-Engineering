import pandas as pd
import logging
from sqlalchemy import text
from utils.db_conn import engine, table_exists, table_has_data, df_to_sql
from utils.common import year, date_files, concat_files
from utils.logging_config import setup_logging

logger = logging.getLogger("Date_dimension")

# yaerly script.
def main():
    logger.info("Date dimension ingestion started.")
                
    dim_date = concat_files(date_files)
    dim_date["full_date"] = pd.to_datetime(dim_date["full_date"])
    table_name = "dim_date"
    schema = "analytics"
    conflict = ["id"]

    if table_exists(engine, table_name, schema):
        if table_has_data(engine, table_name, schema):
            logger.info("Date dimension contains data. Loading records for %s.", year)
            c_date = pd.read_csv(f"./data_files/date/{year}.csv")
            c_date["full_date"] = pd.to_datetime(c_date["full_date"])
            loaded = df_to_sql(c_date, engine, table_name, schema, conflict)
            print(f"Date records inserted: {loaded}")

        else:
            logger.info(
                "Date dimension is empty. Loading complete date dataset. Records submitted: %s.",
                len(dim_date)
            )
            loaded = df_to_sql(dim_date, engine, table_name, schema, conflict)
            print(f"Date records inserted: {loaded}")

    else:
        logger.info("Date dimension table does not exist. Creating table.")
        date_table = """
        CREATE TABLE IF NOT EXISTS analytics.dim_date(
            id VARCHAR(20) PRIMARY KEY,
            full_date DATE NOT NULL UNIQUE,
            year INT NOT NULL,
            month INT NOT NULL,
            month_name VARCHAR(10) NOT NULL,
            day INT NOT NULL,
            quarters VARCHAR(5) NOT NULL
        );
        """

        with engine.begin() as conn:
            conn.execute(text(date_table))
        logger.info("Date dimension table created successfully.")

        loaded = df_to_sql(dim_date, engine, table_name, schema, conflict)
        print(f"Date records inserted: {loaded}")
    logger.info("Date dimension ingestion completed successfully.")

if __name__ == "__main__":
    setup_logging()

    try:
        main()
    except Exception:
        logger.exception("Date dimension ingestion failed.")
        raise