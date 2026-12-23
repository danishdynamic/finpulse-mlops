# Source Code Documentation

This directory contains the core Python implementation of FinPulse. It separates data ingestion, preprocessing, machine learning inference, monitoring, and pipeline orchestration into reusable modules.

## Directory Structure

```text
src/
├── __init__.py
├── config.py
├── data/
│   ├── __init__.py
│   ├── ingestion.py
│   ├── pipeline.py
│   └── validation.py
├── models/
│   ├── __init__.py
│   └── predict.py
├── monitoring/
│   ├── __init__.py
│   └── monitor.py
├── orchestration/
│   ├── __init__.py
│   ├── run_tracker.py
│   ├── task_runner.py
│   ├── retry_queue.py
│   ├── retry_worker.py
│   ├── heartbeat.py
│   └── inspect_runs.py
└── preprocessing/
    ├── __init__.py
    └── preprocess.py
```

## Module Responsibilities

### 1. Configuration — `config.py`

Loads application settings from `configs/config.yaml`.

Centralizes configuration such as:

- Project environment
- Financial ticker symbols
- News ingestion interval
- Model configuration
- Database paths
- MLflow tracking settings

This avoids scattering application settings throughout the codebase.

### 2. Data — `data/`

Responsible for collecting and preparing financial news.

| File | Responsibility |
|---|---|
| `ingestion.py` | Fetches and normalizes financial news using yfinance |
| `validation.py` | Validates article fields, timestamps, and data quality |
| `pipeline.py` | Coordinates ingestion, validation, preprocessing, inference, and storage |

The pipeline processes articles and tracks execution statistics, including fetched, valid, rejected, processed, and duplicate records.

### 3. Preprocessing — `preprocessing/`

**File:** `preprocess.py`

Provides headline cleaning functionality before model inference.

Operations include:

- HTML entity decoding
- Unicode normalization
- HTML tag removal
- Whitespace normalization
- Empty headline validation

Financially meaningful information, such as negations, numbers, percentages, and financial terminology, is preserved.

### 4. Models — `models/`

**File:** `predict.py`

Contains the reusable `FinBERTPredictor` class.

Responsibilities:

- Load the FinBERT tokenizer and model
- Select CPU or CUDA execution
- Tokenize incoming headlines
- Run inference
- Calculate sentiment probabilities
- Return predicted sentiment and confidence

The predictor supports positive, negative, and neutral sentiment classification.

### 5. Monitoring — `monitoring/`

**File:** `monitor.py`

Implements SQLite based persistence and monitoring.

Responsibilities include:

- Initializing database tables
- Saving predictions and news articles
- Preventing duplicate article insertion
- Retrieving stored news and predictions
- Generating sentiment summaries
- Providing historical trend data
- Retrieving pipeline execution and retry information

This module provides the storage functions used by the API, pipeline, and orchestration components.

### 6. Orchestration — `orchestration/`

Contains FinPulse's custom Python orchestration implementation.

| File | Responsibility |
|---|---|
| `run_tracker.py` | Tracks pipeline runs and individual task executions |
| `task_runner.py` | Executes tasks while recording their status and errors |
| `heartbeat.py` | Periodically updates pipeline heartbeat timestamps |
| `retry_queue.py` | Schedules and manages retry jobs |
| `retry_worker.py` | Claims and processes pending retry jobs |
| `inspect_runs.py` | Provides utilities for inspecting pipeline execution records |

The orchestration layer supports:

- Run and task lifecycle tracking
- Heartbeat monitoring
- Stale run detection
- Retry scheduling
- Retry attempt limits
- Worker leases and ownership checks
- Failure and recovery visibility

The scheduler entry point is `run_scheduler.py` in the project root.

## Pipeline Execution Flow

```mermaid
flowchart TD
    A[Yahoo Finance] --> B[ingestion.py]
    B --> C[validation.py]
    C --> D[preprocess.py]
    D --> E[predict.py]
    E --> F[monitor.py]
    F --> G[(SQLite Database)]

    H[run_scheduler.py] --> I[orchestration]
    I --> B
    I --> J[Retry Queue]
    I --> K[Heartbeat and Run Tracking]
    I --> L[MLflow Tracking]
```

## Important Entry Points

| File | Purpose |
|---|---|
| `run_pipeline.py` | Executes one pipeline run |
| `run_scheduler.py` | Runs scheduled ingestion and retry processing |
| `api/main.py` | Exposes prediction and monitoring functionality through FastAPI |
| `dashboard/app.py` | Provides the Streamlit user interface |

## Design Principles

The source code follows several practical software engineering principles:

- **Separation of concerns:** Each module has a focused responsibility.
- **Reusability:** Model inference and data processing are implemented as reusable components.
- **Configuration-driven execution:** Application settings are maintained centrally.
- **Observability:** Pipeline runs, tasks, errors, and metrics are recorded.
- **Reliability:** Validation, deduplication, retries, and heartbeat monitoring help handle failures.
- **Testability:** Components are tested using pytest and isolated test data where appropriate.

For the complete system design, deployment architecture, and service communication, see the root-level `ARCHITECTURE.md`.