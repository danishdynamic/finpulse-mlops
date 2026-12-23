
from datetime import datetime, timezone


def validate_article(article, max_age_days=7):
    """
    Validate a news article before model inference.

    Returns:
        (is_valid, reason)
    """

    # 1. Required fields
    required_fields = ["article_id", "headline", "ticker"]

    for field in required_fields:
        if not article.get(field):
            return False, f"missing_{field}"

    headline = article["headline"]

    # 2. Headline type and content
    if not isinstance(headline, str):
        return False, "invalid_headline_type"

    if not headline.strip():
        return False, "empty_headline"

    # 3. Headline length
    if len(headline.strip()) < 10:
        return False, "headline_too_short"

    if len(headline) > 2000:
        return False, "headline_too_long"

    # 4. Publication date
    published_at = article.get("published_at")

    if not published_at:
        return False, "missing_publication_date"

    try:
        published_date = datetime.fromisoformat(
            published_at.replace("Z", "+00:00")
        )

        # Normalize timezone for comparison.
        if published_date.tzinfo is None:
            return False, "publication_date_missing_timezone"

        age = datetime.now(timezone.utc) - published_date

    except (ValueError, TypeError, AttributeError):
        return False, "invalid_publication_date"

    if age.total_seconds() < 0:
        return False, "publication_date_in_future"

    if age.days > max_age_days:
        return False, "article_too_old"

    return True, "valid"
