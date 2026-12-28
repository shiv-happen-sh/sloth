import re
from urllib.parse import quote
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright

from tools.whatsapp_tools.session import PROFILE_DIR


def _clean_phone_number(phone: str, default_country_code: str = "91") -> str:
    """Strip spaces/symbols and ensure the number includes a country code."""
    digits = re.sub(r"\D", "", phone)
    if len(digits) == 10:
        digits = default_country_code + digits
    if not (10 <= len(digits) <= 15):
        raise ValueError(f"Invalid phone number: '{phone}'")
    return digits


def send_whatsapp_message(
    phone: str,
    message: str,
    confirm: bool = False,
    headless: bool = True,
) -> dict:
    """Send a WhatsApp message to a phone number via WhatsApp Web.

    Requires confirm=True to actually send; otherwise aborts and asks for
    confirmation so messages aren't sent by mistake. Run setup_whatsapp_login()
    once beforehand to save your session.
    """
    if not message.strip():
        raise ValueError("Message cannot be empty.")

    if not PROFILE_DIR.exists():
        raise RuntimeError(
            "WhatsApp profile not found. Run setup_whatsapp_login() once first to scan the QR code."
        )

    cleaned_phone = _clean_phone_number(phone)

    if not confirm:
        raise PermissionError(
            f"Sending aborted for +{cleaned_phone}. Ask the user to confirm sending "
            f'this message, then call again with confirm=True:\n"{message}"'
        )

    encoded_text = quote(message)
    url = f"https://web.whatsapp.com/send?phone={cleaned_phone}&text={encoded_text}"

    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=headless,
            user_agent=(
                "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
            ),
            viewport={"width": 1280, "height": 800},
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()

        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)

            message_box = page.locator('footer div[contenteditable="true"]')
            message_box.wait_for(state="visible", timeout=30000)

            # Give WhatsApp Web a moment to hydrate the pre-filled text
            page.wait_for_timeout(1500)
            message_box.click()
            page.keyboard.press("Enter")

            # Wait long enough for the message to finish syncing before closing
            page.wait_for_timeout(5000)

        except PlaywrightTimeoutError as exc:
            raise RuntimeError(
                "Timed out waiting for WhatsApp Web chat input. "
                "Your session may have expired (re-run setup_whatsapp_login) or the number may be invalid."
            ) from exc
        
    return {
        "status": "sent",
        "to": f"+{cleaned_phone}",
        "message": message,
    }