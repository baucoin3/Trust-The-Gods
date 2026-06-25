MAP_ALPHA = {
    "name": "Alpha Isle",
    "regions": [
        {"id": "village_1",    "type": "VILLAGE",     "max_sites": 2},
        {"id": "mountain_1",   "type": "MOUNTAIN",    "max_sites": 1},
        {"id": "forest_1",     "type": "FOREST",      "max_sites": 2},
        {"id": "harbour_1",    "type": "HARBOUR",     "max_sites": 1},
        {"id": "lake_1",       "type": "LAKE",        "max_sites": 1},
        {"id": "holy_center_1","type": "HOLY_CENTER", "max_sites": 1},
    ],
    "adjacency": [
        ("village_1",    "mountain_1"),
        ("village_1",    "forest_1"),
        ("village_1",    "harbour_1"),
        ("mountain_1",   "forest_1"),
        ("mountain_1",   "lake_1"),
        ("forest_1",     "lake_1"),
        ("harbour_1",    "holy_center_1"),
        ("lake_1",       "holy_center_1"),
    ],
}
