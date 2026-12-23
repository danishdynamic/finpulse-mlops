
# FinPulse — System Architecture

## 1. Overview

FinPulse is an end to end financial news sentiment analysis platform built to demonstrate practical MLOps engineering.

The system periodically collects financial news, validates and preprocesses articles, performs sentiment inference using FinBERT, stores predictions, and exposes the results through a REST API and interactive dashboard.

The architecture is organized into six main layers:

1. Data ingestion
2. Data validation and preprocessing
3. Machine learning inference
4. Storage and monitoring
5. Custom orchestration and experiment tracking
6. API, dashboard, and deployment

---

## 2. High-Level Architecture

```mermaid
flowchart TD
    A[Yahoo Finance] --> B[News Ingestion]
    B --> C[Article Deduplication]
    C --> D[Data Validation]
    D --> E[Headline Preprocessing]
    E --> F[FinBERT Predictor]
    F --> G[SQLite Database]

    B --> H[Pipeline Orchestrator]
    H --> I[Run Tracking]
    H --> J[Task Tracking]
    H --> K[Heartbeat Manager]
    H --> L[Retry Queue]
    H --> M[MLflow]

    G --> N[FastAPI]
    N --> O[Streamlit Dashboard]

    P[Docker Compose] --> Q[API Service]
    P --> R[Dashboard Service]
    P --> S[Scheduler Service]
    P --> T[MLflow Service]
```

---

## 3. Data Ingestion

### Component

`src/data/ingestion.py`

### Data Source

FinPulse uses the `yfinance` Python library to retrieve financial news associated with:

- AAPL — Apple
- MSFT — Microsoft
- NVDA — NVIDIA
- TSLA — Tesla

### Ingestion Process

1. Read ticker symbols and ingestion settings from configuration.
2. Query Yahoo Finance for news associated with each ticker.
3. Extract article metadata.
4. Deduplicate articles using article IDs.
5. Track the tickers associated with each article.
6. Return normalized article records.

### Article Metadata

An article may contain:

- Article ID
- Headline
- Publisher
- URL
- Publication timestamp
- Queried ticker symbols
- Associated ticker symbols

Deduplication prevents the same article from being processed repeatedly when it appears in multiple ticker queries.

**Important:** Yahoo Finance is an external, unofficial data source through yfinance. Availability, article freshness, and response formats are not guaranteed.

---

## 4. Data Validation and Preprocessing

### Components

- `src/data/validation.py`
- `src/preprocessing/preprocess.py`

Before inference, each article passes through data quality checks.

### Validation

The validation layer checks:

- Required article fields
- Headline data type
- Headline length
- Publication timestamp validity
- Timezone awareness
- Maximum article age
- Future publication timestamps

Invalid articles are rejected rather than passed to the model.

### Preprocessing

The preprocessing layer:

- Decodes HTML entities
- Normalizes Unicode
- Removes HTML tags
- Normalizes whitespace
- Rejects empty headlines

Financially meaningful information is preserved, including:

- Numbers
- Percentages
- Financial terminology
- Negations
- Punctuation

This avoids unnecessarily changing the meaning of financial headlines.

---

## 5. Machine Learning Inference

### Component

`src/models/predict.py`

### Model

FinPulse uses the pretrained:

`ProsusAI/finbert`

FinBERT is a BERT based language model adapted for financial sentiment analysis.

### Inference Workflow

1. Load the tokenizer and model.
2. Select an available execution device.
3. Tokenize the headline.
4. Apply truncation and padding.
5. Run inference without gradient calculation.
6. Apply softmax to obtain class probabilities.
7. Select the highest-probability sentiment.
8. Return the predicted label and confidence.

### Sentiment Classes

| Class | Meaning |
|---|---|
| Positive | Positive financial sentiment |
| Negative | Negative financial sentiment |
| Neutral | Neither clearly positive nor negative |

The predictor is loaded once by the pipeline and reused for multiple articles, avoiding repeated model initialization.

The model is also loaded by the API for individual prediction requests.

---

## 6. Database Architecture

### Component

`src/monitoring/monitor.py`

FinPulse uses SQLite for persistent storage.

### Main Tables

#### news_articles

Stores processed financial news and predictions.

