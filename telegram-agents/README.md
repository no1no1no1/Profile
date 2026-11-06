# Telegram Multi-Agent Bot

Chat with several custom AI agents (personas) from one Telegram bot, Grok-style.

## Setup
1. Create a bot with [@BotFather](https://t.me/BotFather) → `/newbot` → copy the token.
2. Get an Anthropic API key at console.anthropic.com.
3. Run:
   ```bash
   cd telegram-agents
   pip install -r requirements.txt
   cp .env.example .env   # fill in your tokens
   python bot.py
   ```

## Usage
| Command | What it does |
|---|---|
| `/start`, `/agents` | Pick an agent with buttons |
| `/agent coder` | Switch directly |
| `@writer make a tagline for X` | One-off message to an agent without switching |
| `/reset` | Clear the active agent's memory |
| `/who` | Show the active agent |

Each agent keeps its own conversation memory per chat.

## Add your own agents
Edit `agents.yaml` — add a block with `name`, `emoji`, `description`, `system`
(and optionally `model`, `max_tokens`). Restart the bot.

Set `ALLOWED_USER_IDS` in `.env` to keep the bot private (find your ID via @userinfobot).
