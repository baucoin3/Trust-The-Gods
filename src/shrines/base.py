from __future__ import annotations
from typing import TYPE_CHECKING
from src.constants import ResourceType
from src.definitions import ShrineDefinition

if TYPE_CHECKING:
    from src.board import Site
    from src.game_state import GameState


class ShrineBase:
    def __init__(self, definition: ShrineDefinition, site: Site | None = None, start_level: int = 1):
        self.definition = definition
        self.site = site
        self.current_level = start_level
        self.is_traitor = False
        self.was_boosted_this_turn = False
        self.temp_modifiers: list[dict] = []

    # --- Core production ---

    def get_production(self, game_state: GameState) -> dict[ResourceType, int]:
        level_data = self.definition.get_level_data(self.current_level)
        result = {}
        for resource_val, amount in level_data.base_production.items():
            if amount != 0:
                result[ResourceType(resource_val)] = amount
        return result

    # --- Boost handling ---

    def on_boost(self, game_state: GameState) -> None:
        if self.current_level < self.definition.max_level:
            self.current_level += 1
        self.was_boosted_this_turn = True
        self.on_level_reached(self.current_level, game_state)

    def on_level_reached(self, level: int, game_state: GameState) -> None:
        pass

    # --- Turn hooks (all no-ops by default) ---

    def on_turn_start(self, game_state: GameState) -> None:
        pass

    def on_turn_end(self, game_state: GameState) -> None:
        pass

    def on_other_shrine_boosted(self, other: ShrineBase, game_state: GameState) -> None:
        pass

    def on_auto_boost_if_applicable(self, game_state: GameState) -> None:
        pass

    # --- Traitor downgrade ---

    def downgrade(self, game_state: GameState) -> None:
        if self.current_level > 1:
            self.current_level -= 1
        else:
            self.become_traitor(game_state)

    def become_traitor(self, game_state: GameState) -> None:
        existing_traitors = [s for s in self._get_all_shrines(game_state) if s.is_traitor]
        for t in existing_traitors:
            if type(t) is not type(self):
                t.is_traitor = False
        self.is_traitor = True
        print(f"\n*** {self.definition.name} has become the TRAITOR! ***\n")

    def _get_all_shrines(self, game_state: GameState) -> list[ShrineBase]:
        # Lazy import to avoid circular dependency
        from src.board import Board
        # game_state doesn't hold a board reference; caller must handle this if needed
        return []

    # --- Helpers ---

    def reset_turn_state(self) -> None:
        self.was_boosted_this_turn = False

    def production_summary(self, game_state: GameState) -> str:
        production = self.get_production(game_state)
        if not production:
            return "no production"
        parts = [f"+{v} {r.value}" for r, v in production.items() if v > 0]
        neg_parts = [f"{v} {r.value}" for r, v in production.items() if v < 0]
        return ", ".join(parts + neg_parts) or "no production"

    def __repr__(self) -> str:
        traitor_marker = " [TRAITOR]" if self.is_traitor else ""
        return f"{self.definition.name} Lvl {self.current_level}{traitor_marker}"
