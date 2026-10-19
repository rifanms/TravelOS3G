# Travel OS Ecosystem

A privacy-first, locally-running travel planning and management system.

## Overview

Travel OS is a comprehensive travel planning ecosystem that runs entirely on your local machine. All data stays on your device, with zero reliance on paid APIs or cloud services.

## System Requirements

- **Hardware**: Intel i5 Gen 6 or better, 24GB+ RAM, 512GB+ SSD
- **Software**:
 - Python 3.11 or higher
 - Node.js 18 or higher
 - Ollama (for local AI)
 - Tesseract OCR

## Project Structure

```bash
Travel OS/
+-- backend/ # Python FastAPI backend
¦ +-- src/ # Source code
¦ +-- tests/ # Test files
¦ +-- data/ # SQLite database storage
¦ +-- requirements.txt
¦ +-- README.md
+-- frontend/ # Next.js frontend
¦ +-- app/ # Next.js App Router
¦ +-- src/ # Source code
¦ +-- package.json
¦ +-- README.md
+-- README.md # This file
+-- .gitignore
```bash

## Quick Start

### Backend Setup

1. Navigate to the backend directory:
 ```bash
 cd backend
 ```bash

2. Create and activate a virtual environment:
 - Windows: `venv\\Scripts\\activate`
 - Linux/Mac: `source venv/bin/activate`

3. Install dependencies:
 ```bash
 pip install -r requirements.txt
 playwright install
 ```bash

4. Run the backend:
 ```bash
 uvicorn src.main:app --reload
 ```bash

### Frontend Setup

1. Navigate to the frontend directory:
 ```bash
 cd frontend
 ```bash

2. Install dependencies:
 ```bash
 npm install
 ```bash

3. Run the development server:
 ```bash
 npm run dev
 ```bash

4. Open http://localhost:3000

## Key Features (Planned)

- **Privacy-First**: All data processing happens locally
- **Zero Paid Dependencies**: Uses only free, open-source software
- **AI-Powered**: Local LLM integration via Ollama
- **Web Scraping**: Automated flight, hotel, and activity discovery
- **Document Processing**: OCR for booking confirmations and documents

## Technology Stack

### Backend
- FastAPI - Modern Python web framework
- SQLite - Local database
- Playwright - Web scraping and automation
- Ollama - Local AI model integration
- Tesseract - OCR processing
- Cryptography - Data encryption

### Frontend
- Next.js 15+ - React framework with App Router
- TypeScript - Type-safe development
- Tailwind CSS - Utility-first styling

## License

MIT

## Contributing

This is a personal project. Contributions welcome via issues and pull requests.
