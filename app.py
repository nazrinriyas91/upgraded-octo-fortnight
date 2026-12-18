"""VANTAGE — Streamlit Entry Point."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Ensure src/ is importable regardless of working directory or launcher
_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from vantage.ui.components import (  # noqa: E402
    inject_custom_css,
    render_brand_header,
    render_provenance_banner,
    render_sidebar_filters,
)
from vantage.ui.pages.abilities import render_abilities_page  # noqa: E402
from vantage.ui.pages.data_hub import render_data_hub_page  # noqa: E402
from vantage.ui.pages.map_utility import render_map_utility_page  # noqa: E402
from vantage.ui.pages.overview import render_overview_page  # noqa: E402
from vantage.ui.pages.rounds import render_rounds_page  # noqa: E402
from vantage.ui.pages.teams import render_teams_and_insights_page  # noqa: E402
from vantage.ui.state import get_active_bundle  # noqa: E402

st.set_page_config(
    page_title="VANTAGE — VALORANT Utility Analytics",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


def main() -> None:
    inject_custom_css()
    render_brand_header()

    full_bundle = get_active_bundle()
    render_provenance_banner(full_bundle)

    st.sidebar.markdown("## Navigation")
    page = st.sidebar.radio(
        "Workspace View",
        options=[
            "Match Analytics Dashboard",
            "Ability Usage Statistics",
            "Map Utility Distribution",
            "Round-by-Round Analysis",
            "Teams & Automated Insights",
            "Data Hub (Upload & Export)",
        ],
        label_visibility="collapsed",
    )

    st.sidebar.markdown("---")
    filtered_bundle = render_sidebar_filters(full_bundle)

    if page == "Match Analytics Dashboard":
        render_overview_page(filtered_bundle)
    elif page == "Ability Usage Statistics":
        render_abilities_page(filtered_bundle)
    elif page == "Map Utility Distribution":
        render_map_utility_page(filtered_bundle)
    elif page == "Round-by-Round Analysis":
        render_rounds_page(filtered_bundle)
    elif page == "Teams & Automated Insights":
        render_teams_and_insights_page(filtered_bundle)
    elif page == "Data Hub (Upload & Export)":
        render_data_hub_page(full_bundle, filtered_bundle)


if __name__ == "__main__":
    main()
