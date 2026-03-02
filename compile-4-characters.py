#!/usr/bin/env python3
"""
Phase 4 compilation: model character proposals → compiled pools + auto-locked + Phase 5 input.

Inputs:
  4-characters/{claude,gpt,grok,deepseek,gemini}.json
  4-characters/id_map.json       — raw_id → canonical_id normalization
  4-characters/input.json        — slot definitions (label, behavior, example)

Outputs:
  4-characters/compiled.json     — per-slot candidate pools with blind VOICE attribution
  4-characters/auto_locked.json  — characters locked by 3+ model consensus
  4-characters/_provenance.json  — full model attribution (never shared with models)
  5-elect/input.json             — contested slots only, blind ids, no provenance
"""

import json
import os
import random
from collections import defaultdict

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]
CHARS_DIR = "4-characters"
ELECT_DIR = "5-elect"
AUTO_LOCK_THRESHOLD = 3

random.seed(42)


def load_id_map():
    with open(f"{CHARS_DIR}/id_map.json") as f:
        return json.load(f)


def normalize_id(raw_id, id_map):
    return id_map.get(raw_id, raw_id)


def canonical_display_name(appearances):
    """Pick the most common displayName; prefer ones starting with 'The '."""
    from collections import Counter
    counts = Counter(a["displayName"] for a in appearances)
    # prefer longer/titled names on tie
    return sorted(counts.keys(), key=lambda n: (-counts[n], -len(n)))[0]


