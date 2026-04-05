"""
setup_database.py
Creates the clinic.db SQLite database with schema and realistic dummy data.
Run: python setup_database.py
"""

import sqlite3
import random
from datetime import datetime, timedelta, date

DB_PATH = "clinic.db"

# ─── Seed data pools ────────────────────────────────────────────────────────

FIRST_NAMES = [
    "Aarav", "Aditi", "Akash", "Anika", "Arjun", "Bhavna", "Chetan", "Deepa",
    "Divya", "Farhan", "Gaurav", "Harini", "Ishaan", "Jaya", "Kiran", "Lakshmi",
    "Manoj", "Meera", "Mohit", "Naina", "Nikhil", "Pallavi", "Pranav", "Priya",
    "Rahul", "Riya", "Rohit", "Sandhya", "Sanjay", "Shreya", "Siddharth",
    "Sneha", "Suresh", "Tanvi", "Uday", "Vandana", "Vikram", "Vineeta",
    "Yash", "Zara", "Amit", "Pooja", "Rajesh", "Kavya", "Shivam", "Ananya",
    "Kunal", "Swati", "Vivek", "Neha",
]

LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Gupta", "Singh", "Kumar", "Joshi", "Mehta",
    "Reddy", "Nair", "Rao", "Desai", "Shah", "Iyer", "Pillai", "Menon",
    "Bose", "Das", "Chatterjee", "Mukherjee", "Kapoor", "Malhotra", "Chaudhary",
    "Tiwari", "Pandey", "Mishra", "Shukla", "Dubey", "Srivastava", "Aggarwal",
]

CITIES = [
    "Hyderabad", "Bengaluru", "Mumbai", "Delhi", "Chennai",
    "Pune", "Kolkata", "Ahmedabad", "Jaipur", "Lucknow",
]

SPECIALIZATIONS = [
    "Dermatology", "Cardiology", "Orthopedics", "General", "Pediatrics",
]

DEPARTMENTS = {
    "Dermatology": "Skin & Hair",
    "Cardiology": "Heart & Vascular",
    "Orthopedics": "Bone & Joint",
    "General": "General Medicine",
    "Pediatrics": "Child Health",
}

TREATMENT_NAMES = {
    "Dermatology": ["Acne Treatment", "Skin Biopsy", "Laser Therapy", "Chemical Peel", "Allergy Test"],
    "Cardiology": ["ECG", "Echocardiogram", "Stress Test", "Angiography", "Holter Monitor"],
    "Orthopedics": ["X-Ray Analysis", "Physiotherapy", "Joint Injection", "Bone Density Scan", "Cast Application"],
    "General": ["Blood Test", "Urine Analysis", "Full Body Checkup", "Vaccination", "Vitamin Infusion"],
    "Pediatrics": ["Child Vaccination", "Growth Assessment", "Developmental Screening", "Nebulization", "Fever Management"],
}

TREATMENT_COST_RANGE = {
    "Dermatology": (800, 5000),
    "Cardiology": (1500, 5000),
    "Orthopedics": (500, 4000),
    "General": (200, 1500),
    "Pediatrics": (300, 2000),
}

APPOINTMENT_STATUSES = ["Scheduled", "Completed", "Cancelled", "No-Show"]
INVOICE_STATUSES = ["Paid", "Pending", "Overdue"]


def random_date(start_days_ago: int, end_days_ago: int = 0) -> str:
    """Return a random date between start_days_ago and end_days_ago from today."""
    start = datetime.now() - timedelta(days=start_days_ago)
    end = datetime.now() - timedelta(days=end_days_ago)
    delta = (end - start).days
    rand_days = random.randint(0, max(delta, 0))
    return (start + timedelta(days=rand_days)).strftime("%Y-%m-%d")


def random_datetime(start_days_ago: int, end_days_ago: int = 0) -> str:
    dt = datetime.strptime(random_date(start_days_ago, end_days_ago), "%Y-%m-%d")
    hour = random.randint(8, 17)
    minute = random.choice([0, 15, 30, 45])
    return dt.replace(hour=hour, minute=minute).strftime("%Y-%m-%d %H:%M:%S")


def random_phone() -> str:
    return f"+91 {random.randint(7000000000, 9999999999)}"


def maybe_none(value, probability_none: float = 0.15):
    """Return None with given probability to simulate realistic NULLs."""
    return None if random.random() < probability_none else value


