# MyWelfare — AI Job Mentor for Informal Workers

An intelligent, multilingual (Hindi & English) AI Job Mentor built with **local IBM Granite open-weights models** (via Ollama), deterministic eligibility rules, Responsible AI PII guardrails, and Retrieval-Augmented Generation (RAG).

## Architecture
- **LLM & Embeddings:** Local IBM Granite (`granite3.3:2b` + `granite-embedding:278m`) via Ollama
- **Backend:** Python 3.11 + FastAPI + ChromaDB + SQLite (`backend/`)
- **Frontend:** React + Vite + Tailwind CSS + Web Speech API (`hi-IN` & `en-IN` voice) (`frontend/`)
- **Knowledge Base:** Curated official Indian government schemes, skill courses, micro-loans, and job portals (`data/schemes.json`)

## How to Run

### 1. Start Ollama & Pull IBM Granite Models (One-time)
Make sure Ollama is running, then pull the two Granite models:
```powershell
ollama pull granite3.3:2b
ollama pull granite-embedding:278m
```

### 2. Run the Application
You can use the launcher script:
```powershell
.\start.ps1
```
Or run backend and frontend in two terminals:

**Terminal 1 (Backend):**
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**Terminal 2 (Frontend):**
```powershell
cd frontend
npm run dev
```

Open **http://localhost:5173** in Chrome or Edge (for Hindi/English voice support).

## Run Tests
```powershell
$env:PYTHONPATH="backend"
.\.venv\Scripts\python.exe -m pytest backend\tests -v
```
