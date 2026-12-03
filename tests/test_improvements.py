"""Tests for the core engine improvements: validation, missing values, risk_level, F1, and performance."""

import pytest
import pandas as pd
import io
import time
from core.analyze import analyze
from core.rules import out_greater_than_in, duplicate_id, amount_over_limit
from core.benchmark import _metrics

_REF = "2026-12-31"


# --- 1. Test column validation ---

def test_missing_column_error():
    """When a required column is missing, analyze() returns an error dict."""
    # Create a minimal CSV that's missing the "qty_out" column
    csv_data = "batch,received,expiry_date,issue_date,issued_by,is_ghost_truth\nB1,500,2027-01-01,2026-09-10,Ravi,0"
    result = analyze("apps/ghost-stock", csv_source=io.StringIO(csv_data), reference_date=_REF)
    assert "error" in result
    assert "qty_out" in result["error"]


def test_no_error_when_all_columns_present():
    """When all required columns are present, no error is returned."""
    result = analyze("apps/ghost-stock", reference_date=_REF)
    assert "error" not in result
    assert "rows" in result


# --- 2. Test missing value safety ---

def test_out_greater_than_in_with_missing_values():
    """out_greater_than_in handles NaN without crashing."""
    df = pd.DataFrame({
        "qty_in":  [100, None, 300],
        "qty_out": [200, 50,   None],
    })
    r = out_greater_than_in(df, {})
    # Row 0: 200 > 100 → hit
    # Row 1: 50 > NaN → no hit (NaN treated as non-violation)
    # Row 2: NaN > 300 → no hit
    assert list(r["hits"]) == [True, False, False]


def test_duplicate_id_with_nan():
    """duplicate_id treats NaN as a non-duplicate."""
    df = pd.DataFrame({"id": ["A1", None, "A1", None]})
    r = duplicate_id(df, {})
    # First A1 is not a hit, second A1 is a hit
    # NaN values are not considered duplicates
    assert list(r["hits"]) == [False, False, True, False]


def test_amount_over_limit_with_missing_values():
    """amount_over_limit handles NaN without crashing."""
    df = pd.DataFrame({
        "amount": [150000, None, 50000],
        "limit":  [5,      5,    None],
    })
    cfg = {"limit_multiplier": 20000}
    r = amount_over_limit(df, cfg)
    # Row 0: 150000 > 5*20000 → hit
    # Row 1: NaN > 5*20000 → no hit
    # Row 2: 50000 > NaN*20000 → no hit
    assert list(r["hits"]) == [True, False, False]


# --- 3. Test risk_level field ---

def test_risk_level_in_output():
    """Every row in analyze() output has a risk_level field."""
    result = analyze("apps/ghost-stock", reference_date=_REF)
    for row in result["rows"]:
        assert "risk_level" in row
        assert row["risk_level"] in ["Low", "Medium", "High"]


def test_risk_level_mapping():
    """risk_level is correctly mapped based on ghost_score."""
    result = analyze("apps/ghost-stock", reference_date=_REF)
    for row in result["rows"]:
        score = row["ghost_score"]
        level = row["risk_level"]
        if score >= 80:
            assert level == "High", f"Score {score} should be High"
        elif score >= 60:
            assert level == "Medium", f"Score {score} should be Medium"
        else:
            assert level == "Low", f"Score {score} should be Low"


# --- 4. Test F1 in benchmark ---

def test_f1_in_benchmark():
    """Benchmark results include f1 score."""
    result = analyze("apps/ghost-stock", reference_date=_REF)
    assert "benchmark" in result
    for mode in ["rules_only", "ml_only", "hybrid"]:
        assert "f1" in result["benchmark"][mode]
        assert isinstance(result["benchmark"][mode]["f1"], float)
        assert 0 <= result["benchmark"][mode]["f1"] <= 1


def test_f1_calculation():
    """F1 is correctly calculated from precision and recall."""
    import numpy as np
    # Perfect predictions
    pred_perfect = np.array([True, True, False, False])
    truth = np.array([True, True, False, False])
    m = _metrics(pred_perfect, truth)
    assert m["precision"] == 1.0
    assert m["recall"] == 1.0
    assert m["f1"] == 1.0
    
    # Partial match
    pred_partial = np.array([True, True, True, False])
    # TP=2, FP=1, FN=0 → precision=2/3, recall=2/2=1.0, F1=2*(2/3*1)/(2/3+1)=0.8
    m2 = _metrics(pred_partial, truth)
    assert m2["precision"] == round(2/3, 3)
    assert m2["recall"] == 1.0
    expected_f1 = 2 * (2/3) * 1.0 / (2/3 + 1.0)
    assert m2["f1"] == round(expected_f1, 3)


# --- 5. Test large dataset benchmarks ---

def test_large_dataset_stock():
    """Large stock dataset runs and produces benchmark with F1."""
    result = analyze("apps/ghost-stock", csv_source="apps/ghost-stock/sample_data_large.csv", reference_date=_REF)
    assert result["total_rows"] == 300
    assert "benchmark" in result
    assert "f1" in result["benchmark"]["hybrid"]
    # At least some ghosts should be found
    assert result["ghosts_found"] > 0


def test_large_dataset_claims():
    """Large claims dataset runs and produces benchmark with F1."""
    result = analyze("apps/ghost-claims", csv_source="apps/ghost-claims/sample_data_large.csv", reference_date=_REF)
    assert result["total_rows"] == 300
    assert "benchmark" in result
    assert "f1" in result["benchmark"]["hybrid"]
    assert result["ghosts_found"] > 0


# --- 6. Performance test ---

def test_performance_1000_rows():
    """analyze() completes on 1000 generated rows within a reasonable time (< 5 seconds)."""
    # Generate 1000 rows of synthetic data
    data = {
        "batch": [f"B{i:04d}" for i in range(1000)],
        "medicine": ["Paracetamol"] * 1000,
        "received": [500] * 1000,
        "issued": [100 + (i % 50) for i in range(1000)],  # varying amounts
        "expiry_date": ["2027-06-01"] * 1000,
        "issue_date": ["2026-09-10"] * 1000,
        "issued_by": ["Ravi"] * 1000,
        "issued_to": ["PHC-A"] * 1000,
        "is_ghost_truth": [0] * 1000,
    }
    df = pd.DataFrame(data)
    csv_buffer = io.StringIO()
    df.to_csv(csv_buffer, index=False)
    csv_buffer.seek(0)
    
    start = time.time()
    result = analyze("apps/ghost-stock", csv_source=csv_buffer, reference_date=_REF)
    elapsed = time.time() - start
    
    assert result["total_rows"] == 1000
    assert elapsed < 5.0, f"Performance test took {elapsed:.2f}s, expected < 5.0s"


# --- 7. Integration test: all improvements together ---

def test_all_improvements_integration():
    """All improvements work together: validation, missing values, risk_level, F1, large dataset."""
    result = analyze("apps/ghost-claims", csv_source="apps/ghost-claims/sample_data_large.csv", reference_date=_REF)
    
    # Column validation passed (no error)
    assert "error" not in result
    
    # risk_level present in every row
    assert all("risk_level" in row for row in result["rows"])
    
    # F1 present in benchmark
    assert "f1" in result["benchmark"]["hybrid"]
    assert isinstance(result["benchmark"]["hybrid"]["f1"], float)
    
    # Large dataset processed
    assert result["total_rows"] == 300
    
    # Ghosts found
    assert result["ghosts_found"] > 0
