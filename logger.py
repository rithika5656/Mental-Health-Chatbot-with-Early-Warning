import logging
from logging.handlers import RotatingFileHandler
import sys


def setup_logging(log_file: str = 'app.log'):
    """Configure root logger with console and rotating file handlers."""
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)

    # Console handler
    ch = logging.StreamHandler(sys.stdout)
    ch.setLevel(logging.INFO)
    ch_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s')
    ch.setFormatter(ch_formatter)
    logger.addHandler(ch)

    # Rotating file handler
    fh = RotatingFileHandler(log_file, maxBytes=5 * 1024 * 1024, backupCount=3)
    fh.setLevel(logging.INFO)
    fh_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(name)s - %(message)s')
    fh.setFormatter(fh_formatter)
    logger.addHandler(fh)

    # Reduce overly verbose loggers
    logging.getLogger('sqlalchemy.engine').setLevel(logging.WARNING)
