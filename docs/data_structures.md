# Data Structures

## Board
- Contains 7–10 Regions
- Owns the adjacency graph (`_adjacency: dict[str, set[str]]`)
- All neighbour queries go through Board, not Region
- Key methods:
  - `get_neighbours(region_id)`
  - `are_adjacent(a_id, b_id)` — O(1), returns `b_id in _adjacency[a_id]`
  - `get_all_of_type(general_type)`
  - `get_all_of_region_type(type)`

### Map Format
```python
MAPS = {
  "map_alpha": {
    "regions": [
      { "id": "village_1", "type": "VILLAGE", "max_sites": 2 },
      { "id": "mountain_1", "type": "MOUNTAIN", "max_sites": 1 },
      { "id": "forest_1", "type": "FOREST", "max_sites": 2 },
    ],
    "adjacency": [
      ("village_1", "mountain_1"),
      ("village_1", "forest_1"),
      ("mountain_1", "forest_1"),
    ]
  }
}
```
Adjacency is bidirectional — enforced once at load time by adding both directions.

---

## Region
- **Type**: Village, Mountain, Forest, Lake, Harbour, Holy Center
- **General type** (derived, never stored): Islander (Village, Harbour, Holy Center) or Nature (Mountain, Lake, Forest)
- Contains: list of Sites, `max_sites` count, set of neighbour IDs
- Guaranteed on every map: Village, Mountain, Forest
- Optional: Harbour, Lake, Holy Center
- Multiple of the same type can appear; not all types guaranteed

```python
class Region:
    id: str
    type: RegionType
    general_type: property  # derived from type, never stored
    sites: list[Site]
    max_sites: int
    _neighbour_ids: set[str]  # private — query via methods

    def neighbours(board) -> list[Region]
    def neighbours_of_type(board, type) -> list[Region]
    def neighbour_shrines(board) -> list[Shrine]
```

---

## Site
- A placement slot — exists whether empty or occupied
- Holds 0 or 1 `ShrineInstance`
- Exception: Voyager can share a site with another shrine

---

## ShrineInstance (live game object)
Runtime state tracked per shrine:
- `current_level`
- `site` (ref to its Site)
- `is_traitor` (bool)
- `was_boosted_this_turn` (bool)
- `temp_modifiers[]` (for Sorcerer effects etc.)

Behaviour comes from a hardcoded class looked up via `SHRINE_REGISTRY[shrine_id]`.
**If a CSV id has no registry entry, the game errors immediately at load — intentional.**

---

## ShrineDefinition (static)
Pure data loaded from CSV at game start. Never mutated.

### Loading Flow
```
CSV row → ShrineDefinition (pure data, never mutated)
ShrineDefinition + BehaviourClass → ShrineInstance (live, on the board)
```

### Two CSVs
- `shrines.csv` — id, name, primary_resource, category, valid_region_types
- `shrine_levels.csv` — base production numbers per level, flavour text

### SHRINE_REGISTRY
```python
SHRINE_REGISTRY = {
  "shrine_of_vengeance": ShrineOfVengeance,
  "shrine_to_the_forest": ShrineToTheForest,
  ...
}
```

---

## EventDefinition (static)
Pure data loaded from CSV at game start. Never mutated. Contains:
- `id`, `name`, `flavour_text`
- `effects[]` — list of EffectDescriptors
- `unlock_conditions`
- `is_positive` / `is_negative` flags
- `base_weight`

---

## GameState (shared bus)
Everything writes here. Nothing writes directly to another shrine or event.

```python
resources: dict           # Lumber, Stone, Willpower, Artistry

turn_flags: dict          # cleared end of each turn
  # IGNORE_NEGATIVE_THIS_TURN, EXTRA_BOOST_AVAILABLE,
  # ORACLE_PREVIEW_ACTIVE, SHRINE_BOOSTED_THIS_TURN, etc.

persistent_flags: dict    # survive across turns
  # DARK_SECRET_SEEN, RITUAL_SEEN,
  # NEXT_EVENT_IS_NEGATIVE (set by War, cleared after next event drawn)
  # ABYSS_IN_PLAY, FAMINE_SEEN, WAR_SEEN, PESTILENCE_SEEN, DEATH_SEEN

counters: dict
  # abyss_negative_event_count (for Abyss lvl 2 weight increase)
  # festival_events_seen: set
  # apocalypse_events_seen: set

event_history: list[str]  # list of chosen event ids

region_type_overrides: dict[region_id, RegionType]
  # checked before region.type; cleared end of turn for temp effects
```
