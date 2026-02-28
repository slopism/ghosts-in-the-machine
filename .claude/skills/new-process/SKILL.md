---
name: new-process
description: Start a new process iteration in the agents repo. Finds the current process root tag, increments the minor version, branches from there, and guides through updating process.md.
---

# New Process

## What this does

Creates a new process version branch (v1.0 → v1.1 → v1.2 …) branching from the
current process root. The root is identified by the latest `vX.Y` git tag.

## Run

```bash
bash .claude/skills/new-process/new-process.sh
```

The script will:
1. Find the latest `vX.Y` tag (e.g. `v1.0`)
2. Create branch `v1.1` from that tagged commit
3. Tag the new branch root as `v1.1`
4. Print next steps

## After the script

1. Edit `process.md` — change whatever prompted this iteration (word choices,
   constraints, framing). Keep it minimal: one clear reason per version.

2. Commit the updated process:
   ```bash
   git add process.md && git commit -m "init: v1.1"
   ```

3. Run Phase 1 and Phase 2 as documented in `process.md`.

4. When you have a roster you're satisfied with, tag the endpoint:
   ```bash
   git tag v1.1-end
   ```

## Version semantics

| Digit | Changes when |
|-------|-------------|
| Major (v1 → v2) | Process structure changes — different phases or voting mechanism |
| Minor (v1.0 → v1.1) | Prompt framing changes — different word choices, constraints, or question |

To bump the major version instead, run the script then rename the branch manually.

## See the history

```bash
git log --oneline --decorate --all
git tag --sort=-version:refname
```
