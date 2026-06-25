# Shrine System

## ShrineBase — Overridable Methods
```python
get_production(game_state)          # → dict resource:amount
on_boost(game_state)                # default: increment level, call on_level_reached
on_level_reached(level, game_state) # default: nothing
on_turn_start(game_state)           # default: nothing
on_turn_end(game_state)             # default: nothing
on_other_shrine_boosted(shrine, game_state)  # default: nothing
on_auto_boost_if_applicable(game_state)      # default: nothing (Woodcutter overrides)
```

## Complexity Tiers
- **Simple** (Sands, Guild, Community): override 1–2 methods, tweak `get_production` with a condition check
- **Complex** (Vengeance, Chaos, Depths, Voyager, Abyss): multiple method overrides, internal state, bespoke handler functions

## Phase 2 Resolution Order
Critical rule: **calculate before accumulate.**

1. Player boosts apply → `on_boost()` fires, levels increase
2. Auto-boosts resolve (e.g. Woodcutter self-boost)
3. **Calculate** production for all shrines — do not accumulate yet
4. Cross-shrine effects resolve (Garden, Voyager read other shrines' output)
5. **Accumulate** all production into `game_state.resources`
6. `on_turn_end()` fires for all shrines (Vengeance downgrade, Depths lvl 5, etc.)
7. Win condition checked against The Work
8. Cleanup: clear `was_boosted_this_turn`, clear turn flags, tick down N_TURNS durations

## Traitor Mechanic
One shrine can have `is_traitor = True` and work against the player.
Set via `on_min_reached: BECOME_TRAITOR` on a MODIFY_SHRINE_LEVEL descriptor, or triggered by events.
Shrine of Vengeance is the primary source. The Abyss and Chaos Shrine also interact with the traitor system.
If a new shrine hits BECOME_TRAITOR and the existing Traitor is also a Vengeance shrine, both become active Traitors.

---

## Shrine Categories
`Lumber | Stone | Willpower | Artistry | Non-Resource | Multi-Resource`

---

## Lumber Shrines

### Shrine to the Forest
- Lvl 1: +3 Lumber/turn | +2(2) | +4(3) | +8(4) | +20(5)
- Lvl 3: +2 Willpower/turn if adjacent to an Artistry shrine
- Lvl 4: 50% chance each turn to gain Willpower = 20% of current total (min 1)

### Shrine of the Woodcutter
- Lvl 1: +25 Lumber/turn | 23(2) | 18(3) | 12(4) | 10(5) | 8(6) | 5(7) *(decreases)*
- Lvl 1: auto-boosts itself every turn (does not replace a player boost)

### Shrine of Twilight
- Lvl 1: +3 Lumber/turn | +5(2) | +7(3) | +10(4) | +15(5)
- Lvl 2: +2 Lumber/turn if a Nature region shrine was boosted this turn
- Lvl 3: Village regions also count as Forest regions

### Shrine to the Little Beasts
- Lvl 1: +1 Lumber/turn | +2(2) | +3(3) | +6(4)
- Lvl 5: each time you gain Lumber in any way, gain 25% more (rounded up)

---

## Stone Shrines

### Shrine to the Mountain King
- Lvl 1: +10 Stone/every other turn | +15(2) | +20(3) | +30(4)
- Lvl 3: add 10% of total stone production to Stone every turn
- Lvl 4: 75% chance to grant primary resource yield on turns it otherwise wouldn't

### Shrine to the Depths
- Lvl 1: +3 Stone/turn | +8(3) | +12(5)
- Lvl 2: if Stone is the most produced primary resource, may downgrade this shrine to upgrade 2 adjacent shrines (randomly chosen)
- Lvl 5: if more than one shrine was boosted this turn, downgrade this shrine and boost all other shrines by one level

### Volcano Shrine
- Lvl 1: +1 Stone/turn | +5(3) | +20(5)
- Lvl 2: +1 Stone/turn each turn if in a Mountain region (stacks)
- Lvl 4: erupts — all non-Stone shrines in Mountain regions lose a level but gain +8 Stone/turn

### Shrine to the Sands
- Lvl 1: +2 Stone/turn
- Lvl 2: +1 Stone/turn more per shrine in a Harbour region
- Lvl 3: +2 Stone/turn more per shrine in a Harbour region
- Lvl 4: all shrines in Harbour regions also produce +2 Artistry/turn

---

## Willpower Shrines

### Shrine to the Founding Ancestors
- Lvl 1: +3 Willpower/turn if in a Village region | +8(2) | +20(4)
- Lvl 3: +3 to primary resource production of adjacent Stone and Lumber shrines
- Lvl 4: +10 to primary resource production of adjacent Stone and Lumber shrines

### Shrine of Vengeance
- Lvl 1: +6 Willpower/turn | +12(2) | +16(3) | +20(4) | +25(5)
- Lvl 1: if not boosted this turn, downgrades. If it hits lvl 0, becomes the Traitor
- Lvl 6: can no longer be downgraded

### Community Shrine
- Lvl 1: +2 Willpower/turn if in a Village region | +3(2) | +4(3) | +5(4) | +10(5)
- Lvl 2: 15% chance to ignore Negative event effects this turn
- Lvl 4: 15% chance each turn for a Positive event to be added as an extra option

### Shrine of the Warrior
- Lvl 1: +1 Willpower/turn | +3(3) | +5(4)
- Lvl 2: reduces likelihood of adjacent shrines becoming the Traitor by 15%
- Lvl 5: 25% chance to ignore all negative effects of the Traitor this turn

---

## Artistry Shrines

### Guild Shrine
- Lvl 1: +3 Artistry/turn if in a Village region | +8(3)
- Lvl 2: +6 Artistry/turn if in a Nature region
- Lvl 4: +15 Artistry/turn if in a Holy Center, or +12 if adjacent to one

### Shrine to the Artist
- Lvl 1: +1 Artistry/turn | +2(2) | +4(3) | +6(4)
- Lvl 3: if Artistry is increased by an Event this turn, remove that event's negative effect

### Shrine of the Genius
- Lvl 1: +3 Artistry/turn | +5(2) | +7(3) | +9(4) | +15(5)
- Lvl 1: if you boost this shrine, you get one fewer shrine boost next turn

### Garden Shrine
- Lvl 1: +1 Artistry/turn | +2(2) | +3(3) | +4(4) | +5(5) | +9(6)
- Lvl 3: gain additional Artistry each turn = 20% of Willpower produced
- Lvl 6: gain additional Artistry each turn = 75% of Willpower produced

---

## Non-Resource Shrines

### Chaos Shrine
- Lvl 1: two shrines swap locations each turn
- Lvl 2: all shrines swap
- Lvl 3: you choose 2 that don't swap
- Lvl 4: you choose 3 that don't swap
- Lvl 5: you set all shrine locations; increased chance Chaos Shrine becomes the Traitor
- Lvl 6: once per game change a shrine's primary resource

### The Oracle
- Lvl 1: does nothing
- Lvl 2: instead of boosting a shrine, may see next turn's event options before choosing this turn's event
- Lvl 5: see next turn's events and select one or both to happen this turn in addition to or in place of normal events

### Forgotten Shrine
- Lvl 1: +1/turn to primary resource production of all adjacent shrines if none of them were boosted that turn
- Lvl 2: on turn 10, choose (a) select which shrine becomes the Traitor, or (b) replace one shrine with a random other shrine at lvl 1

### The Abyss
- Lvl 1: increases likelihood of Negative events by 5%
- Lvl 2: +15% negative event likelihood; +8% chance The Abyss becomes Traitor for every Negative event selected
- Lvl 3: +50% negative event likelihood
- Lvl 4: Negative event always available; if The Abyss is the Traitor and no shrine is above lvl 3, you win
- **Cannot be drafted** — added only by Void Calling event

### Sorcerer's Shrine
- Lvl 1: does nothing
- Lvl 2 (Parlour Tricks): temporarily +1 to one shrine's primary resource for 2 turns
- Lvl 3 (Grand Illusions): every other turn, temporarily change one region's type (reverts end of turn)
- Lvl 4 (Pick a Card): every third turn, redraw the random events
- Lvl 5 (Conjuration): each turn, +10 of whichever primary resource you produce least
- Lvl 6 (True Magic): if you lose, reverse time by 5 turns

---

## Multi-Resource Shrines

### Shrine to the Lady of Justice
- Lvl 1: +8 Lumber/turn
- Lvl 2: +6 Stone/turn; converts 4 Lumber into Stone each turn
- Lvl 3: +4 Willpower/turn; converts 6 Stone into Willpower each turn
- Lvl 4: +2 Artistry/turn; converts 8 Willpower into Artistry each turn

### Shrine to the Voyager
- Lvl 1: +8 Lumber if in Forest / +6 Stone if in Mountain / +4 Willpower if in Village / +2 Artistry if in Lake or Harbour
- Lvl 1: two additional shrine placement spots appear on island (once per Voyager drafted, max 6 extra spots total); moves to a random unfilled site each turn
- Lvl 3: can move to occupied sites and share them
- Lvl 5: if sharing a site with a non-Voyager shrine, acts as a duplicate of that shrine for that turn

### Shrine of the Pilgrim
- Lvl 1: +1 each of Lumber/Stone/Willpower/Artistry if in an Islander region
- Lvl 2: +2 each | Lvl 3: +3 each | Lvl 4: +4 each | Lvl 5: +5 each
- Lvl 3: +1/turn more if in a Holy Center
- Lvl 5: all regions adjacent to this shrine also count as Holy Center regions
