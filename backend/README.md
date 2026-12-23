# Travel OS Backend

Python-based backend for the Travel OS ecosystem.

## Requirements

- Python 3.11 or higher
- Virtual environment recommended

## Setup

1. Create a virtual environment:
 ```bash
 python -m venv .venv
 ```

2. Activate the virtual environment:
 - Windows: `.venv\Scripts\activate`
 - Linux/Mac: `source .venv/bin/activate`

3. Install dependencies:
 ```bash
 pip install -r requirements.txt
 ```bash

4. Install Playwright browsers:
 ```bash
 playwright install
 ```bash

5. Install Tesseract OCR:
 - Windows: Download from https://github.com/UB-Mannheim/tesseract/wiki
 - Linux: `sudo apt-get install tesseract-ocr`
 - Mac: `brew install tesseract`

## Running

```bash
uvicorn src.main:app --reload
```

`src.main:app` adalah satu-satunya entrypoint. Database SQLite disimpan di
`data/travelos.db` (bukan `travel_os.db`).

## Testing

```bash
pytest
```bash
