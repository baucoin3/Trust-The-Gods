# Game Overview

Python 3 + pygame

## Core Containment Chain
```
Board → Region → Site → ShrineInstance
```

## Win Condition
Accumulate enough of each resource to meet **The Work's** targets. Checked at end of Phase 2 each turn.

## Resources (easiest → hardest)
`Lumber → Stone → Willpower → Artistry`

## Turn Structure
```
PHASE 1 — EVENT
  1. EventDecisionManager builds eligible pool
  2. Player sees 2 event cards
  3. Player chooses one
  4. Pre-resolution shrine checks (e.g. Community Shrine ignore-negative roll)
  5. Event effects resolve
  6. Post-event state updates (flags, unlocks)

PHASE 2 — SHRINES
  7.  Player selects shrine(s) to boost
  8.  Boost effects apply (level increases)
  9.  All shrine resource production resolves
  10. Post-production shrine triggers (level-up bonuses, conditionals)
  11. Win condition checked
  12. End-of-turn cleanup (clear turn flags, carry-over effects tick down)
```

## The Work (Win Condition Structure)
Contains required resource totals. Checked end of Phase 2.

Example — **Great Temple**: 80 Lumber / 150 Stone / 60 Willpower / 60 Artistry.
Effect: island is guaranteed to contain a Holy Center region.

## Key Design Principles
1. **Definitions never mutate.** `EventDefinition` and `ShrineDefinition` are loaded once and never changed. Only `game_state` changes.
2. **Everything writes to game_state only.** Shrine behaviour classes and event effects never call each other directly.
3. **Region type overrides** use `game_state.region_type_overrides` checked before a region's actual `.type`. Cleared at end of turn. Region objects are never mutated.
4. **Calculate before accumulate** in Phase 2 (step 3 before step 5). Prevents iteration-order bugs with Garden Shrine and Voyager.
5. **Adjacency lives on Board, not Region.** `are_adjacent(a, b)` is O(1). Region type overrides stay clean — the graph never changes.
