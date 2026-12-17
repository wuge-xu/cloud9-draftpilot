"""Canonical JSON & SHA-256 coach report builder (byte-identical to WebCrypto JS)."""

from __future__ import annotations

import hashlib
import json
from typing import Any

from .ddragon import ChampionProfile
from .fearless_engine import FearlessDraftSeries
from .planner import compute_next_game_planner, compute_pool_heatmap, recommend_draft_actions


def _canonicalize_value(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(k): _canonicalize_value(value[k]) for k in sorted(value.keys(), key=str)}
    if isinstance(value, (list, tuple)):
        return [_canonicalize_value(item) for item in value]
    return value


def canonical_json(obj: Any) -> str:
    """Produce deterministic sorted-key JSON with zero whitespace, identical to JS canonicalJson()."""
    return json.dumps(_canonicalize_value(obj), ensure_ascii=False, separators=(",", ":"))


def sha256_canonical(obj: Any) -> str:
    """Return lowercase hex SHA-256 of canonical_json(obj)."""
    return hashlib.sha256(canonical_json(obj).encode("utf-8")).hexdigest()


def build_coach_report(
    series: FearlessDraftSeries,
    by_id: dict[str, ChampionProfile],
    *,
    ddragon_version: str,
    data_source: str,
    game_index: int | None = None,
) -> dict[str, Any]:
    """Build deterministic coach report payload + canonical SHA-256 digest."""
    gi = series.active_game_index if game_index is None else game_index
    heatmap = compute_pool_heatmap(series, gi, by_id)
    next_plan = compute_next_game_planner(series, gi, by_id)
    recs = recommend_draft_actions(series, gi, by_id, limit=5)

    core_payload = {
        "schema": "draftpilot.coach_report.v1",
        "ddragon_version": ddragon_version,
        "data_source": data_source,
        "format_type": series.format_type,
        "blue_team": series.blue_team,
        "red_team": series.red_team,
        "active_game_number": gi + 1,
        "fearless_locked_count": heatmap["fearless_locked_total"],
        "fearless_locked_ids": sorted(series.get_fearless_locks(gi).keys()),
        "highest_risk_role": heatmap["highest_risk_role"],
        "role_risk_levels": {
            role: heatmap["roles"][role]["risk_level"]
            for role in sorted(heatmap["roles"].keys())
        },
        "top_recommendations": [
            {
                "champion_id": r["champion_id"],
                "score": r["score"],
                "primary_role": r["primary_role"],
            }
            for r in recs["recommendations"]
        ],
        "games": [g.to_dict() for g in series.games],
    }
    return {
        "report": core_payload,
        "heatmap": heatmap,
        "next_game_planner": next_plan,
        "recommendations": recs,
        "canonical_sha256": sha256_canonical(core_payload),
    }
