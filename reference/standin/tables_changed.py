"""The surgical route of flow.py as plain data, with both rule changes as rows. No code below the facets."""
# --- step 1: sequence and timers
SEQUENCE = [
    {"name": "entry", "ask": "operate"},
    {"name": "operate", "later": [[["person", "surgery"], "finished"]]},
    {"name": "finished", "ask": "admit"},
    {"name": "admit", "later": [[["plan", "table_reset"], "table_ready"], [["plan", "settle"], "fit"]]},
    {"name": "table_ready"},
    {"name": "fit", "ask": "package"},
    {"name": "package", "later": [[["person", "pack"], "handover"]]},
    {"name": "handover", "later": [[["person", "handover"], "exit"]]},
    {"name": "exit", "later": [[["plan", "bay_reset"], "bay_ready"], [["plan", "trip"], "returned"]]},
    {"name": "returned"},
    {"name": "bay_ready"},
    {"name": "due", "if": "runs", "unless": ["vehicle"], "drop": ["fit", "package"], "ask": "reoperate"},
    {"name": "reoperate", "if": "runs", "later": [[["person", "surgery"], "finished"]]},
]
# --- step 2: place holdings  [pool, mode, units]
PLACES = {
    "operate": [["table", "working", 1], ["team", "working", 1], ["bay", "reserved", 1]],
    "finished": [["table", "blocked", 1], ["team", "blocked", 1]],
    "admit": [["table", "turnaround", 1], ["team", "free", 0], ["bay", "working", 1]],
    "table_ready": [["table", "free", 0]],
    "fit": [["bay", "blocked", 1]],
    "package": [["vehicle", "reserved", 1], ["bay", "working", 1]],
    "exit": [["bay", "turnaround", 1], ["vehicle", "working", 1]],
    "returned": [["vehicle", "free", 0]],
    "bay_ready": [["bay", "free", 0]],
    "reoperate": [["table", "working", 1], ["team", "working", 1], ["bay", "reserved", 1]],
}
# --- step 3: staff and equipment draws, looked up from patient attributes (the standing-need table in embryo)
LEVELS = [   # first row whose attributes are all truthy
    {"when": ["vent"], "draws": {"n": ["plan", "nursing", 2], "cover": ["plan", "medical", 0],
                                 "packing": ["plan", "medical", 1], "n_pack": "n", "v": 1}},
    {"when": ["critical"], "draws": {"n": ["plan", "nursing", 1], "cover": 0, "packing": 0,
                                     "n_pack": ["max", "n", ["plan", "pack_points"]], "v": 0}},
    {"when": [], "draws": {"n": ["plan", "nursing", 0], "cover": 0, "packing": 0,
                           "n_pack": ["max", "n", ["plan", "pack_points"]], "v": 0}},
]
DERIVED = {
    "v_exit": ["if", ["plan", "brings_ventilator"], "v", 0],
    "v_back": ["if", ["plan", "brings_ventilator"], 0, "v"],
    "runs": ["plan", "care_runs"],
}
SUPPORT = {   # [pool, mode, units, only-if-this-quantity-is-non-zero]
    "operate": [["vent", "reserved", 1, "v"]],
    "finished": [["vent", "working", 1, "v"]],
    "admit": [["nurse", "working", "n"], ["doctor", "working", "cover", "cover"]],
    "package": [["nurse", "working", "n_pack"], ["doctor", "working", "packing", "packing"]],
    "handover": [["nurse", "working", "n"], ["doctor", "working", "cover", "cover"]],
    "exit": [["nurse", "free", 0], ["vent", "free", 0, "v_exit"], ["doctor", "free", 0, "v"]],
    "returned": [["vent", "free", 0, "v_back"]],
    "reoperate": [["vent", "reserved", 1, "v"], ["nurse", "free", 0], ["doctor", "free", 0, "v"]],
}
# --- step 4: bills, with the admission-policy variants
BILLS = [
    {"name": "operate", "amounts": {"table": 1, "team": 1, "bay": 1, "vent": "v"}},
    {"name": "admit", "by": ["plan", "admission"],
     "amounts": {"coverage": {"nurse": "n", "doctor": "cover"}, "*": {"nurse": "n_pack", "doctor": "packing"}}},
    {"name": "package", "amounts": {"vehicle": 1, "nurse": ["sub", "n_pack", "n"], "doctor": ["sub", "packing", "cover"]}},
    {"name": "reoperate", "if": "runs", "amounts": {"table": 1, "team": 1}},
]
# --- step 5: the onward record
ONWARD = {
    "critical": ["if", "runs", ["person", "critical"],
                 ["if", ["person", "critical"], ["sub", ["person", "critical"], ["plan", "settle"]], 0]],
    "ward": ["if", "runs", ["person", "ward"],
             ["if", ["person", "critical"], ["person", "ward"], ["sub", ["person", "ward"], ["plan", "settle"]]]],
    "repeat_after_care": ["if", "runs", ["person", "repeat"],
                          ["if", ["some", ["person", "repeat"]], ["sub", ["person", "repeat"], ["plan", "settle"]], None]],
    "class": ["if", ["person", "critical"], ["lit", "critical_care"], ["lit", "stretcher"]],
}
CLOCKS = [
    {"name": "care", "if": "runs", "start": ["admit"], "stop": ["reoperate", "exit"], "spend": ["critical", "ward"],
     "countdown": ["repeat_after_care"], "at": [[["person", "repeat"], "due"]]},
]
# --- assembly (the only code: joins the facets into one plain structure)
TABLES = {
    "levels": LEVELS, "derived": DERIVED, "bills": BILLS, "onward": ONWARD, "clocks": CLOCKS,
    "steps": [dict(s, edits=PLACES.get(s["name"], []) + SUPPORT.get(s["name"], [])) for s in SEQUENCE],
}
