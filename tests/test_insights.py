"""Tests for automated statistical insights grounded in present fields."""

from __future__ import annotations

import io

from vantage.analytics import generate_automated_insights
from vantage.data import DataProvenance, generate_synthetic_demo_bundle, load_csv_bundle


def test_demo_insights_include_supported_categories() -> None:
    bundle = generate_synthetic_demo_bundle()
    insights = generate_automated_insights(bundle)

    assert len(insights) >= 4
    categories = {item.category for item in insights}
    assert "Ability Mix" in categories
    assert "Side Dynamics" in categories
    assert "Map Control" in categories
    assert all(item.sample_size > 0 for item in insights)


def test_minimal_dataset_never_emits_unsupported_insights() -> None:
    csv_text = (
        "match_id,map_name,round_number,side,team,player,agent,ability_name\n"
        "M1,Ascent,1,Attack,TeamA,P1,Omen,Dark Cover\n"
        "M1,Ascent,1,Defense,TeamB,P2,Sova,Recon Bolt\n"
        "M1,Ascent,2,Attack,TeamA,P1,Omen,Paranoia\n"
        "M1,Ascent,2,Defense,TeamB,P2,Sova,Shock Bolt\n"
    )
    bundle = load_csv_bundle(io.StringIO(csv_text), provenance=DataProvenance.VERIFIED_UPLOAD)
    insights = generate_automated_insights(bundle)
    categories = {item.category for item in insights}

    # Supported
    assert "Ability Mix" in categories
    assert "Side Dynamics" in categories
    # Not supported without optional columns -> must NOT appear
    assert "Round Outcomes" not in categories
    assert "Round Timing" not in categories
    assert "Map Control" not in categories
    assert "Utility Efficiency" not in categories


def test_empty_bundle_returns_no_insights() -> None:
    bundle = generate_synthetic_demo_bundle().filtered(teams=["DoesNotExist"])
    assert generate_automated_insights(bundle) == []
