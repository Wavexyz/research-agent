#!/usr/bin/env bash
# Research Agent installer
# Detects Claude Code, Codex, Antigravity and Hermes, asks where to install,
# installs the agent, and offers to connect the Parallel + Treg MCP servers
# (plus the optional DeepWiki server for GitHub repo research).
#
#   curl -fsSL https://raw.githubusercontent.com/Wavexyz/research-agent/main/install.sh | bash
#
# Options:
#   --all                 install into every detected tool, no menu
#   --only LIST           comma list: claude,codex,antigravity,hermes
#   --yes                 answer "yes" to MCP setup prompts
#   --no-mcp              skip MCP checks / setup
#   --source DIR          install from a local checkout instead of GitHub
#   --ref REF             git branch or tag to download (default: main)
#   -h, --help            show this help
set -euo pipefail

REPO="Wavexyz/research-agent"
REF="main"
SOURCE_DIR=""
MODE=""          # "", all, only
ONLY=""
ASSUME_YES=0
SKIP_MCP=0

PARALLEL_URL="https://mcp.parallel.ai/mcp"
TREG_URL="https://treg.to/mcp/"
DEEPWIKI_URL="https://mcp.deepwiki.com/mcp"

# ---------- output helpers ----------
if [ -t 1 ]; then
  B=$'\033[1m'; G=$'\033[32m'; Y=$'\033[33m'; R=$'\033[31m'; D=$'\033[2m'; N=$'\033[0m'
else
  B=""; G=""; Y=""; R=""; D=""; N=""
fi
say()  { printf '%s\n' "$*"; }
ok()   { printf '%s✔%s %s\n' "$G" "$N" "$*"; }
warn() { printf '%s!%s %s\n' "$Y" "$N" "$*"; }
err()  { printf '%s✘%s %s\n' "$R" "$N" "$*" >&2; }
step() { printf '\n%s%s%s\n' "$B" "$*" "$N"; }

usage() { sed -n '2,16p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'; }

# ---------- args ----------
while [ $# -gt 0 ]; do
  case "$1" in
    --all) MODE="all" ;;
    --only) MODE="only"; ONLY="${2:-}"; shift ;;
    --yes|-y) ASSUME_YES=1 ;;
    --no-mcp) SKIP_MCP=1 ;;
    --source) SOURCE_DIR="${2:-}"; shift ;;
    --ref) REF="${2:-}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) err "Unknown option: $1"; exit 1 ;;
  esac
  shift
done

# ---------- tty for prompts (works under curl | bash) ----------
TTY=""
if [ -r /dev/tty ] && { : < /dev/tty; } 2>/dev/null; then TTY="/dev/tty"; fi

ask() { # ask "question" default(y|n) -> returns 0 for yes
  local q="$1" def="${2:-y}" ans hint
  if [ "$ASSUME_YES" = 1 ]; then return 0; fi
  if [ -z "$TTY" ]; then [ "$def" = y ]; return; fi
  if [ "$def" = y ]; then hint="[Y/n]"; else hint="[y/N]"; fi
  printf '%s %s ' "$q" "$hint" > "$TTY"
  read -r ans < "$TTY" || ans=""
  ans="$(printf '%s' "$ans" | tr '[:upper:]' '[:lower:]')"
  if [ -z "$ans" ]; then ans="$def"; fi
  [ "$ans" = y ] || [ "$ans" = yes ]
}

# ---------- detect ----------
TOOLS="claude codex antigravity hermes"
label() {
  case "$1" in
    claude) echo "Claude Code" ;;
    codex) echo "Codex" ;;
    antigravity) echo "Antigravity" ;;
    hermes) echo "Hermes Agent" ;;
  esac
}
bin_for() {
  case "$1" in
    claude) echo "claude" ;;
    codex) echo "codex" ;;
    antigravity) echo "agy" ;;
    hermes) echo "hermes" ;;
  esac
}
has() { command -v "$(bin_for "$1")" >/dev/null 2>&1; }

