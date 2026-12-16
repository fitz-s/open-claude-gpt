#!/usr/bin/env bash
# Install the Gemini research lane: a separate skill (gemini-consult) and a separate launchd sender.
# It never touches the ChatGPT lane (chatgpt-consult, com.open-claude-gpt.daemon) and is opt-in:
# run it only if you want the lane.
#
#   gemini/install.sh             copy the skill into ~/.claude/skills/gemini-consult and start the sender
#   gemini/install.sh --hook      also add a SessionStart hook so every session knows the lane is there
#
# On and off without uninstalling: `gc.py off` / `gc.py on` (the sender holds queued rounds while off).
#
# Requirements: macOS, the Gemini for Mac app signed in, and Accessibility permission for
# ~/.claude/skills/gemini-consult/scripts/gax (System Settings > Privacy & Security > Accessibility).
# The gax binary is built only when it is missing: Accessibility trust is tied to the exact binary,
# so a rebuild would silently drop it. GC_GAX=/path/to/gax reuses a gax that already has that trust.
set -euo pipefail
LANE="$(cd "$(dirname "$0")" && pwd)"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/gemini-consult"
LABEL="com.open-claude-gpt.gemini"
PLIST="$HOME/Library/LaunchAgents/$LABEL.plist"
PY="${GC_PYTHON:-$(command -v python3)}"
GAX="${GC_GAX:-$DEST/scripts/gax}"

mkdir -p "$DEST/scripts" "$DEST/references"
cp "$LANE/SKILL.md" "$LANE/ACTIVATION.md" "$DEST/"
cp "$LANE/references/"*.md "$DEST/references/"
cp "$LANE/scripts/gc.py" "$LANE/scripts/webcodex_stdio.py" "$LANE/scripts/gax.swift" "$DEST/scripts/"
if [ ! -x "$GAX" ]; then
  echo "• building gax (then grant it Accessibility: $GAX)"
  swiftc -O -o "$GAX" "$DEST/scripts/gax.swift"
fi
echo "• skill installed: $DEST"

mkdir -p "$HOME/Library/LaunchAgents" "$HOME/.local/state"
cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>$LABEL</string>
  <key>ProgramArguments</key><array>
    <string>$GAX</string><string>host</string>
    <string>$PY</string><string>$DEST/scripts/gc.py</string><string>daemon</string>
  </array>
  <key>EnvironmentVariables</key><dict><key>GC_GAX</key><string>$GAX</string></dict>
  <key>RunAtLoad</key><true/><key>KeepAlive</key><true/><key>ThrottleInterval</key><integer>30</integer>
  <key>StandardOutPath</key><string>$HOME/.local/state/gemini-consult.log</string>
  <key>StandardErrorPath</key><string>$HOME/.local/state/gemini-consult.log</string>
</dict></plist>
PL
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
launchctl bootstrap "gui/$(id -u)" "$PLIST"
echo "• sender running: $LABEL (log: ~/.local/state/gemini-consult.log)"
if [ "${1:-}" = "--hook" ]; then "$PY" "$DEST/scripts/gc.py" hook; fi
echo "• switch: $DEST/scripts/gc.py off | on"
echo "• WebCodex (optional): in Gemini, More > Customize > Connectors > Custom > Local MCP, name it"
echo "  webcodex, command: $PY $DEST/scripts/webcodex_stdio.py"
