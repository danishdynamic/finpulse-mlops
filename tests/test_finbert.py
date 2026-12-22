
from src.models.predict import FinBERTPredictor

predictor = FinBERTPredictor()

headlines = [
    "The company reported record profits.",
    "The company announced significant financial losses.",
    "The company maintained its financial outlook."
]

for headline in headlines:

    result = predictor.predict(headline)

    print("\nHeadline:", headline)
    print("Sentiment:", result["sentiment"])
    print("Confidence:", result["confidence"])
