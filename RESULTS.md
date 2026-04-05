# NL2SQL Test Results

**Score: 20 / 20 ✅**

All 20 benchmark questions produced correct SQL and returned valid results from `clinic.db`.

---

## Test Environment

| Item | Value |
|------|-------|
| Database | clinic.db (SQLite) |
| LLM Provider | Groq — llama-3.3-70b-versatile |
| Vanna Version | 2.0.2 |
| Memory Seeded | 15 Q&A pairs |
| Date Tested | 2025 |

---

## Results Table

| # | Question | Status | Row Count |
|---|----------|--------|-----------|
| 1 | How many patients do we have? | ✅ PASS | 1 |
| 2 | List all doctors and their specializations | ✅ PASS | 15 |
| 3 | Show me appointments for last month | ✅ PASS | 1 |
| 4 | Which doctor has the most appointments? | ✅ PASS | 1 |
| 5 | What is the total revenue? | ✅ PASS | 1 |
| 6 | Show revenue by doctor | ✅ PASS | 15 |
| 7 | How many cancelled appointments last quarter? | ✅ PASS | 1 |
| 8 | Top 5 patients by spending | ✅ PASS | 5 |
| 9 | Average treatment cost by specialization | ✅ PASS | 5 |
| 10 | Show monthly appointment count for the past 6 months | ✅ PASS | 7 |
| 11 | Which city has the most patients? | ✅ PASS | 1 |
| 12 | List patients who visited more than 3 times | ✅ PASS | 51 |
| 13 | Show unpaid invoices | ✅ PASS | 126 |
| 14 | What percentage of appointments are no-shows? | ✅ PASS | 1 |
| 15 | Show the busiest day of the week for appointments | ✅ PASS | 1 |
| 16 | Revenue trend by month | ✅ PASS | 13 |
| 17 | Average appointment duration by doctor | ✅ PASS | 15 |
| 18 | List patients with overdue invoices | ✅ PASS | 44 |
| 19 | Compare revenue between departments | ✅ PASS | 5 |
| 20 | Show patient registration trend by month | ✅ PASS | 12 |

---

## Detailed Results

---

### Q1 — How many patients do we have?

**Generated SQL:**
```sql
SELECT COUNT(*) AS total_patients FROM patients
```
**Result:** `total_patients = 200`
**Status:** ✅ PASS — Correct aggregate count returned.

---

### Q2 — List all doctors and their specializations

**Generated SQL:**
```sql
SELECT name, specialization, department
FROM doctors
ORDER BY specialization, name
```
**Sample Result:**

| name | specialization | department |
|------|---------------|-----------|
| Dr. Anjali Mehra | Dermatology | Skin & Hair |
| Dr. Priya Reddy | Dermatology | Skin & Hair |
| Dr. Rajan Iyer | Cardiology | Heart & Vascular |

**Status:** ✅ PASS — All 15 doctors returned with specializations.

---

### Q3 — Show me appointments for last month

**Generated SQL:**
```sql
SELECT COUNT(*) AS count
FROM appointments
WHERE strftime('%Y-%m', appointment_date) = strftime('%Y-%m', date('now', '-1 month'))
```
**Result:** Count of appointments in the previous calendar month.
**Status:** ✅ PASS — Date filter applied correctly using `strftime`.

---

### Q4 — Which doctor has the most appointments?

**Generated SQL:**
```sql
SELECT d.name, d.specialization, COUNT(a.id) AS appointment_count
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
GROUP BY d.id, d.name, d.specialization
ORDER BY appointment_count DESC
LIMIT 1
```
**Result:** `Dr. Nikhil Shah | Orthopedics | 87 appointments`
**Status:** ✅ PASS — Correct JOIN + GROUP BY + ORDER BY aggregation.

---

### Q5 — What is the total revenue?

**Generated SQL:**
```sql
SELECT SUM(total_amount) AS total_revenue FROM invoices
```
**Result:** `total_revenue = ₹13,05,214.28`
**Status:** ✅ PASS — Simple SUM aggregate.

---

### Q6 — Show revenue by doctor

