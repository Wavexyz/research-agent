#!/usr/bin/env bash
# Copy the shared reference docs (source of truth: shared/references) into the Claude Code, Codex and
# Antigravity packages. The Hermes package has its own references.
set -euo pipefail
cd "$(dirname "$0")/.."
for d in claude-code/skills/research-agent codex/skills/research-agent antigravity/skills/research-agent; do
  [ -d "$d" ] || continue
  mkdir -p "$d/references"
  cp shared/references/*.md "$d/references/"
  echo "synced $d/references"
done
