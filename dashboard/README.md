# FinPulse Dashboard

Streamlit frontend for exploring predictions, news sentiment and pipeline health. All data comes from the [backend API](../api/README.md).

[← Main README](../README.md) · [Backend API](../api/README.md)

## Run

Start the API first, then from the project root:

```bash
streamlit run dashboard/app.py
```

Open `http://localhost:8501`. The sidebar shows whether the API is reachable.

## Configuration

| Variable | Default | Description |
|---|---|---|
| `FINPULSE_API_URL` | `http://127.0.0.1:8000` | Backend base URL |

Set it in the environment or in a `.env` file at the project root.

## Pages

| Page | What it shows |
|---|---|
| Overview | Prediction and news totals, confidence and sentiment distribution |
| Live Prediction | Sentiment and confidence for a headline you enter |
| Prediction History | Previously submitted headlines |
| Automated News | Collected articles with filters, search, details and pagination |
| Market Comparison | Sentiment counts, positive share and confidence by ticker |
| Historical Trends | Daily sentiment volume by ticker and date range |
| Pipeline Monitoring | Run statuses, retry queue and run details |

## Screenshots

### Live prediction

![Live prediction](../docs/images/prediction_live.png)

### Automated news

![Automated news explorer](../docs/images/automated_news.png)

### Historical trends

![Historical sentiment trends](../docs/images/historical_trends.png)

## Notes

- Read requests time out after 15 seconds and predictions after 120 seconds.
- The tracked tickers are set in `MARKET_TICKERS` in `app.py`. Keep them in sync with `configs/config.yaml`.