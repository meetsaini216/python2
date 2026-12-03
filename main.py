"""Entry point: runs the LOAD -> CLEAN -> PROCESS -> ANALYSE -> REPORT pipeline.

Usage
    python main.py                 interactive menu
    python main.py --run-all       run everything once and export reports
    python main.py --run-all --num-strategy mean --text-strategy drop --no-export
"""
import argparse
from pathlib import Path

from collections_ops import build_records, collections_demo_text
from config import (DATA_DIR, DEPARTMENT_COLUMNS, OUTPUT_DIR, SALES_SCHEMA,
                    STUDENT_SCHEMA, required_columns)
from data_cleaning import (TEXT_STRATEGIES, NUM_STRATEGIES, clean_data,
                           format_cleaning_summary, missing_report)
from data_loader import build_dataframe_from_records, dataset_overview, load_csv
from numpy_analysis import numpy_summary, to_marks_array
from pandas_analysis import (SALES_AGG, STUDENT_AGG, add_revenue, assign_grades,
                             crosstab_table, describe_filter, filter_result_text,
                             filter_sales, filter_students, fmt_table,
                             frequency_table, group_summary, grade_distribution,
                             merge_departments, most_least_frequent,
                             overview_text, rank_students, revenue_pivot,
                             sort_data, tidy_columns, top_bottom,
                             total_marks_series)
import pandas as pd
from reports import (data_quality_report, export_table, export_text,
                     sales_report, student_report)

LINE = "=" * 66
NO_DATA = "No data available."


def banner(title):
    """Section banner."""
    return f"\n{LINE}\n{title}\n{LINE}"


# ------------------------------------------------------------------- pipeline
def prepare(student_path, sales_path, dept_path, num_strategy="median", text_strategy="unknown"):
    """LOAD + CLEAN: return a context dict holding raw and cleaned data and summaries."""
    raw_students = load_csv(student_path, required_columns(STUDENT_SCHEMA))
    raw_sales = load_csv(sales_path, required_columns(SALES_SCHEMA))
    departments = load_csv(dept_path, DEPARTMENT_COLUMNS)
    if departments is not None:
        departments["department"] = departments["department"].str.strip().str.upper()

    students, s_sum = clean_data(raw_students, STUDENT_SCHEMA, num_strategy, text_strategy)
    sales, b_sum = clean_data(raw_sales, SALES_SCHEMA, num_strategy, text_strategy)
    students = merge_departments(assign_grades(students), departments)
    sales = add_revenue(sales) if not sales.empty else sales
    return {"raw_students": raw_students, "raw_sales": raw_sales, "departments": departments,
            "students": students, "sales": sales,
            "student_summary": s_sum, "sales_summary": b_sum}


# ------------------------------------------------------------------- sections
def section_loading(ctx):
    """FR-01..04: dataset overviews and DataFrame-from-records demo."""
    demo = build_dataframe_from_records([
        {"student_id": 1, "name": "Demo A", "maths": 50}, {"student_id": 2, "name": "Demo B", "maths": 60}])
    return "\n".join([
        banner("1. DATA LOADING"),
        dataset_overview(ctx["raw_students"], "Students (raw)"), "",
        dataset_overview(ctx["raw_sales"], "Sales (raw)"), "",
        dataset_overview(ctx["departments"], "Departments"),
        "\nDataFrame built from a list of dictionaries (FR-02):", fmt_table(demo, index=False)])


def section_cleaning(ctx):
    """FR-20..25: missing report and cleaning summaries."""
    parts = [banner("2. DATA CLEANING")]
    for key, label in (("raw_students", "Students"), ("raw_sales", "Sales")):
        raw = ctx[key]
        if raw is not None:
            miss = missing_report(raw)
            parts.append(f"Missing values per column - {label} (before cleaning):\n{miss[miss > 0].to_string() or 'none'}")
    parts += [format_cleaning_summary(ctx["student_summary"]), format_cleaning_summary(ctx["sales_summary"])]
    return "\n".join(parts)


def section_collections(ctx):
    """FR-10..15: list/tuple/set/dict processing."""
    return banner("3. PYTHON COLLECTIONS") + "\n" + collections_demo_text(build_records(ctx["students"]))


def section_numpy(ctx):
    """FR-70..77: NumPy analysis of the marks array."""
    df = ctx["students"]
    body = NO_DATA if df.empty else numpy_summary(to_marks_array(df))
    return banner("4. NUMPY ANALYSIS") + "\n" + body


