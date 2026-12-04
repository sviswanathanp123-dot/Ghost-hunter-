"""
ghost-claims/app.py
Skeleton Crew — Agriculture Ghost Claims Dashboard
Theme: "agriculture"  |  Accent: Amber

All numbers, charts, and tables come exclusively from core.analyze.analyze().
No hard-coded or seeded fake data is shown anywhere on the page.

Run from project root:
    streamlit run apps/ghost-claims/app.py
"""

import sys
import os

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

import streamlit as st
from core.ui_template import (
    apply_theme,
    ghost_scorecard,
    sidebar_header,
    section_header,
    bar_chart,
    donut_chart,
    scatter_chart,
    html_table,
    download_csv_button,
    render_footer,
    risk_badge,
    dataset_selector,
)
from core.analyze import analyze

APP_DIR = _HERE

# ── Page bootstrap ────────────────────────────────────────────────────────────
c = apply_theme("agriculture", page_title="Ghost Claims | Agriculture")

# ── Sidebar ───────────────────────────────────────────────────────────────────
sidebar_header("Ghost Claims", "Agriculture Insurance")

_LARGE_CSV = os.path.join(_ROOT, "apps", "ghost-claims", "sample_data_large.csv")

csv_source, _source_label = dataset_selector(
    large_csv_path=_LARGE_CSV,
    sample_label="Built-in Sample (10 rows)",
    large_label="Run large sample data (300 rows)",
    upload_key="claims_csv_upload",
    upload_help=(
        "CSV columns required: farmer_id, claim_date, claim_amount, land_area, "
        "approved_by  (matches config.json roles)."
    ),
    theme="agriculture",
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<div style='font-size:0.72rem;opacity:0.4;'>Skeleton Crew v0.1 · Agriculture</div>",
    unsafe_allow_html=True,
)

# ── Run pipeline (sample by default, uploaded file when provided) ─────────────
with st.spinner("Running Ghost detection pipeline…"):
    try:
        result = analyze(APP_DIR, csv_source=csv_source)
        if "error" in result:
            _pipeline_ok = False
            _pipeline_err_msg = result["error"]
        else:
            _pipeline_ok = True
    except (ValueError, KeyError) as _exc:
        _pipeline_ok = False
        _pipeline_err_msg = (
            f"CSV column validation error: {_exc}. "
            "Please ensure your uploaded CSV has the required columns matching config.json."
        )
    except Exception as _exc:
        _pipeline_ok = False
        _pipeline_err_msg = str(_exc)

# ── Main header ───────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div style="margin-bottom:1.4rem;">
        <span style="font-size:2.2rem;font-weight:800;color:{c['accent']};">🌾 Ghost Claims</span>
        <span style="font-size:1rem;color:{c['subtext']};margin-left:1rem;">
            Agriculture Insurance Fraud Intelligence
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

if not _pipeline_ok:
    st.error(_pipeline_err_msg)
    st.stop()

# ── Helpers ───────────────────────────────────────────────────────────────────
rows     = result["rows"]
total    = result["total_rows"]
n_ghosts = result["ghosts_found"]
ghost_rate_pct = round(n_ghosts / total * 100, 1) if total else 0.0
max_score      = max((r["ghost_score"] for r in rows), default=0)

st.caption(_source_label)

def _score_color(score: int) -> str:
    if score >= 75:
        return c["negative"]
    if score >= 60:
        return c["warning"]
    return c["positive"]

# ── KPI strip — 100 % from result ────────────────────────────────────────────
section_header("Detection Summary", "👻")
k1, k2, k3, k4 = st.columns(4)

with k1:
    ghost_scorecard("Records Scanned", str(total))
with k2:
    ghost_scorecard("Ghosts Detected", str(n_ghosts), positive_delta=False)
with k3:
    ghost_scorecard("Ghost Rate", f"{ghost_rate_pct}%", positive_delta=False)
with k4:
    ghost_scorecard("Highest Ghost Score", f"{max_score}/100", positive_delta=False)

st.markdown("<br>", unsafe_allow_html=True)