say "${B}Research Agent installer${N}"
say "${D}Deep research that checks its claims before you see them. Repo: github.com/$REPO${N}"

step "1. Detecting AI tools"
FOUND=""
for t in $TOOLS; do
  if has "$t"; then ok "$(label "$t") ($(bin_for "$t"))"; FOUND="$FOUND $t"
  else say "  ${D}-$N $(label "$t") not found"; fi
done
FOUND="$(echo "$FOUND" | xargs || true)"
if [ -z "$FOUND" ]; then
  err "None of Claude Code, Codex, Antigravity (agy) or Hermes were found on PATH."
  say "Install one of them first, then re-run this command."
  exit 1
fi

# ---------- choose targets ----------
SELECTED=""
if [ "$MODE" = "all" ]; then
  SELECTED="$FOUND"
elif [ "$MODE" = "only" ]; then
  for t in $(echo "$ONLY" | tr ',' ' '); do
    case "$t" in claude|codex|antigravity|hermes) ;; *) err "Unknown target: $t"; exit 1 ;; esac
    if has "$t"; then SELECTED="$SELECTED $t"; else warn "$(label "$t") not found, skipping"; fi
  done
else
  if [ -z "$TTY" ]; then
    err "No terminal available for the menu. Re-run with --all or --only claude,codex,antigravity,hermes"
    exit 1
  fi
  step "2. Where should the Research Agent be installed?"
  i=0
  for t in $FOUND; do i=$((i+1)); say "  $i) $(label "$t")"; done
  say "  a) All of the above"
  printf 'Choose (e.g. 1,3 or a) [a]: ' > "$TTY"
  read -r choice < "$TTY" || choice=""
  choice="$(printf '%s' "${choice:-a}" | tr '[:upper:]' '[:lower:]' | tr -d ' ')"
  if [ "$choice" = a ] || [ "$choice" = all ]; then
    SELECTED="$FOUND"
  else
    for n in $(echo "$choice" | tr ',' ' '); do
      i=0
      for t in $FOUND; do i=$((i+1)); if [ "$i" = "$n" ]; then SELECTED="$SELECTED $t"; fi; done
    done
  fi
fi
SELECTED="$(echo "$SELECTED" | xargs || true)"
if [ -z "$SELECTED" ]; then err "Nothing selected."; exit 1; fi
say "Installing into: $(for t in $SELECTED; do printf '%s, ' "$(label "$t")"; done | sed 's/, $//')"

# ---------- fetch source ----------
CLEANUP=""
if [ -n "$SOURCE_DIR" ]; then
  SRC="$(cd "$SOURCE_DIR" && pwd)"
else
  step "Downloading $REPO@$REF"
  TMP="$(mktemp -d 2>/dev/null || mktemp -d -t research-agent)"
  CLEANUP="$TMP"
  curl -fsSL "https://codeload.github.com/$REPO/tar.gz/$REF" | tar -xz -C "$TMP"
  SRC="$(find "$TMP" -mindepth 1 -maxdepth 1 -type d | head -1)"
fi
trap '[ -n "$CLEANUP" ] && rm -rf "$CLEANUP"' EXIT
[ -f "$SRC/install.sh" ] || { err "Could not find the repo contents at $SRC"; exit 1; }

