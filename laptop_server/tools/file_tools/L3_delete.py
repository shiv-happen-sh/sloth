from send2trash import send2trash
from tools.file_tools.safety import ALLOWED_DIRS, resolve_safe_path


def move_to_trash(path: str) -> dict:
    """Move a file or directory to the system Trash (recoverable).

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop/old_file.txt') for top-level user folders
    instead of relative paths. Prefer this over permanent deletion.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if not target.exists():
        raise FileNotFoundError(f"Path does not exist: {target}")

    # Never allow trashing a top-level allowed directory itself
    if target.resolve() in {allowed.resolve() for allowed in ALLOWED_DIRS}:
        raise PermissionError(f"Refusing to trash top-level allowed directory: {target}")

    send2trash(str(target))

    return {
        "status": "trashed",
        "path": str(target),
        "message": "Moved to Trash successfully.",
    }