# ── Benchmark (shown only when truth column present) ──────────────────────────
bench = result.get("benchmark")
if bench:
    section_header("Benchmark vs Ground Truth", "📐")
    hybrid = bench.get("hybrid", {})
    rules  = bench.get("rules_only", {})
    ml     = bench.get("ml_only", {})
    # First row: Hybrid metrics
    b1, b2, b3 = st.columns(3)
    with b1:
        ghost_scorecard("Hybrid Precision", f"{hybrid.get('precision', 0):.2f}")
    with b2:
        ghost_scorecard("Hybrid Recall",    f"{hybrid.get('recall',    0):.2f}")
    with b3:
        ghost_scorecard("Hybrid F1 Score",  f"{hybrid.get('f1',        0):.2f}")
    # Second row: Individual detector metrics
    b4, b5 = st.columns(2)
    with b4:
        ghost_scorecard("Rules Precision",  f"{rules.get('precision',  0):.2f}")
    with b5:
        ghost_scorecard("ML Recall",        f"{ml.get('recall',        0):.2f}")
    st.markdown("<br>", unsafe_allow_html=True)

# ── Score distribution ────────────────────────────────────────────────────────
section_header("Score Distribution", "📊")
bands = {"0–20": 0, "21–40": 0, "41–59": 0, "60–74": 0, "75–89": 0, "90–100": 0}
for r in rows:
    s = r["ghost_score"]
    if   s <= 20: bands["0–20"]   += 1
    elif s <= 40: bands["21–40"]  += 1
    elif s <= 59: bands["41–59"]  += 1
    elif s <= 74: bands["60–74"]  += 1
    elif s <= 89: bands["75–89"]  += 1
    else:         bands["90–100"] += 1

band_rows = [{"Band": k, "Count": v} for k, v in bands.items()]
st.markdown(
    bar_chart(band_rows, x="Band", y="Count",
              title="Records by Ghost Score Band", theme="agriculture"),
    unsafe_allow_html=True,
)

# ── Rule hit breakdown ────────────────────────────────────────────────────────
section_header("Rule Hit Breakdown", "🔍")
rule_counts: dict[str, int] = {}
ml_flagged = 0
for r in rows:
    for rule in r.get("rule_hits", []):
        rule_counts[rule] = rule_counts.get(rule, 0) + 1
    if r.get("ml_flag"):
        ml_flagged += 1

rule_rows = [
    {"Rule": k, "Hits": v}
    for k, v in sorted(rule_counts.items(), key=lambda x: -x[1])
]

if rule_rows:
    col_r1, col_r2 = st.columns([3, 2])
    with col_r1:
        st.markdown(
            bar_chart(rule_rows, x="Rule", y="Hits",
                      title="Hits per Rule", theme="agriculture"),
            unsafe_allow_html=True,
        )
    with col_r2:
        d_labels = [r["Rule"] for r in rule_rows]
        d_values = [r["Hits"] for r in rule_rows]
        if ml_flagged:
            d_labels.append("ML Anomaly")
            d_values.append(ml_flagged)
        st.markdown(
            donut_chart(d_labels, d_values,
                        title="Detection Source Mix", theme="agriculture"),
            unsafe_allow_html=True,
        )
else:
    st.info("No rule hits in this dataset.")

# ── Duplicate ID callout ──────────────────────────────────────────────────────
# Maps each ID value to the list of row_index positions where it appears,
# scanning ALL rows so the first (clean) occurrence is counted too.
id_row_positions: dict[str, list[int]] = {}
for r in rows:
    rid = str(r["data"].get("farmer_id") or r["data"].get("id", "")).strip()
    if rid:
        id_row_positions.setdefault(rid, []).append(r["row_index"])
dup_ids = {rid: positions for rid, positions in id_row_positions.items() if len(positions) > 1}