NEXT_STEPS=""
FAILED=""
note() { NEXT_STEPS="$NEXT_STEPS
  - $*"; }

LOG="$(mktemp 2>/dev/null || mktemp -t research-agent-log)"
run() { # run "<description>" cmd args... ; shows the tool's own error on failure
  local desc="$1"; shift
  if "$@" >"$LOG" 2>&1; then return 0; fi
  err "$desc failed:"
  sed 's/^/    /' "$LOG" | tail -15 >&2
  return 1
}

mcp_prompt() { # mcp_prompt "<tool label>" "<server>"
  ask "  $1 has no $2 MCP server. Add it now?" y
}

deepwiki_prompt() { # deepwiki_prompt "<tool label>"
  ask "  Optional: add DeepWiki (free, no sign-in) so $1 can research GitHub repos?" y
}

# ---------- Claude Code ----------
install_claude() {
  step "Claude Code"
  local mp_src="$REPO"
  if [ -n "$SOURCE_DIR" ]; then mp_src="$SRC"; fi
  if claude plugin marketplace list 2>/dev/null | grep -q "research-agent"; then
    claude plugin marketplace remove research-agent >/dev/null 2>&1 || true
  fi
  run "Adding the research-agent marketplace" claude plugin marketplace add "$mp_src" || return 1
  if ! claude plugin install research-agent@research-agent >"$LOG" 2>&1; then
    run "Installing the research-agent plugin" claude plugin update research-agent@research-agent || return 1
  fi
  ok "Plugin research-agent installed (skill + research-agent, research-verifier, research-judge agents)"

  if [ "$SKIP_MCP" = 0 ]; then
    local list; list="$(claude mcp list 2>/dev/null || true)"
    if echo "$list" | grep -qi "parallel"; then ok "Parallel MCP found"
    elif mcp_prompt "Claude Code" "Parallel"; then
      run "Adding Parallel" claude mcp add --scope user --transport http parallel "$PARALLEL_URL" && ok "Parallel MCP added"
    else warn "Skipped Parallel (required for research)"; fi
    if echo "$list" | grep -qi "treg"; then ok "Treg MCP found"
    elif mcp_prompt "Claude Code" "Treg"; then
      run "Adding Treg" claude mcp add --scope user --transport http treg "$TREG_URL" && ok "Treg MCP added"
      note "Claude Code: start 'claude', run /mcp → treg → Authenticate (one-time sign-in)."
    else warn "Skipped Treg"; fi
    if echo "$list" | grep -qi "deepwiki"; then ok "DeepWiki MCP found (optional)"
    elif deepwiki_prompt "Claude Code"; then
      run "Adding DeepWiki" claude mcp add --scope user --transport http deepwiki "$DEEPWIKI_URL" && ok "DeepWiki MCP added"
    else say "  ${D}-$N Skipped DeepWiki (optional)"; fi
  fi
  note "Claude Code: run 'claude --agent research-agent:research-agent', or type /research-agent:research-agent <question> in any session."
}

# ---------- Codex ----------
install_codex() {
  step "Codex"
  local home="${CODEX_HOME:-$HOME/.codex}"
  mkdir -p "$home/skills" "$home/agents" || return 1
  rm -rf "$home/skills/research-agent"
  run "Copying the Codex skill" cp -R "$SRC/codex/skills/research-agent" "$home/skills/research-agent" || return 1
  run "Copying the Codex agents" cp "$SRC/codex/agents/research_verifier.toml" "$SRC/codex/agents/research_judge.toml" "$home/agents/" || return 1
  ok "Skill installed to $home/skills/research-agent"
  ok "Agents installed to $home/agents (research_verifier, research_judge)"

  if [ "$SKIP_MCP" = 0 ]; then
    local list; list="$(codex mcp list 2>/dev/null || true)"
    if echo "$list" | grep -qi "parallel"; then ok "Parallel MCP found"
    elif mcp_prompt "Codex" "Parallel"; then
      run "Adding Parallel" codex mcp add parallel --url "$PARALLEL_URL" && ok "Parallel MCP added"
    else warn "Skipped Parallel (required for research)"; fi
    if echo "$list" | grep -qi "treg"; then ok "Treg MCP found"
    elif mcp_prompt "Codex" "Treg"; then
      say "  A browser window opens for the Treg sign-in…"
      if codex mcp add treg --url "$TREG_URL" < "${TTY:-/dev/null}"; then ok "Treg MCP added"
      else warn "Treg sign-in did not finish. Run: codex mcp login treg"; fi
    else warn "Skipped Treg"; fi
    if echo "$list" | grep -qi "deepwiki"; then ok "DeepWiki MCP found (optional)"
    elif deepwiki_prompt "Codex"; then
      run "Adding DeepWiki" codex mcp add deepwiki --url "$DEEPWIKI_URL" && ok "DeepWiki MCP added"
    else say "  ${D}-$N Skipped DeepWiki (optional)"; fi
  fi
  note "Codex: start 'codex' and type \$research-agent <question> (or just ask for deep research)."
}

# ---------- Antigravity ----------
install_antigravity() {
  step "Antigravity"
  run "Installing the Antigravity plugin" agy plugin install "$SRC/antigravity" || return 1
  mkdir -p "$HOME/.gemini/config/agents"
  cp "$SRC/antigravity/agents/research-agent.md" "$HOME/.gemini/config/agents/research-agent.md" || return 1
  ok "Plugin research-agent installed (skill + 3 agents); main agent added to Custom Agents"

  if [ "$SKIP_MCP" = 0 ]; then
    local list; list="$(agy mcp list 2>/dev/null || true; agy plugin list 2>/dev/null || true)"
    if echo "$list" | grep -qi "parallel"; then ok "Parallel found"
    elif mcp_prompt "Antigravity" "Parallel"; then
      run "Adding Parallel" agy mcp add -t http parallel "$PARALLEL_URL" && ok "Parallel MCP added"
    else warn "Skipped Parallel (required for research)"; fi
    if echo "$list" | grep -qi "treg"; then ok "Treg MCP found"
    elif mcp_prompt "Antigravity" "Treg"; then
      run "Adding Treg" agy mcp add -t http treg "$TREG_URL" && ok "Treg MCP added"
      note "Antigravity: open Plugins → MCP Servers → treg → Authenticate (one-time sign-in)."
    else warn "Skipped Treg"; fi
    if echo "$list" | grep -qi "deepwiki"; then ok "DeepWiki MCP found (optional)"
    elif deepwiki_prompt "Antigravity"; then
      run "Adding DeepWiki" agy mcp add -t http deepwiki "$DEEPWIKI_URL" && ok "DeepWiki MCP added"
    else say "  ${D}-$N Skipped DeepWiki (optional)"; fi
  fi
  note "Antigravity: restart the app, then pick 'research-agent' in the agent selector or type /research-agent <question>."
}

# ---------- Hermes ----------
install_hermes() {
  step "Hermes Agent"
  local name="${RESEARCH_AGENT_HERMES_PROFILE:-research-agent}" force=""
  if hermes profile show "$name" >/dev/null 2>&1; then
    if ask "  A Hermes profile '$name' already exists. Update it? (keeps .env, memory, sessions; replaces SOUL.md, config.yaml including the model choice, and the research skill)" y; then
      force="--force"
    else
      warn "Left the existing '$name' profile unchanged"; return 0
    fi
  fi
  run "Installing the Hermes profile" hermes profile install "$SRC/hermes" --name "$name" -y $force || return 1
  # Also makes a running gateway load the plugin; without it reports are not delivered.
  run "Enabling the checked-report plugin" hermes -p "$name" plugins enable checked-report || return 1
  ok "Profile $name installed"
  note "Hermes: pick a model with 'hermes -p $name model', add PARALLEL_API_KEY to the file shown by 'hermes -p $name config env-path' (optional), and sign in to Treg with 'hermes -p $name mcp test treg'."
  note "Hermes: run 'hermes -p $name'."
}

for t in $SELECTED; do
  case "$t" in
    claude) install_claude || FAILED="$FAILED Claude-Code" ;;
    codex) install_codex || FAILED="$FAILED Codex" ;;
    antigravity) install_antigravity || FAILED="$FAILED Antigravity" ;;
    hermes) install_hermes || FAILED="$FAILED Hermes" ;;
  esac
done
rm -f "$LOG"

if [ -n "$FAILED" ]; then
  step "Finished with errors"
  err "Not installed:$FAILED (see the messages above)"
fi
step "Next steps:"
printf '%s\n' "$NEXT_STEPS"
say ""
say "Ask something like: ${B}Deep-research the current state of open-source browser agents${N}"
say "Working files: research/<topic>/ in your current folder (Hermes: workspace/<topic>/ in the profile folder)."
[ -z "$FAILED" ]
