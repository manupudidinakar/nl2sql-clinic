"""
seed_memory.py
Pre-seeds Vanna 2.0 DemoAgentMemory with 15 known-good question→SQL pairs.

This gives the agent a head start so it can retrieve similar past
successes when answering new questions.

Run AFTER setup_database.py:
    python seed_memory.py
"""

import asyncio
import uuid
from vanna.core.registry import ToolContext
from vanna.core.user import User
from vanna_setup import get_shared_memory

# ─── 15 Q&A pairs covering all required categories ───────────────────────────

QA_PAIRS = [
    # ── Patient queries ───────────────────────────────────────────────────────
    {
        "question": "How many patients do we have?",
        "sql": "SELECT COUNT(*) AS total_patients FROM patients",
    },
    {
        "question": "List all patients",
        "sql": (
            "SELECT first_name, last_name, email, phone, city, gender "
            "FROM patients ORDER BY last_name, first_name"
        ),
    },
    {
        "question": "How many female patients are there?",
        "sql": "SELECT COUNT(*) AS female_patients FROM patients WHERE gender = 'F'",
    },
    {
        "question": "Which city has the most patients?",
        "sql": (
            "SELECT city, COUNT(*) AS patient_count "
            "FROM patients "
            "GROUP BY city "
            "ORDER BY patient_count DESC "
            "LIMIT 1"
        ),
    },
    {
        "question": "List patients from Hyderabad",
        "sql": (
            "SELECT first_name, last_name, email, phone "
            "FROM patients "
            "WHERE city = 'Hyderabad' "
            "ORDER BY last_name"
        ),
    },
    # ── Doctor queries ────────────────────────────────────────────────────────
    {
        "question": "List all doctors and their specializations",
        "sql": (
            "SELECT name, specialization, department, phone "
            "FROM doctors "
            "ORDER BY specialization, name"
        ),
    },
    {
        "question": "Which doctor has the most appointments?",
        "sql": (
            "SELECT d.name, d.specialization, COUNT(a.id) AS appointment_count "
            "FROM doctors d "
            "JOIN appointments a ON a.doctor_id = d.id "
            "GROUP BY d.id, d.name, d.specialization "
            "ORDER BY appointment_count DESC "
            "LIMIT 1"
        ),
    },
    # ── Appointment queries ───────────────────────────────────────────────────
    {
        "question": "How many appointments were completed last month?",
        "sql": (
            "SELECT COUNT(*) AS completed_last_month "
            "FROM appointments "
            "WHERE status = 'Completed' "
            "AND strftime('%Y-%m', appointment_date) = "
            "strftime('%Y-%m', date('now', '-1 month'))"
        ),
    },
    {
        "question": "Show monthly appointment count for the past 6 months",
        "sql": (
            "SELECT strftime('%Y-%m', appointment_date) AS month, "
            "COUNT(*) AS appointment_count "
            "FROM appointments "
            "WHERE appointment_date >= date('now', '-6 months') "
            "GROUP BY month "
            "ORDER BY month"
        ),
    },
    {
        "question": "How many cancelled appointments were there last quarter?",
        "sql": (
            "SELECT COUNT(*) AS cancelled_appointments "
            "FROM appointments "
            "WHERE status = 'Cancelled' "
            "AND appointment_date >= date('now', '-3 months')"
        ),
    },
    # ── Financial queries ─────────────────────────────────────────────────────
    {
        "question": "What is the total revenue?",
        "sql": "SELECT SUM(total_amount) AS total_revenue FROM invoices",
    },
    {
        "question": "Show revenue by doctor",
        "sql": (
            "SELECT d.name, d.specialization, "
            "SUM(i.total_amount) AS total_revenue "
            "FROM invoices i "
            "JOIN appointments a ON a.patient_id = i.patient_id "
            "JOIN doctors d ON d.id = a.doctor_id "
            "GROUP BY d.id, d.name, d.specialization "
            "ORDER BY total_revenue DESC"
        ),
    },
    {
        "question": "Show unpaid invoices",
        "sql": (
            "SELECT p.first_name, p.last_name, i.invoice_date, "
            "i.total_amount, i.paid_amount, i.status "
            "FROM invoices i "
            "JOIN patients p ON p.id = i.patient_id "
            "WHERE i.status IN ('Pending', 'Overdue') "
            "ORDER BY i.status, i.total_amount DESC"
        ),
    },
    # ── Time-based queries ────────────────────────────────────────────────────
    {
        "question": "Revenue trend by month",
        "sql": (
            "SELECT strftime('%Y-%m', invoice_date) AS month, "
            "SUM(total_amount) AS monthly_revenue "
            "FROM invoices "
            "GROUP BY month "
            "ORDER BY month"
        ),
    },
    {
        "question": "List patients who visited more than 3 times",
        "sql": (
            "SELECT p.first_name, p.last_name, p.city, "
            "COUNT(a.id) AS visit_count "
            "FROM patients p "
            "JOIN appointments a ON a.patient_id = p.id "
            "GROUP BY p.id, p.first_name, p.last_name, p.city "
            "HAVING COUNT(a.id) > 3 "
            "ORDER BY visit_count DESC"
        ),
    },
]


async def seed():
    memory = get_shared_memory()

    # Build a minimal ToolContext — only agent_memory is used by save_tool_usage
    seed_user = User(
        id="seed-script",
        username="seed_script",
        group_memberships=["user"],
    )
    ctx = ToolContext(
        user=seed_user,
        conversation_id="seed-session-" + uuid.uuid4().hex[:8],
        request_id="seed-req-" + uuid.uuid4().hex[:8],
        agent_memory=memory,
    )

    print(f"🌱 Seeding {len(QA_PAIRS)} question→SQL pairs into DemoAgentMemory...")

    for i, pair in enumerate(QA_PAIRS, 1):
        await memory.save_tool_usage(
            question=pair["question"],
            tool_name="run_sql",
            args={"sql": pair["sql"]},
            context=ctx,
            success=True,
            metadata={"source": "seed_script", "pair_index": i},
        )
        print(f"   [{i:02d}/{len(QA_PAIRS)}] ✓ {pair['question'][:65]}")

    total = len(memory._memories)
    print(f"\n✅ Memory seeded. Total items in DemoAgentMemory: {total}")
    print("   The agent will use these examples to generate better SQL.")


def main():
    asyncio.run(seed())


if __name__ == "__main__":
    main()
