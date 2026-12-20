#!/usr/bin/env bash
set -euo pipefail

# Keep the same presentation as the local Wiki tour:
#   glow PAGE.md | pv -qL 80 | lolcat
# The caller supplies the pseudo-terminal dimensions and environment.

shopt -s nullglob
pages=( *.md )

if (( ${#pages[@]} == 0 )); then
  echo "No Markdown pages found in the Wiki checkout." >&2
  exit 1
fi

export TERM="${TERM:-xterm-256color}"
export COLORTERM="${COLORTERM:-truecolor}"

for page in "${pages[@]}"; do
  clear
  glow "$page" | pv -qL "${PV_RATE:-80}" | lolcat
  sleep "${PAGE_PAUSE:-1}"
done

clear
