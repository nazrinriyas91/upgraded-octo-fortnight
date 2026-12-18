"""Round-by-round statistical progression and win/loss utility comparison."""

from __future__ import annotations

import pandas as pd

from vantage.analytics.match_metrics import extract_team_round_records
from vantage.data.models import DatasetBundle


def compute_round_timeline(bundle: DatasetBundle) -> pd.DataFrame:
    """Build a round-by-round statistical table across matches."""
    df = bundle.events
    if df.empty:
        return pd.DataFrame()

    caps = bundle.capabilities
    team_rounds = extract_team_round_records(bundle)

    # Aggregate side-split casts per (match_id, round_number)
    agg_spec: dict[str, tuple[str, str]] = {
        "map_name": ("map_name", "first"),
        "total_casts": ("ability_name", "count"),
        "attack_casts": ("side", lambda s: int((s == "Attack").sum())),
        "defense_casts": ("side", lambda s: int((s == "Defense").sum())),
    }
    if caps.has_round_winner and "round_winner" in df.columns:
        agg_spec["round_winner"] = ("round_winner", "first")
    if caps.has_phase_time and "phase_time_sec" in df.columns:
        agg_spec["avg_phase_time_sec"] = ("phase_time_sec", "mean")
        agg_spec["first_cast_sec"] = ("phase_time_sec", "min")
    if caps.has_damage_dealt and "damage_dealt" in df.columns:
        agg_spec["total_damage_dealt"] = ("damage_dealt", "sum")

    timeline = (
        df.groupby(["match_id", "round_number"], as_index=False, observed=True)
        .agg(**agg_spec)
        .sort_values(["match_id", "round_number"])
        .reset_index(drop=True)
    )

    if caps.has_buy_type and "buy_type" in team_rounds.columns:
        buy_summary = (
            team_rounds.groupby(["match_id", "round_number"], as_index=False, observed=True)
            .apply(
                lambda g: " vs ".join(f"{t}:{b}" for t, b in zip(g["team"], g["buy_type"].fillna("?"))),
                include_groups=False,
            )
            .rename(columns={None: "buy_matchup"})
        )
        timeline = timeline.merge(buy_summary, on=["match_id", "round_number"], how="left")

    for col in ("avg_phase_time_sec", "first_cast_sec", "total_damage_dealt"):
        if col in timeline.columns:
            timeline[col] = timeline[col].round(2)

    return timeline


def compute_win_vs_loss_utility(bundle: DatasetBundle) -> pd.DataFrame:
    """Compare utility metrics between winning and losing team-rounds when round_winner exists."""
    if bundle.events.empty or not bundle.capabilities.has_round_winner:
        return pd.DataFrame()

    team_rounds = extract_team_round_records(bundle)
    if "team_won" not in team_rounds.columns:
        return pd.DataFrame()

    valid = team_rounds.loc[team_rounds["team_won"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    valid["outcome"] = valid["team_won"].map({True: "Won Round", False: "Lost Round"})
    rows: list[dict[str, object]] = []

    for outcome in ("Won Round", "Lost Round"):
        grp = valid.loc[valid["outcome"] == outcome]
        if grp.empty:
            continue
        row: dict[str, object] = {
            "outcome": outcome,
            "team_rounds": int(len(grp)),
            "avg_casts_per_round": round(float(grp["utility_casts"].mean()), 2),
            "median_casts_per_round": round(float(grp["utility_casts"].median()), 2),
        }
        if "mean_phase_time_sec" in grp.columns and grp["mean_phase_time_sec"].notna().any():
            row["avg_phase_time_sec"] = round(float(grp["mean_phase_time_sec"].dropna().mean()), 2)
        if "first_cast_sec" in grp.columns and grp["first_cast_sec"].notna().any():
            row["avg_first_cast_sec"] = round(float(grp["first_cast_sec"].dropna().mean()), 2)
        if "total_damage_dealt" in grp.columns and grp["total_damage_dealt"].notna().any():
            row["avg_damage_per_round"] = round(float(grp["total_damage_dealt"].dropna().mean()), 2)
        if "kill_conversions" in grp.columns and grp["kill_conversions"].notna().any():
            row["avg_kill_conversions_per_round"] = round(float(grp["kill_conversions"].dropna().mean()), 2)
        rows.append(row)

    return pd.DataFrame(rows)
