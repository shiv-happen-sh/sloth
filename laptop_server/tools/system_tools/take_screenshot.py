import os
import tempfile
from pathlib import Path
import mss
import requests
from dotenv import load_dotenv

load_dotenv()


def take_screenshot() -> dict:
    """Capture the laptop's primary screen and send it to Telegram."""
    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("ALLOWED_USER_ID")
    if not token or not chat_id:
        return {"status": "error", "error": "Missing TELEGRAM_BOT_TOKEN or ALLOWED_USER_ID."}

    temp_path = Path(tempfile.gettempdir()) / "sloth_screenshot.png"

    try:
        with mss.mss() as sct:
            sct.shot(mon=1, output=str(temp_path))

        url = f"https://api.telegram.org/bot{token}/sendPhoto"
        with open(temp_path, "rb") as f:
            resp = requests.post(
                url,
                data={"chat_id": chat_id},
                files={"photo": ("screen.png", f)},
                timeout=30,
            )

        if not resp.ok:
            return {"status": "error", "error": f"Telegram upload failed: {resp.text}"}

        return {"status": "sent", "message": "Screenshot sent to Telegram."}
    except Exception as e:
        return {"status": "error", "error": f"Failed to capture/send screenshot: {e}"}
    finally:
        if temp_path.exists():
            temp_path.unlink()