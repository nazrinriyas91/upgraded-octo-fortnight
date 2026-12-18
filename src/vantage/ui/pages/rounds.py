"""Page 4: Round-by-Round Statistical Analysis."""

from __future__ import annotations

import streamlit as st

from vantage.analytics import compute_round_timeline, compute_win_vs_loss_utility
from vantage.data.models import DatasetBundle
from vantage.ui.components import render_section_title, render_unavailable_notice
from vantage.visualization import build_round_timeline_chart, build_win_loss_comparison_chart


def render_rounds_page(bundle: DatasetBundle) -> None:
    """Render round progression timelines, win/loss deltas, and round event drill-down."""
    if bundle.events.empty:
        st.warning("No utility events match the active filters.")
        return

    timeline = compute_round_timeline(bundle)
    if timeline.empty:
        st.info("No round records available.")
        return

    st.plotly_chart(build_round_timeline_chart(timeline), width="stretch", theme=None)

    col_wl, col_tbl = st.columns([1.0, 1.35])
    with col_wl:
        render_section_title("Winning vs. Losing Round Utility")
        wl_df = compute_win_vs_loss_utility(bundle)
        if not wl_df.empty:
            st.plotly_chart(build_win_loss_comparison_chart(wl_df), width="stretch", theme=None)
            st.dataframe(wl_df, width="stretch", hide_index=True)
        else:
            render_unavailable_notice("Win vs. Loss Round Comparison", "round_winner")

    with col_tbl:
        render_section_title("Round-by-Round Statistical Table")
        st.dataframe(timeline, width="stretch", hide_index=True)

    render_section_title("Round Event Drill-Down")
    matches = sorted(timeline["match_id"].unique().tolist())
    d1, d2 = st.columns(2)
    with d1:
        sel_match = st.selectbox("Inspect Match", options=matches, index=0)
    with d2:
        match_rounds = sorted(
            timeline.loc[timeline["match_id"] == sel_match, "round_number"].unique().tolist()
        )
        sel_round = st.selectbox("Inspect Round", options=match_rounds, index=0)

    round_events = bundle.events.loc[
        (bundle.events["match_id"] == sel_match) & (bundle.events["round_number"] == sel_round)
    ]
    st.dataframe(round_events, width="stretch", hide_index=True)
