#!/bin/bash
# Hook script: Start nagging when Claude needs input
# Used by: Notification hook

SCRIPT_DIR="$(dirname "$(dirname "$(realpath "$0")")")"
python3 "$SCRIPT_DIR/nag.py" start 2>/dev/null &
