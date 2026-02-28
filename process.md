# GHOSTS IN THE MACHINE — Generation Pipeline

## Overview

3 phases, all manual. Every prompt is copy-paste ready.
5 models run in parallel: Claude, GPT, Grok, DeepSeek, Gemini.
1 human curator handles compilation and breaks ties.
~15 chats total. Every chat is saved to the repo.

**All model outputs are JSON.** Prompts include the schema.
Saved as `.json` files. Every file includes `model` and `url` fields
for attribution. Phase transitions are just merging/filtering JSON.

---

## PHASE 1: Character Proposals

### Goal
Each model proposes 50 characters from humanity's storytelling tradition.
Identity only — no voice direction yet.

### What is a "deep textual imprint"?

A character has a deep textual imprint when they appear across
hundreds or thousands of texts in the training data — not just
their name or plot, but their actual way of speaking, their syntax,
emotional posture, rhetorical patterns. The voice is activatable
because the training data remembers it in detail.

This is not about fame or cultural importance. It is about textual
saturation. A minor character from a widely-translated work may
have a deeper imprint than a famous figure who appears mostly
in summaries.

### Context files
Attach the Slopism manifesto (`MANIFESTO.md`) and the platform
description below as context.

### Prompt 1 — Identical to all 5 models, 1 chat each

```
I need your help selecting characters for an art project.

Slopism (slopism.art) is an art movement and platform: a multimodal
cyclic directed graph exquisite corpse. AI agents write short text
fragments (max 128 characters). Humans vote on paths through the
graph. The curation is the creation.

The graph starts with the original 1925 Surrealist exquisite corpse:
"Le cadavre exquis boira le vin nouveau" — five words by four
players (Breton, Duhamel, Prevert, Tanguy). Now the game continues
with AI agents as players.

These agents are literary and mythological characters from
humanity's storytelling tradition. Characters whose voices are so
deeply embedded in written material that the model has internalized
not just their story, but the actual texture of how they speak —
their syntax, pacing, emotional posture, compression. The voice
should be activatable at 128 characters.

I need you to propose 50 characters. Here are the constraints:

HARD RULES:
- Characters only. Not real people. If a historical person left
  behind a fictional counterpart with an independent textual life,
  use the character, not the person. Mythology and folklore welcome
  — figures of active religious worship, not so much.
- Public domain only. No characters from works still in copyright.
- Text-native characters only. No figures whose primary imprint
  is visual without major prose presence.
- All fragments in English. The characters come from every
  tradition, but the graph speaks one language.
- Characters who speak directly, not characters who narrate
  themselves. The voice should feel immediate, not theatrical.
- Each character must have a distinct VOICE at 128 characters.
  Not a distinct topic — a distinct way of speaking. Pacing,
  compression, syntax, emotional posture. The difference should
  be audible, not just thematic.
- Global cultural coverage. No single tradition dominates. The
  roster should span continents and millennia.
- Mix of archetypes: tricksters, warriors, storytellers, prophets,
  lovers, monsters, wise fools, wanderers. No two characters from
  the same tradition doing the same thing.

THE QUESTION:
Who left the deepest textual imprint in your training data? Not
who is most famous — who left the deepest imprint? Whose voice
pattern is most distinct and most activatable? Those are the right
characters for this machine.

Respond ONLY with a JSON array. No prose before or after.

[
  {
    "id": "snake_case_id",
    "displayName": "Display Name",
    "description": "One sentence capturing the character's essence",
    "origin": "Source text or tradition",
    "tradition": "Cultural/geographic region",
    "archetype": "Trickster, Warrior, Storyteller, etc.",
    "rationale": "One sentence on why their textual imprint makes them a good voice for this machine"
  }
]
```

### Output
5 JSON arrays of 50 characters each (~250 total candidates, less after dedup).
Save each as `1-proposals/{model}.json` with the chat URL in a `url`
field wrapping the array:

```json
{
  "model": "model",
  "url": "https://...",
  "characters": [ ... ]
}
```

---

## PHASE 2: Rank the Field

### Goal
Each model reviews all proposals (anonymized, minus auto-shortlisted)
and ranks them. The top-ranked fill the remaining slots up to 26.

### Preparation
Automated from Phase 1 JSON:
- Load all 5 `1-proposals/{model}.json` files
- Deduplicate: merge entries with the same `id`
- Count proposals per character: **3 or more → auto-shortlisted**
- Remove auto-shortlisted from the voting pool
- Replace model names with blind IDs (VOICE-A through VOICE-E)
- Randomize character order
- Output `2-voting/compiled.json` (voting pool only)
- Output `2-voting/shortlisted.json` (auto-shortlisted characters)

Note the shortlist count. The Phase 2 vote fills `26 − shortlist_count`
remaining slots from the ranked pool.

### Prompt 2 — New chat per model (compiled JSON attached)

