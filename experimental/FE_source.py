import pandas as pd
import requests
import time
from utils.common import year, prev_year

url = "https://microdata.worldbank.org/api/tables/data/FCV/WLD_2023_RTFX_v01_M"

fields = [
    "ISO3",
    "year",
    "currency",
    "price_date",
    "exchange_rate_unofficial",
    "o_exchange_rate_unofficial",
    "h_exchange_rate_unofficial",
    "l_exchange_rate_unofficial",
    "c_exchange_rate_unofficial"
]

all_data = []

with requests.Session() as session:


    params = {
        "year": f"{prev_year}-{year}",
        "ISO3": "NGA",
        "fields": ",".join(fields),
        "format": "JSON",
        "limit": 50
    }

    retries = 3

    for attempt in range(retries):
        try:
            response = session.get(url, params=params, timeout=30)

            if 400 <= response.status_code  < 429:
                raise PermissionError(
                    "Comtrade rejected the API key or access.")
                    
            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 10))
                print(f"Rate limited. Waiting {wait} seconds.")
                time.sleep(wait)
                continue
    
            response.raise_for_status()
            result = response.json()
            records = result.get("data", [])

            if not records:
                print(f"No record: available")

            all_data.extend(records)


            df = pd.DataFrame(all_data).drop_duplicates()


            df.to_csv("../data_files/world_bank/NFEM(latest).csv", index=False)

            print(f"Retrieved records: {len(df)}")

            break
        except PermissionError:
            raise
        
        except requests.RequestException as e:
        
            print(f"Request failed: {e}")
        
            if attempt < retries - 1:
                wait = 5 * (2 ** attempt)
                print(f"Retrying in {wait} seconds.")
                time.sleep(wait)
        else:
            raise