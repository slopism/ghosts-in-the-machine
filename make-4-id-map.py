#!/usr/bin/env python3
"""
Generate initial 4-characters/id_map.json from id_candidates.json aliases.

For each alias group (same character, different ids):
  - Pick canonical id: prefer the one used by more models, then shorter
  - Map all others → canonical

The output is a flat dict: { "non_canonical_id": "canonical_id" }
Ids that are already canonical map to themselves (omitted from output).

Edit id_map.json manually after generation to override any choices.
Run compile-4-characters.py after id_map.json is finalized.
"""
import json
from collections import Counter

with open("4-characters/id_candidates.json") as f:
    data = json.load(f)

id_map = {}

for name, rec in data["aliases"].items():
    ids = rec["ids"]
    appearances = rec["appearances"]

    # Count how many models use each id
    usage = Counter(a["id"] for a in appearances)

    # Pick canonical: most used, then shortest, then alphabetical
    canonical = sorted(ids, key=lambda i: (-usage[i], len(i), i))[0]

    for raw_id in ids:
        if raw_id != canonical:
            id_map[raw_id] = canonical

out = dict(sorted(id_map.items()))

path = "4-characters/id_map.json"
with open(path, "w") as f:
    json.dump(out, f, indent=2)

print(f"Written → {path}")
for raw, canon in out.items():
    print(f"  {raw:<35s} → {canon}")
