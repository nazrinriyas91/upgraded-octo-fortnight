"""CSV ingestion, strict schema validation, provenance tagging, and CSV export."""

from __future__ import annotations

import io
from pathlib import Path
from typing import BinaryIO, TextIO

import numpy as np
import pandas as pd

from vantage.config import (
    ALL_CANONICAL_COLUMNS,
    OPTIONAL_COLUMNS,
    REQUIRED_COLUMNS,
    infer_ability_metadata,
)
from vantage.data.models import (
    DataProvenance,
    DatasetBundle,
    DatasetCapabilities,
    DatasetMetadata,
    ValidationIssue,
    ValidationReport,
)

_SIDE_ALIASES: dict[str, str] = {
    "attack": "Attack",
    "atk": "Attack",
    "attacker": "Attack",
    "t": "Attack",
    "defense": "Defense",
    "defence": "Defense",
    "def": "Defense",
    "defender": "Defense",
    "ct": "Defense",
}

_BOOL_TRUE: frozenset[str] = frozenset({"1", "true", "yes", "y", "t"})
_BOOL_FALSE: frozenset[str] = frozenset({"0", "false", "no", "n", "f"})


def _normalize_side(series: pd.Series) -> pd.Series:
    cleaned = series.astype("string").str.strip().str.lower()
    return cleaned.map(_SIDE_ALIASES)


def _coerce_nullable_bool(series: pd.Series) -> pd.Series:
    """Parse boolean-like values without inventing False for missing entries."""
    out = pd.Series(pd.NA, index=series.index, dtype="boolean")
    as_str = series.astype("string").str.strip().str.lower()
    valid_mask = as_str.notna() & (as_str != "") & (as_str != "<na>") & (as_str != "nan")
    out.loc[valid_mask & as_str.isin(_BOOL_TRUE)] = True
    out.loc[valid_mask & as_str.isin(_BOOL_FALSE)] = False
    return out


def _detect_capabilities(df: pd.DataFrame) -> DatasetCapabilities:
    """Inspect actual non-null columns to record exact analytical capabilities."""

    def _has_valid_col(col: str) -> bool:
        return col in df.columns and bool(df[col].notna().any())

    has_land = _has_valid_col("land_x") and _has_valid_col("land_y") and bool(
        (df["land_x"].notna() & df["land_y"].notna()).any()
    )
    has_cast = _has_valid_col("cast_x") and _has_valid_col("cast_y") and bool(
        (df["cast_x"].notna() & df["cast_y"].notna()).any()
    )

    return DatasetCapabilities(
        has_landing_coords=has_land,
        has_cast_coords=has_cast,
        has_phase_time=_has_valid_col("phase_time_sec"),
        has_round_winner=_has_valid_col("round_winner"),
        has_buy_type=_has_valid_col("buy_type"),
        has_site_zone=_has_valid_col("site_zone"),
        has_ability_slot=_has_valid_col("ability_slot"),
        has_ability_category=_has_valid_col("ability_category"),
        has_targets_affected=_has_valid_col("targets_affected"),
        has_damage_dealt=_has_valid_col("damage_dealt"),
        has_led_to_kill=_has_valid_col("led_to_kill"),
        has_led_to_assist=_has_valid_col("led_to_assist"),
        has_match_date=_has_valid_col("match_date"),
    )


