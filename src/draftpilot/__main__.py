"""CLI entry point for DraftPilot ($0.00 LoL Fearless Draft Coach)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import (
    build_coach_report,
    create_game5_crisis_scenario,
    load_champion_catalog,
)


def main() -> int:
    parser = argparse.ArgumentParser(description="DraftPilot — LoL Fearless Draft Coach ($0.00)")
    parser.add_argument("--crisis", action="store_true", help="Run Game 5 Crisis Scenario and output coach report JSON")
    parser.add_argument("--synthetic", action="store_true", help="Force synthetic offline fallback catalog")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent.parent.parent
    dd_path = root / "evidence" / "ddragon_latest_champion.json"
    catalog = load_champion_catalog(ddragon_json_path=dd_path, use_synthetic_fallback=args.synthetic)
    valid_ids = set(catalog["by_id"].keys())
    series = create_game5_crisis_scenario(valid_champion_ids=valid_ids)
    report = build_coach_report(
        series,
        catalog["by_id"],
        ddragon_version=catalog["ddragon_version"],
        data_source=catalog["data_source"],
    )
    print(json.dumps({"data_source": catalog["data_source"], "champion_count": catalog["champion_count"], "canonical_sha256": report["canonical_sha256"], "highest_risk_role": report["heatmap"]["highest_risk_role"], "alerts": report["next_game_planner"]["alerts"]}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