# ─── Schema ─────────────────────────────────────────────────────────────────

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS patients (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    first_name      TEXT    NOT NULL,
    last_name       TEXT    NOT NULL,
    email           TEXT,
    phone           TEXT,
    date_of_birth   DATE,
    gender          TEXT,
    city            TEXT,
    registered_date DATE
);

CREATE TABLE IF NOT EXISTS doctors (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    specialization  TEXT,
    department      TEXT,
    phone           TEXT
);

CREATE TABLE IF NOT EXISTS appointments (
    id                INTEGER  PRIMARY KEY AUTOINCREMENT,
    patient_id        INTEGER  REFERENCES patients(id),
    doctor_id         INTEGER  REFERENCES doctors(id),
    appointment_date  DATETIME,
    status            TEXT,
    notes             TEXT
);

CREATE TABLE IF NOT EXISTS treatments (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    appointment_id    INTEGER REFERENCES appointments(id),
    treatment_name    TEXT,
    cost              REAL,
    duration_minutes  INTEGER
);

CREATE TABLE IF NOT EXISTS invoices (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id    INTEGER REFERENCES patients(id),
    invoice_date  DATE,
    total_amount  REAL,
    paid_amount   REAL,
    status        TEXT
);
"""


def seed_doctors(conn: sqlite3.Connection) -> list[dict]:
    """Insert 15 doctors across 5 specializations (3 per specialization)."""
    doctor_names = {
        "Dermatology": ["Dr. Anjali Mehra", "Dr. Suresh Kapoor", "Dr. Priya Reddy"],
        "Cardiology":  ["Dr. Rajan Iyer",   "Dr. Sunita Bose",   "Dr. Amit Verma"],
        "Orthopedics": ["Dr. Rakesh Nair",  "Dr. Kavya Pillai",  "Dr. Nikhil Shah"],
        "General":     ["Dr. Meena Gupta",  "Dr. Arjun Sharma",  "Dr. Pooja Joshi"],
        "Pediatrics":  ["Dr. Harish Kumar", "Dr. Divya Patel",   "Dr. Vikram Rao"],
    }
    doctors = []
    for spec, names in doctor_names.items():
        for name in names:
            phone = maybe_none(random_phone(), 0.1)
            conn.execute(
                "INSERT INTO doctors (name, specialization, department, phone) VALUES (?, ?, ?, ?)",
                (name, spec, DEPARTMENTS[spec], phone),
            )
            doctors.append({"name": name, "specialization": spec})
    return doctors


def seed_patients(conn: sqlite3.Connection, n: int = 200) -> list[int]:
    """Insert n patients with realistic varied data."""
    patient_ids = []
    for _ in range(n):
        first = random.choice(FIRST_NAMES)
        last = random.choice(LAST_NAMES)
        gender = random.choice(["M", "F"])
        dob = random_date(365 * 60, 365 * 18)          # age 18–60
        city = random.choice(CITIES)
        reg_date = random_date(365, 7)
        email = maybe_none(f"{first.lower()}.{last.lower()}{random.randint(1,99)}@email.com", 0.1)
        phone = maybe_none(random_phone(), 0.12)

        cur = conn.execute(
            """INSERT INTO patients
               (first_name, last_name, email, phone, date_of_birth, gender, city, registered_date)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (first, last, email, phone, dob, gender, city, reg_date),
        )
        patient_ids.append(cur.lastrowid)
    return patient_ids


