"""Interactive Plotly chart builders for VANTAGE dashboard views."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from vantage.visualization.theme import (
    CATEGORY_PALETTE,
    SIDE_COLORS,
    TEAM_PALETTE,
    VANTAGE_COLORS,
    apply_vantage_layout,
)


def build_side_comparison_chart(side_df: pd.DataFrame) -> go.Figure:
    """Plot Attack vs. Defense casts/round and optional win rate."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = [SIDE_COLORS.get(str(s), VANTAGE_COLORS["cyan"]) for s in side_df["side"]]

    fig.add_trace(
        go.Bar(
            x=side_df["side"],
            y=side_df["casts_per_round"],
            name="Casts / Team-Round",
            marker_color=colors,
            text=side_df["casts_per_round"].map(lambda v: f"{v:.2f}"),
            textposition="auto",
        ),
        secondary_y=False,
    )

    if "win_rate_pct" in side_df.columns and side_df["win_rate_pct"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=side_df["side"],
                y=side_df["win_rate_pct"],
                name="Win Rate (%)",
                mode="markers+lines+text",
                marker={"size": 10, "color": VANTAGE_COLORS["amber"]},
                line={"color": VANTAGE_COLORS["amber"], "width": 2.5},
                text=side_df["win_rate_pct"].map(lambda v: f"{v:.1f}%" if pd.notna(v) else ""),
                textposition="top center",
            ),
            secondary_y=True,
        )

    apply_vantage_layout(fig, title="Side Comparison: Utility Rate & Win Rate", height=340)
    fig.update_yaxes(title_text="Casts / Team-Round", secondary_y=False)
    fig.update_yaxes(title_text="Win Rate (%)", range=[0, 105], showgrid=False, secondary_y=True)
    return fig


def build_category_breakdown_chart(cat_df: pd.DataFrame) -> go.Figure:
    """Horizontal stacked bar of utility categories split by Attack vs. Defense."""
    ordered = cat_df.sort_values("total_casts", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=ordered["ability_category"],
            x=ordered["attack_casts"],
            name="Attack",
            orientation="h",
            marker_color=SIDE_COLORS["Attack"],
        )
    )
    fig.add_trace(
        go.Bar(
            y=ordered["ability_category"],
            x=ordered["defense_casts"],
            name="Defense",
            orientation="h",
            marker_color=SIDE_COLORS["Defense"],
        )
    )
    apply_vantage_layout(fig, title="Utility Category Volume by Side", height=360)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Total Casts")
    return fig


def build_buy_type_chart(buy_df: pd.DataFrame) -> go.Figure:
    """Plot utility casts/round and win rate by economy tier."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(
        go.Bar(
            x=buy_df["buy_type"],
            y=buy_df["casts_per_round"],
            name="Casts / Team-Round",
            marker_color=VANTAGE_COLORS["cyan"],
            text=buy_df["casts_per_round"].map(lambda v: f"{v:.2f}"),
            textposition="auto",
        ),
        secondary_y=False,
    )
    if "win_rate_pct" in buy_df.columns and buy_df["win_rate_pct"].notna().any():
        fig.add_trace(
            go.Scatter(
                x=buy_df["buy_type"],
                y=buy_df["win_rate_pct"],
                name="Win Rate (%)",
                mode="markers+lines+text",
                marker={"size": 9, "color": VANTAGE_COLORS["emerald"]},
                line={"color": VANTAGE_COLORS["emerald"], "width": 2.5},
                text=buy_df["win_rate_pct"].map(lambda v: f"{v:.1f}%" if pd.notna(v) else ""),
                textposition="top center",
            ),
            secondary_y=True,
        )
    apply_vantage_layout(fig, title="Economy Tier vs. Utility Volume", height=340)
    fig.update_yaxes(title_text="Casts / Team-Round", secondary_y=False)
    fig.update_yaxes(title_text="Win Rate (%)", range=[0, 105], showgrid=False, secondary_y=True)
    return fig


def build_ability_ranking_chart(ability_df: pd.DataFrame, *, top_n: int = 12) -> go.Figure:
    """Top N abilities ranked by total casts, colored by ability category."""
    top = ability_df.head(top_n).sort_values("total_casts", ascending=True)
    labels = top["ability_name"] + " (" + top["agent"] + ")"
    if "ability_category" in top.columns:
        colors = [CATEGORY_PALETTE.get(str(c), VANTAGE_COLORS["cyan"]) for c in top["ability_category"]]
    else:
        colors = [VANTAGE_COLORS["cyan"]] * len(top)

    fig = go.Figure(
        go.Bar(
            y=labels,
            x=top["total_casts"],
            orientation="h",
            marker_color=colors,
            text=top["share_pct"].map(lambda v: f"{v:.1f}%"),
            textposition="outside",
            hovertemplate="%{y}<br>Casts: %{x}<br>Share: %{text}<extra></extra>",
        )
    )
    apply_vantage_layout(fig, title=f"Top {min(top_n, len(top))} Abilities by Cast Volume", height=420, show_legend=False)
    fig.update_xaxes(title_text="Total Casts")
    return fig


def build_timing_histogram_chart(timing_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of ability casts across round clock intervals."""
    fig = go.Figure()
    for side in ("Attack", "Defense"):
        sub = timing_df.loc[timing_df["side"] == side]
        if sub.empty:
            continue
        fig.add_trace(
            go.Bar(
                x=sub["timing_window"],
                y=sub["casts"],
                name=side,
                marker_color=SIDE_COLORS[side],
            )
        )
    apply_vantage_layout(fig, title="Utility Cast Timing Distribution (Round Clock)", height=360)
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Round Time Window")
    fig.update_yaxes(title_text="Casts")
    return fig


