import logging
import pandas as pd
import re

logger = logging.getLogger("GDP_utils")
sectors = [
    "Metal Ores",
    "Crude Petroleum and Natural Gas",
    "Coal Mining",
    "Quarrying and Other Minerals",
    "Basic metal, Iron and Steel",
    "Trade",
    "Electricity, Gas, Steam and Air Conditioning Supply",
    "Construction",
    "Cement",
    "Non-Metallic Products",
    "Road Transport",
    "Rail Transport & Pipelines",
    "Water Transport",
    "Transport Services"
]

corrections = {
    "Basic metal , Iron and Steel": "Basic metal, Iron and Steel",
    "TRADE": "Trade",
    "ELECTRICITY, GAS ,STEAM AND AIR CONDITIONING SUPPLY": "Electricity, Gas, Steam and Air Conditioning Supply",
    "CONSTRUCTION": "Construction"
}

def ex_data_v(ws, start_v, stop_v, period, min_row: int):
    logger.info("Starting GDP worksheet extraction.")
    nrow = []
    rdata = []
    start = None
    stop = None
    for row in ws.iter_rows(min_row=min_row, max_row=150, max_col=3):
        for cell in row:
            if cell.value == start_v:
                start = cell.row

            elif (isinstance(cell.value, str)
                and cell.value.strip() == stop_v
                and start is not None):
                stop = cell.row
                break
        if stop is not None:
            break

    if start is None or stop is None:
        raise ValueError("Could not find the GDP heading or Implicit Price Deflators heading.")

    for row in ws.iter_rows(min_row=start + 1, max_row=stop + 1, max_col=3):
        for cell in row:
            if isinstance(cell.value, str):
                value = re.sub(r"^\s*\d+\.\s*", "", cell.value).strip() # strips the numbering in the ws

                # applies corrections for sector that were misspelt in the work sheet
                if value in corrections:
                    cell.value = corrections[value] # maps the correction into a variable
                    value = cell.value

                if value in sectors:
                    nrow.append(cell.row)
                    break
    #wb.save(data[0])
    nrow = sorted(set(nrow + period))
    to_delete = set()
    for row_num in nrow:
        for cell in ws[row_num]:
            if cell.value == "Total":
                to_delete.add(cell.column)
    for col_num in sorted(to_delete, reverse=True):
        ws.delete_cols(col_num)
    for row_num in nrow:            
        data = [cell.value for cell in ws[row_num][:-1]]
        rdata.append(data)
    edf = pd.DataFrame(rdata)
    periods = edf.iloc[0:2, 1:]
    observation = edf[2:]
    periods = periods.T
    periods.columns = ["year", "quarter"]
    periods = periods.ffill()
    periods =[
        f"{year}_{quarters}"
        for year, quarters in periods[["year", "quarter"]].itertuples(index=False, name=None)
    ]
    observation.columns = ["sector_name"] + periods
    observation["sector_name"] = observation["sector_name"].str.replace(r"^\s*\d+\.\s*", "", regex=True)
    logger.info(
        "GDP worksheet extraction completed. Sectors: %s. Periods: %s.",
        len(observation), len(periods)
    )
    return observation