import uuid

from src.orchestration.retry_queue import (
    schedule_retry,
    claim_due_retries,
    mark_retry_attempt,
)


def test_schedule_retry(test_db):
    article_id = f"schedule-{uuid.uuid4()}"

    article = {
        "article_id": article_id,
        "headline": "Company reports strong quarterly revenue",
        "ticker": "AAPL",
    }

    schedule_retry(
        article,
        error="Temporary prediction failure",
        delay_minutes=0,
    )

    claimed = claim_due_retries(
        worker_id="schedule-test-worker",
        limit=100,
    )

    matching = [
        item for item in claimed
        if item["article_id"] == article_id
    ]

    assert len(matching) == 1
    assert matching[0]["status"] == "processing"
    assert matching[0]["attempts"] == 0


def test_retry_job_cannot_be_claimed_twice(test_db):
    article_id = f"concurrency-{uuid.uuid4()}"

    article = {
        "article_id": article_id,
        "headline": "Company reports strong quarterly revenue",
        "ticker": "AAPL",
    }

    schedule_retry(
        article,
        error="Temporary failure",
        delay_minutes=0,
    )

    first_claim = claim_due_retries(
        worker_id="worker-one",
        limit=100,
    )

    second_claim = claim_due_retries(
        worker_id="worker-two",
        limit=100,
    )

    first_ids = {item["article_id"] for item in first_claim}
    second_ids = {item["article_id"] for item in second_claim}

    assert article_id in first_ids
    assert article_id not in second_ids


def test_retry_exhaustion(test_db):
    article_id = f"exhaustion-{uuid.uuid4()}"

    article = {
        "article_id": article_id,
        "headline": "Company reports strong quarterly revenue growth",
        "ticker": "AAPL",
    }

    schedule_retry(
        article,
        error="Initial prediction failure",
        delay_minutes=0,
    )

    worker_id = "exhaustion-test-worker"

    for attempt in range(1, 4):
        claimed = claim_due_retries(
            worker_id=worker_id,
            limit=100,
        )

        matching = [
            item for item in claimed
            if item["article_id"] == article_id
        ]

        assert len(matching) == 1

        updated = mark_retry_attempt(
            retry_id=matching[0]["id"],
            error=f"Retry failure {attempt}",
            worker_id=worker_id,
            delay_minutes=0,
        )

        assert updated is True

    # The third failed retry should exhaust the job.
    claimed_again = claim_due_retries(
        worker_id="another-worker",
        limit=100,
    )

    assert article_id not in {
        item["article_id"] for item in claimed_again
    }

    from src.monitoring.monitor import get_connection

    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT status, attempts
            FROM retry_queue
            WHERE article_id = ?
            """,
            (article_id,),
        ).fetchone()

    assert row["status"] == "failed"
    assert row["attempts"] == 3


def test_expired_lease_can_be_reclaimed(test_db):
    import uuid
    from datetime import timedelta

    from src.orchestration.retry_queue import (
        schedule_retry,
        claim_due_retries,
        current_time,
    )
    from src.monitoring.monitor import get_connection

    article_id = f"lease-{uuid.uuid4()}"

    article = {
        "article_id": article_id,
        "headline": "Company reports strong quarterly revenue growth",
        "ticker": "AAPL",
    }

    schedule_retry(
        article,
        error="Temporary failure",
        delay_minutes=0,
    )

    # Worker A claims the job.
    first_claim = claim_due_retries(
        worker_id="worker-A",
        limit=100,
        lease_minutes=10,
    )

    matching = [
        item for item in first_claim
        if item["article_id"] == article_id
    ]

    assert len(matching) == 1

    # Simulate Worker A's lease expiring.
    expired_time = (
        current_time() - timedelta(minutes=1)
    ).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE retry_queue
            SET lease_until = ?
            WHERE article_id = ?
            """,
            (expired_time, article_id),
        )

    # Worker B should now be able to reclaim it.
    second_claim = claim_due_retries(
        worker_id="worker-B",
        limit=100,
    )

    reclaimed = [
        item for item in second_claim
        if item["article_id"] == article_id
    ]

    assert len(reclaimed) == 1
    assert reclaimed[0]["locked_by"] == "worker-B"
    assert reclaimed[0]["status"] == "processing"


def test_stale_worker_cannot_complete_reclaimed_job(test_db):
    import uuid
    from datetime import timedelta

    from src.orchestration.retry_queue import (
        schedule_retry,
        claim_due_retries,
        mark_retry_completed,
        current_time,
    )
    from src.monitoring.monitor import get_connection

    article_id = f"stale-{uuid.uuid4()}"

    article = {
        "article_id": article_id,
        "headline": "Company reports strong quarterly revenue growth",
        "ticker": "AAPL",
    }

    schedule_retry(article, "Temporary failure", delay_minutes=0)

    # Worker A claims the job.
    first = claim_due_retries(
        worker_id="worker-A",
        limit=100,
    )

    job = next(
        item for item in first
        if item["article_id"] == article_id
    )

    # Simulate lease expiration.
    expired = (
        current_time() - timedelta(minutes=1)
    ).isoformat()

    with get_connection() as connection:
        connection.execute(
            """
            UPDATE retry_queue
            SET lease_until = ?
            WHERE article_id = ?
            """,
            (expired, article_id),
        )

    # Worker B reclaims the job.
    second = claim_due_retries(
        worker_id="worker-B",
        limit=100,
    )

    assert any(
        item["article_id"] == article_id
        for item in second
    )

    # Worker A must no longer be able to complete it.
    completed = mark_retry_completed(
        job["id"],
        worker_id="worker-A",
    )

    assert completed is False