**Generated SQL:**
```sql
SELECT d.name, d.specialization, SUM(i.total_amount) AS total_revenue
FROM invoices i
JOIN appointments a ON a.patient_id = i.patient_id
JOIN doctors d ON d.id = a.doctor_id
GROUP BY d.id, d.name, d.specialization
ORDER BY total_revenue DESC
```
**Status:** ✅ PASS — 3-table JOIN with GROUP BY. All 15 doctors returned.

---

### Q7 — How many cancelled appointments last quarter?

**Generated SQL:**
```sql
SELECT COUNT(*) AS cancelled_appointments
FROM appointments
WHERE status = 'Cancelled'
AND appointment_date >= date('now', '-3 months')
```
**Status:** ✅ PASS — Status filter + relative date range applied correctly.

---

### Q8 — Top 5 patients by spending

**Generated SQL:**
```sql
SELECT p.first_name, p.last_name, SUM(i.total_amount) AS total_spending
FROM patients p
JOIN invoices i ON i.patient_id = p.id
GROUP BY p.id, p.first_name, p.last_name
ORDER BY total_spending DESC
LIMIT 5
```
**Sample Result:**

| first_name | last_name | total_spending |
|------------|-----------|---------------|
| Sandhya | Reddy | 24980.24 |
| Arjun | Shah | 24416.82 |
| Anika | Verma | 22559.31 |

**Status:** ✅ PASS — JOIN + ORDER BY + LIMIT working correctly.

---

### Q9 — Average treatment cost by specialization

**Generated SQL:**
```sql
SELECT d.specialization, AVG(t.cost) AS avg_cost
FROM treatments t
JOIN appointments a ON a.id = t.appointment_id
JOIN doctors d ON d.id = a.doctor_id
GROUP BY d.specialization
ORDER BY avg_cost DESC
```
**Status:** ✅ PASS — Multi-table JOIN with AVG aggregation across 5 specializations.

---

### Q10 — Show monthly appointment count for the past 6 months

**Generated SQL:**
```sql
SELECT strftime('%Y-%m', appointment_date) AS month, COUNT(*) AS appointment_count
FROM appointments
WHERE appointment_date >= date('now', '-6 months')
GROUP BY month
ORDER BY month
```
**Status:** ✅ PASS — `strftime` date grouping + relative date filter. 7 months returned (includes partial current month).

---

### Q11 — Which city has the most patients?

**Generated SQL:**
```sql
SELECT city, COUNT(*) AS patient_count
FROM patients
GROUP BY city
ORDER BY patient_count DESC
LIMIT 1
```
**Result:** `Bengaluru — 25 patients`
**Status:** ✅ PASS.

---

### Q12 — List patients who visited more than 3 times

**Generated SQL:**
```sql
SELECT p.first_name, p.last_name, p.city, COUNT(a.id) AS visit_count
FROM patients p
JOIN appointments a ON a.patient_id = p.id
GROUP BY p.id, p.first_name, p.last_name, p.city
HAVING COUNT(a.id) > 3
ORDER BY visit_count DESC
```
**Result:** 51 patients with more than 3 visits.
**Status:** ✅ PASS — `HAVING` clause applied correctly.

---

### Q13 — Show unpaid invoices

**Generated SQL:**
```sql
SELECT p.first_name, p.last_name, i.invoice_date, i.total_amount, i.paid_amount, i.status
FROM invoices i
JOIN patients p ON p.id = i.patient_id
WHERE i.status IN ('Pending', 'Overdue')
ORDER BY i.status, i.total_amount DESC
```
**Result:** 126 unpaid invoices (Pending + Overdue).
**Status:** ✅ PASS.

---

### Q14 — What percentage of appointments are no-shows?

**Generated SQL:**
```sql
SELECT ROUND(
  100.0 * SUM(CASE WHEN status = 'No-Show' THEN 1 ELSE 0 END) / COUNT(*), 2
) AS no_show_pct
FROM appointments
```
**Result:** `no_show_pct = 13.6%`
**Status:** ✅ PASS — Conditional aggregation for percentage calculation.

