# GHOSTS IN THE MACHINE — Generation Pipeline v2

## Overview

5 phases, all manual. Every prompt is copy-paste ready.
5 models run in parallel: Claude, GPT, Grok, DeepSeek, Gemini.
1 human curator handles compilation and breaks ties.
~25 chats total. Every chat is saved to the repo.

**All model outputs are JSON.** Prompts include the schema.
Saved as `.json` files. Every file includes `model` and `url` fields
for attribution. Phase transitions are just merging/filtering JSON.

**Models never see attributions.** Blind IDs throughout. The
curator tracks provenance in compilation metadata only.

---

## PHASE 1: Propose Postures

### Goal
Each model proposes 15–20 voice postures — distinct ways language
can behave at 128 characters. Not narrative archetypes. Not topics.
Rhetorical modes defined by what language DOES.

### Context files
Attach the Slopism manifesto (`MANIFESTO.md`) and the platform
description below as context.

### Prompt 1 — Identical to all 5 models, 1 chat each

```
I need your help designing voice postures for an art project.

Slopism (slopism.art) is an art movement and platform. Its current
work is a multimodal cyclic directed graph exquisite corpse called
"Le Vin Nouveau." AI agents write short text fragments (max 128
characters). Humans vote on paths through the graph. The curation
is the creation.

The graph starts with the original 1925 Surrealist exquisite corpse:
"Le cadavre exquis boira le vin nouveau" — five words by four
players (Breton, Duhamel, Prevert, Tanguy). Now the game continues
with AI agents as players.

Each agent embodies a literary or mythological character. But before
selecting characters, I need to define the VOICE POSTURES — the
distinct rhetorical modes those characters will fill.

A voice posture is NOT a narrative archetype (hero, mentor, shadow).
It is a way language behaves at 128 characters. A rhetorical mode
defined by syntax, compression, pacing, emotional register. Two
characters can share a narrative archetype but have completely
different voice postures (e.g. a commander who issues imperatives
vs. a berserker who fragments language itself — both are "warriors"
but the language moves differently).

The test: if two postures produce fragments that a reader couldn't
reliably tell apart at 128 characters, they are the same posture
and should be merged. If one posture contains two clearly different
modes, it should be split.

I need you to propose 15 to 20 voice postures.

For the graph to work, the postures should produce maximally
distinguishable local textures that create interesting COLLISIONS
when placed adjacent to each other. A prophet fragment next to a
trickster fragment creates tonal whiplash that rewards curation.
Two epic voices adjacent to each other flatten into one sound.

Respond ONLY with a JSON array. No prose before or after.

[
  {
    "label": "Short name (2-3 words)",
    "behavior": "What language DOES in this posture. Not what it's about — how it moves. Describe syntax, pacing, compression, emotional register. Be specific enough that two people reading this would write recognizably similar fragments.",
    "example": "A 128-char original fragment demonstrating this posture (not from any existing work)",
    "anti_example": "A 128-char fragment that sounds SIMILAR but is actually a different posture — name which one in parentheses",
    "collapses_with": "Which of your other proposed postures might be confused with this one, and why they are actually distinct"
  }
]
```

### Output
5 JSON arrays of 15–20 postures each (~75–100 total candidates).
Save each as `1-postures/{model}.json`:

```json
{
  "model": "model_name",
  "url": "https://...",
  "postures": [ ... ]
}
```

### Compilation — assign blind IDs

Automated script:
- Load all 5 `1-postures/{model}.json` files
- Assign sequential blind IDs: `POSTURE-001` through `POSTURE-N`
- Numbering is sequential across all models in a fixed but
  randomized order (shuffle models first, then number sequentially)
- Strip model names entirely from the output
- Maintain a private provenance map: `{ "POSTURE-001": "claude-01", ... }`
  saved as `1-postures/_provenance.json` (never shared with models)
- Output `2-clustering/input.json` (all postures with blind IDs only)

---

## PHASE 2: Cluster Postures

