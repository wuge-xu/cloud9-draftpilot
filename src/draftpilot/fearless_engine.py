"""BO3 / BO5 Fearless Draft state machine, Undo/Redo, JSON archive round-trip & Game 5 Crisis."""

from __future__ import annotations

import copy
import json
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

# Standard 20-step LoL Pro Tournament Draft sequence per game
DRAFT_SEQUENCE: tuple[dict[str, Any], ...] = (
    {"index": 0, "code": "BB1", "side": "BLUE", "action": "BAN", "phase": 1},
    {"index": 1, "code": "RB1", "side": "RED", "action": "BAN", "phase": 1},
    {"index": 2, "code": "BB2", "side": "BLUE", "action": "BAN", "phase": 1},
    {"index": 3, "code": "RB2", "side": "RED", "action": "BAN", "phase": 1},
    {"index": 4, "code": "BB3", "side": "BLUE", "action": "BAN", "phase": 1},
    {"index": 5, "code": "RB3", "side": "RED", "action": "BAN", "phase": 1},
    {"index": 6, "code": "BP1", "side": "BLUE", "action": "PICK", "phase": 1},
    {"index": 7, "code": "RP1", "side": "RED", "action": "PICK", "phase": 1},
    {"index": 8, "code": "RP2", "side": "RED", "action": "PICK", "phase": 1},
    {"index": 9, "code": "BP2", "side": "BLUE", "action": "PICK", "phase": 1},
    {"index": 10, "code": "BP3", "side": "BLUE", "action": "PICK", "phase": 1},
    {"index": 11, "code": "RP3", "side": "RED", "action": "PICK", "phase": 1},
    {"index": 12, "code": "RB4", "side": "RED", "action": "BAN", "phase": 2},
    {"index": 13, "code": "BB4", "side": "BLUE", "action": "BAN", "phase": 2},
    {"index": 14, "code": "RB5", "side": "RED", "action": "BAN", "phase": 2},
    {"index": 15, "code": "BB5", "side": "BLUE", "action": "BAN", "phase": 2},
    {"index": 16, "code": "RP4", "side": "RED", "action": "PICK", "phase": 2},
    {"index": 17, "code": "BP4", "side": "BLUE", "action": "PICK", "phase": 2},
    {"index": 18, "code": "BP5", "side": "BLUE", "action": "PICK", "phase": 2},
    {"index": 19, "code": "RP5", "side": "RED", "action": "PICK", "phase": 2},
)

ARCHIVE_SCHEMA = "draftpilot.series.v1"


class DraftRuleError(ValueError):
    """Raised when a draft action violates Fearless Draft or slot sequence rules."""


@dataclass
class GameDraft:
    game_number: int
    slots: list[str | None]

    def to_dict(self) -> dict[str, Any]:
        return {"game_number": self.game_number, "slots": list(self.slots)}


