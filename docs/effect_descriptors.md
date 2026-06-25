# EffectDescriptor System

Every event and shrine effect is expressed as one or more `EffectDescriptor` objects. The `EffectInterpreter` is stateless — it takes one descriptor + `game_state` and writes results to `game_state` only.

## Fields on Every Descriptor
```python
{
  op:       str   # required — one of 8 ops (see below)
  timing:   str   # required — IMMEDIATE / PHASE2_BOOST_START / PHASE2_BOOST /
                  #            PHASE2_PRODUCTION / PHASE2_POST_PRODUCTION /
                  #            END_OF_TURN / NEXT_TURN_START
  source:   str   # required — EVENT / SHRINE / TRAITOR
  duration: str   # optional — THIS_TURN (default) / N_TURNS / PERSISTENT
  turns:    int   # optional — only if duration=N_TURNS
}
```

---

## The 8 Ops

### MODIFY_RESOURCE
```python
{
  op:        "MODIFY_RESOURCE"
  resource:  str   # LUMBER / STONE / WILLPOWER / ARTISTRY / ALL / LOWEST / HIGHEST
  amount:    int   # positive = gain, negative = lose
  mode:      str   # FLAT (default) / PERCENT_OF_CURRENT / PERCENT_OF_REQUIRED (Blessings)
                   # PERCENT_OF_PRODUCTION (Winter Festival carryover) / ZERO_OUT (Famine)
  carryover: bool  # true = amount repeats next turn (Winter Festival)
}
```

### MODIFY_SHRINE_LEVEL
```python
{
  op:             "MODIFY_SHRINE_LEVEL"
  amount:         int   # +1 / -1 / etc.
  filter:         str   # see Filter Types below
  filter_value:   str   # depends on filter type
  target:         str   # ALL_MATCHING (default) / RANDOM_ONE / RANDOM_N
  target_n:       int   # only if target=RANDOM_N
  exclude_self:   bool  # Depths: upgrade adjacent, not self
  min_level:      int   # don't downgrade below this
  max_level:      int   # don't upgrade above this
  on_min_reached: str   # BECOME_TRAITOR / DESTROY / SET_FLAG (Vengeance uses BECOME_TRAITOR)
  flag_to_set:    str   # only if on_min_reached=SET_FLAG
}
```

### BLOCK_BOOST
```python
{
  op:           "BLOCK_BOOST"
  filter:       str        # see Filter Types below
  filter_value: str
  scope:        str        # ALL_BOOSTS (default) / PLAYER_BOOSTS_ONLY / AUTO_BOOSTS_ONLY
  exceptions:   list[str]  # shrine ids exempt — Chaos Shrine lvl 3 uses this
}
```

### BLOCK_PRODUCTION
```python
{
  op:           "BLOCK_PRODUCTION"
  filter:       str  # see Filter Types below
  filter_value: str
  resource:     str  # PRIMARY (default) / ALL / specific resource type
  set_to:       int  # floor value, default 0
}
```

### MODIFY_PRODUCTION_RATE
```python
{
  op:               "MODIFY_PRODUCTION_RATE"
  resource:         str   # PRIMARY / LUMBER / STONE / WILLPOWER / ARTISTRY / ALL
  amount:           int   # flat change — omit if using mode
  mode:             str   # FLAT (default) / PERCENT_OF_CURRENT_PRODUCTION /
                          # PERCENT_OF_RESOURCE_TOTAL (Forest lvl 4) /
                          # MIRROR_OTHER_SHRINE (Voyager lvl 5)
  mirror_target:    str   # only if mode=MIRROR_OTHER_SHRINE — shrine id or SHARED_SITE
  filter:           str   # which shrines are affected
  filter_value:     str
  condition:        str   # optional — named function in ConditionRegistry, evaluated
                          # per-shrine per-turn against game_state
                          # e.g. ADJACENT_TO_ARTISTRY_SHRINE (Forest lvl 3)
                          #      NATURE_SHRINE_BOOSTED_THIS_TURN (Twilight lvl 2)
                          #      STONE_IS_TOP_RESOURCE
  clear_condition:  str   # when a persistent rate change ends:
                          # ANY_SHRINE_BOOSTED / TURNS_ELAPSED / MANUAL
  stacks:           bool  # true = each application adds (Sands lvl 2 stacks per Harbour shrine)
  per_instance_of:  str   # only if stacks=true — what to count:
                          # SHRINE_IN_HARBOUR / SHRINE_IN_REGION_TYPE / etc.
}
```
This is the heaviest op. `condition` handles shrine level bonuses that only activate under specific board states.

