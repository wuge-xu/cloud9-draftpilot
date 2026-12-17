"""Champion pool heatmap, next-game depletion planner & $0.00 explainable recommendations."""

from __future__ import annotations

from typing import Any

from .ddragon import ROLES, ChampionProfile
from .fearless_engine import DRAFT_SEQUENCE, FearlessDraftSeries

TIER_WEIGHT = {"S": 40, "A": 28, "B": 16, "C": 8}


def _risk_level(remaining_pro: int, depletion_pct: float) -> str:
    if remaining_pro <= 2 or depletion_pct >= 65.0:
        return "CRITICAL"
    if remaining_pro <= 4 or depletion_pct >= 45.0:
        return "HIGH"
    if remaining_pro <= 7 or depletion_pct >= 25.0:
        return "MODERATE"
    return "LOW"


def compute_pool_heatmap(
    series: FearlessDraftSeries,
    game_index: int,
    by_id: dict[str, ChampionProfile],
    *,
    projected_extra_locks: set[str] | None = None,
) -> dict[str, Any]:
    """Compute per-role remaining champion pool heatmap for a given game."""
    locks = set(series.get_fearless_locks(game_index).keys())
    if projected_extra_locks:
        locks |= projected_extra_locks
    bans_dict = series.get_game_bans(game_index)
    picks_dict = series.get_game_picks(game_index)
    banned_now = set(bans_dict["BLUE"]) | set(bans_dict["RED"])
    picked_now = set(picks_dict["BLUE"]) | set(picks_dict["RED"])
    unavailable = locks | banned_now | picked_now

    roles_summary: dict[str, Any] = {}
    for role in ROLES:
        role_champs = [c for c in by_id.values() if role in c.roles]
        pro_champs = [c for c in role_champs if c.heuristic_tier in ("S", "A")]
        locked_in_role = sorted([c.id for c in role_champs if c.id in locks])
        available_champs = [c for c in role_champs if c.id not in unavailable]
        available_pro = [c for c in pro_champs if c.id not in unavailable]

        # Sort top remaining by tier & primary role fit
        available_champs.sort(
            key=lambda c: (
                -TIER_WEIGHT.get(c.heuristic_tier, 0.0),
                0 if c.primary_role == role else 1,
                c.name,
            )
        )

        total_pro = max(1, len(pro_champs))
        pro_depletion_pct = round((1.0 - (len(available_pro) / total_pro)) * 100.0, 1)
        total_viable = max(1, len(role_champs))
        total_depletion_pct = round(((total_viable - len(available_champs)) / total_viable) * 100.0, 1)

        roles_summary[role] = {
            "role": role,
            "total_viable": len(role_champs),
            "pro_meta_total": len(pro_champs),
            "fearless_locked_count": len(locked_in_role),
            "banned_in_game_count": len([c for c in role_champs if c.id in banned_now]),
            "picked_in_game_count": len([c for c in role_champs if c.id in picked_now]),
            "remaining_viable": len(available_champs),
            "remaining_pro_meta": len(available_pro),
            "pro_depletion_pct": pro_depletion_pct,
            "total_depletion_pct": total_depletion_pct,
            "risk_level": _risk_level(len(available_pro), pro_depletion_pct),
            "top_remaining": [c.id for c in available_champs[:8]],
            "locked_champions": locked_in_role,
        }

    highest_risk_role = max(
        ROLES,
        key=lambda r: (
            {"CRITICAL": 4, "HIGH": 3, "MODERATE": 2, "LOW": 1}[roles_summary[r]["risk_level"]],
            roles_summary[r]["pro_depletion_pct"],
        ),
    )
    return {
        "game_number": game_index + 1,
        "fearless_locked_total": len(locks),
        "highest_risk_role": highest_risk_role,
        "roles": roles_summary,
    }


def compute_next_game_planner(
    series: FearlessDraftSeries,
    game_index: int,
    by_id: dict[str, ChampionProfile],
) -> dict[str, Any]:
    """Forecast next-game pool depletion and actionable coaching alerts."""
    if game_index + 1 >= series.max_games:
        heatmap = compute_pool_heatmap(series, game_index, by_id)
        alerts = []
        for role in ROLES:
            r = heatmap["roles"][role]
            if r["risk_level"] in ("CRITICAL", "HIGH"):
                alerts.append(
                    f"FINAL GAME {role} PINCH ({r['risk_level']}): Only {r['remaining_pro_meta']} S/A-tier "
                    f"options remain ({', '.join(r['top_remaining'][:4])})."
                )
        return {
            "is_final_game": True,
            "target_game_number": game_index + 1,
            "projected_heatmap": heatmap,
            "alerts": alerts or ["Final game pools balanced; prioritize comfort & flex denial."],
        }

    # Project current game's picks into next game's locks
    picks_now = series.get_game_picks(game_index)
    extra = set(picks_now["BLUE"]) | set(picks_now["RED"])
    projected = compute_pool_heatmap(series, game_index + 1, by_id, projected_extra_locks=extra)
    alerts: list[str] = []
    for role in ROLES:
        r = projected["roles"][role]
        if r["risk_level"] in ("CRITICAL", "HIGH"):
            alerts.append(
                f"Game {game_index + 2} {role} Pinch ({r['risk_level']}): "
                f"{r['remaining_pro_meta']}/{r['pro_meta_total']} S/A-tier left. "
                f"Top survivors: {', '.join(r['top_remaining'][:3])}."
            )
    if not alerts:
        alerts.append(
            f"Game {game_index + 2} pools healthy across all 5 roles ({projected['fearless_locked_total']} projected locks)."
        )
    return {
        "is_final_game": False,
        "target_game_number": game_index + 2,
        "projected_heatmap": projected,
        "alerts": alerts,
    }


