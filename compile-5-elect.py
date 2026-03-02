#!/usr/bin/env python3
"""
Phase 5 compilation: election votes → final roster.json

Inputs:
  5-elect/{claude,gpt,grok,deepseek,gemini}.json
  4-characters/compiled.json        — candidate pools + auto-locked
  4-characters/_provenance.json     — voice map + full model attribution
  4-characters/input.json           — slot definitions

Tally per contested slot:
  - 3+ models pick same winner → elected
  - No majority → Borda count (1st = 3pts, runner_up = 1pt)
  - Ties within 2 points → flagged for curator

Output:
  roster.json — 13 characters with posture, sample, provenance, election
"""

import json
from collections import defaultdict

MODELS = ["claude", "gpt", "grok", "deepseek", "gemini"]
ELECT_DIR = "5-elect"
CHARS_DIR = "4-characters"
MAJORITY_THRESHOLD = 3

# Curator overrides for tied slots (slot_id → winning character id)
CURATOR_OVERRIDES = {
    "SLOT-08": "job",  # grand_inquisitor 7pts vs job 6pts — curator: job
}


def load_json(path):
    with open(path) as f:
        return json.load(f)


def tally_slot(slot_id, votes):
    """
    votes: list of {model, winner, runner_up}
    Returns: {winner, method, scores, tie_flag, detail}
    """
    winner_counts = defaultdict(list)
    runner_up_counts = defaultdict(list)

    for v in votes:
        winner_counts[v["winner"]].append(v["model"])
        if v.get("runner_up"):
            runner_up_counts[v["runner_up"]].append(v["model"])

    # Majority check
    for cid, models in winner_counts.items():
        if len(models) >= MAJORITY_THRESHOLD:
            return {
                "winner": cid,
                "method": "majority",
                "scores": {c: {"first_pts": len(m) * 3, "models_first": m} for c, m in winner_counts.items()},
                "tie_flag": False,
                "detail": f"{len(models)}/{len(votes)} models picked {cid}",
            }

    # Borda count: 1st=3pts, runner_up=1pt
    borda = defaultdict(int)
    borda_detail = defaultdict(lambda: {"first": [], "runner_up": []})

    for v in votes:
        borda[v["winner"]] += 3
        borda_detail[v["winner"]]["first"].append(v["model"])
        if v.get("runner_up"):
            borda[v["runner_up"]] += 1
            borda_detail[v["runner_up"]]["runner_up"].append(v["model"])

    ranked = sorted(borda.items(), key=lambda x: -x[1])
    top_id, top_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0
    tie_flag = (top_score - second_score) <= 2

    return {
        "winner": top_id,
        "method": "borda",
        "borda_scores": dict(ranked),
        "borda_detail": dict(borda_detail),
        "tie_flag": tie_flag,
        "detail": f"Borda: {top_id}={top_score}pts" + (
            f" (TIED within 2 with {ranked[1][0]}={second_score}pts — curator decides)"
            if tie_flag else ""
        ),
    }


