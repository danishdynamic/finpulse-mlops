from datetime import datetime, timezone

import yfinance as yf


def _extract_article(article, queried_ticker):
    """
    Convert a Yahoo Finance news record into FinPulse's standard format.
    Supports the newer nested yfinance response format.
    """
    content = article.get("content", article)

    article_id = content.get("id") or article.get("id")
    headline = content.get("title") or article.get("title")

    if not article_id or not headline:
        return None

    provider = content.get("provider") or {}
    click_url = content.get("clickThroughUrl") or {}
    canonical_url = content.get("canonicalUrl") or {}
    finance = content.get("finance") or {}

    associated_tickers = [
        item.get("symbol")
        for item in finance.get("stockTickers", [])
        if item.get("symbol")
    ]

    return {
        "article_id": article_id,
        "ticker": queried_ticker,
        "headline": headline.strip(),
        "publisher": provider.get("displayName"),
        "url": click_url.get("url") or canonical_url.get("url"),
        "published_at": content.get("pubDate") or content.get("displayTime"),
        "associated_tickers": associated_tickers,
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }


def fetch_news(tickers, max_articles=20):
    if max_articles < 1:
        raise ValueError("max_articles must be at least 1.")

    articles_by_id = {}
    errors = {}

    for ticker_symbol in tickers:
        try:
            ticker = yf.Ticker(ticker_symbol)
            news_items = ticker.news or []

            for item in news_items[:max_articles]:
                extracted = _extract_article(item, ticker_symbol)

                if extracted is None:
                    continue

                article_id = extracted["article_id"]

                if article_id not in articles_by_id:
                    extracted["queried_tickers"] = [ticker_symbol]
                    articles_by_id[article_id] = extracted
                elif ticker_symbol not in articles_by_id[article_id]["queried_tickers"]:
                    articles_by_id[article_id]["queried_tickers"].append(
                        ticker_symbol
                    )

        except Exception as exc:
            errors[ticker_symbol] = str(exc)
            print(f"News fetch failed for {ticker_symbol}: {exc}")

    return {
        "articles": list(articles_by_id.values()),
        "errors": errors,
    }