class FearlessDraftSeries:
    """Stateful BO3/BO5 Fearless Draft manager with Undo/Redo and JSON archive export."""

    def __init__(
        self,
        *,
        format_type: str = "BO5",
        blue_team: str = "Cloud9",
        red_team: str = "Rival Esports",
        valid_champion_ids: set[str] | None = None,
    ) -> None:
        fmt = format_type.upper()
        if fmt not in ("BO3", "BO5"):
            raise DraftRuleError(f"Unsupported series format: {format_type}")
        self.format_type = fmt
        self.max_games = 3 if fmt == "BO3" else 5
        self.blue_team = blue_team
        self.red_team = red_team
        self.valid_champion_ids = set(valid_champion_ids) if valid_champion_ids else None
        self.active_game_index = 0
        self.games: list[GameDraft] = [
            GameDraft(game_number=i + 1, slots=[None] * len(DRAFT_SEQUENCE))
            for i in range(self.max_games)
        ]
        self.coach_notes: str = ""
        self._undo_stack: list[dict[str, Any]] = []
        self._redo_stack: list[dict[str, Any]] = []

    def _snapshot_state(self) -> dict[str, Any]:
        return {
            "format_type": self.format_type,
            "blue_team": self.blue_team,
            "red_team": self.red_team,
            "active_game_index": self.active_game_index,
            "games": [g.to_dict() for g in self.games],
            "coach_notes": self.coach_notes,
        }

    def _restore_state(self, state: dict[str, Any]) -> None:
        self.format_type = str(state["format_type"])
        self.max_games = 3 if self.format_type == "BO3" else 5
        self.blue_team = str(state["blue_team"])
        self.red_team = str(state["red_team"])
        self.active_game_index = int(state["active_game_index"])
        self.games = [
            GameDraft(game_number=int(g["game_number"]), slots=list(g["slots"]))
            for g in state["games"]
        ]
        self.coach_notes = str(state.get("coach_notes", ""))

    def _push_undo(self) -> None:
        self._undo_stack.append(copy.deepcopy(self._snapshot_state()))
        self._redo_stack.clear()

    def set_active_game(self, game_index: int) -> None:
        if not (0 <= game_index < self.max_games):
            raise DraftRuleError(f"Game index out of range: {game_index}")
        self.active_game_index = game_index

    def get_fearless_locks(self, game_index: int) -> dict[str, dict[str, Any]]:
        """
        Return champions Fearless-locked entering `game_index`.
        Invariant: ONLY PICKS in games 0..game_index-1 lock. BANS NEVER permanently lock.
        """
        if not (0 <= game_index < self.max_games):
            raise DraftRuleError(f"Game index out of range: {game_index}")
        locks: dict[str, dict[str, Any]] = {}
        for gi in range(game_index):
            game = self.games[gi]
            for slot_meta in DRAFT_SEQUENCE:
                if slot_meta["action"] != "PICK":
                    continue
                cid = game.slots[slot_meta["index"]]
                if cid:
                    locks[cid] = {
                        "champion_id": cid,
                        "locked_in_game": gi + 1,
                        "side": slot_meta["side"],
                        "slot_code": slot_meta["code"],
                    }
        return locks

    def get_game_bans(self, game_index: int) -> dict[str, list[str]]:
        game = self.games[game_index]
        blue: list[str] = []
        red: list[str] = []
        for slot_meta in DRAFT_SEQUENCE:
            if slot_meta["action"] != "BAN":
                continue
            cid = game.slots[slot_meta["index"]]
            if cid:
                if slot_meta["side"] == "BLUE":
                    blue.append(cid)
                else:
                    red.append(cid)
        return {"BLUE": blue, "RED": red}

    def get_game_picks(self, game_index: int) -> dict[str, list[str]]:
        game = self.games[game_index]
        blue: list[str] = []
        red: list[str] = []
        for slot_meta in DRAFT_SEQUENCE:
            if slot_meta["action"] != "PICK":
                continue
            cid = game.slots[slot_meta["index"]]
            if cid:
                if slot_meta["side"] == "BLUE":
                    blue.append(cid)
                else:
                    red.append(cid)
        return {"BLUE": blue, "RED": red}

    def get_current_slot(self, game_index: int | None = None) -> dict[str, Any] | None:
        gi = self.active_game_index if game_index is None else game_index
        slots = self.games[gi].slots
        for slot_meta in DRAFT_SEQUENCE:
            if slots[slot_meta["index"]] is None:
                return dict(slot_meta)
        return None

    def get_unavailable_in_game(self, game_index: int) -> set[str]:
        locks = set(self.get_fearless_locks(game_index).keys())
        in_game = {cid for cid in self.games[game_index].slots if cid is not None}
        return locks | in_game

    def apply_action(self, champion_id: str, game_index: int | None = None) -> dict[str, Any]:
        gi = self.active_game_index if game_index is None else game_index
        if self.valid_champion_ids is not None and champion_id not in self.valid_champion_ids:
            raise DraftRuleError(f"Unknown champion id: {champion_id}")
        slot = self.get_current_slot(gi)
        if slot is None:
            raise DraftRuleError(f"Game {gi + 1} draft is already complete (20/20 slots).")
        locks = self.get_fearless_locks(gi)
        if champion_id in locks:
            info = locks[champion_id]
            raise DraftRuleError(
                f"{champion_id} is Fearless-locked from Game {info['locked_in_game']} ({info['slot_code']})."
            )
        if champion_id in self.games[gi].slots:
            raise DraftRuleError(f"{champion_id} is already drafted or banned in Game {gi + 1}.")

        self._push_undo()
        self.games[gi].slots[slot["index"]] = champion_id
        return {
            "game_number": gi + 1,
            "slot": slot,
            "champion_id": champion_id,
        }

    def replace_slot_action(self, game_index: int, slot_index: int, new_champion_id: str) -> dict[str, Any]:
        """
        Retroactively edit a slot (e.g. a Game 3 pick) and validate Fearless consistency
        across both prior games and subsequent games.
        """
        if not (0 <= game_index < self.max_games):
            raise DraftRuleError(f"Game index out of range: {game_index}")
        if not (0 <= slot_index < len(DRAFT_SEQUENCE)):
            raise DraftRuleError(f"Slot index out of range: {slot_index}")
        if self.valid_champion_ids is not None and new_champion_id not in self.valid_champion_ids:
            raise DraftRuleError(f"Unknown champion id: {new_champion_id}")

        locks_before = self.get_fearless_locks(game_index)
        if new_champion_id in locks_before:
            info = locks_before[new_champion_id]
            raise DraftRuleError(
                f"Cannot set {new_champion_id} in Game {game_index + 1}: already locked in Game {info['locked_in_game']}."
            )

        game_slots = self.games[game_index].slots
        for idx, existing in enumerate(game_slots):
            if idx != slot_index and existing == new_champion_id:
                raise DraftRuleError(f"{new_champion_id} is already present in Game {game_index + 1}.")

        slot_meta = DRAFT_SEQUENCE[slot_index]
        # If editing a PICK, ensure new_champion_id wasn't already used in a later game
        if slot_meta["action"] == "PICK":
            for later_gi in range(game_index + 1, self.max_games):
                if new_champion_id in self.games[later_gi].slots:
                    raise DraftRuleError(
                        f"Cannot lock {new_champion_id} in Game {game_index + 1}: already used in Game {later_gi + 1}."
                    )

        old_champion_id = game_slots[slot_index]
        self._push_undo()
        game_slots[slot_index] = new_champion_id
        return {
            "game_number": game_index + 1,
            "slot_code": slot_meta["code"],
            "old_champion_id": old_champion_id,
            "new_champion_id": new_champion_id,
        }

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append(copy.deepcopy(self._snapshot_state()))
        prev = self._undo_stack.pop()
        self._restore_state(prev)
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append(copy.deepcopy(self._snapshot_state()))
        nxt = self._redo_stack.pop()
        self._restore_state(nxt)
        return True

    def export_archive(self) -> dict[str, Any]:
        return {
            "schema": ARCHIVE_SCHEMA,
            "exported_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "format_type": self.format_type,
            "blue_team": self.blue_team,
            "red_team": self.red_team,
            "active_game_index": self.active_game_index,
            "coach_notes": self.coach_notes,
            "games": [g.to_dict() for g in self.games],
        }

    def export_archive_json(self) -> str:
        return json.dumps(self.export_archive(), indent=2)

    @classmethod
    def import_archive(
        cls,
        raw: str | dict[str, Any],
        valid_champion_ids: set[str] | None = None,
    ) -> "FearlessDraftSeries":
        data = json.loads(raw) if isinstance(raw, str) else dict(raw)
        if data.get("schema") != ARCHIVE_SCHEMA:
            raise DraftRuleError(f"Unsupported archive schema: {data.get('schema')}")
        series = cls(
            format_type=str(data["format_type"]),
            blue_team=str(data.get("blue_team", "Blue")),
            red_team=str(data.get("red_team", "Red")),
            valid_champion_ids=valid_champion_ids,
        )
        games_raw = data.get("games", [])
        if len(games_raw) != series.max_games:
            raise DraftRuleError(f"Expected {series.max_games} games for {series.format_type}, got {len(games_raw)}")
        series.coach_notes = str(data.get("coach_notes", ""))
        series.active_game_index = int(data.get("active_game_index", 0))
        for gi, g_raw in enumerate(games_raw):
            slots = list(g_raw.get("slots", []))
            if len(slots) != len(DRAFT_SEQUENCE):
                raise DraftRuleError(f"Game {gi + 1} must have {len(DRAFT_SEQUENCE)} slots")
            locks = series.get_fearless_locks(gi)
            seen_in_game: set[str] = set()
            for slot_idx, cid in enumerate(slots):
                if cid is None:
                    continue
                cid_str = str(cid)
                if valid_champion_ids is not None and cid_str not in valid_champion_ids:
                    raise DraftRuleError(f"Unknown champion in archive: {cid_str}")
                if cid_str in locks:
                    raise DraftRuleError(f"Archive violates Fearless lock: {cid_str} reused in Game {gi + 1}")
                if cid_str in seen_in_game:
                    raise DraftRuleError(f"Archive has duplicate champion {cid_str} in Game {gi + 1}")
                seen_in_game.add(cid_str)
                series.games[gi].slots[slot_idx] = cid_str
        return series


