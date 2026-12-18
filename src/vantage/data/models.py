"""Data provenance, validation reporting, and dataset container models."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any

import pandas as pd
from pydantic import BaseModel, ConfigDict, Field


class DataProvenance(str, Enum):
    """Explicit classification distinguishing synthetic demo data from verified uploads."""

    DEMO_SYNTHETIC = "DEMO_SYNTHETIC"
    VERIFIED_UPLOAD = "VERIFIED_UPLOAD"


class DatasetCapabilities(BaseModel):
    """Tracks which optional analytical dimensions are genuinely present in a dataset."""

    model_config = ConfigDict(frozen=True)

    has_landing_coords: bool = False
    has_cast_coords: bool = False
    has_phase_time: bool = False
    has_round_winner: bool = False
    has_buy_type: bool = False
    has_site_zone: bool = False
    has_ability_slot: bool = False
    has_ability_category: bool = False
    has_targets_affected: bool = False
    has_damage_dealt: bool = False
    has_led_to_kill: bool = False
    has_led_to_assist: bool = False
    has_match_date: bool = False

    @property
    def has_impact_metrics(self) -> bool:
        return any(
            (
                self.has_targets_affected,
                self.has_damage_dealt,
                self.has_led_to_kill,
                self.has_led_to_assist,
            )
        )


class ValidationIssue(BaseModel):
    """Single structured validation error or warning discovered during ingestion."""

    model_config = ConfigDict(frozen=True)

    severity: str  # "error" | "warning"
    field: str
    message: str
    affected_rows: int = 0


class ValidationReport(BaseModel):
    """Full validation report returned to UI/callers after CSV/DataFrame ingestion."""

    model_config = ConfigDict(frozen=True)

    is_valid: bool
    total_rows_input: int
    valid_rows_output: int
    dropped_rows: int
    present_columns: tuple[str, ...]
    missing_required_columns: tuple[str, ...]
    missing_optional_columns: tuple[str, ...]
    issues: tuple[ValidationIssue, ...] = ()


class DatasetMetadata(BaseModel):
    """Provenance and summary metadata attached to every DatasetBundle."""

    model_config = ConfigDict(frozen=True)

    provenance: DataProvenance
    source_label: str
    description: str
    ingested_at_utc: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    )
    generator_seed: int | None = None

    @property
    def is_synthetic_demo(self) -> bool:
        return self.provenance == DataProvenance.DEMO_SYNTHETIC

    @property
    def badge_text(self) -> str:
        if self.is_synthetic_demo:
            return "SYNTHETIC DEMONSTRATION DATA — NOT REAL VALORANT MATCHES"
        return "VERIFIED UPLOADED MATCH DATA"


class DatasetBundle(BaseModel):
    """Validated DataFrame paired with provenance metadata, capabilities, and validation report."""

    model_config = ConfigDict(arbitrary_types_allowed=True)

    events: pd.DataFrame
    metadata: DatasetMetadata
    capabilities: DatasetCapabilities
    validation: ValidationReport

    def filtered(
        self,
        *,
        matches: list[str] | None = None,
        maps: list[str] | None = None,
        teams: list[str] | None = None,
        sides: list[str] | None = None,
        agents: list[str] | None = None,
        categories: list[str] | None = None,
        round_range: tuple[int, int] | None = None,
    ) -> DatasetBundle:
        """Return a new DatasetBundle filtered across active UI criteria."""
        df = self.events
        if df.empty:
            return DatasetBundle(
                events=df.copy(),
                metadata=self.metadata,
                capabilities=self.capabilities,
                validation=self.validation,
            )

        mask = pd.Series(True, index=df.index)
        if matches:
            mask &= df["match_id"].isin(matches)
        if maps:
            mask &= df["map_name"].isin(maps)
        if teams:
            mask &= df["team"].isin(teams)
        if sides:
            mask &= df["side"].isin(sides)
        if agents:
            mask &= df["agent"].isin(agents)
        if categories and "ability_category" in df.columns:
            mask &= df["ability_category"].isin(categories)
        if round_range is not None:
            r_min, r_max = round_range
            mask &= (df["round_number"] >= r_min) & (df["round_number"] <= r_max)

        filtered_df = df.loc[mask].copy()
        return DatasetBundle(
            events=filtered_df,
            metadata=self.metadata,
            capabilities=self.capabilities,
            validation=self.validation,
        )

    def summary_dict(self) -> dict[str, Any]:
        """Lightweight metadata summary for diagnostics and exports."""
        return {
            "provenance": self.metadata.provenance.value,
            "source_label": self.metadata.source_label,
            "ingested_at_utc": self.metadata.ingested_at_utc,
            "row_count": int(len(self.events)),
            "matches": int(self.events["match_id"].nunique()) if not self.events.empty else 0,
        }
