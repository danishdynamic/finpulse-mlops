
import sqlite3

from pathlib import Path
from datetime import datetime, timezone


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DB_DIR = PROJECT_ROOT / "data" / "predictions"

DB_DIR.mkdir(parents=True, exist_ok=True)

DB_PATH = DB_DIR / "finpulse.db"


def get_connection():

    connection = sqlite3.connect(DB_PATH)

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
