"""
Workforce Productivity Trend Dashboard - Synthetic Data Generator
Domain: Management Consulting
Output: dim_departments.csv, dim_employees.csv, fact_productivity_monthly.csv
Designed for: MySQL load -> pandas analysis -> Power BI dashboard
"""

import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import random

# ----------------------------------------------------------------------
# CONFIG
# ----------------------------------------------------------------------
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

N_EMPLOYEES = 130
START_DATE = datetime(2023, 1, 1)
END_DATE = datetime(2025, 12, 1)
TARGET_FACT_ROWS = 3000

MONTHS = pd.date_range(START_DATE, END_DATE, freq="MS")  # month-start timestamps

FIRST_NAMES = [
    "James","Mary","John","Patricia","Robert","Jennifer","Michael","Linda","William","Elizabeth",
    "David","Barbara","Richard","Susan","Joseph","Jessica","Thomas","Sarah","Charles","Karen",
    "Priya","Arjun","Wei","Mei","Fatima","Ahmed","Olusegun","Ngozi","Carlos","Sofia",
    "Liam","Emma","Noah","Ava","Ethan","Isabella","Mason","Mia","Lucas","Amelia",
    "Rahul","Ananya","Chen","Ling","Youssef","Aisha","Diego","Valentina","Kwame","Amara"
]
LAST_NAMES = [
    "Smith","Johnson","Williams","Brown","Jones","Garcia","Miller","Davis","Rodriguez","Martinez",
    "Hernandez","Lopez","Gonzalez","Wilson","Anderson","Thomas","Taylor","Moore","Jackson","Martin",
    "Patel","Shah","Khan","Ahmed","Chen","Wang","Kim","Nguyen","Okafor","Adeyemi",
    "Silva","Rossi","Müller","Dubois","Kowalski","Novak","Ivanov","Tanaka","Suzuki","Park"
]

DEPARTMENTS = [
    ("Strategy & Operations", "Advisory"),
    ("Technology Consulting", "Advisory"),
    ("Human Capital", "Advisory"),
    ("Financial Advisory", "Advisory"),
    ("Risk & Compliance", "Support"),
    ("Client Services", "Support"),
]

ROLES = {
    # role: (level_weight, monthly_planned_hours, internal_hourly_cost, client_bill_rate, billable_ratio_range)
    "Analyst":         (0.30, 160, 45,  150, (0.55, 0.75)),
    "Consultant":      (0.30, 160, 65,  250, (0.60, 0.85)),
    "Senior Consultant":(0.18, 165, 85,  325, (0.60, 0.85)),
    "Manager":         (0.12, 170, 110, 400, (0.50, 0.75)),
    "Senior Manager":  (0.06, 170, 140, 475, (0.45, 0.70)),
    "Partner":         (0.04, 150, 200, 650, (0.30, 0.55)),
}
ROLE_NAMES = list(ROLES.keys())
ROLE_WEIGHTS = [ROLES[r][0] for r in ROLE_NAMES]

EMPLOYMENT_TYPES = ["Full-Time", "Full-Time", "Full-Time", "Part-Time", "Contract"]

# messy-text variants used to inject inconsistent casing/spacing later
def messy_variant(s):
    variants = [s, s.upper(), s.lower(), f" {s}", f"{s} ", s.replace(" ", "  ")]
    return random.choice(variants)

# ----------------------------------------------------------------------
# DIM: DEPARTMENTS
# ----------------------------------------------------------------------
dim_departments = pd.DataFrame({
    "department_id": range(1, len(DEPARTMENTS) + 1),
    "department_name": [d[0] for d in DEPARTMENTS],
    "division": [d[1] for d in DEPARTMENTS],
})

