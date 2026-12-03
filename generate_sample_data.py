"""Create the sample datasets (clean + dirty versions) used for development and testing (D2).

Run:  python generate_sample_data.py
Output goes to data/ and data/edge/.  Fully deterministic (fixed seed).
"""
from datetime import date, timedelta

import numpy as np
import pandas as pd

from config import DATA_DIR

NAN = np.nan
COLS = ["student_id", "name", "department", "gender", "maths", "science", "english",
        "attendance_pct", "city"]

# 18 unique students: CSE 7, ECE 6, MECH 5. Planted issues: maths missing x1 (104),
# english missing x2 (102, 112), city missing x1 (114).
STUDENTS = [
    (101, "Asha Rao", "CSE", "F", 92, 88, 79, 95.0, "Pune"),
    (102, "Ravi Kumar", "ECE", "M", 67, 72, NAN, 81.5, "Delhi"),
    (103, "Meena Iyer", "CSE", "F", 45, 52, 58, 60.0, "Chennai"),
    (104, "Sameer Khan", "MECH", "M", NAN, 66, 70, 74.0, "Delhi"),
    (105, "Priya Sharma", "ECE", "F", 78, 81, 74, 90.0, "Mumbai"),
    (106, "Rahul Gupta", "MECH", "M", 32, 48, 55, 68.0, "Delhi"),
    (107, "Kiran Das", "CSE", "M", 88, 91, 85, 88.0, "Kolkata"),
    (109, "Arjun Mehta", "ECE", "M", 71, 65, 69, 79.0, "Ahmedabad"),
    (110, "Neha Singh", "CSE", "F", 85, 87, 85, 79.5, "Lucknow"),
    (111, "Karan Malhotra", "MECH", "M", 60, 58, 63, 72.0, "Chandigarh"),
    (112, "Rohit Verma", "CSE", "M", 74, 70, NAN, 83.0, "Jaipur"),
    (113, "Sneha Pillai", "ECE", "F", 82, 79, 88, 92.0, "Kochi"),
    (114, "Anjali Nair", "CSE", "F", 69, 75, 72, 85.0, NAN),
    (115, "Pooja Reddy", "MECH", "F", 55, 28, 61, 77.0, "Hyderabad"),
    (116, "Vikram Joshi", "CSE", "M", 91, 84, 89, 96.0, "Pune"),
    (117, "Farhan Ali", "ECE", "M", 34, 59, 62, 70.0, "Bhopal"),
    (118, "Divya Menon", "ECE", "F", 76, 80, 77, 88.5, "Chennai"),
    (119, "Amit Patel", "MECH", "M", 66, 71, 30, 81.0, "Surat"),
]

DIRTY_STUDENTS = [
    (201, " asha  rao ", "cse", "f", 92, 88, 79, 95.0, "pune"),
    (202, "Ravi Kumar", "ECE", "M", 105, 72, 79, 81.5, "Delhi"),          # mark > 100
    (203, "Meena Iyer", "cse", "F", 45, 52, 58, 160.0, "Chennai"),         # attendance > 100
    (204, "Sameer Khan", "MECH", "M", "abc", 66, 70, 74.0, "delhi"),       # text in numeric col
    (201, "Asha Rao", "CSE", "F", 92, 88, 79, 95.0, "Pune"),               # duplicate after cleaning
    (205, "Neha Singh", "CSE", "F", 85, 87, 85, 79.5, "Lucknow"),
    (206, "Karan Malhotra", "mech", "M", -10, 58, 63, 72.0, "Chandigarh"), # negative mark
    (205, "Neha Singh", "CSE", "F", 60, 87, 85, 79.5, "Lucknow"),          # same id, different values
    (207, None, "ECE", "F", 70, 70, 70, 80.0, "Kochi"),                    # missing name
    (208, "Farhan Ali", "ECE", "M", 34, 59, NAN, 70.0, NAN),
]

DEPARTMENTS = pd.DataFrame({
    "department": ["CSE", "ECE", "MECH"],
    "hod": ["Dr. Anita Deshmukh", "Dr. Rajesh Menon", "Dr. Suresh Patil"],
    "building": ["Block A", "Block B", "Block C"],
})

