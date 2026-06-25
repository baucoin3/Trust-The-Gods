# Event System

## Loading
```
CSV row → EventDefinition (pure data, never mutated)
EventDefinition has: id, name, flavour_text, effects[], unlock_conditions,
                     is_positive, is_negative, base_weight
```

## Key Components
```
EventDefinition        ← pure data, loaded from CSV, never mutated
EventPool              ← holds all definitions, tracks locked/unlocked
EventEligibilitySystem ← reads game_state + pool → returns drawable set
EventDecisionManager   ← orchestrates the full turn flow
EffectInterpreter      ← executes a single EffectDescriptor against game_state
HandlerRegistry        ← dict[handler_id → function(game_state)]
ConditionRegistry      ← dict[condition_name → function(shrine, game_state) → bool]
```

## Phase 1 — Full Event Turn Flow

### Step 1: Build Eligible Pool
```
base_pool = EventDefinitions where:
  - not locked
  - unlock_conditions met (check against game_state.flags)
```

### Step 2: Apply Pool Modifiers
```
Check game_state.flags:
  NEXT_EVENT_FORCED_NEGATIVE?  → filter pool to only Negative events
  NEXT_EVENT_FORCED?           → override pool entirely

Check active shrine effects:
  Community Shrine (lvl 2): 15% chance add one random Positive event as extra option
  Oracle (lvl 2): game_state.oracle_preview = draw 2 from pool (shown to player before they choose)

Check Abyss (lvl 2): increase weight of Negative events by abyss_negative_event_count

→ returns weighted_pool
```

### Step 3: Draw Two
Weighted random sample, no replacement → `[event_a, event_b]`
Edge case: if pool < 2 events → handle gracefully with fallback

### Step 4: Pre-Resolution Hooks
- Community Shrine (lvl 2): 15% roll → set `IGNORE_NEGATIVE_THIS_TURN`
- Shrine to the Artist (lvl 3): if Artistry increased by this event → strip negative effect before resolution

### Step 5: Resolve Effects
```python
for effect in chosen_event.effects:
    if effect.is_negative and game_state.flags.IGNORE_NEGATIVE_THIS_TURN:
        skip
    EffectInterpreter.resolve(effect, game_state)
```

### Step 6: Post-Resolution
```
EventEligibilitySystem.update_unlock_state(chosen_event.id, game_state)
game_state.event_history.append(chosen_event.id)
game_state.turn_flags.clear()

Persist FLAG_NEXT_EVENT_IS_NEGATIVE if War set it (survives to next turn)
```

## Chained Event Unlocks
```
A Dark Secret → (unlocks) The Ritual → (unlocks) Void Calling → (adds) The Abyss shrine
All 4 festivals seen → unlocks A Year of All Seasons
All 4 apocalypse events seen → unlocks A New Beginning
```

Locked at game start: The Ritual, Void Calling, A New Beginning, A Year of All Seasons
The Abyss is a shrine, not an event — added to the board by Void Calling.

---

## Complete Event List
`P = Positive only | N = Negative only | unmarked = both positive and negative effect`

| Event | Positive | Negative |
|-------|----------|----------|
| Summer Festival | +50% Artistry this turn | Shrines in Village regions can't be boosted, produce 25% fewer resources |
| Winter Festival | 50% of Lumber production carries over next turn | Lose 15 Willpower |
| Autumn Festival *(P)* | Boost one additional shrine this turn | — |
| Spring Festival | Gamble resources (spend 5 of each; +8% boon chance per Nature/Holy Center region); boon: 2 extra boosts (25%), +15 of each spent (50%), change one Nature region type (25%) | 25% lose 10 Willpower, 25% lose 10 Artistry |
| A Year of All Seasons *(P)* | Two chosen shrines gain a copy of each other's primary resource production | — |
| Culling | Remove a shrine placement spot | Traitors trigger one turn earlier |
| New Arrivals | +5 to all primary resource production this turn | You don't choose next turn's event |
| Famine *(N)* | — | No primary resource production this turn |
| Strangeness in the Heavens | Select a Non-Resource shrine to trigger again this turn | 20% chance all shrines lose a level |
| Bureaucratic Reorganisation | No effect at all (flavour only) | No effect at all |
| Trading Partners | Gain 20 Lumber and 15 Stone | Lose 10 Artistry |
| Motherlode | Gain 20 Stone and 5 Artistry | Lose 10 Willpower |
| War *(N)* | — | Lose 10 Willpower and 10 Artistry; no shrine boosts this turn; next turn's event forced Negative |
| Pestilence *(N)* | — | All shrines -2 primary resource production/turn (clears if shrine boosted); all shrines in Village regions lose a level |
| Death *(N)* | — | 20% chance to permanently remove a shrine from the game |
| A New Beginning *(P)* | If there is an active Traitor, remove it from the game | — |
| Major Repairs | Gain 10 Artistry and +1/turn primary resource to a random shrine | Shrines in Islander regions can't be boosted this turn |
| Poor Harvest *(N)* | — | Lose 20 Lumber, 15 Stone, and 15 Willpower |
| Hidden Glade | Shrines in Forest regions gain +1 Artistry/turn | Lose 10% of current Willpower |
| Magic Beans | 50% chance to change a shrine's primary resource | 40% chance to lose 50% of your lowest resource (10% chance nothing happens) |
| Storms | Shrines in Islander regions +10 primary resource this turn; 20% chance shrines in Holy Centers gain a level | Shrines in Nature regions can't be boosted and don't produce primary resource this turn |
| Blessings *(P)* | Shrines in Holy Centers gain a level; gain 10% of each required Work resource total | — |
| Misfortune *(N)* | — | Non-Resource and Multi-Resource shrines don't activate and can't be boosted this turn |
| A Dark Secret *(N)* | — | Unlocks The Ritual event |
| The Ritual *(N)* | — | Unlocks Void Calling event |
| Void Calling *(N)* | — | A random shrine is replaced with The Abyss |
