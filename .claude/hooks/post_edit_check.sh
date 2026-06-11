#!/usr/bin/env bash
# PostToolUse: fast lint + typecheck on the edited file; run the KAT self-test
# when a correctness-critical file was touched.
#
# NOTE: PostToolUse runs AFTER the edit, so it cannot undo. But a non-zero exit /
# stderr is surfaced to Claude as feedback, so it self-corrects on the next step.
set -uo pipefail

INPUT=$(cat)
FILE=$(printf '%s' "$INPUT" | jq -r '.tool_input.file_path // .tool_input.path // empty')
[[ -z "$FILE" || ! -f "$FILE" ]] && exit 0

# Only act on Python files
case "$FILE" in
  *.py) ;;
  *) exit 0 ;;
esac

status=0

# 1) Lint + format (fast, auto-fix)
if command -v ruff >/dev/null 2>&1; then
  ruff check --fix "$FILE" || status=1
  ruff format "$FILE" >/dev/null 2>&1 || true
fi

# 2) Type check the edited file
if command -v mypy >/dev/null 2>&1; then
  mypy --follow-imports=silent "$FILE" || status=1
fi

# 3) KAT self-test — only when a correctness-critical area changed.
#    This guards "who validates the validator": confirm the judge still judges
#    a known-good SUT as PASS and a known-broken SUT as FAIL.
case "$FILE" in
  *conformance*|*comparator*|*compare*|*inject*|*oracle*|*adjudicat*|*kat*)
    if [[ -f tests/selftest_kat.py ]]; then
      echo "Correctness-critical file edited; running KAT self-test..." >&2
      pytest -q tests/selftest_kat.py || status=1
    fi
    ;;
esac

exit $status