CATALOG = [  # product, category, unit price, quantity range
    ("Laptop", "Electronics", 45000.0, (1, 4)), ("Smartphone", "Electronics", 22000.0, (1, 5)),
    ("Tablet", "Electronics", 18000.0, (1, 5)), ("Monitor", "Electronics", 12000.0, (1, 5)),
    ("Office Chair", "Furniture", 7500.0, (1, 6)), ("Desk", "Furniture", 11000.0, (1, 4)),
    ("Bookshelf", "Furniture", 6500.0, (1, 4)), ("Notebook", "Stationery", 120.0, (5, 60)),
    ("Pen Set", "Stationery", 250.0, (5, 50)), ("Stapler", "Stationery", 180.0, (2, 30)),
]
REGIONS = ["North", "South", "East", "West"]


def make_sales(n=120, seed=42):
    """Generate n deterministic sales orders (Jan-Jun 2026)."""
    rng = np.random.RandomState(seed)
    rows = []
    for i in range(n):
        product, category, price, (lo, hi) = CATALOG[rng.randint(len(CATALOG))]
        rows.append({
            "order_id": 5001 + i, "product": product, "category": category,
            "region": REGIONS[rng.randint(len(REGIONS))],
            "quantity": int(rng.randint(lo, hi + 1)), "unit_price": price,
            "order_date": (date(2026, 1, 1) + timedelta(days=int(rng.randint(0, 181)))).isoformat(),
        })
    return pd.DataFrame(rows)


def main():
    """Write every dataset to disk."""
    DATA_DIR.mkdir(exist_ok=True)
    (DATA_DIR / "edge").mkdir(exist_ok=True)

    clean = pd.DataFrame(STUDENTS, columns=COLS)
    clean.to_csv(DATA_DIR / "students_clean_source.csv", index=False)

    # students.csv = the client's sample: 18 rows + 2 exact duplicates (101, 107) = 20 rows
    with_dups = clean.copy()
    dup_101 = clean[clean.student_id == 101]
    dup_107 = clean[clean.student_id == 107]
    with_dups = pd.concat([with_dups.iloc[:4], dup_101, with_dups.iloc[4:], dup_107], ignore_index=True)
    with_dups.to_csv(DATA_DIR / "students.csv", index=False)

    # fully clean baseline: fill the planted gaps
    baseline = clean.copy()
    baseline.loc[baseline.student_id == 104, "maths"] = 62
    baseline.loc[baseline.student_id == 102, "english"] = 70
    baseline.loc[baseline.student_id == 112, "english"] = 73
    baseline.loc[baseline.student_id == 114, "city"] = "Kochi"
    baseline.to_csv(DATA_DIR / "students_clean.csv", index=False)
    (DATA_DIR / "students_clean_source.csv").unlink()

    pd.DataFrame(DIRTY_STUDENTS, columns=COLS).to_csv(DATA_DIR / "students_dirty.csv", index=False)
    DEPARTMENTS.to_csv(DATA_DIR / "departments.csv", index=False)

    sales = make_sales()
    sales.to_csv(DATA_DIR / "sales_clean.csv", index=False)
    dirty = sales.copy()
    dirty.loc[9, "quantity"] = NAN          # missing number
    dirty.loc[24, "region"] = NAN           # missing text
    dirty.loc[39, "quantity"] = -3          # invalid quantity
    dirty = pd.concat([dirty, sales.iloc[[4]], sales.iloc[[59]]], ignore_index=True)  # 2 exact dups
    dirty.to_csv(DATA_DIR / "sales.csv", index=False)

    # edge-case files
    (DATA_DIR / "edge" / "empty.csv").write_text("")
    clean.iloc[[0]].to_csv(DATA_DIR / "edge" / "single_row.csv", index=False)
    pd.concat([clean.iloc[[0]]] * 5).to_csv(DATA_DIR / "edge" / "identical_rows.csv", index=False)
    print("Sample data written to", DATA_DIR)


if __name__ == "__main__":
    main()
