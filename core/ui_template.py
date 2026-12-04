"""
core/ui_template.py
Shared Skeleton Crew dashboard shell.
Provides theming helpers, ghost score cards, reusable chart builders,
a CSV uploader, and a CSV download button that every Skeleton Crew app imports.

Zero C-extension dependencies: no pandas, no numpy, no plotly.
Charts are rendered as inline SVG / HTML via st.markdown.
CSV I/O uses only the built-in csv and io modules.
"""

import csv
import io
import math
import streamlit as st
from typing import Literal

# ──────────────────────────────────────────────
# Palette registry
# ──────────────────────────────────────────────
THEMES = {
    "ghost": {
        "bg":           "#0d0d0f",
        "surface":      "#16161a",
        "border":       "#2a2a35",
        "text":         "#e8e8f0",
        "subtext":      "#7a7a90",
        "accent":       "#7f5af0",
        "accent_dim":   "#2d1f6e",
        "positive":     "#2cb67d",
        "negative":     "#ef4565",
        "warning":      "#f4c430",
        "chart_bg":     "#0d0d0f",
    },
    "healthcare": {
        "bg":           "#050f0a",
        "surface":      "#0a1a12",
        "border":       "#1a3326",
        "text":         "#d8f0e4",
        "subtext":      "#5a9070",
        "accent":       "#2cb67d",
        "accent_dim":   "#0d3320",
        "positive":     "#52e09c",
        "negative":     "#ef4565",
        "warning":      "#f4c430",
        "chart_bg":     "#050f0a",
    },
    "agriculture": {
        "bg":           "#0f0a00",
        "surface":      "#1a1200",
        "border":       "#332600",
        "text":         "#f0e8d0",
        "subtext":      "#907840",
        "accent":       "#f4a020",
        "accent_dim":   "#3d2800",
        "positive":     "#f4c430",
        "negative":     "#ef4565",
        "warning":      "#ff6b35",
        "chart_bg":     "#0f0a00",
    },
}

ThemeName = Literal["ghost", "healthcare", "agriculture"]

# Default series colour cycle (index → hex)
_SERIES_COLORS = ["accent", "positive", "warning", "negative", "subtext"]


def _series_color(c: dict, index: int) -> str:
    key = _SERIES_COLORS[index % len(_SERIES_COLORS)]
    return c[key]


