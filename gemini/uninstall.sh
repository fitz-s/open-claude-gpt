#!/usr/bin/env bash
# Remove the Gemini research lane: stop its sender and delete its skill. The ChatGPT lane is untouched.
# The exchange folder (/private/tmp/gemini-exchange) is left for macOS to clear.
set -euo pipefail
LABEL="com.open-claude-gpt.gemini"
DEST="${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/gemini-consult"
[ -f "$DEST/scripts/gc.py" ] && python3 "$DEST/scripts/gc.py" hook --remove >/dev/null || true
launchctl bootout "gui/$(id -u)/$LABEL" 2>/dev/null || true
rm -f "$HOME/Library/LaunchAgents/$LABEL.plist"
rm -rf "${CLAUDE_SKILLS_DIR:-$HOME/.claude/skills}/gemini-consult"
echo "Gemini lane removed."
