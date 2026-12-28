# session.py - WhatsApp validation and wa.me link helpers
#
# Note on the filename: this used to launch Playwright and store a logged-in
# WhatsApp Web session. We ditched all of that—no browser, no saved login,
# no session folder. Just kept the filename so existing imports don't break.
#
# What it does:
# - cleans phone numbers down to digits with a country code
# - cleans message text (line endings, weird control chars, length cap)
# - checks an optional recipient allowlist
# - builds a https://wa.me/ link with the message pre-filled
#
# Risk level is L1: nothing gets sent by the bot. It just prepares the link
# and you still have to read it and tap Send yourself.
#
# Env vars (put these in .env):
# - WHATSAPP_DEFAULT_COUNTRY_CODE: digits only, defaults to "91" (India).
#   Only added to bare 10-digit numbers without a country code.
# - WHATSAPP_ALLOWED_NUMBERS: optional comma-separated list, e.g.
#   "919876543210,+14155550123". If set, only those numbers are allowed.
#   If empty/unset, any valid number passes.

import os
import re
import unicodedata
from urllib.parse import quote

# L0 read-only | L1 reversible | L2 destructive/outward | L3 money/identity
RISK_LEVEL = "L1"

DEFAULT_COUNTRY_CODE = os.getenv("WHATSAPP_DEFAULT_COUNTRY_CODE", "91")
ALLOWLIST_ENV_VAR = "WHATSAPP_ALLOWED_NUMBERS"

# Keep links from getting huge and limit what a tricked agent can cram in
MAX_MESSAGE_LENGTH = 1000

# E.164 max is 15 digits
MIN_DIGITS = 8
MAX_DIGITS = 15


class WhatsAppInputError(ValueError):
    """Raised when a phone number or message is invalid.

    The tool catches this and returns {"error": ...} so the LLM gets a
    normal readable failure instead of crashing.
    """


def clean_phone_number(phone: str, default_country_code: str | None = None) -> str:
    """Turn input into digits-only with a country code (what wa.me expects).

    Examples:
    - "+91 98765 4321AA"  -> "9198765432AA"  (already international)
    - "0091 98765 432BB" -> "9198765432BB"  ('00' prefix = international)
    - "98765 432CC"      -> "9198765432CC"  (10 digits, adds default code)
    - "098765432DD"      -> "9198765432DD"  (strips leading 0)

    If the number starts with '+' or '00', we never prepend the default code.
    """
    country_code = default_country_code or DEFAULT_COUNTRY_CODE
    if not re.fullmatch(r"\d{1,3}", country_code):
        raise WhatsAppInputError(
            f"Invalid default country code: '{country_code}' (expected 1-3 digits)."
        )

    raw = (phone or "").strip()
    if not raw:
        raise WhatsAppInputError("Phone number cannot be empty.")

    is_international = raw.startswith("+") or raw.startswith("00")
    digits = re.sub(r"\D", "", raw)

    if raw.startswith("00"):
        digits = digits[2:]  # drop the '00' prefix

    if not is_international:
        digits = digits.lstrip("0")  # drop local trunk '0'
        if len(digits) == 10:
            digits = country_code + digits

    if digits.startswith("0"):
        raise WhatsAppInputError(f"Invalid phone number: '{phone}'.")
    if not (MIN_DIGITS <= len(digits) <= MAX_DIGITS):
        raise WhatsAppInputError(
            f"Invalid phone number: '{phone}' "
            f"(expected {MIN_DIGITS}-{MAX_DIGITS} digits including country code)."
        )

    return digits


def clean_message(message: str) -> str:
    """Clean up and validate message text.

    Normalizes Windows/Mac line endings to '\\n', strips control chars (Cc)
    except newline and tab (keeping emoji joiners etc. intact), trims
    whitespace, and rejects empty or over-long messages.
    """
    text = str(message or "").replace("\r\n", "\n").replace("\r", "\n")
    text = "".join(
        ch for ch in text
        if ch in "\n\t" or unicodedata.category(ch) != "Cc"
    ).strip()

    if not text:
        raise WhatsAppInputError("Message cannot be empty.")
    if len(text) > MAX_MESSAGE_LENGTH:
        raise WhatsAppInputError(
            f"Message too long ({len(text)} chars, max {MAX_MESSAGE_LENGTH})."
        )

    return text


def load_allowlist() -> set[str]:
    """Read WHATSAPP_ALLOWED_NUMBERS into a set of cleaned digit strings.

    Empty set means no restriction. Invalid entries raise right away so a
    typo in .env doesn't get silently ignored.
    """
    raw = os.getenv(ALLOWLIST_ENV_VAR, "")
    entries = [item.strip() for item in raw.split(",") if item.strip()]
    return {clean_phone_number(item) for item in entries}


def check_allowlist(digits: str) -> None:
    """Block numbers not in the allowlist (if one is set).

    Your tap already gates sending, but this stops a tricked agent from even
    preparing a link to a random number.
    """
    allowed = load_allowlist()
    if allowed and digits not in allowed:
        raise WhatsAppInputError(
            f"That recipient isn't on the allowlist ({ALLOWLIST_ENV_VAR}). "
            "Add the number there first."
        )


def build_wa_link(digits: str, message: str) -> str:
    """Build a https://wa.me/ click-to-chat link with the text pre-filled.

    safe="" encodes '/', '?', '&', and '#' too so the message can't break
    out of the text= query param.
    """
    return f"https://wa.me/{digits}?text={quote(message, safe='')}"


# Why this file is so small now:
# Previously this launched persistent Chromium via Playwright, paired with
# WhatsApp Web, and kept the login in ~/.sloth_whatsapp_profile. All of that
# was ripped out on purpose—see the note in prepare_message.py for the full
# reasoning.