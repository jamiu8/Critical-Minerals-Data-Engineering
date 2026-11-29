import time
import logging
from playwright.sync_api import sync_playwright, Error, TimeoutError
from datetime import datetime
from utils.common import year_month
from utils.logging_config import setup_logging

logger = logging.getLogger("NBS_download")
C_num = [143, 84, 147]

def get_data(year_month, CNum, retries):
    secs = 2
    logger.info("Starting NBS extraction. catalogue=%s. period=%s", CNum, year_month)

    with sync_playwright() as p:
        retry = False
        browser = p.chromium.launch()

        page = browser.new_page()

        try:
            url = f"https://microdata.nigerianstat.gov.ng/index.php/catalog/{CNum}"

            logger.info("Accessing NBS catalogue=%s", CNum)

            for attempt in range(1, 4):
                response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
                
                if 400 <= response.status  < 429:
                    logger.error(
                        "Page could not be loaded. catalogue=%s, status=%s",
                        CNum, response.status
                    )
                    # Airflow sends alert
                    page.screenshot(path=f"./errors/{CNum}_load_error.png")
                    return

                elif response.status >= 429:
                    logger.warning(
                        "Server/rate-limit error. catalogue=%s, status=%s, attempt=%s/3",
                        CNum, response.status, attempt
                    )
                    page.screenshot(path=f"./errors/{CNum}_limit_error.png")

                    if attempt < 3:
                        logger.info(
                            "Waiting %s seconds before retrying catalogue=%s",
                            secs, CNum
                        )
                        time.sleep(secs)
                        secs *= 2
                    continue
                break

            else:
                logger.error("HTTP retry attempts exhausted for catalogue=%s", CNum)
                return

            logger.info("Waiting for catalogue content to load. catalogue=%s",CNum)
            page.wait_for_timeout(20000) 

            logger.info("Starting ZIP download for catalogue=%s", CNum)                    
            with page.expect_download(timeout=30000) as download_info:
                page.get_by_role("button", name="Download").nth(0).click()

            download = download_info.value

            download.save_as(
                f"./data_files/NBS/{CNum}_{year_month}.zip"
            )

            logger.info(
                "ZIP download successful. catalogue=%s, file=%s",
                CNum, f"{CNum}_{year_month}.zip"
            )

            with open (f"./data_files/NBS/{CNum}_{year_month}.txt", "w") as file:
                file.write(f"https://microdata.nigerianstat.gov.ng/index.php/catalog/{CNum},"
                           f"{datetime.now()},"
                           f"{CNum}_{year_month}.zip")

        except TimeoutError as t:
            logger.exception("Timeout error during NBS extraction. catalogue=%s", CNum)

            if retries > 0:
                logger.warning(
                    "Retrying extraction for catalogue=%s. %s attempts remaining",
                    CNum, retries
                )
                retry = True

                page.screenshot(path=
                                f"./errors/{CNum}_timeout_page.png",
                                timeout=60000,
                                animations="disabled")

        except Error as e:
            logger.exception("Playwright error during NBS extraction. catalogue=%s",CNum)
            page.screenshot(path=f"./errors/{CNum}_error_page.png")

        finally:
            browser.close()
    if retry:
        logger.info("Waiting 5 seconds before retrying catalogue=%s", CNum)
        time.sleep(5)
        return get_data(year_month, CNum, retries - 1)

if __name__ == "__main__":
    setup_logging()

    logger.info("NBS extraction process started")

    for n in C_num:
        get_data(year_month, n, 3)

    logger.info("NBS extraction process finished")