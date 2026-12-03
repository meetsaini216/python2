"""Executes the client's test cases (TC-01..TC-20) plus extra edge cases and writes tests/test_log.md.

Run from the project root:   python tests/run_tests.py
"""
import contextlib
import hashlib
import io
import sys
import tempfile
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import numpy as np
import pandas as pd

import main as app
from collections_ops import count_frequency, unique_values
from config import DATA_DIR, STUDENT_SCHEMA
from data_cleaning import clean_data, flag_invalid
from data_loader import load_csv
from numpy_analysis import apply_curve, failing_scores, numpy_statistics
from pandas_analysis import (STUDENT_AGG, assign_grades, filter_result_text,
                             filter_students, frequency_table, group_summary,
                             sort_data)
from reports import student_report

RESULTS = []


def run(tc, module, inp, expected, func, notes=""):
    """Run one test; func returns (actual_text, passed_bool). Exceptions count as failures."""
    try:
        actual, ok = func()
    except Exception as exc:  # noqa: BLE001 - a test must never crash the runner
        actual, ok, notes = f"EXCEPTION {type(exc).__name__}: {exc}", False, notes or "unhandled exception"
    RESULTS.append((tc, date.today().isoformat(), f"{module}: {inp}", expected, actual,
                    "Pass" if ok else "FAIL", notes))


def captured(func, *args, **kwargs):
    """Call func and return (return_value, printed_text)."""
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        value = func(*args, **kwargs)
    return value, buf.getvalue()


CTX = app.prepare(DATA_DIR / "students.csv", DATA_DIR / "sales.csv", DATA_DIR / "departments.csv")
ST, SA = CTX["students"], CTX["sales"]
tmp = Path(tempfile.mkdtemp())


# ------------------------------------------------------------ TC-01 .. TC-03
def tc01():
    df = load_csv(DATA_DIR / "students.csv")
    return str(df.shape), df is not None and df.shape == (20, 9)


def tc02():
    value, out = captured(load_csv, tmp / "nope.csv")
    return out.strip()[:40], value is None and "File not found" in out


def tc03():
    value, out = captured(load_csv, DATA_DIR / "edge" / "empty.csv")
    return out.strip()[:40], value is None and "File is empty" in out


run("TC-01", "Loading", "valid students.csv", "DataFrame loaded; shape displayed", tc01)
run("TC-02", "Loading", "wrong path", "Error message, no crash", tc02)
run("TC-03", "Loading", "empty file", '"File is empty" message', tc03)

# ------------------------------------------------------------ TC-04 .. TC-06
raw = pd.read_csv(DATA_DIR / "students.csv")
cleaned, summ = clean_data(raw, STUDENT_SCHEMA, "median", "unknown")
run("TC-04", "Cleaning", "20 rows with 2 exact duplicates", "18 rows remain",
    lambda: (f"{len(cleaned)} rows, {summ['exact_duplicates']} duplicates removed", len(cleaned) == 18))


def tc05():
    expected = raw.drop_duplicates()["maths"].median()
    got = cleaned.loc[cleaned.student_id == 104, "maths"].iloc[0]
    nan_left = int(cleaned[["maths", "science", "english", "attendance_pct"]].isna().sum().sum())
    return f"NaN left={nan_left}; maths filled={got} (median={expected})", nan_left == 0 and got == expected


def tc06():
    out, flagged = flag_invalid(pd.DataFrame({"maths": [105.0, 80.0]}), {"maths": (0, 100)})
    return f"flagged={flagged}; value now {out['maths'].iloc[0]}", \
        flagged == {"maths": 1} and np.isnan(out["maths"].iloc[0])


run("TC-05", "Cleaning", "3 missing marks, strategy=median", "No NaN remain; filled with column median", tc05)
run("TC-06", "Cleaning", "mark = 105", "Flagged invalid, treated as missing", tc06)

# ------------------------------------------------------------ TC-07 .. TC-08
recs = [{"department": d} for d in ["CSE", "ECE", "CSE", "MECH", "ECE", "CSE"]]
run("TC-07", "Collections", "departments list with repeats", "Set contains unique values only",
    lambda: (str(sorted(unique_values(recs, "department"))),
             unique_values(recs, "department") == {"CSE", "ECE", "MECH"}))
freq = count_frequency([r["department"] for r in recs])
run("TC-08", "Collections", "frequency of departments", "Dictionary counts equal manual counts",
    lambda: (str(freq), freq == {"CSE": 3, "ECE": 2, "MECH": 1}))

# ------------------------------------------------------------ TC-09 .. TC-10
res9 = filter_students(ST, maths__gt=80)
run("TC-09", "Filtering", "maths > 80", "Only rows with maths above 80",
    lambda: (f"{len(res9)} rows, min maths={res9['maths'].min()}",
             len(res9) > 0 and (res9["maths"] > 80).all()))
