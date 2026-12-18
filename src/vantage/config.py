"""Application constants, schema specifications, and VALORANT reference catalogs."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Final

# Project root resolved safely on Windows and POSIX
PROJECT_ROOT: Final[Path] = Path(__file__).resolve().parents[2]
ASSETS_DIR: Final[Path] = PROJECT_ROOT / "assets"
STYLES_DIR: Final[Path] = ASSETS_DIR / "styles"
DATA_DIR: Final[Path] = PROJECT_ROOT / "data"
DEMO_DATA_DIR: Final[Path] = DATA_DIR / "demo"
SCHEMAS_DIR: Final[Path] = DATA_DIR / "schemas"

# Canonical column definitions
REQUIRED_COLUMNS: Final[tuple[str, ...]] = (
    "match_id",
    "map_name",
    "round_number",
    "side",
    "team",
    "player",
    "agent",
    "ability_name",
)

OPTIONAL_COLUMNS: Final[tuple[str, ...]] = (
    "match_date",
    "ability_slot",
    "ability_category",
    "phase_time_sec",
    "cast_x",
    "cast_y",
    "land_x",
    "land_y",
    "round_winner",
    "buy_type",
    "site_zone",
    "targets_affected",
    "damage_dealt",
    "led_to_kill",
    "led_to_assist",
)

ALL_CANONICAL_COLUMNS: Final[tuple[str, ...]] = REQUIRED_COLUMNS + OPTIONAL_COLUMNS

VALID_SIDES: Final[frozenset[str]] = frozenset({"Attack", "Defense"})
VALID_BUY_TYPES: Final[tuple[str, ...]] = ("Eco", "Half", "Force", "Full")
VALID_SLOTS: Final[tuple[str, ...]] = ("C", "Q", "E", "X")

UTILITY_CATEGORIES: Final[tuple[str, ...]] = (
    "Smoke",
    "Flash",
    "Recon",
    "Molotov/Damage",
    "Wall/Control",
    "Trap/Stall",
    "Movement",
    "Ultimate",
    "Other",
)


@dataclass(frozen=True)
class MapZone:
    """Normalized [0, 1] bounding region representing a schematic map callout zone."""

    name: str
    x0: float
    y0: float
    x1: float
    y1: float
    kind: str = "lane"  # "site", "mid", "spawn", "lane"


@dataclass(frozen=True)
class MapSpec:
    """Schematic tactical geometry for rendering clean 2D utility overlays."""

    name: str
    zones: tuple[MapZone, ...]
    choke_points: tuple[tuple[str, float, float], ...]


MAP_SPECS: Final[dict[str, MapSpec]] = {
    "Ascent": MapSpec(
        name="Ascent",
        zones=(
            MapZone("A Site", 0.64, 0.22, 0.88, 0.44, "site"),
            MapZone("B Site", 0.12, 0.22, 0.36, 0.44, "site"),
            MapZone("Mid", 0.40, 0.34, 0.60, 0.66, "mid"),
            MapZone("A Main", 0.68, 0.48, 0.86, 0.72, "lane"),
            MapZone("B Main", 0.14, 0.48, 0.32, 0.72, "lane"),
            MapZone("Defense Spawn", 0.34, 0.06, 0.66, 0.18, "spawn"),
            MapZone("Attack Spawn", 0.34, 0.80, 0.66, 0.94, "spawn"),
        ),
        choke_points=(
            ("A Main", 0.74, 0.46),
            ("A Tree", 0.60, 0.32),
            ("Mid Catwalk", 0.56, 0.45),
            ("Mid Market", 0.38, 0.36),
            ("B Main", 0.25, 0.46),
        ),
    ),
    "Bind": MapSpec(
        name="Bind",
        zones=(
            MapZone("A Site", 0.62, 0.20, 0.88, 0.44, "site"),
            MapZone("B Site", 0.12, 0.20, 0.38, 0.44, "site"),
            MapZone("A Short", 0.52, 0.46, 0.68, 0.68, "lane"),
            MapZone("A Bath", 0.76, 0.46, 0.90, 0.68, "lane"),
            MapZone("B Hookah", 0.26, 0.46, 0.42, 0.64, "lane"),
            MapZone("B Long", 0.10, 0.46, 0.22, 0.74, "lane"),
            MapZone("Defense Spawn", 0.34, 0.06, 0.66, 0.18, "spawn"),
            MapZone("Attack Spawn", 0.34, 0.80, 0.66, 0.94, "spawn"),
        ),
        choke_points=(
            ("A Lamps", 0.62, 0.38),
            ("A Showers", 0.82, 0.45),
            ("B Hookah", 0.34, 0.46),
            ("B Garden", 0.16, 0.46),
        ),
    ),
    "Haven": MapSpec(
        name="Haven",
        zones=(
            MapZone("A Site", 0.68, 0.20, 0.90, 0.42, "site"),
            MapZone("B Site", 0.40, 0.26, 0.60, 0.46, "site"),
            MapZone("C Site", 0.10, 0.20, 0.32, 0.42, "site"),
            MapZone("Mid", 0.38, 0.50, 0.62, 0.70, "mid"),
            MapZone("A Long", 0.74, 0.46, 0.88, 0.72, "lane"),
            MapZone("C Long", 0.12, 0.46, 0.24, 0.72, "lane"),
            MapZone("Defense Spawn", 0.34, 0.06, 0.66, 0.18, "spawn"),
            MapZone("Attack Spawn", 0.34, 0.80, 0.66, 0.94, "spawn"),
        ),
        choke_points=(
            ("A Short", 0.66, 0.44),
            ("A Long", 0.80, 0.44),
            ("Garage", 0.33, 0.44),
            ("C Long", 0.18, 0.44),
        ),
    ),
    "Lotus": MapSpec(
        name="Lotus",
        zones=(
            MapZone("A Site", 0.68, 0.22, 0.90, 0.44, "site"),
            MapZone("B Site", 0.40, 0.28, 0.60, 0.48, "site"),
            MapZone("C Site", 0.10, 0.22, 0.32, 0.44, "site"),
            MapZone("A Rubble", 0.68, 0.48, 0.86, 0.70, "lane"),
            MapZone("C Mound", 0.14, 0.48, 0.32, 0.70, "lane"),
            MapZone("Defense Spawn", 0.34, 0.06, 0.66, 0.18, "spawn"),
            MapZone("Attack Spawn", 0.34, 0.80, 0.66, 0.94, "spawn"),
        ),
        choke_points=(
            ("A Main", 0.76, 0.46),
            ("A Tree", 0.63, 0.36),
            ("B Main", 0.50, 0.50),
            ("C Main", 0.22, 0.46),
        ),
    ),
}

DEFAULT_MAP_SPEC: Final[MapSpec] = MapSpec(
    name="Generic Tactical Grid",
    zones=(
        MapZone("A Site", 0.64, 0.22, 0.88, 0.44, "site"),
        MapZone("B Site", 0.12, 0.22, 0.36, 0.44, "site"),
        MapZone("Mid", 0.40, 0.36, 0.60, 0.64, "mid"),
        MapZone("Defense Spawn", 0.34, 0.06, 0.66, 0.18, "spawn"),
        MapZone("Attack Spawn", 0.34, 0.80, 0.66, 0.94, "spawn"),
    ),
    choke_points=(),
)


@dataclass(frozen=True)
class AgentInfo:
    """Reference role and known abilities for an agent."""

    role: str
    abilities: dict[str, tuple[str, str]]  # ability_name -> (slot, category)


AGENT_CATALOG: Final[dict[str, AgentInfo]] = {
    "Omen": AgentInfo(
        role="Controller",
        abilities={
            "Shrouded Step": ("C", "Movement"),
            "Paranoia": ("Q", "Flash"),
            "Dark Cover": ("E", "Smoke"),
            "From the Shadows": ("X", "Ultimate"),
        },
    ),
    "Brimstone": AgentInfo(
        role="Controller",
        abilities={
            "Stim Beacon": ("C", "Other"),
            "Incendiary": ("Q", "Molotov/Damage"),
            "Sky Smoke": ("E", "Smoke"),
            "Orbital Strike": ("X", "Ultimate"),
        },
    ),
    "Viper": AgentInfo(
        role="Controller",
        abilities={
            "Snake Bite": ("C", "Molotov/Damage"),
            "Poison Cloud": ("Q", "Smoke"),
            "Toxic Screen": ("E", "Wall/Control"),
            "Viper's Pit": ("X", "Ultimate"),
        },
    ),
    "Sova": AgentInfo(
        role="Initiator",
        abilities={
            "Owl Drone": ("C", "Recon"),
            "Shock Bolt": ("Q", "Molotov/Damage"),
            "Recon Bolt": ("E", "Recon"),
            "Hunter's Fury": ("X", "Ultimate"),
        },
    ),
    "Fade": AgentInfo(
        role="Initiator",
        abilities={
            "Prowler": ("C", "Recon"),
            "Seize": ("Q", "Trap/Stall"),
            "Haunt": ("E", "Recon"),
            "Nightfall": ("X", "Ultimate"),
        },
    ),
    "KAY/O": AgentInfo(
        role="Initiator",
        abilities={
            "FRAG/ment": ("C", "Molotov/Damage"),
            "FLASH/drive": ("Q", "Flash"),
            "ZERO/point": ("E", "Recon"),
            "NULL/cmd": ("X", "Ultimate"),
        },
    ),
    "Killjoy": AgentInfo(
        role="Sentinel",
        abilities={
            "Nanoswarm": ("C", "Molotov/Damage"),
            "Alarmbot": ("Q", "Trap/Stall"),
            "Turret": ("E", "Recon"),
            "Lockdown": ("X", "Ultimate"),
        },
    ),
    "Cypher": AgentInfo(
        role="Sentinel",
        abilities={
            "Trapwire": ("C", "Trap/Stall"),
            "Cyber Cage": ("Q", "Smoke"),
            "Spycam": ("E", "Recon"),
            "Neural Theft": ("X", "Ultimate"),
        },
    ),
    "Jett": AgentInfo(
        role="Duelist",
        abilities={
            "Cloudburst": ("C", "Smoke"),
            "Updraft": ("Q", "Movement"),
            "Tailwind": ("E", "Movement"),
            "Blade Storm": ("X", "Ultimate"),
        },
    ),
    "Raze": AgentInfo(
        role="Duelist",
        abilities={
            "Boom Bot": ("C", "Recon"),
            "Blast Pack": ("Q", "Movement"),
            "Paint Shells": ("E", "Molotov/Damage"),
            "Showstopper": ("X", "Ultimate"),
        },
    ),
}


def infer_agent_role(agent: str) -> str:
    """Return the agent's role from catalog, or 'Unknown' if unlisted."""
    info = AGENT_CATALOG.get(agent)
    return info.role if info is not None else "Unknown"


def infer_ability_metadata(agent: str, ability_name: str) -> tuple[str | None, str]:
    """Return (slot, category) from catalog if known; otherwise (None, 'Other')."""
    info = AGENT_CATALOG.get(agent)
    if info and ability_name in info.abilities:
        return info.abilities[ability_name]
    return (None, "Other")


def get_map_spec(map_name: str) -> MapSpec:
    """Return schematic map geometry for a known map or a generic fallback."""
    return MAP_SPECS.get(map_name, DEFAULT_MAP_SPEC)