def build_round_timeline_chart(timeline_df: pd.DataFrame) -> go.Figure:
    """Round-by-round stacked utility casts split by Attack & Defense."""
    if timeline_df["match_id"].nunique() > 1:
        x_vals = timeline_df["match_id"].astype(str) + " R" + timeline_df["round_number"].astype(str)
    else:
        x_vals = "R" + timeline_df["round_number"].astype(str)

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=x_vals,
            y=timeline_df["attack_casts"],
            name="Attack Casts",
            marker_color=SIDE_COLORS["Attack"],
        )
    )
    fig.add_trace(
        go.Bar(
            x=x_vals,
            y=timeline_df["defense_casts"],
            name="Defense Casts",
            marker_color=SIDE_COLORS["Defense"],
        )
    )
    fig.add_trace(
        go.Scatter(
            x=x_vals,
            y=timeline_df["total_casts"],
            name="Total Round Casts",
            mode="lines+markers",
            line={"color": VANTAGE_COLORS["amber"], "width": 2},
            marker={"size": 5},
        )
    )
    apply_vantage_layout(fig, title="Round-by-Round Utility Volume Progression", height=390)
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title_text="Round")
    fig.update_yaxes(title_text="Casts")
    return fig


def build_win_loss_comparison_chart(wl_df: pd.DataFrame) -> go.Figure:
    """Compare average utility casts per round in Won vs. Lost rounds."""
    colors = [
        VANTAGE_COLORS["emerald"] if o == "Won Round" else VANTAGE_COLORS["red"]
        for o in wl_df["outcome"]
    ]
    fig = go.Figure(
        go.Bar(
            x=wl_df["outcome"],
            y=wl_df["avg_casts_per_round"],
            marker_color=colors,
            text=wl_df["avg_casts_per_round"].map(lambda v: f"{v:.2f}"),
            textposition="auto",
            name="Avg Casts / Round",
        )
    )
    apply_vantage_layout(fig, title="Winning vs. Losing Rounds: Avg Utility Casts", height=330, show_legend=False)
    fig.update_yaxes(title_text="Avg Casts / Team-Round")
    return fig


def build_team_category_mix_chart(mix_df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart comparing team utility category shares (%)."""
    fig = go.Figure()
    teams = mix_df["team"].unique().tolist()
    for idx, team_name in enumerate(teams):
        sub = mix_df.loc[mix_df["team"] == team_name]
        fig.add_trace(
            go.Bar(
                x=sub["ability_category"],
                y=sub["share_pct"],
                name=str(team_name),
                marker_color=TEAM_PALETTE[idx % len(TEAM_PALETTE)],
            )
        )
    apply_vantage_layout(fig, title="Team Utility Category Mix (%)", height=380)
    fig.update_layout(barmode="group")
    fig.update_xaxes(title_text="Utility Category")
    fig.update_yaxes(title_text="Share of Team Casts (%)")
    return fig


def build_team_radar_chart(mix_df: pd.DataFrame) -> go.Figure:
    """Radar chart comparing category share profile across teams."""
    categories = sorted(mix_df["ability_category"].unique().tolist())
    fig = go.Figure()
    if not categories:
        return apply_vantage_layout(fig, title="Team Tactical Profile Radar", height=380)

    for idx, (team_name, grp) in enumerate(mix_df.groupby("team", observed=True)):
        lookup = dict(zip(grp["ability_category"], grp["share_pct"]))
        values = [float(lookup.get(cat, 0.0)) for cat in categories]
        # Close loop
        theta = categories + [categories[0]]
        r_vals = values + [values[0]]
        color = TEAM_PALETTE[idx % len(TEAM_PALETTE)]

        fig.add_trace(
            go.Scatterpolar(
                r=r_vals,
                theta=theta,
                fill="toself",
                name=str(team_name),
                line={"color": color, "width": 2},
                opacity=0.65,
            )
        )

    apply_vantage_layout(fig, title="Team Utility Profile Radar (% Share)", height=400)
    fig.update_layout(
        polar={
            "bgcolor": "rgba(11, 16, 27, 0.75)",
            "radialaxis": {
                "visible": True,
                "gridcolor": VANTAGE_COLORS["grid"],
                "tickfont": {"color": VANTAGE_COLORS["muted"], "size": 10},
            },
            "angularaxis": {
                "gridcolor": VANTAGE_COLORS["grid"],
                "tickfont": {"color": VANTAGE_COLORS["text"], "size": 11},
            },
        }
    )
    return fig
