"""Analytics engine modules for VANTAGE."""

from vantage.analytics.ability_metrics import (
    compute_ability_usage,
    compute_category_summary,
    compute_timing_distribution,
)
from vantage.analytics.insights import InsightItem, generate_automated_insights
from vantage.analytics.match_metrics import (
    MatchOverviewKPIs,
    compute_buy_type_summary,
    compute_match_overview,
    compute_side_summary,
    extract_team_round_records,
)
from vantage.analytics.round_analysis import (
    compute_round_timeline,
    compute_win_vs_loss_utility,
)
from vantage.analytics.spatial import (
    SpatialGridResult,
    compute_cast_to_land_vectors,
    compute_spatial_grid,
    compute_zone_distribution,
)
from vantage.analytics.team_compare import (
    compute_team_category_mix,
    compute_team_profiles,
)

__all__ = [
    "InsightItem",
    "MatchOverviewKPIs",
    "SpatialGridResult",
    "compute_ability_usage",
    "compute_buy_type_summary",
    "compute_cast_to_land_vectors",
    "compute_category_summary",
    "compute_match_overview",
    "compute_round_timeline",
    "compute_side_summary",
    "compute_spatial_grid",
    "compute_team_category_mix",
    "compute_team_profiles",
    "compute_timing_distribution",
    "compute_win_vs_loss_utility",
    "compute_zone_distribution",
    "extract_team_round_records",
    "generate_automated_insights",
]
