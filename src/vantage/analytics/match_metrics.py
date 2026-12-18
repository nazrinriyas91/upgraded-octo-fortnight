"""Match-level KPI aggregations, side splits, and buy-type breakdowns."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from vantage.data.models import DatasetBundle


@dataclass(frozen=True)
class MatchOverviewKPIs:
    """Top-line match & utility metrics strictly reflecting available fields."""

    total_events: int
    total_matches: int
    total_rounds: int
    unique_teams: int
    unique_players: int
    avg_utility_per_team_round: float
    attack_casts: int
    defense_casts: int
    overall_team_round_win_rate: float | None
    attack_win_rate: float | None
    defense_win_rate: float | None
    mean_phase_time_sec: float | None
    total_damage_dealt: float | None
    utility_kill_conversion_pct: float | None


def extract_team_round_records(bundle: DatasetBundle) -> pd.DataFrame:
    """Aggregate utility events to unique (match_id, round_number, team) records.

    Only populates optional columns (team_won, buy_type, timing, impact) when
    genuinely present in the dataset.
    """
    df = bundle.events
    if df.empty:
        return pd.DataFrame(
            columns=["match_id", "round_number", "team", "map_name", "side", "utility_casts"]
        )

    caps = bundle.capabilities
    agg_spec: dict[str, tuple[str, str]] = {
        "map_name": ("map_name", "first"),
        "side": ("side", "first"),
        "utility_casts": ("ability_name", "count"),
    }
    if caps.has_round_winner and "round_winner" in df.columns:
        agg_spec["round_winner"] = ("round_winner", "first")
    if caps.has_buy_type and "buy_type" in df.columns:
        agg_spec["buy_type"] = ("buy_type", "first")
    if caps.has_phase_time and "phase_time_sec" in df.columns:
        agg_spec["mean_phase_time_sec"] = ("phase_time_sec", "mean")
        agg_spec["first_cast_sec"] = ("phase_time_sec", "min")
    if caps.has_targets_affected and "targets_affected" in df.columns:
        agg_spec["total_targets_affected"] = ("targets_affected", "sum")
    if caps.has_damage_dealt and "damage_dealt" in df.columns:
        agg_spec["total_damage_dealt"] = ("damage_dealt", "sum")
    if caps.has_led_to_kill and "led_to_kill" in df.columns:
        agg_spec["kill_conversions"] = ("led_to_kill", "sum")
    if caps.has_led_to_assist and "led_to_assist" in df.columns:
        agg_spec["assist_conversions"] = ("led_to_assist", "sum")

    team_rounds = (
        df.groupby(["match_id", "round_number", "team"], as_index=False, observed=True)
        .agg(**agg_spec)
        .sort_values(["match_id", "round_number", "team"])
        .reset_index(drop=True)
    )

    if "round_winner" in team_rounds.columns:
        has_winner = team_rounds["round_winner"].notna()
        team_rounds["team_won"] = pd.Series(pd.NA, index=team_rounds.index, dtype="boolean")
        team_rounds.loc[has_winner, "team_won"] = (
            team_rounds.loc[has_winner, "team"].astype("string")
            == team_rounds.loc[has_winner, "round_winner"].astype("string")
        )

    return team_rounds


def _safe_win_rate(team_rounds: pd.DataFrame) -> float | None:
    if "team_won" not in team_rounds.columns:
        return None
    valid = team_rounds["team_won"].dropna()
    if valid.empty:
        return None
    return round(float(valid.astype("float64").mean() * 100.0), 2)


def compute_match_overview(bundle: DatasetBundle) -> MatchOverviewKPIs:
    """Compute high-level dashboard KPIs without inventing missing metrics."""
    df = bundle.events
    if df.empty:
        return MatchOverviewKPIs(
            total_events=0,
            total_matches=0,
            total_rounds=0,
            unique_teams=0,
            unique_players=0,
            avg_utility_per_team_round=0.0,
            attack_casts=0,
            defense_casts=0,
            overall_team_round_win_rate=None,
            attack_win_rate=None,
            defense_win_rate=None,
            mean_phase_time_sec=None,
            total_damage_dealt=None,
            utility_kill_conversion_pct=None,
        )

    caps = bundle.capabilities
    team_rounds = extract_team_round_records(bundle)
    total_rounds = int(df[["match_id", "round_number"]].drop_duplicates().shape[0])
    avg_util = float(team_rounds["utility_casts"].mean()) if not team_rounds.empty else 0.0

    atk_casts = int((df["side"] == "Attack").sum())
    def_casts = int((df["side"] == "Defense").sum())

    atk_rounds = team_rounds.loc[team_rounds["side"] == "Attack"]
    def_rounds = team_rounds.loc[team_rounds["side"] == "Defense"]

    mean_phase: float | None = None
    if caps.has_phase_time and "phase_time_sec" in df.columns:
        valid_phase = df["phase_time_sec"].dropna()
        if not valid_phase.empty:
            mean_phase = round(float(valid_phase.mean()), 2)

    total_dmg: float | None = None
    if caps.has_damage_dealt and "damage_dealt" in df.columns:
        valid_dmg = df["damage_dealt"].dropna()
        if not valid_dmg.empty:
            total_dmg = round(float(valid_dmg.sum()), 1)

    kill_conv_pct: float | None = None
    if caps.has_led_to_kill and "led_to_kill" in df.columns:
        valid_kill = df["led_to_kill"].dropna()
        if not valid_kill.empty:
            kill_conv_pct = round(float(valid_kill.astype("float64").mean() * 100.0), 2)

    return MatchOverviewKPIs(
        total_events=int(len(df)),
        total_matches=int(df["match_id"].nunique()),
        total_rounds=total_rounds,
        unique_teams=int(df["team"].nunique()),
        unique_players=int(df["player"].nunique()),
        avg_utility_per_team_round=round(avg_util, 2),
        attack_casts=atk_casts,
        defense_casts=def_casts,
        overall_team_round_win_rate=_safe_win_rate(team_rounds),
        attack_win_rate=_safe_win_rate(atk_rounds),
        defense_win_rate=_safe_win_rate(def_rounds),
        mean_phase_time_sec=mean_phase,
        total_damage_dealt=total_dmg,
        utility_kill_conversion_pct=kill_conv_pct,
    )


def compute_side_summary(bundle: DatasetBundle) -> pd.DataFrame:
    """Summarize utility volume and round performance by Attack vs. Defense."""
    df = bundle.events
    if df.empty:
        return pd.DataFrame()

    team_rounds = extract_team_round_records(bundle)
    total_events = float(len(df))
    rows: list[dict[str, object]] = []

    for side in ("Attack", "Defense"):
        side_events = df.loc[df["side"] == side]
        side_rounds = team_rounds.loc[team_rounds["side"] == side]
        casts = int(len(side_events))
        n_rounds = int(len(side_rounds))
        row: dict[str, object] = {
            "side": side,
            "total_casts": casts,
            "share_pct": round((casts / total_events) * 100.0, 2) if total_events > 0 else 0.0,
            "team_rounds": n_rounds,
            "casts_per_round": round(casts / n_rounds, 2) if n_rounds > 0 else 0.0,
        }
        if bundle.capabilities.has_round_winner:
            row["win_rate_pct"] = _safe_win_rate(side_rounds)
        if bundle.capabilities.has_phase_time and "phase_time_sec" in side_events.columns:
            valid_phase = side_events["phase_time_sec"].dropna()
            row["avg_phase_time_sec"] = round(float(valid_phase.mean()), 2) if not valid_phase.empty else None
        rows.append(row)

    return pd.DataFrame(rows)


def compute_buy_type_summary(bundle: DatasetBundle) -> pd.DataFrame:
    """Summarize utility volume and win rate by economy buy_type when present."""
    if bundle.events.empty or not bundle.capabilities.has_buy_type:
        return pd.DataFrame()

    team_rounds = extract_team_round_records(bundle)
    valid = team_rounds.loc[team_rounds["buy_type"].notna()].copy()
    if valid.empty:
        return pd.DataFrame()

    rows: list[dict[str, object]] = []
    for buy_type, grp in valid.groupby("buy_type", observed=True):
        n_rounds = int(len(grp))
        total_casts = int(grp["utility_casts"].sum())
        row: dict[str, object] = {
            "buy_type": str(buy_type),
            "team_rounds": n_rounds,
            "total_casts": total_casts,
            "casts_per_round": round(total_casts / n_rounds, 2) if n_rounds > 0 else 0.0,
        }
        if bundle.capabilities.has_round_winner:
            row["win_rate_pct"] = _safe_win_rate(grp)
        rows.append(row)

    return pd.DataFrame(rows).sort_values("total_casts", ascending=False).reset_index(drop=True)
