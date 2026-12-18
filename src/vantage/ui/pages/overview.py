"""Page 1: Match Analytics Dashboard."""

from __future__ import annotations

import streamlit as st

from vantage.analytics import (
    compute_buy_type_summary,
    compute_category_summary,
    compute_match_overview,
    compute_side_summary,
    generate_automated_insights,
)
from vantage.data.models import DatasetBundle
from vantage.ui.components import (
    render_insight_card,
    render_kpi_card,
    render_section_title,
    render_unavailable_notice,
)
from vantage.visualization import (
    build_buy_type_chart,
    build_category_breakdown_chart,
    build_side_comparison_chart,
)


def render_overview_page(bundle: DatasetBundle) -> None:
    """Render top-line KPIs, side/category/economy charts, and top automated insights."""
    if bundle.events.empty:
        st.warning("No utility events match the active filters. Adjust filters in the sidebar.")
        return

    kpis = compute_match_overview(bundle)

    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        render_kpi_card(
            "Total Utility Casts",
            f"{kpis.total_events:,}",
            f"{kpis.total_matches} match(es) • {kpis.total_rounds} rounds",
        )
    with c2:
        render_kpi_card(
            "Casts / Team-Round",
            f"{kpis.avg_utility_per_team_round:.2f}",
            f"{kpis.unique_teams} teams • {kpis.unique_players} players",
        )
    with c3:
        wr_val = f"{kpis.overall_team_round_win_rate:.1f}%" if kpis.overall_team_round_win_rate is not None else "N/A"
        wr_sub = (
            f"ATK {kpis.attack_win_rate:.1f}% / DEF {kpis.defense_win_rate:.1f}%"
            if (kpis.attack_win_rate is not None and kpis.defense_win_rate is not None)
            else "round_winner not provided"
        )
        render_kpi_card("Side Round Win Rate", wr_val, wr_sub)
    with c4:
        phase_val = f"{kpis.mean_phase_time_sec:.1f}s" if kpis.mean_phase_time_sec is not None else "N/A"
        phase_sub = (
            f"ATK {kpis.attack_casts} / DEF {kpis.defense_casts} casts"
            if kpis.mean_phase_time_sec is not None
            else "phase_time_sec not provided"
        )
        render_kpi_card("Avg Cast Timing", phase_val, phase_sub)
    with c5:
        if kpis.utility_kill_conversion_pct is not None:
            conv_val = f"{kpis.utility_kill_conversion_pct:.1f}%"
            conv_sub = (
                f"{kpis.total_damage_dealt:,.0f} total damage"
                if kpis.total_damage_dealt is not None
                else "Kill-linked utility rate"
            )
        elif kpis.total_damage_dealt is not None:
            conv_val = f"{kpis.total_damage_dealt:,.0f}"
            conv_sub = "Total utility damage dealt"
        else:
            conv_val = "N/A"
            conv_sub = "Impact columns not provided"
        render_kpi_card("Kill Conversion", conv_val, conv_sub)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    col_left, col_right = st.columns(2)
    with col_left:
        side_df = compute_side_summary(bundle)
        if not side_df.empty:
            st.plotly_chart(build_side_comparison_chart(side_df), width="stretch", theme=None)

    with col_right:
        cat_df = compute_category_summary(bundle)
        if not cat_df.empty:
            st.plotly_chart(build_category_breakdown_chart(cat_df), width="stretch", theme=None)

    col_eco, col_ins = st.columns([1.05, 1.0])
    with col_eco:
        render_section_title("Economy Tier Utility Spend")
        buy_df = compute_buy_type_summary(bundle)
        if not buy_df.empty:
            st.plotly_chart(build_buy_type_chart(buy_df), width="stretch", theme=None)
        else:
            render_unavailable_notice("Economy Tier Analysis", "buy_type")

    with col_ins:
        render_section_title("Top Automated Statistical Insights")
        insights = generate_automated_insights(bundle)
        if insights:
            for item in insights[:3]:
                render_insight_card(item)
        else:
            st.info("Not enough data under the current filters to derive statistical insights.")
