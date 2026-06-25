# Jun 12 — System Notes for Gabe

## How the Board & Map Are Stored

### The Containment Chain

Everything on the board nests like this:

```
Board
 └── Regions (7–10 total)       ← zones on the island, each has a type
      └── Sites (1–2 per region) ← placement slots, like empty pedestals
           └── ShrineInstance   ← the live shrine object sitting in that slot (optional)
```

### What a Map Actually Is in Code

Maps are a hardcoded Python dict — not a CSV. We chose this because maps are fixed authored layouts, not data rows. Here is the full format:

```python
MAPS = {
  "map_alpha": {
    "regions": [
      { "id": "village_1",  "type": "VILLAGE",  "max_sites": 2 },
      { "id": "mountain_1", "type": "MOUNTAIN", "max_sites": 1 },
      { "id": "forest_1",   "type": "FOREST",   "max_sites": 2 },
    ],
    "adjacency": [
      ("village_1", "mountain_1"),
      ("village_1", "forest_1"),
      ("mountain_1", "forest_1"),
    ]
  }
}
```

Each region has an `id` (string key used everywhere), a `type` (one of 6 values), and `max_sites` (how many shrines can fit there). The adjacency list says which regions physically touch each other — pairs only, order doesn't matter.

### The Board Class — What It Stores and Why

When a map loads, `Board.load(map_data)` builds two things:

**1. A list of Region objects** — one per region entry. Each Region stores:

```python
class Region:
    id: str              # e.g. "village_1"
    type: RegionType     # VILLAGE / MOUNTAIN / FOREST / LAKE / HARBOUR / HOLY_CENTER
    sites: list[Site]    # the actual placement slots
    max_sites: int       # how many sites this region has
    # _neighbour_ids is private — never query it directly, go through Board
```

`general_type` (Islander or Nature) is a derived property — it is never stored, just computed from `type` on demand. Islander = Village, Harbour, Holy Center. Nature = Mountain, Lake, Forest. This matters because many effects filter by general type.

**2. An adjacency dict** — this is the core graph structure:

```python
_adjacency: dict[str, set[str]]

# After loading ("village_1", "mountain_1") it becomes:
_adjacency["village_1"]  = {"mountain_1", "forest_1"}
_adjacency["mountain_1"] = {"village_1", "forest_1"}
_adjacency["forest_1"]   = {"village_1", "mountain_1"}
```

Both directions are added once at load time and never touched again. This makes `are_adjacent(a, b)` a single set lookup — O(1). We store adjacency on Board (not on Region objects) so that Region stays a dumb data bag and the graph never needs to change at runtime.

For now just hardcode just 1 board

### Sites — Just Slots

A `Site` is just a slot. It exists whether empty or occupied. It holds either `None` or one `ShrineInstance`. The only exception is Voyager, which can share a site with another shrine (lvl 3+).

```python
class Site:
    shrine: ShrineInstance | None
```

### Region Type Overrides — Why They Live in GameState

Some shrine and event effects temporarily change what type a region is (e.g. Twilight lvl 3 makes Village regions also count as Forest). We do **not** mutate the Region object for this. Instead we write to:

```python
game_state.region_type_overrides: dict[region_id, RegionType]
```

Any code that needs a region's type checks `game_state.region_type_overrides` first, then falls back to `region.type`. At end of turn, `region_type_overrides` is cleared. The Region objects are never touched. This keeps the board state clean and makes turn cleanup trivial — one dict clear instead of hunting down mutated objects.

### Board Query Methods

All neighbour lookups go through Board, never through Region directly:

```python
board.get_neighbours(region_id)              # → list[Region]
board.are_adjacent(a_id, b_id)              # → bool, O(1)
board.get_all_of_type(general_type)         # → list[Region] filtered by Islander/Nature
board.get_all_of_region_type(region_type)   # → list[Region] filtered by specific type
```

This means no effect or shrine ever needs to walk the graph itself — it just asks Board.

---

## How Shrines Are Stored

### The Two-Layer Split: Static Data vs Live Object

Shrines are split into two completely separate things:

**Layer 1 — ShrineDefinition (static, loaded from CSV, never mutated)**

Two CSVs load at game start:
- `shrines.csv` — id, name, primary_resource, category, valid_region_types
- `shrine_levels.csv` — base_production per level, flavour text

These become `ShrineDefinition` objects. They are read-only reference data for the whole game — like a rulebook entry.

