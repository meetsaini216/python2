"""Reporting module (FR-90 to FR-95): three text reports plus CSV/TXT export."""
from datetime import date
from pathlib import Path

import pandas as pd

from config import ATTENDANCE_THRESHOLD
from pandas_analysis import (assign_grades, fmt_table, grade_distribution,
                             monthly_sales, tidy_columns)

LINE = "=" * 66


def _header(title, report_date=None):
    """Title + date banner shared by all reports (FR-93)."""
    stamp = report_date or date.today().isoformat()
    return f"{LINE}\n{title:^66}\n{('(' + stamp + ')'):^66}\n{LINE}"


def _money(value):
    """Format a number as 12,345.67."""
    return f"{value:,.2f}"


# ---------------------------------------------------------------- student report
def student_report(df, report_date=None):
    """Student Performance Report (FR-90, FR-94)."""
    head = _header("STUDENT PERFORMANCE REPORT", report_date)
    if df is None or df.empty:
        return f"{head}\nNo data available."
    if "percentage" not in df.columns:
        df = assign_grades(df)
    n = len(df)
    ordered = df.sort_values(["percentage", "name"], ascending=[False, True])
    best, worst = ordered.iloc[0], ordered.iloc[-1]
    passed = int((df["result"] == "Pass").sum())
    failed = n - passed

    best_rows = df.loc[df.groupby("department")["percentage"].idxmax()].set_index("department")
    dept = df.groupby("department").agg(students=("student_id", "count"),
                                        avg_pct=("percentage", "mean")).round(2)
    dept["top_scorer"] = best_rows["name"]
    dept = dept.sort_values("avg_pct", ascending=False)

    cols = ["student_id", "name", "department", "percentage", "grade"]
    top5 = tidy_columns(ordered, order=cols).head(5)
    bottom5 = tidy_columns(ordered.iloc[::-1], order=cols).head(5)

    low = df[df["attendance_pct"] < ATTENDANCE_THRESHOLD].sort_values("attendance_pct")
    if low.empty:
        concerns = "No students below the attendance threshold."
    else:
        concerns = fmt_table(low[["name", "attendance_pct", "city"]], index=False)

    insights = [f"{dept.index[0]} has the highest department average ({dept['avg_pct'].iloc[0]:.2f}%)."]
    insights.append(f"{failed / n * 100:.1f}% of students failed at least one subject.")
    ok = df[df["attendance_pct"] >= ATTENDANCE_THRESHOLD]
    if len(low) and len(ok):
        gap = ok["percentage"].mean() - low["percentage"].mean()
        word = "lower" if gap >= 0 else "higher"
        insights.append(f"Students with attendance below {ATTENDANCE_THRESHOLD:.0f}% average "
                        f"{abs(gap):.2f} percentage points {word} in marks.")

    dist = grade_distribution(df)
    modal = dist["count"].idxmax()
    parts = [
        head,
        f"Total students analysed : {n}",
        f"Overall average         : {df['percentage'].mean():.2f}%",
        f"Highest / Lowest        : {best['percentage']:.2f}% ({best['name']}) / "
        f"{worst['percentage']:.2f}% ({worst['name']})",
        f"Pass / Fail             : {passed} / {failed}",
        "\n--- DEPARTMENT SUMMARY ---", fmt_table(dept),
        "\n--- TOP 5 STUDENTS ---", fmt_table(top5, index=False),
        "\n--- BOTTOM 5 STUDENTS ---", fmt_table(bottom5, index=False),
        "\n--- GRADE DISTRIBUTION ---", fmt_table(dist),
        f"Most common grade: {modal}",
        f"\n--- ATTENDANCE CONCERNS (< {ATTENDANCE_THRESHOLD:.0f}%) ---", concerns,
        "\n--- INSIGHTS ---", *[f"* {line}" for line in insights], LINE,
    ]
    return "\n".join(parts)


