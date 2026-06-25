from __future__ import annotations
import random
from typing import TYPE_CHECKING
from src.constants import Flag
from src.definitions import EventDefinition
from src.effects import EffectInterpreter

if TYPE_CHECKING:
    from src.game_state import GameState
    from src.board import Board


FESTIVAL_EVENT_IDS = {"summer_festival", "winter_festival", "autumn_festival", "spring_festival"}
APOCALYPSE_EVENT_IDS = {"famine", "war", "pestilence", "death"}

UNLOCK_CHAIN = {
    "a_dark_secret": Flag.RITUAL_UNLOCKED,
    "the_ritual": Flag.VOID_CALLING_UNLOCKED,
}

UNLOCK_CONDITIONS = {
    "the_ritual": Flag.RITUAL_UNLOCKED,
    "void_calling": Flag.VOID_CALLING_UNLOCKED,
    "a_year_of_all_seasons": "ALL_FESTIVALS_SEEN",
    "a_new_beginning": "ALL_APOCALYPSE_SEEN",
}


class EventPool:
    def __init__(self, all_definitions: dict[str, EventDefinition]):
        self.all = all_definitions
        # These events start locked and require specific flags or conditions to appear
        self._locked_ids: set[str] = {"the_ritual", "void_calling", "a_year_of_all_seasons", "a_new_beginning"}

    def unlock(self, event_id: str) -> None:
        self._locked_ids.discard(event_id)
        print(f"  [Event Unlock] '{event_id}' is now available.")

    def is_locked(self, event_id: str) -> bool:
        return event_id in self._locked_ids

    def get_all_unlocked(self) -> list[EventDefinition]:
        return [defn for id_, defn in self.all.items() if not self.is_locked(id_)]


class EventEligibilitySystem:

    def get_eligible(self, pool: EventPool, game_state: GameState) -> list[EventDefinition]:
        candidates = pool.get_all_unlocked()

        # Check per-event unlock conditions against persistent flags
        eligible = []
        for event in candidates:
            if self._conditions_met(event, game_state):
                eligible.append(event)

        # If next event must be negative, filter to negatives only
        if game_state.has_flag(Flag.NEXT_EVENT_IS_NEGATIVE):
            negative_only = [e for e in eligible if e.is_negative]
            if negative_only:
                eligible = negative_only

        return eligible

    def _conditions_met(self, event: EventDefinition, game_state: GameState) -> bool:
        for condition_flag in event.unlock_conditions:
            if condition_flag == "ALL_FESTIVALS_SEEN":
                if not FESTIVAL_EVENT_IDS.issubset(game_state.counters["festival_events_seen"]):
                    return False
            elif condition_flag == "ALL_APOCALYPSE_SEEN":
                if not APOCALYPSE_EVENT_IDS.issubset(game_state.counters["apocalypse_events_seen"]):
                    return False
            else:
                if not game_state.has_flag(condition_flag):
                    return False
        return True


