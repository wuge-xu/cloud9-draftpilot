"""DraftPilot core package for Cloud9 x JetBrains Category 2 (LoL Fearless Draft Coach)."""

from .ddragon import (
    ROLES,
    ChampionProfile,
    fetch_live_ddragon_bundle,
    load_champion_catalog,
)
from .fearless_engine import (
    DRAFT_SEQUENCE,
    FearlessDraftSeries,
    create_game5_crisis_scenario,
)
from .planner import (
    compute_next_game_planner,
    compute_pool_heatmap,
    recommend_draft_actions,
)
from .report import build_coach_report, canonical_json, sha256_canonical

__all__ = [
    "ROLES",
    "DRAFT_SEQUENCE",
    "ChampionProfile",
    "FearlessDraftSeries",
    "build_coach_report",
    "canonical_json",
    "compute_next_game_planner",
    "compute_pool_heatmap",
    "create_game5_crisis_scenario",
    "fetch_live_ddragon_bundle",
    "load_champion_catalog",
    "recommend_draft_actions",
    "sha256_canonical",
]