# ----------------------------------------------------------------- sales report
def sales_report(df, report_date=None):
    """Business Sales Report (FR-91, FR-94)."""
    head = _header("BUSINESS SALES REPORT", report_date)
    if df is None or df.empty:
        return f"{head}\nNo data available."
    total = df["revenue"].sum()
    by_region = df.groupby("region")["revenue"].sum().sort_values(ascending=False)
    by_cat = df.groupby("category")["revenue"].sum().sort_values(ascending=False)
    by_prod = df.groupby("product")["revenue"].sum().sort_values(ascending=False)
    monthly = monthly_sales(df)

    trend = pd.DataFrame({"revenue": monthly, "change_%": monthly.pct_change() * 100})
    trend.index.name = "month"
    trend_text = fmt_table(trend).replace("NaN", " - ")
    parts = [
        head,
        f"Total orders        : {len(df)}",
        f"Total revenue       : {_money(total)}",
        f"Average order value : {_money(df['revenue'].mean())}",
        "\n--- REVENUE BY REGION ---", fmt_table(by_region.to_frame()),
        "\n--- REVENUE BY CATEGORY ---", fmt_table(by_cat.to_frame()),
        f"\nBest product  : {by_prod.index[0]} ({_money(by_prod.iloc[0])})",
        f"Worst product : {by_prod.index[-1]} ({_money(by_prod.iloc[-1])})",
    ]
    insights = [
        f"{by_region.index[0]} is the top region with {by_region.iloc[0] / total * 100:.2f}% of revenue.",
        f"{by_cat.index[0]} contributes {by_cat.iloc[0] / total * 100:.2f}% of total revenue.",
    ]
    if len(monthly):
        best_month = pd.Period(monthly.idxmax()).strftime("%B %Y")
        parts.append(f"Best month    : {best_month}")
        parts += ["\n--- MONTHLY TREND ---", trend_text]
        insights.append(f"Revenue was highest in {best_month} ({_money(monthly.max())}).")
    parts += ["\n--- INSIGHTS ---", *[f"* {line}" for line in insights], LINE]
    return "\n".join(parts)


# ---------------------------------------------------------- data quality report
def data_quality_report(summaries, report_date=None):
    """Data Quality Report: missing values, duplicates, invalid values, fixes (FR-92)."""
    parts = [_header("DATA QUALITY REPORT", report_date)]
    usable = [s for s in summaries if s and s.get("rows_before")]
    if not usable:
        return parts[0] + "\nNo data available."
    for s in usable:
        missing = s["missing_before"] or {"none": 0}
        parts += [
            f"\n### Dataset: {s['dataset']}",
            f"Rows before / after     : {s['rows_before']} / {s['rows_after']}",
            "Missing values (before) : " + ", ".join(f"{c}={n}" for c, n in missing.items()),
            f"Non-numeric text found  : {s['non_numeric'] or 'none'}",
            f"Invalid values flagged  : {s['invalid'] or 'none'}",
            f"Exact duplicate rows    : {s['exact_duplicates']}",
            f"Duplicate ids removed   : {s['key_duplicates']}",
            "Fixes applied:",
            f"  - numeric filled ({s['num_strategy']}): {s['numeric_filled'] or 'none'}",
            f"  - text filled 'Unknown' : {s['text_filled']}  (rows dropped: {s['text_rows_dropped']})",
            "  - text standardised (strip + case)",
        ]
        conflicts = s["conflicts"]
        if conflicts is not None and not conflicts.empty:
            parts += ["Duplicate-ID conflicts (first occurrence kept):", fmt_table(conflicts, index=False)]
    parts.append(LINE)
    return "\n".join(parts)


# ----------------------------------------------------------------------- export
def export_text(text, path):
    """Write a report to a .txt file (FR-95); returns True on success."""
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text + "\n", encoding="utf-8")
        return True
    except OSError as exc:
        print(f"Could not write {path}: {exc}")
        return False


def export_table(df, path):
    """Write a report table to CSV (FR-95); returns True on success."""
    try:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(path)
        return True
    except OSError as exc:
        print(f"Could not write {path}: {exc}")
        return False
