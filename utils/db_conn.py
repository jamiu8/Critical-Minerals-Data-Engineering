import os
import logging
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import URL, MetaData, Table, text, create_engine, inspect, select, exists
from sqlalchemy.dialects.postgresql import insert

logger = logging.getLogger("db_conn")

load_dotenv()

url = URL.create(
    drivername="postgresql+psycopg",
    username=os.getenv("DB_USER"),
    password=os.getenv("DB_PASSWORD"),
    host=os.getenv("DB_HOST"),
    port=int(os.getenv("DB_PORT")),
    database=os.getenv("DB_NAME")
)

engine = create_engine(url)
schema = "analytics"

def table_exists(engine, table_name, schema):
    inspector = inspect(engine)

    exist = inspector.has_table(table_name, schema=schema)

    logger.info(
        "Table existence checked. Schema: %s. Table: %s. Exists: %s.",
        schema, table_name, exist
    )

    return exist 


def table_has_data(engine, table_name, schema):

    if not table_exists(engine, table_name, schema):
        return False

    table = Table(
        table_name,
        MetaData(),
        schema=schema,
        autoload_with=engine
    )

    query = select(exists().select_from(table))

    with engine.connect() as conn:
        has_data = conn.execute(query).scalar()
    logger.info(
        "Table data check completed. Schema: %s. Table: %s. Has data: %s.",
        schema, table_name, has_data
    )
    return has_data

def insert_method(conflict_col=None, update_col=None, hash_col=None):

    def insert_on_conflict(pd_table, conn, keys, data_iter):
        data = [dict(zip(keys, row)) for row in data_iter]

        logger.info(
            "Preparing database insert. Table: %s. Records: %s.",
            pd_table.name, len(data)
        )
        stmt = insert(pd_table.table).values(data)

        if update_col:
            updated_stmt = stmt.on_conflict_do_update(
                index_elements=conflict_col,
                set_={
                    col: stmt.excluded[col]
                    for col in update_col
                },
                where=(
                    pd_table.table.c[hash_col].is_distinct_from(
                        stmt.excluded[hash_col]
                    ) if hash_col else None
                )
            )

        else:
            updated_stmt = stmt.on_conflict_do_nothing(
                index_elements=conflict_col
            )

        result = conn.execute(updated_stmt.returning(1))
        logger.info("Database insert operation completed. Table: %s.", pd_table.name)
        rows_affected = len(result.fetchall())

        return rows_affected

    return insert_on_conflict


def df_to_sql(df, engine, table_name, schema, conflict_col=None, dtype=None, update_col=None, hash_col=None):
    logger.info(
        "Starting DataFrame database load. Schema: %s. Table: %s. Rows: %s.",
        schema, table_name, len(df)
    )
    rows_affected = df.to_sql(
        name=table_name,
        con=engine,
        schema=schema,
        if_exists="append",
        index=False,
        dtype=dtype,
        method=insert_method(conflict_col, update_col, hash_col)
    )
    rows_affected = rows_affected or 0
    logger.info(
        "Database load completed. Schema: %s. Table: %s. Rows inserted or updated: %s.",
        schema, table_name, rows_affected
    )
    return rows_affected

def execute_sql_file(engine, file_path):
    logger.info("Executing SQL file: %s.", file_path)

    with open(file_path, "r", encoding="utf-8") as file:
        sql_query = file.read()

    with engine.begin() as conn:
        conn.execute(text(sql_query))

    logger.info("SQL file executed successfully: %s.", file_path)


