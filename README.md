# Student Data Processing & Reporting System

Console application built with **Python 3.8+, NumPy and Pandas** that loads student and sales
datasets, cleans them, analyses them with collections / NumPy / Pandas, and produces three reports.

## Setup
```
pip install numpy pandas
python generate_sample_data.py     # (re)creates the CSV files in data/
```
Developed and tested with pandas 3.0 / NumPy 2.5; works with pandas 1.5+ (state your versions if you change them).

## How to run
```
python main.py                     # interactive menu
python main.py --run-all           # run everything once, export reports to output/
python main.py --run-all --num-strategy mean --text-strategy drop --no-export
python tests/run_tests.py          # 32 test cases -> tests/test_log.md
```
Options: `--students --sales --departments --output-dir --num-strategy {mean,median,zero} --text-strategy {unknown,drop}`

## Project structure
| File | Purpose |
|------|---------|
| `main.py` | Entry point: pipeline, menu, section runners |
| `config.py` | Paths, pass mark (35), attendance threshold (75), tuples, schemas |
| `data_loader.py` | `load_csv`, DataFrame-from-records, overview (FR-01..04) |
| `data_cleaning.py` | Duplicates, missing values, invalid values, summary (FR-20..25) |
| `collections_ops.py` | list / tuple / set / dict processing (FR-10..15) |
| `numpy_analysis.py` | Vectorised statistics, masking, where, argsort, clip (FR-70..77) |
| `pandas_analysis.py` | Filter, sort, group, pivot, crosstab, grades, merge (FR-30..86) |
| `reports.py` | Student, Sales and Data Quality reports + export (FR-90..95) |
| `generate_sample_data.py` | Creates clean, dirty and edge-case datasets |
| `tests/run_tests.py`, `tests/test_log.md` | Test runner and completed test log |
| `data/`, `output/` | Input CSVs and exported reports |

## Features
- Loading with clear messages for missing / empty files and missing columns
- Cleaning on a copy (originals untouched): exact + by-ID duplicates, text standardisation,
  invalid values (marks outside 0-100, negative quantity) treated as missing,
  configurable fill strategy (mean / median / zero) and text strategy (Unknown / drop row)
- Collections, NumPy and Pandas modules matching every FR in the requirements
- Reports with title, date, aligned 2-decimal tables and plain-language insights; optional TXT/CSV export

## Business rules and notes
- Pass = every subject >= 35. Attendance concern = below 75%. Both configurable in `config.py`.
- Grade bands use `pd.cut(..., right=False)`: 35 -> E, 34 -> F, 90 -> A+ (matches TC-18).
- Standard deviation / variance are population values (NumPy default, ddof=0).
- The sample outputs in the requirements document use illustrative numbers that do not add up
  (e.g. 6+5+4 departments = 15, not 18); this implementation computes everything from the data.
