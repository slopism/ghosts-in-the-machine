#!/usr/bin/env bash
set -e

# Must be run from the agents/ directory
if [ ! -f "process.md" ]; then
  echo "Error: run this from the agents/ directory" >&2
  exit 1
fi

# Find the latest process version tag (vX.Y)
CURRENT_TAG=$(git tag --sort=-version:refname | grep -E '^v[0-9]+\.[0-9]+$' | head -1)

if [ -z "$CURRENT_TAG" ]; then
  echo "Error: no process version tag found (expected vX.Y format, e.g. v1.0)" >&2
  exit 1
fi

# Parse major and minor
MAJOR=$(echo "$CURRENT_TAG" | cut -d. -f1 | tr -d 'v')
MINOR=$(echo "$CURRENT_TAG" | cut -d. -f2)

# Increment minor
NEW_MINOR=$((MINOR + 1))
NEW_TAG="v${MAJOR}.${NEW_MINOR}"

# Get the root commit for the current process (the tagged commit)
ROOT_COMMIT=$(git rev-list -n 1 "$CURRENT_TAG")

echo ""
echo "Current process:  $CURRENT_TAG  ($ROOT_COMMIT)"
echo "New branch:       $NEW_TAG"
echo ""

# Bail if branch already exists
if git show-ref --verify --quiet "refs/heads/$NEW_TAG"; then
  echo "Error: branch $NEW_TAG already exists" >&2
  exit 1
fi

# Create and switch to new branch from the process root
git checkout -b "$NEW_TAG" "$ROOT_COMMIT"

# Tag the new root
git tag "$NEW_TAG"

echo "✓ On branch $NEW_TAG (tagged at root)"
echo ""
echo "Next:"
echo "  1. Edit process.md with the new framing"
echo "  2. git add process.md && git commit -m 'init: $NEW_TAG'"
echo "  3. Run phase-1 and phase-2 as documented"
echo "  4. When done: git tag ${NEW_TAG}-end"
echo ""