txt10 = filter_result_text(filter_students(ST, maths__gt=100), "maths > 100")
run("TC-10", "Filtering", "condition matches nothing", '"No matching records"',
    lambda: (txt10.splitlines()[-1], "No matching records" in txt10))

# ------------------------------------------------------------ TC-11 .. TC-13
s11 = sort_data(ST, "total", False)
run("TC-11", "Sorting", "total descending", "First row has highest total",
    lambda: (f"first total={s11['total'].iloc[0]}, max={ST['total'].max()}",
             s11["total"].iloc[0] == ST["total"].max()))


def tc12():
    s = sort_data(ST, ["department", "total"], [True, False])
    ok = s["department"].is_monotonic_increasing and all(
        g["total"].is_monotonic_decreasing for _, g in s.groupby("department"))
    return "departments A-Z, totals high-low inside each", ok


run("TC-12", "Sorting", "multi-column sort", "Correct order within each department", tc12)
g13 = group_summary(ST, "department", STUDENT_AGG)
run("TC-13", "Grouping", "group by department", "Counts add up to total rows",
    lambda: (f"{g13['students'].sum()} of {len(ST)}", g13["students"].sum() == len(ST)))

# ------------------------------------------------------------ TC-14 .. TC-18
ft = frequency_table(ST["department"])
run("TC-14", "Frequency", "value_counts(normalize=True)", "Percentages sum to 100%",
    lambda: (f"sum={ft['percent'].sum():.2f}", abs(ft["percent"].sum() - 100) < 0.05))
m15 = np.array([[80, 70, 60], [90, 85, 75]])
run("TC-15", "NumPy", "[[80,70,60],[90,85,75]]", "Row sums 210 and 250; column means 85, 77.5, 67.5",
    lambda: (f"{m15.sum(axis=1).tolist()} / {m15.mean(axis=0).tolist()}",
             m15.sum(axis=1).tolist() == [210, 250] and m15.mean(axis=0).tolist() == [85.0, 77.5, 67.5]))
m16 = np.array([[80, 20], [34, 90], [35, 60]])
run("TC-16", "NumPy", "boolean mask marks < 35", "Returns only failing scores",
    lambda: (str(failing_scores(m16, 35).tolist()), failing_scores(m16, 35).tolist() == [20, 34]))
c17 = apply_curve(np.array([[98, 50, 100]]), 5)
run("TC-17", "NumPy", "np.clip(marks + 5, 0, 100)", "No value exceeds 100",
    lambda: (str(c17.tolist()), c17.max() <= 100))


def tc18():
    frame = pd.DataFrame({"student_id": [1, 2, 3], "maths": [90, 35, 34], "science": [90, 35, 34],
                          "english": [90, 35, 34], "attendance_pct": [90, 90, 90]})
    grades = assign_grades(frame)["grade"].tolist()
    return str(grades), grades == ["A+", "E", "F"]


run("TC-18", "Pandas", "grade via pd.cut", "90 -> A+, 35 -> E, 34 -> F", tc18)

# ------------------------------------------------------------ TC-19 .. TC-20
r19 = student_report(pd.DataFrame())
run("TC-19", "Reporting", "empty DataFrame", '"No data available" message',
    lambda: (r19.splitlines()[-1], "No data available" in r19))


def tc20():
    out_dir = tmp / "out"
    text, _ = captured(app.run_all, CTX, True, out_dir, "2026-11-28")
    files = sorted(p.name for p in out_dir.glob("*.txt"))
    ok = (len(files) == 3 and "STUDENT PERFORMANCE REPORT" in text
          and "BUSINESS SALES REPORT" in text and "DATA QUALITY REPORT" in text)
    return f"3 reports generated: {files}", ok


run("TC-20", "Reporting", "full run", "All three reports generated without errors", tc20)

# ------------------------------------------------------------ extra edge cases
dirty = load_csv(DATA_DIR / "students_dirty.csv")
d_clean, d_sum = clean_data(dirty, STUDENT_SCHEMA)
num_cols = ["maths", "science", "english", "attendance_pct"]
run("TC-21", "Cleaning", "dirty dataset (invalid, text-in-number, case/spaces)",
    "No NaN left; invalid values flagged; no unhandled error",
    lambda: (f"rows {d_sum['rows_before']}->{d_sum['rows_after']}, invalid={d_sum['invalid']}, "
             f"non_numeric={d_sum['non_numeric']}",
             int(d_clean[num_cols].isna().sum().sum()) == 0 and d_sum["invalid"] != {}
             and d_sum["non_numeric"] != {}))
run("TC-22", "Cleaning", "same student_id with different values (205)", "First kept; conflict listed",
    lambda: (f"id duplicates removed={d_sum['key_duplicates']}, conflict rows={len(d_sum['conflicts'])}",
             d_sum["key_duplicates"] >= 1 and len(d_sum["conflicts"]) >= 2
             and d_clean.loc[d_clean.student_id == 205, "maths"].iloc[0] == 85))
