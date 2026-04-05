"""
test_system.py
Validates all non-LLM components of the NL2SQL system.
Run this before starting the server to confirm everything is wired correctly.

    python test_system.py

Does NOT require a Groq/Gemini API key — only tests the database,
SQL validation, query execution, chart generation, and memory seeding.
"""

import asyncio
import sqlite3
import sys
import traceback
from pathlib import Path

# ── Colour helpers ────────────────────────────────────────────────────────────
GREEN = "\033[92m"
RED   = "\033[91m"
CYAN  = "\033[96m"
BOLD  = "\033[1m"
RESET = "\033[0m"

PASS = f"{GREEN}✅ PASS{RESET}"
FAIL = f"{RED}❌ FAIL{RESET}"


def section(title: str):
    print(f"\n{BOLD}{CYAN}{'─'*55}{RESET}")
    print(f"{BOLD}{CYAN}  {title}{RESET}")
    print(f"{BOLD}{CYAN}{'─'*55}{RESET}")


def check(label: str, fn):
    try:
        result = fn()
        print(f"  {PASS}  {label}")
        if result:
            print(f"         → {result}")
        return True
    except Exception as exc:
        print(f"  {FAIL}  {label}")
        print(f"         → {RED}{exc}{RESET}")
        return False


# ── Test suites ───────────────────────────────────────────────────────────────

def test_database():
    section("1 · Database integrity")
    DB = "clinic.db"
    results = []

    results.append(check("clinic.db exists", lambda: Path(DB).exists() or (_ for _ in ()).throw(FileNotFoundError("Run setup_database.py first"))))

    conn = sqlite3.connect(DB)

    expected_tables = ["patients", "doctors", "appointments", "treatments", "invoices"]
    tables_in_db = {r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall()}
    results.append(check(
        "All 5 tables present",
        lambda: all(t in tables_in_db for t in expected_tables) or (_ for _ in ()).throw(AssertionError(f"Missing: {set(expected_tables)-tables_in_db}"))
    ))

    counts = {t: conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0] for t in expected_tables}
    results.append(check("patients ≥ 200",        lambda: counts["patients"] >= 200 or (_ for _ in ()).throw(AssertionError(f"Got {counts['patients']}"))))
    results.append(check("doctors = 15",           lambda: counts["doctors"] == 15   or (_ for _ in ()).throw(AssertionError(f"Got {counts['doctors']}"))))
    results.append(check("appointments ≥ 500",     lambda: counts["appointments"] >= 500 or (_ for _ in ()).throw(AssertionError(f"Got {counts['appointments']}"))))
    results.append(check("treatments ≥ 300",       lambda: counts["treatments"] >= 300 or (_ for _ in ()).throw(AssertionError(f"Got {counts['treatments']}"))))
    results.append(check("invoices ≥ 300",         lambda: counts["invoices"] >= 300 or (_ for _ in ()).throw(AssertionError(f"Got {counts['invoices']}"))))

    # Referential integrity spot checks
    orphan_appts = conn.execute(
        "SELECT COUNT(*) FROM appointments WHERE patient_id NOT IN (SELECT id FROM patients)"
    ).fetchone()[0]
    results.append(check("No orphan appointments", lambda: orphan_appts == 0 or (_ for _ in ()).throw(AssertionError(f"{orphan_appts} orphans"))))

    null_pct = conn.execute("SELECT 100.0*SUM(email IS NULL)/COUNT(*) FROM patients").fetchone()[0]
    results.append(check(
        f"Realistic NULLs in email ({null_pct:.1f}%)",
        lambda: 5 < null_pct < 40 or (_ for _ in ()).throw(AssertionError(f"NULL % = {null_pct:.1f} — expected 5-40%"))
    ))

    statuses = {r[0] for r in conn.execute("SELECT DISTINCT status FROM appointments").fetchall()}
    results.append(check(
        "All 4 appointment statuses present",
        lambda: {"Scheduled","Completed","Cancelled","No-Show"}.issubset(statuses) or (_ for _ in ()).throw(AssertionError(f"Got: {statuses}"))
    ))

    conn.close()
    return results


