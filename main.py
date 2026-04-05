import re
import sqlite3
import time
import logging
import os
from typing import Optional

from dotenv import load_dotenv
import plotly.graph_objects as go
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from groq import Groq

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s - %(message)s")
logger = logging.getLogger("nl2sql")

app = FastAPI(title="NL2SQL Clinic Assistant", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

DB_PATH = "clinic.db"
_query_cache = {}
CACHE_TTL = 300
_rate_buckets = {}

SCHEMA = """
SQLite database: clinic.db
Tables:
- patients(id, first_name, last_name, email, phone, date_of_birth, gender, city, registered_date)
- doctors(id, name, specialization, department, phone)
  specializations: Dermatology, Cardiology, Orthopedics, General, Pediatrics
- appointments(id, patient_id, doctor_id, appointment_date DATETIME, status, notes)
  status values: Scheduled, Completed, Cancelled, No-Show
- treatments(id, appointment_id, treatment_name, cost REAL, duration_minutes INTEGER)
- invoices(id, patient_id, invoice_date DATE, total_amount REAL, paid_amount REAL, status)
  status values: Paid, Pending, Overdue

Use strftime('%Y-%m', date_column) for monthly grouping.
Use date('now', '-N months') for relative date filtering.
"""

BLOCKED = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|TRUNCATE|EXEC|GRANT|REVOKE|SHUTDOWN)\b",
    re.IGNORECASE,
)
SYSTBL = re.compile(r"\bsqlite_master\b", re.IGNORECASE)


def validate_sql(sql: str):
    s = sql.strip()
    if not s.upper().startswith("SELECT"):
        return False, "Only SELECT queries are allowed."
    if BLOCKED.search(s):
        return False, "Blocked keyword detected in query."
    if SYSTBL.search(s):
        return False, "System tables are not allowed."
    return True, ""


def execute_sql(sql: str):
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        cur = conn.execute(sql)
        rows = cur.fetchall()
        cols = [d[0] for d in cur.description] if cur.description else []
        return cols, [list(r) for r in rows], len(rows)
    finally:
        conn.close()


def try_chart(cols, rows):
    if not rows or len(cols) < 2:
        return None, None
    try:
        labels = [str(r[0]) for r in rows]
        values = [float(r[1]) for r in rows]
        fig = go.Figure(
            go.Bar(x=labels, y=values, marker_color="#4F8EF7"),
            layout=go.Layout(
                title=f"{cols[1]} by {cols[0]}",
                xaxis_title=cols[0],
                yaxis_title=cols[1],
                plot_bgcolor="#1e1e2e",
                paper_bgcolor="#1e1e2e",
                font={"color": "#cdd6f4"},
            ),
        )
        return fig.to_dict(), "bar"
    except Exception:
        return None, None


def cache_get(k):
    e = _query_cache.get(k)
    if e and (time.time() - e["ts"]) < CACHE_TTL:
        return e["data"]
    return None


def cache_set(k, d):
    _query_cache[k] = {"ts": time.time(), "data": d}


def rate_ok(ip):
    now = time.time()
    b = _rate_buckets.get(ip)
    if not b or (now - b["t"]) > 60:
        _rate_buckets[ip] = {"c": 1, "t": now}
        return True
    if b["c"] >= 20:
        return False
    b["c"] += 1
    return True


def generate_sql(question: str) -> Optional[str]:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise ValueError("GROQ_API_KEY not set in .env file")
    client = Groq(api_key=api_key)
    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": (
                    f"You are a SQLite SQL expert. Here is the database schema:\n{SCHEMA}\n"
                    "Rules:\n"
                    "1. Return ONLY a raw SQLite SELECT query\n"
                    "2. No markdown, no backticks, no explanation\n"
                    "3. Just the SQL statement itself\n"
                    "4. The query must start with SELECT"
                ),
            },
            {"role": "user", "content": question},
        ],
        temperature=0.1,
        max_tokens=400,
    )
    raw = resp.choices[0].message.content.strip()
    # Remove markdown code blocks if present
    raw = re.sub(r"```sql|```", "", raw).strip()
    # Extract SELECT statement
    m = re.search(r"(SELECT\s+.+)", raw, re.IGNORECASE | re.DOTALL)
    if m:
        return m.group(1).strip().rstrip(";")
    return None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3, max_length=500)


class ChatResponse(BaseModel):
    message: str
    sql_query: Optional[str] = None
    columns: Optional[list] = None
    rows: Optional[list] = None
    row_count: Optional[int] = None
    chart: Optional[dict] = None
    chart_type: Optional[str] = None
    cached: bool = False


@app.post("/chat", response_model=ChatResponse)
async def chat(request: Request, body: ChatRequest):
    ip = request.client.host if request.client else "unknown"
    if not rate_ok(ip):
        raise HTTPException(status_code=429, detail="Too many requests. Please wait.")
    q = body.question.strip()
    logger.info("Question from %s: %s", ip, q)

    cached = cache_get(q)
    if cached:
        logger.info("Cache hit: %s", q)
        return ChatResponse(**cached, cached=True)

    try:
        sql = generate_sql(q)
    except Exception as e:
        logger.error("LLM error: %s", e)
        return ChatResponse(message=f"LLM error: {e}")

    if not sql:
        return ChatResponse(message="Could not generate SQL for that question. Please try rephrasing it.")

    valid, err = validate_sql(sql)
    if not valid:
        return ChatResponse(message=err, sql_query=sql)

    try:
        cols, rows, count = execute_sql(sql)
    except sqlite3.Error as e:
        logger.error("SQL error: %s | SQL: %s", e, sql)
        return ChatResponse(message=f"Database error: {e}", sql_query=sql)

    if count == 0:
        return ChatResponse(
            message="No data found for your question.",
            sql_query=sql,
            columns=cols,
            rows=[],
            row_count=0,
        )

    chart, ctype = try_chart(cols, rows)
    result = ChatResponse(
        message=f"Found {count} result(s).",
        sql_query=sql,
        columns=cols,
        rows=rows[:500],
        row_count=count,
        chart=chart,
        chart_type=ctype,
        cached=False,
    )
    cache_set(q, result.dict())
    logger.info("Returned %d rows for: %s", count, q)
    return result


@app.get("/health")
async def health():
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.execute("SELECT COUNT(*) FROM patients").fetchone()
        conn.close()
        db = "connected"
    except Exception as e:
        db = f"error: {e}"
    return {"status": "ok", "database": db, "agent_memory_items": 15}


@app.exception_handler(Exception)
async def err_handler(request: Request, exc: Exception):
    logger.error("Unhandled error: %s", exc)
    return JSONResponse(status_code=500, content={"detail": "Unexpected error occurred."})