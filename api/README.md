# FinPulse Backend API

FastAPI service that serves FinBERT predictions, collected news and pipeline monitoring data.

[← Main README](../README.md) · [Dashboard](../dashboard/README.md)

![FastAPI documentation](../docs/images/api_docs.png)

## Run

From the project root:

```bash
uvicorn api.main:app --reload
```

- Base URL: `http://localhost:8000`
- Interactive docs: `http://localhost:8000/docs`

The FinBERT model loads once at startup and the database is initialized automatically.

## Endpoints

### Predictions

| Method | Path | Description |
|---|---|---|
| GET | `/` | Health check |
| POST | `/predict` | Classify a headline and save the result |
| GET | `/predictions` | All manual predictions |
| GET | `/monitoring/summary` | Manual prediction summary |

### News

| Method | Path | Description |
|---|---|---|
| GET | `/news` | List and filter articles |
| GET | `/news/summary` | Sentiment summary |
| GET | `/news/trends` | Sentiment over time |
| GET | `/news/{article_id}` | One article |

### Pipeline

| Method | Path | Description |
|---|---|---|
| GET | `/pipeline/overview` | Monitoring overview |
| GET | `/pipeline/runs` | Recent runs (`limit`: 1–100, default 20) |
| GET | `/pipeline/runs/{run_id}` | Run details |
| GET | `/pipeline/retries` | Retry queue summary |

## Query Parameters

| Parameter | `/news` | `/news/summary` | `/news/trends` | Notes |
|---|:-:|:-:|:-:|---|
| `ticker` | ✓ | ✓ | ✓ | Converted to uppercase |
| `published_from` | ✓ | ✓ | ✓ | `YYYY-MM-DD` |
| `published_to` | ✓ | ✓ | ✓ | `YYYY-MM-DD` |
| `sentiment` | ✓ | | | `positive`, `negative` or `neutral` |
| `search` | ✓ | | | Up to 200 characters |
| `limit` | ✓ | | | 1–200, default 50 |
| `offset` | ✓ | | | Default 0 |

## Examples

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" \
  -d '{"headline": "The company reported record profits."}'
```

Response shape (values are illustrative):

```json
{
  "prediction_id": 1,
  "headline": "The company reported record profits.",
  "sentiment": "positive",
  "confidence": 0.95
}
```

```bash
curl "http://localhost:8000/news?ticker=NVDA&sentiment=positive&limit=10"
```

`headline` must be 1–5000 characters.

## Errors

| Status | Cause |
|---|---|
| 400 | Invalid sentiment, or start date after end date |
| 404 | Article or pipeline run not found |
| 422 | Request fails parameter or body validation |

## Experiment Tracking

The MLflow UI runs at `http://localhost:5000` under Docker Compose.

### Experiments

![MLflow experiments](../docs/images/overview_mlflow.png)

### Evaluation details

![MLflow evaluation details](../docs/images/ml_flow_evals.png)

## Security

There is no authentication. Do not expose this API to the public internet as it is.