| Column | Description |
|---|---|
| article_id | Unique article identifier |
| headline | Original headline |
| cleaned_headline | Preprocessed headline |
| ticker | Primary queried ticker |
| queried_tickers | Tickers used to retrieve the article |
| associated_tickers | Tickers associated with the article |
| publisher | News publisher |
| url | Original article URL |
| published_at | Publication timestamp |
| fetched_at | Retrieval timestamp |
| sentiment | Predicted sentiment |
| confidence | Prediction confidence |
| predicted_at | Prediction timestamp |

#### predictions

Stores manually submitted headline predictions through the API.

#### pipeline_runs

Stores pipeline execution information, including:

- Run ID
- Pipeline name
- Execution status
- Start and finish timestamps
- Duration
- Pipeline statistics
- Errors
- Last heartbeat

#### pipeline_tasks

Tracks individual tasks within pipeline executions.

#### retry_queue

Stores articles requiring retry, including:

- Article data
- Retry status
- Attempt count
- Maximum attempts
- Next retry timestamp
- Last error
- Worker ownership
- Lease expiration

The database is shared between the application components through persistent Docker volume mounts.

---

## 7. Custom Orchestration Architecture

### Components

`src/orchestration/`

FinPulse implements custom Python orchestration instead of relying on a workflow orchestration framework.

This provides an opportunity to understand the fundamentals of pipeline execution and reliability.

### Pipeline Run Tracking

Every pipeline execution receives a unique run ID.

The run tracker records:

- Run start
- Run completion
- Execution duration
- Run status
- Pipeline statistics
- Errors

### Task Tracking

Individual pipeline tasks are recorded separately.

This makes it possible to identify which task succeeded or failed during a pipeline run.

### Heartbeat Monitoring

The heartbeat manager runs in a separate background thread.

It periodically updates the pipeline's heartbeat timestamp in SQLite.

If a process stops unexpectedly, its heartbeat eventually becomes stale.

### Stale Run Detection

The scheduler periodically checks for runs that:

- Have exceeded the heartbeat timeout
- Have no heartbeat and have exceeded the timeout

Such runs are marked as abandoned.

### Retry Queue

Articles that fail processing can be scheduled for another attempt.

The retry mechanism includes:

- Maximum retry attempts
- Retry scheduling
- Retry delays
- Worker ownership
- Lease expiration
- Expired lease recovery

A worker must own a retry job before updating its status. This prevents an outdated worker from completing a job that has already been reclaimed by another worker.

### Scheduler

`run_scheduler.py`

The scheduler coordinates:

- Periodic news ingestion
- Retry processing
- Stale run detection
- Rate limit backoff
- Scheduler process locking

The news ingestion interval is configurable and defaults to 900 seconds.

A file based lock prevents multiple scheduler instances from running simultaneously on the same shared filesystem.

---

## 8. MLflow Experiment Tracking

### Integration

FinPulse uses MLflow to track pipeline executions.

The tracking configuration is maintained in:

`configs/config.yaml`

The tracking system records:

#### Parameters

- Model name
- Model path
- Ticker symbols
- Maximum articles per ticker
- Fetch interval
- Inference device

#### Metrics

- Articles fetched
- Valid articles
- Rejected articles
- Processed articles
- Duplicate articles
- Article failures
- Fetch errors

#### Tags

- Project name
- Model family
- Model framework
- Pipeline type
- Pipeline status
- Pipeline name

A pipeline summary JSON artifact is also logged.

MLflow uses a tracking server in the Docker deployment, with persistent storage for experiment metadata and artifacts.

---

## 9. Backend API Architecture

### Component

`api/main.py`

FinPulse uses FastAPI to expose its functionality.

The API provides:

| Endpoint | Purpose |
|---|---|
| `GET /` | API information |
| `POST /predict` | Perform manual sentiment prediction |
| `GET /predictions` | Retrieve manual predictions |
| `GET /monitoring/summary` | Retrieve prediction monitoring statistics |
| `GET /news` | Retrieve and filter news articles |
| `GET /news/summary` | Retrieve sentiment summaries |
| `GET /news/trends` | Retrieve historical sentiment trends |
| `GET /news/{article_id}` | Retrieve an individual article |
| `GET /pipeline/overview` | Pipeline monitoring overview |
| `GET /pipeline/runs` | Pipeline execution history |
| `GET /pipeline/runs/{run_id}` | Individual pipeline run details |
| `GET /pipeline/retries` | Retry queue summary |

FastAPI also provides interactive API documentation through Swagger UI.

Available at:

`http://localhost:8000/docs`

---

## 10. Dashboard Architecture

### Component

`dashboard/app.py`

The frontend is implemented using Streamlit.