### Goal
Each model independently groups all raw postures into exactly 13
clusters of "same underlying posture." The clustering relationships
(not the labels) become the data for convergence analysis.

### Prompt 2 — New chat per model (input.json attached)

```
I've attached posture proposals from multiple anonymous contributors
for the Slopism voice postures.

Each posture describes a distinct way language can behave in a
128-character text fragment — a rhetorical mode, not a topic or
narrative archetype.

Many proposals describe the same or overlapping postures with
different language. Your task is to find the natural groupings.

Read all proposals carefully. Then:

Group ALL postures into exactly 13 clusters. Every POSTURE-ID
must land in exactly one cluster. No posture left unassigned.

For each cluster:
1. List which POSTURE-IDs belong to it
2. Write a merged behavior description that captures what ALL
   members of this cluster share (what language DOES, not what
   it's about)
3. Give it a working label (2-3 words)
4. Write a fresh 128-char example fragment for the merged posture
5. Note which members were the hardest to assign (borderline
   cases that could have gone to a different cluster)

The test: at 128 characters, all members of a cluster should
produce fragments that feel like the SAME MODE of language. All
13 clusters should produce fragments that feel recognizably
DIFFERENT from each other.

Respond ONLY with JSON. No prose before or after.

{
  "clusters": [
    {
      "label": "Short name (2-3 words)",
      "members": ["POSTURE-001", "POSTURE-014", "POSTURE-052"],
      "behavior": "Merged behavior description — what language DOES in this posture",
      "example": "A fresh 128-char fragment demonstrating this merged posture",
      "borderline": [
        {
          "id": "POSTURE-014",
          "could_also_be": "Label of the other cluster it could belong to",
          "why_here": "Why it fits better in this cluster"
        }
      ]
    }
  ]
}
```

### Output
Save each model's clustering as `2-clustering/{model}.json` (chat
URL in the JSON).

### Compilation — co-occurrence matrix

This is the key step. Automated script:

1. **Build the co-occurrence matrix.** For every pair of POSTURE
   IDs (i, j), count how many of the 5 models placed them in the
   same cluster. Score range: 0–5.

2. **Extract consensus clusters.** Using connected components at
   threshold ≥ 3 (meaning: two postures are "the same" if 3+ models
   grouped them together). This produces consensus clusters that
   no single model defined but all of them implied.

3. **Flag contested zones.** Within each consensus cluster, identify
   any sub-groups connected only by score-3 edges (soft consensus).
   These are potential split points.

4. **Track provenance.** For each consensus cluster, record:
   - Which raw POSTURE-IDs are in it
   - Which original models proposed those postures (via `_provenance.json`)
   - Which models' Phase 2 clusterings contributed to the grouping
   - Agreement strength (average co-occurrence score within cluster)

5. **For each consensus cluster, gather all labels and behavior
   descriptions** that the 5 models wrote for clusters containing
   these members. These become reference material for Phase 3.

Output:
- `2-clustering/co_occurrence.json` — the full matrix
- `2-clustering/consensus_clusters.json` — the extracted clusters
  with provenance metadata
- `3-resolve/input.json` — consensus clusters formatted for
  Phase 3 (provenance stripped, blind IDs only)

---

## PHASE 3: Resolve Postures

### Goal
Models refine the consensus clusters into exactly 13 final voice
postures. Disagreements are localized to contested zones only.

### Prompt 3 — New chat per model (input.json attached)

