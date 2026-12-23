import logging
import os
import time
from pathlib import Path

from src.config import load_config
from src.models.predict import FinBERTPredictor
from src.data.pipeline import run_pipeline
from src.orchestration.retry_worker import run_retry_worker
from src.orchestration.retry_queue import initialize_retry_table
from src.orchestration.run_tracker import mark_stale_runs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger("finpulse.scheduler")

RETRY_INTERVAL = 60
CHECK_INTERVAL = 5
STALE_RUN_CHECK_INTERVAL = 300  # 5 minutes
STALE_RUN_TIMEOUT_MINUTES = 30

BASE_BACKOFF = 60
MAX_BACKOFF = 1800


def acquire_scheduler_lock():
    """Prevent multiple scheduler processes from running simultaneously."""

    lock_path = (
        Path(__file__).resolve().parent
        / "data"
        / "predictions"
        / "scheduler.lock"
    )

    lock_path.parent.mkdir(parents=True, exist_ok=True)

    lock_file = open(lock_path, "a+b")

    # Ensure there is one byte available to lock on Windows.
    lock_file.seek(0, os.SEEK_END)

    if lock_file.tell() == 0:
        lock_file.write(b"\0")
        lock_file.flush()

    lock_file.seek(0)

    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(
                lock_file.fileno(),
                msvcrt.LK_NBLCK,
                1,
            )
        else:
            import fcntl
            fcntl.flock(
                lock_file.fileno(),
                fcntl.LOCK_EX | fcntl.LOCK_NB,
            )

    except OSError:
        lock_file.close()
        return None

    return lock_file


def release_scheduler_lock(lock_file):
    """Release the operating-system scheduler lock."""

    try:
        if os.name == "nt":
            import msvcrt
            lock_file.seek(0)
            msvcrt.locking(
                lock_file.fileno(),
                msvcrt.LK_UNLCK,
                1,
            )
        else:
            import fcntl
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)
    finally:
        lock_file.close()


def is_rate_limit_error(errors):
    """Identify common rate-limit messages from Yahoo requests."""

    rate_limit_terms = (
        "429",
        "too many requests",
        "rate limit",
        "rate-limit",
    )

    return any(
        term in str(error).lower()
        for error in errors
        for term in rate_limit_terms
    )


def main():
    lock_file = acquire_scheduler_lock()

    if lock_file is None:
        logger.info("Scheduler lock acquired.")
        logger.error(
            "Another FinPulse scheduler instance is already running."
        )
        return

    try:
        run_scheduler()
    finally:
        release_scheduler_lock(lock_file)
        logger.info("Scheduler lock released.")


def run_scheduler():
    config = load_config()

    news_interval = config["news"]["fetch_interval_seconds"]

    initialize_retry_table()

    abandoned_count = mark_stale_runs(
        timeout_minutes=STALE_RUN_TIMEOUT_MINUTES
    )
    if abandoned_count:
        logger.warning(
            "Marked %s stale pipeline runs as abandoned.",
            abandoned_count,
        )
    else:
        logger.info("No stale pipeline runs found.")

    # Load FinBERT once and share it.
    predictor = FinBERTPredictor(
        model_path=config["model"]["path"]
    )

    logger.info("FinPulse scheduler started.")
    logger.info("News interval: %s seconds", news_interval)
    logger.info("Retry interval: %s seconds", RETRY_INTERVAL)
    logger.info(
        "Stale-run check interval: %s seconds",
        STALE_RUN_CHECK_INTERVAL,
    )

    now_monotonic = time.monotonic()
    next_news_run = 0
    next_retry_run = 0
    next_stale_check = now_monotonic + STALE_RUN_CHECK_INTERVAL

    backoff_level = 0

    try:
        while True:
            now = time.monotonic()

            if now >= next_news_run:
                try:
                    results = run_pipeline(predictor=predictor)

                    logger.info("Pipeline results: %s", results)

                    fetch_errors = results.get("fetch_errors", {})
                    rate_limited = is_rate_limit_error(
                        fetch_errors.values()
                    )

                except Exception as exc:
                    logger.exception("News pipeline failed.")

                    rate_limited = is_rate_limit_error([exc])

                if rate_limited:
                    backoff_level += 1

                    cooldown = min(
                        BASE_BACKOFF * (2 ** (backoff_level - 1)),
                        MAX_BACKOFF,
                    )

                    logger.warning(
                        "Rate limit detected. "
                        "News polling paused for %s seconds.",
                        cooldown,
                    )

                    next_news_run = time.monotonic() + cooldown

                else:
                    if backoff_level > 0:
                        logger.info(
                            "Rate-limit cooldown cleared."
                        )

                    backoff_level = 0
                    next_news_run = (
                        time.monotonic() + news_interval
                    )

            if time.monotonic() >= next_retry_run:
                try:
                    results = run_retry_worker(
                        predictor=predictor
                    )

                    logger.info(
                        "Retry worker results: %s",
                        results,
                    )

                except Exception:
                    logger.exception("Retry worker failed.")

                next_retry_run = (
                    time.monotonic() + RETRY_INTERVAL
                )

            if time.monotonic() >= next_stale_check:
                try:
                    abandoned_count = mark_stale_runs(
                        timeout_minutes=STALE_RUN_TIMEOUT_MINUTES
                    )
                    if abandoned_count:
                        logger.warning(
                            "Marked %s stale pipeline runs as abandoned.",
                            abandoned_count,
                        )
                except Exception:
                    logger.exception("Stale-run check failed.")

                next_stale_check = (
                    time.monotonic() + STALE_RUN_CHECK_INTERVAL
                )

            time.sleep(CHECK_INTERVAL)

    except KeyboardInterrupt:
        logger.info("FinPulse scheduler stopped by user.")


if __name__ == "__main__":
    main()