"""Automated unit tests for DraftPilot core (Data Dragon, Fearless rules, Heatmap, Planner, Report)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from draftpilot import (  # noqa: E402
    DRAFT_SEQUENCE,
    ROLES,
    FearlessDraftSeries,
    build_coach_report,
    canonical_json,
    compute_next_game_planner,
    compute_pool_heatmap,
    create_game5_crisis_scenario,
    load_champion_catalog,
    recommend_draft_actions,
    sha256_canonical,
)
from draftpilot.fearless_engine import DraftRuleError  # noqa: E402


@pytest.fixture(scope="module")
def catalog():
    dd_path = ROOT / "evidence" / "ddragon_latest_champion.json"
    return load_champion_catalog(ddragon_json_path=dd_path, use_synthetic_fallback=False)


def test_ddragon_catalog_loads_173_champions(catalog):
    assert catalog["data_source"] == "RIOT_DATA_DRAGON_CACHED"
    assert catalog["is_synthetic"] is False
    assert catalog["champion_count"] >= 170
    assert "Jinx" in catalog["by_id"]
    assert "KSante" in catalog["by_id"]


def test_synthetic_fallback_is_explicitly_labeled():
    fb = load_champion_catalog(ddragon_json_path=None, use_synthetic_fallback=True)
    assert fb["data_source"] == "SYNTHETIC_OFFLINE_FALLBACK"
    assert fb["is_synthetic"] is True
    assert fb["champion_count"] == 55
    for role in ROLES:
        assert any(role in c.roles for c in fb["champions"])


def test_draft_sequence_has_20_slots_10_bans_10_picks():
    assert len(DRAFT_SEQUENCE) == 20
    bans = [s for s in DRAFT_SEQUENCE if s["action"] == "BAN"]
    picks = [s for s in DRAFT_SEQUENCE if s["action"] == "PICK"]
    assert len(bans) == 10
    assert len(picks) == 10


def test_fearless_locks_picks_but_never_permanently_locks_bans(catalog):
    valid = set(catalog["by_id"].keys())
    series = FearlessDraftSeries(format_type="BO3", valid_champion_ids=valid)

    # Game 1: ban Sivir/Viktor/etc, pick Jinx/Kaisa/etc
    g1_actions = [
        "Sivir", "Viktor", "Nidalee", "Lulu", "Hwei", "Renata",  # 6 bans
        "KSante", "Vi", "Sejuani", "Aatrox", "Azir", "Orianna",  # 6 picks
        "Corki", "Lucian", "Nami", "Camille",                    # 4 bans
        "Kaisa", "Jinx", "Nautilus", "Rell",                     # 4 picks
    ]
    for cid in g1_actions:
        series.apply_action(cid, game_index=0)

    locks_g2 = series.get_fearless_locks(1)
    # All 10 Game 1 picks MUST be locked
    for picked in ("KSante", "Vi", "Sejuani", "Aatrox", "Azir", "Orianna", "Kaisa", "Jinx", "Nautilus", "Rell"):
        assert picked in locks_g2
    # All 10 Game 1 bans MUST NOT be locked in Game 2
    for banned in ("Sivir", "Viktor", "Nidalee", "Lulu", "Hwei", "Renata", "Corki", "Lucian", "Nami", "Camille"):
        assert banned not in locks_g2

    # Picking Sivir (banned in G1) in Game 2 must succeed; picking Jinx (picked in G1) must fail
    series.set_active_game(1)
    series.apply_action("Sivir", game_index=1)
    with pytest.raises(DraftRuleError, match="Fearless-locked"):
        series.apply_action("Jinx", game_index=1)


def test_same_game_duplicate_pick_or_ban_blocked(catalog):
    series = FearlessDraftSeries(format_type="BO3", valid_champion_ids=set(catalog["by_id"].keys()))
    series.apply_action("Jinx")
    with pytest.raises(DraftRuleError, match="already drafted or banned"):
        series.apply_action("Jinx")


def test_undo_and_redo_preserve_exact_state(catalog):
    series = FearlessDraftSeries(format_type="BO3", valid_champion_ids=set(catalog["by_id"].keys()))
    series.apply_action("Jinx")
    series.apply_action("Vi")
    assert series.games[0].slots[0] == "Jinx"
    assert series.games[0].slots[1] == "Vi"

    assert series.undo() is True
    assert series.games[0].slots[1] is None
    assert series.can_redo() is True

    assert series.redo() is True
    assert series.games[0].slots[1] == "Vi"


def test_json_archive_export_and_lossless_roundtrip(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    exported = crisis.export_archive_json()
    restored = FearlessDraftSeries.import_archive(exported, valid_champion_ids=valid)

    assert restored.format_type == "BO5"
    assert restored.blue_team == crisis.blue_team
    assert restored.red_team == crisis.red_team
    assert restored.active_game_index == 4
    for gi in range(5):
        assert restored.games[gi].slots == crisis.games[gi].slots


def test_import_rejects_corrupted_fearless_violation(catalog):
    valid = set(catalog["by_id"].keys())
    series = create_game5_crisis_scenario(valid_champion_ids=valid)
    data = json.loads(series.export_archive_json())
    # Force Jinx (picked in Game 1) into Game 2 slot 0
    data["games"][1]["slots"][0] = "Jinx"
    with pytest.raises(DraftRuleError, match="Fearless lock"):
        FearlessDraftSeries.import_archive(data, valid_champion_ids=valid)


def test_game5_crisis_has_40_unique_locks_and_pinched_pools(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    locks_g5 = crisis.get_fearless_locks(4)
    assert len(locks_g5) == 40
    hm = compute_pool_heatmap(crisis, 4, catalog["by_id"])
    assert hm["fearless_locked_total"] == 40
    assert hm["roles"]["JUNGLE"]["risk_level"] == "CRITICAL"
    assert hm["roles"]["TOP"]["risk_level"] in ("HIGH", "CRITICAL")


def test_retroactive_game3_edit_ripples_to_game5_locks_and_heatmap(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    locks_before = set(crisis.get_fearless_locks(4).keys())
    assert "Ashe" in locks_before
    assert "Sivir" not in locks_before

    # Slot 17 in Game 3 (index=2) is BP4 (Ashe). Swap Ashe -> Sivir
    res = crisis.replace_slot_action(2, 17, "Sivir")
    assert res["old_champion_id"] == "Ashe"
    assert res["new_champion_id"] == "Sivir"

    locks_after = set(crisis.get_fearless_locks(4).keys())
    assert "Ashe" not in locks_after
    assert "Sivir" in locks_after

    hm_after = compute_pool_heatmap(crisis, 4, catalog["by_id"])
    assert "Ashe" in hm_after["roles"]["ADC"]["top_remaining"]
    assert "Sivir" not in hm_after["roles"]["ADC"]["top_remaining"]


def test_retroactive_edit_blocks_duplicate_across_games(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    # Jinx was picked in Game 1; trying to put Jinx into Game 3 must fail
    with pytest.raises(DraftRuleError, match="already locked in Game 1"):
        crisis.replace_slot_action(2, 17, "Jinx")
    # Caitlyn was picked in Game 4; trying to put Caitlyn into Game 3 must fail
    with pytest.raises(DraftRuleError, match="already used in Game 4"):
        crisis.replace_slot_action(2, 17, "Caitlyn")


def test_next_game_planner_projects_future_locks(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    plan_g4 = compute_next_game_planner(crisis, 3, catalog["by_id"])
    assert plan_g4["is_final_game"] is False
    assert plan_g4["target_game_number"] == 5
    assert plan_g4["projected_heatmap"]["fearless_locked_total"] == 40
    assert len(plan_g4["alerts"]) >= 1


def test_zero_cost_recommender_returns_explainable_candidates(catalog):
    valid = set(catalog["by_id"].keys())
    crisis = create_game5_crisis_scenario(valid_champion_ids=valid)
    recs = recommend_draft_actions(crisis, 4, catalog["by_id"], limit=5)
    assert recs["slot"]["code"] == "BB1"
    assert len(recs["recommendations"]) == 5
    for item in recs["recommendations"]:
        assert item["score"] > 0
        assert len(item["reasons"]) >= 1
        assert item["champion_id"] not in crisis.get_fearless_locks(4)


def test_canonical_report_matches_manifest_baseline_sha256(catalog):
    manifest = json.loads((ROOT / "docs" / "draft_manifest.json").read_text(encoding="utf-8"))
    crisis = create_game5_crisis_scenario(valid_champion_ids=set(catalog["by_id"].keys()))
    rep = build_coach_report(
        crisis,
        catalog["by_id"],
        ddragon_version=catalog["ddragon_version"],
        data_source=catalog["data_source"],
        game_index=4,
    )
    assert rep["canonical_sha256"] == manifest["game5_crisis_baseline"]["canonical_sha256"]
    assert sha256_canonical(rep["report"]) == rep["canonical_sha256"]
    assert canonical_json({"b": 1, "a": 2}) == '{"a":2,"b":1}'
