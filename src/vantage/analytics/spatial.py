"""Map-based spatial density grids, zone share, and cast-to-landing vectors."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from vantage.config import get_map_spec
from vantage.data.models import DatasetBundle


@dataclass(frozen=True)
class SpatialGridResult:
    """2D density matrix over normalized [0, 1] x [0, 1] map coordinates."""

    density: np.ndarray
    x_centers: np.ndarray
    y_centers: np.ndarray
    sample_count: int


def compute_spatial_grid(
    bundle: DatasetBundle,
    *,
    bins: int = 24,
) -> SpatialGridResult | None:
    """Compute a 2D landing-coordinate histogram strictly when land_x/land_y exist."""
    df = bundle.events
    if df.empty or not bundle.capabilities.has_landing_coords:
        return None

    valid = df.loc[df["land_x"].notna() & df["land_y"].notna()]
    if valid.empty:
        return None

    hist, x_edges, y_edges = np.histogram2d(
        valid["land_x"].to_numpy(dtype=float),
        valid["land_y"].to_numpy(dtype=float),
        bins=bins,
        range=[[0.0, 1.0], [0.0, 1.0]],
    )
    x_centers = (x_edges[:-1] + x_edges[1:]) / 2.0
    y_centers = (y_edges[:-1] + y_edges[1:]) / 2.0

    # Transpose so row index corresponds to Y and column index corresponds to X for Plotly heatmaps
    return SpatialGridResult(
        density=hist.T,
        x_centers=x_centers,
        y_centers=y_centers,
        sample_count=int(len(valid)),
    )


def _assign_geometric_zone(map_name: str, x: float, y: float) -> str:
    spec = get_map_spec(map_name)
    for zone in spec.zones:
        if zone.x0 <= x <= zone.x1 and zone.y0 <= y <= zone.y1:
            return zone.name
    return "Other / Connector"


def compute_zone_distribution(bundle: DatasetBundle) -> pd.DataFrame:
    """Compute utility share by map zone using explicit site_zone or coordinate geometry."""
    df = bundle.events
    if df.empty:
        return pd.DataFrame()

    caps = bundle.capabilities
    if caps.has_site_zone and "site_zone" in df.columns:
        valid = df.loc[df["site_zone"].notna()].copy()
        if valid.empty:
            return pd.DataFrame()
        zone_col = valid["site_zone"].astype(str)
        zone_source = "dataset_site_zone"
    elif caps.has_landing_coords:
        valid = df.loc[df["land_x"].notna() & df["land_y"].notna()].copy()
        if valid.empty:
            return pd.DataFrame()
        zone_col = pd.Series(
            [
                _assign_geometric_zone(str(m), float(x), float(y))
                for m, x, y in zip(valid["map_name"], valid["land_x"], valid["land_y"])
            ],
            index=valid.index,
        )
        zone_source = "geometric_map_spec"
    else:
        return pd.DataFrame()

    valid["resolved_zone"] = zone_col
    total = float(len(valid))
    summary = (
        valid.groupby("resolved_zone", as_index=False, observed=True)
        .agg(
            casts=("ability_name", "count"),
            attack_casts=("side", lambda s: int((s == "Attack").sum())),
            defense_casts=("side", lambda s: int((s == "Defense").sum())),
        )
        .rename(columns={"resolved_zone": "site_zone"})
        .sort_values("casts", ascending=False)
        .reset_index(drop=True)
    )
    summary["share_pct"] = (summary["casts"] / total * 100.0).round(2)
    summary["zone_source"] = zone_source
    return summary


def compute_cast_to_land_vectors(bundle: DatasetBundle) -> pd.DataFrame:
    """Extract cast-to-landing vector rows strictly when both coordinate pairs exist."""
    df = bundle.events
    if (
        df.empty
        or not bundle.capabilities.has_cast_coords
        or not bundle.capabilities.has_landing_coords
    ):
        return pd.DataFrame()

    mask = (
        df["cast_x"].notna()
        & df["cast_y"].notna()
        & df["land_x"].notna()
        & df["land_y"].notna()
    )
    vecs = df.loc[mask].copy()
    if vecs.empty:
        return pd.DataFrame()

    dx = vecs["land_x"] - vecs["cast_x"]
    dy = vecs["land_y"] - vecs["cast_y"]
    vecs["travel_distance"] = np.sqrt(dx * dx + dy * dy).round(4)
    return vecs.reset_index(drop=True)