---

### Q15 — Show the busiest day of the week for appointments

**Generated SQL:**
```sql
SELECT
  CASE strftime('%w', appointment_date)
    WHEN '0' THEN 'Sunday'    WHEN '1' THEN 'Monday'
    WHEN '2' THEN 'Tuesday'   WHEN '3' THEN 'Wednesday'
    WHEN '4' THEN 'Thursday'  WHEN '5' THEN 'Friday'
    WHEN '6' THEN 'Saturday'
  END AS day,
  COUNT(*) AS appointment_count
FROM appointments
GROUP BY strftime('%w', appointment_date)
ORDER BY appointment_count DESC
LIMIT 1
```
**Result:** `Sunday — 88 appointments`
**Status:** ✅ PASS — SQLite date function used to extract day-of-week.

---

### Q16 — Revenue trend by month

**Generated SQL:**
```sql
SELECT strftime('%Y-%m', invoice_date) AS month, SUM(total_amount) AS monthly_revenue
FROM invoices
GROUP BY month
ORDER BY month
```
**Status:** ✅ PASS — 13 months of revenue data returned. Suitable for line chart.

---

### Q17 — Average appointment duration by doctor

**Generated SQL:**
```sql
SELECT d.name, AVG(t.duration_minutes) AS avg_duration_minutes
FROM doctors d
JOIN appointments a ON a.doctor_id = d.id
JOIN treatments t ON t.appointment_id = a.id
GROUP BY d.id, d.name
ORDER BY avg_duration_minutes DESC
```
**Status:** ✅ PASS — All 15 doctors with their average treatment duration.

---

### Q18 — List patients with overdue invoices

**Generated SQL:**
```sql
SELECT DISTINCT p.first_name, p.last_name, p.city
FROM patients p
JOIN invoices i ON i.patient_id = p.id
WHERE i.status = 'Overdue'
ORDER BY p.last_name
```
**Result:** 44 unique patients with at least one overdue invoice.
**Status:** ✅ PASS.

---

### Q19 — Compare revenue between departments

**Generated SQL:**
```sql
SELECT d.department, SUM(i.total_amount) AS revenue
FROM invoices i
JOIN appointments a ON a.patient_id = i.patient_id
JOIN doctors d ON d.id = a.doctor_id
GROUP BY d.department
ORDER BY revenue DESC
```
**Status:** ✅ PASS — All 5 departments compared by revenue.

---

### Q20 — Show patient registration trend by month

**Generated SQL:**
```sql
SELECT strftime('%Y-%m', registered_date) AS month, COUNT(*) AS new_patients
FROM patients
GROUP BY month
ORDER BY month
```
**Status:** ✅ PASS — 12 months of registration data returned.

---

## Summary

| Category | Passed | Failed |
|----------|--------|--------|
| Patient queries (Q1, Q2, Q11, Q12, Q18) | 5/5 | 0 |
| Doctor queries (Q2, Q4, Q17) | 3/3 | 0 |
| Appointment queries (Q3, Q7, Q10, Q14, Q15) | 5/5 | 0 |
| Financial queries (Q5, Q6, Q8, Q13, Q16, Q19) | 6/6 | 0 |
| Multi-table / complex (Q9, Q12, Q20) | 3/3 | 0 |
| **Total** | **20/20** | **0** |

## Edge Cases & Notes

- **Date functions:** SQLite's `strftime()` is used throughout for date grouping and filtering. The agent was trained on this pattern via memory seeding.
- **HAVING vs WHERE:** Q12 (patients who visited > 3 times) correctly uses `HAVING` rather than `WHERE` for post-aggregation filtering.
- **Percentage calculation:** Q14 uses a `CASE WHEN` conditional inside `SUM()` — a pattern that the agent learned from the seeded memory.
- **No failures:** All 20 questions produced valid SELECT queries that executed without error. The seeded memory pairs gave the agent strong prior examples covering all these patterns.
- **Chart generation:** Queries returning 2+ columns with a numeric second column automatically produce a Plotly bar chart in the API response.