# ----------------------------------------------------------------------
# DIM: EMPLOYEES
# ----------------------------------------------------------------------
emp_rows = []
for emp_id in range(1, N_EMPLOYEES + 1):
    first = random.choice(FIRST_NAMES)
    last = random.choice(LAST_NAMES)
    dept_id = random.randint(1, len(DEPARTMENTS))
    role = np.random.choice(ROLE_NAMES, p=ROLE_WEIGHTS)
    emp_type = random.choice(EMPLOYMENT_TYPES)

    # hire_date: most hired before the window starts (tenured staff),
    # remainder hired progressively through the window (growth + backfill)
    if random.random() < 0.55:
        hire_date = START_DATE - timedelta(days=random.randint(30, 365 * 6))
    else:
        offset_days = random.randint(0, (END_DATE - START_DATE).days)
        hire_date = START_DATE + timedelta(days=offset_days)

    # ~18% attrition: termination sometime after hire (and after window start)
    terminated = random.random() < 0.18
    term_date = pd.NaT
    status = "Active"
    if terminated:
        earliest_term = max(hire_date, START_DATE) + timedelta(days=random.randint(60, 700))
        if earliest_term < END_DATE:
            term_date = earliest_term
            status = "Inactive"

    manager_id = random.randint(1, N_EMPLOYEES) if role not in ("Partner",) else np.nan
    if manager_id == emp_id:
        manager_id = np.nan

    base_role_cost = ROLES[role][2]
    hourly_rate = round(base_role_cost * np.random.normal(1.0, 0.08), 2)

    emp_rows.append({
        "employee_id": emp_id,
        "first_name": messy_variant(first) if random.random() < 0.05 else first,
        "last_name": messy_variant(last) if random.random() < 0.05 else last,
        "department_id": dept_id,
        "role_title": role,
        "employment_type": messy_variant(emp_type) if random.random() < 0.08 else emp_type,
        "hire_date": hire_date.date(),
        "termination_date": term_date.date() if pd.notna(term_date) else pd.NaT,
        "manager_id": manager_id,
        "status": status,
        "hourly_cost_rate": hourly_rate,
    })

dim_employees = pd.DataFrame(emp_rows)

# a few duplicate employee rows (data entry duplication for cleaning practice)
dup_emp = dim_employees.sample(3, random_state=SEED)
dim_employees = pd.concat([dim_employees, dup_emp], ignore_index=True)

# ----------------------------------------------------------------------
# FACT: MONTHLY PRODUCTIVITY
# ----------------------------------------------------------------------
# lookup for role -> planned hours / billing / ratio, using the *first* (non-dup) record
emp_lookup = dim_employees.drop_duplicates(subset="employee_id").set_index("employee_id")

# anomaly window: burnout / project-crunch cluster in Technology Consulting, Aug-Sep 2024
ANOMALY_DEPT = "Technology Consulting"
ANOMALY_MONTHS = [datetime(2024, 8, 1), datetime(2024, 9, 1)]

fact_rows = []
fact_id = 1

for emp_id, emp in emp_lookup.iterrows():
    role = emp["role_title"]
    planned_base, cost_rate, bill_rate, ratio_range = (
        ROLES[role][1], emp["hourly_cost_rate"], ROLES[role][3], ROLES[role][4]
    )
    dept_id = emp["department_id"]
    dept_name = dim_departments.loc[dim_departments.department_id == dept_id, "department_name"].values[0]
    hire = pd.to_datetime(emp["hire_date"])
    term = pd.to_datetime(emp["termination_date"]) if pd.notna(emp["termination_date"]) else None

    for month in MONTHS:
        if month < hire.replace(day=1):
            continue
        if term is not None and month > term.replace(day=1):
            continue

        month_idx = (month.year - START_DATE.year) * 12 + (month.month - START_DATE.month)
        year_progress = month_idx / (len(MONTHS) - 1)  # 0 -> 1 across the window

        # --- planned hours (varies slightly by employment type) ---
        emp_type_clean = str(emp["employment_type"]).strip().lower()
        if "part" in emp_type_clean:
            planned_hours = round(planned_base * 0.5 + np.random.normal(0, 3), 1)
        elif "contract" in emp_type_clean:
            planned_hours = round(planned_base * 0.9 + np.random.normal(0, 4), 1)
        else:
            planned_hours = round(planned_base + np.random.normal(0, 3), 1)

        # --- seasonal pattern: year-end crunch (Nov-Dec) raises overtime + billable push ---
        seasonal_boost = 1.0
        if month.month in (11, 12):
            seasonal_boost = 1.35

        # --- upward trend: overtime hours climb gradually 2023 -> 2025 ---
        trend_factor = 1.0 + (year_progress * 0.9)  # up to ~+90% by end of window

        overtime_base = np.random.gamma(shape=2.0, scale=4.0)  # right-skewed
        overtime_hours = round(overtime_base * trend_factor * seasonal_boost, 1)

        # --- anomaly cluster: Technology Consulting Aug-Sep 2024 burnout spike ---
        is_anomaly = (dept_name == ANOMALY_DEPT) and (month in ANOMALY_MONTHS)
        if is_anomaly:
            overtime_hours = round(overtime_hours + np.random.uniform(25, 45), 1)

        pto_hours = max(0, round(np.random.normal(8 if month.month not in (7, 12) else 16, 5), 1))

        absence_days = np.random.poisson(0.6)
        if is_anomaly:
            absence_days += np.random.poisson(2.5)

        actual_hours = round(max(planned_hours - pto_hours * 8 / 21 + overtime_hours, 0), 1)

        billable_ratio = np.random.uniform(*ratio_range)
        if is_anomaly:
            billable_ratio = max(0.2, billable_ratio - 0.15)  # engagement dips, less billable focus
        billable_hours = round(actual_hours * billable_ratio, 1)

        utilization_rate = round(billable_hours / planned_hours, 3) if planned_hours > 0 else np.nan

        revenue_generated = round(billable_hours * bill_rate * np.random.normal(1.0, 0.05), 2)
        overtime_premium = overtime_hours * cost_rate * 1.5
        total_cost = round(actual_hours * cost_rate + overtime_premium, 2)

        deliverables_assigned = np.random.randint(3, 12)
        deliverables_completed = min(
            deliverables_assigned,
            np.random.binomial(deliverables_assigned, 0.85 if not is_anomaly else 0.6)
        )

        engagement_score = np.clip(np.random.normal(7.2 - year_progress * 0.4, 1.1), 1, 10)
        if is_anomaly:
            engagement_score = np.clip(engagement_score - np.random.uniform(1.5, 3.0), 1, 10)
        if month.month in (12, 1):
            engagement_score = np.clip(engagement_score - 0.4, 1, 10)
        engagement_score = round(engagement_score, 1)

        fact_rows.append({
            "fact_id": fact_id,
            "employee_id": emp_id,
            "department_id": dept_id,
            "period_date": month.date(),
            "planned_hours": planned_hours,
            "actual_hours": actual_hours,
            "overtime_hours": overtime_hours,
            "pto_hours": pto_hours,
            "billable_hours": billable_hours,
            "utilization_rate": utilization_rate,
            "deliverables_assigned": deliverables_assigned,
            "deliverables_completed": deliverables_completed,
            "absence_days": absence_days,
            "revenue_generated": revenue_generated,
            "total_cost": total_cost,
            "engagement_score": engagement_score,
        })
        fact_id += 1

