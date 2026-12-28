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