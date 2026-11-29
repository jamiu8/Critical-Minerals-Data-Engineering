import time
import logging
from playwright.sync_api import sync_playwright, Error, TimeoutError
from datetime import datetime
from utils.common import prev_year, ryear
from utils.logging_config import setup_logging

logger = logging.getLogger("IMF_download")

indicators = ["GGR", "GGX"]

def get_data(prev_year, ryear, indicator, retries):
    retry = False
    secs = 2

    logger.info("Starting IMF extraction: indicator=%s, year=%s", indicator, prev_year)

    with sync_playwright() as p:
        browser = p.firefox.launch(args=["--start-maximized"])

        page = browser.new_page(no_viewport=True)

        try:
            url = f"https://data.imf.org/en/Data-Explorer?datasetUrn=IMF.RES:WEO(9.0.0)&COUNTRY=NGA&INDICATOR={indicator}&F"

            logger.info("Accessing IMF data source. indicator=%s", indicator)
            
            for attempt in range(1, 4):
                response = page.goto(url, wait_until="domcontentloaded")
                    
                if 400 <= response.status  < 429:
                    logger.error(
                        "Page could not be loaded for indicator=%s, status=%s",
                        indicator, response.status
                    )
                    page.screenshot(path=f"./errors/{indicator}_{prev_year}_load_error.png")
                    # Airflow sends alert
                    return

                elif response.status >= 429:
                    logger.warning(
                        "Server/rate-limit error. indicator=%s, status=%s, attempt=%s/3",
                        indicator, response.status, attempt
                    )
                    page.screenshot(path=f"./errors/{indicator}_{prev_year}_limit_error.png")

                    if attempt < 3:
                        logger.info(
                            "Waiting %s seconds before retrying. indicator=%s",
                            secs, indicator
                        )
                        time.sleep(secs)
                        secs *= 2
                    continue
                break

            else:
                logger.error( "HTTP retry attempts exhausted. indicator=%s", indicator)
                return

            page.locator(".button.TimeseriesGridstyles_FiltersButton-sc-19h1cs4-3.bnDMwb")
            page.get_by_title("Time Period").click()
            page.get_by_title("Custom").click()
            page.get_by_role("textbox", name="Start Date").fill(f"01/01/{ryear}")
            page.get_by_role("textbox", name="Start Date").press("Enter")
            page.get_by_title("Apply").click()

            logger.info("Time period selected for indicator=%s. start year=%s", indicator, ryear)

            page.get_by_role("button", name="Download").click()
            page.get_by_title("Data on this page").click()

            page.wait_for_timeout(15000)

            logger.info("Starting CSV download for indicator=%s", indicator)

            with page.expect_download(timeout=30000) as download_info:
                page.get_by_title("DOWNLOAD").nth(1).click()

            download = download_info.value
            download.save_as(f"./data_files/IMF/{indicator}_{prev_year}.csv")

            logger.info(
                "CSV download successful for indicator=%s. file=%s",
                indicator, f"{indicator}_{prev_year}.csv"
            )

            with open (f"./data_files/IMF/{indicator}_{prev_year}.txt", "w") as file:
                file.write(f"https://data.imf.org/en/Data-Explorer?datasetUrn=IMF.RES:WEO(9.0.0)&COUNTRY=NGA&INDICATOR={indicator}&F,"
                f"{datetime.now()},"
                f"{indicator}_{prev_year}.csv")

        except TimeoutError as t:
            logger.exception("Timeout error during IMF extraction for indicator=%s", indicator)

            if retries > 0:
                logger.warning(
                    "Retrying extraction of indicator=%s data. %s attempts remaining",
                    indicator, retries
                )
                retry = True

                page.screenshot(path=
                                f"./errors/{indicator}_{prev_year}_timeout_page.png",
                                timeout=60000,
                                animations="disabled")
            else:
                logger.error("Maximum retries reached. indicator=%s", indicator)
                raise

        except Error as e:
            logger.exception(
            "Playwright error during IMF extraction on indicator=%s",
            indicator
            )
            page.screenshot(path=f"./errors/{indicator}_{prev_year}_error_page.png")

        finally:
            browser.close()
    if retry:
        logger.info("Waiting 5 seconds before retrying. indicator=%s", indicator)
        time.sleep(5)
        return get_data(prev_year, ryear, indicator, retries - 1)
    

if __name__ == "__main__":
    setup_logging()

    logger.info("IMF extraction process started")

    for ind in indicators:
        get_data(prev_year, ryear, ind, 3)

    logger.info("IMF extraction process finished")