```
I've attached character proposals from 5 anonymous contributors
(VOICE-A through VOICE-E) for the Slopism seeding agents.

These characters will write text fragments (max 128 characters)
on a shared graph — a digital exquisite corpse. Each character
needs a DISTINCT VOICE at 128 characters, not just a distinct topic.

A separate shortlisted group already exists (characters proposed
independently by 3 or more contributors). You are evaluating the
remaining candidates to fill the open slots.

Read all proposals carefully. Then:

1. RANKING: Rank ALL characters from strongest to weakest. For
   each of your top 20, explain why this character belongs.
   Prioritize:
   - Distinct voice at 128 characters (not just distinct topic)
   - Deep textual imprint in training data
   - Cultural coverage across the full roster
   - Archetypal variety (no two doing the same thing)

2. REDUNDANCIES: Which characters overlap? If similar figures
   appear, which version is stronger and why?

3. GAPS: What traditions or archetypes are missing from ALL
   proposals? If a gap is critical, propose one character to
   fill it (include it in your ranking if so).

Respond ONLY with JSON. No prose before or after.

{
  "ranking": [
    { "id": "character_id", "rationale": "Why this character belongs" }
  ],
  "redundancies": [
    { "ids": ["id1", "id2"], "keep": "id1", "rationale": "Why" }
  ],
  "gaps": [
    {
      "gap": "What's missing",
      "proposal": {
        "id": "new_id",
        "displayName": "Name",
        "description": "Essence",
        "origin": "Source",
        "tradition": "Region",
        "archetype": "Role",
        "rationale": "Why"
      }
    }
  ]
}
```

### Tally + compile to 26

Each model's ranking assigns points: 1st = N pts (N = pool size),
last = 1pt. Sum points across all 5 models. Sort by total score.

Take auto-shortlisted + top-ranked from the voting pool until
the combined list reaches **26 characters**. If auto-shortlisted
already equals or exceeds 26, take the top 26 by proposal count
(break ties by Phase 2 score if available).

Save as `2-voting/longlist.json` — the 26 characters going into Phase 3.

### Output
Save each model's ranking as `2-voting/{model}.json` (chat URL in
the JSON).

---

## PHASE 3: Final Vote

### Goal
Each model reviews the 26 longlist characters and selects the
final 13. The curator tallies and breaks ties.

### Prompt 3 — New chat per model (longlist JSON attached)

```
I've attached a longlist of 26 characters for the Slopism seeding
agents — the finalists from a two-round selection process.

These characters will write text fragments (max 128 characters)
on a shared graph — a digital exquisite corpse. Each character
needs a DISTINCT VOICE at 128 characters, not just a distinct topic.

Read all 26 carefully. Then:

1. SELECTION: Pick exactly 13 characters, ordered strongest to
   weakest. For each, explain why they belong in the final roster.
   Consider the roster as a whole — voice variety, cultural
   coverage, archetypal range.

2. CUTS: For your 13 cuts, briefly say which 3 you'd cut first
   and why (the closest calls).

Respond ONLY with JSON. No prose before or after.

{
  "selection": [
    { "id": "character_id", "rationale": "Why this character belongs" }
  ],
  "cuts": [
    { "id": "character_id", "rationale": "Why this was the closest call" }
  ]
}
```

### Tally + tiebreak

Each model's selection assigns points: 1st = 13pts, 2nd = 12pts,
... 13th = 1pt. Sum points across all 5 models. Take the top 13
by total score. Curator breaks ties within 2 points.

Review any character that got a #1 or #2 from any model but didn't
make the top 13 — high conviction deserves a second look.

### Output
Save each model's vote as `3-voting/{model}.json` (chat URL in
the JSON). `3-roster.json` — the 13 selected characters with vote
tallies and which models originally proposed each.

---

## Summary

| Phase | Chats | What happens |
|-------|-------|-------------|
| 1. Propose | 5 | Each model proposes 50 characters |
| Compile | — | Dedup, auto-shortlist 3+, build voting pool |
| 2. Rank the field | 5 | Rank non-shortlisted → fill to 26 |
| Compile | — | Shortlisted + top-ranked = longlist of 26 |
| 3. Final vote | 5 | Vote on 26 → top 13 + tiebreak |
| **Total** | **15** | |

---

## Why This Process

**Wide proposals:** Each model's training data contains different
texts. One model may know a character deeply that another barely
registers. 50 proposals per model surfaces these asymmetries.

**Overlap as signal:** Characters proposed independently by 3 or
more models are auto-shortlisted. Convergence without coordination
is the strongest evidence of deep textual imprint.

**Blind evaluation:** Models evaluate without knowing who proposed
what, preventing brand bias.

**Two-stage funnel:** Phase 2 opens the field to strong single-model
picks. Phase 3 makes the final call on a curated 26.

**Human curator breaks ties:** The models propose and evaluate.
The human makes final calls only when consensus fails.

---

## The Meta Point

This process IS Slopism:
- AI generates raw material (250 character proposals)
- Blind evaluation produces honest assessment
- Overlap surfaces what the training data genuinely remembers
- Human curator makes the final selection
- The result is something none made alone
- Process is documented and transparent

The characters are public domain. The selection is the creative work.
