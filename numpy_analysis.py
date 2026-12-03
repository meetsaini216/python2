"""NumPy numerical processing module (FR-70 to FR-77). All operations are vectorised."""
import numpy as np

from config import MAX_MARK, PASS_MARK, SUBJECTS


def to_marks_array(df, subjects=SUBJECTS):
    """Convert the marks columns to a float NumPy array (FR-70)."""
    return df[list(subjects)].to_numpy(dtype=float)


def validate_marks_array(marks):
    """Raise ValueError unless marks is a non-empty 2-D array (shape validation)."""
    marks = np.asarray(marks, dtype=float)
    if marks.ndim != 2 or marks.size == 0:
        raise ValueError(f"Expected a non-empty 2-D array, got shape {marks.shape}")
    return marks


def numpy_statistics(array):
    """Mean, median, std (population), variance, min, max and 25/50/75 percentiles (FR-71)."""
    arr = np.asarray(array, dtype=float).ravel()
    if arr.size == 0:
        return {}
    p25, p50, p75 = np.percentile(arr, [25, 50, 75])
    return {
        "mean": float(arr.mean()), "median": float(np.median(arr)),
        "std": float(arr.std()), "variance": float(arr.var()),
        "min": float(arr.min()), "max": float(arr.max()),
        "p25": float(p25), "p50": float(p50), "p75": float(p75),
    }


def row_totals_and_averages(marks):
    """Row-wise totals/averages (axis=1) and subject-wise averages (axis=0) (FR-72)."""
    marks = validate_marks_array(marks)
    return marks.sum(axis=1), marks.mean(axis=1), marks.mean(axis=0)


def failing_scores(marks, pass_mark=PASS_MARK):
    """Boolean mask returning only the failing scores (FR-73)."""
    marks = np.asarray(marks, dtype=float)
    return marks[marks < pass_mark]


def normalise_minmax(array):
    """Scale values to 0-1 using min-max; constant arrays give zeros (no divide-by-zero) (FR-74)."""
    arr = np.asarray(array, dtype=float)
    span = arr.max() - arr.min() if arr.size else 0.0
    if span == 0:
        return np.zeros_like(arr)
    return (arr - arr.min()) / span


def pass_fail_labels(marks, pass_mark=PASS_MARK):
    """np.where labelling: a student passes only if every subject >= pass mark (FR-75)."""
    marks = validate_marks_array(marks)
    return np.where(marks.min(axis=1) >= pass_mark, "Pass", "Fail")


def rank_with_argsort(totals):
    """Rank 1 = highest total, using np.argsort (stable, so ties are reproducible) (FR-75)."""
    totals = np.asarray(totals, dtype=float)
    order = np.argsort(-totals, kind="stable")
    ranks = np.empty(len(totals), dtype=int)
    ranks[order] = np.arange(1, len(totals) + 1)
    return ranks


def apply_curve(marks, grace=5.0, upper=MAX_MARK):
    """Add grace marks capped at 100 using np.clip (FR-76)."""
    return np.clip(np.asarray(marks, dtype=float) + grace, 0, upper)


def array_attributes(array):
    """Return shape, dtype, ndim and size (FR-77)."""
    arr = np.asarray(array)
    return {"shape": arr.shape, "dtype": str(arr.dtype), "ndim": arr.ndim, "size": arr.size}


def numpy_summary(marks, subjects=SUBJECTS, pass_mark=PASS_MARK):
    """Return the NumPy analysis block shown in the client's expected output."""
    if marks is None or np.asarray(marks).size == 0:
        return "No data available for NumPy analysis."
    marks = validate_marks_array(marks)
    attrs = array_attributes(marks)
    totals, averages, subject_avg = row_totals_and_averages(marks)
    overall = numpy_statistics(marks)
    status = pass_fail_labels(marks, pass_mark)
    ranks = rank_with_argsort(totals)
    curved = apply_curve(marks, 5)
    fmt = lambda values: " ".join(f"{s}={v:.2f}" for s, v in zip(subjects, values))
    lines = [
        f"Array shape      : {attrs['shape']}  dtype: {attrs['dtype']}  "
        f"ndim: {attrs['ndim']}  size: {attrs['size']}",
        f"Subject averages : {fmt(subject_avg)}",
        f"Std deviation    : {fmt(marks.std(axis=0))}",
        f"Variance (all)   : {overall['variance']:.2f}   Min/Max: {overall['min']:.2f} / {overall['max']:.2f}",
        f"25th/50th/75th pct: {overall['p25']:.1f} / {overall['p50']:.1f} / {overall['p75']:.1f}",
        f"Failing scores (< {pass_mark:.0f}) : {failing_scores(marks, pass_mark).tolist()}",
        f"Students failing at least one subject: {int((status == 'Fail').sum())}",
        f"Pass/Fail labels (first 5): {status[:5].tolist()}",
        f"Normalised totals (first 5): {np.round(normalise_minmax(totals)[:5], 2).tolist()}",
        f"Ranks by total (first 5)   : {ranks[:5].tolist()}",
        f"After +5 curve, max mark   : {curved.max():.2f} (never above 100)",
    ]
    return "\n".join(lines)