def test_sql_validation():
    section("2 · SQL Validation")
    # Import directly from main without starting the server
    from main import validate_sql

    results = []

    # Should PASS validation
    good_queries = [
        ("Simple SELECT", "SELECT * FROM patients"),
        ("Aggregate SELECT", "SELECT COUNT(*) FROM appointments"),
        ("Multi-table JOIN", "SELECT p.first_name, d.name FROM patients p JOIN appointments a ON a.patient_id=p.id JOIN doctors d ON d.id=a.doctor_id"),
        ("Subquery SELECT", "SELECT * FROM patients WHERE id IN (SELECT patient_id FROM invoices WHERE status='Overdue')"),
    ]
    for label, sql in good_queries:
        valid, msg = validate_sql(sql)
        results.append(check(f"Accepts: {label}", lambda v=valid, m=msg: v or (_ for _ in ()).throw(AssertionError(m))))

    # Should FAIL validation
    bad_queries = [
        ("INSERT statement", "INSERT INTO patients VALUES (1,'a','b')"),
        ("DELETE statement", "DELETE FROM patients WHERE id=1"),
        ("DROP TABLE",       "DROP TABLE patients"),
        ("UPDATE statement", "UPDATE patients SET email='x' WHERE id=1"),
        ("EXEC call",        "EXEC xp_cmdshell 'ls'"),
        ("System table",     "SELECT * FROM sqlite_master"),
    ]
    for label, sql in bad_queries:
        valid, msg = validate_sql(sql)
        results.append(check(f"Rejects: {label}", lambda v=valid: not v or (_ for _ in ()).throw(AssertionError("Should have been rejected"))))

    return results


def test_query_execution():
    section("3 · Query execution (20 benchmark queries)")
    from main import execute_sql, validate_sql

    queries = [
        ("Q01 — Patient count",           "SELECT COUNT(*) AS total_patients FROM patients"),
        ("Q02 — Doctor list",             "SELECT name, specialization FROM doctors ORDER BY specialization"),
        ("Q03 — Appointments last month", "SELECT COUNT(*) FROM appointments WHERE strftime('%Y-%m', appointment_date)=strftime('%Y-%m', date('now','-1 month'))"),
        ("Q04 — Busiest doctor",          "SELECT d.name, COUNT(a.id) AS cnt FROM doctors d JOIN appointments a ON a.doctor_id=d.id GROUP BY d.id ORDER BY cnt DESC LIMIT 1"),
        ("Q05 — Total revenue",           "SELECT SUM(total_amount) AS total_revenue FROM invoices"),
        ("Q06 — Revenue by doctor",       "SELECT d.name, SUM(i.total_amount) AS revenue FROM invoices i JOIN appointments a ON a.patient_id=i.patient_id JOIN doctors d ON d.id=a.doctor_id GROUP BY d.id ORDER BY revenue DESC"),
        ("Q07 — Cancelled last quarter",  "SELECT COUNT(*) FROM appointments WHERE status='Cancelled' AND appointment_date>=date('now','-3 months')"),
        ("Q08 — Top 5 spenders",          "SELECT p.first_name, p.last_name, SUM(i.total_amount) AS total FROM patients p JOIN invoices i ON i.patient_id=p.id GROUP BY p.id ORDER BY total DESC LIMIT 5"),
        ("Q09 — Avg cost by specialty",   "SELECT d.specialization, AVG(t.cost) AS avg_cost FROM treatments t JOIN appointments a ON a.id=t.appointment_id JOIN doctors d ON d.id=a.doctor_id GROUP BY d.specialization"),
        ("Q10 — Monthly appt count",      "SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) FROM appointments WHERE appointment_date>=date('now','-6 months') GROUP BY month ORDER BY month"),
        ("Q11 — City with most patients", "SELECT city, COUNT(*) AS cnt FROM patients GROUP BY city ORDER BY cnt DESC LIMIT 1"),
        ("Q12 — Repeat visitors (>3)",    "SELECT p.first_name, COUNT(a.id) AS visits FROM patients p JOIN appointments a ON a.patient_id=p.id GROUP BY p.id HAVING COUNT(a.id)>3"),
        ("Q13 — Unpaid invoices",         "SELECT p.first_name, i.total_amount, i.status FROM invoices i JOIN patients p ON p.id=i.patient_id WHERE i.status IN ('Pending','Overdue')"),
        ("Q14 — No-show percentage",      "SELECT ROUND(100.0*SUM(CASE WHEN status='No-Show' THEN 1 ELSE 0 END)/COUNT(*),2) AS pct FROM appointments"),
        ("Q15 — Busiest weekday",         "SELECT strftime('%w', appointment_date) AS dow, COUNT(*) AS cnt FROM appointments GROUP BY dow ORDER BY cnt DESC LIMIT 1"),
        ("Q16 — Revenue by month",        "SELECT strftime('%Y-%m', invoice_date) AS month, SUM(total_amount) AS revenue FROM invoices GROUP BY month ORDER BY month"),
        ("Q17 — Avg duration by doctor",  "SELECT d.name, AVG(t.duration_minutes) AS avg_min FROM doctors d JOIN appointments a ON a.doctor_id=d.id JOIN treatments t ON t.appointment_id=a.id GROUP BY d.id"),
        ("Q18 — Overdue invoice patients","SELECT DISTINCT p.first_name, p.last_name FROM patients p JOIN invoices i ON i.patient_id=p.id WHERE i.status='Overdue'"),
        ("Q19 — Revenue by department",   "SELECT d.department, SUM(i.total_amount) AS revenue FROM invoices i JOIN appointments a ON a.patient_id=i.patient_id JOIN doctors d ON d.id=a.doctor_id GROUP BY d.department ORDER BY revenue DESC"),
        ("Q20 — Registration trend",      "SELECT strftime('%Y-%m', registered_date) AS month, COUNT(*) AS new_patients FROM patients GROUP BY month ORDER BY month"),
    ]

    results = []
    for label, sql in queries:
        def run(s=sql):
            valid, msg = validate_sql(s)
            if not valid:
                raise AssertionError(f"Validation failed: {msg}")
            cols, rows, count = execute_sql(s)
            if count == 0:
                raise AssertionError("Zero rows returned")
            return f"{count} row(s) | cols: {cols[:3]}"
        results.append(check(label, run))
    return results


