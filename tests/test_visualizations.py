"""Tests for Plotly chart builders, tactical map overlays, and Streamlit app smoke test."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

from vantage.analytics import (
    compute_ability_usage,
    compute_buy_type_summary,
    compute_cast_to_land_vectors,
    compute_category_summary,
    compute_round_timeline,
    compute_side_summary,
    compute_spatial_grid,
    compute_team_category_mix,
    compute_timing_distribution,
    compute_win_vs_loss_utility,
)
from vantage.data import generate_synthetic_demo_bundle
from vantage.visualization import (
    build_ability_ranking_chart,
    build_buy_type_chart,
    build_category_breakdown_chart,
    build_round_timeline_chart,
    build_side_comparison_chart,
    build_tactical_map_figure,
    build_team_category_mix_chart,
    build_team_radar_chart,
    build_timing_histogram_chart,
    build_win_loss_comparison_chart,
)


def test_plotly_chart_builders_produce_traces() -> None:
    bundle = generate_synthetic_demo_bundle()

    figs = [
        build_side_comparison_chart(compute_side_summary(bundle)),
        build_category_breakdown_chart(compute_category_summary(bundle)),
        build_buy_type_chart(compute_buy_type_summary(bundle)),
        build_ability_ranking_chart(compute_ability_usage(bundle)),
        build_timing_histogram_chart(compute_timing_distribution(bundle)),
        build_round_timeline_chart(compute_round_timeline(bundle)),
        build_win_loss_comparison_chart(compute_win_vs_loss_utility(bundle)),
        build_team_category_mix_chart(compute_team_category_mix(bundle)),
        build_team_radar_chart(compute_team_category_mix(bundle)),
    ]
    for fig in figs:
        assert len(fig.data) > 0


def test_tactical_map_modes_render_cleanly() -> None:
    bundle = generate_synthetic_demo_bundle().filtered(maps=["Ascent"])
    grid = compute_spatial_grid(bundle)
    vectors = compute_cast_to_land_vectors(bundle)

    for mode in ("Heatmap + Scatter", "Aggregate Heatmap", "Placement Scatter", "Cast-to-Land Vectors"):
        fig = build_tactical_map_figure(
            bundle.events,
            map_name="Ascent",
            view_mode=mode,
            grid=grid,
            vectors_df=vectors,
        )
        assert len(fig.data) > 0


def test_streamlit_app_renders_all_pages_without_exception() -> None:
    app_path = Path(__file__).resolve().parents[1] / "app.py"
    at = AppTest.from_file(str(app_path), default_timeout=15)
    at.run()
    assert not at.exception

    # Step through all navigation views
    nav_radio = at.sidebar.radio[0]
    for option in nav_radio.options:
        nav_radio.set_value(option).run()
        assert not at.exception, f"Exception on page {option}: {at.exception}"
