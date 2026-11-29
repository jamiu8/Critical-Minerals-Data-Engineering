import time
import logging
from playwright.sync_api import sync_playwright, Error, TimeoutError
from datetime import datetime
from utils.common import year, month
from utils.logging_config import setup_logging
from utils.db_conn import engine, schema, table_has_data

Ccodes = [260900, 261590, 260800, 261100]

logger = logging.getLogger("Comtrade_download")

def authentication_required(page):
    try:
        page.get_by_role(
                "textbox", 
                name="Email Address"
            ).wait_for(
                state="visible",
                timeout=15000
        )
        return True
    except TimeoutError:
        return False

def comtrade_download(year, CCode, num, retries):
    retry = False
    secs = 5
    logger.info(
        "Starting Comtrade download for code=%s in year=%s", CCode, year
    )

    with sync_playwright() as p:
        context = p.firefox.launch_persistent_context(
            user_data_dir="./auth_files/comtrade_profile",
            headless=True
        )

        page = context.new_page()

        try:
            url = (f"https://comtradeplus.un.org/en/trade-statistics?type=C&freq=M&cl=HS&cmd={CCode}&period=allOf{year}{num}&reporter=566&partner=0&flow=X#result")

            for attempt in range(1, 4):
                response = page.goto(url)
                
                if 400 <= response.status  < 429:
                    logger.error(
                        "Page could not be loaded; check authentication file. code=%s, status=%s",
                        CCode, response.status
                    )
                    page.screenshot(path=f"./errors/{CCode}_{year}load_error.png")
                    # Airflow sends alert
                    return

                elif response.status >= 429:
                    logger.warning(
                        "Server/rate-limit error. code=%s, status=%s, attempt=%s/3",
                        CCode, response.status, attempt
                    )
                    page.screenshot(path=f"./errors/{CCode}_{year}limit_error.png")

                    if attempt < 3:
                        logger.info("Waiting %s seconds before retrying. code=%s", secs, CCode)
                        time.sleep(secs)
                        secs *= 2
                    continue
                break

            else:
                logger.error("HTTP retry attempts exhausted. code=%s, year=%s", CCode, year)
                return

            login = page.get_by_role("link", name="Log in").nth(0)
            if login.is_visible():
                login.click()

            page.pause()

            if authentication_required(page):
                page.screenshot(path="./errors/page_authentication.png")
                logger.warning("Authentication required. code=%s, year=%s", CCode, year)
                return True
            logger.info("Authentication check passed. code=%s", CCode)

            page.get_by_text("Download", exact=True).click()
            logger.info("Starting CSV download for code=%s in year=%s", CCode, year)

            with page.expect_download(timeout=30000) as download_info:
                page.get_by_role("button", name="CSV, comma-separated").click()

            download = download_info.value

            download.save_as(
                f"./data_files/comtrade/{CCode}_{year}.csv"
            )

            logger.info("CSV download successful for code=%s in year=%s", CCode, year)

            with open (f"./data_files/comtrade/{CCode}_{year}.txt", "w") as file:
                file.write(f"https://comtradeplus.un.org/TradeFlow?Frequency=M&Flows=X&CommodityCodes={CCode}&Partners=0&Reporters=566&period=allOf{year}12&AggregateBy=none&BreakdownMode=plus,"
                           f"{datetime.now()},"
                           f"{CCode}_{year}.csv")

        except TimeoutError:
            logger.exception("Timeout error during Comtrade download of code=%s in year=%s", CCode, year)
                
            if retries > 0:
                logger.warning("Retrying download of code=%s. %s attempts remaining", CCode, retries)
                retry = True
            page.screenshot(path=f"./errors/{CCode}_{year}_timeout_page.png")

        except Error:
            logger.exception(
                "Playwright error during Comtrade download of code=%s in year=%s", CCode, year)
            page.screenshot(path=f"./errors/{CCode}_{year}_error_page.png")

        finally:
            context.close()
    if retry:
        logger.info("Waiting 5 seconds before retrying. code=%s, year=%s", CCode, year)
        time.sleep(5)
        return comtrade_download(year, CCode, num, retries - 1)

    return False

  
if __name__ == "__main__":
    setup_logging()

    logger.info("Comtrade extraction process started")

    for code in Ccodes:
        if month > 1:
            re_auth = comtrade_download(year, code, month - 1, 3)

            if re_auth:
                logger.error("Stopping all downloads: authentication required.")
                break

        if not table_has_data(engine, "fact_mineral", schema):
            for i in range(1, 4):
                re_auth = comtrade_download(year - i, code, 12, 3)

                if re_auth:
                    logger.error("Stopping all downloads: authentication required.")
                    break

        if re_auth:
            logger.error("Stopping downloads: authentication required.")
            break

    logger.info("Comtrade extraction process finished")
