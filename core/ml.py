"""Anomaly detection on the role-named feature columns.

Uses IsolationForest from scikit-learn when available.
Falls back to an IQR-based outlier detector (pure numpy) when sklearn cannot
be imported (e.g. DLL restrictions on some Windows environments).
Both produce a boolean Series: True means the row is anomalous.
"""

import numpy as np
import pandas as pd


def _isolation_forest(X, contamination, random_state):
    from sklearn.ensemble import IsolationForest
    model = IsolationForest(contamination=contamination, random_state=random_state)
    preds = model.fit_predict(X)       # -1 = anomaly, 1 = normal
    return preds == -1


def _iqr_outlier(X, contamination):
    """Flag the top `contamination` fraction of rows by their max z-score across features."""
    # Compute z-score for each feature, take the max per row.
    with np.errstate(invalid="ignore"):
        z = np.abs((X - X.mean(axis=0)) / (X.std(axis=0) + 1e-9))
    scores = z.max(axis=1)
    # Flag the top-contamination rows.
    threshold = np.quantile(scores, 1 - contamination)
    return scores >= threshold


def run_ml(df, cfg):
    """Return a boolean Series (True = anomaly) aligned with df.index."""
    features = cfg.get("ml", {}).get("features", [])
    contamination = cfg.get("ml", {}).get("contamination", 0.1)

    if not features:
        return pd.Series(False, index=df.index)

    X = df[features].copy().fillna(0).to_numpy(dtype=float)

    try:
        flags = _isolation_forest(X, contamination, random_state=42)
    except Exception:
        flags = _iqr_outlier(X, contamination)

    return pd.Series(flags, index=df.index)
