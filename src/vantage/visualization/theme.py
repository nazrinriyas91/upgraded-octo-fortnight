"""Shared dark esports color tokens and Plotly layout styling."""

from __future__ import annotations

from typing import Final

import plotly.graph_objects as go

VANTAGE_COLORS: Final[dict[str, str]] = {
    "bg": "#0B101B",
    "surface": "#121A2A",
    "grid": "#1E2B45",
    "border": "#2A3B5C",
    "text": "#E6EDF7",
    "muted": "#93A4C3",
    "cyan": "#00AEEF",
    "red": "#FF4655",
    "emerald": "#10B981",
    "amber": "#F59E0B",
    "violet": "#8B5CF6",
    "indigo": "#3B82F6",
    "pink": "#EC4899",
    "teal": "#14B8A6",
}

SIDE_COLORS: Final[dict[str, str]] = {
    "Attack": VANTAGE_COLORS["red"],
    "Defense": VANTAGE_COLORS["cyan"],
}

CATEGORY_PALETTE: Final[dict[str, str]] = {
    "Smoke": "#00AEEF",
    "Flash": "#F59E0B",
    "Recon": "#10B981",
    "Molotov/Damage": "#FF4655",
    "Wall/Control": "#8B5CF6",
    "Trap/Stall": "#14B8A6",
    "Movement": "#3B82F6",
    "Ultimate": "#EC4899",
    "Other": "#93A4C3",
}

TEAM_PALETTE: Final[tuple[str, ...]] = (
    "#00AEEF",
    "#FF4655",
    "#10B981",
    "#F59E0B",
    "#8B5CF6",
    "#EC4899",
)


def apply_vantage_layout(
    fig: go.Figure,
    *,
    title: str = "",
    height: int = 380,
    show_legend: bool = True,
) -> go.Figure:
    """Apply consistent dark esports typography, gridlines, and margins to a Plotly figure."""
    fig.update_layout(
        title={
            "text": title,
            "font": {"size": 15, "color": VANTAGE_COLORS["text"]},
            "x": 0.01,
            "xanchor": "left",
        }
        if title
        else None,
        height=height,
        paper_bgcolor="rgba(18, 26, 42, 0.92)",
        plot_bgcolor="rgba(11, 16, 27, 0.85)",
        font={"family": "Inter, Segoe UI, sans-serif", "color": VANTAGE_COLORS["text"], "size": 12},
        margin={"l": 48, "r": 24, "t": 48 if title else 24, "b": 44},
        showlegend=show_legend,
        legend={
            "bgcolor": "rgba(18, 26, 42, 0.65)",
            "bordercolor": VANTAGE_COLORS["border"],
            "borderwidth": 1,
            "font": {"size": 11, "color": VANTAGE_COLORS["text"]},
        },
        hoverlabel={
            "bgcolor": "#0F172A",
            "bordercolor": VANTAGE_COLORS["cyan"],
            "font": {"color": "#F8FAFC", "size": 12},
        },
        xaxis={
            "gridcolor": VANTAGE_COLORS["grid"],
            "zerolinecolor": VANTAGE_COLORS["border"],
            "tickfont": {"color": VANTAGE_COLORS["muted"]},
        },
        yaxis={
            "gridcolor": VANTAGE_COLORS["grid"],
            "zerolinecolor": VANTAGE_COLORS["border"],
            "tickfont": {"color": VANTAGE_COLORS["muted"]},
        },
    )
    return fig
