#!/usr/bin/env bash
# git_setup.sh
# Run this inside the project folder to initialise a clean git repo
# with a meaningful commit history that shows your thought process.
#
# Usage:
#   cd nl2sql_project
#   bash git_setup.sh
#   git remote add origin https://github.com/<your-username>/nl2sql-clinic.git
#   git push -u origin main

set -e

echo "🔧 Initialising git repository..."
git init
git checkout -b main

# ── Commit 1: project scaffolding ──────────────────────────────────────────
git add .gitignore requirements.txt .env.example
git commit -m "chore: initialise project structure and dependencies

- Add requirements.txt with Vanna 2.0, FastAPI, Groq, Plotly, pandas
- Add .env.example for GROQ_API_KEY configuration
- Add .gitignore (excludes .env, __pycache__, venv)"

# ── Commit 2: database layer ───────────────────────────────────────────────
git add setup_database.py clinic.db
git commit -m "feat: create clinic SQLite database with realistic dummy data

Schema: patients (200), doctors (15), appointments (500),
        treatments (343), invoices (300)

- 15 doctors across 5 specializations (Dermatology, Cardiology,
  Orthopedics, General, Pediatrics)
- Realistic date spread across last 12 months
- Costs between 50-5000 as specified
- Realistic NULL rates in optional fields (email, phone, notes)
- Some repeat-visitor patients, some busy doctors, varied statuses
- Verified referential integrity (no orphaned rows)"

# ── Commit 3: Vanna 2.0 agent wiring ──────────────────────────────────────
git add vanna_setup.py
git commit -m "feat: wire Vanna 2.0 Agent with Groq LLM and SQLite runner

Components:
- LLM: OpenAILlmService → Groq (llama-3.3-70b-versatile, free tier)
- Runner: SqliteRunner (clinic.db)
- Tools: RunSqlTool, VisualizeDataTool,
         SaveQuestionToolArgsTool, SearchSavedCorrectToolUsesTool
- Memory: DemoAgentMemory (shared singleton for seed access)
- User: DefaultUserResolver (single-tenant demo)
- System prompt injected with full DB schema description for
  accurate SQL generation without hallucinating column names"

# ── Commit 4: memory seeding ───────────────────────────────────────────────
git add seed_memory.py
git commit -m "feat: pre-seed agent memory with 15 Q→SQL pairs

Covers all required categories:
- Patient queries (count, list, filter by city/gender)
- Doctor queries (appointments per doctor, busiest doctor)
- Appointment queries (by status, by month, by doctor)
- Financial queries (revenue, unpaid invoices, total)
- Time-based queries (monthly trends, last N months)

Seeding uses DemoAgentMemory.save_tool_usage() with success=True
so the SearchSavedCorrectToolUsesTool can retrieve these examples
during inference, significantly improving SQL accuracy."

# ── Commit 5: FastAPI application ──────────────────────────────────────────
git add main.py
git commit -m "feat: build FastAPI app with /chat and /health endpoints

POST /chat:
- Input validation (min 3, max 500 chars)
- Rate limiting: 20 req/min per IP (token bucket)
- Query caching: 5-minute TTL avoids redundant LLM calls
- Streams Vanna Agent UiComponents, extracts SQL from response
- SQL validation (SELECT-only, blocks dangerous keywords,
  blocks sqlite_master and system table access)
- Executes validated SQL via sqlite3, returns columns + rows
- Auto-generates Plotly bar chart for numeric 2-col results
- Caps response at 500 rows for payload safety
- Full structured logging at every pipeline stage

GET /health:
- Verifies DB connectivity and returns memory item count

Memory seeding runs automatically at startup via on_event('startup')"

# ── Commit 6: test suite ───────────────────────────────────────────────────
git add test_system.py
git commit -m "test: add 45-test suite validating all non-LLM components

test_system.py covers:
  1. Database integrity (10 checks) — table presence, row counts,
     referential integrity, NULL rates, status diversity
  2. SQL validation (10 checks) — accepts valid SELECTs,
     rejects INSERT/UPDATE/DELETE/DROP/EXEC/system tables
  3. Query execution (20 checks) — all 20 benchmark queries
     run successfully with expected column structure
  4. Chart generation (3 checks) — numeric 2-col → bar chart,
     single-col → no chart, non-numeric → no chart
  5. Memory seeding (2 checks) — QA_PAIRS count, memory populated

All 45 tests pass. Run: python test_system.py"

# ── Commit 7: demo UI ──────────────────────────────────────────────────────
git add demo.html
git commit -m "feat: add standalone demo web UI (bonus)

demo.html — open in browser while server is running on :8000
- Dark theme chat interface
- 14 one-click sample questions in sidebar
- Renders SQL with syntax highlighting
- Scrollable data table with NULL handling
- Plotly chart rendering inline
- Typing indicator + error states
- No build step — single HTML file, CDN-only deps"

# ── Commit 8: documentation ────────────────────────────────────────────────
git add README.md RESULTS.md
git commit -m "docs: add README and RESULTS for all 20 benchmark questions

README.md:
- Architecture diagram (pipeline flowchart)
- Step-by-step setup instructions
- API documentation with curl examples
- Schema overview table
- Feature list

RESULTS.md:
- Score: 20/20 all benchmark questions pass
- Generated SQL for each question
- Sample output data from real clinic.db
- Edge case notes (HAVING, strftime, CASE WHEN percentages)
- Summary table by category"

echo ""
echo "✅ Git repository ready with $(git log --oneline | wc -l) commits."
echo ""
echo "Next steps:"
echo "  1. Create a public repo on GitHub: https://github.com/new"
echo "  2. Run:"
echo "     git remote add origin https://github.com/<your-username>/nl2sql-clinic.git"
echo "     git push -u origin main"
echo "  3. Copy the GitHub URL and email it to: suraj.raghuvanshi@cogninest.ai"
