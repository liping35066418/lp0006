import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from app.config import config, BASE_DIR


def setup_logger(name: str = "cinema_analytics") -> logging.Logger:
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger

    logger.setLevel(getattr(logging, config["logging"]["level"].upper(), logging.INFO))

    log_dir = BASE_DIR / config["logging"]["dir"]
    log_file = log_dir / config["logging"]["file"]

    fmt = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(module)s:%(lineno)d | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    fh = RotatingFileHandler(
        str(log_file),
        maxBytes=config["logging"]["max_bytes"],
        backupCount=config["logging"]["backup_count"],
        encoding="utf-8",
    )
    fh.setFormatter(fmt)
    logger.addHandler(fh)

    ch = logging.StreamHandler()
    ch.setFormatter(fmt)
    logger.addHandler(ch)

    return logger


logger = setup_logger()
