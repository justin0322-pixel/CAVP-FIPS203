#!/usr/bin/env bash
# PreToolUse guard: block Edit/Write/MultiEdit to red-line paths.
# Red lines come from CLAUDE.md: oracle integrity, pinned vectors, sandbox config.
# Exit 2 = block (stderr is shown to Claude as the reason). Exit 0 = allow.
#
# >>> Adjust the path patterns below to match your actual repo layout. <<<
set -uo pipefail

INPUT=$(cat)
FILE=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // .tool_input.path // empty')
[[ -z "$FILE" ]] && exit 0

# Protected directories (substring match)
PROTECTED_DIRS=(
  "oracle/"          # py-acvp-pqc integration — ground truth, read-only
  "vectors/pinned/"  # version-pinned KAT vectors
  "sandbox/"         # nsjail + seccomp configuration
)

# Protected file suffixes
PROTECTED_FILES=(
  "nsjail.cfg"
  ".seccomp"
  "vectors.lock"     # vector pin manifest / hashes
)

for d in "${PROTECTED_DIRS[@]}"; do
  if [[ "$FILE" == *"$d"* ]]; then
    echo "BLOCKED (red line): '$FILE' is under a protected path ('$d')." >&2
    echo "Oracle / pinned vectors / sandbox config must NOT be edited by the agent." >&2
    echo "If this change is genuinely required, a human must do it via the documented procedure." >&2
    exit 2
  fi
done

for f in "${PROTECTED_FILES[@]}"; do
  if [[ "$FILE" == *"$f" ]]; then
    echo "BLOCKED (red line): '$FILE' matches a protected file ('$f'). This is human-only configuration." >&2
    exit 2
  fi
done

exit 0
