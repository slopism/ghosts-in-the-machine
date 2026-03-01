#!/usr/bin/env python3
"""
Phase 3 compilation: model resolutions → final 13 posture slots → Phase 4 input.

Inputs:  3-resolve/{claude,gpt,grok,deepseek,gemini}.json
         1-postures/_provenance.json
         2-clustering/consensus_clusters.json
Outputs: 3-resolve/postures.json
         4-characters/input.json
"""

import json
import os
from collections import defaultdict
from itertools import combinations

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]
RESOLVE_DIR = "3-resolve"
PROVENANCE_PATH = "1-postures/_provenance.json"
CONSENSUS_PATH = "2-clustering/consensus_clusters.json"
OUTPUT_DIR_4 = "4-characters"
THRESHOLD = 3  # min models that must co-assign a pair for consensus


def find(parent, x):
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


def union(parent, x, y):
    rx, ry = find(parent, x), find(parent, y)
    if rx != ry:
        parent[rx] = ry


def connected_components(nodes, edges):
    parent = {n: n for n in nodes}
    for a, b in edges:
        union(parent, a, b)
    groups = defaultdict(list)
    for n in nodes:
        groups[find(parent, n)].append(n)
    return list(groups.values())


def main():
    os.makedirs(OUTPUT_DIR_4, exist_ok=True)

    # Load provenance
    with open(PROVENANCE_PATH) as f:
        provenance = json.load(f)
    posture_map = provenance["posture_map"]  # POSTURE-NNN -> "model-NN"
    all_postures = sorted(posture_map.keys())

    # Load Phase 2 consensus clusters for provenance chain
    with open(CONSENSUS_PATH) as f:
        consensus_data = json.load(f)

    # Build map: POSTURE-ID -> which phase-2 cluster it came from
    posture_to_p2_cluster = {}
    for i, cc in enumerate(consensus_data["consensus_clusters"]):
        cid = f"CLUSTER-{i+1:02d}"
        for p in cc["postures"]:
            posture_to_p2_cluster[p] = cid
    for d in consensus_data["disputed_singletons"]:
        posture_to_p2_cluster[d["posture"]] = "SINGLETON"

    # Load all model resolutions
    model_data = {}
    for model in MODELS:
        path = os.path.join(RESOLVE_DIR, f"{model}.json")
        with open(path) as f:
            model_data[model] = json.load(f)
        print(f"Loaded {model}: {len(model_data[model]['postures'])} postures")

    # Build co-occurrence from each model's final absorbs lists
    co = defaultdict(lambda: defaultdict(int))
    pair_models = defaultdict(list)
    posture_to_model_posture = {model: {} for model in MODELS}  # posture_id -> posture dict

    for model in MODELS:
        for p in model_data[model]["postures"]:
            absorbs = p["absorbs"]
            for pid in absorbs:
                posture_to_model_posture[model][pid] = p
            for a, b in combinations(sorted(absorbs), 2):
                co[a][b] += 1
                co[b][a] += 1
                key = (min(a, b), max(a, b))
                pair_models[key].append(model)

    # Find consensus slots via connected components at threshold >= 3
    edges_thresh = [
        (a, b)
        for a in all_postures
        for b in all_postures
        if a < b and co[a][b] >= THRESHOLD
    ]
    print(f"\nPairs with co-occurrence >= {THRESHOLD}: {len(edges_thresh)}")

    components = connected_components(all_postures, edges_thresh)
    singletons = sorted([c[0] for c in components if len(c) == 1])
    slots = sorted([sorted(c) for c in components if len(c) > 1], key=lambda c: c[0])
    print(f"Consensus slots: {len(slots)}")
    print(f"Unplaced singletons: {len(singletons)}")

    # --- Build final posture slots ---
    final_postures = []
    slot_counter = 1

    for slot_postures in slots:
        # For each model, find the posture with highest coverage of this slot
        model_definitions = []
        seen = set()
        for model in MODELS:
            best = None
            best_overlap = 0
            for pid in slot_postures:
                if pid not in posture_to_model_posture[model]:
                    continue
                p = posture_to_model_posture[model][pid]
                lbl = p["label"]
                if lbl in seen:
                    continue
                overlap = len(set(p["absorbs"]) & set(slot_postures))
                if overlap > best_overlap:
                    best_overlap = overlap
                    best = (model, p, lbl)
            if best:
                model, p, lbl = best
                seen.add(lbl)
                model_definitions.append({
                    "model": model,
                    "label": lbl,
                    "behavior": p["behavior"],
                    "example": p["example"],
                    "absorbs": p["absorbs"],
                    "overlap": best_overlap,
                    "coverage": round(best_overlap / len(slot_postures), 2),
                })

        model_definitions.sort(key=lambda d: -d["overlap"])
        primary = model_definitions[0] if model_definitions else None

        # Agreement strength: mean pairwise co-occurrence
        pairs = list(combinations(slot_postures, 2))
        avg_score = sum(co[a][b] for a, b in pairs) / len(pairs) if pairs else 0

        # Phase 1 provenance
        phase1_origins = {p: posture_map[p].rsplit("-", 1)[0] for p in slot_postures}

        # Phase 2 provenance
        phase2_clusters = sorted(set(posture_to_p2_cluster.get(p, "?") for p in slot_postures))

        # Which models have a definition touching this slot
        contributing_models = sorted(set(d["model"] for d in model_definitions))

        final_postures.append({
            "slot_id": f"SLOT-{slot_counter:02d}",
            "posture_ids": slot_postures,
            "size": len(slot_postures),
            "agreement_strength": round(avg_score, 2),
            "contributing_models": contributing_models,
            "phase2_clusters": phase2_clusters,
            "phase1_origins": phase1_origins,
            "proposed_label": primary["label"] if primary else None,
            "proposed_behavior": primary["behavior"] if primary else None,
            "proposed_example": primary["example"] if primary else None,
            "proposed_by": primary["model"] if primary else None,
            "model_definitions": model_definitions,
        })
        slot_counter += 1

    # Unplaced singletons
    unplaced = []
    for p in singletons:
        best_score = max((co[p][b] for b in all_postures if b != p), default=0)
        best_partner = max(
            (b for b in all_postures if b != p),
            key=lambda b: co[p][b], default=None
        )
        views = {
            model: {
                "label": posture_to_model_posture[model][p]["label"],
                "behavior": posture_to_model_posture[model][p]["behavior"],
            }
            for model in MODELS if p in posture_to_model_posture[model]
        }
        unplaced.append({
            "posture_id": p,
            "best_link_score": best_score,
            "best_link_partner": best_partner,
            "model_views": views,
        })
        print(f"  Unplaced {p}: best link {best_score} with {best_partner}")

    # Save 3-resolve/postures.json
    postures_out = {
        "threshold": THRESHOLD,
        "total_postures": len(all_postures),
        "slot_count": len(final_postures),
        "unplaced_count": len(unplaced),
        "postures": final_postures,
        "unplaced": unplaced,
    }
    postures_path = os.path.join(RESOLVE_DIR, "postures.json")
    with open(postures_path, "w") as f:
        json.dump(postures_out, f, indent=2)
    print(f"\nSaved postures → {postures_path}")

    # Save 4-characters/input.json (blind: no model attribution, SLOT-IDs only)
    char_slots = []
    for fp in final_postures:
        char_slots.append({
            "slot_id": fp["slot_id"],
            "label": fp["proposed_label"],
            "behavior": fp["proposed_behavior"],
            "example": fp["proposed_example"],
            "posture_ids": fp["posture_ids"],
        })

    # Unplaced as their own slots
    for u in unplaced:
        p = u["posture_id"]
        views = list(u["model_views"].values())
        char_slots.append({
            "slot_id": f"SLOT-{slot_counter:02d}",
            "label": views[0]["label"] if views else "Unknown",
            "behavior": views[0]["behavior"] if views else "Unknown",
            "example": None,
            "posture_ids": [p],
            "note": (
                f"Unplaced — max co-occurrence {u['best_link_score']} "
                f"(below threshold {THRESHOLD}). Closest: {u['best_link_partner']}."
            ),
        })
        slot_counter += 1

    input_out = {
        "description": (
            "Final posture slots from Phase 3 resolution. "
            f"Each slot contains postures that {THRESHOLD}+ models grouped together "
            "in their final resolved postures. "
            "label and behavior come from the model with highest slot coverage. "
            "See 3-resolve/postures.json for all model definitions and full provenance."
        ),
        "slot_count": len(char_slots),
        "slots": char_slots,
    }
    input_path = os.path.join(OUTPUT_DIR_4, "input.json")
    with open(input_path, "w") as f:
        json.dump(input_out, f, indent=2)
    print(f"Saved Phase 4 input → {input_path}")

    # Summary
    print(f"\n=== SUMMARY ===")
    print(f"Total postures: {len(all_postures)}")
    print(f"Final slots: {len(final_postures)}")
    print(f"Unplaced: {len(unplaced)}")
    print()
    for fp in final_postures:
        print(
            f"  {fp['slot_id']}: size={fp['size']} "
            f"strength={fp['agreement_strength']} "
            f"models={len(fp['contributing_models'])} "
            f'label="{fp["proposed_label"]}"'
        )


if __name__ == "__main__":
    main()
