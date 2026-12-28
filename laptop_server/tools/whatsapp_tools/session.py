from pathlib import Path
from playwright.sync_api import sync_playwright

#Credential stored in my home directory outside of the project env, if in case the file is included in the project's env, add it in .gitignore
PROFILE_DIR = Path.home() / ".sloth_whatsapp_profile"

def setup_whatsapp_login() -> dict:
    """Open WhatsApp Web in a visible browser window so you can scan the QR code once.
    Run this manually the first time (or if your session ever expires).
    Close the browser window after your chats finish loading.
    """

    PROFILE_DIR.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        context = p.chromium.launch_persistent_context(
            user_data_dir=str(PROFILE_DIR),
            headless=False,
            args=["--disable-blink-features=AutomationControlled"],
        )
        page = context.pages[0] if context.pages else context.new_page()
        page.goto("https://web.whatsapp.com")

        print(
            "Scan the QR code in the browser window, wait for chats to load, then press Enter here..."
        )
        input()

        context.close()

    return {
        "status": "saved",
        "profile_dir": str(PROFILE_DIR),
        "message": "WhatsApp session saved successfully.",
    }