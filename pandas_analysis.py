"""Pandas analysis module: filtering, sorting, grouping, frequency, Series/DataFrame work."""
import io
import operator
from functools import reduce

import numpy as np
import pandas as pd

from config import (ATTENDANCE_THRESHOLD, GRADE_BINS, GRADE_LABELS,
                    GRADE_REMARKS, PASS_MARK, SUBJECTS)

_OPERATORS = {"eq": operator.eq, "ne": operator.ne, "gt": operator.gt,
              "gte": operator.ge, "lt": operator.lt, "lte": operator.le}
_SYMBOLS = {"eq": "==", "ne": "!=", "gt": ">", "gte": ">=", "lt": "<", "lte": "<=", "in": "in"}

STUDENT_AGG = {
    "students": ("student_id", "count"), "avg_total": ("total", "mean"),
    "min_total": ("total", "min"), "max_total": ("total", "max"),
    "avg_pct": ("percentage", "mean"),
}
SALES_AGG = {
    "total_revenue": ("revenue", "sum"), "avg_quantity": ("quantity", "mean"),
    "orders": ("order_id", "count"),
}


def fmt_table(df, index=True):
    """Format a DataFrame as an aligned text table rounded to 2 decimals (FR-93)."""
    return df.to_string(index=index, float_format=lambda v: f"{v:.2f}")


# ----------------------------------------------------------------- Series / DataFrame
def total_marks_series(df):
    """Pandas Series of total marks indexed by student name (FR-80)."""
    return pd.Series(df["total"].to_numpy(), index=df["name"], name="total")


def assign_grades(df, pass_mark=PASS_MARK, subjects=SUBJECTS):
    """Add total, average, percentage, grade, result, remark, attendance_status (FR-81, FR-84)."""
    if df is None or df.empty:
        return pd.DataFrame() if df is None else df.copy()
    out = df.copy()
    marks = out[list(subjects)]
    out["total"] = marks.sum(axis=1)
    out["average"] = marks.mean(axis=1).round(2)
    out["percentage"] = (out["total"] / (100 * len(subjects)) * 100).round(2)
    out["grade"] = pd.cut(out["percentage"], bins=GRADE_BINS, labels=GRADE_LABELS,
                          right=False, include_lowest=True).astype(str)
    out["result"] = np.where(marks.min(axis=1) >= pass_mark, "Pass", "Fail")
    out["remark"] = out["grade"].map(GRADE_REMARKS)                       # map()
    out["attendance_status"] = out["attendance_pct"].apply(               # apply()
        lambda v: "Low" if v < ATTENDANCE_THRESHOLD else "OK")
    return out


def add_revenue(df):
    """Derived column revenue = quantity x unit_price."""
    out = df.copy()
    out["revenue"] = out["quantity"] * out["unit_price"]
    return out


def tidy_columns(df, rename_map=None, order=None, drop=None):
    """Rename, reorder and drop columns where needed (FR-83)."""
    out = df.copy()
    if drop:
        out = out.drop(columns=[c for c in drop if c in out.columns])
    if rename_map:
        out = out.rename(columns=rename_map)
    if order:
        out = out[[c for c in order if c in out.columns]]
    return out


def merge_departments(students, departments):
    """Left-join students with the department table (department, HOD, building) (FR-85)."""
    if students is None or students.empty or departments is None or departments.empty:
        return students
    merged = pd.merge(students, departments, on="department", how="left")
    for col in ("hod", "building"):
        if col in merged.columns:
            merged[col] = merged[col].fillna("Unknown")
    return merged


def monthly_sales(df):
    """Total revenue per month; index is 'YYYY-MM' (FR-86)."""
    valid = df.dropna(subset=["order_date"])
    monthly = valid.groupby(valid["order_date"].dt.to_period("M"))["revenue"].sum()
    monthly.index = monthly.index.strftime("%Y-%m")
    return monthly


def overview_text(df, title="Dataset"):
    """describe(), info(), head() and tail() overview (FR-82)."""
    if df is None or df.empty:
        return f"{title}: no data available."
    buffer = io.StringIO()
    df.info(buf=buffer)
    return (f"--- {title}: describe() ---\n{fmt_table(df.describe())}\n"
            f"--- info() ---\n{buffer.getvalue()}"
            f"--- head(3) ---\n{fmt_table(df.head(3), index=False)}\n"
            f"--- tail(3) ---\n{fmt_table(df.tail(3), index=False)}")