def main():
    # Load inputs
    compiled = load_json(f"{CHARS_DIR}/compiled.json")
    provenance = load_json(f"{CHARS_DIR}/_provenance.json")
    slot_defs = load_json(f"{CHARS_DIR}/input.json")
    slot_defs_map = {s["slot_id"]: s for s in slot_defs["slots"]}

    voice_map = provenance["voice_map"]  # VOICE-X -> model

    # Build candidate lookup: slot_id -> id -> full candidate data
    compiled_map = {s["slot_id"]: s for s in compiled["slots"]}
    candidate_lookup = {}
    for slot in compiled["slots"]:
        candidate_lookup[slot["slot_id"]] = {c["id"]: c for c in slot["candidates"]}

    # Load all election votes
    model_votes = {}
    for model in MODELS:
        data = load_json(f"{ELECT_DIR}/{model}.json")
        model_votes[model] = {e["slot_id"]: e for e in data["elections"]}

    # Collect contested slot IDs
    contested_slots = [
        s["slot_id"] for s in compiled["slots"] if s["auto_locked"] is None
    ]

    print("=== PHASE 5 TALLY ===\n")

    elected = []
    for slot_id in sorted(contested_slots):
        votes = []
        for model in MODELS:
            e = model_votes[model].get(slot_id)
            if e:
                votes.append({
                    "model": model,
                    "winner": e["winner"],
                    "runner_up": e.get("runner_up"),
                    "rationale": e.get("rationale", ""),
                    "runner_up_rationale": e.get("runner_up_rationale", ""),
                })

        result = tally_slot(slot_id, votes)

        if result["tie_flag"] and slot_id in CURATOR_OVERRIDES:
            override = CURATOR_OVERRIDES[slot_id]
            result["winner"] = override
            result["method"] = "curator"
            result["detail"] += f" → curator override: {override}"

        print(f"{slot_id}: {result['detail']}")
        if result["tie_flag"] and slot_id not in CURATOR_OVERRIDES:
            print(f"  ⚠ TIE — curator must decide")

        elected.append({
            "slot_id": slot_id,
            "winner": result["winner"],
            "tally": result,
            "votes": votes,
        })

    # Build roster
    print("\n=== ROSTER ===\n")
    roster_entries = []

    # Auto-locked slots
    for locked in compiled["slots"]:
        if locked["auto_locked"] is None:
            continue
        sid = locked["slot_id"]
        cid = locked["auto_locked"]
        candidate = candidate_lookup[sid].get(cid, {})
        slot_def = slot_defs_map[sid]

        # Provenance from phase 4
        prov_slot = next((s for s in provenance["slots"] if s["slot_id"] == sid), {})
        prov_candidate = next(
            (c for c in prov_slot.get("candidates", []) if c["id"] == cid), {}
        )
        proposers = [
            {"model": voice_map.get(p["voice"], p["voice"]), **p}
            for p in prov_candidate.get("proposers", [])
        ]

        entry = {
            "slot_id": sid,
            "label": locked["label"],
            "behavior": slot_def["behavior"],
            "id": cid,
            "displayName": candidate.get("displayName", cid),
            "origin": candidate.get("origin", ""),
            "tradition": candidate.get("tradition", ""),
            "description": candidate.get("description", ""),
            "sample": candidate.get("sample", ""),
            "election": {
                "method": "auto_locked",
                "model_count": candidate.get("model_count", 0),
                "proposers": proposers,
            },
        }
        roster_entries.append(entry)
        print(f"  {sid}  {cid:<35s}  [auto-locked, {candidate.get('model_count',0)}/5 models]")

    # Elected slots
    for e in elected:
        sid = e["slot_id"]
        cid = e["winner"]
        candidate = candidate_lookup[sid].get(cid, {})
        slot_def = slot_defs_map[sid]
        compiled_slot = compiled_map[sid]

        # Provenance from phase 4
        prov_slot = next((s for s in provenance["slots"] if s["slot_id"] == sid), {})
        prov_candidate = next(
            (c for c in prov_slot.get("candidates", []) if c["id"] == cid), {}
        )
        proposers = [
            {"model": voice_map.get(p["voice"], p["voice"]), **p}
            for p in prov_candidate.get("proposers", [])
        ]

        # Election votes summary
        first_picks = [v["model"] for v in e["votes"] if v["winner"] == cid]
        runner_up_picks = [v["model"] for v in e["votes"] if v.get("runner_up") == cid]

        entry = {
            "slot_id": sid,
            "label": compiled_slot["label"],
            "behavior": slot_def["behavior"],
            "id": cid,
            "displayName": candidate.get("displayName", cid),
            "origin": candidate.get("origin", ""),
            "tradition": candidate.get("tradition", ""),
            "description": candidate.get("description", ""),
            "sample": candidate.get("sample", ""),
            "election": {
                "method": e["tally"]["method"],
                "tie_flag": e["tally"].get("tie_flag", False),
                "detail": e["tally"]["detail"],
                "first_picks": first_picks,
                "runner_up_picks": runner_up_picks,
                "proposers_phase4": proposers,
                "all_votes": [
                    {
                        "model": v["model"],
                        "winner": v["winner"],
                        "runner_up": v.get("runner_up"),
                    }
                    for v in e["votes"]
                ],
            },
        }
        roster_entries.append(entry)
        method = e["tally"]["method"]
        print(f"  {sid}  {cid:<35s}  [{method}]")

    # Sort by slot_id
    roster_entries.sort(key=lambda x: x["slot_id"])

    roster = {
        "version": "v1.2",
        "character_count": len(roster_entries),
        "roster": roster_entries,
    }

    with open("roster.json", "w") as f:
        json.dump(roster, f, indent=2)
    print(f"\nWritten → roster.json ({len(roster_entries)} characters)")


if __name__ == "__main__":
    main()
