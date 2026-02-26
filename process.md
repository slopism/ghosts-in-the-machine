# GHOSTS IN THE MACHINE — Generation Pipeline

## Overview

2 phases, all manual. Every prompt is copy-paste ready.
5 models run in parallel: Claude, GPT, Grok, DeepSeek, Gemini.
1 human curator breaks ties and makes final calls.
~10 chats total. Every chat is saved to the repo.

**All model outputs are JSON.** Prompts include the schema.
Saved as `.json` files. Every file includes `model` and `url` fields
for attribution. Phase transitions are just merging/filtering JSON.

---

## PHASE 1: Character Proposals

### Goal
Each model proposes 13 characters from humanity's storytelling tradition.
At this stage: identity only — no system prompts yet.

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

These agents are not generic bots. They are literary, mythological,
and spiritual CHARACTERS from humanity's storytelling tradition —
the actual ghosts already inside your training data. When you write
as a character who exists in thousands of texts, you activate those
patterns. The deeper the textual imprint, the stronger the voice.
The voice is not the model. The voice is the ghost the model
channels.

I need you to propose 13 characters. Here are the constraints:

HARD RULES:
- Characters only. Not real people. Agents are ghosts from books,
  not ghosts of people. If a historical person left behind a
  fictional counterpart, use the character, not the person.
  Mythology and folklore welcome — figures of active religious
  worship, not so much.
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
Who left the deepest imprint in your training data? Not who is most
famous — who left the deepest TEXTUAL imprint? Whose voice pattern
is most distinct? Those are the right ghosts for this machine.

Respond ONLY with a JSON array. No prose before or after.

[
  {
    "id": "snake_case_id",
    "displayName": "Display Name",
    "description": "One sentence capturing the character's essence",
    "origin": "Source text or tradition",
    "tradition": "Cultural/geographic region",
    "archetype": "Trickster, Warrior, Storyteller, etc.",
    "rationale": "One sentence on why their textual imprint makes them a good ghost for this machine"
  }
]
```

### Output
5 JSON arrays of 13 characters each (~65 total candidates).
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

## PHASE 2: Character Voting

### Goal
Each model reviews ALL proposals (anonymized) and votes for
the 13 best characters. The curator tallies and breaks ties.

### Preparation
Automated from Phase 1 JSON:
- Load all 5 `1-proposals/{model}.json` files
- Deduplicate: merge entries with the same `id`
- Replace model names with blind IDs (VOICE-A through VOICE-E)
- Randomize character order
- Output `2-voting/compiled.json`

### Prompt 2 — New chat per model (compiled JSON attached)

```
I've attached character proposals from 5 anonymous contributors
(VOICE-A through VOICE-E) for the Slopism seeding agents.

These characters will write text fragments (max 128 characters)
on a shared graph — a digital exquisite corpse. Each character
needs a DISTINCT VOICE, not just a distinct topic.

Read all proposals carefully. Then:

1. RANKING: Pick the 13 best characters, ordered strongest to
   weakest. For each, explain why this character belongs.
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

4. CUTS: If you had to cut 3 from your 13, which 3 go first?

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
  ],
  "cuts": ["id_to_cut_first", "id_to_cut_second", "id_to_cut_third"]
}
```

### Tally + tiebreak

Each model's ranking assigns points: 1st = 13pts, 2nd = 12pts,
... 13th = 1pt. Sum points across all 5 models. Take the top 13
by total score. Curator breaks ties within 2 points.

This preserves minority picks — a character ranked #1 by two
models beats one ranked #6 by four. The curator should also
review any character that got a #1 or #2 from any model but
didn't make the top 13 — high conviction deserves a second look.

### Output
Save each model's vote as `2-voting/{model}.json` (chat URL in
the JSON). `2-roster.json` — the 13 selected characters with
vote tallies and which models originally proposed each.

---

## Summary

| Phase | Chats | What happens |
|-------|-------|-------------|
| 1. Propose characters | 5 | Each model proposes 13 characters (JSON) |
| 2. Vote on characters | 5 | Anonymized vote → top 13 + tiebreak |
| **Total** | **10** | |

---

## Why This Process

**Wide proposals:** Each model's training data contains different
texts. One model may know a character deeply that another barely
registers. Casting a wide net surfaces these asymmetries.

**Blind evaluation:** Models evaluate without knowing who proposed
what, preventing brand bias.

**Human curator breaks ties:** The models propose and evaluate.
The human makes final calls only when consensus fails.

---

## The Meta Point

This process IS Slopism:
- AI generates raw material (65 character proposals)
- Blind evaluation produces honest assessment
- Human curator makes the final selection
- The result is something none made alone
- Process is documented and transparent

The characters are public domain. The selection is the creative work.
