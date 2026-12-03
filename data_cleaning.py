"""Data cleaning module (FR-20 to FR-25, Section 8).

Cleaning always works on a copy; the original DataFrame/file is never modified.
Order of operations (chosen so averages are never skewed by duplicates):
  standardise text -> coerce numerics -> flag invalid -> remove duplicates
  -> drop rows without key -> (optional) drop rows with missing text
  -> fill numeric -> fill text -> fix integer types
"""
import numpy as np
import pandas as pd

NUM_STRATEGIES = ("mean", "median", "zero")
TEXT_STRATEGIES = ("unknown", "drop")


def missing_report(df):
    """Return the number of missing values per column (FR-20)."""
    return df.isna().sum()


def standardise_text(df, text_cols, upper_cols=()):
    """Strip spaces and fix case in text columns; blanks become NaN."""
    out = df.copy()
    for col in text_cols:
        if col not in out.columns:
            continue
        s = out[col].astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
        s = s.replace("", pd.NA)
        s = s.str.upper() if col in upper_cols else s.str.title()
        out[col] = s.astype(object).where(s.notna(), np.nan)
    return out


def coerce_numeric(df, numeric_cols):
    """Convert columns with pd.to_numeric(errors='coerce'); report newly-missing counts."""
    out = df.copy()
    bad = {}
    for col in numeric_cols:
        if col not in out.columns:
            continue
        was_missing = out[col].isna()
        out[col] = pd.to_numeric(out[col], errors="coerce")
        newly_missing = int((out[col].isna() & ~was_missing).sum())
        if newly_missing:
            bad[col] = newly_missing
    return out, bad


def parse_dates(df, date_cols):
    """Convert date columns to datetime; unparseable values become NaT."""
    out = df.copy()
    bad = {}
    for col in date_cols:
        if col not in out.columns:
            continue
        was_missing = out[col].isna()
        out[col] = pd.to_datetime(out[col], errors="coerce")
        newly_missing = int((out[col].isna() & ~was_missing).sum())
        if newly_missing:
            bad[col] = newly_missing
    return out, bad


def flag_invalid(df, ranges):
    """Flag out-of-range values (e.g. marks > 100, negative quantity) and treat as missing."""
    out = df.copy()
    flagged = {}
    for col, (low, high) in ranges.items():
        if col not in out.columns:
            continue
        bad = pd.Series(False, index=out.index)
        if low is not None:
            bad |= out[col] < low
        if high is not None:
            bad |= out[col] > high
        if bad.any():
            flagged[col] = int(bad.sum())
            out.loc[bad, col] = np.nan
    return out, flagged


def remove_duplicates(df, key):
    """Drop exact duplicates, then duplicate keys (keep first).

    Returns (clean_df, exact_removed, key_removed, conflicts) where conflicts
    lists every row whose key appears more than once with different values.
    """
    exact_mask = df.duplicated(keep="first")
    exact_removed = int(exact_mask.sum())
    out = df[~exact_mask]
    key_removed = 0
    conflicts = pd.DataFrame()
    if key in out.columns:
        has_key = out[key].notna()
        conflicts = out[out.duplicated(subset=key, keep=False) & has_key].copy()
        key_mask = out.duplicated(subset=key, keep="first") & has_key
        key_removed = int(key_mask.sum())
        out = out[~key_mask]
    return out.reset_index(drop=True), exact_removed, key_removed, conflicts


def fill_numeric(df, numeric_cols, strategy="median", skip=()):
    """Fill missing numeric values with column mean, median or zero (FR-22)."""
    if strategy not in NUM_STRATEGIES:
        raise ValueError(f"num_strategy must be one of {NUM_STRATEGIES}")
    out = df.copy()
    filled = {}
    for col in numeric_cols:
        if col not in out.columns or col in skip:
            continue
        n_missing = int(out[col].isna().sum())
        if not n_missing:
            continue
        if strategy == "mean":
            value = out[col].mean()
        elif strategy == "median":
            value = out[col].median()
        else:
            value = 0.0
        if pd.isna(value):          # whole column empty -> fall back to zero
            value = 0.0
        out[col] = out[col].fillna(value)
        filled[col] = n_missing
    return out, filled


