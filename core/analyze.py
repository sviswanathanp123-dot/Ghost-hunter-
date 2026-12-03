"""Public entry point. Returns a JSON-safe dict describing ghost detection results."""

import math
import numpy as np

from core.loader import load_config, load_data
from core.rules import run_rules
from core.ml import run_ml
from core.scoring import compute_scores
from core.benchmark import run_benchmark


def _safe(val):
    """Convert numpy/nan values to plain Python types."""
    if isinstance(val, float) and math.isnan(val):
        return None
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    return val


def _risk_level(score: int) -> str:
    """Map ghost_score to a risk level label."""
    if score >= 80:
        return "High"
    elif score >= 60:
        return "Medium"
    else:
        return "Low"


def _safe_row(d):
    return {k: _safe(v) for k, v in d.items()}


def analyze(app_dir, csv_source=None, reference_date=None):
    """Run the full ghost-detection pipeline.

    Parameters
    ----------
    app_dir      : path to the app folder (contains config.json)
    csv_source   : file path or file-like object; defaults to sample_data.csv
    reference_date : optional date string for future_date rule (useful in tests)

    Returns a JSON-safe dict.
    """
    cfg = load_config(app_dir)
    df_roles, df_orig, truth_series = load_data(app_dir, cfg, csv_source)
    
    # Validate that all required columns are present for the rules
    required_cols = set()
    rules = cfg.get("rules", [])
    for rule in rules:
        if rule == "out_greater_than_in":
            required_cols.update(["qty_out", "qty_in"])
        elif rule == "date_after_expiry":
            required_cols.update(["date", "expiry"])
        elif rule == "duplicate_id":
            required_cols.add("id")
        elif rule == "future_date":
            required_cols.add("date")
        elif rule == "amount_over_limit":
            required_cols.update(["amount", "limit"])
    
    ml_features = cfg.get("ml", {}).get("features", [])
    required_cols.update(ml_features)
    
    missing = [col for col in required_cols if col not in df_roles.columns]
    if missing:
        return {
            "error": f"Missing required columns: {', '.join(missing)}",
            "app_name": cfg.get("app_name", ""),
            "theme": cfg.get("theme", {}),
        }

    rule_results = run_rules(df_roles, cfg, reference_date=reference_date)
    ml_flags = run_ml(df_roles, cfg)
    scores_df = compute_scores(rule_results, ml_flags)

    truth_col = cfg.get("truth_column")
    bench = None
    if truth_series is not None:
        bench = run_benchmark(rule_results, ml_flags, scores_df, truth_series)

    # Build output columns (original names, no truth column).
    output_cols = [c for c in df_orig.columns if c != truth_col]

    rows = []
    for pos, idx in enumerate(df_roles.index):
        score = int(scores_df.loc[idx, "ghost_score"])
        row_data = _safe_row(df_orig.loc[idx, output_cols].to_dict())
        rows.append(
            {
                "row_index": pos + 1,
                "ghost_score": score,
                "risk_level": _risk_level(score),
                "reasons": scores_df.loc[idx, "reasons"],
                "rule_hits": scores_df.loc[idx, "rule_hits"],
                "ml_flag": bool(scores_df.loc[idx, "ml_flag"]),
                "data": row_data,
            }
        )

    ghosts_found = sum(1 for r in rows if r["ghost_score"] >= 60)

    result = {
        "app_name": cfg.get("app_name", ""),
        "theme": cfg.get("theme", {}),
        "total_rows": len(rows),
        "ghosts_found": ghosts_found,
        "rows": rows,
    }
    if bench is not None:
        result["benchmark"] = bench

    return result