def validate_and_build_bundle(
    raw_df: pd.DataFrame,
    *,
    metadata: DatasetMetadata,
) -> DatasetBundle:
    """Validate and normalize a utility-event DataFrame into a DatasetBundle.

    Never invents missing coordinates, round winners, or performance statistics.
    """
    issues: list[ValidationIssue] = []
    total_input = int(len(raw_df))

    df = raw_df.copy()
    df.columns = [str(col).strip().lower() for col in df.columns]

    present_cols = tuple(df.columns.tolist())
    missing_req = tuple(col for col in REQUIRED_COLUMNS if col not in df.columns)
    missing_opt = tuple(col for col in OPTIONAL_COLUMNS if col not in df.columns)

    if missing_req:
        issues.append(
            ValidationIssue(
                severity="error",
                field="schema",
                message=f"Missing required columns: {', '.join(missing_req)}",
                affected_rows=total_input,
            )
        )
        report = ValidationReport(
            is_valid=False,
            total_rows_input=total_input,
            valid_rows_output=0,
            dropped_rows=total_input,
            present_columns=present_cols,
            missing_required_columns=missing_req,
            missing_optional_columns=missing_opt,
            issues=tuple(issues),
        )
        return DatasetBundle(
            events=pd.DataFrame(columns=list(REQUIRED_COLUMNS)),
            metadata=metadata,
            capabilities=DatasetCapabilities(),
            validation=report,
        )

    if df.empty:
        issues.append(
            ValidationIssue(
                severity="error",
                field="rows",
                message="Dataset contains headers but zero data rows.",
                affected_rows=0,
            )
        )
        report = ValidationReport(
            is_valid=False,
            total_rows_input=0,
            valid_rows_output=0,
            dropped_rows=0,
            present_columns=present_cols,
            missing_required_columns=missing_req,
            missing_optional_columns=missing_opt,
            issues=tuple(issues),
        )
        return DatasetBundle(
            events=df,
            metadata=metadata,
            capabilities=DatasetCapabilities(),
            validation=report,
        )

    # Clean required string identifiers
    for str_col in ("match_id", "map_name", "team", "player", "agent", "ability_name"):
        cleaned = df[str_col].astype("string").str.strip()
        empty_mask = cleaned.isna() | (cleaned == "") | (cleaned.str.lower() == "nan")
        if empty_mask.any():
            issues.append(
                ValidationIssue(
                    severity="warning",
                    field=str_col,
                    message=f"Dropped rows with missing '{str_col}'.",
                    affected_rows=int(empty_mask.sum()),
                )
            )
        df[str_col] = cleaned

    # Validate round_number
    df["round_number"] = pd.to_numeric(df["round_number"], errors="coerce")
    bad_round = df["round_number"].isna() | (df["round_number"] < 1) | (df["round_number"] % 1 != 0)
    if bad_round.any():
        issues.append(
            ValidationIssue(
                severity="warning",
                field="round_number",
                message="Dropped rows with invalid round_number (must be integer >= 1).",
                affected_rows=int(bad_round.sum()),
            )
        )

    # Validate side
    df["side"] = _normalize_side(df["side"])
    bad_side = df["side"].isna()
    if bad_side.any():
        issues.append(
            ValidationIssue(
                severity="warning",
                field="side",
                message="Dropped rows with unrecognized side (expected Attack or Defense).",
                affected_rows=int(bad_side.sum()),
            )
        )

    # Filter invalid required rows
    valid_req_mask = ~bad_round & ~bad_side
    for str_col in ("match_id", "map_name", "team", "player", "agent", "ability_name"):
        val = df[str_col]
        valid_req_mask &= val.notna() & (val != "") & (val.str.lower() != "nan")

    df = df.loc[valid_req_mask].copy()
    if not df.empty:
        df["round_number"] = df["round_number"].astype("int64")

    # Validate optional spatial columns strictly within [0.0, 1.0]
    for coord_col in ("cast_x", "cast_y", "land_x", "land_y"):
        if coord_col in df.columns:
            numeric_coord = pd.to_numeric(df[coord_col], errors="coerce")
            out_of_bounds = numeric_coord.notna() & ((numeric_coord < 0.0) | (numeric_coord > 1.0))
            if out_of_bounds.any():
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        field=coord_col,
                        message=f"Nulled out-of-range '{coord_col}' values outside [0.0, 1.0].",
                        affected_rows=int(out_of_bounds.sum()),
                    )
                )
                numeric_coord = numeric_coord.mask(out_of_bounds, np.nan)
            df[coord_col] = numeric_coord.astype("float64")

    # Validate optional phase_time_sec
    if "phase_time_sec" in df.columns:
        phase = pd.to_numeric(df["phase_time_sec"], errors="coerce")
        neg_phase = phase.notna() & (phase < 0.0)
        if neg_phase.any():
            issues.append(
                ValidationIssue(
                    severity="warning",
                    field="phase_time_sec",
                    message="Nulled negative phase_time_sec values.",
                    affected_rows=int(neg_phase.sum()),
                )
            )
            phase = phase.mask(neg_phase, np.nan)
        df["phase_time_sec"] = phase.astype("float64")

    # Validate optional numeric impact metrics
    for num_col in ("targets_affected", "damage_dealt"):
        if num_col in df.columns:
            val = pd.to_numeric(df[num_col], errors="coerce")
            neg = val.notna() & (val < 0.0)
            if neg.any():
                issues.append(
                    ValidationIssue(
                        severity="warning",
                        field=num_col,
                        message=f"Nulled negative '{num_col}' values.",
                        affected_rows=int(neg.sum()),
                    )
                )
                val = val.mask(neg, np.nan)
            df[num_col] = val.astype("float64")

    # Validate optional boolean impact columns
    for bool_col in ("led_to_kill", "led_to_assist"):
        if bool_col in df.columns:
            df[bool_col] = _coerce_nullable_bool(df[bool_col])

    # Clean optional string columns if provided
    for opt_str in ("round_winner", "buy_type", "site_zone", "match_date", "ability_slot", "ability_category"):
        if opt_str in df.columns:
            cleaned = df[opt_str].astype("string").str.strip()
            cleaned = cleaned.mask(cleaned.isin(["", "nan", "NaN", "None", "<NA>"]), pd.NA)
            df[opt_str] = cleaned

    # Static catalog enrichment ONLY for ability metadata (never match performance stats)
    if "ability_category" not in df.columns and not df.empty:
        df["ability_category"] = [
            infer_ability_metadata(str(a), str(ab))[1]
            for a, ab in zip(df["agent"], df["ability_name"])
        ]
    if "ability_slot" not in df.columns and not df.empty:
        inferred_slots = [
            infer_ability_metadata(str(a), str(ab))[0]
            for a, ab in zip(df["agent"], df["ability_name"])
        ]
        if any(slot is not None for slot in inferred_slots):
            df["ability_slot"] = pd.Series(inferred_slots, index=df.index, dtype="string")

    valid_output = int(len(df))
    dropped = total_input - valid_output
    is_valid = valid_output > 0

    if valid_output == 0:
        issues.append(
            ValidationIssue(
                severity="error",
                field="rows",
                message="Zero valid rows remained after validation.",
                affected_rows=total_input,
            )
        )

    capabilities = _detect_capabilities(df)
    report = ValidationReport(
        is_valid=is_valid,
        total_rows_input=total_input,
        valid_rows_output=valid_output,
        dropped_rows=dropped,
        present_columns=present_cols,
        missing_required_columns=missing_req,
        missing_optional_columns=missing_opt,
        issues=tuple(issues),
    )
    return DatasetBundle(
        events=df.reset_index(drop=True),
        metadata=metadata,
        capabilities=capabilities,
        validation=report,
    )


