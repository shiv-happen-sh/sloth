from datetime import datetime
from pathlib import Path
from tools.file_tools.safety import resolve_safe_path

def list_directory(path: str) -> list[str]:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """List files and subdirectories inside a directory.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop') for top-level user folders
    instead of relative paths like 'Desktop' or '.'.
    """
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

def read_file(path: str, start_line: int = 1, max_chars: int = 4000) -> str:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Read and return the contents of a text file.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Documents/notes.txt') for top-level user folders
    instead of relative paths.
    """
    target = resolve_safe_path(path)
    if target is None:
        return "Error: Access denied. Path is outside allowed directories or blocked."
    if not target.exists() or not target.is_file():
        return f"Error: File not found: {path}"

    if start_line < 1:
        start_line = 1

    try:
        with target.open("r", encoding="utf-8") as file:
            lines = file.readlines()
    except UnicodeDecodeError:
        return "Error: File appears to be binary (not a UTF-8 text file)."
    except PermissionError:
        return "Error: Permission denied by the operating system."

    #takes a list of text lines starting from a specific line number (start_line) all the way to the end of the list, and stitches them back together into one single string.
    selected = "".join(lines[start_line - 1 :])
    if len(selected) > max_chars:
        return selected[:max_chars] + "\n... [truncated]"
    return selected

def get_file_info(path: str) -> dict | str:
    """Return basic metadata for a file or folder without reading its contents."""
    target = resolve_safe_path(path)
    if target is None:
        return "Error: Access denied. Path is outside allowed directories or blocked."
    if not target.exists():
        return f"Error: Path not found: {path}"

    stats = target.stat()
    modified = datetime.fromtimestamp(stats.st_mtime).strftime("%Y-%m-%d %H:%M:%S")

    return {
        "name": target.name,
        "type": "directory" if target.is_dir() else "file",
        "extension": target.suffix if target.is_file() else None,
        "size_bytes": stats.st_size,
        "modified_at": modified,
        "full_path": str(target),
    }

def search_files(directory: str, pattern: str, max_results: int = 25) -> list[str]:
    """Search recursively inside an allowed directory using a glob pattern (e.g., '*.pdf')."""
    base = resolve_safe_path(directory)
    if base is None:
        return ["Error: Access denied. Directory is outside allowed directories or blocked."]
    if not base.exists() or not base.is_dir():
        return [f"Error: Directory not found: {directory}"]

    matches = []
    for item in base.rglob(pattern):
        # Skip anything blocked or pointing outside ALLOWED_DIRS via symlinks
        if resolve_safe_path(str(item)) is None:
            continue
        matches.append(str(item.relative_to(base)))
        if len(matches) >= max_results:
            break

    return matches if matches else [f"No files matching '{pattern}' found."]