def seed_appointments(
    conn: sqlite3.Connection,
    patient_ids: list[int],
    n: int = 500,
) -> list[dict]:
    """Insert n appointments. Some patients get many appointments (repeat visitors)."""
    # Weight patients so ~20% are repeat visitors with higher appointment frequency
    weights = []
    for pid in patient_ids:
        w = random.choices([1, 3, 6], weights=[60, 25, 15])[0]
        weights.append(w)
    total_w = sum(weights)
    probs = [w / total_w for w in weights]

    # Fetch doctor ids and their specialization
    doctors_db = conn.execute("SELECT id, specialization FROM doctors").fetchall()
    doctor_ids = [d[0] for d in doctors_db]
    # Weight doctors — some busier than others
    doc_weights = [random.choices([1, 2, 4], weights=[40, 40, 20])[0] for _ in doctor_ids]

    appointments = []
    for _ in range(n):
        patient_id = random.choices(patient_ids, weights=probs)[0]
        doctor_id = random.choices(doctor_ids, weights=doc_weights)[0]
        appt_date = random_datetime(365, 0)
        # Past appointments are Completed/Cancelled/No-Show; future ones Scheduled
        appt_dt = datetime.strptime(appt_date, "%Y-%m-%d %H:%M:%S")
        if appt_dt > datetime.now():
            status = "Scheduled"
        else:
            status = random.choices(
                ["Completed", "Cancelled", "No-Show"],
                weights=[65, 20, 15],
            )[0]
        notes = maybe_none(
            random.choice([
                "Patient reported mild pain.", "Follow-up required.",
                "Prescribed medication.", "Routine checkup.", "Urgent consultation.",
                "Post-surgery review.", "Lab results discussed.",
            ]),
            0.35,
        )
        cur = conn.execute(
            """INSERT INTO appointments (patient_id, doctor_id, appointment_date, status, notes)
               VALUES (?, ?, ?, ?, ?)""",
            (patient_id, doctor_id, appt_date, status, notes),
        )
        appointments.append({"id": cur.lastrowid, "doctor_id": doctor_id, "status": status})
    return appointments


def seed_treatments(
    conn: sqlite3.Connection,
    appointments: list[dict],
    doctors_db: list,
    n: int = 350,
) -> None:
    """Insert treatments only for Completed appointments."""
    completed = [a for a in appointments if a["status"] == "Completed"]
    # Map doctor_id → specialization
    spec_map = {d[0]: d[1] for d in doctors_db}

    sampled = random.sample(completed, min(n, len(completed)))
    for appt in sampled:
        spec = spec_map.get(appt["doctor_id"], "General")
        treatment = random.choice(TREATMENT_NAMES.get(spec, TREATMENT_NAMES["General"]))
        cost_range = TREATMENT_COST_RANGE.get(spec, (200, 3000))
        cost = round(random.uniform(*cost_range), 2)
        duration = random.choice([15, 20, 30, 45, 60, 90])
        conn.execute(
            """INSERT INTO treatments (appointment_id, treatment_name, cost, duration_minutes)
               VALUES (?, ?, ?, ?)""",
            (appt["id"], treatment, cost, duration),
        )


def seed_invoices(conn: sqlite3.Connection, patient_ids: list[int], n: int = 300) -> None:
    """Insert invoices with realistic Paid/Pending/Overdue split."""
    sampled_patients = random.choices(patient_ids, k=n)
    for pid in sampled_patients:
        invoice_date = random_date(365, 0)
        total = round(random.uniform(500, 8000), 2)
        status = random.choices(
            ["Paid", "Pending", "Overdue"],
            weights=[55, 25, 20],
        )[0]
        paid = total if status == "Paid" else round(random.uniform(0, total * 0.5), 2)
        conn.execute(
            """INSERT INTO invoices (patient_id, invoice_date, total_amount, paid_amount, status)
               VALUES (?, ?, ?, ?, ?)""",
            (pid, invoice_date, total, paid, status),
        )


def main():
    random.seed(42)  # reproducible data

    conn = sqlite3.connect(DB_PATH)
    conn.execute("PRAGMA foreign_keys = ON")

    # Drop existing tables and recreate
    conn.executescript("""
        DROP TABLE IF EXISTS invoices;
        DROP TABLE IF EXISTS treatments;
        DROP TABLE IF EXISTS appointments;
        DROP TABLE IF EXISTS doctors;
        DROP TABLE IF EXISTS patients;
    """)
    conn.executescript(SCHEMA_SQL)

    print("📦 Seeding data...")

    doctors_list = seed_doctors(conn)
    doctors_db = conn.execute("SELECT id, specialization FROM doctors").fetchall()

    patient_ids = seed_patients(conn, 200)
    appointments = seed_appointments(conn, patient_ids, 500)
    seed_treatments(conn, appointments, doctors_db, 350)
    seed_invoices(conn, patient_ids, 300)

    conn.commit()

    # Summary counts
    counts = {
        tbl: conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0]
        for tbl in ["patients", "doctors", "appointments", "treatments", "invoices"]
    }
    conn.close()

    print(f"✅ Database created: {DB_PATH}")
    print(f"   • {counts['patients']} patients")
    print(f"   • {counts['doctors']} doctors")
    print(f"   • {counts['appointments']} appointments")
    print(f"   • {counts['treatments']} treatments")
    print(f"   • {counts['invoices']} invoices")


if __name__ == "__main__":
    main()
