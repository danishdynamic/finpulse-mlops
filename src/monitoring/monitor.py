import sqlite3
import json
from pathlib import Path
from datetime import datetime, timezone


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_DIR = PROJECT_ROOT / "data" / "predictions"

DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "finpulse.db"


def get_connection():
    db_path = DB_PATH

    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():

    with get_connection() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS predictions (

                id INTEGER PRIMARY KEY AUTOINCREMENT,

                headline TEXT NOT NULL,

                sentiment TEXT NOT NULL,

                confidence REAL NOT NULL,

                created_at TEXT NOT NULL

            )
        """)


def initialize_news_table():
    with get_connection() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS news_articles (
                article_id TEXT PRIMARY KEY,
                headline TEXT NOT NULL,
                cleaned_headline TEXT NOT NULL,
                ticker TEXT,
                queried_tickers TEXT NOT NULL,
                associated_tickers TEXT NOT NULL,
                publisher TEXT,
                url TEXT,
                published_at TEXT,
                fetched_at TEXT NOT NULL,
                sentiment TEXT NOT NULL,
                confidence REAL NOT NULL,
                predicted_at TEXT NOT NULL
            )
        """)


def save_prediction(headline, sentiment, confidence):

    created_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:

        cursor = connection.execute(
            """
            INSERT INTO predictions (
                headline,
                sentiment,
                confidence,
                created_at
            )
            VALUES (?, ?, ?, ?)
            """,
            (
                headline,
                sentiment,
                confidence,
                created_at
            )
        )

        prediction_id = cursor.lastrowid

    return prediction_id


def get_all_predictions():

    with get_connection() as connection:

        rows = connection.execute(
            """
            SELECT *
            FROM predictions
            ORDER BY id DESC
            """
        ).fetchall()

    return [dict(row) for row in rows]


def get_prediction_summary():

    with get_connection() as connection:

        total = connection.execute(
            "SELECT COUNT(*) FROM predictions"
        ).fetchone()[0]

        sentiment_counts = connection.execute(
            """
            SELECT sentiment, COUNT(*) AS count
            FROM predictions
            GROUP BY sentiment
            """
        ).fetchall()

        average_confidence = connection.execute(
            """
            SELECT AVG(confidence)
            FROM predictions
            """
        ).fetchone()[0]

    return {
        "total_predictions": total,
        "sentiment_distribution": {
            row["sentiment"]: row["count"]
            for row in sentiment_counts
        },
        "average_confidence": (
            round(average_confidence, 4)
            if average_confidence is not None
            else None
        )
    }


def article_exists(article_id):
    with get_connection() as connection:
        row = connection.execute(
            "SELECT 1 FROM news_articles WHERE article_id = ?",
            (article_id,)
        ).fetchone()

    return row is not None


