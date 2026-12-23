
# ============================================================
# FinPulse - Shared Application Image
# ============================================================

FROM python:3.11-slim

# Prevent Python from writing bytecode and buffer issues
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1
ENV PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install CPU-only PyTorch first to avoid unnecessary CUDA packages
RUN pip install --no-cache-dir \
    --index-url https://download.pytorch.org/whl/cpu \
    torch

# Install Python dependencies
COPY requirements.txt .

RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Hugging Face cache
ENV HF_HOME=/app/.cache/huggingface

# Create directories used by the application
RUN mkdir -p \
    /app/data/raw \
    /app/data/processed \
    /app/data/predictions \
    /app/mlartifacts

EXPOSE 8000 8501 5000
