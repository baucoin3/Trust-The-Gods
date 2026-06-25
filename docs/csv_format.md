# CSV Format & Loading

## Shrines

### shrines.csv
One row per shrine type.

| Column | Type | Description |
|--------|------|-------------|
| `id` | string | Unique key, matches SHRINE_REGISTRY entry (error if missing) |
| `name` | string | Display name |
| `primary_resource` | enum | LUMBER / STONE / WILLPOWER / ARTISTRY / NONE |
| `category` | enum | LUMBER / STONE / WILLPOWER / ARTISTRY / NON_RESOURCE / MULTI_RESOURCE |
| `valid_region_types` | list | Comma-separated region types the shrine can be placed in |

### shrine_levels.csv
One row per shrine per level.

| Column | Type | Description |
|--------|------|-------------|
| `shrine_id` | string | Foreign key to shrines.csv |
| `level` | int | Level number (1-based) |
| `base_production` | int | Base resource amount at this level |
| `flavour_text` | string | Display text |

### Loading Flow
```python
# Game start
CSV rows → ShrineDefinition (pure data, never mutated)
ShrineDefinition + SHRINE_REGISTRY[id] → ShrineInstance (live, on board)

# If shrine id has no SHRINE_REGISTRY entry → error immediately at load
```

---

## Events

### events.csv (conceptual columns)
One row per event.

| Column | Type | Description |
|--------|------|-------------|
| `id` | string | Unique key |
| `name` | string | Display name |
| `flavour_text` | string | Flavour display text |
| `is_positive` | bool | True if event has a positive effect |
| `is_negative` | bool | True if event has a negative effect |
| `base_weight` | int | Relative draw weight in the eligible pool |
| `unlock_conditions` | serialized | Conditions that must be met for this event to appear |
| `effects` | serialized | List of EffectDescriptors (see effect_descriptors.md) |

### Loading Flow
```python
# Game start
CSV rows → EventDefinition (pure data, never mutated)
→ EventPool (marks some as locked: Ritual, Void Calling, A New Beginning, A Year of All Seasons)
```

---

## Maps
Maps are defined in Python (not CSV) as a dict literal:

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

### Board.load(map_data)
```python
for each pair in adjacency:
    _adjacency[a].add(b)
    _adjacency[b].add(a)   # bidirectional enforced once at load, never again
```