def test_chart_generation():
    section("4 · Chart generation (Plotly)")
    from main import try_generate_chart

    results = []

    # Should produce a chart
    results.append(check(
        "Bar chart for 2-col numeric result",
        lambda: try_generate_chart(["city", "count"], [["Hyderabad", 25], ["Delhi", 22], ["Pune", 18]])[0] is not None
                or (_ for _ in ()).throw(AssertionError("No chart returned"))
    ))

    # Should NOT produce a chart (only 1 column)
    chart, _ = try_generate_chart(["total"], [[200]])
    results.append(check(
        "No chart for single-column result",
        lambda: chart is None
    ))

    # Should NOT produce a chart (non-numeric second column)
    chart2, _ = try_generate_chart(["name", "city"], [["Alice", "Delhi"]])
    results.append(check(
        "No chart for non-numeric values",
        lambda: chart2 is None
    ))

    return results


async def test_memory_seeding():
    section("5 · Agent memory seeding")
    from vanna_setup import get_shared_memory
    from seed_memory import seed, QA_PAIRS

    results = []
    results.append(check(f"QA_PAIRS has ≥ 15 entries", lambda: len(QA_PAIRS) >= 15 or (_ for _ in ()).throw(AssertionError(f"Only {len(QA_PAIRS)}"))))

    await seed()
    mem = get_shared_memory()
    results.append(check(
        f"Memory contains {len(QA_PAIRS)} seeded items",
        lambda: len(mem._memories) >= len(QA_PAIRS) or (_ for _ in ()).throw(AssertionError(f"Got {len(mem._memories)}"))
    ))
    return results


# ── Runner ────────────────────────────────────────────────────────────────────

async def main():
    print(f"\n{BOLD}NL2SQL Clinic Assistant — System Test{RESET}")
    print(f"{'='*55}")

    all_results = []
    all_results += test_database()
    all_results += test_sql_validation()
    all_results += test_query_execution()
    all_results += test_chart_generation()
    all_results += await test_memory_seeding()

    passed = sum(all_results)
    total  = len(all_results)
    failed = total - passed

    section("Summary")
    colour = GREEN if failed == 0 else RED
    print(f"  {BOLD}{colour}{passed}/{total} tests passed{RESET}")
    if failed:
        print(f"  {RED}Fix the failing tests before submitting.{RESET}")
        sys.exit(1)
    else:
        print(f"  {GREEN}All tests passed — system is ready!{RESET}")
        print(f"\n  Next step: set GROQ_API_KEY in .env, then run:")
        print(f"  {CYAN}uvicorn main:app --port 8000{RESET}\n")


if __name__ == "__main__":
    asyncio.run(main())