def save_news_prediction(article, cleaned_headline, result):
    predicted_at = datetime.now(timezone.utc).isoformat()

    with get_connection() as connection:
        cursor = connection.execute("""
            INSERT OR IGNORE INTO news_articles (
                article_id,
                headline,
                cleaned_headline,
                ticker,
                queried_tickers,
                associated_tickers,
                publisher,
                url,
                published_at,
                fetched_at,
                sentiment,
                confidence,
                predicted_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            article["article_id"],
            article["headline"],
            cleaned_headline,
            article["ticker"],
            json.dumps(article.get("queried_tickers", [])),
            json.dumps(article.get("associated_tickers", [])),
            article.get("publisher"),
            article.get("url"),
            article.get("published_at"),
            article["fetched_at"],
            result["sentiment"],
            result["confidence"],
            predicted_at,
        ))

        return cursor.rowcount == 1


def _build_news_filters(
    ticker=None,
    sentiment=None,
    published_from=None,
    published_to=None,
    search=None,
):
    conditions = []
    params = []

    if search:
        conditions.append("""
            (
                headline LIKE ?
                OR publisher LIKE ?
                OR cleaned_headline LIKE ?
            )
        """)

        search_term = f"%{search}%"

        params.extend([
            search_term,
            search_term,
            search_term
        ])

    if ticker:
        ticker = ticker.strip().upper()

        conditions.append("""
            (
                ticker = ?
                OR EXISTS (
                    SELECT 1
                    FROM json_each(news_articles.queried_tickers)
                    WHERE value = ?
                )
            )
        """)
        params.extend([ticker, ticker])

    if sentiment:
        conditions.append("sentiment = ?")
        params.append(sentiment.strip().lower())

    if published_from:
        conditions.append("date(published_at) >= date(?)")
        params.append(published_from)

    if published_to:
        conditions.append("date(published_at) <= date(?)")
        params.append(published_to)

    where_clause = ""

    if conditions:
        where_clause = " WHERE " + " AND ".join(conditions)

    return where_clause, params


def get_all_news_articles(
    limit=50,
    offset=0,
    ticker=None,
    sentiment=None,
    published_from=None,
    published_to=None,
    search=None,
):
    where_clause, filter_params = _build_news_filters(
        ticker=ticker,
        sentiment=sentiment,
        published_from=published_from,
        published_to=published_to,
        search=search,
    )

    count_query = f"""
        SELECT COUNT(*)
        FROM news_articles
        {where_clause}
    """

    articles_query = f"""
        SELECT *
        FROM news_articles
        {where_clause}
        ORDER BY
            published_at IS NULL ASC,
            published_at DESC,
            fetched_at DESC
        LIMIT ? OFFSET ?
    """

    with get_connection() as connection:
        total = connection.execute(
            count_query,
            filter_params,
        ).fetchone()[0]

        rows = connection.execute(
            articles_query,
            filter_params + [limit, offset],
        ).fetchall()

    articles = []

    for row in rows:
        article = dict(row)

        article["queried_tickers"] = json.loads(
            article["queried_tickers"]
        )

        article["associated_tickers"] = json.loads(
            article["associated_tickers"]
        )

        articles.append(article)

    return {
        "total_articles": total,
        "limit": limit,
        "offset": offset,
        "articles": articles,
    }


def get_news_article(article_id):
    with get_connection() as connection:
        row = connection.execute(
            """
            SELECT *
            FROM news_articles
            WHERE article_id = ?
            """,
            (article_id,),
        ).fetchone()

    if row is None:
        return None

    article = dict(row)

    article["queried_tickers"] = json.loads(
        article["queried_tickers"]
    )

    article["associated_tickers"] = json.loads(
        article["associated_tickers"]
    )

    return article


def get_news_summary(
    ticker=None,
    published_from=None,
    published_to=None,
):
    where_clause, params = _build_news_filters(
        ticker=ticker,
        published_from=published_from,
        published_to=published_to,
    )

    with get_connection() as connection:
        total = connection.execute(
            f"""
            SELECT COUNT(*)
            FROM news_articles
            {where_clause}
            """,
            params,
        ).fetchone()[0]

        sentiment_rows = connection.execute(
            f"""
            SELECT sentiment, COUNT(*) AS count
            FROM news_articles
            {where_clause}
            GROUP BY sentiment
            """,
            params,
        ).fetchall()

        average_confidence = connection.execute(
            f"""
            SELECT AVG(confidence)
            FROM news_articles
            {where_clause}
            """,
            params,
        ).fetchone()[0]

    distribution = {
        "positive": 0,
        "negative": 0,
        "neutral": 0,
    }

    for row in sentiment_rows:
        distribution[row["sentiment"]] = row["count"]

    return {
        "total_articles": total,
        "sentiment_distribution": distribution,
        "average_confidence": (
            round(average_confidence, 4)
            if average_confidence is not None
            else None
        ),
    }

def get_news_trends(
    ticker=None,
    published_from=None,
    published_to=None
):
    """
    Return daily sentiment counts and average confidence.

    Aggregation is performed in SQLite rather than in Streamlit.
    """

    conditions = ["published_at IS NOT NULL"]
    params = []

    if ticker:
        conditions.append("""
            EXISTS (
                SELECT 1
                FROM json_each(news_articles.queried_tickers)
                WHERE value = ?
            )
        """)
        params.append(ticker.upper())

    if published_from:
        conditions.append("date(published_at) >= date(?)")
        params.append(published_from)

    if published_to:
        conditions.append("date(published_at) <= date(?)")
        params.append(published_to)

    where_clause = " AND ".join(conditions)

    query = f"""
        SELECT
            date(published_at) AS date,
            COUNT(*) AS total_articles,

            SUM(CASE
                WHEN sentiment = 'positive' THEN 1
                ELSE 0
            END) AS positive,

            SUM(CASE
                WHEN sentiment = 'negative' THEN 1
                ELSE 0
            END) AS negative,

            SUM(CASE
                WHEN sentiment = 'neutral' THEN 1
                ELSE 0
            END) AS neutral,

            AVG(confidence) AS average_confidence

        FROM news_articles

        WHERE {where_clause}

        GROUP BY date(published_at)

        ORDER BY date(published_at) ASC
    """

    with get_connection() as connection:
        rows = connection.execute(
            query,
            params
        ).fetchall()

    return [
        {
            "date": row["date"],
            "total_articles": row["total_articles"],
            "positive": row["positive"] or 0,
            "negative": row["negative"] or 0,
            "neutral": row["neutral"] or 0,
            "average_confidence": row["average_confidence"]
        }
        for row in rows
    ]

def get_pipeline_overview():
    """Return pipeline execution overview."""

    with get_connection() as connection:

        total_runs = connection.execute("""
            SELECT COUNT(*) FROM pipeline_runs
        """).fetchone()[0]

        status_rows = connection.execute("""
            SELECT status, COUNT(*) AS count
            FROM pipeline_runs
            GROUP BY status
        """).fetchall()

        latest_run = connection.execute("""
            SELECT *
            FROM pipeline_runs
            ORDER BY started_at DESC
            LIMIT 1
        """).fetchone()

        last_successful_run = connection.execute("""
            SELECT *
            FROM pipeline_runs
            WHERE status = 'success'
            ORDER BY finished_at DESC
            LIMIT 1
        """).fetchone()

    status_distribution = {
        row["status"]: row["count"]
        for row in status_rows
    }

    return {
        "total_runs": total_runs,
        "status_distribution": status_distribution,
        "latest_run": dict(latest_run) if latest_run else None,
        "last_successful_run": (
            dict(last_successful_run)
            if last_successful_run else None
        )
    }


def get_pipeline_run_details(run_id):
    """Return a pipeline run and its associated tasks."""

    with get_connection() as connection:

        run = connection.execute("""
            SELECT *
            FROM pipeline_runs
            WHERE run_id = ?
        """, (run_id,)).fetchone()

        if run is None:
            return None

        tasks = connection.execute("""
            SELECT *
            FROM pipeline_tasks
            WHERE run_id = ?
            ORDER BY started_at ASC
        """, (run_id,)).fetchall()

    return {
        "run": dict(run),
        "tasks": [dict(task) for task in tasks]
    }


def get_retry_queue_summary():
    """Return retry queue counts and recent failed jobs."""

    with get_connection() as connection:

        status_rows = connection.execute("""
            SELECT status, COUNT(*) AS count
            FROM retry_queue
            GROUP BY status
        """).fetchall()

        recent_retries = connection.execute("""
            SELECT
                id,
                article_id,
                status,
                attempts,
                max_attempts,
                next_retry_at,
                last_error,
                created_at,
                updated_at
            FROM retry_queue
            ORDER BY updated_at DESC
            LIMIT 50
        """).fetchall()

    distribution = {
        row["status"]: row["count"]
        for row in status_rows
    }

    return {
        "status_distribution": distribution,
        "recent_retries": [
            dict(row) for row in recent_retries
        ]
    }