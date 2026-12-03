"""Precision/recall benchmark for rules-only, ML-only, and hybrid detectors.

Uses truth_series (the is_ghost_truth column loaded by the loader).
Never touches the detection logic — just evaluates its output.
"""

import pandas as pd


def _metrics(predicted, truth):
    tp = (predicted & truth).sum()
    fp = (predicted & ~truth).sum()
    fn = (~predicted & truth).sum()
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall    = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (
        2 * precision * recall / (precision + recall)
        if (precision + recall) > 0
        else 0.0
    )
    return {
        "precision": round(float(precision), 3),
        "recall":    round(float(recall),    3),
        "f1":        round(float(f1),        3),
    }


def run_benchmark(rule_results, ml_flags, scores_df, truth_series):
    """Return a dict with precision/recall for each detector mode."""
    truth = truth_series.astype(bool).values
    index = scores_df.index

    # rules-only: any rule hit
    rules_pred = pd.Series(False, index=index)
    for result in rule_results.values():
        rules_pred = rules_pred | result["hits"]

    # ml-only
    ml_pred = ml_flags.astype(bool)

    # hybrid: score >= 60
    hybrid_pred = scores_df["ghost_score"] >= 60

    return {
        "rules_only": _metrics(rules_pred.values, truth),
        "ml_only": _metrics(ml_pred.values, truth),
        "hybrid": _metrics(hybrid_pred.values, truth),
    }
