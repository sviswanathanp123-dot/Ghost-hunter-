"""Ghost scoring logic.

Score bands (cumulative, capped at 100):
  - First rule hit:   60 points  → row is a ghost (score >= 60)
  - Each extra hit:  +15 points
  - ML flag + rule:  +15 extra
  - ML flag alone:    60 points  → also a ghost

Capped at 100.
"""

import pandas as pd

_FIRST_RULE_PTS = 60
_EXTRA_RULE_PTS = 15
_ML_ONLY_PTS = 60
_ML_BONUS_PTS = 15


def compute_scores(rule_results, ml_flags):
    """Return a DataFrame: ghost_score, reasons, rule_hits, ml_flag."""
    index = ml_flags.index
    scores = pd.Series(0, index=index, dtype=int)
    all_reasons = pd.Series([[] for _ in index], index=index)
    hit_counts = pd.Series(0, index=index, dtype=int)

    for name, result in rule_results.items():
        hits = result["hits"]
        reasons_text = result["reasons"]
        for i in index:
            if hits[i]:
                hit_counts[i] += 1
                if hit_counts[i] == 1:
                    scores[i] += _FIRST_RULE_PTS
                else:
                    scores[i] += _EXTRA_RULE_PTS
                all_reasons[i] = all_reasons[i] + [reasons_text[i]]

    # ML contribution.
    for i in index:
        if ml_flags[i]:
            if hit_counts[i] == 0:
                scores[i] += _ML_ONLY_PTS
            else:
                scores[i] += _ML_BONUS_PTS
            all_reasons[i] = all_reasons[i] + ["Statistical anomaly detected by ML model"]

    scores = scores.clip(upper=100)

    # Build rule_hits list per row.
    rule_hit_lists = {i: [] for i in index}
    for name, result in rule_results.items():
        hits = result["hits"]
        for i in index:
            if hits[i]:
                rule_hit_lists[i].append(name)

    return pd.DataFrame(
        {
            "ghost_score": scores,
            "reasons": all_reasons,
            "rule_hits": pd.Series([rule_hit_lists[i] for i in index], index=index),
            "ml_flag": ml_flags.astype(bool),
        }
    )