It communicates with FastAPI through HTTP requests rather than directly accessing the database.

### Dashboard Pages

- Overview
- Live Prediction
- Prediction History
- Automated News
- Market Comparison
- Historical Trends
- Pipeline Monitoring

### Dashboard Responsibilities

- Display sentiment statistics
- Submit individual headlines for prediction
- Explore collected financial news
- Filter articles by ticker, sentiment, and date
- Search headlines
- View article details
- Compare sentiment distributions across companies
- Visualize historical sentiment trends
- Monitor pipeline executions and retry jobs

This separation keeps application logic in the backend and presentation logic in the frontend.

---

## 11. Docker Deployment Architecture

FinPulse uses Docker Compose to run four services.

```mermaid
flowchart TB
    U[User Browser]

    subgraph Docker Compose
        A[FastAPI :8000]
        B[Streamlit :8501]
        C[MLflow :5000]
        D[Scheduler]

        E[(SQLite Application DB)]
        F[(MLflow Backend DB)]
        G[(MLflow Artifacts)]
    end

    U --> B
    U --> A
    U --> C

    B --> A
    A --> E
    D --> E
    D --> C
    C --> F
    C --> G
```

### Services

| Service | Responsibility |
|---|---|
| api | Serves prediction and monitoring endpoints |
| dashboard | Hosts the Streamlit interface |
| scheduler | Runs automated ingestion and retry processing |
| mlflow | Hosts the experiment tracking server |

### Persistence

Docker volumes preserve:

- Application SQLite database
- MLflow backend database
- MLflow artifacts

This allows application data and experiment records to survive container restarts.

### Networking

Services communicate using Docker Compose service names.

For example:

- Dashboard accesses API at `http://api:8000`.
- Scheduler accesses MLflow at `http://mlflow:5000`.

External users access the published ports through localhost.

---

## 12. CI Architecture

### Component

`.github/workflows/tests.yml`

GitHub Actions provides automated testing.

The workflow:

1. Checks out the repository.
2. Sets up Python.
3. Installs CPU only PyTorch.
4. Installs project dependencies.
5. Executes the pytest suite.

The workflow runs on pushes and pull requests targeting the main or master branch, and can also be triggered manually.

This helps detect regressions before changes are merged.

---

## 13. Model Evaluation

FinPulse explored two sentiment classification approaches.

| Model | Accuracy | Macro F1 |
|---|---:|---:|
| TF-IDF + Logistic Regression | 85.94% | 81.54% |
| FinBERT | 94.64% | 93.82% |

FinBERT performed better on the evaluated Financial PhraseBank test split.

However, the pretrained FinBERT model was trained using Financial PhraseBank, which overlaps with the evaluation dataset.

Consequently, these scores should not be treated as independent real-world generalization results.

A separate dataset and time-based evaluation are needed for a stronger assessment.

---

## 14. Reliability Considerations

FinPulse incorporates several reliability mechanisms:

- Article deduplication
- Input validation
- Persistent database storage
- Run and task tracking
- Periodic heartbeats
- Stale-run detection
- Retry scheduling
- Retry job leases
- Scheduler process locking
- Rate-limit backoff
- Automated testing

These mechanisms improve recoverability and observability for a portfolio scale application.

They do not provide distributed orchestration or production grade high availability.

---

## 15. Current Limitations

- Yahoo Finance data availability and freshness are not guaranteed.
- News collection uses periodic polling, not real time streaming.
- FinBERT is used for inference without continuous retraining.
- SQLite is intended for a modest single instance deployment.
- Sentiment does not predict stock prices or investment returns.
- The model evaluation dataset overlaps with the pretrained model's training data.
- Custom orchestration is designed for learning and a single scheduler instance, not distributed execution.

---

## 16. Future Improvements

Potential extensions include:

- Independent model evaluation
- Data drift and prediction drift monitoring
- Model versioning and promotion
- Authentication and authorization
- Production grade logging and metrics
- Distributed task execution
- Dagster based orchestration
- ONNX model inference optimization
- More reliable financial news providers

---

## 17. Design Philosophy

FinPulse was developed to explore the complete lifecycle of a machine learning application.

The focus is not only on model accuracy, but also on:

- Reliable data ingestion
- Reusable inference components
- Persistent storage
- Pipeline observability
- Failure recovery
- API design
- Frontend integration
- Containerized deployment
- Automated testing

The project demonstrates how machine learning, software engineering, and MLOps practices work together in an end to end application.