class EventDecisionManager:

    def __init__(self):
        self.eligibility = EventEligibilitySystem()
        self.interpreter = EffectInterpreter()

    def run_phase1(self, pool: EventPool, game_state: GameState, board: Board) -> EventDefinition | None:
        eligible = self.eligibility.get_eligible(pool, game_state)

        if not eligible:
            print("  No events available this turn.")
            return None


        print(f"  \n\n Eligible events: {eligible}\n\n")
        # Weighted random draw of 2 (or 1 if pool is small)
        weights = [e.base_weight for e in eligible]
        count = min(2, len(eligible))
        chosen_two = random.choices(eligible, weights=weights, k=count)
        print(f" \n\n Chosen events: {chosen_two}\n\n")
        # Deduplicate while preserving order
        seen = set()
        drawn: list[EventDefinition] = []
        for e in chosen_two:
            if e.id not in seen:
                drawn.append(e)
                seen.add(e.id)
        if len(drawn) < count and len(eligible) > len(drawn):
            for e in eligible:
                if e.id not in seen:
                    drawn.append(e)
                    seen.add(e.id)
                    break

        print("\n--- PHASE 1: EVENT ---")
        print("Choose an event:\n")
        for i, event in enumerate(drawn, 1):
            self._print_event_card(i, event)

        chosen = self._prompt_choice(drawn)
        print(f"\nYou chose: {chosen.name}\n")

        self._resolve_event(chosen, game_state, board)
        self._post_resolution(chosen, game_state, pool)

        return chosen

    def _print_event_card(self, number: int, event: EventDefinition) -> None:
        tag = ""
        if event.is_positive and not event.is_negative:
            tag = " [POSITIVE]"
        elif event.is_negative and not event.is_positive:
            tag = " [NEGATIVE]"
        else:
            tag = " [MIXED]"
        print("\nSTART OF THE PRINT EVENT CARD FUNC BY AI\n")
        print(f"  [{number}] {event.name}{tag}")
        print(f"      {event.flavour_text}")
        for effect in event.effects:
            polarity = "(-)" if effect.is_negative else "(+)"
            print(f"        {polarity} {self._describe_effect(effect)}")
        print()

    def _describe_effect(self, effect) -> str:
        from src.constants import EffectOp
        match effect.op:
            case EffectOp.MODIFY_RESOURCE:
                sign = "+" if (effect.amount or 0) >= 0 else ""
                return f"{sign}{effect.amount} {effect.resource}"
            case EffectOp.SET_FLAG:
                return f"Sets flag: {effect.flag}"
            case EffectOp.BLOCK_BOOST:
                val = effect.filter_value or "ALL"
                return f"Blocks boosts in {val} regions"
            case EffectOp.MODIFY_SHRINE_LEVEL:
                return f"Shrine levels change by {effect.amount}"
            case EffectOp.CONDITIONAL_EFFECT:
                return f"Conditional effect ({effect.condition_type})"
            case _:
                return effect.op.value

    def _prompt_choice(self, options: list[EventDefinition]) -> EventDefinition:
        while True:
            try:
                raw = input(f"Enter choice (1-{len(options)}): ").strip()
                idx = int(raw) - 1
                if 0 <= idx < len(options):
                    return options[idx]
            except (ValueError, EOFError):
                pass
            print(f"  Please enter a number between 1 and {len(options)}.")

    def _resolve_event(self, event: EventDefinition, game_state: GameState, board: Board) -> None:
        for effect in event.effects:
            self.interpreter.resolve(effect, game_state, board)
        game_state.event_history.append(event.id)

    def _post_resolution(self, event: EventDefinition, game_state: GameState, pool: EventPool) -> None:
        # Unlock chain
        if event.id in UNLOCK_CHAIN:
            flag = UNLOCK_CHAIN[event.id]
            game_state.set_flag(flag, "PERSISTENT")
            # Unlock corresponding locked event
            unlock_map = {
                Flag.RITUAL_UNLOCKED: "the_ritual",
                Flag.VOID_CALLING_UNLOCKED: "void_calling",
            }
            if flag in unlock_map:
                pool.unlock(unlock_map[flag])

        # Track festival / apocalypse events
        if event.id in FESTIVAL_EVENT_IDS:
            game_state.counters["festival_events_seen"].add(event.id)
            if FESTIVAL_EVENT_IDS.issubset(game_state.counters["festival_events_seen"]):
                pool.unlock("a_year_of_all_seasons")

        if event.id in APOCALYPSE_EVENT_IDS:
            game_state.counters["apocalypse_events_seen"].add(event.id)
            if APOCALYPSE_EVENT_IDS.issubset(game_state.counters["apocalypse_events_seen"]):
                pool.unlock("a_new_beginning")

        # Clear NEXT_EVENT_IS_NEGATIVE after it has been consumed
        if game_state.has_flag(Flag.NEXT_EVENT_IS_NEGATIVE) and event.is_negative:
            game_state.clear_flag(Flag.NEXT_EVENT_IS_NEGATIVE)
