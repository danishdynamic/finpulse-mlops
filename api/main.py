
from fastapi import FastAPI
from pydantic import BaseModel, Field

from src.models.predict import FinBERTPredictor


# Create FastAPI application
app = FastAPI(
    title="FinPulse API",
    description="Financial News Sentiment Analysis API powered by FinBERT",
    version="1.0.0"
)


# Load the model once when the application starts
predictor = FinBERTPredictor()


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


# Sentiment prediction endpoint
@app.post("/predict")
def predict_sentiment(request: PredictionRequest):

    result = predictor.predict(request.headline)

    return {
        "headline": request.headline,
        "sentiment": result["sentiment"],
        "confidence": result["confidence"]
    }
