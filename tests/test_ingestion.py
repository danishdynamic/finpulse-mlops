from src.data.ingestion import _extract_article


def test_extract_nested_yfinance_article():
    sample = {
        "id": "article-123",
        "content": {
            "id": "article-123",
            "title": "Apple reports strong quarterly earnings",
            "pubDate": "2026-12-22T11:06:21Z",
            "provider": {
                "displayName": "Example Publisher"
            },
            "clickThroughUrl": {
                "url": "https://example.com/article"
            },
            "finance": {
                "stockTickers": [
                    {"symbol": "AAPL"},
                    {"symbol": "MSFT"}
                ]
            }
        }
    }

    result = _extract_article(sample, "AAPL")

    assert result["article_id"] == "article-123"
    assert result["ticker"] == "AAPL"
    assert result["headline"] == "Apple reports strong quarterly earnings"
    assert result["publisher"] == "Example Publisher"
    assert result["url"] == "https://example.com/article"
    assert result["associated_tickers"] == ["AAPL", "MSFT"]


def test_extract_article_without_content_returns_none():
    sample = {"id": "article-456"}

    assert _extract_article(sample, "AAPL") is None