# ──────────────────────────────────────────────
# Page bootstrap
# ──────────────────────────────────────────────
def apply_theme(theme: ThemeName = "ghost", page_title: str = "Skeleton Crew") -> dict:
    """
    Call once at the top of each app.
    Sets Streamlit page config + injects custom CSS.
    Returns the colour dict for downstream use.
    """
    c = THEMES[theme]

    st.set_page_config(
        page_title=page_title,
        page_icon="💀",
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        f"""
        <style>
        /* ── Root & body ───────────────────────── */
        html, body, [data-testid="stAppViewContainer"] {{
            background-color: {c['bg']};
            color: {c['text']};
            font-family: 'Segoe UI', system-ui, sans-serif;
        }}
        [data-testid="stSidebar"] {{
            background-color: {c['surface']};
            border-right: 1px solid {c['border']};
        }}
        [data-testid="stSidebar"] * {{
            color: {c['text']} !important;
        }}

        /* ── Headers ───────────────────────────── */
        h1, h2, h3, h4, h5, h6 {{
            color: {c['accent']} !important;
            letter-spacing: 0.03em;
        }}
        .block-container {{
            padding-top: 1.5rem;
            padding-bottom: 2rem;
        }}

        /* ── Metric / score-card shell ─────────── */
        [data-testid="metric-container"] {{
            background: {c['surface']};
            border: 1px solid {c['border']};
            border-radius: 10px;
            padding: 1rem 1.2rem;
        }}
        [data-testid="stMetricLabel"] {{
            color: {c['subtext']} !important;
            font-size: 0.78rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }}
        [data-testid="stMetricValue"] {{
            color: {c['text']} !important;
            font-size: 2rem;
            font-weight: 700;
        }}
        [data-testid="stMetricDelta"] {{
            font-size: 0.85rem;
        }}

        /* ── Dividers ───────────────────────────── */
        hr {{
            border-color: {c['border']};
        }}

        /* ── Buttons ────────────────────────────── */
        .stButton > button {{
            background: {c['accent_dim']};
            color: {c['accent']};
            border: 1px solid {c['accent']};
            border-radius: 6px;
            transition: background 0.2s;
        }}
        .stButton > button:hover {{
            background: {c['accent']};
            color: {c['bg']};
        }}

        /* ── Selectbox / inputs ─────────────────── */
        .stSelectbox > div, .stMultiSelect > div {{
            background: {c['surface']};
            border-color: {c['border']};
            color: {c['text']};
        }}

        /* ── Ghost score-card custom component ─── */
        .ghost-card {{
            background: {c['surface']};
            border: 1px solid {c['border']};
            border-radius: 12px;
            padding: 1.1rem 1.4rem;
            margin-bottom: 0.6rem;
        }}
        .ghost-card-label {{
            color: {c['subtext']};
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            margin-bottom: 0.25rem;
        }}
        .ghost-card-value {{
            color: {c['text']};
            font-size: 1.9rem;
            font-weight: 700;
            line-height: 1;
        }}
        .ghost-card-delta-pos {{
            color: {c['positive']};
            font-size: 0.82rem;
            margin-top: 0.3rem;
        }}
        .ghost-card-delta-neg {{
            color: {c['negative']};
            font-size: 0.82rem;
            margin-top: 0.3rem;
        }}
        .ghost-score-ring {{
            font-size: 0.7rem;
            color: {c['accent']};
            border: 1px solid {c['accent']};
            border-radius: 50px;
            padding: 1px 7px;
            margin-left: 6px;
            vertical-align: middle;
        }}

        /* ── SVG chart wrapper ──────────────────── */
        .sc-chart {{
            background: {c['chart_bg']};
            border: 1px solid {c['border']};
            border-radius: 10px;
            padding: 0.5rem;
            margin-bottom: 0.8rem;
        }}

        /* ── Ghost HTML table ───────────────────── */
        .ghost-table {{
            width: 100%;
            border-collapse: collapse;
            font-size: 0.85rem;
            background: {c['surface']};
            border: 1px solid {c['border']};
            border-radius: 8px;
            overflow: hidden;
        }}
        .ghost-table th {{
            background: {c['accent_dim']};
            color: {c['accent']};
            padding: 0.55rem 0.8rem;
            text-align: left;
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
        }}
        .ghost-table td {{
            padding: 0.5rem 0.8rem;
            border-top: 1px solid {c['border']};
            color: {c['text']};
        }}
        .ghost-table tr:hover td {{
            background: {c['border']};
        }}

        /* ── Scrollbar ──────────────────────────── */
        ::-webkit-scrollbar {{ width: 6px; height: 6px; }}
        ::-webkit-scrollbar-track {{ background: {c['bg']}; }}
        ::-webkit-scrollbar-thumb {{ background: {c['border']}; border-radius: 3px; }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    return c


# ──────────────────────────────────────────────
# Ghost score-card
# ──────────────────────────────────────────────
def ghost_scorecard(
    label: str,
    value: str,
    delta: str | None = None,
    score: int | None = None,
    positive_delta: bool = True,
    theme: ThemeName = "ghost",   # accepted but unused; CSS is global per page
) -> None:
    score_html = (
        f'<span class="ghost-score-ring">👻 {score}</span>' if score is not None else ""
    )
    delta_class = "ghost-card-delta-pos" if positive_delta else "ghost-card-delta-neg"
    delta_html = f'<div class="{delta_class}">{delta}</div>' if delta else ""
    st.markdown(
        f"""
        <div class="ghost-card">
            <div class="ghost-card-label">{label}{score_html}</div>
            <div class="ghost-card-value">{value}</div>
            {delta_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# Internal SVG helpers
# ──────────────────────────────────────────────
_W = 560   # SVG canvas width
_H = 260   # SVG canvas height
_PAD_L = 54
_PAD_R = 20
_PAD_T = 36
_PAD_B = 48


def _svg_open(title: str, c: dict, w: int = _W, h: int = _H) -> str:
    title_x = w // 2
    return (
        f'<div class="sc-chart">'
        f'<svg viewBox="0 0 {w} {h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:auto;">'
        f'<rect width="{w}" height="{h}" fill="{c["chart_bg"]}"/>'
        + (
            f'<text x="{title_x}" y="20" text-anchor="middle" '
            f'fill="{c["accent"]}" font-size="12" font-family="Segoe UI,sans-serif"'
            f' font-weight="600">{title}</text>'
            if title else ""
        )
    )


def _svg_close() -> str:
    return "</svg></div>"


def _axis_grid(
    c: dict,
    x_min: float, x_max: float,
    y_min: float, y_max: float,
    n_x: int = 5, n_y: int = 4,
) -> str:
    """Draw grid lines and axis tick labels; return SVG fragment."""
    out = []
    pw = _W - _PAD_L - _PAD_R
    ph = _H - _PAD_T - _PAD_B

    # Horizontal grid lines + y-axis labels
    for i in range(n_y + 1):
        frac = i / n_y
        gy = _PAD_T + ph * (1 - frac)
        val = y_min + (y_max - y_min) * frac
        label = f"{val:.0f}" if abs(val) >= 10 else f"{val:.1f}"
        out.append(
            f'<line x1="{_PAD_L}" y1="{gy:.1f}" x2="{_W - _PAD_R}" y2="{gy:.1f}" '
            f'stroke="{c["border"]}" stroke-width="1"/>'
        )
        out.append(
            f'<text x="{_PAD_L - 4}" y="{gy + 4:.1f}" text-anchor="end" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">'
            f'{label}</text>'
        )

    # Vertical grid lines + x-axis labels are added per-chart because labels vary
    return "".join(out)


def _to_svg_coords(
    xs: list, ys: list,
    x_min: float, x_max: float,
    y_min: float, y_max: float,
) -> list[tuple[float, float]]:
    pw = _W - _PAD_L - _PAD_R
    ph = _H - _PAD_T - _PAD_B
    pts = []
    x_range = x_max - x_min or 1
    y_range = y_max - y_min or 1
    for x, y in zip(xs, ys):
        sx = _PAD_L + (x - x_min) / x_range * pw
        sy = _PAD_T + ph - (y - y_min) / y_range * ph
        pts.append((sx, sy))
    return pts


# ──────────────────────────────────────────────
# Public chart builders
# ──────────────────────────────────────────────
def line_chart(
    rows: list[dict],
    x: str,
    y: list[str],
    title: str = "",
    colors: list[str] | None = None,
    theme: ThemeName = "ghost",
) -> str:
    """
    Multi-series SVG line chart.

    Parameters
    ----------
    rows   : List of dicts (the data table).
    x      : Key to use for the x-axis (labels, not numeric).
    y      : One or more keys to plot as separate series.
    title  : Chart title.
    colors : Optional hex colour per series; falls back to theme palette.
    theme  : Active theme key.

    Returns an HTML string; render with st.markdown(..., unsafe_allow_html=True).
    """
    c = THEMES[theme]
    if not rows:
        return f'<div class="sc-chart" style="padding:1rem;color:{c["subtext"]};">No data</div>'

    x_labels = [str(r[x]) for r in rows]
    n = len(x_labels)
    pw = _W - _PAD_L - _PAD_R
    ph = _H - _PAD_T - _PAD_B

    # Collect all y-values across all series to find global range
    all_vals = [float(r[col]) for r in rows for col in y if r[col] is not None]
    y_min = min(all_vals) if all_vals else 0
    y_max = max(all_vals) if all_vals else 1
    y_pad = (y_max - y_min) * 0.1 or 1
    y_min -= y_pad
    y_max += y_pad

    out = [_svg_open(title, c)]
    out.append(_axis_grid(c, 0, n - 1, y_min, y_max))

    # X-axis tick labels
    for i, lbl in enumerate(x_labels):
        sx = _PAD_L + (i / max(n - 1, 1)) * pw
        out.append(
            f'<text x="{sx:.1f}" y="{_H - _PAD_B + 14}" text-anchor="middle" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">'
            f'{lbl}</text>'
        )
        out.append(
            f'<line x1="{sx:.1f}" y1="{_PAD_T}" x2="{sx:.1f}" y2="{_H - _PAD_B}" '
            f'stroke="{c["border"]}" stroke-width="0.5" stroke-dasharray="3,3"/>'
        )

    # Series
    palette = colors or [_series_color(c, i) for i in range(len(y))]
    legend_items = []
    for si, col in enumerate(y):
        col_color = palette[si % len(palette)]
        xs_idx = list(range(n))
        ys_vals = [float(r[col]) for r in rows]
        pts = _to_svg_coords(xs_idx, ys_vals, 0, n - 1, y_min, y_max)
        polyline = " ".join(f"{px:.1f},{py:.1f}" for px, py in pts)
        out.append(
            f'<polyline points="{polyline}" fill="none" stroke="{col_color}" '
            f'stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>'
        )
        for px, py in pts:
            out.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="3.5" '
                f'fill="{col_color}" stroke="{c["chart_bg"]}" stroke-width="1"/>'
            )
        legend_items.append((col_color, col))

    # Legend
    lx = _PAD_L
    ly = _H - 10
    for color, name in legend_items:
        out.append(f'<rect x="{lx}" y="{ly - 7}" width="10" height="4" fill="{color}" rx="2"/>')
        out.append(
            f'<text x="{lx + 13}" y="{ly}" fill="{c["text"]}" '
            f'font-size="9" font-family="Segoe UI,sans-serif">{name}</text>'
        )
        lx += min(len(name) * 6 + 20, 150)

    out.append(_svg_close())
    return "".join(out)


def bar_chart(
    rows: list[dict],
    x: str,
    y: str,
    title: str = "",
    color_col: str | None = None,
    theme: ThemeName = "ghost",
) -> str:
    """
    Vertical bar chart. If color_col is given, each bar is coloured by its
    distinct value in that column.

    Returns an HTML string.
    """
    c = THEMES[theme]
    if not rows:
        return f'<div class="sc-chart" style="padding:1rem;color:{c["subtext"]};">No data</div>'

    x_labels = [str(r[x]) for r in rows]
    y_vals = [float(r[y]) for r in rows]
    n = len(rows)
    pw = _W - _PAD_L - _PAD_R
    ph = _H - _PAD_T - _PAD_B
    y_min = 0
    y_max = max(y_vals) if y_vals else 1
    y_max *= 1.1

    # Colour mapping for color_col
    if color_col:
        cats = list(dict.fromkeys(r[color_col] for r in rows))  # stable unique order
        cat_colors = {cat: _series_color(c, i) for i, cat in enumerate(cats)}
    else:
        cat_colors = None

    out = [_svg_open(title, c)]
    out.append(_axis_grid(c, 0, n, y_min, y_max))

    bar_w = pw / n * 0.65
    gap = pw / n

    for i, (row, lbl, val) in enumerate(zip(rows, x_labels, y_vals)):
        bar_color = cat_colors[row[color_col]] if cat_colors else c["accent"]
        bar_h = (val - y_min) / (y_max - y_min) * ph
        bx = _PAD_L + i * gap + (gap - bar_w) / 2
        by = _PAD_T + ph - bar_h

        out.append(
            f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bar_h:.1f}" '
            f'fill="{bar_color}" rx="3" opacity="0.88"/>'
        )
        # Value label above bar
        out.append(
            f'<text x="{bx + bar_w / 2:.1f}" y="{by - 3:.1f}" text-anchor="middle" '
            f'fill="{c["text"]}" font-size="8" font-family="Segoe UI,sans-serif">'
            f'{val:.1f}</text>'
        )
        # X-axis label
        out.append(
            f'<text x="{bx + bar_w / 2:.1f}" y="{_H - _PAD_B + 14}" text-anchor="middle" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">'
            f'{lbl}</text>'
        )

    # Legend for color_col
    if cat_colors:
        lx = _PAD_L
        ly = _H - 10
        for cat, col_hex in cat_colors.items():
            out.append(f'<rect x="{lx}" y="{ly - 7}" width="10" height="4" fill="{col_hex}" rx="2"/>')
            out.append(
                f'<text x="{lx + 13}" y="{ly}" fill="{c["text"]}" '
                f'font-size="9" font-family="Segoe UI,sans-serif">{cat}</text>'
            )
            lx += min(len(cat) * 6 + 20, 140)

    out.append(_svg_close())
    return "".join(out)


