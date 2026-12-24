from datetime import date

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

from src.models.predict import FinBERTPredictor
from src.monitoring.monitor import (
    get_all_news_articles,
    get_all_predictions,
    get_connection,
    get_news_article,
    get_news_summary,
    get_news_trends,
    get_pipeline_overview,
    get_pipeline_run_details,
    get_prediction_summary,
    get_retry_queue_summary,
    initialize_database,
    save_prediction,
)

# Create FastAPI application
app = FastAPI(
    title="FinPulse API",
    description="Financial News Sentiment Analysis API powered by FinBERT",
    version="1.0.0",
)


# Load FinBERT only when a prediction is requested.
# This allows the API module to be imported without model files.
_predictor = None


def get_predictor():
    global _predictor

    if _predictor is None:
        _predictor = FinBERTPredictor()

    return _predictor

initialize_database()


# Define the incoming request structure
class PredictionRequest(BaseModel):
    headline: str = Field(
        min_length=1,
        max_length=5000,
        description="Financial news headline",
    )


# Health-check endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to FinPulse API",
        "status": "running",
    }


# Sentiment prediction endpoint to save each prediction to the database
@app.post("/predict")
def predict_sentiment(request: PredictionRequest):
    result = get_predictor().predict(request.headline)

    prediction_id = save_prediction(
        headline=request.headline,
        sentiment=result["sentiment"],
        confidence=result["confidence"],
    )

    return {
        "prediction_id": prediction_id,
        "headline": request.headline,
        "sentiment": result["sentiment"],
        "confidence": result["confidence"],
    }


@app.get("/predictions")
def prediction_history():
    predictions = get_all_predictions()

    return {
        "total_predictions": len(predictions),
        "predictions": predictions,
    }


@app.get("/monitoring/summary")
def monitoring_summary():
    return get_prediction_summary()


@app.get("/news")
def get_news(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    ticker: str | None = Query(default=None, min_length=1),
    sentiment: str | None = Query(default=None),
    published_from: date | None = Query(default=None),
    published_to: date | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
):
    if sentiment:
        sentiment = sentiment.strip().lower()
        if sentiment not in {"positive", "negative", "neutral"}:
            raise HTTPException(
                status_code=400,
                detail="Sentiment must be positive, negative, or neutral.",
            )

    if published_from and published_to:
        if published_from > published_to:
            raise HTTPException(
                status_code=400,
                detail="published_from cannot be after published_to.",
            )

    cleaned_search = search.strip() if search else None

    return get_all_news_articles(
        limit=limit,
        offset=offset,
        ticker=ticker.strip().upper() if ticker else None,
        sentiment=sentiment,
        published_from=(
            published_from.isoformat() if published_from else None
        ),
        published_to=(
            published_to.isoformat() if published_to else None
        ),
        search=cleaned_search or None,
    )


@app.get("/news/summary")
def news_summary(
    ticker: str | None = Query(default=None, min_length=1),
    published_from: date | None = Query(default=None),
    published_to: date | None = Query(default=None),
):
    if published_from and published_to:
        if published_from > published_to:
            raise HTTPException(
                status_code=400,
                detail="published_from cannot be after published_to.",
            )

    return get_news_summary(
        ticker=ticker.strip().upper() if ticker else None,
        published_from=(
            published_from.isoformat() if published_from else None
        ),
        published_to=(
            published_to.isoformat() if published_to else None
        ),
    )


@app.get("/news/trends")
def news_trends(
    ticker: str | None = Query(default=None, min_length=1),
    published_from: date | None = Query(default=None),
    published_to: date | None = Query(default=None),
):
    if published_from and published_to:
        if published_from > published_to:
            raise HTTPException(
                status_code=400,
                detail="Start date cannot be later than end date.",
            )

    return {
        "trends": get_news_trends(
            ticker=ticker.strip().upper() if ticker else None,
            published_from=(
                published_from.isoformat() if published_from else None
            ),
            published_to=(
                published_to.isoformat() if published_to else None
            ),
        )
    }


@app.get("/news/{article_id}")
def get_single_news_article(article_id: str):
    article = get_news_article(article_id)
    if article is None:
        raise HTTPException(
            status_code=404,
            detail="Article not found.",
        )

    return article


@app.get("/pipeline/overview")
def pipeline_overview():
    return get_pipeline_overview()


@app.get("/pipeline/runs")
def pipeline_runs(limit: int = Query(default=20, ge=1, le=100)):
    with get_connection() as connection:
        rows = connection.execute(
            """
            SELECT *
            FROM pipeline_runs
            ORDER BY started_at DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return {
        "runs": [dict(row) for row in rows],
    }


@app.get("/pipeline/runs/{run_id}")
def pipeline_run_details(run_id: str):
    result = get_pipeline_run_details(run_id)
    if result is None:
        raise HTTPException(
            status_code=404,
            detail="Pipeline run not found.",
        )
    return result


@app.get("/pipeline/retries")
def pipeline_retries():
    return get_retry_queue_summary()