import os
from pathlib import Path

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv


# ============================================================
# 1. CONFIGURATION
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[1]

load_dotenv(PROJECT_ROOT / ".env")

API_URL = os.getenv(
    "FINPULSE_API_URL",
    "http://127.0.0.1:8000"
).rstrip("/")

REQUEST_TIMEOUT = 15

MARKET_TICKERS = ["AAPL", "MSFT", "NVDA", "TSLA"]


# ============================================================
# 2. PAGE CONFIGURATION & SIDEBAR STATUS
# ============================================================

st.set_page_config(
    page_title="FinPulse",
    page_icon="📈",
    layout="wide"
)

st.title("📈 FinPulse")
st.caption("Financial News Sentiment Analysis Dashboard")

st.sidebar.title("FinPulse")
st.sidebar.caption("Financial Intelligence Platform")

try:
    health_response = requests.get(
        f"{API_URL}/",
        timeout=3
    )
    if health_response.ok:
        st.sidebar.success("API Connected")
    else:
        st.sidebar.warning("API Unavailable")
except requests.RequestException:
    st.sidebar.error("API Disconnected")


# ============================================================
# 3. API & UI HELPER FUNCTIONS
# ============================================================

def api_get(endpoint, params=None, timeout=REQUEST_TIMEOUT):
    """Send a GET request to the FinPulse API."""

    try:
        response = requests.get(
            f"{API_URL}{endpoint}",
            params=params,
            timeout=timeout
        )

        response.raise_for_status()
        return response.json()

    except requests.RequestException as error:
        st.error(f"API request failed: {error}")
        return None


def api_post(endpoint, payload, timeout=120):
    """Send a POST request to the FinPulse API."""

    try:
        response = requests.post(
            f"{API_URL}{endpoint}",
            json=payload,
            timeout=timeout
        )

        response.raise_for_status()
        return response.json()

    except requests.RequestException as error:
        st.error(f"API request failed: {error}")
        return None


def display_sentiment(sentiment):
    """Render a consistent badge for FinBERT sentiment labels."""

    normalized = str(sentiment).lower()
    if normalized == "positive":
        st.success("POSITIVE")
    elif normalized == "negative":
        st.error("NEGATIVE")
    elif normalized == "neutral":
        st.info("NEUTRAL")
    else:
        st.warning("UNKNOWN")


def format_datetime(value):
    """Format ISO-8601 timestamps for readable display."""

    if not value:
        return "Unknown"
    try:
        return pd.to_datetime(value, utc=True).strftime(
            "%d %b %Y, %H:%M UTC"
        )
    except (ValueError, TypeError):
        return str(value)


def get_summary():
    return api_get("/monitoring/summary")


def get_history():
    result = api_get("/predictions")

    if result is None:
        return []

    return result.get("predictions", [])


def get_news_summary(ticker=None, published_from=None, published_to=None):
    params = {}

    if ticker:
        params["ticker"] = ticker

    if published_from:
        params["published_from"] = published_from.isoformat()

    if published_to:
        params["published_to"] = published_to.isoformat()

    return api_get("/news/summary", params=params)


def get_news_trends(ticker=None, published_from=None, published_to=None):
    params = {}

    if ticker:
        params["ticker"] = ticker

    if published_from:
        params["published_from"] = published_from.isoformat()

    if published_to:
        params["published_to"] = published_to.isoformat()

    return api_get("/news/trends", params=params)


def get_market_comparison():
    """Fetch sentiment summaries for all configured tickers."""

    comparison = []

    for ticker in MARKET_TICKERS:
        summary = get_news_summary(ticker=ticker)

        if summary is None:
            continue

        distribution = summary.get("sentiment_distribution", {})
        total = summary.get("total_articles", 0)
        positive = distribution.get("positive", 0)
        negative = distribution.get("negative", 0)
        neutral = distribution.get("neutral", 0)

        comparison.append({
            "Ticker": ticker,
            "Total Articles": total,
            "Positive": positive,
            "Negative": negative,
            "Neutral": neutral,
            "Average Confidence": summary.get("average_confidence"),
            "Positive Share": (
                positive / total if total else 0
            ),
        })

    return pd.DataFrame(comparison)


