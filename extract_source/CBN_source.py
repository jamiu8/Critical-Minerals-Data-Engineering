import time
import logging
from playwright.sync_api import sync_playwright, Error, TimeoutError
from datetime import datetime
from utils.common import year_month
from utils.logging_config import setup_logging

# Creating the module logger
logger = logging.getLogger("CBN_source")

data = ["inflrates", "ExchRateByCurrency"]

def get_data(year_month, data, retries):
    secs = 2
    retry = False

    logger.info("Starting extraction, dataset=%s, period=%s", data, year_month)

    with sync_playwright() as p:
        browser = p.chromium.launch()

        page = browser.new_page()

        try:
            url = f"https://www.cbn.gov.ng/rates/{data}.html"

            for attempt in range(1,4):
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                
                if 400 <= response.status  < 429:
                    logger.error(
                        "Page could not be loaded. dataset=%s. status=%s",
                        data, response.status
                    )
                    page.screenshot(path=f"./errors/{data}_load_error.png")
                    # Airflow sends alert
                    return

                elif response.status >= 429:
                    logger.warning(
                        "Server/rate-limit error. dataset=%s. status=%s. attempt=%s/3",
                        data, response.status, attempt
                    )
                    page.screenshot(path=f"./errors/{data}_limit_error.png")
                    if attempt < 3:
                        logger.info(
                            "Waiting %s seconds before retrying. dataset=%s",
                            secs, data
                        )
                        time.sleep(secs)
                        secs *= 2
                    continue
                break

            else:
                logger.error(
                    "HTTP retry attempts exhausted. dataset=%s",
                    data
                )
                return
            
            logger.info("Starting Excel download for dataset=%s", data)

            with page.expect_download(timeout=50000) as download_info:
                page.get_by_role("button", name="Export to Excel").nth(0).click()

            download = download_info.value

            download.save_as(
                f"./data_files/CBN/{data}_{year_month}.xlsx"
            )

            logger.info("Excel download successful for dataset=%s. file=%s",
                data, f"{data}_{year_month}.xlsx"
            )

            with open (f"./data_files/CBN/{data}_{year_month}.txt", "w") as file:
                file.write(f"https://www.cbn.gov.ng/rates/{data}.html,"
                           f"{datetime.now()},"
                           f"{data}_{year_month}.xlsx")

            logger.info("Extraction completed successfully for dataset=%s", data)

        except TimeoutError:
            logger.exception("Timeout error during extraction of dataset=%s", data)

            if retries > 0:
                logger.warning("Retrying extraction of dataset=%s. %s attempts remaining", data, retries)
                retry= True

            page.screenshot(path=f"./errors/{data}_timeout_page.png")

        except Error:
            logger.exception("Playwright error during extraction. dataset=%s", data)
            page.screenshot(path=f"./errors/{data}_error_page.png")

        finally:
            browser.close()
    if retry:
        logger.info("Waiting 5 seconds before retrying extraction. dataset=%s", data)
        time.sleep(5)
        return get_data(year_month, data, retries - 1)

if __name__ == "__main__":
    setup_logging()

    logger.info("CBN extraction process started")

    for d in data:
        get_data(year_month, d, 3)

    logger.info("CBN extraction process finished")
