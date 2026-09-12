#!/usr/bin/env bash
# Optional sequential probe for repositories using npm test -- <file>.
# Requires Bash 3.2+, npm, find, and mktemp. On Windows use Git Bash or WSL.
# Run from an isolated test checkout. Read root-cause-tracing.md before use.
# Exit 0: commands succeeded without the target; 1: target appeared; 2: inconclusive.

set -euo pipefail

if [ "$#" -ne 2 ] || [ -z "$1" ] || [ -z "$2" ]; then
  echo "Usage: bash $0 <file_or_directory_to_check> <test_pattern>" >&2
  exit 2
fi

POLLUTION_CHECK="$1"
TEST_PATTERN="${2#./}"

if [ -e "$POLLUTION_CHECK" ] || [ -L "$POLLUTION_CHECK" ]; then
  echo "Target already exists; use a clean isolated fixture: $POLLUTION_CHECK" >&2
  exit 2
fi

if ! command -v npm > /dev/null 2>&1; then
  echo "npm is required; adapt the helper to the repository's test runner." >&2
  exit 2
fi

TEST_LIST=$(mktemp) || exit 2
trap 'rm -f "$TEST_LIST"' EXIT

# Also match zero directory levels for patterns such as src/**/*.test.ts.
if ! find . -type f \( -path "./$TEST_PATTERN" -o -path "./${TEST_PATTERN//\*\*\//}" \) -print0 > "$TEST_LIST"; then
  echo "Could not enumerate test files." >&2
  exit 2
fi

COUNT=0
FAILED=0
while IFS= read -r -d '' TEST_FILE; do
  COUNT=$((COUNT + 1))
  echo "[$COUNT] Testing: $TEST_FILE"

  if npm test -- "$TEST_FILE" > /dev/null 2>&1; then
    TEST_STATUS=0
  else
    TEST_STATUS=$?
    FAILED=$((FAILED + 1))
    echo "Test command exited with status $TEST_STATUS: $TEST_FILE" >&2
  fi

  if [ -e "$POLLUTION_CHECK" ] || [ -L "$POLLUTION_CHECK" ]; then
    echo "Target appeared after test: $TEST_FILE"
    echo "Created: $POLLUTION_CHECK"
    echo "Inspect this test with the normal runner to confirm the cause."
    exit 1
  fi
done < "$TEST_LIST"

if [ "$COUNT" -eq 0 ]; then
  echo "No test files matched: $TEST_PATTERN" >&2
  exit 2
fi

if [ "$FAILED" -gt 0 ]; then
  echo "Target did not appear, but $FAILED test command(s) failed; result is inconclusive." >&2
  exit 2
fi

echo "Target did not appear during $COUNT successful test command(s)."