def get_news_articles(
    limit=20,
    offset=0,
    ticker=None,
    sentiment=None,
    published_from=None,
    published_to=None,
    search=None
):
    params = {
        "limit": limit,
        "offset": offset
    }

    if ticker:
        params["ticker"] = ticker

    if sentiment and sentiment != "All":
        params["sentiment"] = sentiment.lower()

    if published_from:
        params["published_from"] = published_from.isoformat()

    if published_to:
        params["published_to"] = published_to.isoformat()

    if search and search.strip():
        params["search"] = search.strip()

    return api_get("/news", params=params)


def get_pipeline_overview():
    return api_get("/pipeline/overview")


def get_pipeline_runs(limit=20):
    result = api_get("/pipeline/runs", params={"limit": limit})
    return result.get("runs", []) if result else []


def get_pipeline_run_details(run_id):
    return api_get(f"/pipeline/runs/{run_id}")


def get_retry_summary():
    return api_get("/pipeline/retries")


# ============================================================
# 4. NAVIGATION
# ============================================================

page = st.sidebar.radio(
    "Navigation",
    [
        "Overview",
        "Live Prediction",
        "Prediction History",
        "Automated News",
        "Market Comparison",
        "Historical Trends",
        "Pipeline Monitoring",
    ]
)


# ============================================================
# 5. OVERVIEW PAGE
# ============================================================

if page == "Overview":

    st.header("Model Monitoring Overview")

    summary = get_summary()

    if summary is not None:

        col1, col2 = st.columns(2)

        col1.metric(
            "Total Predictions",
            summary.get("total_predictions", 0)
        )

        avg_confidence = summary.get("average_confidence")

        col2.metric(
            "Average Confidence",
            (
                f"{avg_confidence:.2%}"
                if avg_confidence is not None
                else "N/A"
            )
        )

        st.divider()

        st.subheader("Manual Prediction Sentiment Distribution")

        distribution = summary.get("sentiment_distribution", {})

        if distribution:

            chart_data = pd.DataFrame(
                list(distribution.items()),
                columns=["Sentiment", "Count"]
            )

            st.bar_chart(
                chart_data.set_index("Sentiment")
            )

        else:
            st.info("No manual predictions available yet.")

    st.divider()

    st.subheader("Automated News Overview")

    news_summary = get_news_summary()

    if news_summary is not None:

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "News Articles Processed",
            news_summary.get("total_articles", 0)
        )

        col2.metric(
            "Average News Confidence",
            (
                f"{news_summary['average_confidence']:.2%}"
                if news_summary.get("average_confidence") is not None
                else "N/A"
            )
        )

        news_distribution = news_summary.get(
            "sentiment_distribution",
            {}
        )

        col3.metric(
            "Positive Articles",
            news_distribution.get("positive", 0)
        )

        st.subheader("Automated News Sentiment Distribution")

        if news_distribution:

            news_chart = pd.DataFrame(
                list(news_distribution.items()),
                columns=["Sentiment", "Articles"]
            )

            st.bar_chart(
                news_chart.set_index("Sentiment")
            )

        else:
            st.info("No automated news articles available yet.")


# ============================================================
# 6. LIVE PREDICTION PAGE
# ============================================================

elif page == "Live Prediction":

    st.header("Analyze Financial News")

    st.write(
        "Enter a financial news headline to analyze its sentiment "
        "using the FinBERT model."
    )

    headline = st.text_area(
        "Financial News Headline",
        placeholder="Example: The company reported record profits.",
        height=120
    )

    if st.button("Analyze Sentiment", type="primary"):

        if not headline.strip():

            st.warning("Please enter a headline.")

        else:

            with st.spinner("Analyzing headline..."):

                result = api_post(
                    "/predict",
                    {"headline": headline.strip()}
                )

            if result is not None:

                sentiment = result["sentiment"].upper()
                confidence = result["confidence"]

                st.divider()

                st.subheader("Prediction Result")

                col1, col2 = st.columns(2)

                with col1:
                    st.caption("Predicted Sentiment")
                    display_sentiment(sentiment)

                col2.metric(
                    "Confidence",
                    f"{confidence:.2%}"
                )

                if sentiment == "POSITIVE":
                    st.success("The headline expresses positive sentiment.")

                elif sentiment == "NEGATIVE":
                    st.error("The headline expresses negative sentiment.")

                else:
                    st.info("The headline expresses neutral sentiment.")


