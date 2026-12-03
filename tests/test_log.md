# Test Log

Run date: 2026-11-28  |  Total: 32  |  Passed: 32  |  Failed: 0

| TC | Date | Input used | Expected | Actual | Pass/Fail | Notes / Bug fixed |
|----|------|------------|----------|--------|-----------|-------------------|
| TC-01 | 2026-11-28 | Loading: valid students.csv | DataFrame loaded; shape displayed | (20, 9) | Pass |  |
| TC-02 | 2026-11-28 | Loading: wrong path | Error message, no crash | File not found: /tmp/tmpxvt731ft/nope.cs | Pass |  |
| TC-03 | 2026-11-28 | Loading: empty file | "File is empty" message | File is empty: /home/claude/student_data | Pass |  |
| TC-04 | 2026-11-28 | Cleaning: 20 rows with 2 exact duplicates | 18 rows remain | 18 rows, 2 duplicates removed | Pass |  |
| TC-05 | 2026-11-28 | Cleaning: 3 missing marks, strategy=median | No NaN remain; filled with column median | NaN left=0; maths filled=71.0 (median=71.0) | Pass |  |
| TC-06 | 2026-11-28 | Cleaning: mark = 105 | Flagged invalid, treated as missing | flagged={'maths': 1}; value now nan | Pass |  |
| TC-07 | 2026-11-28 | Collections: departments list with repeats | Set contains unique values only | ['CSE', 'ECE', 'MECH'] | Pass |  |
| TC-08 | 2026-11-28 | Collections: frequency of departments | Dictionary counts equal manual counts | {'CSE': 3, 'ECE': 2, 'MECH': 1} | Pass |  |
| TC-09 | 2026-11-28 | Filtering: maths > 80 | Only rows with maths above 80 | 5 rows, min maths=82.0 | Pass |  |
| TC-10 | 2026-11-28 | Filtering: condition matches nothing | "No matching records" | No matching records | Pass |  |
| TC-11 | 2026-11-28 | Sorting: total descending | First row has highest total | first total=264.0, max=264.0 | Pass |  |
| TC-12 | 2026-11-28 | Sorting: multi-column sort | Correct order within each department | departments A-Z, totals high-low inside each | Pass |  |
| TC-13 | 2026-11-28 | Grouping: group by department | Counts add up to total rows | 18 of 18 | Pass |  |
| TC-14 | 2026-11-28 | Frequency: value_counts(normalize=True) | Percentages sum to 100% | sum=100.00 | Pass |  |
| TC-15 | 2026-11-28 | NumPy: [[80,70,60],[90,85,75]] | Row sums 210 and 250; column means 85, 77.5, 67.5 | [210, 250] / [85.0, 77.5, 67.5] | Pass |  |
| TC-16 | 2026-11-28 | NumPy: boolean mask marks < 35 | Returns only failing scores | [20.0, 34.0] | Pass |  |
| TC-17 | 2026-11-28 | NumPy: np.clip(marks + 5, 0, 100) | No value exceeds 100 | [[100.0, 55.0, 100.0]] | Pass |  |
| TC-18 | 2026-11-28 | Pandas: grade via pd.cut | 90 -> A+, 35 -> E, 34 -> F | ['A+', 'E', 'F'] | Pass |  |
| TC-19 | 2026-11-28 | Reporting: empty DataFrame | "No data available" message | No data available. | Pass |  |
| TC-20 | 2026-11-28 | Reporting: full run | All three reports generated without errors | 3 reports generated: ['business_sales_report.txt', 'data_quality_report.txt', 'student_performance_report.txt'] | Pass |  |
| TC-21 | 2026-11-28 | Cleaning: dirty dataset (invalid, text-in-number, case/spaces) | No NaN left; invalid values flagged; no unhandled error | rows 10->8, invalid={'maths': 2, 'attendance_pct': 1}, non_numeric={'maths': 1} | Pass |  |
| TC-22 | 2026-11-28 | Cleaning: same student_id with different values (205) | First kept; conflict listed | id duplicates removed=1, conflict rows=2 | Pass |  |
| TC-23 | 2026-11-28 | Cleaning: text ' asha  rao ' / 'cse' / 'f' | Standardised to 'Asha Rao' / 'CSE' / 'F' | ['Asha Rao', 'CSE', 'F', 'Pune'] | Pass |  |
| TC-24 | 2026-11-28 | Edge: single-row dataset | No division/statistics error | std=5.44; report ok | Pass |  |
| TC-25 | 2026-11-28 | Edge: all-identical rows | Duplicate removal leaves one row | 5 rows -> 1 | Pass |  |
| TC-26 | 2026-11-28 | Edge: None / empty DataFrame to clean_data | Empty result, no crash | rows=0 | Pass |  |
| TC-27 | 2026-11-28 | Cleaning: sales: negative/missing quantity, missing region, 2 duplicates | Quantity flagged; region='Unknown'; 120 rows | rows=120, invalid={'quantity': 1}, Unknown regions=1 | Pass |  |
| TC-28 | 2026-11-28 | Pandas: revenue = quantity x unit_price | Derived column equals manual calculation | all rows match | Pass |  |
| TC-29 | 2026-11-28 | Cleaning: original CSV after cleaning | Original file is never modified | md5 unchanged | Pass |  |
| TC-30 | 2026-11-28 | Reproducibility: same input twice | Same output (NFR-06) | two runs identical | Pass |  |
| TC-31 | 2026-11-28 | Cleaning: strategy zero + drop rows with missing text | Zero fill; row with missing city dropped (17 rows) | rows=17, maths(104)=0.0 | Pass |  |
| TC-32 | 2026-11-28 | Reliability: all input files missing | No crash; 'No data available' in reports | pipeline finished with no data | Pass |  |
