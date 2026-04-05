# NL2SQL Clinic Assistant

> Ask questions in plain English — get SQL results from the clinic database. No SQL knowledge needed.

Built with **Vanna AI 2.0**, **FastAPI**, and **Groq** (free LLM tier).

---

## Architecture

```
User Question (English)
        │
        ▼
  FastAPI Backend  (/chat)
        │
        ▼
  Input Validation
  (length, empty check)
        │
        ▼
  Vanna 2.0 Agent
  ┌─────────────────────────────────────┐
  │ GeminiLlmService / OpenAILlmService │  ← Groq (llama-3.3-70b-versatile)
  │ ToolRegistry                        │
  │   • RunSqlTool (SqliteRunner)       │
  │   • VisualizeDataTool               │
  │   • SaveQuestionToolArgsTool        │
  │   • SearchSavedCorrectToolUsesTool  │
  │ DemoAgentMemory (15 seeded pairs)   │
  └─────────────────────────────────────┘
        │
        ▼
  SQL Validation
  (SELECT-only, no dangerous keywords,
   no system tables)
        │
        ▼
  SQLite Execution (clinic.db)
        │
        ▼
  Results + Plotly Chart → JSON Response
```

---

## LLM Provider

**Groq** (`llama-3.3-70b-versatile`) — free tier, no credit card needed.

Get your free API key at [https://console.groq.com](https://console.groq.com)

---

## Setup Instructions

### 1. Clone the repository

```bash
git clone https://github.com/<your-username>/nl2sql-clinic.git
cd nl2sql-clinic
```

### 2. Create a virtual environment (recommended)

```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set your API key

```bash
cp .env.example .env
# Open .env and set GROQ_API_KEY=your-key-here
```

### 5. Create the database

```bash
python setup_database.py
```

Expected output:
```
📦 Seeding data...
✅ Database created: clinic.db
   • 200 patients
   • 15 doctors
   • 500 appointments
   • 343 treatments
   • 300 invoices
```

### 6. Seed agent memory

```bash
python seed_memory.py
```

Expected output:
```
🌱 Seeding 15 question→SQL pairs into DemoAgentMemory...
   [01/15] ✓ How many patients do we have?
   ...
✅ Memory seeded. Total items in DemoAgentMemory: 15
```

> **Note:** Memory seeding also runs automatically on server startup.

### 7. Start the API server

```bash
uvicorn main:app --port 8000 --reload
```

Open [http://localhost:8000/docs](http://localhost:8000/docs) for the interactive Swagger UI.

---

## One-Line Quick Start

```bash
pip install -r requirements.txt && python setup_database.py && python seed_memory.py && uvicorn main:app --port 8000
```

---

## API Documentation

### `POST /chat`

Ask a natural-language question about the clinic database.

**Request:**
```json
{
  "question": "Show me the top 5 patients by total spending"
}
```

**Response:**
```json
{
  "message": "Here are the top 5 patients by total spending.",
  "sql_query": "SELECT p.first_name, p.last_name, SUM(i.total_amount) AS total_spending FROM patients p JOIN invoices i ON i.patient_id = p.id GROUP BY p.id ORDER BY total_spending DESC LIMIT 5",
  "columns": ["first_name", "last_name", "total_spending"],
  "rows": [["Arjun", "Sharma", 14200.5], ["Priya", "Patel", 11800.0]],
  "row_count": 5,
  "chart": { "data": [...], "layout": {...} },
  "chart_type": "bar",
  "cached": false
}
```

**Example with curl:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"question": "How many patients do we have?"}'
```

---

### `GET /health`

Check if the service, database, and agent memory are healthy.

**Response:**
```json
{
  "status": "ok",
  "database": "connected",
  "agent_memory_items": 15
}
```

**Example:**
```bash
curl http://localhost:8000/health
```

---

## Database Schema

The `clinic.db` SQLite database simulates a small clinic management system:

| Table | Description |
|-------|-------------|
| `patients` | 200 patients with name, email, city, gender, DOB |
| `doctors` | 15 doctors across 5 specializations |
| `appointments` | 500 appointments with Scheduled/Completed/Cancelled/No-Show status |
| `treatments` | 343 treatments linked to completed appointments |
| `invoices` | 300 invoices with Paid/Pending/Overdue status |

---

## Features

- ✅ Natural language → SQL via Vanna 2.0 Agent
- ✅ SELECT-only SQL validation (rejects INSERT/UPDATE/DELETE/DROP etc.)
- ✅ Plotly bar charts for numeric result sets
- ✅ Query caching (5-minute TTL) to avoid redundant API calls
- ✅ Rate limiting (20 requests/minute per IP)
- ✅ Structured logging for every request
- ✅ Input validation (min/max length)
- ✅ Graceful error handling for invalid SQL, empty results, agent errors
- ✅ Agent memory pre-seeded with 15 Q&A pairs for better accuracy

---

## Project Structure

```
nl2sql-clinic/
├── setup_database.py   # Creates clinic.db schema + inserts all dummy data
├── vanna_setup.py      # Vanna 2.0 Agent wiring (LLM, tools, memory, runner)
├── seed_memory.py      # Pre-seeds 15 Q&A pairs into DemoAgentMemory
├── main.py             # FastAPI application
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variable template
├── README.md           # This file
├── RESULTS.md          # Test results for 20 benchmark questions
└── clinic.db           # Generated SQLite database (after running setup)
```

---

## Notes on Vanna 2.0

This project uses **Vanna 2.0** (not 0.x). Key differences:
- No `vn.train()` / `VannaBase` / ChromaDB — replaced by `Agent` + `DemoAgentMemory`
- Agent is built by wiring `LlmService + ToolRegistry + UserResolver + AgentMemory`
- SQL is executed via `SqliteRunner` registered in `RunSqlTool`
- Memory is pre-seeded using `save_tool_usage()` on `DemoAgentMemory`
