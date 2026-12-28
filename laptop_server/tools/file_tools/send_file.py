import os
from pathlib import Path
import requests
from dotenv import load_dotenv

load_dotenv()

MAX_FILE_SIZE_BYTES = 50 * 1024 * 1024  # 50 MB Telegram Bot API limit

BLOCKED_DIR_NAMES = {".ssh", ".gnupg", ".aws", ".config", ".git", ".venv"}
BLOCKED_FILE_NAMES = {".env", ".env.local", "id_rsa", "id_ed25519", "credentials.json"}


def send_file(path: str) -> dict:
    """Validate a local file and send it directly to Telegram.

    Returns upload metadata on success, or {"status": "error", "error": ...}.
    """
    raw = (path or "").strip()
    if not raw:
        return {"status": "error", "error": "File path cannot be empty."}

    file_path = Path(raw).expanduser().resolve()

    if not file_path.exists():
        return {"status": "error", "error": f"File not found: {file_path}"}

    if not file_path.is_file():
        return {"status": "error", "error": f"Not a regular file: {file_path}"}

    if file_path.name in BLOCKED_FILE_NAMES or file_path.name.startswith(".env"):
        return {"status": "error", "error": f"Blocked sensitive file: {file_path.name}"}

    if any(part in BLOCKED_DIR_NAMES for part in file_path.parts):
        return {"status": "error", "error": f"Blocked file inside restricted directory: {file_path}"}

    size_bytes = file_path.stat().st_size
    if size_bytes == 0:
        return {"status": "error", "error": "File is empty."}

    if size_bytes > MAX_FILE_SIZE_BYTES:
        size_mb = round(size_bytes / (1024 * 1024), 1)
        return {"status": "error", "error": f"File too large ({size_mb} MB, max 50 MB)."}

    token = os.getenv("TELEGRAM_BOT_TOKEN")
    chat_id = os.getenv("ALLOWED_USER_ID")
    if not token or not chat_id:
        return {"status": "error", "error": "Missing TELEGRAM_BOT_TOKEN or ALLOWED_USER_ID in environment."}

    url = f"https://api.telegram.org/bot{token}/sendDocument"
    try:
        with open(file_path, "rb") as f:
            resp = requests.post(
                url,
                data={"chat_id": chat_id},
                files={"document": (file_path.name, f)},
                timeout=60,
            )
    except requests.RequestException as e:
        return {"status": "error", "error": f"Failed to reach Telegram API: {e}"}

    if not resp.ok:
        return {"status": "error", "error": f"Telegram upload failed: {resp.text}"}

    return {
        "status": "sent",
        "path": str(file_path),
        "filename": file_path.name,
        "size_bytes": size_bytes,
    }