def donut_chart(
    labels: list,
    values: list,
    title: str = "",
    theme: ThemeName = "ghost",
) -> str:
    """
    SVG donut chart for proportion breakdowns.
    Returns an HTML string.
    """
    c = THEMES[theme]
    if not values or sum(values) == 0:
        return f'<div class="sc-chart" style="padding:1rem;color:{c["subtext"]};">No data</div>'

    size = 240
    cx = size // 2
    cy = size // 2 + 10
    r_outer = 85
    r_inner = 50

    total = sum(values)
    palette = [_series_color(c, i) for i in range(len(labels))]

    def polar(angle: float, radius: float) -> tuple[float, float]:
        a = math.radians(angle - 90)
        return cx + radius * math.cos(a), cy + radius * math.sin(a)

    out = [
        f'<div class="sc-chart">'
        f'<svg viewBox="0 0 {size + 160} {size}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:auto;">'
        f'<rect width="{size + 160}" height="{size}" fill="{c["chart_bg"]}"/>'
    ]
    if title:
        out.append(
            f'<text x="{(size + 160) // 2}" y="16" text-anchor="middle" '
            f'fill="{c["accent"]}" font-size="12" font-family="Segoe UI,sans-serif" '
            f'font-weight="600">{title}</text>'
        )

    start = 0.0
    for i, (lbl, val) in enumerate(zip(labels, values)):
        sweep = val / total * 360
        end = start + sweep
        large = 1 if sweep > 180 else 0
        x1, y1 = polar(start, r_outer)
        x2, y2 = polar(end, r_outer)
        xi1, yi1 = polar(end, r_inner)
        xi2, yi2 = polar(start, r_inner)
        path = (
            f"M {x1:.1f} {y1:.1f} "
            f"A {r_outer} {r_outer} 0 {large} 1 {x2:.1f} {y2:.1f} "
            f"L {xi1:.1f} {yi1:.1f} "
            f"A {r_inner} {r_inner} 0 {large} 0 {xi2:.1f} {yi2:.1f} Z"
        )
        out.append(
            f'<path d="{path}" fill="{palette[i]}" '
            f'stroke="{c["border"]}" stroke-width="1.5"/>'
        )
        start = end

    # Centre label
    out.append(
        f'<text x="{cx}" y="{cy - 6}" text-anchor="middle" '
        f'fill="{c["text"]}" font-size="11" font-family="Segoe UI,sans-serif" font-weight="700">'
        f'{len(labels)} items</text>'
    )
    out.append(
        f'<text x="{cx}" y="{cy + 10}" text-anchor="middle" '
        f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">total {total:.1f}</text>'
    )

    # Legend on the right
    lx = size + 10
    for i, (lbl, val) in enumerate(zip(labels, values)):
        ly = 30 + i * 18
        pct = val / total * 100
        out.append(f'<rect x="{lx}" y="{ly - 7}" width="10" height="10" fill="{palette[i]}" rx="2"/>')
        out.append(
            f'<text x="{lx + 14}" y="{ly + 2}" fill="{c["text"]}" '
            f'font-size="9" font-family="Segoe UI,sans-serif">'
            f'{lbl} ({pct:.0f}%)</text>'
        )

    out.append("</svg></div>")
    return "".join(out)


