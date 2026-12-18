"""Team-level performance comparison and utility composition profiles."""

from __future__ import annotations

import pandas as pd

from vantage.analytics.match_metrics import extract_team_round_records
from vantage.data.models import DatasetBundle


def compute_team_profiles(bundle: DatasetBundle) -> pd.DataFrame:
    """Compute side-by-side team utility and performance profiles from present fields."""
    df = bundle.events
    if df.empty:
        return pd.DataFrame()

    caps = bundle.capabilities
    team_rounds = extract_team_round_records(bundle)
    rows: list[dict[str, object]] = []

    for team_name, team_events in df.groupby("team", observed=True):
        t_rounds = team_rounds.loc[team_rounds["team"] == team_name]
        n_rounds = int(len(t_rounds))
        atk_rounds = t_rounds.loc[t_rounds["side"] == "Attack"]
        def_rounds = t_rounds.loc[t_rounds["side"] == "Defense"]

        total_casts = int(len(team_events))
        atk_casts = int((team_events["side"] == "Attack").sum())
        def_casts = int((team_events["side"] == "Defense").sum())

        row: dict[str, object] = {
            "team": str(team_name),
            "matches_played": int(team_events["match_id"].nunique()),
            "team_rounds": n_rounds,
            "total_casts": total_casts,
            "casts_per_round": round(total_casts / n_rounds, 2) if n_rounds > 0 else 0.0,
            "attack_casts_per_round": round(atk_casts / len(atk_rounds), 2) if len(atk_rounds) > 0 else None,
            "defense_casts_per_round": round(def_casts / len(def_rounds), 2) if len(def_rounds) > 0 else None,
        }

        if caps.has_round_winner and "team_won" in t_rounds.columns:
            valid_win = t_rounds["team_won"].dropna()
            row["win_rate_pct"] = (
                round(float(valid_win.astype("float64").mean() * 100.0), 2) if not valid_win.empty else None
            )
            atk_win = atk_rounds["team_won"].dropna()
            def_win = def_rounds["team_won"].dropna()
            row["attack_win_rate_pct"] = (
                round(float(atk_win.astype("float64").mean() * 100.0), 2) if not atk_win.empty else None
            )
            row["defense_win_rate_pct"] = (
                round(float(def_win.astype("float64").mean() * 100.0), 2) if not def_win.empty else None
            )

        if caps.has_phase_time and "phase_time_sec" in team_events.columns:
            valid_t = team_events["phase_time_sec"].dropna()
            row["avg_phase_time_sec"] = round(float(valid_t.mean()), 2) if not valid_t.empty else None

        if caps.has_damage_dealt and "damage_dealt" in team_events.columns:
            valid_d = team_events["damage_dealt"].dropna()
            row["damage_per_round"] = (
                round(float(valid_d.sum()) / n_rounds, 2) if (not valid_d.empty and n_rounds > 0) else None
            )

        if caps.has_led_to_kill and "led_to_kill" in team_events.columns:
            valid_k = team_events["led_to_kill"].dropna()
            row["kill_conversion_pct"] = (
                round(float(valid_k.astype("float64").mean() * 100.0), 2) if not valid_k.empty else None
            )

        rows.append(row)

    return pd.DataFrame(rows).sort_values("total_casts", ascending=False).reset_index(drop=True)


def compute_team_category_mix(bundle: DatasetBundle) -> pd.DataFrame:
    """Compute percentage distribution of ability categories per team."""
    df = bundle.events
    if df.empty or "ability_category" not in df.columns:
        return pd.DataFrame()

    counts = (
        df.groupby(["team", "ability_category"], as_index=False, observed=True)
        .size()
        .rename(columns={"size": "casts"})
    )
    team_totals = counts.groupby("team", observed=True)["casts"].transform("sum")
    counts["share_pct"] = (counts["casts"] / team_totals * 100.0).round(2)
    return counts.sort_values(["team", "casts"], ascending=[True, False]).reset_index(drop=True)