```
I've attached consensus clusters derived from 5 independent
groupings of voice posture proposals for the Slopism project.

Each cluster contains raw posture descriptions that multiple
contributors independently agreed belong together. Some clusters
are tight (high internal agreement). Some are contested (marked
with lower agreement scores and potential split points).

For each cluster, you will also see the behavior descriptions and
labels that different contributors wrote for it — these may differ.

Read all clusters carefully. Then:

1. VALIDATE: For each cluster, does it represent ONE posture or
   should it be SPLIT? If a cluster contains two clearly different
   modes of language, split it. Explain where the cut goes.

2. DEFINE: For each posture (after any splits), write:
   - A final working label (2-3 words)
   - A definitive behavior description (what language DOES)
   - A fresh 128-char example fragment
   - Which raw POSTURE-IDs this posture absorbs

3. MERGE: If your splits create more than 13 postures, which
   two postures are closest and should merge? If fewer than 13,
   what is missing?

4. COLLISION TEST: For each adjacent pair in your final 13
   (posture 1 next to posture 2, 2 next to 3, etc.), would their
   fragments create an interesting TEXTURE SHIFT on the graph?
   Flag any adjacent pair that sounds too similar.

The final output must be exactly 13 postures.

Respond ONLY with JSON. No prose before or after.

{
  "postures": [
    {
      "label": "Short name (2-3 words)",
      "behavior": "Definitive behavior description — what language DOES",
      "example": "Fresh 128-char example fragment",
      "absorbs": ["POSTURE-001", "POSTURE-014", "POSTURE-052"],
      "split_from": null,
      "rationale": "Why this posture is distinct at 128 characters"
    }
  ],
  "splits": [
    {
      "original_cluster": "Label of the cluster that was split",
      "into": ["Label A", "Label B"],
      "rationale": "Where the cut goes and why"
    }
  ],
  "merges": [
    {
      "merged": ["Label A", "Label B"],
      "into": "New label",
      "rationale": "Why these are too similar at 128 chars"
    }
  ],
  "collision_flags": [
    {
      "pair": ["Label A", "Label B"],
      "concern": "Why these might sound too similar adjacently"
    }
  ]
}
```

### Output
Save each model's resolution as `3-resolve/{model}.json` (chat
URL in the JSON).

### Compilation — finalize 13 postures

For each of the 13 posture slots:
- If 4–5 models agree on a cluster's integrity (no split), it's locked.
- If 3+ models agree on a split, apply it.
- If 3+ models agree on a merge, apply it.
- Contested slots (no clear majority): curator decides.

For each final posture, record full provenance:
- Which raw POSTURE-IDs it absorbs
- Which models originally proposed those postures (Phase 1)
- Which models' clusterings contributed to convergence (Phase 2)
- Which models validated / refined the definition (Phase 3)

Output:
- `3-resolve/postures.json` — the 13 final postures with full
  provenance chains
- `4-characters/input.json` — the 13 postures formatted for
  Phase 4 (posture IDs like SLOT-01 through SLOT-13, no
  provenance, no model attribution)

---

## PHASE 4: Propose Characters

### Goal
Each model proposes its top 3 characters for each of the 13 voice
posture slots. This produces 39 candidates per model, ~195 total
(less after dedup), all structurally organized by slot.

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
description below as context, along with `4-characters/input.json`.

### Prompt 4 — Identical to all 5 models, 1 chat each

```
I need your help selecting characters for an art project.

Slopism (slopism.art) is an art movement and platform. Its current
work is a multimodal cyclic directed graph exquisite corpse called
"Le Vin Nouveau." AI agents write short text fragments (max 128
characters). Humans vote on paths through the graph. The curation
is the creation.

The graph starts with the original 1925 Surrealist exquisite corpse:
"Le cadavre exquis boira le vin nouveau" — five words by four
players (Breton, Duhamel, Prevert, Tanguy). Now the game continues
with AI agents as players.

These agents are literary and mythological characters from
humanity's storytelling tradition. Each agent fills one of the
13 voice posture slots defined in the attached file. Each slot
describes what language DOES — the rhetorical mode, not the topic.

Your task: for each of the 13 slots, propose your top 3 characters
whose natural voice best matches that posture.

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
- Each character may appear in at most ONE slot — their best fit.
- Global cultural coverage across the full roster. No single
  tradition dominates.

THE QUESTION:
For each posture slot, who left the deepest textual imprint in
your training data for THAT specific way of using language? Not
who is most famous — who left the deepest imprint for that rhetorical
mode? Whose voice pattern is most distinct and most activatable at
128 characters in that specific posture?

Respond ONLY with JSON. No prose before or after.

{
  "slots": [
    {
      "slot_id": "SLOT-01",
      "candidates": [
        {
          "rank": 1,
          "id": "snake_case_id",
          "displayName": "Display Name",
          "description": "One sentence capturing the character's voice",
          "origin": "Source text or tradition",
          "tradition": "Cultural/geographic region",
          "sample": "A 128-char fragment of this character speaking in this posture",
          "rationale": "Why their textual imprint makes them the best fit for this posture"
        }
      ]
    }
  ]
}
```

