"""
ghost-stock/app.py
Skeleton Crew — Healthcare Ghost Stock Dashboard
Accent: Green  |  Theme: "healthcare"

Tracks ghost inventory (expired/phantom stock) in a healthcare supply chain.
Run with:  streamlit run apps/ghost-stock/app.py  (from project root)

The uploaded/sample CSV is passed to the real core.analyze pipeline which
runs all configured rules + ML scoring and returns structured Ghost Scores.

Zero extra C-extension dependencies: pandas/numpy usage is confined to core/
which degrades gracefully when Windows Device Guard blocks unsigned DLLs.
"""

import sys
import os
import io
import csv
import random
import datetime

# Ensure the project root is on sys.path regardless of CWD.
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
    line_chart,
    bar_chart,
    donut_chart,
    scatter_chart,
    html_table,
    csv_uploader,
    download_csv_button,
)
from core.analyze import analyze

# ── App directory (needed by analyze()) ──────────────────────────────────────
APP_DIR = _HERE

# ── Page setup ───────────────────────────────────────────────────────────────
c = apply_theme("healthcare", page_title="Ghost Stock | Healthcare")

# ── Demo seed data ────────────────────────────────────────────────────────────
MONTHS      = ["Jan 2024","Feb 2024","Mar 2024","Apr 2024","May 2024","Jun 2024",
               "Jul 2024","Aug 2024","Sep 2024","Oct 2024","Nov 2024","Dec 2024"]
CATEGORIES  = ["Pharmaceuticals", "Surgical Supplies", "Diagnostics", "PPE", "Equipment"]
FACILITIES  = ["City Hospital", "Rural Clinic A", "Rural Clinic B", "District Med", "Pharmacy Hub"]
RISK_LEVELS = ["Low", "Medium", "High", "Critical"]


@st.cache_data
def load_trend_data() -> list[dict]:
    rng = random.Random(42)
    return [
        {
            "Month":             m,
            "Ghost Stock ($K)":  rng.randint(80, 320),
            "Expired Units":     rng.randint(200, 900),
            "Phantom Orders":    rng.randint(10, 80),
            "Recovery Rate (%)": round(rng.uniform(55, 90), 1),
        }
        for m in MONTHS
    ]


@st.cache_data
def load_category_data() -> list[dict]:
    rng = random.Random(42)
    return [
        {
            "Category":         cat,
            "Ghost Value ($K)": rng.randint(50, 300),
            "Units Affected":   rng.randint(100, 800),
            "Ghost Score":      rng.randint(20, 95),
            "Risk Level":       rng.choice(RISK_LEVELS),
        }
        for cat in CATEGORIES
    ]


@st.cache_data
def load_facility_data() -> list[dict]:
    rng = random.Random(42)
    base = datetime.date(2024, 1, 1)
    return [
        {
            "Facility":         fac,
            "Ghost Stock ($K)": rng.randint(30, 200),
            "Compliance (%)":   round(rng.uniform(60, 98), 1),
            "Ghost Score":      rng.randint(10, 90),
            "Last Audit":       (base + datetime.timedelta(days=rng.randint(0, 299))).strftime("%Y-%m-%d"),
        }
        for fac in FACILITIES
    ]


trend_data    = load_trend_data()
cat_data      = load_category_data()
facility_data = load_facility_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
sidebar_header("Ghost Stock", "Healthcare Supply Chain")

st.sidebar.markdown("**Filter by Category**")
sel_cats = st.sidebar.multiselect("Categories", CATEGORIES, default=CATEGORIES)

st.sidebar.markdown("**Filter by Risk Level**")
sel_risk = st.sidebar.multiselect("Risk", RISK_LEVELS, default=RISK_LEVELS)

st.sidebar.markdown("**Date Range**")
month_range = st.sidebar.select_slider(
    "Months", options=MONTHS, value=(MONTHS[0], MONTHS[-1])
)

st.sidebar.markdown("---")

use_sample = st.sidebar.checkbox(
    "▶ Run sample data through detection engine",
    value=False,
    key="use_sample_stock",
)

