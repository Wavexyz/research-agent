#!/usr/bin/env bash
# Copy the shared reference docs (source of truth: shared/references) into every agent package.
set -euo pipefail
cd "$(dirname "$0")/.."
for d in claude-code/skills/research-agent codex/skills/research-agent antigravity/skills/research-agent hermes/skills/research/research-agent; do
  [ -d "$d" ] || continue
  mkdir -p "$d/references"
  cp shared/references/*.md "$d/references/"
  echo "synced $d/references"
done