**Layer 2 — ShrineInstance (live runtime object, lives on the board)**

When a shrine is placed on the board it becomes a `ShrineInstance`. This is what actually changes during the game:

```python
class ShrineInstance:
    definition: ShrineDefinition   # pointer back to the static data
    current_level: int
    is_traitor: bool
    was_boosted_this_turn: bool
    temp_modifiers: list           # e.g. Sorcerer +1 for 2 turns
    site: Site                     # which slot it's sitting in
```

The load pipeline is:

```
shrines.csv + shrine_levels.csv
  → ShrineDefinition (pure data)
  + SHRINE_REGISTRY[id] (behaviour class, see below)
  → ShrineInstance (placed on a Site on the Board)
```

If a shrine's id exists in the CSV but has no entry in `SHRINE_REGISTRY`, the game errors immediately at load — intentional, so nothing silently runs with broken behaviour.

---

### ShrineBase — The Override System

Every shrine has a behaviour class that inherits from `ShrineBase`. `ShrineBase` defines the hook methods the engine calls at each point in the turn. By default they do nothing. A shrine overrides only the ones it needs.

```python
class ShrineBase:
    def get_production(self, game_state) -> dict       # what resources to produce this turn
    def on_boost(self, game_state)                     # called when player boosts this shrine
    def on_level_reached(self, level, game_state)      # called after level changes
    def on_turn_start(self, game_state)                # called at start of Phase 1
    def on_turn_end(self, game_state)                  # called after production accumulates
    def on_other_shrine_boosted(self, shrine, game_state)  # called when any other shrine is boosted
    def on_auto_boost_if_applicable(self, game_state)      # for shrines that self-boost (Woodcutter)
```

The engine calls these at fixed points in the turn loop. The shrine never decides when to run — the engine always drives it.

### Simple Override Example — Community Shrine

Community Shrine only needs to tweak `get_production` (location-based bonus) and one pre-resolution hook (the 15% ignore-negative roll). Everything else uses the default.

```python
class CommunityShrineInstance(ShrineBase):

    def get_production(self, game_state):
        region = game_state.board.get_region_for(self.site)
        effective_type = game_state.region_type_overrides.get(region.id, region.type)

        base = self.definition.get_base_production(self.current_level)
        # Only produces Willpower if it's actually in a Village
        if effective_type == RegionType.VILLAGE:
            return {"WILLPOWER": base}
        return {}

    def on_turn_start(self, game_state):
        # Lvl 2: 15% chance to ignore all negative effects this turn
        if self.current_level >= 2:
            if random.random() < 0.15:
                game_state.turn_flags["IGNORE_NEGATIVE_THIS_TURN"] = True
```

That's it. The engine calls `on_turn_start` at the start of Phase 1, checks the flag before each negative effect, and calls `get_production` during the calculate step. The shrine class just sets a flag and returns a dict — it never orchestrates anything itself.

### Complex Override Example — Shrine of Vengeance

Vengeance needs `on_turn_end` to handle self-downgrade, and `on_level_reached` to handle the Traitor trigger. It overrides more hooks but the pattern is identical — write to `game_state`, return nothing.

```python
class VengeanceShrineInstance(ShrineBase):

    def get_production(self, game_state):
        base = self.definition.get_base_production(self.current_level)
        return {"WILLPOWER": base}

    def on_turn_end(self, game_state):
        # If not boosted this turn and not yet at lvl 6, downgrade
        if not self.was_boosted_this_turn and self.current_level < 6:
            self.current_level -= 1
            self.on_level_reached(self.current_level, game_state)

    def on_level_reached(self, level, game_state):
        if level <= 0:
            self.is_traitor = True
            game_state.persistent_flags["TRAITOR_ACTIVE"] = True
```

Anything more complex than this (Chaos swapping locations, Voyager moving sites, Depths sacrificing itself to upgrade neighbours) goes through `CALL_HANDLER` in the EffectDescriptor system rather than being written directly into the shrine class.

---

## How Events Are Stored & Loaded

One CSV (`events.csv`) loads at game start into `EventDefinition` objects — pure static data, never mutated.

Each `EventDefinition` has:

- `id`, `name`, `flavour_text`
- `is_positive` / `is_negative` flags, `base_weight`
- `effects[]` — list of EffectDescriptors (see below)
- `unlock_conditions` — flags that must be set in game_state for this event to appear

