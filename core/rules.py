"""Rule functions. Each accepts (df_roles, cfg) and returns a dict:
   { "hits": boolean Series (index matches df_roles), "reasons": Series of str }
Only columns present in the renamed df (role names) are used.
Missing values in numeric or date columns are treated as non-hits (fillna / errors="coerce").
"""

import pandas as pd


def _series_reason(mask, reason_text):
    return mask.map(lambda hit: reason_text if hit else "")


def out_greater_than_in(df, cfg):
    """Flag rows where qty_out exceeds qty_in."""
    qty_out = pd.to_numeric(df["qty_out"], errors="coerce")
    qty_in  = pd.to_numeric(df["qty_in"],  errors="coerce")
    hits = (qty_out > qty_in).fillna(False)
    reasons = pd.Series("", index=df.index)
    for i in df.index:
        o, n = qty_out[i], qty_in[i]
        if pd.notna(o) and pd.notna(n) and o > n:
            reasons[i] = f"Quantity out ({int(o)}) is more than quantity in ({int(n)})"
    return {"hits": hits, "reasons": reasons}


def date_after_expiry(df, cfg):
    """Flag rows where the transaction date is after the expiry date."""
    date   = pd.to_datetime(df["date"],   errors="coerce")
    expiry = pd.to_datetime(df["expiry"], errors="coerce")
    hits = (date > expiry).fillna(False)
    reasons = pd.Series("", index=df.index)
    for i in df.index:
        d, e = date[i], expiry[i]
        if pd.notna(d) and pd.notna(e) and d > e:
            reasons[i] = (
                f"Transaction date ({d.date()}) is after expiry ({e.date()})"
            )
    return {"hits": hits, "reasons": reasons}


def duplicate_id(df, cfg):
    """Flag every occurrence of an ID after its first appearance."""
    seen = {}
    hits = []
    reasons = []
    for val in df["id"]:
        # Treat NaN/None as a non-duplicate non-hit (safe isna that handles all types).
        try:
            is_missing = pd.isna(val)
        except TypeError:
            is_missing = False
        if is_missing:
            hits.append(False)
            reasons.append("")
        elif val in seen:
            hits.append(True)
            reasons.append(f"ID ({val}) appears more than once")
        else:
            seen[val] = True
            hits.append(False)
            reasons.append("")
    return {
        "hits":    pd.Series(hits,    index=df.index),
        "reasons": pd.Series(reasons, index=df.index),
    }


def future_date(df, cfg, reference_date=None):
    """Flag rows where the transaction date is in the future relative to reference_date (default: today)."""
    if reference_date is None:
        ref = pd.Timestamp.today().normalize()
    else:
        ref = pd.Timestamp(reference_date)
    date = pd.to_datetime(df["date"], errors="coerce")
    hits = (date > ref).fillna(False)
    reasons = date.apply(
        lambda d: f"Transaction date ({d.date()}) is in the future"
        if pd.notna(d) and d > ref else ""
    )
    return {"hits": hits, "reasons": reasons}


def amount_over_limit(df, cfg):
    """Flag rows where amount > limit * limit_multiplier."""
    mult   = cfg.get("limit_multiplier") or 1
    amount = pd.to_numeric(df["amount"], errors="coerce")
    limit  = pd.to_numeric(df["limit"],  errors="coerce")
    cap    = limit * mult
    hits   = (amount > cap).fillna(False)
    reasons = pd.Series("", index=df.index)
    for i in df.index:
        a, c, lim = amount[i], cap[i], limit[i]
        if pd.notna(a) and pd.notna(c) and a > c:
            reasons[i] = (
                f"Amount ({a:,.0f}) exceeds limit ({lim:,.0f} × {mult:,} = {c:,.0f})"
            )
    return {"hits": hits, "reasons": reasons}


# Registry — maps config rule names to functions.
REGISTRY = {
    "out_greater_than_in": out_greater_than_in,
    "date_after_expiry":   date_after_expiry,
    "duplicate_id":        duplicate_id,
    "future_date":         future_date,
    "amount_over_limit":   amount_over_limit,
}


def run_rules(df, cfg, reference_date=None):
    """Run every rule listed in cfg["rules"]. Returns a dict of rule_name → result dict."""
    results = {}
    for name in cfg.get("rules", []):
        fn = REGISTRY[name]
        if name == "future_date":
            results[name] = fn(df, cfg, reference_date=reference_date)
        else:
            results[name] = fn(df, cfg)
    return results