def section_pandas(ctx):
    """FR-80..85: Series, derived columns, overview, rename/reorder/drop, merge."""
    df = ctx["students"]
    if df.empty:
        return banner("5. PANDAS SERIES & DATAFRAMES") + "\n" + NO_DATA
    series = total_marks_series(df).sort_values(ascending=False)
    tidy = tidy_columns(df, rename_map={"attendance_pct": "attendance_%"},
                        order=["student_id", "name", "department", "hod", "building", "total",
                               "percentage", "grade", "result", "remark", "attendance_%"])
    return "\n".join([
        banner("5. PANDAS SERIES & DATAFRAMES"),
        "Series of total marks indexed by name (top 5):", series.head(5).to_string(), "",
        overview_text(df[["maths", "science", "english", "attendance_pct", "total", "percentage"]], "Students"),
        "\nDerived columns, renamed/reordered, merged with department info (first 5):",
        fmt_table(tidy.head(5), index=False)])


def section_filtering(ctx):
    """FR-30..34: single, multiple, membership and sales filters."""
    st, sa = ctx["students"], ctx["sales"]
    if st.empty:
        return banner("6. FILTERING") + "\n" + NO_DATA
    cols = ["student_id", "name", "department", "attendance_pct"]
    cases = [
        ({"maths__gt": 80}, "and", st, ["student_id", "name", "maths"]),
        ({"department": "CSE", "attendance_pct__gte": 75}, "and", st, cols),
        ({"department": "ECE", "maths__gt": 80}, "or", st, ["student_id", "name", "department", "maths"]),
        ({"department__in": ["CSE", "ECE"]}, "and", st, cols),
        ({"maths__gt": 100}, "and", st, None),
    ]
    parts = [banner("6. FILTERING")]
    for conditions, mode, frame, columns in cases:
        result = filter_students(frame, mode, **conditions)
        parts.append(filter_result_text(result, describe_filter(mode, conditions), columns) + "\n")
    if not sa.empty:
        conditions = {"region": "North", "revenue__gte": 100000}
        result = filter_sales(sa, "and", **conditions)
        parts.append(filter_result_text(result.head(5), describe_filter("and", conditions)
                                        + f"  (showing 5 of {len(result)})",
                                        ["order_id", "product", "region", "revenue"]))
    return "\n".join(parts)


def section_sorting(ctx, n=5):
    """FR-40..43: single/multi-column sorting, top/bottom N and rank."""
    df = ctx["students"]
    if df.empty:
        return banner("7. SORTING") + "\n" + NO_DATA
    cols = ["name", "department", "total", "percentage"]
    top, bottom = top_bottom(df, "total", n)
    multi = sort_data(df, ["department", "total"], [True, False])
    ranked = rank_students(df, "total")
    return "\n".join([
        banner("7. SORTING"),
        "Sorted by total (descending), top 5:", fmt_table(sort_data(df, "total", False)[cols].head(5), index=False),
        f"\nTop {n} by total:", fmt_table(top[cols], index=False),
        f"\nBottom {n} by total:", fmt_table(bottom[cols], index=False),
        "\nDepartment ascending, then total descending (first 8):", fmt_table(multi[cols].head(8), index=False),
        "\nRank column (first 5):", fmt_table(ranked[["rank", "name", "total"]].head(5), index=False)])


def section_grouping(ctx):
    """FR-50..55: group/aggregate students and sales, pivot table."""
    st, sa = ctx["students"], ctx["sales"]
    parts = [banner("8. GROUPING & AGGREGATION")]
    if st.empty:
        parts.append(NO_DATA)
    else:
        parts += ["By department:", fmt_table(group_summary(st, "department", STUDENT_AGG)),
                  "\nBy gender:", fmt_table(group_summary(st, "gender", STUDENT_AGG)),
                  "\nBy city:", fmt_table(group_summary(st, "city", STUDENT_AGG)),
                  "\nBy department and gender:", fmt_table(group_summary(st, ["department", "gender"], STUDENT_AGG))]
    if not sa.empty:
        parts += ["\nSales by region:", fmt_table(group_summary(sa, "region", SALES_AGG)),
                  "\nSales by category and product:", fmt_table(group_summary(sa, ["category", "product"], SALES_AGG)),
                  "\nPivot - revenue by region (rows) and category (columns):", fmt_table(revenue_pivot(sa))]
    return "\n".join(parts)


def section_frequency(ctx):
    """FR-60..64: frequency tables, cross-tab, grade bands, mode."""
    st = ctx["students"]
    if st.empty:
        return banner("9. FREQUENCY ANALYSIS") + "\n" + NO_DATA
    dist = grade_distribution(st)
    most, least = most_least_frequent(st["department"])
    parts = [banner("9. FREQUENCY & CATEGORICAL ANALYSIS")]
    for col in ("department", "gender", "city"):
        parts += [f"Frequency of {col}:", fmt_table(frequency_table(st[col])), ""]
    parts += ["Cross-tab department vs gender:", fmt_table(crosstab_table(st, "department", "gender")),
              "\nGrade distribution (pd.cut):", fmt_table(dist),
              f"Most common grade: {dist['count'].idxmax()}",
              f"Most / least frequent department: {most} / {least}"]
    return "\n".join(parts)


