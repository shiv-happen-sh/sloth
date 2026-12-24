from datetime import datetime
from pathlib import Path
from tools.file_tools.safety import resolve_safe_path

def list_directory(path: str) -> list[str]:
    """List files and folders inside the directory."""
    target = resolve_safe_path(path)

    if target is None:
        return["Error: Access denied. Path outside allowed directories or blocked."]
    if not target.exists() or not target.is_dir():
        return[f"Error: Directory not found: {path}"]

    entries = []
    #Lambda function lowers the entries in the directory or path specified which are not directories themselves.
    for item in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
        if item.name.startswith("."):
            continue
        suffix = "/" if item.is_dir() else ""
        entries.append(f"{item.name}{suffix}")

    return entries if entries else [("Directory is empty")]



    