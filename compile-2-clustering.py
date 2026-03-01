#!/usr/bin/env python3
"""
Phase 2 compilation: co-occurrence matrix → consensus clusters → Phase 3 input.

Inputs:  2-clustering/{claude,gpt,grok,deepseek,gemini}.json
         1-postures/_provenance.json
         2-clustering/input.json  (posture definitions)
Outputs: 2-clustering/co_occurrence.json
         2-clustering/consensus_clusters.json
         3-resolve/input.json
"""

import json
import os
from collections import defaultdict
from itertools import combinations

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]
CLUSTERING_DIR = "2-clustering"
PROVENANCE_PATH = "1-postures/_provenance.json"
OUTPUT_DIR_3 = "3-resolve"
THRESHOLD = 3  # min co-occurrence score for a consensus link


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
    os.makedirs(OUTPUT_DIR_3, exist_ok=True)

    # Load provenance
    with open(PROVENANCE_PATH) as f:
        provenance = json.load(f)
    posture_map = provenance["posture_map"]  # POSTURE-NNN -> "model-NN"

    # Load posture definitions
    with open(os.path.join(CLUSTERING_DIR, "input.json")) as f:
        input_data = json.load(f)
    posture_defs = {p["id"]: p for p in input_data["postures"]}

    # Load all model clusterings
    model_data = {}
    for model in MODELS:
        path = os.path.join(CLUSTERING_DIR, f"{model}.json")
        with open(path) as f:
            model_data[model] = json.load(f)
        print(f"Loaded {model}: {len(model_data[model]['clusters'])} clusters")

    all_postures = sorted(posture_map.keys())
    n = len(all_postures)
    print(f"\nTotal postures: {n}")

    # --- Co-occurrence matrix ---
    co = defaultdict(lambda: defaultdict(int))   # co[a][b] = count
    pair_models = defaultdict(list)              # (min,max) -> [model, ...]

    # Per posture per model: which cluster label/behavior/example
    posture_cluster_info = {model: {} for model in MODELS}

    for model in MODELS:
        for cluster in model_data[model]["clusters"]:
            members = cluster["members"]
            label = cluster["label"]
            behavior = cluster["behavior"]
            example = cluster.get("example", "")
            for p in members:
                posture_cluster_info[model][p] = {
                    "cluster_label": label,
                    "cluster_behavior": behavior,
                    "cluster_example": example,
                    "cluster_members": members,
                }
            for a, b in combinations(sorted(members), 2):
                co[a][b] += 1
                co[b][a] += 1
                key = (min(a, b), max(a, b))
                pair_models[key].append(model)

    # Save co-occurrence matrix (sparse: only non-zero entries)
    co_out = {}
    for a in all_postures:
        row = {b: co[a][b] for b in all_postures if b != a and co[a][b] > 0}
        if row:
            co_out[a] = row

    co_path = os.path.join(CLUSTERING_DIR, "co_occurrence.json")
    with open(co_path, "w") as f:
        json.dump(co_out, f, indent=2)
    print(f"\nSaved co-occurrence matrix → {co_path}")

    # --- Consensus clusters (connected components at threshold) ---
    edges_thresh = [
        (a, b)
        for a in all_postures
        for b in all_postures
        if a < b and co[a][b] >= THRESHOLD
    ]
    print(f"Pairs with co-occurrence >= {THRESHOLD}: {len(edges_thresh)}")

    components = connected_components(all_postures, edges_thresh)
    singletons = sorted([c[0] for c in components if len(c) == 1])
    clusters = sorted([sorted(c) for c in components if len(c) > 1], key=lambda c: c[0])
    print(f"Consensus clusters: {len(clusters)}")
    print(f"Singletons: {len(singletons)}")

    # --- Build rich cluster metadata ---
    consensus_clusters = []

    for cluster_postures in clusters:
        # Agreement strength: mean pairwise co-occurrence
        pairs = list(combinations(cluster_postures, 2))
        avg_score = sum(co[a][b] for a, b in pairs) / len(pairs) if pairs else 0

        # Soft vs strong pairs
        soft_pairs = [
            {"postures": [a, b], "score": co[a][b],
             "models": pair_models[(min(a,b), max(a,b))]}
            for a, b in pairs if co[a][b] == 3
        ]
        strong_pairs = [
            {"postures": [a, b], "score": co[a][b],
             "models": pair_models[(min(a,b), max(a,b))]}
            for a, b in pairs if co[a][b] >= 4
        ]

        # Potential splits: sub-components using only score >= 4 edges
        edges_strong = [(a, b) for a, b in pairs if co[a][b] >= 4]
        sub_comps = connected_components(cluster_postures, edges_strong)
        potential_splits = None
        if len(sub_comps) > 1:
            potential_splits = [sorted(sc) for sc in sub_comps]

        # Posture origins (Phase 1)
        posture_origins = {
            p: posture_map[p].rsplit("-", 1)[0]
            for p in cluster_postures
        }

        # Contributing Phase 2 models
        contributing_models = sorted(set(
            m for a, b in pairs
            for m in pair_models.get((min(a,b), max(a,b)), [])
        ))

        # Contributor views (Phase 2 cluster labels/behaviors for these postures)
        seen_labels = set()
        model_views = []
        for model in MODELS:
            labels_for_model = {}
            for p in cluster_postures:
                if p in posture_cluster_info[model]:
                    info = posture_cluster_info[model][p]
                    lbl = info["cluster_label"]
                    if lbl not in labels_for_model:
                        labels_for_model[lbl] = info
            for lbl, info in labels_for_model.items():
                if lbl not in seen_labels:
                    seen_labels.add(lbl)
                    assigned = [
                        p for p in cluster_postures
                        if p in posture_cluster_info[model]
                        and posture_cluster_info[model][p]["cluster_label"] == lbl
                    ]
                    model_views.append({
                        "label": lbl,
                        "behavior": info["cluster_behavior"],
                        "example": info["cluster_example"],
                        "members_assigned": assigned,
                    })

        consensus_clusters.append({
            "postures": cluster_postures,
            "size": len(cluster_postures),
            "agreement_strength": round(avg_score, 2),
            "posture_origins": posture_origins,
            "contributing_phase2_models": contributing_models,
            "model_cluster_views": model_views,
            "strong_pairs": strong_pairs,
            "soft_pairs": soft_pairs,
            "potential_splits": potential_splits,
        })

    # Disputed singletons
    disputed = []
    for s in singletons:
        best_score = max((co[s][b] for b in all_postures if b != s), default=0)
        best_partner = max(
            (b for b in all_postures if b != s),
            key=lambda b: co[s][b], default=None
        )
        origin_model = posture_map[s].rsplit("-", 1)[0]
        views = [
            {
                "label": posture_cluster_info[m][s]["cluster_label"],
                "behavior": posture_cluster_info[m][s]["cluster_behavior"],
                "example": posture_cluster_info[m][s]["cluster_example"],
            }
            for m in MODELS if s in posture_cluster_info[m]
        ]
        disputed.append({
            "posture": s,
            "origin_model": origin_model,
            "best_link_score": best_score,
            "best_link_partner": best_partner,
            "model_cluster_views": views,
        })
        print(f"  Singleton {s}: best link {best_score} with {best_partner}")

    # Save consensus_clusters.json
    consensus_out = {
        "threshold": THRESHOLD,
        "total_postures": n,
        "consensus_cluster_count": len(consensus_clusters),
        "disputed_singleton_count": len(disputed),
        "consensus_clusters": consensus_clusters,
        "disputed_singletons": disputed,
    }
    cc_path = os.path.join(CLUSTERING_DIR, "consensus_clusters.json")
    with open(cc_path, "w") as f:
        json.dump(consensus_out, f, indent=2)
    print(f"\nSaved consensus clusters → {cc_path}")

    # --- 3-resolve/input.json (provenance stripped) ---
    # Include full posture definitions so Phase 3 models can read each posture
    resolve_clusters = []
    cluster_counter = 1

    for cc in consensus_clusters:
        views_blind = [
            {
                "label": v["label"],
                "behavior": v["behavior"],
                "example": v["example"],
                "members_assigned": v["members_assigned"],
            }
            for v in cc["model_cluster_views"]
        ]
        posture_details = [
            {
                "id": p,
                "label": posture_defs[p]["label"],
                "behavior": posture_defs[p]["behavior"],
                "example": posture_defs[p]["example"],
            }
            for p in cc["postures"]
        ]
        resolve_clusters.append({
            "cluster_id": f"CLUSTER-{cluster_counter:02d}",
            "size": cc["size"],
            "agreement_strength": cc["agreement_strength"],
            "potential_splits": cc["potential_splits"],
            "posture_ids": cc["postures"],
            "postures": posture_details,
            "contributor_views": views_blind,
        })
        cluster_counter += 1

    # Disputed singletons as their own entries
    for d in disputed:
        s = d["posture"]
        views_blind = [
            {"label": v["label"], "behavior": v["behavior"],
             "example": v["example"], "members_assigned": [s]}
            for v in d["model_cluster_views"]
        ]
        resolve_clusters.append({
            "cluster_id": f"CLUSTER-{cluster_counter:02d}",
            "size": 1,
            "agreement_strength": d["best_link_score"],
            "note": f"Disputed — max co-occurrence {d['best_link_score']} (below threshold {THRESHOLD}). Closest partner: {d['best_link_partner']}.",
            "potential_splits": None,
            "posture_ids": [s],
            "postures": [
                {
                    "id": s,
                    "label": posture_defs[s]["label"],
                    "behavior": posture_defs[s]["behavior"],
                    "example": posture_defs[s]["example"],
                }
            ],
            "contributor_views": views_blind,
        })
        cluster_counter += 1

    resolve_input = {
        "description": (
            "Consensus clusters from Phase 2 co-occurrence analysis. "
            f"Each cluster contains postures that {THRESHOLD}+ of 5 models independently grouped together. "
            "agreement_strength is the mean pairwise co-occurrence score (max 5). "
            "potential_splits marks sub-groups connected only by score-3 edges — possible split points. "
            "contributor_views shows how anonymous contributors labeled and described each cluster. "
            "Disputed entries had no co-occurrence >= 3 with any partner — they need a home."
        ),
        "threshold_used": THRESHOLD,
        "cluster_count": len(resolve_clusters),
        "clusters": resolve_clusters,
    }

    resolve_path = os.path.join(OUTPUT_DIR_3, "input.json")
    with open(resolve_path, "w") as f:
        json.dump(resolve_input, f, indent=2)
    print(f"Saved Phase 3 input → {resolve_path}")

    # Summary
    print(f"\n=== SUMMARY ===")
    print(f"Total postures: {n}")
    print(f"Consensus clusters (>= threshold {THRESHOLD}): {len(consensus_clusters)}")
    print(f"Disputed singletons: {len(disputed)}")
    print(f"Phase 3 input entries: {len(resolve_clusters)}")
    print()
    for i, cc in enumerate(consensus_clusters):
        split_note = f" ⚡ SPLIT? ({len(cc['potential_splits'])} sub-groups)" if cc["potential_splits"] else ""
        print(f"  CLUSTER-{i+1:02d}: size={cc['size']} strength={cc['agreement_strength']}{split_note}")


if __name__ == "__main__":
    main()
