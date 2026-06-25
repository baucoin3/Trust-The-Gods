from src.shrines.base import ShrineBase
from src.shrines.simple import (
    ShrineToTheForest,
    CommunityShrine,
    GuildShrine,
    ShrineToTheSands,
    ShrineOfVengeance,
)

SHRINE_REGISTRY: dict[str, type[ShrineBase]] = {
    "shrine_to_the_forest": ShrineToTheForest,
    "community_shrine": CommunityShrine,
    "guild_shrine": GuildShrine,
    "shrine_to_the_sands": ShrineToTheSands,
    "shrine_of_vengeance": ShrineOfVengeance,
}


def get_shrine_class(shrine_id: str) -> type[ShrineBase]:
    if shrine_id not in SHRINE_REGISTRY:
        print(f"[WARNING] No registered class for shrine '{shrine_id}' — using ShrineBase.")
        return ShrineBase
    return SHRINE_REGISTRY[shrine_id]


def create_shrine_instance(definition, site=None, start_level: int = 1) -> ShrineBase:
    cls = get_shrine_class(definition.id)
    return cls(definition=definition, site=site, start_level=start_level)
