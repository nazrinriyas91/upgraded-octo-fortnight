"""Tests for match, ability, spatial, round, and team analytics modules."""

from __future__ import annotations

import io

from vantage.analytics import (
    compute_ability_usage,
    compute_buy_type_summary,
    compute_cast_to_land_vectors,
    compute_category_summary,
    compute_match_overview,
    compute_round_timeline,
    compute_side_summary,
    compute_spatial_grid,
    compute_team_category_mix,
    compute_team_profiles,
    compute_timing_distribution,
    compute_win_vs_loss_utility,
    compute_zone_distribution,
)
from vantage.data import DataProvenance, generate_synthetic_demo_bundle, load_csv_bundle


def test_demo_bundle_analytics_pipeline() -> None:
    bundle = generate_synthetic_demo_bundle()

    overview = compute_match_overview(bundle)
    assert overview.total_matches == 3
    assert overview.total_rounds == 66  # 22 + 20 + 24
    assert overview.total_events > 500
    assert overview.overall_team_round_win_rate is not None
    assert overview.mean_phase_time_sec is not None
    assert overview.utility_kill_conversion_pct is not None

    side_df = compute_side_summary(bundle)
    assert len(side_df) == 2
    assert abs(side_df["share_pct"].sum() - 100.0) < 0.1

    buy_df = compute_buy_type_summary(bundle)
    assert not buy_df.empty

    ability_df = compute_ability_usage(bundle)
    assert not ability_df.empty
    assert "kill_conversion_pct" in ability_df.columns

    cat_df = compute_category_summary(bundle)
    assert not cat_df.empty

    timing_df = compute_timing_distribution(bundle)
    assert not timing_df.empty

    grid = compute_spatial_grid(bundle, bins=16)
    assert grid is not None
    assert grid.density.shape == (16, 16)
    assert grid.sample_count == len(bundle.events)

    vectors = compute_cast_to_land_vectors(bundle)
    assert not vectors.empty
    assert (vectors["travel_distance"] >= 0).all()

    timeline = compute_round_timeline(bundle)
    assert len(timeline) == 66

    wl = compute_win_vs_loss_utility(bundle)
    assert len(wl) == 2

    teams = compute_team_profiles(bundle)
    assert len(teams) == 4

    mix = compute_team_category_mix(bundle)
    for _, grp in mix.groupby("team"):
        assert abs(grp["share_pct"].sum() - 100.0) < 0.2


def test_minimal_dataset_omits_unavailable_analytics_without_errors() -> None:
    csv_text = (
        "match_id,map_name,round_number,side,team,player,agent,ability_name\n"
        "M1,Ascent,1,Attack,TeamA,P1,Omen,Dark Cover\n"
        "M1,Ascent,1,Defense,TeamB,P2,Sova,Recon Bolt\n"
        "M1,Ascent,2,Attack,TeamA,P1,Omen,Paranoia\n"
    )
    bundle = load_csv_bundle(io.StringIO(csv_text), provenance=DataProvenance.VERIFIED_UPLOAD)

    overview = compute_match_overview(bundle)
    assert overview.total_events == 3
    assert overview.overall_team_round_win_rate is None
    assert overview.attack_win_rate is None
    assert overview.mean_phase_time_sec is None
    assert overview.total_damage_dealt is None
    assert overview.utility_kill_conversion_pct is None

    assert compute_buy_type_summary(bundle).empty
    assert compute_timing_distribution(bundle).empty
    assert compute_spatial_grid(bundle) is None
    assert compute_zone_distribution(bundle).empty
    assert compute_cast_to_land_vectors(bundle).empty
    assert compute_win_vs_loss_utility(bundle).empty


def test_filtered_empty_bundle_handles_gracefully() -> None:
    bundle = generate_synthetic_demo_bundle()
    empty_bundle = bundle.filtered(maps=["NonExistentMap"])

    overview = compute_match_overview(empty_bundle)
    assert overview.total_events == 0
    assert overview.avg_utility_per_team_round == 0.0
    assert compute_ability_usage(empty_bundle).empty
    assert compute_team_profiles(empty_bundle).empty
    assert compute_round_timeline(empty_bundle).empty