def create_game5_crisis_scenario(valid_champion_ids: set[str] | None = None) -> FearlessDraftSeries:
    """
    Create a realistic BO5 2-2 tiebreaker entering Game 5 with 40 unique champions locked
    across Games 1-4 and severe Jungle/ADC pool pinch.
    """
    series = FearlessDraftSeries(
        format_type="BO5",
        blue_team="Cloud9",
        red_team="TL Honda",
        valid_champion_ids=valid_champion_ids,
    )
    presets: list[list[str]] = [
        # Game 1
        [
            "Sion", "Nidalee", "Viktor", "Sivir", "Nami", "Camille",
            "KSante", "Aatrox", "Sejuani", "Vi", "Azir", "Orianna",
            "JarvanIV", "Corki", "Lucian", "Lulu",
            "Kaisa", "Jinx", "Nautilus", "Rell",
        ],
        # Game 2 (Sion/Nidalee/Viktor/Sivir/Nami banned in G1 -> still legal here!)
        [
            "Gwen", "Lillia", "Hwei", "Jhin", "Renata", "Sion",
            "Renekton", "Gnar", "LeeSin", "Maokai", "Ahri", "Taliyah",
            "Nidalee", "Corki", "Lucian", "Lulu",
            "Varus", "Ezreal", "Alistar", "Rakan",
        ],
        # Game 3 (index 16/17/18/19 picks include Ashe/Kalista/Leona/Braum; Sivir & JarvanIV kept free for G3 swap demo)
        [
            "Camille", "Nidalee", "Viktor", "Corki", "Nami", "Gwen",
            "Rumble", "Jax", "XinZhao", "Viego", "Sylas", "Yone",
            "Lillia", "Hwei", "Jhin", "Renata",
            "Kalista", "Ashe", "Leona", "Braum",
        ],
        # Game 4 (keeps Sivir & JarvanIV unused in G3/G4 so G3 swap ripple is 100% Fearless-legal)
        [
            "Sion", "Nidalee", "Viktor", "Jhin", "Nami", "Camille",
            "Ornn", "Ambessa", "Nocturne", "Skarner", "Aurora", "Syndra",
            "Lillia", "Corki", "Lucian", "Lulu",
            "Caitlyn", "Xayah", "Thresh", "Poppy",
        ],
    ]
    for gi, slot_list in enumerate(presets):
        series.set_active_game(gi)
        for cid in slot_list:
            series.apply_action(cid, game_index=gi)

    # Start Game 5 clean and clear undo stack so scenario load is baseline
    series.set_active_game(4)
    series.coach_notes = (
        "BO5 Game 5 Tiebreaker: 40 champions Fearless-locked. "
        "Notice Sivir, Jhin, Lucian, Viktor, and Jarvan IV were banned in Games 1-4 "
        "but remain UNLOCKED for Game 5. Try swapping Game 3 Blue ADC (Ashe -> Sivir) "
        "to watch the Game 5 ADC heatmap & recommendations ripple."
    )
    series._undo_stack.clear()
    series._redo_stack.clear()
    return series
