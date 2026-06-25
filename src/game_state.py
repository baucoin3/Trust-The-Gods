from __future__ import annotations
from typing import Any
from src.constants import ResourceType, RegionType, Flag


class GameState:
    def __init__(self, boosts_per_turn: int = 2):
        self.resources: dict[ResourceType, int] = {
            ResourceType.LUMBER: 0,
            ResourceType.STONE: 0,
            ResourceType.WILLPOWER: 0,
            ResourceType.ARTISTRY: 0,
        }
        self.turn_flags: set[str] = set()
        self.persistent_flags: set[str] = set()

        self.counters: dict[str, Any] = {
            "festival_events_seen": set(),
            "apocalypse_events_seen": set(),
            "abyss_negative_event_count": 0,
        }

        self.event_history: list[str] = []
        self.region_type_overrides: dict[str, RegionType] = {}

        self.turn_number: int = 1
        self.boosts_per_turn: int = boosts_per_turn
        self.boosts_remaining: int = boosts_per_turn

        # Lumber production carryover from Winter Festival
        self.lumber_carryover: int = 0

    # --- Flag helpers ---

    def has_flag(self, flag: str) -> bool:
        return flag in self.turn_flags or flag in self.persistent_flags

    def set_flag(self, flag: str, scope: str = "TURN", value: Any = True) -> None:
        if scope in ("TURN", "NEXT_TURN"):
            self.turn_flags.add(flag)
        else:
            self.persistent_flags.add(flag)

    def clear_flag(self, flag: str) -> None:
        self.turn_flags.discard(flag)
        self.persistent_flags.discard(flag)

    def clear_turn_flags(self) -> None:
        self.turn_flags.clear()

    # --- Resource helpers ---

    def add_resource(self, resource: ResourceType, amount: int) -> None:
        self.resources[resource] = max(0, self.resources[resource] + amount)

    def get_resource(self, resource: ResourceType) -> int:
        return self.resources[resource]

    def lowest_resource(self) -> ResourceType:
        return min(self.resources, key=lambda r: self.resources[r])

    def highest_resource(self) -> ResourceType:
        return max(self.resources, key=lambda r: self.resources[r])

    # --- Turn management ---

    def start_new_turn(self) -> None:
        self.turn_number += 1
        self.boosts_remaining = self.boosts_per_turn
        if self.has_flag(Flag.EXTRA_BOOST_AVAILABLE):
            self.boosts_remaining += 1
        self.clear_turn_flags()
        # Flags set with scope NEXT_TURN were persisted as persistent; move them
        # to turn_flags on the new turn — handled by events that use NEXT_TURN scope
        # by re-setting them into turn_flags manually in EventDecisionManager.

    def apply_lumber_carryover(self) -> int:
        if self.lumber_carryover > 0:
            amount = self.lumber_carryover
            self.add_resource(ResourceType.LUMBER, amount)
            self.lumber_carryover = 0
            return amount
        return 0

    def __repr__(self) -> str:
        res = ", ".join(f"{r.value}={v}" for r, v in self.resources.items())
        return f"GameState(turn={self.turn_number}, resources=[{res}])"
