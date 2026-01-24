#!/usr/bin/env python3
"""
claude-nag: Progressive notification escalation for Claude Code.

Starts quiet, gets progressively louder and more frequent until you respond.
Uses exponential backoff in reverse - intervals decrease over time.
"""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

# Default escalation tiers: (delay_seconds, volume_percent, message)
DEFAULT_TIERS = [
    (60, 15, "Claude is waiting..."),
    (60, 30, "Claude is waiting..."),
    (60, 50, "Claude needs your attention"),
    (60, 70, "Claude needs your attention"),
    (60, 85, "Hey! Claude needs you!"),
    (60, 100, "CLAUDE NEEDS YOUR INPUT!"),
]

CONFIG_PATH = Path.home() / ".config" / "claude-nag" / "config.json"
STATE_FILE = Path.home() / ".config" / "claude-nag" / "nag.state"
DEFAULT_SOUND = "/System/Library/Sounds/Ping.aiff"


def load_config():
    """Load configuration from file, or return defaults."""
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH) as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass

    return {
        "sound": DEFAULT_SOUND,
        "tiers": DEFAULT_TIERS,
        "max_notifications": 6,  # 6 pings, each 60s apart, getting louder
    }


def save_state(project: str = None):
    """Save current PID and project to state file."""
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    state = {"pid": os.getpid(), "project": project}
    STATE_FILE.write_text(json.dumps(state))


def load_state() -> dict:
    """Load state from file."""
    if STATE_FILE.exists():
        try:
            return json.loads(STATE_FILE.read_text())
        except (json.JSONDecodeError, IOError):
            pass
    return {}


def clear_state():
    """Remove state file."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()


def play_sound(sound_path: str, volume: int):
    """Play a sound at the specified volume (0-100) on macOS."""
    if volume <= 0:
        return

    # afplay volume is 0-1 (but can go higher for amplification)
    vol = volume / 100.0
    try:
        subprocess.run(
            ["afplay", "-v", str(vol), sound_path],
            check=False,
            capture_output=True,
        )
    except FileNotFoundError:
        # afplay not available (not macOS), try paplay for Linux
        try:
            # paplay uses 0-65536 for volume
            pa_vol = int((volume / 100.0) * 65536)
            subprocess.run(
                ["paplay", f"--volume={pa_vol}", sound_path],
                check=False,
                capture_output=True,
            )
        except FileNotFoundError:
            pass


CLAUDE_ICON = "/Applications/Claude.app/Contents/Resources/electron.icns"


def get_notification_group(project: str = None) -> str:
    """Get notification group ID, optionally scoped to project."""
    if project:
        return f"claude-nag-{project}"
    return "claude-nag"


def send_notification(title: str, message: str, project: str = None):
    """Send a desktop notification using terminal-notifier (macOS) or notify-send (Linux)."""
    try:
        cmd = [
            "terminal-notifier",
            "-title", title,
            "-message", message,
            "-group", get_notification_group(project),
        ]
        if Path(CLAUDE_ICON).exists():
            cmd.extend(["-appIcon", CLAUDE_ICON])
        subprocess.run(cmd, check=False, capture_output=True)
    except FileNotFoundError:
        # Fall back to notify-send for Linux
        try:
            subprocess.run(
                ["notify-send", title, message],
                check=False,
                capture_output=True,
            )
        except FileNotFoundError:
            pass


def clear_notifications(project: str = None):
    """Clear claude-nag notifications from Notification Center."""
    try:
        subprocess.run(
            ["terminal-notifier", "-remove", get_notification_group(project)],
            check=False,
            capture_output=True,
        )
    except FileNotFoundError:
        pass


def handle_signal(signum, frame):
    """Handle termination signals gracefully."""
    state = load_state()
    clear_notifications(state.get("project"))
    clear_state()
    sys.exit(0)


def nag(config: dict, reason: str = "input", project: str = None):
    """Main nagging loop with escalating notifications."""
    signal.signal(signal.SIGTERM, handle_signal)
    signal.signal(signal.SIGINT, handle_signal)

    save_state(project)

    tiers = config.get("tiers", DEFAULT_TIERS)
    sound = config.get("sound", DEFAULT_SOUND)
    max_notifications = config.get("max_notifications", 50)

    # Build notification title with project name if available
    title = "Claude Code"
    if project:
        title = f"Claude Code - {project}"

    notification_count = 0
    current_tier = 0

    try:
        while notification_count < max_notifications:
            tier = tiers[min(current_tier, len(tiers) - 1)]
            delay, volume, message = tier

            # Wait for this tier's delay
            time.sleep(delay)

            # Play sound and show notification
            play_sound(sound, volume)

            if message:
                send_notification(title, message, project)
                notification_count += 1

            # Move to next tier (stays at last tier if maxed out)
            if current_tier < len(tiers) - 1:
                current_tier += 1

    finally:
        clear_state()


def stop():
    """Stop any running nag process and clear notifications."""
    state = load_state()
    project = state.get("project")
    clear_notifications(project)

    if state.get("pid"):
        try:
            os.kill(state["pid"], signal.SIGTERM)
            print(f"Stopped nag process {state['pid']}")
        except (ProcessLookupError, PermissionError) as e:
            print(f"Could not stop process: {e}")
        finally:
            clear_state()
    else:
        print("No nag process running")


def status():
    """Check if nag is currently running."""
    state = load_state()
    pid = state.get("pid")

    if pid:
        try:
            # Check if process exists
            os.kill(pid, 0)
            project = state.get("project", "unknown")
            print(f"Nag is running (PID: {pid}, project: {project})")
            return True
        except (ProcessLookupError):
            clear_state()

    print("Nag is not running")
    return False


def init_config():
    """Create default configuration file."""
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)

    default_config = {
        "sound": DEFAULT_SOUND,
        "tiers": DEFAULT_TIERS,
        "max_notifications": 50,
    }

    with open(CONFIG_PATH, "w") as f:
        json.dump(default_config, f, indent=2)

    print(f"Created config at {CONFIG_PATH}")
    print("Edit this file to customize sounds, timing, and volume levels.")


def main():
    parser = argparse.ArgumentParser(
        description="Progressive notification escalation for Claude Code"
    )
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # Start command
    start_parser = subparsers.add_parser("start", help="Start nagging")
    start_parser.add_argument(
        "--reason",
        default="input",
        help="Reason for nagging (e.g., 'question', 'plan', 'permission')"
    )
    start_parser.add_argument(
        "--project",
        default=None,
        help="Project name to show in notifications"
    )
    start_parser.add_argument(
        "--foreground", "-f",
        action="store_true",
        help="Run in foreground instead of daemonizing"
    )

    # Stop command
    subparsers.add_parser("stop", help="Stop nagging")

    # Status command
    subparsers.add_parser("status", help="Check if nagging")

    # Init command
    subparsers.add_parser("init", help="Create default config file")

    args = parser.parse_args()

    if args.command == "start":
        # Stop any existing nag first
        if STATE_FILE.exists():
            stop()

        config = load_config()

        if args.foreground:
            nag(config, args.reason, args.project)
        else:
            # Daemonize
            pid = os.fork()
            if pid > 0:
                # Parent exits
                print(f"Started nag daemon (PID: {pid})")
                sys.exit(0)
            else:
                # Child continues
                os.setsid()
                nag(config, args.reason, args.project)

    elif args.command == "stop":
        stop()

    elif args.command == "status":
        sys.exit(0 if status() else 1)

    elif args.command == "init":
        init_config()

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
