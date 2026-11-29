"""Rule functions. Each accepts (df_roles, cfg) and returns a dict:
   { "hits": boolean Series (index matches df_roles), "reasons": Series of str }
Only columns present in the renamed df (role names) are used.
"""

import pandas as pd


def _series_reason(mask, reason_text):
    return mask.map(lambda hit: reason_text if hit else "")


def out_greater_than_in(df, cfg):
    """Flag rows where qty_out exceeds qty_in."""
    hits = (df["qty_out"] > df["qty_in"]).fillna(False)
    reasons = df.apply(
        lambda r: f"Quantity out ({int(r['qty_out'])}) is more than quantity in ({int(r['qty_in'])})" if r["qty_out"] > r["qty_in"] else "",
        axis=1,
    )
    return {"hits": hits, "reasons": reasons}


def date_after_expiry(df, cfg):
    """Flag rows where the transaction date is after the expiry date."""
    date = pd.to_datetime(df["date"], errors="coerce")
    expiry = pd.to_datetime(df["expiry"], errors="coerce")
    hits = (date > expiry).fillna(False)
    reasons = df.assign(_date=date, _expiry=expiry).apply(
        lambda r: f"Transaction date ({r['_date'].date()}) is after expiry ({r['_expiry'].date()})" if pd.notna(r["_date"]) and pd.notna(r["_expiry"]) and r["_date"] > r["_expiry"] else "",
        axis=1,
    )
    return {"hits": hits, "reasons": reasons}


def duplicate_id(df, cfg):
    """Flag every occurrence of an ID after its first appearance."""
    seen = {}
    hits = []
    reasons = []
    for val in df["id"]:
        if val in seen:
            hits.append(True)
            reasons.append(f"ID ({val}) appears more than once")
        else:
            seen[val] = True
            hits.append(False)
            reasons.append("")
    return {"hits": pd.Series(hits, index=df.index), "reasons": pd.Series(reasons, index=df.index)}


def future_date(df, cfg, reference_date=None):
    """Flag rows where the transaction date is in the future relative to reference_date (default: today)."""
    if reference_date is None:
        ref = pd.Timestamp.today().normalize()
    else:
        ref = pd.Timestamp(reference_date)
    date = pd.to_datetime(df["date"], errors="coerce")
    hits = (date > ref).fillna(False)
    reasons = date.apply(
        lambda d: f"Transaction date ({d.date()}) is in the future" if pd.notna(d) and d > ref else ""
    )
    return {"hits": hits, "reasons": reasons}


def amount_over_limit(df, cfg):
    """Flag rows where amount > limit * limit_multiplier."""
    mult = cfg.get("limit_multiplier") or 1
    cap = df["limit"] * mult
    hits = (df["amount"] > cap).fillna(False)
    reasons = df.assign(_cap=cap).apply(
        lambda r: f"Amount ({r['amount']:,.0f}) exceeds limit ({r['limit']:,.0f} × {mult:,} = {r['_cap']:,.0f})" if pd.notna(r["amount"]) and pd.notna(r["_cap"]) and r["amount"] > r["_cap"] else "",
        axis=1,
    )
    return {"hits": hits, "reasons": reasons}


# Registry — maps config rule names to functions.
REGISTRY = {
    "out_greater_than_in": out_greater_than_in,
    "date_after_expiry": date_after_expiry,
    "duplicate_id": duplicate_id,
    "future_date": future_date,
    "amount_over_limit": amount_over_limit,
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