def heatmap_chart(
    rows: list[dict],
    x: str,
    y: str,
    z: str,
    title: str = "",
    theme: ThemeName = "ghost",
) -> str:
    """
    SVG heatmap from a list of dicts with keys x, y, z.
    Returns an HTML string.
    """
    c = THEMES[theme]
    if not rows:
        return f'<div class="sc-chart" style="padding:1rem;color:{c["subtext"]};">No data</div>'

    x_cats = list(dict.fromkeys(r[x] for r in rows))
    y_cats = list(dict.fromkeys(r[y] for r in rows))

    # Build lookup {(xi, yi): z_value}
    lookup: dict[tuple, float] = {}
    for r in rows:
        lookup[(r[x], r[y])] = float(r[z])

    z_vals = list(lookup.values())
    z_min = min(z_vals)
    z_max = max(z_vals) or 1

    nx = len(x_cats)
    ny = len(y_cats)
    cell_w = max(40, (_W - _PAD_L - _PAD_R) // nx)
    cell_h = max(24, (_H - _PAD_T - _PAD_B) // ny)
    svg_w = _PAD_L + nx * cell_w + _PAD_R
    svg_h = _PAD_T + ny * cell_h + _PAD_B

    def blend(t: float) -> str:
        """Interpolate from chart_bg → accent_dim → accent."""
        bg = c["chart_bg"].lstrip("#")
        ac = c["accent"].lstrip("#")
        dim = c["accent_dim"].lstrip("#")
        def _hex(h: str) -> tuple:
            return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        if t < 0.5:
            t2 = t * 2
            r0, g0, b0 = _hex(bg)
            r1, g1, b1 = _hex(dim)
        else:
            t2 = (t - 0.5) * 2
            r0, g0, b0 = _hex(dim)
            r1, g1, b1 = _hex(ac)
        rr = int(r0 + (r1 - r0) * t2)
        gg = int(g0 + (g1 - g0) * t2)
        bb = int(b0 + (b1 - b0) * t2)
        return f"#{rr:02x}{gg:02x}{bb:02x}"

    out = [
        f'<div class="sc-chart">'
        f'<svg viewBox="0 0 {svg_w} {svg_h}" xmlns="http://www.w3.org/2000/svg" '
        f'style="width:100%;height:auto;">'
        f'<rect width="{svg_w}" height="{svg_h}" fill="{c["chart_bg"]}"/>'
    ]
    if title:
        out.append(
            f'<text x="{svg_w // 2}" y="20" text-anchor="middle" '
            f'fill="{c["accent"]}" font-size="12" font-family="Segoe UI,sans-serif" '
            f'font-weight="600">{title}</text>'
        )

    for xi, xcat in enumerate(x_cats):
        bx = _PAD_L + xi * cell_w
        # Column header
        out.append(
            f'<text x="{bx + cell_w // 2}" y="{_PAD_T - 4}" text-anchor="middle" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">{xcat}</text>'
        )
        for yi, ycat in enumerate(y_cats):
            by = _PAD_T + yi * cell_h
            val = lookup.get((xcat, ycat), 0.0)
            t = (val - z_min) / (z_max - z_min)
            fill = blend(t)
            out.append(
                f'<rect x="{bx}" y="{by}" width="{cell_w - 1}" height="{cell_h - 1}" '
                f'fill="{fill}" rx="2"/>'
            )
            out.append(
                f'<text x="{bx + cell_w // 2}" y="{by + cell_h // 2 + 4}" '
                f'text-anchor="middle" fill="{c["text"]}" '
                f'font-size="8" font-family="Segoe UI,sans-serif">{int(val)}</text>'
            )

    # Row labels (y-axis)
    for yi, ycat in enumerate(y_cats):
        by = _PAD_T + yi * cell_h
        out.append(
            f'<text x="{_PAD_L - 4}" y="{by + cell_h // 2 + 4}" text-anchor="end" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">{ycat}</text>'
        )

    out.append("</svg></div>")
    return "".join(out)


def scatter_chart(
    rows: list[dict],
    x: str,
    y: str,
    size: str | None = None,
    color: str | None = None,
    title: str = "",
    theme: ThemeName = "ghost",
) -> str:
    """
    SVG bubble / scatter plot.
    Returns an HTML string.
    """
    c = THEMES[theme]
    if not rows:
        return f'<div class="sc-chart" style="padding:1rem;color:{c["subtext"]};">No data</div>'

    xs = [float(r[x]) for r in rows]
    ys = [float(r[y]) for r in rows]
    sizes = [float(r[size]) for r in rows] if size else [30.0] * len(rows)

    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    x_pad = (x_max - x_min) * 0.08 or 1
    y_pad = (y_max - y_min) * 0.08 or 1
    x_min -= x_pad; x_max += x_pad
    y_min -= y_pad; y_max += y_pad

    s_min, s_max = min(sizes), max(sizes)
    s_range = s_max - s_min or 1

    # Colour by category column
    if color:
        cats = list(dict.fromkeys(r[color] for r in rows))
        cat_colors = {cat: _series_color(c, i) for i, cat in enumerate(cats)}
    else:
        cat_colors = None

    out = [_svg_open(title, c)]
    out.append(_axis_grid(c, x_min, x_max, y_min, y_max))

    # X-axis ticks
    pw = _W - _PAD_L - _PAD_R
    ph = _H - _PAD_T - _PAD_B
    for i in range(6):
        frac = i / 5
        val = x_min + (x_max - x_min) * frac
        sx = _PAD_L + frac * pw
        out.append(
            f'<text x="{sx:.1f}" y="{_H - _PAD_B + 14}" text-anchor="middle" '
            f'fill="{c["subtext"]}" font-size="9" font-family="Segoe UI,sans-serif">'
            f'{val:.0f}</text>'
        )

    pts = _to_svg_coords(xs, ys, x_min, x_max, y_min, y_max)

    for i, (px, py) in enumerate(pts):
        r_val = 4 + (sizes[i] - s_min) / s_range * 14
        dot_color = cat_colors[rows[i][color]] if cat_colors else c["accent"]
        out.append(
            f'<circle cx="{px:.1f}" cy="{py:.1f}" r="{r_val:.1f}" '
            f'fill="{dot_color}" opacity="0.72" '
            f'stroke="{c["chart_bg"]}" stroke-width="1"/>'
        )

    # Legend
    if cat_colors:
        lx = _PAD_L
        ly = _H - 10
        for cat, col_hex in cat_colors.items():
            out.append(f'<circle cx="{lx + 5}" cy="{ly - 3}" r="4" fill="{col_hex}"/>')
            out.append(
                f'<text x="{lx + 13}" y="{ly}" fill="{c["text"]}" '
                f'font-size="9" font-family="Segoe UI,sans-serif">{cat}</text>'
            )
            lx += min(len(cat) * 6 + 22, 120)

    out.append(_svg_close())
    return "".join(out)


# ──────────────────────────────────────────────
# HTML table helper
# ──────────────────────────────────────────────
def html_table(rows: list[dict], sort_key: str | None = None, ascending: bool = False) -> str:
    """
    Render a list of dicts as a styled HTML table.
    Returns an HTML string; render with st.markdown(..., unsafe_allow_html=True).
    """
    if not rows:
        return "<p>No data</p>"
    if sort_key and sort_key in rows[0]:
        rows = sorted(rows, key=lambda r: r[sort_key], reverse=not ascending)
    headers = list(rows[0].keys())
    th_cells = "".join(f"<th>{h}</th>" for h in headers)
    body_rows = ""
    for row in rows:
        tds = "".join(f"<td>{row.get(h, '')}</td>" for h in headers)
        body_rows += f"<tr>{tds}</tr>"
    return (
        f'<div style="overflow-x:auto;">'
        f'<table class="ghost-table"><thead><tr>{th_cells}</tr></thead>'
        f'<tbody>{body_rows}</tbody></table></div>'
    )


# ──────────────────────────────────────────────
# CSV uploader (sidebar)
# ──────────────────────────────────────────────
def csv_uploader(
    label: str = "Upload CSV",
    sidebar_label: str | None = None,
    key: str = "csv_upload",
    theme: ThemeName = "ghost",
) -> list[dict] | None:
    """
    Render a CSV file-uploader widget.  Call this inside the sidebar block
    of each app — it places the widget there automatically.

    Parses the uploaded file with ``csv.DictReader`` (no pandas).
    Every value is kept as a string; numeric coercion is the caller's job.

    Parameters
    ----------
    label         : Widget label shown above the uploader.
    sidebar_label : Optional bold markdown header rendered above the widget.
    key           : Streamlit widget key (must be unique per page).
    theme         : Active theme, used for the info banner colour.

    Returns
    -------
    list[dict] | None
        Parsed rows on success, ``None`` when nothing has been uploaded yet.
        On a parse error an ``st.error`` is shown and ``None`` is returned.
    """
    c = THEMES[theme]
    if sidebar_label:
        st.sidebar.markdown(f"**{sidebar_label}**")

    uploaded = st.sidebar.file_uploader(
        label,
        type=["csv"],
        key=key,
        help="Upload a UTF-8 CSV file. The first row must be a header.",
    )
    if uploaded is None:
        return None

    try:
        text = uploaded.read().decode("utf-8-sig")   # strip BOM if present
        reader = csv.DictReader(io.StringIO(text))
        rows = [dict(r) for r in reader]
        if not rows:
            st.sidebar.warning("⚠️ The uploaded file has no data rows.")
            return None
        st.sidebar.markdown(
            f'<div style="font-size:0.75rem;color:{c["positive"]};">'
            f'✔ {len(rows)} rows loaded from <em>{uploaded.name}</em></div>',
            unsafe_allow_html=True,
        )
        return rows
    except Exception as exc:
        st.sidebar.error(f"Could not parse CSV: {exc}")
        return None


# ──────────────────────────────────────────────
# CSV download button
# ──────────────────────────────────────────────
def download_csv_button(
    rows: list[dict],
    filename: str = "ghost_audit_report.csv",
    label: str = "⬇ Download Ghost Audit Report (CSV)",
    theme: ThemeName = "ghost",
) -> None:
    """
    Render a Streamlit download button that serialises *rows* to CSV in-memory
    using ``csv.writer`` and streams the result to the browser.

    Parameters
    ----------
    rows     : Data to export — list of dicts with identical keys.
    filename : Suggested save-as filename sent to the browser.
    label    : Button face text.
    theme    : Active theme (used only for the surrounding caption style).
    """
    if not rows:
        st.info("No data to export.")
        return

    c = THEMES[theme]
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=list(rows[0].keys()), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    csv_bytes = buf.getvalue().encode("utf-8")

    st.download_button(
        label=label,
        data=csv_bytes,
        file_name=filename,
        mime="text/csv",
        help="Downloads the currently visible audit data as a UTF-8 CSV file.",
    )
    st.markdown(
        f'<div style="font-size:0.72rem;color:{c["subtext"]};margin-top:-0.4rem;">'
        f'{len(rows)} rows · UTF-8 CSV</div>',
        unsafe_allow_html=True,
    )


# ──────────────────────────────────────────────
# Sidebar helpers
# ──────────────────────────────────────────────
def sidebar_header(title: str, subtitle: str = "") -> None:
    st.sidebar.markdown(
        f"""
        <div style="padding: 0.5rem 0 1rem;">
            <div style="font-size: 2rem; text-align: center;">💀</div>
            <div style="text-align:center; font-weight:700; font-size:1.1rem;">{title}</div>
            <div style="text-align:center; font-size:0.75rem; opacity:0.5;">{subtitle}</div>
        </div>
        <hr style="margin:0 0 1rem;">
        """,
        unsafe_allow_html=True,
    )


def risk_badge(risk_level: str, theme: ThemeName = "ghost") -> str:
    """
    Return HTML for a color-coded risk level badge.
    risk_level: "High", "Medium", or "Low"
    """
    c = THEMES[theme]
    colors = {
        "High": c["negative"],
        "Medium": c["warning"],
        "Low": c["positive"],
    }
    color = colors.get(risk_level, c["subtext"])
    return (
        f'<span style="background:{color};color:{c["bg"]};'
        f'padding:2px 8px;border-radius:4px;font-size:0.7rem;'
        f'font-weight:700;text-transform:uppercase;">{risk_level}</span>'
    )


def section_header(title: str, icon: str = "👻") -> None:
    st.markdown(f"### {icon} {title}")
    st.markdown("<hr style='margin-top:0;'>", unsafe_allow_html=True)


def dataset_selector(
    large_csv_path: str,
    sample_label: str = "Built-in Sample (10 rows)",
    large_label: str = "Run large sample data (300 rows)",
    upload_key: str = "csv_upload",
    upload_help: str = "Upload a custom UTF-8 CSV file.",
    theme: ThemeName = "ghost",
) -> tuple:
    """
    Render a sidebar dataset selector with three options:
      1. Built-in sample data
      2. Large pre-built CSV (300 rows)
      3. Upload custom CSV

    Returns (csv_source, source_label) where csv_source is passed directly to
    analyze() — either None (sample), a path string (large), or a file-like
    object (upload). source_label is a human-readable string for st.caption().
    """
    c = THEMES[theme]
    st.sidebar.markdown("**Dataset**")
    choices = [sample_label, large_label, "Upload Custom CSV"]
    choice = st.sidebar.radio(
        "Select dataset",
        choices,
        index=0,
        key=f"dataset_radio_{upload_key}",
        label_visibility="collapsed",
    )

    if choice == sample_label:
        return None, f"🧪 {sample_label}"

    if choice == large_label:
        return large_csv_path, f"📊 {large_label}"

    # Upload custom CSV
    uploaded = st.sidebar.file_uploader(
        "Upload CSV",
        type=["csv"],
        key=upload_key,
        help=upload_help,
    )
    if uploaded is not None:
        return uploaded, f"📂 Uploaded: {uploaded.name}"
    st.sidebar.markdown(
        f'<div style="font-size:0.75rem;color:{c["subtext"]};">'
        f'No file uploaded — using sample data as fallback.</div>',
        unsafe_allow_html=True,
    )
    return None, f"🧪 {sample_label} (fallback)"


# ──────────────────────────────────────────────
# Footer
# ──────────────────────────────────────────────
def render_footer(c: dict) -> None:
    """Render the standard Skeleton Crew page footer."""
    st.markdown("<br><br>", unsafe_allow_html=True)
    st.markdown(
        f"""
        <div style="border-top:1px solid {c['border']};padding-top:0.9rem;
                    text-align:center;font-size:0.78rem;color:{c['subtext']};">
            Built by <strong style="color:{c['accent']};">Swathilakshmi and Sri Nidhi</strong>,
            Kiroween 2026 &nbsp;·&nbsp;
            All data is synthetic.
        </div>
        """,
        unsafe_allow_html=True,
    )
