"""
ghost-claims/app.py
Skeleton Crew — Agriculture Ghost Claims Dashboard
Accent: Amber  |  Theme: "agriculture"

Tracks ghost/fraudulent insurance claims in the agriculture sector.
Run with:  streamlit run apps/ghost-claims/app.py  (from project root)

The uploaded/sample CSV is passed to the real core.analyze pipeline which
runs all configured rules + ML scoring and returns structured Ghost Scores.

Zero extra C-extension dependencies: pandas/numpy usage is confined to core/
which degrades gracefully when Windows Device Guard blocks unsigned DLLs.
"""

import sys
import os
import random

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
    heatmap_chart,
    scatter_chart,
    html_table,
    csv_uploader,
    download_csv_button,
)
from core.analyze import analyze

# ── App directory (needed by analyze()) ──────────────────────────────────────
APP_DIR = _HERE

# ── Page setup ───────────────────────────────────────────────────────────────
c = apply_theme("agriculture", page_title="Ghost Claims | Agriculture")

# ── Demo seed constants ───────────────────────────────────────────────────────
MONTHS   = ["Jan 2024","Feb 2024","Mar 2024","Apr 2024","May 2024","Jun 2024",
            "Jul 2024","Aug 2024","Sep 2024","Oct 2024","Nov 2024","Dec 2024"]
SEASONS  = ["Kharif", "Rabi", "Zaid"]
CROPS    = ["Wheat", "Rice", "Maize", "Cotton", "Soybean", "Sugarcane"]
REGIONS  = ["North", "South", "East", "West", "Central"]
PERIL    = ["Drought", "Flood", "Pest", "Hail", "Fire", "Frost"]
STATUSES = ["Under Review", "Confirmed Ghost", "Cleared", "Flagged"]


@st.cache_data
def load_trend_data() -> list[dict]:
    rng = random.Random(7)
    return [
        {
            "Month":             m,
            "Ghost Claims ($M)": round(rng.uniform(0.5, 4.2), 2),
            "Total Claims ($M)": round(rng.uniform(5, 20), 2),
            "Claims Filed":      rng.randint(300, 1800),
            "Ghost Rate (%)":    round(rng.uniform(3, 22), 1),
        }
        for m in MONTHS
    ]


@st.cache_data
def load_crop_data() -> list[dict]:
    rng = random.Random(7)
    return [
        {
            "Crop":              crop,
            "Ghost Claims ($M)": round(rng.uniform(0.2, 3.5), 2),
            "Claims Count":      rng.randint(50, 600),
            "Avg Claim ($K)":    round(rng.uniform(5, 80), 1),
            "Ghost Score":       rng.randint(15, 92),
            "Season":            rng.choice(SEASONS),
            "Status":            rng.choice(STATUSES),
        }
        for crop in CROPS
    ]


@st.cache_data
def load_region_peril_data() -> list[dict]:
    rng = random.Random(7)
    return [
        {"Region": region, "Peril": peril, "Ghost Claims": rng.randint(5, 180)}
        for region in REGIONS
        for peril in PERIL
    ]


@st.cache_data
def load_adjuster_data() -> list[dict]:
    rng = random.Random(7)
    return [
        {
            "Adjuster":       f"Agent-{i:03d}",
            "Claims Handled": rng.randint(50, 300),
            "Ghost Flagged":  rng.randint(2, 60),
            "Ghost Score":    rng.randint(10, 85),
            "Accuracy (%)":   round(rng.uniform(70, 99), 1),
        }
        for i in range(1, 11)
    ]


trend_data = load_trend_data()
crop_data  = load_crop_data()
heat_data  = load_region_peril_data()
adj_data   = load_adjuster_data()

# ── Sidebar ───────────────────────────────────────────────────────────────────
sidebar_header("Ghost Claims", "Agriculture Insurance")

st.sidebar.markdown("**Filter by Crop**")
sel_crops = st.sidebar.multiselect("Crops", CROPS, default=CROPS)

st.sidebar.markdown("**Filter by Season**")
sel_seasons = st.sidebar.multiselect("Season", SEASONS, default=SEASONS)

st.sidebar.markdown("**Filter by Status**")
sel_status = st.sidebar.multiselect("Claim Status", STATUSES, default=STATUSES)

st.sidebar.markdown("**Date Range**")
month_range = st.sidebar.select_slider(
    "Months", options=MONTHS, value=(MONTHS[0], MONTHS[-1])
)

st.sidebar.markdown("---")