Some events start **locked** (won't appear until unlocked by another event):

- The Ritual, Void Calling, A New Beginning, A Year of All Seasons

The `EventPool` holds all definitions and tracks which are locked/unlocked. The `EventEligibilitySystem` reads the pool + `game_state` to return the drawable set each turn.

---

## The EffectDescriptor System (How Effects Work)

Every event effect and shrine effect is an `EffectDescriptor` — a data object describing what to do. The `EffectInterpreter` is stateless: it takes one descriptor + `game_state` and writes results to `game_state` only. Nothing calls another shrine or event directly.

Every descriptor has:

- `op` — what to do (one of 8 options below)
- `timing` — when it fires (IMMEDIATE, PHASE2_PRODUCTION, END_OF_TURN, etc.)
- `source` — EVENT / SHRINE / TRAITOR
- `duration` — THIS_TURN / N_TURNS / PERSISTENT

### The 8 Ops


| Op                       | What it does                                                                                                                                           |
| ------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `MODIFY_RESOURCE`        | Add/remove Lumber/Stone/Willpower/Artistry. Modes: flat, % of current, % of required total, zero-out                                                   |
| `MODIFY_SHRINE_LEVEL`    | Raise or lower a shrine's level. Supports filters (by region, category, etc.), min/max level clamps, and `on_min_reached` (BECOME_TRAITOR / DESTROY)   |
| `BLOCK_BOOST`            | Prevent a shrine from being boosted this turn (by filter)                                                                                              |
| `BLOCK_PRODUCTION`       | Stop a shrine from producing resources this turn                                                                                                       |
| `MODIFY_PRODUCTION_RATE` | Change how much a shrine produces. Supports flat changes, % modes, stacking, and a `condition` field (named function checked per-shrine per-turn)      |
| `SET_FLAG`               | Write a flag into game_state (e.g. NEXT_EVENT_FORCED_NEGATIVE, EXTRA_BOOST_AVAILABLE). Scope: TURN / NEXT_TURN / PERSISTENT                            |
| `CONDITIONAL_EFFECT`     | Wraps another effect behind a condition (CHANCE / RESOURCE_THRESHOLD / FLAG_PRESENT / SHRINE_COUNT / REGION_COUNT / PLAYER_CHOICE). Can nest           |
| `CALL_HANDLER`           | Escape hatch for effects too complex for the above — calls a named function in `HandlerRegistry` (e.g. voyager_move, chaos_swap, spring_festival_boon) |


### Filters (used by most ops to target shrines)

`ALL`, `SELF`, `REGION_TYPE`, `GENERAL_TYPE`, `SHRINE_CATEGORY`, `PRIMARY_RESOURCE`, `ADJACENT_TO_SELF`, `ADJACENT_TO_SHRINE`, `SPECIFIC_SHRINE`, `EXCLUDING`, `TRAITOR`, `NOT_TRAITOR`

### Simple vs Complex Effects

**Simple** — covered by one or two ops:

- Famine: `BLOCK_PRODUCTION`, filter=ALL
- War: `MODIFY_RESOURCE` (lose Willpower/Artistry) + `BLOCK_BOOST` (ALL) + `SET_FLAG` (NEXT_EVENT_FORCED_NEGATIVE)
- Community Shrine lvl 2 ignore-negative: `SET_FLAG` (IGNORE_NEGATIVE_THIS_TURN) with a CHANCE conditional

**Complex** — need `CALL_HANDLER`:

- Chaos Shrine swapping shrine locations
- Voyager moving between sites each turn
- Depths downgrading itself to upgrade adjacent shrines
- Spring Festival boon table
- Year of All Seasons linking two shrines' production

`CALL_HANDLER` is the safety valve — anything that requires custom logic, player prompts, or board manipulation goes there as an isolated function.

### Example — Trading Partners (a real event, fully written out)

Trading Partners has two effects: gain 20 Lumber and 15 Stone (positive side), lose 10 Artistry (negative side). That's three descriptors in its `effects[]` list:

```python
# Effect 1 — gain 20 Lumber immediately
{
  "op":       "MODIFY_RESOURCE",
  "resource": "LUMBER",
  "amount":   20,
  "mode":     "FLAT",
  "timing":   "IMMEDIATE",
  "source":   "EVENT",
  "duration": "THIS_TURN"
}

# Effect 2 — gain 15 Stone immediately
{
  "op":       "MODIFY_RESOURCE",
  "resource": "STONE",
  "amount":   15,
  "mode":     "FLAT",
  "timing":   "IMMEDIATE",
  "source":   "EVENT",
  "duration": "THIS_TURN"
}

# Effect 3 — lose 10 Artistry (this one is the negative side)
{
  "op":       "MODIFY_RESOURCE",
  "resource": "ARTISTRY",
  "amount":   -10,
  "mode":     "FLAT",
  "timing":   "IMMEDIATE",
  "source":   "EVENT",
  "duration": "THIS_TURN"
}
```

When the player picks this event the engine loops `chosen_event.effects` and calls `EffectInterpreter.resolve(descriptor, game_state)` for each one in order. For effect 3 it first checks `game_state.turn_flags["IGNORE_NEGATIVE_THIS_TURN"]` — if that's set (Community Shrine rolled its 15%), it skips it. Otherwise it just does `game_state.resources["ARTISTRY"] -= 10`.

That's the whole system for simple effects. One descriptor per atomic change, the interpreter handles each one, nothing else needs to know.

---

## GameState — The Shared Bus

Everything writes here. No shrine or event writes to another shrine or event directly.

```
resources           → { Lumber, Stone, Willpower, Artistry }
turn_flags          → cleared every turn end
persistent_flags    → survive across turns (DARK_SECRET_SEEN, NEXT_EVENT_IS_NEGATIVE, etc.)
counters            → abyss_negative_event_count, festival_events_seen, apocalypse_events_seen
event_history       → list of chosen event ids
region_type_overrides → temp type changes, cleared end of turn
```

---

## A Full Turn, Start to End

### Phase 1 — Event

1. **Build eligible pool** — all EventDefinitions that are not locked AND whose unlock_conditions are met (checked against game_state.flags)
2. **Apply pool modifiers**
  - If `NEXT_EVENT_FORCED_NEGATIVE` flag is set → filter pool to Negative only
  - Community Shrine lvl 4: 15% chance to add a bonus Positive event option
  - Oracle lvl 2: preview 2 from pool before player chooses
  - Abyss lvl 2: increase weight of Negative events
3. **Draw two** via weighted random sample (no replacement) → show player
4. **Player picks one**
5. **Pre-resolution shrine hooks**
  - Community Shrine lvl 2: 15% roll → set `IGNORE_NEGATIVE_THIS_TURN`
  - Shrine to the Artist lvl 3: if this event increases Artistry → strip its negative effect
6. **Resolve effects** — iterate `chosen_event.effects[]`, call `EffectInterpreter.resolve(descriptor, game_state)` for each. If `IGNORE_NEGATIVE_THIS_TURN` is set, skip negative descriptors.
7. **Post-resolution** — update unlock state (chained events), append to event_history, persist any cross-turn flags (NEXT_EVENT_IS_NEGATIVE from War), clear turn flags

### Phase 2 — Shrines

1. **Player boosts** — `shrine.on_boost()` fires, level increments
2. **Auto-boosts** — e.g. Woodcutter auto-boosts itself every turn
3. **Calculate production for all shrines** — do NOT accumulate yet (prevents Garden/Voyager order bugs)
4. **Cross-shrine effects** — Garden reads Willpower output, Voyager reads its current site's shrine
5. **Accumulate** — add all production into `game_state.resources`
6. **Post-production shrine triggers** — `on_turn_end()` fires: Vengeance downgrades if not boosted, Depths lvl 5 triggers, etc.
7. **Win condition check** — compare `game_state.resources` against The Work's required totals
8. **Cleanup** — clear `was_boosted_this_turn`, clear turn_flags, tick down N_TURNS durations

### Chained Event Unlocks (example)

```
A Dark Secret (seen) → unlocks The Ritual
The Ritual (seen)    → unlocks Void Calling
Void Calling (seen)  → adds The Abyss shrine to the board
All 4 festivals seen → unlocks A Year of All Seasons
All 4 apocalypse events seen → unlocks A New Beginning
```

---

## Key Rules to Know for the Algorithm

- **Definitions never mutate.** Load once, read forever.
- **Everything writes to game_state only.** Shrines and events never call each other.
- **Region type overrides** live in game_state, not on Region objects.
- **Calculate before accumulate** in Phase 2 — all shrine outputs are computed first, then all added at once.
- **Adjacency lives on Board.** Never on Region.
- **Traitor** — set via `on_min_reached: BECOME_TRAITOR` on a MODIFY_SHRINE_LEVEL descriptor. Vengeance is the main source; Chaos and Abyss also interact with it.