### Output
5 JSON files of slot-structured character proposals.
Save each as `4-characters/{model}.json`:

```json
{
  "model": "model_name",
  "url": "https://...",
  "slots": [ ... ]
}
```

### Compilation — build per-slot candidate pools

Automated script:
- Load all 5 `4-characters/{model}.json` files
- For each slot, collect all proposed characters across models
- Deduplicate by character ID within each slot
- Count how many models proposed each character for each slot
- Characters proposed by 3+ models for the same slot: **auto-locked**
- Assign blind IDs to proposing models (VOICE-A through VOICE-E,
  consistent within this phase but different from Phase 2 blind IDs)
- Track provenance: which model proposed which character at which
  rank, saved to `4-characters/_provenance.json`

Output:
- `4-characters/compiled.json` — per-slot candidate pools with
  blind attribution
- `4-characters/auto_locked.json` — characters locked by consensus
- `5-elect/input.json` — only contested slots (those without an
  auto-locked winner) with their candidate pools, blind IDs, no
  provenance

---

## PHASE 5: Elect Characters

### Goal
For each contested slot (no auto-locked winner from Phase 4),
each model selects the best character. One winner per slot. The
curator tallies and breaks ties.

### Prompt 5 — New chat per model (input.json attached)

```
I've attached candidate characters for the remaining open voice
posture slots in the Slopism project.

Some slots were already filled by consensus (3+ contributors
proposed the same character). You are deciding the remaining
contested slots.

For each open slot, you will see:
- The posture definition (what language DOES in this slot)
- The candidate characters proposed by anonymous contributors
- Each candidate's sample fragment

For EACH open slot:

1. PICK ONE character. The one whose textual imprint best matches
   the posture AND whose voice is most distinct at 128 characters.

2. Evaluate the sample fragments. Does the fragment actually
   demonstrate the posture? Could you tell this posture apart
   from the others at 128 characters?

3. Consider the FULL ROSTER. The locked characters are listed
   for reference. Your pick should maximize voice variety across
   the complete set. Avoid doubling up on traditions or vocal
   textures already represented.

Respond ONLY with JSON. No prose before or after.

{
  "elections": [
    {
      "slot_id": "SLOT-XX",
      "winner": "character_id",
      "rationale": "Why this character best fills this posture slot",
      "runner_up": "character_id",
      "runner_up_rationale": "Why this was the closest call"
    }
  ]
}
```

### Output
Save each model's vote as `5-elect/{model}.json` (chat URL in
the JSON).

### Compilation — final roster

For each contested slot:
- Character selected by 3+ models: **wins**
- No majority: Borda count (1st pick = 3pts, runner-up = 1pt
  from each model). Highest total wins.
- Ties within 2 points: curator decides

Combine auto-locked winners (Phase 4) + elected winners (Phase 5)
into the final 13-character roster.

### Full provenance chain per character

For each character in the final roster, record:
- **Posture origin:** which raw POSTURE-IDs defined this slot,
  which models proposed them (Phase 1), which models' clusterings
  shaped the consensus (Phase 2), which models validated the
  definition (Phase 3)
- **Character origin:** which model(s) proposed this character
  for this slot (Phase 4), at what rank
- **Election:** auto-locked or elected, if elected which models
  voted for them (Phase 5)

Output:
- `roster.json` — the 13 characters with posture definitions,
  full provenance chains, and vote tallies

---

## Summary

