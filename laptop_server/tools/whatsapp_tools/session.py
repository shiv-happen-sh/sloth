import platform
import re
import threading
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
        viewport={"width": 1280, "height": 900},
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


def start_whatsapp_pairing(
    phone: str,
    headless: bool = False,
    timeout_seconds: int = 120,
) -> dict:
    """Start WhatsApp Web pairing and return an 8-character pairing code.

    IMPORTANT: When this tool returns a pairing_code, immediately show it to the
    user and STOP calling other WhatsApp tools until the user confirms they have
    entered the code on their phone.
    """
    cleaned_phone = _clean_phone_number(phone)

    result = {}
    ready_event = threading.Event()

    def _run_pairing():
        with sync_playwright() as p:
            context = _launch_context(p, headless=headless)
            page = context.pages[0] if context.pages else context.new_page()

            try:
                page.goto("https://web.whatsapp.com", wait_until="domcontentloaded", timeout=60000)

                # If already logged in, no pairing needed
                try:
                    page.locator("#pane-side").wait_for(state="visible", timeout=8000)
                    result["status"] = "already_logged_in"
                    result["message"] = "WhatsApp session is already active."
                    ready_event.set()
                    return
                except PlaywrightTimeoutError:
                    pass

                # Click "Link with phone number"
                link_btn = page.get_by_text("Link with phone number", exact=False)
                link_btn.wait_for(state="visible", timeout=30000)
                link_btn.evaluate("el => el.click()")

                # Select country from the dropdown (default is often US)
                country_btn = page.locator(
                    'button[aria-haspopup="listbox"], div[role="button"]:has-text("United States"), button:has-text("United States")'
                ).first
                if country_btn.is_visible(timeout=5000):
                    country_btn.evaluate("el => el.click()")
                    search_input = page.locator('div[contenteditable="true"], input[type="text"]').first
                    search_input.wait_for(state="visible", timeout=10000)
                    search_input.fill("India")
                    india_option = page.get_by_text("India", exact=True).first
                    india_option.wait_for(state="visible", timeout=10000)
                    india_option.evaluate("el => el.click()")

                # Wait for the phone input box to be visible after selecting India
                phone_input = page.locator(
                    'input[type="tel"], input[aria-label*="phone" i], input[aria-label*="number" i], input'
                ).last
                phone_input.wait_for(state="visible", timeout=15000)

                local_number = (
                    cleaned_phone[2:]
                    if cleaned_phone.startswith("91") and len(cleaned_phone) == 12
                    else cleaned_phone
                )
                phone_input.click()
                page.keyboard.press("End")
                page.keyboard.type(local_number)

                # Submit the phone number using JS click (avoids viewport issues)
                next_btn = page.get_by_role("button", name="Next")
                next_btn.wait_for(state="visible", timeout=10000)
                next_btn.evaluate("el => el.click()")

                # Fallback: also press Enter in case Next wasn't triggered by JS click
                page.wait_for_timeout(1000)
                if not page.locator("div[data-link-code]").is_visible():
                    page.keyboard.press("Enter")

                # Grab the 8-character pairing code
                code_container = page.locator("div[data-link-code]")
                code_container.wait_for(state="visible", timeout=20000)
                raw_code = code_container.get_attribute("data-link-code") or ""
                pairing_code = raw_code.replace(",", "")

                if not pairing_code:
                    result["status"] = "error"
                    result["message"] = "Could not read the pairing code from WhatsApp Web."
                    ready_event.set()
                    return

                # Send the code back to the main thread right away
                result["status"] = "waiting_for_phone"
                result["pairing_code"] = pairing_code
                result["message"] = f"Enter this code on your phone: {pairing_code}"
                ready_event.set()

                # Keep the browser open in the background while you enter the code
                page.locator("#pane-side").wait_for(
                    state="visible",
                    timeout=timeout_seconds * 1000,
                )
                page.wait_for_timeout(3000)

            except Exception as exc:
                if not ready_event.is_set():
                    result["status"] = "error"
                    result["message"] = str(exc)
                    ready_event.set()
            finally:
                context.close()

    # daemon=True ensures it won't block your server from shutting down
    thread = threading.Thread(target=_run_pairing, daemon=True)
    thread.start()

    # Wait until the background thread grabs the code (usually ~10-20s)
    if not ready_event.wait(timeout=60):
        return {
            "status": "error",
            "message": "Timed out waiting for WhatsApp Web to generate a pairing code.",
        }

    return result