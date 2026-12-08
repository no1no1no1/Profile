#!/usr/bin/env bash
# Mac mini bootstrap: always-on agent server. Safe to re-run.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"

command -v brew >/dev/null || /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install git gh node tmux mosh jq
brew install --cask tailscale || true
command -v claude >/dev/null || npm install -g @anthropic-ai/claude-code

# Never sleep, restart after power loss
sudo pmset -a sleep 0 disksleep 0 displaysleep 10 autorestart 1 womp 1
sudo systemsetup -setremotelogin on 2>/dev/null || true

mkdir -p ~/work ~/.claude ~/bin
ln -sf "$REPO/bin/agent" ~/bin/agent
"$REPO/setup/link-claude.sh"

echo "Done. Next: open Tailscale and sign in."