def load_csv_bundle(
    source: Path | str | BinaryIO | TextIO,
    *,
    source_label: str = "Uploaded CSV",
    provenance: DataProvenance = DataProvenance.VERIFIED_UPLOAD,
    description: str = "User-provided VALORANT match utility dataset.",
) -> DatasetBundle:
    """Load a CSV file or stream, validate it, and return a provenance-tagged DatasetBundle."""
    try:
        if isinstance(source, (Path, str)):
            raw_df = pd.read_csv(Path(source))
        else:
            if hasattr(source, "seek"):
                source.seek(0)
            raw_df = pd.read_csv(source)
    except Exception as exc:
        report = ValidationReport(
            is_valid=False,
            total_rows_input=0,
            valid_rows_output=0,
            dropped_rows=0,
            present_columns=(),
            missing_required_columns=REQUIRED_COLUMNS,
            missing_optional_columns=OPTIONAL_COLUMNS,
            issues=(
                ValidationIssue(
                    severity="error",
                    field="file",
                    message=f"Failed to parse CSV: {exc}",
                    affected_rows=0,
                ),
            ),
        )
        metadata = DatasetMetadata(
            provenance=provenance,
            source_label=source_label,
            description=description,
        )
        return DatasetBundle(
            events=pd.DataFrame(),
            metadata=metadata,
            capabilities=DatasetCapabilities(),
            validation=report,
        )

    metadata = DatasetMetadata(
        provenance=provenance,
        source_label=source_label,
        description=description,
    )
    return validate_and_build_bundle(raw_df, metadata=metadata)


def export_dataframe_to_csv_bytes(
    df: pd.DataFrame,
    metadata: DatasetMetadata,
) -> bytes:
    """Serialize any DataFrame to UTF-8 CSV bytes with explicit provenance columns."""
    export_df = df.copy()
    export_df.insert(0, "data_provenance", metadata.provenance.value)
    export_df.insert(1, "dataset_source_label", metadata.source_label)
    buf = io.StringIO()
    export_df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8")


def build_upload_template_csv() -> str:
    """Return a blank CSV schema header with all supported VANTAGE columns."""
    return ",".join(ALL_CANONICAL_COLUMNS) + "\n"
