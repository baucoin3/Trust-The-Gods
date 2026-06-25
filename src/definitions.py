from __future__ import annotations
from dataclasses import dataclass, field
from typing import Any, Optional
from src.constants import (
    EffectOp, EffectTiming, EffectSource, EffectDuration,
    FilterType, ConditionType, ResourceMode,
    ResourceType, ShrineCategory, RegionType,
)


@dataclass(frozen=True)
class EffectDescriptor:
    op: EffectOp
    timing: EffectTiming = EffectTiming.IMMEDIATE
    source: EffectSource = EffectSource.EVENT
    duration: EffectDuration = EffectDuration.THIS_TURN
    turns: Optional[int] = None

    # MODIFY_RESOURCE
    resource: Optional[str] = None        # ResourceType value or ALL/LOWEST/HIGHEST
    amount: Optional[int] = None
    mode: ResourceMode = ResourceMode.FLAT
    carryover: bool = False

    # MODIFY_SHRINE_LEVEL / BLOCK_BOOST / BLOCK_PRODUCTION / MODIFY_PRODUCTION_RATE
    filter: Optional[FilterType] = None
    filter_value: Optional[str] = None
    target: Optional[str] = None          # ALL_MATCHING / RANDOM_ONE / RANDOM_N
    target_n: Optional[int] = None
    min_level: Optional[int] = None
    max_level: Optional[int] = None
    on_min_reached: Optional[str] = None  # BECOME_TRAITOR / DESTROY / SET_FLAG
    exclude_self: bool = False

    # BLOCK_BOOST scope
    scope: Optional[str] = None           # ALL_BOOSTS / PLAYER_BOOSTS_ONLY / AUTO_BOOSTS_ONLY
    exceptions: tuple = field(default_factory=tuple)

    # SET_FLAG
    flag: Optional[str] = None
    flag_value: Any = None
    flag_scope: Optional[str] = None      # TURN / NEXT_TURN / PERSISTENT / GAME
    flag_target: Optional[str] = None     # GAME_STATE / SPECIFIC_SHRINE
    flag_target_id: Optional[str] = None

    # CONDITIONAL_EFFECT
    condition_type: Optional[ConditionType] = None
    chance: Optional[float] = None
    threshold_resource: Optional[str] = None
    threshold_amount: Optional[int] = None
    count_filter: Optional[str] = None
    count_value: Optional[int] = None
    count_comparator: Optional[str] = None  # GT / LT / EQ / GTE / LTE
    effect: Optional[EffectDescriptor] = None
    else_effect: Optional[EffectDescriptor] = None

    # CALL_HANDLER
    handler_id: Optional[str] = None
    params: Optional[dict] = None
    requires_player_input: bool = False

    # MODIFY_PRODUCTION_RATE extras
    condition: Optional[str] = None
    stacks: bool = False
    per_instance_of: Optional[str] = None

    # Negative flag — used by interpreter to skip when IGNORE_NEGATIVE_THIS_TURN is set
    is_negative: bool = False


@dataclass(frozen=True)
class ShrineLevelData:
    level: int
    base_production: dict[str, int]   # ResourceType.value → amount
    flavour_text: str = ""


@dataclass(frozen=True)
class ShrineDefinition:
    id: str
    name: str
    primary_resource: ResourceType
    category: ShrineCategory
    valid_region_types: tuple[RegionType, ...]
    levels: tuple[ShrineLevelData, ...]   # index 0 = level 1

    def get_level_data(self, level: int) -> ShrineLevelData:
        idx = max(0, min(level - 1, len(self.levels) - 1))
        return self.levels[idx]

    @property
    def max_level(self) -> int:
        return len(self.levels)


@dataclass(frozen=True)
class EventDefinition:
    id: str
    name: str
    flavour_text: str
    is_positive: bool
    is_negative: bool
    base_weight: int
    unlock_conditions: tuple[str, ...]    # flag names that must be in persistent_flags
    effects: tuple[EffectDescriptor, ...]