uploaded_file = st.sidebar.file_uploader(
    "Upload stock CSV",
    type=["csv"],
    key="stock_csv_upload",
    help=(
        "CSV must have columns: batch, medicine, received, issued, "
        "expiry_date, issue_date, issued_by  (matches config.json roles)"
    ),
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<div style='font-size:0.72rem;opacity:0.4;'>Skeleton Crew v0.1 · Healthcare</div>",
    unsafe_allow_html=True,
)

# ── Filter seed data ──────────────────────────────────────────────────────────
filt_cat = [
    r for r in cat_data
    if r["Category"] in sel_cats and r["Risk Level"] in sel_risk
]
start_idx  = MONTHS.index(month_range[0])
end_idx    = MONTHS.index(month_range[1]) + 1
filt_trend = trend_data[start_idx:end_idx]

# ── Main header ───────────────────────────────────────────────────────────────
st.markdown(
    f"""
    <div style="margin-bottom:1.4rem;">
        <span style="font-size:2.2rem;font-weight:800;color:{c['accent']};">💊 Ghost Stock</span>
        <span style="font-size:1rem;color:{c['subtext']};margin-left:1rem;">
            Healthcare Supply Chain Intelligence
        </span>
    </div>
    """,
    unsafe_allow_html=True,
)

# ── KPI row (seed data) ───────────────────────────────────────────────────────
section_header("Key Metrics", "🩺")
k1, k2, k3, k4 = st.columns(4)

total_ghost = sum(r["Ghost Value ($K)"] for r in filt_cat)
total_units = sum(r["Units Affected"] for r in filt_cat)
avg_score   = int(sum(r["Ghost Score"] for r in filt_cat) / len(filt_cat)) if filt_cat else 0
recovery    = round(sum(r["Recovery Rate (%)"] for r in filt_trend) / len(filt_trend), 1) if filt_trend else 0.0

with k1:
    ghost_scorecard("Ghost Stock Value", f"${total_ghost}K", "+8% MoM", score=avg_score, positive_delta=False)
with k2:
    ghost_scorecard("Units Affected", f"{total_units:,}", "-3% MoM", positive_delta=True)
with k3:
    ghost_scorecard("Avg Ghost Score", f"{avg_score}/100", "↑ 5 pts", score=avg_score, positive_delta=False)
