"""Reusable Streamlit UI components: theme injection, banners, cards, and filters."""

from __future__ import annotations

import html

import streamlit as st

from vantage.analytics import InsightItem
from vantage.config import STYLES_DIR
from vantage.data.models import DatasetBundle


def inject_custom_css() -> None:
    """Load and inject custom dark esports CSS if present."""
    css_path = STYLES_DIR / "theme.css"
    if css_path.exists():
        css = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def render_brand_header() -> None:
    """Render the VANTAGE esports platform header bar."""
    st.markdown(
        """
        <div class="vantage-header">
            <div>
                <div class="vantage-brand-title">VANTAGE // UTILITY ANALYTICS</div>
                <div class="vantage-brand-sub">
                    VALORANT Tactical Utility Placement, Ability Efficiency &amp; Round Telemetry Platform
                </div>
            </div>
            <div style="font-size:0.78rem;color:#7DD3FC;font-weight:600;letter-spacing:0.06em;">
                CLOUD9 SKY'S THE LIMIT HACKATHON 2026
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_provenance_banner(bundle: DatasetBundle) -> None:
    """Clearly display whether the active dataset is synthetic demo or verified upload."""
    meta = bundle.metadata
    safe_label = html.escape(meta.source_label)
    safe_badge = html.escape(meta.badge_text)
    safe_time = html.escape(meta.ingested_at_utc)

    if meta.is_synthetic_demo:
        banner_cls = "provenance-banner provenance-demo"
        pill_cls = "provenance-pill pill-demo"
        detail = (
            f"Active Source: <b>{safe_label}</b> &mdash; Synthetic demonstration fixtures only; "
            "statistics do <b>not</b> represent real VALORANT or VCT matches."
        )
    else:
        banner_cls = "provenance-banner provenance-verified"
        pill_cls = "provenance-pill pill-verified"
        detail = f"Active Source: <b>{safe_label}</b> (Ingested: {safe_time})"

    st.markdown(
        f"""
        <div class="{banner_cls}">
            <div>{detail}</div>
            <span class="{pill_cls}">{safe_badge}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtext: str = "") -> None:
    """Render a styled dark esports KPI card."""
    safe_label = html.escape(label)
    safe_value = html.escape(value)
    safe_sub = html.escape(subtext)
    sub_html = f'<div class="kpi-sub">{safe_sub}</div>' if safe_sub else ""
    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">{safe_label}</div>
            <div class="kpi-value">{safe_value}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_section_title(title: str) -> None:
    """Render a consistent styled section header."""
    st.markdown(f'<div class="section-title">{html.escape(title)}</div>', unsafe_allow_html=True)


def render_insight_card(insight: InsightItem) -> None:
    """Render a single statistical insight card with sample-size transparency."""
    tone_cls = {
        "positive": "insight-positive",
        "warning": "insight-warning",
        "info": "insight-info",
    }.get(insight.tone, "insight-info")

    st.markdown(
        f"""
        <div class="insight-card {tone_cls}">
            <div class="insight-meta">
                <span>{html.escape(insight.category)} &bull; n = {insight.sample_size}</span>
                <span class="insight-badge">{html.escape(insight.metric_highlight)}</span>
            </div>
            <div class="insight-title">{html.escape(insight.title)}</div>
            <div class="insight-body">{html.escape(insight.finding)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_unavailable_notice(feature_name: str, missing_fields: str) -> None:
    """Inform the user cleanly when optional fields required for a metric are absent."""
    st.info(
        f"**{feature_name}** is unavailable for the active dataset because `{missing_fields}` "
        "is not present. Upload a dataset containing those fields to unlock this view."
    )


def render_sidebar_filters(bundle: DatasetBundle) -> DatasetBundle:
    """Render global tactical filters in the sidebar and return the filtered bundle."""
    df = bundle.events
    st.sidebar.markdown("### Tactical Filters")
    if df.empty:
        st.sidebar.warning("No valid events loaded.")
        return bundle

    matches = sorted(df["match_id"].dropna().astype(str).unique().tolist())
    selected_matches = st.sidebar.multiselect("Match", options=matches, default=[])

    maps = sorted(df["map_name"].dropna().astype(str).unique().tolist())
    selected_maps = st.sidebar.multiselect("Map", options=maps, default=[])

    teams = sorted(df["team"].dropna().astype(str).unique().tolist())
    selected_teams = st.sidebar.multiselect("Team", options=teams, default=[])

    sides = [s for s in ("Attack", "Defense") if s in df["side"].unique()]
    selected_sides = st.sidebar.multiselect("Side", options=sides, default=[])

    agents = sorted(df["agent"].dropna().astype(str).unique().tolist())
    selected_agents = st.sidebar.multiselect("Agent", options=agents, default=[])

    selected_categories: list[str] = []
    if "ability_category" in df.columns:
        categories = sorted(df["ability_category"].dropna().astype(str).unique().tolist())
        selected_categories = st.sidebar.multiselect("Utility Category", options=categories, default=[])

    min_r = int(df["round_number"].min())
    max_r = int(df["round_number"].max())
    if min_r < max_r:
        round_range = st.sidebar.slider(
            "Round Range",
            min_value=min_r,
            max_value=max_r,
            value=(min_r, max_r),
        )
    else:
        round_range = (min_r, max_r)

    filtered = bundle.filtered(
        matches=selected_matches or None,
        maps=selected_maps or None,
        teams=selected_teams or None,
        sides=selected_sides or None,
        agents=selected_agents or None,
        categories=selected_categories or None,
        round_range=round_range,
    )
    st.sidebar.caption(f"Showing **{len(filtered.events):,}** / **{len(df):,}** utility events")
    return filtered