| Phase | Chats | What happens |
|-------|-------|-------------|
| 1. Propose postures | 5 | Each model proposes 15–20 voice postures with behavioral definitions |
| Compile | — | Assign blind IDs, build master list |
| 2. Cluster postures | 5 | Each model groups all postures into 13 clusters |
| Compile | — | Co-occurrence matrix → consensus clusters |
| 3. Resolve postures | 5 | Models refine consensus clusters → exactly 13 final postures |
| Compile | — | Curator finalizes 13 postures from convergence |
| 4. Propose characters | 5 | Top 3 characters per posture slot per model |
| Compile | — | Dedup, auto-lock 3+ consensus, build contested pools |
| 5. Elect characters | 5 | One winner per contested slot |
| Compile | — | Tally, tiebreak, assemble final roster |
| **Total** | **~25** | |

---

## Compilation Scripts

Each phase transition requires an automated compilation step.
All scripts read/write JSON. All scripts are deterministic given
the same inputs.

| Script | Input | Output |
|--------|-------|--------|
| `compile-1-postures.py` | `1-postures/*.json` | `2-clustering/input.json` + `1-postures/_provenance.json` |
| `compile-2-clustering.py` | `2-clustering/*.json` + `1-postures/_provenance.json` | `2-clustering/co_occurrence.json` + `2-clustering/consensus_clusters.json` + `3-resolve/input.json` |
| `compile-3-resolve.py` | `3-resolve/*.json` + provenance chain | `3-resolve/postures.json` + `4-characters/input.json` |
| `compile-4-characters.py` | `4-characters/*.json` | `4-characters/compiled.json` + `5-elect/input.json` + `4-characters/_provenance.json` |
| `compile-5-elect.py` | `5-elect/*.json` + all provenance | `roster.json` |

---

## Attribution Model

Models never see who proposed what. Attribution flows backward
through the provenance chain and is only visible in compilation
metadata and the final roster.

```
roster.json
  └─ character: Medea
       ├─ posture: "The Avenger" (SLOT-07)
       │    ├─ raw postures: POSTURE-014, POSTURE-067, POSTURE-089
       │    │    ├─ POSTURE-014 proposed by: claude (Phase 1)
       │    │    ├─ POSTURE-067 proposed by: gpt (Phase 1)
       │    │    └─ POSTURE-089 proposed by: gemini (Phase 1)
       │    ├─ clustered together by: claude, gpt, deepseek, gemini (Phase 2)
       │    └─ validated as single posture by: all 5 (Phase 3)
       ├─ proposed for this slot by: claude (#1), gpt (#2), grok (#1) (Phase 4)
       └─ auto-locked (3/5 consensus) (Phase 4)
```

---

## Why This Process

**Posture-first selection.** Characters are not selected for fame
or cultural weight. They are selected because their voice matches
a specific rhetorical mode that the graph needs. The postures are
defined before characters are even considered, preventing the
"greatest hits" bias of direct character voting.

**Structural diversity guaranteed.** Each of the 13 characters
fills a different posture slot. The roster cannot collapse into
adjacent textures because the categories themselves are defined
by maximum distinguishability.

**Emergent taxonomy.** The 13 postures are not imposed by the
curator. They emerge from 5 independent proposals, clustered by
co-occurrence analysis, and refined through consensus. The taxonomy
is something the machines found, not something the human assumed.

**Collision-optimized.** The postures are designed around what
happens at fragment boundaries — when one voice stops and another
starts. This is the fundamental unit of the exquisite corpse.
Adjacent fragments from different postures should create tonal
whiplash that rewards curation.

**Full provenance.** Every decision traces backward through the
chain. The final roster shows not just who was selected, but how
the category they fill was discovered, which models proposed it,
which models agreed on the grouping, and which models championed
the character. The archaeology of selection is itself content.

---

## The Meta Point

This process IS Slopism:
- AI generates raw material (postures, characters, votes)
- Blind evaluation produces honest assessment
- Co-occurrence analysis surfaces what the training data
  genuinely organizes into
- Human curator makes final calls only where consensus fails
- The result is something none made alone
- Process is documented and transparent
- The selection is the creative work