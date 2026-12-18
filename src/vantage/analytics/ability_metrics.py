"""Ability usage statistics, category breakdowns, and timing distributions."""

from __future__ import annotations

import numpy as np
import pandas as pd

from vantage.analytics.match_metrics import extract_team_round_records
from vantage.data.models import DatasetBundle


def compute_ability_usage(bundle: DatasetBundle) -> pd.DataFrame:
    """Compute per-ability usage counts, per-round rates, and optional impact metrics."""
    df = bundle.events
    if df.empty:
        return pd.DataFrame()

    caps = bundle.capabilities
    team_rounds = extract_team_round_records(bundle)
    total_team_rounds = max(1, int(len(team_rounds)))
    total_casts = float(len(df))

    group_cols = ["agent", "ability_name"]
    if "ability_category" in df.columns:
        group_cols.append("ability_category")

    agg_spec: dict[str, tuple[str, str]] = {
        "total_casts": ("ability_name", "count"),
        "players_count": ("player", "nunique"),
    }
    if caps.has_ability_slot and "ability_slot" in df.columns:
        agg_spec["ability_slot"] = ("ability_slot", "first")
    if caps.has_phase_time and "phase_time_sec" in df.columns:
        agg_spec["avg_phase_time_sec"] = ("phase_time_sec", "mean")
    if caps.has_targets_affected and "targets_affected" in df.columns:
        agg_spec["mean_targets_affected"] = ("targets_affected", "mean")
    if caps.has_damage_dealt and "damage_dealt" in df.columns:
        agg_spec["total_damage_dealt"] = ("damage_dealt", "sum")
        agg_spec["avg_damage_per_cast"] = ("damage_dealt", "mean")

    grouped = (
        df.groupby(group_cols, as_index=False, observed=True)
        .agg(**agg_spec)
        .sort_values("total_casts", ascending=False)
        .reset_index(drop=True)
    )

    grouped["share_pct"] = (grouped["total_casts"] / total_casts * 100.0).round(2)
    grouped["casts_per_team_round"] = (grouped["total_casts"] / total_team_rounds).round(3)

    if caps.has_led_to_kill and "led_to_kill" in df.columns:
        kill_rates = (
            df.groupby(group_cols, as_index=False, observed=True)["led_to_kill"]
            .apply(lambda s: round(float(s.dropna().astype("float64").mean() * 100.0), 2) if not s.dropna().empty else np.nan)
            .rename(columns={"led_to_kill": "kill_conversion_pct"})
        )
        grouped = grouped.merge(kill_rates, on=group_cols, how="left")

    if caps.has_led_to_assist and "led_to_assist" in df.columns:
        assist_rates = (
            df.groupby(group_cols, as_index=False, observed=True)["led_to_assist"]
            .apply(lambda s: round(float(s.dropna().astype("float64").mean() * 100.0), 2) if not s.dropna().empty else np.nan)
            .rename(columns={"led_to_assist": "assist_conversion_pct"})
        )
        grouped = grouped.merge(assist_rates, on=group_cols, how="left")

    for round_col in ("avg_phase_time_sec", "mean_targets_affected", "avg_damage_per_cast", "total_damage_dealt"):
        if round_col in grouped.columns:
            grouped[round_col] = grouped[round_col].round(2)

    return grouped


def compute_category_summary(bundle: DatasetBundle) -> pd.DataFrame:
    """Summarize utility usage grouped by tactical category and side."""
    df = bundle.events
    if df.empty or "ability_category" not in df.columns:
        return pd.DataFrame()

    total_casts = float(len(df))
    rows: list[dict[str, object]] = []

    for category, grp in df.groupby("ability_category", observed=True):
        casts = int(len(grp))
        row: dict[str, object] = {
            "ability_category": str(category),
            "total_casts": casts,
            "share_pct": round((casts / total_casts) * 100.0, 2) if total_casts > 0 else 0.0,
            "attack_casts": int((grp["side"] == "Attack").sum()),
            "defense_casts": int((grp["side"] == "Defense").sum()),
        }
        if bundle.capabilities.has_phase_time and "phase_time_sec" in grp.columns:
            valid_phase = grp["phase_time_sec"].dropna()
            row["avg_phase_time_sec"] = round(float(valid_phase.mean()), 2) if not valid_phase.empty else None
        if bundle.capabilities.has_led_to_kill and "led_to_kill" in grp.columns:
            valid_kill = grp["led_to_kill"].dropna()
            row["kill_conversion_pct"] = (
                round(float(valid_kill.astype("float64").mean() * 100.0), 2) if not valid_kill.empty else None
            )
        rows.append(row)

    return pd.DataFrame(rows).sort_values("total_casts", ascending=False).reset_index(drop=True)


def compute_timing_distribution(
    bundle: DatasetBundle,
    *,
    bin_width_sec: float = 15.0,
) -> pd.DataFrame:
    """Bucket ability casts into round timing intervals strictly when phase_time_sec exists."""
    df = bundle.events
    if df.empty or not bundle.capabilities.has_phase_time or "phase_time_sec" not in df.columns:
        return pd.DataFrame()

    valid = df.loc[df["phase_time_sec"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    max_time = max(100.0, float(valid["phase_time_sec"].max()))
    edges = np.arange(0.0, max_time + bin_width_sec, bin_width_sec)
    if len(edges) < 2:
        edges = np.array([0.0, bin_width_sec])

    labels = [f"{int(edges[i])}–{int(edges[i + 1])}s" for i in range(len(edges) - 1)]
    valid["timing_window"] = pd.cut(
        valid["phase_time_sec"],
        bins=edges,
        labels=labels,
        include_lowest=True,
        right=True,
    )

    summary = (
        valid.groupby(["timing_window", "side"], as_index=False, observed=False)
        .size()
        .rename(columns={"size": "casts"})
    )
    summary["timing_window"] = summary["timing_window"].astype(str)
    return summary
