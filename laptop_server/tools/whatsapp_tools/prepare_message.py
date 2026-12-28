# prepare_message.py - MCP tool: prepare_whatsapp_message
#
# Takes a recipient and message, and returns a tap-to-send wa.me link
# (https://wa.me/<number>?text=<message>). Nothing actually gets sent—you have
# to open the link on your phone, check the text, and tap Send in WhatsApp.
#
# Risk level is L1 (reversible, nothing leaves the device):
# - This only builds text. No network request, no message sent.
# - The real send gate is your tap inside WhatsApp, which the LLM can't fake.
# - If you ever add auto-send without a tap, make it L3 with an out-of-band
#   Approve/Deny gate.
# - Note on privacy: if you send this link via Telegram, the number and text
#   go through Telegram's servers. For better privacy, push it as a phone
#   notification (phone_server) or show it on your own local chat page.
#
# How to send the link to your phone:
# Build the approval card in CODE from the `to` and `message` fields returned
# here—never let the LLM re-type them. Otherwise a prompt-injected model could
# display one recipient while linking to another.
#
# FastMCP registration:
#   from mcp.server.fastmcp import FastMCP
#   from tools.whatsapp_tools.prepare_message import prepare_whatsapp_message
#
#   mcp = FastMCP("laptop")
#   mcp.tool()(prepare_whatsapp_message)
#
# Risk table entry: prepare_whatsapp_message | laptop | L1

from tools.whatsapp_tools.session import (
    RISK_LEVEL,
    WhatsAppInputError,
    build_wa_link,
    check_allowlist,
    clean_message,
    clean_phone_number,
)


def prepare_whatsapp_message(phone: str, message: str) -> dict:
    """Prepare a WhatsApp message as a tap-to-send link (does not send it).

    Use this when the user wants to message someone on WhatsApp. Return the
    link so the user can open it, verify the recipient and text, and tap Send
    themselves. Never say the message was sent—it's only prepared.

    phone: spaces/dashes are fine. Use a leading '+' for international numbers
           (e.g. "+14155550123"); bare 10-digit numbers get the default code.
    message: text to pre-fill (max 1000 chars).
    """
    # Return errors as data instead of raising so the LLM can read and explain them.
    try:
        digits = clean_phone_number(phone)
        text = clean_message(message)
        check_allowlist(digits)
    except WhatsAppInputError as exc:
        return {"status": "error", "risk_level": RISK_LEVEL, "error": str(exc)}

    return {
        "status": "prepared",
        "risk_level": RISK_LEVEL,
        "to": f"+{digits}",
        "message": text,
        "link": build_wa_link(digits, text),
        "requires_human_tap": True,
        "next_step": (
            "Open the link on your phone, check the recipient and message in "
            "WhatsApp, then press send. Nothing has been sent yet."
        ),
    }


# Quick manual test: python -m tools.whatsapp_tools.prepare_message
if __name__ == "__main__":
    print(prepare_whatsapp_message("98765 43210", "Hi! Meeting at 5 pm?"))
    print(prepare_whatsapp_message("+1 415 555 0123", "Hello & welcome #1"))
    print(prepare_whatsapp_message("12345", "too short number"))  # -> error
    print(prepare_whatsapp_message("9876543210", "   "))          # -> error


WHY_THIS_APPROACH = """
Why wa.me tap-to-send instead of Playwright:

The old version drove WhatsApp Web with Playwright, saved the login in
~/.sloth_whatsapp_profile, and hit Enter to send. We replaced it for a few
reasons:

1. Safety (the big one)
   The old confirm=True argument was chosen by the LLM, so a prompt-injected
   note or clipboard text could just pass confirm=True right away. That only
   caught accidents, not attacks. Here, sending requires your tap inside
   WhatsApp, which the model can't do or fake.

2. No stored session
   That browser profile held a full logged-in WhatsApp session—anything that
   could read the folder could read all chats, not just send. This version
   stores nothing: no cookies, no profile folder, no pairing codes hitting
   the LLM or logs.

3. No ban risk
   Automating WhatsApp Web (plus spoofing User-Agent / disabling automation
   flags) goes against WhatsApp's terms and can get your number restricted or
   banned. A wa.me link is an official feature—WhatsApp just sees a normal
   human send.

4. Less fragile, less code
   The Playwright version broke whenever WhatsApp changed its UI selectors or
   timing, needed profile locks/threads to avoid collisions, and could falsely
   report "sent" after a fixed sleep. This is just pure string functions.

5. Fits the project's rule
   "The agent prepares, the human completes." Your tap is a real approval step
   on a channel the agent can't reach, and you see the exact recipient and text
   first.

Trade-offs we accepted:
- Not fully automatic: each message takes one tap (which is a feature here).
- Text only: wa.me can't attach files. For files, send them to the phone and
  share them manually via Android's share sheet.
- Relies on wa.me staying supported, though as a public feature it's far less
  likely to break than Web UI selectors.
- If we ever actually need auto-send later, it should be a separate L3 tool
  with an out-of-band Approve/Deny gate, allowlist, profile lock, and a
  throwaway test number first.
"""