def main():
    os.makedirs(ELECT_DIR, exist_ok=True)

    id_map = load_id_map()

    # Load slot definitions
    with open(f"{CHARS_DIR}/input.json") as f:
        slot_defs = {s["slot_id"]: s for s in json.load(f)["slots"]}

    # Assign blind VOICE ids — shuffle so order is not alphabetical
    model_order = MODELS[:]
    random.shuffle(model_order)
    voice_map = {m: f"VOICE-{chr(65+i)}" for i, m in enumerate(model_order)}

    # Load all model files, normalize ids
    # Structure: slot_id -> canonical_id -> list of {model, rank, displayName, origin, sample, rationale, description}
    slot_candidates = defaultdict(lambda: defaultdict(list))

    for model in MODELS:
        with open(f"{CHARS_DIR}/{model}.json") as f:
            data = json.load(f)
        for slot in data["slots"]:
            sid = slot["slot_id"]
            for c in slot["candidates"]:
                cid = normalize_id(c["id"], id_map)
                slot_candidates[sid][cid].append({
                    "model": model,
                    "voice": voice_map[model],
                    "rank": c["rank"],
                    "raw_id": c["id"],
                    "displayName": c["displayName"],
                    "origin": c.get("origin", ""),
                    "tradition": c.get("tradition", ""),
                    "description": c.get("description", ""),
                    "sample": c.get("sample", ""),
                    "rationale": c.get("rationale", ""),
                })

    # Build per-slot compiled pools
    compiled_slots = []
    auto_locked = []
    provenance_slots = []

    for sid in sorted(slot_candidates.keys()):
        slot_def = slot_defs[sid]
        candidates_by_id = slot_candidates[sid]

        pool = []
        locked_candidate = None

        for cid, appearances in candidates_by_id.items():
            model_count = len({a["model"] for a in appearances})
            display_name = canonical_display_name(appearances)
            best_rank = min(a["rank"] for a in appearances)

            entry = {
                "id": cid,
                "displayName": display_name,
                "model_count": model_count,
                "best_rank": best_rank,
                "appearances": appearances,
            }
            pool.append(entry)

            if model_count >= AUTO_LOCK_THRESHOLD:
                if locked_candidate is None or model_count > locked_candidate["model_count"]:
                    locked_candidate = entry

        # Sort pool: by model_count desc, then best_rank asc
        pool.sort(key=lambda e: (-e["model_count"], e["best_rank"]))

        # Pick representative sample+description: prefer highest-ranked appearance
        def best_appearance(appearances):
            return sorted(appearances, key=lambda a: a["rank"])[0]

        # Blind pool for compiled.json (voice ids, no model names)
        blind_pool = []
        for e in pool:
            rep = best_appearance(e["appearances"])
            blind_pool.append({
                "id": e["id"],
                "displayName": e["displayName"],
                "origin": rep["origin"],
                "tradition": rep["tradition"],
                "description": rep["description"],
                "sample": rep["sample"],
                "proposers": sorted({a["voice"] for a in e["appearances"]}),
                "model_count": e["model_count"],
                "best_rank": e["best_rank"],
            })

        compiled_slots.append({
            "slot_id": sid,
            "label": slot_def["label"],
            "behavior": slot_def["behavior"],
            "auto_locked": locked_candidate["id"] if locked_candidate else None,
            "candidates": blind_pool,
        })

        # Provenance (full model attribution)
        prov_pool = []
        for e in pool:
            rep = best_appearance(e["appearances"])
            prov_pool.append({
                "id": e["id"],
                "displayName": e["displayName"],
                "origin": rep["origin"],
                "model_count": e["model_count"],
                "proposers": [
                    {"model": a["model"], "voice": a["voice"], "rank": a["rank"], "raw_id": a["raw_id"]}
                    for a in sorted(e["appearances"], key=lambda a: a["rank"])
                ],
            })

        provenance_slots.append({
            "slot_id": sid,
            "label": slot_def["label"],
            "auto_locked": locked_candidate["id"] if locked_candidate else None,
            "candidates": prov_pool,
        })

        if locked_candidate:
            rep = best_appearance(locked_candidate["appearances"])
            auto_locked.append({
                "slot_id": sid,
                "label": slot_def["label"],
                "id": locked_candidate["id"],
                "displayName": locked_candidate["displayName"],
                "origin": rep["origin"],
                "tradition": rep["tradition"],
                "description": rep["description"],
                "sample": rep["sample"],
                "model_count": locked_candidate["model_count"],
                "proposers": [
                    {"model": a["model"], "voice": a["voice"], "rank": a["rank"]}
                    for a in sorted(locked_candidate["appearances"], key=lambda a: a["rank"])
                ],
            })

    # --- Write compiled.json ---
    compiled_out = {
        "auto_lock_threshold": AUTO_LOCK_THRESHOLD,
        "slot_count": len(compiled_slots),
        "auto_locked_count": len(auto_locked),
        "contested_count": len(compiled_slots) - len(auto_locked),
        "slots": compiled_slots,
    }
    with open(f"{CHARS_DIR}/compiled.json", "w") as f:
        json.dump(compiled_out, f, indent=2)
    print(f"Written → {CHARS_DIR}/compiled.json")

    # --- Write auto_locked.json ---
    auto_locked_out = {
        "threshold": AUTO_LOCK_THRESHOLD,
        "count": len(auto_locked),
        "locked": auto_locked,
    }
    with open(f"{CHARS_DIR}/auto_locked.json", "w") as f:
        json.dump(auto_locked_out, f, indent=2)
    print(f"Written → {CHARS_DIR}/auto_locked.json")

    # --- Write _provenance.json ---
    prov_out = {
        "voice_map": {v: m for m, v in voice_map.items()},  # VOICE-X -> model
        "id_map_applied": id_map,
        "slots": provenance_slots,
    }
    with open(f"{CHARS_DIR}/_provenance.json", "w") as f:
        json.dump(prov_out, f, indent=2)
    print(f"Written → {CHARS_DIR}/_provenance.json")

    # --- Write 5-elect/input.json (contested slots only, blind) ---
    locked_ids = {e["slot_id"]: e["id"] for e in auto_locked}
    locked_chars = {e["id"]: e for e in auto_locked}

    contested = []
    for s in compiled_slots:
        if s["auto_locked"] is None:
            # Strip model_count and best_rank from blind output
            blind_candidates = [
                {k: v for k, v in c.items() if k not in ("model_count", "best_rank", "proposers")}
                for c in s["candidates"]
            ]
            contested.append({
                "slot_id": s["slot_id"],
                "label": s["label"],
                "behavior": s["behavior"],
                "candidates": blind_candidates,
            })

    # Locked chars listed for roster context (name + slot only, no provenance)
    locked_summary = [
        {"slot_id": e["slot_id"], "label": e["label"], "id": e["id"], "displayName": e["displayName"]}
        for e in auto_locked
    ]

    elect_out = {
        "locked_for_reference": locked_summary,
        "contested_count": len(contested),
        "contested_slots": contested,
    }
    with open(f"{ELECT_DIR}/input.json", "w") as f:
        json.dump(elect_out, f, indent=2)
    print(f"Written → {ELECT_DIR}/input.json")

    # --- Summary ---
    print(f"\n=== SUMMARY ===")
    print(f"Slots: {len(compiled_slots)}")
    print(f"Auto-locked ({AUTO_LOCK_THRESHOLD}+ models): {len(auto_locked)}")
    print(f"Contested: {len(contested)}")
    print()
    for s in compiled_slots:
        lock = f"  LOCKED → {s['auto_locked']}" if s["auto_locked"] else "  contested"
        print(f"  {s['slot_id']}  {s['label']:<30s}{lock}")


if __name__ == "__main__":
    main()
