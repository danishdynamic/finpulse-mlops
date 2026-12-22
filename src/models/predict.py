
import torch

from transformers import (
    AutoTokenizer,
    AutoModelForSequenceClassification
)


class FinBERTPredictor:

    def __init__(self, model_path="models/finbert"):

        self.device = torch.device(
            "cuda" if torch.cuda.is_available() else "cpu"
        )

        self.tokenizer = AutoTokenizer.from_pretrained(
            model_path
        )

        self.model = AutoModelForSequenceClassification.from_pretrained(
            model_path
        )

        self.model.to(self.device)
        self.model.eval()

        self.id2label = {
            int(key): value.lower()
            for key, value in self.model.config.id2label.items()
        }

    def predict(self, text):

        if not isinstance(text, str) or not text.strip():
            raise ValueError("Input text must be a non-empty string.")

        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            padding=True,
            max_length=512
        )

        inputs = {
            key: value.to(self.device)
            for key, value in inputs.items()
        }

        with torch.no_grad():
            outputs = self.model(**inputs)

        probabilities = torch.softmax(
            outputs.logits,
            dim=1
        )[0]

        predicted_id = torch.argmax(probabilities).item()

        return {
            "sentiment": self.id2label[predicted_id],
            "confidence": round(
                probabilities[predicted_id].item(), 4
            )
        }