fact_productivity = pd.DataFrame(fact_rows)

# ----------------------------------------------------------------------
# Trim/pad to exactly TARGET_FACT_ROWS (keep realistic distribution)
# ----------------------------------------------------------------------
if len(fact_productivity) > TARGET_FACT_ROWS:
    fact_productivity = fact_productivity.sample(TARGET_FACT_ROWS, random_state=SEED)
elif len(fact_productivity) < TARGET_FACT_ROWS:
    extra = fact_productivity.sample(TARGET_FACT_ROWS - len(fact_productivity),
                                      replace=True, random_state=SEED)
    fact_productivity = pd.concat([fact_productivity, extra], ignore_index=True)

fact_productivity = fact_productivity.sort_values(["employee_id", "period_date"]).reset_index(drop=True)
fact_productivity["fact_id"] = range(1, len(fact_productivity) + 1)

# ----------------------------------------------------------------------
# REALISTIC MESSINESS on fact table: missing values + duplicate rows
# ----------------------------------------------------------------------
messy_cols = ["engagement_score", "pto_hours", "absence_days", "revenue_generated", "utilization_rate"]
n_rows = len(fact_productivity)
for col in messy_cols:
    n_missing = int(n_rows * np.random.uniform(0.03, 0.05))
    missing_idx = np.random.choice(fact_productivity.index, size=n_missing, replace=False)
    fact_productivity.loc[missing_idx, col] = np.nan

# duplicate rows (exact dupes, common in raw exports)
dup_rows = fact_productivity.sample(12, random_state=SEED)
fact_productivity = pd.concat([fact_productivity, dup_rows], ignore_index=True)
fact_productivity["fact_id"] = range(1, len(fact_productivity) + 1)

# ----------------------------------------------------------------------
# EXPORT
# ----------------------------------------------------------------------
dim_departments.to_csv("dim_departments.csv", index=False)
dim_employees.to_csv("dim_employees.csv", index=False)
fact_productivity.to_csv("fact_productivity_monthly.csv", index=False)

print("dim_departments:", dim_departments.shape)
print("dim_employees:", dim_employees.shape)
print("fact_productivity_monthly:", fact_productivity.shape)
print("\nSample fact rows:")
print(fact_productivity.head(5).to_string())
print("\nMissing value counts (fact table):")
print(fact_productivity.isna().sum())