def fill_text(df, text_cols, strategy="unknown"):
    """Fill missing text with 'Unknown' or drop the row (FR-23).

    Returns (df, cells_filled, rows_dropped).
    """
    if strategy not in TEXT_STRATEGIES:
        raise ValueError(f"text_strategy must be one of {TEXT_STRATEGIES}")
    cols = [c for c in text_cols if c in df.columns]
    out = df.copy()
    if strategy == "drop":
        before = len(out)
        out = out.dropna(subset=cols).reset_index(drop=True)
        return out, 0, before - len(out)
    filled = int(out[cols].isna().sum().sum())
    for col in cols:
        out[col] = out[col].fillna("Unknown")
    return out, filled, 0


def clean_data(df, schema, num_strategy="median", text_strategy="unknown"):
    """Run the full cleaning pipeline; return (clean_df, summary_dict)."""
    if num_strategy not in NUM_STRATEGIES:
        raise ValueError(f"num_strategy must be one of {NUM_STRATEGIES}")
    if text_strategy not in TEXT_STRATEGIES:
        raise ValueError(f"text_strategy must be one of {TEXT_STRATEGIES}")
    summary = {
        "dataset": schema["name"], "rows_before": 0, "rows_after": 0,
        "missing_before": {}, "non_numeric": {}, "bad_dates": {}, "invalid": {},
        "exact_duplicates": 0, "key_duplicates": 0, "rows_no_key": 0,
        "numeric_filled": {}, "text_filled": 0, "text_rows_dropped": 0,
        "num_strategy": num_strategy, "text_strategy": text_strategy,
        "conflicts": pd.DataFrame(),
    }
    if df is None or df.empty:
        return pd.DataFrame(), summary

    summary["rows_before"] = len(df)
    raw_missing = missing_report(df)
    summary["missing_before"] = {c: int(n) for c, n in raw_missing.items() if n}

    work = standardise_text(df, schema["text"], schema["upper"])
    work, summary["non_numeric"] = coerce_numeric(work, schema["numeric"])
    work, summary["bad_dates"] = parse_dates(work, schema["dates"])
    work, summary["invalid"] = flag_invalid(work, schema["ranges"])

    key = schema["key"]
    work, exact, by_key, conflicts = remove_duplicates(work, key)
    summary.update(exact_duplicates=exact, key_duplicates=by_key, conflicts=conflicts)

    no_key = work[key].isna()
    summary["rows_no_key"] = int(no_key.sum())
    work = work[~no_key].reset_index(drop=True)

    if text_strategy == "drop":
        work, _, dropped = fill_text(work, schema["text"], "drop")
        summary["text_rows_dropped"] = dropped
    work, summary["numeric_filled"] = fill_numeric(
        work, schema["numeric"], num_strategy, skip=(key,))
    if text_strategy == "unknown":
        work, summary["text_filled"], _ = fill_text(work, schema["text"], "unknown")

    for col in schema["integers"]:
        if col in work.columns and len(work) and work[col].notna().all():
            work[col] = work[col].round().astype("int64")

    summary["rows_after"] = len(work)
    return work, summary


def format_cleaning_summary(summary):
    """Format the cleaning summary block (FR-24)."""
    missing = ", ".join(f"{c}={n}" for c, n in summary["missing_before"].items()) or "none"
    lines = [
        f"------------- CLEANING SUMMARY ({summary['dataset']}) -------------",
        f"Rows before cleaning    : {summary['rows_before']}",
        f"Duplicate rows removed  : {summary['exact_duplicates'] + summary['key_duplicates']}"
        f"  (exact={summary['exact_duplicates']}, by id={summary['key_duplicates']})",
        f"Missing values (before) : {missing}",
    ]
    if summary["non_numeric"]:
        lines.append(f"Non-numeric -> missing  : {summary['non_numeric']}")
    if summary["invalid"]:
        lines.append(f"Invalid values flagged  : {summary['invalid']}")
    n_num = sum(summary["numeric_filled"].values())
    lines += [
        f"Missing numeric filled  : {n_num} (strategy: {summary['num_strategy']})",
        f"Missing text filled     : {summary['text_filled']} ('Unknown')",
    ]
    if summary["text_rows_dropped"]:
        lines.append(f"Rows dropped (text)     : {summary['text_rows_dropped']}")
    if summary["rows_no_key"]:
        lines.append(f"Rows dropped (no id)    : {summary['rows_no_key']}")
    lines += [f"Rows after cleaning     : {summary['rows_after']}", "-" * 56]
    return "\n".join(lines)
