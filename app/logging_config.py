import logging
from pathlib import Path

from concurrent_log_handler import ConcurrentRotatingFileHandler

from app.config import settings

# %(process)d is the process id: when several server processes write to the same file,
# it shows which one wrote each line
LOG_FORMAT = "%(asctime)s %(levelname)s [pid %(process)d] %(name)s %(message)s"
LOG_MAX_BYTES = 5_000_000  # a new file after about 5 MB
LOG_BACKUP_COUNT = 3  # how many old files are kept


def setup_logging() -> None:
    """Configures the "app" logger: every logger named "app.something" inherits it."""
    logger = logging.getLogger("app")
    if logger.handlers:  # already configured (for example after an auto-reload)
        return
    logger.setLevel(settings.log_level)
    # do not also pass the records to the root logger, which would print them twice
    logger.propagate = False
    formatter = logging.Formatter(LOG_FORMAT)

    console = logging.StreamHandler()
    console.setFormatter(formatter)
    logger.addHandler(console)

    if settings.log_file:
        Path(settings.log_file).parent.mkdir(parents=True, exist_ok=True)
        # Safe for several server processes writing to the same file: the processes take
        # turns with a lock file, and only one of them rotates the file at a time. The
        # standard RotatingFileHandler loses lines or fails to rotate in that situation.
        file_handler = ConcurrentRotatingFileHandler(
            settings.log_file,
            maxBytes=LOG_MAX_BYTES,
            backupCount=LOG_BACKUP_COUNT,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
