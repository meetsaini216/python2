"""Central configuration: paths, business rules and fixed constants (tuples).

All values the client calls "configurable" (pass mark, attendance threshold)
live here so they can be changed in one place.
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = BASE_DIR / "output"

# --- Fixed, unchangeable data -> tuples (FR-11) -----------------------------
SUBJECTS = ("maths", "science", "english")

# (lower bound inclusive, upper bound exclusive, grade)
GRADE_BOUNDARIES = (
    (0, 35, "F"),
    (35, 50, "E"),
    (50, 60, "D"),
    (60, 70, "C"),
    (70, 80, "B"),
    (80, 90, "A"),
    (90, 100, "A+"),
)
GRADE_BINS = [low for low, _, _ in GRADE_BOUNDARIES] + [100.01]  # 100 must land in A+
GRADE_LABELS = [grade for _, _, grade in GRADE_BOUNDARIES]

# --- Business rules (configurable) -------------------------------------------
PASS_MARK = 35.0              # per subject
ATTENDANCE_THRESHOLD = 75.0   # percent
MAX_MARK = 100.0

# --- Grade -> remark mapping (dictionary) ------------------------------------
GRADE_REMARKS = {
    "A+": "Outstanding", "A": "Excellent", "B": "Very Good",
    "C": "Good", "D": "Satisfactory", "E": "Needs Improvement", "F": "Fail",
}

# --- Dataset schemas (Section 6 of the requirements) -------------------------
STUDENT_SCHEMA = {
    "name": "students",
    "key": "student_id",
    "numeric": ("student_id", "maths", "science", "english", "attendance_pct"),
    "text": ("name", "department", "gender", "city"),
    "upper": ("department", "gender"),
    "dates": (),
    "ranges": {
        "maths": (0, 100), "science": (0, 100), "english": (0, 100),
        "attendance_pct": (0, 100),
    },
    "integers": ("student_id",),
}

SALES_SCHEMA = {
    "name": "sales",
    "key": "order_id",
    "numeric": ("order_id", "quantity", "unit_price"),
    "text": ("product", "category", "region"),
    "upper": (),
    "dates": ("order_date",),
    "ranges": {"quantity": (0, None), "unit_price": (0, None)},
    "integers": ("order_id", "quantity"),
}

DEPARTMENT_COLUMNS = ("department", "hod", "building")


def required_columns(schema):
    """Return every column a dataset must contain, from its schema."""
    return list(schema["numeric"]) + list(schema["text"]) + list(schema["dates"])