if dup_ids:
    # Build one line per duplicated ID showing every row number it occupies.
    dup_lines = []
    for rid, positions in sorted(dup_ids.items()):
        rows_str = ", ".join(str(p) for p in positions)
        dup_lines.append(f"<strong>{rid}</strong> — rows {rows_str}")
    dup_html = "<br>".join(dup_lines)
    st.markdown(
        f"""
        <div style="background:{c['accent_dim']};border:1px solid {c['accent']};
                    border-radius:8px;padding:0.9rem 1.2rem;margin-bottom:0.8rem;">
            <span style="font-weight:700;color:{c['accent']};">
                ⚠ Duplicate IDs detected — Suspicious: please verify
            </span>
            <div style="font-size:0.82rem;color:{c['text']};margin-top:0.4rem;line-height:1.7;">
                {dup_html}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

# ── Ghost score scatter (all rows) ────────────────────────────────────────────
section_header("Ghost Score by Record", "🎯")
scatter_rows = [
    {
        "Row":   r["row_index"],
        "Score": r["ghost_score"],
        "Flag":  "Ghost" if r["ghost_score"] >= 60 else "Clean",
    }
    for r in rows
]
st.markdown(
    scatter_chart(
        scatter_rows,
        x="Row", y="Score",
        color="Flag",
        title="Ghost Score per Record (red = flagged)",
        theme="agriculture",
    ),
    unsafe_allow_html=True,
)

# ── Flagged records table ─────────────────────────────────────────────────────
ghost_rows = [r for r in rows if r["ghost_score"] >= 60]
if ghost_rows:
    section_header("Suspicious Records — Please Verify", "🚩")
    st.caption(
        "These records were flagged by the detection engine. "
        "They are **suspicious and require manual verification** — not confirmed as fraudulent."
    )

    table_rows = []
    for r in ghost_rows:
        # Row # first so duplicate farmer IDs are immediately distinguishable —
        # e.g. F102 at row 2 (clean) vs F102 at row 4 (flagged duplicate).
        row: dict = {"Row #": r["row_index"]}
        for k, v in r["data"].items():
            row[k] = v
        score_val = r["ghost_score"]
        row["ghost_score"] = (
            f'<span style="color:{_score_color(score_val)};font-weight:700;">'
            f'{score_val}</span>'
        )
        row["risk_level"] = risk_badge(r.get("risk_level", "Low"), "agriculture")
        row["ml_flag"]  = "✓" if r["ml_flag"] else ""
        reasons_text    = " | ".join(r["reasons"]) if r["reasons"] else "—"
        rid = str(r["data"].get("farmer_id") or r["data"].get("id", "")).strip()
        if rid in dup_ids:
            all_rows = ", ".join(str(p) for p in dup_ids[rid])
            dup_note = f" [duplicate ID — also at row(s) {all_rows}]"
        else:
            dup_note = ""
        row["reasons"] = reasons_text
        row["verdict"] = f"⚠ Suspicious: please verify{dup_note}"
        table_rows.append(row)

    st.markdown(html_table(table_rows), unsafe_allow_html=True)
else:
    st.success("✅ No suspicious records detected in this dataset.")

st.markdown("<br>", unsafe_allow_html=True)

# ── Download audit report ─────────────────────────────────────────────────────
section_header("Export", "📤")
export_rows = []
for r in rows:
    row_out: dict = {"row_index": r["row_index"]}
    row_out.update(r["data"])
    row_out["ghost_score"]  = r["ghost_score"]
    row_out["ml_flag"]      = r["ml_flag"]
    row_out["rule_hits"]    = "; ".join(r.get("rule_hits", []))
    row_out["reasons"]      = " | ".join(r.get("reasons", []))
    rid = str(r["data"].get("farmer_id") or r["data"].get("id", "")).strip()
    if rid in dup_ids:
        all_rows = ", ".join(str(p) for p in dup_ids[rid])
        row_out["duplicate_alert"] = f"DUPLICATE ID — also at row(s) {all_rows}"
    else:
        row_out["duplicate_alert"] = ""
    row_out["verdict"] = (
        "Suspicious: please verify" if r["ghost_score"] >= 60 else "Clean"
    )
    export_rows.append(row_out)

download_csv_button(
    rows=export_rows,
    filename="ghost_claims_audit_report.csv",
    label="⬇ Download Ghost Audit Report (CSV)",
    theme="agriculture",
)

# ── Footer ────────────────────────────────────────────────────────────────────
render_footer(c)
