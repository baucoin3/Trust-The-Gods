from __future__ import annotations
from typing import TYPE_CHECKING
from src.constants import RegionType, GeneralType, get_general_type, ISLANDER_REGION_TYPES, NATURE_REGION_TYPES

if TYPE_CHECKING:
    from src.shrines.base import ShrineBase
    from src.game_state import GameState


class Site:
    def __init__(self, site_id: str, region_id: str):
        self.id = site_id
        self.region_id = region_id
        self.shrine: ShrineBase | None = None

    @property
    def is_occupied(self) -> bool:
        return self.shrine is not None

    def __repr__(self) -> str:
        occupant = self.shrine.definition.name if self.shrine else "empty"
        return f"Site({self.id}, {occupant})"


class Region:
    def __init__(self, region_id: str, region_type: RegionType, max_sites: int):
        self.id = region_id
        self.type = region_type
        self.max_sites = max_sites
        self.sites: list[Site] = []

    @property
    def general_type(self) -> GeneralType:
        return get_general_type(self.type)

    def get_effective_type(self, game_state: GameState) -> RegionType:
        return game_state.region_type_overrides.get(self.id, self.type)

    def get_shrines(self) -> list[ShrineBase]:
        return [site.shrine for site in self.sites if site.shrine is not None]

    def has_empty_site(self) -> bool:
        return any(not site.is_occupied for site in self.sites)

    def get_empty_site(self) -> Site | None:
        for site in self.sites:
            if not site.is_occupied:
                return site
        return None

    def __repr__(self) -> str:
        return f"Region({self.id}, {self.type.value}, sites={len(self.sites)})"


class Board:
    def __init__(self):
        self.regions: dict[str, Region] = {}
        self._adjacency: dict[str, set[str]] = {}
        self.name: str = ""

    @classmethod
    def load(cls, map_data: dict) -> Board:
        board = cls()
        board.name = map_data.get("name", "Unknown Map")

        for region_data in map_data["regions"]:
            region_id = region_data["id"]
            region_type = RegionType(region_data["type"])
            max_sites = region_data["max_sites"]

            region = Region(region_id, region_type, max_sites)
            for i in range(max_sites):
                site = Site(f"{region_id}_site_{i+1}", region_id)
                region.sites.append(site)

            board.regions[region_id] = region
            board._adjacency[region_id] = set()

        for a_id, b_id in map_data["adjacency"]:
            board._adjacency[a_id].add(b_id)
            board._adjacency[b_id].add(a_id)

        return board

    def get_region(self, region_id: str) -> Region:
        return self.regions[region_id]

    def get_neighbours(self, region_id: str) -> list[Region]:
        return [self.regions[nid] for nid in self._adjacency.get(region_id, set())]

    def are_adjacent(self, a_id: str, b_id: str) -> bool:
        return b_id in self._adjacency.get(a_id, set())

    def get_all_regions_of_type(self, region_type: RegionType, game_state: GameState | None = None) -> list[Region]:
        if game_state:
            return [r for r in self.regions.values() if r.get_effective_type(game_state) == region_type]
        return [r for r in self.regions.values() if r.type == region_type]

    def get_all_regions_of_general_type(self, general_type: GeneralType) -> list[Region]:
        if general_type == GeneralType.ISLANDER:
            return [r for r in self.regions.values() if r.type in ISLANDER_REGION_TYPES]
        return [r for r in self.regions.values() if r.type in NATURE_REGION_TYPES]

    def get_all_shrines(self) -> list[ShrineBase]:
        shrines = []
        for region in self.regions.values():
            shrines.extend(region.get_shrines())
        return shrines

    def get_shrines_in_region(self, region_id: str) -> list[ShrineBase]:
        return self.regions[region_id].get_shrines()

    def get_shrine_region(self, shrine: ShrineBase) -> Region | None:
        return self.regions.get(shrine.site.region_id)

    def place_shrine(self, shrine: ShrineBase, region_id: str) -> bool:
        region = self.regions.get(region_id)
        if region is None:
            return False
        site = region.get_empty_site()
        if site is None:
            return False
        site.shrine = shrine
        shrine.site = site
        return True

    def get_neighbour_shrines(self, region_id: str) -> list[ShrineBase]:
        shrines = []
        for neighbour in self.get_neighbours(region_id):
            shrines.extend(neighbour.get_shrines())
        return shrines

    def __repr__(self) -> str:
        return f"Board({self.name}, {len(self.regions)} regions)"
