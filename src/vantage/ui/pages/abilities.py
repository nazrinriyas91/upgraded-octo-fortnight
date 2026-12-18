"""Page 2: Ability Usage Statistics."""

from __future__ import annotations

import streamlit as st

from vantage.analytics import (
    compute_ability_usage,
    compute_category_summary,
    compute_timing_distribution,
)
from vantage.data.models import DatasetBundle
from vantage.ui.components import render_section_title, render_unavailable_notice
from vantage.visualization import build_ability_ranking_chart, build_timing_histogram_chart


def render_abilities_page(bundle: DatasetBundle) -> None:
    """Render ability cast rankings, timing profiles, and detailed ability metrics."""
    if bundle.events.empty:
        st.warning("No utility events match the active filters.")
        return

    ability_df = compute_ability_usage(bundle)
    cat_df = compute_category_summary(bundle)

    c_left, c_right = st.columns([1.15, 1.0])
    with c_left:
        top_n = st.slider("Abilities to Display", min_value=5, max_value=25, value=12, step=1)
        st.plotly_chart(
            build_ability_ranking_chart(ability_df, top_n=top_n),
            width="stretch",
            theme=None,
        )

    with c_right:
        timing_df = compute_timing_distribution(bundle, bin_width_sec=15.0)
        if not timing_df.empty:
            st.plotly_chart(build_timing_histogram_chart(timing_df), width="stretch", theme=None)
        else:
            render_unavailable_notice("Round Clock Timing Distribution", "phase_time_sec")

    render_section_title("Category Efficiency Summary")
    if not cat_df.empty:
        st.dataframe(cat_df, width="stretch", hide_index=True)

    render_section_title("Ability Usage Breakdown")
    st.dataframe(ability_df, width="stretch", hide_index=True)
