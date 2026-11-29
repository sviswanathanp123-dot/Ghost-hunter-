"""End-to-end tests running core on both apps. No core code changes between apps."""

import pytest
from core.analyze import analyze

STOCK_DIR = "apps/ghost-stock"
CLAIMS_DIR = "apps/ghost-claims"

# A fixed reference date so future_date rule is deterministic (all sample dates are past).
_REF = "2026-12-31"


def _run(app_dir):
    return analyze(app_dir, reference_date=_REF)


# --- ghost-stock ---

def test_stock_returns_expected_keys():
    result = _run(STOCK_DIR)
    assert "app_name" in result
    assert "total_rows" in result
    assert "ghosts_found" in result
    assert "rows" in result
    assert "benchmark" in result


def test_stock_hybrid_recall():
    result = _run(STOCK_DIR)
    assert result["benchmark"]["hybrid"]["recall"] >= 0.75


def test_stock_rows_use_original_column_names():
    result = _run(STOCK_DIR)
    first = result["rows"][0]["data"]
    # Original CSV column names, not role names.
    assert "batch" in first
    assert "issued" in first
    assert "id" not in first  # 'id' is a role name, not the CSV column


def test_stock_truth_column_not_in_data():
    result = _run(STOCK_DIR)
    for row in result["rows"]:
        assert "is_ghost_truth" not in row["data"]


def test_stock_ghosts_found_nonzero():
    result = _run(STOCK_DIR)
    assert result["ghosts_found"] > 0


def test_stock_ghost_score_range():
    result = _run(STOCK_DIR)
    for row in result["rows"]:
        assert 0 <= row["ghost_score"] <= 100


def test_stock_row_index_starts_at_1():
    result = _run(STOCK_DIR)
    assert result["rows"][0]["row_index"] == 1


# --- ghost-claims ---

def test_claims_returns_expected_keys():
    result = _run(CLAIMS_DIR)
    assert "benchmark" in result


def test_claims_hybrid_recall():
    result = _run(CLAIMS_DIR)
    assert result["benchmark"]["hybrid"]["recall"] >= 0.75


def test_claims_rows_use_original_column_names():
    result = _run(CLAIMS_DIR)
    first = result["rows"][0]["data"]
    assert "farmer_id" in first
    assert "claim_amount" in first
    assert "id" not in first


def test_claims_truth_column_not_in_data():
    result = _run(CLAIMS_DIR)
    for row in result["rows"]:
        assert "is_ghost_truth" not in row["data"]


def test_claims_ghosts_found_nonzero():
    result = _run(CLAIMS_DIR)
    assert result["ghosts_found"] > 0


def test_claims_ghost_score_range():
    result = _run(CLAIMS_DIR)
    for row in result["rows"]:
        assert 0 <= row["ghost_score"] <= 100


# --- no numpy/NaN in output ---

def test_no_numpy_in_stock_output():
    import numpy as np
    result = _run(STOCK_DIR)
    for row in result["rows"]:
        for v in row["data"].values():
            assert not isinstance(v, np.generic), f"numpy type in data: {type(v)}"


def test_no_numpy_in_claims_output():
    import numpy as np
    result = _run(CLAIMS_DIR)
    for row in result["rows"]:
        for v in row["data"].values():
            assert not isinstance(v, np.generic), f"numpy type in data: {type(v)}"