use_sample = st.sidebar.checkbox(
    "▶ Run sample data through detection engine",
    value=False,
    key="use_sample_claims",
)

uploaded_file = st.sidebar.file_uploader(
    "Upload claims CSV",
    type=["csv"],
    key="claims_csv_upload",
    help=(
        "CSV must have columns: farmer_id, claim_date, claim_amount, land_area, "
        "approved_by  (matches config.json roles)"
    ),
)

st.sidebar.markdown("---")
st.sidebar.markdown(
    "<div style='font-size:0.72rem;opacity:0.4;'>Skeleton Crew v0.1 · Agriculture</div>",
    unsafe_allow_html=True,
)

# ── Filter seed data ──────────────────────────────────────────────────────────
filt_crop = [
    r for r in crop_data
    if r["Crop"] in sel_crops and r["Season"] in sel_seasons and r["Status"] in sel_status
]
start_idx  = MONTHS.index(month_range[0])
end_idx    = MONTHS.index(month_range[1]) + 1
filt_trend = trend_data[start_idx:end_idx]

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

# ── KPI row (seed data) ───────────────────────────────────────────────────────
section_header("Key Metrics", "📊")
k1, k2, k3, k4 = st.columns(4)

total_ghost  = round(sum(r["Ghost Claims ($M)"] for r in filt_crop), 2)
total_claims = sum(r["Claims Count"] for r in filt_crop)
avg_score    = int(sum(r["Ghost Score"] for r in filt_crop) / len(filt_crop)) if filt_crop else 0
ghost_rate   = round(sum(r["Ghost Rate (%)"] for r in filt_trend) / len(filt_trend), 1) if filt_trend else 0.0

with k1:
    ghost_scorecard("Ghost Claims Value", f"${total_ghost}M", "+14% YoY",
                    score=avg_score, positive_delta=False)
with k2:
    ghost_scorecard("Total Claims Filed", f"{total_claims:,}", "+6% MoM",
                    positive_delta=False)
with k3:
    ghost_scorecard("Avg Ghost Score", f"{avg_score}/100", "↑ 7 pts",
                    score=avg_score, positive_delta=False)
with k4:
    ghost_scorecard("Ghost Rate", f"{ghost_rate}%", "-1.2%", positive_delta=True)

st.markdown("<br>", unsafe_allow_html=True)

# ── Trend charts ──────────────────────────────────────────────────────────────
section_header("Monthly Trends", "📅")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown(
        line_chart(
            filt_trend, x="Month",
            y=["Ghost Claims ($M)", "Total Claims ($M)"],
            title="Ghost vs Total Claims ($M)",
            colors=[c["accent"], c["subtext"]],
            theme="agriculture",
        ),
        unsafe_allow_html=True,
    )

with col_b:
    st.markdown(
        line_chart(
            filt_trend, x="Month",
            y=["Ghost Rate (%)", "Claims Filed"],
            title="Ghost Rate (%) & Volume",
            colors=[c["negative"], c["warning"]],
            theme="agriculture",
        ),
        unsafe_allow_html=True,
    )

# ── Crop breakdown ────────────────────────────────────────────────────────────
section_header("Crop Breakdown", "🌱")
col_c, col_d = st.columns([3, 2])

with col_c:
    st.markdown(
        bar_chart(
            filt_crop, x="Crop", y="Ghost Claims ($M)",
            color_col="Status",
            title="Ghost Claims by Crop",
            theme="agriculture",
        ),
        unsafe_allow_html=True,
    )

with col_d:
    if filt_crop:
        st.markdown(
            donut_chart(
                labels=[r["Crop"] for r in filt_crop],
                values=[r["Ghost Claims ($M)"] for r in filt_crop],
                title="Crop Share of Ghost Claims",
                theme="agriculture",
            ),
            unsafe_allow_html=True,
        )
    else:
        st.info("No data matches the current filters.")

# ── Region × Peril heatmap ────────────────────────────────────────────────────
section_header("Region × Peril Heatmap", "🗺️")
st.markdown(
    heatmap_chart(
        heat_data, x="Peril", y="Region", z="Ghost Claims",
        title="Ghost Claims Intensity: Region × Peril",
        theme="agriculture",
    ),
    unsafe_allow_html=True,
)

# ── Scatter ───────────────────────────────────────────────────────────────────
section_header("Risk Profiling", "🎯")
st.markdown(
    scatter_chart(
        filt_crop,
        x="Avg Claim ($K)", y="Ghost Score",
        size="Claims Count", color="Season",
        title="Average Claim Size vs Ghost Score (bubble = volume)",
        theme="agriculture",
    ),
    unsafe_allow_html=True,
)

