#!/usr/bin/env python3
"""Strip internal fields from 4-characters/input.json → prompt-input.json for model prompting."""

import json

with open("4-characters/input.json") as f:
    data = json.load(f)

clean_slots = [
    {
        "slot_id": s["slot_id"],
        "label": s["label"],
        "behavior": s["behavior"],
        "example": s["example"],
    }
    for s in data["slots"]
]

out = {"slot_count": len(clean_slots), "slots": clean_slots}

with open("4-characters/prompt-input.json", "w") as f:
    json.dump(out, f, indent=2)

print(f"Written {len(clean_slots)} slots → 4-characters/prompt-input.json")
