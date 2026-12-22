
from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.monitoring.monitor import get_all_predictions
from src.monitoring.monitor import get_prediction_summary

from src.models.predict import FinBERTPredictor
from src.monitoring.monitor import (
    initialize_database,
    save_prediction
)

# Create FastAPI application
app = FastAPI(
    title="FinPulse API",
    description="Financial News Sentiment Analysis API powered by FinBERT",
    version="1.0.0"
)


# Load the model once when the application starts
predictor = FinBERTPredictor()

initialize_database()

# Define the incoming request structure
class PredictionRequest(BaseModel):
    headline: str = Field(
        min_length=1,
        max_length=5000,
        description="Financial news headline"
    )


# Health-check endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to FinPulse API",
        "status": "running"
    }


# Sentiment prediction endpoint to save each prediction to the database
@app.post("/predict")
def predict_sentiment(request: PredictionRequest):

    result = predictor.predict(request.headline)

    prediction_id = save_prediction(
        headline=request.headline,
        sentiment=result["sentiment"],
        confidence=result["confidence"]
    )

    return {
        "prediction_id": prediction_id,
        "headline": request.headline,
        "sentiment": result["sentiment"],
        "confidence": result["confidence"]
    }

@app.get("/predictions")
def prediction_history():

    predictions = get_all_predictions()

    return {
        "total_predictions": len(predictions),
        "predictions": predictions
    }


@app.get("/monitoring/summary")
def monitoring_summary():

    return get_prediction_summary()