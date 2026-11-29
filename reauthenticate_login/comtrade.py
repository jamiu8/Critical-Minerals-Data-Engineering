import os
import logging
from playwright.sync_api import sync_playwright, TimeoutError
from dotenv import load_dotenv
from utils.logging_config import setup_logging

logger = logging.getLogger("Comtrade_auth")

load_dotenv()

email = os.getenv("COMTRADE_EMAIL")
password = os.getenv("COMTRADE_PASSWORD")
url = os.getenv("COMTRADE_URL")

if __name__ == "__main__":
    setup_logging()

    logger.info("Comtrade reauthentication process started")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        try:
            page.goto(url)

            logger.info("Comtrade login page opened")

            page.get_by_role("textbox", name="Email Address").fill(email)
            page.get_by_role("textbox", name="password").fill(password)

            logger.info("Login credentials entered")

            input("fill captcha and press enter")
            login = page.get_by_role("link", name="Log in").nth(0)

            login.click()

            page.wait_for_timeout(timeout=10000)

            context.storage_state(
                path="./auth_files/comtrade_auth.json",
                indexed_db=True
            )

            logger.info("Authentication state saved successfully")

        except Exception:
            logger.exception("Comtrade reauthentication failed")
            raise

        finally:
            browser.close()
            logger.info("Authentication browser closed")

    logger.info("Comtrade reauthentication process finished") 
