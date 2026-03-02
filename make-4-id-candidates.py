#!/usr/bin/env python3
"""
Extract all Phase 4 candidate IDs across models → 4-characters/id_candidates.json

Output structure:
{
  "by_id": {
    "<id>": {
      "displayNames": ["...", ...],           // unique display names using this id
      "appearances": [                        // every occurrence
        { "model", "slot_id", "rank", "displayName", "origin" }
      ]
    }
  },
  "conflicts": {                             // same id, different displayName
    "<id>": [ ... appearances ... ]
  },
  "aliases": {                               // same character, different ids
    "<normalized_name>": {
      "displayName": "...",                  // canonical display name
      "ids": ["id_a", "id_b", ...],
      "appearances": [ ... ]
    }
  }
}

Use id_candidates.json to build 4-characters/id_map.json (raw_id → canonical_id).
"""
import json
from collections import defaultdict

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]


def normalize_name(name):
    return name.lower().strip().removeprefix("the ").strip()


by_id = defaultdict(lambda: {"displayNames": [], "appearances": []})
by_name = defaultdict(lambda: {"displayName": None, "ids": [], "appearances": []})

for m in MODELS:
    with open(f"4-characters/{m}.json") as f:
        data = json.load(f)
    for slot in data["slots"]:
        for c in slot["candidates"]:
            entry = {
                "model": m,
                "slot_id": slot["slot_id"],
                "rank": c["rank"],
                "displayName": c["displayName"],
                "origin": c.get("origin", ""),
            }
            rec = by_id[c["id"]]
            if c["displayName"] not in rec["displayNames"]:
                rec["displayNames"].append(c["displayName"])
            rec["appearances"].append(entry)

            key = normalize_name(c["displayName"])
            alias = by_name[key]
            if alias["displayName"] is None:
                alias["displayName"] = c["displayName"]
            if c["id"] not in alias["ids"]:
                alias["ids"].append(c["id"])
            alias["appearances"].append({**entry, "id": c["id"]})

conflicts = {
    cid: rec
    for cid, rec in by_id.items()
    if len(rec["displayNames"]) > 1
}

aliases = {
    name: rec
    for name, rec in by_name.items()
    if len(rec["ids"]) > 1
}

out = {
    "by_id": dict(sorted(by_id.items())),
    "conflicts": dict(sorted(conflicts.items())),
    "aliases": dict(sorted(aliases.items())),
}

path = "4-characters/id_candidates.json"
with open(path, "w") as f:
    json.dump(out, f, indent=2)

print(f"Written → {path}")
print(f"  {len(by_id)} unique ids")
print(f"  {len(conflicts)} conflicts (same id, different displayName)")
print(f"  {len(aliases)} aliases (same character, different ids)")
