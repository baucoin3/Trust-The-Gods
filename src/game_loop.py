from __future__ import annotations
import os
from src.constants import ResourceType, Flag
from src.game_state import GameState
from src.board import Board
from src.maps import MAP_ALPHA
from src.loaders import load_shrine_definitions, load_event_definitions
from src.shrines.registry import create_shrine_instance
from src.events_system import EventPool, EventDecisionManager

# Win condition targets (small enough to finish in ~10 turns for testing)
WIN_CONDITION = {
    ResourceType.LUMBER: 50,
    ResourceType.STONE: 30,
    ResourceType.WILLPOWER: 40,
    ResourceType.ARTISTRY: 20,
}

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")


def display_state(game_state: GameState, board: Board) -> None:
    print("\n" + "=" * 50)
    print(f"  TURN {game_state.turn_number}")
    print("=" * 50)

    print("\nRESOURCES:")
    for resource, amount in game_state.resources.items():
        target = WIN_CONDITION.get(resource, "?")
        bar_len = min(20, amount // 5)
        bar = "█" * bar_len
        print(f"  {resource.value:<12} {amount:>4}  / {target}  [{bar}]")

    print("\nSHRINES:")
    all_shrines = board.get_all_shrines()
    if not all_shrines:
        print("  (no shrines on the board)")
    for i, shrine in enumerate(all_shrines, 1):
        region = board.get_shrine_region(shrine)
        region_label = region.type.value if region else "?"
        traitor = " [TRAITOR]" if shrine.is_traitor else ""
        production = shrine.production_summary(game_state)
        print(f"  [{i}] {shrine.definition.name:<30} ({region_label:<12}) Lvl {shrine.current_level}  → {production}{traitor}")

    active_flags = game_state.turn_flags | game_state.persistent_flags
    if active_flags:
        print(f"\nFLAGS: {', '.join(sorted(active_flags))}")
    else:
        print("\nFLAGS: (none)")

    boosts = game_state.boosts_remaining
    print(f"\nBOOSTS REMAINING THIS TURN: {boosts}")
    print()


def phase2_shrines(game_state: GameState, board: Board) -> None:
    print("\n--- PHASE 2: SHRINES ---")
    all_shrines = board.get_all_shrines()

    # --- Step 1: Player boosts ---
    if game_state.has_flag(Flag.BLOCK_ALL_BOOSTS):
        print("  No boosts allowed this turn (War event).")
    else:
        while game_state.boosts_remaining > 0:
            print(f"\nBoosts remaining: {game_state.boosts_remaining}")
            print("Choose a shrine to boost (or 0 to skip):\n")
            for i, shrine in enumerate(all_shrines, 1):
                region = board.get_shrine_region(shrine)
                region_label = region.type.value if region else "?"
                blocked = _is_boost_blocked(shrine, game_state, board)
                block_note = "  [BLOCKED]" if blocked else ""
                print(f"  [{i}] {shrine.definition.name}  (Lvl {shrine.current_level} in {region_label}){block_note}")
            print("  [0] Skip remaining boosts")

            choice = _prompt_int(0, len(all_shrines))
            if choice == 0:
                break

            target_shrine = all_shrines[choice - 1]
            if _is_boost_blocked(target_shrine, game_state, board):
                print(f"  {target_shrine.definition.name} cannot be boosted this turn.")
                continue

            target_shrine.on_boost(game_state)
            game_state.set_flag(Flag.SHRINE_BOOSTED_THIS_TURN, "TURN")
            game_state.boosts_remaining -= 1
            print(f"  {target_shrine.definition.name} boosted to level {target_shrine.current_level}.")

            # Notify other shrines
            for other in all_shrines:
                if other is not target_shrine:
                    other.on_other_shrine_boosted(target_shrine, game_state)

    # --- Step 2: Auto-boosts ---
    for shrine in all_shrines:
        shrine.on_auto_boost_if_applicable(game_state)

    # --- Step 3: Calculate production (do NOT accumulate yet) ---
    production_map: dict = {}  # shrine → dict[ResourceType, int]

    if game_state.has_flag(Flag.PRODUCTION_ZEROED):
        print("\n  [Famine] No production this turn.")
        for shrine in all_shrines:
            production_map[id(shrine)] = {}
    else:
        for shrine in all_shrines:
            production_map[id(shrine)] = shrine.get_production(game_state)

    # --- Step 4: Cross-shrine effects (placeholder for Garden, Voyager etc.) ---
    # (none needed for sample shrines)

    # --- Step 5: Accumulate all production ---
    print("\nPRODUCTION THIS TURN:")
    totals: dict[ResourceType, int] = {r: 0 for r in ResourceType}
    for shrine in all_shrines:
        prod = production_map[id(shrine)]
        if prod:
            summary = ", ".join(f"+{v} {r.value}" for r, v in prod.items())
            print(f"  {shrine.definition.name}: {summary}")
        for resource, amount in prod.items():
            totals[resource] += amount

    for resource, amount in totals.items():
        if amount > 0:
            game_state.add_resource(resource, amount)

    # Apply lumber carryover from previous turn
    carried = game_state.apply_lumber_carryover()
    if carried:
        print(f"  [Winter Festival carryover] +{carried} LUMBER")

    # If Winter Festival active this turn, record 50% of Lumber produced
    if game_state.has_flag(Flag.LUMBER_CARRYOVER):
        lumber_produced = totals.get(ResourceType.LUMBER, 0)
        game_state.lumber_carryover = lumber_produced // 2

    # --- Step 6: on_turn_end for all shrines ---
    print()
    for shrine in all_shrines:
        shrine.on_turn_end(game_state)

    # --- Step 7: Reset per-turn shrine state ---
    for shrine in all_shrines:
        shrine.reset_turn_state()


def _is_boost_blocked(shrine, game_state: GameState, board: Board) -> bool:
    if game_state.has_flag(Flag.BLOCK_ALL_BOOSTS):
        return True
    region = board.get_shrine_region(shrine)
    if region:
        flag_name = f"BLOCK_BOOST_REGION_{region.type.value}"
        if game_state.has_flag(flag_name):
            return True
    return False


def check_win(game_state: GameState) -> bool:
    for resource, target in WIN_CONDITION.items():
        if game_state.get_resource(resource) < target:
            return False
    return True


def _prompt_int(min_val: int, max_val: int) -> int:
    while True:
        try:
            raw = input(f"Enter {min_val}-{max_val}: ").strip()
            val = int(raw)
            if min_val <= val <= max_val:
                return val
        except (ValueError, EOFError):
            pass
        print(f"  Please enter a number between {min_val} and {max_val}.")

# Note Do not check game end every turn. since there is a traitor mechanic that can screw u over late game.  Make the game end check at the end of the very last turn.
def run_game() -> None:
    print("\n=== GABE'S BOARD GAME — CONSOLE PROTOTYPE ===\n")

    # --- Load data ---
    shrine_defs = load_shrine_definitions(
        os.path.join(DATA_DIR, "shrines.csv"),
        os.path.join(DATA_DIR, "shrine_levels.csv"),
    )
    event_defs = load_event_definitions(os.path.join(DATA_DIR, "events.csv"))

    # --- Build board ---
    board = Board.load(MAP_ALPHA)

    # --- Place starting shrines ---
    placements = [
        ("shrine_to_the_forest", "forest_1"),
        ("community_shrine",     "village_1"),
        ("guild_shrine",         "holy_center_1"),
        ("shrine_to_the_sands",  "harbour_1"),
        ("shrine_of_vengeance",  "village_1"),
    ]
    for shrine_id, region_id in placements:
        defn = shrine_defs[shrine_id]
        shrine = create_shrine_instance(defn, start_level=1)
        placed = board.place_shrine(shrine, region_id)
        if not placed:
            print(f"[WARNING] Could not place {shrine_id} in {region_id}")

    # --- Init game state ---
    game_state = GameState(boosts_per_turn=1)
    game_state._board = board  # shrine subclasses use this for region lookups

    # --- Event system ---
    event_pool = EventPool(event_defs)
    event_manager = EventDecisionManager()

    won = False
    while not won:
        # Turn start
        if game_state.turn_number > 1:
            game_state.start_new_turn()

        for shrine in board.get_all_shrines():
            shrine.on_turn_start(game_state)

        display_state(game_state, board)

        # Phase 1: Event
        if not game_state.has_flag(Flag.SKIP_EVENT_CHOICE_NEXT_TURN):
            event_manager.run_phase1(event_pool, game_state, board)
        else:
            game_state.clear_flag(Flag.SKIP_EVENT_CHOICE_NEXT_TURN)
            print("\n--- PHASE 1: EVENT SKIPPED (New Arrivals effect) ---")

        # Phase 2: Shrines
        game_state.boosts_remaining = game_state.boosts_per_turn
        if game_state.has_flag(Flag.EXTRA_BOOST_AVAILABLE):
            game_state.boosts_remaining += 1
            game_state.clear_flag(Flag.EXTRA_BOOST_AVAILABLE)

        phase2_shrines(game_state, board)

        # Win check
        if check_win(game_state):
            print("\n" + "=" * 50)
            print("  YOU WIN — The Work is complete!")
            print("=" * 50)
            display_state(game_state, board)
            won = True
            break

        # End of turn cleanup
        game_state.clear_turn_flags()
        print(f"\n  [End of Turn {game_state.turn_number}]")
        input("  Press Enter to continue to the next turn...")
