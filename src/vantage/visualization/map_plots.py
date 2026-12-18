"""Interactive 2D tactical map plots for utility heatmaps, scatters, and vectors."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

from vantage.analytics.spatial import SpatialGridResult
from vantage.config import get_map_spec
from vantage.visualization.theme import (
    CATEGORY_PALETTE,
    SIDE_COLORS,
    VANTAGE_COLORS,
    apply_vantage_layout,
)


def _add_map_schematic_shapes(fig: go.Figure, map_name: str) -> None:
    """Draw normalized [0, 1] tactical schematic zones and callout labels."""
    spec = get_map_spec(map_name)
    zone_styles = {
        "site": ("rgba(0, 174, 239, 0.12)", "rgba(0, 174, 239, 0.60)"),
        "mid": ("rgba(139, 92, 246, 0.10)", "rgba(139, 92, 246, 0.45)"),
        "spawn": ("rgba(147, 164, 195, 0.08)", "rgba(147, 164, 195, 0.35)"),
        "lane": ("rgba(36, 50, 75, 0.25)", "rgba(71, 85, 105, 0.45)"),
    }

    # Outer tactical boundary
    fig.add_shape(
        type="rect",
        x0=0.0,
        y0=0.0,
        x1=1.0,
        y1=1.0,
        line={"color": VANTAGE_COLORS["border"], "width": 1.5},
        fillcolor="rgba(11, 16, 27, 0.4)",
        layer="below",
    )

    for zone in spec.zones:
        fill_col, line_col = zone_styles.get(zone.kind, zone_styles["lane"])
        fig.add_shape(
            type="rect",
            x0=zone.x0,
            y0=zone.y0,
            x1=zone.x1,
            y1=zone.y1,
            fillcolor=fill_col,
            line={"color": line_col, "width": 1.2, "dash": "dot" if zone.kind != "site" else "solid"},
            layer="below",
        )
        fig.add_annotation(
            x=(zone.x0 + zone.x1) / 2.0,
            y=(zone.y0 + zone.y1) / 2.0,
            text=zone.name,
            showarrow=False,
            font={"size": 10, "color": "rgba(226, 232, 240, 0.65)"},
        )

    for choke_name, cx, cy in spec.choke_points:
        fig.add_annotation(
            x=cx,
            y=cy,
            text=f"◇ {choke_name}",
            showarrow=False,
            font={"size": 9, "color": "rgba(148, 163, 184, 0.60)"},
        )


def build_tactical_map_figure(
    events: pd.DataFrame,
    *,
    map_name: str,
    view_mode: str = "Heatmap + Scatter",
    color_by: str = "ability_category",
    grid: SpatialGridResult | None = None,
    vectors_df: pd.DataFrame | None = None,
) -> go.Figure:
    """Render an interactive 2D tactical map visualization in normalized coordinates."""
    fig = go.Figure()
    _add_map_schematic_shapes(fig, map_name)

    # Layer 1: Aggregate 2D density heatmap
    if view_mode in ("Aggregate Heatmap", "Heatmap + Scatter") and grid is not None:
        fig.add_trace(
            go.Heatmap(
                z=grid.density,
                x=grid.x_centers,
                y=grid.y_centers,
                colorscale=[
                    [0.0, "rgba(11, 16, 27, 0.0)"],
                    [0.2, "rgba(0, 174, 239, 0.28)"],
                    [0.55, "rgba(245, 158, 11, 0.58)"],
                    [1.0, "rgba(255, 70, 85, 0.88)"],
                ],
                zsmooth="best",
                showscale=True,
                colorbar={
                    "title": {"text": "Casts", "font": {"color": VANTAGE_COLORS["text"]}},
                    "tickfont": {"color": VANTAGE_COLORS["muted"]},
                },
                hovertemplate="Grid X: %{x:.2f}<br>Grid Y: %{y:.2f}<br>Density: %{z:.1f}<extra></extra>",
                name="Utility Density",
            )
        )

    # Layer 2: Cast -> Landing trajectory vectors
    if view_mode == "Cast-to-Land Vectors" and vectors_df is not None and not vectors_df.empty:
        sample_vec = vectors_df.head(250)  # Keep browser rendering crisp for large datasets
        seg_x: list[float | None] = []
        seg_y: list[float | None] = []
        for _, row in sample_vec.iterrows():
            seg_x.extend([float(row["cast_x"]), float(row["land_x"]), None])
            seg_y.extend([float(row["cast_y"]), float(row["land_y"]), None])

        fig.add_trace(
            go.Scatter(
                x=seg_x,
                y=seg_y,
                mode="lines",
                line={"color": "rgba(0, 174, 239, 0.38)", "width": 1.4},
                name="Cast → Land Path",
                hoverinfo="skip",
            )
        )
        fig.add_trace(
            go.Scatter(
                x=sample_vec["cast_x"],
                y=sample_vec["cast_y"],
                mode="markers",
                marker={"size": 5, "color": VANTAGE_COLORS["muted"], "symbol": "circle-open"},
                name="Cast Origin",
                hoverinfo="skip",
            )
        )

    # Layer 3: Landing placement scatter markers
    if view_mode in ("Placement Scatter", "Heatmap + Scatter", "Cast-to-Land Vectors"):
        valid = events.loc[events["land_x"].notna() & events["land_y"].notna()].copy()
        if view_mode == "Cast-to-Land Vectors" and vectors_df is not None and not vectors_df.empty:
            valid = vectors_df.head(250).copy()

        if not valid.empty:
            group_col = color_by if color_by in valid.columns else "side"
            for key, grp in valid.groupby(group_col, observed=True):
                key_str = str(key)
                if group_col == "ability_category":
                    color = CATEGORY_PALETTE.get(key_str, VANTAGE_COLORS["cyan"])
                elif group_col == "side":
                    color = SIDE_COLORS.get(key_str, VANTAGE_COLORS["cyan"])
                else:
                    color = None

                custom_cols = [
                    grp["player"].astype(str),
                    grp["agent"].astype(str),
                    grp["ability_name"].astype(str),
                    grp["team"].astype(str),
                    grp["side"].astype(str),
                    grp["round_number"].astype(str),
                ]
                hover_tpl = (
                    "<b>%{customdata[2]}</b> (%{customdata[1]})<br>"
                    "Player: %{customdata[0]} | Team: %{customdata[3]}<br>"
                    "Side: %{customdata[4]} | Round %{customdata[5]}<br>"
                    "Land: (%{x:.3f}, %{y:.3f})<extra></extra>"
                )
                fig.add_trace(
                    go.Scatter(
                        x=grp["land_x"],
                        y=grp["land_y"],
                        mode="markers",
                        name=key_str,
                        marker={
                            "size": 8 if view_mode != "Heatmap + Scatter" else 7,
                            "color": color,
                            "opacity": 0.85,
                            "line": {"width": 1, "color": "#0B101B"},
                        },
                        customdata=list(zip(*custom_cols)),
                        hovertemplate=hover_tpl,
                    )
                )

    apply_vantage_layout(fig, title=f"{map_name} — {view_mode}", height=560)
    fig.update_xaxes(
        range=[-0.02, 1.02],
        showgrid=False,
        zeroline=False,
        title="Normalized Map X",
        scaleanchor="y",
        scaleratio=1,
    )
    # Invert Y so 0.0 (Defense Spawn) is top and 1.0 (Attack Spawn) is bottom
    fig.update_yaxes(
        range=[1.02, -0.02],
        showgrid=False,
        zeroline=False,
        title="Normalized Map Y (Defense Top / Attack Bottom)",
    )
    return fig
