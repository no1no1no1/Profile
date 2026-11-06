"""Telegram bot that lets you chat with multiple custom AI agents (personas).

Commands:
  /start            welcome + agent picker
  /agents           pick an agent (inline buttons)
  /agent <id>       switch agent directly, e.g. /agent coder
  /reset            clear this agent's memory for this chat
  /who              show the active agent
  @<id> message     one-off message to a specific agent, e.g. "@coder fix this"
Anything else goes to the active agent.
"""
import logging
import os
from collections import defaultdict, deque
from pathlib import Path

import yaml
from anthropic import AsyncAnthropic
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.constants import ChatAction
from telegram.ext import (Application, CallbackQueryHandler, CommandHandler,
                          ContextTypes, MessageHandler, filters)

logging.basicConfig(format="%(asctime)s %(levelname)s %(message)s", level=logging.INFO)
log = logging.getLogger("agents-bot")

# Load .env if present (no extra dependency)
_env = Path(__file__).with_name(".env")
if _env.exists():
    for line in _env.read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

CONFIG = yaml.safe_load(Path(__file__).with_name("agents.yaml").read_text())
AGENTS: dict = CONFIG["agents"]
DEFAULT_AGENT = CONFIG.get("default") or next(iter(AGENTS))
MODEL = os.getenv("CLAUDE_MODEL", "claude-sonnet-5-5")
MAX_HISTORY = int(os.getenv("MAX_HISTORY", "20"))
ALLOWED = {int(x) for x in os.getenv("ALLOWED_USER_IDS", "").split(",") if x.strip()}

client = AsyncAnthropic()
active_agent: dict[int, str] = {}
# history[(chat_id, agent_id)] -> deque of {"role", "content"}
history: dict[tuple[int, str], deque] = defaultdict(lambda: deque(maxlen=MAX_HISTORY))


def label(agent_id: str) -> str:
    a = AGENTS[agent_id]
    return f"{a.get('emoji', '🤖')} {a.get('name', agent_id)}"


def picker() -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(label(aid), callback_data=f"agent:{aid}")] for aid in AGENTS]
    return InlineKeyboardMarkup(rows)


def allowed(update: Update) -> bool:
    return not ALLOWED or (update.effective_user and update.effective_user.id in ALLOWED)


async def ask(chat_id: int, agent_id: str, text: str) -> str:
    agent = AGENTS[agent_id]
    hist = history[(chat_id, agent_id)]
    hist.append({"role": "user", "content": text})
    msgs = list(hist)
    while msgs and msgs[0]["role"] != "user":  # history must start with a user turn
        msgs.pop(0)
    resp = await client.messages.create(
        model=agent.get("model", MODEL),
        max_tokens=agent.get("max_tokens", 1024),
        system=agent["system"],
        messages=msgs,
    )
    reply = "".join(b.text for b in resp.content if b.type == "text").strip() or "…"
    hist.append({"role": "assistant", "content": reply})
    return reply


async def send_long(update: Update, text: str) -> None:
    for i in range(0, len(text), 4000):  # Telegram limit is 4096 chars
        await update.effective_message.reply_text(text[i:i + 4000])


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    await update.message.reply_text(
        "Hey! Pick an agent to talk to — or just start typing to chat with "
        f"{label(active_agent.get(update.effective_chat.id, DEFAULT_AGENT))}.\n"
        "Tip: send `@coder your question` to ping one agent without switching.",
        reply_markup=picker(),
    )


async def agents_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    lines = [f"{label(a)} — /agent {a}\n   {AGENTS[a].get('description', '')}" for a in AGENTS]
    await update.message.reply_text("\n".join(lines), reply_markup=picker())


async def agent_cmd(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    if not ctx.args or ctx.args[0] not in AGENTS:
        await update.message.reply_text("Which one?", reply_markup=picker())
        return
    active_agent[update.effective_chat.id] = ctx.args[0]
    await update.message.reply_text(f"Now talking to {label(ctx.args[0])}")


async def on_pick(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    q = update.callback_query
    await q.answer()
    aid = q.data.split(":", 1)[1]
    if aid in AGENTS:
        active_agent[q.message.chat.id] = aid
        await q.edit_message_text(f"Now talking to {label(aid)}. Say hi!")


async def reset(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    aid = active_agent.get(update.effective_chat.id, DEFAULT_AGENT)
    history.pop((update.effective_chat.id, aid), None)
    await update.message.reply_text(f"🧹 Cleared memory for {label(aid)}")


async def who(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    aid = active_agent.get(update.effective_chat.id, DEFAULT_AGENT)
    await update.message.reply_text(f"Active: {label(aid)}")


async def on_text(update: Update, ctx: ContextTypes.DEFAULT_TYPE) -> None:
    if not allowed(update):
        return
    chat_id = update.effective_chat.id
    text = update.message.text
    aid = active_agent.get(chat_id, DEFAULT_AGENT)

    # "@coder do X" -> one-off message to a specific agent
    if text.startswith("@"):
        head, _, rest = text[1:].partition(" ")
        if head in AGENTS and rest.strip():
            aid, text = head, rest.strip()

    await ctx.bot.send_chat_action(chat_id, ChatAction.TYPING)
    try:
        reply = await ask(chat_id, aid, text)
    except Exception as e:  # keep the bot alive on API errors
        log.exception("agent call failed")
        await update.message.reply_text(f"⚠️ {type(e).__name__}: {e}")
        return
    await send_long(update, f"{AGENTS[aid].get('emoji', '🤖')} {reply}")


def main() -> None:
    app = Application.builder().token(os.environ["TELEGRAM_BOT_TOKEN"]).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("agents", agents_cmd))
    app.add_handler(CommandHandler("agent", agent_cmd))
    app.add_handler(CommandHandler("reset", reset))
    app.add_handler(CommandHandler("who", who))
    app.add_handler(CallbackQueryHandler(on_pick, pattern=r"^agent:"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    log.info("Loaded agents: %s", ", ".join(AGENTS))
    app.run_polling()


if __name__ == "__main__":
    main()