def run_reports(ctx, export=True, output_dir=OUTPUT_DIR, report_date=None):
    """Generate the three reports; optionally export TXT and CSV tables (FR-90..95)."""
    texts = {
        "student_performance_report": student_report(ctx["students"], report_date),
        "business_sales_report": sales_report(ctx["sales"], report_date),
        "data_quality_report": data_quality_report([ctx["student_summary"], ctx["sales_summary"]], report_date),
    }
    if export:
        output_dir = Path(output_dir)
        for name, text in texts.items():
            export_text(text, output_dir / f"{name}.txt")
        if not ctx["students"].empty:
            export_table(group_summary(ctx["students"], "department", STUDENT_AGG), output_dir / "department_summary.csv")
            export_table(grade_distribution(ctx["students"]), output_dir / "grade_distribution.csv")
        if not ctx["sales"].empty:
            export_table(revenue_pivot(ctx["sales"]), output_dir / "revenue_pivot.csv")
    return texts


def run_all(ctx, export=True, output_dir=OUTPUT_DIR, report_date=None):
    """Run every section and the reports; return the full text output."""
    sections = [section_loading(ctx), section_cleaning(ctx), section_collections(ctx), section_numpy(ctx),
                section_pandas(ctx), section_filtering(ctx), section_sorting(ctx), section_grouping(ctx),
                section_frequency(ctx)]
    reports = run_reports(ctx, export, output_dir, report_date)
    return "\n".join(sections + [banner("10. REPORTS")] + list(reports.values()))


# ------------------------------------------------------------------------ menu
MENU = """
==================== STUDENT DATA PROCESSING SYSTEM ====================
 1 Load data & overview        6 Filtering
 2 Cleaning summary            7 Sorting (choose N)
 3 Python collections          8 Grouping & pivot
 4 NumPy analysis              9 Frequency analysis
 5 Pandas Series/DataFrames   10 Generate & export reports
 11 Run everything             0 Exit
"""


def ask_int(prompt, default):
    """Ask for an integer; fall back to the default on bad input."""
    try:
        text = input(prompt).strip()
        return int(text) if text else default
    except (ValueError, EOFError):
        print(f"Invalid number - using {default}.")
        return default


def interactive_menu(ctx, export, output_dir):
    """Simple console menu over the sections."""
    actions = {"1": section_loading, "2": section_cleaning, "3": section_collections, "4": section_numpy,
               "5": section_pandas, "6": section_filtering, "8": section_grouping, "9": section_frequency}
    while True:
        print(MENU)
        try:
            choice = input("Select an option: ").strip()
        except EOFError:
            break
        if choice == "0":
            break
        if choice in actions:
            print(actions[choice](ctx))
        elif choice == "7":
            print(section_sorting(ctx, ask_int("N for top/bottom records [5]: ", 5)))
        elif choice == "10":
            print("\n\n".join(run_reports(ctx, export, output_dir).values()))
        elif choice == "11":
            print(run_all(ctx, export, output_dir))
        else:
            print("Unknown option, please try again.")


def parse_args(argv=None):
    """Command-line options."""
    p = argparse.ArgumentParser(description="Student Data Processing & Reporting System")
    p.add_argument("--students", default=str(DATA_DIR / "students.csv"))
    p.add_argument("--sales", default=str(DATA_DIR / "sales.csv"))
    p.add_argument("--departments", default=str(DATA_DIR / "departments.csv"))
    p.add_argument("--output-dir", default=str(OUTPUT_DIR))
    p.add_argument("--num-strategy", choices=NUM_STRATEGIES, default="median")
    p.add_argument("--text-strategy", choices=TEXT_STRATEGIES, default="unknown")
    p.add_argument("--run-all", action="store_true", help="run every section once and exit")
    p.add_argument("--no-export", action="store_true", help="do not write files to output/")
    return p.parse_args(argv)


def main(argv=None):
    """Orchestrate the pipeline."""
    args = parse_args(argv)
    ctx = prepare(args.students, args.sales, args.departments, args.num_strategy, args.text_strategy)
    export = not args.no_export
    if args.run_all:
        print(run_all(ctx, export, args.output_dir))
        if export:
            print(f"\nReports exported to {args.output_dir}")
    else:
        interactive_menu(ctx, export, args.output_dir)


if __name__ == "__main__":
    main()
