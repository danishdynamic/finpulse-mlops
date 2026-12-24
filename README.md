# 📈 FinPulse

**An end to end MLOps platform for financial news sentiment analysis.**

FinPulse collects news for AAPL, MSFT, NVDA and TSLA, classifies each headline as positive, negative or neutral with FinBERT, and serves the results through a REST API and an interactive dashboard, with pipeline runs, retries and metrics tracked along the way.

**Documentation:** [Backend API](api/README.md) · [Dashboard](dashboard/README.md) · [Architecture](docs/architecture/ARCHITECTURE.md). [SRC Documentation](src/README.md) · [FinBERT](https://huggingface.co/ProsusAI/finbert)

![FinPulse overview](docs/images/overview.png)

## Highlights

- **Automated pipeline:** ingestion, validation, preprocessing, inference and storage, polled every 15 minutes.
- **Failure handling:** custom orchestration with task tracking, heartbeats, stale run detection and a retry queue.
- **Observability:** MLflow experiment tracking and a pipeline monitoring page.
- **Serving:** a FastAPI backend and a Streamlit dashboard that talks to it over HTTP.
- **Reproducibility:** Docker Compose for deployment and GitHub Actions for automated tests.

## Architecture

```mermaid
flowchart LR
    Y[Yahoo Finance] --> I[Ingest]
    I --> V[Validate]
    V --> P[Preprocess]
    P --> M[FinBERT]
    M --> DB[(SQLite)]
    S[Scheduler] --> I
    S --> O[Orchestration: runs, heartbeats, retries]
    O --> ML[MLflow]
    DB <--> API[FastAPI]
    API <--> UI[Streamlit]
```

### Market comparison

![Market comparison](docs/images/market_comparison.png)

### Pipeline monitoring

![Pipeline monitoring](docs/images/pipeline_monitor.png)

## Model Evaluation

| Model | Accuracy | Macro F1 |
|---|---:|---:|
| TF-IDF + Logistic Regression | 85.94% | 81.54% |
| FinBERT | 94.64% | 93.82% |

Scores are on a Financial PhraseBank test split.

> **Caveat:** the pretrained FinBERT model was trained on Financial PhraseBank, so it has likely seen some of the test data. Its scores are not an independent estimate of real world performance, and the gap to the baseline is probably overstated.

## Tech Stack

| Area | Tools |
|---|---|
| ML / NLP | FinBERT, Hugging Face Transformers, PyTorch, scikit-learn |
| Data | yfinance, Pandas, NumPy, SQLite |
| Serving | FastAPI, Streamlit |
| MLOps | MLflow, custom orchestration, Docker Compose, GitHub Actions, Pytest |

## Quick Start

### Docker (recommended)

Requires Git and Docker with Compose.

```bash
git clone https://github.com/danishdynamic/finpulse-mlops.git
cd finpulse-mlops
docker compose up --build -d
```

| Service | URL |
|---|---|
| Dashboard | http://localhost:8501 |
| API | http://localhost:8000 |
| API docs | http://localhost:8000/docs |
| MLflow | http://localhost:5000 |

Compose also starts the news scheduler. Use `docker compose logs -f` to follow logs and `docker compose down` to stop.

### Local

Requires Python 3.11+.

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Run each in its own terminal, with the environment activated:

```bash
uvicorn api.main:app --reload    # API
streamlit run dashboard/app.py   # Dashboard
python run_scheduler.py          # Periodic collection and retries
```

To run the pipeline once instead, use `python run_pipeline.py`.

## Configuration

`configs/config.yaml` holds the tickers, fetch interval (900 seconds), maximum articles per ticker, model settings, database paths and MLflow settings.

## Testing

```bash
pytest -v
```

![Pytest](docs/images/pytests.png)

GitHub Actions runs the tests on pushes and pull requests to `main` or `master`.

## Project Structure

```text
finpulse-mlops/
├── api/            # FastAPI backend
├── dashboard/      # Streamlit frontend
├── src/            # data, preprocessing, models, orchestration, monitoring
├── configs/        # config.yaml
├── data/           # raw, processed, predictions
├── models/         # FinBERT
├── notebooks/      # EDA, baseline, FinBERT inference
├── tests/
├── docs/
├── run_pipeline.py
└── run_scheduler.py
```

## Limitations

- News availability and freshness depend on Yahoo Finance.
- Collection is periodic polling, not real time streaming.
- The model is pretrained; there is no continuous retraining.
- SQLite suits portfolio scale, not high-concurrency production.
- The API has no authentication.
- Sentiment measures headline tone, not future price movement.

## Roadmap

- [ ] Independent, time-based model evaluation
- [ ] Data and prediction drift monitoring
- [ ] Model versioning and controlled promotion
- [ ] API authentication and authorization
- [ ] Production-grade observability
- [ ] Explore Dagster and ONNX in a future project


## License

MIT. See [LICENSE](LICENSE).

*FinPulse is an educational portfolio project and is not financial advice.*