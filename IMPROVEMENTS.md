# Core Engine Improvements

This document describes the improvements made to the ghost-hunter core engine.
All changes preserve backward compatibility — the 25 existing tests continue to pass.

## 1. Large Synthetic Datasets

**Files created:**
- `apps/ghost-stock/sample_data_large.csv` (300 rows, ~8-9% ghosts)
- `apps/ghost-claims/sample_data_large.csv` (300 rows, ~8-9% ghosts)

**Ghost types planted:**
- **ghost-stock**: Mix of `out_greater_than_in`, `date_after_expiry`, `duplicate_id`, and high qty_out outliers for ML
- **ghost-claims**: Mix of `amount_over_limit`, `duplicate_id`, and extreme amounts for ML

**Ground truth:** Every row has `is_ghost_truth` column (1 for ghost, 0 for clean).

**Verification:** Both datasets can be run through `core.analyze.analyze()` with `csv_source` parameter.

---

## 2. Column Validation

**Location:** `core/analyze.py`

**Changes:**
- Before processing, `analyze()` checks that all required columns are present in `df_roles`
- Required columns are determined by:
  - Rules listed in `cfg["rules"]` (each rule needs specific columns)
  - ML features listed in `cfg["ml"]["features"]`
- If any column is missing, returns an error dict instead of crashing:
  ```python
  {
      "error": "Missing required columns: qty_out, qty_in",
      "app_name": "...",
      "theme": {...}
  }
  ```

**Test:** `tests/test_improvements.py::test_missing_column_error`

---

## 3. Missing Value Safety

**Location:** `core/rules.py`

**Changes:**
All rule functions now handle missing/NaN values gracefully:

- **`out_greater_than_in`**: Uses `pd.to_numeric(..., errors="coerce")` for both columns. NaN comparisons → `False` (no hit).
- **`date_after_expiry`**: Uses `pd.to_datetime(..., errors="coerce")`. NaN comparisons → `False`.
- **`duplicate_id`**: Treats NaN/None as a non-duplicate non-hit.
- **`future_date`**: Uses `pd.to_datetime(..., errors="coerce")`. NaN comparisons → `False`.
- **`amount_over_limit`**: Uses `pd.to_numeric(..., errors="coerce")` for `amount` and `limit`. NaN comparisons → `False`.

**Key principle:** Missing values never crash the pipeline; they are treated as non-violations.

**Tests:**
- `tests/test_improvements.py::test_out_greater_than_in_with_missing_values`
- `tests/test_improvements.py::test_duplicate_id_with_nan`
- `tests/test_improvements.py::test_amount_over_limit_with_missing_values`

---

## 4. Risk Level Field

**Location:** `core/analyze.py`

**Changes:**
- Added `_risk_level(score: int) -> str` function that maps `ghost_score` to:
  - `"High"` if score >= 80
  - `"Medium"` if score >= 60
  - `"Low"` if score < 60
- Every row in `analyze()` output now includes a `"risk_level"` field.

**Output format (each row):**
```python
{
    "row_index": 1,
    "ghost_score": 75,
    "risk_level": "Medium",   # ← NEW
    "reasons": [...],
    "rule_hits": [...],
    "ml_flag": True,
    "data": {...}
}
```

**Tests:**
- `tests/test_improvements.py::test_risk_level_in_output`
- `tests/test_improvements.py::test_risk_level_mapping`

---

## 5. F1 Score in Benchmark

**Location:** `core/benchmark.py`

**Changes:**
- `_metrics(predicted, truth)` now computes and returns `f1` in addition to `precision` and `recall`.
- F1 formula: `2 * precision * recall / (precision + recall)` if the sum is positive, else `0.0`.
- Rounded to 3 decimal places like precision and recall.

**Output format:**
```python
{
    "benchmark": {
        "rules_only": {"precision": 0.75, "recall": 0.80, "f1": 0.774},
        "ml_only":    {"precision": 0.60, "recall": 0.90, "f1": 0.720},
        "hybrid":     {"precision": 0.85, "recall": 0.95, "f1": 0.899}
    }
}
```

**Tests:**
- `tests/test_improvements.py::test_f1_in_benchmark`
- `tests/test_improvements.py::test_f1_calculation`

---

## 6. Performance Test

**Location:** `tests/test_improvements.py`

**Test:** `test_performance_1000_rows`

**What it does:**
- Generates 1,000 rows of synthetic stock data in memory
- Runs `analyze()` on the generated data
- Asserts the operation completes in < 5 seconds

**Purpose:** Ensures the engine scales reasonably for datasets in the hundreds to low thousands of rows.

---

## 7. Test Coverage

**New test file:** `tests/test_improvements.py`

**Tests added:**
1. `test_missing_column_error` — column validation returns error
2. `test_no_error_when_all_columns_present` — validation passes
3. `test_out_greater_than_in_with_missing_values` — NaN handling in rules
4. `test_duplicate_id_with_nan` — NaN handling in duplicate detection
5. `test_amount_over_limit_with_missing_values` — NaN handling in amount rule
6. `test_risk_level_in_output` — risk_level field present
7. `test_risk_level_mapping` — risk_level values correct
8. `test_f1_in_benchmark` — F1 present in benchmark
9. `test_f1_calculation` — F1 formula correctness
10. `test_large_dataset_stock` — large stock dataset benchmark
11. `test_large_dataset_claims` — large claims dataset benchmark
12. `test_performance_1000_rows` — performance under load
13. `test_all_improvements_integration` — all features work together

**Existing tests:** All 25 tests in `tests/test_analyze.py` and `tests/test_rules.py` continue to pass.

---

## Running Tests

```bash
pytest tests/ -v
```

Expected output:
- **38 tests passed** (25 existing + 13 new)
- No failures, no warnings

---

## Backward Compatibility

All changes are **strictly additive**:
- Existing config files work without modification
- Existing sample_data.csv files work without modification
- Existing tests pass without modification
- Output format is extended (adds `risk_level`, `f1`) but never removes fields
- Error-free cases return the same structure as before

**Breaking change risk:** Zero. The only new error case is when required columns are missing, which would have crashed before — now it returns a user-friendly error dict instead.

---

## Summary

| Improvement | File(s) Changed | Tests Added | Backward Compatible |
|-------------|-----------------|-------------|---------------------|
| Large datasets | `apps/*/sample_data_large.csv` | 2 | ✅ (new files) |
| Column validation | `core/analyze.py` | 2 | ✅ (error instead of crash) |
| Missing value safety | `core/rules.py` | 3 | ✅ (fillna, coerce) |
| Risk level field | `core/analyze.py` | 2 | ✅ (new field) |
| F1 in benchmark | `core/benchmark.py` | 2 | ✅ (new field) |
| Performance test | `tests/test_improvements.py` | 1 | ✅ (test only) |
| Integration test | `tests/test_improvements.py` | 1 | ✅ (test only) |

**Total:** 7 improvements, 13 new tests, 100% backward compatible.