# ============================================================
# 7. PREDICTION HISTORY PAGE
# ============================================================

elif page == "Prediction History":

    st.header("Prediction History")

    st.write(
        "Historical predictions submitted through the Live Prediction page."
    )

    if st.button("Refresh Prediction History"):

        st.rerun()

    history = get_history()

    if history:

        history_df = pd.DataFrame(history)

        st.dataframe(
            history_df,
            use_container_width=True,
            hide_index=True
        )

        st.caption(f"Total records: {len(history_df)}")

    else:

        st.info(
            "No prediction records found. "
            "Make a prediction first."
        )


# ============================================================
# 8. AUTOMATED NEWS PAGE
# ============================================================

elif page == "Automated News":

    st.header("Automated Financial News")
    st.write(
        "Explore financial news collected by the FinPulse pipeline "
        "and analyzed using FinBERT."
    )

    # --------------------------------------------------------
    # Filters
    # --------------------------------------------------------

    st.subheader("News Filters")

    col1, col2, col3 = st.columns(3)

    with col1:

        selected_ticker = st.selectbox(
            "Company Ticker",
            ["All"] + MARKET_TICKERS
        )

    with col2:

        selected_sentiment = st.selectbox(
            "Sentiment",
            [
                "All",
                "Positive",
                "Negative",
                "Neutral"
            ]
        )

    with col3:

        page_size = st.selectbox(
            "Articles per page",
            [10, 20, 50, 100]
        )

    search_query = st.text_input(
        "Search news headlines or publishers",
        placeholder="Example: Apple revenue, NVIDIA earnings..."
    )

    # --------------------------------------------------------
    # Date filters
    # --------------------------------------------------------

    with st.expander("Filter by publication date"):

        date_col1, date_col2 = st.columns(2)

        with date_col1:

            published_from = st.date_input(
                "Published from",
                value=None
            )

        with date_col2:

            published_to = st.date_input(
                "Published until",
                value=None
            )

    if (
        published_from is not None
        and published_to is not None
        and published_from > published_to
    ):

        st.warning("Start date cannot be later than end date.")
        st.stop()

    ticker_filter = (
        None if selected_ticker == "All"
        else selected_ticker
    )

    sentiment_filter = (
        None if selected_sentiment == "All"
        else selected_sentiment
    )

    # --------------------------------------------------------
    # News summary
    # --------------------------------------------------------

    st.divider()

    st.subheader("News Sentiment Summary")

    summary = get_news_summary(
        ticker=ticker_filter,
        published_from=published_from,
        published_to=published_to
    )

    if summary is not None:

        distribution = summary.get(
            "sentiment_distribution",
            {}
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Articles",
            summary.get("total_articles", 0)
        )

        col2.metric(
            "Positive",
            distribution.get("positive", 0)
        )

        col3.metric(
            "Negative",
            distribution.get("negative", 0)
        )

        col4.metric(
            "Neutral",
            distribution.get("neutral", 0)
        )

        if distribution:

            chart_data = pd.DataFrame(
                list(distribution.items()),
                columns=["Sentiment", "Articles"]
            )

            st.bar_chart(
                chart_data.set_index("Sentiment")
            )

    # --------------------------------------------------------
    # Pagination state
    # --------------------------------------------------------

    if "news_page" not in st.session_state:
        st.session_state.news_page = 0

    offset = st.session_state.news_page * page_size

    # --------------------------------------------------------
    # Fetch articles
    # --------------------------------------------------------

    st.divider()

    st.subheader("Financial News Articles")

    if st.button("Refresh News"):

        st.session_state.news_page = 0
        st.rerun()

    with st.spinner("Loading financial news..."):

        news_result = get_news_articles(
            limit=page_size,
            offset=offset,
            ticker=ticker_filter,
            sentiment=sentiment_filter,
            published_from=published_from,
            published_to=published_to,
            search=search_query
        )

    if news_result is not None:

        articles = news_result.get("articles", [])
        total_articles = news_result.get("total_articles", 0)

        total_pages = max(
            1,
            (total_articles + page_size - 1) // page_size
        )

        if articles:

            st.caption(
                f"Showing {offset + 1}–"
                f"{offset + len(articles)} of "
                f"{total_articles} articles"
            )

            for article in articles:

                article_id = article.get("article_id")

                headline = article.get(
                    "headline",
                    "Headline unavailable"
                )

                sentiment = article.get(
                    "sentiment",
                    "unknown"
                ).upper()

                confidence = article.get("confidence")

                ticker = article.get("ticker", "N/A")

                queried_tickers = article.get(
                    "queried_tickers",
                    []
                )

                associated_tickers = article.get(
                    "associated_tickers",
                    []
                )

                publisher = article.get(
                    "publisher",
                    "Unknown publisher"
                )

                published_at = format_datetime(
                    article.get("published_at")
                )

                url = article.get("url")

                with st.container(border=True):

                    title_col, sentiment_col = st.columns(
                        [5, 1]
                    )

                    with title_col:
                        st.markdown(f"**{headline}**")

                    with sentiment_col:
                        display_sentiment(sentiment)

                    meta_col1, meta_col2, meta_col3 = st.columns(3)

                    meta_col1.caption(
                        f"Publisher: {publisher}"
                    )

                    meta_col2.caption(
                        f"Published: {published_at}"
                    )

                    meta_col3.caption(
                        f"Confidence: "
                        f"{confidence:.2%}"
                        if confidence is not None
                        else "Confidence: N/A"
                    )

                    st.caption(f"Primary ticker: {ticker}")

                    if queried_tickers:
                        st.caption(
                            "Queried tickers: "
                            + ", ".join(queried_tickers)
                        )

                    if associated_tickers:
                        st.caption(
                            "Associated tickers: "
                            + ", ".join(associated_tickers)
                        )

                    if article_id:
                        with st.expander("View article details"):
                            st.write("**Publisher:**", publisher)
                            st.write("**Published:**", published_at)
                            st.write("**Ticker:**", ticker)
                            st.write("**Sentiment:**", sentiment)
                            if confidence is not None:
                                st.write(
                                    "**Confidence:**",
                                    f"{confidence:.2%}"
                                )
                            if st.button(
                                "Fetch full record from API",
                                key=f"detail_{article_id}"
                            ):
                                detail = api_get(f"/news/{article_id}")
                                if detail:
                                    st.json(detail)
                            if url:
                                st.markdown(
                                    f"[Open original article]({url})"
                                )

            # ------------------------------------------------
            # Pagination controls
            # ------------------------------------------------

            st.divider()

            previous_col, page_col, next_col = st.columns(
                [1, 2, 1]
            )

            with previous_col:

                if st.button(
                    "← Previous",
                    disabled=st.session_state.news_page == 0
                ):

                    st.session_state.news_page -= 1
                    st.rerun()

            with page_col:

                st.markdown(
                    f"<div style='text-align:center'>"
                    f"Page {st.session_state.news_page + 1} "
                    f"of {total_pages}"
                    f"</div>",
                    unsafe_allow_html=True
                )

            with next_col:

                if st.button(
                    "Next →",
                    disabled=(
                        offset + page_size >= total_articles
                    )
                ):

                    st.session_state.news_page += 1
                    st.rerun()

        else:

            st.info(
                "No news articles found for the selected filters."
            )