def _covered_roles(team_pick_ids: list[str], by_id: dict[str, ChampionProfile]) -> set[str]:
    """Greedy primary-first assignment to estimate roles already covered by a team's picks."""
    covered: set[str] = set()
    for cid in team_pick_ids:
        champ = by_id.get(cid)
        if not champ:
            continue
        assigned = False
        for role in champ.roles:
            if role not in covered:
                covered.add(role)
                assigned = True
                break
        if not assigned and champ.roles:
            covered.add(champ.roles[0])
    return covered


def recommend_draft_actions(
    series: FearlessDraftSeries,
    game_index: int,
    by_id: dict[str, ChampionProfile],
    *,
    limit: int = 6,
) -> dict[str, Any]:
    """Zero-cost ($0.00) deterministic explainable draft recommender for the active slot."""
    slot = series.get_current_slot(game_index)
    if slot is None:
        return {"slot": None, "recommendations": [], "note": f"Game {game_index + 1} draft complete."}

    side = slot["side"]
    opp_side = "RED" if side == "BLUE" else "BLUE"
    action = slot["action"]
    unavailable = series.get_unavailable_in_game(game_index)
    heatmap = compute_pool_heatmap(series, game_index, by_id)

    picks = series.get_game_picks(game_index)
    own_picks = picks[side]
    opp_picks = picks[opp_side]
    own_covered = _covered_roles(own_picks, by_id)
    opp_covered = _covered_roles(opp_picks, by_id)
    own_open = [r for r in ROLES if r not in own_covered]
    opp_open = [r for r in ROLES if r not in opp_covered]

    own_ad = sum(1 for cid in own_picks if by_id.get(cid) and by_id[cid].damage_type == "AD")
    own_ap = sum(1 for cid in own_picks if by_id.get(cid) and by_id[cid].damage_type == "AP")
    own_has_engage = any(
        by_id.get(cid) and "Engage" in by_id[cid].archetypes for cid in own_picks
    )

    scored: list[dict[str, Any]] = []
    for cid in sorted(by_id.keys()):
        if cid in unavailable:
            continue
        champ = by_id[cid]
        score = TIER_WEIGHT.get(champ.heuristic_tier, 8)
        reasons: list[str] = [f"Tier-{champ.heuristic_tier} meta baseline ({champ.primary_role})"]

        if action == "PICK":
            matching_open = [r for r in champ.roles if r in own_open]
            if not matching_open and own_open:
                continue  # Don't suggest already-filled single-role picks
            if matching_open:
                best_role = matching_open[0]
                score += 18 if champ.primary_role == best_role else 12
                reasons.append(f"Fills open {best_role} slot for {side}")
            else:
                best_role = champ.primary_role

            if champ.is_flex and slot["phase"] == 1:
                score += 8
                reasons.append(f"Phase-1 flex ambiguity ({'/'.join(champ.roles)})")

            if champ.damage_type == "AP" and own_ad >= 2 and own_ap == 0:
                score += 10
                reasons.append("Balances heavy-AD draft with magic threat")
            elif champ.damage_type == "AD" and own_ap >= 2 and own_ad == 0:
                score += 10
                reasons.append("Balances heavy-AP draft with physical DPS")

            if not own_has_engage and "Engage" in champ.archetypes:
                score += 9
                reasons.append("Adds primary Engage / teamfight initiation")

            role_heat = heatmap["roles"][best_role]
            if role_heat["risk_level"] in ("CRITICAL", "HIGH"):
                score += 14
                reasons.append(
                    f"Secures scarce {best_role} ({role_heat['risk_level']} risk, "
                    f"{role_heat['remaining_pro_meta']} S/A left)"
                )
        else:
            # BAN logic: target opponent's open roles + pinched roles + flex denial
            opp_need = [r for r in champ.roles if r in opp_open]
            if not opp_need and opp_open:
                score -= 10
            if opp_need:
                target_role = opp_need[0]
                score += 16
                reasons.append(f"Denies {opp_side}'s open {target_role} slot")
                role_heat = heatmap["roles"][target_role]
                if role_heat["risk_level"] in ("CRITICAL", "HIGH"):
                    score += 15
                    reasons.append(
                        f"Pinch ban: {target_role} pool is {role_heat['risk_level']} "
                        f"({role_heat['remaining_pro_meta']} S/A left)"
                    )
            if champ.is_flex:
                score += 7
                reasons.append(f"Removes multi-role flex ({'/'.join(champ.roles)})")

        scored.append(
            {
                "champion_id": champ.id,
                "name": champ.name,
                "primary_role": champ.primary_role,
                "roles": champ.roles,
                "damage_type": champ.damage_type,
                "heuristic_tier": champ.heuristic_tier,
                "score": int(round(score)),
                "reasons": reasons,
            }
        )

    scored.sort(key=lambda item: (-item["score"], item["champion_id"]))
    return {
        "slot": slot,
        "own_open_roles": own_open,
        "opp_open_roles": opp_open,
        "recommendations": scored[:limit],
    }
