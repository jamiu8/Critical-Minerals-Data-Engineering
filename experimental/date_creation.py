import pandas as pd
import numpy as np
from datetime import datetime
from dateutil.relativedelta import relativedelta

df = pd.DataFrame()

df["month"] = None
df["month_name"] = None

short_m = ["April", "June", "September", "November"]


date = datetime.now()
year = date.year 


for d in range(1, 13):
    month_name = date.strftime("%B")
    month = date.strftime("%m")

    df.loc[len(df)] = [month, month_name]


    date = date - relativedelta(months=1)

df = df.sort_values("month").reset_index(drop=True)
df["month"] = df["month"].astype(int)


def date_data(year, df):
    df["year"] = year

    df = df.loc[df.index.repeat(31)].copy()

    df["days"] = df.groupby(["month", "month_name", "year"]).cumcount() + 1

    df = df[~(df["month_name"].isin(short_m) & (df["days"] == 31))]

    if year % 4 == 0:
        df = df[~((df["month_name"] == "February") & (df["days"] > 29))]

    else:
        df = df[~((df["month_name"] == "February") & (df["days"] > 28))]


    df = df.reset_index(drop=True)
    conditions = [
        df["month"] <= 3,
        df["month"] <= 6,
        df["month"] <= 9
    ]

    choices = ["Q1", "Q2", "Q3"]

    df["Quarter"] = np.select(conditions, choices, default="Q4")

    df.to_csv(f"../data_files/date/{year}.csv", index=False)

date_data(2023, df)


