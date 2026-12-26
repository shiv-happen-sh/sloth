from tools.file_tools.safety import resolve_safe_path

def write_file(path: str, content: str, overwrite: bool = False) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Create a new text file and write content to it.

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop/notes.txt') for top-level user folders
    instead of relative paths. Does not overwrite existing files unless
    overwrite=True is explicitly passed.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if target.exists() and target.is_dir():
        raise IsADirectoryError(f"Path is a directory, not a file: {target}")

    if target.exists() and not overwrite:
        raise FileExistsError(
            f"File already exists: {target}. Pass overwrite=True to replace it."
        )

    if not target.parent.exists():
        raise FileNotFoundError(
            f"Parent directory does not exist: {target.parent}"
        )

    target.write_text(content, encoding="utf-8")

    return {
        "status": "overwritten" if overwrite else "created",
        "path": str(target),
        "bytes_written": len(content.encode("utf-8")),
        "message": "File written successfully.",
    }

