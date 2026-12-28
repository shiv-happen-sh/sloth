import os
import platform
import subprocess
import tempfile
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()


def _capture_screen(output_path: Path) -> None:
    """Capture the primary screen to output_path based on the current OS."""
    current_os = platform.system()

    if current_os == "Linux":
        # Uses gnome-screenshot (requires the 'Allow gnome-screenshot' extension on Ubuntu Wayland)
        subprocess.run(
            ["gnome-screenshot", "-f", str(output_path)],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
    elif current_os == "Darwin":
        # Built-in macOS screenshot tool (-x disables the shutter sound)
        subprocess.run(
            ["screencapture", "-x", str(output_path)],
            check=True,
            capture_output=True,
            text=True,
            timeout=15,
        )
    else:
        # Windows: mss works reliably without Wayland restrictions
        import mss

        with mss.mss() as sct:
            sct.shot(mon=1, output=str(output_path))


def take_screenshot() -> dict:
    """Capture the laptop's primary screen and send it to Telegram."""
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("ALLOWED_USER_ID")

    if not bot_token or not chat_id:
        return {
            "status": "error",
            "error": "Missing TELEGRAM_BOT_TOKEN or ALLOWED_USER_ID in environment.",
        }

    temp_path = Path(tempfile.gettempdir()) / "sloth_screenshot.png"

    try:
        _capture_screen(temp_path)

        if not temp_path.exists():
            return {
                "status": "error",
                "error": "Screenshot command finished, but no image file was created.",
            }

        telegram_url = f"https://api.telegram.org/bot{bot_token}/sendPhoto"
        with open(temp_path, "rb") as image_file:
            response = requests.post(
                telegram_url,
                data={"chat_id": chat_id},
                files={"photo": ("screen.png", image_file)},
                timeout=30,
            )

        if not response.ok:
            return {
                "status": "error",
                "error": f"Telegram upload failed: {response.text}",
            }

        return {"status": "sent", "message": "Screenshot sent to Telegram."}

    except subprocess.TimeoutExpired:
        return {
            "status": "error",
            "error": "Screenshot utility timed out while capturing the screen.",
        }
    except subprocess.CalledProcessError as err:
        details = err.stderr.strip() or str(err)
        return {
            "status": "error",
            "error": f"Screenshot command failed: {details}",
        }
    except Exception as err:
        return {
            "status": "error",
            "error": f"Failed to capture or send screenshot: {err}",
        }
    finally:
        if temp_path.exists():
            temp_path.unlink()