run("TC-23", "Cleaning", "text ' asha  rao ' / 'cse' / 'f'", "Standardised to 'Asha Rao' / 'CSE' / 'F'",
    lambda: (str(d_clean.iloc[0][["name", "department", "gender", "city"]].tolist()),
             d_clean.iloc[0]["name"] == "Asha Rao" and d_clean.iloc[0]["department"] == "CSE"
             and d_clean.iloc[0]["gender"] == "F"))


def tc24():
    one = load_csv(DATA_DIR / "edge" / "single_row.csv")
    c, _ = clean_data(one, STUDENT_SCHEMA)
    c = assign_grades(c)
    stats = numpy_statistics(c[["maths", "science", "english"]].to_numpy())
    rep = student_report(c, "2026-11-28")
    return f"std={stats['std']:.2f}; report ok", len(c) == 1 and "Total students analysed : 1" in rep


def tc25():
    c, s = clean_data(load_csv(DATA_DIR / "edge" / "identical_rows.csv"), STUDENT_SCHEMA)
    return f"{s['rows_before']} rows -> {len(c)}", len(c) == 1


def tc26():
    c, s = clean_data(None, STUDENT_SCHEMA)
    return f"rows={len(c)}", c.empty and s["rows_after"] == 0


run("TC-24", "Edge", "single-row dataset", "No division/statistics error", tc24)
run("TC-25", "Edge", "all-identical rows", "Duplicate removal leaves one row", tc25)
run("TC-26", "Edge", "None / empty DataFrame to clean_data", "Empty result, no crash", tc26)
run("TC-27", "Cleaning", "sales: negative/missing quantity, missing region, 2 duplicates",
    "Quantity flagged; region='Unknown'; 120 rows",
    lambda: (f"rows={len(SA)}, invalid={CTX['sales_summary']['invalid']}, "
             f"Unknown regions={(SA['region'] == 'Unknown').sum()}",
             len(SA) == 120 and CTX["sales_summary"]["invalid"] == {"quantity": 1}
             and (SA["region"] == "Unknown").sum() == 1))
run("TC-28", "Pandas", "revenue = quantity x unit_price", "Derived column equals manual calculation",
    lambda: ("all rows match", bool(np.allclose(SA["revenue"], SA["quantity"] * SA["unit_price"]))))


def tc29():
    path = DATA_DIR / "students.csv"
    before = hashlib.md5(path.read_bytes()).hexdigest()
    app.prepare(path, DATA_DIR / "sales.csv", DATA_DIR / "departments.csv")
    return "md5 unchanged", before == hashlib.md5(path.read_bytes()).hexdigest()


def tc30():
    a, _ = captured(app.run_all, CTX, False, tmp, "2026-11-28")
    b, _ = captured(app.run_all, CTX, False, tmp, "2026-11-28")
    return "two runs identical", a == b


def tc31():
    c, _ = clean_data(raw, STUDENT_SCHEMA, "zero", "drop")
    val = c.loc[c.student_id == 104, "maths"].iloc[0]
    return f"rows={len(c)}, maths(104)={val}", len(c) == 17 and val == 0


def tc32():
    ctx, printed = captured(app.prepare, tmp / "a.csv", tmp / "b.csv", tmp / "c.csv")
    text, _ = captured(app.run_all, ctx, False, tmp, "2026-11-28")
    return "pipeline finished with no data", "No data available" in text and "File not found" in printed


run("TC-29", "Cleaning", "original CSV after cleaning", "Original file is never modified", tc29)
run("TC-30", "Reproducibility", "same input twice", "Same output (NFR-06)", tc30)
run("TC-31", "Cleaning", "strategy zero + drop rows with missing text",
    "Zero fill; row with missing city dropped (17 rows)", tc31)
run("TC-32", "Reliability", "all input files missing", "No crash; 'No data available' in reports", tc32)

# ------------------------------------------------------------ write the log
failed = [r for r in RESULTS if r[5] == "FAIL"]
lines = ["# Test Log", "",
         f"Run date: {date.today().isoformat()}  |  Total: {len(RESULTS)}  |  "
         f"Passed: {len(RESULTS) - len(failed)}  |  Failed: {len(failed)}", "",
         "| TC | Date | Input used | Expected | Actual | Pass/Fail | Notes / Bug fixed |",
         "|----|------|------------|----------|--------|-----------|-------------------|"]
for tc, d, inp, exp, act, status, notes in RESULTS:
    clean_cell = lambda t: str(t).replace("|", "/").replace("\n", " ")
    lines.append(f"| {tc} | {d} | {clean_cell(inp)} | {clean_cell(exp)} | {clean_cell(act)} | "
                 f"{status} | {clean_cell(notes)} |")
(ROOT / "tests" / "test_log.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(f"{r[0]}  {r[5]:<4} {r[4][:90]}" for r in RESULTS))
print(f"\n{len(RESULTS) - len(failed)}/{len(RESULTS)} passed. Log written to tests/test_log.md")
sys.exit(1 if failed else 0)
