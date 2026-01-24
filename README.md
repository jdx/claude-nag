# claude-nag

Progressive notification escalation for Claude Code. Starts silent, gets louder.

## The Problem

You walk away from your computer. Claude is waiting for input. You don't know.

## The Solution

When Claude needs your attention, `claude-nag` starts a timer:
- First 45 seconds: silence (you're probably still there)
- After 45s: soft ping (25% volume)
- After 75s: medium ping (40% volume)
- After 95s: louder ping (60% volume)
- After 110s: loud ping (80% volume)
- After 115s+: max volume every 5 seconds until you respond

## Installation

1. Initialize the config:
```bash
python3 ~/src/claude-nag/nag.py init
```

2. Add hooks to your Claude Code settings (`~/.claude/settings.json`):
```json
{
  "hooks": {
    "Notification": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "~/src/claude-nag/hooks/start-nag.sh"
          }
        ]
      }
    ],
    "PreToolUse": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "~/src/claude-nag/hooks/stop-nag.sh"
          }
        ]
      }
    ]
  }
}
```

## Manual Usage

```bash
# Start nagging (runs in background)
python3 ~/src/claude-nag/nag.py start

# Stop nagging
python3 ~/src/claude-nag/nag.py stop

# Check status
python3 ~/src/claude-nag/nag.py status

# Run in foreground (for testing)
python3 ~/src/claude-nag/nag.py start -f
```

## Configuration

Edit `~/.config/claude-nag/config.json`:

```json
{
  "sound": "/System/Library/Sounds/Ping.aiff",
  "tiers": [
    [45, 0, null],
    [30, 25, "Claude is waiting..."],
    [20, 40, "Claude needs your attention"],
    [15, 60, "Claude is still waiting!"],
    [10, 80, "Hey! Claude needs you!"],
    [5, 100, "CLAUDE NEEDS YOUR INPUT!"]
  ],
  "max_notifications": 50
}
```

Each tier is `[delay_seconds, volume_percent, notification_message]`.

### Custom Sounds

Use any audio file macOS can play:
```json
{
  "sound": "/path/to/your/sound.mp3"
}
```

Built-in macOS sounds are in `/System/Library/Sounds/`:
- `Ping.aiff` (default)
- `Glass.aiff`
- `Submarine.aiff`
- `Hero.aiff`
- etc.

## How It Works

1. Claude Code's `Notification` hook fires when Claude needs user input
2. `start-nag.sh` launches the nag daemon in background
3. Daemon waits through escalating tiers, playing sounds + showing notifications
4. When you interact with Claude, `PreToolUse` hook fires
5. `stop-nag.sh` kills the daemon

## Platform Support

- **macOS**: Full support (afplay + osascript)
- **Linux**: Should work (paplay + notify-send) but untested
