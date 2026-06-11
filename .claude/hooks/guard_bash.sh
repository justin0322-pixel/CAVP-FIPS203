#!/usr/bin/env bash
# PreToolUse guard for Bash: block destructive / red-line commands.
# Exit 2 = block (stderr shown to Claude). Exit 0 = allow.
#
# >>> These are sensible defaults; tune the patterns to your toolchain. <<<
set -uo pipefail

INPUT=$(cat)
CMD=$(printf '%s' "$INPUT" | jq -r '.tool_input.command // empty')
[[ -z "$CMD" ]] && exit 0

# 1) Destructive commands
if printf '%s' "$CMD" | grep -qE 'rm[[:space:]]+-rf|DROP[[:space:]]+TABLE|mkfs|:>[[:space:]]*/'; then
  echo "BLOCKED: destructive command detected. Run it manually if you truly intend to." >&2
  exit 2
fi

# 2) Weakening the sandbox (nsjail / seccomp)
if printf '%s' "$CMD" | grep -qiE 'nsjail.*(--disable|--no-?seccomp|disable_clone_newnet|rlimit.*(=|: )?(inf|hard))'; then
  echo "BLOCKED (red line): command appears to weaken the nsjail/seccomp sandbox." >&2
  echo "Sandbox strength is a human-reviewed invariant (see CLAUDE.md)." >&2
  exit 2
fi

# 3) Ad-hoc vector regeneration / oracle tampering outside the pinning procedure
if printf '%s' "$CMD" | grep -qiE '(regen|--regenerate|rebuild).*(vector|kat)|vector.*(--force|overwrite)'; then
  echo "BLOCKED (red line): vector (re)generation must follow the documented pinning procedure:" >&2
  echo "generate from the pinned oracle, cross-check with liboqs, re-pin with recorded hash." >&2
  exit 2
fi

exit 0
