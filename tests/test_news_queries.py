from src.monitoring.monitor import (
    initialize_news_table,
    save_news_prediction,
    get_all_news_articles,
)


def create_article(article_id, ticker, sentiment):
    return {
        "article_id": article_id,
        "headline": f"{ticker} financial results show strong growth",
        "ticker": ticker,
        "queried_tickers": [ticker],
        "associated_tickers": [ticker],
        "publisher": "Test Publisher",
        "url": "https://example.com",
        "published_at": "2026-12-20T10:00:00+00:00",
        "fetched_at": "2026-12-20T10:05:00+00:00",
    }


def test_get_all_news_articles(test_db):
    initialize_news_table()

    article = create_article("article-1", "AAPL", "positive")

    save_news_prediction(
        article,
        article["headline"],
        {"sentiment": "positive", "confidence": 0.95},
    )

    result = get_all_news_articles()

    assert result["total_articles"] == 1
    assert len(result["articles"]) == 1
    assert result["articles"][0]["ticker"] == "AAPL"
    assert result["articles"][0]["sentiment"] == "positive"


def test_filter_news_by_ticker(test_db):
    initialize_news_table()

    article = create_article("article-2", "AAPL", "positive")

    save_news_prediction(
        article,
        article["headline"],
        {"sentiment": "positive", "confidence": 0.95},
    )

    result = get_all_news_articles(ticker="AAPL")

    assert result["total_articles"] == 1
    assert result["articles"][0]["ticker"] == "AAPL"


def test_filter_news_by_sentiment(test_db):
    initialize_news_table()

    article = create_article("article-3", "NVDA", "negative")

    save_news_prediction(
        article,
        article["headline"],
        {"sentiment": "negative", "confidence": 0.88},
    )

    result = get_all_news_articles(sentiment="negative")

    assert result["total_articles"] == 1
    assert result["articles"][0]["sentiment"] == "negative"