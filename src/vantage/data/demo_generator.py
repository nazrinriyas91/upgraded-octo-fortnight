"""Deterministic synthetic demonstration dataset generator.

IMPORTANT:
All records generated here are 100% synthetic demonstration fixtures created solely
to illustrate VANTAGE's visualization and analytical capabilities. They do NOT
represent real VALORANT players, Cloud9 rosters, or actual match statistics.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from vantage.config import AGENT_CATALOG, MAP_SPECS, MapSpec
from vantage.data.loader import validate_and_build_bundle
from vantage.data.models import DataProvenance, DatasetBundle, DatasetMetadata

DEMO_SEED = 20260409


@dataclass(frozen=True)
class _SyntheticMatchPlan:
    match_id: str
    map_name: str
    team_a: str
    team_b: str
    total_rounds: int
    match_date: str


_SYNTHETIC_MATCHES: tuple[_SyntheticMatchPlan, ...] = (
    _SyntheticMatchPlan(
        match_id="SYNTH_MATCH_01_ASCENT",
        map_name="Ascent",
        team_a="SYNTH_AZURE",
        team_b="SYNTH_CRIMSON",
        total_rounds=22,
        match_date="2026-01-15",
    ),
    _SyntheticMatchPlan(
        match_id="SYNTH_MATCH_02_BIND",
        map_name="Bind",
        team_a="SYNTH_AZURE",
        team_b="SYNTH_CRIMSON",
        total_rounds=20,
        match_date="2026-01-15",
    ),
    _SyntheticMatchPlan(
        match_id="SYNTH_MATCH_03_HAVEN",
        map_name="Haven",
        team_a="SYNTH_COBALT",
        team_b="SYNTH_AMBER",
        total_rounds=24,
        match_date="2026-01-18",
    ),
)

_TEAM_COMPOSITIONS: dict[str, list[tuple[str, str]]] = {
    "SYNTH_AZURE": [
        ("DemoPlayer_A1", "Omen"),
        ("DemoPlayer_A2", "Sova"),
        ("DemoPlayer_A3", "KAY/O"),
        ("DemoPlayer_A4", "Jett"),
        ("DemoPlayer_A5", "Killjoy"),
    ],
    "SYNTH_CRIMSON": [
        ("DemoPlayer_B1", "Brimstone"),
        ("DemoPlayer_B2", "Fade"),
        ("DemoPlayer_B3", "Raze"),
        ("DemoPlayer_B4", "Cypher"),
        ("DemoPlayer_B5", "Viper"),
    ],
    "SYNTH_COBALT": [
        ("DemoPlayer_C1", "Omen"),
        ("DemoPlayer_C2", "Fade"),
        ("DemoPlayer_C3", "Jett"),
        ("DemoPlayer_C4", "Killjoy"),
        ("DemoPlayer_C5", "Brimstone"),
    ],
    "SYNTH_AMBER": [
        ("DemoPlayer_D1", "Viper"),
        ("DemoPlayer_D2", "Sova"),
        ("DemoPlayer_D3", "KAY/O"),
        ("DemoPlayer_D4", "Raze"),
        ("DemoPlayer_D5", "Cypher"),
    ],
}


def _zone_center(spec: MapSpec, kind_filter: tuple[str, ...], rng: np.random.Generator) -> tuple[str, float, float]:
    candidates = [z for z in spec.zones if z.kind in kind_filter]
    if not candidates:
        candidates = list(spec.zones)
    zone = candidates[int(rng.integers(0, len(candidates)))]
    x = float(np.clip(rng.normal((zone.x0 + zone.x1) / 2.0, (zone.x1 - zone.x0) * 0.25), 0.04, 0.96))
    y = float(np.clip(rng.normal((zone.y0 + zone.y1) / 2.0, (zone.y1 - zone.y0) * 0.25), 0.04, 0.96))
    return zone.name, round(x, 4), round(y, 4)


def _choke_point(spec: MapSpec, rng: np.random.Generator) -> tuple[str, float, float]:
    if not spec.choke_points:
        return _zone_center(spec, ("site", "lane"), rng)
    name, cx, cy = spec.choke_points[int(rng.integers(0, len(spec.choke_points)))]
    x = float(np.clip(rng.normal(cx, 0.035), 0.04, 0.96))
    y = float(np.clip(rng.normal(cy, 0.035), 0.04, 0.96))
    return name, round(x, 4), round(y, 4)


def generate_synthetic_demo_bundle(seed: int = DEMO_SEED) -> DatasetBundle:
    """Create a deterministic synthetic demonstration DatasetBundle."""
    rng = np.random.default_rng(seed)
    rows: list[dict[str, object]] = []

    for plan in _SYNTHETIC_MATCHES:
        map_spec = MAP_SPECS[plan.map_name]
        roster_a = _TEAM_COMPOSITIONS[plan.team_a]
        roster_b = _TEAM_COMPOSITIONS[plan.team_b]

        for round_num in range(1, plan.total_rounds + 1):
            # Halftime swap after round 12
            if round_num <= 12:
                team_sides = {plan.team_a: "Attack", plan.team_b: "Defense"}
            else:
                team_sides = {plan.team_a: "Defense", plan.team_b: "Attack"}

            # Economy cadence
            if round_num in (1, 13):
                buy_a, buy_b = "Eco", "Eco"
            elif round_num in (2, 14):
                buy_a, buy_b = ("Force", "Full") if rng.random() < 0.5 else ("Full", "Force")
            else:
                buy_a = str(rng.choice(["Full", "Full", "Full", "Force", "Half", "Eco"]))
                buy_b = str(rng.choice(["Full", "Full", "Full", "Force", "Half", "Eco"]))

            # Slight synthetic advantage for coordinated early utility on Full buys
            win_prob_a = 0.52 if team_sides[plan.team_a] == "Defense" else 0.48
            if buy_a == "Full" and buy_b != "Full":
                win_prob_a += 0.18
            elif buy_b == "Full" and buy_a != "Full":
                win_prob_a -= 0.18
            round_winner = plan.team_a if rng.random() < win_prob_a else plan.team_b

            for team_name, roster, buy_type in (
                (plan.team_a, roster_a, buy_a),
                (plan.team_b, roster_b, buy_b),
            ):
                side = team_sides[team_name]
                team_won = round_winner == team_name
                cast_scale = {"Eco": 0.55, "Half": 0.75, "Force": 0.85, "Full": 1.15}[buy_type]
                if team_won:
                    cast_scale += 0.10

                for player_name, agent_name in roster:
                    abilities = list(AGENT_CATALOG[agent_name].abilities.items())
                    for ability_name, (slot, category) in abilities:
                        base_prob = 0.22 if slot == "X" else 0.62
                        if rng.random() > min(0.95, base_prob * cast_scale):
                            continue

                        # Determine landing coordinate based on category & side
                        if category in ("Smoke", "Wall/Control") and side == "Attack":
                            zone_name, land_x, land_y = _choke_point(map_spec, rng)
                        elif category == "Trap/Stall" and side == "Defense":
                            zone_name, land_x, land_y = _zone_center(map_spec, ("site", "lane"), rng)
                        elif category == "Movement":
                            zone_name, land_x, land_y = _zone_center(map_spec, ("site", "mid", "lane"), rng)
                        else:
                            zone_name, land_x, land_y = _zone_center(map_spec, ("site", "mid", "lane"), rng)

                        # Cast origin positioned realistically behind landing point
                        spawn_bias_y = 0.12 if side == "Attack" else -0.10
                        if category in ("Trap/Stall", "Movement"):
                            cast_x = float(np.clip(land_x + rng.normal(0.0, 0.025), 0.03, 0.97))
                            cast_y = float(np.clip(land_y + rng.normal(0.0, 0.025), 0.03, 0.97))
                        else:
                            cast_x = float(np.clip(land_x + rng.normal(0.0, 0.06), 0.03, 0.97))
                            cast_y = float(np.clip(land_y + spawn_bias_y + rng.normal(0.0, 0.05), 0.03, 0.97))

                        # Realistic timing window in seconds (0..100s)
                        if category == "Recon":
                            phase_time = float(np.clip(rng.normal(14.0 if side == "Attack" else 18.0, 8.0), 1.5, 92.0))
                        elif category in ("Smoke", "Wall/Control"):
                            phase_time = float(np.clip(rng.normal(28.0, 14.0), 2.0, 95.0))
                        elif category == "Flash":
                            phase_time = float(np.clip(rng.normal(34.0, 15.0), 3.0, 95.0))
                        elif category == "Trap/Stall":
                            phase_time = float(np.clip(rng.normal(6.0 if side == "Defense" else 42.0, 6.0), 0.5, 88.0))
                        else:
                            phase_time = float(np.clip(rng.normal(40.0, 18.0), 2.0, 98.0))

                        # Impact metrics correlated with winning & damaging/disruptive abilities
                        hit_prob = 0.42 if team_won else 0.26
                        if category in ("Recon", "Flash", "Smoke"):
                            targets = int(rng.binomial(2, hit_prob))
                        elif category in ("Molotov/Damage", "Ultimate"):
                            targets = int(rng.binomial(2, hit_prob * 0.9))
                        else:
                            targets = int(rng.binomial(1, hit_prob * 0.6))

                        damage = (
                            round(float(rng.uniform(18.0, 85.0) * max(1, targets)), 1)
                            if (targets > 0 and category in ("Molotov/Damage", "Ultimate"))
                            else 0.0
                        )
                        led_to_kill = bool(targets > 0 and rng.random() < (0.36 if team_won else 0.16))
                        led_to_assist = bool(targets > 0 and not led_to_kill and rng.random() < 0.34)

                        rows.append(
                            {
                                "match_id": plan.match_id,
                                "match_date": plan.match_date,
                                "map_name": plan.map_name,
                                "round_number": round_num,
                                "side": side,
                                "team": team_name,
                                "player": player_name,
                                "agent": agent_name,
                                "ability_name": ability_name,
                                "ability_slot": slot,
                                "ability_category": category,
                                "phase_time_sec": round(phase_time, 1),
                                "cast_x": round(cast_x, 4),
                                "cast_y": round(cast_y, 4),
                                "land_x": round(land_x, 4),
                                "land_y": round(land_y, 4),
                                "round_winner": round_winner,
                                "buy_type": buy_type,
                                "site_zone": zone_name,
                                "targets_affected": targets,
                                "damage_dealt": damage,
                                "led_to_kill": led_to_kill,
                                "led_to_assist": led_to_assist,
                            }
                        )

    raw_df = pd.DataFrame(rows)
    metadata = DatasetMetadata(
        provenance=DataProvenance.DEMO_SYNTHETIC,
        source_label="VANTAGE Synthetic Demonstration Pack (Seed 20260409)",
        description=(
            "Programmatically generated synthetic VALORANT utility events across 3 fictional matches "
            "(SYNTH_AZURE vs SYNTH_CRIMSON, SYNTH_COBALT vs SYNTH_AMBER). For demonstration only."
        ),
        generator_seed=seed,
    )
    return validate_and_build_bundle(raw_df, metadata=metadata)