### SET_FLAG
```python
{
  op:         "SET_FLAG"
  flag:       str   # NEXT_EVENT_FORCED_NEGATIVE / EXTRA_BOOST_AVAILABLE /
                    # SKIP_EVENT_CHOICE_NEXT_TURN / LUMBER_CARRYOVER_50PCT /
                    # TRAITOR_TRIGGERS_EARLY / RITUAL_UNLOCKED / VOID_CALLING_UNLOCKED /
                    # ORACLE_PREVIEW_ACTIVE / IGNORE_NEGATIVE_THIS_TURN /
                    # PRODUCTION_ZEROED / SHRINE_BOOSTED_THIS_TURN / etc.
  flag_value: any   # most flags are bool; some carry a value e.g. EXTRA_BOOST_AVAILABLE: 2
  scope:      str   # TURN (default, cleared end of turn) / NEXT_TURN / PERSISTENT / GAME
  target:     str   # GAME_STATE (default) / SPECIFIC_SHRINE
  target_id:  str   # shrine id if target=SPECIFIC_SHRINE
}
```

### CONDITIONAL_EFFECT
```python
{
  op:                 "CONDITIONAL_EFFECT"
  condition_type:     str    # CHANCE / RESOURCE_THRESHOLD / FLAG_PRESENT /
                             # SHRINE_COUNT / REGION_COUNT / PLAYER_CHOICE
  chance:             float  # 0.0–1.0, only if CHANCE
  threshold_resource: str    # only if RESOURCE_THRESHOLD
  threshold_amount:   int    # only if RESOURCE_THRESHOLD
  flag:               str    # only if FLAG_PRESENT
  count_filter:       str    # only if SHRINE_COUNT / REGION_COUNT
  count_value:        int
  count_comparator:   str    # GT / LT / EQ / GTE / LTE

  effect:      EffectDescriptor  # required — runs if condition met; can nest another CONDITIONAL_EFFECT
  else_effect: EffectDescriptor  # optional — runs if condition NOT met
                                 # (Magic Beans uses two separate CONDITIONAL_EFFECTs, not nesting)
}
```

### CALL_HANDLER
```python
{
  op:                   "CALL_HANDLER"
  handler_id:           str   # key into HandlerRegistry:
                              # "voyager_move" / "chaos_swap" /
                              # "depths_downgrade_upgrade_adjacent" /
                              # "spring_festival_boon" /
                              # "change_shrine_primary_resource" /
                              # "forgotten_shrine_choice" /
                              # "sorcerer_region_type_change" /
                              # "year_of_all_seasons_link" /
                              # "abyss_win_check" /
                              # "new_beginning_remove_traitor" / etc.
  params:               dict  # arbitrary key-value pairs passed into handler
                              # e.g. { "exempt_count": 2 } for Chaos Shrine lvl 3
  requires_player_input: bool # true = handler must pause and prompt player before resolving
}
```

---

## Filter Types
Used across MODIFY_SHRINE_LEVEL, BLOCK_BOOST, BLOCK_PRODUCTION, MODIFY_PRODUCTION_RATE.

| filter | filter_value | Meaning |
|--------|-------------|---------|
| `ALL` | — | Every shrine on the board |
| `SELF` | — | The shrine this effect originates from (shrine effects only) |
| `REGION_TYPE` | VILLAGE / MOUNTAIN / FOREST / LAKE / HARBOUR / HOLY_CENTER | Shrines whose region matches |
| `GENERAL_TYPE` | ISLANDER / NATURE | Islander or Nature grouping |
| `SHRINE_CATEGORY` | LUMBER / STONE / WILLPOWER / ARTISTRY / NON_RESOURCE / MULTI_RESOURCE | The shrine's mechanical category |
| `PRIMARY_RESOURCE` | LUMBER / STONE / WILLPOWER / ARTISTRY | Shrines whose primary output is X |
| `ADJACENT_TO_SELF` | — | Shrines in neighbouring regions (shrine effects only) |
| `ADJACENT_TO_SHRINE` | shrine_id | Shrines neighbouring a given shrine |
| `SPECIFIC_SHRINE` | shrine_id | Exactly one shrine by id |
| `EXCLUDING` | shrine_id or category | All shrines except filter_value |
| `TRAITOR` | — | Whichever shrine is currently the Traitor |
| `NOT_TRAITOR` | — | All non-Traitor shrines |

---

## ConditionRegistry
Named evaluator functions used by `MODIFY_PRODUCTION_RATE.condition`:
```python
ConditionRegistry["ADJACENT_TO_ARTISTRY_SHRINE"](shrine, game_state) -> bool
ConditionRegistry["NATURE_SHRINE_BOOSTED_THIS_TURN"](shrine, game_state) -> bool
ConditionRegistry["STONE_IS_TOP_RESOURCE"](shrine, game_state) -> bool
# etc.
```

---

## EffectInterpreter Surface Area
```
8 ops × their unique fields
9 filter types that compose with most ops
3 duration types with different cleanup logic
```
Everything else is either a flag name (string constant), a handler function (isolated), or a condition string on MODIFY_PRODUCTION_RATE.