with k4:
    ghost_scorecard("Recovery Rate", f"{recovery}%", "+2.1%", positive_delta=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Trend charts ──────────────────────────────────────────────────────────────
section_header("Monthly Trends", "📈")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown(
        line_chart(
            filt_trend, x="Month",
            y=["Ghost Stock ($K)", "Phantom Orders"],
            title="Ghost Stock Value vs Phantom Orders",
            theme="healthcare",
        ),
        unsafe_allow_html=True,
    )

with col_b:
    st.markdown(
        line_chart(
            filt_trend, x="Month",
            y=["Expired Units", "Recovery Rate (%)"],
            title="Expired Units & Recovery Rate",
            colors=[c["negative"], c["positive"]],
            theme="healthcare",
        ),
        unsafe_allow_html=True,
    )

# ── Category breakdown ────────────────────────────────────────────────────────
section_header("Category Breakdown", "🏷️")
col_c, col_d = st.columns([3, 2])

with col_c:
    st.markdown(
        bar_chart(
            filt_cat, x="Category", y="Ghost Value ($K)",
            color_col="Risk Level",
            title="Ghost Stock Value by Category",
            theme="healthcare",
        ),
        unsafe_allow_html=True,
    )

with col_d:
    if filt_cat:
        st.markdown(
            donut_chart(
                labels=[r["Category"] for r in filt_cat],
                values=[r["Ghost Value ($K)"] for r in filt_cat],
                title="Category Share",
                theme="healthcare",
            ),
            unsafe_allow_html=True,
        )
    else:
        st.info("No data matches the current filters.")

# ── Scatter ───────────────────────────────────────────────────────────────────
section_header("Risk Intelligence", "🎯")
st.markdown(
    scatter_chart(
        filt_cat,
        x="Ghost Value ($K)", y="Units Affected",
        size="Ghost Score", color="Risk Level",
        title="Ghost Value vs Units Affected (bubble = Ghost Score)",
        theme="healthcare",
    ),
    unsafe_allow_html=True,
)

# ── Facility table ────────────────────────────────────────────────────────────
section_header("Facility Audit Status", "🏥")
sorted_fac = sorted(facility_data, key=lambda r: r["Ghost Score"], reverse=True)
st.markdown(html_table(sorted_fac), unsafe_allow_html=True)


# ═════════════════════════════════════════════════════════════════════════════
# REAL DETECTION ENGINE SECTION
# ═════════════════════════════════════════════════════════════════════════════

def _run_pipeline(csv_source) -> dict:
    """Call core.analyze.analyze() and return structured result dict."""
    return analyze(APP_DIR, csv_source=csv_source)


def _score_color(score: int) -> str:
    if score >= 75:
        return c["negative"]
    if score >= 60:
        return c["warning"]
    return c["positive"]


def _render_pipeline_results(result: dict):
    """Render Ghost Score cards, charts, table, and download button from pipeline output."""
    rows = result.get("rows", [])
    total      = result.get("total_rows", 0)
    n_ghosts   = result.get("ghosts_found", 0)
    ghost_rate = round(n_ghosts / total * 100, 1) if total else 0.0

    # --- KPI strip ---
    section_header("Ghost Detection Results", "👻")
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        ghost_scorecard("Records Scanned", str(total))
    with p2:
        ghost_scorecard("Ghosts Detected", str(n_ghosts), positive_delta=False)
    with p3:
        ghost_scorecard("Ghost Rate", f"{ghost_rate}%", positive_delta=False)
    max_score = max((r["ghost_score"] for r in rows), default=0)
    with p4:
        ghost_scorecard("Highest Ghost Score", f"{max_score}/100", positive_delta=False)

    st.markdown("<br>", unsafe_allow_html=True)

    # Benchmark metrics (if truth column present in CSV)
    bench = result.get("benchmark")
    if bench:
        section_header("Benchmark vs Ground Truth", "📐")
        hybrid = bench.get("hybrid", {})
        rules  = bench.get("rules_only", {})
        ml     = bench.get("ml_only", {})
        b1, b2, b3, b4 = st.columns(4)
        with b1:
            ghost_scorecard("Hybrid Precision", f"{hybrid.get('precision', 0):.2f}")
        with b2:
            ghost_scorecard("Hybrid Recall", f"{hybrid.get('recall', 0):.2f}")
        with b3:
            ghost_scorecard("Rules Precision", f"{rules.get('precision', 0):.2f}")
        with b4:
            ghost_scorecard("ML Recall", f"{ml.get('recall', 0):.2f}")
        st.markdown("<br>", unsafe_allow_html=True)

    # --- Score distribution bar chart ---
    section_header("Score Distribution", "📊")
    bands = {"0–20": 0, "21–40": 0, "41–59": 0, "60–74": 0, "75–89": 0, "90–100": 0}
    for r in rows:
        s = r["ghost_score"]
        if s <= 20:   bands["0–20"]   += 1
        elif s <= 40: bands["21–40"]  += 1
        elif s <= 59: bands["41–59"]  += 1
        elif s <= 74: bands["60–74"]  += 1
        elif s <= 89: bands["75–89"]  += 1
        else:         bands["90–100"] += 1

    band_rows = [{"Band": k, "Count": v} for k, v in bands.items()]
    st.markdown(
        bar_chart(band_rows, x="Band", y="Count",
                  title="Records by Ghost Score Band", theme="healthcare"),
        unsafe_allow_html=True,
    )

    # --- Rule hit breakdown ---
    section_header("Rule Hit Breakdown", "🔍")
    rule_counts: dict[str, int] = {}
    ml_flagged = 0
    for r in rows:
        for rule in r.get("rule_hits", []):
            rule_counts[rule] = rule_counts.get(rule, 0) + 1
        if r.get("ml_flag"):
            ml_flagged += 1

    rule_rows = [{"Rule": k, "Hits": v} for k, v in sorted(rule_counts.items(), key=lambda x: -x[1])]
    if rule_rows:
        col_r1, col_r2 = st.columns([3, 2])
        with col_r1:
            st.markdown(
                bar_chart(rule_rows, x="Rule", y="Hits",
                          title="Hits per Rule", theme="healthcare"),
                unsafe_allow_html=True,
            )
        with col_r2:
            donut_labels  = [r["Rule"] for r in rule_rows] + (["ML Anomaly"] if ml_flagged else [])
            donut_values  = [r["Hits"] for r in rule_rows] + ([ml_flagged] if ml_flagged else [])
            st.markdown(
                donut_chart(donut_labels, donut_values,
                            title="Detection Source Mix", theme="healthcare"),
                unsafe_allow_html=True,
            )

    # --- Detailed rows table (ghosts only) ---
    ghost_rows = [r for r in rows if r["ghost_score"] >= 60]
    if ghost_rows:
        section_header("Flagged Ghost Records", "🚩")

        table_rows = []
        for r in ghost_rows:
            row = {}
            # Include original data columns
            for k, v in r["data"].items():
                row[k] = v
            row["ghost_score"] = r["ghost_score"]
            row["ml_flag"]     = "✓" if r["ml_flag"] else ""
            row["reasons"]     = " | ".join(r["reasons"]) if r["reasons"] else ""
            table_rows.append(row)

        # Colour-code ghost score column via inline HTML
        score_html_rows = []
        for row in table_rows:
            score_val = row.get("ghost_score", 0)
            colored_score = (
                f'<span style="color:{_score_color(score_val)};font-weight:700;">'
                f'{score_val}</span>'
            )
            display = {k: (colored_score if k == "ghost_score" else str(v)) for k, v in row.items()}
            score_html_rows.append(display)

        st.markdown(
            html_table(score_html_rows, sort_key="ghost_score"),
            unsafe_allow_html=True,
        )
    else:
        st.success("✅ No ghost records detected in this dataset.")

    # --- Download audit report ---
    section_header("Export", "📤")

    export_rows = []
    for r in rows:
        row_out = dict(r["data"])
        row_out["ghost_score"]  = r["ghost_score"]
        row_out["ml_flag"]      = r["ml_flag"]
        row_out["rule_hits"]    = "; ".join(r.get("rule_hits", []))
        row_out["reasons"]      = " | ".join(r.get("reasons", []))
        row_out["ghost_status"] = "GHOST" if r["ghost_score"] >= 60 else "Clean"
        export_rows.append(row_out)

    download_csv_button(
        rows=export_rows,
        filename="ghost_stock_audit_report.csv",
        label="⬇ Download Ghost Audit Report (CSV)",
        theme="healthcare",
    )


# ── Trigger pipeline on upload or sample button ───────────────────────────────
st.markdown("<br>", unsafe_allow_html=True)

if uploaded_file is not None:
    section_header("Uploaded CSV Analysis", "📂")
    with st.spinner("Running Ghost detection pipeline…"):
        try:
            result = _run_pipeline(uploaded_file)
            _render_pipeline_results(result)
        except Exception as exc:
            st.error(f"Pipeline error: {exc}")
            st.exception(exc)

elif use_sample:
    section_header("Sample Data Analysis", "🧪")
    st.info(f"Running detection on built-in sample_data.csv ({APP_DIR}/sample_data.csv)")
    with st.spinner("Running Ghost detection pipeline…"):
        try:
            result = _run_pipeline(None)   # None → falls back to sample_data.csv
            _render_pipeline_results(result)
        except Exception as exc:
            st.error(f"Pipeline error: {exc}")
            st.exception(exc)

else:
    st.markdown(
        f"""
        <div style="background:{c['surface']};border:1px solid {c['border']};
                    border-radius:10px;padding:1.2rem 1.6rem;">
            <div style="font-size:1rem;font-weight:700;color:{c['accent']};">
                📂 Upload a Stock CSV or use sample data to run real detection
            </div>
            <div style="font-size:0.85rem;color:{c['subtext']};margin-top:0.4rem;">
                Use the uploader in the sidebar, or tick
                <strong>▶ Run sample data</strong> to see the full Ghost Score
                pipeline in action.<br>
                CSV must contain columns:
                <code>batch, medicine, received, issued, expiry_date, issue_date, issued_by</code>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
