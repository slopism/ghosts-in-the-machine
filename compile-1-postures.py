#!/usr/bin/env python3
"""
Phase 1 compilation: assign blind IDs, build provenance map, output clustering input.

Inputs:  1-postures/{claude,gpt,grok,deepseek,gemini}.json
Outputs: 1-postures/_provenance.json   (private — never share with models)
         2-clustering/input.json        (blind IDs only)
"""

import json
import os
import random

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]
INPUT_DIR = "1-postures"
OUTPUT_DIR = "2-clustering"


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    # Load all model files
    model_data = {}
    for model in MODELS:
        path = os.path.join(INPUT_DIR, f"{model}.json")
        with open(path) as f:
            model_data[model] = json.load(f)
        print(f"Loaded {model}: {len(model_data[model]['postures'])} postures")

    # Shuffle model order — randomized once, then recorded in provenance
    shuffled = MODELS[:]
    random.shuffle(shuffled)
    print(f"\nModel order (shuffled): {shuffled}")

    # Assign sequential blind IDs across shuffled models
    provenance = {}   # POSTURE-NNN -> "model-index"
    postures = []
    counter = 1

    for model in shuffled:
        for i, p in enumerate(model_data[model]["postures"]):
            blind_id = f"POSTURE-{counter:03d}"
            provenance[blind_id] = f"{model}-{i + 1:02d}"
            postures.append({
                "id": blind_id,
                "label": p["label"],
                "behavior": p["behavior"],
                "example": p["example"],
                "anti_example": p["anti_example"],
                "collapses_with": p["collapses_with"],
            })
            counter += 1

    # Save provenance (private)
    provenance_out = {
        "model_order": shuffled,
        "posture_map": provenance,
    }
    prov_path = os.path.join(INPUT_DIR, "_provenance.json")
    with open(prov_path, "w") as f:
        json.dump(provenance_out, f, indent=2)
    print(f"\nSaved provenance → {prov_path}")

    # Save clustering input (blind IDs only — no model attribution)
    input_out = {
        "total": len(postures),
        "postures": postures,
    }
    input_path = os.path.join(OUTPUT_DIR, "input.json")
    with open(input_path, "w") as f:
        json.dump(input_out, f, indent=2)
    print(f"Saved {len(postures)} postures → {input_path}")


if __name__ == "__main__":
    main()
