"""Functions that do reversible actions or actions which cause no harm"""

import webbrowser
from urllib.parse import urlparse
import pyperclip

def get_clipboard() -> dict:
    """Read the current text contents of the system clipboard."""
    text = pyperclip.paste()
    return {
        "status": "ok",
        "length": len(text),
        "content": text,
    }


def set_clipboard(text: str) -> dict:
    """Copy the given text to the system clipboard."""
    pyperclip.copy(text)
    return {
        "status": "copied",
        "length": len(text),
        "message": "Text copied to clipboard.",
    }

def open_url(url: str) -> dict:
    """Open an HTTP or HTTPS URL in the laptop's default web browser."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"}:
        raise ValueError(f"Only http:// and https:// URLs are allowed. Got: {url}")

    opened = webbrowser.open(url)
    if not opened:
        raise RuntimeError(f"Could not open URL in default browser: {url}")

    return {
        "status": "opened",
        "url": url,
        "message": "URL opened in default browser.",
    }