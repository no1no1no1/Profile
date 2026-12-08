# Agostino Iacone: CTO @ [novia.solutions](https://novia.solutions)

How I work: many Claude Code agents in parallel on an always-on Mac mini, steered from my MacBook or phone.

```
 iPhone ──Claude app (Remote Control)──┐
                                       ▼
 MacBook ──Tailscale + mosh──▶ Mac mini (always on)
  cockpit                       ├─ tmux "agents": 1 worktree + 1 claude per task
                                └─ Remote Control: drive any session from the phone
```

Guardrails: email is drafts only, no merges/deploys, no spending.

## Setup
1. **Mac mini:** `git clone` this repo to `~/Profile`, run `setup/mini.sh`.
2. **Claude:** run `claude` once on the mini and log in with the claude.ai account that has the Gmail/Calendar/GitHub connectors. Turn on Remote Control.
3. **MacBook:** `setup/macbook.sh`. Name the mini `mini` in Tailscale; after that, `mini` attaches to the agent server.
4. **iPhone:** install Tailscale and the Claude app, with notifications on.

## Daily use
```bash
agent new ~/work/novia-app "add stripe webhook retries"   # worktree + tmux + claude
agent ls
```
Inside Claude: `/ship`, `/review-pr 123`.

## Layout
`setup/` bootstrap · `claude/` global CLAUDE.md, settings, skills · `bin/` agent launcher
