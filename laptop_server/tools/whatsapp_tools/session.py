import platform
import re
from pathlib import Path

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

PROFILE_DIR = Path.home() / ".sloth_whatsapp_profile"


def _get_user_agent() -> str:
    """Return a desktop Chrome User-Agent matching the current OS."""
    os_name = platform.system()
    if os_name == "Windows":
        os_token = "Windows NT 10.0; Win64; x64"
    elif os_name == "Darwin":
        os_token = "Macintosh; Intel Mac OS X 10_15_7"
    else:
        os_token = "X11; Linux x86_64"

    return (
        f"Mozilla/5.0 ({os_token}) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    )


def _clean_phone_number(phone: str, default_country_code: str = "91") -> str:
    """Strip spaces/symbols and ensure the number includes a country code."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        digits = default_country_code + digits
    if not (10 <= len(digits) <= 15):
        raise ValueError(f"Invalid phone number: '{phone}'")
    return digits


def _launch_context(p, headless: bool):
    """Launch a persistent Chromium context with a desktop User-Agent."""
    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    return p.chromium.launch_persistent_context(
        user_data_dir=str(PROFILE_DIR),
        headless=headless,
        user_agent=_get_user_agent(),
        viewport={"width": 1280, "height": 800},
        args=["--disable-blink-features=AutomationControlled"],
    )


def setup_whatsapp_login(timeout_seconds: int = 120) -> dict:
    """Open WhatsApp Web in a visible window to scan the QR code manually."""
    with sync_playwright() as p:
        context = _launch_context(p, headless=False)
        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto("https://web.whatsapp.com", wait_until="domcontentloaded", timeout=60000)
            page.locator("#pane-side").wait_for(
                state="visible",
                timeout=timeout_seconds * 1000,
            )
            page.wait_for_timeout(2000)
        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                f"Timed out after {timeout_seconds}s waiting for WhatsApp QR scan."
            ) from exc
        finally:
            context.close()

    return {
        "status": "saved",
        "profile_dir": str(PROFILE_DIR),
        "message": "WhatsApp session saved successfully.",
    }


def login_with_pairing_code(
    phone: str,
    headless: bool = True,
    on_code=None,
    timeout_seconds: int = 120,
) -> dict:
    """Re-link WhatsApp Web remotely using an 8-character pairing code.

    If `on_code` callback is provided, it receives the code immediately so your
    Telegram bot can message it to you while this function waits for you to
    confirm on your phone.
    """
    cleaned_phone = _clean_phone_number(phone)

    with sync_playwright() as p:
        context = _launch_context(p, headless=headless)
        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto("https://web.whatsapp.com", wait_until="domcontentloaded", timeout=60000)

            # If already logged in, return early
            try:
                page.locator("#pane-side").wait_for(state="visible", timeout=8000)
                return {
                    "status": "already_logged_in",
                    "message": "WhatsApp session is already active.",
                }
            except PlaywrightTimeoutError:
                pass

            # Click "Link with phone number"
            link_btn = page.get_by_text("Link with phone number", exact=False)
            link_btn.wait_for(state="visible", timeout=30000)
            link_btn.click()

            # Enter the phone number and submit
            phone_input = page.locator('input[type="text"], input[aria-label*="phone" i]').first
            phone_input.wait_for(state="visible", timeout=15000)
            phone_input.fill(f"+{cleaned_phone}")

            next_btn = page.get_by_role("button", name="Next")
            next_btn.click()

            # Grab the 8-character pairing code shown on screen
            code_container = page.locator("div[data-link-code]")
            code_container.wait_for(state="visible", timeout=20000)
            raw_code = code_container.get_attribute("data-link-code") or ""
            pairing_code = raw_code.replace(",", "")

            if not pairing_code:
                raise RuntimeError("Could not read the pairing code from WhatsApp Web.")

            if on_code:
                on_code(pairing_code)
            else:
                print(f"Enter this code on your phone: {pairing_code}")

            # Wait for the user to type the code on their phone and chats to load
            page.locator("#pane-side").wait_for(
                state="visible",
                timeout=timeout_seconds * 1000,
            )
            page.wait_for_timeout(3000)

        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                "Timed out during remote WhatsApp pairing-code login."
            ) from exc
        finally:
            context.close()

    return {
        "status": "saved",
        "pairing_code": pairing_code,
        "profile_dir": str(PROFILE_DIR),
        "message": "WhatsApp re-linked successfully.",
    }