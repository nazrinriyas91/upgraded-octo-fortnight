"""Tests for CSV ingestion, schema validation, provenance tagging, and demo generation."""

from __future__ import annotations

import io

import pandas as pd

from vantage.data import (
    DataProvenance,
    build_upload_template_csv,
    export_dataframe_to_csv_bytes,
    generate_synthetic_demo_bundle,
    load_csv_bundle,
    validate_and_build_bundle,
)
from vantage.data.models import DatasetMetadata


def test_synthetic_demo_generator_is_deterministic_and_labeled() -> None:
    b1 = generate_synthetic_demo_bundle(seed=20260409)
    b2 = generate_synthetic_demo_bundle(seed=20260409)

    assert b1.validation.is_valid
    assert b1.metadata.provenance == DataProvenance.DEMO_SYNTHETIC
    assert b1.metadata.is_synthetic_demo is True
    assert "SYNTHETIC" in b1.metadata.badge_text
    assert b1.events.equals(b2.events)
    assert b1.events["match_id"].str.startswith("SYNTH_MATCH_").all()
    assert b1.capabilities.has_landing_coords
    assert b1.capabilities.has_cast_coords
    assert b1.capabilities.has_round_winner


def test_minimal_required_columns_do_not_fabricate_optional_fields() -> None:
    csv_text = (
        "match_id,map_name,round_number,side,team,player,agent,ability_name\n"
        "M1,Ascent,1,Attack,TeamAlpha,Player1,Omen,Dark Cover\n"
        "M1,Ascent,1,Defense,TeamBeta,Player2,Sova,Recon Bolt\n"
        "M1,Ascent,2,atk,TeamAlpha,Player1,Omen,Paranoia\n"
    )
    bundle = load_csv_bundle(
        io.StringIO(csv_text),
        source_label="Minimal Verified Test",
        provenance=DataProvenance.VERIFIED_UPLOAD,
    )

    assert bundle.validation.is_valid
    assert bundle.metadata.provenance == DataProvenance.VERIFIED_UPLOAD
    assert bundle.metadata.is_synthetic_demo is False
    assert bundle.validation.valid_rows_output == 3
    assert bundle.events["side"].tolist() == ["Attack", "Defense", "Attack"]

    # Must not invent missing spatial, outcome, timing, or impact fields
    assert bundle.capabilities.has_landing_coords is False
    assert bundle.capabilities.has_cast_coords is False
    assert bundle.capabilities.has_round_winner is False
    assert bundle.capabilities.has_phase_time is False
    assert bundle.capabilities.has_buy_type is False
    assert bundle.capabilities.has_site_zone is False
    assert bundle.capabilities.has_impact_metrics is False


def test_missing_required_columns_fails_cleanly() -> None:
    bad_csv = "match_id,map_name,round_number\nM1,Ascent,1\n"
    bundle = load_csv_bundle(io.StringIO(bad_csv))

    assert bundle.validation.is_valid is False
    assert "side" in bundle.validation.missing_required_columns
    assert "ability_name" in bundle.validation.missing_required_columns
    assert bundle.events.empty


def test_validation_drops_invalid_rows_and_nulls_out_of_range_values() -> None:
    raw = pd.DataFrame(
        [
            {
                "match_id": "M1",
                "map_name": "Bind",
                "round_number": 1,
                "side": "Attack",
                "team": "T1",
                "player": "P1",
                "agent": "Sova",
                "ability_name": "Recon Bolt",
                "land_x": 1.45,  # invalid > 1.0 -> nulled
                "land_y": 0.42,
                "phase_time_sec": -3.0,  # invalid < 0 -> nulled
            },
            {
                "match_id": "M1",
                "map_name": "Bind",
                "round_number": 0,  # invalid round -> dropped
                "side": "Defense",
                "team": "T2",
                "player": "P2",
                "agent": "Omen",
                "ability_name": "Dark Cover",
                "land_x": 0.5,
                "land_y": 0.5,
                "phase_time_sec": 12.0,
            },
        ]
    )
    meta = DatasetMetadata(
        provenance=DataProvenance.VERIFIED_UPLOAD,
        source_label="Validation Edge Case Test",
        description="Test edge case handling",
    )
    bundle = validate_and_build_bundle(raw, metadata=meta)

    assert bundle.validation.is_valid is True
    assert bundle.validation.valid_rows_output == 1
    assert bundle.validation.dropped_rows == 1
    assert pd.isna(bundle.events.loc[0, "land_x"])
    assert pd.isna(bundle.events.loc[0, "phase_time_sec"])
    assert bundle.capabilities.has_landing_coords is False
    assert bundle.capabilities.has_phase_time is False


def test_csv_export_preserves_provenance_and_template_has_headers() -> None:
    bundle = generate_synthetic_demo_bundle()
    exported = export_dataframe_to_csv_bytes(bundle.events.head(5), bundle.metadata)
    reloaded = pd.read_csv(io.BytesIO(exported))

    assert "data_provenance" in reloaded.columns
    assert "dataset_source_label" in reloaded.columns
    assert (reloaded["data_provenance"] == "DEMO_SYNTHETIC").all()

    template = build_upload_template_csv()
    assert "match_id,map_name,round_number,side" in template
