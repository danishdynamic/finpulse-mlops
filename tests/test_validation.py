
from datetime import datetime, timedelta, timezone

from src.data.validation import validate_article


def make_article():
    return {
        "article_id": "article-123",
        "headline": "Apple reports strong quarterly earnings",
        "ticker": "AAPL",
        "published_at": datetime.now(timezone.utc).isoformat(),
    }


def test_valid_article():
    valid, reason = validate_article(make_article())

    assert valid is True
    assert reason == "valid"


def test_missing_article_id():
    article = make_article()
    article["article_id"] = ""

    valid, reason = validate_article(article)

    assert valid is False
    assert reason == "missing_article_id"


def test_empty_headline():
    article = make_article()
    article["headline"] = " "

    valid, reason = validate_article(article)

    assert valid is False
    assert reason == "empty_headline"


def test_short_headline():
    article = make_article()
    article["headline"] = "Apple up"

    valid, reason = validate_article(article)

    assert valid is False
    assert reason == "headline_too_short"


def test_old_article():
    article = make_article()

    old_date = datetime.now(timezone.utc) - timedelta(days=30)
    article["published_at"] = old_date.isoformat()

    valid, reason = validate_article(article)

    assert valid is False
    assert reason == "article_too_old"


def test_invalid_date():
    article = make_article()
    article["published_at"] = "not-a-date"

    valid, reason = validate_article(article)

    assert valid is False
    assert reason == "invalid_publication_date"