# ── Adjuster performance ──────────────────────────────────────────────────────
section_header("Adjuster Performance", "🕵️")

top_flagger  = max(adj_data, key=lambda r: r["Ghost Flagged"])
top_accurate = max(adj_data, key=lambda r: r["Accuracy (%)"])

col_e, col_f = st.columns([2, 3])
with col_e:
    ghost_scorecard("Top Ghost Flagger", top_flagger["Adjuster"],
                    f"{top_flagger['Ghost Flagged']} flags", positive_delta=True)
    ghost_scorecard("Highest Accuracy", top_accurate["Adjuster"],
                    f"{top_accurate['Accuracy (%)']:.1f}%", positive_delta=True)

with col_f:
    sorted_adj = sorted(adj_data, key=lambda r: r["Ghost Score"], reverse=True)
    st.markdown(html_table(sorted_adj), unsafe_allow_html=True)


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
    """Render Ghost Score KPIs, charts, duplicate callout, table, and download."""
    rows     = result.get("rows", [])
    total    = result.get("total_rows", 0)
    n_ghosts = result.get("ghosts_found", 0)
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

    # Benchmark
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

    # --- Score distribution ---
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
                  title="Records by Ghost Score Band", theme="agriculture"),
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
                          title="Hits per Rule", theme="agriculture"),
                unsafe_allow_html=True,
            )
        with col_r2:
            donut_labels = [r["Rule"] for r in rule_rows] + (["ML Anomaly"] if ml_flagged else [])
            donut_values = [r["Hits"] for r in rule_rows] + ([ml_flagged] if ml_flagged else [])
            st.markdown(
                donut_chart(donut_labels, donut_values,
                            title="Detection Source Mix", theme="agriculture"),
                unsafe_allow_html=True,
            )

    # --- Duplicate farmer callout ---
    # Collect farmer_ids (the "id" role column) that appear in multiple ghost rows
    farmer_counts: dict[str, int] = {}
    for r in rows:
        fid = str(r["data"].get("farmer_id") or r["data"].get("id", ""))
        if fid:
            farmer_counts[fid] = farmer_counts.get(fid, 0) + 1
    dup_farmers = sorted(fid for fid, cnt in farmer_counts.items() if cnt > 1)
    if dup_farmers:
        dup_str = ", ".join(dup_farmers)
        st.markdown(
            f"""
            <div style="background:{c['accent_dim']};border:1px solid {c['accent']};
                        border-radius:8px;padding:0.9rem 1.2rem;margin-bottom:0.8rem;">
                <span style="font-weight:700;color:{c['accent']};">
                    ⚠ Duplicate Farmer IDs detected
                </span>
                <div style="font-size:0.82rem;color:{c['text']};margin-top:0.3rem;">
                    {dup_str}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    # --- Flagged records table ---
    ghost_rows = [r for r in rows if r["ghost_score"] >= 60]
    if ghost_rows:
        section_header("Flagged Ghost Claims", "🚩")

        table_rows = []
        for r in ghost_rows:
            row = {}
            for k, v in r["data"].items():
                row[k] = v
            row["ghost_score"] = r["ghost_score"]
            row["ml_flag"]     = "✓" if r["ml_flag"] else ""
            row["reasons"]     = " | ".join(r["reasons"]) if r["reasons"] else ""
            table_rows.append(row)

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
        st.success("✅ No ghost claims detected in this dataset.")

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
        # Duplicate alert column
        fid = str(r["data"].get("farmer_id") or r["data"].get("id", ""))
        row_out["duplicate_alert"] = "DUPLICATE FARMER" if fid in dup_farmers else ""
        export_rows.append(row_out)

    download_csv_button(
        rows=export_rows,
        filename="ghost_claims_audit_report.csv",
        label="⬇ Download Ghost Audit Report (CSV)",
        theme="agriculture",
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
                📂 Upload a Claims CSV or use sample data to run real detection
            </div>
            <div style="font-size:0.85rem;color:{c['subtext']};margin-top:0.4rem;">
                Use the uploader in the sidebar, or tick
                <strong>▶ Run sample data</strong> to see the full Ghost Score
                pipeline in action.<br>
                CSV must contain columns:
                <code>farmer_id, claim_date, claim_amount, land_area, approved_by</code>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
