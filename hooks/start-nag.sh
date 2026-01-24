#!/bin/bash
# Hook script: Start nagging when Claude needs input
# Used by: Notification hook

SCRIPT_DIR="$(dirname "$(dirname "$(realpath "$0")")")"

# Read JSON from stdin and extract project name from cwd
INPUT=$(cat 2>/dev/null || true)
CWD=$(echo "$INPUT" | jq -r '.cwd // empty' 2>/dev/null || true)
PROJECT=$(basename "$CWD" 2>/dev/null || true)

if [ -n "$PROJECT" ]; then
    python3 "$SCRIPT_DIR/nag.py" start --project "$PROJECT" 2>/dev/null &
else
    python3 "$SCRIPT_DIR/nag.py" start 2>/dev/null &
fi
exit 0
