# Install runbook (for Claude Code running on the Mac mini)

You are installing this repo's system on the user's Mac mini. Work step by step, explain each step in one line,
and stop to ask the user only where marked 👤. Never print secret values back.

1. Check: macOS, Apple Silicon, `~/Profile` is this repo (clone `https://github.com/no1no1no1/profile` to `~/Profile` if not).
2. Run `setup/mini.sh`. It needs sudo for `pmset`. 👤 Ask the user to type their password in the terminal when prompted.
3. Tailscale: `open -a Tailscale`. 👤 The user signs in. Confirm with `tailscale status`.
4. Check `claude` is logged in with the claude.ai account that has the Gmail/Calendar connectors: `claude -p "list my calendar events today"`. If that fails, 👤 the user runs `claude` → `/login`.
5. Optional, later: pair the MacBook (`setup/macbook.sh` there).

Finish with a checklist of what works and what's still pending.
