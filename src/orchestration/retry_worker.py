import json
import logging
import uuid
from src.config import load_config
from src.data.validation import validate_article
from src.preprocessing.preprocess import clean_headline
from src.models.predict import FinBERTPredictor

from src.monitoring.monitor import (
    initialize_news_table,
    article_exists,
    save_news_prediction,
)

from src.orchestration.retry_queue import (
    initialize_retry_table,
    claim_due_retries,
    mark_retry_attempt,
    mark_retry_completed,
)

logger = logging.getLogger("finpulse.retry_worker")


def process_retry(article, predictor):
    """Retry the complete article processing operation."""

    is_valid, reason = validate_article(article)

    if not is_valid:
        raise ValueError(f"Article validation failed: {reason}")

    cleaned_headline = clean_headline(article["headline"])

    result = predictor.predict(cleaned_headline)

    saved = save_news_prediction(
        article,
        cleaned_headline,
        result
    )

    return saved



def run_retry_worker(predictor=None):
    config = load_config()

    initialize_retry_table()
    initialize_news_table()

    if predictor is None:
        predictor = FinBERTPredictor(
            model_path=config["model"]["path"]
        )

    # A unique ownership token for this worker invocation.
    worker_id = f"finpulse-retry-{uuid.uuid4()}"

    retries = claim_due_retries(
        worker_id=worker_id,
        limit=10,
        lease_minutes=10
    )

    logger.info("Due retries claimed: %s", len(retries))

    results = {
        "attempted": 0,
        "completed": 0,
        "failed": 0,
        "lost_claim": 0,
    }

    for retry in retries:
        results["attempted"] += 1
        article = json.loads(retry["article_json"])

        try:
            if not article_exists(article["article_id"]):
                process_retry(article, predictor)

            updated = mark_retry_completed(
                retry["id"],
                worker_id=worker_id
            )

            if updated:
                results["completed"] += 1
            else:
                results["lost_claim"] += 1
                logger.warning(
                    "Could not complete retry %s: worker no longer owns it.",
                    retry["id"]
                )

        except Exception as exc:
            updated = mark_retry_attempt(
                retry["id"],
                error=exc,
                worker_id=worker_id
            )

            if updated:
                results["failed"] += 1
            else:
                results["lost_claim"] += 1
                logger.warning(
                    "Could not update retry %s: worker no longer owns it.",
                    retry["id"]
                )

            logger.exception(
                "Retry failed for article %s",
                article["article_id"]
            )

    return results


