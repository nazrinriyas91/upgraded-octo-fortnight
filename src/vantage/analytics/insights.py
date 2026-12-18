"""Automated statistical insights derived strictly from verified dataset fields."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from vantage.analytics.ability_metrics import compute_ability_usage, compute_category_summary
from vantage.analytics.match_metrics import compute_side_summary, extract_team_round_records
from vantage.analytics.round_analysis import compute_round_timeline, compute_win_vs_loss_utility
from vantage.analytics.spatial import compute_zone_distribution
from vantage.data.models import DatasetBundle


@dataclass(frozen=True)
class InsightItem:
    """Single evidence-backed statistical insight."""

    category: str
    title: str
    finding: str
    metric_highlight: str
    sample_size: int
    tone: str  # "info" | "positive" | "warning"


def generate_automated_insights(bundle: DatasetBundle) -> list[InsightItem]:
    """Produce data-grounded statistical takeaways based strictly on available fields."""
    df = bundle.events
    if df.empty:
        return []

    caps = bundle.capabilities
    insights: list[InsightItem] = []

    # 1. Dominant utility category (always supported when category exists)
    cat_df = compute_category_summary(bundle)
    if not cat_df.empty:
        top_cat = cat_df.iloc[0]
        insights.append(
            InsightItem(
                category="Ability Mix",
                title=f"Primary Utility Focus: {top_cat['ability_category']}",
                finding=(
                    f"{top_cat['ability_category']} accounts for {top_cat['share_pct']:.1f}% of all recorded "
                    f"casts ({int(top_cat['total_casts'])} of {len(df)} events; "
                    f"{int(top_cat['attack_casts'])} Attack / {int(top_cat['defense_casts'])} Defense)."
                ),
                metric_highlight=f"{top_cat['share_pct']:.1f}% share",
                sample_size=int(len(df)),
                tone="info",
            )
        )

    # 2. Side utility & win-rate split
    side_df = compute_side_summary(bundle)
    if len(side_df) == 2:
        atk = side_df.loc[side_df["side"] == "Attack"].iloc[0]
        dfn = side_df.loc[side_df["side"] == "Defense"].iloc[0]
        cast_diff = float(atk["casts_per_round"]) - float(dfn["casts_per_round"])
        heavier_side = "Attack" if cast_diff >= 0 else "Defense"

        if (
            caps.has_round_winner
            and atk.get("win_rate_pct") is not None
            and dfn.get("win_rate_pct") is not None
            and int(atk["team_rounds"]) >= 3
            and int(dfn["team_rounds"]) >= 3
        ):
            wr_delta = abs(float(atk["win_rate_pct"]) - float(dfn["win_rate_pct"]))
            stronger_side = "Attack" if float(atk["win_rate_pct"]) >= float(dfn["win_rate_pct"]) else "Defense"
            insights.append(
                InsightItem(
                    category="Side Dynamics",
                    title=f"{stronger_side} Holds a {wr_delta:.1f} pp Win-Rate Edge",
                    finding=(
                        f"Attack won {atk['win_rate_pct']:.1f}% ({int(atk['team_rounds'])} team-rounds, "
                        f"{atk['casts_per_round']:.2f} casts/round) vs. Defense {dfn['win_rate_pct']:.1f}% "
                        f"({int(dfn['team_rounds'])} team-rounds, {dfn['casts_per_round']:.2f} casts/round). "
                        f"{heavier_side} deployed {abs(cast_diff):.2f} more casts per round."
                    ),
                    metric_highlight=f"+{wr_delta:.1f} pp",
                    sample_size=int(atk["team_rounds"] + dfn["team_rounds"]),
                    tone="positive" if wr_delta >= 8.0 else "info",
                )
            )
        else:
            insights.append(
                InsightItem(
                    category="Side Dynamics",
                    title=f"Higher Utility Spend on {heavier_side}",
                    finding=(
                        f"Attack averaged {atk['casts_per_round']:.2f} casts/round vs. "
                        f"Defense {dfn['casts_per_round']:.2f} casts/round (difference of {abs(cast_diff):.2f})."
                    ),
                    metric_highlight=f"{abs(cast_diff):.2f} casts/rd delta",
                    sample_size=int(atk["team_rounds"] + dfn["team_rounds"]),
                    tone="info",
                )
            )

    # 3. Utility volume vs. round win correlation (requires round_winner)
    if caps.has_round_winner:
        wl_df = compute_win_vs_loss_utility(bundle)
        team_rounds = extract_team_round_records(bundle)
        if len(wl_df) == 2 and "team_won" in team_rounds.columns:
            won_row = wl_df.loc[wl_df["outcome"] == "Won Round"].iloc[0]
            lost_row = wl_df.loc[wl_df["outcome"] == "Lost Round"].iloc[0]
            if int(won_row["team_rounds"]) >= 3 and int(lost_row["team_rounds"]) >= 3:
                delta = float(won_row["avg_casts_per_round"]) - float(lost_row["avg_casts_per_round"])
                valid_tr = team_rounds.loc[team_rounds["team_won"].notna()]
                corr_str = ""
                if len(valid_tr) >= 6 and valid_tr["utility_casts"].std() > 0:
                    r_val = float(
                        np.corrcoef(
                            valid_tr["utility_casts"].to_numpy(dtype=float),
                            valid_tr["team_won"].astype(float).to_numpy(),
                        )[0, 1]
                    )
                    if not np.isnan(r_val):
                        corr_str = f" (point-biserial r = {r_val:+.2f})"
                insights.append(
                    InsightItem(
                        category="Round Outcomes",
                        title="Winning Rounds Show Higher Utility Engagement" if delta > 0 else "Lower Utility Volume in Winning Rounds",
                        finding=(
                            f"Winning team-rounds averaged {won_row['avg_casts_per_round']:.2f} casts vs. "
                            f"{lost_row['avg_casts_per_round']:.2f} in losses ({delta:+.2f} casts/round){corr_str}."
                        ),
                        metric_highlight=f"{delta:+.2f} casts/rd",
                        sample_size=int(len(valid_tr)),
                        tone="positive" if delta > 0.4 else "info",
                    )
                )

    # 4. Timing profile (requires phase_time_sec)
    if caps.has_phase_time and not cat_df.empty and "avg_phase_time_sec" in cat_df.columns:
        timed_cats = cat_df.loc[cat_df["avg_phase_time_sec"].notna()].sort_values("avg_phase_time_sec")
        if not timed_cats.empty:
            earliest = timed_cats.iloc[0]
            latest = timed_cats.iloc[-1]
            insights.append(
                InsightItem(
                    category="Round Timing",
                    title=f"Earliest Cast Category: {earliest['ability_category']}",
                    finding=(
                        f"{earliest['ability_category']} is deployed earliest on average at {earliest['avg_phase_time_sec']:.1f}s "
                        f"into the round, whereas {latest['ability_category']} averages {latest['avg_phase_time_sec']:.1f}s."
                    ),
                    metric_highlight=f"{earliest['avg_phase_time_sec']:.1f}s avg",
                    sample_size=int(df["phase_time_sec"].notna().sum()),
                    tone="info",
                )
            )

    # 5. Spatial concentration (requires site_zone or landing coords)
    zone_df = compute_zone_distribution(bundle)
    if not zone_df.empty:
        top_zone = zone_df.iloc[0]
        source_note = (
            "reported site_zone tags"
            if top_zone["zone_source"] == "dataset_site_zone"
            else "coordinate bounding zones"
        )
        insights.append(
            InsightItem(
                category="Map Control",
                title=f"Highest Utility Concentration: {top_zone['site_zone']}",
                finding=(
                    f"{top_zone['site_zone']} absorbed {top_zone['share_pct']:.1f}% of mapped utility "
                    f"({int(top_zone['casts'])} casts: {int(top_zone['attack_casts'])} Attack / "
                    f"{int(top_zone['defense_casts'])} Defense), derived from {source_note}."
                ),
                metric_highlight=f"{top_zone['share_pct']:.1f}% zone share",
                sample_size=int(zone_df["casts"].sum()),
                tone="info",
            )
        )

    # 6. High-conversion ability (requires led_to_kill)
    if caps.has_led_to_kill:
        ab_df = compute_ability_usage(bundle)
        if not ab_df.empty and "kill_conversion_pct" in ab_df.columns:
            qualified = ab_df.loc[(ab_df["total_casts"] >= 5) & ab_df["kill_conversion_pct"].notna()]
            if not qualified.empty:
                best_ab = qualified.sort_values("kill_conversion_pct", ascending=False).iloc[0]
                insights.append(
                    InsightItem(
                        category="Utility Efficiency",
                        title=f"Top Kill-Conversion Ability: {best_ab['ability_name']} ({best_ab['agent']})",
                        finding=(
                            f"{best_ab['ability_name']} converted to kills on {best_ab['kill_conversion_pct']:.1f}% "
                            f"of casts across {int(best_ab['total_casts'])} recorded uses."
                        ),
                        metric_highlight=f"{best_ab['kill_conversion_pct']:.1f}% kill conv",
                        sample_size=int(best_ab["total_casts"]),
                        tone="positive",
                    )
                )

    # 7. Round-level utility spend anomaly (Z-score >= 1.75)
    timeline = compute_round_timeline(bundle)
    if len(timeline) >= 5 and timeline["total_casts"].std() > 0:
        mean_casts = float(timeline["total_casts"].mean())
        std_casts = float(timeline["total_casts"].std(ddof=0))
        if std_casts > 0:
            z_scores = (timeline["total_casts"] - mean_casts) / std_casts
            peak_idx = int(z_scores.abs().idxmax())
            peak_z = float(z_scores.iloc[peak_idx])
            if abs(peak_z) >= 1.75:
                peak_row = timeline.iloc[peak_idx]
                direction = "spike" if peak_z > 0 else "drop"
                insights.append(
                    InsightItem(
                        category="Anomaly Detection",
                        title=f"Utility {direction.title()} in {peak_row['match_id']} Round {int(peak_row['round_number'])}",
                        finding=(
                            f"Round {int(peak_row['round_number'])} ({peak_row['map_name']}) recorded "
                            f"{int(peak_row['total_casts'])} total casts vs. dataset mean {mean_casts:.1f} "
                            f"(z = {peak_z:+.2f})."
                        ),
                        metric_highlight=f"z = {peak_z:+.2f}",
                        sample_size=int(len(timeline)),
                        tone="warning",
                    )
                )

    return insights
