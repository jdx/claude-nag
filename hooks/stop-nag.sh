#!/bin/bash
# Hook script: Stop nagging when user responds
# Used by: PreToolUse hook (user has given input)

SCRIPT_DIR="$(dirname "$(dirname "$(realpath "$0")")")"
python3 "$SCRIPT_DIR/nag.py" stop 2>/dev/null || true
