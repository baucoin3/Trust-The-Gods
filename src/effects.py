from __future__ import annotations
import random
from typing import TYPE_CHECKING
from src.constants import EffectOp, ResourceType, ResourceMode, FilterType, ConditionType, Flag
from src.definitions import EffectDescriptor

if TYPE_CHECKING:
    from src.game_state import GameState
    from src.board import Board


class EffectInterpreter:

    def resolve(self, effect: EffectDescriptor, game_state: GameState, board: Board) -> None:
        if effect.is_negative and game_state.has_flag(Flag.IGNORE_NEGATIVE_THIS_TURN):
            print(f"  [Community Shrine] Negative effect ignored: {effect.op.value}")
            return

        match effect.op:
            case EffectOp.MODIFY_RESOURCE:
                self._modify_resource(effect, game_state)
            case EffectOp.SET_FLAG:
                self._set_flag(effect, game_state)
            case EffectOp.BLOCK_BOOST:
                self._block_boost(effect, game_state)
            case EffectOp.MODIFY_SHRINE_LEVEL:
                self._modify_shrine_level(effect, game_state, board)
            case EffectOp.CONDITIONAL_EFFECT:
                self._conditional_effect(effect, game_state, board)
            case _:
                print(f"  [EffectInterpreter] Unhandled op: {effect.op.value}")

    # --- Op handlers ---

    def _modify_resource(self, effect: EffectDescriptor, game_state: GameState) -> None:
        resource_str = effect.resource
        amount = effect.amount or 0

        if resource_str == "ALL":
            targets = list(ResourceType)
        elif resource_str == "LOWEST":
            targets = [game_state.lowest_resource()]
        elif resource_str == "HIGHEST":
            targets = [game_state.highest_resource()]
        else:
            targets = [ResourceType(resource_str)]

        for resource in targets:
            if effect.mode == ResourceMode.PERCENT_OF_CURRENT:
                current = game_state.get_resource(resource)
                delta = round(current * amount / 100)
            elif effect.mode == ResourceMode.ZERO_OUT:
                delta = -game_state.get_resource(resource)
            else:
                delta = amount

            old = game_state.get_resource(resource)
            game_state.add_resource(resource, delta)
            new = game_state.get_resource(resource)
            sign = "+" if delta >= 0 else ""
            print(f"  {resource.value}: {old} → {new}  ({sign}{delta})")

    def _set_flag(self, effect: EffectDescriptor, game_state: GameState) -> None:
        flag = effect.flag
        scope = effect.flag_scope or "TURN"
        game_state.set_flag(flag, scope)
        print(f"  Flag set: {flag} (scope: {scope})")

    def _block_boost(self, effect: EffectDescriptor, game_state: GameState) -> None:
        filter_type = effect.filter
        filter_value = effect.filter_value

        if filter_type == FilterType.REGION_TYPE:
            flag_name = f"BLOCK_BOOST_REGION_{filter_value}"
            game_state.set_flag(flag_name, "TURN")
            print(f"  Boosts blocked for shrines in {filter_value} regions this turn.")
        elif filter_type == FilterType.ALL:
            game_state.set_flag(Flag.BLOCK_ALL_BOOSTS, "TURN")
            print(f"  All boosts blocked this turn.")
        else:
            print(f"  [EffectInterpreter] BLOCK_BOOST with filter {filter_type} not fully implemented.")

    def _modify_shrine_level(self, effect: EffectDescriptor, game_state: GameState, board: Board) -> None:
        amount = effect.amount or 0
        shrines = self._filter_shrines(effect, board, game_state)

        for shrine in shrines:
            if amount > 0:
                for _ in range(amount):
                    shrine.on_boost(game_state)
                print(f"  {shrine.definition.name} boosted to level {shrine.current_level}.")
            elif amount < 0:
                for _ in range(abs(amount)):
                    shrine.downgrade(game_state)
                print(f"  {shrine.definition.name} downgraded to level {shrine.current_level}.")

    def _conditional_effect(self, effect: EffectDescriptor, game_state: GameState, board: Board) -> None:
        condition_met = False

        if effect.condition_type == ConditionType.CHANCE:
            roll = random.random()
            condition_met = roll < (effect.chance or 0)
            print(f"  Chance roll: {roll:.2f} vs {effect.chance} → {'success' if condition_met else 'fail'}")

        elif effect.condition_type == ConditionType.FLAG_PRESENT:
            condition_met = game_state.has_flag(effect.flag or "")
            print(f"  Flag check '{effect.flag}': {'present' if condition_met else 'absent'}")

        if condition_met and effect.effect:
            self.resolve(effect.effect, game_state, board)
        elif not condition_met and effect.else_effect:
            self.resolve(effect.else_effect, game_state, board)

    # --- Filter helpers ---

    def _filter_shrines(self, effect: EffectDescriptor, board: Board, game_state: GameState):
        from src.constants import RegionType
        all_shrines = board.get_all_shrines()
        filter_type = effect.filter
        filter_value = effect.filter_value

        if filter_type is None or filter_type == FilterType.ALL:
            return all_shrines
        if filter_type == FilterType.REGION_TYPE:
            region_type = RegionType(filter_value)
            return [s for s in all_shrines if board.get_shrine_region(s) and board.get_shrine_region(s).type == region_type]
        if filter_type == FilterType.TRAITOR:
            return [s for s in all_shrines if s.is_traitor]
        if filter_type == FilterType.NOT_TRAITOR:
            return [s for s in all_shrines if not s.is_traitor]
        if filter_type == FilterType.SPECIFIC_SHRINE:
            return [s for s in all_shrines if s.definition.id == filter_value]

        return all_shrines
