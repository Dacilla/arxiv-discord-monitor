import logging
import signal
import time
from datetime import datetime, timezone
from typing import Optional

from app.config import CHECK_INTERVAL_HOURS, resolve_db_path
from app.monitor import check_once

logger = logging.getLogger(__name__)

_shutdown = False


def _handle_signal(signum, frame):
    global _shutdown
    logger.info("Received signal %s, shutting down...", signum)
    _shutdown = True


def run_loop(db_path: Optional[str] = None) -> None:
    """Run the monitor in a continuous loop, checking on a configurable interval."""
    path = db_path or resolve_db_path()
    interval_seconds = CHECK_INTERVAL_HOURS * 3600

    signal.signal(signal.SIGINT, _handle_signal)
    signal.signal(signal.SIGTERM, _handle_signal)

    logger.info(
        "Starting scheduler loop. Interval: %d hours (%d seconds)",
        CHECK_INTERVAL_HOURS,
        interval_seconds,
    )

    check_once(db_path=path)

    while not _shutdown:
        next_run = datetime.now(timezone.utc).timestamp() + interval_seconds
        logger.info(
            "Next check at %s (in %d seconds)",
            datetime.fromtimestamp(next_run).isoformat(),
            interval_seconds,
        )

        for _ in range(int(interval_seconds)):
            if _shutdown:
                break
            time.sleep(1)

        if not _shutdown:
            check_once(db_path=path)

    logger.info("Scheduler stopped.")