# ============================================================
# 8b. MARKET COMPARISON PAGE
# ============================================================

elif page == "Market Comparison":

    st.header("Market Comparison")
    st.write(
        "Compare FinBERT sentiment counts, positive share, and model "
        "confidence across tracked tickers."
    )

    if st.button("Refresh Comparison"):
        st.rerun()

    with st.spinner("Fetching ticker summaries..."):
        comparison_df = get_market_comparison()

    if comparison_df.empty:
        st.info("No market comparison data available.")
    else:
        st.subheader("Sentiment Counts by Ticker")
        sentiment_df = comparison_df.set_index("Ticker")[
            ["Positive", "Negative", "Neutral"]
        ]
        st.bar_chart(sentiment_df)

        st.divider()

        st.subheader("Average Model Confidence")
        confidence_df = comparison_df[
            ["Ticker", "Average Confidence"]
        ].dropna()

        if not confidence_df.empty:
            st.bar_chart(
                confidence_df.set_index("Ticker")
            )
        else:
            st.info("No confidence data available.")

        st.divider()

        st.subheader("Company Comparison Table")
        display_df = comparison_df.copy()
        display_df["Positive Share"] = (
            display_df["Positive Share"] * 100
        ).round(2).astype(str) + "%"
        display_df["Average Confidence"] = (
            display_df["Average Confidence"]
            .apply(
                lambda value: (
                    f"{value:.2%}"
                    if pd.notna(value)
                    else "N/A"
                )
            )
        )
        st.dataframe(
            display_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 8c. HISTORICAL SENTIMENT TRENDS PAGE
# ============================================================

elif page == "Historical Trends":

    st.header("Historical Sentiment Trends")
    st.write(
        "Explore how financial news sentiment changes over time."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        trend_ticker = st.selectbox(
            "Ticker",
            ["All"] + MARKET_TICKERS,
            key="trend_ticker"
        )

    with col2:
        start_date = st.date_input(
            "Start date",
            value=None,
            key="trend_start"
        )

    with col3:
        end_date = st.date_input(
            "End date",
            value=None,
            key="trend_end"
        )

    if start_date and end_date and start_date > end_date:
        st.warning("Start date cannot be later than end date.")
        st.stop()

    ticker_filter = None if trend_ticker == "All" else trend_ticker

    with st.spinner("Loading sentiment trends..."):
        trends_payload = get_news_trends(
            ticker=ticker_filter,
            published_from=start_date,
            published_to=end_date
        )

    trends = trends_payload.get("trends", []) if trends_payload else []

    if not trends:
        st.info("No historical trend data found for the selected filters.")
    else:
        trends_df = pd.DataFrame(trends)

        if "date" in trends_df.columns:
            chart_cols = [
                c for c in ["positive", "negative", "neutral"]
                if c in trends_df.columns
            ]
            if chart_cols:
                st.subheader("Daily Sentiment Volume")
                st.line_chart(
                    trends_df.set_index("date")[chart_cols]
                )

        st.subheader("Trend Breakdown")
        st.dataframe(
            trends_df,
            use_container_width=True,
            hide_index=True
        )


# ============================================================
# 8d. PIPELINE MONITORING PAGE
# ============================================================

elif page == "Pipeline Monitoring":

    st.header("FinPulse Pipeline Monitoring")
    st.write(
        "Monitor pipeline executions, task status and retry activity."
    )

    if st.button("Refresh Pipeline Status"):
        st.rerun()

    overview = get_pipeline_overview()

    if overview is None:
        st.error("Unable to retrieve pipeline monitoring data.")
    else:
        status_distribution = overview.get(
            "status_distribution",
            {}
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Pipeline Runs",
            overview.get("total_runs", 0)
        )
        col2.metric(
            "Successful",
            status_distribution.get("success", 0)
        )
        col3.metric(
            "Partial Success",
            status_distribution.get("partial_success", 0)
        )
        col4.metric(
            "Abandoned / Failed",
            (
                status_distribution.get("abandoned", 0)
                + status_distribution.get("failed", 0)
            )
        )

    st.divider()

    st.subheader("Retry Queue Summary")
    retry_summary = get_retry_summary()
    if retry_summary is not None:
        st.json(retry_summary)

    st.divider()

    st.subheader("Recent Pipeline Runs")
    runs = get_pipeline_runs(limit=20)

    if not runs:
        st.info("No pipeline runs recorded yet.")
    else:
        runs_df = pd.DataFrame(runs)
        st.dataframe(
            runs_df,
            use_container_width=True,
            hide_index=True
        )

        run_ids = [r["run_id"] for r in runs if r.get("run_id")]
        if run_ids:
            selected_run_id = st.selectbox(
                "Inspect Run Details",
                run_ids
            )
            details = get_pipeline_run_details(selected_run_id)
            if details:
                st.json(details)


# ============================================================
# 9. SIDEBAR FOOTER
# ============================================================

st.sidebar.divider()
st.sidebar.caption("FinPulse")
st.sidebar.caption("Financial News Sentiment Intelligence")
st.sidebar.caption("FastAPI • Streamlit • FinBERT • MLflow")