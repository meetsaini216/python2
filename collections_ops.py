"""Python collections processing module (FR-10 to FR-15).

list of dict -> records | tuple -> constants | set -> unique values / set maths
dict -> frequency counters and look-ups | sorted() + lambda -> ordering
"""
from config import (ATTENDANCE_THRESHOLD, GRADE_BOUNDARIES, GRADE_REMARKS,
                    SUBJECTS)


def build_records(df):
    """Store each row as a dictionary and all rows in a list (FR-10)."""
    if df is None or df.empty:
        return []
    return df.to_dict("records")


def add_totals(records, subjects=SUBJECTS):
    """Return new records with a 'total' key, using a list comprehension and tuples."""
    return [{**rec, "total": sum(rec[s] for s in subjects)} for rec in records]


def grade_for(percentage, boundaries=GRADE_BOUNDARIES):
    """Look up a grade in the tuple of (low, high, grade) boundaries with tuple unpacking."""
    for low, high, grade in boundaries:
        if low <= percentage < high:
            return grade
    return boundaries[-1][2] if percentage >= boundaries[-1][0] else boundaries[0][2]


def remark_for(grade):
    """Map a grade to its remark using a dictionary."""
    return GRADE_REMARKS.get(grade, "Unknown")


def unique_values(records, key):
    """Return the set of unique values of a key (FR-12)."""
    return {rec[key] for rec in records}


def count_frequency(items):
    """Count occurrences of every item using a dictionary (FR-13)."""
    counts = {}
    for item in items:
        counts[item] = counts.get(item, 0) + 1
    return counts


def set_operations(records, department="CSE", threshold=ATTENDANCE_THRESHOLD):
    """Intersection, union and differences of two student-id sets (FR-14)."""
    in_dept = {r["student_id"] for r in records if r["department"] == department}
    high_att = {r["student_id"] for r in records if r["attendance_pct"] > threshold}
    return {
        "dept_ids": sorted(in_dept),
        "attendance_ids": sorted(high_att),
        "intersection": sorted(in_dept & high_att),
        "union": sorted(in_dept | high_att),
        "dept_only": sorted(in_dept - high_att),
        "attendance_only": sorted(high_att - in_dept),
    }


def sort_records(records, key="total", descending=True):
    """Sort a list of dictionaries by a chosen key (FR-15); ties broken by name."""
    by_name = sorted(records, key=lambda r: r.get("name", ""))          # tie-break: name A-Z
    return sorted(by_name, key=lambda r: r[key], reverse=descending)   # stable sort


def collections_demo_text(records, department="CSE"):
    """Return a printable demonstration of every collection type."""
    if not records:
        return "No data available for collections processing."
    records = add_totals(records) if "total" not in records[0] else records
    depts = unique_values(records, "department")
    cities = unique_values(records, "city")
    dept_count = count_frequency([r["department"] for r in records])
    sets = set_operations(records, department)
    ranked = sort_records(records, "total", True)
    top3 = [(r["name"], r["total"]) for r in ranked[:3]]      # slicing + comprehension
    lines = [
        f"Subjects (tuple)        : {SUBJECTS}",
        f"Grade boundaries (tuple): {GRADE_BOUNDARIES[:3]} ...",
        f"Total records (list)    : {len(records)}; first record (dict): {records[0]}",
        f"Unique departments (set): {sorted(depts)}",
        f"Unique cities (set)     : {sorted(cities)}",
        f"Department counts (dict): {dict(sorted(dept_count.items()))}",
        f"{department} AND attendance>{ATTENDANCE_THRESHOLD:.0f} (intersection): {sets['intersection']}",
        f"{department} OR  attendance>{ATTENDANCE_THRESHOLD:.0f} (union)       : {sets['union']}",
        f"{department} but NOT attendance>{ATTENDANCE_THRESHOLD:.0f} (difference): {sets['dept_only']}",
        f"Top 3 by total (sorted + lambda): {top3}",
        f"Grade of 90 / 35 / 34 via tuples: {grade_for(90)} / {grade_for(35)} / {grade_for(34)}",
    ]
    return "\n".join(lines)
