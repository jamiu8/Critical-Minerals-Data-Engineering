import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path


# Project directories
BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "logs"

LOG_DIR.mkdir(parents=True, exist_ok=True)

class NoExceptionFilter(logging.Filter):
    def filter(self, record):
        return record.exc_info is None

def setup_logging(level=logging.INFO):

    log_file = LOG_DIR / "pipeline.log"

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S"
    )

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )

    file_handler.setFormatter(formatter)

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    console_handler.addFilter(NoExceptionFilter())
    logging.basicConfig(
        level=level,
        handlers=[file_handler, console_handler],
        force=True
    )
