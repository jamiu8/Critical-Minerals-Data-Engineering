import pandas as pd
from glob import glob
from utils.common import date_files, year_month, merge_datefiles, concat_files

date = concat_files(date_files)

df1 = pd.read_excel(f"./data_files/CBN/ExchRateByCurrency_{year_month}.xlsx")



files = glob("./data_files/world_bank/*NFEM*.csv")
df = concat_files(files)
df.sort_values("price_date", inplace=True)
df.drop_duplicates(inplace=True)
data = df[["price_date", 
           "o_exchange_rate_unofficial",
            "h_exchange_rate_unofficial",
            "l_exchange_rate_unofficial",
            "c_exchange_rate_unofficial"
]]

data.rename(columns={
    "price_date": "date",
    "o_exchange_rate_unofficial": "open_rate",
    "h_exchange_rate_unofficial": "highest_rate",
    "l_exchange_rate_unofficial": "lowest_rate",
    "c_exchange_rate_unofficial": "closing_rate"
}, inplace=True)
data = merge_datefiles(data, date, format="%Y-%m-%d")
data = data[["id", "open_rate", "highest_rate", "lowest_rate", "closing_rate"]]



data.to_csv("./exa.csv", index=False)