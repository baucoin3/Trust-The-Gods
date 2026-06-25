from __future__ import annotations
from typing import TYPE_CHECKING
from src.constants import ResourceType, RegionType
from src.shrines.base import ShrineBase

if TYPE_CHECKING:
    from src.game_state import GameState


class ShrineToTheForest(ShrineBase):
    pass


class CommunityShrine(ShrineBase):
    def get_production(self, game_state: GameState) -> dict[ResourceType, int]:
        region = self._get_region(game_state)
        if region is None or region.type != RegionType.VILLAGE:
            return {}
        return super().get_production(game_state)

    def _get_region(self, game_state):
        if self.site is None:
            return None
        from src.board import Board
        # region_id is on the site
        return game_state._board.regions.get(self.site.region_id) if hasattr(game_state, '_board') else None


class GuildShrine(ShrineBase):
    def get_production(self, game_state: GameState) -> dict[ResourceType, int]:
        region = self._get_region(game_state)
        if region is None:
            return {}

        base = super().get_production(game_state)

        village_types = {RegionType.VILLAGE}
        nature_types = {RegionType.MOUNTAIN, RegionType.FOREST, RegionType.LAKE}
        holy_types = {RegionType.HOLY_CENTER}

        if region.type in village_types:
            return base
        if region.type in nature_types and self.current_level >= 2:
            # Level 2 bonus: +6 Artistry in Nature regions (overrides level 1 village-only production)
            return {ResourceType.ARTISTRY: 6 + (self.current_level - 2) * 2}
        if region.type in holy_types and self.current_level >= 4:
            return {ResourceType.ARTISTRY: 15}
        # Guild Shrine only produces in supported region types
        return {}

    def _get_region(self, game_state):
        if self.site is None:
            return None
        return game_state._board.regions.get(self.site.region_id) if hasattr(game_state, '_board') else None


class ShrineToTheSands(ShrineBase):
    pass


class ShrineOfVengeance(ShrineBase):
    def on_turn_end(self, game_state: GameState) -> None:
        if not self.was_boosted_this_turn and not self.is_traitor:
            print(f"  {self.definition.name} was not boosted — it downgrades!")
            if self.current_level <= 1:
                all_shrines = game_state._board.get_all_shrines() if hasattr(game_state, '_board') else []
                # Replace existing non-Vengeance traitor
                for shrine in all_shrines:
                    if shrine.is_traitor and not isinstance(shrine, ShrineOfVengeance):
                        shrine.is_traitor = False
                self.is_traitor = True
                print(f"\n*** {self.definition.name} has become the TRAITOR! ***\n")
            else:
                self.current_level -= 1
                print(f"  {self.definition.name} is now level {self.current_level}.")
