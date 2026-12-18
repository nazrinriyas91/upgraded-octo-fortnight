"""Page 5 & 6: Team Performance Comparison and Automated Statistical Insights."""

from __future__ import annotations

import streamlit as st

from vantage.analytics import (
    compute_team_category_mix,
    compute_team_profiles,
    generate_automated_insights,
)
from vantage.data.models import DatasetBundle
from vantage.ui.components import render_insight_card, render_kpi_card, render_section_title
from vantage.visualization import build_team_category_mix_chart, build_team_radar_chart


def render_teams_and_insights_page(bundle: DatasetBundle) -> None:
    """Render side-by-side team comparison charts and automated statistical insights."""
    if bundle.events.empty:
        st.warning("No utility events match the active filters.")
        return

    profiles = compute_team_profiles(bundle)
    mix_df = compute_team_category_mix(bundle)

    render_section_title("Team Utility & Performance Profiles")
    st.dataframe(profiles, width="stretch", hide_index=True)

    if len(profiles) >= 2:
        teams_list = profiles["team"].tolist()
        c_t1, c_t2 = st.columns(2)
        with c_t1:
            t1_name = st.selectbox("Compare Team A", options=teams_list, index=0)
        with c_t2:
            t2_name = st.selectbox("Compare Team B", options=teams_list, index=min(1, len(teams_list) - 1))

        t1 = profiles.loc[profiles["team"] == t1_name].iloc[0]
        t2 = profiles.loc[profiles["team"] == t2_name].iloc[0]

        k1, k2, k3 = st.columns(3)
        with k1:
            delta_cpr = float(t1["casts_per_round"]) - float(t2["casts_per_round"])
            render_kpi_card(
                f"{t1_name} vs {t2_name} Casts/Round",
                f"{t1['casts_per_round']:.2f} vs {t2['casts_per_round']:.2f}",
                f"Delta: {delta_cpr:+.2f} casts/round",
            )
        with k2:
            if "win_rate_pct" in profiles.columns and t1.get("win_rate_pct") is not None and t2.get("win_rate_pct") is not None:
                wr_delta = float(t1["win_rate_pct"]) - float(t2["win_rate_pct"])
                render_kpi_card(
                    "Round Win Rate",
                    f"{t1['win_rate_pct']:.1f}% vs {t2['win_rate_pct']:.1f}%",
                    f"Delta: {wr_delta:+.1f} pp",
                )
            else:
                render_kpi_card("Round Win Rate", "N/A", "round_winner not provided")
        with k3:
            if "kill_conversion_pct" in profiles.columns and t1.get("kill_conversion_pct") is not None and t2.get("kill_conversion_pct") is not None:
                kc_delta = float(t1["kill_conversion_pct"]) - float(t2["kill_conversion_pct"])
                render_kpi_card(
                    "Utility Kill Conversion",
                    f"{t1['kill_conversion_pct']:.1f}% vs {t2['kill_conversion_pct']:.1f}%",
                    f"Delta: {kc_delta:+.1f} pp",
                )
            else:
                render_kpi_card("Total Recorded Casts", f"{int(t1['total_casts'])} vs {int(t2['total_casts'])}", "Filtered event volume")

    if not mix_df.empty:
        col_r, col_b = st.columns(2)
        with col_r:
            st.plotly_chart(build_team_radar_chart(mix_df), width="stretch", theme=None)
        with col_b:
            st.plotly_chart(build_team_category_mix_chart(mix_df), width="stretch", theme=None)

    render_section_title("Automated Statistical Insights")
    insights = generate_automated_insights(bundle)
    if not insights:
        st.info("No automated insights generated for the current filter selection.")
        return

    categories = ["All"] + sorted({i.category for i in insights})
    chosen_cat = st.selectbox("Filter Insights by Category", options=categories, index=0)
    visible = insights if chosen_cat == "All" else [i for i in insights if i.category == chosen_cat]
    for item in visible:
        render_insight_card(item)
