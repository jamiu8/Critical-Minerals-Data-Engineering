import os
import hashlib
import json
import pandas as pd
import zipfile
import logging
from glob import glob
from decimal import Decimal, ROUND_HALF_UP
from openpyxl import load_workbook
from datetime import datetime

logger = logging.getLogger("common")

now = datetime.now()
year = now.year
month = now.month
prev_year = now.year - 1
ryear = now.year - 3
year_month = now.strftime("%Y-%m")

date_files = glob("./data_files/date/*.csv")

def concat_files(file):
    dfs = []
    logger.info("Starting file concatenation. Number of files: %s.", len(file))
    for f in file:
        try:
            df = pd.read_csv(f, index_col=False)
            if not df.empty:
                dfs.append(df)
        except pd.errors.EmptyDataError:
            logger.warning("Skipping file with no data: %s.", f)
            continue
    df = pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()
    logger.info("File concatenation completed. Total rows: %s.", len(df))
    return df

def merge_datefiles(df, date, format="%Y%m%d"):
    logger.info("Starting date dimension merge.")
    df["full_date"] = pd.to_datetime(df["full_date"], format=format, errors="coerce")
    date["full_date"] = pd.to_datetime(date["full_date"])
    
    df = df.merge(
        date[["id", "full_date"]],
        on="full_date",
        how="left"
    )
    unmatched = df["id"].isna().sum()

    if unmatched:
        logger.warning("Date dimension merge completed with %s unmatched records.", unmatched)
    else:
        logger.info("All records matched the date dimension.")

    df.drop(columns=["full_date"], inplace=True)

    return df

def load_wb(fpath, path):
    logger.info("Extracting Excel files from archive: %s.", path)
    with zipfile.ZipFile(path, "r") as zipped:        
        flist = [
            name for name in zipped.namelist()
            if name.endswith(".xlsx")
        ]
        for file in flist:
            zipped.extract(file, fpath)

    logger.info("Archive extraction completed. Excel files found: %s.", len(flist))
    data = sorted(glob(fpath + "*.xlsx"), key=os.path.getmtime, reverse=True)
    wb = load_workbook(data[0], data_only=True)
    logger.info("Workbook loaded successfully: %s.", data[0])
    return wb

def generate_hash(row, columns=None):

    values = row[columns].to_dict() if columns else row.to_dict()

    values = {
        key: None if pd.isna(value) else value
        for key, value in values.items()
    }

    content = json.dumps(values, sort_keys=True, default=str)

    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def convert_decimal(df, columns, decimal_places=2):
    logger.info("Converting decimal columns. Columns: %s.", columns)

    quantizer = Decimal("1").scaleb(-decimal_places)

    for col in columns:
        df[col] = df[col].apply(
            lambda x: Decimal(str(x)).quantize(
                quantizer,
                rounding=ROUND_HALF_UP
            ) if pd.notna(x) else None
        )

    logger.info("Decimal conversion completed.")
    return df