# ----------------------------------------------------------------------- filtering
def _apply_filters(df, mode, conditions):
    """Build boolean masks from column[__op]=value pairs and combine with AND/OR."""
    if mode not in ("and", "or"):
        raise ValueError("mode must be 'and' or 'or'")
    if df is None:
        return pd.DataFrame()
    if df.empty or not conditions:
        return df.copy()
    masks = []
    for key, value in conditions.items():
        col, _, op = key.partition("__")
        op = op or "eq"
        if col not in df.columns:
            raise KeyError(f"Unknown column: {col}")
        if op == "in":
            masks.append(df[col].isin(value))
        elif op in _OPERATORS:
            masks.append(_OPERATORS[op](df[col], value))
        else:
            raise ValueError(f"Unsupported operator: {op}")
    combine = operator.and_ if mode == "and" else operator.or_
    return df[reduce(combine, masks)]


def filter_students(df, mode="and", **conditions):
    """Filter students, e.g. filter_students(df, department='CSE', attendance_pct__gte=75) (FR-30..32)."""
    return _apply_filters(df, mode, conditions)


def filter_sales(df, mode="and", **conditions):
    """Filter sales by region, category or revenue threshold (FR-33)."""
    return _apply_filters(df, mode, conditions)


def describe_filter(mode, conditions):
    """Human-readable description of a filter."""
    parts = []
    for key, value in conditions.items():
        col, _, op = key.partition("__")
        parts.append(f"{col} {_SYMBOLS.get(op or 'eq', op)} {value}")
    return f" {mode.upper()} ".join(parts)


def filter_result_text(result, label, columns=None):
    """Show the filter, number of matches and the table, or 'No matching records' (FR-34)."""
    lines = [f"Filter: {label}", f"Matching records: {len(result)}"]
    if result.empty:
        lines.append("No matching records")
    else:
        lines.append(fmt_table(result[columns] if columns else result, index=False))
    return "\n".join(lines)


# ------------------------------------------------------------------------- sorting
def sort_data(df, columns, ascending=True):
    """Sort by one or more columns, each ascending or descending (FR-40, FR-41)."""
    if df is None or df.empty:
        return df
    return df.sort_values(columns, ascending=ascending, kind="stable").reset_index(drop=True)


def top_bottom(df, column, n=5):
    """Return (top N, bottom N) records by a column (FR-42)."""
    n = max(1, int(n))
    ordered = df.sort_values([column, "name"], ascending=[False, True], kind="stable")
    bottom = df.sort_values([column, "name"], ascending=[True, True], kind="stable")
    return ordered.head(n).reset_index(drop=True), bottom.head(n).reset_index(drop=True)


def rank_students(df, column="total"):
    """Add a 'rank' column (1 = highest; ties share a rank) (FR-43)."""
    out = df.copy()
    out["rank"] = out[column].rank(method="min", ascending=False).astype(int)
    return out.sort_values(["rank", "name"]).reset_index(drop=True)


# ------------------------------------------------------------------------ grouping
def group_summary(df, by, aggregations):
    """groupby().agg() with named aggregations, rounded to 2 decimals (FR-50..54)."""
    if df is None or df.empty:
        return pd.DataFrame()
    return df.groupby(by).agg(**aggregations).round(2)


def revenue_pivot(df):
    """Pivot table of revenue by region (rows) and category (columns) (FR-55)."""
    return pd.pivot_table(df, values="revenue", index="region", columns="category",
                          aggfunc="sum", fill_value=0, margins=True, margins_name="Total")


# ------------------------------------------------------------------------ frequency
def frequency_table(series):
    """Counts and relative frequency (%) of every category (FR-60, FR-61)."""
    counts = series.value_counts()
    percent = (series.value_counts(normalize=True) * 100).round(2)
    table = pd.DataFrame({"count": counts, "percent": percent})
    table.index.name = series.name
    return table


def crosstab_table(df, rows, cols):
    """Cross-tabulation of two categorical columns with totals (FR-62)."""
    return pd.crosstab(df[rows], df[cols], margins=True, margins_name="Total")


def grade_distribution(df):
    """Count and percent of students in each grade band, best grade first (FR-63)."""
    counts = df["grade"].value_counts().reindex(list(reversed(GRADE_LABELS)), fill_value=0)
    total = counts.sum()
    percent = (counts / total * 100).round(2) if total else counts.astype(float)
    table = pd.DataFrame({"count": counts, "percent": percent})
    table.index.name = "grade"
    return table


def most_least_frequent(series):
    """Most and least frequent category; ties resolved alphabetically (FR-64)."""
    counts = series.value_counts().sort_index()
    return counts.idxmax(), counts.idxmin()
