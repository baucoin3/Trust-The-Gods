import csv
import json
from collections import defaultdict
from src.constants import ResourceType, ShrineCategory, RegionType, EffectOp, EffectTiming, EffectSource, EffectDuration, FilterType, ConditionType, ResourceMode
from src.definitions import EffectDescriptor, ShrineDefinition, ShrineLevelData, EventDefinition


def _parse_effect(raw: dict) -> EffectDescriptor:
    def _enum_or_none(cls, val):
        return cls(val) if val else None

    op = EffectOp(raw["op"])

    filter_val = raw.get("filter")
    filter_type = FilterType(filter_val) if filter_val else None

    condition_val = raw.get("condition_type")
    condition_type = ConditionType(condition_val) if condition_val else None

    mode_val = raw.get("mode", "FLAT")
    mode = ResourceMode(mode_val) if mode_val else ResourceMode.FLAT

    timing_val = raw.get("timing", "IMMEDIATE")
    timing = EffectTiming(timing_val)

    source_val = raw.get("source", "EVENT")
    source = EffectSource(source_val)

    duration_val = raw.get("duration", "THIS_TURN")
    duration = EffectDuration(duration_val)

    nested_effect = _parse_effect(raw["effect"]) if raw.get("effect") else None
    nested_else = _parse_effect(raw["else_effect"]) if raw.get("else_effect") else None

    # Handle percent amount stored as amount_percent in CSV for clarity
    amount = raw.get("amount")
    if amount is None:
        amount = raw.get("amount_percent")

    return EffectDescriptor(
        op=op,
        timing=timing,
        source=source,
        duration=duration,
        turns=raw.get("turns"),
        resource=raw.get("resource"),
        amount=int(amount) if amount is not None else None,
        mode=mode,
        carryover=raw.get("carryover", False),
        filter=filter_type,
        filter_value=raw.get("filter_value"),
        target=raw.get("target"),
        target_n=raw.get("target_n"),
        min_level=raw.get("min_level"),
        max_level=raw.get("max_level"),
        on_min_reached=raw.get("on_min_reached"),
        exclude_self=raw.get("exclude_self", False),
        scope=raw.get("scope"),
        exceptions=tuple(raw.get("exceptions", [])),
        flag=raw.get("flag"),
        flag_value=raw.get("flag_value"),
        flag_scope=raw.get("flag_scope"),
        flag_target=raw.get("flag_target"),
        flag_target_id=raw.get("flag_target_id"),
        condition_type=condition_type,
        chance=raw.get("chance"),
        threshold_resource=raw.get("threshold_resource"),
        threshold_amount=raw.get("threshold_amount"),
        count_filter=raw.get("count_filter"),
        count_value=raw.get("count_value"),
        count_comparator=raw.get("count_comparator"),
        effect=nested_effect,
        else_effect=nested_else,
        handler_id=raw.get("handler_id"),
        params=raw.get("params"),
        requires_player_input=raw.get("requires_player_input", False),
        condition=raw.get("condition"),
        stacks=raw.get("stacks", False),
        per_instance_of=raw.get("per_instance_of"),
        is_negative=raw.get("is_negative", False),
    )


def load_shrine_definitions(shrines_path: str, levels_path: str) -> dict[str, ShrineDefinition]:
    levels_by_shrine: dict[str, list[ShrineLevelData]] = defaultdict(list)

    with open(levels_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            production = {
                ResourceType.LUMBER.value: int(row.get("lumber", 0)),
                ResourceType.STONE.value: int(row.get("stone", 0)),
                ResourceType.WILLPOWER.value: int(row.get("willpower", 0)),
                ResourceType.ARTISTRY.value: int(row.get("artistry", 0)),
            }
            levels_by_shrine[row["shrine_id"]].append(
                ShrineLevelData(
                    level=int(row["level"]),
                    base_production=production,
                    flavour_text=row.get("flavour_text", ""),
                )
            )

    definitions: dict[str, ShrineDefinition] = {}

    with open(shrines_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            shrine_id = row["id"]
            valid_types = tuple(
                RegionType(t.strip()) for t in row["valid_region_types"].split("|") if t.strip()
            )
            sorted_levels = tuple(
                sorted(levels_by_shrine[shrine_id], key=lambda l: l.level)
            )
            definitions[shrine_id] = ShrineDefinition(
                id=shrine_id,
                name=row["name"],
                primary_resource=ResourceType(row["primary_resource"]),
                category=ShrineCategory(row["category"]),
                valid_region_types=valid_types,
                levels=sorted_levels,
            )

    return definitions


def load_event_definitions(events_path: str) -> dict[str, EventDefinition]:
    definitions: dict[str, EventDefinition] = {}

    with open(events_path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            raw_effects = row.get("effects", "[]").strip()
            effect_list = json.loads(raw_effects) if raw_effects else []
            effects = tuple(_parse_effect(e) for e in effect_list)

            raw_conditions = row.get("unlock_conditions", "").strip()
            unlock_conditions = tuple(c.strip() for c in raw_conditions.split("|") if c.strip())

            definitions[row["id"]] = EventDefinition(
                id=row["id"],
                name=row["name"],
                flavour_text=row["flavour_text"],
                is_positive=row["is_positive"].strip().lower() == "true",
                is_negative=row["is_negative"].strip().lower() == "true",
                base_weight=int(row.get("base_weight", 5)),
                unlock_conditions=unlock_conditions,
                effects=effects,
            )

    return definitions
