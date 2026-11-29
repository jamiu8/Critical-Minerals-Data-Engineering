import os
import requests
import pandas as pd
import time
from datetime import datetime
from glob import glob
from utils.common import year, concat_files

Ccodes = [260900, 261590, 260800, 261100]

url = "https://comtradeapi.un.org/data/v1/get/C/M/HS?"

API_KEY = os.getenv("COMTRADE_API_KEY")

def comtrade_download(year, CCode, retries=3):

    params = {
        "period": ",".join(
            f"{year}{month:02d}" for month in range(1, 13)
        ),
        "reporterCode": 566,
        "partnerCode": 0,
        "flowCode": "X",
        "cmdCode": CCode,
        "breakdownMode": "plus",
        "includeDesc": "True",
    }

    headers = {
        "Ocp-Apim-Subscription-Key": API_KEY,
        "Accept": "application/json"
    }

    for attempt in range(retries + 1):
        try:
            response = requests.get(
                url,
                params=params,
                headers=headers,
                timeout=120
            )

            response.raise_for_status()

            data = response.json()["data"]

            if not data:
                print(f"No data: {CCode}, {year}")
                return False

            df = pd.DataFrame(data)

            filepath = f"./data_files/comtrade/{CCode}_{year}.csv"

            df.to_csv(filepath, index=False)

            print(f"Downloaded {CCode} for {year}")

            return True

        except requests.RequestException as e:
            print(f"Request failed: {e}")

            if attempt < retries:
                wait = 5 * (2 ** attempt)
                time.sleep(wait)

    return False


for code in Ccodes:
    for y in range(year - 3, year + 1):
        comtrade_download(y, code)
        time.sleep(1)