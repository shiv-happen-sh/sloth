import shutil
from send2trash import send2trash
from tools.file_tools.safety import ALLOWED_DIRS, resolve_safe_path

def move_to_trash(path: str) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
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

def delete_file(path: str, confirm: bool = False) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Permanently delete a single file (cannot be undone).

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Downloads/temp.txt') for top-level user folders
    instead of relative paths. Requires confirm=True to execute; otherwise
    refuses and returns a warning.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if not target.exists():
        raise FileNotFoundError(f"File does not exist: {target}")

    if target.is_dir():
        raise IsADirectoryError(
            f"Path is a directory, not a file: {target}. Use delete_directory or move_to_trash instead."
        )

    if not confirm:
        raise PermissionError(
            f"Permanent deletion aborted for '{target}'. Ask the user for confirmation, then call again with confirm=True."
        )

    target.unlink()

    return {
        "status": "deleted",
        "path": str(target),
        "message": "File permanently deleted.",
    }

def delete_directory(path: str, confirm: bool = False) -> dict:
    #RIGHT NOW THE ALLOWED DIRECTORIES ARE HARDCODED, FUTURE VERSIONS (IF THEY COME) WILL INCLUDE A BETTER WAY
    """Permanently delete a directory and all of its contents (cannot be undone).

    Allowed directories: ~/Desktop, ~/Downloads, ~/Documents.
    Use '~' paths (e.g., '~/Desktop/old_project') for top-level user folders
    instead of relative paths. Requires confirm=True to execute. Refuses to
    delete the top-level Desktop, Downloads, or Documents folders themselves.
    """
    target = resolve_safe_path(path)
    if target is None:
        raise PermissionError(
            f"Access denied: '{path}'. Allowed directories are ~/Desktop, ~/Downloads, and ~/Documents."
        )

    if not target.exists():
        raise FileNotFoundError(f"Directory does not exist: {target}")

    if not target.is_dir():
        raise NotADirectoryError(
            f"Path is a file, not a directory: {target}. Use delete_file instead."
        )

    # Extra guard: never allow wiping out ~/Desktop, ~/Downloads, or ~/Documents
    if target.resolve() in {allowed.resolve() for allowed in ALLOWED_DIRS}:
        raise PermissionError(f"Refusing to delete top-level allowed directory: {target}")

    if not confirm:
        raise PermissionError(
            f"Permanent deletion aborted for directory '{target}'. Ask the user for confirmation, then call again with confirm=True."
        )

    shutil.rmtree(str(target))

    return {
        "status": "deleted",
        "path": str(target),
        "message": "Directory permanently deleted.",
    }