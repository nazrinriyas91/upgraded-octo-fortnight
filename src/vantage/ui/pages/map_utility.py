"""Page 3: Map-Based Aggregate Utility Distribution Visualization."""

from __future__ import annotations

import streamlit as st

from vantage.analytics import (
    compute_cast_to_land_vectors,
    compute_spatial_grid,
    compute_zone_distribution,
)
from vantage.data.models import DatasetBundle
from vantage.ui.components import render_section_title, render_unavailable_notice
from vantage.visualization import build_tactical_map_figure


def render_map_utility_page(bundle: DatasetBundle) -> None:
    """Render interactive 2D tactical map heatmaps, scatters, vectors, and zone shares."""
    if bundle.events.empty:
        st.warning("No utility events match the active filters.")
        return

    caps = bundle.capabilities
    if not caps.has_landing_coords:
        render_unavailable_notice("Map Utility Visualization", "land_x and land_y")
        zone_df = compute_zone_distribution(bundle)
        if not zone_df.empty:
            render_section_title("Zone Distribution (from site_zone column)")
            st.dataframe(zone_df, width="stretch", hide_index=True)
        return

    df = bundle.events
    available_maps = sorted(df["map_name"].dropna().astype(str).unique().tolist())

    ctrl1, ctrl2, ctrl3, ctrl4 = st.columns([1.1, 1.3, 1.0, 0.9])
    with ctrl1:
        selected_map = st.selectbox("Tactical Map", options=available_maps, index=0)
    with ctrl2:
        modes = ["Heatmap + Scatter", "Aggregate Heatmap", "Placement Scatter"]
        if caps.has_cast_coords:
            modes.append("Cast-to-Land Vectors")
        view_mode = st.selectbox("Visualization Mode", options=modes, index=0)
    with ctrl3:
        color_options = ["ability_category", "side", "team", "agent"]
        color_by = st.selectbox("Marker Grouping", options=color_options, index=0)
    with ctrl4:
        grid_bins = st.slider("Heatmap Bins", min_value=12, max_value=36, value=24, step=4)

    map_bundle = bundle.filtered(maps=[selected_map])
    grid = compute_spatial_grid(map_bundle, bins=grid_bins)
    vectors_df = compute_cast_to_land_vectors(map_bundle) if view_mode == "Cast-to-Land Vectors" else None

    if view_mode == "Cast-to-Land Vectors" and (vectors_df is None or vectors_df.empty):
        st.info("No rows in the current filter contain both cast and landing coordinates.")

    fig = build_tactical_map_figure(
        map_bundle.events,
        map_name=selected_map,
        view_mode=view_mode,
        color_by=color_by,
        grid=grid,
        vectors_df=vectors_df,
    )

    col_map, col_zones = st.columns([1.55, 1.0])
    with col_map:
        st.plotly_chart(fig, width="stretch", theme=None)

    with col_zones:
        render_section_title(f"{selected_map} Zone Concentration")
        zone_df = compute_zone_distribution(map_bundle)
        if not zone_df.empty:
            st.dataframe(zone_df, width="stretch", hide_index=True)
            src = str(zone_df["zone_source"].iloc[0])
            if src == "geometric_map_spec":
                st.caption("Zones inferred geometrically from landing coordinates against schematic map bounds.")
            else:
                st.caption("Zones aggregated directly from dataset `site_zone` values.")
        else:
            st.info("No zone breakdown available for this selection.")

        if caps.has_cast_coords and vectors_df is not None and not vectors_df.empty:
            st.metric(
                "Mean Cast → Land Distance",
                f"{vectors_df['travel_distance'].mean():.3f} map units",
                help="Normalized Euclidean distance between (cast_x, cast_y) and (land_x, land_y).",
            )
