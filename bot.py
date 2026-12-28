import os
from dotenv import load_dotenv
from mcp import Client
from telegram import Update
from telegram.ext import ApplicationBuilder, ContextTypes, MessageHandler, filters

from agent import ask_llm, send_mcp_tools_to_llm

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
ALLOWED_USER_ID = int(os.getenv("ALLOWED_USER_ID"))
MCP_SERVER = "http://127.0.0.1:8000/mcp"  # <-- should match whatever client.py passes to Client(...)


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Receive a Telegram message, run Sloth via MCP, and reply."""
    # Ignore anyone who isn't you
    if update.effective_user.id != ALLOWED_USER_ID:
        return

    user_prompt = update.message.text
    print(f"[Telegram] You: {user_prompt}")

    async with Client(MCP_SERVER) as mcp_client:
        tools_response = await mcp_client.list_tools()
        mcp_tools = send_mcp_tools_to_llm(tools_response.tools)

        reply = await ask_llm(mcp_client, mcp_tools, user_prompt)

    print(f"[Telegram] Sloth: {reply}")
    await update.message.reply_text(reply)


def main():
    app = ApplicationBuilder().token(TELEGRAM_BOT_TOKEN).connect_timeout(30).read_timeout(30).write_timeout(30).build()

    # Run handle_message for any plain text message (not /commands)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    print("[Sloth] Telegram bot is running... Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()