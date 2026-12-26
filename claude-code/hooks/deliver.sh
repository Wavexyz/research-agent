#!/bin/sh
# Runs for every message, so leave at once unless it holds the report line.
input=$(cat)
case "$input" in
  *"Full checked report: ["*) printf '%s' "$input" | python3 "$(dirname "$0")/deliver.py" ;;
esac
exit 0
