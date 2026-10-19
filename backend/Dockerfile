FROM python:3.12-slim AS base

WORKDIR /app

# Install system deps for Playwright + Tesseract
RUN apt-get update && apt-get install -y --no-install-recommends \
    wget curl gnupg ca-certificates \
    tesseract-ocr tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

# Install Playwright system deps
RUN pip install --no-cache-dir playwright==1.41.0 \
    && playwright install chromium \
    && playwright install-deps chromium

# Copy requirements first for layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application
COPY . .

# Create data directory for SQLite + encryption key
RUN mkdir -p /app/data

EXPOSE 8000

CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
